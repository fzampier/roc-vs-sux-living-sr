"""Full-text eligibility: two API readers complete a quoted checklist, quotes are verified, Claude adjudicates.

Plan docs/superpowers/plans/2026-10-06-fulltext-eligibility.md; spec §7.2 step 2. Prompts in screening/prompts/ft-v1/
(criteria from protocol v1.1 Tables 1-3). Readers get the report texts built by fulltext.py; runs reuse screen_ta.py's
resumable runner and JSONL archives. Every quote is checked against the text (`verify_quote`), so a paraphrased or
invented quote is caught before routing. Claude's adjudication runs in Claude Code (ft-v1/claude_code.md).
Usage: python3 scripts/screen_ft.py readers --run screening/runs/ft-v1 --reader glm [--ids PM21846380]
"""
import argparse
import difflib
import json
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fulltext  # noqa: E402
import screen_ta  # noqa: E402
from screen_ta import ParseError  # noqa: E402

ROOT = screen_ta.ROOT
CRITERIA = ("report_type", "design", "population_setting", "comparison", "outcomes")
ENUMS = {"report_kind": ("article", "preprint", "registry_record", "conference_abstract", "protocol", "other"),
         "stratum": ("rct", "nrs", "none"), "decision": ("include", "exclude", "unsure"),
         "fails": CRITERIA + ("none",)}
STATUS = ("met", "not_met", "unclear")
FLAGS = ("emergency_surgery", "sugammadex_arm", "default_policy")
QUOTE_CHARS = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "‐": "-",
                             "‑": "-", "‒": "-", "–": "-", "—": "-", "−": "-"})
ELLIPSIS = re.compile(r"\.\s*\.\s*\.|…")


# ---- answers ----

def _page(value):
    if isinstance(value, bool):
        raise ParseError("page must be a number, got %r" % (value,))
    if isinstance(value, str) and value.strip().isdigit():
        value = int(value.strip())
    if not isinstance(value, int) or value < 1:
        raise ParseError("page must be a positive integer, got %r" % (value,))
    return value


def expected_decision(criteria):
    """(decision, fails) implied by the rows: exclude on the first not_met, include if all met, else unsure."""
    for key in CRITERIA:
        if criteria[key]["status"] == "not_met":
            return "exclude", key
    if all(criteria[key]["status"] == "met" for key in CRITERIA):
        return "include", "none"
    return "unsure", "none"


def _validate(obj):
    out = {}
    for key, allowed in ENUMS.items():
        if obj.get(key) not in allowed:
            raise ParseError("%s must be one of %s, got %r" % (key, "/".join(allowed), obj.get(key)))
        out[key] = obj[key]
    rows = obj.get("criteria")
    if not isinstance(rows, dict) or set(CRITERIA) - set(rows):
        raise ParseError("criteria must have %s" % ", ".join(CRITERIA))
    out["criteria"] = {}
    for key in CRITERIA:
        row = rows[key]
        if not isinstance(row, dict) or row.get("status") not in STATUS:
            raise ParseError("criteria.%s.status must be one of %s" % (key, "/".join(STATUS)))
        quote = row.get("quote") or ""
        if not isinstance(quote, str):
            raise ParseError("criteria.%s.quote must be text" % key)
        quote = quote.strip()
        rct_outcomes = key == "outcomes" and out["stratum"] == "rct" and row["status"] == "met"
        if not quote and row["status"] != "unclear" and not rct_outcomes:
            raise ParseError("criteria.%s is %s but has no quote" % (key, row["status"]))
        out["criteria"][key] = {"status": row["status"], "quote": quote,
                                "page": _page(row.get("page")) if quote else None}
    for key in FLAGS:
        if not isinstance(obj.get(key), bool):
            raise ParseError("%s must be true or false, got %r" % (key, obj.get(key)))
        out[key] = obj[key]
    ids = obj.get("trial_ids")
    if not isinstance(ids, list) or not all(isinstance(i, str) for i in ids):
        raise ParseError("trial_ids must be a list of strings")
    out["trial_ids"] = [i.strip() for i in ids if i.strip()]
    if not isinstance(obj.get("reason"), str) or not obj["reason"].strip():
        raise ParseError("reason missing")
    out["reason"] = obj["reason"].strip()
    out["consistent"] = is_consistent(out)
    return out


