# Randomised analyses: results

Built by `python3 scripts/synthesis.py report` from `analysis/output/` (R: `analysis/R/rct.R`, `frequentist.R`) and `analysis/data/` (plan `docs/superpowers/plans/2026-10-25-synthesis.md`).

- OR: rocuronium vs succinylcholine, posterior median and 95% credible interval. RD: rocuronium minus succinylcholine per 1,000 patients, with the baseline (succinylcholine) risk from the posterior mean of a binomial-normal model of the same trials' succinylcholine arms. MID in percentage points.
- Binomial–normal model on arm counts with symmetric coding: each trial's baseline α is the midpoint of its two arms (logit p = α ∓ θ/2), so a trial with no events in either arm leaves the OR at 1 (FGZ 2026-10-30).
- One-trial analyses report the trial's own estimate (τ = 0). Double-zero trials stay in the Bayesian models; meta drops them in sensitivity analysis 7.
- MCMC: 130 fits; all accepted; retried: any_hypoxaemia:primary, any_hypoxaemia:sens3, any_hypoxaemia:sens5_hn1, any_hypoxaemia:sens6, baseline:cardiac_arrest:curasmur_13_615;marsch2011_6_200, baseline:first_attempt_success:curasmur_489_617;marsch2011_168_200, bradycardia_arrhythmia:primary, bradycardia_arrhythmia:sens5_hn1, cardiac_arrest:sens6, first_attempt_success:sens3.

## First-attempt intubation success: MID 5 percentage points

| Trial | Setting | Rocuronium dose (mg/kg) | Rocuronium | Succinylcholine | Definition type | Time window |
|---|---|---|---|---|---|---|
| curasmur | prehospital | 1.2 | 456/613 | 489/617 | — | First intubation attempt during out-of-hospital RSI; registered time frame between 1 and 3 hours after inclusion |
| larsen2005 | emergency_surgery | 0.6 | 100/102 | 102/107 | — | First attempt: laryngoscopy from 50 s after the relaxant, aiming at intubation exactly 60 s after injection, limited to 30 s |
| marsch2011 | icu | 0.6 | 165/201 | 168/200 | — |  |
| sluga2005 | emergency_surgery | 0.6 | 85/90 | 86/90 | — | the first intubation attempt |
| curasmur (per protocol) | prehospital | 1.2 | 455/610 | 489/616 | — | First intubation attempt during out-of-hospital RSI; registered time frame between 1 and 3 hours after inclusion |

| Analysis | k | OR (95% CrI) | P(OR > 1) | P(OR < 1) | RD per 1,000 (95% CrI) | P(RD > MID) | P(RD < −MID) | τ (95% CrI) | Trials | Note |
|---|---|---|---|---|---|---|---|---|---|---|
| Primary | 2 | 0.80 (0.48 to 1.47) | 0.15 | 0.85 | −35.5 (−144.7 to 55.4) | 0.03 | 0.34 | 0.21 (0.01 to 0.88) | curasmur, marsch2011 |  |
| 1. With the emergency-surgery trials | 4 | 0.84 (0.57 to 1.42) | 0.19 | 0.81 | −16.7 (−80.5 to 31.2) | 0.01 | 0.10 | 0.19 (0.01 to 0.80) | curasmur, larsen2005, marsch2011, sluga2005 |  |
| 2. Excluding results at high risk of bias | — | same as the primary analysis | | | | | | | curasmur, marsch2011 | no result judged High risk of bias |
| 3. CURASMUR per-protocol counts | 2 | 0.80 (0.46 to 1.44) | 0.16 | 0.84 | −36.9 (−145.5 to 49.4) | 0.02 | 0.36 | 0.21 (0.01 to 0.88) | curasmur, marsch2011 |  |
| 5. τ ~ half-normal(0.25) | 2 | 0.79 (0.53 to 1.21) | 0.10 | 0.90 | −37.4 (−121.2 to 26.1) | 0.01 | 0.35 | 0.14 (0.01 to 0.50) | curasmur, marsch2011 |  |
| 5. τ ~ half-normal(1) | 2 | 0.80 (0.38 to 2.02) | 0.22 | 0.78 | −34.8 (−195.6 to 90.3) | 0.07 | 0.37 | 0.31 (0.01 to 1.64) | curasmur, marsch2011 |  |
| 5. τ: Turner 2015 prior | 2 | 0.80 (0.46 to 1.42) | 0.15 | 0.85 | −35.8 (−155.3 to 49.4) | 0.02 | 0.36 | 0.21 (0.04 to 1.00) | curasmur, marsch2011 |  |
| 6. μ ~ N(0, 10²) | 2 | 0.79 (0.44 to 1.35) | 0.14 | 0.86 | −37.7 (−163.5 to 42.2) | 0.02 | 0.37 | 0.21 (0.01 to 0.88) | curasmur, marsch2011 |  |
| 9. No INSPECT-SR concerns | 1 | 0.76 (0.58 to 1.00) | 0.02 | 0.98 | −47.8 (−103.1 to −0.8) | 0.00 | 0.46 | — | curasmur | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |
| Rocuronium 1.0 mg/kg or more | 1 | 0.76 (0.58 to 1.00) | 0.02 | 0.98 | −47.8 (−103.1 to −0.8) | 0.00 | 0.46 | — | curasmur | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |
| Rocuronium below 1.0 mg/kg | 1 | 0.88 (0.51 to 1.47) | 0.31 | 0.69 | −18.4 (−111.1 to 45.5) | 0.02 | 0.23 | — | marsch2011 | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |
| Setting: icu | 1 | 0.88 (0.51 to 1.47) | 0.31 | 0.69 | −18.4 (−111.1 to 45.5) | 0.02 | 0.23 | — | marsch2011 | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |
| Setting: prehospital | 1 | 0.76 (0.58 to 1.00) | 0.02 | 0.98 | −47.8 (−103.1 to −0.8) | 0.00 | 0.46 | — | curasmur | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |
| larsen2005 alone (emergency surgery) | 1 | 1.98 (0.51 to 9.47) | 0.83 | 0.17 | 20.7 (−44.9 to 65.3) | 0.09 | 0.02 | — | larsen2005 | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |
| sluga2005 alone (emergency surgery) | 1 | 0.83 (0.23 to 2.81) | 0.38 | 0.62 | −8.2 (−140.7 to 35.5) | 0.01 | 0.17 | — | sluga2005 | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |

- 7. Frequentist (curasmur, marsch2011): Mantel–Haenszel OR 0.78 (0.62 to 0.99); REML with Hartung–Knapp OR 0.78 (0.38 to 1.59); I² 0%.

## Mortality (closest to 28 days): MID 2 percentage points

| Trial | Setting | Rocuronium dose (mg/kg) | Rocuronium | Succinylcholine | Definition type | Time window |
|---|---|---|---|---|---|---|
| curasmur | prehospital | 1.2 | 6/610 | 3/616 | — | Out-of-hospital care, until hospital admission (no later time point reported) |
| marsch2011 | icu | 0.6 | 82/201 | 73/200 | — | 28 days |
| curasmur (per protocol) | prehospital | 1.2 | 6/608 | 3/615 | — | Out-of-hospital care, until hospital admission (no later time point reported) |

| Analysis | k | OR (95% CrI) | P(OR > 1) | P(OR < 1) | RD per 1,000 (95% CrI) | P(RD > MID) | P(RD < −MID) | τ (95% CrI) | Trials | Note |
|---|---|---|---|---|---|---|---|---|---|---|
| Primary | 1 | 1.19 (0.80 to 1.78) | 0.81 | 0.19 | 41.7 (−48.8 to 139.8) | 0.68 | 0.10 | — | marsch2011 | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |
| 2. Excluding results at high risk of bias | — | same as the primary analysis | | | | | | | marsch2011 | no result judged High risk of bias |
| 6. μ ~ N(0, 10²) | 1 | 1.20 (0.79 to 1.80) | 0.82 | 0.18 | 43.0 (−51.6 to 142.7) | 0.68 | 0.10 | — | marsch2011 | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |

- 7. Frequentist (marsch2011): Mantel–Haenszel OR 1.20 (0.80 to 1.79) (one trial with events: no random-effects model).
- Not pooled: curasmur, prehospital deaths only (post hoc), not 28-day mortality; reported beside the analysis, not pooled (FGZ 2026-10-25).

## Peri-intubation cardiac arrest: MID 1 percentage point

| Trial | Setting | Rocuronium dose (mg/kg) | Rocuronium | Succinylcholine | Definition type | Time window |
|---|---|---|---|---|---|---|
| curasmur | prehospital | 1.2 | 22/611 | 13/616 | — | First 15 minutes after intubation |
| marsch2011 | icu | 0.6 | 4/201 | 6/200 | — | From the start of the induction sequence to five minutes after completion of the intubation (the window the methods give for haemodynamic consequences of intubation, which the results report in Table 4) |
| curasmur (per protocol) | prehospital | 1.2 | 22/609 | 13/615 | — | First 15 minutes after intubation |

| Analysis | k | OR (95% CrI) | P(OR > 1) | P(OR < 1) | RD per 1,000 (95% CrI) | P(RD > MID) | P(RD < −MID) | τ (95% CrI) | Trials | Note |
|---|---|---|---|---|---|---|---|---|---|---|
| Primary | 2 | 1.28 (0.49 to 2.93) | 0.72 | 0.28 | 6.5 (−17.3 to 65.6) | 0.40 | 0.07 | 0.33 (0.02 to 1.06) | curasmur, marsch2011 |  |
| 2. Excluding results at high risk of bias | — | same as the primary analysis | | | | | | | curasmur, marsch2011 | no result judged High risk of bias |
| 3. CURASMUR per-protocol counts | 2 | 1.26 (0.49 to 2.93) | 0.72 | 0.28 | 6.6 (−17.3 to 74.3) | 0.40 | 0.07 | 0.33 (0.01 to 1.05) | curasmur, marsch2011 |  |
| 5. τ ~ half-normal(0.25) | 2 | 1.32 (0.64 to 2.58) | 0.79 | 0.21 | 7.4 (−10.7 to 60.0) | 0.42 | 0.03 | 0.17 (0.01 to 0.55) | curasmur, marsch2011 |  |
| 5. τ ~ half-normal(1) | 2 | 1.21 (0.32 to 3.65) | 0.65 | 0.35 | 4.8 (−22.7 to 81.2) | 0.38 | 0.11 | 0.55 (0.03 to 1.87) | curasmur, marsch2011 |  |
| 5. τ: Turner 2015 prior | 2 | 1.32 (0.61 to 2.69) | 0.78 | 0.22 | 7.6 (−11.1 to 60.2) | 0.43 | 0.03 | 0.14 (0.02 to 0.77) | curasmur, marsch2011 |  |
| 6. μ ~ N(0, 10²) | 2 | 1.29 (0.46 to 3.17) | 0.72 | 0.28 | 7.0 (−17.8 to 71.1) | 0.41 | 0.07 | 0.33 (0.02 to 1.06) | curasmur, marsch2011 |  |
| 9. No INSPECT-SR concerns | 1 | 1.68 (0.85 to 3.35) | 0.94 | 0.06 | 13.7 (−3.0 to 52.2) | 0.63 | 0.00 | — | curasmur | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |
| Rocuronium 1.0 mg/kg or more | 1 | 1.68 (0.85 to 3.35) | 0.94 | 0.06 | 13.7 (−3.0 to 52.2) | 0.63 | 0.00 | — | curasmur | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |
| Rocuronium below 1.0 mg/kg | 1 | 0.69 (0.21 to 2.16) | 0.27 | 0.73 | −8.1 (−32.0 to 37.8) | 0.13 | 0.43 | — | marsch2011 | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |
| Setting: icu | 1 | 0.69 (0.21 to 2.16) | 0.27 | 0.73 | −8.1 (−32.0 to 37.8) | 0.13 | 0.43 | — | marsch2011 | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |
| Setting: prehospital | 1 | 1.68 (0.85 to 3.35) | 0.94 | 0.06 | 13.7 (−3.0 to 52.2) | 0.63 | 0.00 | — | curasmur | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |

- 7. Frequentist (curasmur, marsch2011): Mantel–Haenszel OR 1.39 (0.76 to 2.53); REML with Hartung–Knapp OR 1.25 (0.00 to 428.71); I² 41%.

## Severe hypoxaemia (SpO2 80% or less): MID 3 percentage points

| Trial | Setting | Rocuronium dose (mg/kg) | Rocuronium | Succinylcholine | Definition type | Time window |
|---|---|---|---|---|---|---|
| marsch2011 | icu | 0.6 | 20/195 | 20/196 | — | At any time between the start of the induction sequence and two minutes after completion of the intubation (as for the primary desaturation outcome) |

| Analysis | k | OR (95% CrI) | P(OR > 1) | P(OR < 1) | RD per 1,000 (95% CrI) | P(RD > MID) | P(RD < −MID) | τ (95% CrI) | Trials | Note |
|---|---|---|---|---|---|---|---|---|---|---|
| Primary | 1 | 1.00 (0.53 to 1.95) | 0.50 | 0.50 | −0.1 (−47.8 to 83.5) | 0.19 | 0.12 | — | marsch2011 | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |
| 2. Excluding results at high risk of bias | — | same as the primary analysis | | | | | | | marsch2011 | no result judged High risk of bias |
| 6. μ ~ N(0, 10²) | 1 | 1.00 (0.51 to 1.90) | 0.50 | 0.50 | 0.3 (−49.3 to 77.9) | 0.19 | 0.13 | — | marsch2011 | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |

- 7. Frequentist (marsch2011): Mantel–Haenszel OR 1.01 (0.52 to 1.93) (one trial with events: no random-effects model).

## Any hypoxaemia or desaturation: MID 3 percentage points

| Trial | Setting | Rocuronium dose (mg/kg) | Rocuronium | Succinylcholine | Definition type | Time window |
|---|---|---|---|---|---|---|
| curasmur | prehospital | 1.2 | 56/613 | 61/617 | absolute | First 15 minutes after intubation |
| marsch2011 | icu | 0.6 | 66/195 | 73/196 | relative | At any time between the start of the induction sequence and two minutes after completion of the intubation |
| sluga2005 | emergency_surgery | 0.6 | 9/90 | 5/90 | other | from the start of the induction sequence to 3 min after completion of intubation |
| curasmur (per protocol) | prehospital | 1.2 | 55/610 | 61/616 | absolute | First 15 minutes after intubation |

| Analysis | k | OR (95% CrI) | P(OR > 1) | P(OR < 1) | RD per 1,000 (95% CrI) | P(RD > MID) | P(RD < −MID) | τ (95% CrI) | Trials | Note |
|---|---|---|---|---|---|---|---|---|---|---|
| Primary | 2 | 0.89 (0.49 to 1.54) | 0.30 | 0.70 | −16.0 (−112.7 to 78.8) | 0.10 | 0.34 | 0.21 (0.01 to 0.90) | curasmur, marsch2011 |  |
| 1. With the emergency-surgery trials | 3 | 0.96 (0.62 to 1.70) | 0.42 | 0.58 | −4.1 (−66.3 to 83.7) | 0.13 | 0.16 | 0.20 (0.01 to 0.83) | curasmur, marsch2011, sluga2005 |  |
| 2. Excluding results at high risk of bias | — | same as the primary analysis | | | | | | | curasmur, marsch2011 | no result judged High risk of bias |
| 3. CURASMUR per-protocol counts | 2 | 0.89 (0.51 to 1.56) | 0.29 | 0.71 | −16.4 (−103.5 to 84.8) | 0.10 | 0.34 | 0.20 (0.01 to 0.88) | curasmur, marsch2011 |  |
| 4. Absolute SpO2 threshold | 1 | 0.91 (0.62 to 1.34) | 0.32 | 0.68 | −7.6 (−35.7 to 28.6) | 0.02 | 0.06 | — | curasmur | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |
| 4. Relative SpO2 fall | 1 | 0.86 (0.57 to 1.30) | 0.24 | 0.76 | −33.3 (−120.0 to 62.6) | 0.09 | 0.53 | — | marsch2011 | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |
| 5. τ ~ half-normal(0.25) | 2 | 0.89 (0.60 to 1.32) | 0.26 | 0.74 | −15.5 (−87.9 to 52.9) | 0.07 | 0.30 | 0.13 (0.01 to 0.47) | curasmur, marsch2011 |  |
| 5. τ ~ half-normal(1) | 2 | 0.89 (0.37 to 2.17) | 0.33 | 0.67 | −14.8 (−144.2 to 153.2) | 0.16 | 0.35 | 0.30 (0.01 to 1.58) | curasmur, marsch2011 |  |
| 5. τ: Turner 2015 prior | 2 | 0.90 (0.52 to 1.55) | 0.32 | 0.68 | −14.8 (−111.6 to 85.2) | 0.12 | 0.33 | 0.24 (0.06 to 0.92) | curasmur, marsch2011 |  |
| 6. μ ~ N(0, 10²) | 2 | 0.89 (0.47 to 1.66) | 0.30 | 0.70 | −16.1 (−110.7 to 97.4) | 0.11 | 0.33 | 0.20 (0.01 to 0.90) | curasmur, marsch2011 |  |
| 9. No INSPECT-SR concerns | 1 | 0.91 (0.62 to 1.34) | 0.32 | 0.68 | −7.6 (−35.7 to 28.6) | 0.02 | 0.06 | — | curasmur | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |
| Rocuronium 1.0 mg/kg or more | 1 | 0.91 (0.62 to 1.34) | 0.32 | 0.68 | −7.6 (−35.7 to 28.6) | 0.02 | 0.06 | — | curasmur | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |
| Rocuronium below 1.0 mg/kg | 1 | 0.86 (0.57 to 1.30) | 0.24 | 0.76 | −33.3 (−120.0 to 62.6) | 0.09 | 0.53 | — | marsch2011 | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |
| Setting: icu | 1 | 0.86 (0.57 to 1.30) | 0.24 | 0.76 | −33.3 (−120.0 to 62.6) | 0.09 | 0.53 | — | marsch2011 | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |
| Setting: prehospital | 1 | 0.91 (0.62 to 1.34) | 0.32 | 0.68 | −7.6 (−35.7 to 28.6) | 0.02 | 0.06 | — | curasmur | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |
| sluga2005 alone (emergency surgery) | 1 | 1.75 (0.62 to 5.41) | 0.85 | 0.15 | 36.0 (−21.9 to 210.1) | 0.55 | 0.01 | — | sluga2005 | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |

