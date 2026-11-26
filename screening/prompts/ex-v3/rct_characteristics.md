## Part: study characteristics (randomised trial)

- study.design: individual (patients randomised), cluster, stepped_wedge, or default_policy (sites or periods randomised to a default agent).
- study.setting: every setting in which patients were enrolled. study.recruitment_start and recruitment_end: YYYY-MM, or YYYY. study.registration_ids: every registry number given, separated by semicolons.
- arms: dose_mg_per_kg only for a weight-based dose. n_analysed_itt and n_analysed_pp: the numbers in the trial's intention-to-treat and per-protocol analyses.
- Baseline, per arm: age as mean and SD or as median and IQR (whichever is reported); male_n; indication for intubation; severity of illness (score name and value); haemodynamics (blood pressure, heart rate); vasopressor_n (patients on vasopressors before intubation); induction_agent (agent and dose).
- airway: laryngoscope type; the operators' profession and experience; preoxygenation; sugammadex (available or used, and how often); opioid; other co-interventions.
- cluster: only for cluster, stepped-wedge and default-policy trials; otherwise null.
- other_measures: these are not review outcomes. Summarise what is reported, with numbers per arm, in a short phrase.

## Answer structure

<!-- template:start -->
```json
{
 "study": {
  "setting": "multi: prehospital|emergency_department|icu|ward|emergency_surgery|other",
  "countries": "text",
  "sites": "int",
  "recruitment_start": "text",
  "recruitment_end": "text",
  "inclusion_criteria": "text",
  "exclusion_criteria": "text",
  "design": "cat: individual|cluster|stepped_wedge|default_policy",
  "registration_ids": "text"
 },
 "arms": {
  "<arm>": {
   "agent": "text",
   "dose": "text",
   "dose_mg_per_kg": "num",
   "n_randomised": "int",
   "n_analysed_itt": "int",
   "n_analysed_pp": "int",
   "age_mean": "num",
   "age_sd": "num",
   "age_median": "num",
   "age_iqr_low": "num",
   "age_iqr_high": "num",
   "male_n": "int",
   "indication": "text",
   "severity": "text",
   "haemodynamics": "text",
   "vasopressor_n": "int",
   "induction_agent": "text"
  }
 },
 "airway": {
  "laryngoscope": "text",
  "operator_profession": "text",
  "operator_experience": "text",
  "preoxygenation": "text",
  "sugammadex": "text",
  "opioid": "text",
  "other_cointerventions": "text"
 },
 "cluster": {
  "n_clusters": "int",
  "n_periods": "int",
  "icc": "num",
  "model": "text",
  "time_adjusted": "bool",
  "agent_use_by_condition": "text"
 },
 "other_measures": {
  "length_of_stay": "text",
  "ventilator_free_days": "text",
  "icu_free_days": "text",
  "intubating_conditions": "text",
  "time_to_intubation": "text",
  "number_of_attempts": "text"
 }
}
```
<!-- template:end -->