def is_consistent(answer):
    """The decision follows from the rows, and two protocol rules hold: outcomes are not a criterion for randomised
    trials (Table 2), and an included study has a stratum. Recomputed at routing, never read from an archive."""
    if (answer["decision"], answer["fails"]) != expected_decision(answer["criteria"]):
        return False
    if answer["stratum"] == "rct" and answer["fails"] == "outcomes":
        return False
    return not (answer["decision"] == "include" and answer["stratum"] == "none")


def parse_ft(text):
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
                    return _validate(obj)
                except ParseError as exc:
                    problem = str(exc)
                break
    raise ParseError(problem)


# ---- quote verification ----

def normalise(text):
    """Letters and digits only, after NFKC (ligatures), lower case and ASCII quotes and dashes."""
    text = unicodedata.normalize("NFKC", text or "").lower().translate(QUOTE_CHARS)
    return re.sub(r"[\W_]+", "", text)


def words(text):
    """Word tokens after the same normalisation, with line-break hyphenation joined."""
    text = unicodedata.normalize("NFKC", text or "").lower().translate(QUOTE_CHARS)
    return [w for w in re.split(r"[\W_]+", re.sub(r"-\s*\n\s*", "", text)) if w]


def near_match(quote, text):
    """At least 90% of the quote's words, in order, within a span at most 1.5 times the quote plus 20 words: survives
    running headers, column fragments and dropped ligatures inside a quote, not paraphrase."""
    q = words(quote)
    if len(q) < 4:
        return False
    w = words(text)
    blocks = [b for b in difflib.SequenceMatcher(None, q, w, autojunk=False).get_matching_blocks() if b.size]
    if not blocks:
        return False
    matched = sum(b.size for b in blocks)
    span = blocks[-1].b + blocks[-1].size - blocks[0].b
    return matched >= 0.9 * len(q) and span <= 1.5 * len(q) + 20


def verify_quote(quote, page, pages):
    """verified (exact, cited page or a neighbour), wrong_page (exact, elsewhere in the text), near (word-level match
    only: it can hide a changed word, so it does not count as found for routing), not_found, or no_quote."""
    if not (quote or "").strip():
        return "no_quote"
    segments = [s for s in (normalise(part) for part in ELLIPSIS.split(quote)) if len(s) >= 4]
    if not segments:
        return "not_found"
    flat = [normalise(p) for p in pages]
    if isinstance(page, int) and 1 <= page <= len(pages):
        window = "".join(flat[max(0, page - 2):page + 1])
        if all(s in window for s in segments):
            return "verified"
        window_text = "\n".join(pages[max(0, page - 2):page + 1])
        if all(near_match(part, window_text) or len(normalise(part)) < 4 for part in ELLIPSIS.split(quote)):
            return "near"
    whole = "".join(flat)
    if all(s in whole for s in segments):
        return "wrong_page"
    whole_text = "\n".join(pages)
    if all(near_match(part, whole_text) or len(normalise(part)) < 4 for part in ELLIPSIS.split(quote)):
        return "near"
    return "not_found"


def verify(answer, pages):
    return {key: verify_quote(answer["criteria"][key]["quote"], answer["criteria"][key]["page"], pages)
            for key in CRITERIA}


# ---- reports and reader runs ----

def user_message(report, text):
    return "\n".join(["Report: " + report["record_id"],
                      "Kind (from the retrieval sheet): " + report.get("kind", ""),
                      "Title: " + report.get("title", ""),
                      "First author: %s; year: %s" % (report.get("first_author", ""), report.get("year", "")),
                      "", 'Full text (pages are marked "=== Page N ==="):', "", text])