- 7. Frequentist (curasmur, marsch2011): Mantel–Haenszel OR 0.89 (0.67 to 1.18); REML with Hartung–Knapp OR 0.89 (0.61 to 1.31); I² 0%.

## Hypotension or cardiovascular collapse: MID 3 percentage points

| Trial | Setting | Rocuronium dose (mg/kg) | Rocuronium | Succinylcholine | Definition type | Time window |
|---|---|---|---|---|---|---|
| curasmur | prehospital | 1.2 | 39/612 | 62/616 | — | First 15 minutes after intubation |
| larsen2005 | emergency_surgery | 0.6 | 17/102 | 18/107 | — | From induction of anaesthesia to 2 min after tracheal intubation (BP measurement period) |
| marsch2011 | icu | 0.6 | 90/201 | 84/200 | — | From the start of the induction sequence to five minutes after completion of the intubation (haemodynamic consequences of intubation) |
| curasmur (per protocol) | prehospital | 1.2 | 39/610 | 62/615 | — | First 15 minutes after intubation |

| Analysis | k | OR (95% CrI) | P(OR > 1) | P(OR < 1) | RD per 1,000 (95% CrI) | P(RD > MID) | P(RD < −MID) | τ (95% CrI) | Trials | Note |
|---|---|---|---|---|---|---|---|---|---|---|
| Primary | 2 | 0.83 (0.42 to 1.78) | 0.26 | 0.74 | −26.0 (−149.1 to 116.4) | 0.12 | 0.46 | 0.36 (0.03 to 1.02) | curasmur, marsch2011 |  |
| 1. With the emergency-surgery trials | 3 | 0.87 (0.49 to 1.53) | 0.26 | 0.74 | −20.9 (−109.4 to 80.3) | 0.10 | 0.39 | 0.30 (0.02 to 0.91) | curasmur, larsen2005, marsch2011 |  |
| 2. Excluding results at high risk of bias | — | same as the primary analysis | | | | | | | curasmur, marsch2011 | no result judged High risk of bias |
| 3. CURASMUR per-protocol counts | 2 | 0.84 (0.38 to 1.80) | 0.26 | 0.74 | −26.0 (−150.0 to 111.8) | 0.12 | 0.46 | 0.37 (0.03 to 1.04) | curasmur, marsch2011 |  |
| 5. τ ~ half-normal(0.25) | 2 | 0.83 (0.51 to 1.39) | 0.19 | 0.81 | −27.0 (−115.8 to 59.0) | 0.07 | 0.47 | 0.22 (0.01 to 0.58) | curasmur, marsch2011 |  |
| 5. τ ~ half-normal(1) | 2 | 0.83 (0.27 to 2.40) | 0.30 | 0.70 | −25.5 (−186.9 to 179.4) | 0.18 | 0.47 | 0.56 (0.05 to 1.84) | curasmur, marsch2011 |  |
| 5. τ: Turner 2015 prior | 2 | 0.84 (0.39 to 1.71) | 0.25 | 0.75 | −26.0 (−150.5 to 101.1) | 0.12 | 0.46 | 0.35 (0.09 to 1.20) | curasmur, marsch2011 |  |
| 6. μ ~ N(0, 10²) | 2 | 0.83 (0.39 to 1.83) | 0.27 | 0.73 | −26.7 (−153.8 to 116.1) | 0.13 | 0.47 | 0.37 (0.04 to 1.03) | curasmur, marsch2011 |  |
| 9. No INSPECT-SR concerns | 1 | 0.61 (0.40 to 0.92) | 0.01 | 0.99 | −35.8 (−60.3 to −7.2) | 0.00 | 0.67 | — | curasmur | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |
| Rocuronium 1.0 mg/kg or more | 1 | 0.61 (0.40 to 0.92) | 0.01 | 0.99 | −35.8 (−60.3 to −7.2) | 0.00 | 0.67 | — | curasmur | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |
| Rocuronium below 1.0 mg/kg | 1 | 1.11 (0.74 to 1.67) | 0.70 | 0.30 | 26.4 (−70.1 to 126.0) | 0.47 | 0.13 | — | marsch2011 | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |
| Setting: icu | 1 | 1.11 (0.74 to 1.67) | 0.70 | 0.30 | 26.4 (−70.1 to 126.0) | 0.47 | 0.13 | — | marsch2011 | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |
| Setting: prehospital | 1 | 0.61 (0.40 to 0.92) | 0.01 | 0.99 | −35.8 (−60.3 to −7.2) | 0.00 | 0.67 | — | curasmur | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |
| larsen2005 alone (emergency surgery) | 1 | 0.99 (0.49 to 2.07) | 0.49 | 0.51 | −1.8 (−83.0 to 128.3) | 0.28 | 0.26 | — | larsen2005 | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |

