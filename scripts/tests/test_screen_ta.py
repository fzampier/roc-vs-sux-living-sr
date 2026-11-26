import contextlib
import csv
import io
import json
import os
import shutil
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import screen_ta  # noqa: E402
from screen_ta import (ParseError, adjudicator_message, export_queue, import_answers, load_prompt,  # noqa: E402
                       load_results, main, parse_answer, route, run_reader, user_message, write_decisions)

GOOD = '{"decision": "include", "fails": "none", "trace": false, "reason": "RCT of rocuronium vs succinylcholine"}'
KEYS = {"ZAI_API_KEY": "z", "MOONSHOT_API_KEY": "m"}


def record(rid, title="Rocuronium vs succinylcholine in the ED", abstract="An abstract.", **extra):
    row = {"record_id": rid, "title": title, "other_titles": "", "year": "2020", "journal": "J Test",
           "pub_type": "Journal Article", "abstract": abstract, "abstract_source": ""}
    row.update(extra)
    return row


def chat_response(content, finish="stop"):
    return {"id": "x", "model": "glm-5.3-flash", "choices": [{"message": {"content": content,
            "reasoning_content": "thinking..."}, "finish_reason": finish}], "usage": {"total_tokens": 10}}


class FakeSend:
    """Answers every request from a function of (request body, request number); thread-safe."""

    def __init__(self, answer):
        self.answer, self.bodies, self.lock = answer, [], threading.Lock()

    def __call__(self, request, timeout):
        body = json.loads(request.data)
        with self.lock:
            self.bodies.append(body)
            n = len(self.bodies)
        return 200, {}, json.dumps(self.answer(body, n)).encode()


class Parsing(unittest.TestCase):
    def test_plain_json(self):
        self.assertEqual(parse_answer(GOOD)["decision"], "include")

    def test_fences_think_block_and_trailing_comma(self):
        text = '<think>{"decision": "exclude"}</think>\n```json\n{"decision": "exclude", "fails": "design", ' \
               '"trace": false, "reason": "narrative review",}\n```'
        self.assertEqual(parse_answer(text), {"decision": "exclude", "fails": "design", "trace": False,
                                              "reason": "narrative review"})

    def test_brace_inside_reason(self):
        text = '{"decision": "unsure", "fails": "none", "trace": false, "reason": "setting {unclear} here"}'
        self.assertEqual(parse_answer(text)["reason"], "setting {unclear} here")

    def test_truncated_object_raises(self):
        with self.assertRaises(ParseError):
            parse_answer('{"decision": "include", "fails": "none", "trace": false, "reason": "cut o')

    def test_invalid_enum_and_missing_field_raise(self):
        with self.assertRaises(ParseError):
            parse_answer(GOOD.replace('"include"', '"maybe"'))
        with self.assertRaises(ParseError):
            parse_answer('{"decision": "include", "fails": "none", "reason": "no trace"}')
        with self.assertRaises(ParseError):
            parse_answer(GOOD.replace("false", '"false"'))

    def test_outcomes_is_a_failure_category(self):
        text = '{"decision": "exclude", "fails": "outcomes", "trace": false, "reason": "cohort reporting only mortality"}'
        self.assertEqual(parse_answer(text)["fails"], "outcomes")
        self.assertIn('"outcomes"', json.dumps(load_prompt("ta-v1")["schema"]))

    def test_extra_keys_dropped(self):
        self.assertNotIn("confidence", parse_answer(GOOD[:-1] + ', "confidence": 0.9}'))


class Messages(unittest.TestCase):
    def test_user_message_fields(self):
        text = user_message(record("PM1", other_titles="[Rocuronium in German]", pub_type="Letter"))
        self.assertIn("Title: Rocuronium vs succinylcholine in the ED", text)
        self.assertIn("Other titles: [Rocuronium in German]", text)
        self.assertIn("Publication type: Letter", text)
        self.assertIn("Abstract: An abstract.", text)
        self.assertNotIn("PM1", text)

    def test_missing_and_fetched_abstracts(self):
        self.assertIn("Abstract: (no abstract available)", user_message(record("PM1", abstract="")))
        text = user_message(record("PM1", abstract="Fetched.", abstract_source="pubmed"))
        self.assertIn("Abstract (retrieved from PubMed): Fetched.", text)

    def test_prompt_files_load(self):
        prompt = load_prompt("ta-v1")
        self.assertIn("rocuronium", prompt["reader_system"])
        self.assertTrue(prompt["adjudicator_system"].startswith(prompt["reader_system"]))
        self.assertEqual(prompt["schema"]["required"], ["decision", "fails", "trace", "reason"])
        self.assertEqual(set(prompt["config"]["readers"]), {"glm", "kimi"})
        self.assertIn("answers", prompt["claude_code"])
        self.assertEqual(len(prompt["sha256"]), 64)