def load_reports(ids=None, manifest=None, retrieval=fulltext.RETRIEVAL):
    import csv
    meta = {r["record_id"]: r for r in csv.DictReader(open(retrieval, encoding="utf-8"))}
    rows = manifest if manifest is not None else fulltext.load_manifest()
    reports = []
    for m in rows:
        if ids and m["record_id"] not in ids:
            continue
        r = meta[m["record_id"]]
        reports.append({"record_id": m["record_id"], "kind": m["kind"], "file": m["file"], "title": r["title"],
                        "year": r["year"], "first_author": r["first_author"], "study_group": r["study_group"]})
    if ids and len(reports) != len(set(ids)):
        missing = sorted(set(ids) - {r["record_id"] for r in reports})
        raise screen_ta.ScreeningError("not in the text manifest: " + ", ".join(missing))
    return reports


def run_reader(reports, reader, run_dir, prompt, texts=fulltext.TEXTS, workers=4, send=None, timeout=None):
    """timeout (seconds per HTTP call) is a run setting, not part of the prompt, so it does not change its hash."""
    spec = dict(prompt["config"]["readers"][reader])
    if timeout:
        spec["timeout"] = timeout

    def user_fn(report):
        return user_message(report, fulltext.read_text(report["record_id"], texts))

    return screen_ta.run_calls(reports, reader, spec, prompt["reader_system"], user_fn, run_dir, prompt,
                               workers=workers, send=send, parse=parse_ft)


# ---- routing and Claude adjudication ----

READERS = ("glm", "deepseek")  # ft-v1; a run takes its reader pair, in order, from the prompt's config.json


def prompt_readers(prompt):
    readers = tuple(prompt["config"]["readers"])
    if len(readers) != 2:
        raise screen_ta.ScreeningError("prompt %s configures %d readers; routing needs exactly 2"
                                       % (prompt["version"], len(readers)))
    return readers
FOUND = ("verified", "wrong_page")


def _bearing(answer):
    """Rows the decision rests on: every row for include, the failing row for exclude."""
    return list(CRITERIA) if answer["decision"] == "include" else [answer["fails"]]


def _supported(answer, checks):
    for key in _bearing(answer):
        rct_outcomes = key == "outcomes" and answer["stratum"] == "rct" and not answer["criteria"][key]["quote"]
        if not rct_outcomes and checks.get(key) not in FOUND:
            return False
    return True


def route_ft(a, b, va, vb):
    """agree: same decision, stratum and fails (and flags, for an include), both consistent, and the deciding quotes
    found exactly in the text."""
    if not (a and b) or not (is_consistent(a) and is_consistent(b)):
        return "adjudicate"
    if (a["decision"], a["stratum"], a["fails"]) != (b["decision"], b["stratum"], b["fails"]):
        return "adjudicate"
    if a["decision"] == "include" and any(a[key] != b[key] for key in FLAGS):
        return "adjudicate"
    if a["decision"] == "unsure" or not (_supported(a, va) and _supported(b, vb)):
        return "adjudicate"
    return "agree"


def _pages(record_id, texts):
    return fulltext.split_pages(fulltext.read_text(record_id, texts))


def reader_answers(run_dir, reports, texts=fulltext.TEXTS, readers=READERS):
    """{record_id: {reader: (result or None, verification or None)}}."""
    results = {name: screen_ta.load_results(run_dir, name) for name in readers}
    out = {}
    for report in reports:
        rid = report["record_id"]
        pages = _pages(rid, texts)
        out[rid] = {}
        for name in readers:
            result = (results[name].get(rid) or {}).get("result")
            out[rid][name] = (result, verify(result, pages) if result else None)
    return out


def _answer_lines(label, result, checks):
    if not result:
        return ["Reader %s: no valid answer" % label]
    lines = ["Reader %s: %s (stratum: %s; fails: %s). Reason: %s"
             % (label, result["decision"], result["stratum"], result["fails"], result["reason"])]
    for key in CRITERIA:
        row = result["criteria"][key]
        lines.append("  %s: %s, page %s [%s] \"%s\"" % (key, row["status"], row["page"], checks[key], row["quote"]))
    flags = [key for key in FLAGS if result[key]]
    lines.append("  flags: %s; trial ids: %s" % (", ".join(flags) or "none", ", ".join(result["trial_ids"]) or "none"))
    return lines


