"""INSPECT-SR support file for one randomised trial: facts for the two assessors, no judgement (protocol v1.1).

Plan docs/superpowers/plans/2026-10-06-fulltext-eligibility.md, Task 8. For each study group in
screening/fulltext/retrieval.csv it collects post-publication notices (PubMed MEDLINE comment, erratum, retraction and
expression-of-concern fields; Crossref works that update the report's DOI), the trial registrations named in the
reports against those held, with the registered fields, and an empty "Recomputed statistics" section that a fresh
Claude subagent completes with stats_check.py. FGZ and SF make every judgement.
Usage: python3 scripts/inspect_support.py build --study marsch2011
"""
import argparse
import csv
import datetime
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import eutils  # noqa: E402
import fulltext  # noqa: E402

ROOT = fulltext.ROOT
OUT = ROOT / "screening" / "inspect-sr" / "support"
ID_PATTERNS = [r"NCT\s?\d{8}", r"ISRCTN\s?\d{8}", r"CTRI/\d{4}/\d{2,3}/\d{6}", r"(?<![\d-])\d{4}-\d{6}-\d{2}(?![\d-])",
               r"ChiCTR[-A-Z]*\d{6,}", r"ACTRN\s?\d{14}", r"DRKS\s?\d{8}", r"IRCT\d{6,}N\d+", r"UMIN\s?\d{9}",
               r"jRCT\w{6,}", r"KCT\s?\d{7}", r"TCTR\s?\d{11}", r"PACTR\s?\d{15}"]
ID_RE = re.compile("|".join("(%s)" % p for p in ID_PATTERNS))
NOTICE_TAGS = {"EIN": "erratum in", "RIN": "retraction in", "ECI": "expression of concern in", "CIN": "comment in",
               "CRI": "corrected and republished in", "UIN": "update in", "ROF": "retraction of",
               "EFR": "erratum for", "RRI": "retracted and republished in"}
CROSSREF = "https://api.crossref.org/works?filter=updates:%s&rows=50"
ISRCTN_NS = {"i": "http://www.67bricks.com/isrctn"}


def trial_ids(text):
    seen = []
    for match in ID_RE.finditer(text or ""):
        found = re.sub(r"\s", "", match.group(0))
        if found not in seen:
            seen.append(found)
    return seen


def pubmed_notices(medline_text):
    """[(kind, citation)] from MEDLINE notice fields, continuation lines joined."""
    notices, current = [], None
    for line in (medline_text or "").splitlines():
        tag = re.match(r"^([A-Z]{2,4})\s*- (.*)$", line)
        if tag:
            current = None
            if tag.group(1) in NOTICE_TAGS:
                current = [NOTICE_TAGS[tag.group(1)], tag.group(2).strip()]
                notices.append(current)
        elif current is not None and line.startswith("      "):
            current[1] += " " + line.strip()
    return [tuple(n) for n in notices]


def _get_json(url, open_url=None, sleep=time.sleep, attempts=5):
    """GET JSON; HTTP 429 and 503 are retried, waiting Retry-After (or 2^n s, at most 60 s)."""
    request = urllib.request.Request(url, headers={"User-Agent": "nmb-rsi-sr review tooling (python urllib)"})
    for attempt in range(1, attempts + 1):
        try:
            with (open_url or urllib.request.urlopen)(request, timeout=60) as response:
                return json.loads(response.read())
        except urllib.error.HTTPError as exc:
            if exc.code not in (429, 503) or attempt == attempts:
                raise
            try:
                wait = float((exc.headers or {}).get("Retry-After"))
            except (TypeError, ValueError):
                wait = float(2 ** attempt)
            sleep(min(wait, 60.0))