- 7. Frequentist (curasmur, marsch2011): Mantel–Haenszel OR 0.84 (0.63 to 1.11); REML with Hartung–Knapp OR 0.83 (0.02 to 40.00); I² 77%.

## Bradycardia or arrhythmia: MID 1 percentage point

| Trial | Setting | Rocuronium dose (mg/kg) | Rocuronium | Succinylcholine | Definition type | Time window |
|---|---|---|---|---|---|---|
| curasmur | prehospital | 1.2 | 13/612 | 26/617 | — | First 15 minutes after intubation |
| larsen2005 | emergency_surgery | 0.6 | 0/102 | 1/107 | — | After induction of anaesthesia (end of the window not stated) |
| marsch2011 | icu | 0.6 | 1/201 | 2/200 | — | From the start of the induction sequence to five minutes after completion of the intubation (the window the methods give for haemodynamic consequences of intubation, which the results report in Table 4) |
| curasmur (per protocol) | prehospital | 1.2 | 12/610 | 26/616 | — | First 15 minutes after intubation |

| Analysis | k | OR (95% CrI) | P(OR > 1) | P(OR < 1) | RD per 1,000 (95% CrI) | P(RD > MID) | P(RD < −MID) | τ (95% CrI) | Trials | Note |
|---|---|---|---|---|---|---|---|---|---|---|
| Primary | 2 | 0.53 (0.22 to 1.45) | 0.08 | 0.92 | −12.5 (−69.5 to 14.6) | 0.03 | 0.60 | 0.30 (0.01 to 1.02) | curasmur, marsch2011 |  |
| 1. With the emergency-surgery trials | 3 | 0.51 (0.21 to 1.20) | 0.06 | 0.94 | −10.2 (−43.6 to 4.6) | 0.01 | 0.51 | 0.28 (0.01 to 0.95) | curasmur, larsen2005, marsch2011 |  |
| 2. Excluding results at high risk of bias | — | same as the primary analysis | | | | | | | curasmur, marsch2011 | no result judged High risk of bias |
| 3. CURASMUR per-protocol counts | 2 | 0.50 (0.20 to 1.28) | 0.06 | 0.94 | −13.7 (−86.5 to 8.4) | 0.02 | 0.65 | 0.30 (0.01 to 1.01) | curasmur, marsch2011 |  |
| 5. τ ~ half-normal(0.25) | 2 | 0.52 (0.25 to 1.09) | 0.04 | 0.96 | −13.1 (−71.1 to 2.6) | 0.01 | 0.63 | 0.16 (0.01 to 0.53) | curasmur, marsch2011 |  |
| 5. τ ~ half-normal(1) | 2 | 0.54 (0.17 to 1.92) | 0.13 | 0.87 | −11.9 (−70.2 to 31.3) | 0.06 | 0.57 | 0.48 (0.02 to 1.83) | curasmur, marsch2011 |  |
| 5. τ: Turner 2015 prior | 2 | 0.53 (0.21 to 1.48) | 0.09 | 0.91 | −12.1 (−68.3 to 18.0) | 0.04 | 0.58 | 0.31 (0.07 to 1.27) | curasmur, marsch2011 |  |
| 6. μ ~ N(0, 10²) | 2 | 0.50 (0.18 to 1.36) | 0.07 | 0.93 | −13.4 (−73.6 to 10.5) | 0.03 | 0.63 | 0.30 (0.01 to 1.04) | curasmur, marsch2011 |  |
| 9. No INSPECT-SR concerns | 1 | 0.51 (0.25 to 1.00) | 0.02 | 0.98 | −19.6 (−35.7 to −0.1) | 0.00 | 0.87 | — | curasmur | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |
| Rocuronium 1.0 mg/kg or more | 1 | 0.51 (0.25 to 1.00) | 0.02 | 0.98 | −19.6 (−35.7 to −0.1) | 0.00 | 0.87 | — | curasmur | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |
| Rocuronium below 1.0 mg/kg | 1 | 0.67 (0.10 to 3.96) | 0.33 | 0.67 | −2.9 (−19.1 to 39.5) | 0.13 | 0.15 | — | marsch2011 | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |
| Setting: icu | 1 | 0.67 (0.10 to 3.96) | 0.33 | 0.67 | −2.9 (−19.1 to 39.5) | 0.13 | 0.15 | — | marsch2011 | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |
| Setting: prehospital | 1 | 0.51 (0.25 to 1.00) | 0.02 | 0.98 | −19.6 (−35.7 to −0.1) | 0.00 | 0.87 | — | curasmur | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |
| larsen2005 alone (emergency surgery) | 1 | 0.56 (0.06 to 4.67) | 0.29 | 0.71 | −3.7 (−26.9 to 57.5) | 0.13 | 0.24 | — | larsen2005 | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |

- 7. Frequentist (curasmur, marsch2011): Mantel–Haenszel OR 0.49 (0.26 to 0.95); REML with Hartung–Knapp OR 0.49 (0.49 to 0.50); I² 0%.
- Fewer than 5 baseline events, so RD per 1,000 is also given at fixed baseline risks:
  - Rocuronium below 1.0 mg/kg, Fixed baseline risk 0.1%: −0.3 (−0.9 to 2.9); P(RD > MID) 0.00, P(RD < −MID) 0.00.
  - Rocuronium below 1.0 mg/kg, Fixed baseline risk 1%: −3.3 (−9.0 to 28.4); P(RD > MID) 0.11, P(RD < −MID) 0.00.
  - Rocuronium below 1.0 mg/kg, Fixed baseline risk 5%: −15.9 (−44.6 to 122.3); P(RD > MID) 0.26, P(RD < −MID) 0.57.
  - Setting: icu, Fixed baseline risk 0.1%: −0.3 (−0.9 to 2.9); P(RD > MID) 0.00, P(RD < −MID) 0.00.
  - Setting: icu, Fixed baseline risk 1%: −3.3 (−9.0 to 28.4); P(RD > MID) 0.11, P(RD < −MID) 0.00.
  - Setting: icu, Fixed baseline risk 5%: −15.9 (−44.6 to 122.3); P(RD > MID) 0.26, P(RD < −MID) 0.57.
  - larsen2005 alone (emergency surgery), Fixed baseline risk 0.1%: −0.4 (−0.9 to 3.7); P(RD > MID) 0.00, P(RD < −MID) 0.00.
  - larsen2005 alone (emergency surgery), Fixed baseline risk 1%: −4.4 (−9.4 to 35.1); P(RD > MID) 0.12, P(RD < −MID) 0.00.
  - larsen2005 alone (emergency surgery), Fixed baseline risk 5%: −21.4 (−46.9 to 147.4); P(RD > MID) 0.23, P(RD < −MID) 0.62.