def adjudicator_message(report, answers, readers=READERS):
    out = ["Report: " + report["record_id"], "Kind (from the retrieval sheet): " + report.get("kind", ""),
           "Title: " + report.get("title", ""),
           "First author: %s; year: %s" % (report.get("first_author", ""), report.get("year", "")), "",
           "Reader answers (each quote with its automatic check against the text):"]
    for label, name in zip("AB", readers):
        out += _answer_lines(label, *answers[name])
    return "\n".join(out)


def export_ft(run_dir, prompt, reports, texts=fulltext.TEXTS, papers=fulltext.PAPERS, readers=READERS):
    """Queue every routed report without a valid adjudication: <run>/adjudicator-queue/0000.jsonl."""
    done = {rid for rid, line in screen_ta.load_results(run_dir, "adjudicator").items() if line["result"]}
    answers = reader_answers(run_dir, reports, texts, readers)
    folder = Path(run_dir) / "adjudicator-queue"
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.jsonl"):
        old.unlink()
    n = 0
    with open(folder / "0000.jsonl", "w", encoding="utf-8") as fh:
        for report in reports:
            rid = report["record_id"]
            pair = answers[rid]
            way = route_ft(pair[readers[0]][0], pair[readers[1]][0], pair[readers[0]][1], pair[readers[1]][1])
            if rid in done or way != "adjudicate":
                continue
            fh.write(json.dumps({"record_id": rid, "prompt_version": prompt["version"],
                                 "prompt_sha256": prompt["sha256"],
                                 "text_path": str(Path(texts) / (fulltext.safe_name(rid) + ".txt")),
                                 "pdf_path": str(Path(papers) / report["file"]),
                                 "user": adjudicator_message(report, pair, readers)}, ensure_ascii=False) + "\n")
            n += 1
    return n


def import_ft(run_dir, prompt, model, session, texts=fulltext.TEXTS):
    """Validate Claude Code answers in <run>/adjudicator-answers/, verify their quotes, archive in adjudicator/."""
    queue = {item["record_id"]: item for item in screen_ta._jsonl(Path(run_dir) / "adjudicator-queue")}
    stale = [rid for rid, item in queue.items() if item["prompt_sha256"] != prompt["sha256"]]
    if stale:
        raise screen_ta.ScreeningError("queue exported under a different prompt (e.g. %s): export again" % stale[0])
    done = {rid for rid, line in screen_ta.load_results(run_dir, "adjudicator").items() if line["result"]}
    writer = screen_ta.ChunkWriter(Path(run_dir) / "adjudicator")
    counts = {"imported": 0, "invalid": 0, "skipped_done": 0}
    for item in screen_ta._jsonl(Path(run_dir) / "adjudicator-answers"):
        rid = item.get("record_id")
        if rid in done:
            counts["skipped_done"] += 1
            continue
        if rid not in queue:
            raise screen_ta.ScreeningError("answer for %s, which is not in the adjudicator queue" % rid)
        raw = item.get("answer")
        text = raw if isinstance(raw, str) else json.dumps(raw, ensure_ascii=False)
        line = {"record_id": rid, "reader": "adjudicator", "prompt_version": prompt["version"],
                "prompt_sha256": prompt["sha256"],
                "call": {"provider": "claude-code", "model": model, "session": session,
                         "timestamp": screen_ta._now(), "response": {"text": text}},
                "result": None, "verification": None, "parse_error": None, "error": None}
        try:
            line["result"] = parse_ft(text)
            line["verification"] = verify(line["result"], _pages(rid, texts))
            counts["imported"] += 1
            done.add(rid)
        except ParseError as exc:
            line["parse_error"] = str(exc)
            counts["invalid"] += 1
        writer.write(line)
    counts["still_missing"] = sum(1 for rid in queue if rid not in done)
    return counts


