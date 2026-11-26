"""Builds the risk-of-bias review workbooks for FGZ and SF (plan docs/superpowers/plans/2026-10-19-rob.md, Task 6):
one tab per study, one row per row of draft.csv (each domain and the overall judgement of each result), showing the
algorithm's default, Claude's draft, the reason (the algorithm's path) and the answers on that path with their quotes.
The reviewer agrees, or changes YOUR JUDGEMENT and gives YOUR REASON. scripts/rob.py import-form reads it back.
Needs openpyxl, so it lives here rather than in scripts/ (as at INSPECT-SR).
Run from the repo root: python3 screening/rob/make_xlsx.py forms --reviewer SF
"""
import argparse
import sys
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import rob  # noqa: E402

FOLDER = ROOT / "screening" / "rob"
YELLOW = PatternFill("solid", fgColor="FFFF00")
GREY = PatternFill("solid", fgColor="D9D9D9")
LIGHT = PatternFill("solid", fgColor="F2F2F2")
WRAP = Alignment(wrap_text=True, vertical="top")
BOLD = Font(name="Calibri", size=10, bold=True)
BODY = Font(name="Calibri", size=10)
WIDTHS = [16, 34, 15, 15, 38, 70, 20, 40]
TOOL_NAMES = {"rob2": "RoB 2 (randomised trial; effect of assignment to intervention)",
              "robins": "ROBINS-I V2 (non-randomised study; intention-to-treat effect, Domain 1 Variant A)"}

INSTRUCTIONS = [
    ("NMB-RSI living review: risk of bias, review of the draft judgements", ""),
    ("Reviewer", "{reviewer}"),
    ("What this is", "Draft risk-of-bias judgements for the 24 trial results (RoB 2) and 17 observational results "
                     "(ROBINS-I V2) in the review. Two language models (GPT-6.1 Sol and DeepSeek V4.1 Flash) answered "
                     "every signalling question independently, with quotes; Claude settled every question on which they "
                     "disagreed against the source documents; the tools' own algorithms then gave the default "
                     "judgements. Protocol v1.1, Risk of bias in individual studies."),
    ("What to do", "One tab per study, one row per domain and per overall judgement of each result. Read the Reason "
                   "(the algorithm's path: the questions it used and their answers) and the Key answers (the same "
                   "answers with document, page and quote). Check them against the documents. If you agree, leave "
                   "YOUR JUDGEMENT as it is. If you disagree, choose another level in YOUR JUDGEMENT and say why in "
                   "YOUR REASON; a changed judgement without a reason cannot be imported."),
    ("Defaults only", "The judgements are the algorithms' defaults. Nobody has applied the tools' 'several domains' "
                      "escalation (RoB 2: several domains with some concerns may make a result High; ROBINS-I V2: "
                      "several Moderate domains may make it Serious, several Serious ones Critical). Apply it in YOUR "
                      "JUDGEMENT on the Overall row if you think it is warranted, with a reason."),
    ("Effect of interest", "Starting rocuronium rather than succinylcholine for intubation, under usual care: the "
                           "effect of assignment (intention to treat). RoB 2 uses the effect of assignment to "
                           "intervention; ROBINS-I V2 uses the intention-to-treat variant (question C4 = No, Domain 1 "
                           "Variant A, baseline confounding only). The confounding factors listed in advance for each "
                           "outcome are on each study's tab."),
    ("Triage (ROBINS-I V2)", "Part B decides whether a result is so likely to be biased that it is Critical without "
                             "assessing the domains (B2 or B3 Y/PY). Those results have only a Triage row and an "
                             "Overall row. If you disagree with a Critical triage, change the Triage row to Proceed "
                             "and say why; the domains are then assessed at the consensus."),
    ("Agreement rule", "The two models' answers counted as the same when they were Y and PY, or N and PN, as both "
                       "tools' algorithms treat them alike."),
    ("Documents", "Each tab lists the study's documents with their labels (D1, D2, ...); quotes cite them by label "
                  "and page (the page's position in the PDF). The reports are the ones used for extraction; CURASMUR "
                  "also has its trial protocol (R1) and statistical analysis plan (R2)."),
    ("Tools", "papers/methods: rob2_guidance_2019-08-22.pdf and rob2_cribsheet_2019-08-22.pdf (RoB 2, 22 August "
              "2019); robins-i-v2_guidance_2025-11-20.pdf (ROBINS-I V2 draft, 20 November 2025). Algorithms: RoB 2 "
              "Figures 1, 2, 4, 5 and 7 (pp. 20, 33, 48, 57, 67) and Table 1 (p. 4); ROBINS-I V2 part B (p. 9), "
              "flowcharts pp. 20, 28, 32, 38, 41, 47 and the overall table p. 49."),
    ("Independent", "Do not discuss the studies with the other reviewers until all workbooks are returned; "
                    "disagreements are then resolved by discussion."),
    ("Return", "Save the workbook as NMB-RSI_rob_{reviewer}_done.xlsx and send it back. Do not rename tabs, move "
               "rows or change the grey columns."),
]


