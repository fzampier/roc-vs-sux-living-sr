"""Fill empty doi/first_author/year/title cells in search/reference_set.csv from PubMed esummary."""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import eutils  # noqa: E402

PATH = Path(sys.argv[1] if len(sys.argv) > 1 else "search/reference_set.csv")


def main():
    with PATH.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        fields, rows = reader.fieldnames, list(reader)
    meta = eutils.esummary([r["pmid"] for r in rows if r["pmid"]])
    for row in rows:
        m = meta.get(row["pmid"])
        if not m:
            continue
        row["doi"] = row["doi"] or m["doi"]
        row["year"] = row["year"] or m["pubdate"][:4]
        row["title"] = row["title"] or m["title"]
        row["first_author"] = row["first_author"] or m["first_author"]
    with PATH.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print("filled %d rows" % len(rows))


if __name__ == "__main__":
    main()
