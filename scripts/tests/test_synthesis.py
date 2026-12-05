import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import synthesis  # noqa: E402
from screen_ta import ScreeningError  # noqa: E402


def trial(study, arms, outcomes, setting="icu", design="individual"):
    """verified.csv rows for one trial. arms: {arm: (agent, dose)}; outcomes: {outcome: {counts: {arm: (e, n)}}},
    or {outcome: {"definition_type": "absolute", "itt": {...}}}."""
    rows = [{"study": study, "path": "study/setting", "verified": setting},
            {"study": study, "path": "study/design", "verified": design}]
    for arm, (agent, dose) in arms.items():
        rows.append({"study": study, "path": "arms/%s/agent" % arm, "verified": agent})
        rows.append({"study": study, "path": "arms/%s/dose_mg_per_kg" % arm, "verified": dose})
    for outcome, spec in outcomes.items():
        rows.append({"study": study, "path": "outcomes/%s/status" % outcome, "verified": "reported"})
        rows.append({"study": study, "path": "outcomes/%s/time_window" % outcome, "verified": "15 min"})
        if "definition_type" in spec:
            rows.append({"study": study, "path": "outcomes/%s/definition_type" % outcome,
                         "verified": spec["definition_type"]})
        for counts in synthesis.COUNTS:
            for arm, (events, total) in spec.get(counts, {}).items():
                base = "outcomes/%s/%s/%s/" % (outcome, counts, arm)
                rows.append({"study": study, "path": base + "events", "verified": str(events)})
                rows.append({"study": study, "path": base + "total", "verified": str(total)})
    return rows


ROC12, ROC06, SUX = ("rocuronium", "1.2"), ("rocuronium", "0.6"), ("succinylcholine", "1")
STUDIES = [{"study": "curasmur", "stratum": "rct", "emergency_surgery": "no"},
           {"study": "marsch2011", "stratum": "rct", "emergency_surgery": "no"},
           {"study": "larsen2005", "stratum": "rct", "emergency_surgery": "yes"},
           {"study": "fuller2022", "stratum": "nrs", "emergency_surgery": "no"}]
INSPECT = [{"study": "curasmur", "item": "Overall", "response": "No concerns"},
           {"study": "marsch2011", "item": "Overall", "response": "Some concerns"},
           {"study": "larsen2005", "item": "Overall", "response": "Some concerns"},
           {"study": "marsch2011", "item": "1.1", "response": "No"}]


def world():
    """Arm order and names are not the agent order: the succinylcholine arm comes first."""
    return (trial("curasmur", {"sux_arm": SUX, "roc_arm": ROC12},
                  {"first_attempt_success": {"itt": {"sux_arm": (489, 617), "roc_arm": (456, 613)},
                                             "per_protocol": {"sux_arm": (488, 616), "roc_arm": (455, 610)}},
                   "mortality": {"itt": {"sux_arm": (3, 616), "roc_arm": (6, 610)}},
                   "failed_intubation_rescue": {"itt": {"sux_arm": (4, 617), "roc_arm": (11, 613)}},
                   "any_hypoxaemia": {"definition_type": "absolute",
                                      "itt": {"sux_arm": (61, 617), "roc_arm": (56, 613)}}},
                  setting="prehospital")
            + trial("marsch2011", {"rocuronium_0.6": ROC06, "succinylcholine_1": SUX},
                    {"first_attempt_success": {"itt": {"rocuronium_0.6": (165, 201), "succinylcholine_1": (168, 200)}},
                     "mortality": {"itt": {"rocuronium_0.6": (82, 201), "succinylcholine_1": (73, 200)}},
                     "any_hypoxaemia": {"definition_type": "relative",
                                        "itt": {"rocuronium_0.6": (66, 195), "succinylcholine_1": (73, 196)}}})
            + trial("larsen2005", {"rocuronium_0.6": ROC06, "succinylcholine_1": SUX},
                    {"first_attempt_success": {"itt": {"rocuronium_0.6": (100, 102), "succinylcholine_1": (102, 107)}},
                     "failed_intubation_rescue": {"itt": {"rocuronium_0.6": (0, 102), "succinylcholine_1": (0, 107)}}},
                    setting="emergency_surgery"))


def build(rows=None):
    arms = synthesis.rct_arms(rows if rows is not None else world(), STUDIES, INSPECT)
    return arms, {a["analysis"]: a for a in synthesis.manifest(arms)}