def crossref_updates(doi, get=None):
    """Crossref works that update this DOI (retractions, corrections, expressions of concern)."""
    if not doi:
        return []
    data = (get or _get_json)(CROSSREF % urllib.parse.quote(doi, safe="/"))
    out = []
    for item in data.get("message", {}).get("items", []):
        for update in item.get("update-to", []):
            if update.get("DOI", "").lower() == doi.lower():
                parts = (update.get("updated", {}).get("date-parts") or [[]])[0]
                out.append({"type": update.get("type", ""), "notice_doi": item.get("DOI", ""),
                            "date": "-".join("%02d" % p if i else str(p) for i, p in enumerate(parts))})
    return out


def ctgov_fields(obj):
    p = obj.get("protocolSection", {})
    status, design = p.get("statusModule", {}), p.get("designModule", {})
    enrol = design.get("enrollmentInfo", {})
    outcomes = p.get("outcomesModule", {}).get("primaryOutcomes", [])
    arms = p.get("armsInterventionsModule", {}).get("armGroups", [])
    return {"registered": status.get("studyFirstSubmitDate", ""),
            "start": status.get("startDateStruct", {}).get("date", ""),
            "completion": status.get("completionDateStruct", {}).get("date", ""),
            "status": status.get("overallStatus", ""),
            "allocation": design.get("designInfo", {}).get("allocation", ""),
            "enrolment": "%s (%s)" % (enrol.get("count", ""), enrol.get("type", "")) if enrol else "",
            "primary outcomes": "; ".join("%s (%s)" % (o.get("measure", ""), o.get("timeFrame", ""))
                                          for o in outcomes),
            "arms": "; ".join(a.get("label", "") for a in arms),
            "results posted": "yes" if obj.get("hasResults") else "no"}


def isrctn_fields(xml_text):
    """Registered fields from an ISRCTN API record. The record has no arms and no overall status."""
    trial = ET.fromstring(xml_text).find(".//i:trial", ISRCTN_NS)

    def text(path):
        node = trial.find(path, ISRCTN_NS)
        return " ".join((node.text or "").split()) if node is not None else ""

    number = trial.find("i:isrctn", ISRCTN_NS)
    assigned = number.get("dateAssigned", "")[:10] if number is not None else ""
    final, target = text("i:participants/i:totalFinalEnrolment"), text("i:participants/i:targetEnrolment")
    outcome = text("i:trialDescription/i:primaryOutcome") or "; ".join(
        " ".join((o.text or "").split()) for o in trial.findall("i:trialDescription/i:primaryOutcomes/*", ISRCTN_NS))
    drugs, described = text("i:interventions/i:intervention/i:drugNames"), text(
        "i:interventions/i:intervention/i:description")
    return {"registered": "%s (date ISRCTN assigned)" % assigned if assigned else "",
            "start": text("i:participants/i:recruitmentStart")[:10],
            "completion": text("i:trialDesign/i:overallEndDate")[:10],
            "status": text("i:participants/i:recruitmentStatusOverride"),
            "allocation": text("i:trialDesign/i:secondaryStudyDesign") or text("i:trialDesign/i:studyDesign"),
            "enrolment": "; ".join(v for v in ("%s (final)" % final if final else "",
                                               "%s (target)" % target if target else "") if v),
            "primary outcomes": outcome,
            "interventions": ": ".join(v for v in (drugs, described) if v),
            "results posted": "yes" if text("i:results/i:basicReport") else "no"}


def read_registration(path):
    return path.read_text(encoding="utf-8")


