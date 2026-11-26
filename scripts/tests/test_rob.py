import csv
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import extract  # noqa: E402
import rob  # noqa: E402
import screen_ta  # noqa: E402
from test_calibration import xlsx  # noqa: E402
from test_extract import make_root  # noqa: E402
from test_screen_ta import FakeSend, chat_response  # noqa: E402

RESPONSES = {"Y", "PY", "SY", "WY", "WN", "SN", "PN", "N", "NI", "NA"}


def _items(questions, tool):
    return [q["item"] for q in questions if q["tool"] == tool]


def _span(prefix, n):
    return ["%s.%d" % (prefix, i) for i in range(1, n + 1)]


class Questions(unittest.TestCase):
    def setUp(self):
        self.questions = rob.load_questions()

    def test_question_ids(self):
        rob2 = _span("1", 3) + _span("2", 7) + _span("3", 4) + _span("4", 5) + _span("5", 3)
        robins = ["B1", "B2", "B3"] + _span("1", 4) + _span("2", 5) + _span("3", 8) + _span("4", 11) \
            + _span("5", 3) + _span("6", 4)
        self.assertEqual(_items(self.questions, "rob2"), rob2)
        self.assertEqual(_items(self.questions, "robins"), robins)
        for q in self.questions:
            self.assertTrue(set(q["options"].split("/")) <= RESPONSES, q)
            self.assertTrue(q["question"].strip(), q)

    def test_domain_matches_item(self):
        for q in self.questions:
            self.assertEqual(q["domain"], q["item"][0] if q["item"][0] == "B" else q["item"].split(".")[0], q)


