"""Builds the blind risk-of-bias workbooks, filled by hand without any model output (FGZ, 2026-10-19: SF and Fernanda
"both blind" to the LLMs): RoB 2 for the randomised trials and ROBINS-I V2 for the non-randomised studies (protocol v1.1,
Risk of bias in individual studies). Restored from c8d15ee and updated.

One workbook per tool and reviewer, one tab per study, one pair of columns (response, support) per result assessed
(screening/rob/results.csv). Signalling questions are verbatim from the tools (the prompt's questions.csv; each
question's guidance is in its cell comment). Needs openpyxl, so it lives here rather than in scripts/.
Run from the repo root: python3 screening/rob/make_blind_xlsx.py [--reviewer SF --reviewer Fernanda]
"""
import argparse
import csv
import sys
from pathlib import Path

import openpyxl
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import rob  # noqa: E402

FOLDER = ROOT / "screening" / "rob"
DOCUMENTS = ROOT / "screening" / "extraction" / "documents.csv"
STUDIES = ROOT / "screening" / "extraction" / "studies.csv"
VERIFIED = ROOT / "screening" / "extraction" / "verified.csv"
YELLOW = PatternFill("solid", fgColor="FFF2A8")
GREY = PatternFill("solid", fgColor="E7E6E6")
BLUE = PatternFill("solid", fgColor="DDEBF7")
WRAP = Alignment(wrap_text=True, vertical="top")
BOLD = Font(bold=True)

TOOLS = {
    "rob2": {
        "name": "RoB 2 (randomised trials)",
        "file": "NMB-RSI_rob2_%s.xlsx",
        "pdfs": "tools/rob2_guidance_2019-08-22.pdf (full guidance) and tools/rob2_cribsheet_2019-08-22.pdf "
                "(short version), both of 22 August 2019",
        "algorithms": "Guidance: Figure 1 (p.20), Figure 2 (p.33), Figure 4 (p.48), Figure 5 (p.57), Figure 7 (p.67); "
                      "overall, Table 1 (p.4)",
        "effect": "Starting rocuronium rather than succinylcholine under usual care: the effect of assignment to "
                  "intervention (intention to treat). Domain 2 uses the 'effect of assignment' questions. No "
                  "per-protocol assessments (FGZ, 2026-10-19).",
        "domains": [("1", "Domain 1: Risk of bias arising from the randomization process"),
                    ("2", "Domain 2: Risk of bias due to deviations from the intended interventions "
                          "(effect of assignment to intervention)"),
                    ("3", "Domain 3: Risk of bias due to missing outcome data"),
                    ("4", "Domain 4: Risk of bias in measurement of the outcome"),
                    ("5", "Domain 5: Risk of bias in selection of the reported result")],
        "levels": ["Low", "Some concerns", "High"],
    },
    "robins": {
        "name": "ROBINS-I V2 (non-randomised studies)",
        "file": "NMB-RSI_robins_%s.xlsx",
        "pdfs": "tools/robins-i-v2_guidance_2025-11-20.pdf (draft of 20 November 2025, for follow-up studies)",
        "algorithms": "Guidance: part B (p.9); Domain 1 Variant A (p.20), Domain 2 (p.28), Domain 3 (p.32), "
                      "Domain 4 (p.38), Domain 5 (p.41), Domain 6 (p.47); overall (p.49)",
        "effect": "Starting rocuronium rather than succinylcholine under usual care (intention to treat). Target "
                  "trial: C4 = No, so Domain 1 is Variant A. Post-intubation sedation and the induction agent lie on "
                  "the pathway, so they are not confounders (an analysis adjusted for them: item 1.3).",
        "domains": [("B", "Part B (triage): if Y/PY to B2 or B3, the result is at Critical risk of bias and no "
                          "further assessment is required"),
                    ("1", "Domain 1: Risk of bias due to confounding (Variant A)"),
                    ("2", "Domain 2: Risk of bias in classification of interventions"),
                    ("3", "Domain 3: Risk of bias in selection of participants into the study (or into the analysis)"),
                    ("4", "Domain 4: Risk of bias due to missing data"),
                    ("5", "Domain 5: Risk of bias in measurement of the outcome"),
                    ("6", "Domain 6: Risk of bias in selection of the reported result")],
        "levels": ["Low", "Moderate", "Serious", "Critical"],
    },
}
D1_LOW_EXCEPT = "Low (except for concerns about uncontrolled confounding)"
TRIAGE = ["Critical (stop here)", "Proceed to the domains"]