def support_markdown(study, reports, notices, updates, registrations, named_ids, today=None):
    today = today or datetime.date.today().isoformat()
    out = ["# INSPECT-SR support file: %s" % study, "",
           "Prepared by Claude on %s for FGZ and SF, who assess the trial independently with INSPECT-SR "
           "(protocol v1.1). This file collects facts; it makes no INSPECT-SR judgement." % today, "",
           "## Reports", ""]
    for r in reports:
        out.append("- %s: %s %s, %s (%s%s)" % (r["record_id"], r["first_author"], r["year"], r["title"], r["kind"],
                                               ", PMID %s" % r["pmid"] if r.get("pmid") else ""))
    out += ["", "## Post-publication notices", ""]
    for r in reports:
        found = ["  - PubMed: %s: %s" % n for n in notices.get(r["record_id"], [])]
        found += ["  - Crossref: %s, %s (%s)" % (u["type"], u["notice_doi"], u["date"])
                  for u in updates.get(r["record_id"], [])]
        out.append("- %s (PubMed notice fields; Crossref works updating DOI %s):" % (r["record_id"], r.get("doi") or
                                                                                     "none"))
        out += found or ["  - None found."]
    out += ["", "## Registration", "",
            "Registration numbers named in the reports: %s." % (", ".join(named_ids) or "none"), ""]
    for rid, fields in registrations.items():
        out += ["### %s (held)" % rid, "", "| Registered field | Registry | Report |", "|---|---|---|"]
        out += ["| %s | %s | |" % (key, value or "not given") for key, value in fields.items()]
        out.append("")
    if not registrations:
        out += ["No registration record is held for this study.", ""]
    out += ["## Recomputed statistics", "",
            "To be completed by a fresh Claude subagent with `scripts/stats_check.py`: each comparison the report "
            "tests, the reported p-value and the p-value recomputed from the reported counts or summary statistics.",
            "", "| Comparison | Reported data | Reported p | Recomputed p (test) |", "|---|---|---|---|", "",
            "## Integer-data consistency (GRIM and GRIMMER)", "",
            "To be completed by a fresh Claude subagent with `scripts/stats_check.py` (INSPECT-SR check 4.8): whether "
            "each printed mean, mean with SD, or percentage of integer data is possible for its n.", "",
            "---", "This file collects facts for the assessors. It makes no INSPECT-SR judgement."]
    return "\n".join(out) + "\n"


def notices_by_pmid(pmids, medline=None):
    """{pmid: [(kind, citation)]} from one MEDLINE fetch."""
    text = (medline or eutils.efetch_medline)(pmids) if pmids else ""
    out = {}
    for block in re.split(r"\n(?=PMID- )", text):
        pmid = re.match(r"PMID- (\d+)", block.strip())
        if pmid:
            out[pmid.group(1)] = pubmed_notices(block)
    return out


def build(study, rows, medline=None, crossref=None):
    reports = [r for r in rows if r["study_group"] == study and r["kind"] == "article" and r["status"].startswith("held")]
    regs = [r for r in rows if r["study_group"] == study and r["kind"] == "registration"]
    if not reports:
        raise SystemExit("no held article in study group %r" % study)
    pmids = [r["pmid"] for r in reports if r["pmid"]]
    by_pmid = notices_by_pmid(pmids, medline)
    notices = {r["record_id"]: by_pmid.get(r["pmid"], []) for r in reports}
    updates = {r["record_id"]: crossref_updates(r["doi"], get=crossref) for r in reports}
    named = []
    for r in reports:
        for found in trial_ids(fulltext.read_text(r["record_id"])):
            if found not in named:
                named.append(found)
    registrations = {}
    for r in regs:
        path = fulltext.PAPERS / r["file"]
        if path.name.endswith("_ctgov.json"):
            registrations[path.name.split("_")[0]] = ctgov_fields(json.loads(read_registration(path)))
        elif path.name.endswith("_isrctn.xml"):
            registrations[path.name.split("_")[0]] = isrctn_fields(read_registration(path))
        else:
            registrations[path.name.rsplit("_", 1)[0]] = {"record": r["file"] + " (see the file)"}
    return support_markdown(study, reports, notices, updates, registrations, named)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["build"])
    parser.add_argument("--study", required=True)
    args = parser.parse_args(argv)
    rows = list(csv.DictReader(open(fulltext.RETRIEVAL, encoding="utf-8")))
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / (args.study + ".md")
    path.write_text(build(args.study, rows), encoding="utf-8")
    print("wrote", path.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
