"""Citation chasing (protocol, Information sources: reference lists of included studies and relevant reviews are
screened, and forward citations of included studies are identified).

Seeds: the included articles in screening/fulltext/ft_final.csv (backward and forward) and the topic reviews in
REVIEWS (backward). Links come from OpenAlex (referenced works; works citing the seed) and Europe PMC (references;
citations). Reference lists deposited in neither are copied from the report's text into search/citations_pdf_refs.csv.
Linked works are joined by PMID, DOI, OpenAlex id and title, then matched against everything already screened (the
database records, both registry batches and the full-text reports). The rest become screening/citation_records.csv,
in the records.csv layout, for the usual title/abstract pipeline: PubMed records where a PMID exists (abstract from
PubMed, else OpenAlex), else OpenAlex records, else the title alone. Every API response is kept under
search/runs/citations-<date>/ and reused on re-runs, so a re-run gives the same output offline.
Usage: python3 scripts/citations.py run
Standard library only.
"""
import argparse
import csv
import hashlib
import json
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import eutils  # noqa: E402
from ris_recall import norm_doi  # noqa: E402
from sources import fold, from_medline, parse_medline  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
HARVEST_DATE = "2026-10-07"
RAW = ROOT / "search" / "runs" / ("citations-" + HARVEST_DATE)
PDF_REFS = ROOT / "search" / "citations_pdf_refs.csv"
LINKS_OUT = ROOT / "search" / "citations_links.csv"
RECORDS_OUT = ROOT / "screening" / "citation_records.csv"
FT_FINAL = ROOT / "screening" / "fulltext" / "ft_final.csv"
RETRIEVAL = ROOT / "screening" / "fulltext" / "retrieval.csv"
SCREENED = [ROOT / "screening" / f for f in ("records.csv", "registry_records.csv", "registry_records_ictrp.csv")]
OPENALEX = "https://api.openalex.org"
EUROPEPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/MED"
OA_FIELDS = "id,doi,ids,display_name,publication_year,type"
OA_DETAIL = OA_FIELDS + ",language,primary_location,authorships,abstract_inverted_index"
MIN_TITLE = 20  # shorter title keys ("Editorial", "Succinylcholine") never join or match on title alone
RECORD_FIELDS = ["record_id", "in_pubmed", "in_embase", "pmid", "embase_an", "doi", "year", "first_author", "title",
                 "other_titles", "journal", "pub_type", "language", "abstract", "source_ids"]
LINK_FIELDS = ["seed", "direction", "source", "pmid", "doi", "openalex", "year", "title", "work", "status", "matched"]
# Systematic reviews and guidelines whose question includes rocuronium versus succinylcholine for intubation
# (FGZ, 2026-10-07). Malhotra 2023 exists only as conference abstracts, without a reference list.
REVIEWS = [("perry2002", "12153887", "10.1111/j.1553-2712.2002.tb02170.x"),
           ("perry2003", "12535439", "10.1002/14651858.cd002788"),
           ("karcioglu2006", "17109670", "10.1111/j.1742-1241.2005.00685.x"),
           ("lysakowski2007", "17635392", "10.1111/j.1399-6576.2007.01367.x"),
           ("perry2008", "18425883", "10.1002/14651858.cd002788.pub2"),
           ("tran2015", "26512948", "10.1002/14651858.cd002788.pub3"),
           ("tran2017", "28654173", "10.1111/anae.13903"),
           ("decarvalho2021", "33819827", "10.1016/j.jclinane.2021.110265"),
           ("sccm2023", "37707379", "10.1097/ccm.0000000000006000"),
           ("mendes2026", "41955334", "10.1097/mej.0000000000001338")]


class CitationError(Exception):
    pass


# ---- keys and parsing ----

def match_key(title):
    """Lower-case words of a title: tags dropped, every punctuation mark (any hyphen or quote) a word break, accents
    folded."""
    text = unicodedata.normalize("NFKC", title or "").lower()
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"[^\w]+", " ", text)
    return " ".join(re.findall(r"[a-z0-9]+", fold(text)))


