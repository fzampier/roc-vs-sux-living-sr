"""Title/abstract screening: two API readers (GLM, Kimi), Claude adjudication in Claude Code, raw-answer archives.

Spec §7; plan docs/superpowers/plans/2026-10-01-screening-harness.md. Prompts, schema and model settings are
versioned in screening/prompts/<version>/. Run archives: screening/runs/<run>/<reader>/NNNN.jsonl.
Claude's stages (adjudicator; claude-reader on the calibration set) do not use an API: `export` writes a queue,
Claude answers it in a Claude Code session (claude_code.md), and `import` validates and archives the answers.
"""
import argparse
import concurrent.futures
import csv
import datetime
import fcntl
import hashlib
import json
import re
import subprocess
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import llm  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PROMPTS = ROOT / "screening" / "prompts"
RECORDS = ROOT / "screening" / "records.csv"
ABSTRACTS = ROOT / "screening" / "abstracts_fetched.csv"
REFS = ROOT / "search" / "reference_set.csv"
CALIBRATION = ROOT / "screening" / "calibration"
READERS = ("glm", "kimi")  # the ta-v1 pair; a run takes its reader names, in order, from the prompt's config.json
CLAUDE_STAGES = ("claude-reader", "adjudicator")
FINAL = {"include": "include", "exclude": "exclude", "unsure": "PI"}
PROMPT_FILES = ("reader_system.md", "adjudicator_addendum.md", "schema.json", "config.json", "claude_code.md")
CHUNK_LINES = 2000
ENUMS = {"decision": ("include", "exclude", "unsure"),
         "fails": ("population", "setting", "comparison", "design", "outcomes", "report_type", "none")}
THINK = re.compile(r"<think>.*?</think>", re.S)
TRAILING_COMMA = re.compile(r",(\s*[}\]])")


class ParseError(Exception):
    pass


class ScreeningError(Exception):
    pass


def load_prompt(version):
    folder = PROMPTS / version
    raw = {name: (folder / name).read_text(encoding="utf-8") for name in PROMPT_FILES}
    digest = hashlib.sha256()
    for name in PROMPT_FILES:
        digest.update(name.encode() + b"\0" + raw[name].encode("utf-8") + b"\0")
    reader = raw["reader_system.md"]
    return {"version": version, "sha256": digest.hexdigest(), "reader_system": reader,
            "adjudicator_system": reader + "\n" + raw["adjudicator_addendum.md"],
            "schema": json.loads(raw["schema.json"]), "config": json.loads(raw["config.json"]),
            "claude_code": raw["claude_code.md"]}


# ---- prompts and answers ----

def user_message(record):
    lines = ["Title: " + record["title"]]
    if record.get("other_titles"):
        lines.append("Other titles: " + record["other_titles"])
    lines += ["Year: " + record.get("year", ""), "Journal: " + record.get("journal", ""),
              "Publication type: " + record.get("pub_type", "")]
    if not record.get("abstract"):
        lines.append("Abstract: (no abstract available)")
    elif record.get("abstract_source") == "pubmed":
        lines.append("Abstract (retrieved from PubMed): " + record["abstract"])
    else:
        lines.append("Abstract: " + record["abstract"])
    return "\n".join(lines)


def _objects(text):
    """Balanced {...} blocks, scanning brace depth outside JSON strings."""
    depth, start, in_string, escaped = 0, None, False, False
    for i, ch in enumerate(text):
        if in_string:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
        elif ch == '"':
            in_string = True
        elif ch == "{":
            if depth == 0:
                start = i
            depth += 1
        elif ch == "}" and depth:
            depth -= 1
            if depth == 0:
                yield text[start:i + 1]


def _validate(obj):
    out = {}
    for key, allowed in ENUMS.items():
        if obj.get(key) not in allowed:
            raise ParseError("%s must be one of %s, got %r" % (key, "/".join(allowed), obj.get(key)))
        out[key] = obj[key]
    if not isinstance(obj.get("trace"), bool):
        raise ParseError("trace must be true or false, got %r" % (obj.get("trace"),))
    if not isinstance(obj.get("reason"), str) or not obj["reason"].strip():
        raise ParseError("reason missing")
    out["trace"], out["reason"] = obj["trace"], obj["reason"].strip()
    return out


