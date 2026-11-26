import contextlib
import csv
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dedup import (DedupError, build_records, check_invariants, check_references, cluster, find_pairs,  # noqa: E402
                   main, read_review, review_rows, summary, write_csv, REVIEW_FIELDS)
from sources import make_record  # noqa: E402

TRIAL = "Rocuronium versus succinylcholine for rapid sequence intubation in the emergency department"


def rec(src, sid, title=TRIAL, pmid="", doi="", year="2020", author="Smith J.", cls="other", abstract="",
        journal="J Test"):
    return make_record(src, sid, pmid, doi, title, abstract, year, author, journal, "Article", cls, "English")


def rules(pairs):
    return {(i, j, rule) for i, j, rule, _key, _sim in pairs}


class Keys(unittest.TestCase):
    def test_unique_pmid_across_sources_merges_even_with_translated_title(self):
        recs = [rec("pubmed", "111", "[Rocuronium in the ICU].", pmid="111"),
                rec("embase", "E1", "The use of rocuronium in intensive care units", pmid="111")]
        auto, review = find_pairs(recs)
        self.assertEqual(rules(auto), {(0, 1, "pmid")})
        self.assertEqual(review, [])

    def test_pmid_carried_by_two_embase_records_goes_to_review(self):
        recs = [rec("pubmed", "111", "Best BETs from the Manchester Royal Infirmary", pmid="111"),
                rec("embase", "E1", "Bet 1: Is rocuronium as good as suxamethonium", pmid="111"),
                rec("embase", "E2", "Bet 2: Ketamine for agitation", pmid="111")]
        auto, review = find_pairs(recs)
        self.assertEqual(auto, [])
        self.assertEqual(rules(review), {(0, 1, "pmid-nonunique"), (0, 2, "pmid-nonunique"),
                                         (1, 2, "pmid-nonunique")})

    def test_unique_doi_merges_translated_titles(self):
        recs = [rec("pubmed", "222", "[Intubation conditions after rocuronium and succinylcholine].", pmid="222",
                    doi="10.1/x"),
                rec("embase", "E1", "Intubating conditions after rocuronium and suxamethonium", doi="10.1/x")]
        auto, _ = find_pairs(recs)
        self.assertEqual(rules(auto), {(0, 1, "doi")})

    def test_supplement_doi_shared_by_unrelated_abstracts_is_ignored(self):
        recs = [rec("embase", "E1", "Ketamine versus etomidate in sepsis", doi="10.1/supp", cls="conference"),
                rec("embase", "E2", "Pharmacist presence and time to sedation", doi="10.1/supp", cls="conference"),
                rec("embase", "E3", "Hereditary coproporphyria and anaesthesia", doi="10.1/supp", cls="conference")]
        self.assertEqual(find_pairs(recs), ([], []))

    def test_supplement_doi_with_similar_titles_goes_to_review(self):
        recs = [rec("embase", "E1", TRIAL, doi="10.1/supp", cls="conference"),
                rec("embase", "E2", TRIAL + "s", doi="10.1/supp", cls="conference", author="Jones K."),
                rec("embase", "E3", "Hereditary coproporphyria and anaesthesia", doi="10.1/supp", cls="conference")]
        _, review = find_pairs(recs)
        self.assertEqual({(i, j) for i, j, *_ in review}, {(0, 1)})
        self.assertIn(review[0][2], {"doi-nonunique", "fuzzy"})

    def test_unique_doi_with_class_conflict_goes_to_review(self):
        recs = [rec("pubmed", "222", pmid="222", doi="10.1/x"),
                rec("embase", "E1", doi="10.1/x", cls="conference")]
        auto, review = find_pairs(recs)
        self.assertEqual(auto, [])
        self.assertEqual(rules(review), {(0, 1, "doi-class")})


