"""Match an Ovid Embase RIS export against the search reference set (PMID, then DOI, then title)."""
import argparse
import csv
import html
import re
import sys
from pathlib import Path

TAG = re.compile(r"^([A-Z][A-Z0-9])  -\s?(.*)$")
DOI = re.compile(r"10\.\d{4,9}/[^\s\"<>]+", re.I)
PMID_FIELDS = ("ID", "PM", "U2", "U3", "C2")
TITLE_FIELDS = ("T1", "TI")
DOI_FIELDS = ("DO", "UR", "L2", "L3", "M3")  # fields that hold the record's own DOI, not cited ones
DOI_PREFIXES = ("https://doi.org/", "http://doi.org/", "https://dx.doi.org/", "http://dx.doi.org/", "doi:")


def parse_ris(text):
    records, current, last = [], {}, None
    for line in text.splitlines():
        tagged = TAG.match(line)
        if tagged:
            tag, value = tagged.group(1), tagged.group(2).strip()
            if tag == "ER":
                if current:
                    records.append(current)
                current, last = {}, None
                continue
            current.setdefault(tag, []).append(value)
            last = tag
        elif last is not None and line.strip():
            current[last][-1] = (current[last][-1] + " " + line.strip()).strip()
    if current:
        records.append(current)
    return records


def norm_doi(value):
    v = value.strip().lower()
    for prefix in DOI_PREFIXES:
        if v.startswith(prefix):
            v = v[len(prefix):]
    return v.strip().rstrip(".")


def norm_title(value):
    return re.sub(r"[^a-z0-9]+", " ", html.unescape(value).lower()).strip()


def record_keys(record):
    pmids = {v.strip() for f in PMID_FIELDS for v in record.get(f, []) if re.fullmatch(r"\d{7,8}", v.strip())}
    dois = {norm_doi(v) for v in record.get("DO", []) if v.strip()}
    for field in DOI_FIELDS:
        for value in record.get(field, []):
            dois.update(norm_doi(hit) for hit in DOI.findall(value))
    titles = {norm_title(v) for f in TITLE_FIELDS for v in record.get(f, []) if v.strip()}
    return pmids, dois, titles


def match(rows, records):
    pmids, dois, titles = set(), set(), set()
    for record in records:
        p, d, t = record_keys(record)
        pmids |= p
        dois |= d
        titles |= t
    out = []
    for row in rows:
        how = "MISS"
        if (row.get("pmid") or "").strip() in pmids and row.get("pmid"):
            how = "pmid"
        elif row.get("doi") and norm_doi(row["doi"]) in dois:
            how = "doi"
        elif row.get("title") and norm_title(row["title"]) in titles:
            how = "title"
        out.append(dict(row, matched_by=how))
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ris", required=True)
    parser.add_argument("--refs", default="search/reference_set.csv")
    args = parser.parse_args(argv)
    records = parse_ris(Path(args.ris).read_text(encoding="utf-8", errors="replace"))
    with open(args.refs, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    results = match(rows, records)
    print("%d RIS records" % len(records))
    groups = {}
    for row in results:
        key = "%s/%s" % (row["set"], row["stratum"])
        group = groups.setdefault(key, [0, 0])
        group[1] += 1
        group[0] += 0 if row["matched_by"] == "MISS" else 1
    for key in sorted(groups):
        print("%-22s %d/%d" % (key, groups[key][0], groups[key][1]))
    for row in results:
        if row["matched_by"] == "MISS":
            print("  MISS %-9s %s" % (row.get("pmid", ""), row["ref_id"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