def instructions(ws, reviewer):
    for i, (a, b) in enumerate(INSTRUCTIONS, 1):
        ws.cell(i, 1, a).font = BOLD
        cell = ws.cell(i, 2, b.format(reviewer=reviewer))
        cell.font, cell.alignment = BODY, WRAP
        ws.row_dimensions[i].height = max(15, 13 * (len(cell.value) // 105 + 1))
    ws.column_dimensions["A"].width = 22
    ws.column_dimensions["B"].width = 110


def _height(values):
    lines = 1
    for value, width in zip(values, WIDTHS):
        text = str(value or "")
        lines = max(lines, sum(len(part) // max(width - 2, 1) + 1 for part in text.split("\n")))
    return min(13 * lines + 4, 409)


def study_tab(ws, unit, rows, objects):
    tool = unit["tool"]
    head = ["Study: %s (%s)" % (unit["study"], TOOL_NAMES[tool]),
            "Documents: " + "; ".join("%s %s (%s)" % (d["label"], d["file"], d["kind"]) for d in unit["docs"]),
            "Results assessed:"]
    for r in unit["results"]:
        line = "- %s: %s." % (r["outcome"].replace("_", " "), r["result"])
        if r["definition"]:
            line += " Definition: %s." % r["definition"].rstrip(".")
        if r["time_window"]:
            line += " Time window: %s." % r["time_window"].rstrip(".")
        if r["confounders"]:
            line += " Confounding factors listed in advance: %s." % r["confounders"].rstrip(".")
        head.append(line)
    for i, text in enumerate(head, 1):
        ws.merge_cells(start_row=i, start_column=1, end_row=i, end_column=len(rob.FORM_COLUMNS))
        cell = ws.cell(i, 1, text)
        cell.font, cell.alignment = (BOLD if i == 1 else BODY), WRAP
        ws.row_dimensions[i].height = max(15, 13 * (len(text) // 230 + 1))
    top = len(head) + 2
    for j, name in enumerate(rob.FORM_COLUMNS, 1):
        cell = ws.cell(top, j, name)
        cell.font, cell.fill, cell.alignment = BOLD, (YELLOW if name.startswith("YOUR") else GREY), WRAP
    lists = {}
    for n, row in enumerate(rows, top + 1):
        values = [row["outcome"].replace("_", " "), rob.domain_name(tool, row["domain"]), row["algorithm"],
                  row["judgement"], row["reason"],
                  rob.key_answers(tool, row["domain"], objects[(row["study"], row["outcome"])]),
                  row["judgement"], ""]
        for j, value in enumerate(values, 1):
            cell = ws.cell(n, j, value)
            cell.font = BOLD if row["domain"] == "overall" and j <= 4 else BODY
            cell.alignment = WRAP
            if j >= 7:
                cell.fill = YELLOW
            elif row["domain"] == "overall":
                cell.fill = LIGHT
        ws.row_dimensions[n].height = _height(values)
        options = rob.levels_for(tool, row["domain"])
        if options not in lists:
            lists[options] = DataValidation(type="list", formula1='"%s"' % ",".join(options), allow_blank=False)
            ws.add_data_validation(lists[options])
        lists[options].add(ws.cell(n, 7))
    for j, width in enumerate(WIDTHS, 1):
        ws.column_dimensions[get_column_letter(j)].width = width
    ws.freeze_panes = ws.cell(top + 1, 3)
    ws.auto_filter.ref = "A%d:%s%d" % (top, get_column_letter(len(rob.FORM_COLUMNS)), top + len(rows))


def _print_setup(ws):
    ws.page_setup.orientation = "landscape"
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0


def build_form(path, reviewer, folder=FOLDER):
    rows, objects = rob.load_draft(folder)
    if any(not r["reason"].strip() for r in rows):
        raise SystemExit("draft.csv has rows without a reason: run python3 scripts/rob.py reasons first")
    units = {u["study"]: u for u in rob.load_units()}
    wb = openpyxl.Workbook()
    instructions(wb.active, reviewer)
    wb.active.title = "Instructions"
    by_study = {}
    for row in rows:
        by_study.setdefault(row["study"], []).append(row)
    for study, study_rows in by_study.items():
        study_tab(wb.create_sheet(study), units[study], study_rows, objects)
    for ws in wb.worksheets:
        _print_setup(ws)
    wb.save(path)
    return path


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["forms"])
    parser.add_argument("--reviewer", action="append", choices=list(rob.REVIEWERS))
    args = parser.parse_args(argv)
    for reviewer in args.reviewer or list(rob.REVIEWERS):
        print(build_form(FOLDER / ("NMB-RSI_rob_%s.xlsx" % reviewer), reviewer))
    return 0


if __name__ == "__main__":
    sys.exit(main())
