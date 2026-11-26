"""SF's verification import, the extraction gate and the NRS overlap table (protocol v1.1, Data collection process;
Use of large language models, calibration gate).

Plan docs/superpowers/plans/2026-10-11-extraction.md, Tasks 7-9. verify-import: the returned workbook becomes
verified.csv; cells corrected after return are listed in verify_edits.csv (returned and corrected value, basis),
Missed rows are mapped to paths in missed_map.csv (drafted by Claude, approved by FGZ), and missed values SF gave
outside the Missed tab are listed in verify_added.csv (path, value, basis; approved by FGZ). gate: field agreement
of each reader with the verified data on the gate studies. overlap: NRS recruitment periods and sites.
Usage: python3 scripts/extract_check.py verify-import --xlsx screening/extraction/<returned>.xlsx
"""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import calibration  # noqa: E402
import extract  # noqa: E402
import extract_docs  # noqa: E402
import extract_schema as es  # noqa: E402
import screen_ta  # noqa: E402
from screen_ta import ParseError, ScreeningError  # noqa: E402

FOLDER = extract_docs.FOLDER
CHECKS = ("correct", "wrong", "not in source")
VERIFIED_FIELDS = ["study", "path", "extracted", "check", "verified", "note", "source"]
SF_COLUMNS = ("SF CHECK", "SF VALUE", "SF NOTE")
OTHER_TABS = ("Read me", "Missed", "Instructions", "Reader notes")
COUNTRIES = {"us": "usa", "usa": "usa", "unitedstates": "usa", "unitedstatesofamerica": "usa", "uk": "uk",
             "unitedkingdom": "uk", "greatbritain": "uk", "korea": "korea", "southkorea": "korea",
             "republicofkorea": "korea"}
# the same countries named anywhere in free text ("United States (Ohio)"); bare "us" only as a whole token
COUNTRY_WORDS = ((r"\bunited\s+states\b|\bu\.?s\.?a\b|\bu\.\s?s\.", "usa"),
                 (r"\bunited\s+kingdom\b|\bgreat\s+britain\b|\bu\.?k\b", "uk"), (r"\bkorea\b", "korea"))


def _typed_text(value, stratum, path, where):
    try:
        return es.fmt(es.typed(value, es.leaf_type(stratum, es.part_of(path), path), path))
    except (ParseError, KeyError) as exc:
        raise ScreeningError("%s: %s" % (where, exc))