# ---- decisions ----

DECISION_FIELDS = ["record_id", "study_group", "first_author", "year", "kind", "file", "route", "source", "decision",
                   "stratum", "fails", "reason", "readers"] + list(CRITERIA) + ["flags", "trial_ids"]


def _row_text(row, check):
    if not row["quote"]:
        return "%s [%s]" % (row["status"], check)
    return "%s p.%s [%s]: %s" % (row["status"], row["page"], check, row["quote"])


def _readers_summary(pair, readers=READERS):
    parts = []
    for name in readers:
        result = pair[name][0]
        parts.append("%s: %s" % (name, "%s/%s/%s" % (result["decision"], result["stratum"], result["fails"])
                                 if result else "no valid answer"))
    return "; ".join(parts)


def final_row(report, pair, adjudication, readers=READERS):
    (a, va), (b, vb) = pair[readers[0]], pair[readers[1]]
    way = route_ft(a, b, va, vb)
    out = {"record_id": report["record_id"], "route": way, "readers": _readers_summary(pair, readers)}
    if way == "agree":
        result, checks, out["source"] = a, va, "readers"
    elif adjudication and adjudication.get("result"):
        result, checks, out["source"] = adjudication["result"], adjudication["verification"], "adjudicator"
    else:
        out.update(source="", decision="pending", stratum="", fails="", reason="awaiting adjudication")
        return out
    out.update(decision=result["decision"], stratum=result["stratum"], fails=result["fails"], reason=result["reason"],
               flags=", ".join(key for key in FLAGS if result[key]), trial_ids=", ".join(result["trial_ids"]))
    for key in CRITERIA:
        out[key] = _row_text(result["criteria"][key], checks[key])
    return out


def rule_row(row):
    """Decisions that need no reader: untraced conference abstracts, abstracts collated with their full report,
    reports still on interlibrary loan and reports no one could obtain. None for a held report."""
    status = row.get("status", "")
    base = {"record_id": row["record_id"], "route": "rule", "source": "rule", "stratum": "", "readers": ""}
    if "interlibrary loan" in status:
        return dict(base, decision="awaiting", fails="", reason="Full text on interlibrary loan.")
    if status.startswith("not retrieved"):
        return dict(base, decision="awaiting", fails="", reason="Full text could not be obtained.")
    if row.get("kind") == "conference_abstract":
        if "no full report" in status:
            return dict(base, decision="exclude", fails="report_type",
                        reason="Conference abstract; no full report found when traced.")
        if "full report" in status:
            return dict(base, decision="collated", fails="",
                        reason="Conference abstract; collated with its full report (study %s)." % row["study_group"])
    if status.startswith("held"):
        return None
    raise screen_ta.ScreeningError("%s: no rule for status %r" % (row["record_id"], status))


def write_decisions(run_dir, texts=fulltext.TEXTS, retrieval=fulltext.RETRIEVAL, readers=READERS, out=None,
                    manifest=None):
    import csv
    rows = list(csv.DictReader(open(retrieval, encoding="utf-8")))
    ids = [r["record_id"] for r in rows]
    repeated = sorted({rid for rid in ids if ids.count(rid) > 1})
    if repeated:
        raise screen_ta.ScreeningError("%s lists these reports more than once: %s" % (retrieval, ", ".join(repeated)))
    held = [r for r in rows if rule_row(r) is None]
    reports = load_reports({r["record_id"] for r in held}, manifest=manifest, retrieval=retrieval) if held else []
    answers = reader_answers(run_dir, reports, texts, readers)
    adjudications = screen_ta.load_results(run_dir, "adjudicator")
    table = []
    for row in rows:
        decided = rule_row(row) or final_row(row, answers[row["record_id"]], adjudications.get(row["record_id"]),
                                             readers)
        decided.update({key: row.get(key, "") for key in ("study_group", "first_author", "year", "kind", "file")})
        table.append(decided)
    out = Path(out or Path(run_dir) / "decisions.csv")
    with open(out, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=DECISION_FIELDS, lineterminator="\n", extrasaction="ignore")
        writer.writeheader()
        writer.writerows(table)
    return table


