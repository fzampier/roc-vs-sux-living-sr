import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import extract_check  # noqa: E402
import screen_ta  # noqa: E402
from screen_ta import ScreeningError  # noqa: E402
from test_calibration import xlsx  # noqa: E402

EV = "outcomes/first_attempt_success/itt/rocuronium_1.2/events"
ST = "outcomes/mortality/status"
EXTRACTED = [{"study": "trial", "stratum": "rct", "path": EV, "value": "45"},
             {"study": "trial", "stratum": "rct", "path": ST, "value": "not_reported"}]
HEAD = ["Path", "Field", "Value", "Document", "Page", "Where", "Quote", "From", "SF CHECK", "SF VALUE", "SF NOTE"]


def sheet(check_ev="correct", value_ev="", check_st="correct"):
    return {"trial": [HEAD, [EV, "", "45", "", "", "", "", "", check_ev, value_ev, ""],
                      [ST, "", "not_reported", "", "", "", "", "", check_st, "", ""]],
            "Missed": [["Study", "Field", "Value", "Document", "Page", "Note"]]}


EMPTY = "outcomes/first_attempt_success/itt/rocuronium_1/events"


class Verify(unittest.TestCase):
    def load(self, sheets, **kw):
        with tempfile.TemporaryDirectory() as tmp:
            book = Path(tmp) / "v.xlsx"
            xlsx(book, sheets)
            return extract_check.import_verification(book, EXTRACTED, **kw)

    def test_correct_and_wrong(self):
        rows = self.load(sheet(check_ev="wrong", value_ev="44"))
        by_path = {r["path"]: r for r in rows}
        self.assertEqual((by_path[EV]["check"], by_path[EV]["verified"]), ("wrong", "44"))
        self.assertEqual(by_path[ST]["verified"], "not_reported")

    def test_not_in_source_is_null(self):
        rows = self.load(sheet(check_ev="not in source"))
        self.assertEqual({r["path"]: r["verified"] for r in rows}[EV], "")

    def test_blank_check_wrong_without_value_and_bad_type_fail(self):
        for bad in (sheet(check_ev=""), sheet(check_ev="wrong"), sheet(check_ev="wrong", value_ev="12%")):
            with self.assertRaises(ScreeningError):
                self.load(bad)

    def test_deleted_row_fails(self):
        sheets = sheet()
        del sheets["trial"][2]
        with self.assertRaises(ScreeningError):
            self.load(sheets)

    def test_missed_rows_need_a_mapping(self):
        sheets = sheet()
        sheets["Missed"].append(["trial", "mortality at 28 days, rocuronium", "10", "a.pdf", "5", ""])
        with self.assertRaises(ScreeningError):
            self.load(sheets)
        path = "outcomes/mortality/itt/rocuronium_1.2/events"
        rows = self.load(sheets, missed_map={("trial", "2"): path})
        self.assertIn((path, "10", "missed"), [(r["path"], r["verified"], r["source"]) for r in rows])

    def test_empty_value_adjudicator_row(self):
        extracted = EXTRACTED + [{"study": "trial", "stratum": "rct", "path": EMPTY, "value": ""}]
        head = sheet()["trial"]
        for check, value, want in (("correct", "", ""), ("wrong", "3", "3")):
            sheets = sheet()
            sheets["trial"] = head + [[EMPTY, "", "", "", "", "", "", "", check, value, ""]]
            with tempfile.TemporaryDirectory() as tmp:
                book = Path(tmp) / "v.xlsx"
                xlsx(book, sheets)
                rows = extract_check.import_verification(book, extracted)
            self.assertEqual({r["path"]: r["verified"] for r in rows}[EMPTY], want)

    def test_expected_study_without_tab_and_extra_tab_fail(self):
        with self.assertRaises(ScreeningError):
            self.load(sheet(), expected={"trial", "other"})
        self.assertTrue(self.load(sheet(), expected={"trial"}))
        extra = sheet()
        extra["triall"] = extra["trial"]
        with self.assertRaises(ScreeningError):
            self.load(extra)

    def test_missed_blank_value_fails_and_short_row_is_padded(self):
        sheets = sheet()
        sheets["Missed"].append(["trial", "mortality"])
        with self.assertRaises(ScreeningError):
            self.load(sheets, missed_map={("trial", "2"): "outcomes/mortality/itt/rocuronium_1.2/events"})

    def test_edits_replace_cells_and_are_kept(self):
        rows = self.load(sheet(check_ev=""), edits=[{"study": "trial", "path": EV, "column": "SF CHECK",
                                                     "returned": "", "corrected": "correct",
                                                     "basis": "SF, by email"}])
        self.assertEqual({r["path"]: r["check"] for r in rows}[EV], "correct")

    def test_edit_matching_no_row_fails(self):
        edit = {"study": "trial", "path": EV, "column": "SF CHECK", "returned": "", "corrected": "correct",
                "basis": "SF, by email"}
        for bad in (dict(edit, path="outcomes/mortality/definition"), dict(edit, study="trail"),
                    dict(edit, column="SF CHEK")):
            with self.assertRaises(ScreeningError):
                self.load(sheet(), edits=[bad])

    def test_edit_for_a_study_in_another_workbook_is_left_for_it(self):
        extracted = EXTRACTED + [{"study": "other", "stratum": "rct", "path": EV, "value": "45"}]
        edit = {"study": "other", "path": EV, "column": "SF CHECK", "returned": "", "corrected": "correct",
                "basis": "SF, by email"}
        with tempfile.TemporaryDirectory() as tmp:
            book = Path(tmp) / "v.xlsx"
            xlsx(book, sheet())
            rows = extract_check.import_verification(book, extracted, edits=[edit])
        self.assertEqual({r["study"] for r in rows}, {"trial"})

    ADDED = {"study": "trial", "path": "outcomes/mortality/itt/rocuronium_1.2/events", "value": "0",
             "basis": "SF's value in the per_protocol row, moved to itt (FGZ)"}

    def test_added_values_enter_as_missed(self):
        rows = self.load(sheet(), added=[self.ADDED])
        row = {r["path"]: r for r in rows}[self.ADDED["path"]]
        self.assertEqual((row["check"], row["verified"], row["extracted"], row["source"], row["note"]),
                         ("missed", "0", "", "added", self.ADDED["basis"]))

    def test_bad_added_values_fail(self):
        for bad in ([dict(self.ADDED, path=EV)], [dict(self.ADDED, value="x")], [dict(self.ADDED, value=" ")],
                    [dict(self.ADDED, study="trail")], [dict(self.ADDED, path="outcomes/nonsense")],
                    [self.ADDED, self.ADDED]):
            with self.assertRaises(ScreeningError):
                self.load(sheet(), added=bad)

    def test_added_value_repeating_a_missed_row_fails(self):
        sheets = sheet()
        sheets["Missed"].append(["trial", "mortality", "0", "a.pdf", "5", ""])
        with self.assertRaises(ScreeningError):
            self.load(sheets, missed_map={("trial", "2"): self.ADDED["path"]}, added=[self.ADDED])

    def test_added_value_for_a_study_in_another_workbook_is_left_for_it(self):
        extracted = EXTRACTED + [{"study": "other", "stratum": "rct", "path": EV, "value": "45"}]
        with tempfile.TemporaryDirectory() as tmp:
            book = Path(tmp) / "v.xlsx"
            xlsx(book, sheet())
            rows = extract_check.import_verification(book, extracted, added=[dict(self.ADDED, study="other")])
        self.assertEqual({r["study"] for r in rows}, {"trial"})


