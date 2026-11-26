"""Build the held-out candidate pool for search validation from citation links of seed papers."""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import eutils  # noqa: E402

SEEDS = [
    ("citedin", "31846014", "CURASMUR 2019"),
    ("citedin", "21846380", "Marsch 2011"),
    ("refs", "26512948", "Tran 2015 Cochrane"),
    ("refs", "37707379", "SCCM RSI guideline 2023"),
    ("refs", "33566462", "Pappal 2021 AWP review"),
    ("refs", "41955334", "Mendes 2026"),
    ("refs", "39387758", "DeMasi 2024"),
    ("refs", "35866657", "Fuller 2022"),
]
LINKNAME = {"citedin": "pubmed_pubmed_citedin", "refs": "pubmed_pubmed_refs"}


def main():
    with open("search/reference_set.csv", newline="", encoding="utf-8") as fh:
        known = {r["pmid"] for r in csv.DictReader(fh) if r["pmid"]}
    pool = {}
    for kind, pmid, label in SEEDS:
        links = eutils.elink([pmid], LINKNAME[kind])
        print("%-26s %-8s %4d links" % (label, kind, len(links)))
        for linked in links:
            if linked not in known:
                pool.setdefault(linked, []).append("%s:%s" % (kind, label))
    meta = eutils.esummary(sorted(pool, key=int))
    out = Path("search/heldout_pool.csv")
    with out.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["pmid", "year", "title", "sources", "decision", "reason"])
        for linked in sorted(pool, key=int):
            m = meta.get(linked, {})
            writer.writerow([linked, m.get("pubdate", "")[:4], m.get("title", ""), "; ".join(pool[linked]), "", ""])
    print("wrote %s (%d candidates)" % (out, len(pool)))


if __name__ == "__main__":
    main()