def real():
    verified = synthesis.read_csv(synthesis.VERIFIED)
    arms = synthesis.rct_arms(verified, synthesis.read_csv(synthesis.STUDIES), synthesis.read_csv(synthesis.INSPECT))
    return verified, arms, {a["analysis"]: a for a in synthesis.manifest(arms, nrs=synthesis.nrs_pooled(
        verified, synthesis.read_csv(synthesis.STUDIES), synthesis.read_csv(synthesis.OVERLAP)))}


class Arms(unittest.TestCase):
    def test_arms_by_agent(self):
        arms, _ = build()
        cell = {(a["study"], a["outcome"], a["counts"], a["agent"]): (a["events"], a["total"]) for a in arms}
        self.assertEqual(cell[("curasmur", "first_attempt_success", "itt", "rocuronium")], ("456", "613"))
        self.assertEqual(cell[("curasmur", "first_attempt_success", "itt", "succinylcholine")], ("489", "617"))
        self.assertEqual([a["agent"] for a in arms if a["study"] == "curasmur"][:2], ["rocuronium", "succinylcholine"])

    def test_two_rocuronium_arms_combined(self):
        rows = trial("marsch2011", {"r1": ROC06, "r2": ("rocuronium", "0.9"), "s": SUX},
                     {"mortality": {"itt": {"r1": (1, 10), "r2": (2, 12), "s": (1, 10)}}})
        arms = synthesis.rct_arms(rows, STUDIES, INSPECT)
        self.assertEqual([(a["agent"], a["arm"], a["dose_mg_per_kg"], a["events"], a["total"]) for a in arms],
                         [("rocuronium", "r1+r2", "0.6+0.9", "3", "22"), ("succinylcholine", "s", "1", "1", "10")])
        by_id = {a["analysis"]: a for a in synthesis.manifest(arms)}
        self.assertEqual(by_id["mortality:primary"]["studies"], "marsch2011")

    def test_rocuronium_arm_without_counts_refused(self):
        rows = trial("marsch2011", {"r1": ROC06, "r2": ROC12, "s": SUX},
                     {"mortality": {"itt": {"r1": (1, 10), "s": (1, 10)}}})
        with self.assertRaises(ScreeningError):
            synthesis.rct_arms(rows, STUDIES, INSPECT)

    def test_dose_split_not_built(self):
        rows = (trial("marsch2011", {"r1": ROC06, "r2": ROC12, "s": SUX},
                      {"mortality": {"itt": {"r1": (1, 10), "r2": (1, 10), "s": (1, 10)}}})
                + trial("curasmur", {"r": ROC12, "s": SUX}, {"mortality": {"itt": {"r": (1, 10), "s": (1, 10)}}}))
        arms = synthesis.rct_arms(rows, STUDIES, INSPECT)
        with self.assertRaises(ScreeningError):
            synthesis.manifest(arms)

    def test_cluster_trial_refused(self):
        rows = trial("marsch2011", {"r": ROC06, "s": SUX}, {"mortality": {"itt": {"r": (1, 10), "s": (1, 10)}}},
                     design="stepped_wedge")
        with self.assertRaises(ScreeningError):
            synthesis.rct_arms(rows, STUDIES, INSPECT)

    def test_one_arm_without_counts_refused(self):
        rows = trial("marsch2011", {"r": ROC06, "s": SUX}, {"mortality": {"itt": {"r": (1, 10), "s": ("", 10)}}})
        with self.assertRaises(ScreeningError):
            synthesis.rct_arms(rows, STUDIES, INSPECT)

    def test_events_above_total_refused(self):
        rows = trial("marsch2011", {"r": ROC06, "s": SUX}, {"mortality": {"itt": {"r": (11, 10), "s": (1, 10)}}})
        with self.assertRaises(ScreeningError):
            synthesis.rct_arms(rows, STUDIES, INSPECT)

    def test_columns_from_their_sources(self):
        arms, _ = build()
        row = next(a for a in arms if a["study"] == "curasmur" and a["agent"] == "rocuronium")
        self.assertEqual((row["setting"], row["emergency_surgery"], row["inspect_sr"], row["dose_mg_per_kg"]),
                         ("prehospital", "no", "No concerns", "1.2"))