try:
    import openpyxl
except ImportError:
    openpyxl = None


def load_make_xlsx():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "make_xlsx", Path(__file__).resolve().parents[2] / "screening" / "extraction" / "make_xlsx.py")
    make_xlsx = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(make_xlsx)
    return make_xlsx


@unittest.skipUnless(openpyxl, "openpyxl not installed (the workbook builder needs it)")
class BuiltWorkbook(unittest.TestCase):
    def test_a_built_workbook_once_filled_imports(self):
        make_xlsx = load_make_xlsx()
        rows = [dict(r, file="a.pdf", page="3", where="table", quote="45 of 60", source="readers")
                for r in EXTRACTED]
        rows[1]["source"] = "adjudicator"
        rows[1]["quote"] = "=1+1"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "v.xlsx"
            make_xlsx.build_verify(path, {"trial": rows})
            with self.assertRaises(ScreeningError):
                extract_check.import_verification(path, EXTRACTED)  # nothing checked yet
            book = openpyxl.load_workbook(path)
            ws = book["trial"]
            self.assertEqual([c.value for c in ws[1]], make_xlsx.VERIFY_COLUMNS)
            self.assertEqual(ws["G2"].data_type, "s")
            self.assertEqual(ws["G3"].value, "=1+1")
            self.assertEqual(ws["G3"].data_type, "s")
            ws["I2"], ws["J2"] = "wrong", 44  # a number cell, as Excel stores a typed 44
            ws["I3"] = "correct"
            book.save(path)
            out = extract_check.import_verification(path, EXTRACTED)
        by_path = {r["path"]: r for r in out}
        self.assertEqual((by_path[EV]["check"], by_path[EV]["verified"]), ("wrong", "44"))
        self.assertEqual(by_path[ST]["verified"], "not_reported")

    def test_reader_notes_tab_is_written_and_ignored_at_import(self):
        make_xlsx = load_make_xlsx()
        rows = [dict(r, file="a.pdf", page="3", where="table", quote="45 of 60", source="readers") for r in EXTRACTED]
        notes = [["trial", "outcomes", "A", "=count computed from 54%"], ["trial", "outcomes", "B", "90-day: 12"]]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "v.xlsx"
            make_xlsx.build_verify(path, {"trial": rows}, notes)
            book = openpyxl.load_workbook(path)
            self.assertIn("Reader notes", book.sheetnames)
            ws = book["Reader notes"]
            self.assertEqual([[c.value for c in r] for r in ws.iter_rows()],
                             [["Study", "Part", "Reader", "Note"]] + notes)
            self.assertEqual(ws["D2"].data_type, "s")
            book["trial"]["I2"], book["trial"]["I3"] = "correct", "correct"
            book.save(path)
            out = extract_check.import_verification(path, EXTRACTED, expected={"trial"})
        self.assertEqual(len(out), 2)

    def test_reader_notes_come_from_the_final_records_as_a_and_b(self):
        make_xlsx = load_make_xlsx()
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "final").mkdir()
            (folder / "final" / "trial.json").write_text(json.dumps(
                {"study": "trial", "readers": ["sol", "deepseek"],
                 "notes": {"sol outcomes": "x", "deepseek outcomes": "y", "deepseek characteristics": "z"}}),
                encoding="utf-8")
            got = make_xlsx.reader_notes(folder, ["trial", "absent"])
        self.assertEqual(got, [["trial", "characteristics", "B", "z"], ["trial", "outcomes", "A", "x"],
                               ["trial", "outcomes", "B", "y"]])

    def test_read_me_names_every_kind_of_source_file(self):
        make_xlsx = load_make_xlsx()
        self.assertEqual(make_xlsx.README[0], "Check every row against its source file in papers/ (Document, Page): "
                         "the PDF for reports, the registry file (JSON, XML or HTML) for registrations, the Word or "
                         "PDF file for supplements. Page is the page's position in the file.")

    def test_read_me_says_how_to_check_not_reported_and_empty_rows(self):
        readme = " ".join(load_make_xlsx().README)
        self.assertIn("mark it correct, not \"not in source\"", readme)
        self.assertIn("leave SF VALUE empty", readme)
        self.assertIn("per_protocol rows are empty when the report gives one set of counts", readme)