## Aspiration: MID 1 percentage point

| Trial | Setting | Rocuronium dose (mg/kg) | Rocuronium | Succinylcholine | Definition type | Time window |
|---|---|---|---|---|---|---|
| curasmur | prehospital | 1.2 | 19/612 | 21/617 | — | First 15 minutes after intubation |
| marsch2011 | icu | 0.6 | 3/201 | 4/200 | — | During laryngoscopy |
| curasmur (per protocol) | prehospital | 1.2 | 19/610 | 21/616 | — | First 15 minutes after intubation |

| Analysis | k | OR (95% CrI) | P(OR > 1) | P(OR < 1) | RD per 1,000 (95% CrI) | P(RD > MID) | P(RD < −MID) | τ (95% CrI) | Trials | Note |
|---|---|---|---|---|---|---|---|---|---|---|
| Primary | 2 | 0.87 (0.37 to 2.06) | 0.35 | 0.65 | −3.7 (−31.2 to 36.5) | 0.14 | 0.25 | 0.27 (0.01 to 1.00) | curasmur, marsch2011 |  |
| 2. Excluding results at high risk of bias | — | same as the primary analysis | | | | | | | curasmur, marsch2011 | no result judged High risk of bias |
| 3. CURASMUR per-protocol counts | 2 | 0.88 (0.36 to 1.99) | 0.36 | 0.64 | −3.3 (−31.8 to 36.1) | 0.14 | 0.24 | 0.28 (0.01 to 1.00) | curasmur, marsch2011 |  |
| 5. τ ~ half-normal(0.25) | 2 | 0.87 (0.45 to 1.76) | 0.34 | 0.66 | −3.4 (−27.6 to 27.9) | 0.11 | 0.21 | 0.15 (0.01 to 0.54) | curasmur, marsch2011 |  |
| 5. τ ~ half-normal(1) | 2 | 0.88 (0.29 to 2.81) | 0.38 | 0.62 | −3.3 (−34.0 to 60.7) | 0.19 | 0.27 | 0.45 (0.02 to 1.73) | curasmur, marsch2011 |  |
| 5. τ: Turner 2015 prior | 2 | 0.88 (0.37 to 2.02) | 0.37 | 0.63 | −3.3 (−29.7 to 38.5) | 0.15 | 0.24 | 0.30 (0.07 to 1.16) | curasmur, marsch2011 |  |
| 6. μ ~ N(0, 10²) | 2 | 0.87 (0.36 to 2.14) | 0.36 | 0.64 | −3.4 (−29.9 to 39.2) | 0.14 | 0.25 | 0.28 (0.01 to 0.99) | curasmur, marsch2011 |  |
| 9. No INSPECT-SR concerns | 1 | 0.92 (0.49 to 1.68) | 0.39 | 0.61 | −2.7 (−18.8 to 22.6) | 0.13 | 0.19 | — | curasmur | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |
| Rocuronium 1.0 mg/kg or more | 1 | 0.92 (0.49 to 1.68) | 0.39 | 0.61 | −2.7 (−18.8 to 22.6) | 0.13 | 0.19 | — | curasmur | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |
| Rocuronium below 1.0 mg/kg | 1 | 0.81 (0.22 to 3.03) | 0.37 | 0.63 | −3.3 (−24.9 to 46.1) | 0.18 | 0.23 | — | marsch2011 | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |
| Setting: icu | 1 | 0.81 (0.22 to 3.03) | 0.37 | 0.63 | −3.3 (−24.9 to 46.1) | 0.18 | 0.23 | — | marsch2011 | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |
| Setting: prehospital | 1 | 0.92 (0.49 to 1.68) | 0.39 | 0.61 | −2.7 (−18.8 to 22.6) | 0.13 | 0.19 | — | curasmur | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |

- 7. Frequentist (curasmur, marsch2011): Mantel–Haenszel OR 0.88 (0.49 to 1.58); REML with Hartung–Knapp OR 0.88 (0.35 to 2.21); I² 0%.
- Fewer than 5 baseline events, so RD per 1,000 is also given at fixed baseline risks:
  - Rocuronium below 1.0 mg/kg, Fixed baseline risk 0.1%: −0.2 (−0.8 to 2.0); P(RD > MID) 0.00, P(RD < −MID) 0.00.
  - Rocuronium below 1.0 mg/kg, Fixed baseline risk 1%: −1.9 (−7.8 to 19.7); P(RD > MID) 0.09, P(RD < −MID) 0.00.
  - Rocuronium below 1.0 mg/kg, Fixed baseline risk 5%: −9.2 (−38.7 to 87.4); P(RD > MID) 0.27, P(RD < −MID) 0.49.
  - Setting: icu, Fixed baseline risk 0.1%: −0.2 (−0.8 to 2.0); P(RD > MID) 0.00, P(RD < −MID) 0.00.
  - Setting: icu, Fixed baseline risk 1%: −1.9 (−7.8 to 19.7); P(RD > MID) 0.09, P(RD < −MID) 0.00.
  - Setting: icu, Fixed baseline risk 5%: −9.2 (−38.7 to 87.4); P(RD > MID) 0.27, P(RD < −MID) 0.49.

