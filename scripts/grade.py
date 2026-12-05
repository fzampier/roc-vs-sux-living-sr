"""GRADE inputs (protocol v1.1, Confidence in cumulative evidence): every number the evidence profiles need.

Plan docs/superpowers/plans/2026-11-09-grade.md, Task 1; FGZ's rulings at its top. inputs: the synthesis outputs
(analysis/data/, analysis/output/), the risk-of-bias consensus and verified.csv -> analysis/grade/inputs.csv, one row
per outcome and body of evidence (randomised for every outcome; non-randomised for the harms of protocol Table 3).
Nothing is decided here: the rows only gather what each judgement looks at. Numbers are copied as the R output
gives them, unrounded.
- MID categories use the MID in per 1,000 (the protocol gives percentage points) and each outcome's direction: a
  higher risk difference is better only for first-attempt success.
- Ruling 6: the primary's category against CURASMUR alone (sensitivity analysis 9).
report (Tasks 2 and 5): inputs.csv and FGZ's final judgements in analysis/grade/judgements.csv ->
analysis/output/grade_profiles.md (every body of evidence) and sof.md (the protocol's seven outcomes).
Usage: python3 scripts/grade.py inputs | report
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import synthesis  # noqa: E402
from synthesis import AGENTS, MID, NRS_OUTCOMES, OUTCOMES, TITLES, ScreeningError, read_csv, write_csv  # noqa: E402

GRADE = synthesis.ROOT / "analysis/grade"
HIGHER_IS_BETTER = {"first_attempt_success"}
BENEFIT, TRIVIAL, HARM = "important benefit", "trivial", "important harm"
NOT_ASSESSED = "not assessed"
FIELDS = ["outcome", "body", "mid_per1000", "better", "studies", "participants", "events", "counts", "rob",
          "inspect_sr", "or_median", "or_low", "or_high", "rd_median", "rd_low", "rd_high", "p_rd_gt_mid",
          "p_rd_lt_mid", "p_any_benefit", "p0_median", "category", "interval_spans", "sens9_or_median", "sens9_rd_median",
          "sens9_rd_low", "sens9_rd_high", "sens9_category", "ruling6_differs", "sens1", "illustrative", "beside",
          "estimates", "definitions", "measured_not_reported", "note"]
# judgements.csv: GRADE levels and domains; a body with no evidence has only a certainty and a statement
LEVELS = ("very low", "low", "moderate", "high")
DOWN = ("risk_of_bias", "inconsistency", "indirectness", "imprecision", "publication_bias")
NO_EVIDENCE = "no evidence"
ACCEPTED = ": accepted the draft"
# protocol, Outcomes and prioritisation: the summary-of-findings table's seven outcomes, in its order
SOF_OUTCOMES = ("first_attempt_success", "mortality", "cardiac_arrest", "severe_hypoxaemia", "hypotension",
                "awareness", "hyperkalaemia")
BODY_TITLES = {"randomised": "Randomised trials", "non_randomised": "Non-randomised studies"}
NAMES = {"curasmur": "CURASMUR", "demasi2025": "DeMasi 2025", "oconnell2026": "O'Connell 2026"}


def mid_per1000(outcome):
    return MID[outcome] * 10


def _good(outcome, rd):
    """The risk difference turned so that positive is better for rocuronium."""
    return rd if outcome in HIGHER_IS_BETTER else -rd


def category(outcome, rd):
    """MID category of a risk difference per 1,000 (rocuronium minus succinylcholine); a value at the MID counts
    as important."""
    good, mid = _good(outcome, float(rd)), mid_per1000(outcome)
    if good >= mid:
        return BENEFIT
    if good <= -mid:
        return HARM
    return TRIVIAL


def interval_spans(outcome, low, high):
    """The MID categories a 95% interval of the risk difference per 1,000 reaches, from benefit to harm."""
    a, b = sorted((_good(outcome, float(low)), _good(outcome, float(high))))
    mid = mid_per1000(outcome)
    spans = []
    if b >= mid:
        spans.append(BENEFIT)
    if a < mid and b > -mid:
        spans.append(TRIVIAL)
    if a <= -mid:
        spans.append(HARM)
    return "; ".join(spans)


def _value(verified_rows):
    return {(r["study"], r["path"]): r["verified"] for r in verified_rows}


def _definitions(value, studies, outcome):
    parts = []
    for study in studies:
        definition = value.get((study, "outcomes/%s/definition" % outcome), "")
        window = value.get((study, "outcomes/%s/time_window" % outcome), "")
        parts.append("%s: %s [%s]" % (study, definition or "—", window or "—"))
    return " | ".join(parts)


def _measured_not_reported(verified_rows, studies_rows, outcome, stratum):
    own = {r["study"] for r in studies_rows if r["stratum"] == stratum}
    return ";".join(sorted(r["study"] for r in verified_rows if r["study"] in own
                           and r["path"] == "outcomes/%s/status" % outcome
                           and r["verified"] == "measured_not_reported"))


def _rob(rob_rows):
    return {(r["study"], r["outcome"]): r["judgement"] for r in rob_rows if r["domain"] == "overall"}


def _interval(m, low, high):
    return "%.2f (%.2f to %.2f)" % (float(m), float(low), float(high))


def _rd(m, low, high):
    return "%.1f (%.1f to %.1f)" % (float(m), float(low), float(high))


def randomised(outcome, analyses, arms, results, illustrative, overall, value, verified_rows, studies_rows):
    by_family = {a["family"]: a for a in analyses if a["outcome"] == outcome}
    row = dict.fromkeys(FIELDS, "")
    row.update(outcome=outcome, body="randomised", mid_per1000=str(mid_per1000(outcome)),
               better="higher" if outcome in HIGHER_IS_BETTER else "lower",
               measured_not_reported=_measured_not_reported(verified_rows, studies_rows, outcome, "rct"))
    notes = []
    primary = by_family.get("primary")
    if primary:
        studies = primary["studies"].split(";")
        itt = {(a["study"], a["agent"]): a for a in arms
               if a["outcome"] == outcome and a["counts"] == "itt" and a["study"] in studies}
        missing = [(s, g) for s in studies for g in AGENTS if (s, g) not in itt]
        if missing:
            raise synthesis.ScreeningError("%s: no intention-to-treat arm for %s" % (outcome, missing))
        row["studies"] = ";".join(studies)
        row["participants"] = str(sum(int(itt[(s, g)]["total"]) for s in studies for g in AGENTS))
        row["events"] = str(sum(int(itt[(s, g)]["events"]) for s in studies for g in AGENTS))
        row["counts"] = "; ".join("%s %s/%s vs %s/%s" % (s, itt[(s, AGENTS[0])]["events"], itt[(s, AGENTS[0])]["total"],
                                                         itt[(s, AGENTS[1])]["events"], itt[(s, AGENTS[1])]["total"])
                                  for s in studies)
        row["rob"] = "; ".join("%s: %s" % (s, overall.get((s, outcome), NOT_ASSESSED)) for s in studies)
        row["inspect_sr"] = "; ".join("%s: %s" % (s, itt[(s, AGENTS[0])]["inspect_sr"]) for s in studies)
        row["definitions"] = _definitions(value, studies, outcome)
        result = results[primary["analysis"]]
        for f in ("or_median", "or_low", "or_high", "p_rd_gt_mid", "p_rd_lt_mid", "p0_median"):
            row[f] = result[f]
        row["p_any_benefit"] = any_benefit(outcome, result)
        row["rd_median"], row["rd_low"], row["rd_high"] = (result["rd_per1000_" + f] for f in ("median", "low", "high"))
        row["category"] = category(outcome, row["rd_median"])
        row["interval_spans"] = interval_spans(outcome, row["rd_low"], row["rd_high"])
        row["illustrative"] = "; ".join(
            "p0 %s: RD %s" % (r["p0"], _rd(r["rd_per1000_median"], r["rd_per1000_low"], r["rd_per1000_high"]))
            for r in illustrative if r["analysis"] == primary["analysis"])
        if primary["note"]:
            notes.append(primary["note"])
        sens9 = by_family.get("sens9")
        if sens9 and sens9["status"] == "run":
            s9 = results[sens9["analysis"]]
            row["sens9_or_median"] = s9["or_median"]
            row["sens9_rd_median"], row["sens9_rd_low"], row["sens9_rd_high"] = (
                s9["rd_per1000_" + f] for f in ("median", "low", "high"))
            row["sens9_category"] = category(outcome, row["sens9_rd_median"])
            row["ruling6_differs"] = "yes" if row["sens9_category"] != row["category"] else "no"
        else:
            row["ruling6_differs"] = "not applicable: no CURASMUR-alone analysis"
    else:
        notes.append("no randomised trial in the primary set")
    sens1 = by_family.get("sens1")
    if sens1:
        if sens1["status"] == "run":
            r = results[sens1["analysis"]]
            row["sens1"] = "k=%s (%s): OR %s; RD %s" % (
                sens1["k"], sens1["studies"].replace(";", ", "), _interval(r["or_median"], r["or_low"], r["or_high"]),
                _rd(r["rd_per1000_median"], r["rd_per1000_low"], r["rd_per1000_high"]))
        else:
            arm = {(a["study"], a["agent"]): "%s/%s" % (a["events"], a["total"]) for a in arms
                   if a["outcome"] == outcome and a["counts"] == "itt"}
            row["sens1"] = "; ".join("%s %s vs %s" % (s, arm[(s, AGENTS[0])], arm[(s, AGENTS[1])])
                                     for s in sens1["studies"].split(";")) + ": " + sens1["note"]
    narrative = by_family.get("narrative")
    if narrative:
        notes.append("%s not pooled: %s" % (narrative["studies"], narrative["note"]))
        arm = {(a["study"], a["agent"]): "%s/%s" % (a["events"], a["total"]) for a in arms
               if a["outcome"] == outcome and a["counts"] == "itt"}
        row["beside"] = "; ".join("%s %s vs %s" % (s, arm[(s, AGENTS[0])], arm[(s, AGENTS[1])])
                                  for s in narrative["studies"].split(";")) + ": " + narrative["note"]
    row["note"] = "; ".join(notes)
    return row


def non_randomised(outcome, narrative_rows, unlisted, analyses, verified_rows, studies_rows, value):
    own = [r for r in narrative_rows if r["outcome"] == outcome]
    row = dict.fromkeys(FIELDS, "")
    row.update(outcome=outcome, body="non_randomised", mid_per1000=str(mid_per1000(outcome)),
               better="higher" if outcome in HIGHER_IS_BETTER else "lower",
               measured_not_reported=_measured_not_reported(verified_rows, studies_rows, outcome, "nrs"))
    notes = []
    if own:
        studies = [r["study"] for r in own]
        row["studies"] = ";".join(studies)
        cells = [r[a].split("/") for r in own for a in AGENTS if r[a]]
        row["participants"] = str(sum(int(t) for _, t in cells))
        row["events"] = str(sum(int(e) for e, _ in cells))
        row["counts"] = "; ".join("%s %s vs %s" % (r["study"], r["rocuronium"] or "—", r["succinylcholine"] or "—")
                                  for r in own)
        row["rob"] = "; ".join("%s: %s" % (r["study"], r["rob"]) for r in own)
        row["estimates"] = "; ".join("%s: %s" % (r["study"], r["estimates"]) for r in own if r["estimates"])
        row["definitions"] = _definitions(value, studies, outcome)
        notes += ["%s: %s" % (r["study"], r["note"]) for r in own if r["note"]]
    else:
        notes.append("no non-randomised study reported this outcome by agent")
    notes += [a["note"] for a in analyses if a["outcome"] == outcome and a["family"] == "nrs" and a["note"]]
    no_result = [s for s, o in unlisted if o == outcome]
    if no_result:
        notes.append("reported with no rocuronium vs succinylcholine result: %s" % ", ".join(no_result))
    row["note"] = "; ".join(notes)
    return row


def inputs(analyses, arms, results, illustrative, rob_rows, verified_rows, studies_rows):
    results = {r["analysis"]: r for r in results}
    overall, value = _rob(rob_rows), _value(verified_rows)
    narrative_rows, unlisted = synthesis.narrative(verified_rows, studies_rows, rob_rows)
    rows = []
    for outcome in OUTCOMES:
        rows.append(randomised(outcome, analyses, arms, results, illustrative, overall, value, verified_rows,
                               studies_rows))
        if outcome in NRS_OUTCOMES:
            rows.append(non_randomised(outcome, narrative_rows, unlisted, analyses, verified_rows, studies_rows,
                                       value))
    return rows


def write_inputs(out_dir=GRADE, data_dir=synthesis.DATA, output_dir=synthesis.OUTPUT):
    data_dir, output_dir = Path(data_dir), Path(output_dir)
    rows = inputs(read_csv(data_dir / "analyses.csv"), read_csv(data_dir / "rct_arms.csv"),
                  read_csv(output_dir / "rct_results.csv"), read_csv(output_dir / "rct_illustrative.csv"),
                  read_csv(synthesis.ROB), read_csv(synthesis.VERIFIED), read_csv(synthesis.STUDIES))
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    write_csv(out_dir / "inputs.csv", FIELDS, rows)
    return out_dir / "inputs.csv", rows


def name(study):
    """Display name of a study id: april2018 -> April 2018."""
    if study in NAMES:
        return NAMES[study]
    i = len(study.rstrip("0123456789"))
    return "%s %s" % (study[:i].capitalize(), study[i:])


def domains(body):
    return ("start",) + DOWN + (("upgrading",) if body == "non_randomised" else ()) + ("certainty", "statement")


def _steps(key, domain, value):
    allowed = {"not serious": 0, "-1": -1, "-2": -2, "-3": -3} if domain in DOWN else {"none": 0, "+1": 1, "+2": 2}
    if value not in allowed:
        raise ScreeningError("%s %s: %r is not a judgement" % (key, domain, value))
    return allowed[value]


def load_judgements(rows, input_rows):
    """{(outcome, body): {domain: row}} from judgements.csv, checked against inputs.csv: one row per domain, a final
    judgement and reason on every row, every domain for a rated body (upgrading for non-randomised bodies only),
    only a certainty and a statement for a body with no evidence, and a certainty equal to High less the final
    downgrades plus any upgrade, floored at very low. A comment row is optional."""
    bodies = [(r["outcome"], r["body"]) for r in input_rows]
    out = {key: {} for key in bodies}
    for r in rows:
        key = (r["outcome"], r["body"])
        if key not in out:
            raise ScreeningError("%s: not a body of evidence in inputs.csv" % (key,))
        if r["domain"] in out[key]:
            raise ScreeningError("%s %s: two rows" % (key, r["domain"]))
        if not r["final"] or not r["final_reason"]:
            raise ScreeningError("%s %s: no final judgement" % (key, r["domain"]))
        out[key][r["domain"]] = r
    for key, own in out.items():
        if "certainty" not in own:
            raise ScreeningError("%s: no certainty" % (key,))
        rated = own["certainty"]["final"] != NO_EVIDENCE
        expected = set(domains(key[1])) if rated else {"certainty", "statement"}
        if set(own) - {"comment"} != expected:
            raise ScreeningError("%s: domains %s, expected %s" % (key, sorted(own), sorted(expected)))
        if rated:
            if own["start"]["final"] != "high":
                raise ScreeningError("%s: every body starts at High (GRADE 18)" % (key,))
            level = len(LEVELS) - 1 + sum(_steps(key, d, own[d]["final"]) for d in own if d in DOWN + ("upgrading",))
            if LEVELS[max(0, min(len(LEVELS) - 1, level))] != own["certainty"]["final"]:
                raise ScreeningError("%s: certainty %r does not follow from the domains"
                                     % (key, own["certainty"]["final"]))
    return out


def _show(value):
    return value.replace("-", "−", 1) if value.startswith("-") else value


def _cell(text):
    return text.replace("|", "/").replace("\n", " ")


def _names(text):
    """A study id at the start of each '; '-separated part replaced by its display name."""
    parts = []
    for part in text.split("; ") if text else []:
        study = part.split(" ", 1)[0].rstrip(":")
        if study in NAMES or re.fullmatch(r"[a-z]+\d{4}", study):
            part = name(study) + part[len(study):]
        parts.append(part)
    return "; ".join(parts)


def _minus(text):
    return re.sub(r"(?<![\w-])-(?=\d)", "−", text)


def _strip_ruling(note):
    return re.sub(r" \(FGZ \d{4}-\d{2}-\d{2}\)$", "", note)


def _judgement(r):
    shown = _show(r["final"])
    if r["final"] != r["draft"]:
        shown += " (Claude's draft %s)" % _show(r["draft"])
    return shown


def _reason(r):
    """Claude's draft reason where FGZ accepted the draft, otherwise FGZ's own."""
    return r["draft_reason"] if r["final_reason"].endswith(ACCEPTED) else r["final_reason"]


def any_benefit(outcome, row):
    """P(any benefit) with rocuronium: P(OR > 1) for first-attempt success, P(OR < 1) for every harm."""
    return row["p_or_gt1"] if outcome in HIGHER_IS_BETTER else row["p_or_lt1"]


def probabilities(outcome, row):
    """(P(important benefit), P(important harm)) from P(RD > MID) and P(RD < -MID)."""
    gt, lt = row["p_rd_gt_mid"], row["p_rd_lt_mid"]
    return (gt, lt) if outcome in HIGHER_IS_BETTER else (lt, gt)


def _effect(outcome, row):
    benefit, harm = probabilities(outcome, row)
    return ("OR %s; risk with succinylcholine %.0f per 1,000; RD %s per 1,000; P(important benefit) %.2f, "
            "P(important harm) %.2f" % (synthesis._interval(row["or_median"], row["or_low"], row["or_high"], 2),
                                        1000 * float(row["p0_median"]),
                                        synthesis._interval(row["rd_median"], row["rd_low"], row["rd_high"], 1),
                                        float(benefit), float(harm)))


def _summary(outcome, row):
    """The profile's bullet points: what the judgements looked at."""
    lines = []
    if row["studies"]:
        lines.append("- %s %s participants, %s event%s. Counts, rocuronium vs succinylcholine: %s."
                     % ("Trials:" if row["body"] == "randomised" else "Studies:",
                        "{:,}".format(int(row["participants"])), "{:,}".format(int(row["events"])),
                        "" if row["events"] == "1" else "s", _names(row["counts"])))
        lines.append("- Risk of bias: %s." % _names(row["rob"]))
    if row["inspect_sr"]:
        lines.append("- INSPECT-SR: %s." % _names(row["inspect_sr"]))
    if row["or_median"]:
        lines.append("- Primary analysis: %s." % _effect(outcome, row))
    if row["sens9_rd_median"]:
        lines.append("- CURASMUR alone (sensitivity analysis 9): RD %s per 1,000 (%s; primary %s)."
                     % (synthesis._interval(row["sens9_rd_median"], row["sens9_rd_low"], row["sens9_rd_high"], 1),
                        row["sens9_category"], row["category"]))
    for label, field in (("Sensitivity analysis 1", "sens1"), ("Illustrative baselines", "illustrative"),
                         ("Reported beside, not pooled", "beside"), ("Reported estimates", "estimates")):
        if row[field]:
            lines.append("- %s: %s." % (label, _minus(_names(row[field]) if field in ("beside", "estimates")
                                                       else row[field])))
    if row["measured_not_reported"]:
        lines.append("- Measured, not reported: %s." % ", ".join(name(s) for s in row["measured_not_reported"].split(";")))
    return lines


