"""Synthesis (protocol v1.1, Data synthesis): arm-level data and the analysis manifest for the R models.

Plan docs/superpowers/plans/2026-10-25-synthesis.md, Task 1; FGZ's rulings at its top. data: verified.csv ->
analysis/data/rct_arms.csv (one row per trial, outcome, counts and agent) and analyses.csv (one row per analysis: its
trials and counts, model, priors and status). Every choice of trials is made here; the R scripts in analysis/R/ fit
only the rows with status run. The odds ratio is rocuronium vs succinylcholine, arms found by their agent. Once the
risk-of-bias consensus (screening/rob/judgements.csv) exists, it decides sensitivity analysis 2 and the non-randomised
pooling (Task 5).
report (Tasks 4, 5): the R output in analysis/output/ -> rct_results.md, one section per outcome; verified.csv and the
consensus -> nrs_narrative.md, the non-randomised results that are not pooled.
Usage: python3 scripts/synthesis.py data|report
"""
import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from screen_ta import ScreeningError  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
VERIFIED = ROOT / "screening/extraction/verified.csv"
STUDIES = ROOT / "screening/extraction/studies.csv"
INSPECT = ROOT / "screening/inspect-sr/judgements.csv"
OVERLAP = ROOT / "screening/extraction/overlap_rulings.csv"
ROB = ROOT / "screening/rob/judgements.csv"
DATA = ROOT / "analysis/data"
OUTPUT = ROOT / "analysis/output"

ARM_FIELDS = ["study", "outcome", "counts", "arm", "agent", "dose_mg_per_kg", "events", "total", "definition_type",
              "time_window", "setting", "emergency_surgery", "inspect_sr"]
ANALYSIS_FIELDS = ["analysis", "outcome", "family", "k", "studies", "counts", "model", "tau_prior", "tau_scale",
                   "mu_sd", "baseline_studies", "mid", "illustrative", "status", "note"]
# protocol, Outcomes and prioritisation: minimal important differences in percentage points, in the table's order
MID = {"first_attempt_success": 5, "mortality": 2, "cardiac_arrest": 1, "severe_hypoxaemia": 3, "any_hypoxaemia": 3,
       "hypotension": 3, "bradycardia_arrhythmia": 1, "aspiration": 1, "failed_intubation_rescue": 1, "awareness": 1,
       "hyperkalaemia": 1, "anaphylaxis": 1, "malignant_hyperthermia": 1}
OUTCOMES = tuple(MID)
AGENTS = ("rocuronium", "succinylcholine")
COUNTS = ("itt", "per_protocol")
# priors: tau ~ half_normal(scale) or Turner's (scale blank); mu ~ normal(0, mu_sd); one-trial analyses have no tau
TAU, MU = ("half_normal", "0.5"), "1.5"
SENS5 = (("sens5_hn025", ("half_normal", "0.25")), ("sens5_hn1", ("half_normal", "1")), ("sens5_turner", ("turner", "")))
SENS6_MU = "10"
NRS_MEASURES = ("OR", "RR", "HR")
# protocol Table 3: the harms non-randomised studies inform
NRS_OUTCOMES = ("cardiac_arrest", "hyperkalaemia", "bradycardia_arrhythmia", "anaphylaxis", "awareness",
                "malignant_hyperthermia")
DIRECTIONS = {"roc_vs_sux": "adjusted", "sux_vs_roc": "adjusted_inverted"}
# FGZ 2026-10-25: non-randomised estimates kept with a flag on their comparator
NRS_FLAGS = {("fuller2022", "awareness"): "Fuller 2022: comparator is no rocuronium in the ED (mostly "
                                          "succinylcholine), kept and flagged (FGZ 2026-10-25)"}
# FGZ 2026-12-04: Fuller 2022's awareness counts are those of the contrast its odds ratios describe, any rocuronium
# in the ED vs none (12/230 vs 1/158, report p. 7), not the agents at intubation (10/217 vs 3/155, its Table 2),
# which stay in verified.csv as extracted
NRS_COUNTS = {("fuller2022", "awareness"): {"rocuronium": "12/230", "succinylcholine": "1/158"}}
NRS_COUNTS_NOTE = {("fuller2022", "awareness"): "counts are any rocuronium in the ED vs none; by agent at "
                                                "intubation 10/217 vs 3/155"}
