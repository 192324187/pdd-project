"""Synchronize real pytest execution outcomes into the 5 AI Smart Vision Excel workbooks."""

from __future__ import annotations

import json
from pathlib import Path
import re
import zipfile
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
NS_MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
NS = {"m": NS_MAIN}

WORKBOOKS = [
    "AI_Smart_Vision_Test_Cases.xlsx",
    "AI_Smart_Vision_Appium_Test_Cases.xlsx",
    "AI_Smart_Vision_Load_Test_Cases.xlsx",
    "AI_Smart_Vision_Selenium_Test_Cases.xlsx",
    "AI_Smart_Vision_UI_UX_Test_Cases.xlsx",
]


def _read_workbook_sheets(xlsx_path: Path) -> tuple[list[str], list[list[list[str]]], dict[int, list[int]]]:
    with zipfile.ZipFile(xlsx_path) as zf:
        ss_root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
        strings = [
            "".join(t.text or "" for t in si.findall(".//m:t", NS))
            for si in ss_root.findall("m:si", NS)
        ]
        wb_root = ET.fromstring(zf.read("xl/workbook.xml"))
        sheet_names = [s.attrib["name"] for s in wb_root.findall(".//m:sheet", NS)]
        all_rows: list[list[list[str]]] = []
        col_widths: dict[int, list[int]] = {}
        for idx in range(1, len(sheet_names) + 1):
            sh_root = ET.fromstring(zf.read(f"xl/worksheets/sheet{idx}.xml"))
            widths = [int(float(c.attrib.get("width", "18"))) for c in sh_root.findall(".//m:col", NS)]
            col_widths[idx - 1] = widths
            rows: list[list[str]] = []
            for row_el in sh_root.findall(".//m:sheetData/m:row", NS):
                row_vals = []
                for cell in row_el.findall("m:c", NS):
                    v = cell.find("m:v", NS)
                    if v is None or v.text is None:
                        row_vals.append("")
                    elif cell.attrib.get("t") == "s":
                        row_vals.append(strings[int(v.text)])
                    else:
                        row_vals.append(v.text)
                rows.append(row_vals)
            all_rows.append(rows)
        return sheet_names, all_rows, col_widths


def _col_letter(idx: int) -> str:
    res = ""
    while idx > 0:
        idx, rem = divmod(idx - 1, 26)
        res = chr(65 + rem) + res
    return res


def _write_workbook(xlsx_path: Path, sheet_names: list[str], all_rows: list[list[list[str]]], col_widths: dict[int, list[int]]) -> None:
    shared_strings: list[str] = []
    ss_map: dict[str, int] = {}

    def get_ss_idx(val: str) -> int:
        s = str(val)
        if s not in ss_map:
            ss_map[s] = len(shared_strings)
            shared_strings.append(s)
        return ss_map[s]

    for rows in all_rows:
        for row in rows:
            for cell in row:
                get_ss_idx(cell)

    styles_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <fonts count="3">
    <font><sz val="11"/><color rgb="FF111827"/><name val="Calibri"/></font>
    <font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>
    <font><b/><sz val="11"/><color rgb="FF071426"/><name val="Calibri"/></font>
  </fonts>
  <fills count="4">
    <fill><patternFill patternType="none"/></fill>
    <fill><patternFill patternType="gray125"/></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FF0B1D33"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFF1F5F9"/></patternFill></fill>
  </fills>
  <borders count="2">
    <border><left/><right/><top/><bottom/><diagonal/></border>
    <border>
      <left style="thin"><color rgb="FFCBD5E1"/></left>
      <right style="thin"><color rgb="FFCBD5E1"/></right>
      <top style="thin"><color rgb="FFCBD5E1"/></top>
      <bottom style="thin"><color rgb="FFCBD5E1"/></bottom>
    </border>
  </borders>
  <cellStyleXfs count="1">
    <xf numFmtId="0" fontId="0" fillId="0" borderId="0"/>
  </cellStyleXfs>
  <cellXfs count="4">
    <xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyBorder="1" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf>
    <xf numFmtId="0" fontId="1" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="left" vertical="center" wrapText="1"/></xf>
    <xf numFmtId="0" fontId="0" fillId="3" borderId="1" xfId="0" applyFill="1" applyBorder="1" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf>
    <xf numFmtId="0" fontId="2" fillId="0" borderId="1" xfId="0" applyFont="1" applyBorder="1" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf>
  </cellXfs>
  <cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>