class Titles(unittest.TestCase):
    def test_same_title_year_author_and_class_merges(self):
        recs = [rec("pubmed", "333", pmid="333", author="Smith, John"), rec("embase", "E1", author="Smith J.")]
        auto, review = find_pairs(recs)
        self.assertEqual(rules(auto), {(0, 1, "title")})
        self.assertEqual(review, [])

    def test_journal_abbreviation_styles_still_merge(self):
        recs = [rec("pubmed", "333", pmid="333", journal="Eur J Anaesthesiol"),
                rec("embase", "E1", journal="EUR. J. ANAESTHESIOL.")]
        auto, _ = find_pairs(recs)
        self.assertEqual(rules(auto), {(0, 1, "title")})

    def test_different_journals_go_to_review(self):
        recs = [rec("embase", "E1", journal="J. Gen. Intern. Med."), rec("embase", "E2", journal="Am. J. Gastroenterol.")]
        auto, review = find_pairs(recs)
        self.assertEqual(auto, [])
        self.assertEqual(rules(review), {(0, 1, "title-review")})

    def test_differing_pmids_are_never_merged_or_listed(self):
        recs = [rec("pubmed", "333", pmid="333"), rec("embase", "E1", pmid="444")]
        self.assertEqual(find_pairs(recs), ([], []))

    def test_year_off_by_one_goes_to_review(self):
        recs = [rec("pubmed", "333", pmid="333", year="2020"), rec("embase", "E1", year="2021")]
        auto, review = find_pairs(recs)
        self.assertEqual(auto, [])
        self.assertEqual(rules(review), {(0, 1, "title-review")})

    def test_short_generic_title_goes_to_review(self):
        recs = [rec("embase", "E1", "In reply"), rec("embase", "E2", "In reply")]
        auto, review = find_pairs(recs)
        self.assertEqual(auto, [])
        self.assertEqual(rules(review), {(0, 1, "title-review")})

    def test_conflicting_dois_go_to_review(self):
        recs = [rec("embase", "E1", doi="10.1/a"), rec("embase", "E2", doi="10.1/b")]
        auto, review = find_pairs(recs)
        self.assertEqual(auto, [])
        self.assertEqual(rules(review), {(0, 1, "title-review")})

    def test_different_first_author_goes_to_review(self):
        recs = [rec("embase", "E1"), rec("embase", "E2", author="Jones K.")]
        auto, review = find_pairs(recs)
        self.assertEqual(auto, [])
        self.assertEqual(rules(review), {(0, 1, "title-review")})

    def test_registry_record_and_article_are_distinct(self):
        recs = [rec("embase", "NCT01", author="Anonymous.", cls="registry"), rec("pubmed", "333", pmid="333")]
        self.assertEqual(find_pairs(recs), ([], []))

    def test_conference_abstract_and_article_are_distinct(self):
        recs = [rec("embase", "E1", cls="conference"), rec("pubmed", "333", pmid="333")]
        self.assertEqual(find_pairs(recs), ([], []))

    def test_spelling_variant_goes_to_fuzzy_review(self):
        recs = [rec("pubmed", "333", "Rocuronium in emergency intubation: a randomised controlled trial", pmid="333"),
                rec("embase", "E1", "Rocuronium in emergency intubation: a randomized controlled trial")]
        auto, review = find_pairs(recs)
        self.assertEqual(auto, [])
        self.assertEqual(rules(review), {(0, 1, "fuzzy")})

    def test_fuzzy_ignores_years_more_than_one_apart(self):
        recs = [rec("pubmed", "333", "Rocuronium in emergency intubation: a randomised controlled trial", pmid="333",
                    year="2010"),
                rec("embase", "E1", "Rocuronium in emergency intubation: a randomized controlled trial", year="2015")]
        self.assertEqual(find_pairs(recs), ([], []))

    def test_title_edges_that_would_join_two_pmids_go_to_review(self):
        # Co-published guideline: two journals, two PMIDs, and an Embase record with neither PMID nor DOI.
        recs = [rec("pubmed", "1", pmid="1"), rec("embase", "E1", pmid="1"), rec("embase", "E2"),
                rec("embase", "E3", pmid="2")]
        auto, review = find_pairs(recs)
        self.assertEqual(rules(auto), {(0, 1, "pmid")})
        self.assertEqual(rules(review), {(0, 2, "title-conflict"), (1, 2, "title-conflict"),
                                         (2, 3, "title-conflict")})

    def test_review_pair_already_joined_by_a_key_is_dropped(self):
        recs = [rec("pubmed", "333", pmid="333", year="2020"), rec("embase", "E1", pmid="333", year="2021")]
        auto, review = find_pairs(recs)
        self.assertEqual(rules(auto), {(0, 1, "pmid")})
        self.assertEqual(review, [])


