# PROSPERO registration: paste-ready field text

Protocol: `protocol/protocol.pdf` (version 1.0, 1 October 2026). Upload it where the form allows a protocol file.
Search strategies: upload `search/pubmed.txt` and `search/embase_ovid.txt` where the form allows a search-strategy file.

**Notes on the 2025 PROSPERO form.** PROSPERO's own pages could not be read automatically, so the field names below follow PROSPERO's standard content areas; match them to the headings on the live form. The following come from secondary sources and need checking on the form itself: the [PROSPERO FAQ summary returned by web search](https://www.crd.york.ac.uk/PROSPERO/faq), the [2025 relaunch overview](https://www.scribelabwriter.com/blog/prospero-2025-update-everything-that-changed-and-what-it-means-for-your-review) and the [CASRAI guide](https://casrai.org/guides/how-to-register-a-systematic-review-on-prospero).

- **Living review:** in the *Review timeline* section, tick **"This is a living systematic review"**, save, and then revisit *Title* and *Rationale*, which ask for different data for living reviews.
- **Co-authors:** each co-author's email address is required (approval emails go to all authors), so Sunny Fong's and Sean Bagshaw's emails are needed.
- **Dropdowns:** funding is a dropdown (choose "no funding" or equivalent). The risk-of-bias tool is a dropdown (choose RoB 2 and ROBINS-I).
- **Contact, organisation and affiliation:** taken from the PI's PROSPERO account.

---

## Review title

Rocuronium versus succinylcholine for emergency tracheal intubation in acutely ill adults: a living systematic review and Bayesian meta-analysis of randomised trials and non-randomised studies of harms

## Condition or domain being studied

Emergency (rapid sequence) tracheal intubation of acutely ill adults outside the elective operating room: prehospital and helicopter emergency medical services, emergency department, intensive care unit and hospital wards. The domain is the choice of neuromuscular blocking agent (rocuronium or succinylcholine) and its effects on intubation success and peri-intubation harms.

## Rationale

The main synthesis comparing rocuronium with succinylcholine (Cochrane, search to February 2015; 50 trials, 4,151 participants) mostly involved elective patients, used intubating-condition scores and predates the largest emergency trial (CURASMUR, 1,248 prehospital patients; non-inferiority of rocuronium for first-attempt success not shown). Serious harms specific to these drugs (hyperkalaemia, cardiac arrest, arrhythmia, anaphylaxis, awareness with paralysis, malignant hyperthermia) appear mainly in confounded observational data and have not been pooled by drug. A 2026 review covered neuromuscular blocker versus none, found only non-randomised studies, and called for comparisons between agents. New trials are under way (for example ED-AWARENESS-2, NCT05534243).

**Living review rationale:** the question is a priority for practice, the evidence is uncertain, and new eligible studies are expected. Surveillance is low-cost because screening and extraction are assisted by large language models.

## Review question / objectives

Primary: in acutely ill adults undergoing rapid sequence or emergency tracheal intubation, what is the effect of rocuronium compared with succinylcholine on first-attempt intubation success?

Secondary: the effects on mortality, peri-intubation cardiac arrest, hypoxaemia, hypotension or cardiovascular collapse, bradycardia or arrhythmia, aspiration, failed intubation requiring a rescue airway, and awareness with paralysis. Also the risk of drug-specific serious harms, estimated from comparative non-randomised studies where randomised evidence is sparse. Estimates are kept current through living updates.

## Searches

MEDLINE (via PubMed) and Embase (via Ovid), from inception to the search date, with no language or date restrictions. ClinicalTrials.gov and the WHO ICTRP are searched for ongoing, completed and unpublished trials. Backward and forward citation chasing of included studies. Conference abstracts are used only to trace full reports.

The baseline searches were run on 1 October 2026: PubMed (2,809 records) and Embase (Ovid segment 1974 to 2026 September 29; 15,897 records). The strategy has two blocks combined with OR: (A) neuromuscular blocker terms AND intubation terms AND the Cochrane randomised-trial filter, with no setting filter; and (B) (rocuronium AND succinylcholine, or any neuromuscular blocker AND harm terms) AND intubation or ventilation terms AND emergency or critical-care setting terms, excluding case reports. The Cochrane filters are used verbatim except for two documented changes (randomised[tiab] added in PubMed; one Embase line rewritten without a nested field tag, which Ovid rejects, keeping its meaning).

Validation against a reference set of known relevant studies gave 100% recall in both PubMed and Embase, for the development set and for the held-out studies available so far. Held-out validation for non-randomised studies will be completed before screening. Peer review used PRESS 2015: a first pass by a large language model, whose additions were applied and re-validated, and a second review by a co-author was completed on 1 October 2026 without revisions.

**Living surveillance:** PubMed and ClinicalTrials.gov every 3 months (automated); Ovid Embase and WHO ICTRP every 6 months.

## Search strategy (upload)

`search/pubmed.txt` and `search/embase_ovid.txt` (also reproduced in Appendices A and B of the protocol).

## Types of study to be included

**Stratum 1 (all outcomes):**
- Included: randomised controlled trials, whether individually randomised, cluster-randomised or stepped-wedge. Trials randomising a default-agent policy are included and analysed by intention to treat, using the trial's estimate adjusted for cluster and time; they are presented as policy-level evidence and pooled with individually randomised trials only in a sensitivity analysis.
- Excluded: quasi-randomised and crossover trials.

**Stratum 2 (pre-specified serious harms only):**
- Included: comparative non-randomised studies: cohort studies, registries, case–control studies, and secondary analyses of trials in which the neuromuscular blocker was not randomised.
- Excluded: before–after and interrupted time-series comparisons, single-arm studies, case reports and case series.

The two strata are never pooled together. Any language; full reports, preprints and registry results. Conference abstracts are used only to trace full reports.

## Condition or domain / Participants / population

**Included:** adults, as defined by each study, undergoing non-elective tracheal intubation in prehospital or helicopter emergency services, emergency departments, intensive care units or hospital wards. Mixed-age studies qualify only if at least 80% of participants are adults or adult data are reported separately. Rapid sequence induction for surgery classified as emergency or urgent by the study is included in a sensitivity analysis only.

**Excluded:** elective operating-room intubation (including elective rapid sequence induction for aspiration risk), obstetric intubation, paediatric populations, procedural sedation without intubation, tube exchange, and studies restricted to intubation during cardiopulmonary resuscitation.

## Intervention(s), exposure(s)

Rocuronium, any dose, as the neuromuscular blocking agent for intubation. Co-interventions are allowed if they are the same in both arms by design. Arms with planned sugammadex reversal are eligible and flagged.

## Comparator(s) / control

Succinylcholine (suxamethonium), any dose. In non-randomised studies, a comparator group that is not exclusively succinylcholine qualifies only if at least 80% received succinylcholine.

Excluded comparisons:
- neuromuscular blocker versus none;
- other neuromuscular blockers (unless a trial also has rocuronium and succinylcholine arms);
- priming or timing comparisons using the same agent in both arms;
- bundles in which the neuromuscular blocker is one of several differing components;
- dose comparisons within one agent.

## Context

Acutely ill adults outside the elective operating room. Effect modifiers: rocuronium dose (below 1.0 vs 1.0 mg/kg or more) and setting.

## Main outcome(s)

First-attempt intubation success, as defined by each study, from randomised trials.

**Measures of effect:** odds ratio for rocuronium versus succinylcholine (posterior median and 95% credible interval). Absolute risk differences per 1,000 patients, computed for each posterior draw from a model-based baseline (succinylcholine) risk whose posterior is never exactly zero, so uncertainty is carried through even when few events are observed. Posterior probabilities that the odds ratio is above and below 1, and that the absolute difference exceeds the minimal important difference of 5 percentage points in either direction.

## Additional outcome(s)

Each outcome is listed with its minimal important difference (absolute):

| Outcome | Data source | Minimal important difference |
|---|---|---|
| Mortality, time point closest to 28 days | Randomised trials only | 2 percentage points |
| Peri-intubation cardiac arrest | Randomised and non-randomised | 1 percentage point |
| Severe hypoxaemia (SpO2 80% or below) | Randomised | 3 percentage points |
| Any hypoxaemia or desaturation, as defined by each study | Randomised | 3 percentage points |
| Hypotension or cardiovascular collapse | Randomised | 3 percentage points |
| Bradycardia or arrhythmia | Randomised and non-randomised | 1 percentage point |
| Aspiration | Randomised | 1 percentage point |
| Failed intubation requiring a rescue airway | Randomised | 1 percentage point |
| Awareness with paralysis | Randomised and non-randomised | 1 percentage point |
| Hyperkalaemia, anaphylaxis, malignant hyperthermia | Non-randomised, and randomised if reported | 1 percentage point |

Peri-intubation outcomes use each study's time window; outcomes measured over clearly different windows are not pooled. Mortality is not taken from non-randomised studies. The measures of effect are as for the main outcome.

## Data extraction (selection and coding)

Two large language models (LLMs) from different model families act as independent readers (initially GLM 5.3-Flash and Kimi 3.0), and a third LLM adjudicates their disagreements against the source document (initially Claude). Any model may be replaced or upgraded during the review provided the replacement passes the same pre-specified performance gate; such changes are recorded in the changes log and are not protocol amendments.

**Title and abstract screening:**
- Both readers screen every record. Records excluded by both are excluded.
- Disagreements and "unsure" decisions are adjudicated; the adjudicator's unsure decisions go to the PI.
- Checks: every reference-set study must pass screening, and a human reviewer audits a random sample of automated exclusions (200 records excluded by both readers and 50 excluded by the adjudicator). An eligible record found in the audit triggers investigation, re-screening of all automated exclusions at that stage, and a repeat audit.

**Full text:** the readers complete a criterion-by-criterion checklist with quotations, and a human checks every decision.

**Extraction:**
- Two schemas, one for randomised trials and one for non-randomised studies (the latter records the adjusted estimate, covariates, data source and recruitment period).
- Both readers extract independently, disagreements are adjudicated against the source, and a co-author verifies every number.

**Calibration gate:**
- Title and abstract screening: about 120 records (100 random records plus the reference set), screened independently by both authors. A reader must miss no reference randomised trial and at most one enriched eligible study, reach at least 80% specificity, and have fewer than 5% parse failures.
- Full text and extraction: the first four included studies. A reader must reach at least 85% field agreement with no fabricated outcome numbers.
- Readers are replaced if they fail monitoring or are withdrawn.
- Models run at temperature 0; models, versions and dates are logged, and prompts and outputs are archived. Reporting follows the RAISE position statement. Claude also built and validated the search strategies, runs the analysis code, and drafts the GRADE assessments and summary-of-findings tables; the PI reviews every output and makes the final GRADE judgements.

## Risk of bias (quality) assessment

RoB 2 for each outcome of randomised trials, and ROBINS-I (version 2, the release current at the time of assessment) for non-randomised studies. The readers answer the signalling questions with supporting quotations, and the adjudicating model drafts judgements. Both authors review independently and resolve disagreements by discussion.

Certainty of evidence is rated with GRADE for each outcome, separately for randomised and non-randomised evidence. Non-randomised evidence is rated using ROBINS-I (GRADE guidance 18) and integrated following GRADE guidance 24. Imprecision is judged against the minimal important differences using a minimally contextualised approach.

## Strategy for data synthesis

All analyses are Bayesian. The effect measure is the odds ratio for rocuronium versus succinylcholine.

**Randomised trials:** binomial–normal random-effects model on arm-level counts (no continuity corrections). Priors: study baselines N(0, 2.5²); pooled log odds ratio N(0, 1.5²); between-study standard deviation τ half-normal(0.5), following Friede and Röver for few-study meta-analysis.

**Cluster, stepped-wedge and default-policy trials** (e.g. ED-AWARENESS-2): these do not enter the arm-level model. Their cluster- and time-adjusted intention-to-treat log odds ratios are analysed as policy-level evidence and pooled with individually randomised trials only in a sensitivity analysis.

**Non-randomised studies:** normal–normal model on adjusted log odds ratios, with the same priors. Studies at critical risk of bias are described narratively. The two strata are never pooled together.

**Sensitivity analyses:**
- adding emergency-surgery trials;
- excluding trials at high risk of bias;
- per-protocol counts;
- hypoxaemia defined by a relative versus an absolute threshold;
- τ half-normal(0.25) and half-normal(1.0), and an empirical heterogeneity prior;
- a vague prior for the pooled effect;
- frequentist common-effect and REML/Hartung–Knapp models;
- pooling policy-level trials with individually randomised trials.

**Living updates:** each update re-fits all models on the cumulative data with the original priors. No adjustment is made for repeated updates. Funnel plots will not be used (fewer than 10 studies); registry entries are compared with publications.

## Analysis of subgroups or subsets

Rocuronium dose (below 1.0 vs 1.0 mg/kg or more) and setting (prehospital, emergency department, intensive care unit) are examined descriptively with stratum-specific estimates. Dose and setting vary together in the two core trials, so their effects cannot be separated. Subgroup credibility is assessed with ICEMAN.

## Type and method of review

Intervention review; meta-analysis (Bayesian); **living systematic review**.

## Language

English.

## Country

Use the PI's country (from account).

## Review timeline

- **Living systematic review:** yes (tick the box).
- **Anticipated start date:** 1 October 2026.
- **Anticipated completion date of the baseline review:** 31 March 2027.
- **Surveillance:**
  - PubMed and ClinicalTrials.gov every 3 months; Ovid Embase and WHO ICTRP every 6 months.
  - A new eligible randomised trial triggers a full re-analysis and an update within about 3 months; non-randomised harms studies are added in annual batches.
- **Expected first trigger:** ED-AWARENESS-2 (NCT05534243).
- **Retirement:** whichever comes first:
  - no new eligible randomised trial for 3 years after ED-AWARENESS-2 is published;
  - high-certainty evidence for the primary outcome;
  - transition to a network meta-analysis including no neuromuscular blocker once randomised evidence exists (for example INSPIRE, NCT07845305).

## Stage of review at time of this submission

| Stage | Started | Completed |
|---|---|---|
| Preliminary searches | Yes | No |
| Piloting of the study selection process | No | No |
| Formal screening of search results against eligibility criteria | No | No |
| Data extraction | No | No |
| Risk of bias (quality) assessment | No | No |
| Data analysis | No | No |

Note for the form (if free text is allowed): "Search development identified known eligible studies for search validation only; formal screening begins after registration."

## Named contact / organisational affiliation

From the PI's PROSPERO account.

## Review team members

- Fernando G. Zampieri (guarantor; from account)
- Sunny Fong (email required on the form)
- Sean Bagshaw (email required on the form)

## Funding sources / sponsors

None (select "no funding" or equivalent in the dropdown).

## Conflicts of interest

To be declared by each author on the form.

## Collaborators

None.

## Dissemination plans

Baseline review in a peer-reviewed journal that accepts living updates, followed by versioned updates. Code, extracted data and extraction forms will be made public at publication.

## Keywords

rocuronium; succinylcholine; suxamethonium; neuromuscular blockade; rapid sequence intubation; emergency intubation; critical illness; living systematic review; Bayesian meta-analysis; adverse events

## Details of any existing review of the same topic by the same authors

None on this question. Related: induction agents for emergency intubation (PROSPERO CRD420251251225; Crit Care 2026).

## Additional information

The protocol was written with Claude Opus 5.5 (Anthropic), a large language model, working with the PI, who made all design decisions and takes responsibility for the content.

Changes after registration are recorded in a public changes log. Operational changes, such as replacing or upgrading an LLM that passes the performance gate, are routine and are not protocol amendments. Methodological amendments are versioned and updated here.