def profiles_text(input_rows, judged):
    lines = ["# GRADE evidence profiles", "",
             "Built by `python3 scripts/grade.py report` from `analysis/grade/inputs.csv` and "
             "`analysis/grade/judgements.csv` (plan `docs/superpowers/plans/2026-11-09-grade.md`).", "",
             "- Claude drafted every judgement and FGZ made the final ones (protocol, Use of large language models). "
             "The judgement shown is FGZ's; where it differs from Claude's draft, the draft is given in brackets. The "
             "reason is Claude's where FGZ accepted the draft, otherwise FGZ's.",
             "- Randomised and non-randomised bodies are rated separately; non-randomised bodies start at High with "
             "ROBINS-I V2 (GRADE 18). Imprecision is judged against the MID with the 95% interval of the risk "
             "difference (GRADE 34; plan rulings 5 and 10).",
             "- OR: rocuronium vs succinylcholine. RD: rocuronium minus succinylcholine per 1,000 patients. Posterior "
             "median and 95% credible interval of the primary Bayesian analysis.", ""]
    for outcome in OUTCOMES:
        lines += ["## %s: MID %s per 1,000" % (TITLES[outcome], mid_per1000(outcome)), ""]
        for row in (r for r in input_rows if r["outcome"] == outcome):
            own = judged[(outcome, row["body"])]
            summary = _summary(outcome, row)
            lines += ["### %s" % BODY_TITLES[row["body"]], ""] + summary + ([""] if summary else [])
            if own["certainty"]["final"] == NO_EVIDENCE:
                lines += ["**No evidence; not rated.** %s" % _reason(own["certainty"]), ""]
                continue
            lines += ["| Domain | Judgement | Reason |", "|---|---|---|"]
            for d in domains(row["body"])[:-2]:
                lines.append("| %s | %s | %s |" % (d.replace("_", " ").capitalize(), _judgement(own[d]),
                                                    _cell(_minus(_reason(own[d])))))
            lines += ["", "**Certainty: %s** (%s). %s" % (own["certainty"]["final"],
                                                         _minus(_reason(own["certainty"])).rstrip("."),
                                                         own["statement"]["final"])]
            if "comment" in own:
                lines += ["", "Comment: %s" % own["comment"]["final"]]
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def per1000_words(value):
    """A risk difference per 1,000 in GRADE's words, rounded half up to a whole number: -35.5 -> '36 fewer'."""
    value = float(value)
    n = int(abs(value) + 0.5)
    return "0" if n == 0 and value == 0 else "%d %s" % (n, "more" if value > 0 else "fewer")