def _tail(url):
    return (url or "").rstrip("/").rsplit("/", 1)[-1]


def _doi(value):
    return norm_doi(value) if value else ""


def _link(seed, direction, source, pmid="", doi="", openalex="", title="", year="", journal="", kind="",
          first_author=""):
    return {"seed": seed, "direction": direction, "source": source, "pmid": pmid, "doi": _doi(doi),
            "openalex": openalex, "title": title or "", "year": str(year or ""), "journal": journal or "",
            "kind": kind or "", "first_author": first_author or ""}


def openalex_link(work, seed, direction):
    ids = work.get("ids") or {}
    return _link(seed, direction, "openalex", pmid=_tail(ids.get("pmid")), doi=work.get("doi"),
                 openalex=_tail(work.get("id")), title=work.get("display_name") or work.get("title"),
                 year=work.get("publication_year"), kind=work.get("type"))


def europepmc_link(entry, seed, direction):
    authors = (entry.get("authorString") or "").split(",")[0].strip().rstrip(".")
    return _link(seed, direction, "europepmc", pmid=entry.get("id", "") if entry.get("source") == "MED" else "",
                 doi=entry.get("doi"), title=entry.get("title"), year=entry.get("pubYear"),
                 journal=entry.get("journalAbbreviation"), first_author=authors)


def pdf_link(row):
    return _link(row["seed"], "back", "pdf", pmid=row.get("pmid", ""), doi=row.get("doi", ""), title=row["title"],
                 year=row["year"], journal=row["journal"], first_author=row["first_author"])


def abstract_text(inverted):
    """OpenAlex abstract_inverted_index ({word: [positions]}) back to text."""
    if not inverted:
        return ""
    words = sorted((pos, word) for word, positions in inverted.items() for pos in positions)
    return " ".join(word for _, word in words)


# ---- harvest ----

def _fetch_json(url):
    for attempt in range(5):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "nmb-rsi-sr citation chasing"})
            with urllib.request.urlopen(request, timeout=90) as response:
                data = json.load(response)
            time.sleep(0.15)
            return data
        except Exception as exc:  # network errors and 429/5xx: back off and retry
            error = exc
            time.sleep(3 * (attempt + 1))
    raise CitationError("%s: %s" % (url, error))


def cached_get(folder, fetch=_fetch_json):
    """get(url, name): the JSON response, kept as <folder>/<name> and read from there on later calls."""
    folder = Path(folder)

    def get(url, name):
        path = folder / name
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
        data = fetch(url)
        folder.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False, sort_keys=True), encoding="utf-8")
        return data
    return get


def _europepmc(get, pmid, kind, seed, direction):
    data = get("%s/%s/%s?format=json&pageSize=1000" % (EUROPEPMC, pmid, kind), "europepmc_%s_%s.json" % (kind, pmid))
    entries = (data.get("referenceList" if kind == "references" else "citationList") or {}).get(
        "reference" if kind == "references" else "citation", [])
    if data.get("hitCount", 0) > len(entries):
        raise CitationError("Europe PMC %s of %s: %d of %d returned (paging needed)"
                            % (kind, pmid, len(entries), data["hitCount"]))
    return [europepmc_link(entry, seed, direction) for entry in entries]


