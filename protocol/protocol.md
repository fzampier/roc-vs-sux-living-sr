---
title: "Rocuronium versus succinylcholine for emergency tracheal intubation in acutely ill adults: protocol for a living systematic review and Bayesian meta-analysis of randomised trials and non-randomised studies of harms"
author:
  - Fernando G. Zampieri
  - Sunny Fong
  - Sean Bagshaw
date: "Protocol version 1.1 — 6 October 2026 (version 1.0 — 1 October 2026) — PROSPERO CRD420261527371"
---

# Registration

This protocol is registered in the International Prospective Register of Systematic Reviews (PROSPERO) as a living systematic review (CRD420261527371; published 2 October 2026, before screening began). The protocol is reported following PRISMA-P [@prismap2015]. The review will be reported following PRISMA 2020 [@prisma2020], PRISMA-S for the literature search [@prismas2021] and PRISMA-LSR for living updates [@prismalsr2024].

# Use of artificial intelligence in preparing this protocol

This protocol was written with Claude Opus 5.5 (Anthropic), a large language model, working with FGZ in an interactive session on 1 October 2026. The model ran the scoping searches of prior reviews and primary studies, proposed the review design section by section for FGZ's approval, built and validated the search strategies, retrieved and checked every reference against PubMed or its primary source, and drafted the text. FGZ made all design decisions and takes responsibility for the content. Version 1.1 was drafted with the same model, in the same way, on 6 October 2026.

# Authors and contributions

Fernando G. Zampieri (FGZ) conceived the review, designed the methods, will conduct the analyses and is the guarantor. Sunny Fong (SF) peer reviewed the search strategies and will verify screening decisions and extracted data, assess the trustworthiness of randomised trials and review risk-of-bias assessments. Sean Bagshaw (SB) contributes to the interpretation of findings and the critical revision of the protocol and reports. FGZ may take on any of SF's tasks when needed; such substitutions are recorded in the changes log.

# Amendments

Changes after registration are handled in two tiers, both recorded in a public changes log (date, what, why) kept in the review repository and summarised in each report:

- **Operational changes**, such as replacing or upgrading a large language model that passes the performance gate described below, or a change in which author performs a verification task, are routine. They receive one line in the changes log and are not protocol amendments.
- **Methodological amendments**, meaning changes to eligibility criteria, outcomes or analysis methods, are made in a new protocol version and reported on PROSPERO, with the rationale.

**Version 1.1 (6 October 2026).** Adds an assessment of the trustworthiness of every eligible randomised trial with INSPECT-SR [@inspectsr2026] (see Trustworthiness of randomised trials). Trials with serious concerns are excluded, and a sensitivity analysis is restricted to trials with no concerns.

# Support

This review has no external funding. Conflicts of interest will be declared by the authors in the final report.

# Introduction

## Rationale

Emergency tracheal intubation of acutely ill adults carries a high risk of peri-intubation hypoxaemia, haemodynamic collapse and cardiac arrest, and first-attempt success is a central safety target. Guidelines recommend a neuromuscular blocker when a sedative-hypnotic is used for rapid sequence intubation of critically ill adults [@acquisto2023], but the choice between the two agents in common use remains contested. Succinylcholine has a fast onset and short duration but can cause hyperkalaemia, bradyarrhythmias and malignant hyperthermia. Rocuronium avoids these effects but, at standard doses, has a slower onset and a long duration of action, which raises concerns about rescue when intubation fails and about awareness with paralysis when sedation after intubation is delayed.

The main synthesis comparing the two agents is a Cochrane review [@tran2015]. It searched to February 2015 and included 50 trials (4,151 participants) of any age group or clinical setting, most of them elective, with intubating-condition scores as the outcome. Succinylcholine produced excellent intubating conditions more often (risk ratio 0.86, 95% confidence interval 0.81 to 0.92), and no severe adverse outcomes were reported. This evidence is indirect for acutely ill adults and predates the largest emergency trial. In CURASMUR, 1,248 adults intubated out of hospital were randomised to rocuronium 1.2 mg/kg or succinylcholine 1 mg/kg; first-attempt success was 74.6% versus 79.4%, and non-inferiority of rocuronium was not shown [@guihard2019]. In an intensive care unit trial of 401 critically ill adults, desaturation and failed first attempts did not differ between the agents [@marsch2011].

Evidence on harms in emergency settings comes largely from non-randomised studies, which are heavily confounded by indication. In a large emergency department registry, first-pass success (87.0% vs 87.5%) and any adverse event (14.7% vs 14.8%) were similar for succinylcholine and rocuronium [@april2018]. In a secondary analysis of two randomised trials in which the neuromuscular blocker was not randomised, severe complications occurred in 14.1% of patients given succinylcholine and 24.5% of those given rocuronium, yet the adjusted odds ratio for succinylcholine versus rocuronium was 0.88 [@demasi2024]. Rocuronium exposure was associated with awareness with paralysis in emergency department patients [@fuller2022; @pappal2021], and in a secondary analysis of CURASMUR rocuronium was independently associated with peri-intubation cardiac arrest [@giljardine2022].

