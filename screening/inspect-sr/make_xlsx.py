"""Builds the INSPECT-SR workbooks for FGZ and SF (protocol v1.1, Trustworthiness of randomised trials).

Plan docs/superpowers/plans/2026-10-06-inspect-sr-sheets.md. forms: one blank workbook per assessor, one tab per
included randomised trial, the 26 items of screening/inspect-sr/checks.csv. consensus: both assessors side by side
(from human_FGZ.csv and human_SF.csv), the consensus prefilled where they agree. Needs openpyxl, so it lives here
rather than in scripts/ (standard library only); scripts/inspect_sr.py imports the returned workbooks.
Run from the repo root: python3 screening/inspect-sr/make_xlsx.py forms|consensus [--studies a,b]
"""
import argparse
import csv
import sys
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import inspect_sr  # noqa: E402

RETRIEVAL = ROOT / "screening" / "fulltext" / "retrieval.csv"
PAPERS = ROOT / "papers"
GUIDANCE = "papers/methods/inspectsr_guidance_v1.1.2.pdf"
WIDTHS = [8, 24, 60, 42, 16, 60]
YELLOW = PatternFill("solid", fgColor="FFF2A8")
GREY = PatternFill("solid", fgColor="E7E6E6")
ORANGE = PatternFill("solid", fgColor="F8CBAD")
WRAP = Alignment(wrap_text=True, vertical="top")


def sources(study, path=RETRIEVAL):
    """(reports, other files) for one trial: held reports, then registry records; then the other files in papers/
    that share a report's author-year prefix (supplements, correction notices)."""
    with open(path, encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["study_group"] == study and r["status"].startswith("held")]
    rows.sort(key=lambda r: (r["kind"] != "article", r["year"], r["record_id"]))
    reports = ["%s: %s (papers/%s)" % (r["record_id"], "%s %s, article" % (r["first_author"], r["year"])
                                       if r["kind"] == "article" else "registry record", r["file"]) for r in rows]
    held = {r["file"] for r in rows}
    extra = []
    for r in rows:
        if r["kind"] == "article":
            for p in sorted(PAPERS.glob(r["file"].split("_")[0] + "_*")):
                if p.name not in held and "papers/" + p.name not in extra:
                    extra.append("papers/" + p.name)
    return reports, extra


def instructions(ws, reviewer, studies):
    text = [
        ("NMB-RSI living review: INSPECT-SR assessment (protocol v1.1)", ""),
        ("Reviewer", reviewer),
        ("Trials", "%d, one tab each: %s" % (len(studies), ", ".join(studies))),
        ("Tool", "INSPECT-SR guidance v1.1.2 (%s): 21 checks in four domains, a judgement per domain and an overall "
                 "judgement. Check wording is the guidance's." % GUIDANCE),
        ("What to do", "For each trial, read its reports, supplements and registry records (listed at the top of its "
                       "tab) and its support file, then fill YOUR RESPONSE and REASONS for every item."),
        ("Independent", "Do not discuss the trials with the other assessor until both workbooks are returned. A "
                        "consensus workbook follows, built from both."),
        ("Support files", "Claude prepared one support file per trial (screening/inspect-sr/support/<trial>.md): "
                          "post-publication notices, registration records against the report, and p-values "
                          "recomputed from the reported data. They hold facts and no judgement. 'Where to look' "
                          "names the section that bears on each check; 'Report only' means the support file does not "
                          "cover it. A recomputed p that differs from the printed one may come from a different test; "
                          "each row says which test the report used, where it says so."),
        ("Responses", "Checks: Yes, No, Unclear or Not applicable ('Yes' marks a potentially problematic feature). "
                      "Domains and overall: No concerns, Some concerns or Serious concerns. Domain judgements do not "
                      "follow from the check responses by any rule (guidance)."),
        ("Reasons", "Required for Yes, Unclear and Not applicable, and for every domain and overall judgement. "
                    "Optional for No."),
        ("Stopping early", "If you judge a domain Serious concerns you may stop: leave the remaining checks and "
                           "domains blank, but give the overall judgement."),
        ("Overall", "Expected to be at least as severe as the most severe domain; some concerns in several domains "
                    "may warrant serious concerns overall (guidance)."),
        ("Consequences", "Serious concerns: excluded from all analyses and listed with the reasons. Some concerns: "
                         "included, with a sensitivity analysis restricted to trials with no concerns. Trial authors "
                         "are not contacted (protocol v1.1)."),
        ("Do not edit", "The Item, Domain, Check and Where to look columns, or the order of rows: the import checks "
                        "them."),
        ("Return", "Save as NMB-RSI_inspect-sr_%s_done.xlsx." % reviewer),
    ]
    for i, (a, b) in enumerate(text, 1):
        ws.cell(i, 1, a).font = Font(bold=True)
        ws.cell(i, 2, b).alignment = WRAP
    ws.column_dimensions["A"].width = 16
    ws.column_dimensions["B"].width = 110


def _head(ws, study, header, widths):
    """The trial's files above the item table; returns the header row number."""
    reports, extra = sources(study)
    head = [("Trial", study), ("Reports", "\n".join(reports)), ("Supplements", "\n".join(extra) or "none held"),
            ("Support file", "screening/inspect-sr/support/%s.md" % study)]
    for i, (a, b) in enumerate(head, 1):
        ws.cell(i, 1, a).font = Font(bold=True)
        ws.cell(i, 2, b).alignment = WRAP
        ws.merge_cells(start_row=i, start_column=2, end_row=i, end_column=len(header))
        ws.row_dimensions[i].height = 15 * (b.count("\n") + 1)
    top = len(head) + 2
    for j, (name, width) in enumerate(zip(header, widths), 1):
        ws.cell(top, j, name).font = Font(bold=True)
        ws.column_dimensions[openpyxl.utils.get_column_letter(j)].width = width
    ws.freeze_panes = "A%d" % (top + 1)
    return top