class Assessed(unittest.TestCase):
    def setUp(self):
        self.assessed = rob.load_assessed()

    def test_results_match_verified(self):
        reported = set()
        with open(rob.ROOT / "screening" / "extraction" / "verified.csv", newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                parts = row["path"].split("/")
                if parts[0] == "outcomes" and parts[-1] == "status" and row["verified"].startswith("reported"):
                    reported.add((row["study"], parts[1]))
        reported.discard(("groth2018", "bradycardia_arrhythmia"))
        # counted after the RoB forms went out (repo check); no RoB for them: Marsch 0/0, Simmer crude only (FGZ 2026-10-25)
        reported -= {("marsch2011", "failed_intubation_rescue"), ("simmer2026", "bradycardia_arrhythmia")}
        pairs = {(study, r["outcome"]) for study, rows in self.assessed.items() for r in rows}
        self.assertEqual(pairs, reported)
        by_tool = {}
        for study, rows in self.assessed.items():
            for r in rows:
                by_tool.setdefault(r["tool"], []).append(study)
        self.assertEqual((len(by_tool["rob2"]), len(set(by_tool["rob2"]))), (24, 4))
        self.assertEqual((len(by_tool["robins"]), len(set(by_tool["robins"]))), (17, 12))
        self.assertNotIn("pankey2022", self.assessed)
        for rows in self.assessed.values():
            for r in rows:
                self.assertTrue(r["result"].strip(), r)

    def test_confounders_cover_nrs_outcomes(self):
        confounders = rob.load_confounders()
        for rows in self.assessed.values():
            for r in rows:
                if r["tool"] == "robins":
                    self.assertTrue(confounders.get(r["outcome"], "").strip(), r["outcome"])


# Answers on the all-Low path of each tool (conditional questions off the path are NA).
ROB2_LOW = {"1.1": "Y", "1.2": "Y", "1.3": "N", "2.1": "N", "2.2": "N", "2.3": "NA", "2.4": "NA", "2.5": "NA",
            "2.6": "Y", "2.7": "NA", "3.1": "Y", "3.2": "NA", "3.3": "NA", "3.4": "NA", "4.1": "N", "4.2": "N",
            "4.3": "N", "4.4": "NA", "4.5": "NA", "5.1": "Y", "5.2": "N", "5.3": "N"}
ROBINS_CRITICAL = {"B1": "N", "B2": "Y", "B3": "N"}
KEYS = {"OPENAI_API_KEY": "o", "ZAI_API_KEY": "z", "DEEPSEEK_API_KEY": "d"}


def reader_result(tool, by_outcome, fill="N"):
    """A parsed reader answer: every question of the tool, with the given answers per outcome and elsewhere `fill`,
    or the question's first option when `fill` is not among them."""
    items = [q for q in rob.tool_questions(rob.load_questions(), tool)]

    def default(q):
        return fill if fill in rob.allowed(q) else q["options"].split("/")[0]

    return {"results": {o: {q["item"]: {"answer": answers.get(q["item"], default(q)), "doc": "D1", "page": 1,
                                        "quote": "q"} for q in items} for o, answers in by_outcome.items()},
            "notes": ""}


def as_text(result):
    return json.dumps({"results": {o: {i: dict(a) for i, a in items.items()}
                                   for o, items in result["results"].items()}})


def unit_for(tool, names, study="s1"):
    return {"record_id": study, "study": study, "stratum": "rct" if tool == "rob2" else "nrs", "tool": tool,
            "part": rob.PART, "docs": [],
            "results": [{"tool": tool, "outcome": o, "result": "counts", "definition": "", "time_window": "",
                         "confounders": ""} for o in names]}


def write_line(run, name, rid, result):
    screen_ta.ChunkWriter(Path(run) / name).write({"record_id": rid, "reader": name, "result": result})


class PromptAndUnits(unittest.TestCase):
    def setUp(self):
        self.prompt = rob.load_prompt()

    def test_units_include_rob_documents(self):
        unit = rob.load_units({"curasmur"})[0]
        self.assertEqual(unit["tool"], "rob2")
        self.assertTrue({"R1", "R2"} <= {d["label"] for d in unit["docs"]})
        self.assertEqual(len(unit["results"]), 8)
        self.assertTrue(all(r["definition"] for r in unit["results"]))

    def test_nrs_units_carry_confounders(self):
        unit = rob.load_units({"li2021"})[0]
        self.assertEqual(unit["tool"], "robins")
        self.assertTrue(all(r["confounders"] for r in unit["results"]))
        self.assertIn("Important confounding factors", rob.preliminaries(unit))

    def test_unknown_study_is_refused(self):
        with self.assertRaises(screen_ta.ScreeningError):
            rob.load_units({"pankey2022"})

    def test_prompt_lists_every_question(self):
        for tool in rob.TOOLS:
            system = rob.system_for(self.prompt, tool)
            for q in rob.tool_questions(self.prompt["questions"], tool):
                self.assertIn("**%s** " % q["item"], system)

    def test_reader_config(self):
        readers = self.prompt["config"]["readers"]
        self.assertEqual(list(readers), ["sol", "deepseek"])
        ex_v3 = json.loads((screen_ta.PROMPTS / "ex-v3" / "config.json").read_text())["readers"]
        self.assertEqual(readers["sol"], ex_v3["sol"])
        ex_v2 = json.loads((screen_ta.PROMPTS / "ex-v2" / "config.json").read_text())["readers"]
        self.assertEqual(readers["deepseek"], ex_v2["deepseek"])

    def test_rob_v2_is_rob_v1_with_deepseek_for_glm(self):
        old = rob.load_prompt("rob-v1")
        self.assertEqual(old["config"]["readers"]["glm"]["text_only"], True)
        for name in ("reader_system.md", "questions.csv", "adjudicator_addendum.md"):
            self.assertEqual(self.prompt["raw"][name], old["raw"][name], name)

    def test_text_only_reader_gets_no_images(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, unit = make_root(tmp)
            unit = dict(unit, tool="rob2", part=rob.PART, results=unit_for("rob2", ["mortality"])["results"])
            full = rob.user_content(unit, root=root)
            text = rob.user_content(unit, text_only=True, root=root)
        self.assertTrue(any(p["type"] == "image_url" for p in full))
        self.assertFalse(any(p["type"] == "image_url" for p in text))
        self.assertFalse(any("(image)" in p.get("text", "") or "with page images" in p.get("text", "")
                             for p in text))
        self.assertEqual([p for p in full if "text layer" in p.get("text", "")],
                         [p for p in text if "text layer" in p.get("text", "")])
        self.assertIn("Results to assess", text[0]["text"])

    def test_rob_only_documents_go_without_images(self):
        """CURASMUR's protocol and analysis plan took Sol over OpenAI's 50 MB image limit (FGZ, 2026-10-19)."""
        with tempfile.TemporaryDirectory() as tmp:
            root, unit = make_root(tmp)
            docs = [unit["docs"][0], dict(unit["docs"][0], label="R1", use="rob")]
            unit = dict(unit, docs=docs, tool="rob2", part=rob.PART,
                        results=unit_for("rob2", ["mortality"])["results"])
            self.assertEqual(rob.text_only_documents(unit), ["R1"])
            labels = [p["text"] for p in rob.user_content(unit, root=root) if p.get("text", "").endswith("(image):")]
        self.assertTrue(labels and all(label.startswith("D1 ") for label in labels))


class Parsing(unittest.TestCase):
    def setUp(self):
        self.questions = rob.load_questions()

    def parse(self, result, tool="rob2", wanted=("mortality",)):
        return rob.parse_answer(as_text(result), tool, list(wanted), self.questions)

    def test_parse_answer_accepts_a_full_answer_and_normalises_codes(self):
        result = reader_result("rob2", {"mortality": ROB2_LOW})
        result["results"]["mortality"]["1.1"]["answer"] = "py (probably yes)"
        parsed = self.parse(result)
        self.assertEqual(parsed["results"]["mortality"]["1.1"]["answer"], "PY")

    def test_parse_answer_rejects_missing_item(self):
        result = reader_result("rob2", {"mortality": ROB2_LOW})
        del result["results"]["mortality"]["2.6"]
        with self.assertRaisesRegex(screen_ta.ParseError, "2.6"):
            self.parse(result)

    def test_parse_answer_rejects_missing_outcome(self):
        with self.assertRaisesRegex(screen_ta.ParseError, "aspiration"):
            self.parse(reader_result("rob2", {"mortality": ROB2_LOW}), wanted=("mortality", "aspiration"))

    def test_parse_answer_rejects_na_on_unconditional(self):
        result = reader_result("rob2", {"mortality": dict(ROB2_LOW, **{"1.1": "NA"})})
        with self.assertRaisesRegex(screen_ta.ParseError, "NA on a question without a condition"):
            self.parse(result)

    def test_na_allowed_on_conditional_question_without_na_option(self):
        """B2 ("If N/PN to B1") lists no NA in the tool; NA is still the answer when B1 is Y."""
        result = reader_result("robins", {"cardiac_arrest": {"B1": "Y", "B2": "NA", "B3": "N"}})
        parsed = self.parse(result, "robins", ("cardiac_arrest",))
        self.assertEqual(parsed["results"]["cardiac_arrest"]["B2"]["answer"], "NA")

    def test_parse_answer_rejects_option_not_listed(self):
        result = reader_result("robins", {"cardiac_arrest": {"2.4": "Y"}})
        with self.assertRaisesRegex(screen_ta.ParseError, "2.4"):
            self.parse(result, "robins", ("cardiac_arrest",))


class Readers(unittest.TestCase):
    def test_run_reader_parses_each_unit_against_its_results(self):
        good = reader_result("rob2", {"mortality": ROB2_LOW})
        send = FakeSend(lambda body, n: chat_response(as_text(good)))
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, KEYS):
            root, unit = make_root(tmp)
            unit = dict(unit, record_id="trial", tool="rob2", part=rob.PART,
                        results=unit_for("rob2", ["mortality"])["results"])
            other = dict(unit, record_id="trial2", results=unit_for("rob2", ["aspiration"])["results"])
            prompt = rob.load_prompt()
            with mock.patch.object(extract, "ROOT", root):
                summary = rob.run_reader([unit, other], "deepseek", Path(tmp) / "run", prompt, workers=1, send=send)
            lines = screen_ta.load_results(Path(tmp) / "run", "deepseek")
        self.assertEqual((summary["ok"], summary["failed"]), (1, 1))
        self.assertIsNotNone(lines["trial"]["result"])
        self.assertIn("aspiration", lines["trial2"]["parse_error"])
        self.assertEqual(send.bodies[0]["max_tokens"], 32000)
        self.assertTrue(any(p["type"] == "image_url" for p in send.bodies[0]["messages"][1]["content"]))

    def test_text_only_reader_config_sends_no_images(self):
        good = reader_result("rob2", {"mortality": ROB2_LOW})
        send = FakeSend(lambda body, n: chat_response(as_text(good)))
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, KEYS):
            root, unit = make_root(tmp)
            unit = dict(unit, record_id="trial", tool="rob2", part=rob.PART,
                        results=unit_for("rob2", ["mortality"])["results"])
            with mock.patch.object(extract, "ROOT", root):
                rob.run_reader([unit], "glm", Path(tmp) / "run", rob.load_prompt("rob-v1"), workers=1, send=send)
        self.assertFalse(any(p["type"] == "image_url" for p in send.bodies[0]["messages"][1]["content"]))