def parse_answer(text):
    text = re.sub(r"```(?:json)?", "", THINK.sub("", text or ""))
    problem = "no JSON object"
    for block in _objects(text):
        for candidate in (block, TRAILING_COMMA.sub(r"\1", block)):
            try:
                obj = json.loads(candidate)
            except ValueError:
                continue
            if isinstance(obj, dict):
                try:
                    return _validate(obj)
                except ParseError as exc:
                    problem = str(exc)
                break
    raise ParseError(problem)


def answer_text(response):
    """The answer text of a chat completion; raises ParseError for truncation and unexpected shapes."""
    try:
        choice = response["choices"][0]
        if choice.get("finish_reason") == "length":
            raise ParseError("truncated (finish_reason=length)")
        return choice["message"].get("content") or ""
    except (KeyError, IndexError, TypeError, AttributeError):
        raise ParseError("unexpected response shape")


# ---- runs ----

class ChunkWriter:
    """Thread-safe append-only JSONL, split into CHUNK_LINES-line files (GitHub refuses files over 100 MB)."""

    def __init__(self, folder):
        self.folder, self.lock = Path(folder), threading.Lock()
        self.folder.mkdir(parents=True, exist_ok=True)
        files = sorted(self.folder.glob("*.jsonl"))
        self.index = len(files) - 1 if files else 0
        self.count = len(files[-1].read_text(encoding="utf-8").splitlines()) if files else 0

    def write(self, obj):
        line = json.dumps(obj, ensure_ascii=False) + "\n"
        with self.lock:
            if self.count >= CHUNK_LINES:
                self.index, self.count = self.index + 1, 0
            with open(self.folder / ("%04d.jsonl" % self.index), "a", encoding="utf-8") as fh:
                fh.write(line)
            self.count += 1


def read_lines(run_dir, name):
    lines = []
    for path in sorted((Path(run_dir) / name).glob("*.jsonl")):
        for raw in path.read_text(encoding="utf-8").splitlines():
            try:
                lines.append(json.loads(raw))
            except ValueError:
                continue  # a line cut off by an interrupted run; the record is simply redone
    return lines


def load_results(run_dir, name):
    """Last archived line per record id."""
    return {line["record_id"]: line for line in read_lines(run_dir, name)}


def call_model(spec, system, user, schema, max_tokens, send=None):
    messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    params = dict(spec.get("params", {}), **{spec.get("max_tokens_param", "max_tokens"): max_tokens})
    return llm.chat(spec["provider"], spec["model"], messages, params, send=send, timeout=spec.get("timeout", 300))


def screen_one(record, name, spec, system, user, prompt, writer, send=None, parse=None):
    """Up to two attempts (the second with a larger budget) when the answer does not parse; one line each."""
    line = {}
    for attempt, max_tokens in ((1, spec["max_tokens"]), (2, spec["retry_max_tokens"])):
        line = {"record_id": record["record_id"], "reader": name, "attempt": attempt,
                "prompt_version": prompt["version"], "prompt_sha256": prompt["sha256"],
                "call": None, "result": None, "parse_error": None, "error": None}
        try:
            line["call"] = call_model(spec, system, user, prompt["schema"], max_tokens, send=send)
        except llm.LLMError as exc:
            line["error"] = str(exc)
            writer.write(line)
            return line
        try:
            line["result"] = (parse or parse_answer)(answer_text(line["call"]["response"]))
        except ParseError as exc:
            line["parse_error"] = str(exc)
        writer.write(line)
        if line["result"]:
            return line
    return line


def run_calls(records, name, spec, system, user_fn, run_dir, prompt, workers=4, send=None, parse=None, parse_for=None):
    """parse_for(record), when given, returns that record's parser (risk of bias: each study has its own results)."""
    done = {rid for rid, line in load_results(run_dir, name).items() if line["result"]}
    todo = [r for r in records if r["record_id"] not in done]
    writer = ChunkWriter(Path(run_dir) / name)
    progress = {"n": 0}
    lock = threading.Lock()

    def work(record):
        line = screen_one(record, name, spec, system, user_fn(record), prompt, writer, send=send,
                          parse=parse_for(record) if parse_for else parse)
        with lock:
            progress["n"] += 1
            if progress["n"] % 100 == 0:
                print("%s: %d/%d" % (name, progress["n"], len(todo)), flush=True)
        return line

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(work, todo))
    ok = sum(1 for line in results if line["result"])
    return {"skipped_done": len(records) - len(todo), "attempted": len(todo), "ok": ok, "failed": len(todo) - ok}