</styleSheet>"""

    content_types = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.relationships+xml"/>',
        '<Default Extension="xml" ContentType="application/xml"/>',
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>',
        '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>',
        '<Override PartName="/xl/sharedStrings.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml"/>',
    ]
    for i in range(1, len(sheet_names) + 1):
        content_types.append(
            f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        )
    content_types.append("</Types>")

    rels_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>
</Relationships>"""

    wb_sheets_xml = []
    wb_rels_xml = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">',
    ]
    for i, name in enumerate(sheet_names, start=1):
        wb_sheets_xml.append(f'<sheet name="{escape(name)}" sheetId="{i}" r:id="rId{i}"/>')
        wb_rels_xml.append(
            f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>'
        )
    wb_rels_xml.append(
        f'<Relationship Id="rId{len(sheet_names)+1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
    )
    wb_rels_xml.append(
        f'<Relationship Id="rId{len(sheet_names)+2}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/sharedStrings" Target="sharedStrings.xml"/>'
    )
    wb_rels_xml.append("</Relationships>")

    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        "<sheets>" + "".join(wb_sheets_xml) + "</sheets></workbook>"
    )

    ss_items = "".join(f'<si><t xml:space="preserve">{escape(s)}</t></si>' for s in shared_strings)
    shared_strings_xml = (
        f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" count="{len(shared_strings)}" uniqueCount="{len(shared_strings)}">'
        f"{ss_items}</sst>"
    )

    with zipfile.ZipFile(xlsx_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", "\n".join(content_types))
        zf.writestr("_rels/.rels", rels_xml)
        zf.writestr("xl/workbook.xml", workbook_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", "\n".join(wb_rels_xml))
        zf.writestr("xl/styles.xml", styles_xml)
        zf.writestr("xl/sharedStrings.xml", shared_strings_xml)

        for idx, rows in enumerate(all_rows, start=1):
            widths = col_widths.get(idx - 1) or [20] * len(rows[0])
            cols_xml = "".join(
                f'<col min="{c_i}" max="{c_i}" width="{w}" customWidth="1"/>'
                for c_i, w in enumerate(widths, start=1)
            )
            max_col = _col_letter(len(rows[0]))
            max_row = len(rows)
            sheet_rows = []
            for r_i, row in enumerate(rows, start=1):
                ht = ' ht="28" customHeight="1"' if r_i == 1 else ""
                cells_xml = []
                for c_i, val in enumerate(row, start=1):
                    ref = f"{_col_letter(c_i)}{r_i}"
                    style = "1" if r_i == 1 else ("3" if c_i == 1 else ("2" if r_i % 2 == 0 else "0"))
                    cells_xml.append(f'<c r="{ref}" t="s" s="{style}"><v>{get_ss_idx(val)}</v></c>')
                sheet_rows.append(f'<row r="{r_i}"{ht}>{"".join(cells_xml)}</row>')

            tab_attr = ' tabSelected="1"' if idx == 1 else ""
            sheet_xml = (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                f'<sheetViews><sheetView{tab_attr} workbookViewId="0">'
                '<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/>'
                '</sheetView></sheetViews>'
                f'<cols>{cols_xml}</cols>'
                f'<sheetData>{"".join(sheet_rows)}</sheetData>'
                f'<autoFilter ref="A1:{max_col}{max_row}"/>'
                "</worksheet>"
            )
            zf.writestr(f"xl/worksheets/sheet{idx}.xml", sheet_xml)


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
                if sheet_names[s_idx] != "All_Test_Cases" and name != "AI_Smart_Vision_Test_Cases.xlsx":
                    pass
                if name == "AI_Smart_Vision_Test_Cases.xlsx" and sheet_names[s_idx] == "All_Test_Cases" and tid not in counted_ids:
                    counted_ids.add(tid)
                    st = row[status_col]
                    if st.startswith("Passed"):
                        counts["Passed"] += 1
                    elif st.startswith("Failed"):
                        counts["Failed"] += 1
                    else:
                        counts["Not Executed"] += 1
        _write_workbook(path, sheet_names, all_rows, col_widths)
    return counts


if __name__ == "__main__":
    report_path = ROOT / "tests" / "qa_execution_results.json"
    if report_path.is_file():
        data = json.loads(report_path.read_text(encoding="utf-8"))
        summary = apply_execution_results(data.get("case_statuses", {}))
        print("UPDATED_WORKBOOK_STATUSES:", summary)