def import_verification(xlsx_path, extracted_rows, missed_map=None, edits=None, expected=None, added=None):
    """Every row needs a check; wrong needs a value of the field's type; not in source makes the value null.
    edits: [{study, path, column, returned, corrected, basis}] applied to the returned cells, which must match.
    An edit must name an extracted study and an SF column, and an edit for a study with a tab here must match a
    row of it (edits for studies in another workbook wait for that one). Study tabs are the sheets other than
    OTHER_TABS; each must name a study, and every study in expected (a set of ids) must have one.
    added: [{study, path, value, basis}], missed values that SF gave outside the Missed tab, approved by FGZ; each
    enters as a Missed row (check missed) for a path with no extracted row, and waits like an edit for its tab."""
    missed_map, edits, added = missed_map or {}, edits or [], added or []
    stratum = {r["study"]: r["stratum"] for r in extracted_rows}
    extracted = {(r["study"], r["path"]): r["value"] for r in extracted_rows}
    for edit in edits:
        if edit["study"] not in stratum or edit["column"] not in SF_COLUMNS:
            raise ScreeningError("verify_edits.csv: edit for %s %s names no extracted study or no SF column (%s)"
                                 % (edit["study"], edit["path"], edit["column"]))
    tabs = [s for s in calibration.xlsx_sheets(xlsx_path) if s not in OTHER_TABS]
    unknown = [t for t in tabs if t not in stratum]
    if unknown:
        raise ScreeningError("%s: tab(s) %s name no extracted study" % (xlsx_path, ", ".join(unknown)))
    lacking = sorted(set(expected or ()) - set(tabs))
    if lacking:
        raise ScreeningError("%s: no tab for expected study(ies) %s" % (xlsx_path, ", ".join(lacking)))
    out, seen = [], set()
    for study in tabs:
        rows = calibration.xlsx_rows(xlsx_path, study)
        header = rows[0]
        col = {name: header.index(name) for name in ("Path", "SF CHECK", "SF VALUE", "SF NOTE")}
        for cells in rows[1:]:
            cells = cells + [""] * (len(header) - len(cells))
            path = cells[col["Path"]].strip()
            if not path:
                continue
            if (study, path) not in extracted or (study, path) in seen:
                raise ScreeningError("%s, tab %s: unknown or repeated row %s" % (xlsx_path, study, path))
            seen.add((study, path))
            values = {name: cells[col[name]].strip() for name in ("SF CHECK", "SF VALUE", "SF NOTE")}
            for edit in edits:
                if (edit["study"], edit["path"]) == (study, path):
                    if values[edit["column"]] != edit["returned"]:
                        raise ScreeningError("edit for %s %s: returned cell is %r, not %r"
                                             % (study, path, values[edit["column"]], edit["returned"]))
                    values[edit["column"]] = edit["corrected"]
            check, where = values["SF CHECK"].lower(), "%s, tab %s, row %s" % (xlsx_path, study, path)
            if check not in CHECKS:
                raise ScreeningError("%s: SF CHECK must be one of %s" % (where, "/".join(CHECKS)))
            if check == "wrong" and not values["SF VALUE"]:
                raise ScreeningError("%s: wrong, with no SF VALUE" % where)
            verified = (extracted[(study, path)] if check == "correct" else "" if check == "not in source"
                        else _typed_text(values["SF VALUE"], stratum[study], path, where))
            out.append({"study": study, "path": path, "extracted": extracted[(study, path)], "check": check,
                        "verified": verified, "note": values["SF NOTE"], "source": "sheet"})
        absent = [p for (s, p) in extracted if s == study and (s, p) not in seen]
        if absent:
            raise ScreeningError("%s, tab %s: %d row(s) missing, e.g. %s" % (xlsx_path, study, len(absent), absent[0]))
    unmatched = [e for e in edits if e["study"] in tabs and (e["study"], e["path"]) not in seen]
    if unmatched:
        raise ScreeningError("%s: %d edit(s) in verify_edits.csv match no row, e.g. %s %s"
                             % (xlsx_path, len(unmatched), unmatched[0]["study"], unmatched[0]["path"]))
    missed = calibration.xlsx_rows(xlsx_path, "Missed")
    for n, cells in enumerate(missed[1:], 2):
        cells = cells + [""] * (6 - len(cells))
        if not any(c.strip() for c in cells):
            continue
        study = cells[0].strip()
        if study not in stratum:
            raise ScreeningError("%s: Missed row %d names an unknown study %r" % (xlsx_path, n, study))
        if (study, str(n)) not in missed_map:
            raise ScreeningError("%s: Missed row %d has no path in missed_map.csv" % (xlsx_path, n))
        if not cells[2].strip():
            raise ScreeningError("%s: Missed row %d has no Value" % (xlsx_path, n))
        path = missed_map[(study, str(n))]
        out.append({"study": study, "path": path, "extracted": "", "check": "missed",
                    "verified": _typed_text(cells[2], stratum[study], path, "Missed row %d" % n),
                    "note": " | ".join(c for c in cells[1:] if c.strip()), "source": "missed"})
    for row in added:
        study, path, where = row["study"], row["path"], "verify_added.csv, %s %s" % (row["study"], row["path"])
        if study not in stratum:
            raise ScreeningError("%s: names no extracted study" % where)
        if study not in tabs:
            continue
        if (study, path) in extracted:
            raise ScreeningError("%s: the path has an extracted row (fix it with an edit)" % where)
        if not row["value"].strip():
            raise ScreeningError("%s: no value" % where)
        out.append({"study": study, "path": path, "extracted": "", "check": "missed",
                    "verified": _typed_text(row["value"], stratum[study], path, where), "note": row["basis"],
                    "source": "added"})
    paths = [(r["study"], r["path"]) for r in out]
    repeated = sorted({p for p in paths if paths.count(p) > 1})
    if repeated:
        raise ScreeningError("%s: path given more than once, e.g. %s %s" % ((xlsx_path,) + repeated[0]))
    return out