def run_reader(records, reader, run_dir, prompt, workers=4, send=None):
    spec = prompt["config"]["readers"][reader]
    return run_calls(records, reader, spec, prompt["reader_system"], user_message, run_dir, prompt, workers, send)


# ---- adjudication and decisions ----

def route(a, b):
    """Spec §7.2: both exclude -> excluded; both include -> full text; anything else -> adjudicator."""
    decisions = (a or {}).get("decision"), (b or {}).get("decision")
    if decisions == ("exclude", "exclude"):
        return "both_exclude"
    if decisions == ("include", "include"):
        return "agree_include"
    return "adjudicated"


def route_with_third(a, b, c):
    """Third-reader rule (changes log 2026-10-04): a dual exclusion is dropped only if the third reader also
    excludes it; otherwise (kept, unsure or no valid answer) it goes to the adjudicator."""
    way = route(a, b)
    if way != "both_exclude":
        return way
    return "all_exclude" if (c or {}).get("decision") == "exclude" else "third_kept"


def _reader_line(label, line):
    result = (line or {}).get("result")
    if result:
        return "Reader %s: %s (fails: %s). Reason: %s" % (label, result["decision"], result["fails"], result["reason"])
    return "Reader %s: no valid answer" % label


def adjudicator_message(record, lines, readers=READERS, third_line=None):
    """The record plus each reader's answer, labelled A/B (and C for a third reader) so the adjudicator does not
    see model names."""
    out = [user_message(record), "", "Reader decisions:"]
    out += [_reader_line(label, lines[name]) for label, name in zip("AB", readers)]
    if third_line is not None:
        out.append(_reader_line("C", third_line))
    return "\n".join(out)


def _reader_results(run_dir, records, readers):
    results = {name: load_results(run_dir, name) for name in readers}
    for name in readers:
        missing = [r["record_id"] for r in records if r["record_id"] not in results[name]]
        if missing:
            raise ScreeningError("%s has no answer for %d records (e.g. %s): run the readers first"
                                 % (name, len(missing), missing[0]))
    return results


def _third_results(third, records, results, readers):
    """The third reader's archived answers; every dual exclusion must have one."""
    run_dir, name = third
    answers = load_results(run_dir, name)
    missing = [r["record_id"] for r in records if r["record_id"] not in answers
               and route(*(results[n][r["record_id"]]["result"] for n in readers)) == "both_exclude"]
    if missing:
        raise ScreeningError("third reader %s in %s has no answer for %d dual exclusions (e.g. %s): run it first"
                             % (name, run_dir, len(missing), missing[0]))
    return answers


def _way(rid, results, readers, third_answers):
    a, b = (results[n][rid]["result"] for n in readers)
    if third_answers is None:
        return route(a, b)
    return route_with_third(a, b, (third_answers.get(rid) or {}).get("result"))


