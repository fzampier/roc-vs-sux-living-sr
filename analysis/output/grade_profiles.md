# GRADE evidence profiles

Built by `python3 scripts/grade.py report` from `analysis/grade/inputs.csv` and `analysis/grade/judgements.csv` (plan `docs/superpowers/plans/2026-11-09-grade.md`).

- Claude drafted every judgement and FGZ made the final ones (protocol, Use of large language models). The judgement shown is FGZ's; where it differs from Claude's draft, the draft is given in brackets. The reason is Claude's where FGZ accepted the draft, otherwise FGZ's.
- Randomised and non-randomised bodies are rated separately; non-randomised bodies start at High with ROBINS-I V2 (GRADE 18). Imprecision is judged against the MID with the 95% interval of the risk difference (GRADE 34; plan rulings 5 and 10).
- OR: rocuronium vs succinylcholine. RD: rocuronium minus succinylcholine per 1,000 patients. Posterior median and 95% credible interval of the primary Bayesian analysis.

## First-attempt intubation success: MID 50 per 1,000

### Randomised trials

- Trials: 1,631 participants, 1,278 events. Counts, rocuronium vs succinylcholine: CURASMUR 456/613 vs 489/617; Marsch 2011 165/201 vs 168/200.
- Risk of bias: CURASMUR: Low; Marsch 2011: Some concerns.
- INSPECT-SR: CURASMUR: No concerns; Marsch 2011: Some concerns.
- Primary analysis: OR 0.80 (0.48 to 1.47); risk with succinylcholine 808 per 1,000; RD −35.5 (−144.7 to 55.4) per 1,000; P(important benefit) 0.03, P(important harm) 0.34.
- CURASMUR alone (sensitivity analysis 9): RD −47.8 (−103.1 to −0.8) per 1,000 (trivial; primary trivial).
- Sensitivity analysis 1: k=4 (curasmur, larsen2005, marsch2011, sluga2005): OR 0.84 (0.57 to 1.42); RD −16.7 (−80.5 to 31.2).

| Domain | Judgement | Reason |
|---|---|---|
| Start | high | Randomised trials (CURASMUR, Marsch 2011; 1,631 participants). |
| Risk of bias | not serious | Ruling 3 not triggered: Marsch 2011 Some concerns (D2: 4 randomised patients excluded), but CURASMUR alone keeps the risk difference in the trivial category (−47.8 vs primary −35.5 per 1,000; MID 50). Close to the edge. |
| Inconsistency | not serious | OR 0.76 (CURASMUR) vs 0.88 (Marsch 2011), same direction; frequentist I2 0%. |
| Indirectness | not serious | ICU and prehospital patients both in scope; Marsch 2011 used rocuronium 0.6 mg/kg, and dose cannot be separated from setting. |
| Imprecision | −2 | RD −35.5 per 1,000 (−144.7 to 55.4), MID 50: point estimate trivial; the interval reaches large important harm and just passes important benefit (GRADE 34 Box 4, circumstance 3). |
| Publication bias | not serious | No completed unpublished trial in the registries (ED-AWARENESS-2 and two CTRI 2025 trials ongoing; Bhardwaj 1999 not retrieved); no trial measured the outcome without reporting it. |

**Certainty: low** (High, down two for imprecision). Rocuronium may result in little to no difference in successful intubation on the first attempt.

## Mortality (closest to 28 days): MID 20 per 1,000

### Randomised trials

- Trials: 401 participants, 155 events. Counts, rocuronium vs succinylcholine: Marsch 2011 82/201 vs 73/200.
- Risk of bias: Marsch 2011: Some concerns.
- INSPECT-SR: Marsch 2011: Some concerns.
- Primary analysis: OR 1.19 (0.80 to 1.78); risk with succinylcholine 365 per 1,000; RD 41.7 (−48.8 to 139.8) per 1,000; P(important benefit) 0.10, P(important harm) 0.68.
- Reported beside, not pooled: CURASMUR 6/610 vs 3/616: prehospital deaths only (post hoc), not 28-day mortality; reported beside the analysis, not pooled (FGZ 2026-10-25).