## Failed intubation requiring a rescue airway: MID 1 percentage point

| Trial | Setting | Rocuronium dose (mg/kg) | Rocuronium | Succinylcholine | Definition type | Time window |
|---|---|---|---|---|---|---|
| curasmur | prehospital | 1.2 | 11/613 | 4/617 | — | Out-of-hospital care period |
| larsen2005 | emergency_surgery | 0.6 | 0/102 | 0/107 | — | Intubation episode, up to the fourth attempt |
| marsch2011 | icu | 0.6 | 0/201 | 0/200 | — | Intubation episode, up to the fourth attempt |
| sluga2005 | emergency_surgery | 0.6 | 0/90 | 0/90 | — | up to the second intubation attempt |
| curasmur (per protocol) | prehospital | 1.2 | 11/610 | 4/616 | — | Out-of-hospital care period |

| Analysis | k | OR (95% CrI) | P(OR > 1) | P(OR < 1) | RD per 1,000 (95% CrI) | P(RD > MID) | P(RD < −MID) | τ (95% CrI) | Trials | Note |
|---|---|---|---|---|---|---|---|---|---|---|
| Primary | 2 | 2.18 (0.66 to 7.37) | 0.90 | 0.10 | 6.4 (−2.3 to 81.0) | 0.37 | 0.00 | 0.32 (0.01 to 1.07) | curasmur, marsch2011 | double zero: marsch2011 |
| 1. With the emergency-surgery trials | 4 | 1.98 (0.62 to 6.26) | 0.88 | 0.12 | 3.4 (−1.7 to 29.7) | 0.19 | 0.00 | 0.31 (0.02 to 1.07) | curasmur, larsen2005, marsch2011, sluga2005 | double zero: larsen2005, marsch2011, sluga2005 |
| 2. Excluding results at high risk of bias | — | same as the primary analysis | | | | | | | curasmur, marsch2011 | no result judged High risk of bias |
| 3. CURASMUR per-protocol counts | 2 | 2.15 (0.66 to 7.34) | 0.90 | 0.10 | 6.3 (−2.2 to 75.2) | 0.36 | 0.00 | 0.31 (0.01 to 1.07) | curasmur, marsch2011 | double zero: marsch2011 |
| 5. τ ~ half-normal(0.25) | 2 | 2.26 (0.78 to 7.16) | 0.94 | 0.06 | 7.0 (−1.2 to 80.4) | 0.39 | 0.00 | 0.17 (0.01 to 0.55) | curasmur, marsch2011 | double zero: marsch2011 |
| 5. τ ~ half-normal(1) | 2 | 2.01 (0.39 to 8.34) | 0.84 | 0.16 | 5.4 (−5.0 to 84.2) | 0.35 | 0.01 | 0.57 (0.02 to 1.99) | curasmur, marsch2011 | double zero: marsch2011 |
| 5. τ: Turner 2015 prior | 2 | 2.16 (0.56 to 7.33) | 0.89 | 0.11 | 6.1 (−3.2 to 72.0) | 0.37 | 0.01 | 0.29 (0.05 to 1.48) | curasmur, marsch2011 | double zero: marsch2011 |
| 6. μ ~ N(0, 10²) | 2 | 2.49 (0.63 to 10.75) | 0.92 | 0.08 | 8.3 (−2.4 to 104.7) | 0.45 | 0.00 | 0.33 (0.02 to 1.08) | curasmur, marsch2011 | double zero: marsch2011 |
| 9. No INSPECT-SR concerns | 1 | 2.44 (0.91 to 7.53) | 0.96 | 0.04 | 9.7 (−0.6 to 54.2) | 0.48 | 0.00 | — | curasmur | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |
| Rocuronium 1.0 mg/kg or more | 1 | 2.44 (0.91 to 7.53) | 0.96 | 0.04 | 9.7 (−0.6 to 54.2) | 0.48 | 0.00 | — | curasmur | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |
| Setting: prehospital | 1 | 2.44 (0.91 to 7.53) | 0.96 | 0.04 | 9.7 (−0.6 to 54.2) | 0.48 | 0.00 | — | curasmur | one trial: the trial's own estimate (tau = 0; FGZ 2026-10-25) |