class Manifest(unittest.TestCase):
    def test_mortality_not_pooled(self):
        _, by_id = build()
        for a in by_id.values():
            if a["outcome"] == "mortality" and a["status"] == "run":
                self.assertNotIn("curasmur", a["studies"].split(";"))
        self.assertEqual(by_id["mortality:primary"]["studies"], "marsch2011")
        self.assertEqual(by_id["mortality:narrative"]["studies"], "curasmur")
        self.assertEqual(by_id["mortality:narrative"]["status"], "narrative")

    def test_model_by_k(self):
        _, by_id = build()
        two = by_id["first_attempt_success:primary"]
        self.assertEqual((two["model"], two["tau_prior"], two["tau_scale"], two["mu_sd"]),
                         ("random", "half_normal", "0.5", "1.5"))
        one = by_id["failed_intubation_rescue:primary"]
        self.assertEqual((one["k"], one["model"], one["tau_prior"], one["tau_scale"]), ("1", "fixed", "", ""))
        self.assertIn("trial's own estimate", one["note"])
        self.assertEqual(by_id["failed_intubation_rescue:sens7"]["note"], "one trial")
        self.assertIn("first_attempt_success:sens5_turner", by_id)
        self.assertFalse([a for a in by_id if a.startswith("failed_intubation_rescue:sens5")])
        self.assertEqual(by_id["first_attempt_success:sens6"]["mu_sd"], "10")
        self.assertEqual((by_id["first_attempt_success:sens5_turner"]["tau_prior"],
                          by_id["first_attempt_success:sens5_turner"]["tau_scale"]), ("turner", ""))

    def test_baseline_set(self):
        _, by_id = build()
        for a in by_id.values():
            self.assertEqual(a["baseline_studies"], a["studies"])

    def test_double_zero_flag(self):
        _, by_id = build()
        sens1 = by_id["failed_intubation_rescue:sens1"]
        self.assertEqual(sens1["studies"], "curasmur;larsen2005")
        self.assertIn("double zero: larsen2005", sens1["note"])
        self.assertNotIn("larsen2005", by_id["failed_intubation_rescue:primary"]["studies"])

    def test_no_events_not_modelled(self):
        rows = world() + trial("marsch2011", {"rocuronium_0.6": ROC06, "succinylcholine_1": SUX},
                               {"awareness": {"itt": {"rocuronium_0.6": (0, 201), "succinylcholine_1": (0, 200)}}})
        _, by_id = build(rows)
        for family in ("primary", "sens6", "sens7"):
            a = by_id["awareness:" + family]
            self.assertEqual((a["status"], a["model"], a["k"]), ("no_events", "", "1"))
            self.assertIn("no information on the odds ratio", a["note"])

    def test_awaiting_rob(self):
        arms, by_id = build()
        self.assertEqual(by_id["first_attempt_success:sens2"]["status"], "awaiting_rob")
        nrs = {a["analysis"]: a for a in synthesis.manifest(
            arms, nrs={"awareness": [("driver2023", "adjusted"), ("fuller2022", "adjusted_inverted")]})}
        self.assertEqual(nrs["awareness:nrs"]["status"], "awaiting_rob")
        self.assertEqual(nrs["awareness:nrs"]["counts"], "adjusted;adjusted_inverted")
        self.assertIn("Fuller 2022: comparator is no rocuronium", nrs["awareness:nrs"]["note"])

    def rob_manifest(self, judgements, nrs=None):
        arms, _ = build()
        rows = [{"study": s, "outcome": o, "domain": "overall", "judgement": j} for s, o, j in judgements]
        rows.append({"study": "curasmur", "outcome": "first_attempt_success", "domain": "1", "judgement": "High"})
        return {a["analysis"]: a for a in synthesis.manifest(arms, nrs=nrs, rob_rows=rows)}

    def test_sens2_same_as_primary_when_no_result_is_high(self):
        row = self.rob_manifest([("curasmur", "first_attempt_success", "Low"),
                                 ("marsch2011", "first_attempt_success", "Some concerns")])
        sens2 = row["first_attempt_success:sens2"]
        self.assertEqual((sens2["status"], sens2["studies"], sens2["model"]), ("same_as_primary", "curasmur;marsch2011", ""))

    def test_sens2_a_result_without_a_judgement_stays(self):
        sens2 = self.rob_manifest([])["first_attempt_success:sens2"]
        self.assertEqual((sens2["status"], sens2["studies"]), ("same_as_primary", "curasmur;marsch2011"))

    def test_sens2_drops_a_high_result(self):
        sens2 = self.rob_manifest([("marsch2011", "first_attempt_success", "High")])["first_attempt_success:sens2"]
        self.assertEqual((sens2["status"], sens2["studies"], sens2["model"], sens2["k"]), ("run", "curasmur", "fixed", "1"))

    def test_sens2_every_result_high(self):
        sens2 = self.rob_manifest([("curasmur", "first_attempt_success", "High"),
                                   ("marsch2011", "first_attempt_success", "High")])["first_attempt_success:sens2"]
        self.assertEqual(sens2["status"], "no_trials")

    def test_nrs_all_critical_not_pooled(self):
        nrs = {"awareness": [("driver2023", "adjusted"), ("fuller2022", "adjusted")]}
        row = self.rob_manifest([("driver2023", "awareness", "Critical"), ("fuller2022", "awareness", "Critical")], nrs)
        self.assertEqual((row["awareness:nrs"]["status"], row["awareness:nrs"]["model"]), ("critical", ""))
        self.assertIn("Fuller 2022: comparator is no rocuronium", row["awareness:nrs"]["note"])

    def test_nrs_not_critical_is_refused_until_pooling_is_built(self):
        nrs = {"awareness": [("driver2023", "adjusted"), ("fuller2022", "adjusted")]}
        with self.assertRaisesRegex(ScreeningError, "awareness: driver2023 not Critical"):
            self.rob_manifest([("driver2023", "awareness", "Serious"), ("fuller2022", "awareness", "Critical")], nrs)

    def test_sens_families(self):
        _, by_id = build()
        self.assertEqual(by_id["first_attempt_success:sens3"]["counts"], "per_protocol;itt")
        self.assertEqual(by_id["any_hypoxaemia:sens4_absolute"]["studies"], "curasmur")
        self.assertEqual(by_id["any_hypoxaemia:sens4_relative"]["studies"], "marsch2011")
        self.assertEqual(by_id["first_attempt_success:sens9"]["studies"], "curasmur")
        self.assertNotIn("failed_intubation_rescue:sens9", by_id)  # same trials as the primary analysis
        self.assertEqual(by_id["first_attempt_success:dose_ge1"]["studies"], "curasmur")
        self.assertEqual(by_id["first_attempt_success:dose_lt1"]["studies"], "marsch2011")
        self.assertEqual(by_id["first_attempt_success:setting_icu"]["studies"], "marsch2011")
        self.assertEqual(by_id["first_attempt_success:sens7"]["model"], "frequentist")

    def test_nrs_selection(self):
        studies = [{"study": s, "stratum": "nrs"} for s in ("a2020", "b2021", "c2022")]

        def adjusted(study, outcome, direction="roc_vs_sux", measure="OR"):
            base = "outcomes/%s/adjusted/" % outcome
            return [{"study": study, "path": base + f, "verified": v} for f, v in
                    (("estimate", "2"), ("ci_low", "1"), ("ci_high", "4"), ("measure", measure),
                     ("direction", direction))]
        rows = (adjusted("a2020", "awareness") + adjusted("b2021", "awareness", "sux_vs_roc")
                + adjusted("c2022", "awareness", measure="RD") + adjusted("a2020", "mortality"))
        self.assertEqual(synthesis.nrs_pooled(rows, studies),
                         {"awareness": [("a2020", "adjusted"), ("b2021", "adjusted_inverted")]})
        overlap = [{"a": "b2021", "b": "a2020", "ruling": "possible overlap"}]
        with self.assertRaises(ScreeningError):
            synthesis.nrs_pooled(rows, studies, overlap)
        overlap[0]["ruling"] = "distinct"
        self.assertEqual(len(synthesis.nrs_pooled(rows, studies, overlap)["awareness"]), 2)
        with self.assertRaises(ScreeningError):
            synthesis.nrs_pooled(adjusted("a2020", "awareness", direction=""), studies)

    def test_illustrative(self):
        _, by_id = build()
        self.assertEqual(by_id["failed_intubation_rescue:primary"]["illustrative"], "yes")
        self.assertEqual(by_id["first_attempt_success:primary"]["illustrative"], "no")


