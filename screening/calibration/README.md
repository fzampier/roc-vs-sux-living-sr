# Title/abstract calibration set

This is the human standard for the LLM screening gate (spec §7.3). It holds 119 records: 100 drawn at random from `screening/records.csv` (seed 20261001, `draw.json`) plus the 19 reference-set reports, in shuffled order. Start only after the PROSPERO co-author approvals.

**FGZ and SF, independently:**

1. Open your own form: `human_FGZ.csv` or `human_SF.csv`. Each form has exactly the text the models see. Abstracts marked `pubmed` in `abstract_source` were retrieved from PubMed because the database record had none.
2. Fill `decision` with `include`, `exclude` or `unsure` for every row, and `note` if useful.
   - Judge against the protocol's eligibility criteria at title/abstract stage: exclude only when the record clearly fails a criterion.
   - `screening/prompts/ta-v1/reader_system.md` is the same criteria as given to the models.
3. Do not open `set.csv` (it flags the reference records) or the other person's form until both forms are complete.

The same forms were handed out as spreadsheets on 2026-10-02: `NMB-RSI_calibration_FGZ.xlsx` and `NMB-RSI_calibration_SF.xlsx`. They hold the same rows and text, with a decision dropdown and the criteria on an Instructions sheet. Returned spreadsheets are kept as `NMB-RSI_calibration_<initials>_done.xlsx` and converted back into `human_<initials>.csv` with `python3 scripts/calibration.py form --xlsx <returned.xlsx> --who <initials>`, which refuses changed record text and any blank or unknown decision.

Returned:

- FGZ 2026-10-02 (119/119). FGZ screened by voice: Codex (OpenAI) read each title and abstract aloud, FGZ spoke the decision and any note, and Codex entered them in the spreadsheet. FGZ then edited the notes in the spreadsheet. Every decision is FGZ's own.
- SF 2026-10-03 (119/119). Row 28 (EM2027599383, the SCCM 2023 rapid sequence intubation guideline) came back with no decision. On 2026-10-03, FGZ reported that SF intended to exclude it, and it is recorded as exclude with `--fill EM2027599383=exclude`. The spreadsheet is kept as returned.

**Then together:**

