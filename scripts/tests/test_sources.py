import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ris_recall import parse_ris  # noqa: E402
from sources import author_key, from_embase, from_medline, parse_medline, title_key  # noqa: E402

MEDLINE = """
PMID- 35037125
OWN - NLM
DP  - 2022 Jun
TI  - Incidence and factors associated with out-of-hospital peri-intubation cardiac
      arrest: a secondary analysis of the CURASMUR trial.
AB  - BACKGROUND: Peri-intubation cardiac arrest
      is rare.
FAU - Gil-Jardiné, Benjamin
AU  - Gil-Jardiné B
FAU - Combes, Xavier
LA  - eng
PT  - Journal Article
PT  - Randomized Controlled Trial
LID - 10.1007/s11739-021-02903-9 [doi]
AID - S0000-0000(22)00001-1 [pii]
AID - 10.1007/S11739-021-02903-9 [doi]
TA  - Intern Emerg Med

PMID- 99999999
DP  - 2023
TI  - Erratum: rocuronium dosing.
PT  - Published Erratum
"""

EMBASE = """TY  - JOUR
DB  - Embase <1974 to 1979>
AN  - 9000001
ID  - 38704
T1  - Preoperative arrhythmias in ophthalmological surgery
A1  - de Jong A.
Y1  - 1979//
N2  - An abstract.
JA  - Br. J. Anaesth.
LA  - English
PT  - Article
DO  - https://dx.doi.org/10.1/ABC
ER  -
TY  - JOUR
DB  - Embase Clinical Trials
AN  - NCT06184945
ID  - not-a-pmid
T1  - A registry record
A1  - Anonymous.
Y1  - 2023//
PT  - Clinical Trial
ER  -
TY  - JOUR
DB  - Embase
AN  - 9000003
T1  - An abstract at a congress
A1  - Smith J.R.
Y1  - 2020//
PT  - Conference Abstract
ER  -
TY  - JOUR
DB  - Embase
AN  - 9000004
T1  - Corrigendum to a trial
A1  - Smith J.R.
Y1  - 2021//
PT  - Erratum
ER  -
"""


class Medline(unittest.TestCase):
    def setUp(self):
        self.raw = parse_medline(MEDLINE)
        self.rec = from_medline(self.raw[0])

    def test_splits_records_on_blank_lines(self):
        self.assertEqual([r["PMID"][0] for r in self.raw], ["35037125", "99999999"])

    def test_joins_wrapped_lines(self):
        self.assertTrue(self.rec["title"].endswith("cardiac arrest: a secondary analysis of the CURASMUR trial."))
        self.assertEqual(self.rec["abstract"], "BACKGROUND: Peri-intubation cardiac arrest is rare.")

    def test_identifiers_year_and_author(self):
        r = self.rec
        self.assertEqual((r["src"], r["src_id"], r["pmid"]), ("pubmed", "pubmed:35037125", "35037125"))
        self.assertEqual(r["doi"], "10.1007/s11739-021-02903-9")
        self.assertEqual(r["year"], "2022")
        self.assertEqual(r["author"], "Gil-Jardiné, Benjamin")
        self.assertEqual(r["author_key"], "giljardine")
        self.assertEqual(r["journal"], "Intern Emerg Med")
        self.assertEqual(r["pub_type"], "Journal Article; Randomized Controlled Trial")
        self.assertEqual(r["pub_class"], "other")

    def test_published_erratum_class_and_missing_fields(self):
        r = from_medline(self.raw[1])
        self.assertEqual(r["pub_class"], "erratum")
        self.assertEqual((r["doi"], r["abstract"], r["author_key"]), ("", "", ""))


class Embase(unittest.TestCase):
    def setUp(self):
        self.recs = [from_embase(r) for r in parse_ris(EMBASE)]

    def test_short_pmid_doi_year_author(self):
        r = self.recs[0]
        self.assertEqual((r["src"], r["src_id"], r["pmid"]), ("embase", "embase:9000001", "38704"))
        self.assertEqual(r["doi"], "10.1/abc")
        self.assertEqual(r["year"], "1979")
        self.assertEqual(r["author_key"], "dejong")
        self.assertEqual(r["abstract"], "An abstract.")
        self.assertEqual(r["journal"], "Br. J. Anaesth.")
        self.assertEqual(r["pub_class"], "other")

    def test_registry_record_with_non_numeric_id_and_anonymous_author(self):
        r = self.recs[1]
        self.assertEqual((r["pmid"], r["author_key"], r["pub_class"]), ("", "", "registry"))

    def test_conference_and_erratum_classes(self):
        self.assertEqual([r["pub_class"] for r in self.recs[2:]], ["conference", "erratum"])


class Keys(unittest.TestCase):
    def test_title_key_folds_accents_case_and_punctuation(self):
        self.assertEqual(title_key("Gil-Jardiné: [A Trial]."), title_key("gil jardine a trial"))
        self.assertEqual(title_key("Gil-Jardiné"), "gil jardine")

    def test_author_key_formats(self):
        self.assertEqual(author_key("Gil-Jardiné, Benjamin"), "giljardine")
        self.assertEqual(author_key("Gil-Jardine B."), "giljardine")
        self.assertEqual(author_key("Naik R.P."), "naik")
        self.assertEqual(author_key("Anonymous."), "")
        self.assertEqual(author_key(""), "")


if __name__ == "__main__":
    unittest.main()
