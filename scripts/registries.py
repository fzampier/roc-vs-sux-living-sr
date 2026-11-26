"""Trial registry searches (protocol: ClinicalTrials.gov and WHO ICTRP are searched for ongoing, completed and
unpublished trials).

ctgov: query the ClinicalTrials.gov API v2, archive the raw studies with the query and date, and write the
registrations not already in screening/records.csv (Embase indexes some ClinicalTrials.gov records as EMNCT...)
as records in the same layout Embase uses for them, so the calibrated readers see the same kind of record.
ictrp: convert the WHO ICTRP portal's CSV export (run by the PI) into records. The export has no summary, so the
abstract is built from its labelled fields. Registrations sharing an identifier (NCT, EudraCT, EU CT, ISRCTN, ...)
are one trial; a trial already held is skipped, and every skipped row is logged with its reason.
Standard library only.
"""
import argparse
import csv
import datetime
import html
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RECORDS = ROOT / "screening" / "records.csv"
CTGOV_API = "https://clinicaltrials.gov/api/v2/studies"
RECORD_FIELDS = ["record_id", "in_pubmed", "in_embase", "pmid", "embase_an", "doi", "year", "first_author", "title",
                 "other_titles", "journal", "pub_type", "language", "abstract", "source_ids"]


def ctgov_record(study):
    """One registration as a record, laid out like Embase's ClinicalTrials.gov records."""
    p = study["protocolSection"]
    nct = p["identificationModule"]["nctId"]
    description = p.get("descriptionModule", {})
    abstract = "Brief Summary, " + description.get("briefSummary", "").strip()
    if description.get("detailedDescription"):
        abstract += " Detailed Description, " + description["detailedDescription"].strip()
    return {"record_id": "CT" + nct, "in_pubmed": "0", "in_embase": "0", "pmid": "", "embase_an": "", "doi": "",
            "year": p.get("statusModule", {}).get("studyFirstSubmitDate", "")[:4], "first_author": "",
            "title": p["identificationModule"].get("briefTitle", ""), "other_titles": "", "journal": "clinicaltrials.gov",
            "pub_type": "Clinical Trial", "language": "English", "abstract": abstract, "source_ids": "ctgov:" + nct}


def new_records(studies, existing):
    """Records for registrations not already present (as an Embase EMNCT record); and the NCT ids skipped."""
    have = {r["embase_an"] for r in existing if r["record_id"].startswith("EMNCT")}
    new, overlap = [], []
    for study in studies:
        nct = study["protocolSection"]["identificationModule"]["nctId"]
        if nct in have:
            overlap.append(nct)
        else:
            new.append(ctgov_record(study))
    return new, overlap


ID_PATTERNS = (  # (pattern, prefix); EU CT numbers before EudraCT numbers, which they extend
    (r"(?<!\d)(20\d{2}-5\d{5}-\d{2}-\d{2})(?!\d)", "EUCT:"),
    (r"(?<![\d-])((?:19|20)\d{2}-\d{6}-\d{2})(?![\d-]\d)", "EUDRACT:"),
    (r"(NCT\d{8})", ""), (r"(ISRCTN\d{8})", ""), (r"(ACTRN\d{14})", ""), (r"(ChiCTR(?:-[A-Z]{3}-)?\d{8,10})", ""),
    (r"(CTRI/\d{4}/\d{2,3}/\d{6})", ""), (r"(DRKS\d{8})", ""), (r"(IRCT\d+N\d+)", ""), (r"(JPRN-[A-Za-z]+\d+)", ""),
    (r"(KCT\d{7})", ""), (r"(PACTR\d{15})", ""), (r"(TCTR\d{11})", ""), (r"(RBR-[0-9a-z]{6,8})", ""),
    (r"(SLCTR/\d{4}/\d{3})", ""), (r"(NL-OMON\d+)", ""))
ICTRP_FIELDS = (("Study type", "Study type"), ("Study design", "Study design"), ("Phase", "Phase"),
                ("Countries", "Countries"), ("Condition", "Condition"), ("Intervention", "Intervention"), ("Ages", None),
                ("Inclusion criteria", "Inclusion Criteria"), ("Exclusion criteria", "Exclusion Criteria"),
                ("Primary outcome", "Primary outcome"), ("Secondary outcome", "Secondary outcome"),
                ("Target size", "Target size"), ("Recruitment status", "Recruitment Status"))


def _clean(text):
    return re.sub(r"\s+", " ", re.sub(r"(?i)<br\s*/?>", " ", html.unescape(text or ""))).strip()


def registry_ids(trial_id, secondary=""):
    """Normalised registry identifiers in a trial id and its secondary ids."""
    found = set()
    for pattern, prefix in ID_PATTERNS:
        found |= {prefix + m for m in re.findall(pattern, trial_id + " " + secondary)}
    return found or {trial_id.strip().upper()}


def ictrp_record(row):
    """One ICTRP registration as a record; the abstract is its labelled fields, empty ones left out."""
    parts = []
    for label, column in ICTRP_FIELDS:
        if column is None:
            low, high = _clean(row.get("Inclusion agemin")), _clean(row.get("Inclusion agemax"))
            value = "%s to %s" % (low or "(not stated)", high or "(not stated)") if (low or high) else ""
        else:
            value = _clean(row.get(column))
        if value:
            parts.append("%s: %s%s" % (label, value, "" if value[-1] in ".;" else "."))
    title, scientific = _clean(row.get("Public title")), _clean(row.get("Scientific title"))
    year = re.findall(r"\d{4}", row.get("Date registration", ""))
    trial_id = row["TrialID"].strip()
    return {"record_id": "IC" + trial_id, "in_pubmed": "0", "in_embase": "0", "pmid": "", "embase_an": "", "doi": "",
            "year": year[0] if year else "", "first_author": "", "title": title or scientific,
            "other_titles": scientific if scientific and scientific != title else "",
            "journal": "WHO ICTRP: " + _clean(row.get("Source Register")), "pub_type": "Trial registration",
            "language": "", "abstract": " ".join(parts), "source_ids": "ictrp:" + trial_id}


