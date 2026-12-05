import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import grade  # noqa: E402
import synthesis  # noqa: E402
from synthesis import read_csv  # noqa: E402


class Categories(unittest.TestCase):
    def test_units(self):
        """The protocol's MIDs are percentage points; the risk differences are per 1,000."""
        self.assertEqual(grade.mid_per1000("first_attempt_success"), 50)
        self.assertEqual(grade.mid_per1000("cardiac_arrest"), 10)

    def test_direction(self):
        """Fewer successes is harm; fewer harms is benefit."""
        self.assertEqual(grade.category("first_attempt_success", "-60"), grade.HARM)
        self.assertEqual(grade.category("first_attempt_success", "60"), grade.BENEFIT)
        self.assertEqual(grade.category("cardiac_arrest", "-12"), grade.BENEFIT)
        self.assertEqual(grade.category("cardiac_arrest", "12"), grade.HARM)
        self.assertEqual(grade.category("cardiac_arrest", "9.9"), grade.TRIVIAL)
        self.assertEqual(grade.category("cardiac_arrest", "10"), grade.HARM)

    def test_interval_spans(self):
        self.assertEqual(grade.interval_spans("cardiac_arrest", "-17.3", "65.6"),
                         "important benefit; trivial; important harm")
        self.assertEqual(grade.interval_spans("first_attempt_success", "-103.1", "-0.8"), "trivial; important harm")
        self.assertEqual(grade.interval_spans("hypotension", "-60.3", "-7.2"), "important benefit; trivial")