# ---- the human check ----

HUMAN = ("include", "exclude", "awaiting", "collated", "ongoing")
FINAL_FIELDS = ["record_id", "study_group", "kind", "automated", "source", "final", "final_fails", "stratum",
                "emergency_surgery", "note", "agrees"]
CHECK_COLUMNS = ("Record", "YOUR DECISION", "Exclusion reason", "YOUR STRATUM", "EMERGENCY SURGERY", "Note")


def reviewer_columns(runs):
    """{record_id: {"<run> <reader>": "decision/stratum/fails", "<run> adjudicator": ..., "<run> automated": ...}}
    for runs given as (label, run_dir, readers): every model that reviewed a report, kept beside the human decision."""
    import csv
    out = {}
    for label, run_dir, readers in runs:
        adjudications = screen_ta.load_results(run_dir, "adjudicator")
        for row in csv.DictReader(open(Path(run_dir) / "decisions.csv", encoding="utf-8")):
            said = dict(part.split(": ", 1) for part in row.get("readers", "").split("; ") if ": " in part)
            cols = out.setdefault(row["record_id"], {})
            for name in readers:
                cols["%s %s" % (label, name)] = said.get(name, "")
            result = (adjudications.get(row["record_id"]) or {}).get("result")
            cols["%s adjudicator" % label] = ("%s/%s/%s" % (result["decision"], result["stratum"], result["fails"])
                                              if result else "")
            cols["%s automated" % label] = row["decision"]
    return out


def read_corrections(path):
    import csv
    return {r["record_id"]: r for r in csv.DictReader(open(path, encoding="utf-8"))} if path else {}


def _final_row(xlsx_path, auto, decision, fails, stratum, surgery, notes):
    """One final full-text decision, validated: a known decision, a criterion for an exclusion, and a stratum and
    emergency-surgery answer for an inclusion. agrees: the human decision matches the automated one."""
    rid = auto["record_id"]
    if decision not in HUMAN:
        raise screen_ta.ScreeningError("%s: %s has decision %r (expected %s)"
                                       % (xlsx_path, rid, decision, "/".join(HUMAN)))
    if decision == "exclude" and fails not in CRITERIA:
        raise screen_ta.ScreeningError("%s: %s is excluded without a valid exclusion reason" % (xlsx_path, rid))
    stratum, surgery = (stratum or "").strip().lower(), (surgery or "").strip().lower()
    if decision == "include" and (stratum not in ("rct", "nrs") or surgery not in ("yes", "no")):
        raise screen_ta.ScreeningError("%s: %s is included without a stratum (rct/nrs) and emergency surgery "
                                       "(yes/no)" % (xlsx_path, rid))
    auto_surgery = "yes" if "emergency_surgery" in auto.get("flags", "") else "no"
    same = decision == auto["decision"] and (
        fails == auto["fails"] if decision == "exclude" else
        (stratum, surgery) == (auto.get("stratum", ""), auto_surgery) if decision == "include" else True)
    return {"record_id": rid, "study_group": auto.get("study_group", ""), "kind": auto.get("kind", ""),
            "automated": auto["decision"], "source": auto.get("source", ""), "final": decision,
            "final_fails": fails if decision == "exclude" else "", "stratum": stratum or auto.get("stratum", ""),
            "emergency_surgery": surgery if decision == "include" else "", "note": "; ".join(notes),
            "agrees": "yes" if same else "no"}


