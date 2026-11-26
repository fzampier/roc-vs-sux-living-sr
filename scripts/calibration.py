"""Calibration set for the title/abstract gate (spec §7.3): draw, blind human forms, and reader scoring.

draw:  100 random deduplicated records (not in the reference set) plus every reference-set record, shuffled with a
       recorded seed. Records carry the same text the models see (fetched abstracts included). Human forms show no
       reference flags and no model output.
form:  a returned spreadsheet (Screening sheet) back into human_<initials>.csv. Records and their text must match the
       form as handed out; every decision must be include, exclude or unsure. --fill RECORD_ID=DECISION supplies a
       decision the reviewer left blank and gave afterwards, and --correct RECORD_ID=DECISION one the reviewer misspelled
       and confirmed; neither overrides a valid returned decision.
consensus: the returned consensus workbook (Agreed and Disagreements sheets) into consensus.csv. Both human forms are
       the check: every record appears once, the reviewers' decisions and the record text match the forms, and every
       disagreement has a consensus decision.
score: each reader against the human consensus. Gate: no reference RCT missed; at most 1 enriched positive missed
       (reference records the consensus does not exclude); specificity >= 80%; parse failures < 5%.
"""
import argparse
import csv
import datetime
import hashlib
import json
import random
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from screen_ta import ABSTRACTS, RECORDS, REFS, load_records, load_results  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "screening" / "calibration"
SEED = 20261001
FORM_FIELDS = ["order", "record_id", "title", "other_titles", "year", "journal", "pub_type", "abstract_source",
               "abstract", "decision", "note"]
SET_FIELDS = ["order", "record_id", "is_reference", "ref_id", "stratum", "set", "title", "other_titles", "year",
              "journal", "pub_type", "abstract_source", "abstract"]
RCT_STRATA = ("RCT", "RCT-sens")
READERS = ("glm", "kimi", "claude-reader")
DECISIONS = ("include", "exclude", "unsure")
# Spreadsheet column -> form column; text columns are checked against the form as handed out.
SHEET_COLUMNS = {"Record ID": "record_id", "Decision": "decision", "Note": "note", "Title": "title",
                 "Year": "year", "Journal": "journal", "Publication type": "pub_type", "Abstract": "abstract",
                 "Other titles": "other_titles", "Abstract source": "abstract_source"}
CONSENSUS_FIELDS = ["order", "record_id", "decision", "basis", "note"]
TEXT_COLUMNS = {h: k for h, k in SHEET_COLUMNS.items() if k not in ("record_id", "decision", "note")}
XLSX = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
        "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}


def draw(records, refs, n=100, seed=SEED):
    by_pmid = {}
    for r in records:
        if r.get("pmid"):
            by_pmid.setdefault(r["pmid"], []).append(r)
    reference_rows = []
    for ref in refs:
        hits = by_pmid.get(ref["pmid"].strip(), [])
        if len(hits) != 1:
            raise ValueError("reference %s (PMID %s) maps to %d records" % (ref["ref_id"], ref["pmid"], len(hits)))
        reference_rows.append(dict(hits[0], is_reference=1, ref_id=ref["ref_id"], stratum=ref["stratum"],
                                   set=ref["set"]))
    taken = {r["record_id"] for r in reference_rows}
    pool = sorted((r for r in records if r["record_id"] not in taken), key=lambda r: r["record_id"])
    rng = random.Random(seed)
    sample = [dict(r, is_reference=0, ref_id="", stratum="", set="") for r in rng.sample(pool, n)]
    rows = sample + reference_rows
    rng.shuffle(rows)
    for i, row in enumerate(rows, 1):
        row["order"] = i
    return rows