class Comparison(unittest.TestCase):
    def test_compare_groups_y_py(self):
        unit = unit_for("rob2", ["mortality"])
        a = reader_result("rob2", {"mortality": ROB2_LOW})
        b = reader_result("rob2", {"mortality": dict(ROB2_LOW, **{"1.1": "PY", "1.3": "PN", "5.1": "N"})})
        rows = rob.compare(unit, a, b)
        self.assertEqual(rows[("mortality", "1.1")], "agree")
        self.assertEqual(rows[("mortality", "1.3")], "agree")
        self.assertEqual(rows[("mortality", "5.1")], "disagree")
        self.assertEqual(sum(s == "disagree" for s in rows.values()), 1)

    def test_triage_critical_skips_domains(self):
        unit = unit_for("robins", ["cardiac_arrest"])
        a = reader_result("robins", {"cardiac_arrest": ROBINS_CRITICAL}, fill="Y")
        b = reader_result("robins", {"cardiac_arrest": dict(ROBINS_CRITICAL, B2="PY")}, fill="N")
        rows = rob.compare(unit, a, b)
        self.assertEqual(sorted(i for _, i in rows), ["B1", "B2", "B3"])
        self.assertTrue(all(s == "agree" for s in rows.values()))

    def test_triage_disagreement_queues_domains(self):
        unit = unit_for("robins", ["cardiac_arrest"])
        a = reader_result("robins", {"cardiac_arrest": ROBINS_CRITICAL})
        b = reader_result("robins", {"cardiac_arrest": {"B1": "N", "B2": "N", "B3": "N"}})
        rows = rob.compare(unit, a, b)
        self.assertEqual(len(rows), len(rob.tool_questions(rob.load_questions(), "robins")))
        self.assertTrue(all(s == "disagree" for s in rows.values()))

    def test_missing_reader_disputes_everything(self):
        unit = unit_for("rob2", ["mortality"])
        rows = rob.compare(unit, reader_result("rob2", {"mortality": ROB2_LOW}), None)
        self.assertTrue(rows and all(s == "disagree" for s in rows.values()))