def import_check(xlsx_path, table, corrections=None):
    """Final full-text decisions from the returned check sheet: the human decision is final. Free text in the
    'Exclusion reason' column becomes part of the note. corrections ({record_id: {decision, fails, basis}}) record
    the reviewer's later answers or the mapping of a free-text reason to a criterion; the sheet values stay in the
    note. A report that joined the run after the sheet was built is decided by its correction alone (with stratum and
    emergency_surgery for an inclusion)."""
    corrections = corrections or {}
    import calibration
    rows = calibration.xlsx_rows(xlsx_path, "Check")
    if not rows:
        raise screen_ta.ScreeningError("%s: the Check sheet is empty" % xlsx_path)
    header = rows[0]
    try:
        col = {name: header.index(name) for name in CHECK_COLUMNS}
    except ValueError as exc:
        raise screen_ta.ScreeningError("%s: missing column (%s)" % (xlsx_path, exc))
    by_id = {r["record_id"]: r for r in table}
    seen, final = set(), []
    for cells in rows[1:]:
        cells = cells + [""] * (len(header) - len(cells))
        rid = cells[col["Record"]].strip()
        if not rid:
            continue
        if rid not in by_id or rid in seen:
            raise screen_ta.ScreeningError("%s: unknown or repeated record %s" % (xlsx_path, rid))
        seen.add(rid)
        decision = cells[col["YOUR DECISION"]].strip().lower()
        reason = cells[col["Exclusion reason"]].strip()
        fails = reason if reason in CRITERIA else ""
        notes = [n for n in (cells[col["Note"]].strip(), "" if fails else reason) if n]
        if rid in corrections:
            fix = corrections[rid]
            notes.append("sheet: %s%s; correction: %s" % (decision or "blank", ", " + reason if reason else "",
                                                          fix["basis"]))
            decision, fails = fix["decision"], fix.get("fails", "")
        final.append(_final_row(xlsx_path, by_id[rid], decision, fails, cells[col["YOUR STRATUM"]],
                                cells[col["EMERGENCY SURGERY"]], notes))
    for auto in table:  # reports that joined the run after the sheet was built (late loans, citation chasing)
        rid = auto["record_id"]
        if rid not in seen and rid in corrections:
            seen.add(rid)
            fix = corrections[rid]
            final.append(_final_row(xlsx_path, auto, fix["decision"], fix.get("fails", ""), fix.get("stratum", ""),
                                    fix.get("emergency_surgery", ""), ["not on the sheet; correction: " + fix["basis"]]))
    unknown = sorted(set(corrections) - seen)
    if unknown:
        raise screen_ta.ScreeningError("corrections for reports not on the sheet: %s" % ", ".join(unknown))
    missing = sorted(set(by_id) - seen)
    if missing:
        raise screen_ta.ScreeningError("%s: no decision for %s" % (xlsx_path, ", ".join(missing)))
    return final


# ---- run metadata ----

def run_meta(run_dir, prompt, manifest_rows, legacy_manifest_sha=None):
    """Create or check run.json. The prompt must not change; a report already in the run must keep the same text
    (sha256); new reports (late interlibrary loans) may join. A run.json from screen_ta.run_meta is migrated when its
    records hash matches the current manifest."""
    path = Path(run_dir) / "run.json"
    current = {m["record_id"]: m["sha256"] for m in manifest_rows}
    if path.exists():
        meta = json.loads(path.read_text(encoding="utf-8"))
        if meta["prompt_sha256"] != prompt["sha256"]:
            raise screen_ta.ScreeningError("run %s was started with prompt %s; start a new run for a changed prompt"
                                           % (run_dir, meta["prompt_version"]))
        if "texts" not in meta:
            if legacy_manifest_sha is None or meta.get("records_sha256") != legacy_manifest_sha:
                raise screen_ta.ScreeningError("run %s was started on a different text manifest" % run_dir)
            meta["texts"] = {}
        changed = sorted(rid for rid, sha in meta["texts"].items() if rid in current and current[rid] != sha)
        if changed:
            raise screen_ta.ScreeningError("text changed for reports already in run %s: %s" % (run_dir, ", ".join(changed)))
        for rid, sha in current.items():
            meta["texts"].setdefault(rid, sha)
    else:
        Path(run_dir).mkdir(parents=True, exist_ok=True)
        meta = {"prompt_version": prompt["version"], "prompt_sha256": prompt["sha256"], "config": prompt["config"],
                "texts": current, "git_commit": screen_ta._git_commit(), "created": screen_ta._now(),
                "invocations": []}
    path.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return meta


