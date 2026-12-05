import re
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import reporting  # noqa: E402
import synthesis  # noqa: E402
from synthesis import read_csv  # noqa: E402


class Helpers(unittest.TestCase):
    def test_names(self):
        self.assertEqual(reporting.name("oconnell2026"), "O'Connell 2026")
        self.assertEqual(reporting.name("laurin2000"), "Laurin 2000")

    def test_wrap_keeps_counts_whole(self):
        lines = reporting.wrap(["  registry records already held (n = 722)", "Records excluded (n = 18,022)"], 30)
        text = " ".join(lines)
        self.assertNotRegex(text, r"\(n\s*$")
        for count in ("722", "18,022"):
            line = [l for l in lines if count in l][0]
            self.assertIn("(n" + reporting.NBSP + "=" + reporting.NBSP + count + ")", line)
        self.assertTrue(lines[0].startswith("– "))

    def test_check(self):
        with self.assertRaises(reporting.ScreeningError):
            reporting._check("records screened", 1, 2)


class Prisma(unittest.TestCase):
    """The repo's flow as of 2026-11-09."""

    @classmethod
    def setUpClass(cls):
        cls.c = reporting.prisma_counts()

    def test_counts_today(self):
        expected = {"pubmed": 2809, "embase": 15897, "ctgov": 984, "ictrp": 1364, "identified": 21054,
                    "duplicates": 2984, "screened": 18070, "excluded": 18022, "excluded_llm": 17943,
                    "excluded_human": 79, "kept": 48, "sought": 49, "sought_traced": 1, "not_retrieved": 1,
                    "assessed": 48, "reports_excluded": 21, "ongoing": 3, "eligible_reports": 24,
                    "citation_works": 1138, "citation_records": 692, "citation_excluded": 685,
                    "citation_excluded_human": 29, "citation_kept": 7, "citation_duplicate_reports": 1,
                    "other_sought": 6, "other_assessed": 6, "other_reports_excluded": 3, "other_eligible_reports": 3,
                    "eligible_studies": 22, "eligible_rcts": 9, "eligible_nrs": 13, "eligible_reports_total": 27,
                    "inspect_consensus": 1, "inspect_rule": 4, "inspect_excluded": 5, "inspect_excluded_reports": 6,
                    "included": 17, "included_rcts": 4, "included_nrs": 13, "included_reports": 21,
                    "rcts_primary": 2, "rcts_emergency_surgery": 2, "nrs_narrative": 12, "nrs_no_result": 1,
                    "awaiting": 1, "ongoing_total": 3}
        for key, value in expected.items():
            self.assertEqual(self.c[key], value, key)

    def test_reconciles(self):
        c = self.c
        self.assertEqual(c["identified"] - c["duplicates"], c["screened"])
        self.assertEqual(c["screened"] - c["excluded"], c["kept"])
        self.assertEqual(c["excluded_llm"] + c["excluded_human"], c["excluded"])
        self.assertEqual(c["sought"] - c["not_retrieved"], c["assessed"])
        self.assertEqual(c["assessed"], c["reports_excluded"] + c["ongoing"] + c["eligible_reports"])
        self.assertEqual(c["reports_excluded"], sum(v for k, v in c.items() if k.startswith("excluded_")
                                                    and k[len("excluded_"):] in reporting.REASONS))
        self.assertEqual(c["other_assessed"], c["other_reports_excluded"] + c["other_eligible_reports"])
        self.assertEqual(c["eligible_studies"] - c["inspect_excluded"], c["included"])
        self.assertEqual(c["included_rcts"] + c["included_nrs"], c["included"])
        self.assertEqual(len(read_csv(synthesis.STUDIES)), c["included"])

    def test_sub_lines_add_up(self):
        """In every box, the indented lines under a heading with a count sum to that count."""
        def count(line):
            m = re.search(r"\(n = ([\d,]+)", line)
            return int(m.group(1).replace(",", "")) if m else None
        checked = 0
        for key, lines in reporting.boxes(self.c).items():
            i = 0
            while i < len(lines):
                head = lines[i]
                children = []
                i += 1
                while i < len(lines) and lines[i].startswith(" "):
                    children.append(lines[i])
                    i += 1
                counts = [count(c) for c in children]
                if count(head) is not None and counts and None not in counts:
                    self.assertEqual(sum(counts), count(head), (key, head))
                    checked += 1
        self.assertGreaterEqual(checked, 10)

    def test_every_box_on_the_grid_and_in_the_figure(self):
        boxes = reporting.boxes(self.c)
        self.assertEqual(set(boxes), set(reporting.GRID))
        dot = reporting.prisma_dot(self.c)
        for key in boxes:
            self.assertIn("  %s [label=" % key, dot)
        for value in ("18,706", "2,984", "18,070", "18,022", "17,943", "(n" + reporting.NBSP + "=" + reporting.NBSP
                      + "49)", "1,138", "INSPECT-SR"):
            self.assertIn(value, dot)

    def test_rows_align(self):
        at, bottoms, _ = reporting.layout(self.c)
        for row in set(r for _, r in reporting.GRID.values()):
            ys = {round(at[k][1], 6) for k, (_, r) in reporting.GRID.items() if r == row}
            self.assertEqual(len(ys), 1, row)
            self.assertTrue(all(at[k][1] + at[k][2] / 2 <= bottoms[row] + 1e-9
                                for k, (_, r) in reporting.GRID.items() if r == row))