# a result that is an inference, not a measurement of the outcome (FGZ 2026-12-04: named apart in the main text)
NRS_INFERRED = {("billups2019", "awareness"): "inferred the risk of wakeful paralysis from the timing of sedation"}
ILLUSTRATIVE_BELOW = 5
ONE_TRIAL = "one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25)"
# FGZ 2026-10-25: outcomes measured over clearly different windows are not pooled (protocol); reported beside
NOT_POOLED = {("curasmur", "mortality"): "prehospital deaths only (post hoc), not 28-day mortality; reported beside "
                                         "the analysis, not pooled (FGZ 2026-10-25)"}


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def write_csv(path, fields, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _count(value, where):
    try:
        number = int(value)
    except ValueError:
        raise ScreeningError("%s: not a whole number (%r)" % (where, value))
    if number < 0:
        raise ScreeningError("%s: negative (%r)" % (where, value))
    return number


def rct_arms(verified_rows, studies_rows, inspect_rows):
    """One row per randomised trial, reported outcome, counts (itt, per_protocol) and agent. A counts type is
    kept when the arms give events and total; one arm without them, events above total, or other than one
    succinylcholine arm and every rocuronium arm with counts is an error. Rocuronium arms are combined into one row
    (arm and dose joined by '+'; protocol, Multi-arm trials). Only individually randomised trials enter: cluster,
    stepped-wedge and default-policy trials use their own adjusted estimate (protocol, Data synthesis), an error
    here until that route is built."""
    trials = {r["study"]: r for r in studies_rows if r["stratum"] == "rct"}
    value = {(r["study"], r["path"]): r["verified"] for r in verified_rows if r["study"] in trials}
    inspect = {r["study"]: r["response"] for r in inspect_rows if r["item"] == "Overall"}
    rows = []
    for study in sorted(trials):
        if not any(s == study for s, _ in value):
            continue
        if study not in inspect:
            raise ScreeningError("%s: no INSPECT-SR overall judgement" % study)
        design = value.get((study, "study/design"), "")
        if design != "individual":
            raise ScreeningError("%s: design %r; only individually randomised trials enter the arm-level model "
                                 "(protocol, Data synthesis)" % (study, design))
        agent = {path.split("/")[1]: v for (s, path), v in value.items()
                 if s == study and path.startswith("arms/") and path.endswith("/agent") and v in AGENTS}
        for outcome in OUTCOMES:
            if value.get((study, "outcomes/%s/status" % outcome)) != "reported":
                continue
            for counts in COUNTS:
                cells = []
                for arm in sorted(agent, key=lambda a: (AGENTS.index(agent[a]), a)):
                    base = (study, "outcomes/%s/%s/%s/" % (outcome, counts, arm))
                    events, total = value.get((study, base[1] + "events"), ""), value.get((study, base[1] + "total"), "")
                    if events == "" and total == "":
                        continue
                    where = "%s %s %s %s" % (study, outcome, counts, arm)
                    if events == "" or total == "":
                        raise ScreeningError("%s: events or total missing" % where)
                    if _count(events, where) > _count(total, where):
                        raise ScreeningError("%s: events above total" % where)
                    cells.append((arm, events, total))
                if not cells:
                    continue
                roc = [c for c in cells if agent[c[0]] == "rocuronium"]
                sux = [c for c in cells if agent[c[0]] == "succinylcholine"]
                if len(sux) != 1 or not roc or len(roc) != sum(1 for a in agent.values() if a == "rocuronium"):
                    raise ScreeningError("%s %s %s: needs one succinylcholine arm and every rocuronium arm with "
                                         "counts, has %s" % (study, outcome, counts, [c[0] for c in cells]))
                combined = ("+".join(c[0] for c in roc), str(sum(int(c[1]) for c in roc)),
                            str(sum(int(c[2]) for c in roc)))
                for arm, events, total in (combined, sux[0]):
                    dose = "+".join(value.get((study, "arms/%s/dose_mg_per_kg" % a), "") for a in arm.split("+"))
                    rows.append({"study": study, "outcome": outcome, "counts": counts, "arm": arm,
                                 "agent": agent[arm.split("+")[0]], "dose_mg_per_kg": dose,
                                 "events": events, "total": total,
                                 "definition_type": value.get((study, "outcomes/%s/definition_type" % outcome), ""),
                                 "time_window": value.get((study, "outcomes/%s/time_window" % outcome), ""),
                                 "setting": value.get((study, "study/setting"), ""),
                                 "emergency_surgery": trials[study]["emergency_surgery"], "inspect_sr": inspect[study]})
    return rows


def nrs_pooled(verified_rows, studies_rows, overlap_rows=()):
    """{outcome: [(study, counts)]} of non-randomised results with an adjusted estimate, its 95% CI and a ratio
    measure, for the six harms of protocol Table 3 (ruling 3: only adjusted estimates are pooled; the rest are
    narrative). counts is adjusted, or adjusted_inverted for a sux_vs_roc estimate (the review's ratio is rocuronium
    vs succinylcholine). Two results for one outcome from a pair not ruled distinct in overlap_rulings.csv are an
    error for FGZ (protocol: one report per outcome per data source, the largest, then the most recent)."""
    nrs = {r["study"] for r in studies_rows if r["stratum"] == "nrs"}
    value = {(r["study"], r["path"]): r["verified"] for r in verified_rows if r["study"] in nrs}
    shared = {tuple(sorted((r["a"], r["b"]))): r["ruling"] for r in overlap_rows if r["ruling"] != "distinct"}
    out = {}
    for outcome in NRS_OUTCOMES:
        found = []
        for s in sorted(nrs):
            adjusted = "outcomes/%s/adjusted/" % outcome
            if not (all(value.get((s, adjusted + f), "") for f in ("estimate", "ci_low", "ci_high"))
                    and value.get((s, adjusted + "measure")) in NRS_MEASURES):
                continue
            direction = value.get((s, adjusted + "direction"), "")
            if direction not in DIRECTIONS:
                raise ScreeningError("%s %s: adjusted estimate with direction %r" % (s, outcome, direction))
            found.append((s, DIRECTIONS[direction]))
        for i, (a, _) in enumerate(found):
            for b, _ in found[i + 1:]:
                if (a, b) in shared:
                    raise ScreeningError("%s and %s (%s): both have an adjusted %s estimate; one report per data "
                                         "source (protocol), FGZ to choose" % (a, b, shared[(a, b)], outcome))
        if found:
            out[outcome] = found
    return out


def manifest(arms, nrs=None, rob_rows=None):
    """The analyses, in outcome order and then family order. nrs: nrs_pooled() output. rob_rows: the RoB consensus,
    which decides sensitivity analysis 2 and the non-randomised rows (plan Task 5); until it exists they are awaiting_rob.
    Sensitivity analysis 2 drops the results judged High; a result with no judgement stays (Marsch 2011 failed
    intubation, 0/0, was not assessed). Non-randomised adjusted estimates at Critical risk of bias are not pooled; any
    other is an error, since the pooling is not built (no result needs it)."""
    overall = None if rob_rows is None else {(r["study"], r["outcome"]): r["judgement"] for r in rob_rows
                                             if r["domain"] == "overall"}
    cell = {(a["study"], a["outcome"], a["counts"], a["agent"]): a for a in arms}
    out = []
    for outcome in OUTCOMES:
        itt = sorted({a["study"] for a in arms if a["outcome"] == outcome and a["counts"] == "itt"})
        info = {s: cell[(s, outcome, "itt", "rocuronium")] for s in itt}
        pooled = [s for s in itt if (s, outcome) not in NOT_POOLED]
        core = [s for s in pooled if info[s]["emergency_surgery"] == "no"]
        surgery = [s for s in pooled if info[s]["emergency_surgery"] == "yes"]

        def add(family, studies, counts=None, model=None, tau=TAU, mu=MU, status="run", note=""):
            counts = counts or ["itt"] * len(studies)
            notes = [note] if note else []
            row = {"analysis": "%s:%s" % (outcome, family), "outcome": outcome, "family": family,
                   "studies": ";".join(studies), "counts": ";".join(counts), "baseline_studies": ";".join(studies),
                   "mid": str(MID[outcome]), "mu_sd": mu, "status": status, "k": "", "model": "",
                   "tau_prior": "", "tau_scale": "", "illustrative": ""}
            if status == "run" and all(cell[(s, outcome, c, agent)]["events"] == "0"
                                       for s, c in zip(studies, counts) for agent in AGENTS):
                status = row["status"] = "no_events"
                row["k"] = str(len(studies))
                notes.append("no events in any arm: no information on the odds ratio; counts reported, not modelled")
            if status == "run":
                model = model or ("random" if len(studies) >= 2 else "fixed")
                baseline = sum(int(cell[(s, outcome, c, "succinylcholine")]["events"]) for s, c in zip(studies, counts))
                if model == "random":
                    row.update(tau_prior=tau[0], tau_scale=tau[1])
                row.update(k=str(len(studies)), model=model,
                           illustrative="yes" if baseline < ILLUSTRATIVE_BELOW else "no")
                if len(studies) == 1:
                    notes.append(ONE_TRIAL if model != "frequentist" else "one trial")
                zero = [s for s, c in zip(studies, counts)
                        if all(cell[(s, outcome, c, agent)]["events"] == "0" for agent in AGENTS)]
                if zero:
                    notes.append("double zero: %s%s" % (", ".join(zero), "; dropped by meta's Mantel-Haenszel default"
                                                        if model == "frequentist" else ""))
            row["note"] = "; ".join(notes)
            out.append(row)

        if core:
            add("primary", core)
        if surgery:
            add("sens1", sorted(core + surgery))
        if core:
            if overall is None:
                add("sens2", core, mu="", status="awaiting_rob",
                    note="drops results judged High risk of bias, after the consensus (plan Task 5)")
            else:
                kept = [s for s in core if overall.get((s, outcome)) != "High"]
                if kept == core:
                    add("sens2", core, mu="", status="same_as_primary", note="no result judged High risk of bias")
                elif kept:
                    add("sens2", kept)
                else:
                    add("sens2", core, mu="", status="no_trials", note="every result judged High risk of bias")
            protocol = [(s, outcome, "per_protocol", "rocuronium") in cell for s in core]
            if any(protocol):
                add("sens3", core, counts=["per_protocol" if p else "itt" for p in protocol])
            if outcome == "any_hypoxaemia":
                for kind in ("absolute", "relative"):
                    subset = [s for s in core if info[s]["definition_type"] == kind]
                    if subset:
                        add("sens4_" + kind, subset)
            if len(core) >= 2:
                for family, tau in SENS5:
                    add(family, core, tau=tau)
            add("sens6", core, mu=SENS6_MU)
            add("sens7", core, model="frequentist", mu="")
            subset = [s for s in core if info[s]["inspect_sr"] == "No concerns"]
            if subset and subset != core:
                add("sens9", subset)
            high, low = [], []
            for s in core:
                doses = {float(d) >= 1.0 for d in info[s]["dose_mg_per_kg"].split("+")}
                if len(doses) > 1:
                    raise ScreeningError("%s: rocuronium arms on both sides of 1.0 mg/kg; the dose analysis splits "
                                         "the shared succinylcholine arm (protocol, Multi-arm trials), not built"
                                         % s)
                (high if doses.pop() else low).append(s)
            if high and low:
                add("dose_ge1", high)
                add("dose_lt1", low)
            settings = sorted({info[s]["setting"] for s in core})
            if len(settings) > 1:
                for setting in settings:
                    add("setting_" + setting, [s for s in core if info[s]["setting"] == setting])
        # each emergency-surgery trial alone (the trial's own estimate), for the forest plot of sensitivity analysis 1
        # (FGZ 2026-11-09: sensitivity analysis 1 as a panel of Figure 2)
        for study in surgery:
            add("trial_" + study, [study])
        for study in itt:
            if (study, outcome) in NOT_POOLED:
                add("narrative", [study], mu="", status="narrative", note=NOT_POOLED[(study, outcome)])
        if nrs and outcome in nrs:
            flags = [NRS_FLAGS[(s, outcome)] for s, _ in nrs[outcome] if (s, outcome) in NRS_FLAGS]
            if overall is None:
                status, note = "awaiting_rob", "adjusted estimates, pooled after the consensus unless Critical (plan Task 5)"
            else:
                kept = [s for s, _ in nrs[outcome] if overall.get((s, outcome)) != "Critical"]
                if kept:
                    raise ScreeningError("%s: %s not Critical: the pooling of adjusted estimates (plan Task 5 Step 2) "
                                         "is not built" % (outcome, ", ".join(kept)))
                status, note = "critical", "every adjusted estimate at Critical risk of bias: see nrs_narrative.md"
            add("nrs", [s for s, _ in nrs[outcome]], counts=[c for _, c in nrs[outcome]], mu="", status=status,
                note="; ".join([note] + flags))
    return out


DIRECTION_TEXT = {"roc_vs_sux": "rocuronium vs succinylcholine", "sux_vs_roc": "succinylcholine vs rocuronium"}
TITLES = {"first_attempt_success": "First-attempt intubation success", "mortality": "Mortality (closest to 28 days)",
          "cardiac_arrest": "Peri-intubation cardiac arrest", "severe_hypoxaemia": "Severe hypoxaemia (SpO2 80% or less)",
          "any_hypoxaemia": "Any hypoxaemia or desaturation", "hypotension": "Hypotension or cardiovascular collapse",
          "bradycardia_arrhythmia": "Bradycardia or arrhythmia", "aspiration": "Aspiration",
          "failed_intubation_rescue": "Failed intubation requiring a rescue airway",
          "awareness": "Awareness with paralysis", "hyperkalaemia": "Hyperkalaemia", "anaphylaxis": "Anaphylaxis",
          "malignant_hyperthermia": "Malignant hyperthermia"}
LABELS = {"primary": "Primary", "sens1": "1. With the emergency-surgery trials",
          "sens2": "2. Excluding results at high risk of bias", "sens3": "3. CURASMUR per-protocol counts",
          "sens4_absolute": "4. Absolute SpO2 threshold", "sens4_relative": "4. Relative SpO2 fall",
          "sens5_hn025": "5. τ ~ half-normal(0.25)", "sens5_hn1": "5. τ ~ half-normal(1)",
          "sens5_turner": "5. τ: Turner 2015 prior", "sens6": "6. μ ~ N(0, 10²)",
          "sens9": "9. No INSPECT-SR concerns", "dose_ge1": "Rocuronium 1.0 mg/kg or more",
          "dose_lt1": "Rocuronium below 1.0 mg/kg", "nrs": "Non-randomised, adjusted estimates"}
NOT_FITTED = {"awaiting_rob": "awaiting the risk-of-bias consensus", "same_as_primary": "same as the primary analysis",
              "no_trials": "no trial left", "critical": "not pooled"}
RESULT_HEADER = ("| Analysis | k | OR (95% CrI) | P(OR > 1) | P(OR < 1) | RD per 1,000 (95% CrI) | P(RD > MID) "
                 "| P(RD < −MID) | τ (95% CrI) | Trials | Note |")


def _num(value, digits):
    return ("%.*f" % (digits, float(value))).replace("-", "−")


def _interval(m, low, high, digits):
    return "%s (%s to %s)" % (_num(m, digits), _num(low, digits), _num(high, digits))


def _label(family):
    if family.startswith("trial_"):
        return "%s alone (emergency surgery)" % family[len("trial_"):]
    return LABELS.get(family) or "Setting: " + family[len("setting_"):].replace("_", " ")


def report(manifest, arms, results, frequentist, illustrative, diagnostics):
    """rct_results.md: per outcome, the trials' counts, then every analysis in manifest order. Every Bayesian or
    frequentist row with status run must have its result."""
    result = {r["analysis"]: r for r in results}
    freq = {r["analysis"]: r for r in frequentist}
    for a in manifest:
        if a["status"] == "run" and a["analysis"] not in (freq if a["model"] == "frequentist" else result):
            raise ScreeningError("%s: no result in the R output" % a["analysis"])
    failed = sorted({d["fit"] for d in diagnostics if d["accepted"] != "TRUE"}
                    - {d["fit"] for d in diagnostics if d["accepted"] == "TRUE"})
    retried = sorted({d["fit"] for d in diagnostics if d["attempt"] != "0"})
    lines = ["# Randomised analyses: results", "",
             "Built by `python3 scripts/synthesis.py report` from `analysis/output/` (R: `analysis/R/rct.R`, "
             "`frequentist.R`) and `analysis/data/` (plan `docs/superpowers/plans/2026-10-25-synthesis.md`).", "",
             "- OR: rocuronium vs succinylcholine, posterior median and 95% credible interval. RD: rocuronium minus "
             "succinylcholine per 1,000 patients, with the baseline (succinylcholine) risk from the posterior mean of "
             "a binomial-normal model of the same trials' succinylcholine arms. MID in percentage points.",
             "- Binomial–normal model on arm counts with symmetric coding: each trial's baseline α is the midpoint of "
             "its two arms (logit p = α ∓ θ/2), so a trial with no events in either arm leaves the OR at 1 "
             "(FGZ 2026-10-30).",
             "- One-trial analyses report the trial's own estimate (τ = 0). Double-zero trials stay in the Bayesian "
             "models; meta drops them in sensitivity analysis 7.",
             "- MCMC: %d fits; %s; %s." % (len({d["fit"] for d in diagnostics}),
                                           "all accepted" if not failed else "NOT ACCEPTED: " + ", ".join(failed),
                                           "retried: " + ", ".join(retried) if retried else "none retried"), ""]
    for outcome in OUTCOMES:
        rows = [a for a in manifest if a["outcome"] == outcome]
        if not rows:
            continue
        lines += ["## %s: MID %s percentage point%s" % (TITLES[outcome], MID[outcome], "" if MID[outcome] == 1 else "s"), "",
                  "| Trial | Setting | Rocuronium dose (mg/kg) | Rocuronium | Succinylcholine | Definition type "
                  "| Time window |", "|---|---|---|---|---|---|---|"]
        for counts in COUNTS:
            cells = {}
            for a in arms:
                if a["outcome"] == outcome and a["counts"] == counts:
                    cells.setdefault(a["study"], {})[a["agent"]] = a
            for study in sorted(cells):
                roc, sux = cells[study]["rocuronium"], cells[study]["succinylcholine"]
                lines.append("| %s | %s | %s | %s/%s | %s/%s | %s | %s |" % (
                    study + ("" if counts == "itt" else " (per protocol)"), roc["setting"], roc["dose_mg_per_kg"],
                    roc["events"], roc["total"], sux["events"], sux["total"], roc["definition_type"] or "—",
                    roc["time_window"].replace("|", "/")))
        lines += ["", RESULT_HEADER, "|---|---|---|---|---|---|---|---|---|---|---|"]
        extra = []
        for a in rows:
            trials = a["studies"].replace(";", ", ")
            if a["family"] == "narrative":
                extra.append("- Not pooled: %s, %s." % (trials, a["note"]))
            elif a["status"] == "no_events":
                extra.append("- %s: %s, %s." % (_label(a["family"]), trials, a["note"]))
            elif a["status"] in NOT_FITTED:
                lines.append("| %s | — | %s | | | | | | | %s | %s |"
                             % (_label(a["family"]), NOT_FITTED[a["status"]], trials, a["note"]))
            elif a["model"] == "frequentist":
                f = freq[a["analysis"]]
                text = "- 7. Frequentist (%s): Mantel–Haenszel OR %s" % (
                    trials, _interval(f["mh_or"], f["mh_low"], f["mh_high"], 2))
                if f["reml_hk_or"]:
                    text += "; REML with Hartung–Knapp OR %s; I² %s%%" % (
                        _interval(f["reml_hk_or"], f["reml_hk_low"], f["reml_hk_high"], 2),
                        _num(100 * float(f["i2"]), 0))
                extra.append(text + (" (%s)." % f["note"] if f["note"] else "."))
            else:
                r = result[a["analysis"]]
                tau = _interval(r["tau_median"], r["tau_low"], r["tau_high"], 2) if a["model"] == "random" else "—"
                note = "; ".join(x for x in (a["note"], "" if r["accepted"] == "TRUE" else "NOT ACCEPTED (MCMC)") if x)
                lines.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
                    _label(a["family"]), a["k"], _interval(r["or_median"], r["or_low"], r["or_high"], 2),
                    _num(r["p_or_gt1"], 2), _num(r["p_or_lt1"], 2),
                    _interval(r["rd_per1000_median"], r["rd_per1000_low"], r["rd_per1000_high"], 1),
                    _num(r["p_rd_gt_mid"], 2), _num(r["p_rd_lt_mid"], 2), tau, trials, note))
        fixed = [i for i in illustrative if i["analysis"].split(":")[0] == outcome]
        if fixed:
            extra.append("- Fewer than 5 baseline events, so RD per 1,000 is also given at fixed baseline risks:")
            for i in fixed:
                extra.append("  - %s, Fixed baseline risk %s%%: %s; P(RD > MID) %s, P(RD < −MID) %s." % (
                    _label(i["analysis"].split(":")[1]), "%g" % (100 * float(i["p0"])),
                    _interval(i["rd_per1000_median"], i["rd_per1000_low"], i["rd_per1000_high"], 1),
                    _num(i["p_rd_gt_mid"], 2), _num(i["p_rd_lt_mid"], 2)))
        lines += [""] + extra + ([""] if extra else [])
    return "\n".join(lines).rstrip() + "\n"


