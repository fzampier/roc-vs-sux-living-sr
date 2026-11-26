## Part: study characteristics (non-randomised study)

- study.design; data_source: the registry, database or trial the data come from; site_names; recruitment_start and recruitment_end: YYYY-MM, or YYYY; comparator_composition: who is in each group (for example, every patient given succinylcholine as the first neuromuscular blocker).
- groups.rocuronium and groups.succinylcholine: n; dose as reported (typical dose or range); baseline as for trials (age as mean and SD or as median and IQR; male_n; indication; severity; haemodynamics; vasopressor_n; induction_agent).
- airway: as for trials, for the whole cohort.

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
  "design": "cat: prospective_cohort|retrospective_cohort|registry|case_control|secondary_analysis_of_trial|other",
  "data_source": "text",
  "site_names": "text",
  "comparator_composition": "text"
 },
 "groups": {
  "rocuronium": {
   "n": "int",
   "dose": "text",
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
  },
  "succinylcholine": {
   "n": "int",
   "dose": "text",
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
 }
}
```
<!-- template:end -->
