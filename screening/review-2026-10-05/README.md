# Title/abstract human review (2026-10-05)

FGZ's remedy for the failed check (a) (changes log, 2026-10-05), combined with the records the adjudicator marked
unsure, which the protocol sends to FGZ. One blind sheet, so each record is judged on its title and abstract alone.

| Kind (in `key.csv`) | Records | What it is |
|---|---|---|
| `outcomes_exclusion` | 52 (main batch) | Final exclusions in which any reader or the adjudicator cited the outcomes rule |
| `adjudicator_unsure` | 37 (36 main, 1 ClinicalTrials.gov) | Records Claude's adjudication marked unsure |

Built by `python3 scripts/review.py` (seed 20261005; the order depends only on the seed); the spreadsheet by `make_xlsx.py`. Li 2021 (PM33441534), the
reference record that failed check (a), goes to full text whatever the review decides; it is on the sheet so that
the sheet stays blind.

**Reviewer: FGZ alone** (FGZ's choice, 2026-10-05; SF does not review this sheet). Open `NMB-RSI_review_FGZ.xlsx` and fill the yellow Decision column (include, exclude or unsure;
include and unsure both send a record to full text). Do not open `key.csv` until every record has a decision.

**Then Claude:**
1. Keep the returned file as `NMB-RSI_review_FGZ_done.xlsx`.
2. `python3 scripts/calibration.py form --xlsx screening/review-2026-10-05/NMB-RSI_review_FGZ_done.xlsx --who FGZ --out screening/review-2026-10-05`
   writes the decisions into `human_FGZ.csv`. It refuses changed record text and any blank or unknown decision.
3. Apply them as the final title/abstract decisions for these records. FGZ's decision replaces the automated one;
   include and unsure go to full text.
4. Then draw the check (b) audit sample (frame and seed in the changes log).
