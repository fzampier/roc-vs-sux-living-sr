import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import citations  # noqa: E402


def oa_work(wid, title="A trial", pmid="", doi="", year=2020, kind="article"):
    ids = {"openalex": "https://openalex.org/" + wid}
    if pmid:
        ids["pmid"] = "https://pubmed.ncbi.nlm.nih.gov/" + pmid
    return {"id": "https://openalex.org/" + wid, "doi": "https://doi.org/" + doi if doi else None, "ids": ids,
            "display_name": title, "publication_year": year, "type": kind}


def link(seed="S", direction="back", source="openalex", pmid="", doi="", openalex="", title="A trial", year="2020",
         **extra):
    return citations._link(seed, direction, source, pmid=pmid, doi=doi, openalex=openalex, title=title, year=year,
                           **extra)


class MatchKey(unittest.TestCase):
    def test_hyphens_quotes_tags_and_accents(self):
        self.assertEqual(citations.match_key("Rapid‐sequence intubation — ‘RSI’ with <i>Jöhr</i>"),
                         "rapid sequence intubation rsi with johr")
        self.assertEqual(citations.match_key("Rapid-sequence intubation--preliminary."),
                         citations.match_key("Rapid‐sequence intubation—preliminary"))

    def test_empty(self):
        self.assertEqual(citations.match_key(None), "")


class Parsing(unittest.TestCase):
    def test_openalex_work(self):
        got = citations.openalex_link(oa_work("W1", "Roc <i>vs</i> sux", pmid="123", doi="10.1/ABC"), "S", "fwd")
        self.assertEqual((got["pmid"], got["doi"], got["openalex"], got["year"], got["kind"]),
                         ("123", "10.1/abc", "W1", "2020", "article"))
        self.assertEqual((got["seed"], got["direction"], got["source"]), ("S", "fwd", "openalex"))

    def test_europepmc_entries(self):
        med = citations.europepmc_link({"source": "MED", "id": "999", "title": "T.", "pubYear": 2009,
                                         "journalAbbreviation": "Anesthesiology", "authorString": "Lee C, Jahr JS."},
                                        "S", "back")
        self.assertEqual((med["pmid"], med["year"], med["journal"], med["first_author"]),
                         ("999", "2009", "Anesthesiology", "Lee C"))
        loose = citations.europepmc_link({"title": "Unmatched reference", "pubYear": 1996, "doi": "10.2/X"}, "S", "back")
        self.assertEqual((loose["pmid"], loose["doi"]), ("", "10.2/x"))
        preprint = citations.europepmc_link({"source": "PPR", "id": "PPR1", "title": "P"}, "S", "fwd")
        self.assertEqual(preprint["pmid"], "")

    def test_inverted_index(self):
        self.assertEqual(citations.abstract_text({"Rocuronium": [0], "works": [1, 3], "well": [2]}),
                         "Rocuronium works well works")
        self.assertEqual(citations.abstract_text(None), "")


class Clustering(unittest.TestCase):
    def test_ids_and_titles_join_links(self):
        works = citations.cluster([
            link(pmid="1", openalex="W1", title="Rocuronium vs suxamethonium in RSI"),
            link(source="europepmc", pmid="1", title="Rocuronium vs suxamethonium in RSI."),
            link(seed="T", openalex="W1", doi="10.1/a"),
            link(source="europepmc", doi="10.1/A", title="Other"),
            link(source="pdf", title="Rocuronium‐vs suxamethonium in RSI", year="2021"),
            link(source="pdf", title="Rocuronium vs suxamethonium in RSI", year="1990"),
        ])
        self.assertEqual(len(works), 2)
        main = [w for w in works if w["pmid"] == "1"][0]
        self.assertEqual((main["doi"], main["openalex"]), ("10.1/a", "W1"))
        self.assertEqual(main["seeds"], {"S:back", "T:back"})
        self.assertEqual(sorted(main["sources"]), ["europepmc", "openalex", "pdf"])

    def test_short_titles_join_only_with_the_same_year_and_journal(self):
        works = citations.cluster([link(title="Editorial"), link(source="pdf", title="Editorial")])
        self.assertEqual(len(works), 2)
        works = citations.cluster([
            link(source="europepmc", title="Muscle relaxants", year="1989", journal="Clinical Anesthesia"),
            link(seed="T", source="europepmc", title="Muscle relaxants", year="1989", journal="Clinical anesthesia"),
            link(title="Muscle relaxants", year="2006", journal="Int Anesthesiol Clin")])
        self.assertEqual(sorted(len(w["links"]) for w in works), [1, 2])
        self.assertEqual(len({citations.record_id(w) for w in works}), 2)


