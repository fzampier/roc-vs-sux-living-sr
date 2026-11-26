"""Minimal NCBI E-utilities client for PubMed (standard library only; Python 3.9).

All calls are POST requests (long queries) and stay under NCBI's limit of 3 requests per second.
"""
import json
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
MIN_INTERVAL = 0.4
MAX_ESEARCH = 10000
_last = [0.0]


def _post(endpoint, params):
    """POST to an E-utilities endpoint and return the body; retries on 429 and 5xx."""
    data = urllib.parse.urlencode(params).encode("utf-8")
    for attempt in range(5):
        wait = MIN_INTERVAL - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        try:
            request = urllib.request.Request(BASE + endpoint, data=data)
            with urllib.request.urlopen(request, timeout=90) as response:
                body = response.read().decode("utf-8")
            _last[0] = time.time()
            return body
        except urllib.error.HTTPError as err:
            _last[0] = time.time()
            if err.code in (429, 500, 502, 503) and attempt < 4:
                time.sleep(2 ** attempt)
                continue
            raise
    raise RuntimeError("E-utilities: retries exhausted")


def query_problems(result):
    """Problems PubMed reported for a query: unmatched or ignored terms."""
    problems = []
    for key in ("phrasesnotfound", "fieldsnotfound"):
        for item in (result.get("errorlist") or {}).get(key) or []:
            problems.append("%s: %s" % (key, item))
    for key in ("phrasesignored", "quotedphrasesnotfound"):
        for item in (result.get("warninglist") or {}).get(key) or []:
            problems.append("%s: %s" % (key, item))
    return problems


def esearch(term, ids=True):
    """Run a PubMed query. Returns (count, pmids, problems). ids=False fetches the count only (no cap)."""
    body = _post("esearch.fcgi", {"db": "pubmed", "term": term, "retmode": "json",
                                  "retmax": MAX_ESEARCH if ids else 0})
    result = json.loads(body)["esearchresult"]
    if "ERROR" in result:
        raise ValueError("PubMed error: %s" % result["ERROR"])
    count = int(result["count"])
    if ids and count > MAX_ESEARCH:
        raise ValueError("query returns %d records (> %d)" % (count, MAX_ESEARCH))
    return count, list(result.get("idlist", [])), query_problems(result)


def elink(pmids, linkname):
    """PMIDs linked from `pmids` via `linkname`, e.g. 'pubmed_pubmed_citedin' or 'pubmed_pubmed_refs'."""
    if not pmids:
        return []
    body = _post("elink.fcgi", {"dbfrom": "pubmed", "db": "pubmed", "id": ",".join(pmids),
                                "linkname": linkname, "retmode": "json"})
    found = set()
    for linkset in json.loads(body).get("linksets", []):
        for db in linkset.get("linksetdbs") or []:
            if db.get("linkname") == linkname:
                found.update(str(x) for x in db.get("links", []))
    return sorted(found, key=int)


def esummary(pmids):
    """{pmid: {'title', 'pubdate', 'doi', 'source', 'first_author'}}, fetched in batches of 200."""
    out = {}
    for i in range(0, len(pmids), 200):
        body = _post("esummary.fcgi", {"db": "pubmed", "id": ",".join(pmids[i:i + 200]), "retmode": "json"})
        result = json.loads(body).get("result", {})
        for uid in result.get("uids", []):
            record = result[uid]
            doi = ""
            for article_id in record.get("articleids", []):
                if article_id.get("idtype") == "doi":
                    doi = article_id.get("value", "")
            authors = record.get("authors") or [{}]
            out[uid] = {"title": record.get("title", ""), "pubdate": record.get("pubdate", ""),
                        "doi": doi, "source": record.get("source", ""),
                        "first_author": authors[0].get("name", "").split(" ")[0]}
    return out


def efetch_medline(pmids):
    """MEDLINE-format text (title, abstract, MeSH) for PMIDs, fetched in batches of 200."""
    parts = []
    for i in range(0, len(pmids), 200):
        parts.append(_post("efetch.fcgi", {"db": "pubmed", "id": ",".join(pmids[i:i + 200]),
                                           "rettype": "medline", "retmode": "text"}))
    return "\n".join(parts)
