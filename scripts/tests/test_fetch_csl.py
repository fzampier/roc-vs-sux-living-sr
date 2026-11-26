import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fetch_csl import apply_corrections, retag, single_hit  # noqa: E402


class FetchCsl(unittest.TestCase):
    def test_single_hit_returns_the_pmid(self):
        self.assertEqual(single_hit(["123"], "q"), "123")

    def test_zero_or_many_hits_raise(self):
        with self.assertRaises(LookupError):
            single_hit([], "q")
        with self.assertRaises(LookupError):
            single_hit(["1", "2"], "q")

    def test_retag_sets_id_and_keeps_fields(self):
        item = retag({"id": "pmid:123", "title": "T", "PMID": "123"}, "tran2015")
        self.assertEqual(item["id"], "tran2015")
        self.assertEqual(item["title"], "T")

    def test_corrections_set_fields_and_rename_families(self):
        items = [{"id": "a", "page": "", "author": [{"family": "Aggarawal", "given": "N"}]}, {"id": "b", "page": "1"}]
        apply_corrections(items, {"a": {"set": {"page": "9"}, "rename_family": {"Aggarawal": "Aggarwal"}}})
        self.assertEqual(items[0]["page"], "9")
        self.assertEqual(items[0]["author"][0]["family"], "Aggarwal")
        self.assertEqual(items[1], {"id": "b", "page": "1"})


if __name__ == "__main__":
    unittest.main()