class Classify(unittest.TestCase):
    def setUp(self):
        self.index = citations.ScreenedIndex([
            {"record_id": "PM5", "pmid": "5", "doi": "", "title": "Something screened", "year": "2010"},
            {"record_id": "EM7", "pmid": "", "doi": "10.9/z", "title": "Another", "year": "2011"},
            {"record_id": "EM8", "pmid": "", "doi": "", "title": "A comparison of succinylcholine and rocuronium",
             "other_titles": "", "year": "2000"}])

    def test_statuses(self):
        works = citations.cluster([
            link(pmid="5"), link(seed="X", doi="10.9/Z", title="Different words"),
            link(title="A comparison of succinylcholine and rocuronium.", year="2001"),
            link(title="A comparison of succinylcholine and rocuronium", year="2015"),
            link(pmid="42", title="Seed itself"), link(title=""), link(title="A brand new study of things")])
        got = {(w["pmid"] or w["doi"] or w["title"]): citations.classify(w, self.index, {"pmid:42"}) for w in works}
        self.assertEqual(got["5"], ("screened", "PM5"))
        self.assertEqual(got["10.9/z"], ("screened", "EM7"))
        self.assertEqual(got["42"], ("seed", ""))
        self.assertEqual(got[""], ("untitled", ""))
        self.assertEqual(got["A brand new study of things"], ("new", ""))
        statuses = sorted(citations.classify(w, self.index, set())[0] for w in works
                          if w["title"].startswith("A comparison"))
        self.assertEqual(statuses, ["new", "screened"])


class Records(unittest.TestCase):
    def test_pubmed_record_with_openalex_abstract_fallback(self):
        work = {"pmid": "77", "doi": "", "openalex": "W9", "title": "x", "year": "", "journal": "", "kind": "",
                "first_author": "", "seeds": {"S:back"}, "sources": {"openalex"}}
        medline = {"77": {"pmid": "77", "doi": "10.5/q", "title": "Roc vs sux", "abstract": "", "year": "1999",
                          "author": "Smith, J", "journal": "Anaesthesia", "pub_type": "Journal Article",
                          "language": "eng"}}
        row = citations.record_row(work, medline, {"W9": {"abstract_inverted_index": {"Hello": [0]}}})
        self.assertEqual(row["record_id"], "CIPM77")
        self.assertEqual((row["title"], row["year"], row["journal"], row["abstract"]),
                         ("Roc vs sux", "1999", "Anaesthesia", "Hello"))
        self.assertEqual((row["in_pubmed"], row["language"], row["source_ids"]), ("1", "eng", "back:S"))
        self.assertEqual(list(row), citations.RECORD_FIELDS)

    def test_openalex_and_title_only_records(self):
        work = {"pmid": "", "doi": "10.3/c", "openalex": "W3", "title": "Old title", "year": "2017", "journal": "",
                "kind": "article", "first_author": "", "seeds": {"A:fwd", "B:fwd"}, "sources": {"openalex"}}
        details = {"W3": {"display_name": "A study", "publication_year": 2017, "type": "article", "language": "en",
                          "primary_location": {"source": {"display_name": "Some Journal"}},
                          "authorships": [{"author": {"display_name": "Ada Lovelace"}}],
                          "abstract_inverted_index": {"Abstract": [0], "text": [1]}}}
        row = citations.record_row(work, {}, details)
        self.assertEqual(row["record_id"], "CIOAW3")
        self.assertEqual((row["title"], row["journal"], row["pub_type"], row["language"], row["first_author"]),
                         ("A study", "Some Journal", "Article", "English", "Ada Lovelace"))
        self.assertEqual((row["abstract"], row["source_ids"]), ("Abstract text", "fwd:A; fwd:B"))
        loose = {"pmid": "", "doi": "", "openalex": "", "title": "Only a title", "year": "1996",
                 "journal": "Anesth Analg", "kind": "", "first_author": "Mencke", "seeds": {"P:back"},
                 "sources": {"pdf"}}
        row = citations.record_row(loose, {}, {})
        self.assertTrue(row["record_id"].startswith("CIX"))
        self.assertEqual((row["title"], row["journal"], row["abstract"]), ("Only a title", "Anesth Analg", ""))