class Characteristics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.verified = read_csv(synthesis.VERIFIED)
        studies = read_csv(synthesis.STUDIES)
        narrative_rows, _ = synthesis.narrative(cls.verified, studies, read_csv(synthesis.ROB))
        cls.rows = reporting.characteristics(cls.verified, studies, read_csv(synthesis.DATA / "analyses.csv"),
                                             narrative_rows)
        cls.row = {r["study"]: r for r in cls.rows}

    def test_rows(self):
        self.assertEqual(len(self.rows), 17)
        self.assertEqual([r["study"] for r in self.rows[:4]], ["CURASMUR", "Marsch 2011", "Larsen 2005", "Sluga 2005"])

    def test_cells_verbatim(self):
        value = {(r["study"], r["path"]): r["verified"] for r in self.verified}
        self.assertEqual(self.row["Wang 2024"]["rocuronium_dose"], value[("wang2024", "groups/rocuronium/dose")])
        self.assertEqual(value[("wang2024", "study/countries")], "USA")
        self.assertEqual(self.row["Wang 2024"]["countries"], "USA")
        self.assertEqual(self.row["Driver 2023"]["countries"], "USA")
        self.assertEqual(self.row["Billups 2019"]["countries"], "USA (Ohio)")
        self.assertFalse(any(r["countries"].startswith("United States") for r in self.rows))
        self.assertEqual(self.row["CURASMUR"]["succinylcholine_dose"],
                         value[("curasmur", "arms/succinylcholine_1/dose")])

    def test_trial_n_matches_arms(self):
        arms = read_csv(synthesis.DATA / "rct_arms.csv")
        for study, label in (("curasmur", "CURASMUR"), ("marsch2011", "Marsch 2011")):
            for agent in synthesis.AGENTS:
                totals = {a["total"] for a in arms if a["study"] == study and a["agent"] == agent
                          and a["counts"] == "itt" and a["outcome"] == "first_attempt_success"}
                self.assertEqual(totals, {self.row[label][agent + "_n"]}, (study, agent))

    def test_flags(self):
        self.assertIn("intubation encounters", self.row["April 2018"]["note"])
        self.assertIn("any rocuronium in the emergency department (230) with none (158",
                      self.row["Fuller 2022"]["note"])
        for study in ("DeMasi 2025", "Fuller 2022"):
            self.assertEqual(self.row[study]["design"], "Secondary analysis of trial data")
            self.assertIn("not randomised", self.row[study]["note"])
        self.assertIn("sensitivity analysis 1 only", self.row["Larsen 2005"]["note"])
        self.assertEqual(self.row["Groth 2018"]["period"], "2015-03")

    def test_outcomes_with_results(self):
        """Groth 2018 reported bradycardia with no result by agent; Pankey 2022 has no result at all."""
        self.assertEqual(self.row["Groth 2018"]["outcomes"], "Malignant hyperthermia")
        self.assertEqual(self.row["Pankey 2022"]["outcomes"], "")
        self.assertIn("Measured, not reported: Hyperkalaemia", self.row["Pankey 2022"]["note"])
        self.assertIn("Measured, not reported: Anaphylaxis", self.row["CURASMUR"]["note"])
        self.assertIn("Mortality", self.row["CURASMUR"]["outcomes"])
        self.assertIn("Awareness with paralysis", self.row["Larsen 2005"]["outcomes"])


