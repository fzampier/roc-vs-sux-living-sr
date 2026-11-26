# Title/abstract review, citation batch (2026-10-07)

The adjudicator marked 29 records of the citation batch (`screening/runs/citations-ta-v5`) unsure, which the
protocol sends to FGZ. `human_FGZ.csv` (calibration form layout) holds a decision for each:

- **17 decided by FGZ**, one by one in conversation (record text as the readers saw it; no model reasons shown).
  All 17 excluded.
- **6 duplicates** of records already screened, found by hand (title typos or year differences the automatic
  matching missed): they keep the held record's decision (all excluded). Named in each note.
- **6 metadata errors** with nothing to screen: 5 DOIs that Crossref lists as deleted, and 1 OpenAlex placeholder
  record (title "Published by John Wiley & Sons Ltd", no DOI). Excluded.

FGZ saw the duplicate and metadata-error lists and did not object. Final decisions come from
`python3 scripts/ta_final.py --batch main:screening/runs/full-ta-v5 --batch ctgov:screening/runs/registries-ctgov-ta-v5 --batch ictrp:screening/runs/registries-ictrp-ta-v5 --batch citations:screening/runs/citations-ta-v5 --review screening/review-2026-10-05/human_FGZ.csv --review screening/review-2026-10-07/human_FGZ.csv`.
