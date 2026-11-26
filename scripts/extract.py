"""Data extraction: two API readers extract each study from its text layers and page images, their answers are
compared field by field, Claude adjudicates every disputed field, and the merged record goes to SF to verify.

Plan docs/superpowers/plans/2026-10-11-extraction.md; protocol v1.1, Data collection process. A unit is a study and a
part ("curasmur.outcomes"). Prompts in screening/prompts/ex-v1/; documents from extract_docs.py. Runs reuse
screen_ta.py's resumable runner and JSONL archives; quotes are checked with screen_ft.verify_quote. The page images
and texts are committed and their sha256 recorded per unit in run.json, so every call's input is on record (RAISE).
Usage: python3 scripts/extract.py readers --run screening/runs/ex-v1 --studies curasmur [--reader sol]
"""
import argparse
import base64
import csv
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import extract_docs  # noqa: E402
import extract_schema as es  # noqa: E402
import fulltext  # noqa: E402
import screen_ft  # noqa: E402
import screen_ta  # noqa: E402
from screen_ta import ParseError, ScreeningError  # noqa: E402

ROOT = screen_ta.ROOT
PROMPT_FILES = ("reader_system.md", "rct_characteristics.md", "rct_outcomes.md", "nrs_characteristics.md",
                "nrs_outcomes.md", "adjudicator_addendum.md", "config.json", "claude_code.md")
PARTS = ("characteristics", "outcomes")
STRATA = {"rct": "randomised trial", "nrs": "non-randomised study"}
DOCUMENTS = extract_docs.FOLDER / "documents.csv"
STUDIES = extract_docs.FOLDER / "studies.csv"
COMMANDS = {}  # command name -> function(args, prompt, readers, units, meta, started); filled below main's helpers


def load_prompt(version):
    folder = screen_ta.PROMPTS / version
    raw = {name: (folder / name).read_text(encoding="utf-8") for name in PROMPT_FILES}
    digest = hashlib.sha256()
    for name in PROMPT_FILES:
        digest.update(name.encode() + b"\0" + raw[name].encode("utf-8") + b"\0")
    return {"version": version, "sha256": digest.hexdigest(), "raw": raw, "config": json.loads(raw["config.json"]),
            "schema": None}


def system_for(prompt, stratum, part):
    return prompt["raw"]["reader_system.md"] + "\n" + prompt["raw"]["%s_%s.md" % (stratum, part)]


def prompt_readers(prompt):
    readers = tuple(prompt["config"]["readers"])
    if len(readers) != 2:
        raise ScreeningError("prompt %s configures %d readers; comparison needs exactly 2"
                             % (prompt["version"], len(readers)))
    return readers


def load_units(studies=None, documents=DOCUMENTS, table=STUDIES):
    rows = {r["study"]: r for r in csv.DictReader(open(table, encoding="utf-8"))}
    unknown = sorted(set(studies or ()) - set(rows))
    if unknown:
        raise ScreeningError("not in the extraction set: " + ", ".join(unknown))
    docs = {}
    for doc in csv.DictReader(open(documents, encoding="utf-8")):
        if doc["use"] == "extraction":
            docs.setdefault(doc["study"], []).append(doc)
    units = []
    for study, row in rows.items():
        if studies and study not in studies:
            continue
        if row["stratum"] not in STRATA:
            raise ScreeningError("study %s has stratum %r; expected one of %s"
                                 % (study, row["stratum"], ", ".join(STRATA)))
        if not docs.get(study):
            raise ScreeningError("study %s has no documents with use == extraction" % study)
        units += [{"record_id": "%s.%s" % (study, part), "study": study, "stratum": row["stratum"], "part": part,
                   "docs": docs[study]} for part in PARTS]
    return units


