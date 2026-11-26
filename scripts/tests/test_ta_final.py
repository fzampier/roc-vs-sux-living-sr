import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ta_final  # noqa: E402


def row(rid, final, route="all_exclude", is_reference="0"):
    return {"record_id": rid, "final": final, "route": route, "is_reference": is_reference}


class Combine(unittest.TestCase):
    def test_review_replaces_the_automated_decision(self):
        rows = [row("PM1", "exclude"), row("PM2", "PI", "adjudicated"), row("PM3", "PI", "third_kept"),
                row("PM4", "include", "agree_include"), row("PM5", "exclude")]
        review = {"PM1": "include", "PM2": "exclude", "PM3": "unsure"}
        out = ta_final.combine({"main": rows}, review, kept_references=set())
        self.assertEqual([(r["record_id"], r["final"], r["basis"]) for r in out],
                         [("PM1", "include", "FGZ review"), ("PM2", "exclude", "FGZ review"),
                          ("PM3", "include", "FGZ review (unsure)"), ("PM4", "include", "automated"),
                          ("PM5", "exclude", "automated")])
        self.assertEqual(out[0]["batch"], "main")

    def test_unsure_record_without_a_review_decision_fails_loudly(self):
        with self.assertRaises(SystemExit):
            ta_final.combine({"main": [row("PM2", "PI", "adjudicated")]}, {}, kept_references=set())

    def test_check_a_keeps_a_kept_reference_record(self):
        out = ta_final.combine({"main": [row("PM9", "exclude", is_reference="1")]}, {}, kept_references={"PM9"})
        self.assertEqual((out[0]["final"], out[0]["basis"]), ("include", "check (a)"))


class ReadReviews(unittest.TestCase):
    def test_several_review_files_merge_and_a_record_in_two_fails(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            a, b, c = (Path(tmp) / n for n in ("a.csv", "b.csv", "c.csv"))
            a.write_text("record_id,decision\nPM1,exclude\n", encoding="utf-8")
            b.write_text("record_id,decision,note\nCI2,unsure,x\n", encoding="utf-8")
            c.write_text("record_id,decision\nPM1,include\n", encoding="utf-8")
            self.assertEqual(ta_final.read_reviews([a, b]), {"PM1": "exclude", "CI2": "unsure"})
            with self.assertRaises(SystemExit):
                ta_final.read_reviews([a, c])


if __name__ == "__main__":
    unittest.main()
