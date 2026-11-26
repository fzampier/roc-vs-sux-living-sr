# Title/abstract audit of automated exclusions (check b, 2026-10-05)

The protocol's sensitivity check: a human reviewer (FGZ or SF) screens a random sample of automated exclusions. If an
eligible record is found, the cause is investigated and corrected, all automated exclusions at that stage are
re-screened, and the audit is repeated on a new random sample.

| Frame (in `key.csv`) | Frame size | Drawn | What it is |
|---|---|---|---|
| `all_three_excluded` | 17,774 | 200 | Records GLM 5.3, DeepSeek and GPT-6.1 Sol all excluded, not on FGZ's review sheet |
| `adjudicator_excluded` | 169 | 50 | Records Claude's adjudication excluded, not on FGZ's review sheet |

Frames pool the main, ClinicalTrials.gov and ICTRP batches (changes log, 2026-10-05). Draw: `python3 scripts/audit.py`
(seed 20261005; `random.Random(20261005).sample` over sorted record ids, per frame), from `screening/ta_final.csv`.
The 250 records are on one blind sheet in random order. `make_xlsx.py SF` builds the spreadsheet from SF's calibration
workbook.

**Reviewer: Sunny Fong (SF)**, chosen by FGZ on 2026-10-05. Open `NMB-RSI_audit_SF.xlsx` (the only file sent) and fill the yellow Decision column. Here, include or unsure means the
screening should not have dropped the record. Do not open `key.csv` until every record has a decision.

**Then Claude:**
1. Keep the returned file as `NMB-RSI_audit_SF_done.xlsx`.
2. `python3 scripts/calibration.py form --xlsx screening/audit-2026-10-05/NMB-RSI_audit_SF_done.xlsx --who SF --out screening/audit-2026-10-05`
3. Every include or unsure is a potential miss. Investigate it with FGZ and record the outcome in the changes log.
   A confirmed eligible record triggers the protocol's re-screen and a repeat audit.
