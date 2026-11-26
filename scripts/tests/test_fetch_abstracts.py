import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fetch_abstracts import fetch  # noqa: E402

MEDLINE = {
    "11": "PMID- 11\nTI  - A trial.\nAB  - Abstract eleven.\nLID - 10.1/eleven [doi]\n",
    "12": "PMID- 12\nTI  - A letter.\n",
    "21": "PMID- 21\nTI  - Found by DOI.\nAB  - Abstract twenty-one.\nAID - 10.1/TWENTYONE [doi]\n",
    "22": "PMID- 22\nTI  - Wrong paper.\nAB  - Not this one.\nAID - 10.1/other [doi]\n",
}
SEARCH = {'"10.1/twentyone"[aid]': ["21"], '"10.1/mismatch"[aid]': ["22"], '"10.1/many"[aid]': ["21", "22"]}


def rec(rid, pmid="", doi="", abstract=""):
    return {"record_id": rid, "pmid": pmid, "doi": doi, "abstract": abstract}


class Fetch(unittest.TestCase):
    def setUp(self):
        self.searched = []

    def search(self, term):
        self.searched.append(term)
        ids = SEARCH.get(term, [])
        return len(ids), ids, []

    def efetch(self, pmids):
        return "\n\n".join(MEDLINE[p] for p in pmids)

    def run_fetch(self, records):
        return {r["record_id"]: r for r in fetch(records, search=self.search, efetch=self.efetch)}

    def test_records_with_an_abstract_are_left_alone(self):
        self.assertEqual(self.run_fetch([rec("PM11", pmid="11", abstract="Have one.")]), {})

    def test_pmid_path(self):
        out = self.run_fetch([rec("PM11", pmid="11"), rec("PM12", pmid="12")])
        self.assertEqual((out["PM11"]["how"], out["PM11"]["abstract"]), ("pmid", "Abstract eleven."))
        self.assertEqual((out["PM12"]["how"], out["PM12"]["abstract"]), ("pmid-no-abstract", ""))
        self.assertEqual(self.searched, [])

    def test_doi_path_accepts_only_a_single_hit_with_the_same_doi(self):
        out = self.run_fetch([rec("EM1", doi="10.1/twentyone"), rec("EM2", doi="10.1/mismatch"),
                              rec("EM3", doi="10.1/many"), rec("EM4", doi="10.1/none"), rec("EM5")])
        self.assertEqual((out["EM1"]["how"], out["EM1"]["pmid"], out["EM1"]["abstract"]),
                         ("doi", "21", "Abstract twenty-one."))
        self.assertEqual([out[k]["how"] for k in ("EM2", "EM3", "EM4", "EM5")],
                         ["doi-mismatch", "doi-multiple", "doi-no-hit", "no-identifier"])
        self.assertTrue(all(out[k]["abstract"] == "" for k in ("EM2", "EM3", "EM4", "EM5")))

    def test_doi_shared_with_another_record_is_not_used(self):
        # e.g. a published "Discussion" that carries its article's DOI
        out = self.run_fetch([rec("EM1", doi="10.1/twentyone"), rec("EM9", doi="10.1/TwentyOne", abstract="Article.")])
        self.assertEqual((out["EM1"]["how"], out["EM1"]["abstract"]), ("doi-shared", ""))
        self.assertEqual(self.searched, [])

    def test_output_sorted(self):
        rows = fetch([rec("PM12", pmid="12"), rec("EM5")], search=self.search, efetch=self.efetch)
        self.assertEqual([r["record_id"] for r in rows], ["EM5", "PM12"])


if __name__ == "__main__":
    unittest.main()
