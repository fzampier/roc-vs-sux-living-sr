"""Read the PubMed (MEDLINE) and Embase (Ovid RIS) exports into one common record shape for deduplication."""
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ris_recall import norm_doi, norm_title, parse_ris  # noqa: E402

MEDLINE_TAG = re.compile(r"^([A-Z]{2,4})\s*- (.*)$")
PMID = re.compile(r"\d{1,8}")


def fold(value):
    return unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()


def title_key(value):
    return norm_title(fold(value))


def author_key(value):
    """Letters-only surname: 'Surname, Given' (MEDLINE FAU) or 'Surname I.N.' (RIS A1); '' for anonymous."""
    v = fold(value).strip()
    if not v or v.lower().startswith("anonymous"):
        return ""
    if "," in v:
        v = v.split(",")[0]
    else:
        parts = v.split()
        if len(parts) > 1:
            v = " ".join(parts[:-1])
    return re.sub(r"[^a-z]", "", v.lower())


def parse_medline(text):
    records = []
    for block in re.split(r"\n\s*\n", text):
        record, last = {}, None
        for line in block.splitlines():
            tagged = MEDLINE_TAG.match(line)
            if tagged:
                last = tagged.group(1)
                record.setdefault(last, []).append(tagged.group(2).strip())
            elif last is not None and line.strip():
                record[last][-1] = (record[last][-1] + " " + line.strip()).strip()
        if record:
            records.append(record)
    return records


def _first(record, tag):
    values = record.get(tag) or [""]
    return values[0]


def make_record(src, src_id, pmid, doi, title, abstract, year, author, journal, pub_type, pub_class, language):
    return {"src": src, "src_id": "%s:%s" % (src, src_id), "pmid": pmid, "doi": doi, "title": title,
            "abstract": abstract, "year": year, "author": author, "author_key": author_key(author),
            "journal": journal, "pub_type": pub_type, "pub_class": pub_class, "language": language,
            "tkey": title_key(title)}


def from_medline(record):
    pmid = _first(record, "PMID")
    dois = [norm_doi(v[:-len("[doi]")]) for v in record.get("LID", []) + record.get("AID", []) if v.endswith("[doi]")]
    pub_types = record.get("PT", [])
    year = re.match(r"\d{4}", _first(record, "DP"))
    return make_record("pubmed", pmid, pmid, dois[0] if dois else "", _first(record, "TI"), _first(record, "AB"),
                       year.group(0) if year else "", _first(record, "FAU") or _first(record, "AU"),
                       _first(record, "TA"), "; ".join(pub_types),
                       "erratum" if "Published Erratum" in pub_types else "other", "; ".join(record.get("LA", [])))


def embase_class(record):
    pub_type = _first(record, "PT")
    if _first(record, "DB") == "Embase Clinical Trials":
        return "registry"
    if pub_type.startswith("Conference"):
        return "conference"
    if pub_type == "Erratum":
        return "erratum"
    return "other"


def from_embase(record):
    pmid = _first(record, "ID").strip()
    year = re.match(r"\d{4}", _first(record, "Y1"))
    doi = _first(record, "DO")
    return make_record("embase", _first(record, "AN"), pmid if PMID.fullmatch(pmid) else "", norm_doi(doi) if doi else "",
                       _first(record, "T1"), _first(record, "N2"), year.group(0) if year else "", _first(record, "A1"),
                       _first(record, "JA") or _first(record, "JF"), _first(record, "PT"), embase_class(record),
                       _first(record, "LA"))


def load_pubmed(path):
    return [from_medline(r) for r in parse_medline(Path(path).read_text(encoding="utf-8"))]


def load_embase(paths):
    recs = []
    for path in paths:
        recs.extend(from_embase(r) for r in parse_ris(Path(path).read_text(encoding="utf-8", errors="replace")))
    return recs
