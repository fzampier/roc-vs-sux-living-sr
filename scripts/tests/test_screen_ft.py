import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import screen_ft  # noqa: E402
import screen_ta  # noqa: E402
from screen_ta import ParseError, load_prompt  # noqa: E402
from test_screen_ta import FakeSend, chat_response  # noqa: E402

KEYS = {"ZAI_API_KEY": "z", "DEEPSEEK_API_KEY": "d"}


def row(status="met", quote="patients were randomised", page=2):
    return {"status": status, "quote": quote, "page": page}


def answer(**over):
    obj = {"report_kind": "article", "stratum": "rct",
           "criteria": {"report_type": row(quote="Original research", page=1),
                        "design": row(quote="patients were randomised"),
                        "population_setting": row(quote="emergency department"),
                        "comparison": row(quote="rocuronium or succinylcholine"),
                        "outcomes": row(quote="", page=None)},
           "decision": "include", "fails": "none", "emergency_surgery": False, "sugammadex_arm": False,
           "default_policy": False, "trial_ids": ["NCT00355368"], "reason": "RCT of rocuronium vs succinylcholine in ED."}
    obj.update(over)
    return obj


class Parsing(unittest.TestCase):
    def test_valid_answer(self):
        out = screen_ft.parse_ft(json.dumps(answer()))
        self.assertEqual(out["decision"], "include")
        self.assertEqual(out["criteria"]["design"]["page"], 2)
        self.assertIsNone(out["criteria"]["outcomes"]["page"])
        self.assertTrue(out["consistent"])

    def test_bad_enum(self):
        with self.assertRaises(ParseError):
            screen_ft.parse_ft(json.dumps(answer(stratum="cohort")))

    def test_page_given_as_string_is_coerced(self):
        obj = answer()
        obj["criteria"]["design"]["page"] = "3"
        self.assertEqual(screen_ft.parse_ft(json.dumps(obj))["criteria"]["design"]["page"], 3)

    def test_page_zero_is_rejected(self):
        obj = answer()
        obj["criteria"]["design"]["page"] = 0
        with self.assertRaises(ParseError):
            screen_ft.parse_ft(json.dumps(obj))

    def test_met_row_needs_a_quote(self):
        obj = answer()
        obj["criteria"]["design"]["quote"] = " "
        with self.assertRaises(ParseError):
            screen_ft.parse_ft(json.dumps(obj))

    def test_outcomes_quote_may_be_empty_only_for_rcts(self):
        with self.assertRaises(ParseError):
            screen_ft.parse_ft(json.dumps(answer(stratum="nrs")))

    def test_trailing_comma_and_fences_tolerated(self):
        text = "```json\n" + json.dumps(answer())[:-1] + ",}\n```"
        self.assertEqual(screen_ft.parse_ft(text)["decision"], "include")

    def test_inconsistent_decision_is_flagged_not_rejected(self):
        obj = answer()
        obj["criteria"]["comparison"] = row("not_met", "vecuronium versus cisatracurium", 3)
        out = screen_ft.parse_ft(json.dumps(obj))
        self.assertFalse(out["consistent"])
        obj.update(decision="exclude", fails="comparison")
        self.assertTrue(screen_ft.parse_ft(json.dumps(obj))["consistent"])

    def test_exclusion_must_name_the_first_failed_criterion(self):
        obj = answer(decision="exclude", fails="comparison")
        obj["criteria"]["design"] = row("not_met", "retrospective before-after study", 2)
        obj["criteria"]["comparison"] = row("not_met", "vecuronium versus cisatracurium", 3)
        self.assertFalse(screen_ft.parse_ft(json.dumps(obj))["consistent"])