class Harvest(unittest.TestCase):
    def test_forward_links_only_for_included_seeds_and_cursor_paging(self):
        calls = []

        def get(url, name):
            calls.append(name)
            if url.startswith(citations.OPENALEX + "/works/pmid:"):
                return {"id": "https://openalex.org/W100", "referenced_works": ["https://openalex.org/W2"]}
            if "filter=openalex:" in url:
                return {"results": [oa_work("W2", "Referenced")]}
            if "filter=cites:" in url:
                page = 1 if "cursor=%2A" not in url else 0
                return {"results": [oa_work("W3%d" % page, "Citing %d" % page)],
                        "meta": {"next_cursor": "next" if page == 0 else None}}
            if url.endswith("/references?format=json&pageSize=1000"):
                return {"hitCount": 1, "referenceList": {"reference": [{"source": "MED", "id": "8", "title": "R"}]}}
            if url.endswith("/citations?format=json&pageSize=1000"):
                return {"hitCount": 1, "citationList": {"citation": [{"source": "MED", "id": "9", "title": "C"}]}}
            raise AssertionError(url)

        seeds = [{"label": "inc", "pmid": "1", "doi": "", "forward": True},
                 {"label": "rev", "pmid": "2", "doi": "", "forward": False}]
        links = citations.harvest(seeds, get)
        got = sorted((l["seed"], l["direction"], l["source"], l["pmid"] or l["openalex"]) for l in links)
        self.assertEqual(got, [("inc", "back", "europepmc", "8"), ("inc", "back", "openalex", "W2"),
                               ("inc", "fwd", "europepmc", "9"), ("inc", "fwd", "openalex", "W30"),
                               ("inc", "fwd", "openalex", "W31"), ("rev", "back", "europepmc", "8"),
                               ("rev", "back", "openalex", "W2")])

    def test_europepmc_list_longer_than_one_page_fails(self):
        def get(url, name):
            if "openalex" in url:
                return {"id": "https://openalex.org/W1", "referenced_works": []}
            return {"hitCount": 5000, "referenceList": {"reference": []}}

        with self.assertRaises(citations.CitationError):
            citations.harvest([{"label": "rev", "pmid": "2", "doi": "", "forward": False}], get)


class Cache(unittest.TestCase):
    def test_cached_get_reuses_files(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            hits = []

            def fetch(url):
                hits.append(url)
                return {"n": len(hits)}

            get = citations.cached_get(Path(tmp), fetch)
            self.assertEqual(get("u", "a.json"), {"n": 1})
            self.assertEqual(get("u", "a.json"), {"n": 1})
            self.assertEqual(json.loads((Path(tmp) / "a.json").read_text()), {"n": 1})
            self.assertEqual(len(hits), 1)


if __name__ == "__main__":
    unittest.main()