def _write(path, fields, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_forms(rows, folder, reviewers=("FGZ", "SF")):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    _write(folder / "set.csv", SET_FIELDS, rows)
    for reviewer in reviewers:
        _write(folder / ("human_%s.csv" % reviewer), FORM_FIELDS, [dict(r, decision="", note="") for r in rows])
    (folder / "ids.txt").write_text("".join(r["record_id"] + "\n" for r in rows), encoding="utf-8")


def kappa(a, b):
    """Cohen's kappa for two raters' labels over the same items."""
    n = len(a)
    labels = sorted(set(a) | set(b))
    observed = sum(x == y for x, y in zip(a, b)) / n
    expected = sum((a.count(c) / n) * (b.count(c) / n) for c in labels)
    return 1.0 if expected == 1 else (observed - expected) / (1 - expected)


def score_reader(set_rows, consensus, answers):
    """answers: record_id -> include/exclude/unsure, or None for no valid answer (a parse failure)."""
    ids = [r["record_id"] for r in set_rows]
    excluded = {rid for rid in ids if answers.get(rid) == "exclude"}
    rct_missed = [r["record_id"] for r in set_rows
                  if int(r["is_reference"]) and r["stratum"] in RCT_STRATA and r["record_id"] in excluded]
    enriched = [r["record_id"] for r in set_rows if int(r["is_reference"]) and consensus[r["record_id"]] != "exclude"]
    negatives = [rid for rid in ids if consensus[rid] == "exclude"]
    positives = [rid for rid in ids if consensus[rid] != "exclude"]
    return {"n": len(ids),
            "reference_rct_missed": len(rct_missed), "reference_rct_missed_ids": rct_missed,
            "enriched_missed": sum(rid in excluded for rid in enriched),
            "enriched_missed_ids": [rid for rid in enriched if rid in excluded],
            "specificity": sum(rid in excluded for rid in negatives) / len(negatives) if negatives else None,
            "sensitivity": sum(rid not in excluded for rid in positives) / len(positives) if positives else None,
            "parse_failure_rate": sum(answers.get(rid) is None for rid in ids) / len(ids)}


def gate(result):
    checks = {"no reference RCT missed": result["reference_rct_missed"] == 0,
              "at most 1 enriched positive missed": result["enriched_missed"] <= 1,
              "specificity >= 80%": result["specificity"] is not None and result["specificity"] >= 0.80,
              "parse failures < 5%": result["parse_failure_rate"] < 0.05}
    return {"pass": all(checks.values()), "checks": checks}


def _read(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _decisions(path, ids):
    rows = {r["record_id"]: (r.get("decision") or "").strip().lower() for r in _read(path)}
    missing = [rid for rid in ids if rows.get(rid) not in ("include", "exclude", "unsure")]
    if missing:
        raise SystemExit("%s: %d records without include/exclude/unsure (e.g. %s)" % (path, len(missing), missing[0]))
    return rows


def xlsx_sheets(path):
    """Sheet names of a workbook, in workbook order."""
    with zipfile.ZipFile(path) as z:
        return [s.get("name") for s in ET.fromstring(z.read("xl/workbook.xml")).find("m:sheets", XLSX)]


def xlsx_rows(path, sheet):
    """Rows of one worksheet as lists of strings (shared and inline strings, plain values)."""
    tag = lambda name: "{%s}%s" % (XLSX["m"], name)  # noqa: E731
    with zipfile.ZipFile(path) as z:
        shared = []
        if "xl/sharedStrings.xml" in z.namelist():
            shared = ["".join(t.text or "" for t in si.iter(tag("t")))
                      for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", XLSX)]
        targets = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
        sheets = {s.get("name"): targets[s.get("{%s}id" % XLSX["r"])]
                  for s in ET.fromstring(z.read("xl/workbook.xml")).find("m:sheets", XLSX)}
        if sheet not in sheets:
            raise SystemExit("%s: no sheet %r (sheets: %s)" % (path, sheet, ", ".join(sheets)))
        target = sheets[sheet].lstrip("/")
        root = ET.fromstring(z.read(target if target.startswith("xl/") else "xl/" + target))
    rows = []
    for row in root.iter(tag("row")):
        cells = {}
        for c in row.findall("m:c", XLSX):
            letters = re.match(r"[A-Z]+", c.get("r")).group()
            col = sum((ord(ch) - 64) * 26 ** i for i, ch in enumerate(reversed(letters))) - 1
            value = c.find("m:v", XLSX)
            if c.get("t") == "s":
                cells[col] = shared[int(value.text)]
            elif c.get("t") == "inlineStr":
                cells[col] = "".join(t.text or "" for t in c.iter(tag("t")))
            else:
                cells[col] = value.text if value is not None and value.text else ""
        rows.append([cells.get(i, "") for i in range(max(cells) + 1)] if cells else [])
    return rows


def import_form(xlsx, form_path, fill=None, correct=None):
    """Write the decisions and notes of a returned spreadsheet into the blank form; returns decision counts.

    fill maps record_id -> decision for cells the reviewer left blank and decided afterwards; correct maps
    record_id -> decision for a misspelled decision the reviewer confirmed. Neither overrides a valid decision."""
    fill, correct = fill or {}, correct or {}
    rows = [r for r in xlsx_rows(xlsx, "Screening") if any(cell.strip() for cell in r)]
    header = rows[0]
    absent = [name for name in SHEET_COLUMNS if name not in header]
    if absent:
        raise SystemExit("%s: Screening sheet lacks columns %s" % (xlsx, ", ".join(absent)))
    sheet = [{SHEET_COLUMNS[h]: (r[i] if i < len(r) else "") for i, h in enumerate(header) if h in SHEET_COLUMNS}
             for r in rows[1:]]
    form = _read(form_path)
    if [s["record_id"] for s in sheet] != [f["record_id"] for f in form]:
        raise SystemExit("%s: records differ from %s (ids or order)" % (xlsx, form_path))
    unknown = sorted((set(fill) | set(correct)) - {s["record_id"] for s in sheet})
    if unknown:
        raise SystemExit("%s: --fill or --correct names records not on the sheet (%s)" % (xlsx, ", ".join(unknown)))
    for s, f in zip(sheet, form):
        changed = [k for k in SHEET_COLUMNS.values() if k not in ("decision", "note") and s[k].strip() != f[k].strip()]
        if changed:
            raise SystemExit("%s: %s text differs from the form (%s)" % (xlsx, s["record_id"], ", ".join(changed)))
        decision = s["decision"].strip().lower()
        if s["record_id"] in fill:
            if decision:
                raise SystemExit("%s: %s already has decision %r; --fill only completes blank decisions" % (
                    xlsx, s["record_id"], s["decision"]))
            decision = fill[s["record_id"]].strip().lower()
        elif s["record_id"] in correct:
            if decision in DECISIONS:
                raise SystemExit("%s: %s already has decision %r; --correct only replaces a misspelled decision" % (
                    xlsx, s["record_id"], s["decision"]))
            decision = correct[s["record_id"]].strip().lower()
        if decision not in DECISIONS:
            raise SystemExit("%s: %s has decision %r (need include, exclude or unsure)" % (
                xlsx, s["record_id"], s["decision"]))
        f["decision"], f["note"] = decision, s["note"].strip()
    _write(form_path, FORM_FIELDS, form)
    return {d: sum(f["decision"] == d for f in form) for d in DECISIONS}


def _sheet(xlsx, name, needed):
    rows = [r for r in xlsx_rows(xlsx, name) if any(cell.strip() for cell in r)]
    header = rows[0] if rows else []
    absent = [h for h in needed if h not in header]
    if absent:
        raise SystemExit("%s: %s sheet lacks columns %s" % (xlsx, name, ", ".join(absent)))
    return [{h: (r[i] if i < len(r) else "").strip() for i, h in enumerate(header)} for r in rows[1:]]


def import_consensus(xlsx, folder):
    """Write consensus.csv from the returned consensus workbook; returns counts by basis and decision.

    Agreed rows keep the decision both reviewers gave; Disagreements rows take the Consensus column."""
    folder = Path(folder)
    fgz, sf = (_read(folder / ("human_%s.csv" % who)) for who in ("FGZ", "SF"))
    ids = [r["record_id"] for r in fgz]
    if [r["record_id"] for r in sf] != ids:
        raise SystemExit("%s: human_FGZ.csv and human_SF.csv list different records" % folder)
    forms = {r["record_id"]: (r, s) for r, s in zip(fgz, sf)}
    sheets = (("Agreed", "Decision (both)", "agreed"), ("Disagreements", "Consensus", "resolved"))
    decided = {}
    for name, column, basis in sheets:
        reviewers = ["FGZ", "SF"] if basis == "resolved" else []
        for row in _sheet(xlsx, name, ["#", "Record ID", column] + reviewers + list(TEXT_COLUMNS)):
            rid = row["Record ID"]
            if rid not in forms:
                raise SystemExit("%s: %s sheet has unknown record %r" % (xlsx, name, rid))
            if rid in decided:
                raise SystemExit("%s: %s appears more than once" % (xlsx, rid))
            form, other = forms[rid]
            pair = (form["decision"], other["decision"])
            if basis == "agreed" and (pair[0] != pair[1] or row[column].lower() != pair[0]):
                raise SystemExit("%s: %s is on Agreed as %r but the forms say FGZ %s, SF %s" % (
                    xlsx, rid, row[column], *pair))
            if basis == "resolved" and (pair[0] == pair[1] or (row["FGZ"].lower(), row["SF"].lower()) != pair):
                raise SystemExit("%s: %s reviewer decisions differ from the forms (FGZ %s, SF %s)" % (xlsx, rid, *pair))
            changed = [k for h, k in TEXT_COLUMNS.items() if row[h] != form[k].strip()]
            if row["#"] != form["order"]:
                changed.insert(0, "order")
            if changed:
                raise SystemExit("%s: %s %s differs from the form" % (xlsx, rid, ", ".join(changed)))
            decision = row[column].lower()
            if decision not in DECISIONS:
                raise SystemExit("%s: %s has consensus %r (need include, exclude or unsure)" % (xlsx, rid, row[column]))
            decided[rid] = {"order": form["order"], "record_id": rid, "decision": decision, "basis": basis,
                            "note": row.get("Consensus note", "")}
    missing = [rid for rid in ids if rid not in decided]
    if missing:
        raise SystemExit("%s: %d records missing from both sheets (e.g. %s)" % (xlsx, len(missing), missing[0]))
    rows = [decided[rid] for rid in ids]
    _write(folder / "consensus.csv", CONSENSUS_FIELDS, rows)
    counts = {basis: sum(r["basis"] == basis for r in rows) for basis in ("agreed", "resolved")}
    counts.update({d: sum(r["decision"] == d for r in rows) for d in DECISIONS})
    return counts


def _count(ids):
    return "%d (%s)" % (len(ids), ", ".join(ids)) if ids else "0"


def _pct(x):
    return "n/a" if x is None else "%.1f%%" % (100 * x)


def score(args):
    set_rows = _read(args.set)
    ids = [r["record_id"] for r in set_rows]
    consensus = _decisions(args.consensus, ids)
    lines = ["# Calibration score (title/abstract)", "",
             "Run: `%s`. Set: %d records (%d reference). Consensus: `%s`." % (
                 args.run, len(ids), sum(int(r["is_reference"]) for r in set_rows), args.consensus), ""]
    forms = [Path(args.set).parent / ("human_%s.csv" % who) for who in ("FGZ", "SF")]
    if all(f.exists() for f in forms):
        a, b = (_decisions(f, ids) for f in forms)
        binary = [[("exclude" if d[rid] == "exclude" else "keep") for rid in ids] for d in (a, b)]
        lines += ["FGZ vs SF agreement: kappa %.2f (include/exclude/unsure), %.2f (exclude vs keep)." % (
            kappa([a[rid] for rid in ids], [b[rid] for rid in ids]), kappa(*binary)), ""]
    lines += ["| Reader | Ref. RCT missed | Enriched missed | Specificity | Sensitivity | Parse failures | Gate |",
              "|---|---|---|---|---|---|---|"]
    for reader in args.readers:
        results = load_results(args.run, reader)
        absent = [rid for rid in ids if rid not in results]
        if absent:
            raise SystemExit("%s has no answer for %d calibration records (e.g. %s)" % (reader, len(absent), absent[0]))
        answers = {rid: (results[rid]["result"] or {}).get("decision") for rid in ids}
        result = score_reader(set_rows, consensus, answers)
        verdict = gate(result)
        failed = [name for name, ok in verdict["checks"].items() if not ok]
        lines.append("| %s | %s | %s | %s | %s | %s | %s |" % (
            reader, _count(result["reference_rct_missed_ids"]), _count(result["enriched_missed_ids"]),
            _pct(result["specificity"]),
            _pct(result["sensitivity"]), _pct(result["parse_failure_rate"]),
            "PASS" if verdict["pass"] else "FAIL (%s)" % "; ".join(failed)))
    text = "\n".join(lines) + "\n"
    (Path(args.run) / "calibration_score.md").write_text(text, encoding="utf-8")
    print(text)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    d = sub.add_parser("draw")
    d.add_argument("--seed", type=int, default=SEED)
    d.add_argument("--n", type=int, default=100)
    d.add_argument("--out", default=str(OUT))
    s = sub.add_parser("score")
    s.add_argument("--run", required=True)
    s.add_argument("--set", default=str(OUT / "set.csv"))
    s.add_argument("--consensus", default=str(OUT / "consensus.csv"))
    s.add_argument("--readers", nargs="+", default=list(READERS))
    f = sub.add_parser("form")
    f.add_argument("--xlsx", required=True)
    f.add_argument("--who", required=True, choices=("FGZ", "SF"))
    f.add_argument("--out", default=str(OUT))
    f.add_argument("--correct", action="append", default=[], metavar="RECORD_ID=DECISION",
                   help="decision for a misspelled cell, as the reviewer confirmed it; never overrides a valid one")
    f.add_argument("--fill", action="append", default=[], metavar="RECORD_ID=DECISION",
                   help="decision for a cell the reviewer left blank and gave afterwards (repeatable)")
    c = sub.add_parser("consensus")
    c.add_argument("--xlsx", required=True)
    c.add_argument("--out", default=str(OUT))
    args = parser.parse_args(argv)
    if args.command == "consensus":
        counts = import_consensus(args.xlsx, args.out)
        print("consensus: %d records (%d agreed, %d resolved; %s) -> %s" % (
            counts["agreed"] + counts["resolved"], counts["agreed"], counts["resolved"],
            ", ".join("%s %d" % (d, counts[d]) for d in DECISIONS), Path(args.out) / "consensus.csv"))
        return 0
    if args.command == "score":
        return score(args)
    if args.command == "form":
        form_path = Path(args.out) / ("human_%s.csv" % args.who)
        if any("=" not in item for item in args.fill + args.correct):
            parser.error("--fill and --correct take RECORD_ID=DECISION")
        fill = dict(item.split("=", 1) for item in args.fill)
        correct = dict(item.split("=", 1) for item in args.correct)
        counts = import_form(args.xlsx, form_path, fill=fill, correct=correct)
        print("%s: %d records (%s) -> %s" % (args.who, sum(counts.values()),
                                             ", ".join("%s %d" % kv for kv in counts.items()), form_path))
        for rid, decision in fill.items():
            print("  %s: blank in the spreadsheet, filled as %s" % (rid, decision.strip().lower()))
        for rid, decision in correct.items():
            print("  %s: misspelled in the spreadsheet, corrected to %s" % (rid, decision.strip().lower()))
        return 0
    out = Path(args.out)
    if (out / "set.csv").exists():
        print("ERROR: %s already exists; the calibration set is drawn once (human forms may be in progress)"
              % (out / "set.csv"), file=sys.stderr)
        return 2
    records = load_records(RECORDS, ABSTRACTS)
    rows = draw(records, _read(REFS), n=args.n, seed=args.seed)
    write_forms(rows, out)
    meta = {"seed": args.seed, "n_random": args.n, "n_reference": sum(r["is_reference"] for r in rows),
            "records_sha256": hashlib.sha256(Path(RECORDS).read_bytes()).hexdigest(),
            "drawn": datetime.date.today().isoformat()}
    (out / "draw.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print("calibration set: %d records (%d random + %d reference), seed %d -> %s" % (
        len(rows), args.n, meta["n_reference"], args.seed, out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
