"""SF's extraction verification workbook (protocol v1.1, Data collection process: SF verifies every number).

Plan docs/superpowers/plans/2026-10-11-extraction.md, Task 7. One tab per study: every extracted value and every
outcome's status, with the document, page and quote it comes from. SF checks each row against its source file:
correct, wrong (and the right value), or not in source. The Missed tab takes values the extraction left out; the
Reader notes tab shows the readers' notes (as A and B). Needs openpyxl, so it lives here rather than in scripts/
(standard library only); scripts/extract_check.py imports the result.
Run from the repo root: python3 screening/extraction/make_xlsx.py verify --studies a,b --out <name>.xlsx
"""
import argparse
import csv
import json
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "screening" / "extraction"
VERIFY_COLUMNS = ["Path", "Field", "Value", "Document", "Page", "Where", "Quote", "From", "SF CHECK", "SF VALUE",
                  "SF NOTE"]
MISSED_COLUMNS = ["Study", "Field", "Value", "Document", "Page", "Note"]
NOTES_COLUMNS = ["Study", "Part", "Reader", "Note"]
WIDTHS = [6, 40, 18, 30, 6, 8, 60, 10, 14, 14, 30]
YELLOW = PatternFill("solid", fgColor="FFF2A8")
WRAP = Alignment(wrap_text=True, vertical="top")
README = [
    "Check every row against its source file in papers/ (Document, Page): the PDF for reports, the registry file "
    "(JSON, XML or HTML) for registrations, the Word or PDF file for supplements. Page is the page's position in "
    "the file.",
    "SF CHECK: correct, wrong or not in source. For wrong, put the right value in SF VALUE.",
    "Rows with Where = figure were read from a figure: check them by eye.",
    "A status row of not_reported means the outcome is not reported: if the documents do not report it, mark it "
    "correct, not \"not in source\".",
    "An empty Value from Claude means a reader gave a value that Claude found not reported, or put under the wrong "
    "heading: if so, mark it correct and leave SF VALUE empty. For example, per_protocol rows are empty when the "
    "report gives one set of counts, which goes under itt.",
    "Values the extraction left out go in the Missed tab, one row each.",
    "The Reader notes tab shows what each reader (A, B) noted for a study and part: context, nothing to check.",
]


def label(path):
    return " > ".join(part.replace("_", " ") for part in path.split("/"))


def reader_notes(folder, studies):
    """[study, part, reader, note] rows from final/<study>.json "notes" ({"<model> <part>": text}), each model
    shown as A or B by its place in the record's readers."""
    out = []
    for study in studies:
        path = Path(folder) / "final" / (study + ".json")
        if not path.exists():
            continue
        record = json.loads(path.read_text(encoding="utf-8"))
        readers = list(record.get("readers") or [])[:2]
        rows = []
        for key, note in (record.get("notes") or {}).items():
            name, part = key.split(" ", 1)
            rows.append([study, part, "AB"[readers.index(name)] if name in readers else name, note])
        out += sorted(rows, key=lambda r: (r[1], r[2]))
    return out


def build_verify(path, rows_by_study, notes=None):
    book = openpyxl.Workbook()
    readme = book.active
    readme.title = "Read me"
    for line in README:
        readme.append([line])
    readme.column_dimensions["A"].width = 120
    for study, rows in rows_by_study.items():
        sheet = book.create_sheet(study)
        sheet.append(VERIFY_COLUMNS)
        for cell in sheet[1]:
            cell.font = Font(bold=True)
        check = DataValidation(type="list", formula1='"correct,wrong,not in source"', allow_blank=True)
        sheet.add_data_validation(check)
        for row in rows:
            sheet.append([row["path"], label(row["path"]), row["value"], row["file"], row["page"], row["where"],
                          row["quote"], "Claude" if row["source"] == "adjudicator" else "readers", "", "", ""])
            n = sheet.max_row
            for col in "CG":  # Value and Quote are text: a quote starting with "=" must not become a formula
                sheet["%s%d" % (col, n)].data_type = "s"
            check.add("I%d" % n)
            for col in "IJK":
                sheet["%s%d" % (col, n)].fill = YELLOW
            for cell in sheet[n]:
                cell.alignment = WRAP
        for i, width in enumerate(WIDTHS):
            sheet.column_dimensions[chr(65 + i)].width = width
        sheet.freeze_panes = "C2"
    missed = book.create_sheet("Missed")
    missed.append(MISSED_COLUMNS)
    tab = book.create_sheet("Reader notes")
    tab.append(NOTES_COLUMNS)
    for cell in tab[1]:
        cell.font = Font(bold=True)
    for row in notes or []:
        tab.append(list(row))
        tab["D%d" % tab.max_row].data_type = "s"  # a note starting with "=" must not become a formula
        for cell in tab[tab.max_row]:
            cell.alignment = WRAP
    for col, width in zip("ABCD", (14, 16, 8, 100)):
        tab.column_dimensions[col].width = width
    book.save(path)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["verify"])
    parser.add_argument("--studies", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    wanted = args.studies.split(",")
    rows = [r for r in csv.DictReader(open(FOLDER / "extracted.csv", encoding="utf-8")) if r["study"] in wanted]
    missing = sorted(set(wanted) - {r["study"] for r in rows})
    if missing:
        raise SystemExit("no final record for: " + ", ".join(missing))
    build_verify(FOLDER / args.out, {s: [r for r in rows if r["study"] == s] for s in wanted},
                 reader_notes(FOLDER, wanted))
    print("wrote", FOLDER / args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