def export_queue(records, run_dir, prompt, stage, readers=READERS, batch=50, third=None):
    """Queue the items Claude answers in Claude Code: <run>/<stage>-queue/NNNN.jsonl (replaces the old queue)."""
    done = {rid for rid, line in load_results(run_dir, stage).items() if line["result"]}
    if stage == "claude-reader":
        items = [(r, user_message(r)) for r in records if r["record_id"] not in done]
    elif stage == "adjudicator":
        results = _reader_results(run_dir, records, readers)
        third_answers = _third_results(third, records, results, readers) if third else None
        items = []
        for r in records:
            rid = r["record_id"]
            way = _way(rid, results, readers, third_answers)
            if rid not in done and way in ("adjudicated", "third_kept"):
                lines = {n: results[n][rid] for n in readers}
                third_line = third_answers.get(rid, {}) if way == "third_kept" else None
                items.append((r, adjudicator_message(r, lines, readers, third_line)))
    else:
        raise ScreeningError("unknown stage %r (expected one of %s)" % (stage, ", ".join(CLAUDE_STAGES)))
    folder = Path(run_dir) / (stage + "-queue")
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.jsonl"):
        old.unlink()
    for start in range(0, len(items), batch):
        with open(folder / ("%04d.jsonl" % (start // batch)), "w", encoding="utf-8") as fh:
            for r, text in items[start:start + batch]:
                fh.write(json.dumps({"record_id": r["record_id"], "stage": stage, "prompt_version": prompt["version"],
                                     "prompt_sha256": prompt["sha256"], "user": text}, ensure_ascii=False) + "\n")
    return len(items)


def _jsonl(folder):
    out = []
    for path in sorted(Path(folder).glob("*.jsonl")):
        for n, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if raw.strip():
                try:
                    out.append(json.loads(raw))
                except ValueError:
                    raise ScreeningError("%s line %d is not valid JSON" % (path, n))
    return out


def import_answers(run_dir, prompt, stage, model, session):
    """Validate Claude Code answers (<run>/<stage>-answers/*.jsonl) and archive them like API answers."""
    queue = {item["record_id"]: item for item in _jsonl(Path(run_dir) / (stage + "-queue"))}
    stale = [rid for rid, item in queue.items() if item["prompt_sha256"] != prompt["sha256"]]
    if stale:
        raise ScreeningError("%s queue was exported under a different prompt (e.g. %s): export again" % (stage, stale[0]))
    done = {rid for rid, line in load_results(run_dir, stage).items() if line["result"]}
    attempts = {}
    for line in read_lines(run_dir, stage):
        attempts[line["record_id"]] = attempts.get(line["record_id"], 0) + 1
    writer = ChunkWriter(Path(run_dir) / stage)
    counts = {"imported": 0, "invalid": 0, "skipped_done": 0}
    for answer in _jsonl(Path(run_dir) / (stage + "-answers")):
        rid = answer.get("record_id")
        if rid in done:
            counts["skipped_done"] += 1
            continue
        if rid not in queue:
            raise ScreeningError("answer for %s, which is not in the %s queue" % (rid, stage))
        raw = answer.get("answer")
        text = raw if isinstance(raw, str) else json.dumps(raw, ensure_ascii=False)
        attempts[rid] = attempts.get(rid, 0) + 1
        line = {"record_id": rid, "reader": stage, "attempt": attempts[rid], "prompt_version": prompt["version"],
                "prompt_sha256": prompt["sha256"],
                "call": {"provider": "claude-code", "model": model, "session": session, "timestamp": _now(),
                         "response": {"text": text}},
                "result": None, "parse_error": None, "error": None}
        try:
            line["result"] = parse_answer(text)
            counts["imported"] += 1
            done.add(rid)
        except ParseError as exc:
            line["parse_error"] = str(exc)
            counts["invalid"] += 1
        writer.write(line)
    counts["still_missing"] = sum(1 for rid in queue if rid not in done)
    return counts


def write_decisions(run_dir, records, reference_pmids, readers=READERS, third=None):
    results = _reader_results(run_dir, records, readers)
    third_answers = _third_results(third, records, results, readers) if third else None
    adjudicated = load_results(run_dir, "adjudicator")
    rows = []
    for record in sorted(records, key=lambda r: r["record_id"]):
        rid = record["record_id"]
        answers = [results[n][rid]["result"] for n in readers]
        way = _way(rid, results, readers, third_answers)
        third_result = (third_answers.get(rid) or {}).get("result") if third_answers is not None else None
        adjudication = (adjudicated.get(rid) or {}).get("result") if way in ("adjudicated", "third_kept") else None
        if way in ("both_exclude", "all_exclude"):
            final = "exclude"
        elif way == "agree_include":
            final = "include"
        else:
            final = FINAL[adjudication["decision"]] if adjudication else "pending"
        row = {"record_id": rid, "is_reference": int(bool(record.get("pmid")) and record.get("pmid") in reference_pmids)}
        row.update({n: (a["decision"] if a else "failed") for n, a in zip(readers, answers)})
        if third_answers is not None:
            row["third"] = ((third_result["decision"] if third_result else "failed")
                            if way in ("all_exclude", "third_kept") else "")
        row.update({"route": way, "adjudicator": adjudication["decision"] if adjudication else "", "final": final,
                    "trace": int(any(a and a["trace"] for a in answers + [adjudication, third_result]))})
        rows.append(row)
    with open(Path(run_dir) / "decisions.csv", "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["record_id", "is_reference"] + list(readers)
                                + (["third"] if third_answers is not None else [])
                                + ["route", "adjudicator", "final", "trace"], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return rows


def excluded_references(rows, exempt=()):
    """Spec §7.2 check (a): every reference-set study must survive title/abstract screening. `exempt`: record ids
    of reference records the calibration consensus itself excluded (FGZ, 2026-10-04)."""
    return [r["record_id"] for r in rows
            if r["is_reference"] and r["final"] == "exclude" and r["record_id"] not in exempt]


def consensus_excluded_references(folder):
    """{record_id: ref_id} for reference records the calibration consensus excluded (set.csv + consensus.csv)."""
    with open(Path(folder) / "consensus.csv", newline="", encoding="utf-8") as fh:
        consensus = {r["record_id"]: r["decision"] for r in csv.DictReader(fh)}
    with open(Path(folder) / "set.csv", newline="", encoding="utf-8") as fh:
        return {r["record_id"]: r["ref_id"] for r in csv.DictReader(fh)
                if int(r["is_reference"]) and consensus[r["record_id"]] == "exclude"}


# ---- inputs, run metadata, CLI ----

def load_records(path, abstracts=None, ids=None, limit=None):
    with open(path, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    fetched = {}
    if abstracts and Path(abstracts).exists():
        with open(abstracts, newline="", encoding="utf-8") as fh:
            fetched = {r["record_id"]: r["abstract"] for r in csv.DictReader(fh) if r.get("abstract")}
    for row in rows:
        for field in ("other_titles", "year", "journal", "pub_type", "abstract", "pmid"):
            row[field] = row.get(field) or ""
        row["abstract_source"] = ""
        if not row["abstract"] and row["record_id"] in fetched:
            row["abstract"], row["abstract_source"] = fetched[row["record_id"]], "pubmed"
    if ids:
        wanted = [line.strip() for line in Path(ids).read_text(encoding="utf-8").splitlines()
                  if line.strip() and not line.startswith("#")]
        unknown = set(wanted) - {r["record_id"] for r in rows}
        if unknown:
            raise ScreeningError("%d ids not in %s (e.g. %s)" % (len(unknown), path, sorted(unknown)[0]))
        rows = [r for r in rows if r["record_id"] in set(wanted)]
    return rows[:limit] if limit else rows


def _file_sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _git_commit():
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(ROOT), stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, universal_newlines=True, check=True)
        return out.stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


def _now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def run_meta(run_dir, prompt, records_csv):
    """Create run.json, or refuse to continue a run under a different prompt version or record table."""
    path = Path(run_dir) / "run.json"
    records_sha = _file_sha(records_csv)
    if path.exists():
        meta = json.loads(path.read_text(encoding="utf-8"))
        if meta["prompt_sha256"] != prompt["sha256"]:
            raise ScreeningError("run %s was started with prompt %s (%s); start a new run for a changed prompt"
                                 % (run_dir, meta["prompt_version"], meta["prompt_sha256"][:12]))
        if meta["records_sha256"] != records_sha:
            raise ScreeningError("run %s was started on a different records file" % run_dir)
        return meta
    Path(run_dir).mkdir(parents=True, exist_ok=True)
    meta = {"prompt_version": prompt["version"], "prompt_sha256": prompt["sha256"], "config": prompt["config"],
            "records_csv": str(records_csv), "records_sha256": records_sha, "git_commit": _git_commit(),
            "created": _now(), "invocations": []}
    path.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return meta


def _log(run_dir, meta, entry):
    """Append to run.json as it is on disk, under a lock: `readers --reader X` processes may run in parallel."""
    with open(Path(run_dir) / "run.json", "r+", encoding="utf-8") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        meta.clear()
        meta.update(json.loads(fh.read()))
        meta["invocations"].append(dict(entry, git_commit=_git_commit(), finished=_now()))
        fh.seek(0)
        fh.truncate()
        fh.write(json.dumps(meta, indent=2, ensure_ascii=False) + "\n")


def _run(args):
    prompt = load_prompt(args.prompt)
    records = load_records(args.records, args.abstracts, args.ids, args.limit)
    meta = run_meta(args.run, prompt, args.records)
    started = _now()
    readers = tuple(prompt["config"]["readers"])
    if len(readers) != 2:
        raise ScreeningError("prompt %s configures %d readers; routing needs exactly 2" % (args.prompt, len(readers)))
    unknown = [r for r in args.reader or [] if r not in readers]
    if unknown:
        raise ScreeningError("prompt %s has no reader %s (readers: %s)" % (args.prompt, ", ".join(unknown),
                                                                         ", ".join(readers)))
    if args.command == "readers":
        for reader in args.reader or readers:
            summary = run_reader(records, reader, args.run, prompt, workers=args.workers)
            print(reader, summary)
            _log(args.run, meta, {"command": "readers", "reader": reader, "started": started,
                                  "records": len(records), "summary": summary})
        return 0
    third = tuple(args.third.rsplit(":", 1)) if args.third else None
    if args.command == "export":
        n = export_queue(records, args.run, prompt, args.stage, readers=readers, batch=args.batch, third=third)
        print("%s: %d items queued in %s" % (args.stage, n, Path(args.run) / (args.stage + "-queue")))
        _log(args.run, meta, {"command": "export", "stage": args.stage, "started": started, "queued": n,
                              "third": args.third or ""})
        return 0
    if args.command == "import":
        if not (args.model and args.session):
            raise ScreeningError("import needs --model and --session (logged with every answer)")
        summary = import_answers(args.run, prompt, args.stage, args.model, args.session)
        print(args.stage, summary)
        _log(args.run, meta, {"command": "import", "stage": args.stage, "model": args.model,
                              "session": args.session, "started": started, "summary": summary})
        return 0
    with open(args.refs, newline="", encoding="utf-8") as fh:
        reference_pmids = {r["pmid"].strip() for r in csv.DictReader(fh) if r.get("pmid", "").strip()}
    rows = write_decisions(args.run, records, reference_pmids, readers=readers, third=third)
    counts, routes = {}, {}
    for row in rows:
        counts[row["final"]] = counts.get(row["final"], 0) + 1
        routes[row["route"]] = routes.get(row["route"], 0) + 1
    print("routes:", routes)
    print("decisions:", counts)
    exempt = consensus_excluded_references(args.calibration)
    if exempt:
        print("check a skips reference records the calibration consensus excluded: "
              + ", ".join("%s (%s)" % (rid, ref) for rid, ref in sorted(exempt.items())))
    excluded = excluded_references(rows, exempt)
    if excluded:
        print("REFERENCE RECORDS EXCLUDED (spec 7.2 check a): " + ", ".join(excluded))
        return 4
    return 3 if counts.get("pending") else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("readers", "export", "import", "decisions"))
    parser.add_argument("--run", required=True, help="run folder, e.g. screening/runs/calibration-2026-10-15")
    parser.add_argument("--records", default=str(RECORDS))
    parser.add_argument("--abstracts", default=str(ABSTRACTS))
    parser.add_argument("--refs", default=str(REFS))
    parser.add_argument("--third", metavar="RUN:READER",
                        help="export/decisions: a third reader's run that re-screened the dual exclusions")
    parser.add_argument("--calibration", default=str(CALIBRATION),
                        help="decisions: calibration folder (set.csv, consensus.csv) for check a")
    parser.add_argument("--ids", help="file with one record_id per line")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--prompt", default="ta-v1")
    parser.add_argument("--reader", action="append",
                        help="API reader named in the prompt's config.json; repeatable; default both")
    parser.add_argument("--stage", choices=CLAUDE_STAGES, default="adjudicator", help="Claude stage for export/import")
    parser.add_argument("--batch", type=int, default=50, help="queue items per file")
    parser.add_argument("--model", help="import: the Claude model that answered, e.g. claude-opus-5-5")
    parser.add_argument("--session", help="import: the Claude Code session that answered")
    args = parser.parse_args(argv)
    try:
        return _run(args)
    except (ScreeningError, llm.LLMError) as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
