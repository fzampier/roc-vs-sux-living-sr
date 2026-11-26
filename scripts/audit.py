"""Check (b): the human audit of automated title/abstract exclusions (protocol, Selection process).

Frames (changes log, 2026-10-05): records all three readers excluded (route all_exclude), and records Claude's
adjudication excluded (routes adjudicated or third_kept), pooled across batches and leaving out records decided by
FGZ's review. Draws: random.Random(seed).sample over the frame's record ids sorted in ascending order (all of them if
the frame is smaller). The two samples go on one blind sheet, shuffled with the same seed, in the calibration form
layout so `calibration.py form --out <folder>` imports the returned spreadsheet. Writes human_<who>.csv, key.csv
(frame and batch of each record; not for the reviewer) and ids.txt. Standard library only.
"""
import argparse
import csv
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from calibration import FORM_FIELDS, _write  # noqa: E402
from review import shuffled  # noqa: E402
from screen_ta import ABSTRACTS, load_records  # noqa: E402

SEED = 20261005
SIZES = {"all_three_excluded": 200, "adjudicator_excluded": 50}


def frames(rows):
    """Record ids of automated exclusions in each frame, from screening/ta_final.csv rows."""
    out = {"all_three_excluded": [], "adjudicator_excluded": []}
    for r in rows:
        if r["review"] or r["final"] != "exclude":
            continue
        if r["route"] == "all_exclude":
            out["all_three_excluded"].append(r["record_id"])
        elif r["route"] in ("adjudicated", "third_kept") and r["automated"] == "exclude":
            out["adjudicator_excluded"].append(r["record_id"])
    return out


def draw(ids, n, seed=SEED):
    ids = sorted(ids)
    return random.Random(seed).sample(ids, min(n, len(ids)))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--final", default="screening/ta_final.csv")
    parser.add_argument("--records", action="append", required=True, help="records file of a batch (repeatable)")
    parser.add_argument("--out", required=True, help="folder, e.g. screening/audit-2026-10-05")
    parser.add_argument("--who", default="FGZ")
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args(argv)
    with open(args.final, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    batch = {r["record_id"]: r["batch"] for r in rows}
    sample = []
    for frame, ids in frames(rows).items():
        picked = draw(ids, SIZES[frame], args.seed)
        sample += [(rid, frame) for rid in picked]
        print("%s: frame %d, drawn %d" % (frame, len(ids), len(picked)))
    texts = {}
    for path in args.records:
        texts.update({r["record_id"]: r for r in load_records(path, ABSTRACTS)})
    order = shuffled(sample, args.seed)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    _write(out / ("human_%s.csv" % args.who), FORM_FIELDS,
           [dict(texts[rid], order=i, decision="", note="") for i, (rid, _) in enumerate(order, 1)])
    _write(out / "key.csv", ["order", "record_id", "batch", "frame"],
           [{"order": i, "record_id": rid, "batch": batch[rid], "frame": frame} for i, (rid, frame) in enumerate(order, 1)])
    (out / "ids.txt").write_text("".join(rid + "\n" for rid, _ in order), encoding="utf-8")
    print("audit: %d records, seed %d -> %s" % (len(order), args.seed, out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