class RealData(unittest.TestCase):
    def test_counts_match_verified(self):
        verified, arms, _ = real()
        value = {(r["study"], r["path"]): r["verified"] for r in verified}
        arm_of = {(r["study"], r["verified"]): r["path"].split("/")[1] for r in verified
                  if r["path"].startswith("arms/") and r["path"].endswith("/agent")}
        for a in arms:
            base = "outcomes/%s/%s/%s/" % (a["outcome"], a["counts"], arm_of[(a["study"], a["agent"])])
            self.assertEqual((a["events"], a["total"]), (value[(a["study"], base + "events")],
                                                         value[(a["study"], base + "total")]))

    def test_primary_sets(self):
        _, _, by_id = real()
        both = "curasmur;marsch2011"
        expected = {"first_attempt_success": both, "mortality": "marsch2011", "cardiac_arrest": both,
                    "severe_hypoxaemia": "marsch2011", "any_hypoxaemia": both, "hypotension": both,
                    "bradycardia_arrhythmia": both, "aspiration": both, "failed_intubation_rescue": both}
        primary = {a["outcome"]: a["studies"] for a in by_id.values() if a["family"] == "primary"}
        self.assertEqual(primary, expected)
        self.assertIn("double zero: marsch2011", by_id["failed_intubation_rescue:primary"]["note"])
        self.assertEqual((by_id["awareness:sens1"]["studies"], by_id["awareness:sens1"]["status"]),
                         ("larsen2005", "no_events"))
        self.assertEqual(by_id["first_attempt_success:sens1"]["studies"], "curasmur;larsen2005;marsch2011;sluga2005")

    def test_sens3_mixed(self):
        _, _, by_id = real()
        self.assertEqual((by_id["first_attempt_success:sens3"]["studies"], by_id["first_attempt_success:sens3"]["counts"]),
                         ("curasmur;marsch2011", "per_protocol;itt"))
        self.assertEqual((by_id["failed_intubation_rescue:sens3"]["k"], by_id["failed_intubation_rescue:sens3"]["counts"]),
                         ("2", "per_protocol;itt"))

    def test_nrs_adjusted(self):
        verified, _, by_id = real()
        self.assertEqual(synthesis.nrs_pooled(verified, synthesis.read_csv(synthesis.STUDIES),
                                              synthesis.read_csv(synthesis.OVERLAP)),
                         {"awareness": [("driver2023", "adjusted"), ("fuller2022", "adjusted")]})
        self.assertEqual(by_id["awareness:nrs"]["status"], "awaiting_rob")

    def test_consensus_on_the_real_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, analyses = synthesis.write_data(Path(tmp))
        by_id = {a["analysis"]: a for a in analyses}
        for a in analyses:
            if a["family"] == "sens2":
                primary = by_id[a["outcome"] + ":primary"]
                self.assertEqual((a["status"], a["studies"]), ("same_as_primary", primary["studies"]), a["analysis"])
        self.assertEqual(by_id["awareness:nrs"]["status"], "critical")
        self.assertFalse([a["analysis"] for a in analyses if a["status"] == "awaiting_rob"])

    def test_narrative_on_the_real_data(self):
        rows, unlisted = synthesis.narrative(synthesis.read_csv(synthesis.VERIFIED), synthesis.read_csv(synthesis.STUDIES),
                                             synthesis.read_csv(synthesis.ROB))
        self.assertEqual(len(rows), 18)
        by_key = {(r["study"], r["outcome"]): r for r in rows}
        self.assertEqual(sum(r["rob"] != "not assessed" for r in rows), 17)
        self.assertEqual(by_key[("simmer2026", "bradycardia_arrhythmia")]["rob"], "not assessed")
        # FGZ 2026-11-08: both stay, shown with their definitions
        li, billups = by_key[("li2021", "anaphylaxis")], by_key[("billups2019", "awareness")]
        self.assertEqual((li["rocuronium"], li["succinylcholine"], li["rob"]), ("1/126", "2/141", "Critical"))
        self.assertIn("allergic reaction", li["definition"])
        self.assertEqual((billups["rocuronium"], billups["succinylcholine"], billups["rob"]), ("33/38", "0/64", "Critical"))
        self.assertIn("Inferred risk of wakeful paralysis", billups["definition"])
        fuller = by_key[("fuller2022", "awareness")]
        # FGZ 2026-12-04: the counts of the contrast the odds ratios describe; the extraction keeps Table 2's
        self.assertEqual((fuller["rocuronium"], fuller["succinylcholine"]), ("12/230", "1/158"))
        self.assertIn("by agent at intubation 10/217 vs 3/155", fuller["note"])
        self.assertIn("adjusted OR 7.22 (1.39 to 37.58)", fuller["estimates"])
        self.assertEqual(unlisted, [("groth2018", "bradycardia_arrhythmia")])

    def test_deterministic(self):
        with tempfile.TemporaryDirectory() as tmp:
            first, second = Path(tmp) / "a", Path(tmp) / "b"
            synthesis.write_data(first)
            synthesis.write_data(second)
            for name in ("rct_arms.csv", "analyses.csv"):
                self.assertEqual((first / name).read_bytes(), (second / name).read_bytes())
            with open(first / "analyses.csv", newline="", encoding="utf-8") as fh:
                self.assertEqual(list(csv.DictReader(fh))[0]["analysis"], "first_attempt_success:primary")