def harvest(seeds, get):
    """Links of every seed: {label, pmid, doi, forward}. Backward for all; forward only where forward is true."""
    links = []
    for seed in seeds:
        label, tag = seed["label"], (seed["pmid"] or seed["doi"]).replace("/", "_")
        ref = "pmid:" + seed["pmid"] if seed["pmid"] else "doi:" + seed["doi"]
        work = get("%s/works/%s" % (OPENALEX, ref), "openalex_seed_%s.json" % tag)
        refs = [_tail(r) for r in work.get("referenced_works", [])]
        for i in range(0, len(refs), 50):
            page = get("%s/works?per-page=50&select=%s&filter=openalex:%s" % (OPENALEX, OA_FIELDS, "|".join(refs[i:i + 50])),
                       "openalex_refs_%s_%d.json" % (tag, i))
            links += [openalex_link(w, label, "back") for w in page["results"]]
        if seed["forward"]:
            cursor, n = "*", 0
            while cursor:
                page = get("%s/works?per-page=200&select=%s&filter=cites:%s&cursor=%s"
                           % (OPENALEX, OA_FIELDS, _tail(work["id"]), urllib.parse.quote(cursor)),
                           "openalex_cites_%s_%d.json" % (tag, n))
                links += [openalex_link(w, label, "fwd") for w in page["results"]]
                cursor = page.get("meta", {}).get("next_cursor") if page["results"] else None
                n += 1
        if seed["pmid"]:
            links += _europepmc(get, seed["pmid"], "references", label, "back")
            if seed["forward"]:
                links += _europepmc(get, seed["pmid"], "citations", label, "fwd")
    return links


# ---- joining links into works ----

def _year(value):
    found = re.match(r"\d{4}", value or "")
    return found.group(0) if found else ""


def _years_close(a, b):
    a, b = _year(a), _year(b)
    return not a or not b or abs(int(a) - int(b)) <= 1