A 2026 systematic review addressed whether to use a neuromuscular blocker at all in critically ill adults outside the operating room and found only non-randomised studies; it explicitly identified comparisons between neuromuscular blocking agents as a research priority [@mendes2026]. A review of neuromuscular blocker avoidance was based on intubation in the operating room [@lundstrom2017], and a registered review protocol addresses avoidance during video laryngoscopy in adults [@creutzburg2025]. No review restricted to acutely ill adults has pooled the randomised evidence on the choice between rocuronium and succinylcholine, or pooled serious harms by agent, with certainty ratings.

New evidence is expected. ED-AWARENESS-2, a stepped-wedge trial of succinylcholine as the default agent in emergency departments, is under way [@nct05534243; @edawareness2protocol], and other emergency intubation trials are registered. Because the question is a priority for practice, the evidence is uncertain and new studies are likely, the review is designed as a living systematic review [@elliott2017].

## Objectives

1. To estimate the effect of rocuronium compared with succinylcholine on first-attempt intubation success in acutely ill adults undergoing rapid sequence or emergency tracheal intubation.
2. To estimate their effects on mortality, peri-intubation cardiac arrest, hypoxaemia, hypotension or cardiovascular collapse, bradycardia or arrhythmia, aspiration, failed intubation requiring a rescue airway, and awareness with paralysis.
3. To estimate the risk of serious harms specific to these drugs (cardiac arrest, hyperkalaemia, bradycardia or arrhythmia, anaphylaxis, awareness with paralysis, malignant hyperthermia), using comparative non-randomised studies where randomised evidence is sparse.
4. To keep these estimates current through pre-specified living updates.

# Methods

## Eligibility criteria

Evidence is organised in two strata that are never pooled together: randomised controlled trials (stratum 1), which inform all outcomes, and comparative non-randomised studies (stratum 2), which inform a pre-specified list of serious harms only.

**Table 1. Criteria for both strata**

| Element | Include | Exclude |
|------|----------------|----------------|
| Population | Adults, as defined by each study (mixed-age studies only if at least 80% of participants are adults or adult data are reported separately), undergoing non-elective tracheal intubation in the prehospital setting (including helicopter emergency medical services), emergency department, intensive care unit or hospital ward | Elective operating-room intubation; obstetric intubation (including caesarean section); paediatric populations; procedural sedation without intubation; tube exchange; studies restricted to intubation during cardiopulmonary resuscitation (studies with mixed populations remain eligible) |
| Emergency surgery | Rapid sequence induction for surgery that the study classifies as emergency or urgent; included in a sensitivity analysis only | Elective surgery in which rapid sequence induction is used only because of aspiration risk (for example reflux, obesity or diabetes) |
| Mixed elective and emergency populations | Eligible only if data for the emergency population are reported separately | |
| Reports | Any language; full reports, preprints and results posted on trial registries | Animal, cadaver, manikin, simulation and volunteer studies; conference abstracts (used only to trace full reports) |

**Table 2. Stratum 1: randomised controlled trials**

| Element | Include | Exclude |
|------|----------------|----------------|
| Design | Individually randomised, cluster-randomised and stepped-wedge trials | Quasi-randomised trials (allocation by alternation, date or order of arrival); crossover trials |
| Comparison | Rocuronium (any dose) versus succinylcholine (any dose) for intubation. Trials randomising a default-agent policy (for example ED-AWARENESS-2) are eligible and analysed by intention to treat as policy-level evidence (see Data synthesis). Arms with planned sugammadex reversal are eligible and flagged | Neuromuscular blocker versus none; other neuromuscular blockers, unless the trial also has rocuronium and succinylcholine arms (only those arms are used); priming or timing comparisons using the same agent in both arms; bundles in which the neuromuscular blocker is one of several components that differ between arms |
| Co-interventions | Allowed if the same in both arms by design | |
| Multi-arm trials | Rocuronium arms are combined for the main comparison; for the dose effect-modifier analysis the shared succinylcholine arm is split between dose groups, following the Cochrane Handbook [@cochranehandbook] | |
| Outcomes | Not an eligibility criterion. Trials reporting none of the review outcomes are included, listed, and considered in the assessment of missing results | |
| Linked reports | Secondary publications of an eligible trial are collated with the parent trial, using data by randomised arm only | |
| Trustworthiness | | Trials judged to have serious concerns with INSPECT-SR (see Trustworthiness of randomised trials) |

**Table 3. Stratum 2: comparative non-randomised studies (harms only)**

