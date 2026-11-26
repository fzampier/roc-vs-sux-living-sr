# INSPECT-SR assessment (protocol v1.1)

Every included randomised trial is assessed with INSPECT-SR (guidance v1.1.2, `papers/methods/`) after full-text eligibility and before extraction and risk of bias. FGZ and SF assess independently, then reach consensus. Plan: `docs/superpowers/plans/2026-10-06-inspect-sr-sheets.md`.

- `support/<trial>.md`: facts prepared by Claude for the assessors (post-publication notices, registration against report, recomputed p-values); no judgement. Built by `scripts/inspect_support.py`; statistics completed by one fresh Claude subagent per trial with `scripts/stats_check.py`.
- `checks.csv`: the 26 items (21 checks, 4 domain judgements, overall), in the guidance's wording, with where to look in the support file.
- `NMB-RSI_inspect-sr_FGZ.xlsx`, `NMB-RSI_inspect-sr_SF.xlsx`: blank forms, one tab per trial. Built by `python3 screening/inspect-sr/make_xlsx.py forms`.

When a form returns as `NMB-RSI_inspect-sr_<FGZ|SF>_done.xlsx`:

```
python3 scripts/inspect_sr.py import --xlsx screening/inspect-sr/NMB-RSI_inspect-sr_FGZ_done.xlsx --reviewer FGZ
```

This writes `human_FGZ.csv` (or `human_SF.csv`). It refuses a form with a missing tab, an edited check, an unknown response, or a missing response or reason (reasons are required for Yes, Unclear, Not applicable and every judgement). After a domain judged Serious concerns, blanks are accepted except the overall judgement.

FGZ's form was returned 2026-10-06 with 38 reasons missing; they were completed with him in Claude Code (drafted from his statements and the support files, each approved by him) and every change is in `fgz_form_edits.csv` (date, item, old, new, source). The form as returned is in the git history (commit 2ab4c01).

SF's form was returned 2026-10-10 (as returned: commit 2a4c110). It is imported for the five trials the forms cover (`--studies curasmur,larsen2005,marsch2011,persa2019,sluga2005`); its Makandar 2026 tab is not imported, as the rule below settles that trial. Five blank domain reasons where every check in the domain was answered No were filled with "All checks in this domain answered No." (FGZ's approval); the five items that need SF's own judgement went back to him. His revised form, the same day, answered them and also changed Marsch 2011 D4 and overall from No concerns to Some concerns; the five fills were re-applied to it. Every change is in `sf_form_edits.csv`.

Consensus 2026-10-10: FGZ and SF together on a call, in Claude Code, one disagreement at a time (5 trials, `--studies curasmur,larsen2005,marsch2011,persa2019,sluga2005`). For each item Claude showed both responses, the support-file facts and the guidance passage, and recorded the decision with a reason drafted from it; Claude made no judgement. Agreed items were kept, except where a decision changed their basis (Marsch, Persa and Sluga domain and overall reasons; Sluga 4.8 aligned with CURASMUR and Marsch). SF's CURASMUR 2.3 reason was corrected to August 2016, at FGZ's instruction. Persa 2.3 was changed from Yes to No after the guidance on 2.3 was shown (sample size shortfall and outcome switching are outside the check); its Domain 2 stayed serious concerns on late registration. Result (`summary.md`, reasons in `judgements.csv`): CURASMUR no concerns; Larsen 2005, Marsch 2011 and Sluga 2005 some concerns; Persa 2019 serious concerns. With the rule below, 4 RCTs go on to extraction and 5 are excluded.

When both are imported:

```
python3 screening/inspect-sr/make_xlsx.py consensus
python3 scripts/inspect_sr.py consensus --xlsx screening/inspect-sr/NMB-RSI_inspect-sr_consensus_done.xlsx
```

The consensus workbook shows both assessors side by side, prefilled where they agree. The import checks the FGZ and SF columns against the imported forms, applies the same rules to the consensus, and writes `judgements.csv` (both assessors, agreement, consensus response and reasons, guidance version) and `summary.md` (domain and overall judgement per trial).

## Rule for unregistered trials (FGZ and SF, 2026-10-07)

A trial whose report was published in 2011 or later, in a journal not indexed in MEDLINE, with no trial registration, is judged **serious concerns** without the forms. Classified as operational (changes log).

`rule_unregistered.csv` applies it to every included randomised trial:
- **Not in MEDLINE.** Shown by the report having no PubMed record.
- **No registration.** None is named in the report, and none was found in the ClinicalTrials.gov and ICTRP exports of 2026-10-05 (`search/runs/`), searched by authors' institutions.
- **Outcome.** Four trials meet the rule: Makandar 2026, Belekar 2013, Sutradhar 2017 and Ahmad 2020. The other five go through the forms and the consensus.

The four still have support files with recomputed statistics. FGZ read them before confirming the rule on 2026-10-07; each of the four prints at least one impossible or unreproducible value. No item-by-item forms are filled for these four.