def _reported_estimates(get):
    """Every effect estimate the study reports for the result, as text, and the notes verified.csv holds on them."""
    text, notes = [], []
    for kind in ("adjusted", "unadjusted"):
        estimate, low, high = (get("%s/%s" % (kind, f))[0] for f in ("estimate", "ci_low", "ci_high"))
        if not estimate:
            continue
        direction, note = get(kind + "/direction")
        text.append("%s %s %s%s, %s" % (kind, get(kind + "/measure")[0], estimate,
                                        " (%s to %s)" % (low, high) if low and high else "",
                                        DIRECTION_TEXT.get(direction, direction)))
        if note:
            notes.append(note)
    return "; ".join(text), "; ".join(notes)


def narrative(verified_rows, studies_rows, rob_rows):
    """(rows, unlisted) for the non-randomised results that are not pooled, for the harms of protocol Table 3: every
    counts-only or Critical result (ruling 3). An adjusted estimate that is not Critical is left out, as it would be
    pooled. unlisted: [(study, outcome)] reported with no rocuronium vs succinylcholine result. A result with no
    judgement is shown as not assessed (Simmer 2026 pacing, crude counts; changes log 2026-10-25)."""
    nrs = sorted(r["study"] for r in studies_rows if r["stratum"] == "nrs")
    value = {(r["study"], r["path"]): r for r in verified_rows if r["study"] in nrs}
    overall = {(r["study"], r["outcome"]): r["judgement"] for r in rob_rows if r["domain"] == "overall"}
    rows, unlisted = [], []
    for outcome in OUTCOMES:
        if outcome not in NRS_OUTCOMES:
            continue
        for study in nrs:
            def get(path):
                row = value.get((study, "outcomes/%s/%s" % (outcome, path)), {})
                return row.get("verified", ""), row.get("note", "")
            if get("status")[0] != "reported":
                continue
            counts = {a: "%s/%s" % (get("counts/%s/events" % a)[0], get("counts/%s/total" % a)[0])
                      if get("counts/%s/total" % a)[0] else "" for a in AGENTS}
            counts = NRS_COUNTS.get((study, outcome), counts)
            estimates, notes = _reported_estimates(get)
            if (study, outcome) in NRS_COUNTS_NOTE:
                notes = "; ".join(x for x in (notes, NRS_COUNTS_NOTE[(study, outcome)]) if x)
            if not any(counts.values()) and not estimates:
                unlisted.append((study, outcome))
                continue
            rob = overall.get((study, outcome), "not assessed")
            if get("adjusted/estimate")[0] and rob != "Critical":
                continue
            rows.append({"outcome": outcome, "study": study, "rocuronium": counts["rocuronium"],
                         "succinylcholine": counts["succinylcholine"], "estimates": estimates,
                         "definition": get("definition")[0], "time_window": get("time_window")[0], "rob": rob,
                         "note": notes})
    return rows, unlisted


