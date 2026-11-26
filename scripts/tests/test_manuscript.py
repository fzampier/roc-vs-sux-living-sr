import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import grade  # noqa: E402
import manuscript  # noqa: E402
import synthesis  # noqa: E402
from synthesis import read_csv  # noqa: E402


class Tokens(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v = manuscript.values()

    def test_values_match_sources(self):
        self.assertEqual(self.v["prisma.included"][0], "17")
        self.assertEqual(self.v["prisma.identified"][0], "21,054")
        results = (synthesis.OUTPUT / "rct_results.md").read_text(encoding="utf-8")
        section = results.split("## First-attempt intubation success: MID", 1)[1].split("\n## ", 1)[0]
        primary = [l for l in section.splitlines() if l.startswith("| Primary |")][0].split(" | ")
        self.assertEqual(self.v["rct.first_attempt_success.primary.or"][0], primary[2])
        final = {(r["outcome"], r["body"], r["domain"]): r["final"] for r in read_csv(grade.GRADE / "judgements.csv")}
        self.assertEqual(self.v["grade.first_attempt_success.randomised.statement"][0],
                         final[("first_attempt_success", "randomised", "statement")])
        self.assertEqual(self.v["mid.first_attempt_success"][0], "5")
        self.assertEqual(self.v["dose.curasmur.rocuronium"][0], "1.2")

    def test_every_token_has_a_source(self):
        self.assertTrue(all(value != "" and source for value, source in self.v.values()))

    def test_unknown_token(self):
        with self.assertRaises(synthesis.ScreeningError):
            manuscript.fill("{{no.such.token}}", self.v)

    def test_bare_numbers(self):
        text = "## Methods\nIn 2026 we did 3 things.\n## Results\nOdds {{prisma.included}} and 4 typed [@x2020].\n"
        self.assertEqual(manuscript.bare_numbers(text), ["4"])


class Draft(unittest.TestCase):
    def test_documents_build_and_are_deterministic(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            one, two = manuscript.build(out_dir=a, docx=False), manuscript.build(out_dir=b, docx=False)
            self.assertEqual(sorted(one), ["esm1", "esm2", "manuscript"])
            for name in one:
                text = one[name].read_bytes()
                self.assertEqual(text, two[name].read_bytes(), name)
                self.assertNotIn(b"{{", text, name)
                self.assertNotIn(b"<!-- include", text, name)
            self.assertTrue((Path(a) / "build" / "tokens.csv").exists())

    def test_include_table_options(self):
        table = manuscript.expand("<!-- include-table: screening/rob/accuracy.md :: | Source | RoB 2 overall :: "
                                  "rename=sol>GPT-6.1 Sol :: drop=ROBINS-I V2 triage -->")
        self.assertIn("| GPT-6.1 Sol |", table)
        self.assertNotIn("triage", table)

    def test_results_numbers_all_from_tokens(self):
        """Hand-typed numbers in the Results are only figure, table and analysis labels, study years, the 28-day
        time point and model versions."""
        text = (manuscript.MANUSCRIPT / "manuscript.md").read_text(encoding="utf-8")
        allowed = {"1", "1.", "2", "2,", "2.", "3.", "4", "2011", "2011.", "2026", "28", "3.0", "6.1"}
        self.assertEqual(set(manuscript.bare_numbers(text)) - allowed, set())


if __name__ == "__main__":
    unittest.main()
