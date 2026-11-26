"""Builds NMB-RSI_audit_<WHO>.xlsx from human_<WHO>.csv (WHO from the command line, default FGZ), using that
reviewer's calibration workbook as the template
(same Instructions text and criteria, yellow Decision dropdown). Needs openpyxl, so it is kept here rather than in
scripts/ (standard library only). Run from the repo root; recalculated afterwards with LibreOffice."""
import csv, copy, sys
import openpyxl
from openpyxl.worksheet.datavalidation import DataValidation

WHO = sys.argv[1] if len(sys.argv) > 1 else "FGZ"
TEMPLATE = "screening/calibration/NMB-RSI_calibration_%s.xlsx" % WHO
FORM = "screening/audit-2026-10-05/human_%s.csv" % WHO
OUT = "screening/audit-2026-10-05/NMB-RSI_audit_%s.xlsx" % WHO
rows = list(csv.DictReader(open(FORM, encoding="utf-8")))
n = len(rows)

wb = openpyxl.load_workbook(TEMPLATE)
ins = wb["Instructions"]
ins["A1"] = "NMB-RSI living review: title/abstract audit of automated exclusions (check b, 2026-10-05)"
ins["B4"] = "%d (sheet 'Screening'), in random order" % n
ins["B5"] = '=COUNTA(Screening!C2:C%d)&" of %d"' % (n + 1, n)
ins["B8"] = ("Screen every record on its title and abstract alone. These records come from the full screening "
             "(PubMed, Embase, ClinicalTrials.gov and WHO ICTRP) and are a random sample for the human audit (protocol check b). They are in random "
             "order, and the sheet does not say why each one is here or what the models decided.")
ins["B10"] = ("Exclude only when the record clearly fails a criterion below. If it meets, or may well meet, every "
              "criterion: include. If the title and abstract do not say enough to tell: unsure. Here, include or unsure "
              "marks a record the screening should not have dropped; it is investigated.")
ins["B11"] = ("No abstract: judge on the title and lean towards include or unsure. 'pubmed' in Abstract source means "
              "the abstract was retrieved from PubMed. Registry records (Journal 'clinicaltrials.gov' or "
              "'WHO ICTRP: ...') are judged like any other record; an ICTRP record's abstract is built from the "
              "registry's own fields.")

ws = wb["Screening"]
style_row = [copy.copy(ws.cell(row=2, column=c)._style) for c in range(1, 12)]
ws.delete_rows(2, ws.max_row - 1)
cols = ["order", "record_id", "decision", "note", "title", "year", "journal", "pub_type", "abstract", "other_titles", "abstract_source"]
for i, r in enumerate(rows, 2):
    for c, key in enumerate(cols, 1):
        cell = ws.cell(row=i, column=c)
        cell._style = copy.copy(style_row[c - 1])
        value = r[key]
        cell.value = int(value) if key == "order" else value  # year and everything else stay text
ws.data_validations.dataValidation = []
dv = DataValidation(type="list", formula1='"include,exclude,unsure"', allow_blank=True)
dv.add("C2:C%d" % (n + 1))
ws.add_data_validation(dv)
ws.auto_filter.ref = "A1:K%d" % (n + 1)
wb.save(OUT)
print("wrote", OUT, n, "records")