def narrative_text(rows, unlisted):
    lines = ["# Non-randomised results: narrative", "",
             "Built by `python3 scripts/synthesis.py report` from `screening/extraction/verified.csv` and "
             "`screening/rob/judgements.csv` (plan `docs/superpowers/plans/2026-10-25-synthesis.md`, Task 5).", "",
             "- Every result here is counts-only or at Critical risk of bias; none is pooled (protocol, Data synthesis).",
             "- Counts are crude events/total, as the study reports them. Estimates are as reported, including their "
             "direction; a note gives the comparison where it is not rocuronium vs succinylcholine at intubation.", ""]
    for outcome in OUTCOMES:
        own = [r for r in rows if r["outcome"] == outcome]
        if not own:
            continue
        lines += ["## %s" % TITLES[outcome], "",
                  "| Study | Rocuronium | Succinylcholine | Reported estimate | Risk of bias | Definition | Time window "
                  "| Note |", "|---|---|---|---|---|---|---|---|"]
        for r in own:
            lines.append("| %s |" % " | ".join(
                r[f].replace("|", "/") or "—" for f in ("study", "rocuronium", "succinylcholine", "estimates", "rob",
                                                       "definition", "time_window", "note")))
        lines.append("")
    if unlisted:
        lines.append("Reported with no rocuronium vs succinylcholine result, so not listed: %s."
                     % ", ".join("%s (%s)" % (s, TITLES[o]) for s, o in unlisted))
    return "\n".join(lines).rstrip() + "\n"


