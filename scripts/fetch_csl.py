"""Build <dir>/references.json (CSL-JSON) from PubMed via NCBI's Literature Citation Exporter.

Usage: python3 scripts/fetch_csl.py [dir]   (dir: protocol, the default, or manuscript)
Input <dir>/references.csv columns: key,pmid,title_query
  - pmid given        -> fetched directly
  - only title_query  -> PubMed "<title_query>"[ti] must return exactly one PMID
Non-PubMed sources live in <dir>/references_manual.json (CSL-JSON, ids = keys) and are appended unchanged.
Fixes to metadata PubMed has wrong live in <dir>/references_corrections.json and are applied last.
"""
import csv
import json
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import eutils  # noqa: E402

CTXP = "https://api.ncbi.nlm.nih.gov/lit/ctxp/v1/pubmed/?format=csl&id=%s"


def single_hit(pmids, query):
    if len(pmids) != 1:
        raise LookupError("%r matched %d PMIDs (need exactly 1): %s" % (query, len(pmids), pmids[:5]))
    return pmids[0]


def retag(item, key):
    out = dict(item)
    out["id"] = key
    return out


def apply_corrections(items, corrections):
    """Fix metadata that PubMed has wrong. corrections: {key: {"set": {field: value}, "rename_family": {old: new}}}."""
    for item in items:
        fix = corrections.get(item.get("id"))
        if not fix:
            continue
        item.update(fix.get("set", {}))
        for author in item.get("author", []):
            if author.get("family") in fix.get("rename_family", {}):
                author["family"] = fix["rename_family"][author["family"]]
    return items


def fetch_csl(pmid):
    with urllib.request.urlopen(CTXP % pmid, timeout=60) as response:
        data = json.loads(response.read().decode("utf-8"))
    time.sleep(0.4)
    return data[0] if isinstance(data, list) else data


def main(folder="protocol"):
    rows = list(csv.DictReader(open("%s/references.csv" % folder, newline="", encoding="utf-8")))
    items = []
    for row in rows:
        pmid = row["pmid"].strip()
        if not pmid:
            _, pmids, _ = eutils.esearch('"%s"[ti]' % row["title_query"].strip().rstrip("."))
            pmid = single_hit(pmids, row["title_query"])
        item = retag(fetch_csl(pmid), row["key"])
        items.append(item)
        print("%-16s %-9s %s" % (row["key"], pmid, item.get("title", "")[:90]))
    manual = Path(folder) / "references_manual.json"
    if manual.exists():
        extra = json.loads(manual.read_text(encoding="utf-8"))
        items.extend(extra)
        for item in extra:
            print("%-16s %-9s %s" % (item["id"], "manual", item.get("title", "")[:90]))
    corrections = Path(folder) / "references_corrections.json"
    if corrections.exists():
        apply_corrections(items, json.loads(corrections.read_text(encoding="utf-8")))
    (Path(folder) / "references.json").write_text(json.dumps(items, indent=1, ensure_ascii=False), encoding="utf-8")
    print("wrote %s/references.json (%d items)" % (folder, len(items)))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "protocol")
