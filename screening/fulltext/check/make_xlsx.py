"""Builds NMB-RSI_fulltext_check.xlsx from a run's decisions.csv (default screening/runs/ft-v2): the human check of every full-text
decision (protocol: "a human reviewer (FGZ or SF) checks every full-text decision"). Not blind: the reviewer verifies
the automated decision against the report. Needs openpyxl, so it lives here rather than in scripts/ (standard library
only). Run from the repo root: python3 screening/fulltext/check/make_xlsx.py [decisions.csv]
"""
import csv

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

import sys

DECISIONS = sys.argv[1] if len(sys.argv) > 1 else "screening/runs/ft-v2/decisions.csv"
OUT = "screening/fulltext/check/NMB-RSI_fulltext_check.xlsx"
CRITERIA = ["report_type", "design", "population_setting", "comparison", "outcomes"]
COLUMNS = [("#", 5), ("Record", 18), ("Study", 16), ("First author", 16), ("Year", 6), ("Kind", 12), ("File", 28),
           ("Automated decision", 11), ("Stratum", 8), ("Fails", 14), ("Source", 10), ("Readers", 30),
           ("Reason", 45)] + [(c, 45) for c in CRITERIA] + [("Flags", 14), ("Trial ids", 18),
                                                            ("YOUR DECISION", 12), ("Exclusion reason", 16),
                                                            ("YOUR STRATUM", 10), ("EMERGENCY SURGERY", 11),
                                                            ("Note", 30)]
PREFILLED = {"PM38019685": ("exclude", "outcomes", "FGZ, 2026-10-05, after reading the full report (retrieval.csv)")}
HUMAN = range(21, 26)

rows = list(csv.DictReader(open(DECISIONS, encoding="utf-8")))
rows.sort(key=lambda r: (r["study_group"], r["kind"] != "article", r["record_id"]))

wb = openpyxl.Workbook()
ins = wb.active
ins.title = "Instructions"
text = [
    ("NMB-RSI living review: full-text check (protocol v1.1)", ""),
    ("Reviewer", "FGZ or SF (write your initials here)"),
    ("Reports", "%d (sheet 'Check'), grouped by study" % len(rows)),
    ("Done", '=COUNTA(Check!U2:U%d)&" of %d"' % (len(rows) + 1, len(rows))),
    ("What to do", "For every report, read the automated decision and the quoted criteria, check them against the "
                   "report (file in papers/), and enter YOUR DECISION. Your decision is final."),
    ("Decisions", "include: meets every criterion. exclude: fails one (pick the first failed criterion in "
                  "'Exclusion reason', in the order report_type, design, population_setting, comparison, outcomes). "
                  "awaiting: full text not yet available. collated: a conference abstract counted with its full "
                  "report."),
    ("Quotes", "Each criterion shows status, page and an automatic check of the quote against the text: [verified] "
               "(found exactly), [wrong_page] (found exactly on another page), [near] (most words found in order but "
               "not exactly: often a running header or a lost ligature, but it can hide a changed word, so check "
               "it), [not_found] (paraphrased or invented) or [no_quote]."),
    ("Source", "readers: both readers agreed (decision, stratum, reason and, for includes, flags) and their deciding "
               "quotes were found exactly. adjudicator: Claude decided after a disagreement, an unsure answer or a "
               "deciding quote not found exactly. rule: decided without a reader (conference abstracts, "
               "interlibrary loans)."),
    ("Stratum", "YOUR STRATUM (rct or nrs) and EMERGENCY SURGERY (yes: rapid sequence induction for emergency or "
                "urgent surgery, sensitivity analysis only) are prefilled from the automated decision; correct them "
                "if needed. Both are required for every include."),
    ("Strata", "rct: randomised trial (all outcomes). nrs: comparative non-randomised study (serious harms only). "
               "Randomised trials that pass go on to INSPECT-SR before extraction."),
    ("Prefilled", "Ramsey 2023 (PM38019685) carries FGZ's decision recorded on 2026-10-05; change it if needed."),
]
for i, (a, b) in enumerate(text, 1):
    ins.cell(i, 1, a).font = Font(bold=True)
    ins.cell(i, 2, b).alignment = Alignment(wrap_text=True, vertical="top")
ins.column_dimensions["A"].width = 14
ins.column_dimensions["B"].width = 110

ws = wb.create_sheet("Check")
for j, (name, width) in enumerate(COLUMNS, 1):
    cell = ws.cell(1, j, name)
    cell.font = Font(bold=True)
    ws.column_dimensions[openpyxl.utils.get_column_letter(j)].width = width
yellow = PatternFill("solid", fgColor="FFF2A8")
for i, r in enumerate(rows, 2):
    values = [i - 1, r["record_id"], r["study_group"], r["first_author"], r["year"], r["kind"], r["file"],
              r["decision"], r["stratum"], r["fails"], r["source"], r["readers"], r["reason"]]
    values += [r.get(c, "") for c in CRITERIA] + [r.get("flags", ""), r.get("trial_ids", "")]
    decided, reason_, note = PREFILLED.get(r["record_id"], ("", "", ""))
    stratum = r["stratum"] if r["stratum"] in ("rct", "nrs") else ""
    surgery = ("yes" if "emergency_surgery" in r.get("flags", "") else "no") if stratum else ""
    values += [decided, reason_, stratum, surgery, note]
    for j, value in enumerate(values, 1):
        cell = ws.cell(i, j, value)
        cell.alignment = Alignment(wrap_text=True, vertical="top")
    for j in HUMAN:
        ws.cell(i, j).fill = yellow
decision = DataValidation(type="list", formula1='"include,exclude,awaiting,collated"', allow_blank=True)
reason = DataValidation(type="list", formula1='"%s"' % ",".join(CRITERIA), allow_blank=True)
stratum_list = DataValidation(type="list", formula1='"rct,nrs"', allow_blank=True)
yes_no = DataValidation(type="list", formula1='"yes,no"', allow_blank=True)
for validation, column in ((decision, "U"), (reason, "V"), (stratum_list, "W"), (yes_no, "X")):
    ws.add_data_validation(validation)
    validation.add("%s2:%s%d" % (column, column, len(rows) + 1))
ws.freeze_panes = "C2"
wb.save(OUT)
print("wrote", OUT, len(rows), "rows")