| Element | Include | Exclude |
|------|----------------|----------------|
| Design | Prospective or retrospective cohort studies and registries; case–control studies; secondary analyses of trials of other interventions in which the neuromuscular blocker was not randomised | Before–after and interrupted time-series comparisons, in which the agent changes with the time period; single-arm incidence studies; case reports and case series |
| Exposure | Rocuronium versus succinylcholine as the neuromuscular blocker for intubation. If the comparator group is not exclusively succinylcholine, the study is eligible only if at least 80% of that group received succinylcholine (stated or inferable) | Neuromuscular blocker versus none; dose comparisons within one agent |
| Outcomes | Data on at least one of: peri-intubation cardiac arrest, hyperkalaemia, bradycardia or arrhythmia, anaphylaxis, awareness with paralysis, malignant hyperthermia | Studies reporting only mortality, length of stay or other outcomes not on this list |
| Effect estimates | Adjusted estimates are pooled; studies reporting only crude comparisons are included and described narratively | |
| Overlapping data sources | All reports are retained at screening; at synthesis, one report per outcome is used per data source (the largest, then the most recent) | |

## Information sources

MEDLINE (via PubMed) and Embase (via Ovid) are searched from inception, without language or date restrictions. ClinicalTrials.gov and the WHO International Clinical Trials Registry Platform are searched for ongoing, completed and unpublished trials. Reference lists of included studies and relevant reviews are screened, and forward citations of included studies are identified. Conference abstracts are used only to trace full reports. The Cochrane Central Register of Controlled Trials is not searched separately because its trial records are derived mainly from MEDLINE and Embase [@cochranetechsupp]. The baseline searches were run on 1 October 2026: PubMed (2,809 records) and Embase (Ovid segment 1974 to 2026 September 29; 15,897 records). Later searches follow the living review plan.

## Search strategy

The strategy combines two blocks with OR. Block A targets randomised trials: neuromuscular blocker terms (rocuronium, succinylcholine and class terms) AND intubation terms AND the Cochrane highly sensitive filter for randomised trials. It has no setting filter, because trials of emergency surgery or mixed populations do not always describe their setting in the title or abstract, and setting is therefore judged at screening. Block B targets non-randomised studies of harms: (rocuronium AND succinylcholine, or any neuromuscular blocker AND harm terms) AND (intubation or mechanical ventilation terms) AND emergency, prehospital or critical care terms, excluding case reports. The Cochrane filters are used verbatim except for two documented changes (`randomised[tiab]`, the British spelling, added in PubMed; and one Embase line rewritten without a nested field tag, which Ovid rejects, keeping its meaning): the 2008 PubMed sensitivity- and precision-maximising version and the 2023 Ovid Embase version [@cochranetechsupp]. Full strategies are given in Appendices A and B.

The PubMed strategy was validated against a reference set of studies known to be relevant. The development set comprised 13 reports of 12 studies identified during scoping: 4 randomised trials (2 of them in emergency surgery) plus a secondary report of one trial, and 8 non-randomised studies. A held-out set was identified only through PubMed citation links of seed papers and was screened without keyword pre-filtering. It contributed 2 eligible emergency-surgery trials and 3 non-randomised studies whose eligibility could not be confirmed from the abstract. The baseline PubMed and Embase searches each retrieved every reference study (recall 100% in each group). The pre-specified stopping rule is 100% recall for randomised trials and at least 95% for non-randomised studies in the held-out set. Held-out validation for non-randomised studies will be completed before screening starts, using reference lists that are not available through PubMed.

No information specialist is involved. The strategies were peer reviewed against the PRESS 2015 checklist [@press2016] in two passes. In the first pass, by a large language model (Claude), additions were applied and re-validated. The second review, by SF, was completed on 1 October 2026 without revisions; the completed PRESS form is kept in the review repository. Any refinement made before screening is recorded in the changes log.

## Study records

### Data management

Records are deduplicated by DOI, PubMed identifier and normalised title, and near-duplicates are checked by hand. Screening decisions, extracted data, prompts and analysis code are version-controlled in the review repository. Full-text articles are stored privately and are not redistributed.

### Selection process

Titles and abstracts are screened independently by two large language model readers against the eligibility criteria, each giving a decision (include, exclude or unsure) and a reason. Records excluded by both readers are excluded. Any disagreement or "unsure" decision is adjudicated by a third model against the record; records the adjudicator marks as unsure go to FGZ. Two checks protect sensitivity: every study in the search reference set must pass title and abstract screening, and a human reviewer (FGZ or SF) audits a random sample of automated exclusions: 200 records excluded by both readers and 50 records excluded by the adjudicator. If the audit finds an eligible record, the cause is investigated and corrected, all automated exclusions at that stage are re-screened, and the audit is repeated on a new random sample. Abstracts missing from database records are retrieved from PubMed with DOI verification; otherwise the record is judged on its title, leaning towards inclusion.

At full text, both readers complete an eligibility checklist with one row per criterion (met, not met or unclear), each with a supporting quotation and page number. Disagreements are adjudicated against the source, and a human reviewer (FGZ or SF) checks every full-text decision. Randomised trials that meet the eligibility criteria are then assessed for trustworthiness before data extraction and risk-of-bias assessment. Reasons for exclusion, including serious trustworthiness concerns, are reported in a PRISMA flow diagram.

### Data collection process

