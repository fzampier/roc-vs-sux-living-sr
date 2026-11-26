import base64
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
import extract_schema as es  # noqa: E402
import screen_ta  # noqa: E402
from test_screen_ta import FakeSend, chat_response  # noqa: E402

KEYS = {"OPENAI_API_KEY": "o", "DEEPSEEK_API_KEY": "d"}


def make_root(tmp):
    """A study with one PDF report (2 text pages, 2 images) and one registration (text only)."""
    root = Path(tmp)
    (root / "t").mkdir()
    (root / "t" / "a.txt").write_text("=== Page 1 ===\nRandomised trial\n=== Page 2 ===\nFirst-pass success: "
                                      "45 of 83 patients (rocuronium) and 50 of 84 (succinylcholine)\n")
    (root / "t" / "r.txt").write_text("=== Page 1 ===\nNCT1 registration\n")
    (root / "img").mkdir()
    for n in (1, 2):
        (root / "img" / ("p-%d.png" % n)).write_bytes(b"png%d" % n)
    docs = [{"study": "trial", "label": "D1", "kind": "article", "record_id": "PM1", "file": "a.pdf",
             "use": "extraction", "text_path": "t/a.txt", "pages": "2", "images": "2", "images_dir": "img",
             "text_sha256": "x", "images_sha256": "y"},
            {"study": "trial", "label": "D2", "kind": "registration", "record_id": "NCT1", "file": "r.json",
             "use": "extraction", "text_path": "t/r.txt", "pages": "1", "images": "0", "images_dir": "",
             "text_sha256": "z", "images_sha256": ""}]
    return root, {"record_id": "trial.outcomes", "study": "trial", "stratum": "rct", "part": "outcomes",
                  "docs": docs}


class Prompt(unittest.TestCase):
    def test_part_files_hold_the_templates(self):
        prompt = extract.load_prompt("ex-v1")
        for stratum in ("rct", "nrs"):
            for part in ("characteristics", "outcomes"):
                self.assertIn("```json\n%s\n```" % es.template(stratum, part),
                              prompt["raw"]["%s_%s.md" % (stratum, part)])
        self.assertEqual(extract.prompt_readers(prompt), ("sol", "deepseek"))

    def test_ex_v2_part_files_hold_the_templates(self):
        prompt = extract.load_prompt("ex-v2")
        for stratum in ("rct", "nrs"):
            for part in ("characteristics", "outcomes"):
                self.assertIn("```json\n%s\n```" % es.template(stratum, part),
                              prompt["raw"]["%s_%s.md" % (stratum, part)])
        self.assertEqual(prompt["config"]["readers"]["deepseek"]["max_tokens"], 32000)
        self.assertEqual(prompt["config"]["readers"]["deepseek"]["retry_max_tokens"], 64000)
        self.assertEqual(prompt["config"]["readers"]["sol"]["max_tokens"], 16000)

    def test_ex_v3_is_ex_v2_with_kimi_for_deepseek(self):
        v2, v3 = extract.load_prompt("ex-v2"), extract.load_prompt("ex-v3")
        for name in extract.PROMPT_FILES[:6]:
            self.assertEqual(v3["raw"][name], v2["raw"][name], name)
        self.assertEqual(v3["raw"]["claude_code.md"], v2["raw"]["claude_code.md"].replace("ex-v2", "ex-v3"))
        self.assertEqual(extract.prompt_readers(v3), ("sol", "kimi"))
        self.assertEqual(v3["config"]["readers"]["sol"], v2["config"]["readers"]["sol"])
        kimi = v3["config"]["readers"]["kimi"]
        self.assertEqual((kimi["provider"], kimi["model"]), ("moonshot", "kimi-k3"))
        self.assertNotIn("temperature", kimi["params"])
        self.assertEqual((kimi["max_tokens"], kimi["retry_max_tokens"]), (32000, 64000))
        self.assertEqual(v3["config"]["images"], v2["config"]["images"])

    def test_system_for_joins_rules_and_part(self):
        prompt = extract.load_prompt("ex-v1")
        system = extract.system_for(prompt, "nrs", "outcomes")
        self.assertTrue(system.startswith(prompt["raw"]["reader_system.md"]))
        self.assertIn("Part: outcomes (non-randomised study)", system)