class RiskOfBias(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.judgements = read_csv(synthesis.ROB)
        cls.rows = reporting.rob_plot_rows(cls.judgements, read_csv(synthesis.DATA / "analyses.csv"))

    def test_shape(self):
        per_tool = Counter(r["tool"] for r in self.rows)
        self.assertEqual(per_tool, Counter({"rob2": 24 * 6, "robins": 17 * 8}))
        self.assertEqual(sum(r["judgement"] == reporting.NOT_ASSESSED_TRIAGE for r in self.rows), 8 * 6)

    def test_groups(self):
        """Protocol: emergency-surgery trials enter sensitivity analysis 1 only."""
        group = {(r["study"], r["outcome"]): r["group"] for r in self.rows if r["tool"] == "rob2"}
        primary, sens1, beside = (reporting.ROB_GROUPS[k] for k in ("primary", "sens1", "narrative"))
        self.assertEqual(Counter(group.values()), Counter({primary: 15, sens1: 8, beside: 1}))
        self.assertEqual({s for (s, o), g in group.items() if g == sens1}, {"larsen2005", "sluga2005"})
        self.assertEqual(group[("curasmur", "mortality")], beside)
        self.assertEqual({r["group"] for r in self.rows if r["tool"] == "robins"}, {reporting.ROB_GROUPS["nrs"]})

    def test_judgements_copied(self):
        source = {(r["tool"], r["study"], r["outcome"], r["domain"]): r["judgement"] for r in self.judgements}
        for r in self.rows:
            if r["judgement"] == reporting.NOT_ASSESSED_TRIAGE:
                continue
            domain = {"Triage": "B", "Overall": "overall"}.get(r["column"], r["column"][1:])
            self.assertEqual(r["judgement"], source[(r["tool"], r["study"], r["outcome"], domain)])

    def test_captions(self):
        captions = reporting.rob_captions(self.rows, read_csv(synthesis.ROOT / "analysis/grade/inputs.csv"))
        text = {tool: " ".join(c["line"] for c in captions if c["tool"] == tool) for tool in ("rob2", "robins")}
        self.assertIn("Marsch 2011: Failed intubation requiring a rescue airway", text["rob2"])
        self.assertIn("Simmer 2026: Bradycardia or arrhythmia", text["robins"])
        self.assertIn("D3: Bias in selection of participants", text["robins"])


class Outputs(unittest.TestCase):
    def test_committed_outputs_current(self):
        with tempfile.TemporaryDirectory() as tmp:
            reporting.write_prisma(tmp)
            reporting.write_characteristics(tmp)
            reporting.write_rob(tmp)
            for path in sorted(Path(tmp).iterdir()):
                self.assertEqual(path.read_bytes(), (synthesis.OUTPUT / path.name).read_bytes(), path.name)


if __name__ == "__main__":
    unittest.main()
