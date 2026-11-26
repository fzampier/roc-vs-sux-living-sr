"""Risk of bias: two API readers answer the signalling questions of RoB 2 (randomised trials) and ROBINS-I V2
(non-randomised studies) for each result, Claude settles their disagreements and applies the tools' algorithms, and
the draft scores the readers; SF and Fernanda assess every result blind to it (import-blind) and FGZ settles ties.

Design docs/superpowers/specs/2026-10-19-rob-design.md; plan docs/superpowers/plans/2026-10-19-rob.md; protocol v1.1,
Risk of bias in individual studies. A unit is a study; its results to assess are in screening/rob/results.csv.
Questions (verbatim from the RoB 2 cribsheet and ROBINS-I V2 guidance in papers/methods/) are in the prompt folder.
Agreement groups Y with PY and N with PN, as both tools' algorithms do. Runs reuse screen_ta.py's resumable runner and
JSONL archives and extract.py's documents, user content and run.json checks.
Usage: python3 scripts/rob.py readers --run screening/runs/rob-v2 --studies curasmur [--reader sol] --timeout 900
       python3 scripts/rob.py export|import|draft --run screening/runs/rob-v2
       python3 scripts/rob.py reasons; python3 scripts/rob.py import-form --xlsx <returned.xlsx> --reviewer SF
       python3 scripts/rob.py consensus --xlsx screening/rob/NMB-RSI_rob_consensus_done.xlsx
       python3 scripts/rob.py accuracy --run screening/runs/rob-v2
"""
import argparse
import csv
import hashlib
import io
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import extract  # noqa: E402
import extract_docs  # noqa: E402
import rob_algorithms as alg  # noqa: E402
import screen_ta  # noqa: E402
from screen_ta import ParseError, ScreeningError  # noqa: E402

ROOT = screen_ta.ROOT
FOLDER = ROOT / "screening" / "rob"
PROMPT = "rob-v2"  # rob-v1: Sol + GLM 5.3, smoke test only (GLM gave no answer)
QUESTIONS = screen_ta.PROMPTS / PROMPT / "questions.csv"
RESULTS = FOLDER / "results.csv"
CONFOUNDERS = FOLDER / "confounders.csv"
VERIFIED = extract_docs.FOLDER / "verified.csv"
PROMPT_FILES = ("reader_system.md", "questions.csv", "adjudicator_addendum.md", "config.json", "claude_code.md")
PART = "risk of bias"
TOOLS = {"rob2": "RoB 2, effect of assignment to intervention (guidance of 22 August 2019)",
         "robins": "ROBINS-I V2 for follow-up studies, intention-to-treat effect, Domain 1 Variant A "
                   "(draft of 20 November 2025)"}
STRATUM_TOOL = {"rct": "rob2", "nrs": "robins"}
DOMAINS = {  # titles from the contents pages of the two guidance documents
    "rob2": {"1": "Bias arising from the randomization process",
             "2": "Bias due to deviations from intended interventions",
             "3": "Bias due to missing outcome data",
             "4": "Bias in measurement of the outcome",
             "5": "Bias in selection of the reported result"},
    "robins": {"B": "Decide whether to proceed with a risk-of-bias assessment",
               "1": "Bias due to confounding",
               "2": "Bias in classification of interventions",
               "3": "Bias in selection of participants into the study (or into the analysis)",
               "4": "Bias due to missing data",
               "5": "Bias in measurement of the outcome",
               "6": "Bias in selection of the reported result"}}
GROUP = {"PY": "Y", "PN": "N"}
ANSWER = re.compile(r"\s*([A-Za-z]{1,2})(?![A-Za-z])")
ANSWER_FIELDS = ["study", "tool", "outcome", "item", "answer", "doc", "page", "quote", "source"]
DRAFT_FIELDS = ["study", "tool", "outcome", "domain", "algorithm", "judgement", "reason"]
COMMANDS = {}