def lf(value, where="text"):
    return {"value": value, "doc": "D1", "page": 2, "quote": "q", "where": where}


class Gate(unittest.TestCase):
    def test_score_skips_text_and_double_nulls(self):
        fields = {EV: lf(45), "outcomes/first_attempt_success/definition": lf("first pass"),
                  "outcomes/mortality/itt/rocuronium_1.2/events": lf(3)}
        verified = {EV: 45, "outcomes/mortality/status": "not_reported",
                    "outcomes/first_attempt_success/itt/rocuronium_1.2/total": 83}
        out = extract_check.score(fields, verified, "rct")
        # mortality/status: the reader has no such path (not_reported) and the verified value is not_reported, so
        # it is not counted, like two nulls (final review D2; it was counted, 4 fields, before)
        self.assertEqual((out["fields"], out["agree"]), (3, 1))
        self.assertEqual(out["pct"], 33.3)

    def test_two_not_reported_statuses_are_not_counted_and_reported_vs_not_is(self):
        nr = dict(lf("not_reported"), doc="", page=None, quote="", where="none")
        fields = {ST: nr, "outcomes/cardiac_arrest/status": lf("reported"),
                  "outcomes/hypotension/status": nr}
        verified = {ST: "not_reported", "outcomes/cardiac_arrest/status": "not_reported",
                    "outcomes/hypotension/status": None, "outcomes/aspiration/status": "reported"}
        out = extract_check.score(fields, verified, "rct")
        self.assertEqual((out["fields"], out["agree"]), (2, 0))
        self.assertEqual(sorted(d[0] for d in out["disagreements"]),
                         ["outcomes/aspiration/status", "outcomes/cardiac_arrest/status"])

    def test_arm_keying_slip_is_aligned_by_agent(self):
        fields = {"outcomes/first_attempt_success/itt/rocuronium_1/events": lf(45)}
        verified = {EV: 45}
        self.assertEqual(extract_check.score(fields, verified, "rct")["agree"], 0)
        aligned = extract_check.align_arms(fields, verified, "rct")
        self.assertEqual(extract_check.score(aligned, verified, "rct")["agree"], 1)

    def test_nulled_verified_arm_does_not_disable_alignment(self):
        fields = {"outcomes/first_attempt_success/itt/rocuronium_1/events": lf(45)}
        verified = {EV: 45, "outcomes/first_attempt_success/itt/rocuronium_1.5/events": None}
        aligned = extract_check.align_arms(fields, verified, "rct")
        self.assertEqual(extract_check.score(aligned, verified, "rct")["agree"], 1)

    def test_null_reader_arm_does_not_disable_alignment(self):
        fields = {"outcomes/first_attempt_success/itt/rocuronium_1/events": lf(45),
                  "outcomes/first_attempt_success/itt/rocuronium_2/events": lf(None)}
        aligned = extract_check.align_arms(fields, {EV: 45}, "rct")
        self.assertEqual(extract_check.score(aligned, {EV: 45}, "rct")["agree"], 1)

    def test_adjudicator_is_aligned_against_full_verified(self):
        fields = {"outcomes/first_attempt_success/itt/rocuronium_1/events": lf(45)}
        verified = {EV: 45, "outcomes/first_attempt_success/itt/rocuronium_1.2/total": 83}
        got, want = extract_check._adjudicator_score(fields, verified, "rct")
        self.assertEqual(want, {EV: 45})
        out = extract_check.score(got, want, "rct")
        self.assertEqual((out["fields"], out["agree"]), (1, 1))

    def test_outcome_errors_flag_numbers_not_in_text_and_figures(self):
        fields = {EV: lf(44), "outcomes/first_attempt_success/itt/rocuronium_1.2/total": lf(99, where="figure")}
        verified = {EV: 45, "outcomes/first_attempt_success/itt/rocuronium_1.2/total": 83}
        out = extract_check.outcome_errors(fields, verified, "rct", "45 of 83 patients; 44 intubated")
        self.assertEqual([(e["reader"], e["in_text"], e["where"]) for e in out],
                         [("44", "yes", "text"), ("99", "no", "figure")])


