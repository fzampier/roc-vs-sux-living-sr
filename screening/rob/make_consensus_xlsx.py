"""Builds the risk-of-bias consensus workbook for SF and Fernanda (FGZ, 2026-10-25: they resolve their disagreements
by discussion and FGZ settles any they cannot; 2026-11-07: build the disagreement sheet).

One tab per study, one row per judgement (triage, each domain, overall) of each result, from the two imported blind
assessments (blind_SF_*.csv and blind_Fernanda_*.csv, written by scripts/rob.py import-blind): each reviewer's
judgement, reason and answers (the support for each answer is in the answers cell's comment), whether they agree, and
the consensus columns, prefilled where they agree. Nothing else is shown: no model output, no draft, no defaults.
Needs openpyxl, so it lives here rather than in scripts/.
Run from the repo root: python3 screening/rob/make_consensus_xlsx.py
"""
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
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rob  # noqa: E402
import rob_algorithms as alg  # noqa: E402
import make_blind_xlsx as blind  # noqa: E402

FOLDER = ROOT / "screening" / "rob"
OUT = FOLDER / "NMB-RSI_rob_consensus.xlsx"
REVIEWERS = ("SF", "Fernanda")
YELLOW = PatternFill("solid", fgColor="FFF2A8")
GREY = PatternFill("solid", fgColor="E7E6E6")
ORANGE = PatternFill("solid", fgColor="F8CBAD")
WRAP = Alignment(wrap_text=True, vertical="top")
BOLD = Font(name="Calibri", size=10, bold=True)
BODY = Font(name="Calibri", size=10)
ITALIC = Font(name="Calibri", size=10, italic=True, color="7F7F7F")
HEADER = ["Outcome", "Judgement", "SF", "SF reason", "SF answers", "Fernanda", "Fernanda reason", "Fernanda answers",
          "Agree", "CONSENSUS JUDGEMENT", "CONSENSUS REASON"]
WIDTHS = [18, 12, 13, 40, 14, 13, 40, 14, 7, 18, 40]
LEVELS = {"rob2": ("Low", "Some concerns", "High"),
          "robins": ("Low", "Moderate", "Serious", "Critical"),
          "robins-low-except": ("Low", alg.LOW_EXCEPT, "Moderate", "Serious", "Critical"),
          "B": ("Critical", "Proceed")}
STOPPED = "(stopped at triage: Critical)"


