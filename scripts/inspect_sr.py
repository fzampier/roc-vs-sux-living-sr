"""INSPECT-SR judgements by FGZ and SF: import the returned workbooks (protocol v1.1, Trustworthiness of randomised
trials).

Plan docs/superpowers/plans/2026-10-06-inspect-sr-sheets.md. The items (21 checks, 4 domain judgements, the overall
judgement) are in screening/inspect-sr/checks.csv, worded as in INSPECT-SR guidance v1.1.2. The workbooks are built by
screening/inspect-sr/make_xlsx.py (openpyxl); this module reads them with the standard library.
Usage: python3 scripts/inspect_sr.py import --xlsx <returned workbook> --reviewer FGZ
       python3 scripts/inspect_sr.py consensus --xlsx <returned consensus workbook>
"""
import argparse
import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from calibration import xlsx_rows  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "screening" / "inspect-sr"
CHECKS = FOLDER / "checks.csv"
FT_FINAL = ROOT / "screening" / "fulltext" / "ft_final.csv"
HEADER = ["Item", "Domain", "Check", "Where to look", "YOUR RESPONSE", "REASONS"]
CONSENSUS_HEADER = ["Item", "Domain", "Check", "FGZ RESPONSE", "FGZ REASONS", "SF RESPONSE", "SF REASONS", "Agree",
                    "CONSENSUS RESPONSE", "CONSENSUS REASONS"]
GUIDANCE = "v1.1.2"
CHECK_RESPONSES = ["Yes", "No", "Unclear", "Not applicable"]
JUDGEMENTS = ["No concerns", "Some concerns", "Serious concerns"]
NEED_REASON = {"Yes", "Unclear", "Not applicable"} | set(JUDGEMENTS)