def cluster(links):
    """Works: links joined when they share a PMID, DOI or OpenAlex id, or the same title key (at least MIN_TITLE
    characters) with years at most one apart; a shorter title joins only with the same year and journal. Each work keeps the first non-empty value of each field and the set of
    seed:direction pairs and sources that reached it."""
    parent = list(range(len(links)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def union(i, j):
        parent[find(i)] = find(j)

    first = {}
    for i, l in enumerate(links):
        for key in ("pmid", "doi", "openalex"):
            if l[key]:
                if (key, l[key]) in first:
                    union(i, first[(key, l[key])])
                else:
                    first[(key, l[key])] = i
    by_title, short = {}, {}
    for i, l in enumerate(links):
        key = match_key(l["title"])
        if len(key) >= MIN_TITLE:
            by_title.setdefault(key, []).append(i)
        elif key and _year(l["year"]) and l["journal"]:
            short_key = (key, _year(l["year"]), match_key(l["journal"]))
            if short_key in short:
                union(i, short[short_key])
            else:
                short[short_key] = i
    for members in by_title.values():
        for a, i in enumerate(members):
            for j in members[a + 1:]:
                if _years_close(links[i]["year"], links[j]["year"]):
                    union(i, j)
    works = {}
    for i, l in enumerate(links):
        w = works.setdefault(find(i), {"seeds": set(), "sources": set(), "links": []})
        for key in ("pmid", "doi", "openalex", "title", "year", "journal", "kind", "first_author"):
            if l[key] and not w.get(key):
                w[key] = l[key]
        w["seeds"].add("%s:%s" % (l["seed"], l["direction"]))
        w["sources"].add(l["source"])
        w["links"].append(l)
    out = []
    for w in works.values():
        for key in ("pmid", "doi", "openalex", "title", "year", "journal", "kind", "first_author"):
            w.setdefault(key, "")
        out.append(w)
    return out


# ---- matching against what was already screened ----

class ScreenedIndex:
    """PMIDs, DOIs and title keys (with years) of records already screened, each mapped to its record id."""

    def __init__(self, rows):
        self.pmid, self.doi, self.title = {}, {}, {}
        for r in rows:
            rid = r["record_id"]
            if r.get("pmid"):
                self.pmid.setdefault(r["pmid"].strip(), rid)
            if r.get("doi"):
                self.doi.setdefault(_doi(r["doi"]), rid)
            for title in [r.get("title", "")] + [t for t in (r.get("other_titles") or "").split(" | ") if t]:
                key = match_key(title)
                if len(key) >= MIN_TITLE:
                    self.title.setdefault(key, []).append((str(r.get("year", "")), rid))

    def find(self, work):
        if work["pmid"] in self.pmid:
            return self.pmid[work["pmid"]]
        if work["doi"] in self.doi:
            return self.doi[work["doi"]]
        for link in work.get("links", [work]):
            for year, rid in self.title.get(match_key(link["title"]), []):
                if _years_close(year, link["year"]):
                    return rid
        return ""


def seed_keys(seeds):
    return {"pmid:" + s["pmid"] for s in seeds if s["pmid"]} | {"doi:" + _doi(s["doi"]) for s in seeds if s["doi"]}


def classify(work, index, seeds):
    """(status, matched record id): seed, screened, untitled (nothing to screen) or new."""
    if ("pmid:" + work["pmid"]) in seeds or ("doi:" + work["doi"]) in seeds:
        return "seed", ""
    matched = index.find(work)
    if matched:
        return "screened", matched
    if not work["title"].strip() and not work["pmid"]:
        return "untitled", ""
    return "new", ""


# ---- records for screening ----

OA_LANGUAGE = {"en": "English", "fr": "French", "de": "German", "es": "Spanish", "pt": "Portuguese", "it": "Italian",
               "ru": "Russian", "zh": "Chinese", "ja": "Japanese", "ko": "Korean", "tr": "Turkish", "pl": "Polish",
               "nl": "Dutch", "fa": "Persian", "id": "Indonesian", "hr": "Croatian", "cs": "Czech"}


def record_id(work):
    if work["pmid"]:
        return "CIPM" + work["pmid"]
    if work["openalex"]:
        return "CIOA" + work["openalex"]
    key = "|".join((match_key(work["title"]), _year(work["year"]), match_key(work["journal"])))
    return "CIX" + hashlib.sha1(key.encode("utf-8")).hexdigest()[:10]


def record_row(work, medline, details):
    """One record in the records.csv layout: PubMed where the work has a PMID (abstract from PubMed, else
    OpenAlex), else OpenAlex details, else the link's own title, year and journal."""
    oa = details.get(work["openalex"], {}) if work["openalex"] else {}
    row = {key: "" for key in RECORD_FIELDS}
    row.update(record_id=record_id(work), in_pubmed="0", in_embase="0", pmid=work["pmid"], doi=work["doi"],
               year=work["year"], first_author=work["first_author"], title=work["title"], journal=work["journal"],
               pub_type=work["kind"].replace("-", " ").capitalize(), language="",
               source_ids="; ".join(sorted("%s:%s" % tuple(reversed(s.rsplit(":", 1))) for s in work["seeds"])))
    pubmed = medline.get(work["pmid"]) if work["pmid"] else None
    if pubmed:
        row.update(in_pubmed="1", doi=pubmed["doi"] or work["doi"], year=pubmed["year"] or work["year"],
                   first_author=pubmed["author"], title=pubmed["title"] or work["title"], journal=pubmed["journal"],
                   pub_type=pubmed["pub_type"], language=pubmed["language"], abstract=pubmed["abstract"])
    elif oa:
        location = (oa.get("primary_location") or {}).get("source") or {}
        authors = oa.get("authorships") or []
        row.update(title=oa.get("display_name") or work["title"], year=str(oa.get("publication_year") or work["year"]),
                   journal=location.get("display_name") or work["journal"],
                   first_author=((authors[0].get("author") or {}).get("display_name") if authors else "") or "",
                   pub_type=(oa.get("type") or work["kind"]).replace("-", " ").capitalize(),
                   language=OA_LANGUAGE.get(oa.get("language") or "", oa.get("language") or ""))
    if not row["abstract"] and oa:
        row["abstract"] = abstract_text(oa.get("abstract_inverted_index"))
    return row


def pubmed_records(pmids, folder):
    """{pmid: sources record} from PubMed MEDLINE text, kept as <folder>/pubmed_<n>.txt."""
    out = {}
    pmids = sorted(set(pmids), key=int)
    for n, i in enumerate(range(0, len(pmids), 200)):
        path = Path(folder) / ("pubmed_%d.txt" % n)
        batch = pmids[i:i + 200]
        if not path.exists() or path.read_text(encoding="utf-8").split("\n", 1)[0] != "# " + ",".join(batch):
            path.write_text("# " + ",".join(batch) + "\n" + eutils.efetch_medline(batch), encoding="utf-8")
        for record in parse_medline(path.read_text(encoding="utf-8").split("\n", 1)[1]):
            r = from_medline(record)
            out[r["pmid"]] = r
    return out


def openalex_details(ids, get):
    out = {}
    ids = sorted(set(ids))
    for i in range(0, len(ids), 50):
        page = get("%s/works?per-page=50&select=%s&filter=openalex:%s" % (OPENALEX, OA_DETAIL, "|".join(ids[i:i + 50])),
                   "openalex_details_%d.json" % i)
        out.update({_tail(w["id"]): w for w in page["results"]})
    return out


# ---- inputs and command line ----

def _rows(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def load_seeds():
    retrieval = {r["record_id"]: r for r in _rows(RETRIEVAL)}
    seeds = [{"label": "%s:%s" % (r["study_group"], r["record_id"]), "pmid": retrieval[r["record_id"]]["pmid"],
              "doi": retrieval[r["record_id"]]["doi"], "forward": True}
             for r in _rows(FT_FINAL) if r["final"] == "include" and retrieval[r["record_id"]]["kind"] == "article"]
    seeds += [{"label": "review:" + label, "pmid": pmid, "doi": doi, "forward": False} for label, pmid, doi in REVIEWS]
    return seeds


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["run"])
    parser.parse_args(argv)
    seeds = load_seeds()
    get = cached_get(RAW)
    links = harvest(seeds, get)
    labels = {s["label"].split(":", 1)[-1]: s["label"] for s in seeds}
    links += [pdf_link(dict(r, seed=labels[r["seed_record_id"]])) for r in _rows(PDF_REFS)]
    works = cluster(links)
    index = ScreenedIndex([r for path in SCREENED for r in _rows(path)] + _rows(RETRIEVAL))
    keys = seed_keys(seeds)
    taken = {}
    for w in works:
        w["status"], w["matched"] = classify(w, index, keys)
        w["id"] = record_id(w)
        if w["status"] == "untitled":  # nothing to hash: number them so each keeps its own id in the links file
            taken[w["id"]] = taken.get(w["id"], 0) + 1
            w["id"] += "-%d" % taken[w["id"]]
    new = [w for w in works if w["status"] == "new"]
    medline = pubmed_records([w["pmid"] for w in new if w["pmid"]], RAW)
    details = openalex_details([w["openalex"] for w in new if w["openalex"]], get)
    records = sorted((record_row(w, medline, details) for w in new), key=lambda r: r["record_id"])
    ids = [r["record_id"] for r in records]
    if len(ids) != len(set(ids)):
        raise CitationError("repeated record ids in the new records")
    with open(RECORDS_OUT, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=RECORD_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    with open(LINKS_OUT, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=LINK_FIELDS, lineterminator="\n", extrasaction="ignore")
        writer.writeheader()
        for w in sorted(works, key=lambda w: w["id"]):
            for l in sorted(w["links"], key=lambda l: (l["seed"], l["direction"], l["source"])):
                writer.writerow(dict(l, work=w["id"], status=w["status"], matched=w["matched"]))
    counts = {}
    for w in works:
        counts[w["status"]] = counts.get(w["status"], 0) + 1
    print("seeds %d (%d forward); links %d; works %d: %s" % (
        len(seeds), sum(s["forward"] for s in seeds), len(links), len(works),
        ", ".join("%s %d" % kv for kv in sorted(counts.items()))))
    print("wrote %s (%d records) and %s" % (RECORDS_OUT.relative_to(ROOT), len(records), LINKS_OUT.relative_to(ROOT)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
