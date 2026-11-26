import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ris_recall import match, norm_doi, norm_title, parse_ris, record_keys  # noqa: E402

FIXTURE = """TY  - JOUR
DB  - Embase
AN  - 649405583
ID  - 31846014
T1  - Effect of Rocuronium vs Succinylcholine on Endotracheal Intubation Success Rate
DO  - 10.1001/jama.2019.18254
ER  - 

TY  - JOUR
DB  - Embase
AN  - 612345678
T1  - Succinylcholine versus rocuronium for rapid sequence intubation in
      intensive care: a prospective, randomized controlled trial
DO  - https://doi.org/10.1186/CC10367
ER  -

TY  - JOUR
DB  - Embase
AN  - 700000001
T1  - Emergency Department Intubation Success With Succinylcholine Versus Rocuronium: A National Emergency Airway Registry Study
"""

ROWS = [
    {"ref_id": "curasmur2019", "pmid": "31846014", "doi": "10.1001/jama.2019.18254", "title": "x"},
    {"ref_id": "marsch2011", "pmid": "21846380", "doi": "10.1186/cc10367", "title": "y"},
    {"ref_id": "april2018", "pmid": "29747958", "doi": "",
     "title": "Emergency Department Intubation Success With Succinylcholine Versus Rocuronium: "
              "A National Emergency Airway Registry Study."},
    {"ref_id": "fuller2022", "pmid": "35866657", "doi": "10.1097/x", "title": "Awareness With Paralysis"},
]


class RisParsing(unittest.TestCase):
    def test_parse_handles_wrapped_title_and_missing_final_er(self):
        records = parse_ris(FIXTURE)
        self.assertEqual(len(records), 3)
        self.assertTrue(records[1]["T1"][0].endswith("intensive care: a prospective, randomized controlled trial"))

    def test_embase_accession_is_not_a_pmid(self):
        pmids, _, _ = record_keys(parse_ris(FIXTURE)[0])
        self.assertEqual(pmids, {"31846014"})

    def test_doi_normalisation(self):
        self.assertEqual(norm_doi("https://doi.org/10.1186/CC10367."), "10.1186/cc10367")
        self.assertEqual(norm_doi("doi:10.1001/JAMA.2019.18254"), "10.1001/jama.2019.18254")

    def test_title_normalisation_ignores_case_punctuation_and_entities(self):
        self.assertEqual(norm_title("Rocuronium &amp; Sux: A Trial."), norm_title("rocuronium & sux a trial"))

    def test_doi_cited_in_a_note_is_not_a_match(self):
        commentary = parse_ris("TY  - JOUR\nT1  - Comment on a trial\nN1  - See doi:10.1186/cc10367\nER  - \n")
        result = {r["ref_id"]: r["matched_by"] for r in match(ROWS[1:2], commentary)}
        self.assertEqual(result, {"marsch2011": "MISS"})

    def test_match_by_pmid_doi_title_and_miss(self):
        result = {r["ref_id"]: r["matched_by"] for r in match(ROWS, parse_ris(FIXTURE))}
        self.assertEqual(result, {"curasmur2019": "pmid", "marsch2011": "doi",
                                  "april2018": "title", "fuller2022": "MISS"})


if __name__ == "__main__":
    unittest.main()
