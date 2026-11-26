# Full-text check (protocol: a human reviewer checks every full-text decision)

`NMB-RSI_fulltext_check.xlsx` lists all 49 reports from `screening/fulltext/retrieval.csv`, grouped by study, with the
automated decision (`screening/runs/ft-v1/decisions.csv`): source (both readers agreed with verified quotes, Claude's
adjudication, or a rule), stratum, the five quoted criteria with page numbers and a quote check, flags and trial ids.
Built by `python3 scripts/screen_ft.py decisions --run screening/runs/ft-v1` and `python3 screening/fulltext/check/make_xlsx.py`.

The reviewer (FGZ or SF) fills the yellow columns for every report: YOUR DECISION (include, exclude, awaiting,
collated), Exclusion reason (first failed criterion), YOUR STRATUM (rct or nrs) and EMERGENCY SURGERY (yes or no;
both prefilled, required for includes) and an optional Note. The human decision is final. Ramsey 2023's
full report (PM38019685) is prefilled with FGZ's decision of 2026-10-05.

On return:
1. Keep the file as `NMB-RSI_fulltext_check_done.xlsx`.
2. `python3 scripts/screen_ft.py check-import --run screening/runs/ft-v1 --xlsx screening/fulltext/check/NMB-RSI_fulltext_check_done.xlsx`
   writes `screening/fulltext/ft_final.csv`, refusing blank or unknown decisions and exclusions without a reason.

## Returned 2026-10-06

FGZ returned the sheet built from `ft-v1` (`NMB-RSI_fulltext_check_done.xlsx`, unchanged). Imported against the `ft-v2` run of record:

```
python3 scripts/screen_ft.py check-import --run screening/runs/ft-v2 --prompt ft-v2 --also-run screening/runs/ft-v1:ft-v1 \
  --xlsx screening/fulltext/check/NMB-RSI_fulltext_check_done.xlsx --corrections screening/fulltext/check/corrections.csv
```

`corrections.csv` holds FGZ's answers of 2026-10-06 and the criterion for each free-text reason; the sheet's own values are kept in each note in `ft_final.csv`.

## Interlibrary loans

Tryba 1994 (PM7925207) arrived 2026-10-07 and joined `ft-v2`. Both readers excluded it on population (elective surgery). FGZ excluded it, confirmed with SF, and his decision replaces the `awaiting` row in `corrections.csv`; `ft_final.csv` was rebuilt with the command above. Malik 2004 (EM40444372) arrived 2026-10-16 and joined `ft-v2` the same way: both readers excluded it on population (elective surgery); FGZ excluded it after discussing with SF (2026-10-17). Bhardwaj 1999 (EM29458750) was not retrieved: no copy could be obtained, so its `retrieval.csv` status is `not retrieved` and it stays `awaiting` (FGZ, 2026-10-17).