def _rows(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def documents(study):
    return ["%s: %s (%s)" % (d["label"], d["file"], d["kind"]) for d in _rows(DOCUMENTS)
            if d["study"] == study and d["use"] in ("extraction", "rob")]


def _value(text):
    return text.split(" (D")[0].strip()


def result_text(study, outcome, verified):
    """The numbers of the result assessed, from the verified data: ITT or group counts, or the estimate."""
    v = {r["path"].split("/", 2)[2]: _value(r["verified"]) for r in verified
         if r["study"] == study and r["path"].startswith("outcomes/%s/" % outcome)}
    for kind in ("adjusted", "unadjusted"):
        if kind + "/estimate" in v and ("adjusted estimate" if kind == "adjusted" else "unadjusted") in \
                result_kind(study, outcome):
            ci = " (%s to %s)" % (v.get(kind + "/ci_low"), v.get(kind + "/ci_high")) if kind + "/ci_low" in v else ""
            text = "%s %s%s, %s" % (v.get(kind + "/measure"), v[kind + "/estimate"], ci, v.get(kind + "/direction"))
            if kind == "adjusted" and v.get("adjusted/covariates"):
                text += "; adjusted for: " + v["adjusted/covariates"]
            return text
    group = "itt" if any(k.startswith("itt/") for k in v) else "counts"
    arms = sorted({k.split("/")[1] for k in v if k.startswith(group + "/")})
    return "; ".join("%s %s/%s" % (a, v.get("%s/%s/events" % (group, a)), v.get("%s/%s/total" % (group, a)))
                     for a in arms)


def result_kind(study, outcome):
    return next(r["result"] for r in rob.load_assessed()[study] if r["outcome"] == outcome)


def _validation(ws, options, cache):
    if options not in cache:
        dv = DataValidation(type="list", formula1='"%s"' % ",".join(options), allow_blank=True)
        ws.add_data_validation(dv)
        cache[options] = dv
    return cache[options]


def study_tab(ws, study, tool, results, questions, confounders, verified):
    spec = TOOLS[tool]
    n = len(results)
    head = [("Study", study), ("Effect of interest", spec["effect"]),
            ("Documents", "\n".join(documents(study)) + "\n(in your package: documents/%s/, each file named with its "
                                                          "label, e.g. D1_...)" % study)]
    for i, (label, text) in enumerate(head, 1):
        ws.cell(i, 1, label).font = BOLD
        ws.cell(i, 2, text).alignment = WRAP
        ws.merge_cells(start_row=i, start_column=2, end_row=i, end_column=3 + 2 * n)
    ws.row_dimensions[3].height = 15 * (len(documents(study)) + 1)
    row = len(head) + 2
    ws.cell(row, 1, "Item").font = BOLD
    ws.cell(row, 2, "Signalling question").font = BOLD
    ws.cell(row, 3, "Options").font = BOLD
    lines = [("Result assessed", lambda r: "%s: %s" % (r["result"], result_text(study, r["outcome"], verified)))]
    if tool == "robins":
        lines.append(("Confounders listed in advance", lambda r: confounders.get(r["outcome"], "")))
    for j, r in enumerate(results):
        col = 4 + 2 * j
        ws.cell(row, col, r["outcome"].replace("_", " ")).font = BOLD
        ws.merge_cells(start_row=row, start_column=col, end_row=row, end_column=col + 1)
        for k, (label, fn) in enumerate(lines, 1):
            ws.cell(row + k, 2, label).font = BOLD
            cell = ws.cell(row + k, col, fn(r))
            cell.alignment = WRAP
            ws.merge_cells(start_row=row + k, start_column=col, end_row=row + k, end_column=col + 1)
        ws.cell(row + len(lines) + 1, col, "Response").font = BOLD
        ws.cell(row + len(lines) + 1, col + 1, "Support (quote, document, page)").font = BOLD
    for k in range(1, len(lines) + 1):
        ws.row_dimensions[row + k].height = 75
    ws.freeze_panes = ws.cell(row + len(lines) + 2, 4)
    row += len(lines) + 2
    cache = {}
    for domain, title in spec["domains"]:
        ws.cell(row, 1, title).font = BOLD
        for c in range(1, 4 + 2 * n):
            ws.cell(row, c).fill = GREY
        row += 1
        for q in (q for q in questions if q["tool"] == tool and q["domain"] == domain):
            ws.cell(row, 1, q["item"])
            text = ("%s: %s" % (q["condition"], q["question"])) if q["condition"] else q["question"]
            cell = ws.cell(row, 2, text)
            cell.alignment = WRAP
            if q["guidance"]:
                cell.comment = Comment(q["guidance"], "RoB tool guidance", width=520, height=360)
            ws.cell(row, 3, q["options_text"]).alignment = WRAP
            options = tuple(q["options"].split("/"))
            if q["condition"] and "NA" not in options:
                options = ("NA",) + options
            dv = _validation(ws, options, cache)
            for j in range(n):
                target = ws.cell(row, 4 + 2 * j)
                target.fill = YELLOW
                dv.add(target)
                ws.cell(row, 5 + 2 * j).alignment = WRAP
            row += 1
        if domain == "B":
            label, levels = "Triage", TRIAGE
        else:
            label = "Domain %s judgement" % domain
            levels = spec["levels"][:1] + [D1_LOW_EXCEPT] + spec["levels"][1:] if (tool, domain) == ("robins", "1") \
                else spec["levels"]
        row = _judgement_row(ws, row, label, levels, n, cache)
    ws.cell(row, 1, "Overall").font = BOLD
    for c in range(1, 4 + 2 * n):
        ws.cell(row, c).fill = GREY
    levels = spec["levels"][:1] + [D1_LOW_EXCEPT] + spec["levels"][1:] if tool == "robins" else spec["levels"]
    _judgement_row(ws, row + 1, "Overall judgement", levels, n, cache)
    for col, width in zip(range(1, 4 + 2 * n), [8, 60, 18] + [16, 36] * n):
        ws.column_dimensions[get_column_letter(col)].width = width


def _judgement_row(ws, row, label, levels, n, cache):
    ws.cell(row, 2, label).font = BOLD
    dv = _validation(ws, tuple(levels), cache)
    for j in range(n):
        target = ws.cell(row, 4 + 2 * j)
        target.fill = BLUE
        dv.add(target)
        ws.cell(row, 5 + 2 * j, "").alignment = WRAP
    ws.cell(row, 3, "reason in Support").alignment = WRAP
    return row + 1


def instructions(ws, tool, reviewer, studies):
    spec = TOOLS[tool]
    text = [
        ("NMB-RSI living review: risk of bias, %s (protocol v1.1)" % spec["name"], ""),
        ("Reviewer", reviewer),
        ("Studies", "%d, one tab each: %s" % (len(studies), ", ".join(studies))),
        ("Tool", spec["pdfs"] + ". Questions are worded as in the tool; hover over a question for the tool's "
                                "guidance."),
        ("Algorithms", spec["algorithms"] + "."),
        ("What to do", "Each result assessed has its own column pair. For every signalling question, choose a "
                       "response (yellow) and give the supporting quotation with document and page. Then give each "
                       "domain judgement and the overall judgement (blue), following the tool's algorithm, with a "
                       "short reason in the Support column. Answer NA where a question's condition is not met."),
        ("Effect of interest", spec["effect"]),
    ] + ([("Triage", "Answer part B first. If B2 or B3 is Y/PY, the result is at Critical risk of bias: choose "
                     "'Critical (stop here)' and Critical overall, and leave its domains blank.")]
         if tool == "robins" else []) + [
        ("Blind", "Assess from the documents and the tool only. You have not been given, and should not look for, "
                  "anyone else's assessment, including the models' and Claude's drafts."),
        ("Independent", "Do not discuss the studies with the other reviewers until all workbooks are returned; "
                        "disagreements are then resolved by discussion."),
        ("Return", "Save as %s and send it back. Do not rename tabs or move rows or columns."
                   % (spec["file"] % (reviewer + "_done"))),
    ]
    for i, (a, b) in enumerate(text, 1):
        ws.cell(i, 1, a).font = BOLD
        ws.cell(i, 2, b).alignment = WRAP
        ws.row_dimensions[i].height = max(15, 15 * (len(b) // 105 + 1))
    ws.column_dimensions["A"].width = 22
    ws.column_dimensions["B"].width = 110


def build(tool, reviewer, out_dir=FOLDER):
    assessed = rob.load_assessed()
    questions, confounders = rob.load_questions(), rob.load_confounders()
    verified = _rows(VERIFIED)
    studies = [s for s, rows in assessed.items() if rows[0]["tool"] == tool]
    wb = openpyxl.Workbook()
    instructions(wb.active, tool, reviewer, studies)
    wb.active.title = "Instructions"
    for study in studies:
        study_tab(wb.create_sheet(study), study, tool, assessed[study], questions, confounders, verified)
    path = Path(out_dir) / (TOOLS[tool]["file"] % reviewer)
    wb.save(path)
    return path


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reviewer", action="append", choices=["SF", "Fernanda"])
    args = parser.parse_args(argv)
    for tool in TOOLS:
        for reviewer in args.reviewer or ["SF", "Fernanda"]:
            print(build(tool, reviewer))


if __name__ == "__main__":
    main()
