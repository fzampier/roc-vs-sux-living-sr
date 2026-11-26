"""Fill missing abstracts from PubMed (protocol: retrieved from PubMed with DOI verification).

PMID known -> efetch. Otherwise DOI -> esearch "<doi>"[aid], accepted only for a single hit whose own DOI matches
and only when no other record carries the same DOI.
Writes one row per record without an abstract, found or not, to screening/abstracts_fetched.csv.
"""
import argparse
import collections
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import eutils  # noqa: E402
from ris_recall import norm_doi  # noqa: E402
from sources import from_medline, parse_medline  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ["record_id", "pmid", "how", "abstract"]


def _medline(pmids, efetch):
    if not pmids:
        return {}
    return {r["pmid"]: r for r in (from_medline(m) for m in parse_medline(efetch(sorted(set(pmids)))))}


def fetch(records, search=None, efetch=None):
    search = search or (lambda term: eutils.esearch(term))
    efetch = efetch or eutils.efetch_medline
    missing = [r for r in records if not r.get("abstract")]
    doi_count = collections.Counter(norm_doi(r["doi"]) for r in records if r.get("doi"))
    by_pmid = _medline([r["pmid"] for r in missing if r.get("pmid")], efetch)
    rows = []
    candidates = {}
    for r in missing:
        if r.get("pmid"):
            found = by_pmid.get(r["pmid"], {}).get("abstract", "")
            rows.append({"record_id": r["record_id"], "pmid": r["pmid"], "how": "pmid" if found else "pmid-no-abstract",
                         "abstract": found})
        elif r.get("doi") and doi_count[norm_doi(r["doi"])] > 1:
            # another record carries the same DOI (e.g. a published discussion of an article): ambiguous
            rows.append({"record_id": r["record_id"], "pmid": "", "how": "doi-shared", "abstract": ""})
        elif r.get("doi"):
            _count, ids, _problems = search('"%s"[aid]' % r["doi"])
            if len(ids) == 1:
                candidates[r["record_id"]] = ids[0]
            else:
                rows.append({"record_id": r["record_id"], "pmid": "",
                             "how": "doi-multiple" if ids else "doi-no-hit", "abstract": ""})
        else:
            rows.append({"record_id": r["record_id"], "pmid": "", "how": "no-identifier", "abstract": ""})
    by_doi_hit = _medline(list(candidates.values()), efetch)
    dois = {r["record_id"]: norm_doi(r["doi"]) for r in missing}
    for rid, pmid in candidates.items():
        hit = by_doi_hit.get(pmid, {})
        if hit.get("doi") and hit["doi"] == dois[rid]:
            rows.append({"record_id": rid, "pmid": pmid, "how": "doi" if hit.get("abstract") else "doi-no-abstract",
                         "abstract": hit.get("abstract", "")})
        else:
            rows.append({"record_id": rid, "pmid": "", "how": "doi-mismatch", "abstract": ""})
    return sorted(rows, key=lambda row: row["record_id"])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--records", default=str(ROOT / "screening" / "records.csv"))
    parser.add_argument("--out", default=str(ROOT / "screening" / "abstracts_fetched.csv"))
    args = parser.parse_args(argv)
    with open(args.records, newline="", encoding="utf-8") as fh:
        records = list(csv.DictReader(fh))
    rows = fetch(records)
    with open(args.out, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    tally = collections.Counter(row["how"] for row in rows)
    print("%d records without an abstract; %d filled from PubMed" % (len(rows), sum(bool(r["abstract"]) for r in rows)))
    for how, n in sorted(tally.items()):
        print("  %-17s %d" % (how, n))
    return 0


if __name__ == "__main__":
    sys.exit(main())