class Quotes(unittest.TestCase):
    PAGES = ["Title page. Original research", "Methods: adult patients were rando-\nmised in the emergency department",
             "We gave rocuronium or succinylcholine. The ﬁrst attempt succeeded.",
             "“Awake paralysis” was rare", "Results " * 10 + "hyperkalaemia was not measured"]

    def check(self, quote, page):
        return screen_ft.verify_quote(quote, page, self.PAGES)

    def test_exact(self):
        self.assertEqual(self.check("Original research", 1), "verified")

    def test_hyphenation_across_a_line_break(self):
        self.assertEqual(self.check("adult patients were randomised in the emergency department", 2), "verified")

    def test_ligature(self):
        self.assertEqual(self.check("The first attempt succeeded", 3), "verified")

    def test_curly_quotes(self):
        self.assertEqual(self.check('"Awake paralysis" was rare', 4), "verified")

    def test_neighbouring_page_counts(self):
        self.assertEqual(self.check("rocuronium or succinylcholine", 2), "verified")

    def test_wrong_page(self):
        self.assertEqual(self.check("hyperkalaemia was not measured", 1), "wrong_page")

    def test_not_found(self):
        self.assertEqual(self.check("patients were randomised by alternation", 2), "not_found")

    def test_empty(self):
        self.assertEqual(self.check("", None), "no_quote")

    def test_page_out_of_range_searches_the_whole_text(self):
        self.assertEqual(self.check("Original research", 40), "wrong_page")

    def test_ellipsis_segments_each_found(self):
        self.assertEqual(self.check("We gave rocuronium ... The first attempt succeeded", 3), "verified")
        self.assertEqual(self.check("We gave rocuronium ... by alternation", 3), "not_found")

    def test_running_header_inside_a_quote_is_a_near_match(self):
        pages = ["Methods. The CURASMUR trial was a",
                 "Internal and Emergency Medicine (2022) 17:611-617\n\nnationwide, single blind, randomized, "
                 "non-inferiority clinical trial, conducted in France."]
        quote = "The CURASMUR trial was a nationwide, single blind, randomized, non-inferiority clinical trial"
        self.assertEqual(screen_ft.verify_quote(quote, 2, pages), "near")

    def test_dropped_ligature_is_a_near_match(self):
        pages = ["Tis retrospective, single-center study was conducted at Brigham and Women's Hospital (BWH) and "
                 "approved by the Mass General Brigham Institutional Review Board."]
        quote = ("This retrospective, single-center study was conducted at Brigham and Women's Hospital (BWH) and "
                 "approved by the Mass General Brigham Institutional Review Board.")
        self.assertEqual(screen_ft.verify_quote(quote, 1, pages), "near")

    def test_paraphrase_is_not_a_near_match(self):
        pages = ["Methods: A oneyear prospective cohort comparison study was performed using a data collection "
                 "form completed at the time of intubation."]
        quote = "This was a prospective cohort comparison study comparing rocuronium and succinylcholine for RSI."
        self.assertEqual(screen_ft.verify_quote(quote, 1, pages), "not_found")

    def test_scattered_words_are_not_a_near_match(self):
        pages = [" ".join(["patients"] + ["filler"] * 40 + ["were"] + ["filler"] * 40 + ["randomised"])]
        self.assertEqual(screen_ft.verify_quote("patients were randomised", 1, pages), "not_found")

    def test_verify_maps_every_criterion(self):
        out = screen_ft.verify(screen_ft.parse_ft(json.dumps(answer())), self.PAGES)
        self.assertEqual(out["report_type"], "verified")
        self.assertEqual(out["outcomes"], "no_quote")


