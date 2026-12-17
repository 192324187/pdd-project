"""Validate all 5 AI Smart Vision test-case Excel workbooks in CI."""

from pathlib import Path
import zipfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}

EXPECTED_WORKBOOKS = {
    "AI_Smart_Vision_Test_Cases.xlsx": {
        "Summary": 6,
        "All_Test_Cases": 1200,
        "Appium_Mobile": 300,
        "Load_Performance": 300,
        "Selenium_Web": 300,
        "UI_UX_Accessibility": 300,
    },
    "AI_Smart_Vision_Appium_Test_Cases.xlsx": {"Appium_Mobile": 300},
    "AI_Smart_Vision_Load_Test_Cases.xlsx": {"Load_Performance": 300},
    "AI_Smart_Vision_Selenium_Test_Cases.xlsx": {"Selenium_Web": 300},
    "AI_Smart_Vision_UI_UX_Test_Cases.xlsx": {"UI_UX_Accessibility": 300},
}


def validate_workbook(xlsx_path: Path, expected_sheets: dict[str, int]) -> None:
    if not xlsx_path.is_file():
        raise FileNotFoundError(f"Missing workbook: {xlsx_path}")

    with zipfile.ZipFile(xlsx_path) as zf:
        for member in zf.namelist():
            if member.endswith((".xml", ".rels")):
                ET.fromstring(zf.read(member))

        strings: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            ss_root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            strings = [
                "".join(t.text or "" for t in si.findall(".//m:t", NS))
                for si in ss_root.findall("m:si", NS)
            ]

        wb_root = ET.fromstring(zf.read("xl/workbook.xml"))
        sheet_names = [s.attrib["name"] for s in wb_root.findall(".//m:sheet", NS)]
        if sheet_names != list(expected_sheets.keys()):
            raise AssertionError(
                f"{xlsx_path.name}: expected sheets {list(expected_sheets.keys())}, got {sheet_names}"
            )

        for idx, (sheet_name, expected_count) in enumerate(expected_sheets.items(), start=1):
            sh_root = ET.fromstring(zf.read(f"xl/worksheets/sheet{idx}.xml"))
            rows = []
            for row_el in sh_root.findall(".//m:sheetData/m:row", NS):
                row_vals = []
                for cell in row_el.findall("m:c", NS):
                    ctype = cell.attrib.get("t")
                    if ctype == "inlineStr":
                        row_vals.append("".join(t.text or "" for t in cell.findall(".//m:t", NS)))
                        continue
                    v = cell.find("m:v", NS)
                    if v is None or v.text is None:
                        row_vals.append("")
                    elif ctype == "s":
                        row_vals.append(strings[int(v.text)])
                    else:
                        row_vals.append(v.text)
                rows.append(row_vals)

            data_rows = rows[1:]
            if len(data_rows) != expected_count:
                raise AssertionError(
                    f"{xlsx_path.name} -> {sheet_name}: expected {expected_count} rows, got {len(data_rows)}"
                )

            unique_ids = {r[0] for r in data_rows}
            if len(unique_ids) != expected_count:
                raise AssertionError(
                    f"{xlsx_path.name} -> {sheet_name}: expected {expected_count} unique IDs, got {len(unique_ids)}"
                )

            print(f"[OK] {xlsx_path.name} | {sheet_name}: {len(data_rows)} unique cases")


def main() -> None:
    for filename, expected_sheets in EXPECTED_WORKBOOKS.items():
        validate_workbook(ROOT / filename, expected_sheets)
    print("All 5 test-case Excel workbooks verified successfully.")


if __name__ == "__main__":
    main()