def rd_words(median, low, high):
    """'35 fewer per 1,000 (145 fewer to 55 more)' (FGZ 2026-11-09, option B)."""
    return "%s per 1,000 (%s to %s)" % (per1000_words(median), per1000_words(low), per1000_words(high))


def _adjusted(estimates):
    """The adjusted estimates among a row's reported estimates: 'Name OR x (a to b)'; the direction is kept unless
    it is rocuronium vs succinylcholine."""
    kept, study = [], ""
    for part in estimates.split("; ") if estimates else []:
        head, sep, rest = part.partition(": ")
        if sep and (head in NAMES or re.fullmatch(r"[a-z]+\d{4}", head)):
            study, part = head, rest
        if part.startswith("adjusted "):
            kept.append("%s %s" % (name(study), part[len("adjusted "):].replace(", rocuronium vs succinylcholine", "")))
    return "; ".join(kept)


def sof_rows(input_rows, judged):
    """One row per outcome and body for the protocol's seven outcomes."""
    rows = []
    for outcome in SOF_OUTCOMES:
        for i, row in enumerate(r for r in input_rows if r["outcome"] == outcome):
            own = judged[(outcome, row["body"])]
            rated = own["certainty"]["final"] != NO_EVIDENCE
            comments = [own["statement"]["final"]]
            cells = {"outcome": "" if i else "%s; MID %s per 1,000" % (TITLES[outcome], mid_per1000(outcome)),
                     "body": "Randomised" if row["body"] == "randomised" else "Non-randomised",
                     "participants": "—", "or": "—", "risk": "—", "rd": "—",
                     "certainty": own["certainty"]["final"].capitalize() if rated else "—"}
            if row["studies"]:
                n = len(row["studies"].split(";"))
                cells["participants"] = "{:,} ({} {})".format(
                    int(row["participants"]), n, ("RCT" if n == 1 else "RCTs") if row["body"] == "randomised"
                    else ("study" if n == 1 else "studies"))
            if row["or_median"]:
                cells["or"] = synthesis._interval(row["or_median"], row["or_low"], row["or_high"], 2)
                cells["risk"] = "%.0f" % (1000 * float(row["p0_median"]))
                cells["rd"] = rd_words(row["rd_median"], row["rd_low"], row["rd_high"])
                benefit, harm = probabilities(outcome, row)
                comments.append("P(any benefit) %.2f; P(important benefit) %.2f; P(important harm) %.2f."
                                % (float(row["p_any_benefit"]), float(benefit), float(harm)))
                if row["illustrative"]:
                    comments.append("Illustrative baselines: %s." % _minus(row["illustrative"]))
                if row["beside"]:
                    comments.append("%s." % _strip_ruling(_names(row["beside"])))
            elif row["studies"]:
                cells["or"] = cells["rd"] = "not pooled"
                # a study that inferred the outcome is named apart from those that measured it (FGZ 2026-12-04)
                inferred = [s for s in row["studies"].split(";") if (s, outcome) in synthesis.NRS_INFERRED]
                parts = {p.split(" ", 1)[0]: p for p in row["counts"].split("; ")}
                measured = [p for s, p in parts.items() if s not in inferred]
                if inferred:
                    events = sum(int(c.split("/")[0]) for p in measured for c in p.split(" ", 1)[1].split(" vs ")
                                 if "/" in c)
                    comments.append("%d events in the %d studies that measured the outcome. Crude counts, rocuronium "
                                    "vs succinylcholine: %s." % (events, len(measured), _names("; ".join(measured))))
                else:
                    comments.append("%s events. Crude counts, rocuronium vs succinylcholine: %s."
                                    % (row["events"], _names(row["counts"])))
                if _adjusted(row["estimates"]):
                    comments.append("Adjusted: %s." % _minus(_adjusted(row["estimates"])))
                for s in row["studies"].split(";"):
                    if (s, outcome) in synthesis.NRS_COUNTS:
                        comments.append("%s: counts and odds ratios compare any rocuronium in the emergency "
                                        "department with none (mostly succinylcholine)." % name(s))
                    elif (s, outcome) in synthesis.NRS_FLAGS:
                        comments.append(_strip_ruling(synthesis.NRS_FLAGS[(s, outcome)]).replace(
                            ", kept and flagged", "") + ".")
                comments += ["%s %s (%s)." % (name(s), synthesis.NRS_INFERRED[(s, outcome)],
                                              parts[s].split(" ", 1)[1]) for s in inferred]
            if "comment" in own:
                comments.append(own["comment"]["final"])
            cells["comments"] = " ".join(comments)
            rows.append(cells)
    return rows