def _rows(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def load(reviewer, folder=FOLDER):
    """({(study, outcome, domain): judgement row}, {(study, outcome, item): answer row}) for one reviewer."""
    judgements = {(r["study"], r["outcome"], r["domain"]): r
                  for r in _rows(folder / ("blind_%s_judgements.csv" % reviewer))}
    answers = {(r["study"], r["outcome"], r["item"]): r for r in _rows(folder / ("blind_%s_answers.csv" % reviewer))}
    return judgements, answers


def domain_items(questions, tool):
    out = {}
    for q in rob.tool_questions(questions, tool):
        out.setdefault(q["domain"], []).append(q["item"])
    return out


def label(domain):
    return {"B": "Triage", "overall": "Overall"}.get(domain, "Domain %s" % domain)


def levels_for(tool, domain):
    if domain == "B":
        return LEVELS["B"]
    if tool == "robins" and domain in ("1", "overall"):
        return LEVELS["robins-low-except"]
    return LEVELS[tool]


def answers_cell(study, outcome, domain, items, judgements, answers):
    """(text, comment) for one reviewer: the answers to the domain's items, or for overall the domain judgements."""
    if domain == "overall":
        parts = ["%s %s" % (label(d).replace("Domain ", "D"), judgements[(study, outcome, d)]["judgement"])
                 for d in [d for d in items if d != "overall"] if (study, outcome, d) in judgements]
        return "\n".join(parts), ""
    rows = [answers.get((study, outcome, i)) for i in items[domain]]
    text = "\n".join("%s %s" % (r["item"], r["answer"] or "-") for r in rows if r)
    notes = "\n\n".join("%s %s: %s" % (r["item"], r["answer"] or "-", r["support"]) for r in rows
                        if r and r["support"])
    return text, notes


def _lines(value, width):
    """Wrapped lines of a cell's text at a column width (Calibri 10 fits about 1.2 characters per width unit)."""
    return sum(max(1, -(-len(part) // int(width * 1.2))) for part in str(value or "").split("\n"))


def study_tab(ws, study, results, questions, data, verified):
    tool = results[0]["tool"]
    items = domain_items(questions, tool)
    order = (["B"] if tool == "robins" else []) + [d for d in rob.DOMAINS[tool] if d != "B"] + ["overall"]
    items_order = {d: items.get(d, []) for d in order}
    head = [("Study", study), ("Tool", blind.TOOLS[tool]["name"]),
            ("Results assessed", "\n".join("%s: %s" % (r["outcome"].replace("_", " "),
                                                       blind.result_text(study, r["outcome"], verified))
                                           for r in results)),
            ("Documents", "\n".join(blind.documents(study)))]
    for i, (a, b) in enumerate(head, 1):
        ws.cell(i, 1, a).font = BOLD
        ws.cell(i, 1).alignment = WRAP
        cell = ws.cell(i, 2, b)
        cell.font = BODY
        cell.alignment = WRAP
        ws.merge_cells(start_row=i, start_column=2, end_row=i, end_column=len(HEADER))
        ws.row_dimensions[i].height = 14 * (b.count("\n") + 1)
    top = len(head) + 2
    for j, (name, width) in enumerate(zip(HEADER, WIDTHS), 1):
        cell = ws.cell(top, j, name)
        cell.font = BOLD
        cell.fill = GREY
        cell.alignment = WRAP
        ws.column_dimensions[get_column_letter(j)].width = width
    ws.freeze_panes = ws.cell(top + 1, 3)
    cache, row, counts = {}, top + 1, {"rows": 0, "disagree": 0}
    for r in results:
        outcome = r["outcome"]
        for domain in order:
            given = {who: data[who][0].get((study, outcome, domain)) for who in REVIEWERS}
            if not any(given.values()):
                continue
            values = [outcome.replace("_", " "), label(domain)]
            for who in REVIEWERS:
                j = given[who]
                text, notes = answers_cell(study, outcome, domain, items_order, data[who][0], data[who][1])
                values += [j["judgement"], j["reason"], text] if j else [STOPPED, "", ""]
            both = all(given.values())
            agree = both and given["SF"]["judgement"] == given["Fernanda"]["judgement"]
            values.append("yes" if agree else ("no" if both else "-"))
            if agree:
                a, b = given["SF"]["reason"], given["Fernanda"]["reason"]
                reason = a if a == b else "\n".join("%s: %s" % (who, t) for who, t in (("SF", a), ("Fernanda", b)) if t)
                values += [given["SF"]["judgement"], reason]
            else:
                values += ["", ""]
            for j, value in enumerate(values, 1):
                cell = ws.cell(row, j, value)
                cell.font = BOLD if j in (2, 3, 6, 10) else BODY
                cell.alignment = WRAP
            for k, who in enumerate(REVIEWERS):
                if not given[who]:
                    ws.cell(row, 3 + 3 * k).font = ITALIC
                    continue
                _, notes = answers_cell(study, outcome, domain, items_order, data[who][0], data[who][1])
                if notes:
                    ws.cell(row, 5 + 3 * k).comment = Comment(notes[:30000], who, width=520, height=360)
            if values[8] == "no":
                ws.cell(row, 9).fill = ORANGE
                counts["disagree"] += 1
            for j in (10, 11):
                ws.cell(row, j).fill = YELLOW
            options = levels_for(tool, domain)
            if options not in cache:
                cache[options] = DataValidation(type="list", formula1='"%s"' % ",".join(options), allow_blank=True)
                ws.add_data_validation(cache[options])
            cache[options].add(ws.cell(row, 10))
            if domain == "overall":
                for j in range(1, len(HEADER) + 1):
                    if j not in (9, 10, 11):
                        ws.cell(row, j).fill = GREY
            ws.row_dimensions[row].height = min(400, 13 * max(_lines(v, WIDTHS[j]) for j, v in enumerate(values)))
            counts["rows"] += 1
            row += 1
    ws.auto_filter.ref = "A%d:%s%d" % (top, get_column_letter(len(HEADER)), row - 1)
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    return counts


def instructions(ws, summary):
    text = [("NMB-RSI living review: risk-of-bias consensus", ""),
            ("Reviewers", "SF and Fernanda, together. FGZ settles any judgement you cannot agree on."),
            ("What to do", "Each tab shows both blind assessments side by side: each judgement (triage, every domain, "
                           "overall) of each result, with its reason and the answers given. Hover over an answers "
                           "cell to see the support for each answer. Where you agreed (Agree: yes), the consensus is "
                           "prefilled with the shared judgement and both reasons; edit it if needed. Where you "
                           "disagreed (Agree: no, orange), discuss and fill CONSENSUS JUDGEMENT and CONSENSUS REASON. "
                           "To see only the disagreements, filter the Agree column to 'no'."),
            ("Triage", "Where one of you stopped at triage (Critical) and the other went on to the domains, the "
                       "domain rows show only one assessment (Agree: '-'). Settle triage first: if the consensus is "
                       "Critical, leave those domain rows blank and give Critical overall; if it is Proceed, give a "
                       "consensus judgement for each domain and overall."),
            ("Rules", "Every consensus judgement needs a reason. Do not edit the SF and Fernanda columns: they are "
                      "what each of you returned."),
            ("Return", "Save as NMB-RSI_rob_consensus_done.xlsx."),
            ("", ""),
            ("Study", "Judgements / disagreements (Agree: no)")]
    for study, c in summary:
        text.append((study, "%d / %d" % (c["rows"], c["disagree"])))
    for i, (a, b) in enumerate(text, 1):
        ws.cell(i, 1, a).font = BOLD
        cell = ws.cell(i, 2, b)
        cell.font = BODY
        cell.alignment = WRAP
        ws.cell(i, 1).alignment = WRAP
    ws.column_dimensions["A"].width = 16
    ws.column_dimensions["B"].width = 110
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True


def build(path=OUT, folder=FOLDER):
    questions = rob.load_questions()
    verified = _rows(blind.VERIFIED)
    data = {who: load(who, folder) for who in REVIEWERS}
    wb = openpyxl.Workbook()
    ins = wb.active
    ins.title = "Instructions"
    summary = []
    for tool in ("rob2", "robins"):
        for study, results in rob.load_assessed().items():
            if results[0]["tool"] == tool:
                summary.append((study, study_tab(wb.create_sheet(study), study, results, questions, data, verified)))
    instructions(ins, summary)
    wb.save(path)
    return summary


if __name__ == "__main__":
    for study, c in build():
        print("%-14s %3d judgements, %3d disagree" % (study, c["rows"], c["disagree"]))
    print("wrote %s" % OUT)