def _lists(ws):
    check_list = DataValidation(type="list", formula1='"%s"' % ",".join(inspect_sr.CHECK_RESPONSES), allow_blank=True)
    judgement_list = DataValidation(type="list", formula1='"%s"' % ",".join(inspect_sr.JUDGEMENTS), allow_blank=True)
    ws.add_data_validation(check_list)
    ws.add_data_validation(judgement_list)
    return {"check": check_list, "domain": judgement_list, "overall": judgement_list}


def _row(ws, i, values, kind, human):
    for j, value in enumerate(values, 1):
        cell = ws.cell(i, j, value)
        cell.alignment = WRAP
        if kind != "check":
            cell.font = Font(bold=True)
            cell.fill = GREY
    for j in human:
        ws.cell(i, j).fill = YELLOW


def trial_tab(ws, study, checks):
    top = _head(ws, study, inspect_sr.HEADER, WIDTHS)
    lists = _lists(ws)
    for i, c in enumerate(checks, top + 1):
        _row(ws, i, [c["item"], c["domain"], c["text"], c["where"], "", ""], c["kind"], (5, 6))
        lists[c["kind"]].add("E%d" % i)
    return top


def consensus_tab(ws, study, checks, fgz, sf):
    top = _head(ws, study, inspect_sr.CONSENSUS_HEADER, [8, 18, 50, 14, 36, 14, 36, 7, 16, 44])
    lists = _lists(ws)
    for i, c in enumerate(checks, top + 1):
        f, s = fgz[(study, c["item"])], sf[(study, c["item"])]
        agree = f[0] == s[0]
        reasons = f[1] if f[1] == s[1] else "; ".join("%s: %s" % (who, text) for who, text in (("FGZ", f[1]),
                                                                                             ("SF", s[1])) if text)
        values = [c["item"], c["domain"], c["text"], f[0], f[1], s[0], s[1], "yes" if agree else "no",
                  f[0] if agree else "", reasons if agree else ""]
        _row(ws, i, values, c["kind"], (9, 10))
        if not agree:
            ws.cell(i, 8).fill = ORANGE
        lists[c["kind"]].add("I%d" % i)


def build_consensus(path, studies, folder=None, checks=None):
    """Side-by-side workbook from human_FGZ.csv and human_SF.csv; the consensus is prefilled where both agree."""
    checks = checks or inspect_sr.load_checks()
    folder = folder or inspect_sr.FOLDER
    fgz, sf = inspect_sr.load_human(folder, "FGZ"), inspect_sr.load_human(folder, "SF")
    wb = openpyxl.Workbook()
    ins = wb.active
    ins.title = "Instructions"
    text = [("NMB-RSI living review: INSPECT-SR consensus (protocol v1.1)", ""),
            ("Reviewers", "FGZ and SF, together"),
            ("Trials", "%d, one tab each: %s" % (len(studies), ", ".join(studies))),
            ("What to do", "Each tab shows FGZ's and SF's responses and reasons. Where you agreed, the consensus is "
                           "prefilled with the shared response and both reasons; edit it if needed. Where you "
                           "disagreed (Agree: no, orange), discuss and fill CONSENSUS RESPONSE and CONSENSUS REASONS."),
            ("Rules", "As in the individual forms: reasons are required for Yes, Unclear, Not applicable and every "
                      "judgement; after a domain judged Serious concerns, blanks are accepted except the overall "
                      "judgement. Do not edit the FGZ and SF columns: the import checks them against the "
                      "imported forms."),
            ("Return", "Save as NMB-RSI_inspect-sr_consensus_done.xlsx.")]
    for i, (a, b) in enumerate(text, 1):
        ins.cell(i, 1, a).font = Font(bold=True)
        ins.cell(i, 2, b).alignment = WRAP
    ins.column_dimensions["A"].width = 16
    ins.column_dimensions["B"].width = 110
    for study in studies:
        consensus_tab(wb.create_sheet(study), study, checks, fgz, sf)
    wb.save(path)


def build_form(path, reviewer, studies, checks=None):
    checks = checks or inspect_sr.load_checks()
    wb = openpyxl.Workbook()
    ins = wb.active
    ins.title = "Instructions"
    instructions(ins, reviewer, studies)
    for study in studies:
        trial_tab(wb.create_sheet(study), study, checks)
    wb.save(path)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["forms", "consensus"])
    parser.add_argument("--studies", help="comma-separated study groups (default: included randomised trials)")
    args = parser.parse_args(argv)
    studies = args.studies.split(",") if args.studies else inspect_sr.trials()
    if args.command == "forms":
        for reviewer in ("FGZ", "SF"):
            path = inspect_sr.FOLDER / ("NMB-RSI_inspect-sr_%s.xlsx" % reviewer)
            build_form(path, reviewer, studies)
            print("wrote", path.relative_to(ROOT), "(%d trials)" % len(studies))
    else:
        path = inspect_sr.FOLDER / "NMB-RSI_inspect-sr_consensus.xlsx"
        build_consensus(path, studies)
        print("wrote", path.relative_to(ROOT), "(%d trials)" % len(studies))
    return 0


if __name__ == "__main__":
    sys.exit(main())