class Clustering(unittest.TestCase):
    def test_components_rooted_at_lowest_index(self):
        self.assertEqual(cluster(5, [(3, 4, "pmid", "", 1.0), (1, 4, "doi", "", 1.0)]), [0, 1, 2, 1, 1])

    def test_valid_cluster_passes(self):
        recs = [rec("pubmed", "1", pmid="1"), rec("embase", "E1", pmid="1"), rec("embase", "E2")]
        check_invariants(recs, [0, 0, 0], [])

    def test_two_pubmed_records_in_one_cluster_raise(self):
        recs = [rec("pubmed", "1", pmid="1"), rec("pubmed", "2", pmid="2")]
        with self.assertRaises(DedupError):
            check_invariants(recs, [0, 0], [])

    def test_two_pmids_in_one_cluster_raise(self):
        recs = [rec("embase", "E1", pmid="1"), rec("embase", "E2", pmid="2")]
        with self.assertRaises(DedupError):
            check_invariants(recs, [0, 0], [])

    def test_distinct_pair_merged_through_another_record_raises(self):
        recs = [rec("embase", "E1"), rec("embase", "E2"), rec("embase", "E3")]
        with self.assertRaises(DedupError):
            check_invariants(recs, [0, 0, 0], [(0, 2)])


class Records(unittest.TestCase):
    def test_pubmed_member_is_primary_and_embase_fills_gaps(self):
        recs = [rec("embase", "E2", pmid="1", doi="10.1/x", abstract="Embase abstract."),
                rec("pubmed", "1", "[Rocuronium in the ICU].", pmid="1"),
                rec("embase", "E1", "The use of rocuronium in intensive care units", pmid="1")]
        (out,) = build_records(recs, [0, 0, 0])
        self.assertEqual(out["record_id"], "PM1")
        self.assertEqual((out["in_pubmed"], out["in_embase"], out["pmid"]), (1, 1, "1"))
        self.assertEqual(out["embase_an"], "E1;E2")
        self.assertEqual(out["title"], "[Rocuronium in the ICU].")
        self.assertEqual(out["doi"], "10.1/x")
        self.assertEqual(out["abstract"], "Embase abstract.")
        self.assertEqual(out["other_titles"], TRIAL + " || The use of rocuronium in intensive care units")
        self.assertEqual(out["source_ids"], "embase:E1;embase:E2;pubmed:1")

    def test_embase_only_cluster_uses_longest_abstract_and_records_sorted(self):
        recs = [rec("embase", "9"), rec("embase", "5", abstract="short"), rec("embase", "7", abstract="longer one")]
        out = build_records(recs, [0, 1, 1])
        self.assertEqual([r["record_id"] for r in out], ["EM7", "EM9"])
        self.assertEqual((out[0]["in_pubmed"], out[0]["in_embase"], out[0]["abstract"]), (0, 1, "longer one"))


class References(unittest.TestCase):
    REFS = [{"ref_id": "trial", "pmid": "1", "doi": "10.1/x", "title": TRIAL}]

    def test_reference_in_both_sources_passes(self):
        recs = [rec("pubmed", "1", pmid="1"), rec("embase", "E1", pmid="1")]
        (row,) = check_references(build_records(recs, [0, 0]), self.REFS)
        self.assertEqual((row["record_id"], row["status"], row["other_matches"]), ("PM1", "ok", ""))

    def test_reference_in_one_source_fails(self):
        (row,) = check_references(build_records([rec("pubmed", "1", pmid="1")], [0]), self.REFS)
        self.assertTrue(row["status"].startswith("FAIL"))

    def test_missing_reference_fails_and_title_match_is_listed(self):
        (row,) = check_references(build_records([rec("embase", "E1")], [0]), self.REFS)
        self.assertTrue(row["status"].startswith("FAIL"))
        self.assertEqual(row["other_matches"], "EME1")


class Summary(unittest.TestCase):
    def test_every_review_rule_can_be_tallied(self):
        recs = [rec("pubmed", "1", pmid="1"), rec("embase", "E1"), rec("embase", "E2", pmid="2")]
        rules = ["pmid-nonunique", "doi-class", "doi-nonunique", "title-review", "title-conflict", "fuzzy"]
        review = [{"rule": rule, "decision": "distinct"} for rule in rules]
        text = summary([("in.txt", 3, "0" * 64)], recs, build_records(recs, [0, 1, 2]), [], review, [])
        for rule in rules:
            self.assertIn("| %s | 1 | 0 | 1 |" % rule, text)


class ReviewFile(unittest.TestCase):
    def test_decisions_round_trip_and_carry_over(self):
        recs = [rec("embase", "E1"), rec("embase", "E2", year="2021")]
        _, pairs = find_pairs(recs)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "review.csv"
            rows = review_rows(recs, pairs, {})
            self.assertEqual((rows[0]["a_id"], rows[0]["b_id"], rows[0]["decision"]), ("embase:E1", "embase:E2", ""))
            rows[0].update(decision="duplicate", reviewer="Claude", note="same report")
            write_csv(path, REVIEW_FIELDS, rows)
            again = review_rows(recs, pairs, read_review(path))
            self.assertEqual((again[0]["decision"], again[0]["note"]), ("duplicate", "same report"))

    def test_unknown_decision_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "review.csv"
            write_csv(path, REVIEW_FIELDS, [{"a_id": "embase:E1", "b_id": "embase:E2", "decision": "maybe"}])
            with self.assertRaises(DedupError):
                read_review(path)


