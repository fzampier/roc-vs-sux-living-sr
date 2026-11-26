import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from check_protocol import REQUIRED, check  # noqa: E402

GOOD = "\n\n".join("## %s\n\nSome text." % h for h in REQUIRED)


class CheckProtocol(unittest.TestCase):
    def test_complete_document_passes(self):
        self.assertEqual(check(GOOD), [])

    def test_missing_section_is_reported(self):
        text = GOOD.replace("## Living review plan", "## Something else")
        self.assertIn("missing section: Living review plan", check(text))

    def test_placeholder_is_reported_with_line_number(self):
        problems = check(GOOD + "\n\nPROSPERO number: TBD\n")
        self.assertEqual(len(problems), 1)
        self.assertTrue(problems[0].startswith("placeholder on line"))

    def test_heading_with_pandoc_attributes_counts(self):
        text = GOOD.replace("## Data synthesis", "## Data synthesis {#synthesis}")
        self.assertEqual(check(text), [])

    def test_heading_match_is_case_insensitive(self):
        text = GOOD.replace("## Meta-biases", "## META-BIASES")
        self.assertEqual(check(text), [])


if __name__ == "__main__":
    unittest.main()
