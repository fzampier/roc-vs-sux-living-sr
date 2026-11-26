import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import eutils  # noqa: E402
from eutils import query_problems  # noqa: E402
from search_recall import expand, parse_strategy, summarize  # noqa: E402


class ParseExpand(unittest.TestCase):
    def test_ignores_comments_and_blank_lines(self):
        text = "# PubMed strategy v1\n\n#1: rocuronium[tiab]\n## note\n#2: #1 AND intubat*[tiab]\n"
        self.assertEqual(parse_strategy(text), {1: "rocuronium[tiab]", 2: "#1 AND intubat*[tiab]"})

    def test_two_digit_references_are_not_confused(self):
        lines = {i: "t%d[tiab]" % i for i in range(1, 11)}
        lines[11] = "#1 OR #10"
        self.assertEqual(expand(lines, 11), "(t1[tiab]) OR (t10[tiab])")

    def test_nested_expansion(self):
        lines = {1: "a[tiab]", 2: "#1 OR b[tiab]", 3: "#2 AND c[tiab]"}
        self.assertEqual(expand(lines, 3), "((a[tiab]) OR b[tiab]) AND c[tiab]")

    def test_forward_reference_rejected(self):
        with self.assertRaises(ValueError):
            expand({1: "#2", 2: "x[tiab]"}, 1)

    def test_duplicate_line_rejected(self):
        with self.assertRaises(ValueError):
            parse_strategy("#1: a\n#1: b\n")

    def test_undefined_line_rejected(self):
        with self.assertRaises(KeyError):
            expand({1: "a", 3: "#2 OR a"}, 3)


class Summarize(unittest.TestCase):
    ROWS = [
        {"ref_id": "marsch2011", "pmid": "21846380", "set": "development", "stratum": "RCT"},
        {"ref_id": "curasmur2019", "pmid": "31846014", "set": "development", "stratum": "RCT"},
        {"ref_id": "registry_only", "pmid": "", "set": "heldout", "stratum": "RCT"},
        {"ref_id": "april2018", "pmid": "29747958", "set": "heldout", "stratum": "NRS"},
    ]

    def test_recall_by_group_and_missing_pmid_not_counted(self):
        report = summarize(self.ROWS, ["21846380", "29747958", "999"])
        self.assertEqual(report["groups"]["development/RCT"], {"hits": 1, "total": 2, "recall": 0.5})
        self.assertEqual(report["groups"]["heldout/NRS"], {"hits": 1, "total": 1, "recall": 1.0})
        self.assertNotIn("heldout/RCT", report["groups"])
        status = {r["ref_id"]: r["status"] for r in report["detail"]}
        self.assertEqual(status["registry_only"], "not_in_pubmed")
        self.assertEqual(status["curasmur2019"], "miss")


class QueryProblems(unittest.TestCase):
    def test_ignored_and_unmatched_terms_are_reported(self):
        result = {
            "errorlist": {"phrasesnotfound": ["rocuronum[tiab]"], "fieldsnotfound": []},
            "warninglist": {"phrasesignored": ["of"], "quotedphrasesnotfound": ['"crash inducton"'],
                            "outputmessages": ["No items found."]},
        }
        problems = query_problems(result)
        self.assertIn("phrasesnotfound: rocuronum[tiab]", problems)
        self.assertIn("phrasesignored: of", problems)
        self.assertIn('quotedphrasesnotfound: "crash inducton"', problems)

    def test_clean_result_has_no_problems(self):
        self.assertEqual(query_problems({"count": "5", "idlist": []}), [])


class EsearchCap(unittest.TestCase):
    """Per-line counts of broad lines (e.g. the RCT filter) exceed 10,000 and must not crash the run."""

    def setUp(self):
        self._orig = eutils._post
        eutils._post = lambda endpoint, params: json.dumps({"esearchresult": {"count": "50000", "idlist": []}})

    def tearDown(self):
        eutils._post = self._orig

    def test_count_only_query_allows_large_counts(self):
        self.assertEqual(eutils.esearch("x", ids=False)[0], 50000)

    def test_id_query_refuses_to_truncate(self):
        with self.assertRaises(ValueError):
            eutils.esearch("x")


if __name__ == "__main__":
    unittest.main()