class Today(unittest.TestCase):
    """The repo's data as of 2026-11-09."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.path, cls.rows = grade.write_inputs(cls.tmp.name)
        cls.row = {(r["outcome"], r["body"]): r for r in cls.rows}
        cls.results = {r["analysis"]: r for r in read_csv(synthesis.OUTPUT / "rct_results.csv")}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_rows(self):
        """Randomised for every outcome; non-randomised for the harms of protocol Table 3."""
        self.assertEqual(len(self.rows), len(synthesis.OUTCOMES) + len(synthesis.NRS_OUTCOMES))
        self.assertNotIn(("mortality", "non_randomised"), self.row)

    def test_numbers_match_results(self):
        for (outcome, body), r in self.row.items():
            if body != "randomised" or not r["studies"]:
                continue
            res = self.results[outcome + ":primary"]
            for f in ("or_median", "or_low", "or_high", "p_rd_gt_mid", "p_rd_lt_mid", "p0_median"):
                self.assertEqual(r[f], res[f], (outcome, f))
            self.assertEqual((r["rd_median"], r["rd_low"], r["rd_high"]),
                             (res["rd_per1000_median"], res["rd_per1000_low"], res["rd_per1000_high"]))
            if r["sens9_rd_median"]:
                self.assertEqual(r["sens9_rd_median"], self.results[outcome + ":sens9"]["rd_per1000_median"])

    def test_counts_match_arms(self):
        arms = read_csv(synthesis.DATA / "rct_arms.csv")
        for (outcome, body), r in self.row.items():
            if body != "randomised" or not r["studies"]:
                continue
            for part in r["counts"].split("; "):
                study, roc, _, sux = part.split(" ")
                for agent, text in (("rocuronium", roc), ("succinylcholine", sux)):
                    arm = [a for a in arms if a["study"] == study and a["outcome"] == outcome
                           and a["counts"] == "itt" and a["agent"] == agent]
                    self.assertEqual(len(arm), 1)
                    self.assertEqual(text, "%s/%s" % (arm[0]["events"], arm[0]["total"]))

    def test_ruling6_today(self):
        """CURASMUR alone changes the MID category only for cardiac arrest and hypotension."""
        differs = sorted(o for (o, b), r in self.row.items() if r["ruling6_differs"] == "yes")
        self.assertEqual(differs, ["cardiac_arrest", "hypotension"])
        self.assertTrue(self.row[("mortality", "randomised")]["ruling6_differs"].startswith("not applicable"))

    def test_categories_today(self):
        self.assertEqual(self.row[("first_attempt_success", "randomised")]["category"], grade.TRIVIAL)
        self.assertEqual(self.row[("mortality", "randomised")]["category"], grade.HARM)
        self.assertEqual(self.row[("bradycardia_arrhythmia", "randomised")]["category"], grade.BENEFIT)

    def test_not_assessed(self):
        self.assertIn("marsch2011: not assessed", self.row[("failed_intubation_rescue", "randomised")]["rob"])
        self.assertIn("simmer2026: not assessed", self.row[("bradycardia_arrhythmia", "non_randomised")]["rob"])

    def test_blank_rows(self):
        for key in (("awareness", "randomised"), ("hyperkalaemia", "randomised"), ("hyperkalaemia", "non_randomised")):
            r = self.row[key]
            self.assertEqual((r["studies"], r["or_median"], r["rd_median"]), ("", "", ""), key)
        for (outcome, body), r in self.row.items():
            if body == "non_randomised":
                self.assertEqual((r["or_median"], r["rd_median"], r["category"]), ("", "", ""), outcome)

    def test_participants(self):
        self.assertEqual(self.row[("severe_hypoxaemia", "randomised")]["participants"], "391")
        self.assertEqual(self.row[("mortality", "randomised")]["participants"], "401")
        self.assertEqual(self.row[("mortality", "randomised")]["studies"], "marsch2011")

    def test_measured_not_reported(self):
        self.assertEqual(self.row[("anaphylaxis", "randomised")]["measured_not_reported"], "curasmur")
        self.assertEqual(self.row[("anaphylaxis", "non_randomised")]["measured_not_reported"], "")
        self.assertEqual(self.row[("hyperkalaemia", "non_randomised")]["measured_not_reported"],
                         "groth2018;laurin2000;pankey2022;wang2024")
        self.assertEqual(self.row[("cardiac_arrest", "non_randomised")]["measured_not_reported"],
                         "billups2019;groth2018")

    def test_deterministic(self):
        with tempfile.TemporaryDirectory() as other:
            again, _ = grade.write_inputs(other)
            self.assertEqual(Path(self.path).read_bytes(), Path(again).read_bytes())

    def test_judgements_untouched(self):
        """inputs writes only inputs.csv."""
        self.assertEqual(sorted(p.name for p in Path(self.tmp.name).iterdir()), ["inputs.csv"])


def _rows(outcome, body, certainty, **finals):
    """judgements.csv rows for one body: every domain, defaults not serious / none, FGZ accepting each draft."""
    domains = grade.domains(body) if certainty != grade.NO_EVIDENCE else ("certainty", "statement")
    rows = []
    for d in domains:
        value = finals.get(d, {"start": "high", "upgrading": "none", "certainty": certainty,
                               "statement": "A statement."}.get(d, "not serious"))
        rows.append({"outcome": outcome, "body": body, "domain": d, "draft": value, "draft_reason": "why",
                     "final": value, "final_reason": "FGZ 2026-11-09: accepted the draft"})
    return rows


class Validation(unittest.TestCase):
    inputs = [{"outcome": "aspiration", "body": "randomised"}, {"outcome": "awareness", "body": "non_randomised"}]

    def ok(self):
        return (_rows("aspiration", "randomised", "very low", risk_of_bias="-1", imprecision="-3")
                + _rows("awareness", "non_randomised", grade.NO_EVIDENCE))

    def test_valid(self):
        judged = grade.load_judgements(self.ok(), self.inputs)
        self.assertEqual(judged[("aspiration", "randomised")]["certainty"]["final"], "very low")

    def test_floor_and_arithmetic(self):
        self.assertEqual(grade.load_judgements(_rows("aspiration", "randomised", "low", imprecision="-2"),
                                               self.inputs[:1])[("aspiration", "randomised")]["imprecision"]["final"],
                         "-2")
        with self.assertRaises(grade.ScreeningError):
            grade.load_judgements(_rows("aspiration", "randomised", "low", imprecision="-3"), self.inputs[:1])

    def test_rejects(self):
        cases = {
            "no certainty": [r for r in self.ok() if not (r["outcome"] == "aspiration" and r["domain"] == "certainty")],
            "duplicate": self.ok() + self.ok()[:1],
            "blank final": [dict(r, final="") if r["domain"] == "inconsistency" else r for r in self.ok()],
            "unknown body": self.ok() + _rows("mortality", "randomised", grade.NO_EVIDENCE),
            "not a judgement": [dict(r, final="serious") if r["domain"] == "inconsistency" else r for r in self.ok()],
            "upgrading in a randomised body": self.ok() + [dict(self.ok()[0], domain="upgrading", final="none")],
            "domain with no evidence": self.ok() + [dict(self.ok()[-1], domain="imprecision", final="-1")],
            "not starting at High": [dict(r, final="low") if r["domain"] == "start" else r for r in self.ok()],
        }
        for label, rows in cases.items():
            with self.assertRaises(grade.ScreeningError, msg=label):
                grade.load_judgements(rows, self.inputs)

    def test_comment_optional(self):
        rows = self.ok() + [dict(self.ok()[0], domain="comment", final="A comment.")]
        self.assertIn("comment", grade.load_judgements(rows, self.inputs)[("aspiration", "randomised")])


class Display(unittest.TestCase):
    def test_names(self):
        self.assertEqual(grade.name("april2018"), "April 2018")
        self.assertEqual(grade.name("oconnell2026"), "O'Connell 2026")
        self.assertEqual(grade.name("curasmur"), "CURASMUR")
        for r in read_csv(synthesis.STUDIES):
            self.assertRegex(grade.name(r["study"]), r"^(CURASMUR|[A-Z][A-Za-z' ]+ \d{4})$")

    def test_names_leave_notes_alone(self):
        self.assertEqual(grade._names("curasmur 6/610 vs 3/616: deaths only; reported beside"),
                         "CURASMUR 6/610 vs 3/616: deaths only; reported beside")

    def test_adjusted_only(self):
        self.assertEqual(grade._adjusted("fuller2022: adjusted OR 7.22 (1.39 to 37.58), rocuronium vs succinylcholine; "
                                         "unadjusted OR 8.64 (1.11 to 67.15), rocuronium vs succinylcholine; "
                                         "bakhsh2026: unadjusted RD -0.7, succinylcholine vs rocuronium"),
                         "Fuller 2022 OR 7.22 (1.39 to 37.58)")

    def test_words(self):
        """GRADE's wording, rounded half up (FGZ 2026-11-09, option B)."""
        self.assertEqual(grade.per1000_words("-35.5"), "36 fewer")
        self.assertEqual(grade.per1000_words("55.4"), "55 more")
        self.assertEqual(grade.per1000_words("-0.1"), "0 fewer")
        self.assertEqual(grade.per1000_words("0"), "0")
        self.assertEqual(grade.rd_words("6.38", "-2.32", "80.97"), "6 more per 1,000 (2 fewer to 81 more)")

    def test_probabilities(self):
        """P(RD > MID) is benefit only for first-attempt success."""
        row = {"p_rd_gt_mid": "0.1", "p_rd_lt_mid": "0.7"}
        self.assertEqual(grade.probabilities("first_attempt_success", row), ("0.1", "0.7"))
        self.assertEqual(grade.probabilities("cardiac_arrest", row), ("0.7", "0.1"))