class GateReport(unittest.TestCase):
    def test_each_models_disagreements_are_listed_under_its_table(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, run = Path(tmp), Path(tmp) / "run"
            (root / "t").mkdir()
            (root / "t" / "a.txt").write_text("=== Page 1 ===\n45 of 83 patients\n", encoding="utf-8")
            unit = {"record_id": "trial.outcomes", "study": "trial", "stratum": "rct", "part": "outcomes",
                    "docs": [{"label": "D1", "text_path": "t/a.txt"}]}
            for name, value in (("sol", 45), ("deepseek", 44)):
                screen_ta.ChunkWriter(run / name).write({"record_id": "trial.outcomes", "reader": name,
                                                         "result": {"fields": {EV: lf(value)}, "notes": ""}})
            prompt = {"version": "ex-v1", "config": {"readers": {"sol": {}, "deepseek": {}}}}
            verified = [{"study": "trial", "path": EV, "verified": "45"},
                        {"study": "trial", "path": ST, "verified": "not_reported"}]
            report = extract_check.gate_report(run, prompt, [unit], verified, {"trial": "rct"}, root=root)
        sections = {s.split("\n", 1)[0]: s for s in report.split("\n## ")[1:]}
        self.assertIn("| Study | Fields | Agree | % |", sections["deepseek"])
        self.assertIn("| trial | %s | 44 | 45 |" % EV, sections["deepseek"])
        self.assertNotIn("| trial | %s |" % EV, sections["sol"])
        self.assertIn("| none | | | |", sections["sol"])
        self.assertIn("a status both sides leave not_reported is not counted", report)
        self.assertLess(sections["deepseek"].index("| **All** |"), sections["deepseek"].index("| trial | %s" % EV))

    def test_models_limits_the_report_to_the_named_readers(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, run = Path(tmp), Path(tmp) / "run"
            (root / "t").mkdir()
            (root / "t" / "a.txt").write_text("=== Page 1 ===\n45 of 83 patients\n", encoding="utf-8")
            unit = {"record_id": "trial.outcomes", "study": "trial", "stratum": "rct", "part": "outcomes",
                    "docs": [{"label": "D1", "text_path": "t/a.txt"}]}
            screen_ta.ChunkWriter(run / "kimi").write({"record_id": "trial.outcomes", "reader": "kimi",
                                                       "result": {"fields": {EV: lf(44)}, "notes": ""}})
            prompt = {"version": "ex-v3", "config": {"readers": {"sol": {}, "kimi": {}}}}
            verified = [{"study": "trial", "path": EV, "verified": "45"}]
            report = extract_check.gate_report(run, prompt, [unit], verified, {"trial": "rct"}, root=root,
                                               models=("kimi",))
            with self.assertRaises(ScreeningError):
                extract_check.gate_report(run, prompt, [unit], verified, {"trial": "rct"}, root=root,
                                          models=("deepseek",))
        sections = {s.split("\n", 1)[0] for s in report.split("\n## ")[1:]}
        self.assertEqual(sections, {"kimi", "Outcome numbers that differ from the verified data"})
        self.assertIn("| kimi | trial | %s | 44 | 45 |" % EV, report)

    def test_several_runs_take_each_answer_from_the_one_run_that_holds_it(self):
        def put(run, name, rid, value):
            screen_ta.ChunkWriter(run / name).write({"record_id": rid, "reader": name,
                                                     "result": {"fields": {EV: lf(value)}, "notes": ""}})
        with tempfile.TemporaryDirectory() as tmp:
            root, old, new = Path(tmp), Path(tmp) / "old", Path(tmp) / "new"
            (root / "t").mkdir()
            (root / "t" / "a.txt").write_text("=== Page 1 ===\n45 of 83 patients\n", encoding="utf-8")
            units = [{"record_id": "%s.outcomes" % s, "study": s, "stratum": "rct", "part": "outcomes",
                      "docs": [{"label": "D1", "text_path": "t/a.txt"}]} for s in ("one", "two")]
            for run, name, rid, value in ((old, "sol", "one", 45), (old, "deepseek", "one", 44),
                                          (old, "adjudicator", "one", 45), (new, "kimi", "one", 45),
                                          (new, "sol", "two", 45), (new, "kimi", "two", 44)):
                put(run, name, rid + ".outcomes", value)
            prompts = [{"version": "ex-v2", "sha256": "aa", "config": {"readers": {"sol": {}, "deepseek": {}}}},
                       {"version": "ex-v3", "sha256": "bb", "config": {"readers": {"sol": {}, "kimi": {}}}}]
            verified = [{"study": s, "path": EV, "verified": "45"} for s in ("one", "two")]
            strata = {"one": "rct", "two": "rct"}
            report = extract_check.gate_report([old, new], prompts, units, verified, strata, root=root, gate=False)
            with self.assertRaises(ScreeningError):  # deepseek has no answer for study two in either run
                extract_check.gate_report([old, new], prompts, units, verified, strata, root=root,
                                          models=("deepseek",))
            put(old, "sol", "two.outcomes", 45)
            with self.assertRaises(ScreeningError):  # sol answered two.outcomes in both runs
                extract_check.gate_report([old, new], prompts, units, verified, strata, root=root)
        sections = {s.split("\n", 1)[0]: s for s in report.split("\n## ")[1:]}
        self.assertTrue(report.startswith("# Reader accuracy"))
        self.assertNotIn("fails the gate", report)
        self.assertIn("ex-v2 (`%s`, prompt sha256 aa): readers sol and deepseek" % old, report)
        self.assertNotIn("deepseek", sections)  # default: the last prompt's readers and the adjudicator
        self.assertIn("| one (ex-v2) | 1 | 1 | 100.0 |", sections["sol"])
        self.assertIn("| two (ex-v3) | 1 | 1 | 100.0 |", sections["sol"])
        self.assertIn("| two (ex-v3) | 1 | 0 | 0.0 |", sections["kimi"])
        self.assertIn("| one (ex-v2) | 1 | 1 | 100.0 |", sections["adjudicator"])
        self.assertIn("| two (none) | 0 | 0 | None |", sections["adjudicator"])


class WantedStudies(unittest.TestCase):
    def test_gate_all_and_ids(self):
        table = [{"study": "a", "gate": "yes"}, {"study": "b", "gate": ""}, {"study": "c", "gate": "yes"}]
        self.assertEqual(extract_check.wanted_studies("gate", table), {"a", "c"})
        self.assertEqual(extract_check.wanted_studies("all", table), {"a", "b", "c"})
        self.assertEqual(extract_check.wanted_studies("b, c", table), {"b", "c"})


class Overlap(unittest.TestCase):
    def test_period(self):
        self.assertEqual(extract_check.period("2016-03", "2018"), (2016 * 12 + 2, 2018 * 12 + 11))
        self.assertIsNone(extract_check.period("", "2018"))

    def test_pairs_need_overlapping_periods_and_a_shared_source_or_country(self):
        records = {"a": {"data_source": "NEAR", "countries": "USA", "start": "2016", "end": "2018"},
                   "b": {"data_source": "near ", "countries": "Canada", "start": "2017-06", "end": "2019"},
                   "c": {"data_source": "local", "countries": "USA", "start": "2010", "end": "2012"},
                   "d": {"data_source": "local", "countries": "USA", "start": "", "end": ""}}
        pairs = {(p["a"], p["b"]): p["why"] for p in extract_check.overlap_pairs(records)}
        self.assertIn(("a", "b"), pairs)
        self.assertNotIn(("a", "c"), pairs)
        self.assertIn("period unknown", pairs[("a", "d")])

    def test_period_is_strict(self):
        self.assertIsNone(extract_check.period("2016-2018", "2018"))
        self.assertIsNone(extract_check.period("2016-13", "2017"))
        self.assertIsNone(extract_check.period("2018", "2016"))
        self.assertEqual(extract_check.period("2016-03-05", "2017"), (2016 * 12 + 2, 2017 * 12 + 11))

    def test_unparsable_period_is_flagged_not_dropped(self):
        records = {"a": {"data_source": "", "countries": "USA", "start": "2016-2018", "end": "2018"},
                   "b": {"data_source": "", "countries": "USA", "start": "2030", "end": "2031"}}
        why = extract_check.overlap_pairs(records)[0]["why"]
        self.assertIn("period unknown", why)

    def test_country_variants_are_matched(self):
        for x, y in (("United States", "USA"), ("U.S.A.; Canada", "us"), ("United  States of America", "U. S."),
                     ("UK", "Great Britain"), ("United Kingdom", "U.K."), ("Republic of Korea", "South Korea"),
                     ("Korea", "south korea")):
            records = {"a": {"data_source": "", "countries": x, "start": "2016", "end": "2018"},
                       "b": {"data_source": "", "countries": y, "start": "2017", "end": "2019"}}
            pairs = extract_check.overlap_pairs(records)
            self.assertTrue(pairs and "shared country" in pairs[0]["why"], (x, y))
        records = {"a": {"data_source": "", "countries": "Australia", "start": "2016", "end": "2018"},
                   "b": {"data_source": "", "countries": "Austria", "start": "2017", "end": "2019"}}
        self.assertEqual(extract_check.overlap_pairs(records), [])

    def test_country_named_inside_free_text(self):
        for text in ("Not named: an 'international network of academic hospitals' (coordinating center Brigham and "
                     "Women's Hospital, Boston, MA, USA)", "United States (Ohio)",
                     "United States (country not named; sites not named; author and institution addresses in MO, "
                     "IA and NJ)", "TriNetX U.S. Collaborative Network"):
            self.assertIn("usa", extract_check._tokens(text), text)
        self.assertIn("uk", extract_check._tokens("England (United Kingdom)"))
        self.assertNotIn("usa", extract_check._tokens("Not stated; the authors thank us"))

    def test_rulings_are_merged_into_the_report(self):
        blank = {"design": "", "data_source": "", "sites": "", "site_names": ""}
        records = {"a": dict(blank, countries="USA", start="2016", end="2018"),
                   "b": dict(blank, countries="USA", start="2017", end="2019"),
                   "c": dict(blank, countries="USA", start="2030", end="2031")}
        pairs = extract_check.overlap_pairs(records)
        rulings = [{"a": "b", "b": "a", "ruling": "distinct", "basis": "different hospitals"},
                   {"a": "a", "b": "c", "ruling": "possible overlap", "basis": "same registry"}]
        text = extract_check.overlap_markdown(records, pairs, rulings)
        self.assertIn("| a, b | shared country | distinct: different hospitals |", text)
        self.assertIn("| a, c | possible overlap: same registry |", text)
        for bad in ({"a": "a", "b": "z", "ruling": "distinct", "basis": "x"},
                    {"a": "a", "b": "b", "ruling": "same", "basis": "x"},
                    {"a": "a", "b": "b", "ruling": "distinct", "basis": ""}):
            with self.assertRaises(extract_check.ScreeningError):
                extract_check.overlap_markdown(records, pairs, [bad])
        with self.assertRaises(extract_check.ScreeningError):
            extract_check.overlap_markdown(records, pairs, rulings + [rulings[0]])

    def test_country_tokens_are_stripped(self):
        records = {"a": {"data_source": "", "countries": "USA; Canada ", "start": "2016", "end": "2018"},
                   "b": {"data_source": "", "countries": "canada", "start": "2017", "end": "2019"}}
        self.assertIn("shared country", extract_check.overlap_pairs(records)[0]["why"])

    def test_nrs_records_prefer_verified_values_and_skip_rcts(self):
        import csv
        import json
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "final").mkdir()

            def leaf(v):
                return {"value": v, "doc": "", "page": None, "quote": "", "where": "text"}
            (folder / "final" / "n1.json").write_text(json.dumps(
                {"study": "n1", "stratum": "nrs",
                 "fields": {"study/data_source": leaf("X"), "study/recruitment_start": leaf("2015")}}), encoding="utf-8")
            (folder / "final" / "r1.json").write_text(json.dumps(
                {"study": "r1", "stratum": "rct", "fields": {}}), encoding="utf-8")
            with open(folder / "verified.csv", "w", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, ["study", "path", "extracted", "check", "verified", "note", "source"])
                w.writeheader()
                w.writerow({"study": "n1", "path": "study/recruitment_start", "verified": "2016"})
                w.writerow({"study": "n1", "path": "study/data_source", "verified": ""})
            records = extract_check.nrs_records(folder)
            self.assertEqual(list(records), ["n1"])
            self.assertEqual((records["n1"]["data_source"], records["n1"]["start"]), ("", "2016"))
            self.assertIn("| n1 |", extract_check.overlap_markdown(records, []))
