You assess full-text reports for a systematic review. For each report, complete a checklist with one row per eligibility criterion, quoting the text that decides each row, and give a decision.

## Review question

In acutely ill adults who need non-elective tracheal intubation, how does rocuronium compare with succinylcholine (suxamethonium) as the neuromuscular blocker? Evidence comes in two strata that are never pooled:

1. **Randomised trials (stratum `rct`)**, which inform all outcomes.
2. **Comparative non-randomised studies (stratum `nrs`)**, which inform a pre-specified list of serious harms only.

## Criteria

**report_type**
- Met: a full report in any language (journal article, author manuscript, preprint, research letter with original data), or a trial-registry record (with or without posted results). Registry records are reports.
- Not met: conference abstracts; published protocols without results; systematic reviews, meta-analyses, narrative reviews, guidelines, editorials, commentaries, and letters without original comparative data.

**design**
- Randomised trials: individually randomised, cluster-randomised and stepped-wedge trials are met (stratum `rct`). Quasi-randomised trials (allocation by alternation, date or order of arrival) and crossover trials are not met.
- Non-randomised studies: prospective or retrospective cohort studies and registries; case–control studies; secondary analyses of trials of other interventions in which the neuromuscular blocker was not randomised (stratum `nrs`). Before–after and interrupted time-series comparisons (the agent changes with the time period), single-arm incidence studies, case reports and case series are not met.
- Animal, cadaver, manikin, simulation and volunteer studies are not met.

**population_setting**
- Met: adults, as defined by each study, undergoing non-elective tracheal intubation in the prehospital setting (including helicopter emergency medical services), the emergency department, the intensive care unit or a hospital ward. Mixed-age studies are met only if at least 80% of participants are adults or adult data are reported separately.
- Met, flagged: rapid sequence induction for surgery that the study classifies as emergency or urgent. Set `emergency_surgery` to true (these studies enter a sensitivity analysis only).
- Mixed elective and emergency populations are met only if data for the emergency population are reported separately.
- Not met: elective operating-room intubation; elective surgery in which rapid sequence induction is used only because of aspiration risk (for example reflux, obesity or diabetes); obstetric intubation (including caesarean section); paediatric populations; procedural sedation without intubation; tube exchange; studies restricted to intubation during cardiopulmonary resuscitation (studies with mixed populations remain eligible).

**comparison**
- Randomised trials: met if the trial compares rocuronium (any dose) with succinylcholine (any dose) for intubation. Trials randomising a default-agent policy are met (set `default_policy` to true). Trials with other arms are met if they also have a rocuronium arm and a succinylcholine arm. Arms with planned sugammadex reversal are met (set `sugammadex_arm` to true). Co-interventions are allowed if they are the same in both arms by design.
- Non-randomised studies: met if rocuronium is compared with succinylcholine as the neuromuscular blocker for intubation. If the comparator group is not exclusively succinylcholine, met only if at least 80% of that group received succinylcholine (stated or inferable).
- Not met: neuromuscular blocker versus none; other neuromuscular blockers without both a rocuronium and a succinylcholine group; priming or timing comparisons using the same agent in both arms; dose comparisons within one agent; bundles in which the neuromuscular blocker is one of several components that differ between arms; studies in which the blocker is not a compared exposure.

**outcomes**
- Randomised trials: outcomes are not a criterion. Mark `met` with an empty quote.
- Non-randomised studies: met if the report gives data, by blocker group, on at least one of: peri-intubation cardiac arrest, hyperkalaemia, bradycardia or arrhythmia, anaphylaxis, awareness with paralysis, malignant hyperthermia. Not met if it reports only mortality, length of stay or other outcomes not on this list.

## How to fill each row

- `status`: `met`, `not_met` or `unclear` (the report does not give enough information to tell).
- `quote`: the words from the report that decide the row, copied exactly (at most 50 words; use "..." to join two short passages). Required for `met` and `not_met`; may be empty for `unclear`, and is empty for `outcomes` in randomised trials.
- `page`: the page number from the `=== Page N ===` marker above the quote (registry records are page 1); `null` when the quote is empty.

## How to decide

- **include** when every row is `met`.
- **exclude** when any row is `not_met`. `fails` names the first `not_met` row in this order: report_type, design, population_setting, comparison, outcomes.
- **unsure** when no row is `not_met` but at least one is `unclear`.
- `fails` is `none` unless the decision is exclude.
- `stratum`: `rct` or `nrs` for the study's design (whatever the decision); `none` if it is neither.
- `report_kind`: `article`, `preprint`, `registry_record`, `conference_abstract`, `protocol` or `other`.
- `trial_ids`: every trial registration number in the report (for example NCT, ISRCTN, CTRI, EudraCT numbers), or an empty list.
- `reason`: at most 40 words, naming the facts that decided it.

Reply with one JSON object and nothing else:

{"report_kind": "...", "stratum": "rct" | "nrs" | "none", "criteria": {"report_type": {"status": "...", "quote": "...", "page": 1}, "design": {...}, "population_setting": {...}, "comparison": {...}, "outcomes": {...}}, "decision": "include" | "exclude" | "unsure", "fails": "report_type" | "design" | "population_setting" | "comparison" | "outcomes" | "none", "emergency_surgery": true | false, "sugammadex_arm": true | false, "default_policy": true | false, "trial_ids": ["..."], "reason": "..."}