class Runs(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.run = Path(self.tmp.name) / "run"
        self.env = mock.patch.dict(os.environ, KEYS)
        self.env.start()
        self.prompt = load_prompt("ta-v1")

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def lines(self, reader="glm"):
        out = []
        for path in sorted((self.run / reader).glob("*.jsonl")):
            out += [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        return out

    def test_one_line_per_record_with_full_response(self):
        send = FakeSend(lambda body, n: chat_response(GOOD))
        run_reader([record("PM1"), record("PM2")], "glm", self.run, self.prompt, workers=2, send=send)
        lines = self.lines()
        self.assertEqual(sorted(line["record_id"] for line in lines), ["PM1", "PM2"])
        line = lines[0]
        self.assertEqual(line["call"]["response"]["choices"][0]["message"]["reasoning_content"], "thinking...")
        self.assertEqual((line["prompt_version"], line["prompt_sha256"]), ("ta-v1", self.prompt["sha256"]))
        self.assertEqual(line["result"]["decision"], "include")
        self.assertEqual(send.bodies[0]["model"], "glm-5.3-flash")
        self.assertEqual(send.bodies[0]["temperature"], 0)
        self.assertEqual(send.bodies[0]["max_tokens"], 4000)
        self.assertEqual(send.bodies[0]["messages"][0], {"role": "system", "content": self.prompt["reader_system"]})

    def test_parse_failure_retried_once_with_larger_budget(self):
        send = FakeSend(lambda body, n: chat_response("not json at all"))
        run_reader([record("PM1")], "glm", self.run, self.prompt, send=send)
        lines = self.lines()
        self.assertEqual([line["attempt"] for line in lines], [1, 2])
        self.assertEqual([b["max_tokens"] for b in send.bodies], [4000, 8000])
        self.assertIsNone(lines[-1]["result"])
        self.assertTrue(lines[-1]["parse_error"])

    def test_token_limit_parameter_name_comes_from_the_reader_config(self):
        prompt = json.loads(json.dumps(self.prompt))
        prompt["config"]["readers"]["glm"]["max_tokens_param"] = "max_completion_tokens"  # OpenAI reasoning models
        send = FakeSend(lambda body, n: chat_response("not json at all"))
        run_reader([record("PM1")], "glm", self.run, prompt, send=send)
        self.assertEqual([b["max_completion_tokens"] for b in send.bodies], [4000, 8000])
        self.assertFalse(any("max_tokens" in b for b in send.bodies))

    def test_truncated_answer_counts_as_parse_failure(self):
        send = FakeSend(lambda body, n: chat_response(GOOD, finish="length") if n == 1 else chat_response(GOOD))
        run_reader([record("PM1")], "glm", self.run, self.prompt, send=send)
        self.assertEqual([line["parse_error"] for line in self.lines()][0], "truncated (finish_reason=length)")
        self.assertEqual(load_results(self.run, "glm")["PM1"]["result"]["decision"], "include")

    def test_rerun_skips_done_and_retries_failures(self):
        send = FakeSend(lambda body, n: chat_response(GOOD if n != 2 and n != 3 else "garbage"))
        run_reader([record("PM1"), record("PM2")], "glm", self.run, self.prompt, workers=1, send=send)
        self.assertIsNone(load_results(self.run, "glm")["PM2"]["result"])
        send2 = FakeSend(lambda body, n: chat_response(GOOD))
        run_reader([record("PM1"), record("PM2")], "glm", self.run, self.prompt, send=send2)
        self.assertEqual(len(send2.bodies), 1)
        self.assertEqual(load_results(self.run, "glm")["PM2"]["result"]["decision"], "include")

    def test_chunks_rotate(self):
        with mock.patch.object(screen_ta, "CHUNK_LINES", 2):
            send = FakeSend(lambda body, n: chat_response(GOOD))
            run_reader([record("PM%d" % i) for i in range(5)], "glm", self.run, self.prompt, workers=3, send=send)
        files = sorted(p.name for p in (self.run / "glm").glob("*.jsonl"))
        self.assertEqual(files, ["0000.jsonl", "0001.jsonl", "0002.jsonl"])
        self.assertEqual(sorted(load_results(self.run, "glm")), ["PM0", "PM1", "PM2", "PM3", "PM4"])

    def test_api_failure_is_recorded_and_retried_later(self):
        def boom(body, n):
            raise screen_ta.llm.LLMError("gave up")
        with mock.patch.object(screen_ta.llm, "chat", side_effect=screen_ta.llm.LLMError("gave up")):
            run_reader([record("PM1")], "glm", self.run, self.prompt, send=FakeSend(boom))
        line = self.lines()[-1]
        self.assertEqual((line["call"], line["result"], line["error"]), (None, None, "gave up"))


def answer(decision, fails="none", trace=False, reason="because"):
    return json.dumps({"decision": decision, "fails": fails, "trace": trace, "reason": reason})


def fake_call(script):
    """Patch for screen_ta.call_model: script(spec, system, user) gives the reader's answer text."""
    def call(spec, system, user, schema, max_tokens, send=None):
        response = {"model": spec["model"],
                    "choices": [{"message": {"content": script(spec, system, user)}, "finish_reason": "stop"}]}
        return {"provider": spec["provider"], "request": {"model": spec["model"]}, "response": response}
    return call


def write_answers(run_dir, stage, answers, name="0000.jsonl"):
    """What a Claude Code session leaves behind: one JSON line per answered queue item."""
    folder = Path(run_dir) / (stage + "-answers")
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / name, "a", encoding="utf-8") as fh:
        for rid, ans in answers.items():
            fh.write(json.dumps({"record_id": rid, "answer": ans}) + "\n")


def queue_ids(run_dir, stage):
    out = []
    for path in sorted((Path(run_dir) / (stage + "-queue")).glob("*.jsonl")):
        out += [json.loads(line)["record_id"] for line in path.read_text(encoding="utf-8").splitlines()]
    return out


class Routing(unittest.TestCase):
    def test_route_table(self):
        inc, exc, uns = ({"decision": d} for d in ("include", "exclude", "unsure"))
        self.assertEqual(route(exc, exc), "both_exclude")
        self.assertEqual(route(inc, inc), "agree_include")
        for a, b in ((inc, exc), (exc, inc), (uns, exc), (uns, uns), (inc, uns), (None, exc), (inc, None), (None, None)):
            self.assertEqual(route(a, b), "adjudicated", (a, b))

    def test_adjudicator_message_shows_both_readers_blind_to_model(self):
        readers = {"glm": {"result": {"decision": "include", "fails": "none", "trace": False, "reason": "RCT in ED"}},
                   "kimi": {"result": None}}
        text = adjudicator_message(record("PM1"), readers, ("glm", "kimi"))
        self.assertIn("Title: Rocuronium vs succinylcholine in the ED", text)
        self.assertIn("Reader A: include (fails: none). Reason: RCT in ED", text)
        self.assertIn("Reader B: no valid answer", text)
        self.assertNotIn("glm", text.lower())
        self.assertNotIn("kimi", text.lower())


class ClaudeStages(unittest.TestCase):
    """Claude works in the Claude Code session: export a queue, answer it there, import the answers."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.run = Path(self.tmp.name) / "run"
        self.prompt = load_prompt("ta-v1")
        self.records = [record("PM1", title="A agree-include"), record("PM2", title="B both-exclude"),
                        record("PM3", title="C split"), record("PM4", title="D split-unsure", pmid="999")]

    def tearDown(self):
        self.tmp.cleanup()

    def screen(self):
        def script(spec, system, user):
            title = user.split("\n")[0]
            reader_a = spec["model"] == "glm-5.3-flash"
            if "agree-include" in title:
                return answer("include")
            if "both-exclude" in title:
                return answer("exclude", "setting")
            if "split-unsure" in title:
                return answer("unsure") if reader_a else answer("exclude", "design")
            return answer("include") if reader_a else answer("exclude", "comparison", trace=True)
        with mock.patch.object(screen_ta, "call_model", side_effect=fake_call(script)):
            for reader in ("glm", "kimi"):
                run_reader(self.records, reader, self.run, self.prompt)

    def adjudicate(self, decision):
        self.screen()
        export_queue(self.records, self.run, self.prompt, "adjudicator")
        write_answers(self.run, "adjudicator", {rid: json.loads(answer(decision))
                                                for rid in queue_ids(self.run, "adjudicator")})
        return import_answers(self.run, self.prompt, "adjudicator", model="claude-opus-5-5", session="s1")

    def test_only_disagreements_and_unsure_are_queued(self):
        self.screen()
        self.assertEqual(export_queue(self.records, self.run, self.prompt, "adjudicator"), 2)
        line = json.loads((self.run / "adjudicator-queue" / "0000.jsonl").read_text(encoding="utf-8").splitlines()[0])
        self.assertEqual(line["record_id"], "PM3")
        self.assertEqual((line["stage"], line["prompt_sha256"]), ("adjudicator", self.prompt["sha256"]))
        self.assertIn("Reader A: include", line["user"])
        self.assertIn("Reader B: exclude", line["user"])

    def test_queue_batches(self):
        self.screen()
        export_queue(self.records, self.run, self.prompt, "claude-reader", batch=3)
        self.assertEqual(sorted(p.name for p in (self.run / "claude-reader-queue").glob("*.jsonl")),
                         ["0000.jsonl", "0001.jsonl"])
        self.assertEqual(queue_ids(self.run, "claude-reader"), ["PM1", "PM2", "PM3", "PM4"])

    def test_import_archives_with_model_and_session(self):
        summary = self.adjudicate("include")
        self.assertEqual((summary["imported"], summary["invalid"], summary["still_missing"]), (2, 0, 0))
        line = load_results(self.run, "adjudicator")["PM3"]
        self.assertEqual(line["result"]["decision"], "include")
        self.assertEqual((line["call"]["provider"], line["call"]["model"], line["call"]["session"]),
                         ("claude-code", "claude-opus-5-5", "s1"))
        self.assertEqual(line["prompt_sha256"], self.prompt["sha256"])

    def test_reimport_is_idempotent(self):
        self.adjudicate("include")
        again = import_answers(self.run, self.prompt, "adjudicator", model="claude-opus-5-5", session="s1")
        self.assertEqual((again["imported"], again["skipped_done"]), (0, 2))
        self.assertEqual(len(screen_ta.read_lines(self.run, "adjudicator")), 2)

    def test_invalid_answer_is_recorded_and_requeued(self):
        self.screen()
        export_queue(self.records, self.run, self.prompt, "adjudicator")
        write_answers(self.run, "adjudicator", {"PM3": {"decision": "maybe"}, "PM4": json.loads(answer("exclude"))})
        summary = import_answers(self.run, self.prompt, "adjudicator", model="claude-opus-5-5", session="s1")
        self.assertEqual((summary["imported"], summary["invalid"], summary["still_missing"]), (1, 1, 1))
        self.assertIn("decision", load_results(self.run, "adjudicator")["PM3"]["parse_error"])
        self.assertEqual(export_queue(self.records, self.run, self.prompt, "adjudicator"), 1)
        self.assertEqual(queue_ids(self.run, "adjudicator"), ["PM3"])

    def test_answer_for_a_record_not_in_the_queue_is_refused(self):
        self.screen()
        export_queue(self.records, self.run, self.prompt, "adjudicator")
        write_answers(self.run, "adjudicator", {"PM1": json.loads(answer("include"))})
        with self.assertRaises(screen_ta.ScreeningError):
            import_answers(self.run, self.prompt, "adjudicator", model="claude-opus-5-5", session="s1")

    def test_claude_reader_queue_uses_the_reader_message(self):
        self.screen()
        export_queue(self.records, self.run, self.prompt, "claude-reader")
        line = json.loads((self.run / "claude-reader-queue" / "0000.jsonl").read_text(encoding="utf-8").splitlines()[0])
        self.assertEqual(line["user"], user_message(self.records[0]))
        write_answers(self.run, "claude-reader", {r["record_id"]: json.loads(answer("exclude", "design"))
                                                  for r in self.records})
        import_answers(self.run, self.prompt, "claude-reader", model="claude-opus-5-5", session="s1")
        self.assertEqual(len(load_results(self.run, "claude-reader")), 4)

    def test_decision_table(self):
        self.adjudicate("unsure")
        rows = write_decisions(self.run, self.records, reference_pmids=set())
        self.assertEqual([r["record_id"] for r in rows], ["PM1", "PM2", "PM3", "PM4"])
        self.assertEqual([r["route"] for r in rows], ["agree_include", "both_exclude", "adjudicated", "adjudicated"])
        self.assertEqual([r["final"] for r in rows], ["include", "exclude", "PI", "PI"])
        self.assertEqual(rows[2]["trace"], 1)
        with open(self.run / "decisions.csv", newline="", encoding="utf-8") as fh:
            self.assertEqual(len(list(csv.DictReader(fh))), 4)

    def test_pending_adjudication_is_reported(self):
        self.screen()
        rows = write_decisions(self.run, self.records, reference_pmids=set())
        self.assertEqual([r["final"] for r in rows], ["include", "exclude", "pending", "pending"])

    def test_missing_reader_answers_fail_loudly(self):
        self.screen()
        with self.assertRaises(screen_ta.ScreeningError):
            write_decisions(self.run, self.records + [record("PM5")], reference_pmids=set())

    def test_excluded_reference_record_is_flagged(self):
        self.adjudicate("exclude")
        rows = write_decisions(self.run, self.records, reference_pmids={"999"})
        self.assertEqual([r["is_reference"] for r in rows], [0, 0, 0, 1])
        self.assertEqual(screen_ta.excluded_references(rows), ["PM4"])

    def test_reference_record_the_calibration_consensus_excluded_is_not_flagged(self):
        self.adjudicate("exclude")
        rows = write_decisions(self.run, self.records, reference_pmids={"999"})
        self.assertEqual(screen_ta.excluded_references(rows, exempt={"PM4"}), [])



class ThirdReader(unittest.TestCase):
    """A third reader re-screens dual exclusions (trigger, changes log 2026-10-04): a record is dropped only if it
    also excludes it; records it keeps go to adjudication, with its answer shown as Reader C."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.run = Path(self.tmp.name) / "run"
        self.third = Path(self.tmp.name) / "third"
        self.prompt = load_prompt("ta-v1")
        self.records = [record("PM1", title="A agree-include"), record("PM2", title="B both-exclude"),
                        record("PM3", title="C split"), record("PM4", title="D split-unsure", pmid="999"),
                        record("PM5", title="E both-exclude")]

    def tearDown(self):
        self.tmp.cleanup()

    def screen(self, third_ids=("PM2", "PM5")):
        ClaudeStages.screen(self)
        third = [r for r in self.records if r["record_id"] in third_ids]
        script = lambda spec, system, user: answer("include") if user.startswith("Title: B") else answer("exclude", "design")
        with mock.patch.object(screen_ta, "call_model", side_effect=fake_call(script)):
            run_reader(third, "kimi", self.third, self.prompt)

    def test_route_with_third(self):
        inc, exc, uns = ({"decision": d} for d in ("include", "exclude", "unsure"))
        self.assertEqual(screen_ta.route_with_third(exc, exc, exc), "all_exclude")
        for c in (inc, uns, None):
            self.assertEqual(screen_ta.route_with_third(exc, exc, c), "third_kept", c)
        self.assertEqual(screen_ta.route_with_third(inc, exc, exc), "adjudicated")
        self.assertEqual(screen_ta.route_with_third(inc, inc, None), "agree_include")

    def test_export_queues_third_kept_records_with_reader_c(self):
        self.screen()
        n = export_queue(self.records, self.run, self.prompt, "adjudicator", readers=("glm", "kimi"),
                         third=(self.third, "kimi"))
        self.assertEqual(n, 3)
        self.assertEqual(queue_ids(self.run, "adjudicator"), ["PM2", "PM3", "PM4"])
        item = json.loads((self.run / "adjudicator-queue" / "0000.jsonl").read_text(encoding="utf-8").splitlines()[0])
        self.assertIn("Reader A: exclude", item["user"])
        self.assertIn("Reader B: exclude", item["user"])
        self.assertIn("Reader C: include (fails: none). Reason: because", item["user"])

    def test_decisions_with_third(self):
        self.screen()
        export_queue(self.records, self.run, self.prompt, "adjudicator", readers=("glm", "kimi"),
                     third=(self.third, "kimi"))
        write_answers(self.run, "adjudicator", {rid: json.loads(answer("exclude", "design"))
                                                for rid in queue_ids(self.run, "adjudicator")})
        import_answers(self.run, self.prompt, "adjudicator", model="claude-opus-5-5", session="s1")
        rows = write_decisions(self.run, self.records, reference_pmids=set(), third=(self.third, "kimi"))
        self.assertEqual([r["route"] for r in rows],
                         ["agree_include", "third_kept", "adjudicated", "adjudicated", "all_exclude"])
        self.assertEqual([r["final"] for r in rows], ["include", "exclude", "exclude", "exclude", "exclude"])
        self.assertEqual([r["third"] for r in rows], ["", "include", "", "", "exclude"])
        with open(self.run / "decisions.csv", newline="", encoding="utf-8") as fh:
            self.assertIn("third", next(csv.reader(fh)))

    def test_missing_third_answer_for_a_dual_exclusion_fails_loudly(self):
        self.screen(third_ids=("PM2",))
        with self.assertRaises(screen_ta.ScreeningError):
            write_decisions(self.run, self.records, reference_pmids=set(), third=(self.third, "kimi"))

class ConsensusExcludedReferences(unittest.TestCase):
    def test_reference_records_the_consensus_excluded(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "set.csv").write_text("order,record_id,is_reference,ref_id,stratum\n1,PM1,1,kept,RCT\n"
                                            "2,PM2,1,dropped,ineligible\n3,EM3,0,,\n", encoding="utf-8")
            (folder / "consensus.csv").write_text("order,record_id,decision,basis,note\n1,PM1,unsure,agreed,\n"
                                                  "2,PM2,exclude,resolved,\n3,EM3,exclude,agreed,\n",
                                                  encoding="utf-8")
            self.assertEqual(screen_ta.consensus_excluded_references(folder), {"PM2": "dropped"})


class Cli(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = Path(self.tmp.name)
        self.records_csv = d / "records.csv"
        with open(self.records_csv, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=["record_id", "pmid", "title", "other_titles", "year", "journal",
                                                    "pub_type", "abstract"])
            writer.writeheader()
            writer.writerow({"record_id": "PM1", "pmid": "1", "title": "Ref trial", "abstract": "x"})
            writer.writerow({"record_id": "EM2", "pmid": "", "title": "Other study", "abstract": ""})
        (d / "abstracts.csv").write_text("record_id,pmid,how,abstract\nEM2,,doi,Fetched abstract.\n", encoding="utf-8")
        (d / "refs.csv").write_text("ref_id,pmid\nref,1\n", encoding="utf-8")
        self.run = d / "run"
        self.common = ["--run", str(self.run), "--records", str(self.records_csv), "--abstracts",
                       str(d / "abstracts.csv"), "--refs", str(d / "refs.csv")]

    def tearDown(self):
        self.tmp.cleanup()

    def cli(self, *args):
        with contextlib.redirect_stdout(io.StringIO()):
            return main(list(args) + self.common)

    def test_full_cycle_and_reference_check(self):
        users = []

        def script(spec, system, user):
            users.append(user)
            return answer("exclude", "design")
        with mock.patch.object(screen_ta, "call_model", side_effect=fake_call(script)):
            self.assertEqual(self.cli("readers"), 0)
        self.assertEqual(self.cli("export", "--stage", "adjudicator"), 0)
        self.assertEqual(self.cli("import", "--stage", "adjudicator", "--model", "claude-opus-5-5", "--session", "s"), 0)
        self.assertTrue(any("Abstract (retrieved from PubMed): Fetched abstract." in u for u in users))
        self.assertEqual(self.cli("decisions"), 4)  # the reference trial was excluded by both readers
        meta = json.loads((self.run / "run.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["prompt_version"], "ta-v1")
        self.assertEqual(len(meta["records_sha256"]), 64)

    def test_check_a_skips_references_the_calibration_consensus_excluded(self):
        calibration = Path(self.tmp.name) / "calibration"
        calibration.mkdir()
        (calibration / "set.csv").write_text("order,record_id,is_reference,ref_id\n1,PM1,1,ref\n", encoding="utf-8")
        (calibration / "consensus.csv").write_text("order,record_id,decision\n1,PM1,exclude\n", encoding="utf-8")
        with mock.patch.object(screen_ta, "call_model",
                               side_effect=fake_call(lambda *a: answer("exclude", "design"))):
            self.cli("readers")
        self.assertEqual(self.cli("decisions", "--calibration", str(calibration)), 0)

    def test_third_reader_from_the_command_line(self):
        third = Path(self.tmp.name) / "third"
        script = lambda spec, system, user: answer("exclude", "design")
        with mock.patch.object(screen_ta, "call_model", side_effect=fake_call(script)):
            self.cli("readers")
        keep_ref = lambda spec, system, user: answer("include") if "Ref trial" in user else answer("exclude", "design")
        with mock.patch.object(screen_ta, "call_model", side_effect=fake_call(keep_ref)), \
                contextlib.redirect_stdout(io.StringIO()):
            main(["readers", "--run", str(third), "--reader", "kimi", "--records", str(self.records_csv)])
        self.assertEqual(self.cli("export", "--stage", "adjudicator", "--third", "%s:kimi" % third), 0)
        self.assertEqual(queue_ids(self.run, "adjudicator"), ["PM1"])
        write_answers(self.run, "adjudicator", {"PM1": json.loads(answer("include"))})
        self.assertEqual(self.cli("import", "--stage", "adjudicator", "--model", "claude-opus-5-5", "--session", "s"), 0)
        self.assertEqual(self.cli("decisions", "--third", "%s:kimi" % third), 0)  # the reference record survives

    def test_ids_and_limit(self):
        ids = Path(self.tmp.name) / "ids.txt"
        ids.write_text("EM2\n", encoding="utf-8")
        with mock.patch.object(screen_ta, "call_model", side_effect=fake_call(lambda *a: answer("include"))) as p:
            self.cli("readers", "--reader", "glm", "--ids", str(ids))
        self.assertEqual(p.call_count, 1)
        self.assertEqual(sorted(load_results(self.run, "glm")), ["EM2"])

    def test_prompt_change_within_a_run_is_refused(self):
        with mock.patch.object(screen_ta, "call_model", side_effect=fake_call(lambda *a: answer("include"))):
            self.cli("readers", "--reader", "glm")
        meta = json.loads((self.run / "run.json").read_text(encoding="utf-8"))
        meta["prompt_sha256"] = "0" * 64
        (self.run / "run.json").write_text(json.dumps(meta), encoding="utf-8")
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(self.cli("readers", "--reader", "glm"), 2)

    def test_parallel_reader_processes_both_log_their_invocation(self):
        # `readers --reader glm` and `--reader kimi` in two processes on one run: each loaded run.json at start
        prompt = load_prompt("ta-v1")
        meta_glm = screen_ta.run_meta(self.run, prompt, self.records_csv)
        meta_kimi = screen_ta.run_meta(self.run, prompt, self.records_csv)
        screen_ta._log(self.run, meta_kimi, {"command": "readers", "reader": "kimi"})
        screen_ta._log(self.run, meta_glm, {"command": "readers", "reader": "glm"})
        meta = json.loads((self.run / "run.json").read_text(encoding="utf-8"))
        self.assertEqual([entry["reader"] for entry in meta["invocations"]], ["kimi", "glm"])

    def test_reader_names_come_from_the_prompt_config(self):
        prompts = Path(self.tmp.name) / "prompts"
        shutil.copytree(screen_ta.PROMPTS / "ta-v1", prompts / "tx")
        config = json.loads((prompts / "tx" / "config.json").read_text(encoding="utf-8"))
        config["readers"] = {"deepseek": dict(config["readers"]["glm"], provider="deepseek", model="deepseek-flash"),
                             "kimi": config["readers"]["kimi"]}
        (prompts / "tx" / "config.json").write_text(json.dumps(config), encoding="utf-8")
        seen = []

        def script(spec, system, user):
            seen.append(spec["model"])
            return answer("include") if spec["model"] == "deepseek-flash" else answer("exclude", "design")
        with mock.patch.object(screen_ta, "PROMPTS", prompts), \
                mock.patch.object(screen_ta, "call_model", side_effect=fake_call(script)):
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(self.cli("readers", "--prompt", "tx", "--reader", "glm"), 2)
            self.assertEqual(self.cli("readers", "--prompt", "tx"), 0)
            self.assertEqual(self.cli("export", "--prompt", "tx", "--stage", "adjudicator"), 0)
            self.assertEqual(self.cli("decisions", "--prompt", "tx"), 3)  # disagreements await adjudication
        self.assertEqual(sorted(seen), ["deepseek-flash"] * 2 + ["kimi-k3"] * 2)
        self.assertEqual(sorted(load_results(self.run, "deepseek")), ["EM2", "PM1"])
        queue = (self.run / "adjudicator-queue" / "0000.jsonl").read_text(encoding="utf-8")
        self.assertIn("Reader A: include", queue)
        self.assertIn("Reader B: exclude", queue)
        with open(self.run / "decisions.csv", newline="", encoding="utf-8") as fh:
            self.assertEqual(next(csv.reader(fh))[:4], ["record_id", "is_reference", "deepseek", "kimi"])


class FullRunPrompt(unittest.TestCase):
    def test_ta_v5_runs_the_calibrated_readers_on_the_ta_v1_criteria(self):
        v5 = load_prompt("ta-v5")
        readers = v5["config"]["readers"]
        self.assertEqual(list(readers), ["glm", "deepseek"])
        self.assertEqual(readers["glm"], load_prompt("ta-v2")["config"]["readers"]["glm"])
        self.assertEqual(readers["deepseek"], load_prompt("ta-v4")["config"]["readers"]["deepseek"])
        v1 = load_prompt("ta-v1")
        self.assertEqual((v5["reader_system"], v5["adjudicator_system"], v5["schema"]),
                         (v1["reader_system"], v1["adjudicator_system"], v1["schema"]))


    def test_ta_v6_calibrates_gpt_6_luna_on_the_ta_v1_criteria(self):
        v6 = load_prompt("ta-v6")
        readers = v6["config"]["readers"]
        self.assertEqual(list(readers), ["glm", "luna"])
        self.assertEqual(readers["glm"], load_prompt("ta-v5")["config"]["readers"]["glm"])
        self.assertEqual(readers["luna"], {"provider": "openai", "model": "gpt-6-luna",
                                           "params": {"response_format": {"type": "json_object"}},
                                           "max_tokens_param": "max_completion_tokens",
                                           "max_tokens": 4000, "retry_max_tokens": 8000})
        v1 = load_prompt("ta-v1")
        self.assertEqual((v6["reader_system"], v6["adjudicator_system"], v6["schema"]),
                         (v1["reader_system"], v1["adjudicator_system"], v1["schema"]))


    def test_ta_v7_calibrates_gpt_6_1_sol_on_the_ta_v1_criteria(self):
        v7 = load_prompt("ta-v7")
        readers = v7["config"]["readers"]
        self.assertEqual(list(readers), ["glm", "sol"])
        self.assertEqual(readers["glm"], load_prompt("ta-v5")["config"]["readers"]["glm"])
        self.assertEqual(readers["sol"], {"provider": "openai", "model": "gpt-6.1-sol",
                                          "params": {"response_format": {"type": "json_object"},
                                                     "service_tier": "flex"},
                                          "max_tokens_param": "max_completion_tokens",
                                          "max_tokens": 4000, "retry_max_tokens": 8000})
        v1 = load_prompt("ta-v1")
        self.assertEqual((v7["reader_system"], v7["adjudicator_system"], v7["schema"]),
                         (v1["reader_system"], v1["adjudicator_system"], v1["schema"]))

    def test_ta_v8_is_ta_v7_sol_on_the_standard_tier(self):
        v7, v8 = load_prompt("ta-v7"), load_prompt("ta-v8")
        sol7, sol8 = v7["config"]["readers"]["sol"], v8["config"]["readers"]["sol"]
        self.assertEqual(sol8["params"], {"response_format": {"type": "json_object"}})  # no service_tier: default
        self.assertEqual(dict(sol8, params=None), dict(sol7, params=None))
        self.assertEqual(v8["config"]["readers"]["glm"], v7["config"]["readers"]["glm"])
        self.assertEqual((v8["reader_system"], v8["adjudicator_system"], v8["schema"]),
                         (v7["reader_system"], v7["adjudicator_system"], v7["schema"]))

if __name__ == "__main__":
    unittest.main()