Data are extracted with two schemas, one for randomised trials and one for non-randomised studies (see Data items). Both readers extract independently from the full text, supplements and trial registry records; the models read page images, which allows extraction from reports in any language. Disagreements are adjudicated against the source, rendering page images for values reported only in figures. SF then verifies every extracted number against the source. Multiple reports of the same study are collated, and published corrections, errata and retractions linked to each included report are retrieved and applied before extraction.

### Use of large language models

Two large language models (LLMs) from different model families act as independent readers (initially GLM 5.3-Flash and Kimi 3.0), and a third LLM adjudicates their disagreements against the source document (initially Claude). Any model may be replaced or upgraded during the review provided the replacement passes the same pre-specified performance gate; such changes are recorded in the changes log and are not protocol amendments.

**Calibration gate.** Before each stage is used at scale, each reader is scored against a human reference standard, and the adjudicator is scored on the same sets.

| Stage | Calibration set | A reader passes if |
|------|----------------|----------------|
| Title and abstract | 100 records drawn at random from the deduplicated search results, plus all reference-set studies (about 120 records), screened independently by FGZ and SF; disagreements are resolved by discussion and the agreement (kappa) is reported | It misses no reference-set randomised trial and at most one enriched eligible study; specificity is at least 80%; fewer than 5% of outputs fail to parse |
| Full text and extraction | The first four included studies, verified by SF | Field-level agreement with the verified data is at least 85%, and no outcome number is fabricated |

If the adjudicator fails the gate at a stage, adjudication at that stage passes to FGZ.

**Monitoring and replacement.** A reader is replaced if the investigation of a miss found in the human audit attributes the miss to that reader, if more than 5% of its outputs fail to parse or time out after retries, or if the model is withdrawn. Version updates are re-scored automatically on the existing calibration sets, without further human work, and use continues if the gate is passed. Replacements follow a planned order of preference: DeepSeek (current release), then Qwen3.8-Flash-Next run locally, then another model family. A replacement must come from a different model family than the remaining reader, must pass the same gate, and re-processes every record the replaced reader handled at that stage.

**Other uses.** Claude also built and validated the search strategies, runs the analysis code, prepares the material for the trustworthiness assessment (see below) without making judgements, and drafts the GRADE assessments and summary-of-findings tables; FGZ reviews every output and makes the final GRADE judgements.

**Reproducibility and reporting.** Models are run at temperature 0. Model names, versions, providers and run dates are logged with every run. Prompts and schemas are version-controlled, and raw model outputs are archived. Use of artificial intelligence is reported transparently, following the RAISE position statement [@raise]. Reader accuracy against the human-verified final data will be reported as a secondary methodological result.

## Data items

For randomised trials: study identification and registration; design, setting (prehospital, emergency department, intensive care unit, ward, emergency surgery), country and number of sites; eligibility criteria; numbers randomised and analysed per arm; age, sex, indication for intubation, severity of illness, baseline haemodynamics and vasopressor use; the agent and dose in every arm (including arms not used in this review, to allow a future network meta-analysis); induction agent, opioid and other co-interventions; laryngoscope type, operator profession and experience, preoxygenation and sugammadex availability or use; outcome definitions, time windows and arm-level counts for every review outcome; and the information needed for risk-of-bias assessment. For cluster-randomised and stepped-wedge trials, additionally: the number of clusters and periods, the intracluster correlation coefficient, the adjusted effect estimate and the model used (including adjustment for time), and the proportion of patients who received each agent under each condition.

For non-randomised studies, additionally: design and data source (registry, database or trial), recruitment period and sites (used to detect overlapping populations), the composition of the comparator group, the effect measure (odds ratio, risk ratio or hazard ratio), the adjusted and unadjusted estimates with confidence intervals, the adjustment method and the full covariate set.

## Outcomes and prioritisation

The primary outcome is **first-attempt intubation success**, as defined by each study. Secondary outcomes are listed below with the minimal important differences used to judge imprecision and to report posterior probabilities.

| Outcome | Strata | Minimal important difference |
|------|------|------|
| First-attempt intubation success (primary) | Randomised | 5 percentage points |
| Mortality at the time point closest to 28 days | Randomised | 2 percentage points |
| Peri-intubation cardiac arrest | Randomised and non-randomised | 1 percentage point |
| Severe hypoxaemia (SpO~2~ ≤80%) | Randomised | 3 percentage points |
| Any hypoxaemia or desaturation, as defined by each study | Randomised | 3 percentage points |
| Hypotension or cardiovascular collapse | Randomised | 3 percentage points |
| Bradycardia or arrhythmia | Randomised and non-randomised | 1 percentage point |
| Aspiration | Randomised | 1 percentage point |
| Failed intubation requiring a rescue airway (supraglottic device or surgical airway) | Randomised | 1 percentage point |
| Awareness with paralysis | Randomised and non-randomised | 1 percentage point |
| Hyperkalaemia; anaphylaxis; malignant hyperthermia | Non-randomised (and randomised if reported) | 1 percentage point |