4. Compare the forms, resolve disagreements by discussion, and save `consensus.csv` (one row per record: `order,record_id,decision,basis,note`, where `basis` is `agreed` or `resolved`).
   - Agreement: 109 of 119 records (kappa 0.66 for include/exclude/unsure; 0.68 for exclude vs keep).
   - The consensus workbook `NMB-RSI_calibration_consensus.xlsx` (2026-10-03) lists the 10 disagreements with both decisions and notes, and has a yellow Consensus column. The 109 agreed records are on a separate sheet for reference, and their shared decision is their consensus.
   - Returned 2026-10-03 and kept as returned: `NMB-RSI_calibration_consensus_done.xlsx` (sha256 `c92cf8dc773ea79b1567b8830cbaa0b3965ef64f0701435ea46c47911254d0c1`). FGZ and SF discussed the 10 records together, and FGZ entered the Consensus column. The Consensus note column is blank. SF's notes on the sheet were updated with SF's reasoning; SF's original notes remain in `human_SF.csv`.
   - SF consulted the full text for 5 of the 10 records (#19, #60, #63, #77, #114).
   - #77 (PM33485698): SF's note leans towards include. On 2026-10-03, FGZ confirmed exclude as the agreed decision.
   - Reference record Mazurek 1998 (`emergproc1998`, row 54) is a paediatric-only trial that had been labelled an emergency-surgery RCT. FGZ ruled it ineligible on 2026-10-03, and its `stratum` in `set.csv` and `search/reference_set.csv` is now `ineligible`. It is no longer a reference RCT for the gate, and as a consensus exclusion it counts as an ordinary negative.
   - `python3 scripts/calibration.py consensus --xlsx screening/calibration/NMB-RSI_calibration_consensus_done.xlsx` wrote `consensus.csv`: 119 records (109 agreed, 10 resolved), 12 include, 104 exclude and 3 unsure. It checks the workbook against both forms: every record appears once, the decisions and record text match the forms, and every disagreement has a consensus decision.
5. Claude runs the readers on `ids.txt`: GLM and Kimi through their APIs, and Claude itself in Claude Code as `claude-reader`. It then scores them: `python3 scripts/calibration.py score --run screening/runs/<calibration-run>`. The score reports kappa between the two forms.

**Results (2026-10-03).** Gate: no reference RCT missed; at most 1 enriched positive missed (13 reference records the consensus kept); specificity ≥80% (104 consensus exclusions); parse failures <5%. Each run folder holds its `calibration_score.md`.

| Reader | Prompt | Run (`screening/runs/`) | Ref. RCT missed | Enriched missed | Specificity | Parse failures | Gate |
|---|---|---|---|---|---|---|---|
| GLM 5.3-Flash | ta-v1 | `calibration-2026-10-03` | 0 | 3 (Fuller 2022, Li 2021, Groth 2018) | 100.0% | 0.0% | FAIL |
| Kimi 3.0 | ta-v1 | `calibration-2026-10-03` | 0 | 1 (Groth 2018) | 99.0% | 0.0% | PASS |
| Claude (claude-reader) | ta-v1 | `calibration-2026-10-03` | 0 | 0 | 98.1% | 0.0% | PASS |
| GLM 5.3-FlashX | ta-v3 | `calibration-2026-10-03-glm-5.3-flashx` | 0 | 2 (Li 2021, Groth 2018) | 99.0% | 0.0% | FAIL |
| GLM 5.3 | ta-v2 | `calibration-2026-10-03-glm-5.3` | 0 | 1 (Li 2021) | 99.0% | 1.7% | PASS |
| DeepSeek V4.1 Flash | ta-v4 | `calibration-2026-10-03-deepseek-flash` | 0 | 1 (Groth 2018) | 99.0% | 0.0% | PASS |
| GPT 6-Luna | ta-v6 | `calibration-2026-10-04-gpt-6-luna` | 0 | 2 (Fuller 2022, Groth 2018) | 99.0% | 0.0% | FAIL |
| GPT 6-Luna (replicate) | ta-v6 | `calibration-2026-10-04-gpt-6-luna-r2` | 0 | 2 (Fuller 2022, Groth 2018) | 99.0% | 0.0% | FAIL |
| GPT-6.1 Sol (Flex tier) | ta-v7 | `calibration-2026-10-04-gpt-6.1-sol` | 0 | 0 | 97.1% | 0.0% | PASS |

- After GLM 5.3-Flash failed, FGZ chose to try GLM upgrades. GLM 5.3-FlashX and GLM 5.3 were each scored once on the same set. Their prompt folders (`ta-v3`, `ta-v2`) hold the same criteria text as `ta-v1`; only the GLM model differs.
- GLM 5.3's two parse failures are answers cut off by the token limit (4,000, then 8,000) on Fuller 2022 and Ramsey 2023. In the full run, a reader with no valid answer sends the record to the adjudicator; the record is never auto-excluded.
- As a pair (GLM 5.3 + Kimi 3.0), 103 records would be dual exclusions, 11 dual includes and 5 adjudicated. One record the consensus kept would be dual-excluded: #87 (EM29469213, a 1999 letters item with no abstract, consensus unsure). No reference record would be.
- DeepSeek V4.1 Flash (`deepseek-flash`), first in the protocol's replacement order, was scored after the full-run cost estimate for GLM 5.3 + Kimi (~$160–180) proved too high. Pairs on this set, as records the consensus kept but both readers would exclude:
  - GLM 5.3 + DeepSeek: #87 only.
  - GLM 5.3-FlashX + DeepSeek: #87 and Groth 2018 (reference).
  - Kimi + DeepSeek: #87 and Groth 2018 (reference).
  - GLM 5.3 + Kimi: #87 only.
- **Full-run pair, chosen by FGZ on 2026-10-03: GLM 5.3 + DeepSeek V4.1 Flash, prompt `ta-v5`.** These are the two calibrated reader settings, with criteria text identical to `ta-v1`. Kimi 3.0 passed but is dropped for cost.
- The adjudicator queue in `calibration-2026-10-03` (3 GLM 5.3-Flash vs Kimi disagreements) was answered and imported for the record only. That reader pair is not used.
- GPT 6-Luna (`gpt-6-luna`, OpenAI) was scored on 2026-10-04 as a candidate third reader under the pre-specified trigger (changes log). It failed the gate: it missed Fuller 2022 and Groth 2018, and it kept Li 2021. It cannot be the third reader, so if the trigger fires the third reader is Kimi 3.0. `gpt-6-luna` accepts only the default temperature (1) and returns no `system_fingerprint` (`screening/prompts/ta-v6/config.json`).
- At FGZ's request, GPT 6-Luna was run a second time on the same set (2026-10-04, 22:42 MDT) to see whether the failure was run-to-run variation. Both runs gave identical decisions on all 119 records (kappa 1.00) and the same two misses, so the failure is reproducible.
- GPT-6.1 Sol (`gpt-6.1-sol`, OpenAI, Flex tier) was scored on 2026-10-04 at 23:02 MDT, after the third-reader selection rule was fixed (changes log). It passed with no enriched positive missed; it marked Fuller 2022 and Groth 2018 unsure. Specificity 97.1% (3 of 104 consensus exclusions kept). Under the selection rule it is the third reader if the trigger fires (Kimi 3.0 missed 1).

**Run-to-run repeatability (2026-10-05).** Every calibration record is also in `screening/records.csv`, so the full run gave GLM 5.3 and DeepSeek a second pass over the same 119 records.

| Reader | Run 1 | Run 2 | Identical decisions | Kappa (3-way) | Kappa (exclude vs keep) | Gate, run 1 | Gate, run 2 |
|---|---|---|---|---|---|---|---|
| GLM 5.3 | `calibration-2026-10-03-glm-5.3` | `full-ta-v5` | 115/119 | 0.82 | 0.87 | PASS (1 missed) | FAIL (3 missed: Fuller 2022, Li 2021, Groth 2018) |
| DeepSeek V4.1 Flash | `calibration-2026-10-03-deepseek-flash` | `full-ta-v5` | 114/119 | 0.79 | 0.79 | PASS (1 missed) | FAIL (3 missed: Fuller 2022, Li 2021, Groth 2018) |
| GPT 6-Luna | `calibration-2026-10-04-gpt-6-luna` | `calibration-2026-10-04-gpt-6-luna-r2` | 119/119 | 1.00 | 1.00 | FAIL (2 missed) | FAIL (2 missed) |

- The flips are concentrated in borderline non-randomised reference records, the same records on which FGZ and SF disagreed most.
- GLM 5.3's run-1 pass counted its 2 parse failures (Fuller 2022, Ramsey 2023) as not excluded. The gate's scoring treats a record without an answer that way, which favours a model that truncates on hard records.
- GPT-6.1 Sol's pass is a single run.
