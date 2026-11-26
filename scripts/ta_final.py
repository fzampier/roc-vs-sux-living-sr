"""Final title/abstract decisions: every screened batch plus FGZ's review (changes log, 2026-10-05).

For each record: the automated decision from its batch's decisions.csv, replaced by FGZ's decision where the record
was on the review sheet (include and unsure both go to full text). Check (a) is applied last: a kept reference
record (calibration consensus not exclude) that is still excluded goes to full text. Writes
screening/ta_final.csv and prints counts per batch. Standard library only.
"""
import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from screen_ta import CALIBRATION, consensus_excluded_references  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "screening" / "ta_final.csv"
FIELDS = ["record_id", "batch", "is_reference", "route", "automated", "review", "final", "basis"]


def combine(batches, review, kept_references):
    """batches: {name: decisions.csv rows}; review: {record_id: FGZ decision}; kept_references: record ids."""
    out = []
    for name, rows in batches.items():
        for r in rows:
            rid, decision = r["record_id"], review.get(r["record_id"])
            row = {"record_id": rid, "batch": name, "is_reference": r["is_reference"], "route": r["route"],
                   "automated": r["final"], "review": decision or ""}
            if decision:
                row["final"] = "exclude" if decision == "exclude" else "include"
                row["basis"] = "FGZ review" + (" (unsure)" if decision == "unsure" else "")
            elif r["final"] in ("include", "exclude"):
                row["final"], row["basis"] = r["final"], "automated"
            else:
                raise SystemExit("%s (%s) is %r with no review decision" % (rid, name, r["final"]))
            if rid in kept_references and row["final"] == "exclude":
                row["final"], row["basis"] = "include", "check (a)"
            out.append(row)
    return out


def read_reviews(paths):
    """{record_id: decision} from one or more returned review forms; a record decided in two forms is an error."""
    review = {}
    for path in paths:
        with open(path, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                if r["record_id"] in review:
                    raise SystemExit("%s is decided in more than one review file" % r["record_id"])
                review[r["record_id"]] = r["decision"]
    return review


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", action="append", required=True, metavar="NAME:RUN", help="a batch and its run folder")
    parser.add_argument("--review", action="append", required=True,
                        help="returned review form, e.g. screening/review-2026-10-05/human_FGZ.csv; repeatable")
    parser.add_argument("--out", default=str(OUT))
    args = parser.parse_args(argv)
    batches = {}
    for spec in args.batch:
        name, run = spec.split(":")
        with open(Path(run) / "decisions.csv", newline="", encoding="utf-8") as fh:
            batches[name] = list(csv.DictReader(fh))
    review = read_reviews(args.review)
    missing = sorted(set(review) - {r["record_id"] for rows in batches.values() for r in rows})
    if missing:
        raise SystemExit("review decisions for records in no batch: %s" % ", ".join(missing))
    with open(CALIBRATION / "set.csv", newline="", encoding="utf-8") as fh:
        references = {r["record_id"] for r in csv.DictReader(fh) if int(r["is_reference"])}
    kept = references - set(consensus_excluded_references(CALIBRATION))
    rows = combine(batches, review, kept)
    with open(args.out, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for name in batches:
        part = [r for r in rows if r["batch"] == name]
        counts = {}
        for r in part:
            key = (r["final"], r["basis"])
            counts[key] = counts.get(key, 0) + 1
        print("%s: %d records; %s" % (name, len(part), ", ".join("%s by %s %d" % (f, b, n) for (f, b), n in sorted(counts.items()))))
    print("final: include %d, exclude %d -> %s" % (sum(r["final"] == "include" for r in rows),
                                                  sum(r["final"] == "exclude" for r in rows), args.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