class Report(unittest.TestCase):
    """The repo's GRADE as of 2026-11-09: FGZ's final judgements on all 19 bodies."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.paths = grade.write_report(cls.tmp.name)
        cls.profiles, cls.sof = (p.read_text(encoding="utf-8") for p in cls.paths)
        cls.inputs = read_csv(grade.GRADE / "inputs.csv")
        cls.row = {(r["outcome"], r["body"]): r for r in cls.inputs}
        cls.judged = grade.load_judgements(read_csv(grade.GRADE / "judgements.csv"), cls.inputs)
        cls.sof_rows = grade.sof_rows(cls.inputs, cls.judged)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_inputs_current(self):
        with tempfile.TemporaryDirectory() as other:
            path, _ = grade.write_inputs(other)
            self.assertEqual(Path(path).read_bytes(), (grade.GRADE / "inputs.csv").read_bytes())

    def test_scope(self):
        """Profiles for all 19 bodies; the summary of findings for the protocol's seven outcomes (10 rows)."""
        self.assertEqual(self.profiles.count("\n### "), 19)
        self.assertEqual(len(self.sof_rows), 10)
        self.assertEqual(self.sof.count("\n| "), 11)
        self.assertEqual(len(grade.SOF_OUTCOMES), 7)
        self.assertTrue(set(grade.SOF_OUTCOMES) <= set(synthesis.OUTCOMES))

    def test_certainties_today(self):
        from collections import Counter
        self.assertEqual(Counter(own["certainty"]["final"] for own in self.judged.values()),
                         Counter({"very low": 12, "no evidence": 5, "low": 2}))
        self.assertEqual(self.judged[("first_attempt_success", "randomised")]["certainty"]["final"], "low")
        self.assertEqual(self.judged[("failed_intubation_rescue", "randomised")]["certainty"]["final"], "low")

    def test_sof_matches_rct_results(self):
        """Each randomised row's OR and RD strings are those of the Primary row in rct_results.md."""
        text = (synthesis.OUTPUT / "rct_results.md").read_text(encoding="utf-8")
        checked = 0
        for c, outcome in zip(self.sof_rows, [o for o in grade.SOF_OUTCOMES for r in self.inputs if r["outcome"] == o]):
            if c["body"] != "Randomised" or c["or"] == "—":
                continue
            section = text.split("## %s: MID" % synthesis.TITLES[outcome], 1)[1].split("\n## ", 1)[0]
            primary = [line for line in section.splitlines() if line.startswith("| Primary |")][0].split(" | ")
            self.assertEqual(c["or"], primary[2], outcome)
            r = self.row[(outcome, "randomised")]
            self.assertEqual(c["rd"], grade.rd_words(r["rd_median"], r["rd_low"], r["rd_high"]), outcome)
            shown = [float(x.replace("−", "-")) for x in re.findall(r"[−-]?\d+\.\d", primary[5])]
            for value, f in zip(shown, ("rd_median", "rd_low", "rd_high")):
                self.assertAlmostEqual(value, float(r[f]), delta=0.05, msg=(outcome, f))
            checked += 1
        self.assertEqual(checked, 5)

    def test_sof_words_today(self):
        self.assertEqual(self.sof_rows[0]["rd"], "35 fewer per 1,000 (145 fewer to 55 more)")
        self.assertEqual(self.sof_rows[4]["rd"], "0 fewer per 1,000 (48 fewer to 83 more)")

    def test_sof_probabilities(self):
        fas = [c for c in self.sof_rows if c["outcome"].startswith("First-attempt")][0]
        r = self.row[("first_attempt_success", "randomised")]
        self.assertIn("P(important benefit) %.2f; P(important harm) %.2f"
                      % (float(r["p_rd_gt_mid"]), float(r["p_rd_lt_mid"])), fas["comments"])
        arrest = [c for c in self.sof_rows if c["outcome"].startswith("Peri-intubation")][0]
        r = self.row[("cardiac_arrest", "randomised")]
        self.assertIn("P(important benefit) %.2f; P(important harm) %.2f"
                      % (float(r["p_rd_lt_mid"]), float(r["p_rd_gt_mid"])), arrest["comments"])

    def test_risk_with_succinylcholine(self):
        for c, key in ((self.sof_rows[0], ("first_attempt_success", "randomised")),
                       (self.sof_rows[2], ("cardiac_arrest", "randomised"))):
            self.assertEqual(c["risk"], "%.0f" % (1000 * float(self.row[key]["p0_median"])))

    def test_nrs_counts(self):
        nrs = self.sof_rows[3]
        self.assertEqual((nrs["body"], nrs["or"], nrs["rd"]), ("Non-randomised", "not pooled", "not pooled"))
        self.assertIn("99 events", nrs["comments"])
        for part in self.row[("cardiac_arrest", "non_randomised")]["counts"].split("; "):
            study, counts = part.split(" ", 1)
            self.assertIn("%s %s" % (grade.name(study), counts), nrs["comments"])
        self.assertNotIn("Adjusted", nrs["comments"])

    def test_events(self):
        arms = read_csv(synthesis.DATA / "rct_arms.csv")
        r = self.row[("aspiration", "randomised")]
        self.assertEqual(int(r["events"]), sum(int(a["events"]) for a in arms if a["outcome"] == "aspiration"
                                               and a["counts"] == "itt" and a["study"] in r["studies"].split(";")))
        self.assertEqual(self.row[("malignant_hyperthermia", "non_randomised")]["events"], "1")

    def test_reasons_match_numbers(self):
        """The RDs and MIDs typed into the randomised imprecision reasons equal the inputs (1 dp): a re-run of the R
        code that changes a number fails here until the reason is redone."""
        pattern = re.compile(r"RD ([+-]?\d+\.\d) per 1,000 \(([+-]?\d+\.\d) to ([+-]?\d+\.\d)\), MID (\d+)")
        checked = 0
        for (outcome, body), own in self.judged.items():
            if body != "randomised" or "imprecision" not in own:
                continue
            m = pattern.search(own["imprecision"]["draft_reason"])
            self.assertIsNotNone(m, outcome)
            r = self.row[(outcome, body)]
            self.assertEqual(tuple(float(x) for x in m.groups()[:3]),
                             tuple(round(float(r[f]), 1) for f in ("rd_median", "rd_low", "rd_high")), outcome)
            self.assertEqual(m.group(4), r["mid_per1000"], outcome)
            checked += 1
        self.assertEqual(checked, 9)

    def test_final_over_draft(self):
        """Mortality imprecision: FGZ's -3 is shown with his reason, and the certainty reason is his."""
        section = self.profiles.split("## Mortality", 1)[1].split("\n## ", 1)[0]
        self.assertIn("| Imprecision | −3 (Claude's draft −2) | FGZ 2026-11-09: −3 under the rule", section)
        certainty = [line for line in section.splitlines() if line.startswith("**Certainty")][0]
        self.assertIn("three for imprecision", certainty)
        self.assertNotIn("two for imprecision", certainty)

    def test_comments(self):
        awareness = self.sof_rows[7]
        self.assertTrue(awareness["comments"].endswith("Both studies that measured awareness point towards more "
                                                       "awareness with rocuronium."))
        # FGZ 2026-12-04: Billups 2019 inferred the risk; Fuller 2022's counts are those of its odds ratios
        self.assertIn("79 events in the 2 studies that measured the outcome. Crude counts, rocuronium vs "
                      "succinylcholine: Driver 2023 40/495 vs 26/391; Fuller 2022 12/230 vs 1/158.",
                      awareness["comments"])
        self.assertIn("Billups 2019 inferred the risk of wakeful paralysis from the timing of sedation "
                      "(33/38 vs 0/64).", awareness["comments"])
        self.assertIn("Fuller 2022: counts and odds ratios compare any rocuronium in the emergency department with "
                      "none (mostly succinylcholine).", awareness["comments"])
        self.assertIn("Adjusted: Driver 2023 OR 1.22 (0.73 to 2.05); Fuller 2022 OR 7.22 (1.39 to 37.58).",
                      awareness["comments"])
        self.assertIn("CURASMUR 6/610 vs 3/616: prehospital deaths only", self.sof_rows[1]["comments"])

    def test_deterministic(self):
        with tempfile.TemporaryDirectory() as other:
            for a, b in zip(self.paths, grade.write_report(other)):
                self.assertEqual(a.read_bytes(), b.read_bytes())

    def test_committed_outputs_current(self):
        for path in self.paths:
            self.assertEqual(path.read_bytes(), (synthesis.OUTPUT / path.name).read_bytes(), path.name)


if __name__ == "__main__":
    unittest.main()
