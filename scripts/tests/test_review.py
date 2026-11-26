import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import review  # noqa: E402


def line(decision, fails="none"):
    return {"result": {"decision": decision, "fails": fails, "trace": False, "reason": "r"}}


class ReviewItems(unittest.TestCase):
    def test_outcomes_exclusions_and_unsure_records_are_picked(self):
        rows = [{"record_id": "PM1", "final": "exclude"}, {"record_id": "PM2", "final": "exclude"},
                {"record_id": "PM3", "final": "PI"}, {"record_id": "PM4", "final": "include"},
                {"record_id": "PM5", "final": "exclude"}]
        results = {"glm": {"PM1": line("exclude", "outcomes"), "PM2": line("exclude", "design"),
                           "PM5": line("exclude", "design")},
                   "adjudicator": {"PM5": line("exclude", "outcomes")}}
        self.assertEqual(review.review_items(rows, results),
                         [("PM1", "outcomes_exclusion"), ("PM3", "adjudicator_unsure"), ("PM5", "outcomes_exclusion")])


class Shuffle(unittest.TestCase):
    def test_order_depends_only_on_the_seed(self):
        items = [("PM%d" % i, "s") for i in range(20)]
        once = review.shuffled(items, seed=20261005)
        self.assertEqual(once, review.shuffled(list(reversed(items)), seed=20261005))
        self.assertNotEqual(once, review.shuffled(items, seed=1))
        self.assertEqual(sorted(once), sorted(items))


if __name__ == "__main__":
    unittest.main()