Peri-intubation outcomes use the time window defined by each study; outcomes measured over clearly different windows are not pooled. Mortality is not taken from non-randomised studies, because confounding by indication is too severe for a valid comparison. Length of stay, ventilator-free and intensive care-free days, intubating-condition scores, time to intubation and number of attempts are not review outcomes: the first two have no plausible pathway from a single induction dose other than the peri-intubation events already captured, and the others are surrogates or largely duplicate the primary outcome. They are reported in the table of study characteristics where available.

The summary-of-findings table presents seven outcomes: first-attempt success, mortality, cardiac arrest, severe hypoxaemia, hypotension or cardiovascular collapse, awareness with paralysis and hyperkalaemia.

## Trustworthiness of randomised trials

Every randomised trial that meets the eligibility criteria is assessed for trustworthiness with INSPECT-SR [@inspectsr2026] after full-text eligibility and before data extraction and risk-of-bias assessment, as the tool's developers recommend. INSPECT-SR identifies problematic trials, whether through misconduct or critical error; it does not assess risk of bias, and a judgement of concern is not an accusation of misconduct. The tool has 21 checks in four domains. Each domain, and the trial overall, is judged to have no concerns, some concerns or serious concerns, following the tool's guidance document.

FGZ and SF assess each trial independently and reach consensus by discussion. For each trial, Claude prepares a support file: a search for post-publication notices (expressions of concern, corrections and retractions), the trial registration records compared with the report, and recomputation of the statistics that can be checked from the reported data, such as p-values from reported counts. Claude makes no judgement. The assessment uses the report, its supplements, registry records and post-publication notices; trial authors are not contacted.

Trials with serious concerns are excluded from all analyses; they are listed with the reasons for the judgement. Trials with some concerns are included, and a sensitivity analysis restricts each analysis to trials with no concerns (see Data synthesis). Domain and overall judgements, with their reasons, are reported for every trial. INSPECT-SR applies to randomised trials only, so non-randomised studies are not assessed with it. Trials added at living updates are assessed in the same way.

## Risk of bias in individual studies

Randomised trials are assessed with RoB 2 for each outcome [@rob2], and non-randomised studies with ROBINS-I [@robinsi], using version 2 (the release current at the time of assessment) [@robinsiv2]. Both readers answer the signalling questions with supporting quotations; the adjudicating model applies the tool's algorithm and drafts the domain and overall judgements. SF and FGZ review the judgements independently, which provides two independent assessments, and resolve disagreements by discussion.

## Data synthesis

All analyses are Bayesian. The effect measure is the odds ratio for **rocuronium versus succinylcholine**; an odds ratio greater than 1 means higher odds of the outcome with rocuronium.

**Randomised trials** are pooled with a binomial–normal random-effects model on arm-level counts, which handles zero cells without continuity corrections. For trial $i$:

$$\operatorname{logit}(p_{i,\mathrm{SUX}})=\alpha_i,\qquad \operatorname{logit}(p_{i,\mathrm{ROC}})=\alpha_i+\theta_i,\qquad \theta_i\sim N(\mu,\tau^2)$$

with priors $\alpha_i \sim N(0, 2.5^2)$, $\mu \sim N(0, 1.5^2)$ (weakly informative) and $\tau \sim$ half-normal(0.5) on the log-odds-ratio scale, an approach suited to meta-analyses of few studies [@friede2017; @rover2021]. Models are fitted with brms [@brms2017].

**Cluster, stepped-wedge and default-policy trials** compare a strategy rather than the agent each patient received, and their analysis must account for clustering and, in stepped-wedge designs, for calendar time. They therefore do not enter the arm-level binomial–normal model. We use each trial's intention-to-treat effect estimate adjusted for clustering (and, for stepped-wedge designs, for time period), as a log odds ratio with its standard error. If a cluster-randomised parallel trial reports only unadjusted counts, its effective sample size is reduced by a design effect based on the reported intracluster correlation coefficient (or an external estimate, varied in sensitivity analysis), following the Cochrane Handbook [@cochranehandbook]; a stepped-wedge trial without a time-adjusted estimate is described narratively and not pooled. Default-policy trials are oriented so that the odds ratio compares the condition with more rocuronium use (usual care or a rocuronium default) with the succinylcholine-default condition. They are presented as a separate subgroup of policy-level randomised evidence and are pooled with individually randomised trials only in a sensitivity analysis, using a normal–normal model on log odds ratios, because crossover between agents dilutes the policy contrast. The proportion of patients receiving each agent under each condition is reported, and the indirectness of a policy comparison is considered in the GRADE assessment.

**Non-randomised studies** are pooled with a normal–normal random-effects model on adjusted log odds ratios and their standard errors, with the same priors for $\mu$ and $\tau$, using bayesmeta [@bayesmeta2020]. For rare outcomes, adjusted risk ratios and hazard ratios are treated as approximations of the odds ratio; this assumption is stated with the results. Studies at critical risk of bias are described narratively and not pooled.