def load_checks(path=CHECKS):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def trials(path=FT_FINAL):
    """Study groups with a final include in the randomised stratum, sorted."""
    with open(path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    return sorted({r["study_group"] for r in rows if r["final"] == "include" and r["stratum"] == "rct"})


def _canonical(value, options):
    return {o.lower(): o for o in options}.get(" ".join(value.split()).lower())


def _same_item(cell, item):
    """True if the cell holds the item id, also when a spreadsheet re-saved it as a number ("4.10" as 4.1)."""
    cell = cell.strip()
    if cell == item:
        return True
    try:
        return float(cell) == float(item)
    except ValueError:
        return False


def _body(xlsx, study, checks, header):
    """The item rows of one trial tab, padded to the header; refuses a changed item list or check text."""
    rows = xlsx_rows(xlsx, study)
    starts = [i for i, r in enumerate(rows) if [c.strip() for c in r[:len(header)]] == header]
    if not starts:
        raise SystemExit("%s: tab %s has no header row %s" % (xlsx, study, " | ".join(header)))
    body = [r + [""] * (len(header) - len(r)) for r in rows[starts[0] + 1:]]
    body = [r for r in body if any(c.strip() for c in r)][:len(checks)]
    if len(body) != len(checks) or not all(_same_item(r[0], c["item"]) for r, c in zip(body, checks)):
        raise SystemExit("%s: tab %s items differ from checks.csv (rows added, removed or reordered)" % (xlsx, study))
    changed = [c["item"] for r, c in zip(body, checks) if " ".join(r[2].split()) != c["text"]]
    if changed:
        raise SystemExit("%s: tab %s check text edited for %s" % (xlsx, study, ", ".join(changed)))
    return body


def read_sheet(xlsx, study, checks):
    """[(item, response, reasons)] from one trial tab of an assessor's form."""
    return [(c["item"], r[4].strip(), r[5].strip()) for r, c in zip(_body(xlsx, study, checks, HEADER), checks)]


def validate(study, answered, checks):
    """(cleaned rows, errors, warnings) under the plan's rules for responses, reasons and early stopping."""
    kinds = {c["item"]: c["kind"] for c in checks}
    cleaned, errors = [], []
    for item, response, reasons in answered:
        options = CHECK_RESPONSES if kinds[item] == "check" else JUDGEMENTS
        value = _canonical(response, options) if response else ""
        if response and not value:
            errors.append("%s %s: %r is not one of %s" % (study, item, response, ", ".join(options)))
        cleaned.append({"study": study, "item": item, "response": value or response, "reasons": reasons})
    by_item = {r["item"]: r for r in cleaned}
    domains = [r["response"] for r in cleaned if kinds[r["item"]] == "domain"]
    stopped = "Serious concerns" in domains
    for r in cleaned:
        if not r["response"]:
            if kinds[r["item"]] == "overall" or not stopped:
                errors.append("%s %s: no response" % (study, r["item"]))
        elif r["response"] in NEED_REASON and not r["reasons"]:
            errors.append("%s %s: %s needs a reason" % (study, r["item"], r["response"]))
    warnings = []
    overall = by_item.get("Overall", {}).get("response", "")
    rated = [d for d in domains if d in JUDGEMENTS]
    if overall in JUDGEMENTS and rated:
        worst = max(rated, key=JUDGEMENTS.index)
        if JUDGEMENTS.index(overall) < JUDGEMENTS.index(worst):
            warnings.append("%s: overall %s is milder than a domain judged %s" % (study, overall, worst))
    return cleaned, errors, warnings


def import_form(xlsx, reviewer, studies, out, checks=None):
    """Writes out (study, item, response, reasons) for every trial; refuses with every error listed."""
    checks = checks or load_checks()
    rows, errors, warnings = [], [], []
    for study in studies:
        try:
            answered = read_sheet(xlsx, study, checks)
        except SystemExit as exc:
            errors.append(str(exc))
            continue
        cleaned, errs, warns = validate(study, answered, checks)
        rows += cleaned
        errors += errs
        warnings += warns
    if errors:
        raise SystemExit("%s (%s): not imported\n  %s" % (xlsx, reviewer, "\n  ".join(errors)))
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["study", "item", "response", "reasons"], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return warnings


def load_human(folder, reviewer):
    """{(study, item): (response, reasons)} from human_<reviewer>.csv."""
    path = Path(folder) / ("human_%s.csv" % reviewer)
    if not path.exists():
        raise SystemExit("%s is missing: import %s's form first" % (path, reviewer))
    with open(path, encoding="utf-8") as f:
        return {(r["study"], r["item"]): (r["response"], r["reasons"]) for r in csv.DictReader(f)}


def import_consensus(xlsx, studies, folder=FOLDER, checks=None):
    """Writes judgements.csv and summary.md in folder; the FGZ and SF columns must match the imported forms."""
    checks = checks or load_checks()
    kinds = {c["item"]: c["kind"] for c in checks}
    fgz, sf = load_human(folder, "FGZ"), load_human(folder, "SF")
    out, errors, warnings = [], [], []
    for study in studies:
        try:
            body = _body(xlsx, study, checks, CONSENSUS_HEADER)
        except SystemExit as exc:
            errors.append(str(exc))
            continue
        missing = [who for who, held in (("FGZ", fgz), ("SF", sf)) if not any(k[0] == study for k in held)]
        if missing:
            errors += ["human_%s.csv has no rows for %s" % (who, study) for who in missing]
            continue
        for r, c in zip(body, checks):
            for reviewer, held, cols in (("FGZ", fgz, (3, 4)), ("SF", sf, (5, 6))):
                if (r[cols[0]].strip(), r[cols[1]].strip()) != held.get((study, c["item"]), ("", "")):
                    errors.append("%s %s: %s columns differ from human_%s.csv" % (study, c["item"], reviewer,
                                                                                 reviewer))
        cleaned, errs, warns = validate(study, [(c["item"], r[8].strip(), r[9].strip())
                                                for r, c in zip(body, checks)], checks)
        errors += errs
        warnings += warns
        for row in cleaned:
            key = (study, row["item"])
            out.append({"study": study, "item": row["item"], "kind": kinds[row["item"]], "fgz": fgz[key][0],
                        "sf": sf[key][0], "agreed": "yes" if fgz[key][0] == sf[key][0] else "no",
                        "response": row["response"], "reasons": row["reasons"], "guidance": GUIDANCE})
    if errors:
        raise SystemExit("%s: consensus not imported\n  %s" % (xlsx, "\n  ".join(errors)))
    folder = Path(folder)
    with open(folder / "judgements.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["study", "item", "kind", "fgz", "sf", "agreed", "response", "reasons", "guidance"],
                           lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    (folder / "summary.md").write_text(summary(out, studies), encoding="utf-8")
    return warnings


def summary(rows, studies):
    lines = ["# INSPECT-SR judgements (consensus of FGZ and SF)", "",
             "INSPECT-SR guidance %s. Domains: D1 post-publication notices; D2 conduct, governance and transparency; "
             "D3 text and figures; D4 results in the study. Agreement counts items where FGZ and SF gave the same "
             "response before consensus. Reasons are in `judgements.csv`." % GUIDANCE, "",
             "| Trial | D1 | D2 | D3 | D4 | Overall | FGZ and SF agree |", "|---|---|---|---|---|---|---|"]
    for study in studies:
        mine = [r for r in rows if r["study"] == study]
        by_item = {r["item"]: r["response"] or "not assessed" for r in mine}
        agree = sum(r["agreed"] == "yes" for r in mine)
        lines.append("| %s | %s | %d of %d |" % (study, " | ".join(by_item[i] for i in ("D1", "D2", "D3", "D4",
                                                                                          "Overall")),
                                                  agree, len(mine)))
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["import", "consensus"])
    parser.add_argument("--xlsx", required=True)
    parser.add_argument("--reviewer", choices=["FGZ", "SF"], help="import: whose form")
    parser.add_argument("--studies", help="comma-separated study groups (default: included randomised trials)")
    args = parser.parse_args(argv)
    studies = args.studies.split(",") if args.studies else trials()
    if args.command == "import":
        if not args.reviewer:
            parser.error("import needs --reviewer")
        out = FOLDER / ("human_%s.csv" % args.reviewer)
        warnings = import_form(args.xlsx, args.reviewer, studies, out)
        written = [out]
    else:
        warnings = import_consensus(args.xlsx, studies)
        written = [FOLDER / "judgements.csv", FOLDER / "summary.md"]
    for warning in warnings:
        print("warning:", warning)
    for path in written:
        print("wrote", path.relative_to(ROOT), "(%d trials)" % len(studies))
    return 0


if __name__ == "__main__":
    sys.exit(main())