def ictrp_new_records(rows, held):
    """Records for trials not already held; rows that share an identifier are one trial (alphabetically first id kept).
    Returns (records, skipped), skipped = [{"TrialID", "reason"}]."""
    ids = [registry_ids(r["TrialID"].strip(), r.get("Secondary ID", "")) for r in rows]
    parent = list(range(len(rows)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    owner = {}
    for i, found in enumerate(ids):
        for x in found:
            if x in owner:
                parent[find(i)] = find(owner[x])
            else:
                owner[x] = i
    clusters = {}
    for i in range(len(rows)):
        clusters.setdefault(find(i), []).append(i)
    new, skipped = [], []
    for members in clusters.values():
        members.sort(key=lambda i: rows[i]["TrialID"].strip())
        known = sorted(set().union(*(ids[i] for i in members)) & held)
        keep = None if known else members[0]
        if keep is not None:
            new.append(ictrp_record(rows[keep]))
        for i in members:
            if i != keep:
                reason = ("already held (%s)" % ", ".join(known) if known
                          else "same trial as %s" % rows[keep]["TrialID"].strip())
                skipped.append({"TrialID": rows[i]["TrialID"].strip(), "reason": reason})
    return sorted(new, key=lambda r: r["record_id"]), sorted(skipped, key=lambda s: s["TrialID"])


def fetch_ctgov(query, opener=urllib.request.urlopen):
    studies, token = [], None
    while True:
        params = {"query.term": query, "pageSize": "1000", "countTotal": "true", "format": "json"}
        if token:
            params["pageToken"] = token
        page = json.load(opener(CTGOV_API + "?" + urllib.parse.urlencode(params), timeout=60))
        studies += page.get("studies", [])
        token = page.get("nextPageToken")
        if not token:
            return studies


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    c = sub.add_parser("ctgov")
    c.add_argument("--query", required=True)
    c.add_argument("--raw", required=True, help="archive of the raw API response, e.g. search/runs/ctgov-2026-10-05.json")
    c.add_argument("--records", default=str(RECORDS))
    c.add_argument("--out", required=True, help="new records, e.g. screening/registry_records.csv")
    i = sub.add_parser("ictrp")
    i.add_argument("--csv", required=True, help="the portal's CSV export, e.g. search/runs/ictrp-2026-10-05.csv")
    i.add_argument("--ctgov-raw", required=True, help="archived ClinicalTrials.gov response (its secondary ids are held)")
    i.add_argument("--records", default=str(RECORDS))
    i.add_argument("--registry", action="append", default=[], help="registry records already written (repeatable)")
    i.add_argument("--out", required=True)
    i.add_argument("--log", required=True, help="skipped rows with reasons")
    args = parser.parse_args(argv)
    if args.command == "ictrp":
        return _ictrp(args)
    retrieved = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    studies = fetch_ctgov(args.query)
    Path(args.raw).write_text(json.dumps({"source": "ClinicalTrials.gov API v2", "url": CTGOV_API, "query.term": args.query,
                                          "retrieved": retrieved, "n": len(studies), "studies": studies},
                                         ensure_ascii=False) + "\n", encoding="utf-8")
    with open(args.records, newline="", encoding="utf-8") as fh:
        existing = list(csv.DictReader(fh))
    new, overlap = new_records(studies, existing)
    with open(args.out, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=RECORD_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(sorted(new, key=lambda r: r["record_id"]))
    print("ClinicalTrials.gov %s: %d studies; %d already in %s; %d new -> %s"
          % (retrieved, len(studies), len(overlap), Path(args.records).name, len(new), args.out))
    return 0


def _ictrp(args):
    held = set()
    for path in [args.records] + args.registry:
        with open(path, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                held |= set(re.findall(r"NCT\d{8}", r["record_id"] + " " + r.get("embase_an", "")))
    for study in json.loads(Path(args.ctgov_raw).read_text(encoding="utf-8"))["studies"]:
        ident = study["protocolSection"]["identificationModule"]
        if ident["nctId"] in held:
            held |= registry_ids(ident["nctId"], " ".join(s.get("id", "") for s in ident.get("secondaryIdInfos", [])))
    with open(args.csv, newline="", encoding="utf-8-sig") as fh:
        rows = list(csv.DictReader(fh))
    new, skipped = ictrp_new_records(rows, held)
    with open(args.out, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=RECORD_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(new)
    with open(args.log, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["TrialID", "reason"], lineterminator="\n")
        writer.writeheader()
        writer.writerows(skipped)
    reasons = {}
    for s in skipped:
        key = s["reason"].split(" (")[0].split(" as ")[0]
        reasons[key] = reasons.get(key, 0) + 1
    print("ICTRP %s: %d rows; %d new records -> %s; skipped %s -> %s"
          % (Path(args.csv).name, len(rows), len(new), args.out, reasons, args.log))
    return 0


if __name__ == "__main__":
    sys.exit(main())