**Reporting.** For each outcome we report the posterior median odds ratio with its 95% credible interval, the posterior probabilities that the odds ratio is greater than 1 and less than 1, and the posterior probabilities that the absolute difference exceeds the minimal important difference in each direction. Absolute effects are computed for each posterior draw as $p_1 - p_0$, with $p_1 = \operatorname{expit}(\operatorname{logit}(p_0) + \log \mathrm{OR})$, where $p_0$, the baseline (succinylcholine) risk, is drawn from its own posterior: a binomial–normal random-effects model of succinylcholine-arm event counts across included randomised trials (logit-scale mean N(0, 2.5^2^), between-study standard deviation half-normal(1)), or, for harms informed only by non-randomised studies, of comparator-group counts in those studies. Because this posterior is never exactly zero, absolute effects carry the full uncertainty even when few or no events are observed. They are reported per 1,000 patients with 95% credible intervals; when fewer than five baseline events are observed in total, absolute effects are also shown at fixed illustrative baseline risks of 0.1%, 1% and 5%. Intention-to-treat counts are preferred.

**Effect modifiers.** Rocuronium dose (below 1.0 mg/kg vs 1.0 mg/kg or more) and setting are pre-specified effect modifiers, examined descriptively with stratum-specific estimates and without meta-regression. In the two core trials dose and setting vary together (1.2 mg/kg out of hospital; 0.6 mg/kg in intensive care), so their effects cannot be separated. The credibility of any subgroup claim is assessed with ICEMAN [@iceman2020].