class Adjudication(unittest.TestCase):
    def setUp(self):
        self.prompt = rob.load_prompt()
        self.tmp = tempfile.TemporaryDirectory()
        self.run = Path(self.tmp.name) / "run"
        self.unit = unit_for("rob2", ["mortality"])
        write_line(self.run, "sol", "s1", reader_result("rob2", {"mortality": ROB2_LOW}))
        write_line(self.run, "glm", "s1", reader_result("rob2", {"mortality": dict(ROB2_LOW, **{"5.1": "N"})}))

    def tearDown(self):
        self.tmp.cleanup()

    def answer(self, answers):
        folder = self.run / "adjudicator-answers"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "s1.jsonl").write_text(json.dumps({"record_id": "s1", "answer": {"answers": answers}}) + "\n")

    def test_export_lists_only_disputed_questions(self):
        self.assertEqual(rob.export(self.run, self.prompt, [self.unit], ("sol", "glm")), 1)
        item = json.loads((self.run / "adjudicator-queue" / "s1.jsonl").read_text())
        self.assertEqual(item["paths"], ["mortality/5.1"])
        self.assertIn("A: Y", item["user"])
        self.assertIn("B: N", item["user"])

    def test_import_rejects_unqueued_item(self):
        rob.export(self.run, self.prompt, [self.unit], ("sol", "glm"))
        self.answer({"mortality/5.1": {"answer": "Y", "doc": "D1", "page": 2, "quote": "q"},
                     "mortality/1.1": {"answer": "Y", "doc": "D1", "page": 2, "quote": "q"}})
        counts = rob.import_answers(self.run, self.prompt, [self.unit], "claude-opus-5-5", "s")
        self.assertEqual((counts["imported"], counts["invalid"]), (0, 1))
        line = screen_ta.load_results(self.run, "adjudicator")["s1"]
        self.assertIn("not a queued question", line["parse_error"])

    def test_draft_rows_and_sources(self):
        rob.export(self.run, self.prompt, [self.unit], ("sol", "glm"))
        self.answer({"mortality/5.1": {"answer": "Y", "doc": "D1", "page": 2, "quote": "q"}})
        rob.import_answers(self.run, self.prompt, [self.unit], "claude-opus-5-5", "s")
        out = Path(self.tmp.name) / "out"
        self.assertEqual(rob.draft(self.run, self.prompt, [self.unit], ("sol", "glm"), out), [])
        draft = rob._rows(out / "draft.csv")
        self.assertEqual([r["domain"] for r in draft], ["1", "2", "3", "4", "5", "overall"])
        self.assertTrue(all(r["judgement"] == r["algorithm"] and not r["reason"] for r in draft))
        answers = {r["item"]: r["source"] for r in rob._rows(out / "answers.csv")}
        self.assertEqual(answers["5.1"], "adjudicator")
        self.assertEqual(answers["1.1"], "readers")

    def test_draft_waits_for_adjudication(self):
        out = Path(self.tmp.name) / "out"
        self.assertEqual(rob.draft(self.run, self.prompt, [self.unit], ("sol", "glm"), out), ["s1"])

    def test_draft_rows_critical_at_triage(self):
        unit = unit_for("robins", ["cardiac_arrest"], study="n1")
        for name in ("sol", "glm"):
            write_line(self.run, name, "n1", reader_result("robins", {"cardiac_arrest": ROBINS_CRITICAL}))
        out = Path(self.tmp.name) / "out"
        self.assertEqual(rob.draft(self.run, self.prompt, [unit], ("sol", "glm"), out), [])
        draft = rob._rows(out / "draft.csv")
        self.assertEqual([(r["domain"], r["algorithm"]) for r in draft], [("B", "Critical"), ("overall", "Critical")])

    def test_draft_keeps_reasons(self):
        out = Path(self.tmp.name) / "out"
        out.mkdir()
        with open(out / "draft.csv", "w", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=rob.DRAFT_FIELDS)
            writer.writeheader()
            writer.writerow({"study": "s1", "tool": "rob2", "outcome": "mortality", "domain": "1",
                             "algorithm": "Low", "judgement": "Low", "reason": "1.1 Y: computer-generated"})
        with self.assertRaises(rob.DraftLocked):
            rob.draft(self.run, self.prompt, [self.unit], ("sol", "glm"), out)
        self.assertIn("computer-generated", (out / "draft.csv").read_text())


try:
    import openpyxl
except ImportError:  # the repo's code is stdlib; only the form tests build a workbook
    openpyxl = None