def write_narrative(out_dir=OUTPUT):
    rows, unlisted = narrative(read_csv(VERIFIED), read_csv(STUDIES), read_csv(ROB))
    path = Path(out_dir) / "nrs_narrative.md"
    path.write_text(narrative_text(rows, unlisted), encoding="utf-8")
    return path


def write_report(out_dir=OUTPUT, data_dir=DATA):
    out_dir, data_dir = Path(out_dir), Path(data_dir)
    text = report(read_csv(data_dir / "analyses.csv"), read_csv(data_dir / "rct_arms.csv"),
                  read_csv(out_dir / "rct_results.csv"), read_csv(out_dir / "rct_frequentist.csv"),
                  read_csv(out_dir / "rct_illustrative.csv"), read_csv(out_dir / "rct_diagnostics.csv"))
    (out_dir / "rct_results.md").write_text(text, encoding="utf-8")
    return out_dir / "rct_results.md"


def write_data(out_dir=DATA):
    verified, studies = read_csv(VERIFIED), read_csv(STUDIES)
    arms = rct_arms(verified, studies, read_csv(INSPECT))
    analyses = manifest(arms, nrs=nrs_pooled(verified, studies, read_csv(OVERLAP)),
                        rob_rows=read_csv(ROB) if ROB.exists() else None)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    write_csv(out_dir / "rct_arms.csv", ARM_FIELDS, arms)
    write_csv(out_dir / "analyses.csv", ANALYSIS_FIELDS, analyses)
    return arms, analyses


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["data", "report"])
    parser.add_argument("--out", help="output folder (default analysis/data for data, analysis/output for report)")
    args = parser.parse_args(argv)
    if args.command == "report":
        print("wrote", write_report(args.out or OUTPUT))
        print("wrote", write_narrative(args.out or OUTPUT))
        return 0
    args.out = args.out or str(DATA)
    arms, analyses = write_data(args.out)
    status = {}
    for a in analyses:
        status[a["status"]] = status.get(a["status"], 0) + 1
    print("wrote rct_arms.csv (%d rows) and analyses.csv (%s) in %s"
          % (len(arms), ", ".join("%d %s" % (n, s) for s, n in sorted(status.items())), args.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