def verified_values(rows, stratum_of):
    """{study: {path: typed value}} from verified.csv rows (an empty value is null)."""
    out = {}
    for r in rows:
        t = es.leaf_type(stratum_of[r["study"]], es.part_of(r["path"]), r["path"])
        out.setdefault(r["study"], {})[r["path"]] = es.typed(r["verified"], t, r["path"]) if r["verified"] else None
    return out


def _read(path):
    return list(csv.DictReader(open(path, encoding="utf-8"))) if Path(path).exists() else []


def wanted_studies(spec, table):
    """gate: studies with gate == yes in studies.csv rows; all: every study; else comma-separated ids."""
    if spec == "gate":
        return {r["study"] for r in table if r["gate"] == "yes"}
    if spec == "all":
        return {r["study"] for r in table}
    return {s.strip() for s in spec.split(",") if s.strip()}


def cmd_verify_import(args):
    extracted = _read(FOLDER / "extracted.csv")
    expected = wanted_studies(getattr(args, "studies", "gate"), _read(FOLDER / "studies.csv"))
    missed_map = {(r["study"], r["row"]): r["path"] for r in _read(FOLDER / "missed_map.csv")}
    rows = import_verification(args.xlsx, extracted, missed_map, _read(FOLDER / "verify_edits.csv"), expected,
                               _read(FOLDER / "verify_added.csv"))
    studies = {r["study"] for r in rows}
    kept = [r for r in _read(FOLDER / "verified.csv") if r["study"] not in studies]
    with open(FOLDER / "verified.csv", "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=VERIFIED_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(kept + rows)
    counts = {}
    for r in rows:
        counts[r["check"]] = counts.get(r["check"], 0) + 1
    print("verified %d studies:" % len(studies), counts)
    return 0


# ---- gate ----

def align_arms(fields, verified, stratum):
    """Rename a reader's arm key to the verified key of the same agent, in the same place, when each side has
    exactly one arm of that agent there: a keying slip is not counted once per field (the dose is still scored).
    Each side counts only paths with a value: an all-null arm (e.g. one Claude nulled) is not an arm."""
    def slots(paths):
        out = {}
        for path in paths:
            prefix = es.arm_prefix(stratum, es.part_of(path), path)
            if prefix:
                container, key = prefix.rsplit("/", 1)
                out.setdefault((container, key.split("_")[0]), set()).add(prefix)
        return out
    mine = slots([p for p, leaf in fields.items() if leaf.get("value") is not None])
    theirs = slots([p for p, v in verified.items() if v is not None])
    rename = {}
    for slot, prefixes in mine.items():
        if len(prefixes) == 1 and len(theirs.get(slot, ())) == 1:
            (a,), (b,) = prefixes, theirs[slot]
            if a != b:
                rename[a] = b
    out = {}
    for path, leaf in fields.items():
        prefix = es.arm_prefix(stratum, es.part_of(path), path)
        out[rename[prefix] + path[len(prefix):] if prefix in rename else path] = leaf
    return out


def score(fields, verified, stratum):
    """Field agreement on scored types (int, num, cat, multi, bool) over the fields where the reader or the
    verified data has a value; a field absent from either side is null. An outcome status absent or null is
    not_reported, and two not_reported statuses are not counted, like two nulls: absent outcomes do not inflate
    agreement (FGZ, 2026-10-11)."""
    n, agree, disagreements = 0, 0, []
    for path in sorted(set(fields) | set(verified)):
        t = es.leaf_type(stratum, es.part_of(path), path)
        if t[0] not in es.SCORED:
            continue
        got, want = (fields.get(path) or es.NULL)["value"], verified.get(path)
        if t[1:] == es.STATUS:
            got, want = got or "not_reported", want or "not_reported"
        if (got is None and want is None) or got == want == "not_reported":
            continue
        n += 1
        if extract.same(got, want, t):
            agree += 1
        else:
            disagreements.append((path, es.fmt(got), es.fmt(want)))
    return {"fields": n, "agree": agree, "pct": round(100.0 * agree / n, 1) if n else None,
            "disagreements": disagreements}


def outcome_errors(fields, verified, stratum, text):
    """Reader outcome numbers that differ from the verified value, with whether their digits occur in the study's
    text and where the reader says they came from. FGZ and SF decide which, if any, are fabricated."""
    out = []
    for path, leaf in sorted(fields.items()):
        t = es.leaf_type(stratum, es.part_of(path), path)
        if not path.startswith("outcomes/") or t[0] not in ("int", "num") or leaf["value"] is None:
            continue
        if extract.same(leaf["value"], verified.get(path), t):
            continue
        token = es.fmt(leaf["value"])
        found = re.search(r"(?<![\d.])%s(?![\d])" % re.escape(token), text)
        out.append({"path": path, "reader": token, "verified": es.fmt(verified.get(path)), "where": leaf["where"],
                    "in_text": "yes" if found else "no"})
    return out


def _adjudicator_score(fields, verified_study, stratum):
    """Align the adjudicator's arm keys against the full verified data, then keep the verified fields it answered."""
    fields = align_arms(fields, verified_study, stratum)
    return fields, {p: v for p, v in verified_study.items() if p in fields}


def _answers(runs, name, unit, many):
    """The fields model name gave for unit, and the version of the one run holding them (None if none). With
    several runs, a reader must have answered every unit in exactly one; the adjudicator may have none."""
    found = []
    for run_dir, prompt in runs:
        if name == "adjudicator":
            result = (screen_ta.load_results(run_dir, "adjudicator").get(unit["record_id"]) or {}).get("result")
        else:
            result = extract._result(run_dir, name, unit["record_id"]) if name in extract.prompt_readers(prompt) else None
        if result:
            found.append((prompt["version"], result))
    if len(found) > 1:
        raise ScreeningError("%s answered %s in more than one run (%s)"
                             % (name, unit["record_id"], ", ".join(v for v, _ in found)))
    if many and not found and name != "adjudicator":
        raise ScreeningError("%s has no answer for %s in any run" % (name, unit["record_id"]))
    return (found[0][1].get("fields", {}), found[0][0]) if found else ({}, None)


def gate_report(run_dir, prompt, units, verified_rows, stratum_of, root=None, models=None, gate=True):
    """run_dir and prompt: one run, or equal lists of runs and their prompts (the reader accuracy over all studies,
    whose answers span runs; each study row names its run). models: the readers to score (a replacement reader
    alone, say); default the (last) prompt's readers and the adjudicator. gate: the gate's wording, else the
    reader-accuracy report's."""
    runs = list(zip(run_dir, prompt)) if isinstance(prompt, (list, tuple)) else [(run_dir, prompt)]
    many = len(runs) > 1
    readers = extract.prompt_readers(runs[-1][1])
    every = {r for _, p in runs for r in extract.prompt_readers(p)}
    models = tuple(models) if models else readers + ("adjudicator",)
    unknown = [m for m in models if m not in every | {"adjudicator"}]
    if unknown:
        raise ScreeningError("prompt %s has no reader %s" % ("/".join(p["version"] for _, p in runs),
                                                             ", ".join(unknown)))
    verified = verified_values(verified_rows, stratum_of)
    by_study = {}
    for unit in units:
        by_study.setdefault(unit["study"], []).append(unit)
    scoring = ("Scored fields: integers, numbers, categories and booleans where the reader or the verified data has "
               "a value (a status both sides leave not_reported is not counted, like two nulls); Claude is scored on "
               "the fields it adjudicated. Each model's scored disagreements are listed under its table._")
    if gate:
        lines = ["# Extraction gate", "",
                 "_Generated by `python3 scripts/extract_check.py gate`. Pass: field agreement of at least 85% with "
                 "the data SF verified, and no fabricated outcome number (protocol, calibration gate). " + scoring, ""]
    else:
        lines = ["# Reader accuracy", "",
                 "_Generated by `python3 scripts/extract_check.py gate --studies all`. Field agreement of each model "
                 "with the data SF verified, scored as at the gate (a secondary result: protocol, Reproducibility). "
                 + scoring, ""]
    if many:
        lines += ["Runs (each study row names the run its answers come from; Claude adjudicated the disagreements "
                  "of that run's two readers):", ""]
        lines += ["- %s (`%s`, prompt sha256 %s): readers %s" % (p["version"], d, p["sha256"],
                                                                 " and ".join(extract.prompt_readers(p)))
                  for d, p in runs]
        lines.append("")
    errors = []
    for name in models:
        total, wrong = {"fields": 0, "agree": 0}, []
        lines += ["## %s" % name, "", "| Study | Fields | Agree | % |", "|---|---|---|---|"]
        for study, study_units in by_study.items():
            fields, used = {}, set()
            for unit in study_units:
                answer, version = _answers(runs, name, unit, many)
                fields.update(answer)
                used |= {version} - {None}
            if name == "adjudicator":
                fields, want = _adjudicator_score(fields, verified.get(study, {}), stratum_of[study])
            else:
                want = verified.get(study, {})
                fields = align_arms(fields, want, stratum_of[study])
            result = score(fields, want, stratum_of[study])
            total["fields"] += result["fields"]
            total["agree"] += result["agree"]
            wrong += [(study,) + d for d in result["disagreements"]]
            label = "%s (%s)" % (study, ", ".join(sorted(used)) or "none") if many else study
            lines.append("| %s | %d | %d | %s |" % (label, result["fields"], result["agree"], result["pct"]))
            if name != "adjudicator":
                text = "\n".join(Path((root or extract.ROOT) / d["text_path"]).read_text(encoding="utf-8")
                                 for d in study_units[0]["docs"])
                errors += [dict(e, model=name, study=study)
                           for e in outcome_errors(fields, want, stratum_of[study], text)]
        pct = round(100.0 * total["agree"] / total["fields"], 1) if total["fields"] else None
        lines += ["| **All** | %d | %d | **%s** |" % (total["fields"], total["agree"], pct), "",
                  "Field agreement at least 85%%: **%s**" % ("yes" if pct is not None and pct >= 85 else "no"), "",
                  "Scored fields where %s differs from the verified data (arm keys as verified):" % name, "",
                  "| Study | Field | Answer | Verified |", "|---|---|---|---|"]
        lines += ["| %s | %s | %s | %s |" % d for d in wrong] or ["| none | | | |"]
        lines.append("")
    lines += ["## Outcome numbers that differ from the verified data", "",
              "FGZ and SF mark each as misread or fabricated; any fabricated number fails the gate." if gate else
              "Listed for the record, with whether their digits occur in the study's text.", "",
              "| Model | Study | Field | Reader | Verified | Where | Digits in the text | Fabricated? |",
              "|---|---|---|---|---|---|---|---|"]
    lines += ["| %(model)s | %(study)s | %(path)s | %(reader)s | %(verified)s | %(where)s | %(in_text)s | |" % e
              for e in errors] or ["| none | | | | | | | |"]
    return "\n".join(lines) + "\n"


# ---- NRS overlap ----

def _month(text, last):
    match = re.fullmatch(r"(\d{4})(?:-(\d{1,2})(?:-\d{1,2})?)?", (text or "").strip())
    if not match:
        return None
    if match.group(2) and not 1 <= int(match.group(2)) <= 12:
        return None
    month = int(match.group(2)) - 1 if match.group(2) else (11 if last else 0)
    return int(match.group(1)) * 12 + month


def period(start, end):
    a, b = _month(start, False), _month(end, True)
    return (a, b) if a is not None and b is not None and b >= a else None


def _tokens(text):
    """Countries split on ; and , in lower case, dots and extra spaces ignored; variants of the USA, the UK and
    Korea are mapped to one name (COUNTRIES), and also found inside free text (COUNTRY_WORDS)."""
    out, text = set(), (text or "").lower()
    for token in re.split(r"[;,]", text):
        token = " ".join(token.replace(".", " ").split())
        if token:
            out.add(COUNTRIES.get(token.replace(" ", ""), token))
    return out | {name for pattern, name in COUNTRY_WORDS if re.search(pattern, text)}


def overlap_pairs(records):
    """Pairs that may share patients: the periods overlap (or one is unknown), and they share a data source or a
    country. FGZ rules on each pair before synthesis."""
    out, ids = [], sorted(records)
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            ra, rb = records[a], records[b]
            pa, pb = period(ra["start"], ra["end"]), period(rb["start"], rb["end"])
            if pa and pb and (pa[1] < pb[0] or pb[1] < pa[0]):
                continue
            shared = []
            if (ra["data_source"] or "").strip().lower() and \
                    (ra["data_source"] or "").strip().lower() == (rb["data_source"] or "").strip().lower():
                shared.append("same data source")
            if _tokens(ra["countries"]) & _tokens(rb["countries"]):
                shared.append("shared country")
            if shared:
                out.append({"a": a, "b": b, "why": ", ".join(shared + ([] if pa and pb else ["period unknown"]))})
    return out


def nrs_records(folder=FOLDER):
    verified = {(r["study"], r["path"]): r["verified"] for r in _read(folder / "verified.csv")}
    out = {}
    for path in sorted((folder / "final").glob("*.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        if record["stratum"] != "nrs":
            continue

        def value(field):
            key = (record["study"], "study/" + field)
            return verified[key] if key in verified else es.fmt(record["fields"].get(key[1], es.NULL)["value"])
        out[record["study"]] = {"design": value("design"), "data_source": value("data_source"),
                                "countries": value("countries"), "sites": value("sites"),
                                "site_names": value("site_names"), "start": value("recruitment_start"),
                                "end": value("recruitment_end")}
    return out


RULINGS = ("distinct", "possible overlap")


def _rulings(records, rulings):
    """FGZ's rulings (overlap_rulings.csv: a, b, ruling, basis) by sorted pair; any pair may be ruled, flagged or
    not. A ruling must name two studies in records, say distinct or possible overlap, give a basis and be single."""
    out = {}
    for r in rulings:
        pair = tuple(sorted((r["a"].strip(), r["b"].strip())))
        if not set(pair) <= set(records) or pair[0] == pair[1]:
            raise ScreeningError("overlap_rulings.csv: %s, %s names no pair of NRS studies" % pair)
        if r["ruling"].strip() not in RULINGS or not r["basis"].strip():
            raise ScreeningError("overlap_rulings.csv: %s, %s needs a ruling (%s) and a basis"
                                 % (pair + (" or ".join(RULINGS),)))
        if pair in out:
            raise ScreeningError("overlap_rulings.csv: %s, %s ruled twice" % pair)
        out[pair] = "%s: %s" % (r["ruling"].strip(), r["basis"].strip())
    return out


def overlap_markdown(records, pairs, rulings=()):
    ruled = _rulings(records, rulings)
    lines = ["# Non-randomised studies: recruitment periods and sites", "",
             "_Generated by `python3 scripts/extract_check.py overlap` from the verified data. Pairs that may share "
             "patients (periods overlapping or unknown, and the same data source or a shared country) are listed "
             "for FGZ to rule on before synthesis; his rulings come from `overlap_rulings.csv`._", "",
             "| Study | Design | Data source | Countries | Sites | Site names | Period |", "|---|---|---|---|---|---|---|"]
    for study, r in sorted(records.items()):
        lines.append("| %s | %s | %s | %s | %s | %s | %s to %s |" % (study, r["design"], r["data_source"],
                                                                    r["countries"], r["sites"], r["site_names"],
                                                                    r["start"] or "?", r["end"] or "?"))
    lines += ["", "| Pair | Why flagged | FGZ: same patients? |", "|---|---|---|"]
    lines += ["| %s, %s | %s | %s |" % (p["a"], p["b"], p["why"], ruled.get((p["a"], p["b"]), ""))
              for p in pairs] or ["| none | | |"]
    flagged = {(p["a"], p["b"]) for p in pairs}
    extra = sorted(pair for pair in ruled if pair not in flagged)
    if extra:
        lines += ["", "Pairs the check does not flag, ruled by FGZ:", "", "| Pair | FGZ: same patients? |", "|---|---|"]
        lines += ["| %s, %s | %s |" % (pair + (ruled[pair],)) for pair in extra]
    return "\n".join(lines) + "\n"


def cmd_overlap(args):
    records = nrs_records()
    (FOLDER / "overlap.md").write_text(overlap_markdown(records, overlap_pairs(records),
                                                        _read(FOLDER / "overlap_rulings.csv")), encoding="utf-8")
    print("wrote screening/extraction/overlap.md (%d studies)" % len(records))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["verify-import", "gate", "overlap"])
    parser.add_argument("--xlsx")
    parser.add_argument("--run", default="screening/runs/ex-v2", help="a run, or comma-separated runs")
    parser.add_argument("--prompt", default="ex-v2", help="its prompt, or comma-separated prompts in --run's order")
    parser.add_argument("--studies", default="gate", help="gate (default), all, or comma-separated ids")
    parser.add_argument("--readers", help="comma-separated models to score (default: both readers and adjudicator)")
    parser.add_argument("--out", help="report file name in screening/extraction (default gate.md or accuracy.md)")
    args = parser.parse_args(argv)
    if args.command == "verify-import":
        return cmd_verify_import(args)
    if args.command == "overlap":
        return cmd_overlap(args)
    table = _read(FOLDER / "studies.csv")
    wanted = wanted_studies(args.studies, table)
    verified = [r for r in _read(FOLDER / "verified.csv") if r["study"] in wanted]
    missing = sorted(wanted - {r["study"] for r in verified})
    if missing:
        raise ScreeningError("no verified data for: " + ", ".join(missing))
    stratum_of = {r["study"]: r["stratum"] for r in table}
    models = [m.strip() for m in args.readers.split(",")] if args.readers else None
    runs, prompts = args.run.split(","), [extract.load_prompt(p.strip()) for p in args.prompt.split(",")]
    if len(runs) != len(prompts):
        raise ScreeningError("--run and --prompt need the same number of entries")
    report = gate_report([r.strip() for r in runs] if len(runs) > 1 else runs[0],
                         prompts if len(prompts) > 1 else prompts[0], extract.load_units(wanted), verified,
                         stratum_of, models=models, gate=args.studies == "gate")
    name = args.out or ("gate.md" if args.studies == "gate" else "accuracy.md")
    (FOLDER / name).write_text(report, encoding="utf-8")
    print("wrote screening/extraction/" + name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