MEDLINE = """PMID- 1
DP  - 2020 Jan
TI  - Rocuronium versus succinylcholine for rapid sequence intubation in the
      emergency department.
AB  - A trial.
FAU - Smith, John
PT  - Journal Article
LID - 10.1/x [doi]

PMID- 2
DP  - 2019
TI  - Ketamine for induction in sepsis: a randomised trial.
FAU - Jones, Kate
PT  - Journal Article
"""

RIS = """TY  - JOUR
DB  - Embase
AN  - 501
ID  - 1
T1  - Rocuronium versus succinylcholine for rapid sequence intubation in the emergency department
A1  - Smith J.
Y1  - 2020//
PT  - Article
ER  -
TY  - JOUR
DB  - Embase
AN  - 502
T1  - Ketamine for induction in sepsis: a randomized trial
A1  - Jones K.
Y1  - 2019//
PT  - Article
ER  -
TY  - JOUR
DB  - Embase
AN  - 503
T1  - Etomidate and adrenal suppression after intubation
A1  - Brown A.
Y1  - 2018//
N2  - Embase-only abstract.
PT  - Article
ER  -
"""

REFS = "ref_id,pmid,doi,first_author,year,title,stratum,set,source,notes\n" \
       "trial,1,10.1/x,Smith,2020,Rocuronium versus succinylcholine,RCT,development,test,\n"


class EndToEnd(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = Path(self.tmp.name)
        (d / "pubmed.txt").write_text(MEDLINE, encoding="utf-8")
        (d / "pmids.txt").write_text("# header\n1\n2\n", encoding="utf-8")
        (d / "embase.ris").write_text(RIS, encoding="utf-8")
        (d / "refs.csv").write_text(REFS, encoding="utf-8")
        self.out = d / "screening"
        self.argv = ["--pubmed", str(d / "pubmed.txt"), "--pmid-list", str(d / "pmids.txt"),
                     "--embase", str(d / "embase.ris"), "--refs", str(d / "refs.csv"), "--out", str(self.out)]

    def tearDown(self):
        self.tmp.cleanup()

    def main(self):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return main(self.argv)

    def decide(self, decision):
        path = self.out / "dedup_review.csv"
        with open(path, newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        for row in rows:
            row.update(decision=decision, reviewer="Claude", note="test")
        write_csv(path, REVIEW_FIELDS, rows)

    def test_pending_review_stops_before_records(self):
        self.assertEqual(self.main(), 3)
        self.assertTrue((self.out / "dedup_review.csv").exists())
        self.assertFalse((self.out / "records.csv").exists())

    def test_completed_review_writes_sorted_outputs_and_reruns_identically(self):
        self.main()
        self.decide("duplicate")
        self.assertEqual(self.main(), 0)
        with open(self.out / "records.csv", newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        self.assertEqual([r["record_id"] for r in rows], ["EM503", "PM1", "PM2"])
        self.assertEqual([(r["in_pubmed"], r["in_embase"]) for r in rows], [("0", "1"), ("1", "1"), ("1", "1")])
        names = ["records.csv", "dedup_log.csv", "dedup_review.csv", "dedup_summary.md"]
        first = {n: (self.out / n).read_bytes() for n in names}
        self.assertEqual(self.main(), 0)
        self.assertEqual({n: (self.out / n).read_bytes() for n in names}, first)
        summary = first["dedup_summary.md"].decode()
        self.assertIn("| Duplicates removed | 2 |", summary)
        self.assertIn("| Records after deduplication | 3 |", summary)

    def test_distinct_decision_keeps_records_apart(self):
        self.main()
        self.decide("distinct")
        self.assertEqual(self.main(), 0)
        with open(self.out / "records.csv", newline="", encoding="utf-8") as fh:
            self.assertEqual(len(list(csv.DictReader(fh))), 4)

    def test_pmid_list_mismatch_is_an_error(self):
        (Path(self.tmp.name) / "pmids.txt").write_text("1\n", encoding="utf-8")
        self.assertEqual(self.main(), 2)


if __name__ == "__main__":
    unittest.main()
