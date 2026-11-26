"""Run a numbered PubMed strategy; report hits per line and recall against the reference set.

Strategy file format: lines '#<n>: <query>' define line n, and '#k' inside a query refers to an earlier line k.
All other lines (blank, '# comment', '## note') are ignored.
"""
import argparse
import csv
import datetime
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import eutils  # noqa: E402

LINE = re.compile(r"^#(\d+):\s*(.+)$")
REF = re.compile(r"#(\d+)")


def parse_strategy(text):
    lines = {}
    for raw in text.splitlines():
        match = LINE.match(raw.strip())
        if match:
            n = int(match.group(1))
            if n in lines:
                raise ValueError("line #%d defined twice" % n)
            lines[n] = match.group(2).strip()
    if not lines:
        raise ValueError("no '#<n>:' strategy lines found")
    return lines


def expand(lines, n):
    if n not in lines:
        raise KeyError("line #%d is not defined" % n)

    def substitute(match):
        k = int(match.group(1))
        if k >= n:
            raise ValueError("line #%d refers to #%d (only earlier lines allowed)" % (n, k))
        return "(" + expand(lines, k) + ")"

    return REF.sub(substitute, lines[n])


def load_reference_set(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def summarize(rows, retrieved):
    """Hit/miss per row and recall by '<set>/<stratum>'. Rows without a PMID are reported but not counted."""
    retrieved = set(retrieved)
    detail, groups = [], {}
    for row in rows:
        pmid = (row.get("pmid") or "").strip()
        status = "not_in_pubmed" if not pmid else ("hit" if pmid in retrieved else "miss")
        detail.append(dict(row, status=status))
        if status == "not_in_pubmed":
            continue
        group = groups.setdefault("%s/%s" % (row["set"], row["stratum"]), {"hits": 0, "total": 0})
        group["total"] += 1
        group["hits"] += 1 if status == "hit" else 0
    for group in groups.values():
        group["recall"] = round(group["hits"] / group["total"], 4)
    return {"detail": detail, "groups": groups}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strategy", default="search/pubmed.txt")
    parser.add_argument("--refs", default="search/reference_set.csv")
    parser.add_argument("--final", type=int, help="final line number (default: highest)")
    parser.add_argument("--out", help="run JSON path (default: search/runs/pubmed-<date>.json)")
    parser.add_argument("--allow-warnings", action="store_true")
    args = parser.parse_args(argv)

    lines = parse_strategy(Path(args.strategy).read_text(encoding="utf-8"))
    final = args.final or max(lines)
    per_line, problems = {}, {}
    for n in sorted(lines):
        count, _, line_problems = eutils.esearch(expand(lines, n), ids=False)
        per_line[n] = count
        if line_problems:
            problems[n] = line_problems
    count, pmids, _ = eutils.esearch(expand(lines, final))
    report = summarize(load_reference_set(args.refs), pmids)
    run = {"date": datetime.datetime.now().isoformat(timespec="seconds"), "strategy": args.strategy,
           "final_line": final, "final_count": count, "per_line": per_line, "problems": problems,
           "groups": report["groups"], "detail": report["detail"]}
    out = Path(args.out or "search/runs/pubmed-%s.json" % datetime.date.today().isoformat())
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(run, indent=2, ensure_ascii=False), encoding="utf-8")

    for n in sorted(per_line):
        print("#%-3d %8d" % (n, per_line[n]))
    print("final #%d: %d records -> %s" % (final, count, out))
    for key, group in sorted(report["groups"].items()):
        print("%-22s %d/%d" % (key, group["hits"], group["total"]))
    for row in report["detail"]:
        if row["status"] != "hit":
            print("  %-13s %-9s %s" % (row["status"].upper(), row.get("pmid", ""), row.get("ref_id", "")))
    if problems:
        print("PubMed reported problems:\n" + json.dumps(problems, indent=1))
        if not args.allow_warnings:
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
