"""Regression guards for the final-review findings on the registered documents."""
import csv
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROTOCOL = (ROOT / "protocol/protocol.md").read_text(encoding="utf-8")
PROSPERO = (ROOT / "protocol/prospero_fields.md").read_text(encoding="utf-8")
VALIDATION = (ROOT / "search/validation.md").read_text(encoding="utf-8")


def flat(text):
    return " ".join(text.split())


class RegistrationText(unittest.TestCase):
    def test_press_second_review_is_described_as_pending(self):
        for doc in (PROTOCOL, PROSPERO):
            self.assertIn("will be completed before screening", flat(doc))
        self.assertNotIn("and a second review by SF.", flat(PROTOCOL))
        self.assertNotIn("a second review by a co-author.", flat(PROSPERO))

    def test_awareness_claim_cites_the_ed_awareness_cohort(self):
        rows = {r["key"]: r["pmid"] for r in csv.DictReader(open(ROOT / "protocol/references.csv", encoding="utf-8"))}
        self.assertEqual(rows["pappal2021"], "33485698")

    def test_priming_exclusion_is_worded_identically(self):
        phrase = "priming or timing comparisons using the same agent in both arms"
        self.assertIn(phrase, flat(PROTOCOL))
        self.assertIn(phrase, flat(PROSPERO))

    def test_prospero_does_not_claim_tran_is_the_only_synthesis(self):
        self.assertNotIn("The only synthesis", PROSPERO)

    def test_filters_are_described_with_the_documented_addition(self):
        for doc in (PROTOCOL, PROSPERO, VALIDATION):
            self.assertIn("documented changes", flat(doc))

    def test_prospero_describes_both_block_b_branches(self):
        self.assertIn("rocuronium AND succinylcholine, or any neuromuscular blocker AND harm terms", flat(PROSPERO))

    def test_demasi_odds_ratio_direction_is_stated(self):
        self.assertIn("adjusted odds ratio for succinylcholine versus rocuronium was 0.88", flat(PROTOCOL))

    def test_creutzburg_is_described_as_a_protocol(self):
        self.assertIn("a registered review protocol", flat(PROTOCOL))

    def test_reference_set_counts_reports_and_studies(self):
        self.assertIn("13 reports of 12 studies", flat(PROTOCOL))

    def test_prospero_pending_checks_use_future_tense(self):
        self.assertNotIn("are completed before screening", flat(PROSPERO))

    def test_replacement_order_is_a_preference(self):
        self.assertIn("planned order of preference", flat(PROTOCOL))
        self.assertNotIn("pre-specified order", flat(PROTOCOL))

    def test_llm_roles_beyond_screening_are_disclosed(self):
        for doc in (PROTOCOL, PROSPERO):
            self.assertIn("drafts the GRADE assessments", flat(doc))

    def test_robins_i_v2_wording_allows_the_current_release(self):
        for doc in (PROTOCOL, PROSPERO):
            self.assertIn("the release current at the time of assessment", flat(doc))

    def test_protocol_discloses_claude_opus_early(self):
        body = PROTOCOL.split("# Authors and contributions")[0]
        self.assertIn("Claude Opus 5.5", body)
        self.assertIn("Claude Opus 5.5", PROSPERO)


class CodexReviewFixes(unittest.TestCase):
    """Second external review (Codex), 2026-10-01; CENTRAL and Malhotra-abstract points declined by the PI."""

    def test_policy_and_cluster_trials_stay_out_of_the_arm_level_model(self):
        self.assertIn("do not enter the arm-level binomial–normal model", flat(PROTOCOL))
        self.assertIn("time-adjusted estimate", flat(PROTOCOL))
        self.assertIn("cluster and time", flat(PROSPERO))

    def test_humans_audit_automated_exclusions(self):
        self.assertIn("a human reviewer (FGZ or SF) audits a random sample of automated exclusions", flat(PROTOCOL))
        self.assertIn("a human reviewer audits a random sample of automated exclusions", flat(PROSPERO))
        self.assertNotIn("the adjudicator reviews a random sample of 200", flat(PROTOCOL))

    def test_absolute_effects_never_rest_on_a_zero_baseline_risk(self):
        for doc in (PROTOCOL, PROSPERO):
            self.assertNotIn("median succinylcholine-arm risk", flat(doc))
            self.assertIn("never exactly zero", flat(doc))

    def test_corrections_are_checked_before_extraction(self):
        self.assertIn("corrections, errata and retractions", flat(PROTOCOL))

    def test_handbook_reference_lists_all_editors(self):
        refs = {r["id"]: r for r in json.loads((ROOT / "protocol/references.json").read_text(encoding="utf-8"))}
        names = json.dumps(refs["cochranehandbook"], ensure_ascii=False)
        for editor in ("Chandler", "Cumpston", "Li T", "Page", "Welch"):
            self.assertIn(editor, names)

    def test_technical_supplement_lists_all_eleven_authors(self):
        refs = {r["id"]: r for r in json.loads((ROOT / "protocol/references.json").read_text(encoding="utf-8"))}
        self.assertEqual(len(refs["cochranetechsupp"]["author"]), 11)


class PressCompleted(unittest.TestCase):
    def test_press_second_review_is_recorded_as_completed(self):
        self.assertIn("The second review, by SF, was completed on 1 October 2026 without revisions", flat(PROTOCOL))
        self.assertIn("a second review by a co-author was completed on 1 October 2026 without revisions", flat(PROSPERO))
        self.assertTrue((ROOT / "search/PRESS_form.md").exists())


class Team(unittest.TestCase):
    def test_sean_bagshaw_is_on_the_protocol_and_prospero(self):
        header = PROTOCOL.split("# Registration")[0]
        self.assertIn("Sean Bagshaw", header)
        self.assertIn("Sean Bagshaw (SB)", flat(PROTOCOL))
        self.assertIn("Sean Bagshaw", PROSPERO)


class Registered(unittest.TestCase):
    def test_crd_number_is_in_the_protocol_and_readme(self):
        self.assertIn("CRD420261527371", PROTOCOL.split("# Use of artificial intelligence")[0])
        self.assertIn("CRD420261527371", (ROOT / "README.md").read_text(encoding="utf-8"))
        self.assertNotIn("will be submitted to the International Prospective Register", flat(PROTOCOL))


if __name__ == "__main__":
    unittest.main()