class ReasonsAndForms(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self.tmp.name)
        answers = [{"study": "s1", "tool": "rob2", "outcome": "mortality", "item": i, "answer": a, "doc": "D1",
                    "page": "2", "quote": "q" + i, "source": "readers"} for i, a in ROB2_LOW.items()]
        levels = [(d, "Low") for d in "12345"] + [("overall", "Low")]
        draft = [{"study": "s1", "tool": "rob2", "outcome": "mortality", "domain": d, "algorithm": lv,
                  "judgement": lv, "reason": ""} for d, lv in levels]
        for name, fields, rows in (("answers.csv", rob.ANSWER_FIELDS, answers), ("draft.csv", rob.DRAFT_FIELDS, draft)):
            with open(self.folder / name, "w", newline="") as fh:
                writer = csv.DictWriter(fh, fieldnames=fields)
                writer.writeheader()
                writer.writerows(rows)

    def tearDown(self):
        self.tmp.cleanup()

    def test_trace_reads_only_the_path(self):
        self.assertEqual(rob.trace("rob2", "1", ROB2_LOW), ("Low", ["1.2", "1.1", "1.3"]))
        self.assertEqual(rob.trace("robins", "B", ROBINS_CRITICAL), ("Critical", ["B1", "B2", "B3"]))

    def test_write_reasons_fills_empty_and_keeps_written(self):
        rows = rob._rows(self.folder / "draft.csv")
        rows[0]["reason"] = "written by hand"
        with open(self.folder / "draft.csv", "w", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=rob.DRAFT_FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        self.assertEqual(rob.write_reasons(self.folder), 5)
        rows = {r["domain"]: r["reason"] for r in rob._rows(self.folder / "draft.csv")}
        self.assertEqual(rows["1"], "written by hand")
        self.assertEqual(rows["5"], "Path: 5.2 N, 5.3 N, 5.1 Y")
        self.assertTrue(rows["overall"].startswith("Worst domain, no escalation applied: D1 Low"))

    def form(self, changes):
        rob.write_reasons(self.folder)
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "s1"
        ws.append(["Study: s1"])
        ws.append(rob.FORM_COLUMNS)
        for row in rob._rows(self.folder / "draft.csv"):
            judgement, reason = changes.get(row["domain"], (row["judgement"], ""))
            ws.append(["mortality", rob.domain_name("rob2", row["domain"]), row["algorithm"], row["judgement"],
                       row["reason"], "", judgement, reason])
        path = self.folder / "form.xlsx"
        wb.save(path)
        return path

    @unittest.skipUnless(openpyxl, "openpyxl not installed")
    def test_import_form_round_trip(self):
        out = rob.import_form(self.form({"5": ("Some concerns", "no analysis plan")}), "SF", self.folder)
        rows = {r["domain"]: r for r in rob._rows(out)}
        self.assertEqual((rows["5"]["draft"], rows["5"]["judgement"]), ("Low", "Some concerns"))
        self.assertEqual(rows["1"]["judgement"], "Low")

    @unittest.skipUnless(openpyxl, "openpyxl not installed")
    def test_import_form_requires_reason_on_change(self):
        with self.assertRaisesRegex(SystemExit, "without a reason"):
            rob.import_form(self.form({"5": ("High", "")}), "SF", self.folder)

    @unittest.skipUnless(openpyxl, "openpyxl not installed")
    def test_import_form_rejects_unknown_level(self):
        with self.assertRaisesRegex(SystemExit, "not one of"):
            rob.import_form(self.form({"5": ("Serious", "wrong tool")}), "SF", self.folder)


ROBINS_PROCEED_LOW = {"B1": "Y", "B2": "NA", "B3": "N", "1.1": "Y", "1.3": "N", "1.2": "Y", "1.4": "N", "2.1": "Y",
                      "2.4": "N", "2.5": "N", "3.1": "Y", "3.2": "N", "3.3": "N", "4.1": "Y", "4.2": "Y", "4.3": "Y",
                      "5.1": "N", "5.2": "N", "6.1": "Y"}
D1_LOW_EXCEPT = "Low (except for concerns about uncontrolled confounding)"


@unittest.skipUnless(openpyxl, "openpyxl not installed")
class BlindForms(unittest.TestCase):
    """The blind workbooks (screening/rob/make_blind_xlsx.py) built from the repo's results.csv, filled here: every
    RoB 2 result Low throughout, every ROBINS-I V2 result Critical at triage, except april2018 malignant hyperthermia,
    which proceeds and is Low (except for uncontrolled confounding)."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(rob.FOLDER))
        import make_blind_xlsx
        cls.tmp = tempfile.TemporaryDirectory()
        cls.blank = {tool: make_blind_xlsx.build(tool, "T", Path(cls.tmp.name)) for tool in ("rob2", "robins")}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        self.out = tempfile.TemporaryDirectory()
        self.folder = Path(self.out.name)
        self.books = {tool: openpyxl.load_workbook(path) for tool, path in self.blank.items()}
        for tool, wb in self.books.items():
            for ws in wb.worksheets[1:]:
                for outcome in self.outcomes(ws):
                    if tool == "rob2":
                        self.fill(ws, outcome, ROB2_LOW, dict.fromkeys("12345", "Low"), "Low")
                    elif (ws.title, outcome) == ("april2018", "malignant hyperthermia"):
                        levels = dict(dict.fromkeys("23456", "Low"), B="Proceed to the domains")
                        levels["1"] = D1_LOW_EXCEPT
                        self.fill(ws, outcome, ROBINS_PROCEED_LOW, levels, D1_LOW_EXCEPT)
                    else:
                        self.fill(ws, outcome, ROBINS_CRITICAL, {"B": "Critical (stop here)"}, "Critical")

    def tearDown(self):
        self.out.cleanup()

    @staticmethod
    def head(ws):
        return next(r for r in range(1, ws.max_row + 1) if ws.cell(r, 1).value == "Item")

    def outcomes(self, ws):
        row = self.head(ws)
        return [ws.cell(row, c).value for c in range(4, ws.max_column + 1, 2) if ws.cell(row, c).value]

    def cell(self, ws, outcome, key, support=False):
        """The response (or support) cell of one result: key is an item, or a domain ('B', '1'..'6', 'overall')."""
        row = self.head(ws)
        col = next(c for c in range(4, ws.max_column + 1, 2) if ws.cell(row, c).value == outcome)
        labels = {"B": "Triage", "overall": "Overall judgement"}
        for r in range(row + 1, ws.max_row + 1):
            if ws.cell(r, 1).value == key or ws.cell(r, 2).value == labels.get(key, "Domain %s judgement" % key):
                return ws.cell(r, col + int(support))
        raise KeyError(key)

    def fill(self, ws, outcome, answers, levels, overall):
        for item, answer in answers.items():
            self.cell(ws, outcome, item).value = answer
            self.cell(ws, outcome, item, support=True).value = "quote " + item
        for domain, level in dict(levels, overall=overall).items():
            self.cell(ws, outcome, domain).value = level
            self.cell(ws, outcome, domain, support=True).value = "reason " + domain

    def run_import(self):
        paths = {}
        for tool, wb in self.books.items():
            paths[tool] = self.folder / ("%s.xlsx" % tool)
            wb.save(paths[tool])
        rob.import_blind("Fernanda", paths["rob2"], paths["robins"], self.folder)
        judgements = {(r["study"], r["outcome"], r["domain"]): r
                      for r in rob._rows(self.folder / "blind_Fernanda_judgements.csv")}
        return judgements, (self.folder / "blind_Fernanda_check.md").read_text()

    def test_round_trip(self):
        judgements, check = self.run_import()
        answers = rob._rows(self.folder / "blind_Fernanda_answers.csv")
        self.assertIn({"study": "curasmur", "tool": "rob2", "outcome": "mortality", "item": "1.1", "answer": "Y",
                       "support": "quote 1.1"}, answers)
        d1 = judgements[("curasmur", "mortality", "1")]
        self.assertEqual((d1["judgement"], d1["reason"], d1["default"]), ("Low", "reason 1", "Low"))
        self.assertEqual(d1["path"], "1.2 Y, 1.1 Y, 1.3 N")
        mh = judgements[("april2018", "malignant_hyperthermia", "1")]
        self.assertEqual((mh["judgement"], mh["default"]), (rob.alg.LOW_EXCEPT, rob.alg.LOW_EXCEPT))
        self.assertEqual(judgements[("april2018", "malignant_hyperthermia", "B")]["judgement"], "Proceed")
        self.assertEqual(judgements[("april2018", "cardiac_arrest", "overall")]["default"], "Critical")
        self.assertNotIn(("april2018", "cardiac_arrest", "1"), judgements)
        self.assertIn("not the default: 0", check)

    def test_judgement_that_differs_from_the_default_is_listed(self):
        self.cell(self.books["rob2"]["curasmur"], "mortality", "2").value = "High"
        judgements, check = self.run_import()
        row = judgements[("curasmur", "mortality", "2")]
        self.assertEqual((row["judgement"], row["default"]), ("High", "Low"))
        overall = judgements[("curasmur", "mortality", "overall")]
        self.assertEqual(overall["default"], "High")  # the worst of the reviewer's own domain judgements
        self.assertIn("mortality, Domain 2: judged High; default Low", check)
        self.assertIn("mortality, Overall: judged Low; default High", check)

    def test_answer_the_algorithm_cannot_take_gives_no_default(self):
        ws = self.books["robins"]["april2018"]
        self.cell(ws, "malignant hyperthermia", "1.2").value = "NA"
        judgements, check = self.run_import()
        row = judgements[("april2018", "malignant_hyperthermia", "1")]
        self.assertEqual(row["default"], "")
        self.assertIn("item 1.2", row["note"])
        self.assertIn("malignant hyperthermia, Domain 1: judged Low except for uncontrolled confounding; "
                      "default none (ROBINS-I V2 domain 1, item 1.2", check)

    def test_refuses_a_response_the_form_does_not_offer(self):
        self.cell(self.books["rob2"]["sluga2005"], "any hypoxaemia", "1.1").value = "Yes"
        with self.assertRaisesRegex(SystemExit, r"sluga2005 any_hypoxaemia 1\.1: 'Yes'"):
            self.run_import()

    def test_refuses_a_missing_judgement(self):
        self.cell(self.books["robins"]["april2018"], "malignant hyperthermia", "4").value = None
        with self.assertRaisesRegex(SystemExit, "april2018 malignant_hyperthermia Domain 4: no judgement"):
            self.run_import()


class ConsensusImport(unittest.TestCase):
    """The returned consensus workbook (screening/rob/make_consensus_xlsx.py), small: one RoB 2 result, and three
    ROBINS-I V2 results. a stops at triage (SF stopped, Fernanda went on); b proceeds after one stopped; c proceeds
    after both stopped, so its domain rows were added to the tab during consensus."""
    ROBINS = [str(d) for d in range(1, 7)]

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self.tmp.name)
        self.results = self.folder / "results.csv"
        self.results.write_text("study,tool,outcome,result\ntrial,rob2,out_x,itt\nnrs,robins,out_a,counts\n"
                                "nrs,robins,out_b,counts\nnrs,robins,out_c,counts\n", encoding="utf-8")
        self.blind = {"SF": [], "Fernanda": []}
        for domain in ["1", "2", "3", "4", "5", "overall"]:
            self.add_blind("SF", "trial", "rob2", "out_x", domain, "Low")
            self.add_blind("Fernanda", "trial", "rob2", "out_x", domain, "High" if domain == "2" else "Low")
        for outcome in ("out_a", "out_b", "out_c"):
            self.add_blind("SF", "nrs", "robins", outcome, "B", "Critical")
            self.add_blind("SF", "nrs", "robins", outcome, "overall", "Critical")
        for outcome in ("out_a", "out_b"):
            self.add_blind("Fernanda", "nrs", "robins", outcome, "B", "Proceed")
            for domain in self.ROBINS + ["overall"]:
                self.add_blind("Fernanda", "nrs", "robins", outcome, domain, "Moderate")
        self.add_blind("Fernanda", "nrs", "robins", "out_c", "B", "Critical")
        self.add_blind("Fernanda", "nrs", "robins", "out_c", "overall", "Critical")
        self.write_blind()
        self.trial = [self.row("trial", "out_x", d, "Low", "agreed") for d in ["1", "2", "3", "4", "5", "overall"]]
        self.nrs = [self.row("nrs", "out_a", "B", "Critical", "stops"),
                    *[self.row("nrs", "out_a", d, "", "") for d in self.ROBINS],
                    self.row("nrs", "out_a", "overall", "Critical", "stops"),
                    self.row("nrs", "out_b", "B", "Proceed", "goes on"),
                    *[self.row("nrs", "out_b", d, "Moderate", "why") for d in self.ROBINS],
                    self.row("nrs", "out_b", "overall", "Serious", "together"),
                    self.row("nrs", "out_c", "B", "Proceed", "reopened"),
                    self.row("nrs", "out_c", "overall", "Moderate", "reopened"),
                    *[self.row("nrs", "out_c", d, "Moderate", "added") for d in self.ROBINS]]

    def tearDown(self):
        self.tmp.cleanup()

    def add_blind(self, who, study, tool, outcome, domain, judgement):
        self.blind[who].append({"study": study, "tool": tool, "outcome": outcome, "domain": domain,
                                "judgement": judgement, "reason": "%s says %s" % (who, judgement), "default": "",
                                "path": "", "note": ""})

    def write_blind(self):
        for who, rows in self.blind.items():
            with open(self.folder / ("blind_%s_judgements.csv" % who), "w", newline="", encoding="utf-8") as fh:
                writer = csv.DictWriter(fh, fieldnames=rob.BLIND_JUDGEMENT_FIELDS, lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)

    def row(self, study, outcome, domain, judgement, reason):
        """One workbook row: both reviewers' columns as the blind files hold them, then the consensus."""
        out = [outcome.replace("_", " "), {"B": "Triage", "overall": "Overall"}.get(domain, "Domain %s" % domain)]
        given = []
        for who in ("SF", "Fernanda"):
            held = next((r for r in self.blind[who] if (r["study"], r["outcome"], r["domain"]) == (study, outcome,
                                                                                                   domain)), None)
            given.append(held)
            out += [held["judgement"], held["reason"], ""] if held else [rob.CONSENSUS_STOPPED, "", ""]
        if all(given):
            out.append("yes" if given[0]["judgement"] == given[1]["judgement"] else "no")
        else:
            out.append("-")
        return out + [judgement, reason]

    def run_import(self):
        path = self.folder / "done.xlsx"
        head = [["Study", "x"], ["Results assessed", "x"], [], rob.CONSENSUS_HEADER]
        xlsx(path, {"trial": head + self.trial, "nrs": head + self.nrs})
        return rob.import_consensus(path, self.folder, self.results)

    def judgements(self):
        return rob._rows(self.folder / "judgements.csv")

    def set_consensus(self, tab, outcome, label, judgement=None, reason=None):
        row = next(r for r in tab if r[0] == outcome and r[1] == label)
        if judgement is not None:
            row[9] = judgement
        if reason is not None:
            row[10] = reason

    def test_round_trip(self):
        self.assertEqual(self.run_import(), 6 + 2 + 8 + 8)
        got = {(r["study"], r["outcome"], r["domain"]): r for r in self.judgements()}
        self.assertEqual(list(self.judgements()[0]), rob.CONSENSUS_FIELDS)
        d2 = got[("trial", "out_x", "2")]
        self.assertEqual((d2["tool"], d2["sf"], d2["fernanda"], d2["agreed"], d2["judgement"], d2["reason"]),
                         ("rob2", "Low", "High", "no", "Low", "agreed"))

    def test_critical_at_triage_keeps_triage_and_overall_only(self):
        self.run_import()
        domains = [r["domain"] for r in self.judgements() if r["outcome"] == "out_a"]
        self.assertEqual(domains, ["B", "overall"])

    def test_rows_added_after_triage_reopened_are_kept_in_domain_order(self):
        self.run_import()
        rows = [r for r in self.judgements() if r["outcome"] == "out_c"]
        self.assertEqual([r["domain"] for r in rows], ["B"] + self.ROBINS + ["overall"])
        d1 = rows[1]
        self.assertEqual((d1["sf"], d1["fernanda"], d1["agreed"], d1["judgement"]), ("", "", "-", "Moderate"))

    def test_overall_may_be_worse_than_the_worst_domain(self):
        self.assertTrue(self.run_import())
        got = {r["outcome"]: r for r in self.judgements() if r["domain"] == "overall"}
        self.assertEqual(got["out_b"]["judgement"], "Serious")

    def test_refuses_overall_better_than_the_worst_domain(self):
        self.set_consensus(self.nrs, "out b", "Overall", "Low")
        with self.assertRaisesRegex(SystemExit, "nrs out_b overall: Low is better than the worst domain, Moderate"):
            self.run_import()

    def test_refuses_a_judgement_without_a_reason(self):
        self.set_consensus(self.trial, "out x", "Domain 3", reason="")
        with self.assertRaisesRegex(SystemExit, "trial out_x Domain 3: no reason"):
            self.run_import()

    def test_refuses_an_unknown_level(self):
        self.set_consensus(self.trial, "out x", "Domain 3", "Moderate")
        with self.assertRaisesRegex(SystemExit, "trial out_x Domain 3: judgement 'Moderate' is not one of"):
            self.run_import()

    def test_refuses_a_domain_judgement_after_critical_triage(self):
        self.set_consensus(self.nrs, "out a", "Domain 2", "Low", "why")
        with self.assertRaisesRegex(SystemExit, "nrs out_a Domain 2: judged, but triage is Critical"):
            self.run_import()

    def test_refuses_critical_triage_without_critical_overall(self):
        self.set_consensus(self.nrs, "out a", "Overall", "Serious")
        with self.assertRaisesRegex(SystemExit, "nrs out_a overall: triage is Critical, overall is Serious"):
            self.run_import()

    def test_refuses_a_blank_domain_after_proceed(self):
        self.set_consensus(self.nrs, "out b", "Domain 2", "", "")
        with self.assertRaisesRegex(SystemExit, "nrs out_b Domain 2: no judgement"):
            self.run_import()

    def test_refuses_an_edited_reviewer_column(self):
        self.trial[0][2] = "High"
        with self.assertRaisesRegex(SystemExit, "trial out_x Domain 1: SF columns differ from blind_SF_judgements"):
            self.run_import()

    def test_refuses_a_missing_result(self):
        self.nrs = [r for r in self.nrs if r[0] != "out b"]
        with self.assertRaisesRegex(SystemExit, "nrs out_b: not in the workbook"):
            self.run_import()

    def test_refuses_a_row_for_a_result_not_assessed(self):
        self.nrs.append(self.row("nrs", "out_z", "overall", "Low", "why"))
        with self.assertRaisesRegex(SystemExit, "nrs: row for 'out z', not a result in results.csv"):
            self.run_import()

    def test_refuses_a_duplicate_row(self):
        self.trial.append(list(self.trial[0]))
        with self.assertRaisesRegex(SystemExit, "trial out_x Domain 1: more than one row"):
            self.run_import()

    def test_nothing_written_when_refused(self):
        self.set_consensus(self.trial, "out x", "Domain 3", reason="")
        with self.assertRaises(SystemExit):
            self.run_import()
        self.assertFalse((self.folder / "judgements.csv").exists())


class ReaderAccuracy(unittest.TestCase):
    """plan Task 6 Step 7: the algorithm on each reader's own answers, and Claude's draft, against judgements.csv."""

    @staticmethod
    def final(study, tool, outcome, levels):
        return [{"study": study, "tool": tool, "outcome": outcome, "domain": d, "judgement": j}
                for d, j in levels.items()]

    def test_levels_rob2(self):
        levels = rob.reader_levels("rob2", ROB2_LOW)
        self.assertEqual(levels, dict(dict.fromkeys("12345", "Low"), overall="Low"))

    def test_levels_robins_critical_at_triage(self):
        self.assertEqual(rob.reader_levels("robins", ROBINS_CRITICAL), {"B": "Critical", "overall": "Critical"})

    def test_levels_robins_proceed(self):
        levels = rob.reader_levels("robins", ROBINS_PROCEED_LOW)
        self.assertEqual((levels["B"], levels["1"], levels["2"], levels["overall"]),
                         ("Proceed", rob.alg.LOW_EXCEPT, "Low", rob.alg.LOW_EXCEPT))

    def test_levels_leave_out_what_the_algorithm_cannot_reach(self):
        answers = dict(ROB2_LOW)
        del answers["5.2"]
        levels = rob.reader_levels("rob2", answers)
        self.assertEqual(sorted(levels), ["1", "2", "3", "4"])

    def test_levels_with_no_triage_answer(self):
        self.assertEqual(rob.reader_levels("robins", {}), {})

    def test_levels_reproduce_the_draft(self):
        answers = {}
        for r in rob._rows(rob.FOLDER / "answers.csv"):
            answers.setdefault((r["study"], r["tool"], r["outcome"]), {})[r["item"]] = r["answer"]
        draft = {}
        for r in rob._rows(rob.FOLDER / "draft.csv"):
            draft.setdefault((r["study"], r["tool"], r["outcome"]), {})[r["domain"]] = r["algorithm"]
        self.assertEqual(len(answers), 41)
        for key, given in answers.items():
            self.assertEqual(rob.reader_levels(key[1], given), draft[key], key)

    def test_verdicts(self):
        verdict = rob.accuracy_verdict
        self.assertEqual(verdict("rob2", "1", "Low", "Low"), "agree")
        self.assertEqual(verdict("rob2", "overall", "Low", "High"), "more severe")
        self.assertEqual(verdict("robins", "5", "Serious", "Moderate"), "less severe")
        self.assertEqual(verdict("robins", "1", "Moderate", rob.alg.LOW_EXCEPT), "less severe")
        self.assertEqual(verdict("robins", "B", "Proceed", "Critical"), "more severe")
        self.assertEqual(verdict("robins", "B", "Critical", "Proceed"), "less severe")
        self.assertEqual(verdict("robins", "3", "Low", None), "no judgement")

    def world(self):
        final = (self.final("trial", "rob2", "out_x", dict(dict.fromkeys("1345", "Low"), **{"2": "Some concerns",
                                                                                            "overall": "Some concerns"}))
                 + self.final("nrs", "robins", "out_a", {"B": "Critical", "overall": "Critical"})
                 + self.final("nrs", "robins", "out_b", dict({"B": "Proceed", "overall": "Serious"},
                                                             **dict.fromkeys("123456", "Moderate"))))
        low = rob.reader_levels("rob2", ROB2_LOW)
        stops = rob.reader_levels("robins", ROBINS_CRITICAL)
        goes_on = rob.reader_levels("robins", ROBINS_PROCEED_LOW)
        source = {("trial", "out_x", d): v for d, v in low.items()}
        source.update({("nrs", "out_a", d): v for d, v in goes_on.items()})
        source.update({("nrs", "out_b", d): v for d, v in stops.items()})
        return final, {"sol": source, "other": {k: v for k, v in source.items() if k[0] == "trial"}}

    def test_rows_score_only_the_consensus_judgements(self):
        final, sources = self.world()
        rows = rob.accuracy_rows(final, sources)
        self.assertEqual(len(rows), 6 + 2 + 8)
        got = {(r["study"], r["outcome"], r["domain"]): r["verdicts"]["sol"] for r in rows}
        self.assertEqual(got[("trial", "out_x", "1")], "agree")
        self.assertEqual(got[("trial", "out_x", "2")], "less severe")
        self.assertEqual(got[("nrs", "out_a", "B")], "less severe")  # goes on where the consensus stops
        self.assertNotIn(("nrs", "out_a", "1"), got)  # its domains have no consensus judgement to score
        self.assertEqual(got[("nrs", "out_b", "B")], "more severe")  # stops where the consensus goes on
        self.assertEqual(got[("nrs", "out_b", "1")], "no judgement")
        self.assertEqual(got[("nrs", "out_b", "overall")], "more severe")

    def test_text(self):
        final, sources = self.world()
        text = rob.accuracy_text(rob.accuracy_rows(final, sources), ["sol", "other"], "header")
        self.assertIn("| sol | 0/1 (0.0%) | 4/6 (66.7%) | 0/2 (0.0%) | 0/2 (0.0%) | 0/10 (0.0%) |", text)
        self.assertIn("| other | 0/1 (0.0%) | 4/6 (66.7%) | 0/2 (0.0%) | 0/2 (0.0%) | 0/10 (0.0%) |", text)
        self.assertIn("| Domain 2 | 1 | 0 | 0.0 | 0 | 1 | 0 |", text)
        self.assertIn("| Triage | 2 | 0 | 0.0 | 1 | 1 | 0 |", text)
        self.assertIn("| Domain 1 | 1 | 0 | 0.0 | 0 | 0 | 1 |", text)
        self.assertIn("| trial | out x | Domain 2 | Some concerns | Low | Low |", text)
        self.assertNotIn("| trial | out x | Domain 1 |", text)
        self.assertIn("| nrs | out b | Domain 1 | Moderate | — | — |", text)


if __name__ == "__main__":
    unittest.main()