def user_content(unit, root=None):
    """Content parts: the document list, each document's text layer, then every page image of each PDF."""
    root = Path(root or ROOT)
    head = ["Study: %s (%s)" % (unit["study"], STRATA[unit["stratum"]]), "Part: " + unit["part"], "",
            "Documents (cite them by label):"]
    for doc in unit["docs"]:
        pages = int(doc["pages"])
        head.append("- %s: %s (%s; %d page%s%s)" % (doc["label"], doc["file"], doc["kind"], pages,
                                                    "" if pages == 1 else "s",
                                                    ", with page images" if int(doc["images"] or 0) else ""))
    parts = [{"type": "text", "text": "\n".join(head)}]
    for doc in unit["docs"]:
        text = (root / doc["text_path"]).read_text(encoding="utf-8")
        parts.append({"type": "text", "text": "\n##### %s: text layer #####\n%s" % (doc["label"], text)})
    for doc in unit["docs"]:
        if not doc["images_dir"]:
            continue
        for n, path in enumerate(extract_docs.page_images(root / doc["images_dir"]), 1):
            parts.append({"type": "text", "text": "%s page %d (image):" % (doc["label"], n)})
            parts.append({"type": "image_url", "image_url": {
                "url": "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode("ascii")}})
    return parts


def _inputs(unit):
    return {doc["label"]: {"file": doc["file"], "text_sha256": doc["text_sha256"],
                           "images_sha256": doc["images_sha256"]} for doc in unit["docs"]}


def run_meta(run_dir, prompt, units, record=True):
    """Create or check run.json: the prompt must not change, a unit already in the run must keep the same inputs
    (text and image sha256), and new units join only when record is true (the readers command, which sends them);
    the other commands check without recording, so a unit's documents may still change before it is read."""
    path = Path(run_dir) / "run.json"
    current = {unit["record_id"]: _inputs(unit) for unit in units}
    if path.exists():
        meta = json.loads(path.read_text(encoding="utf-8"))
        if meta["prompt_sha256"] != prompt["sha256"]:
            raise ScreeningError("run %s was started with prompt %s; start a new run for a changed prompt"
                                 % (run_dir, meta["prompt_version"]))
        changed = sorted(rid for rid, inputs in current.items() if rid in meta["inputs"] and meta["inputs"][rid] != inputs)
        if changed:
            raise ScreeningError("inputs changed for units already in run %s: %s" % (run_dir, ", ".join(changed)))
        if not record:
            return meta
        for rid, inputs in current.items():
            meta["inputs"].setdefault(rid, inputs)
    else:
        Path(run_dir).mkdir(parents=True, exist_ok=True)
        meta = {"prompt_version": prompt["version"], "prompt_sha256": prompt["sha256"], "config": prompt["config"],
                "inputs": current if record else {}, "git_commit": screen_ta._git_commit(),
                "created": screen_ta._now(), "invocations": []}
    path.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return meta


def run_reader(units, reader, run_dir, prompt, workers=2, send=None, timeout=None):
    """One screen_ta.run_calls per stratum and part (each has its own system prompt and parser)."""
    spec = dict(prompt["config"]["readers"][reader])
    if timeout:
        spec["timeout"] = timeout
    total = {"skipped_done": 0, "attempted": 0, "ok": 0, "failed": 0}
    for stratum in STRATA:
        for part in PARTS:
            group = [u for u in units if (u["stratum"], u["part"]) == (stratum, part)]
            if group:
                summary = screen_ta.run_calls(group, reader, spec, system_for(prompt, stratum, part),
                                              lambda unit: user_content(unit, ROOT), run_dir, prompt,
                                              workers=workers, send=send, parse=es.parser(stratum, part))
                for key in total:
                    total[key] += summary[key]
    return total


# ---- comparison ----

def doc_pages(unit, root=None):
    root = Path(root or ROOT)
    return {doc["label"]: fulltext.split_pages((root / doc["text_path"]).read_text(encoding="utf-8"))
            for doc in unit["docs"]}


def check_leaf(leaf, pages):
    if leaf["value"] is None or leaf["where"] in ("none", "figure") or leaf["value"] == "not_reported":
        return "n/a"
    if leaf["doc"] not in pages:
        return "bad_doc"
    return screen_ft.verify_quote(leaf["quote"], leaf["page"], pages[leaf["doc"]])


def same(x, y, t):
    if x is None or y is None:
        return x is None and y is None
    if t[0] == "text":
        return screen_ft.normalise(x) == screen_ft.normalise(y)
    if t[0] == "num":
        return abs(x - y) < 1e-9
    return x == y


def supported(leaf, check):
    return leaf["value"] is None or leaf["where"] in ("figure", "none") or check in screen_ft.FOUND


def compare_unit(unit, a, b, pages):
    """Rows over both readers' paths (a or b None: no valid answer, so every path is disputed). agree: same value,
    and a value from text or a table has at least one quote found; unsupported: same value, no quote found;
    disagree: anything else. Two nulls agree."""
    fa, fb = (a or {}).get("fields", {}), (b or {}).get("fields", {})
    rows = {}
    for path in sorted(set(fa) | set(fb)):
        t = es.leaf_type(unit["stratum"], unit["part"], path)
        la, lb = fa.get(path, dict(es.NULL)), fb.get(path, dict(es.NULL))
        ca, cb = check_leaf(la, pages), check_leaf(lb, pages)
        if a is None or b is None or not same(la["value"], lb["value"], t):
            status = "disagree"
        elif supported(la, ca) or supported(lb, cb):
            status = "agree"
        else:
            status = "unsupported"
        rows[path] = {"type": t, "a": la, "b": lb, "check_a": ca, "check_b": cb, "status": status}
    return rows


def _result(run_dir, name, rid):
    return (screen_ta.load_results(run_dir, name).get(rid) or {}).get("result")


def unit_rows(run_dir, unit, readers, root=None):
    return compare_unit(unit, _result(run_dir, readers[0], unit["record_id"]),
                        _result(run_dir, readers[1], unit["record_id"]), doc_pages(unit, root))


# ---- Claude adjudication ----

def _leaf_text(leaf, check):
    if leaf["value"] is None:
        return "not reported"
    return '%s (%s p.%s, %s) [%s] "%s"' % (es.fmt(leaf["value"]), leaf["doc"], leaf["page"], leaf["where"], check,
                                           leaf["quote"])


def queue_message(unit, rows, notes=("", "")):
    """The disputed fields with both answers, then each reader's notes (A, B: no model names), when given."""
    out = ["Study: %s (%s); part: %s" % (unit["study"], STRATA[unit["stratum"]], unit["part"]), "",
           "Disputed fields, with Reader A's and Reader B's answers (each quote with its automatic check):"]
    for path, row in rows.items():
        if row["status"] != "agree":
            out += ["- %s [%s; %s]" % (path, es._type_text(row["type"]), row["status"]),
                    "  A: " + _leaf_text(row["a"], row["check_a"]), "  B: " + _leaf_text(row["b"], row["check_b"])]
    for name, note in zip("AB", notes):
        if note:
            out += ["", "Reader %s notes:" % name, note]
    return "\n".join(out)


def _done(run_dir):
    return {rid for rid, line in screen_ta.load_results(run_dir, "adjudicator").items() if line["result"]}


def awaiting_readers(run_dir, units, readers):
    """record_ids (in unit order) for which either reader has no valid result."""
    return [u["record_id"] for u in units
            if any(_result(run_dir, r, u["record_id"]) is None for r in readers[:2])]


def export(run_dir, prompt, units, readers, root=None):
    """Write <run>/adjudicator-queue/<unit>.jsonl for every unit with a disputed field and no valid adjudication."""
    root = Path(root or ROOT)
    folder = Path(run_dir) / "adjudicator-queue"
    folder.mkdir(parents=True, exist_ok=True)
    done, n = _done(run_dir), 0
    waiting = set(awaiting_readers(run_dir, units, readers))
    for unit in units:
        if unit["record_id"] in waiting:
            continue
        rows = unit_rows(run_dir, unit, readers, root)
        paths = [p for p, row in rows.items() if row["status"] != "agree"]
        if unit["record_id"] in done or not paths:
            continue
        docs = [{"label": d["label"], "file": d["file"], "text_path": str(root / d["text_path"]),
                 "pdf_path": str(fulltext.PAPERS / d["file"]),
                 "images_dir": str(root / d["images_dir"]) if d["images_dir"] else ""} for d in unit["docs"]]
        notes = [(_result(run_dir, name, unit["record_id"]) or {}).get("notes") or "" for name in readers[:2]]
        item = {"record_id": unit["record_id"], "prompt_version": prompt["version"], "prompt_sha256": prompt["sha256"],
                "stratum": unit["stratum"], "part": unit["part"], "paths": paths, "docs": docs,
                "user": queue_message(unit, rows, notes)}
        (folder / (unit["record_id"] + ".jsonl")).write_text(json.dumps(item, ensure_ascii=False) + "\n",
                                                             encoding="utf-8")
        n += 1
    return n


def adjudication(answer, item, unit):
    if not isinstance(answer, dict) or not isinstance(answer.get("fields"), dict):
        raise ParseError("answer must have a fields object")
    fields = {}
    for path, raw in answer["fields"].items():
        if path not in item["paths"]:
            raise ParseError("%s was not a disputed field" % path)
        fields[path] = es.leaf(raw, es.leaf_type(unit["stratum"], unit["part"], path), path)
    missing = [p for p in item["paths"] if p not in fields]
    if missing:
        raise ParseError("no answer for %d field(s), e.g. %s" % (len(missing), missing[0]))
    return {"fields": fields}


def import_answers(run_dir, prompt, units, model, session, root=None):
    queue = {item["record_id"]: item for item in screen_ta._jsonl(Path(run_dir) / "adjudicator-queue")}
    stale = [rid for rid, item in queue.items() if item["prompt_sha256"] != prompt["sha256"]]
    if stale:
        raise ScreeningError("queue exported under a different prompt (e.g. %s): export again" % stale[0])
    by_id = {unit["record_id"]: unit for unit in units}
    done = _done(run_dir)
    writer = screen_ta.ChunkWriter(Path(run_dir) / "adjudicator")
    counts = {"imported": 0, "invalid": 0, "skipped_done": 0}
    for item in screen_ta._jsonl(Path(run_dir) / "adjudicator-answers"):
        rid = item.get("record_id")
        if rid in done:
            counts["skipped_done"] += 1
            continue
        if rid not in queue or rid not in by_id:
            raise ScreeningError("answer for %s, which is not in the adjudicator queue" % rid)
        line = {"record_id": rid, "reader": "adjudicator", "prompt_version": prompt["version"],
                "prompt_sha256": prompt["sha256"],
                "call": {"provider": "claude-code", "model": model, "session": session, "timestamp": screen_ta._now(),
                         "response": {"text": json.dumps(item.get("answer"), ensure_ascii=False)}},
                "result": None, "verification": None, "parse_error": None, "error": None}
        try:
            line["result"] = adjudication(item.get("answer"), queue[rid], by_id[rid])
            pages = doc_pages(by_id[rid], root)
            line["verification"] = {p: check_leaf(lf, pages) for p, lf in line["result"]["fields"].items()}
            counts["imported"] += 1
            done.add(rid)
        except ParseError as exc:
            line["parse_error"] = str(exc)
            counts["invalid"] += 1
        writer.write(line)
    counts["still_missing"] = sum(1 for rid in queue if rid not in done)
    return counts


def _cmd_export(args, prompt, readers, units, meta, started):
    waiting = awaiting_readers(args.run, units, readers)
    if waiting:
        print("awaiting readers: " + ", ".join(waiting))
    n = export(args.run, prompt, units, readers)
    print("adjudicator: %d units queued" % n)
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


COMMANDS.update({"export": _cmd_export, "import": _cmd_import})


# ---- final records ----

EXTRACTED_FIELDS = ["study", "stratum", "part", "path", "type", "value", "doc", "file", "page", "where", "quote",
                    "source", "reader_a", "reader_b"]
ARM_ALIASES = extract_docs.FOLDER / "arm_aliases.csv"


def load_aliases(path=ARM_ALIASES):
    """{(study, alias): arm} from arm_aliases.csv (study, alias, arm, basis; FGZ approves each row). The file is
    optional; keys are normalised with arm_key."""
    path = Path(path)
    if not path.exists():
        return {}
    out = {}
    with open(path, newline="", encoding="utf-8") as fh:
        for n, row in enumerate(csv.DictReader(fh), 2):
            if not all((row.get(k) or "").strip() for k in ("study", "alias", "arm", "basis")):
                raise ScreeningError("%s row %d: study, alias, arm and basis are all needed" % (path, n))
            key = (row["study"].strip(), es.arm_key(row["alias"]))
            if key in out:
                raise ScreeningError("%s row %d: alias %s repeated for %s" % (path, n, key[1], key[0]))
            out[key] = es.arm_key(row["arm"])
    return out


def align_outcome_arms(fields, study, aliases=None):
    """RCT, both parts merged: an outcome arm key (under outcomes/*/itt or per_protocol) that is not an arms/ key is
    renamed to the arms/ key of the same agent when the agent has exactly one key among the arms and one among the
    outcome keys (the gate's align_arms rule), else as arm_aliases.csv says. Returns (fields, {old: new}, pending):
    a key still not among the arms, or a rename onto a field already present, is pending."""
    arms = {path.split("/")[1] for path in fields if path.startswith("arms/")}
    prefixes = {path: es.arm_prefix("rct", "outcomes", path) for path in fields if path.startswith("outcomes/")}
    keys = {prefix.rsplit("/", 1)[1] for prefix in prefixes.values() if prefix}
    renames, pending = {}, []
    for key in sorted(keys - arms):
        agent = key.split("_")[0]
        mine = [a for a in arms if a.split("_")[0] == agent]
        theirs = [k for k in keys if k.split("_")[0] == agent]
        target = mine[0] if len(mine) == 1 and len(theirs) == 1 else (aliases or {}).get((study, key))
        if target in arms:
            renames[key] = target
        else:
            pending.append("outcome arm key %s not among arms" % key)
    out, clashes = {}, set()
    for path, leaf in fields.items():
        prefix = prefixes.get(path)
        key = prefix.rsplit("/", 1)[1] if prefix else None
        new = prefix[:-len(key)] + renames[key] + path[len(prefix):] if key in renames else path
        if new != path and (new in fields or new in out):
            clashes.add(key)
            new = path
        out[new] = leaf
    pending += ["outcome arm key %s: %s already has fields there" % (key, renames[key]) for key in sorted(clashes)]
    return out, renames, pending


def merge(rows, adjudicated):
    """Agreed fields come from the readers (the one whose quote was found); the rest from the adjudicator.
    Returns ({path: leaf with source}, [paths still pending])."""
    fields, pending = {}, []
    for path, row in rows.items():
        if row["status"] == "agree":
            chosen = row["a"] if supported(row["a"], row["check_a"]) else row["b"]
            fields[path] = dict(chosen, source="readers")
        elif adjudicated and path in adjudicated["fields"]:
            fields[path] = dict(adjudicated["fields"][path], source="adjudicator")
        else:
            pending.append(path)
    return fields, pending


def drop_empty_arms(fields, stratum):
    """Remove arm entries whose every field is null (a key only one reader used, nulled at adjudication)."""
    values = {}
    for path, leaf in fields.items():
        prefix = es.arm_prefix(stratum, es.part_of(path), path)
        if prefix:
            values.setdefault(prefix, []).append(leaf["value"])
    empty = {prefix for prefix, vals in values.items() if all(v is None for v in vals)}
    return {path: leaf for path, leaf in fields.items() if es.arm_prefix(stratum, es.part_of(path), path) not in empty}


def final_study(run_dir, study_units, readers, root=None, aliases=None):
    """The merged record of one study. For an RCT whose characteristics are merged, outcome arm keys are aligned
    with the arms/ keys (align_outcome_arms; aliases from load_aliases)."""
    adjudications = screen_ta.load_results(run_dir, "adjudicator")
    out = {"study": study_units[0]["study"], "stratum": study_units[0]["stratum"], "fields": {}, "pending": [],
           "notes": {}, "dropped": {}, "arm_renames": {}}
    waiting = set(awaiting_readers(run_dir, study_units, readers))
    for unit in study_units:
        if unit["record_id"] in waiting:
            out["pending"].append("%s: awaiting readers" % unit["record_id"])
            continue
        rows = unit_rows(run_dir, unit, readers, root)
        fields, pending = merge(rows, (adjudications.get(unit["record_id"]) or {}).get("result"))
        for path, leaf in fields.items():
            leaf.update(reader_a=es.fmt(rows[path]["a"]["value"]), reader_b=es.fmt(rows[path]["b"]["value"]))
        out["fields"].update(fields)
        out["pending"] += pending
        for name in readers:
            note = (_result(run_dir, name, unit["record_id"]) or {}).get("notes")
            if note:
                out["notes"]["%s %s" % (name, unit["part"])] = note
    kept = drop_empty_arms(out["fields"], out["stratum"])
    out["dropped"] = {path: leaf for path, leaf in out["fields"].items()
                      if path not in kept and leaf["source"] == "adjudicator"}
    out["fields"] = kept
    if out["stratum"] == "rct" and any(u["part"] == "characteristics" and u["record_id"] not in waiting
                                       for u in study_units):
        out["fields"], out["arm_renames"], pending = align_outcome_arms(kept, out["study"], aliases)
        out["pending"] += pending
    return out


def write_final(run_dir, prompt, units, readers, out=None, root=None, aliases=ARM_ALIASES):
    """final/<study>.json for every study without pending fields, and extracted.csv: one row per field with a value,
    every outcome's status row (not_reported included) and every field Claude adjudicated (a null among them is a
    value a reader gave that Claude found not reported), so SF sees all of them. A study that still has pending
    fields keeps its earlier rows in extracted.csv, if any. aliases: the arm_aliases.csv FGZ approved (optional)."""
    out = Path(out or extract_docs.FOLDER)
    (out / "final").mkdir(parents=True, exist_ok=True)
    by_study = {}
    for unit in units:
        by_study.setdefault(unit["study"], []).append(unit)
    rows, summary, aliases = [], [], load_aliases(aliases)
    for study, study_units in by_study.items():
        record = final_study(run_dir, study_units, readers, root, aliases)
        summary.append({"study": study, "fields": len(record["fields"]), "pending": len(record["pending"])})
        if record["pending"]:
            continue
        record.update(prompt_version=prompt["version"], run=str(run_dir), readers=list(readers))
        files = {d["label"]: d["file"] for d in study_units[0]["docs"]}
        (out / "final" / (study + ".json")).write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n",
                                                       encoding="utf-8")
        shown = [(p, l) for p, l in sorted(record["fields"].items())
                 if not (l["value"] is None and not p.endswith("/status") and l["source"] != "adjudicator")]
        shown += sorted(record["dropped"].items())
        for path, leaf in shown:
            t = es.leaf_type(record["stratum"], es.part_of(path), path)
            rows.append({"study": study, "stratum": record["stratum"], "part": es.part_of(path), "path": path,
                         "type": es._type_text(t), "value": es.fmt(leaf["value"]), "doc": leaf["doc"],
                         "file": files.get(leaf["doc"], ""), "page": leaf["page"] or "", "where": leaf["where"],
                         "quote": leaf["quote"], "source": leaf["source"], "reader_a": leaf["reader_a"],
                         "reader_b": leaf["reader_b"]})
    path = out / "extracted.csv"
    kept = []
    if path.exists():
        with open(path, newline="", encoding="utf-8") as fh:
            kept = list(csv.DictReader(fh))
    written = {r["study"] for r in rows}
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=EXTRACTED_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows([r for r in kept if r["study"] not in written] + rows)
    return summary


def _cmd_final(args, prompt, readers, units, meta, started):
    summary = write_final(args.run, prompt, units, readers)
    for row in summary:
        print("%(study)s: %(fields)d fields, %(pending)d pending" % row)
    return 3 if any(row["pending"] for row in summary) else 0


COMMANDS["final"] = _cmd_final


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["readers", "export", "import", "final"])
    parser.add_argument("--prompt", default="ex-v2")
    parser.add_argument("--run", required=True)
    parser.add_argument("--reader", action="append")
    parser.add_argument("--studies", help="comma-separated study ids (default: every study in studies.csv)")
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--timeout", type=int, help="seconds per HTTP call (default 300)")
    parser.add_argument("--model")
    parser.add_argument("--session")
    args = parser.parse_args(argv)
    prompt = load_prompt(args.prompt)
    readers = prompt_readers(prompt)
    units = load_units(set(args.studies.split(",")) if args.studies else None)
    unknown = [r for r in args.reader or [] if r not in readers]
    if unknown:
        raise ScreeningError("prompt %s has no reader %s" % (args.prompt, ", ".join(unknown)))
    meta = run_meta(args.run, prompt, units, record=args.command == "readers")
    started = screen_ta._now()
    if args.command == "readers":
        for reader in args.reader or list(readers):
            summary = run_reader(units, reader, args.run, prompt, workers=args.workers, timeout=args.timeout)
            print(reader, summary, flush=True)
            screen_ta._log(args.run, meta, {"command": "readers", "reader": reader, "started": started,
                                            "units": [u["record_id"] for u in units],
                                            "timeout": args.timeout or 300, "summary": summary})
        return 0
    return COMMANDS[args.command](args, prompt, readers, units, meta, started)


if __name__ == "__main__":
    sys.exit(main())