- 7. Frequentist (curasmur, marsch2011): Mantel–Haenszel OR 2.80 (0.89 to 8.84) (double zero dropped by meta: marsch2011; one trial with events: no random-effects model).
- Rocuronium below 1.0 mg/kg: marsch2011, no events in any arm: no information on the odds ratio; counts reported, not modelled.
- Setting: icu: marsch2011, no events in any arm: no information on the odds ratio; counts reported, not modelled.
- larsen2005 alone (emergency surgery): larsen2005, no events in any arm: no information on the odds ratio; counts reported, not modelled.
- sluga2005 alone (emergency surgery): sluga2005, no events in any arm: no information on the odds ratio; counts reported, not modelled.
- Fewer than 5 baseline events, so RD per 1,000 is also given at fixed baseline risks:
  - Primary, Fixed baseline risk 0.1%: 1.2 (−0.3 to 6.3); P(RD > MID) 0.00, P(RD < −MID) 0.00.
  - Primary, Fixed baseline risk 1%: 11.5 (−3.4 to 59.3); P(RD > MID) 0.55, P(RD < −MID) 0.00.
  - Primary, Fixed baseline risk 5%: 52.7 (−16.6 to 229.6); P(RD > MID) 0.84, P(RD < −MID) 0.05.
  - 1. With the emergency-surgery trials, Fixed baseline risk 0.1%: 1.0 (−0.4 to 5.2); P(RD > MID) 0.00, P(RD < −MID) 0.00.
  - 1. With the emergency-surgery trials, Fixed baseline risk 1%: 9.6 (−3.8 to 49.5); P(RD > MID) 0.48, P(RD < −MID) 0.00.
  - 1. With the emergency-surgery trials, Fixed baseline risk 5%: 44.3 (−18.5 to 197.8); P(RD > MID) 0.81, P(RD < −MID) 0.06.
  - 3. CURASMUR per-protocol counts, Fixed baseline risk 0.1%: 1.2 (−0.3 to 6.3); P(RD > MID) 0.01, P(RD < −MID) 0.00.
  - 3. CURASMUR per-protocol counts, Fixed baseline risk 1%: 11.3 (−3.4 to 59.0); P(RD > MID) 0.54, P(RD < −MID) 0.00.
  - 3. CURASMUR per-protocol counts, Fixed baseline risk 5%: 51.8 (−16.5 to 228.6); P(RD > MID) 0.83, P(RD < −MID) 0.05.
  - 5. τ ~ half-normal(0.25), Fixed baseline risk 0.1%: 1.3 (−0.2 to 6.1); P(RD > MID) 0.01, P(RD < −MID) 0.00.
  - 5. τ ~ half-normal(0.25), Fixed baseline risk 1%: 12.3 (−2.2 to 57.4); P(RD > MID) 0.58, P(RD < −MID) 0.00.
  - 5. τ ~ half-normal(0.25), Fixed baseline risk 5%: 56.2 (−10.5 to 223.6); P(RD > MID) 0.88, P(RD < −MID) 0.03.
  - 5. τ ~ half-normal(1), Fixed baseline risk 0.1%: 1.0 (−0.6 to 7.3); P(RD > MID) 0.01, P(RD < −MID) 0.00.
  - 5. τ ~ half-normal(1), Fixed baseline risk 1%: 9.9 (−6.1 to 67.7); P(RD > MID) 0.49, P(RD < −MID) 0.00.
  - 5. τ ~ half-normal(1), Fixed baseline risk 5%: 45.5 (−30.0 to 255.1); P(RD > MID) 0.76, P(RD < −MID) 0.11.
  - 5. τ: Turner 2015 prior, Fixed baseline risk 0.1%: 1.2 (−0.4 to 6.3); P(RD > MID) 0.01, P(RD < −MID) 0.00.
  - 5. τ: Turner 2015 prior, Fixed baseline risk 1%: 11.3 (−4.4 to 59.0); P(RD > MID) 0.54, P(RD < −MID) 0.00.
  - 5. τ: Turner 2015 prior, Fixed baseline risk 5%: 52.0 (−21.4 to 228.5); P(RD > MID) 0.83, P(RD < −MID) 0.06.
  - 6. μ ~ N(0, 10²), Fixed baseline risk 0.1%: 1.5 (−0.4 to 9.6); P(RD > MID) 0.02, P(RD < −MID) 0.00.
  - 6. μ ~ N(0, 10²), Fixed baseline risk 1%: 14.6 (−3.7 to 87.9); P(RD > MID) 0.62, P(RD < −MID) 0.00.
  - 6. μ ~ N(0, 10²), Fixed baseline risk 5%: 66.0 (−18.0 to 311.3); P(RD > MID) 0.87, P(RD < −MID) 0.05.
  - 9. No INSPECT-SR concerns, Fixed baseline risk 0.1%: 1.4 (−0.1 to 6.5); P(RD > MID) 0.00, P(RD < −MID) 0.00.
  - 9. No INSPECT-SR concerns, Fixed baseline risk 1%: 14.1 (−0.9 to 60.7); P(RD > MID) 0.64, P(RD < −MID) 0.00.
  - 9. No INSPECT-SR concerns, Fixed baseline risk 5%: 63.9 (−4.3 to 233.7); P(RD > MID) 0.91, P(RD < −MID) 0.01.
  - Rocuronium 1.0 mg/kg or more, Fixed baseline risk 0.1%: 1.4 (−0.1 to 6.5); P(RD > MID) 0.00, P(RD < −MID) 0.00.
  - Rocuronium 1.0 mg/kg or more, Fixed baseline risk 1%: 14.1 (−0.9 to 60.7); P(RD > MID) 0.64, P(RD < −MID) 0.00.
  - Rocuronium 1.0 mg/kg or more, Fixed baseline risk 5%: 63.9 (−4.3 to 233.7); P(RD > MID) 0.91, P(RD < −MID) 0.01.
  - Setting: prehospital, Fixed baseline risk 0.1%: 1.4 (−0.1 to 6.5); P(RD > MID) 0.00, P(RD < −MID) 0.00.
  - Setting: prehospital, Fixed baseline risk 1%: 14.1 (−0.9 to 60.7); P(RD > MID) 0.64, P(RD < −MID) 0.00.
  - Setting: prehospital, Fixed baseline risk 5%: 63.9 (−4.3 to 233.7); P(RD > MID) 0.91, P(RD < −MID) 0.01.

## Awareness with paralysis: MID 1 percentage point

| Trial | Setting | Rocuronium dose (mg/kg) | Rocuronium | Succinylcholine | Definition type | Time window |
|---|---|---|---|---|---|---|
| larsen2005 | emergency_surgery | 0.6 | 0/102 | 0/107 | — | Postoperative visit after 24 h |

| Analysis | k | OR (95% CrI) | P(OR > 1) | P(OR < 1) | RD per 1,000 (95% CrI) | P(RD > MID) | P(RD < −MID) | τ (95% CrI) | Trials | Note |
|---|---|---|---|---|---|---|---|---|---|---|
| Non-randomised, adjusted estimates | — | not pooled | | | | | | | driver2023, fuller2022 | every adjusted estimate at Critical risk of bias: see nrs_narrative.md; Fuller 2022: comparator is no rocuronium in the ED (mostly succinylcholine), kept and flagged (FGZ 2026-10-25) |

- 1. With the emergency-surgery trials: larsen2005, no events in any arm: no information on the odds ratio; counts reported, not modelled.
- larsen2005 alone (emergency surgery): larsen2005, no events in any arm: no information on the odds ratio; counts reported, not modelled.