**Sensitivity analyses.** (1) Adding emergency-surgery trials. (2) Excluding trials at high risk of bias. (3) Per-protocol rather than intention-to-treat counts, where reported (for example, CURASMUR's per-protocol primary analysis). (4) Hypoxaemia defined by a relative fall versus an absolute threshold. (5) Alternative heterogeneity priors: half-normal(0.25), half-normal(1.0) and an empirical prior [@turner2015]. (6) A vague prior for $\mu$, N(0, 10^2^). (7) Frequentist common-effect (Mantel–Haenszel) and random-effects (restricted maximum likelihood with Hartung–Knapp adjustment) models. (8) Pooling policy-level (default-agent) trials with individually randomised trials. (9) Restricting to randomised trials judged to have no trustworthiness concerns with INSPECT-SR.

**Living updates.** At each update all models are re-fitted on the full cumulative dataset with the original priors. The posterior of an earlier version is never used as the prior for the next, because this would count the same data twice. No adjustment for repeated updating is needed, because the posterior is valid at every look.

## Meta-biases

With fewer than ten studies per outcome expected, funnel plots and tests for small-study effects will not be used. Selective reporting is assessed by comparing trial registry entries and protocols with publications, by searching trial registries for completed but unpublished trials, and by considering trials that measured but did not report review outcomes in the assessment of missing results.

## Confidence in cumulative evidence

Certainty is rated with GRADE for each outcome, separately for randomised and non-randomised bodies of evidence. Non-randomised evidence is rated using ROBINS-I, as set out in GRADE guidance 18, and the starting level is stated explicitly [@grade18]. Integration of randomised and non-randomised evidence in the summary-of-findings table follows GRADE guidance 24 [@grade24]. Imprecision is judged against the minimal important differences above, using a minimally contextualised approach [@grade34].

## Living review plan

| Element | Plan |
|------|----------------|
| Surveillance | PubMed and ClinicalTrials.gov are searched every 3 months (automated). Ovid Embase and WHO ICTRP are searched every 6 months. New records go through the same selection and extraction process; humans handle only newly included studies |
| Triggers | A new eligible randomised trial leads to full re-analysis and a published update within about 3 months. New eligible non-randomised harms studies are batched into an annual update. If no new eligible study is found, one line is added to the changes log |
| Expected first trigger | ED-AWARENESS-2 (primary completion expected March 2027) [@nct05534243], analysed by intention to treat in stratum 1 as policy-level evidence, using its cluster- and time-adjusted estimate (see Data synthesis). OSETIM [@nct05539391] is expected to be ineligible, because it randomises a bundle in which the neuromuscular blocker is one of several components |
| Re-analysis | Full cumulative re-fit with the original priors; GRADE and the summary-of-findings table are refreshed at each published update |
| Retirement | Living mode ends at whichever comes first: (a) no new eligible randomised trial for 3 years after ED-AWARENESS-2 is published; (b) high-certainty evidence for the primary outcome; (c) the question moving into a network meta-analysis (below). Retirement is announced in the last update and noted on PROSPERO |
| Versions | A baseline publication followed by numbered versions, each with a short summary of what changed; the repository keeps the data and outputs of every version |

When randomised evidence on intubation without a neuromuscular blocker becomes available in acutely ill adults (for example INSPIRE [@nct07845305]), the review may transition into a network meta-analysis of no neuromuscular blocker, rocuronium and succinylcholine. That change of scope would be a methodological amendment. Because the agent and dose are extracted for every trial arm, this transition remains feasible.

# Ethics and dissemination

The review uses published aggregate data only, so ethics approval is not required. The baseline review will be submitted to a peer-reviewed journal that accepts living updates, and later versions will be published as updates. Analysis code, extracted data and extraction forms will be made publicly available at publication; full-text articles will not be redistributed.

# References

::: {#refs}
:::

# Appendix A: PubMed search strategy

Searched via NCBI E-utilities on 2026-10-01 at 20:09:21 (time zone of the search computer). No language or date limits. Lines #4–#7 implement the Cochrane sensitivity- and precision-maximising filter for PubMed (2008 revision), with `randomised[tiab]` added. Final result: line #16, 2,809 records.

`#1: "Rocuronium"[Mesh] OR rocuronium[tiab] OR zemuron[tiab] OR esmeron[tiab] OR "Succinylcholine"[Mesh] OR succinylcholine[tiab] OR suxamethonium[tiab] OR "succinyl choline"[tiab] OR anectine[tiab] OR quelicin[tiab] OR scoline[tiab]`

*Records: 12,399*

`#2: "Neuromuscular Blocking Agents"[Mesh] OR "neuromuscular block*"[tiab] OR "neuromuscular blocking"[tiab] OR paralytic*[tiab] OR "muscle relaxant*"[tiab]`

*Records: 37,189*

`#3: "Intubation, Intratracheal"[Mesh] OR "Rapid Sequence Induction and Intubation"[Mesh] OR "Airway Management"[Mesh] OR intubat*[tiab] OR "rapid sequence"[tiab] OR "rapid-sequence"[tiab] OR RSI[tiab] OR "crash induction"[tiab] OR laryngoscop*[tiab] OR "airway management"[tiab]`

*Records: 212,789*

`#4: randomized controlled trial[pt] OR controlled clinical trial[pt] OR randomized[tiab] OR randomised[tiab] OR placebo[tiab]`

*Records: 1,379,870*

`#5: clinical trials as topic[mesh:noexp] OR randomly[tiab] OR trial[ti]`

*Records: 988,227*

`#6: #4 OR #5`

*Records: 1,899,610*

`#7: animals[mh] NOT humans[mh]`

*Records: 5,504,344*

`#8: ((#1 OR #2) AND #3 AND #6) NOT #7`

*Records: 2,027*

`#9: "Respiration, Artificial"[Mesh] OR "mechanically ventilated"[tiab] OR "mechanical ventilation"[tiab]`

*Records: 147,468*

`#10: "Hyperkalemia"[Mesh] OR hyperkal*[tiab] OR potassium[tiab] OR "Anaphylaxis"[Mesh] OR anaphyla*[tiab] OR "Malignant Hyperthermia"[Mesh] OR "malignant hyperthermia"[tiab] OR awareness[tiab] OR "Heart Arrest"[Mesh] OR "cardiac arrest"[tiab] OR "Bradycardia"[Mesh] OR bradycard*[tiab] OR "Arrhythmias, Cardiac"[Mesh] OR arrhythm*[tiab] OR dysrhythm*[tiab] OR asystol*[tiab] OR awake*[tiab] OR allerg*[tiab]`

*Records: 1,189,138*

`#11: "Drug-Related Side Effects and Adverse Reactions"[Mesh] OR "adverse event*"[tiab] OR "adverse effect*"[tiab] OR "side effect*"[tiab] OR complication*[tiab] OR safety[tiab]`

*Records: 3,039,080*

`#12: "Emergency Service, Hospital"[Mesh] OR "Emergency Medical Services"[Mesh] OR "Emergency Medicine"[Mesh] OR emergenc*[tiab] OR prehospital[tiab] OR "pre-hospital"[tiab] OR "out-of-hospital"[tiab] OR paramedic*[tiab] OR helicopter*[tiab] OR "air medical"[tiab] OR aeromedical[tiab] OR HEMS[tiab] OR ambulance*[tiab] OR resuscitat*[tiab]`

*Records: 805,754*

`#13: "Intensive Care Units"[Mesh] OR "Critical Illness"[Mesh] OR "Critical Care"[Mesh] OR "critically ill"[tiab] OR "critical illness"[tiab] OR "intensive care"[tiab] OR ICU[tiab] OR "acutely ill"[tiab] OR "Wounds and Injuries"[Mesh] OR trauma*[tiab]`

*Records: 1,778,442*

`#14: ("Rocuronium"[Mesh] OR rocuronium[tiab]) AND ("Succinylcholine"[Mesh] OR succinylcholine[tiab] OR suxamethonium[tiab])`

*Records: 585*

`#15: ((#14 OR ((#1 OR #2) AND (#10 OR #11))) AND (#3 OR #9) AND (#12 OR #13)) NOT ("Case Reports"[pt] OR #7)`

*Records: 936*

`#16: #8 OR #15`

*Records: 2,809*

# Appendix B: Ovid Embase search strategy

Run by FGZ on 1 October 2026 in Embase 1974 to 2026 September 29 (Ovid): 15,897 records. Lines 28–62 are the Cochrane Embase filter for Ovid (2023 revision), renumbered from lines 1–35, with line 50 written without a nested field tag because Ovid rejects it as published. Final result: line 64. For entry in Ovid, the strategy was run as a logically identical 24-line form: concept blocks merged into single statements, and the filter's exclusion lines entered separately. Both forms are in the review repository.

`1 exp rocuronium/`

`2 (rocuronium or zemuron or esmeron).ti,ab,kw.`

`3 exp suxamethonium/`

`4 (succinylcholine or suxamethonium or succinyl choline or anectine or quelicin or scoline).ti,ab,kw.`

`5 exp neuromuscular blocking agent/`

`6 (neuromuscular block* or paralytic* or muscle relaxant*).ti,ab,kw.`

`7 or/1-6`

`8 exp intubation/`

`9 (intubat* or rapid sequence or rapid-sequence or RSI or crash induction or laryngoscop* or airway management).ti,ab,kw.`

`10 8 or 9`

`11 7 and 10`

`12 exp artificial ventilation/`

`13 (mechanically ventilated or mechanical ventilation).ti,ab,kw.`

`14 (1 or 2) and (3 or 4)`

`15 exp hyperkalemia/ or exp anaphylaxis/ or exp malignant hyperthermia/ or exp heart arrest/ or exp bradycardia/ or exp heart arrhythmia/ or exp adverse drug reaction/`

`16 (hyperkal* or potassium or anaphyla* or awareness or malignant hyperthermia or cardiac arrest or heart arrest or bradycard* or arrhythm* or dysrhythm* or asystol* or awake* or allerg*).ti,ab,kw.`

`17 (adverse event* or adverse effect* or side effect* or complication* or safety).ti,ab,kw.`

`18 7 and (15 or 16 or 17)`

`19 14 or 18`

`20 exp emergency ward/ or exp emergency health service/ or exp emergency care/ or exp intensive care unit/ or exp intensive care/ or exp critical illness/`

`21 (emergenc* or prehospital or pre-hospital or out-of-hospital or paramedic* or helicopter* or air medical or aeromedical or HEMS or ambulance* or resuscitat*).ti,ab,kw.`

`22 (critically ill or critical illness or intensive care or ICU or acutely ill or trauma*).ti,ab,kw.`

`23 20 or 21 or 22`

`24 19 and (10 or 12 or 13) and 23`

`25 case report/`

`26 (exp animal/ or nonhuman/) not exp human/`

`27 24 not (25 or 26)`

`28 exp randomized controlled trial/`

`29 controlled clinical trial/`

`30 random$.ti,ab.`

`31 randomization/`

`32 intermethod comparison/`

`33 placebo.ti,ab.`

`34 (compare OR compared OR comparison).ti,ab.`

`35 ((evaluated OR evaluate OR evaluating OR assessed OR assess) AND (compare OR compared OR comparing OR comparison)).ab.`

`36 (open adj label).ti,ab.`

`37 ((double OR single OR doubly OR singly) adj (blind OR blinded OR blindly)).ti,ab.`

`38 double blind procedure/`

`39 parallel group$1.ti,ab.`

`40 (crossover OR cross over).ti,ab.`

`41 ((assign$ OR match OR matched OR allocation) adj5 (alternate OR group$1 OR intervention$1 OR patient$1 OR subject$1 OR participant$1)).ti,ab.`

`42 (assigned OR allocated).ti,ab.`

`43 (controlled adj7 (study OR design OR trial)).ti,ab.`

`44 (volunteer OR volunteers).ti,ab.`

`45 human experiment/`

`46 trial.ti.`

`47 or/28-46`

`48 (random$ adj sampl$ adj7 ("cross section$" OR questionnaire$1 OR survey$ OR database$1)).ti,ab. NOT (comparative study/ OR controlled study/ OR randomi?ed controlled.ti,ab. OR randomly assigned.ti,ab.)`

`49 cross-sectional study/ NOT (exp randomized controlled trial/ OR controlled clinical trial/ OR controlled study/ OR randomi?ed controlled.ti,ab. OR control group$1.ti,ab.)`

`50 (((case adj control$) and random$) not randomi?ed controlled).ti,ab.`

`51 systematic review.ti,ab. NOT (trial OR study).ti.`

`52 (nonrandom$ NOT random$).ti,ab.`

`53 "random field$".ti,ab.`

`54 (random cluster adj3 sampl$).ti,ab.`

`55 (review.ab. AND review.pt.) NOT trial.ti.`

`56 "we searched".ab. AND (review.ti. OR review.pt.)`

`57 "update review".ab.`

`58 (databases adj4 searched).ab.`

`59 (rat OR rats OR mouse OR mice OR swine OR porcine OR murine OR sheep OR lambs OR pigs OR piglets OR rabbit OR rabbits OR cat OR cats OR dog OR dogs OR cattle OR bovine OR monkey OR monkeys OR trout OR marmoset$1).ti. AND animal experiment/`

`60 animal experiment/ NOT (human experiment/ OR human/)`

`61 or/48-60`

`62 47 NOT 61`

`63 11 and 62`

`64 27 or 63`