def sof_text(input_rows, judged):
    lines = ["# Summary of findings", "",
             "Rocuronium compared with succinylcholine for emergency tracheal intubation in acutely ill adults. "
             "Built by `python3 scripts/grade.py report` (plan `docs/superpowers/plans/2026-11-09-grade.md`); the "
             "evidence profiles are in `grade_profiles.md`.", "",
             "| Outcome | Evidence | Participants (studies) | OR (95% CrI) | Risk with succinylcholine per 1,000 "
             "| Risk difference with rocuronium (95% CrI) | Certainty | Comments |",
             "|%s|" % "|".join("-" * w for w in (12, 8, 10, 10, 8, 12, 7, 33))]
    for c in sof_rows(input_rows, judged):
        lines.append("| %s |" % " | ".join(_cell(c[f]) for f in ("outcome", "body", "participants", "or", "risk", "rd",
                                                                   "certainty", "comments")))
    lines += ["",
              "- OR: rocuronium vs succinylcholine. Risk difference: events more or fewer per 1,000 patients given "
              "rocuronium instead of succinylcholine (for first-attempt success, more or fewer successes), rounded to "
              "whole numbers. Posterior median and 95% credible interval of the primary Bayesian analysis.",
              "- Risk with succinylcholine: posterior median baseline risk from a binomial\u2013normal model of the same "
              "trials' succinylcholine arms.",
              "- P(any benefit): posterior probability that rocuronium is better by any amount. P(important benefit) "
              "and P(important harm): posterior probability that the risk difference lies beyond the MID in that "
              "direction.",
              "- Non-randomised evidence is in its own row and is not pooled; counts are crude.",
              "- Certainty: final GRADE judgements; evidence profiles in ESM 1."]
    return "\n".join(lines) + "\n"


def write_report(out_dir=synthesis.OUTPUT, grade_dir=GRADE):
    grade_dir, out_dir = Path(grade_dir), Path(out_dir)
    input_rows = read_csv(grade_dir / "inputs.csv")
    judged = load_judgements(read_csv(grade_dir / "judgements.csv"), input_rows)
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = [out_dir / "grade_profiles.md", out_dir / "sof.md"]
    for path, text in zip(paths, (profiles_text(input_rows, judged), sof_text(input_rows, judged))):
        path.write_text(text, encoding="utf-8")
    return paths


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["inputs", "report"])
    parser.add_argument("--out", help="output folder (default analysis/grade for inputs, analysis/output for report)")
    args = parser.parse_args(argv)
    if args.command == "inputs":
        path, rows = write_inputs(args.out or GRADE)
        print("wrote %s (%d rows)" % (path, len(rows)))
    else:
        for path in write_report(args.out or synthesis.OUTPUT):
            print("wrote %s" % path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