class Content(unittest.TestCase):
    def test_texts_then_page_images(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, unit = make_root(tmp)
            parts = extract.user_content(unit, root=root)
        self.assertIn("D1: a.pdf (article; 2 pages, with page images)", parts[0]["text"])
        self.assertIn("D2: r.json (registration; 1 page)", parts[0]["text"])
        self.assertIn("##### D1: text layer #####", parts[1]["text"])
        self.assertEqual(parts[3]["text"], "D1 page 1 (image):")
        self.assertEqual(parts[4]["image_url"]["url"], "data:image/png;base64," + base64.b64encode(b"png1").decode())
        self.assertEqual(len(parts), 7)


class LoadUnits(unittest.TestCase):
    def _write(self, tmp, stratum, use):
        folder = Path(tmp)
        (folder / "studies.csv").write_text("study,stratum\ntrial,%s\n" % stratum)
        (folder / "documents.csv").write_text("study,use\ntrial,%s\n" % use)
        return folder / "documents.csv", folder / "studies.csv"

    def test_good_study_gives_two_units(self):
        with tempfile.TemporaryDirectory() as tmp:
            documents, table = self._write(tmp, "rct", "extraction")
            units = extract.load_units(None, documents, table)
        self.assertEqual([u["record_id"] for u in units], ["trial.characteristics", "trial.outcomes"])

    def test_unknown_stratum_names_the_study(self):
        with tempfile.TemporaryDirectory() as tmp:
            documents, table = self._write(tmp, "cohort", "extraction")
            with self.assertRaisesRegex(screen_ta.ScreeningError, "trial"):
                extract.load_units(None, documents, table)

    def test_study_without_extraction_documents_names_the_study(self):
        with tempfile.TemporaryDirectory() as tmp:
            documents, table = self._write(tmp, "rct", "context")
            with self.assertRaisesRegex(screen_ta.ScreeningError, "trial"):
                extract.load_units(None, documents, table)


class Runs(unittest.TestCase):
    def test_run_reader_validates_and_archives(self):
        good = {"outcomes": {"first_attempt_success": {
            "status": {"value": "reported", "doc": "D1", "page": 2, "quote": "First-pass success", "where": "text"},
            "itt": {"rocuronium_1.2": {"events": {"value": 45, "doc": "D1", "page": 2, "quote": "45 of 83",
                                                  "where": "text"}}}}}}
        send = FakeSend(lambda body, n: chat_response(json.dumps(good)))
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, KEYS):
            root, unit = make_root(tmp)
            prompt = extract.load_prompt("ex-v1")
            with mock.patch.object(extract, "ROOT", root):
                summary = extract.run_reader([unit], "deepseek", Path(tmp) / "run", prompt, send=send)
            line = screen_ta.load_results(Path(tmp) / "run", "deepseek")["trial.outcomes"]
        self.assertEqual(summary["ok"], 1)
        self.assertEqual(line["result"]["fields"]["outcomes/first_attempt_success/itt/rocuronium_1.2/events"]["value"],
                         45)
        self.assertIsInstance(send.bodies[0]["messages"][1]["content"], list)
        self.assertEqual(send.bodies[0]["max_tokens"], 16000)

    def test_run_meta_refuses_changed_inputs_and_takes_new_units(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, unit = make_root(tmp)
            prompt = extract.load_prompt("ex-v1")
            run = Path(tmp) / "run"
            extract.run_meta(run, prompt, [unit])
            other = dict(unit, record_id="trial.characteristics", part="characteristics")
            extract.run_meta(run, prompt, [unit, other])
            changed = dict(unit, docs=[dict(unit["docs"][0], text_sha256="changed"), unit["docs"][1]])
            with self.assertRaises(screen_ta.ScreeningError):
                extract.run_meta(run, prompt, [changed])

    def test_check_only_run_meta_adds_no_units(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, unit = make_root(tmp)
            prompt = extract.load_prompt("ex-v1")
            run = Path(tmp) / "run"
            extract.run_meta(run, prompt, [unit], record=False)
            self.assertEqual(json.loads((run / "run.json").read_text())["inputs"], {})
            changed = dict(unit, docs=[dict(unit["docs"][0], text_sha256="changed"), unit["docs"][1]])
            meta = extract.run_meta(run, prompt, [changed])
            self.assertEqual(meta["inputs"]["trial.outcomes"]["D1"]["text_sha256"], "changed")
            with self.assertRaises(screen_ta.ScreeningError):  # recorded units are still checked
                extract.run_meta(run, prompt, [unit], record=False)
            with self.assertRaises(screen_ta.ScreeningError):
                extract.run_meta(run, dict(prompt, sha256="other"), [], record=False)

    def test_run_reader_uses_each_groups_system_prompt_and_sends_images(self):
        def valid(body, n):
            system = body["messages"][0]["content"]
            name = "cardiac_arrest" if "Part: outcomes (non-randomised study)" in system else "first_attempt_success"
            return chat_response(json.dumps({"outcomes": {name: {"status": {
                "value": "reported", "doc": "D1", "page": 2, "quote": "First-pass success", "where": "text"}}}}))
        send = FakeSend(valid)
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, KEYS):
            root, rct = make_root(tmp)
            nrs = dict(rct, record_id="cohort.outcomes", study="cohort", stratum="nrs")
            prompt = extract.load_prompt("ex-v1")
            with mock.patch.object(extract, "ROOT", root):
                summary = extract.run_reader([rct, nrs], "deepseek", Path(tmp) / "run", prompt, workers=1, send=send)
        self.assertEqual((summary["ok"], summary["failed"]), (2, 0))
        self.assertEqual(len(send.bodies), 2)
        systems = [b["messages"][0]["content"] for b in send.bodies]
        rct_system = [x for x in systems if "Part: outcomes (randomised trial)" in x]
        nrs_system = [x for x in systems if "Part: outcomes (non-randomised study)" in x]
        self.assertEqual((len(rct_system), len(nrs_system)), (1, 1))
        self.assertNotIn("Part: outcomes (non-randomised study)", rct_system[0])
        self.assertNotIn("Part: outcomes (randomised trial)", nrs_system[0])
        for body in send.bodies:
            self.assertTrue(any(p.get("type") == "image_url" for p in body["messages"][1]["content"]))


class MainRecords(unittest.TestCase):
    """Only `readers` records a unit's inputs in run.json (final review, section C)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root, self.unit = make_root(self.tmp.name)
        self.run = Path(self.tmp.name) / "run"

    def main(self, units, *argv):
        with mock.patch.object(extract, "load_units", lambda studies=None: units), \
                mock.patch.object(extract, "run_reader", return_value={"ok": 1}):
            return extract.main(list(argv) + ["--run", str(self.run)])

    def inputs(self):
        return json.loads((self.run / "run.json").read_text(encoding="utf-8"))["inputs"]

    def test_export_on_a_fresh_run_then_readers_with_changed_documents(self):
        self.assertEqual(self.main([self.unit], "export"), 3)  # awaiting readers
        self.assertEqual(self.inputs(), {})
        changed = dict(self.unit, docs=[dict(self.unit["docs"][0], text_sha256="changed"), self.unit["docs"][1]])
        self.assertEqual(self.main([changed], "readers"), 0)
        self.assertEqual(self.inputs()["trial.outcomes"]["D1"]["text_sha256"], "changed")
        with self.assertRaises(screen_ta.ScreeningError):
            self.main([self.unit], "export")

    def test_unknown_reader_is_refused_before_run_json_is_written(self):
        with self.assertRaises(screen_ta.ScreeningError):
            self.main([self.unit], "readers", "--reader", "bogus")
        self.assertFalse((self.run / "run.json").exists())


def leaf(value, page=2, quote="45 of 83 patients", where="text", doc="D1"):
    return {"value": value, "doc": doc, "page": page, "quote": quote, "where": where}


EV = "outcomes/first_attempt_success/itt/rocuronium_1.2/events"


class Compare(unittest.TestCase):
    def setUp(self):
        self.pages = {"D1": ["Randomised trial", "First-pass success: 45 of 83 patients (rocuronium)"]}
        self.unit = {"stratum": "rct", "part": "outcomes"}

    def run_cmp(self, la, lb):
        return extract.compare_unit(self.unit, {"fields": {EV: la}}, {"fields": {EV: lb}}, self.pages)[EV]

    def test_same_value_with_a_found_quote_agrees(self):
        self.assertEqual(self.run_cmp(leaf(45), leaf(45, quote="made up")).get("status"), "agree")

    def test_same_value_no_quote_found_is_unsupported(self):
        self.assertEqual(self.run_cmp(leaf(45, quote="scrambled cells"), leaf(45, quote="other")).get("status"),
                         "unsupported")

    def test_different_values_disagree_and_missing_reader_disputes_everything(self):
        self.assertEqual(self.run_cmp(leaf(45), leaf(46)).get("status"), "disagree")
        rows = extract.compare_unit(self.unit, {"fields": {EV: leaf(45)}}, None, self.pages)
        self.assertEqual(rows[EV]["status"], "disagree")

    def test_figure_values_and_nulls_agree_without_quotes(self):
        self.assertEqual(self.run_cmp(leaf(45, quote="", where="figure"),
                                      leaf(45, quote="", where="figure")).get("status"), "agree")
        self.assertEqual(self.run_cmp(dict(es.NULL), dict(es.NULL)).get("status"), "agree")

    def test_text_fields_agree_after_normalising(self):
        path = "outcomes/first_attempt_success/definition"
        a = {"fields": {path: leaf("First-pass success.", quote="First-pass success")}}
        b = {"fields": {path: leaf("first pass success", quote="First-pass success")}}
        self.assertEqual(extract.compare_unit(self.unit, a, b, self.pages)[path]["status"], "agree")


    def test_not_reported_status_agrees(self):
        path = "outcomes/mortality/status"
        t = es.leaf_type("rct", "outcomes", path)
        la = es.leaf({"value": "not_reported"}, t, path)
        lb = es.leaf({"value": None}, t, path)
        rows = extract.compare_unit(self.unit, {"fields": {path: la}}, {"fields": {path: lb}}, self.pages)
        self.assertEqual(rows[path]["status"], "agree")


class Awaiting(unittest.TestCase):
    def test_missing_reader_answers_wait_and_are_not_queued(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, unit = make_root(tmp)
            run = Path(tmp) / "run"
            prompt = extract.load_prompt("ex-v1")
            readers = ("sol", "deepseek")
            self.assertEqual(extract.awaiting_readers(run, [unit], readers), ["trial.outcomes"])
            screen_ta.ChunkWriter(run / "sol").write({"record_id": unit["record_id"], "reader": "sol",
                                                      "result": {"fields": {EV: leaf(45)}, "notes": ""}})
            self.assertEqual(extract.awaiting_readers(run, [unit], readers), ["trial.outcomes"])
            self.assertEqual(extract.export(run, prompt, [unit], readers, root=root), 0)
            self.assertFalse((run / "adjudicator-queue" / "trial.outcomes.jsonl").exists())


class Adjudication(unittest.TestCase):
    def test_every_disputed_path_and_no_other(self):
        unit = {"stratum": "rct", "part": "outcomes"}
        item = {"paths": [EV]}
        ok = extract.adjudication({"fields": {EV: leaf(45)}}, item, unit)
        self.assertEqual(ok["fields"][EV]["value"], 45)
        with self.assertRaises(extract.ParseError):
            extract.adjudication({"fields": {}}, item, unit)
        with self.assertRaises(extract.ParseError):
            extract.adjudication({"fields": {EV: leaf(45), "outcomes/mortality/status": leaf("reported")}}, item, unit)

    def test_export_then_import_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, unit = make_root(tmp)
            run = Path(tmp) / "run"
            prompt = extract.load_prompt("ex-v1")
            for name, value in (("sol", 45), ("deepseek", 46)):
                screen_ta.ChunkWriter(run / name).write({"record_id": unit["record_id"], "reader": name,
                                                         "result": {"fields": {EV: leaf(value)}, "notes": ""}})
            n = extract.export(run, prompt, [unit], ("sol", "deepseek"), root=root)
            item = json.loads((run / "adjudicator-queue" / "trial.outcomes.jsonl").read_text())
            (run / "adjudicator-answers").mkdir()
            (run / "adjudicator-answers" / "trial.outcomes.jsonl").write_text(json.dumps(
                {"record_id": "trial.outcomes", "answer": {"fields": {EV: leaf(45)}}}) + "\n")
            counts = extract.import_answers(run, prompt, [unit], "claude-opus-5-5", "s1", root=root)
            line = screen_ta.load_results(run, "adjudicator")["trial.outcomes"]
        self.assertEqual(n, 1)
        self.assertEqual(item["paths"], [EV])
        self.assertNotIn("sol", json.dumps(item))
        self.assertNotIn("deepseek", json.dumps(item))
        self.assertEqual(counts["imported"], 1)
        self.assertEqual(line["verification"][EV], "verified")
        self.assertEqual(line["call"]["session"], "s1")
        self.assertNotIn("notes:", item["user"])

    def test_queue_carries_both_readers_notes_blind(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, unit = make_root(tmp)
            run = Path(tmp) / "run"
            prompt = extract.load_prompt("ex-v1")
            for name, value, note in (("sol", 45, "count computed from 54%"), ("deepseek", 46, "90-day: 12 vs 14")):
                screen_ta.ChunkWriter(run / name).write({"record_id": unit["record_id"], "reader": name,
                                                         "result": {"fields": {EV: leaf(value)}, "notes": note}})
            extract.export(run, prompt, [unit], ("sol", "deepseek"), root=root)
            item = json.loads((run / "adjudicator-queue" / "trial.outcomes.jsonl").read_text())
        self.assertIn("Reader A notes:\ncount computed from 54%", item["user"])
        self.assertIn("Reader B notes:\n90-day: 12 vs 14", item["user"])
        self.assertNotIn("sol", json.dumps(item))
        self.assertNotIn("deepseek", json.dumps(item))


class Final(unittest.TestCase):
    def test_merge_takes_agreed_from_the_reader_with_a_found_quote(self):
        rows = {EV: {"type": ("int",), "a": leaf(45, quote="bad"), "b": leaf(45), "check_a": "not_found",
                     "check_b": "verified", "status": "agree"},
                "outcomes/mortality/status": {"type": ("cat",), "a": leaf("reported"), "b": dict(es.NULL),
                                              "check_a": "verified", "check_b": "n/a", "status": "disagree"}}
        fields, pending = extract.merge(rows, None)
        self.assertEqual(fields[EV]["quote"], "45 of 83 patients")
        self.assertEqual(fields[EV]["source"], "readers")
        self.assertEqual(pending, ["outcomes/mortality/status"])
        fields, pending = extract.merge(rows, {"fields": {"outcomes/mortality/status": leaf("reported")}})
        self.assertEqual((fields["outcomes/mortality/status"]["source"], pending), ("adjudicator", []))

    def test_drop_empty_arms(self):
        fields = {EV: leaf(45), "outcomes/first_attempt_success/itt/rocuronium_1/events": dict(es.NULL),
                  "outcomes/first_attempt_success/itt/rocuronium_1/total": dict(es.NULL),
                  "outcomes/mortality/status": dict(es.NULL)}
        out = extract.drop_empty_arms(fields, "rct")
        self.assertEqual(sorted(out), sorted([EV, "outcomes/mortality/status"]))

    def test_study_with_a_unit_missing_a_reader_is_not_written(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, outcomes = make_root(tmp)
            chars = dict(outcomes, record_id="trial.characteristics", part="characteristics")
            run, out = Path(tmp) / "run", Path(tmp) / "out"
            prompt = {"version": "ex-v1"}
            readers = ("sol", "deepseek")
            for name in readers:
                screen_ta.ChunkWriter(run / name).write({"record_id": chars["record_id"], "reader": name,
                                                         "result": {"fields": {"study/sites": leaf(45)}, "notes": ""}})
            screen_ta.ChunkWriter(run / "sol").write({"record_id": outcomes["record_id"], "reader": "sol",
                                                      "result": {"fields": {EV: leaf(45)}, "notes": ""}})
            summary = extract.write_final(run, prompt, [chars, outcomes], readers, out=out, root=root)
            self.assertFalse((out / "final" / "trial.json").exists())
            self.assertGreater(summary[0]["pending"], 0)
            record = extract.final_study(run, [chars, outcomes], readers, root)
            self.assertIn("trial.outcomes: awaiting readers", record["pending"])


class WriteFinal(unittest.TestCase):
    STATUS = "outcomes/mortality/status"
    DEF = "outcomes/mortality/definition"
    FALSE_ARM = "outcomes/first_attempt_success/itt/bogus_arm/events"
    PLAIN = "outcomes/first_attempt_success/definition"
    FAS = "outcomes/first_attempt_success/status"

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root, unit = make_root(self.tmp.name)
        self.unit = unit
        self.run, self.out = Path(self.tmp.name) / "run", Path(self.tmp.name) / "out"
        self.readers = ("sol", "deepseek")
        self.prompt = {"version": "ex-v1"}

    def archive(self, name, unit, fields, kind=None):
        screen_ta.ChunkWriter(self.run / name).write({"record_id": unit["record_id"], "reader": name,
                                                      "result": {"fields": fields, "notes": ""}})

    def populate(self, unit):
        nr = leaf("not_reported", page=None, quote="", where="none")
        both = {self.STATUS: nr, self.FAS: leaf("reported", quote="First-pass success"),
                self.PLAIN: dict(es.NULL), EV: leaf(45)}
        self.archive("sol", unit, dict(both, **{self.DEF: leaf("28-day", quote="Randomised trial", page=1),
                                                self.FALSE_ARM: leaf(7)}))
        self.archive("deepseek", unit, dict(both, **{self.DEF: dict(es.NULL)}))
        screen_ta.ChunkWriter(self.run / "adjudicator").write({
            "record_id": unit["record_id"], "reader": "adjudicator",
            "result": {"fields": {self.DEF: dict(es.NULL), self.FALSE_ARM: dict(es.NULL)}}})

    def rows(self):
        with open(self.out / "extracted.csv", newline="", encoding="utf-8") as fh:
            return list(csv.DictReader(fh))

    def test_success_path_rows_and_json(self):
        self.populate(self.unit)
        summary = extract.write_final(self.run, self.prompt, [self.unit], self.readers, out=self.out, root=self.root)
        self.assertEqual(summary, [{"study": "trial", "fields": 5, "pending": 0}])
        by_path = {r["path"]: r for r in self.rows()}
        self.assertEqual(by_path[self.STATUS]["value"], "not_reported")
        self.assertEqual((by_path[self.DEF]["value"], by_path[self.DEF]["source"]), ("", "adjudicator"))
        self.assertNotIn(self.PLAIN, by_path)
        self.assertEqual(by_path[EV]["doc"], "D1")
        self.assertEqual(by_path[EV]["file"], "a.pdf")
        self.assertEqual(by_path[self.FALSE_ARM]["value"], "")
        self.assertEqual(by_path[self.FALSE_ARM]["source"], "adjudicator")
        record = json.loads((self.out / "final" / "trial.json").read_text(encoding="utf-8"))
        self.assertNotIn(self.FALSE_ARM, record["fields"])
        self.assertIn(self.FALSE_ARM, record["dropped"])

    def test_second_study_keeps_the_first_studys_rows(self):
        self.populate(self.unit)
        extract.write_final(self.run, self.prompt, [self.unit], self.readers, out=self.out, root=self.root)
        other = dict(self.unit, record_id="b.outcomes", study="b")
        self.populate(other)
        extract.write_final(self.run, self.prompt, [other], self.readers, out=self.out, root=self.root)
        self.assertEqual({r["study"] for r in self.rows()}, {"trial", "b"})

    def test_pending_study_has_no_rows(self):
        self.archive("sol", self.unit, {self.DEF: leaf("28-day", quote="Randomised trial", page=1)})
        self.archive("deepseek", self.unit, {self.DEF: dict(es.NULL)})
        summary = extract.write_final(self.run, self.prompt, [self.unit], self.readers, out=self.out, root=self.root)
        self.assertEqual(summary[0]["pending"], 1)
        self.assertEqual(self.rows(), [])


class ArmKeysAcrossParts(unittest.TestCase):
    """An outcome arm key that is not an arms/ key is renamed or left pending (final review, section B)."""
    ROC = "outcomes/first_attempt_success/itt/rocuronium/events"
    SUX = "outcomes/first_attempt_success/itt/succinylcholine_1/events"

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root, self.outcomes = make_root(self.tmp.name)
        self.chars = dict(self.outcomes, record_id="trial.characteristics", part="characteristics")
        self.run, self.out = Path(self.tmp.name) / "run", Path(self.tmp.name) / "out"
        self.readers = ("sol", "deepseek")

    def archive(self, arms):
        chars = {"arms/%s/n_randomised" % key: leaf(n, quote="%s patients" % n if n == 83 else "of %d" % n)
                 for key, n in arms}
        outcomes = {self.ROC: leaf(45), self.SUX: leaf(50, quote="50 of 84")}
        for name in self.readers:
            for unit, fields in ((self.chars, chars), (self.outcomes, outcomes)):
                screen_ta.ChunkWriter(self.run / name).write({"record_id": unit["record_id"], "reader": name,
                                                              "result": {"fields": fields, "notes": ""}})

    def final(self, aliases=None):
        return extract.final_study(self.run, [self.chars, self.outcomes], self.readers, self.root, aliases=aliases)

    def test_one_key_of_the_agent_on_each_side_is_renamed(self):
        self.archive([("rocuronium_1.2", 83), ("succinylcholine_1", 84)])
        record = self.final()
        self.assertEqual(record["pending"], [])
        self.assertEqual(record["arm_renames"], {"rocuronium": "rocuronium_1.2"})
        renamed = "outcomes/first_attempt_success/itt/rocuronium_1.2/events"
        self.assertEqual(record["fields"][renamed]["value"], 45)
        self.assertNotIn(self.ROC, record["fields"])
        self.assertIn(self.SUX, record["fields"])

    def test_two_arms_of_the_agent_leave_the_key_pending(self):
        self.archive([("rocuronium_0.6", 83), ("rocuronium_1.2", 83), ("succinylcholine_1", 84)])
        record = self.final()
        self.assertIn("outcome arm key rocuronium not among arms", record["pending"])
        self.assertEqual(record["arm_renames"], {})
        summary = extract.write_final(self.run, {"version": "ex-v1"}, [self.chars, self.outcomes], self.readers,
                                      out=self.out, root=self.root, aliases=Path(self.tmp.name) / "none.csv")
        self.assertGreater(summary[0]["pending"], 0)
        self.assertFalse((self.out / "final" / "trial.json").exists())

    def test_alias_file_resolves_the_ambiguous_key(self):
        self.archive([("rocuronium_0.6", 83), ("rocuronium_1.2", 83), ("succinylcholine_1", 84)])
        aliases = Path(self.tmp.name) / "arm_aliases.csv"
        aliases.write_text("study,alias,arm,basis\ntrial,rocuronium,rocuronium_1.2,FGZ 2026-10-12: one dose in "
                           "the outcomes table\n", encoding="utf-8")
        summary = extract.write_final(self.run, {"version": "ex-v1"}, [self.chars, self.outcomes], self.readers,
                                      out=self.out, root=self.root, aliases=aliases)
        self.assertEqual(summary[0]["pending"], 0)
        record = json.loads((self.out / "final" / "trial.json").read_text(encoding="utf-8"))
        self.assertEqual(record["arm_renames"], {"rocuronium": "rocuronium_1.2"})
        self.assertIn("outcomes/first_attempt_success/itt/rocuronium_1.2/events", record["fields"])

    def test_alias_to_a_key_that_is_not_an_arm_stays_pending(self):
        self.archive([("rocuronium_0.6", 83), ("rocuronium_1.2", 83), ("succinylcholine_1", 84)])
        record = self.final(aliases={("trial", "rocuronium"): "rocuronium_2"})
        self.assertIn("outcome arm key rocuronium not among arms", record["pending"])

    def test_alias_file_needs_every_column(self):
        aliases = Path(self.tmp.name) / "arm_aliases.csv"
        aliases.write_text("study,alias,arm,basis\ntrial,rocuronium,rocuronium_1.2,\n", encoding="utf-8")
        with self.assertRaises(screen_ta.ScreeningError):
            extract.load_aliases(aliases)
        self.assertEqual(extract.load_aliases(Path(self.tmp.name) / "absent.csv"), {})