| Domain | Judgement | Reason |
|---|---|---|
| Start | high | Randomised trial (Marsch 2011; 401 participants). CURASMUR's prehospital deaths (6/610 vs 3/616) shown beside, not pooled. |
| Risk of bias | −1 | Ruling 7: the only trial is Some concerns (D2: 4 randomised patients excluded, 3 of them cardiac arrests before intubation). |
| Inconsistency | not serious | One trial: not assessable. |
| Indirectness | not serious | ICU patients in scope; rocuronium 0.6 mg/kg noted. |
| Imprecision | −3 (Claude's draft −2) | FGZ 2026-11-09: −3 under the rule he accepted after any hypoxaemia (Claude's proposal): −3 when both ends of the interval are at least twice the MID in opposite directions (here 2.4x benefit, 7x harm). |
| Publication bias | not serious | As first-attempt success: no completed unpublished trial; no trial measured the outcome without reporting it. |

**Certainty: very low** (FGZ 2026-11-09: accepted; with imprecision at −3, High down one for risk of bias and three for imprecision floors at very low). The evidence is very uncertain about the effect of rocuronium on mortality at 28 days.

## Peri-intubation cardiac arrest: MID 10 per 1,000

### Randomised trials

- Trials: 1,628 participants, 45 events. Counts, rocuronium vs succinylcholine: CURASMUR 22/611 vs 13/616; Marsch 2011 4/201 vs 6/200.
- Risk of bias: CURASMUR: Low; Marsch 2011: Some concerns.
- INSPECT-SR: CURASMUR: No concerns; Marsch 2011: Some concerns.
- Primary analysis: OR 1.28 (0.49 to 2.93); risk with succinylcholine 26 per 1,000; RD 6.5 (−17.3 to 65.6) per 1,000; P(important benefit) 0.07, P(important harm) 0.40.
- CURASMUR alone (sensitivity analysis 9): RD 13.7 (−3.0 to 52.2) per 1,000 (important harm; primary trivial).

| Domain | Judgement | Reason |
|---|---|---|
| Start | high | Randomised trials (CURASMUR, Marsch 2011; 1,628 participants); baseline risk 2.6%. |
| Risk of bias | −1 | Ruling 6: CURASMUR alone moves the RD from trivial (+6.5 per 1,000) to important harm (+13.7; MID 10); OR 1.68 vs Marsch 2011 in the protective direction. |
| Inconsistency | not serious | The CURASMUR-Marsch spread is counted once, under risk of bias (ruling 6); I2 41%. |
| Indirectness | not serious | Windows differ (CURASMUR 15 min after intubation, post hoc analysis; Marsch 2011 induction to 5 min after) but both are peri-intubation (synthesis ruling 2). |
| Imprecision | −2 | RD +6.5 per 1,000 (−17.3 to 65.6), MID 10: point estimate trivial; the interval includes important benefit and large important harm (GRADE 34 Box 4, circumstance 3). Baseline not very low. |
| Publication bias | not serious | As first-attempt success. |

**Certainty: very low** (High, down one for risk of bias and two for imprecision). The evidence is very uncertain about the effect of rocuronium on peri-intubation cardiac arrest.

### Non-randomised studies

- Studies: 8,088 participants, 99 events. Counts, rocuronium vs succinylcholine: April 2018 16/1800 vs 16/2275; Bakhsh 2026 8/141 vs 10/201; DeMasi 2025 13/1864 vs 0/475; Li 2021 3/126 vs 4/141; Simmer 2026 6/310 vs 1/124; Wang 2024 15/448 vs 7/183.
- Risk of bias: April 2018: Serious; Bakhsh 2026: Critical; DeMasi 2025: Serious; Li 2021: Serious; Simmer 2026: Serious; Wang 2024: Serious.
- Reported estimates: Bakhsh 2026: unadjusted RD −0.7 (−5.6 to 4.2), succinylcholine vs rocuronium; DeMasi 2025: unadjusted RD −0.7, succinylcholine vs rocuronium.
- Measured, not reported: Billups 2019, Groth 2018.