def result(analysis, k, model="random", **kw):
    row = {"analysis": analysis, "k": str(k), "model": model, "or_median": "0.78", "or_low": "0.61", "or_high": "1.01",
           "p_or_gt1": "0.03", "p_or_lt1": "0.97", "tau_median": "0.1", "tau_low": "0.01", "tau_high": "0.5",
           "p0_per1000": "800", "rd_per1000_median": "-50.2", "rd_per1000_low": "-90", "rd_per1000_high": "1.5",
           "p_rd_gt_mid": "0.01", "p_rd_lt_mid": "0.6", "accepted": "TRUE"}
    row.update(kw)
    return row


class Narrative(unittest.TestCase):
    STUDIES = [{"study": s, "stratum": "nrs"} for s in ("a2020", "b2021", "c2022", "d2023", "e2024", "f2025")] + \
        [{"study": "curasmur", "stratum": "rct"}]

    @staticmethod
    def result(study, outcome, roc=None, sux=None, definition="def", window="15 min", estimates=()):
        base = "outcomes/%s/" % outcome
        rows = [(base + "status", "reported", ""), (base + "definition", definition, ""),
                (base + "time_window", window, "")]
        for agent, counts in (("rocuronium", roc), ("succinylcholine", sux)):
            if counts:
                rows += [(base + "counts/%s/events" % agent, str(counts[0]), ""),
                         (base + "counts/%s/total" % agent, str(counts[1]), "")]
        for kind, measure, estimate, low, high, direction, note in estimates:
            rows += [(base + "%s/measure" % kind, measure, ""), (base + "%s/estimate" % kind, estimate, ""),
                     (base + "%s/ci_low" % kind, low, ""), (base + "%s/ci_high" % kind, high, ""),
                     (base + "%s/direction" % kind, direction, note)]
        return [{"study": study, "path": p, "verified": v, "note": n} for p, v, n in rows]

    def build(self):
        verified = (self.result("a2020", "awareness", (1, 10), (2, 20),
                                estimates=[("adjusted", "OR", "2", "1", "4", "roc_vs_sux", "comparator flagged"),
                                           ("unadjusted", "OR", "3", "1", "9", "roc_vs_sux", "")])
                    + self.result("b2021", "cardiac_arrest", (0, 5), (1, 5), window="",
                                  estimates=[("unadjusted", "RD", "-0.7", "", "", "sux_vs_roc", "")])
                    + self.result("c2022", "bradycardia_arrhythmia", (2, 30), (0, 40))
                    + self.result("d2023", "cardiac_arrest")
                    + self.result("e2024", "mortality", (1, 5), (1, 5))
                    + self.result("f2025", "awareness", (1, 5), (1, 5),
                                  estimates=[("adjusted", "OR", "2", "1", "4", "roc_vs_sux", "")])
                    + self.result("curasmur", "cardiac_arrest", (22, 611), (13, 616)))
        rob = [{"study": s, "outcome": o, "domain": d, "judgement": j} for s, o, d, j in
               (("a2020", "awareness", "overall", "Critical"), ("b2021", "cardiac_arrest", "overall", "Serious"),
                ("b2021", "cardiac_arrest", "1", "Low"), ("f2025", "awareness", "overall", "Serious"))]
        return synthesis.narrative(verified, self.STUDIES, rob)

    def test_rows(self):
        rows, unlisted = self.build()
        self.assertEqual([(r["outcome"], r["study"]) for r in rows],
                         [("cardiac_arrest", "b2021"), ("bradycardia_arrhythmia", "c2022"), ("awareness", "a2020")])
        self.assertEqual(unlisted, [("d2023", "cardiac_arrest")])

    def test_columns(self):
        rows, _ = self.build()
        a = rows[2]
        self.assertEqual((a["rocuronium"], a["succinylcholine"], a["rob"], a["note"]), ("1/10", "2/20", "Critical",
                                                                                        "comparator flagged"))
        self.assertEqual(a["estimates"], "adjusted OR 2 (1 to 4), rocuronium vs succinylcholine; "
                                         "unadjusted OR 3 (1 to 9), rocuronium vs succinylcholine")
        self.assertEqual(rows[0]["estimates"], "unadjusted RD -0.7, succinylcholine vs rocuronium")
        self.assertEqual(rows[1]["rob"], "not assessed")

    def test_text(self):
        rows, unlisted = self.build()
        text = synthesis.narrative_text(rows, unlisted)
        self.assertIn("## Awareness with paralysis", text)
        self.assertIn("| a2020 | 1/10 | 2/20 |", text)
        self.assertLess(text.index("Peri-intubation cardiac arrest"), text.index("Awareness with paralysis"))
        self.assertNotIn("## Anaphylaxis", text)
        self.assertIn("d2023 (Peri-intubation cardiac arrest)", text)