def _rows(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def load_questions(path=QUESTIONS):
    return _rows(path)


def load_assessed(path=RESULTS):
    """{study: [{tool, outcome, result}, ...]} in file order."""
    out = {}
    for row in _rows(path):
        out.setdefault(row["study"], []).append({k: row[k] for k in ("tool", "outcome", "result")})
    return out


def load_confounders(path=CONFOUNDERS):
    return {row["outcome"]: row["factors"] for row in _rows(path)}


def outcome_definitions(path=VERIFIED):
    """{(study, outcome): {"definition": ..., "time_window": ...}} from the verified extraction."""
    out = {}
    for row in _rows(path):
        parts = row["path"].split("/")
        if len(parts) == 3 and parts[0] == "outcomes" and parts[2] in ("definition", "time_window"):
            out.setdefault((row["study"], parts[1]), {})[parts[2]] = row["verified"]
    return out


# ---- prompt and units ----

def load_prompt(version=PROMPT):
    folder = screen_ta.PROMPTS / version
    raw = {name: (folder / name).read_text(encoding="utf-8") for name in PROMPT_FILES}
    digest = hashlib.sha256()
    for name in PROMPT_FILES:
        digest.update(name.encode() + b"\0" + raw[name].encode("utf-8") + b"\0")
    return {"version": version, "sha256": digest.hexdigest(), "raw": raw, "config": json.loads(raw["config.json"]),
            "schema": None, "questions": list(csv.DictReader(io.StringIO(raw["questions.csv"])))}


def tool_questions(questions, tool):
    return [q for q in questions if q["tool"] == tool]


def render_questions(questions, tool):
    out = ["", "## Signalling questions: " + TOOLS[tool], "",
           "Each question, its response options and the tool's guidance are copied from the tool."]
    domain = None
    for q in tool_questions(questions, tool):
        if q["domain"] != domain:
            domain = q["domain"]
            out += ["", "### %s: %s" % ("Part B (triage)" if domain == "B" else "Domain " + domain,
                                        DOMAINS[tool][domain])]
        out += ["", "**%s** %s%s" % (q["item"], "%s: " % q["condition"] if q["condition"] else "", q["question"]),
                "Options: " + q["options_text"]]
        if q["guidance"]:
            out.append("Guidance: " + q["guidance"])
    return "\n".join(out) + "\n"


def system_for(prompt, tool):
    return prompt["raw"]["reader_system.md"] + render_questions(prompt["questions"], tool)


def load_units(studies=None, documents=extract.DOCUMENTS, table=extract.STUDIES, results=RESULTS,
               verified=VERIFIED, confounders=CONFOUNDERS):
    assessed = load_assessed(results)
    unknown = sorted(set(studies or ()) - set(assessed))
    if unknown:
        raise ScreeningError("no results to assess for: " + ", ".join(unknown))
    strata = {row["study"]: row["stratum"] for row in _rows(table)}
    docs = {}
    for doc in _rows(documents):
        if doc["use"] in ("extraction", "rob"):
            docs.setdefault(doc["study"], []).append(doc)
    defs, factors = outcome_definitions(verified), load_confounders(confounders)
    units = []
    for study, rows in assessed.items():
        if studies and study not in studies:
            continue
        tools = {r["tool"] for r in rows}
        if len(tools) != 1 or STRATUM_TOOL.get(strata.get(study)) not in tools:
            raise ScreeningError("study %s: tools %s do not match its stratum %r"
                                 % (study, ", ".join(sorted(tools)), strata.get(study)))
        if not docs.get(study):
            raise ScreeningError("study %s has no documents with use extraction or rob" % study)
        tool = tools.pop()
        results_ = [dict(r, definition=defs.get((study, r["outcome"]), {}).get("definition", ""),
                         time_window=defs.get((study, r["outcome"]), {}).get("time_window", ""),
                         confounders=factors.get(r["outcome"], "") if tool == "robins" else "") for r in rows]
        units.append({"record_id": study, "study": study, "stratum": strata[study], "tool": tool, "part": PART,
                      "docs": docs[study], "results": results_})
    return units


def outcomes(unit):
    return [r["outcome"] for r in unit["results"]]


def preliminaries(unit):
    lines = ["Tool: " + TOOLS[unit["tool"]], "", "Results to assess (answer every question for each):"]
    for r in unit["results"]:
        lines.append("- %s: %s" % (r["outcome"], r["result"]))
        if r["definition"]:
            lines.append("  Definition: " + r["definition"])
        if r["time_window"]:
            lines.append("  Time window: " + r["time_window"])
        if r["confounders"]:
            lines.append("  Important confounding factors (review protocol): " + r["confounders"])
    return "\n".join(lines)


def without_images(doc):
    return dict(doc, images="0", images_dir="")


def text_only_documents(unit):
    """Labels of the documents sent without page images to every reader: those used only for risk of bias
    (CURASMUR's protocol and analysis plan), whose 64 images took Sol's request over OpenAI's 50 MB image limit
    (FGZ, 2026-10-19)."""
    return [d["label"] for d in unit["docs"] if d.get("use") == "rob" and d.get("images_dir")]


def user_content(unit, text_only=False, root=None):
    """The preliminaries, then extract.user_content; a text-only reader gets no page images and no mention of them,
    and no reader gets images of the documents used only for risk of bias."""
    plain = set(text_only_documents(unit))
    unit = dict(unit, docs=[without_images(d) if text_only or d["label"] in plain else d for d in unit["docs"]])
    return [{"type": "text", "text": preliminaries(unit)}] + extract.user_content(unit, root)


# ---- answers ----

def allowed(question):
    """A question's response options, plus NA when it has a condition (the tool omits NA from some, e.g. B2)."""
    options = set(question["options"].split("/"))
    return options | {"NA"} if question["condition"] else options


def answer_object(raw, question, where):
    if isinstance(raw, str):
        raw = {"answer": raw}
    if not isinstance(raw, dict):
        raise ParseError("%s: answer must be an object" % where)
    match = ANSWER.match(str(raw.get("answer") or ""))
    code = match.group(1).upper() if match else ""
    if code == "NA" and not question["condition"]:
        raise ParseError("%s: NA on a question without a condition" % where)
    if code not in allowed(question):
        raise ParseError("%s: answer %r is not among %s" % (where, raw.get("answer"), question["options"]))
    page = raw.get("page")
    try:
        page = int(page) if page not in (None, "") else None
    except (TypeError, ValueError):
        raise ParseError("%s: page must be a number" % where)
    return {"answer": code, "doc": str(raw.get("doc") or ""), "page": page, "quote": str(raw.get("quote") or "")}


def validate(obj, tool, wanted, questions):
    results = obj.get("results")
    if not isinstance(results, dict):
        raise ParseError("answer must have a results object")
    items = {q["item"]: q for q in tool_questions(questions, tool)}
    out = {}
    for outcome in wanted:
        given = results.get(outcome)
        if not isinstance(given, dict):
            raise ParseError("no answers for outcome %s" % outcome)
        unknown = sorted(set(given) - set(items))
        if unknown:
            raise ParseError("%s: unknown question %s" % (outcome, unknown[0]))
        missing = [item for item in items if item not in given]
        if missing:
            raise ParseError("%s: no answer to %s" % (outcome, missing[0]))
        out[outcome] = {item: answer_object(given[item], q, "%s/%s" % (outcome, item)) for item, q in items.items()}
    extra = sorted(set(results) - set(wanted))
    if extra:
        raise ParseError("unknown outcome %s" % extra[0])
    notes = obj.get("notes")
    return {"results": out, "notes": notes if isinstance(notes, str) else ""}


def parse_answer(text, tool, wanted, questions):
    """The first JSON object in the text that validates (as extract_schema.parser)."""
    text = re.sub(r"```(?:json)?", "", screen_ta.THINK.sub("", text or ""))
    problem = "no JSON object"
    for block in screen_ta._objects(text):
        for candidate in (block, screen_ta.TRAILING_COMMA.sub(r"\1", block)):
            try:
                obj = json.loads(candidate)
            except ValueError:
                continue
            if isinstance(obj, dict):
                try:
                    return validate(obj, tool, wanted, questions)
                except ParseError as exc:
                    problem = str(exc)
            break
    raise ParseError(problem)


def run_reader(units, reader, run_dir, prompt, workers=2, send=None, timeout=None):
    """One screen_ta.run_calls per tool, each unit parsed against its own results."""
    spec = dict(prompt["config"]["readers"][reader])
    if timeout:
        spec["timeout"] = timeout
    text_only = bool(spec.get("text_only"))
    total = {"skipped_done": 0, "attempted": 0, "ok": 0, "failed": 0}
    for tool in TOOLS:
        group = [u for u in units if u["tool"] == tool]
        if group:
            summary = screen_ta.run_calls(
                group, reader, spec, system_for(prompt, tool), lambda unit: user_content(unit, text_only), run_dir,
                prompt, workers=workers, send=send,
                parse_for=lambda unit: lambda text: parse_answer(text, unit["tool"], outcomes(unit),
                                                                 prompt["questions"]))
            for key in total:
                total[key] += summary[key]
    return total


# ---- comparison ----

def _result(run_dir, name, rid):
    return (screen_ta.load_results(run_dir, name).get(rid) or {}).get("result")


def answers_for(result, outcome):
    return {item: a["answer"] for item, a in (((result or {}).get("results") or {}).get(outcome) or {}).items()}


def triage(answers):
    """robins_triage on one reader's answers; "error" when an answer on the triage path is missing or NA."""
    try:
        return alg.robins_triage(answers)
    except ValueError:
        return "error"


def compare(unit, a, b, questions=None):
    """{(outcome, item): "agree" | "disagree"}. Same answer, with Y/PY and N/PN grouped, agrees; a missing reader
    answer disagrees everywhere. ROBINS-I V2: when both readers find a result Critical at triage with the same
    triage answers, only its triage items are compared; when they disagree at triage (or reach Critical by different
    answers, which the adjudicator could turn into Proceed), every item of that result is queued, so one round
    settles it."""
    items = [q["item"] for q in tool_questions(questions or load_questions(), unit["tool"])]
    rows = {}
    for outcome in outcomes(unit):
        aa, bb = answers_for(a, outcome), answers_for(b, outcome)

        def same(item):
            return item in aa and GROUP.get(aa.get(item), aa.get(item)) == GROUP.get(bb.get(item), bb.get(item))

        listed, everything = items, a is None or b is None
        if unit["tool"] == "robins" and not everything:
            ta, tb = triage(aa), triage(bb)
            triage_items = [i for i in items if i.startswith("B")]
            if ta == tb == "Critical" and all(same(i) for i in triage_items):
                listed = triage_items
            elif ta != tb or ta == "Critical":
                everything = True
        for item in listed:
            rows[(outcome, item)] = "agree" if same(item) and not everything else "disagree"
    return rows


def unit_rows(run_dir, unit, readers, questions=None):
    return compare(unit, _result(run_dir, readers[0], unit["record_id"]),
                   _result(run_dir, readers[1], unit["record_id"]), questions)


# ---- Claude adjudication ----

def _answer_text(obj):
    if not obj:
        return "no answer"
    where = " (%s p.%s)" % (obj["doc"], obj["page"]) if obj.get("doc") else ""
    quote = ' "%s"' % obj["quote"] if obj.get("quote") else ""
    return obj["answer"] + where + quote


def queue_message(unit, rows, results, questions, notes=("", "")):
    """The results to assess, then each listed question with Reader A's and Reader B's answers (no model names)."""
    conditions = {q["item"]: q["condition"] for q in tool_questions(questions, unit["tool"])}
    out = ["Study: %s (%s)" % (unit["study"], extract.STRATA[unit["stratum"]]), preliminaries(unit), "",
           "Questions to answer, with Reader A's and Reader B's answers:"]
    for (outcome, item), status in rows.items():
        if status == "agree":
            continue
        lookup = [((r or {}).get("results") or {}).get(outcome, {}).get(item) for r in results]
        cond = " [%s]" % conditions[item] if conditions.get(item) else ""
        out += ["- %s/%s%s" % (outcome, item, cond), "  A: " + _answer_text(lookup[0]),
                "  B: " + _answer_text(lookup[1])]
    for name, note in zip("AB", notes):
        if note:
            out += ["", "Reader %s notes:" % name, note]
    return "\n".join(out)


def _done(run_dir):
    return {rid for rid, line in screen_ta.load_results(run_dir, "adjudicator").items() if line["result"]}


def awaiting_readers(run_dir, units, readers):
    return [u["record_id"] for u in units if any(_result(run_dir, r, u["record_id"]) is None for r in readers[:2])]


def export(run_dir, prompt, units, readers, root=None):
    """Write <run>/adjudicator-queue/<study>.jsonl for every study with a listed question and no valid adjudication."""
    root = Path(root or ROOT)
    folder = Path(run_dir) / "adjudicator-queue"
    folder.mkdir(parents=True, exist_ok=True)
    done, waiting, n = _done(run_dir), set(awaiting_readers(run_dir, units, readers)), 0
    for unit in units:
        if unit["record_id"] in waiting or unit["record_id"] in done:
            continue
        rows = unit_rows(run_dir, unit, readers, prompt["questions"])
        paths = ["%s/%s" % key for key, status in rows.items() if status != "agree"]
        if not paths:
            continue
        results = [_result(run_dir, name, unit["record_id"]) for name in readers[:2]]
        docs = [{"label": d["label"], "file": d["file"], "text_path": str(root / d["text_path"]),
                 "pdf_path": str(extract.fulltext.PAPERS / d["file"]),
                 "images_dir": str(root / d["images_dir"]) if d["images_dir"] else ""} for d in unit["docs"]]
        item = {"record_id": unit["record_id"], "prompt_version": prompt["version"], "prompt_sha256": prompt["sha256"],
                "tool": unit["tool"], "stratum": unit["stratum"], "paths": paths, "docs": docs,
                "user": queue_message(unit, rows, results, prompt["questions"],
                                      [(r or {}).get("notes") or "" for r in results])}
        (folder / (unit["record_id"] + ".jsonl")).write_text(json.dumps(item, ensure_ascii=False) + "\n",
                                                             encoding="utf-8")
        n += 1
    return n


def adjudication(answer, item, unit, questions):
    if not isinstance(answer, dict) or not isinstance(answer.get("answers"), dict):
        raise ParseError("answer must have an answers object")
    by_item = {q["item"]: q for q in tool_questions(questions, unit["tool"])}
    out = {}
    for path, raw in answer["answers"].items():
        if path not in item["paths"]:
            raise ParseError("%s was not a queued question" % path)
        out[path] = answer_object(raw, by_item[path.split("/")[-1]], path)
    missing = [p for p in item["paths"] if p not in out]
    if missing:
        raise ParseError("no answer for %d question(s), e.g. %s" % (len(missing), missing[0]))
    return {"answers": out}


def import_answers(run_dir, prompt, units, model, session):
    queue = {item["record_id"]: item for item in screen_ta._jsonl(Path(run_dir) / "adjudicator-queue")}
    stale = [rid for rid, item in queue.items() if item["prompt_sha256"] != prompt["sha256"]]
    if stale:
        raise ScreeningError("queue exported under a different prompt (e.g. %s): export again" % stale[0])
    by_id = {unit["record_id"]: unit for unit in units}
    done = _done(run_dir)
    writer = screen_ta.ChunkWriter(Path(run_dir) / "adjudicator")
    counts = {"imported": 0, "invalid": 0, "skipped_done": 0}
    for entry in screen_ta._jsonl(Path(run_dir) / "adjudicator-answers"):
        rid = entry.get("record_id")
        if rid in done:
            counts["skipped_done"] += 1
            continue
        if rid not in queue or rid not in by_id:
            raise ScreeningError("answer for %s, which is not in the adjudicator queue" % rid)
        line = {"record_id": rid, "reader": "adjudicator", "prompt_version": prompt["version"],
                "prompt_sha256": prompt["sha256"],
                "call": {"provider": "claude-code", "model": model, "session": session, "timestamp": screen_ta._now(),
                         "response": {"text": json.dumps(entry.get("answer"), ensure_ascii=False)}},
                "result": None, "parse_error": None, "error": None}
        try:
            line["result"] = adjudication(entry.get("answer"), queue[rid], by_id[rid], prompt["questions"])
            counts["imported"] += 1
            done.add(rid)
        except ParseError as exc:
            line["parse_error"] = str(exc)
            counts["invalid"] += 1
        writer.write(line)
    counts["still_missing"] = sum(1 for rid in queue if rid not in done)
    return counts


# ---- draft judgements ----

class DraftLocked(Exception):
    pass


def judgements(tool, answers):
    """[(domain, algorithm)] for one result: RoB 2 domains 1-5; ROBINS-I V2 triage (B), then domains 1-6 unless
    Critical at triage; overall last."""
    if tool == "rob2":
        domains = {d: alg.rob2_domain(d, answers) for d in DOMAINS["rob2"]}
        return list(domains.items()) + [("overall", alg.rob2_overall(domains))]
    if alg.robins_triage(answers) == "Critical":
        return [("B", "Critical"), ("overall", "Critical")]
    domains = {d: alg.robins_domain(d, answers) for d in DOMAINS["robins"] if d != "B"}
    return [("B", "Proceed")] + list(domains.items()) + [("overall", alg.robins_overall(domains))]


def merged(unit, rows, a, adjudicated):
    """{outcome: {item: (answer object, source)}} over the compared items: the adjudicator's answer for a listed
    question, otherwise Reader A's (the readers agree)."""
    out = {}
    for (outcome, item), status in rows.items():
        path = "%s/%s" % (outcome, item)
        if path in adjudicated:
            out.setdefault(outcome, {})[item] = (adjudicated[path], "adjudicator")
        elif status == "agree":
            out.setdefault(outcome, {})[item] = (a["results"][outcome][item], "readers")
        else:
            raise ScreeningError("%s %s has no adjudicated answer" % (unit["study"], path))
    return out


def draft(run_dir, prompt, units, readers, out_dir=None):
    """Write answers.csv and draft.csv for every study whose disputed questions are all adjudicated. Refuses to run
    once any reason has been written in draft.csv (DraftLocked). Returns the studies still pending."""
    out_dir = Path(out_dir or FOLDER)
    draft_csv = out_dir / "draft.csv"
    if draft_csv.exists() and any(row["reason"].strip() for row in _rows(draft_csv)):
        raise DraftLocked("%s already has reasons; it is not rewritten" % draft_csv)
    adjudicated = {rid: line["result"]["answers"]
                   for rid, line in screen_ta.load_results(run_dir, "adjudicator").items() if line["result"]}
    answer_rows, draft_rows, pending, problems = [], [], [], []
    for unit in units:
        rid = unit["record_id"]
        a = _result(run_dir, readers[0], rid)
        rows = unit_rows(run_dir, unit, readers, prompt["questions"])
        if a is None or _result(run_dir, readers[1], rid) is None or (
                any(s != "agree" for s in rows.values()) and rid not in adjudicated):
            pending.append(rid)
            continue
        for outcome, items in merged(unit, rows, a, adjudicated.get(rid, {})).items():
            for item, (obj, source) in items.items():
                answer_rows.append({"study": rid, "tool": unit["tool"], "outcome": outcome, "item": item,
                                    "answer": obj["answer"], "doc": obj["doc"],
                                    "page": "" if obj["page"] is None else obj["page"], "quote": obj["quote"],
                                    "source": source})
            try:
                levels = judgements(unit["tool"], {item: obj["answer"] for item, (obj, _) in items.items()})
            except ValueError as exc:
                problems.append("%s/%s: %s" % (rid, outcome, exc))
                continue
            draft_rows += [{"study": rid, "tool": unit["tool"], "outcome": outcome, "domain": domain,
                            "algorithm": level, "judgement": level, "reason": ""} for domain, level in levels]
    if problems:
        raise ScreeningError("the algorithm cannot run on: " + "; ".join(problems))
    out_dir.mkdir(parents=True, exist_ok=True)
    for path, fields, rows_ in ((out_dir / "answers.csv", ANSWER_FIELDS, answer_rows),
                                (draft_csv, DRAFT_FIELDS, draft_rows)):
        with open(path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows_)
    return pending


# ---- reasons (plan Task 5 Step 4) and reviewer forms (Task 6) ----

class _Recorder(dict):
    """An answers dict that records the items the algorithm reads: exactly its path through the figure."""

    def __init__(self, *args):
        super().__init__(*args)
        self.read = []

    def get(self, key, default=None):
        if key not in self.read:
            self.read.append(key)
        return super().get(key, default)


def trace(tool, domain, answers):
    """(default judgement, items on the algorithm's path) for one domain ("B" is ROBINS-I V2 triage)."""
    rec = _Recorder(answers)
    if domain == "B":
        level = alg.robins_triage(rec) or "Proceed"
    elif tool == "rob2":
        level = alg.rob2_domain(domain, rec)
    else:
        level = alg.robins_domain(domain, rec)
    return level, rec.read


def _label(domain):
    return "Triage" if domain == "B" else "D" + domain


def reason_text(tool, domain, answers, levels):
    """One line per draft row: the path the algorithm took (questions and answers) or, for overall, the domains."""
    if domain == "overall":
        if levels.get("B") == "Critical":
            return "Critical at triage (part B); the domains are not assessed"
        parts = ["%s %s" % (_label(d), lv) for d, lv in levels.items() if d not in ("B", "overall")]
        return "Worst domain, no escalation applied: " + ", ".join(parts)
    level, read = trace(tool, domain, answers)
    path = ", ".join("%s %s" % (item, answers[item]) for item in read)
    return ("%s at triage: %s" % (level, path)) if domain == "B" else "Path: " + path


def key_answers(tool, domain, objects):
    """The answers on the algorithm's path with their source and quote, one per line (empty for overall)."""
    if domain == "overall":
        return ""
    _, read = trace(tool, domain, {i: o["answer"] for i, o in objects.items()})
    lines = []
    for item in read:
        o = objects[item]
        where = " (%s p.%s)" % (o["doc"], o["page"]) if o.get("doc") else ""
        quote = ': "%s"' % o["quote"] if o.get("quote") else ""
        lines.append("%s %s%s%s" % (item, o["answer"], where, quote))
    return "\n".join(lines)


def load_draft(folder=None):
    """(draft rows, {(study, outcome): {item: answer object}}) from draft.csv and answers.csv."""
    folder = Path(folder or FOLDER)
    objects = {}
    for row in _rows(folder / "answers.csv"):
        objects.setdefault((row["study"], row["outcome"]), {})[row["item"]] = row
    return _rows(folder / "draft.csv"), objects


def write_reasons(folder=None):
    """Fill every empty reason in draft.csv from the algorithm's path; written reasons are kept. Returns n filled."""
    folder = Path(folder or FOLDER)
    rows, objects = load_draft(folder)
    levels = {}
    for row in rows:
        levels.setdefault((row["study"], row["outcome"]), {})[row["domain"]] = row["algorithm"]
    n = 0
    for row in rows:
        if row["reason"].strip():
            continue
        answers = {i: o["answer"] for i, o in objects[(row["study"], row["outcome"])].items()}
        row["reason"] = reason_text(row["tool"], row["domain"], answers, levels[(row["study"], row["outcome"])])
        n += 1
    with open(folder / "draft.csv", "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=DRAFT_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return n


REVIEWERS = ("FGZ", "SF", "Fernanda")  # Fernanda: added by FGZ on 2026-10-19
FORM_COLUMNS = ["Outcome", "Domain", "Algorithm", "Draft", "Reason", "Key answers", "YOUR JUDGEMENT", "YOUR REASON"]
LEVELS = {("rob2", None): ("Low", "Some concerns", "High"),
          ("robins", "B"): ("Proceed", "Critical"),
          ("robins", "1"): ("Low except for uncontrolled confounding", "Moderate", "Serious", "Critical"),
          ("robins", None): ("Low", "Moderate", "Serious", "Critical"),
          ("robins", "overall"): ("Low except for uncontrolled confounding", "Moderate", "Serious", "Critical")}


def levels_for(tool, domain):
    return LEVELS.get((tool, domain)) or LEVELS[(tool, None)]


def domain_name(tool, domain):
    return "Overall" if domain == "overall" else "%s %s" % (_label(domain), DOMAINS[tool][domain])


def import_form(xlsx, reviewer, folder=None, out=None):
    """Read a returned review workbook (one tab per study, FORM_COLUMNS) into human_<reviewer>.csv: every draft row
    must be there, each judgement must be one of its levels, and a changed judgement needs a reason. Refuses with
    every error listed (SystemExit)."""
    import calibration  # the stdlib xlsx reader
    folder = Path(folder or FOLDER)
    rows, _ = load_draft(folder)
    wanted = {}
    for row in rows:
        wanted.setdefault(row["study"], []).append(row)
    out_rows, errors = [], []
    for study, draft_rows in wanted.items():
        try:
            sheet = calibration.xlsx_rows(xlsx, study)
        except SystemExit as exc:
            errors.append(str(exc))
            continue
        header = next((i for i, r in enumerate(sheet) if r[:len(FORM_COLUMNS)] == FORM_COLUMNS), None)
        if header is None:
            errors.append("%s: no table header (%s)" % (study, ", ".join(FORM_COLUMNS)))
            continue
        given = {}
        for r in sheet[header + 1:]:
            r = (r + [""] * len(FORM_COLUMNS))[:len(FORM_COLUMNS)]
            if r[0].strip():
                given[(r[0].strip(), r[1].strip())] = r
        for row in draft_rows:
            key = (row["outcome"].replace("_", " "), domain_name(row["tool"], row["domain"]))
            r = given.get(key)
            if r is None:
                errors.append("%s: no row for %s / %s" % (study, key[0], key[1]))
                continue
            judgement, reason = r[6].strip(), r[7].strip()
            if judgement not in levels_for(row["tool"], row["domain"]):
                errors.append("%s %s %s: judgement %r is not one of %s" % (study, row["outcome"], row["domain"],
                              judgement, " / ".join(levels_for(row["tool"], row["domain"]))))
            elif judgement != row["judgement"] and not reason:
                errors.append("%s %s %s: changed to %s without a reason" % (study, row["outcome"], row["domain"],
                                                                           judgement))
            out_rows.append({"study": study, "tool": row["tool"], "outcome": row["outcome"], "domain": row["domain"],
                             "draft": row["judgement"], "judgement": judgement, "reason": reason})
    if errors:
        raise SystemExit("%s (%s): not imported\n  %s" % (xlsx, reviewer, "\n  ".join(errors)))
    out = Path(out or folder / ("human_%s.csv" % reviewer))
    with open(out, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["study", "tool", "outcome", "domain", "draft", "judgement", "reason"],
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(out_rows)
    return out


# ---- blind assessments (SF and Fernanda, FGZ 2026-10-19: "both blind") ----

BLIND_ANSWER_FIELDS = ["study", "tool", "outcome", "item", "answer", "support"]
BLIND_JUDGEMENT_FIELDS = ["study", "tool", "outcome", "domain", "judgement", "reason", "default", "path", "note"]
BLIND_LEVELS = {"Low (except for concerns about uncontrolled confounding)": alg.LOW_EXCEPT,  # the forms' wording
                "Critical (stop here)": "Critical", "Proceed to the domains": "Proceed"}
BLIND_FORM_LEVELS = {"rob2": ("Low", "Some concerns", "High"),  # what make_blind_xlsx.py offers, normalised
                     "robins": ("Low", alg.LOW_EXCEPT, "Moderate", "Serious", "Critical"),
                     "B": ("Critical", "Proceed")}


def _blind_domain(label):
    """The domain of a judgement row in a blind workbook ('B', '1'..'6', 'overall'), or None."""
    if label == "Triage":
        return "B"
    if label == "Overall judgement":
        return "overall"
    m = re.match(r"Domain (\d) judgement$", label)
    return m.group(1) if m else None


def _blind_default(tool, domain, answers):
    """(default, items read, note) for one domain from the reviewer's answers; no default if the algorithm stops."""
    rec = _Recorder(answers)
    try:
        if domain == "B":
            level = alg.robins_triage(rec) or "Proceed"
        else:
            level = alg.rob2_domain(domain, rec) if tool == "rob2" else alg.robins_domain(domain, rec)
        return level, rec.read, ""
    except ValueError as exc:
        return "", rec.read, str(exc)


def _blind_sheet(xlsx, study, tool, results, options, errors):
    """{outcome: ({item: (answer, support)}, {domain: (judgement, reason)})} from one study tab."""
    import calibration  # the stdlib xlsx reader
    try:
        sheet = calibration.xlsx_rows(xlsx, study)
    except SystemExit as exc:
        errors.append(str(exc))
        return {}
    head = next((i for i, r in enumerate(sheet) if r[:1] == ["Item"]), None)
    if head is None:
        errors.append("%s: no 'Item' header row" % study)
        return {}
    cols = {}
    for r in results:
        name = r["outcome"].replace("_", " ")
        col = next((c for c in range(3, len(sheet[head]), 2) if sheet[head][c].strip() == name), None)
        if col is None:
            errors.append("%s: no column for %s" % (study, name))
        else:
            cols[r["outcome"]] = col
    out = {o: ({}, {}) for o in cols}
    for row in sheet[head + 1:]:
        if not row:
            continue
        item, domain = row[0].strip(), _blind_domain(row[1].strip() if len(row) > 1 else "")
        if item not in options and domain is None:
            continue
        for outcome, col in cols.items():
            cell = lambda c: row[c].strip() if c < len(row) else ""  # noqa: E731
            if item in options:
                out[outcome][0][item] = (cell(col), cell(col + 1))
            else:
                out[outcome][1][domain] = (BLIND_LEVELS.get(cell(col), cell(col)), cell(col + 1))
    return out


def import_blind(reviewer, rob2_xlsx, robins_xlsx, folder=None, results=RESULTS):
    """Read a reviewer's two returned blind workbooks (screening/rob/make_blind_xlsx.py: one tab per study, a response
    and a support column per result) into blind_<reviewer>_answers.csv and blind_<reviewer>_judgements.csv, and list
    in blind_<reviewer>_check.md every judgement that is not the tool's default for the reviewer's own answers.

    Every study tab and result column must be there, every response and judgement must be one the form offers, and
    every domain needs a judgement unless ROBINS-I V2 triage stopped at Critical; otherwise nothing is written and
    every error is listed (SystemExit). The default for a domain is the algorithm's on the reviewer's answers; for
    overall, the worst of the reviewer's own domain judgements (an overall worse than that may be the tools'
    'several domains' judgement). The check uses nothing but the reviewer's answers and the tools."""
    folder = Path(folder or FOLDER)
    questions = load_questions()
    answers_out, judgements_out, errors = [], [], []
    for tool, xlsx in (("rob2", rob2_xlsx), ("robins", robins_xlsx)):
        options = {}
        for q in tool_questions(questions, tool):
            opts = q["options"].split("/")
            options[q["item"]] = set(opts + (["NA"] if q["condition"] else []))
        for study, rows in load_assessed(results).items():
            if rows[0]["tool"] != tool:
                continue
            for outcome, (items, given) in _blind_sheet(xlsx, study, tool, rows, options, errors).items():
                where = "%s %s" % (study, outcome)
                for item, (answer, support) in items.items():
                    if answer and answer not in options[item]:
                        errors.append("%s %s: %r is not one of %s" % (where, item, answer,
                                                                       "/".join(sorted(options[item]))))
                    answers_out.append({"study": study, "tool": tool, "outcome": outcome, "item": item,
                                        "answer": answer, "support": support})
                answers = {item: a for item, (a, _) in items.items()}
                stopped = tool == "robins" and given.get("B", ("",))[0] == "Critical"
                domains = (["B"] if tool == "robins" else []) + \
                    ([] if stopped else [d for d in DOMAINS[tool] if d != "B"])
                levels = {}
                for domain in domains + ["overall"]:
                    judgement, reason = given.get(domain, ("", ""))
                    label = "overall" if domain == "overall" else _label(domain).replace("D", "Domain ")
                    allowed = BLIND_FORM_LEVELS["B" if domain == "B" else tool]
                    if not judgement:
                        errors.append("%s %s: no judgement" % (where, label))
                    elif judgement not in allowed:
                        errors.append("%s %s: judgement %r is not one of %s" % (where, label, judgement,
                                                                                "/".join(allowed)))
                    if domain == "overall":
                        default, path, note = _blind_overall(tool, levels, stopped)
                    else:
                        default, read, note = _blind_default(tool, domain, answers)
                        path = ", ".join("%s %s" % (i, answers.get(i) or "(blank)") for i in read)
                        levels[domain] = judgement
                    judgements_out.append({"study": study, "tool": tool, "outcome": outcome, "domain": domain,
                                           "judgement": judgement, "reason": reason, "default": default,
                                           "path": path, "note": note})
    if errors:
        raise SystemExit("%s, %s (%s): not imported\n  %s" % (rob2_xlsx, robins_xlsx, reviewer, "\n  ".join(errors)))
    for name, fields, rows in (("answers.csv", BLIND_ANSWER_FIELDS, answers_out),
                               ("judgements.csv", BLIND_JUDGEMENT_FIELDS, judgements_out)):
        with open(folder / ("blind_%s_%s" % (reviewer, name)), "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    check = folder / ("blind_%s_check.md" % reviewer)
    check.write_text(blind_check_text(reviewer, judgements_out), encoding="utf-8")
    return check


def _blind_overall(tool, levels, stopped):
    """(default, path, note) for overall: Critical after triage stopped, else the worst of the given domains."""
    if stopped:
        return "Critical", "Critical at triage", ""
    domains = {d: lv for d, lv in levels.items() if d != "B"}
    path = ", ".join("D%s %s" % (d, lv) for d, lv in domains.items())
    try:
        return (alg.rob2_overall if tool == "rob2" else alg.robins_overall)(domains), path, ""
    except ValueError as exc:
        return "", path, str(exc)


CONSENSUS_HEADER = ["Outcome", "Judgement", "SF", "SF reason", "SF answers", "Fernanda", "Fernanda reason",
                    "Fernanda answers", "Agree", "CONSENSUS JUDGEMENT", "CONSENSUS REASON"]
CONSENSUS_FIELDS = ["study", "tool", "outcome", "domain", "sf", "fernanda", "agreed", "judgement", "reason"]
CONSENSUS_STOPPED = "(stopped at triage: Critical)"


def _consensus_tab(xlsx, study, tool, assessed, blind, errors):
    """{(outcome, domain): consensus row as a dict} from one tab of the workbook; rows may be in any order, since
    domain rows were added below a study's rows where consensus reopened a triage both reviewers stopped at."""
    import calibration  # the stdlib xlsx reader
    try:
        sheet = calibration.xlsx_rows(xlsx, study)
    except SystemExit as exc:
        errors.append(str(exc))
        return {}
    head = next((i for i, r in enumerate(sheet) if r[:len(CONSENSUS_HEADER)] == CONSENSUS_HEADER), None)
    if head is None:
        errors.append("%s: no consensus header row" % study)
        return {}
    outcomes = {r["outcome"].replace("_", " "): r["outcome"] for r in assessed}
    labels = {"Domain %s" % d: d for d in DOMAINS[tool] if d != "B"}
    labels.update({"Overall": "overall"}, **({"Triage": "B"} if tool == "robins" else {}))
    given = {}
    for raw in sheet[head + 1:]:
        row = [c.strip() for c in raw] + [""] * (len(CONSENSUS_HEADER) - len(raw))
        if not row[0]:
            continue
        if row[0] not in outcomes or row[1] not in labels:
            errors.append("%s: row for %r, not a result in results.csv" % (study, row[0]) if row[0] not in outcomes
                          else "%s %s: unknown row %r" % (study, outcomes[row[0]], row[1]))
            continue
        outcome, domain = outcomes[row[0]], labels[row[1]]
        where = "%s %s %s" % (study, outcome, row[1])
        if (outcome, domain) in given:
            errors.append("%s: more than one row" % where)
            continue
        for who, col in (("SF", 2), ("Fernanda", 5)):
            held = blind[who].get((study, outcome, domain))
            if (row[col], row[col + 1]) != ((held["judgement"], held["reason"].strip()) if held
                                            else (CONSENSUS_STOPPED, "")):
                errors.append("%s: %s columns differ from blind_%s_judgements.csv" % (where, who, who))
        given[(outcome, domain)] = {"where": where, "sf": row[2], "fernanda": row[5], "agreed": row[8],
                                    "judgement": row[9], "reason": row[10]}
    return given


def _consensus_result(study, tool, outcome, given, errors):
    """The result's rows for judgements.csv (triage, domains in order, overall); the errors go in errors."""
    triage = given.get((outcome, "B"), {}).get("judgement", "")
    stopped = tool == "robins" and triage == "Critical"
    order = BLIND_FORM_LEVELS[tool]
    keep, worst = [], ""
    for domain in list(DOMAINS[tool]) + ["overall"]:
        row = given.get((outcome, domain))
        label = "overall" if domain == "overall" else {"B": "Triage"}.get(domain, "Domain %s" % domain)
        where = "%s %s %s" % (study, outcome, label)
        judgement = row["judgement"] if row else ""
        if not judgement:
            if domain == "B" or domain == "overall" or not stopped:
                errors.append("%s: no judgement" % where)
            continue
        allowed = BLIND_FORM_LEVELS["B" if domain == "B" else tool]
        if judgement not in allowed:
            errors.append("%s: judgement %r is not one of %s" % (where, judgement, "/".join(allowed)))
            continue
        if not row["reason"]:
            errors.append("%s: no reason" % where)
        if domain == "overall":
            if stopped and judgement != "Critical":
                errors.append("%s: triage is Critical, overall is %s" % (where, judgement))
            if worst and order.index(judgement) < order.index(worst):
                errors.append("%s: %s is better than the worst domain, %s" % (where, judgement, worst))
        elif domain != "B":
            if stopped:
                errors.append("%s: judged, but triage is Critical" % where)
            if not worst or order.index(judgement) > order.index(worst):
                worst = judgement
        keep.append({"study": study, "tool": tool, "outcome": outcome, "domain": domain,
                     "sf": "" if row["sf"] == CONSENSUS_STOPPED else row["sf"],
                     "fernanda": "" if row["fernanda"] == CONSENSUS_STOPPED else row["fernanda"],
                     "agreed": row["agreed"], "judgement": judgement, "reason": row["reason"]})
    return keep


def import_consensus(xlsx, folder=None, results=RESULTS):
    """Read the returned consensus workbook (screening/rob/make_consensus_xlsx.py) into judgements.csv: one row per
    consensus judgement, so a result that stops at triage has its triage and overall rows only. Returns the number of
    rows. The SF and Fernanda columns must match their imported blind assessments, every result in results.csv must be
    there, every judgement must be one the tools offer and have a reason, a result that stops at triage must be Critical
    overall with no domain judged, any other must have every domain judged, and overall may be worse than the worst
    domain (the tools' 'several domains' judgement) but not better. Otherwise nothing is written and every error is
    listed (SystemExit)."""
    folder = Path(folder or FOLDER)
    blind = {who: {(r["study"], r["outcome"], r["domain"]): r
                   for r in _rows(folder / ("blind_%s_judgements.csv" % who))} for who in ("SF", "Fernanda")}
    out, errors = [], []
    for study, assessed in load_assessed(results).items():
        tool = assessed[0]["tool"]
        given = _consensus_tab(xlsx, study, tool, assessed, blind, errors)
        for result in assessed:
            outcome = result["outcome"]
            if not any(key[0] == outcome for key in given):
                errors.append("%s %s: not in the workbook" % (study, outcome))
                continue
            out += _consensus_result(study, tool, outcome, given, errors)
    if errors:
        raise SystemExit("%s: consensus not imported\n  %s" % (xlsx, "\n  ".join(errors)))
    with open(folder / "judgements.csv", "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=CONSENSUS_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(out)
    return len(out)


ACCURACY_SEVERITY = {"rob2": ("Low", "Some concerns", "High"),
                     "robins": ("Low", alg.LOW_EXCEPT, "Moderate", "Serious", "Critical"),
                     "B": ("Proceed", "Critical")}
ACCURACY_VERDICTS = ("agree", "more severe", "less severe", "no judgement")
ACCURACY_TOOLS = (("rob2", "RoB 2"), ("robins", "ROBINS-I V2"))


def reader_levels(tool, answers):
    """{domain: level}: the tools' algorithms on one source's answers, as judgements() does, but a judgement the
    algorithm cannot reach (an answer missing or NA on its path) is left out, not an error."""
    levels = {}
    if tool == "robins":
        try:
            if alg.robins_triage(answers) == "Critical":
                return {"B": "Critical", "overall": "Critical"}
        except ValueError:
            return {}
        levels["B"] = "Proceed"
    domain_level = alg.rob2_domain if tool == "rob2" else alg.robins_domain
    domains = {}
    for d in DOMAINS[tool]:
        if d == "B":
            continue
        try:
            domains[d] = domain_level(d, answers)
        except ValueError:
            pass
    levels.update(domains)
    if len(domains) == len([d for d in DOMAINS[tool] if d != "B"]):
        levels["overall"] = (alg.rob2_overall if tool == "rob2" else alg.robins_overall)(domains)
    return levels


def accuracy_verdict(tool, domain, final, given):
    """agree, more severe or less severe than the consensus, or no judgement (the source stopped at triage, or its
    answers could not reach this judgement)."""
    if not given:
        return "no judgement"
    if given == final:
        return "agree"
    order = ACCURACY_SEVERITY["B" if domain == "B" else tool]
    return "more severe" if order.index(given) > order.index(final) else "less severe"


def accuracy_rows(final_rows, sources):
    """One row per consensus judgement, with each source's level and verdict. A domain the consensus did not judge
    (Critical at triage) is not scored, whatever a source gave for it: the source's triage row already counts."""
    rows = []
    for r in final_rows:
        key = (r["study"], r["outcome"], r["domain"])
        given = {name: levels.get(key) for name, levels in sources.items()}
        rows.append({"study": r["study"], "tool": r["tool"], "outcome": r["outcome"], "domain": r["domain"],
                     "final": r["judgement"], "given": given,
                     "verdicts": {name: accuracy_verdict(r["tool"], r["domain"], r["judgement"], level)
                                  for name, level in given.items()}})
    return rows


def _accuracy_label(domain):
    return {"B": "Triage", "overall": "Overall"}.get(domain, "Domain %s" % domain)


def _accuracy_cell(rows, name):
    agree = sum(r["verdicts"][name] == "agree" for r in rows)
    return "%d/%d (%.1f%%)" % (agree, len(rows), 100.0 * agree / len(rows)) if rows else "—"


def accuracy_text(rows, names, header):
    """accuracy.md: a summary, each source's table by tool and judgement, and every judgement a source got wrong."""
    of_tool = {tool: [r for r in rows if r["tool"] == tool] for tool, _ in ACCURACY_TOOLS}
    lines = ["# Risk of bias: reader accuracy", "", header, "", "## Summary", "",
             "| Source | RoB 2 overall | RoB 2, all judgements | ROBINS-I V2 triage | ROBINS-I V2 overall "
             "| ROBINS-I V2, all judgements |", "|---|---|---|---|---|---|"]
    for name in names:
        cells = [[r for r in of_tool["rob2"] if r["domain"] == "overall"], of_tool["rob2"],
                 [r for r in of_tool["robins"] if r["domain"] == "B"],
                 [r for r in of_tool["robins"] if r["domain"] == "overall"], of_tool["robins"]]
        lines.append("| %s | %s |" % (name, " | ".join(_accuracy_cell(c, name) for c in cells)))
    lines.append("")
    for name in names:
        lines += ["## %s" % name, ""]
        for tool, title in ACCURACY_TOOLS:
            own = of_tool[tool]
            if not own:
                continue
            lines += ["### %s" % title, "",
                      "| Judgement | Scored | Agree | % | More severe | Less severe | No judgement |",
                      "|---|---|---|---|---|---|---|"]
            order = [d for d in list(DOMAINS[tool]) + ["overall"] if any(r["domain"] == d for r in own)]
            for domain, part in [(d, [r for r in own if r["domain"] == d]) for d in order] + [("All", own)]:
                n = {v: sum(r["verdicts"][name] == v for r in part) for v in ACCURACY_VERDICTS}
                lines.append("| %s | %d | %d | %.1f | %d | %d | %d |" % (
                    "**All**" if domain == "All" else _accuracy_label(domain), len(part), n["agree"],
                    100.0 * n["agree"] / len(part), n["more severe"], n["less severe"], n["no judgement"]))
            lines.append("")
    lines += ["## Judgements any source got wrong", "",
              "| Study | Outcome | Judgement | Consensus | %s |" % " | ".join(names),
              "|---|---|---|---|%s" % ("---|" * len(names))]
    for r in rows:
        if any(r["verdicts"][name] != "agree" for name in names):
            lines.append("| %s | %s | %s | %s | %s |" % (
                r["study"], r["outcome"].replace("_", " "), _accuracy_label(r["domain"]), r["final"],
                " | ".join(r["given"][name] or "—" for name in names)))
    return "\n".join(lines) + "\n"


def write_accuracy(run_dir, prompt, folder=None, units=None):
    """accuracy.md (plan Task 6 Step 7): each reader's judgements, from the algorithms on its own stored answers, and
    Claude's draft against the consensus in judgements.csv. Makes no API call."""
    folder = Path(folder or FOLDER)
    sources = {}
    readers = extract.prompt_readers(prompt)
    for name in readers:
        levels = {}
        for unit in units if units is not None else load_units():
            result = _result(run_dir, name, unit["record_id"])
            for outcome in outcomes(unit):
                for domain, level in reader_levels(unit["tool"], answers_for(result, outcome)).items():
                    levels[(unit["study"], outcome, domain)] = level
        sources[name] = levels
    draft_name = "Claude's draft"
    sources[draft_name] = {(r["study"], r["outcome"], r["domain"]): r["judgement"] for r in _rows(folder / "draft.csv")}
    header = ("_Generated by `python3 scripts/rob.py accuracy --run %s` (prompt %s, sha256 %s). A secondary result: "
              "protocol, Reproducibility. Each reader's judgements are the tools' algorithms on its own answers, so "
              "they are the default judgements with no override; Claude's are its draft (`draft.csv`), the algorithms "
              "on the answers after it settled the readers' disagreements. Each is compared with the consensus "
              "(`judgements.csv`) for the exact level. Only judgements the consensus made are scored, so a result it "
              "stopped at triage scores triage and overall alone. No judgement: the source stopped at triage where "
              "the consensus went on, or its answers could not reach that judgement. The consensus made overrides "
              "with reasons, which no algorithm can reproduce._" % (run_dir, prompt["version"], prompt["sha256"]))
    path = folder / "accuracy.md"
    path.write_text(accuracy_text(accuracy_rows(_rows(folder / "judgements.csv"), sources),
                                  list(readers) + [draft_name], header), encoding="utf-8")
    return path


def blind_check_text(reviewer, rows):
    """The check: every judgement that is not the default for the reviewer's own answers, by study."""
    differ = [r for r in rows if r["judgement"] != r["default"]]
    results = {(r["study"], r["outcome"]) for r in rows}
    lines = ["# Risk of bias: %s's judgements and the tools' defaults" % reviewer, "",
             "Written by `rob.py import-blind` from %s's returned workbooks. Each tool's algorithm turns the answers "
             "to the signalling questions into a default judgement (RoB 2: guidance Figures 1, 2, 4, 5 and 7, and "
             "Table 1 for overall; ROBINS-I V2: part B, the domain flowcharts and the overall table on p.49). Listed "
             "below is every judgement that is not the default for %s's own answers, with the answers the algorithm "
             "read (its path). For overall, the default is the worst of %s's own domain judgements." % ((reviewer,) * 3),
             "",
             "Both tools let an assessor override a default with a reason, and judge overall worse than the worst "
             "domain when several domains have problems, so a judgement listed here can be deliberate. Where it is "
             "not, the answer or the judgement needs changing. This check uses only %s's answers and the tools, "
             "never anyone else's assessment." % reviewer, "",
             "%d results, %d judgements; not the default: %d." % (len(results), len(rows), len(differ))]
    study = None
    for r in differ:
        if r["study"] != study:
            study = r["study"]
            lines += ["", "## %s" % study, ""]
        label = "Overall" if r["domain"] == "overall" else _label(r["domain"]).replace("D", "Domain ")
        default = r["default"] or "none (%s)" % r["note"]
        lines.append("- %s, %s: judged %s; default %s. Path: %s" % (r["outcome"].replace("_", " "), label,
                                                                   r["judgement"], default, r["path"] or "-"))
    return "\n".join(lines) + "\n"


# ---- command line ----

def _cmd_export(args, prompt, readers, units, meta, started):
    waiting = awaiting_readers(args.run, units, readers)
    if waiting:
        print("awaiting readers: " + ", ".join(waiting))
    n = export(args.run, prompt, units, readers)
    print("adjudicator: %d studies queued" % n)
    screen_ta._log(args.run, meta, {"command": "export", "started": started, "queued": n, "awaiting": waiting})
    return 3 if waiting else 0


def _cmd_import(args, prompt, readers, units, meta, started):
    if not (args.model and args.session):
        raise ScreeningError("import needs --model and --session")
    summary = import_answers(args.run, prompt, units, args.model, args.session)
    print("adjudicator", summary)
    screen_ta._log(args.run, meta, {"command": "import", "model": args.model, "session": args.session,
                                    "started": started, "summary": summary})
    return 0


def _cmd_draft(args, prompt, readers, units, meta, started):
    try:
        pending = draft(args.run, prompt, units, readers, args.out)
    except DraftLocked as exc:
        print(exc)
        return 3
    print("draft: %d studies written, %d pending%s" % (len(units) - len(pending), len(pending),
                                                      (": " + ", ".join(pending)) if pending else ""))
    screen_ta._log(args.run, meta, {"command": "draft", "started": started, "pending": pending})
    return 3 if pending else 0


COMMANDS.update({"export": _cmd_export, "import": _cmd_import, "draft": _cmd_draft})


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["readers", "export", "import", "draft", "reasons", "import-form",
                                            "import-blind", "consensus", "accuracy"])
    parser.add_argument("--prompt", default=PROMPT)
    parser.add_argument("--run", help="run folder (all commands except reasons, import-form and import-blind)")
    parser.add_argument("--reader", action="append")
    parser.add_argument("--studies", help="comma-separated study ids (default: every study in results.csv)")
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--timeout", type=int, help="seconds per HTTP call (default: the reader's, else 300)")
    parser.add_argument("--model")
    parser.add_argument("--session")
    parser.add_argument("--out", help="folder for answers.csv and draft.csv (default screening/rob)")
    parser.add_argument("--xlsx", help="import-form: the returned review workbook")
    parser.add_argument("--reviewer", choices=REVIEWERS, help="import-form, import-blind: whose workbook")
    parser.add_argument("--rob2", help="import-blind: the returned RoB 2 workbook")
    parser.add_argument("--robins", help="import-blind: the returned ROBINS-I V2 workbook")
    args = parser.parse_args(argv)
    if args.command == "reasons":
        print("reasons written: %d" % write_reasons(args.out))
        return 0
    if args.command == "import-form":
        if not (args.xlsx and args.reviewer):
            raise ScreeningError("import-form needs --xlsx and --reviewer")
        print("wrote %s" % import_form(args.xlsx, args.reviewer, args.out))
        return 0
    if args.command == "import-blind":
        if not (args.reviewer and args.rob2 and args.robins):
            raise ScreeningError("import-blind needs --reviewer, --rob2 and --robins")
        print("wrote %s" % import_blind(args.reviewer, args.rob2, args.robins, args.out))
        return 0
    if args.command == "consensus":
        if not args.xlsx:
            raise ScreeningError("consensus needs --xlsx")
        print("wrote %d judgements to %s" % (import_consensus(args.xlsx, args.out),
                                             Path(args.out or FOLDER) / "judgements.csv"))
        return 0
    if not args.run:
        raise ScreeningError("%s needs --run" % args.command)
    prompt = load_prompt(args.prompt)
    if args.command == "accuracy":
        print("wrote %s" % write_accuracy(args.run, prompt, args.out))
        return 0
    readers = extract.prompt_readers(prompt)
    units = load_units(set(args.studies.split(",")) if args.studies else None)
    unknown = [r for r in args.reader or [] if r not in readers]
    if unknown:
        raise ScreeningError("prompt %s has no reader %s" % (args.prompt, ", ".join(unknown)))
    meta = extract.run_meta(args.run, prompt, units, record=args.command == "readers")
    started = screen_ta._now()
    if args.command == "readers":
        for reader in args.reader or list(readers):
            summary = run_reader(units, reader, args.run, prompt, workers=args.workers, timeout=args.timeout)
            print(reader, summary, flush=True)
            screen_ta._log(args.run, meta, {"command": "readers", "reader": reader, "started": started,
                                            "units": [u["record_id"] for u in units],
                                            "documents_without_images": {u["record_id"]: text_only_documents(u)
                                                                         for u in units if text_only_documents(u)},
                                            "timeout": args.timeout or prompt["config"]["readers"][reader].get(
                                                "timeout", 300), "summary": summary})
        return 0
    return COMMANDS[args.command](args, prompt, readers, units, meta, started)


if __name__ == "__main__":
    sys.exit(main())