| Domain | Judgement | Reason |
|---|---|---|
| Start | high | GRADE 18 with ROBINS-I: 6 cohorts (April 2018, Bakhsh 2026, DeMasi 2025, Li 2021, Simmer 2026, Wang 2024); 8,088 participants, 99 events; crude counts only, not pooled. |
| Risk of bias | −2 | Ruling 9; mixed body (5 Serious, 1 Critical) treated as Serious because the Critical study (Bakhsh 2026) holds 342 of 8,088 participants (Claude's call). |
| Inconsistency | not serious | Crude RDs −4.8 to +11.3 per 1,000, almost all within the MID of 10. |
| Indirectness | not serious | Definitions and windows vary (2 min to 1 h; ICD codes in one study); Simmer 2026 included hyperkalaemic patients only. Noted. |
| Imprecision | −1 | No pooled estimate; 99 events, most studies sparse (DeMasi 2025 0 events with succinylcholine); important harm (>10 per 1,000) not excluded. |
| Publication bias | not serious | Billups 2019 and Groth 2018 measured cardiac arrest but did not report it by agent; noted, direction unknown. |
| Upgrading | none | No large effect, no dose-response; confounding by indication (sicker patients given rocuronium) would inflate harm, not mask it. |

**Certainty: very low** (High, down two for risk of bias and one for imprecision). The evidence from non-randomised studies is very uncertain about the effect of rocuronium on peri-intubation cardiac arrest.

## Severe hypoxaemia (SpO2 80% or less): MID 30 per 1,000

### Randomised trials

- Trials: 391 participants, 40 events. Counts, rocuronium vs succinylcholine: Marsch 2011 20/195 vs 20/196.
- Risk of bias: Marsch 2011: Some concerns.
- INSPECT-SR: Marsch 2011: Some concerns.
- Primary analysis: OR 1.00 (0.53 to 1.95); risk with succinylcholine 102 per 1,000; RD −0.1 (−47.8 to 83.5) per 1,000; P(important benefit) 0.12, P(important harm) 0.19.

| Domain | Judgement | Reason |
|---|---|---|
| Start | high | Randomised trial (Marsch 2011; 391 participants); baseline risk 10%. |
| Risk of bias | −1 | Ruling 7: the only trial is Some concerns (D2: 4 randomised patients excluded; D3: shock prevented oximetry in 10/401, 6 rocuronium, 4 succinylcholine). |
| Inconsistency | not serious | One trial: not assessable. |
| Indirectness | not serious | Definition (fall of >=5% to <=80%) matches the protocol's SpO2 <=80%; ICU patients; rocuronium 0.6 mg/kg noted. |
| Imprecision | −2 | RD −0.1 per 1,000 (−47.8 to 83.5), MID 30: point estimate trivial; the interval includes important benefit and large important harm (GRADE 34 Box 4, circumstance 3). |
| Publication bias | not serious | As first-attempt success. |

**Certainty: very low** (High, down one for risk of bias and two for imprecision). The evidence is very uncertain about the effect of rocuronium on severe hypoxaemia.

## Any hypoxaemia or desaturation: MID 30 per 1,000

### Randomised trials

- Trials: 1,621 participants, 256 events. Counts, rocuronium vs succinylcholine: CURASMUR 56/613 vs 61/617; Marsch 2011 66/195 vs 73/196.
- Risk of bias: CURASMUR: Low; Marsch 2011: Some concerns.
- INSPECT-SR: CURASMUR: No concerns; Marsch 2011: Some concerns.
- Primary analysis: OR 0.89 (0.49 to 1.54); risk with succinylcholine 219 per 1,000; RD −16.0 (−112.7 to 78.8) per 1,000; P(important benefit) 0.34, P(important harm) 0.10.
- CURASMUR alone (sensitivity analysis 9): RD −7.6 (−35.7 to 28.6) per 1,000 (trivial; primary trivial).
- Sensitivity analysis 1: k=3 (curasmur, marsch2011, sluga2005): OR 0.96 (0.62 to 1.70); RD −4.1 (−66.3 to 83.7).

| Domain | Judgement | Reason |
|---|---|---|
| Start | high | Randomised trials (CURASMUR, Marsch 2011; 1,621 participants); baseline risk 22%. |
| Risk of bias | not serious | Ruling 3 not triggered: CURASMUR alone −7.6 per 1,000 vs primary −16.0, both trivial (MID 30). |
| Inconsistency | not serious | OR 0.91 (CURASMUR) vs 0.86 (Marsch 2011); I2 0%. |
| Indirectness | not serious | Absolute threshold (CURASMUR, SpO2 <90%) vs relative fall (Marsch 2011, >=5%); sensitivity analysis 4 splits them and they agree. |
| Imprecision | −3 | RD −16.0 per 1,000 (−112.7 to 78.8), MID 30: both ends large and opposite (benefit 3.8x MID, harm 2.6x). Width mostly from tau with two trials and the baseline spread (10% vs 37%), not from disagreement. |
| Publication bias | not serious | As first-attempt success. |

**Certainty: very low** (High, down three for imprecision). The evidence is very uncertain about the effect of rocuronium on any hypoxaemia.

## Hypotension or cardiovascular collapse: MID 30 per 1,000

### Randomised trials

- Trials: 1,629 participants, 275 events. Counts, rocuronium vs succinylcholine: CURASMUR 39/612 vs 62/616; Marsch 2011 90/201 vs 84/200.
- Risk of bias: CURASMUR: Low; Marsch 2011: Some concerns.
- INSPECT-SR: CURASMUR: No concerns; Marsch 2011: Some concerns.
- Primary analysis: OR 0.83 (0.42 to 1.78); risk with succinylcholine 239 per 1,000; RD −26.0 (−149.1 to 116.4) per 1,000; P(important benefit) 0.46, P(important harm) 0.12.
- CURASMUR alone (sensitivity analysis 9): RD −35.8 (−60.3 to −7.2) per 1,000 (important benefit; primary trivial).
- Sensitivity analysis 1: k=3 (curasmur, larsen2005, marsch2011): OR 0.87 (0.49 to 1.53); RD −20.9 (−109.4 to 80.3).

| Domain | Judgement | Reason |
|---|---|---|
| Start | high | Randomised trials (CURASMUR, Marsch 2011; 1,629 participants); baseline risk 24%. |
| Risk of bias | −1 | Ruling 6: CURASMUR alone −35.8 per 1,000 (important benefit) vs primary −26.0 (trivial; MID 30). Marsch 2011 Some concerns in D2, D4 (unblinded vasopressor decisions) and D5 (reported outcome narrower than registered). |
| Inconsistency | not serious | CURASMUR OR 0.61 vs Marsch 2011 about 1.1 (I2 77%); the spread is counted once, under risk of bias (ruling 6). |
| Indirectness | not serious | Definitions differ (systolic <90 mm Hg vs vasopressor need) but both fit hypotension or cardiovascular collapse (synthesis ruling 2). |
| Imprecision | −3 | RD −26.0 per 1,000 (−149.1 to 116.4), MID 30: ends 5.0x and 3.9x the MID (ruling 10). |
| Publication bias | not serious | As first-attempt success. |

**Certainty: very low** (High, down one for risk of bias and three for imprecision (floor very low)). The evidence is very uncertain about the effect of rocuronium on hypotension or cardiovascular collapse.

## Bradycardia or arrhythmia: MID 10 per 1,000

### Randomised trials

- Trials: 1,630 participants, 42 events. Counts, rocuronium vs succinylcholine: CURASMUR 13/612 vs 26/617; Marsch 2011 1/201 vs 2/200.
- Risk of bias: CURASMUR: Low; Marsch 2011: Some concerns.
- INSPECT-SR: CURASMUR: No concerns; Marsch 2011: Some concerns.
- Primary analysis: OR 0.53 (0.22 to 1.45); risk with succinylcholine 31 per 1,000; RD −12.5 (−69.5 to 14.6) per 1,000; P(important benefit) 0.60, P(important harm) 0.03.
- CURASMUR alone (sensitivity analysis 9): RD −19.6 (−35.7 to −0.1) per 1,000 (important benefit; primary important benefit).
- Sensitivity analysis 1: k=3 (curasmur, larsen2005, marsch2011): OR 0.51 (0.21 to 1.20); RD −10.2 (−43.6 to 4.6).

| Domain | Judgement | Reason |
|---|---|---|
| Start | high | Randomised trials (CURASMUR, Marsch 2011; 1,630 participants); baseline risk 3.1%. |
| Risk of bias | not serious | Ruling 3 not triggered: CURASMUR alone −19.6 per 1,000 vs primary −12.5, both important benefit (MID 10). |
| Inconsistency | not serious | OR 0.51 (CURASMUR) vs about 0.5 (Marsch 2011). |
| Indirectness | −1 | Both trials measured only ventricular arrhythmias (CURASMUR VT or VF; Marsch 2011 VF only); neither reported bradycardia, a known effect of succinylcholine, so the result covers only part of the outcome. |
| Imprecision | −2 | RD −12.5 per 1,000 (−69.5 to 14.6), MID 10: point estimate important benefit; the upper end reaches important harm (1.5x MID; GRADE 34 Box 4, circumstance 1; ruling 10). |
| Publication bias | not serious | As first-attempt success. |

**Certainty: very low** (High, down one for indirectness and two for imprecision). The evidence is very uncertain about the effect of rocuronium on ventricular arrhythmia; bradycardia was not reported.

### Non-randomised studies

- Studies: 5,296 participants, 58 events. Counts, rocuronium vs succinylcholine: April 2018 18/1800 vs 25/2275; Laurin 2000 2/138 vs 2/382; Li 2021 4/126 vs 5/141; Simmer 2026 2/310 vs 0/124.
- Risk of bias: April 2018: Serious; Laurin 2000: Critical; Li 2021: Serious; Simmer 2026: not assessed.

| Domain | Judgement | Reason |
|---|---|---|
| Start | high | GRADE 18 with ROBINS-I: 4 cohorts (April 2018, Laurin 2000, Li 2021, Simmer 2026); 5,296 participants, 58 events; crude counts only, not pooled. |
| Risk of bias | −2 | Ruling 9; mixed body (April 2018 and Li 2021 Serious, Laurin 2000 Critical, Simmer 2026 not assessed) treated as Serious because the Serious studies hold 4,342 of 5,296 participants (Claude's call, as for cardiac arrest). |
| Inconsistency | not serious | Crude RDs −3.7 to +9.3 per 1,000, all within the MID of 10. |
| Indirectness | −1 | Four different outcomes: undefined dysrhythmias (April 2018), sinus bradycardia or QRS widening (Laurin 2000), VT or VF (Li 2021), pacing in hyperkalaemic patients (Simmer 2026); only Laurin 2000 counts bradycardia (2 vs 2 events). As for the randomised row. |
| Imprecision | −1 | No pooled estimate; 58 events; important harm (>10 per 1,000) not excluded. |
| Publication bias | not serious | Groth 2018 reported arrhythmia with no rocuronium vs succinylcholine result; noted, direction unknown. |
| Upgrading | none | No large effect, no dose-response. |

**Certainty: very low** (High, down two for risk of bias, one for indirectness and one for imprecision (floor very low)). The evidence from non-randomised studies is very uncertain about the effect of rocuronium on bradycardia or arrhythmia.

## Aspiration: MID 10 per 1,000

### Randomised trials

- Trials: 1,630 participants, 47 events. Counts, rocuronium vs succinylcholine: CURASMUR 19/612 vs 21/617; Marsch 2011 3/201 vs 4/200.
- Risk of bias: CURASMUR: Some concerns; Marsch 2011: Some concerns.
- INSPECT-SR: CURASMUR: No concerns; Marsch 2011: Some concerns.
- Primary analysis: OR 0.87 (0.37 to 2.06); risk with succinylcholine 31 per 1,000; RD −3.7 (−31.2 to 36.5) per 1,000; P(important benefit) 0.25, P(important harm) 0.14.
- CURASMUR alone (sensitivity analysis 9): RD −2.7 (−18.8 to 22.6) per 1,000 (trivial; primary trivial).

| Domain | Judgement | Reason |
|---|---|---|
| Start | high | Randomised trials (CURASMUR, Marsch 2011; 1,630 participants); baseline risk 3.1%. |
| Risk of bias | −1 | Ruling 7: both trials Some concerns (CURASMUR D4, aspiration judged visually by unblinded physicians; Marsch 2011 D2). Ruling 3 not triggered: CURASMUR alone −2.7 per 1,000 vs primary −3.7, both trivial (MID 10). |
| Inconsistency | not serious | OR 0.92 (CURASMUR) vs about 0.8 (Marsch 2011), same direction. |
| Indirectness | not serious | Both trials define aspiration as material seen below the cords or detected at laryngoscopy, over similar windows. |
| Imprecision | −3 | RD −3.7 per 1,000 (−31.2 to 36.5), MID 10: ends 3.1x and 3.6x the MID in opposite directions (ruling 10). |
| Publication bias | not serious | As first-attempt success. |

**Certainty: very low** (High, down one for risk of bias and three for imprecision (floor very low)). The evidence is very uncertain about the effect of rocuronium on aspiration.

## Failed intubation requiring a rescue airway: MID 10 per 1,000

### Randomised trials

- Trials: 1,631 participants, 15 events. Counts, rocuronium vs succinylcholine: CURASMUR 11/613 vs 4/617; Marsch 2011 0/201 vs 0/200.
- Risk of bias: CURASMUR: Low; Marsch 2011: not assessed.
- INSPECT-SR: CURASMUR: No concerns; Marsch 2011: Some concerns.
- Primary analysis: OR 2.18 (0.66 to 7.37); risk with succinylcholine 6 per 1,000; RD 6.4 (−2.3 to 81.0) per 1,000; P(important benefit) 0.00, P(important harm) 0.37.
- CURASMUR alone (sensitivity analysis 9): RD 9.7 (−0.6 to 54.2) per 1,000 (trivial; primary trivial).
- Sensitivity analysis 1: k=4 (curasmur, larsen2005, marsch2011, sluga2005): OR 1.98 (0.62 to 6.26); RD 3.4 (−1.7 to 29.7).
- Illustrative baselines: p0 0.001: RD 1.2 (−0.3 to 6.3); p0 0.01: RD 11.5 (−3.4 to 59.3); p0 0.05: RD 52.7 (−16.6 to 229.6).

| Domain | Judgement | Reason |
|---|---|---|
| Start | high | Randomised trials (CURASMUR, Marsch 2011; 1,631 participants, 15 events); baseline risk 0.6%. |
| Risk of bias | not serious | CURASMUR Low (post hoc outcome, weighed under D5 by the consensus). Marsch 2011 0/0, not assessed, adds nothing to the odds ratio. Ruling 3 not triggered: CURASMUR alone +9.7 per 1,000 vs primary +6.4, both trivial (MID 10), though 9.7 is just under the MID. |
| Inconsistency | not serious | Only CURASMUR has events; nothing to compare. |
| Indirectness | not serious | CURASMUR counted failure under direct laryngoscopy: 13 of 15 had a rescue airway (12 intubating laryngeal mask, 1 cricothyrotomy), 2 face-mask ventilation only. |
| Imprecision | −2 | RD +6.4 per 1,000 (−2.3 to +81.0), MID 10: point estimate trivial; upper end important harm (8.1x MID); lower end trivial, so not both directions (ruling 10). |
| Publication bias | not serious | As first-attempt success. |

**Certainty: low** (High, down two for imprecision). Rocuronium may result in little to no difference in failed intubation needing a rescue airway.

## Awareness with paralysis: MID 10 per 1,000

### Randomised trials

- Sensitivity analysis 1: larsen2005 0/102 vs 0/107: no events in any arm: no information on the odds ratio; counts reported, not modelled.

**No evidence; not rated.** No randomised trial in the primary set reported awareness. Larsen 2005 (emergency surgery, sensitivity analysis 1 only) 0/102 vs 0/107: no information on the odds ratio. Not rated.

### Non-randomised studies

- Studies: 1,376 participants, 112 events. Counts, rocuronium vs succinylcholine: Billups 2019 33/38 vs 0/64; Driver 2023 40/495 vs 26/391; Fuller 2022 12/230 vs 1/158.
- Risk of bias: Billups 2019: Critical; Driver 2023: Critical; Fuller 2022: Critical.
- Reported estimates: Driver 2023: adjusted OR 1.22 (0.73 to 2.05), rocuronium vs succinylcholine; Fuller 2022: adjusted OR 7.22 (1.39 to 37.58), rocuronium vs succinylcholine; unadjusted OR 8.64 (1.11 to 67.15), rocuronium vs succinylcholine.

| Domain | Judgement | Reason |
|---|---|---|
| Start | high | GRADE 18 with ROBINS-I: 3 cohorts (Billups 2019, Driver 2023, Fuller 2022); 1,376 participants, 112 events; not pooled. |
| Risk of bias | −3 | Ruling 9: all three Critical. |
| Inconsistency | not serious | Driver 2023 aOR 1.22 (RD +13.5 per 1,000 at its 6.6% baseline) and Fuller 2022 aOR 7.22 (RD +37.6 at its 0.6% baseline): both point estimates important harm (MID 10). |
| Indirectness | −1 | Billups 2019 measured inferred risk of wakeful paralysis from sedation timing, not awareness (33/38 vs 0/64 follows largely from drug durations); Fuller 2022's comparator is no rocuronium in the ED, mostly succinylcholine. Driver 2023 direct. |
| Imprecision | −2 | Nothing pooled. Driver 2023 aOR 1.22 (0.73 to 2.05) at its 6.6% baseline: RD +13.5 (−17.1 to +60.9) per 1,000; point important harm, lower end important benefit (1.7x MID; ruling 10 logic). Fuller 2022 RD +37.6 (+2.4 to +186.8). |
| Publication bias | not serious | No study measured awareness without reporting it. |
| Upgrading | none | Fuller 2022 aOR 7.22 is large but at Critical risk with an indirect comparator; Driver 2023 aOR 1.22. |

**Certainty: very low** (High, down three for risk of bias, one for indirectness and two for imprecision (floor very low)). The evidence from non-randomised studies is very uncertain about the effect of rocuronium on awareness with paralysis.

Comment: Both studies that measured awareness point towards more awareness with rocuronium.

## Hyperkalaemia: MID 10 per 1,000

### Randomised trials

**No evidence; not rated.** No randomised trial in the primary set reported or measured hyperkalaemia. Not rated.

### Non-randomised studies

- Measured, not reported: Groth 2018, Laurin 2000, Pankey 2022, Wang 2024.

**No evidence; not rated.** No study reported hyperkalaemia by agent. Four measured it (Groth 2018, Laurin 2000, Pankey 2022, Wang 2024): Laurin 2000 gave 4 cases after succinylcholine with no denominator; Pankey 2022 gave mean change only. Not rated.

## Anaphylaxis: MID 10 per 1,000

### Randomised trials

- Measured, not reported: CURASMUR.

**No evidence; not rated.** No randomised trial in the primary set reported anaphylaxis. CURASMUR prespecified allergic reaction (first 15 min) but gave no results (measured, not reported). Not rated.

### Non-randomised studies

- Studies: 267 participants, 3 events. Counts, rocuronium vs succinylcholine: Li 2021 1/126 vs 2/141.
- Risk of bias: Li 2021: Critical.

| Domain | Judgement | Reason |
|---|---|---|
| Start | high | GRADE 18 with ROBINS-I: 1 cohort (Li 2021); 267 participants, 3 events. |
| Risk of bias | −3 | Ruling 9: Critical. |
| Inconsistency | not serious | One study. |
| Indirectness | −1 | Li 2021 counted physician-reported allergic reaction, not anaphylaxis. |
| Imprecision | −3 | Crude RD −6.2 per 1,000 (Newcombe −42.9 to +30.9), MID 10: ends 4.3x and 3.1x the MID in opposite directions (ruling 10); 3 events. |
| Publication bias | not serious | No non-randomised study measured anaphylaxis without reporting it (CURASMUR is in the randomised row). |
| Upgrading | none | No large effect, no dose-response. |

**Certainty: very low** (High, down three for risk of bias, one for indirectness and three for imprecision (floor very low)). The evidence from non-randomised studies is very uncertain about the effect of rocuronium on anaphylaxis.

## Malignant hyperthermia: MID 10 per 1,000

### Randomised trials

**No evidence; not rated.** No randomised trial in the primary set reported malignant hyperthermia. Not rated.

### Non-randomised studies

- Studies: 35,189 participants, 1 event. Counts, rocuronium vs succinylcholine: April 2018 0/1800 vs 0/2275; Groth 2018 0/151 vs 0/143; O'Connell 2026 1/14675 vs 0/15514; Wang 2024 0/448 vs 0/183.
- Risk of bias: April 2018: Critical; Groth 2018: Critical; O'Connell 2026: Critical; Wang 2024: Critical.

| Domain | Judgement | Reason |
|---|---|---|
| Start | high | GRADE 18 with ROBINS-I: 4 cohorts (April 2018, Groth 2018, O'Connell 2026, Wang 2024); 35,189 participants, 1 event (O'Connell 2026, rocuronium arm, 1/14,675); not pooled. |
| Risk of bias | −3 | Ruling 9: all Critical. O'Connell 2026 (TriNetX) possibly overlaps with the other three (FGZ 2026-10-18); they have no events, so the overlap changes nothing. |
| Inconsistency | not serious | One event in all. |
| Indirectness | −1 | No study defines malignant hyperthermia; April 2018's table labels the row 'Malignant hypertension'; O'Connell 2026 gives no definition. |
| Imprecision | not serious | O'Connell 2026 crude RD +0.07 per 1,000 (Newcombe −0.19 to +0.39): excludes an important difference against the registered MID of 10 per 1,000; GRADE 34 considers the OIS only when the effect is large. |
| Publication bias | not serious | No study measured malignant hyperthermia without reporting it. |
| Upgrading | none | No large effect, no dose-response. |

**Certainty: very low** (High, down three for risk of bias and one for indirectness). The evidence from non-randomised studies is very uncertain about the effect of rocuronium on malignant hyperthermia; one event was reported in 35,189 patients.

Comment: Imprecision is not serious only because the registered MID of 1 percentage point is far above any plausible rate of malignant hyperthermia; these cohorts could not detect a difference.