class Report(unittest.TestCase):
    def setUp(self):
        self.arms, by_id = build()
        self.manifest = list(by_id.values())
        bayes = [a for a in self.manifest if a["status"] == "run" and a["model"] in ("random", "fixed")]
        self.results = [result(a["analysis"], a["k"], a["model"]) for a in bayes]
        self.freq = [{"analysis": a["analysis"], "k": a["k"], "k_used": a["k"], "mh_or": "0.78", "mh_low": "0.62",
                      "mh_high": "0.99", "reml_hk_or": "", "reml_hk_low": "", "reml_hk_high": "", "tau2": "",
                      "i2": "", "note": a["note"]} for a in self.manifest if a["model"] == "frequentist"]
        self.ill = [{"analysis": "failed_intubation_rescue:primary", "p0": "0.01", "rd_per1000_median": "15.3",
                     "rd_per1000_low": "1", "rd_per1000_high": "60", "p_rd_gt_mid": "0.7", "p_rd_lt_mid": "0"}]
        self.diag = [{"fit": a["analysis"], "attempt": "0", "accepted": "TRUE"} for a in bayes]

    def text(self, **kw):
        args = dict(manifest=self.manifest, arms=self.arms, results=self.results, frequentist=self.freq,
                    illustrative=self.ill, diagnostics=self.diag)
        args.update(kw)
        return synthesis.report(**args)

    def test_tables(self):
        text = self.text()
        self.assertIn("## First-attempt intubation success", text)
        self.assertIn("| Primary | 2 | 0.78 (0.61 to 1.01) | 0.03 | 0.97 | −50.2 (−90.0 to 1.5) | 0.01 | 0.60 |", text)
        self.assertIn("| curasmur | prehospital | 1.2 | 456/613 | 489/617 |", text)
        self.assertIn("one trial: the trial's own estimate", text)
        self.assertIn("awaiting the risk-of-bias consensus", text)
        self.assertIn("Fixed baseline risk 1%", text)
        self.assertIn("prehospital deaths only", text)

    def test_same_as_primary_row(self):
        manifest = synthesis.manifest(self.arms, rob_rows=[])
        by_id = {a["analysis"]: a for a in manifest}
        self.assertEqual(by_id["first_attempt_success:sens2"]["status"], "same_as_primary")
        self.assertIn("| 2. Excluding results at high risk of bias | — | same as the primary analysis |",
                      self.text(manifest=manifest))

    def test_missing_result_refused(self):
        with self.assertRaises(ScreeningError):
            self.text(results=self.results[1:])

    def test_not_accepted_shown(self):
        self.results[0]["accepted"] = "FALSE"
        self.assertIn("NOT ACCEPTED", self.text())

if __name__ == "__main__":
    unittest.main()
