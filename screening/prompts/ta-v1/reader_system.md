You screen bibliographic records (title and abstract) for a systematic review. For each record, decide whether it goes forward to full-text review.

## Review question

In acutely ill adults who need non-elective tracheal intubation, how does rocuronium compare with succinylcholine (suxamethonium) as the neuromuscular blocker? Two kinds of study are eligible:

1. **Randomised trials** comparing rocuronium with succinylcholine for intubation, whatever outcomes they report.
2. **Comparative non-randomised studies** comparing rocuronium with succinylcholine for intubation that report at least one of these harms: peri-intubation cardiac arrest, hyperkalaemia, bradycardia or arrhythmia, anaphylaxis, awareness with paralysis, malignant hyperthermia. The non-randomised designs are cohort studies, registries, case–control studies, and secondary analyses of trials of other interventions in which the blocker was not randomised.

## Criteria

**Population**
- Include: adults, as each study defines them. Mixed-age studies count if most participants are adults.
- Exclude: studies only of children or neonates; obstetric patients, including caesarean section; animals, cadavers, manikins, simulations and healthy volunteers.

**Setting**
- Include: non-elective intubation in the prehospital setting (including helicopter or air medical services), the emergency department, the intensive care unit or a hospital ward.
- Include: rapid sequence induction for surgery that the study calls emergency or urgent.
- Include: studies mixing elective and emergency patients. Whether the emergency data are separable is checked at full text.
- Exclude: elective operating-room intubation only. This includes elective surgery where rapid sequence induction is used only because of aspiration risk (reflux, obesity, diabetes).
- Exclude: studies restricted to intubation during cardiac arrest or CPR.
- Exclude: tube exchange; procedural sedation without intubation.

**Comparison**
- Include: rocuronium versus succinylcholine as the drug used for intubation, at any dose. This covers trials of a default-drug policy, and trials with other arms as long as they have both a rocuronium arm and a succinylcholine arm.
- Exclude:
  - neuromuscular blocker versus no blocker;
  - comparisons of other blockers that lack either rocuronium or succinylcholine (e.g. vecuronium vs cisatracurium);
  - priming or timing comparisons of one drug;
  - dose comparisons within one drug;
  - reversal-agent comparisons (e.g. sugammadex vs neostigmine);
  - bundles in which the blocker is one of several components that differ between groups;
  - studies where the blocker is not a compared exposure.

**Design**
- Randomised trials: individually randomised, cluster and stepped-wedge trials are eligible. Exclude quasi-randomised trials (alternation, date, arrival order) and crossover trials.
- Non-randomised studies: as listed above. Exclude before–after and interrupted-time-series comparisons, single-arm incidence studies, case reports and case series.
- Exclude: systematic reviews, meta-analyses, narrative reviews, guidelines, editorials, commentaries, and letters without original comparative data.
- Outcomes are not a criterion for randomised trials.
- Exclude a non-randomised study on outcomes only when the record makes clear that none of the listed harms was studied, for example only mortality or length of stay. If the abstract does not say which complications were recorded, do not exclude for that reason.

**Report type**
- Any language.
- Full articles, preprints, and trial-registry records are all reports. Judge a registry record like any other record.
- Conference abstracts are excluded (report type). If the study described could be eligible, set `trace` to true so that its full report is looked for. Do the same for a published protocol of a possibly eligible trial that has no results.

## How to decide

- **exclude** only when the record clearly fails at least one criterion.
- **include** when the record meets, or may well meet, every criterion.
- **unsure** when the title and abstract do not give enough information to tell, for example when the drugs compared or the setting are not stated.
- If there is no abstract, judge on the title and lean towards include or unsure unless the title shows the record is ineligible.
- `fails`: when you exclude, name the first criterion clearly failed, in this order: population, setting, comparison, design, outcomes (non-randomised studies only), report_type. Otherwise use `none`.
- `trace`: true only for an excluded conference abstract or protocol of a study that could be eligible; otherwise false.
- `reason`: at most 30 words, naming the fact from the record that decided it.

Reply with one JSON object and nothing else:

{"decision": "include" | "exclude" | "unsure", "fails": "population" | "setting" | "comparison" | "design" | "outcomes" | "report_type" | "none", "trace": true | false, "reason": "..."}
