"""Synchronize real pytest execution outcomes into the 5 AI Smart Vision Excel workbooks via XlsxWriter."""

from __future__ import annotations

import json
from pathlib import Path
import re

import openpyxl
from openpyxl.utils import get_column_letter
import xlsxwriter

ROOT = Path(__file__).resolve().parents[1]

WORKBOOKS = [
    "AI_Smart_Vision_Test_Cases.xlsx",
    "AI_Smart_Vision_Appium_Test_Cases.xlsx",
    "AI_Smart_Vision_Load_Test_Cases.xlsx",
    "AI_Smart_Vision_Selenium_Test_Cases.xlsx",
    "AI_Smart_Vision_UI_UX_Test_Cases.xlsx",
]


def _read_workbook_sheets(xlsx_path: Path) -> tuple[list[str], list[list[list[str]]], dict[int, list[int]]]:
    wb = openpyxl.load_workbook(xlsx_path, data_only=True)
    sheet_names = list(wb.sheetnames)
    all_rows: list[list[list[str]]] = []
    col_widths: dict[int, list[int]] = {}
    for idx, name in enumerate(sheet_names):
        ws = wb[name]
        rows = [[("" if v is None else str(v)) for v in row] for row in ws.iter_rows(values_only=True)]
        all_rows.append(rows)
        max_cols = len(rows[0]) if rows else 0
        col_widths[idx] = [
            int(ws.column_dimensions[get_column_letter(c_i)].width or 20)
            for c_i in range(1, max_cols + 1)
        ]
    wb.close()
    return sheet_names, all_rows, col_widths


def _write_workbook_xlsxwriter(
    xlsx_path: Path,
    sheet_names: list[str],
    all_rows: list[list[list[str]]],
    col_widths: dict[int, list[int]],
) -> None:
    wb = xlsxwriter.Workbook(str(xlsx_path), {"strings_to_formulas": False, "strings_to_urls": False})
    wb.set_properties({
        "title": "AI Smart Vision QA Test Suites",
        "author": "AI Smart Vision QA",
    })

    base_props = {"font_name": "Calibri", "font_size": 11, "border": 1, "border_color": "#CBD5E1"}
    fmt_header = wb.add_format({
        **base_props, "bold": True, "font_color": "#FFFFFF", "bg_color": "#0B1D33",
        "align": "left", "valign": "vcenter", "text_wrap": True,
    })
    fmt_body = wb.add_format({**base_props, "font_color": "#111827", "valign": "top", "text_wrap": True})
    fmt_zebra = wb.add_format({**base_props, "font_color": "#111827", "bg_color": "#F1F5F9", "valign": "top", "text_wrap": True})
    fmt_id = wb.add_format({**base_props, "bold": True, "font_color": "#071426", "valign": "top", "text_wrap": True})
    fmt_id_zebra = wb.add_format({**base_props, "bold": True, "font_color": "#071426", "bg_color": "#F1F5F9", "valign": "top", "text_wrap": True})
    fmt_passed = wb.add_format({**base_props, "bold": True, "font_color": "#166534", "bg_color": "#DCFCE7", "valign": "top", "text_wrap": True})
    fmt_failed = wb.add_format({**base_props, "bold": True, "font_color": "#991B1B", "bg_color": "#FEE2E2", "valign": "top", "text_wrap": True})

    for idx, (name, rows) in enumerate(zip(sheet_names, all_rows)):
        ws = wb.add_worksheet(name)
        ws.freeze_panes(1, 0)
        if not rows:
            continue

        status_col = rows[0].index("Status") if "Status" in rows[0] else -1
        widths = col_widths.get(idx) or [20] * len(rows[0])
        for c_i, w in enumerate(widths):
            ws.set_column(c_i, c_i, max(10, w))

        for r_i, row in enumerate(rows):
            if r_i == 0:
                ws.set_row(r_i, 28)
            is_zebra = (r_i % 2 == 1)  # 0-based r_i=1 is Excel row 2
            for c_i, val in enumerate(row):
                text = "" if val is None else str(val)
                if r_i == 0:
                    fmt = fmt_header
                elif c_i == status_col and text == "Passed":
                    fmt = fmt_passed
                elif c_i == status_col and text == "Failed":
                    fmt = fmt_failed
                elif c_i == 0:
                    fmt = fmt_id_zebra if is_zebra else fmt_id
                else:
                    fmt = fmt_zebra if is_zebra else fmt_body
                ws.write_string(r_i, c_i, text, fmt)

        ws.autofilter(0, 0, len(rows) - 1, len(rows[0]) - 1)

    wb.close()


def apply_execution_results(results_by_id: dict[str, str]) -> dict[str, int]:
    """Update Status column in all 5 Excel workbooks for executed Test IDs only."""
    counts = {"Passed": 0, "Failed": 0, "Not Executed": 0}
    counted_ids: set[str] = set()
    id_re = re.compile(r"^(APP|LOAD|SEL|UX)-\d{3}$")

    for name in WORKBOOKS:
        path = ROOT / name
        if not path.is_file():
            continue
        sheet_names, all_rows, col_widths = _read_workbook_sheets(path)
        for s_idx, rows in enumerate(all_rows):
            if not rows:
                continue
            header = rows[0]
            if "Status" not in header or "Test ID" not in header:
                continue
            status_col = header.index("Status")
            for row in rows[1:]:
                tid = row[0] if row else ""
                if not id_re.match(tid):
                    continue
                if tid in results_by_id:
                    row[status_col] = results_by_id[tid]
                if name == "AI_Smart_Vision_Test_Cases.xlsx" and sheet_names[s_idx] == "All_Test_Cases" and tid not in counted_ids:
                    counted_ids.add(tid)
                    st = row[status_col]
                    if st.startswith("Passed"):
                        counts["Passed"] += 1
                    elif st.startswith("Failed"):
                        counts["Failed"] += 1
                    else:
                        counts["Not Executed"] += 1
        _write_workbook_xlsxwriter(path, sheet_names, all_rows, col_widths)
    return counts


if __name__ == "__main__":
    report_path = ROOT / "tests" / "qa_execution_results.json"
    data = json.loads(report_path.read_text(encoding="utf-8")) if report_path.is_file() else {}
    summary = apply_execution_results(data.get("case_statuses", {}))
    print("UPDATED_WORKBOOK_STATUSES:", summary)
