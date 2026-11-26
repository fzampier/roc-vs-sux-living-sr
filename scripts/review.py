"""Human review sheet after title/abstract screening (changes log 2026-10-05).

Two kinds of record go to the reviewer together, shuffled with a recorded seed and blind to which kind each is and
to every model decision:
- outcomes_exclusion: final exclusions in which any reader or the adjudicator cited the outcomes rule (the check (a)
  remedy chosen by FGZ after Li 2021 was excluded on that rule);
- adjudicator_unsure: records the adjudicator marked unsure, which the protocol sends to FGZ.
Writes human_<who>.csv (the blank form, in the calibration form layout, so `calibration.py form --out <folder>`
imports the returned spreadsheet), key.csv (kind and batch of each record; not for the reviewer) and ids.txt.
Standard library only.
"""
import argparse
import csv
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from calibration import FORM_FIELDS, _write  # noqa: E402
from screen_ta import ABSTRACTS, load_records, load_results  # noqa: E402

SEED = 20261005
JUDGES = ("glm", "deepseek", "sol", "adjudicator")


def review_items(rows, results):
    """[(record_id, kind)] for one batch's decisions.csv rows; results maps reader name -> {record_id: line}."""
    items = []
    for row in rows:
        rid = row["record_id"]
        if row["final"] == "PI":
            items.append((rid, "adjudicator_unsure"))
        elif row["final"] == "exclude" and any(
                ((answers.get(rid) or {}).get("result") or {}).get("fails") == "outcomes" for answers in results.values()):
            items.append((rid, "outcomes_exclusion"))
    return items


def shuffled(items, seed=SEED):
    """Items in an order that depends only on the seed, not on the input order."""
    out = sorted(items)
    random.Random(seed).shuffle(out)
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", action="append", required=True, metavar="NAME:RUN:THIRD_RUN:RECORDS",
                        help="a screened batch: name, its run folder, its third-reader run folder and its records file")
    parser.add_argument("--out", required=True, help="folder for the form, e.g. screening/review-2026-10-05")
    parser.add_argument("--who", default="FGZ")
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args(argv)
    items, kinds, texts = [], {}, {}
    for spec in args.batch:
        name, run, third, records = spec.split(":")
        with open(Path(run) / "decisions.csv", newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        results = {n: load_results(run, n) for n in ("glm", "deepseek", "adjudicator")}
        results["sol"] = load_results(third, "sol")
        found = review_items(rows, results)
        items += found
        by_id = {r["record_id"]: r for r in rows}
        kinds.update({rid: (name, kind, by_id[rid]["is_reference"]) for rid, kind in found})
        texts.update({r["record_id"]: r for r in load_records(records, ABSTRACTS)})
    order = shuffled(items, args.seed)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    form = [dict(texts[rid], order=i, decision="", note="") for i, (rid, _) in enumerate(order, 1)]
    _write(out / ("human_%s.csv" % args.who), FORM_FIELDS, form)
    _write(out / "key.csv", ["order", "record_id", "batch", "kind", "is_reference"],
           [{"order": i, "record_id": rid, "batch": kinds[rid][0], "kind": kinds[rid][1], "is_reference": kinds[rid][2]}
            for i, (rid, _) in enumerate(order, 1)])
    (out / "ids.txt").write_text("".join(rid + "\n" for rid, _ in order), encoding="utf-8")
    counts = {}
    for _, kind in order:
        counts[kind] = counts.get(kind, 0) + 1
    print("review: %d records (%s), seed %d -> %s" % (len(order), counts, args.seed, out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