# ---- command line ----

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["readers", "export", "import", "decisions", "check-import"])
    parser.add_argument("--prompt", default="ft-v2")
    parser.add_argument("--run", required=True)
    parser.add_argument("--reader", action="append")
    parser.add_argument("--ids", nargs="*")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--timeout", type=int, help="seconds per HTTP call (default 300)")
    parser.add_argument("--model")
    parser.add_argument("--session")
    parser.add_argument("--xlsx")
    parser.add_argument("--corrections", help="CSV: record_id, decision, fails, basis")
    parser.add_argument("--also-run", action="append", default=[], metavar="RUN:PROMPT",
                        help="earlier runs whose reviewers are kept beside the final decision")
    args = parser.parse_args(argv)
    meta = None
    if args.command != "check-import":
        prompt = screen_ta.load_prompt(args.prompt)
        readers = prompt_readers(prompt)
    if args.command in ("readers", "export", "import"):
        manifest = fulltext.TEXTS / "manifest.csv"
        meta = run_meta(args.run, prompt, fulltext.load_manifest(manifest), screen_ta._file_sha(manifest))
        reports = load_reports(set(args.ids) if args.ids else None)
    started = screen_ta._now()
    if args.command == "check-import":
        import csv
        table = list(csv.DictReader(open(Path(args.run) / "decisions.csv", encoding="utf-8")))
        final = import_check(args.xlsx, table, read_corrections(args.corrections))
        runs = []
        for spec in args.also_run + ["%s:%s" % (args.run, args.prompt)]:
            run_dir, version = spec.rsplit(":", 1)
            runs.append((version, run_dir, prompt_readers(screen_ta.load_prompt(version))))
        reviewers = reviewer_columns(runs)
        extra = list(next(iter(reviewers.values())))
        out = ROOT / "screening" / "fulltext" / "ft_final.csv"
        with open(out, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=FINAL_FIELDS + extra, lineterminator="\n")
            writer.writeheader()
            for row in final:
                writer.writerow(dict(row, **reviewers.get(row["record_id"], {})))
        counts = {}
        for row in final:
            counts[row["final"]] = counts.get(row["final"], 0) + 1
        print("final:", counts, "; human agreed with the automated decision on %d of %d"
              % (sum(r["agrees"] == "yes" for r in final), len(final)))
        return 0
    if args.command == "decisions":
        table = write_decisions(args.run, readers=readers)
        counts = {}
        for row in table:
            counts[row["decision"]] = counts.get(row["decision"], 0) + 1
        print("decisions:", counts)
        return 3 if counts.get("pending") else 0
    if args.command == "export":
        n = export_ft(args.run, prompt, reports, readers=readers)
        print("adjudicator: %d reports queued" % n)
        screen_ta._log(args.run, meta, {"command": "export", "started": started, "queued": n})
        return 0
    if args.command == "import":
        if not (args.model and args.session):
            raise screen_ta.ScreeningError("import needs --model and --session")
        summary = import_ft(args.run, prompt, args.model, args.session)
        print("adjudicator", summary)
        screen_ta._log(args.run, meta, {"command": "import", "model": args.model, "session": args.session,
                                        "started": started, "summary": summary})
        return 0
    unknown = [r for r in args.reader or [] if r not in readers]
    if unknown:
        raise screen_ta.ScreeningError("prompt %s has no reader %s" % (args.prompt, ", ".join(unknown)))
    for reader in args.reader or list(readers):
        summary = run_reader(reports, reader, args.run, prompt, workers=args.workers, timeout=args.timeout)
        print(reader, summary, flush=True)
        screen_ta._log(args.run, meta, {"command": "readers", "reader": reader, "started": started,
                                        "reports": len(reports), "timeout": args.timeout or 300,
                                        "summary": summary})
    return 0


if __name__ == "__main__":
    sys.exit(main())