class Runs(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.run, self.texts = base / "run", base / "text"
        self.texts.mkdir()
        (self.texts / "PM1.txt").write_text("=== Page 1 ===\nOriginal research\n=== Page 2 ===\nrandomised\n",
                                            encoding="utf-8")
        self.report = {"record_id": "PM1", "kind": "article", "title": "Roc vs sux", "year": "2011",
                       "first_author": "Marsch"}
        self.env = mock.patch.dict(os.environ, KEYS)
        self.env.start()
        self.prompt = load_prompt("ft-v1")

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def test_user_message_carries_the_paged_text(self):
        text = screen_ft.user_message(self.report, "=== Page 1 ===\nOriginal research\n")
        self.assertIn("Title: Roc vs sux", text)
        self.assertIn("=== Page 1 ===", text)

    def test_reader_run_archives_a_parsed_checklist(self):
        send = FakeSend(lambda body, n: chat_response(json.dumps(answer())))
        summary = screen_ft.run_reader([self.report], "glm", self.run, self.prompt, texts=self.texts, send=send)
        self.assertEqual(summary["ok"], 1)
        line = json.loads((self.run / "glm" / "0000.jsonl").read_text(encoding="utf-8").splitlines()[0])
        self.assertEqual(line["result"]["criteria"]["design"]["status"], "met")
        self.assertIn("=== Page 2 ===", send.bodies[0]["messages"][1]["content"])
        self.assertEqual(send.bodies[0]["model"], "glm-5.3")

    def test_reader_timeout_reaches_the_http_call(self):
        seen = {}

        def chat(provider, model, messages, params, send=None, timeout=300):
            seen["timeout"] = timeout
            return {"response": chat_response(json.dumps(answer()))}
        with mock.patch("llm.chat", chat):
            screen_ft.run_reader([self.report], "glm", self.run, self.prompt, texts=self.texts, timeout=900)
        self.assertEqual(seen["timeout"], 900)

    def test_prompt_has_both_readers_and_the_checklist(self):
        self.assertEqual(list(self.prompt["config"]["readers"]), ["glm", "deepseek"])
        self.assertIn("population_setting", self.prompt["reader_system"])
        self.assertIn("at least 80%", self.prompt["reader_system"])


ALL_OK = {"report_type": "verified", "design": "verified", "population_setting": "verified",
          "comparison": "verified", "outcomes": "no_quote"}


def parsed(**over):
    return screen_ft.parse_ft(json.dumps(answer(**over)))


def excluded(fails="comparison"):
    obj = answer(decision="exclude", fails=fails)
    obj["criteria"][fails] = row("not_met", "vecuronium versus cisatracurium", 3)
    return screen_ft.parse_ft(json.dumps(obj))


class Routing(unittest.TestCase):
    def test_agreeing_verified_includes(self):
        self.assertEqual(screen_ft.route_ft(parsed(), parsed(), ALL_OK, ALL_OK), "agree")

    def test_near_match_on_a_deciding_row_goes_to_adjudication(self):
        v = dict(ALL_OK, design="near")
        self.assertEqual(screen_ft.route_ft(parsed(), parsed(), v, ALL_OK), "adjudicate")

    def test_rct_excluded_on_outcomes_is_inconsistent(self):
        obj = answer(decision="exclude", fails="outcomes")
        obj["criteria"]["outcomes"] = row("not_met", "only mortality was recorded", 4)
        bad = screen_ft.parse_ft(json.dumps(obj))
        self.assertFalse(screen_ft.is_consistent(bad))
        self.assertEqual(screen_ft.route_ft(bad, bad, ALL_OK, dict(ALL_OK, outcomes="verified")), "adjudicate")

    def test_include_without_a_stratum_is_inconsistent(self):
        self.assertFalse(screen_ft.is_consistent(dict(parsed(), stratum="none")))

    def test_stored_consistency_flag_is_not_trusted(self):
        stale = dict(excluded(), consistent=True)
        stale["criteria"] = dict(stale["criteria"], design=row("not_met", "retrospective before-after study", 2))
        self.assertFalse(screen_ft.is_consistent(stale))

    def test_flag_disagreement_on_an_include_goes_to_adjudication(self):
        self.assertEqual(screen_ft.route_ft(parsed(), parsed(emergency_surgery=True), ALL_OK, ALL_OK), "adjudicate")

    def test_flags_do_not_matter_for_an_agreed_exclusion(self):
        a, b = excluded(), dict(excluded(), sugammadex_arm=True)
        self.assertEqual(screen_ft.route_ft(a, b, ALL_OK, ALL_OK), "agree")

    def test_wrong_page_still_counts_as_found(self):
        v = dict(ALL_OK, design="wrong_page")
        self.assertEqual(screen_ft.route_ft(parsed(), parsed(), v, ALL_OK), "agree")

    def test_different_decisions(self):
        self.assertEqual(screen_ft.route_ft(parsed(), excluded(), ALL_OK, ALL_OK), "adjudicate")

    def test_same_decision_different_reason(self):
        self.assertEqual(screen_ft.route_ft(excluded("comparison"), excluded("design"), ALL_OK, ALL_OK), "adjudicate")

    def test_different_stratum(self):
        nrs = answer(stratum="nrs")
        nrs["criteria"]["outcomes"] = row("met", "hyperkalaemia occurred in", 4)
        nrs = screen_ft.parse_ft(json.dumps(nrs))
        v = dict(ALL_OK, outcomes="verified")
        self.assertEqual(screen_ft.route_ft(parsed(), nrs, ALL_OK, v), "adjudicate")

    def test_unverified_quote_on_the_deciding_row(self):
        v = dict(ALL_OK, comparison="not_found")
        self.assertEqual(screen_ft.route_ft(excluded(), excluded(), ALL_OK, v), "adjudicate")

    def test_unverified_quote_on_a_row_an_exclusion_does_not_rest_on(self):
        v = dict(ALL_OK, design="not_found")
        self.assertEqual(screen_ft.route_ft(excluded(), excluded(), ALL_OK, v), "agree")

    def test_unsure_and_missing_and_inconsistent(self):
        unsure = answer(decision="unsure")
        unsure["criteria"]["population_setting"] = row("unclear", "", None)
        unsure = screen_ft.parse_ft(json.dumps(unsure))
        self.assertEqual(screen_ft.route_ft(unsure, unsure, ALL_OK, ALL_OK), "adjudicate")
        self.assertEqual(screen_ft.route_ft(parsed(), None, ALL_OK, None), "adjudicate")
        bad = answer()
        bad["criteria"]["comparison"] = row("not_met", "vecuronium versus cisatracurium", 3)
        bad = screen_ft.parse_ft(json.dumps(bad))
        self.assertEqual(screen_ft.route_ft(bad, bad, ALL_OK, ALL_OK), "adjudicate")


class Adjudication(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.run, self.texts = base / "run", base / "text"
        self.texts.mkdir()
        text = ("=== Page 1 ===\nOriginal research\n=== Page 2 ===\npatients were randomised in the emergency "
                "department\n=== Page 3 ===\nrocuronium or succinylcholine; vecuronium versus cisatracurium\n")
        for rid in ("PM1", "PM2"):
            (self.texts / (rid + ".txt")).write_text(text, encoding="utf-8")
        self.reports = [{"record_id": rid, "kind": "article", "title": "T", "year": "2011", "first_author": "A",
                         "file": rid.lower() + ".pdf", "study_group": ""} for rid in ("PM1", "PM2")]
        self.prompt = load_prompt("ft-v1")
        w = {name: screen_ta.ChunkWriter(self.run / name) for name in ("glm", "deepseek")}
        for name, rid, res in (("glm", "PM1", answer()), ("deepseek", "PM1", answer()),
                               ("glm", "PM2", answer()), ("deepseek", "PM2", None)):
            w[name].write({"record_id": rid, "reader": name, "attempt": 1, "prompt_version": "ft-v1",
                           "prompt_sha256": self.prompt["sha256"], "call": None,
                           "result": screen_ft._validate(res) if res else None, "parse_error": None, "error": None})

    def tearDown(self):
        self.tmp.cleanup()

    def test_only_routed_reports_are_queued_and_answers_round_trip(self):
        n = screen_ft.export_ft(self.run, self.prompt, self.reports, texts=self.texts)
        self.assertEqual(n, 1)
        item = json.loads((self.run / "adjudicator-queue" / "0000.jsonl").read_text(encoding="utf-8"))
        self.assertEqual(item["record_id"], "PM2")
        self.assertIn("Reader B: no valid answer", item["user"])
        self.assertIn("[verified]", item["user"])
        self.assertTrue(item["text_path"].endswith("PM2.txt"))
        (self.run / "adjudicator-answers").mkdir()
        (self.run / "adjudicator-answers" / "PM2.jsonl").write_text(
            json.dumps({"record_id": "PM2", "answer": answer()}) + "\n", encoding="utf-8")
        summary = screen_ft.import_ft(self.run, self.prompt, "claude-opus-5-5", "s1", texts=self.texts)
        self.assertEqual(summary["imported"], 1)
        line = screen_ta.load_results(self.run, "adjudicator")["PM2"]
        self.assertEqual(line["call"]["provider"], "claude-code")
        self.assertEqual(line["verification"]["design"], "verified")
        self.assertEqual(screen_ft.export_ft(self.run, self.prompt, self.reports, texts=self.texts), 0)

    def test_invalid_answer_is_recorded_and_requeued(self):
        screen_ft.export_ft(self.run, self.prompt, self.reports, texts=self.texts)
        (self.run / "adjudicator-answers").mkdir()
        (self.run / "adjudicator-answers" / "PM2.jsonl").write_text(
            json.dumps({"record_id": "PM2", "answer": {"decision": "include"}}) + "\n", encoding="utf-8")
        summary = screen_ft.import_ft(self.run, self.prompt, "claude-opus-5-5", "s1", texts=self.texts)
        self.assertEqual(summary["invalid"], 1)
        self.assertEqual(screen_ft.export_ft(self.run, self.prompt, self.reports, texts=self.texts), 1)



class Decisions(unittest.TestCase):
    def pair(self, a, b, va=ALL_OK, vb=ALL_OK):
        return {"glm": (a, va), "deepseek": (b, vb)}

    def test_agreeing_readers_decide(self):
        out = screen_ft.final_row({"record_id": "PM1"}, self.pair(parsed(), parsed()), None)
        self.assertEqual((out["route"], out["source"], out["decision"], out["stratum"]),
                         ("agree", "readers", "include", "rct"))
        self.assertIn("p.2", out["design"])

    def test_adjudicator_decides_routed_reports(self):
        adj = {"result": excluded(), "verification": ALL_OK}
        out = screen_ft.final_row({"record_id": "PM1"}, self.pair(parsed(), excluded()), adj)
        self.assertEqual((out["route"], out["source"], out["decision"], out["fails"]),
                         ("adjudicate", "adjudicator", "exclude", "comparison"))

    def test_routed_report_without_adjudication_is_pending(self):
        out = screen_ft.final_row({"record_id": "PM1"}, self.pair(parsed(), None, ALL_OK, None), None)
        self.assertEqual(out["decision"], "pending")

    def test_rule_rows(self):
        abstract = {"record_id": "EM1", "kind": "conference_abstract", "file": "", "study_group": "",
                    "status": "traced (Claude, 2026-10-05): no full report found"}
        traced = {"record_id": "EM2", "kind": "conference_abstract", "file": "", "study_group": "ramsey2023",
                  "status": "traced (Claude, 2026-10-05): full report found, excluded at title/abstract"}
        loan = {"record_id": "PM3", "kind": "article", "file": "tryba1994.pdf", "study_group": "tryba1994",
                "status": "interlibrary loan requested (FGZ, 2026-10-05)"}
        self.assertEqual(screen_ft.rule_row(abstract)["decision"], "exclude")
        self.assertEqual(screen_ft.rule_row(abstract)["fails"], "report_type")
        self.assertEqual(screen_ft.rule_row(traced)["decision"], "collated")
        self.assertEqual(screen_ft.rule_row(loan)["decision"], "awaiting")
        missing = {"record_id": "EM5", "kind": "article", "file": "bhardwaj1999.pdf", "study_group": "bhardwaj1999",
                   "status": "not retrieved (FGZ, 2026-10-17): no copy could be obtained"}
        self.assertEqual(screen_ft.rule_row(missing)["decision"], "awaiting")
        self.assertEqual(screen_ft.rule_row(missing)["reason"], "Full text could not be obtained.")
        self.assertIsNone(screen_ft.rule_row({"record_id": "PM4", "kind": "article", "file": "x.pdf",
                                              "study_group": "", "status": "held (FGZ)"}))



class CheckImport(unittest.TestCase):
    HEADER = ["#", "Record", "Study", "First author", "Year", "Kind", "File", "Automated decision", "Stratum",
              "Fails", "Source", "Readers", "Reason", "report_type", "design", "population_setting", "comparison",
              "outcomes", "Flags", "Trial ids", "YOUR DECISION", "Exclusion reason", "YOUR STRATUM",
              "EMERGENCY SURGERY", "Note"]
    TABLE = [{"record_id": "PM1", "study_group": "a2011", "kind": "article", "decision": "include", "stratum": "rct",
              "fails": "none", "source": "readers"},
             {"record_id": "PM2", "study_group": "b2012", "kind": "article", "decision": "exclude", "stratum": "nrs",
              "fails": "outcomes", "source": "adjudicator"}]

    def book(self, rows):
        from test_calibration import xlsx
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name) / "check.xlsx"
        data = [self.HEADER] + [["%d" % i, rid] + [""] * 18 + list(rest) for i, (rid, *rest) in enumerate(rows, 1)]
        xlsx(path, {"Check": data})
        return path

    def test_human_decisions_are_final_and_agreement_is_recorded(self):
        path = self.book([("PM1", "include", "", "rct", "no", ""), ("PM2", "exclude", "comparison", "nrs", "", "x")])
        final = screen_ft.import_check(path, self.TABLE)
        self.assertEqual([(r["record_id"], r["final"], r["final_fails"], r["stratum"], r["agrees"]) for r in final],
                         [("PM1", "include", "", "rct", "yes"), ("PM2", "exclude", "comparison", "nrs", "no")])
        self.assertEqual(final[0]["emergency_surgery"], "no")

    def test_human_can_correct_the_stratum(self):
        path = self.book([("PM1", "include", "", "nrs", "yes", ""), ("PM2", "exclude", "outcomes", "nrs", "", "")])
        final = screen_ft.import_check(path, self.TABLE)
        self.assertEqual((final[0]["stratum"], final[0]["emergency_surgery"], final[0]["agrees"]), ("nrs", "yes", "no"))

    def test_free_text_in_the_reason_column_of_an_include_becomes_a_note(self):
        path = self.book([("PM1", "include", "arrest data is present", "rct", "no", ""),
                          ("PM2", "exclude", "outcomes", "nrs", "", "")])
        final = screen_ft.import_check(path, self.TABLE)
        self.assertEqual((final[0]["final_fails"], final[0]["note"]), ("", "arrest data is present"))

    def test_corrections_set_decision_and_reason_and_keep_the_sheet_values(self):
        path = self.book([("PM1", "exclude", "study registry", "rct", "no", ""),
                          ("PM2", "exclude", "elective surgery", "nrs", "", "")])
        corrections = {"PM1": {"decision": "ongoing", "fails": "", "basis": "FGZ, 2026-10-06"},
                       "PM2": {"decision": "exclude", "fails": "population_setting", "basis": "reason mapped"}}
        final = screen_ft.import_check(path, self.TABLE, corrections)
        self.assertEqual([(r["final"], r["final_fails"]) for r in final],
                         [("ongoing", ""), ("exclude", "population_setting")])
        self.assertIn("sheet: exclude, study registry", final[0]["note"])
        self.assertIn("FGZ, 2026-10-06", final[0]["note"])

    def test_a_correction_for_an_unknown_report_is_refused(self):
        path = self.book([("PM1", "include", "", "rct", "no", ""), ("PM2", "exclude", "outcomes", "nrs", "", "")])
        with self.assertRaises(screen_ta.ScreeningError):
            screen_ft.import_check(path, self.TABLE, {"PM9": {"decision": "include", "fails": "", "basis": "x"}})

    def test_reports_added_after_the_sheet_are_decided_in_corrections(self):
        table = self.TABLE + [{"record_id": "CI3", "study_group": "c2013", "kind": "article", "decision": "include",
                               "stratum": "rct", "fails": "none", "source": "readers", "flags": "emergency_surgery"},
                              {"record_id": "CI4", "study_group": "d2021", "kind": "article", "decision": "exclude",
                               "stratum": "none", "fails": "design", "source": "readers"}]
        path = self.book([("PM1", "include", "", "rct", "no", ""), ("PM2", "exclude", "outcomes", "nrs", "", "")])
        corrections = {"CI3": {"decision": "include", "fails": "", "stratum": "rct", "emergency_surgery": "yes",
                               "basis": "FGZ, 2026-10-07, in conversation"},
                       "CI4": {"decision": "exclude", "fails": "design", "basis": "FGZ, 2026-10-07"}}
        final = screen_ft.import_check(path, table, corrections)
        self.assertEqual([(r["record_id"], r["final"], r["final_fails"], r["stratum"], r["emergency_surgery"], r["agrees"])
                          for r in final[2:]],
                         [("CI3", "include", "", "rct", "yes", "yes"), ("CI4", "exclude", "design", "none", "", "yes")])
        self.assertIn("not on the sheet", final[2]["note"])
        self.assertIn("FGZ, 2026-10-07, in conversation", final[2]["note"])
        with self.assertRaises(screen_ta.ScreeningError):
            screen_ft.import_check(path, table, {"CI3": {"decision": "include", "fails": "", "basis": "x"},
                                                 "CI4": corrections["CI4"]})

    def test_include_needs_a_stratum(self):
        with self.assertRaises(screen_ta.ScreeningError):
            screen_ft.import_check(self.book([("PM1", "include", "", "", "no", ""),
                                              ("PM2", "exclude", "outcomes", "nrs", "", "")]), self.TABLE)

    def test_blank_or_unknown_decisions_are_refused(self):
        with self.assertRaises(screen_ta.ScreeningError):
            screen_ft.import_check(self.book([("PM1", "include", "", "rct", "no", ""), ("PM2", "", "", "", "", "")]),
                                   self.TABLE)
        with self.assertRaises(screen_ta.ScreeningError):
            screen_ft.import_check(self.book([("PM1", "maybe", "", "rct", "no", ""),
                                              ("PM2", "exclude", "design", "nrs", "", "")]), self.TABLE)

    def test_exclusion_needs_a_reason(self):
        with self.assertRaises(screen_ta.ScreeningError):
            screen_ft.import_check(self.book([("PM1", "include", "", "rct", "no", ""),
                                              ("PM2", "exclude", "", "nrs", "", "")]), self.TABLE)

    def test_every_report_exactly_once(self):
        with self.assertRaises(screen_ta.ScreeningError):
            screen_ft.import_check(self.book([("PM1", "include", "", "rct", "no", "")]), self.TABLE)
        with self.assertRaises(screen_ta.ScreeningError):
            screen_ft.import_check(self.book([("PM1", "include", "", "rct", "no", ""),
                                              ("PM2", "exclude", "design", "nrs", "", ""),
                                              ("PM9", "include", "", "rct", "no", "")]), self.TABLE)

    def test_sheet_builder_uses_the_same_headers(self):
        builder = (screen_ft.ROOT / "screening" / "fulltext" / "check" / "make_xlsx.py").read_text(encoding="utf-8")
        for name in ("YOUR DECISION", "Exclusion reason", "YOUR STRATUM", "EMERGENCY SURGERY", "Note", "Record"):
            self.assertIn('"%s"' % name, builder)



class WriteDecisions(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.run, self.texts = base / "run", base / "text"
        self.texts.mkdir()
        (self.texts / "PM1.txt").write_text("=== Page 1 ===\nOriginal research\n=== Page 2 ===\npatients were "
                                            "randomised\n=== Page 3 ===\nemergency department rocuronium or "
                                            "succinylcholine\n", encoding="utf-8")
        self.retrieval = base / "retrieval.csv"
        self.manifest = [{"record_id": "PM1", "file": "pm1.pdf", "kind": "article", "pages": "3", "chars": "1",
                          "sha256": "x", "problems": ""}]
        prompt = load_prompt("ft-v1")
        for name in ("glm", "deepseek"):
            screen_ta.ChunkWriter(self.run / name).write(
                {"record_id": "PM1", "reader": name, "attempt": 1, "prompt_version": "ft-v1",
                 "prompt_sha256": prompt["sha256"], "call": None, "result": screen_ft._validate(answer()),
                 "parse_error": None, "error": None})

    def tearDown(self):
        self.tmp.cleanup()

    def retrieval_rows(self, rows):
        import csv
        fields = ["record_id", "kind", "first_author", "year", "pmid", "doi", "title", "file", "status",
                  "study_group", "note"]
        with open(self.retrieval, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=fields)
            w.writeheader()
            for r in rows:
                w.writerow(dict({f: "" for f in fields}, **r))

    def test_every_retrieval_row_once_with_rules_and_readers(self):
        self.retrieval_rows([
            {"record_id": "PM1", "kind": "article", "title": "T", "file": "pm1.pdf", "status": "held (FGZ)",
             "study_group": "a2011"},
            {"record_id": "EM2", "kind": "conference_abstract", "status": "traced (Claude): no full report found",
             "study_group": "b2019"},
            {"record_id": "PM3", "kind": "article", "file": "c.pdf", "status": "interlibrary loan requested",
             "study_group": "c1994"}])
        table = screen_ft.write_decisions(self.run, texts=self.texts, retrieval=self.retrieval,
                                          manifest=self.manifest, out=self.run / "d.csv")
        self.assertEqual([(r["record_id"], r["decision"]) for r in table],
                         [("PM1", "include"), ("EM2", "exclude"), ("PM3", "awaiting")])

    def test_duplicate_record_ids_are_refused(self):
        held = {"record_id": "PM1", "kind": "article", "title": "T", "file": "pm1.pdf", "status": "held (FGZ)"}
        self.retrieval_rows([held, held])
        with self.assertRaises(screen_ta.ScreeningError):
            screen_ft.write_decisions(self.run, texts=self.texts, retrieval=self.retrieval, manifest=self.manifest,
                                      out=self.run / "d.csv")


class TextHashes(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.run = Path(self.tmp.name) / "run"
        self.prompt = load_prompt("ft-v1")
        self.rows = [{"record_id": "PM1", "sha256": "aaa"}, {"record_id": "PM2", "sha256": "bbb"}]

    def tearDown(self):
        self.tmp.cleanup()

    def test_new_reports_may_join_a_run(self):
        screen_ft.run_meta(self.run, self.prompt, self.rows)
        meta = screen_ft.run_meta(self.run, self.prompt, self.rows + [{"record_id": "PM3", "sha256": "ccc"}])
        self.assertEqual(meta["texts"]["PM3"], "ccc")

    def test_a_changed_text_for_an_answered_report_is_refused(self):
        screen_ft.run_meta(self.run, self.prompt, self.rows)
        with self.assertRaises(screen_ta.ScreeningError):
            screen_ft.run_meta(self.run, self.prompt, [{"record_id": "PM1", "sha256": "zzz"}, self.rows[1]])

    def test_a_changed_prompt_is_refused(self):
        screen_ft.run_meta(self.run, self.prompt, self.rows)
        with self.assertRaises(screen_ta.ScreeningError):
            screen_ft.run_meta(self.run, dict(self.prompt, sha256="other"), self.rows)



class ReaderPair(unittest.TestCase):
    def test_ft_v2_replaces_glm_with_sol_and_keeps_the_criteria(self):
        v1, v2 = load_prompt("ft-v1"), load_prompt("ft-v2")
        self.assertEqual(screen_ft.prompt_readers(v2), ("sol", "deepseek"))
        self.assertEqual(v1["reader_system"], v2["reader_system"])
        self.assertEqual(v1["config"]["readers"]["deepseek"], v2["config"]["readers"]["deepseek"])
        self.assertIn("near", v2["adjudicator_system"])

    def test_a_prompt_must_configure_two_readers(self):
        prompt = dict(load_prompt("ft-v2"))
        prompt["config"] = dict(prompt["config"], readers={"sol": {}})
        with self.assertRaises(screen_ta.ScreeningError):
            screen_ft.prompt_readers(prompt)

    def test_decisions_route_on_the_named_readers(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        run, texts = base / "run", base / "text"
        texts.mkdir()
        (texts / "PM1.txt").write_text("=== Page 1 ===\nOriginal research\n=== Page 2 ===\npatients were "
                                       "randomised\n=== Page 3 ===\nemergency department rocuronium or "
                                       "succinylcholine\n", encoding="utf-8")
        for name in ("sol", "deepseek"):
            screen_ta.ChunkWriter(run / name).write({"record_id": "PM1", "reader": name, "attempt": 1,
                                                     "result": screen_ft._validate(answer())})
        retrieval = base / "retrieval.csv"
        retrieval.write_text("record_id,kind,first_author,year,pmid,doi,title,file,status,study_group,note\n"
                             "PM1,article,A,2011,,,T,pm1.pdf,held (FGZ),a2011,\n", encoding="utf-8")
        manifest = [{"record_id": "PM1", "file": "pm1.pdf", "kind": "article", "sha256": "x"}]
        table = screen_ft.write_decisions(run, texts=texts, retrieval=retrieval, readers=("sol", "deepseek"),
                                          manifest=manifest, out=run / "d.csv")
        self.assertEqual((table[0]["route"], table[0]["decision"]), ("agree", "include"))
        self.assertIn("sol: include", table[0]["readers"])



class Reviewers(unittest.TestCase):
    def test_every_reader_and_adjudicator_of_every_run_is_kept(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        runs = []
        for name, readers, adjudicated in (("ft-v1", ("glm", "deepseek"), False), ("ft-v2", ("sol", "deepseek"), True)):
            run = Path(tmp.name) / name
            run.mkdir()
            summary = "%s: include/rct/none; %s: exclude/rct/comparison" % readers
            (run / "decisions.csv").write_text("record_id,decision,readers\nPM1,%s,%s\n"
                                              % ("exclude" if adjudicated else "include", summary), encoding="utf-8")
            if adjudicated:
                screen_ta.ChunkWriter(run / "adjudicator").write({"record_id": "PM1", "result": excluded()})
            runs.append((name, run, readers))
        cols = screen_ft.reviewer_columns(runs)["PM1"]
        self.assertEqual(cols, {"ft-v1 glm": "include/rct/none", "ft-v1 deepseek": "exclude/rct/comparison",
                                "ft-v1 adjudicator": "", "ft-v1 automated": "include",
                                "ft-v2 sol": "include/rct/none", "ft-v2 deepseek": "exclude/rct/comparison",
                                "ft-v2 adjudicator": "exclude/rct/comparison", "ft-v2 automated": "exclude"})


if __name__ == "__main__":
    unittest.main()
