# Trial registry searches

The protocol (Information sources) registers ClinicalTrials.gov and the WHO ICTRP for ongoing, completed and
unpublished trials. The protocol gives no registry search string. FGZ chose drug terms only, for sensitivity
(2026-10-05; changes log).

## ClinicalTrials.gov

| Item | Value |
|---|---|
| Interface | ClinicalTrials.gov API v2 (`https://clinicaltrials.gov/api/v2/studies`), `scripts/registries.py ctgov` |
| Date | 2026-10-05, 16:15 UTC |
| Query | `query.term` = `rocuronium OR succinylcholine OR suxamethonium` (all fields; no filters) |
| Results | 984 studies |
| Already in `screening/records.csv` | 315 (Embase indexes ClinicalTrials.gov records as `EMNCT…`) |
| New records | 669 → `screening/registry_records.csv` |
| Raw response | `search/runs/ctgov-2026-10-05.json` |

New records use the layout Embase gives ClinicalTrials.gov records, on which the readers were calibrated (9 of the
119 calibration records): brief title, year of first submission, journal `clinicaltrials.gov`, publication type
`Clinical Trial`, and an abstract made of "Brief Summary, …" and, if present, "Detailed Description, …".
Record ids are `CT` + the NCT number.

## WHO ICTRP

| Item | Value |
|---|---|
| Interface | ICTRP Search Portal (https://trialsearch.who.int/), basic search, run by FGZ (`search/RUN_ICTRP.md`) |
| Date | 2026-10-05, export at 16:24 UTC |
| Query | `rocuronium OR succinylcholine OR suxamethonium` (no filters) |
| Results | 1,364 trials from 16 registries (ClinicalTrials.gov 377, CTRI 220, ChiCTR 218, JPRN 127, CRIS 105, EU CTR 78, ANZCTR 77, IRCT 56, REBEC 34, ISRCTN 23, PACTR 16, NL-OMON 9, TCTR 8, CTIS 8, DRKS 6, SLCTR 2) |
| Export | CSV (the portal's export), kept as `search/runs/ictrp-2026-10-05.csv`; sha256 `a4266f8cb313c130718cceae520b83cb0e4c923639ff3c71c28db7a461739317` |
| Overlap | All 377 ClinicalTrials.gov trials are already in the records; 2 others cite an NCT number already held |

| New records | 957 → `screening/registry_records_ictrp.csv` (`scripts/registries.py ictrp`) |
| Skipped | 407 → `screening/registry_ictrp_skipped.csv`: 405 already held (377 ClinicalTrials.gov entries, and 28 others whose EudraCT, EU CT, ISRCTN or NCT numbers match a held registration), 2 the same trial as another ICTRP row |

The export holds investigator contact details (public registry data). Leave it out of the future public repo.

ICTRP rows have no summary, so the abstract is built from labelled fields: study type, design, phase, countries, condition, intervention, ages, inclusion and exclusion criteria, outcomes, target size and recruitment status. Empty fields are left out, and HTML entities and line breaks are cleaned. The journal is `WHO ICTRP: <register>`, the publication type `Trial registration`, the year that of registration, and record ids are `IC` + the TrialID. Rows sharing any registry identifier are treated as one trial, and the alphabetically first TrialID is kept.
