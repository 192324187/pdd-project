"""Synchronize real pytest execution outcomes into the 5 AI Smart Vision Excel workbooks via openpyxl."""

from __future__ import annotations

import json
from pathlib import Path
import re

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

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


def _write_workbook_openpyxl(
    xlsx_path: Path,
    sheet_names: list[str],
    all_rows: list[list[list[str]]],
    col_widths: dict[int, list[int]],
) -> None:
    wb = openpyxl.Workbook()
    default_ws = wb.active

    header_fill = PatternFill(start_color="0B1D33", end_color="0B1D33", fill_type="solid")
    zebra_fill = PatternFill(start_color="F1F5F9", end_color="F1F5F9", fill_type="solid")
    passed_fill = PatternFill(start_color="DCFCE7", end_color="DCFCE7", fill_type="solid")
    failed_fill = PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid")

    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    id_font = Font(name="Calibri", size=11, bold=True, color="071426")
    body_font = Font(name="Calibri", size=11, color="111827")
    passed_font = Font(name="Calibri", size=11, bold=True, color="166534")
    failed_font = Font(name="Calibri", size=11, bold=True, color="991B1B")

    thin = Side(style="thin", color="CBD5E1")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    header_align = Alignment(horizontal="left", vertical="center", wrap_text=True)
    body_align = Alignment(vertical="top", wrap_text=True)

    for idx, (name, rows) in enumerate(zip(sheet_names, all_rows)):
        ws = default_ws if idx == 0 else wb.create_sheet(title=name)
        ws.title = name
        ws.views.sheetView[0].showGridLines = True
        ws.freeze_panes = "A2"

        if not rows:
            continue

        status_col_idx = rows[0].index("Status") + 1 if "Status" in rows[0] else None

        for r_i, row in enumerate(rows, start=1):
            ws.append(row)
            if r_i == 1:
                ws.row_dimensions[r_i].height = 28
            for c_i, val in enumerate(row, start=1):
                cell = ws.cell(row=r_i, column=c_i)
                cell.border = border
                if r_i == 1:
                    cell.font = header_font
                    cell.fill = header_fill
                    cell.alignment = header_align
                else:
                    cell.alignment = body_align
                    if status_col_idx and c_i == status_col_idx and str(val) == "Passed":
                        cell.font = passed_font
                        cell.fill = passed_fill
                    elif status_col_idx and c_i == status_col_idx and str(val) == "Failed":
                        cell.font = failed_font
                        cell.fill = failed_fill
                    else:
                        cell.font = id_font if c_i == 1 else body_font
                        if r_i % 2 == 0:
                            cell.fill = zebra_fill

        widths = col_widths.get(idx) or [20] * len(rows[0])
        for c_i, w in enumerate(widths, start=1):
            ws.column_dimensions[get_column_letter(c_i)].width = max(10, w)

        ws.auto_filter.ref = f"A1:{get_column_letter(len(rows[0]))}{len(rows)}"

    wb.save(xlsx_path)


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
        _write_workbook_openpyxl(path, sheet_names, all_rows, col_widths)
    return counts


if __name__ == "__main__":
    report_path = ROOT / "tests" / "qa_execution_results.json"
    data = json.loads(report_path.read_text(encoding="utf-8")) if report_path.is_file() else {}
    summary = apply_execution_results(data.get("case_statuses", {}))
    print("UPDATED_WORKBOOK_STATUSES:", summary)
