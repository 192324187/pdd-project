"""Generate real GitHub Actions Step Summary cards and merge suite Excel results at runtime."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests"))

SUITES = [
    {
        "key": "selenium",
        "title": "🌐 Selenium E2E Web Suite Result",
        "label": "🌐 Selenium E2E Web Suite",
        "workbook": "AI_Smart_Vision_Selenium_Test_Cases.xlsx",
        "artifact": "selenium-e2e-report",
        "prefix": "SEL-",
        "job_env": "RESULT_SELENIUM",
    },
    {
        "key": "appium",
        "title": "📱 Appium Mobile Suite Result",
        "label": "📱 Appium Mobile Suite",
        "workbook": "AI_Smart_Vision_Appium_Test_Cases.xlsx",
        "artifact": "appium-mobile-report",
        "prefix": "APP-",
        "job_env": "RESULT_APPIUM",
    },
    {
        "key": "load",
        "title": "⚡ Load & Performance Suite Result",
        "label": "⚡ Load & Performance Suite",
        "workbook": "AI_Smart_Vision_Load_Test_Cases.xlsx",
        "artifact": "load-performance-report",
        "prefix": "LOAD-",
        "job_env": "RESULT_LOAD",
    },
    {
        "key": "uiux",
        "title": "🎨 Frontend UI/UX Suite Result",
        "label": "🎨 Frontend UI/UX Suite",
        "workbook": "AI_Smart_Vision_UI_UX_Test_Cases.xlsx",
        "artifact": "frontend-uiux-report",
        "prefix": "UX-",
        "job_env": "RESULT_UIUX",
    },
    {
        "key": "backend",
        "title": "⚙️ Backend API & Unit Suite Result",
        "label": "⚙️ Backend API & Unit Suite",
        "workbook": "AI_Smart_Vision_Backend_Test_Cases.xlsx",
        "artifact": "backend-unit-report",
        "prefix": "",
        "job_env": "RESULT_BACKEND",
    },
]


def _parse_junit(path: Path) -> tuple[int, int, int, int, float]:
    """Return (total, passed, failed, skipped, duration_sec)."""
    if not path.is_file():
        return (0, 0, 0, 0, 0.0)
    root = ET.fromstring(path.read_text(encoding="utf-8"))
    suites = [root] if root.tag == "testsuite" else root.findall(".//testsuite")
    total = sum(int(s.attrib.get("tests", 0)) for s in suites)
    errors = sum(int(s.attrib.get("errors", 0)) for s in suites)
    failures = sum(int(s.attrib.get("failures", 0)) for s in suites)
    skipped = sum(int(s.attrib.get("skipped", 0)) for s in suites)
    elapsed = sum(float(s.attrib.get("time", 0.0)) for s in suites)
    failed = failures + errors
    passed = max(0, total - failed - skipped)
    return (total, passed, failed, skipped, elapsed)


def _read_case_counts(path: Path, prefix: str = "") -> tuple[int, int, int, dict[str, str]]:
    if not path.is_file():
        return (0, 0, 0, {})
    data = json.loads(path.read_text(encoding="utf-8"))
    statuses: dict[str, str] = data.get("case_statuses", {})
    if prefix:
        statuses = {k: v for k, v in statuses.items() if k.startswith(prefix)}
    passed = sum(1 for v in statuses.values() if v == "Passed")
    failed = sum(1 for v in statuses.values() if v == "Failed")
    return (len(statuses), passed, failed, statuses)


def _status_badge(result: str, failed: int, total: int) -> str:
    if result == "success" and failed == 0 and total > 0:
        return "✅ PASSED"
    if result in ("failure", "cancelled") or failed > 0:
        return "❌ FAILED"
    if total == 0:
        return "⚠️ NO RESULTS"
    return f"ℹ️ {result.upper()}"


def _append_summary(text: str) -> None:
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as fp:
            fp.write(text.rstrip() + "\n\n")
    print(text)


def export_junit_to_excel(junit_path: Path, out_path: Path) -> int:
    """Export pytest JUnit XML test cases into a styled downloadable Excel workbook."""
    if not junit_path.is_file():
        return 0
    import xlsxwriter

    root = ET.fromstring(junit_path.read_text(encoding="utf-8"))
    cases = root.findall(".//testcase")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb = xlsxwriter.Workbook(str(out_path))
    ws = wb.add_worksheet("Backend_Unit_Tests")
    ws.freeze_panes(1, 0)

    base = {"font_name": "Calibri", "font_size": 11, "border": 1, "border_color": "#CBD5E1"}
    fmt_hdr = wb.add_format({**base, "bold": True, "font_color": "#FFFFFF", "bg_color": "#0B1D33"})
    fmt_body = wb.add_format({**base, "font_color": "#111827", "text_wrap": True, "valign": "top"})
    fmt_pass = wb.add_format({**base, "bold": True, "font_color": "#166534", "bg_color": "#DCFCE7"})
    fmt_fail = wb.add_format({**base, "bold": True, "font_color": "#991B1B", "bg_color": "#FEE2E2"})
    fmt_skip = wb.add_format({**base, "bold": True, "font_color": "#92400E", "bg_color": "#FEF3C7"})

    headers = ["Test ID", "Module", "Test Case", "Duration (s)", "Status", "Details"]
    widths = [10, 30, 52, 14, 12, 55]
    for col, (h, w) in enumerate(zip(headers, widths)):
        ws.write_string(0, col, h, fmt_hdr)
        ws.set_column(col, col, w)

    for idx, tc in enumerate(cases, start=1):
        failure = tc.find("failure")
        error = tc.find("error")
        skipped = tc.find("skipped")
        if failure is not None or error is not None:
            node = failure if failure is not None else error
            status_text, fmt_s = "Failed", fmt_fail
            details = (node.attrib.get("message") or node.text or "")[:500]
        elif skipped is not None:
            status_text, fmt_s = "Skipped", fmt_skip
            details = (skipped.attrib.get("message") or "")[:500]
        else:
            status_text, fmt_s = "Passed", fmt_pass
            details = "Assertion passed in automated CI run"
        ws.write_string(idx, 0, f"BE-{idx:03d}", fmt_body)
        ws.write_string(idx, 1, tc.attrib.get("classname", ""), fmt_body)
        ws.write_string(idx, 2, tc.attrib.get("name", ""), fmt_body)
        ws.write_string(idx, 3, tc.attrib.get("time", "0"), fmt_body)
        ws.write_string(idx, 4, status_text, fmt_s)
        ws.write_string(idx, 5, details, fmt_body)

    if cases:
        ws.autofilter(0, 0, len(cases), len(headers) - 1)
    wb.close()
    return len(cases)


def write_suite_summary(key: str, junit_path: Path, results_path: Path, extra_notes: list[str], xlsx_out: Path | None = None) -> None:
    meta = next(s for s in SUITES if s["key"] == key)
    total, passed, failed, skipped, elapsed = _parse_junit(junit_path)
    if key == "backend" and xlsx_out is not None:
        case_total = export_junit_to_excel(junit_path, xlsx_out)
        case_passed, case_failed = passed, failed
    else:
        case_total, case_passed, case_failed, _ = _read_case_counts(results_path, meta["prefix"])
    outcome = "success" if failed == 0 and total > 0 else "failure"
    badge = _status_badge(outcome, failed, total)

    lines = [
        f"## {meta['title']}",
        "",
        f"- **Status:** {badge}",
        f"- **Pytest Tests:** {passed}/{total} Passed" + (f" ({skipped} skipped)" if skipped else "") + f" in `{elapsed:.1f}s`",
    ]
    if meta["workbook"]:
        lines.append(
            f"- **Excel Portfolio:** `{meta['workbook']}` ({case_passed}/{case_total} cases passed"
            + (f", {case_failed} failed" if case_failed else "")
            + ")"
        )
    for note in extra_notes:
        lines.append(f"- {note}")
    lines.append(f"- **Download Excel:** Scroll to **Artifacts** below and click **`{meta['artifact']}`**")
    _append_summary("\n".join(lines))


def write_master_summary(reports_dir: Path) -> None:
    merged_statuses: dict[str, str] = {}
    rows: list[str] = []
    grand_tests = grand_passed = grand_failed = 0
    grand_cases = grand_cases_passed = 0
    any_failure = False

    for meta in SUITES:
        job_result = os.environ.get(meta["job_env"], "unknown").lower()
        junit_path = reports_dir / f"{meta['key']}-junit.xml"
        results_path = reports_dir / f"{meta['key']}-results.json"
        total, passed, failed, _skipped, elapsed = _parse_junit(junit_path)
        c_total, c_passed, _c_failed, c_map = _read_case_counts(results_path, meta["prefix"])
        merged_statuses.update(c_map)

        grand_tests += total
        grand_passed += passed
        grand_failed += failed
        grand_cases += c_total
        grand_cases_passed += c_passed

        if job_result != "success" or failed > 0:
            any_failure = True

        badge = _status_badge(job_result, failed, total)
        case_col = f"{c_passed}/{c_total} cases" if meta["prefix"] else f"{passed}/{total} tests"
        rows.append(
            f"| {meta['label']} | {badge} | {passed}/{total} (`{elapsed:.1f}s`) | {case_col} | `{meta['artifact']}` |"
        )

    if merged_statuses:
        import qa_excel_updater

        out_json = ROOT / "tests" / "qa_execution_results.json"
        payload = {
            "exitstatus": 1 if any_failure else 0,
            "executed_count": len(merged_statuses),
            "passed_count": sum(1 for v in merged_statuses.values() if v == "Passed"),
            "failed_count": sum(1 for v in merged_statuses.values() if v == "Failed"),
            "failures": {},
            "case_statuses": dict(sorted(merged_statuses.items())),
        }
        out_json.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        excel_counts = qa_excel_updater.apply_execution_results(merged_statuses)
    else:
        excel_counts = {"Passed": 0, "Failed": 0, "Not Executed": 0}

    overall_badge = "❌ FAILED" if any_failure else "✅ ALL SUITES PASSED"
    summary_lines = [
        "# 🏆 Master Execution Summary — AI Smart Vision",
        "",
        f"**Overall Status:** {overall_badge}",
        "",
        "| Suite | Status | Pytest | Excel Cases | Artifact |",
        "| --- | --- | --- | --- | --- |",
        *rows,
        f"| **Total** | **{overall_badge}** | **{grand_passed}/{grand_tests}** | **{grand_cases_passed}/{grand_cases}** | `ai-smart-vision-master-workbooks` |",
        "",
        f"- **Master Workbook Sync (`AI_Smart_Vision_Test_Cases.xlsx`):** Passed `{excel_counts['Passed']}` · Failed `{excel_counts['Failed']}` · Not Executed `{excel_counts['Not Executed']}`",
        "- **Download All Excel Sheets:** Scroll to the **Artifacts** section at the bottom of this run and click **`ai-smart-vision-master-workbooks`** (all 6 Excel sheets + merged results in one ZIP).",
    ]
    _append_summary("\n".join(summary_lines))

    if any_failure:
        raise SystemExit(1)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["suite", "master"], required=True)
    parser.add_argument("--suite", choices=[s["key"] for s in SUITES])
    parser.add_argument("--junit", type=Path)
    parser.add_argument("--results", type=Path)
    parser.add_argument("--reports-dir", type=Path, default=ROOT / "reports")
    parser.add_argument("--xlsx-out", type=Path)
    parser.add_argument("--note", action="append", default=[])
    args = parser.parse_args()

    if args.mode == "suite":
        if not args.suite or not args.junit:
            parser.error("--suite and --junit are required for --mode suite")
        write_suite_summary(args.suite, args.junit, args.results or Path(), args.note, args.xlsx_out)
    else:
        write_master_summary(args.reports_dir)


if __name__ == "__main__":
    main()
