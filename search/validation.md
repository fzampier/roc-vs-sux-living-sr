# Search validation report

## PubMed (run 2026-10-01T20:09:21, NCBI E-utilities)

| Line | Concept | Hits |
|---|---|---|
| #1 | Drug names (roc, sux) | 12,399 |
| #2 | NMB class terms | 37,189 |
| #3 | Intubation / airway | 212,789 |
| #4 | RCT filter part 1 (+ randomised) | 1,379,870 |
| #5 | RCT filter part 2 | 988,227 |
| #6 | RCT filter (union) | 1,899,610 |
| #7 | Animals not humans | 5,504,344 |
| #8 | **Block A: RCTs** | 2,027 |
| #9 | Mechanical ventilation | 147,468 |
| #10 | Specific harms | 1,189,138 |
| #11 | General adverse-event terms | 3,039,080 |
| #12 | Emergency / prehospital setting | 805,754 |
| #13 | ICU / critical illness / trauma | 1,778,442 |
| #14 | Rocuronium AND succinylcholine | 585 |
| #15 | **Block B: NRS harms** | 936 |
| #16 | **Final: A OR B** | 2,809 |

Final line #16: **2,809 records**. PubMed reported no unmatched or ignored terms.

**Records saved:** the full result set was exported on 2026-10-01 at 21:05 (2,809 records, unchanged): PMIDs in `search/runs/pubmed-2026-10-01-pmids.txt` and full MEDLINE records (importable into reference managers) in `search/runs/pubmed-2026-10-01.medline.txt`.

## Reference set

- **Development (13):** studies identified in the 2026-10-01 landscape scan: 3 RCT-stratum records (Marsch 2011,
  CURASMUR 2019 and its cardiac-arrest secondary report), 2 emergency-surgery RCTs (Larsen 2005, Sluga 2005), and
  8 comparative non-randomised studies (April 2018, DeMasi 2024, Hiestand 2011, Ramsey 2023, Simmer 2025,
  Patanwala 2016, Groth 2018, Fuller 2022).
- **Held-out (2 confirmed + 3 uncertain):** identified only through PubMed citation links (`scripts/heldout_pool.py`), screened by title, then
  abstract, without any keyword pre-filtering (`search/heldout_pool.csv`: 174 candidates; 169 excluded, 2 eligible, 3
  uncertain). Seeds and links: CURASMUR cited-by 43; Marsch cited-by 34; Tran 2015 references 62; Pappal 2021
  references 40; DeMasi 2024 references 13.
  - Eligible: Mazurek 1998 (PMID 9842809; emergency procedures) and Andrews 1999 (PMID 9926179; elective or emergency
    surgery, eligible if emergency data are separable). Both are in the emergency-surgery (sensitivity) stratum.
    - Correction 2026-10-03: Mazurek 1998 is a paediatric-only trial (PubMed MeSH Child and Adolescent; Children's
      Memorial Hospital, Chicago). Both reviewers excluded it in calibration, and FGZ ruled it ineligible. Its stratum in
      `reference_set.csv` is now `ineligible`. Held-out emergency-surgery RCT recall is 1/1 (100%), so the stopping rule
      is unchanged.
  - Uncertain (comparative rocuronium-vs-succinylcholine ED studies whose abstracts report no listed harm, or whose comparator
    composition is unknown): Patanwala 2011 (21182564), Li 2021 (33441534), Pappal 2021 ED-AWARENESS (33485698).
    Tracked separately; not part of the stopping rule.
- **Seeds with no PubMed reference links today:** SCCM 2023 RSI guideline (37707379), Mendes 2026 (41955334), Fuller 2022
  (35866657). The Mendes 2026 reference list was reviewed by hand from the full text: its studies compare NMB with no
  NMB, so none is eligible here.

All held-out items were identified for search validation only; formal screening follows registration.

## Recall

| Set / stratum | Retrieved | Total | Recall |
|---|---|---|---|
| development/RCT | 3 | 3 | 100% |
| development/RCT-sens | 2 | 2 | 100% |
| development/NRS | 8 | 8 | 100% |
| heldout/RCT-sens | 2 | 2 | 100% |
| heldout_uncertain/NRS | 3 | 3 | 100% |

## Misses and fixes

None. No development or held-out study was missed. The only changes after the held-out check were PRESS first-pass additions
(below); these add OR terms only, which can only increase recall, and the re-run reproduced 100% recall in every group.

## Stopping rule (spec §6)

- RCTs (held-out): 100% (2/2, both emergency-surgery trials). **Met** for the studies reachable today.
- Non-randomised studies (held-out): no confirmed held-out study yet (the 3 uncertain ones were all retrieved).
  **Not yet assessable.** It will be completed before screening (Task 7) from the reference lists of the SCCM 2023
  guideline and Fuller 2022, which are not deposited in PubMed.

## PRESS 2015 first pass (Claude, 2026-10-01)

Both strategies (`search/pubmed.txt`, `search/embase_ovid.txt`) were reviewed against the six PRESS 2015 elements.

| Element | Checked | Findings | Fix |
|---|---|---|---|
| 1. Translation of the research question | Concepts map to the eligibility criteria: drug (rocuronium, succinylcholine, plus NMB class terms) × intubation; Block A adds the RCT filter with no setting limit (setting judged at screening); Block B (NRS harms) adds harms × setting, with ventilation terms alongside intubation | Setting block lacked air-medical synonyms used in HEMS literature | Added `aeromedical`, `HEMS` (PubMed #12; Embase 21) |
| 2. Boolean and proximity operators | Nesting of #8, #15, #16 (PubMed) and 11, 24, 27, 63, 64 (Embase); NOT applied only to animals and (Block B) case reports | Correct; no proximity operators needed outside the Cochrane filter | None |
| 3. Subject headings | MeSH: Rocuronium, Succinylcholine, Neuromuscular Blocking Agents (exploded, covers depolarizing/non-depolarizing), Intubation, Intratracheal, Rapid Sequence Induction and Intubation, Airway Management, Respiration, Artificial, harm and setting headings. Emtree equivalents in Embase | No heading for adverse drug reactions | Added "Drug-Related Side Effects and Adverse Reactions"[Mesh] (PubMed #11) and `exp adverse drug reaction/` (Embase 15) |
| 4. Text-word searching | Brand names (Zemuron, Esmeron, Anectine, Quelicin, Scoline), "succinyl choline", truncation (intubat*, paralytic*, laryngoscop*), hyphen variants (rapid-sequence), British spelling (randomised) | Awareness-with-paralysis studies may say "awake" without "awareness"; asystole and allergic reactions not covered | Added `asystol*`, `awake*`, `allerg*` (PubMed #10; Embase 16) |
| 5. Spelling, syntax and line numbers | PubMed: E-utilities reported no unmatched or ignored terms. Embase: line references re-checked after renumbering the Cochrane filter (28–62; or/28-46, or/48-60, 47 NOT 61; final 63–64) | Correct. Ovid syntax cannot be executed here; the PI reports any error message verbatim (`search/RUN_EMBASE.md`) | None |
| 6. Limits and filters | No language or date limits. Cochrane filters used verbatim except for two documented changes (`randomised[tiab]` added in PubMed; Embase box 3.f line 23 rewritten without a nested field tag; see `search/filters.md`): PubMed Box 3.b (2008, sensitivity- and precision-maximizing) and Embase Box 3.f (2023, Ovid). Case-report exclusion in Block B only; animal-only exclusion in both | Correct | None |

## Embase execution form

Embase is run as a 24-line form (`search/embase_ovid_compact.txt`; paste guide `search/EMBASE_PASTE.md`) that is logically identical to the 64-line strategy in the protocol (`search/embase_ovid.txt`). Concept blocks are merged into single statements. The Cochrane filter's 13 exclusion lines stay separate, exactly as published, because Ovid rejected them merged into one line ("Unbalanced index indicators"). Every term appears in both versions. The final line is #24.

## Embase run (2026-10-01)

Embase 1974 to 2026 September 29 (Ovid), run by FGZ. The randomised-trial block (#23) found 10,973 records, the harms block (#7) 8,164, and the final line (#24) **15,897** (3,240 in both blocks). The full history is in `search/runs/embase-2026-10-01-history.md`.

The volume comes mainly from Embase's indexing of every drug used in a study, so routine anaesthesia trials that used rocuronium are captured. **Decision (PI, 2026-10-01): keep the strategy as registered.** LLM-assisted screening absorbs the volume, the human workload is unchanged, and the strategy's sensitivity is preserved. The recall check runs on the RIS export.

## Embase export and recall (2026-10-01)

Exported in five RIS batches (Complete Reference; `search/runs/embase/embase_batch01..05_*.ris`). Together they hold **15,897 unique records** (by Embase accession number), matching Ovid line #24.

| Set / stratum | Retrieved | Total | Recall |
|---|---|---|---|
| development/RCT | 3 | 3 | 100% |
| development/RCT-sens | 2 | 2 | 100% |
| development/NRS | 8 | 8 | 100% |
| heldout/RCT-sens | 2 | 2 | 100% |
| heldout_uncertain/NRS | 3 | 3 | 100% |

Matched with `scripts/ris_recall.py` (PMID, then DOI, then title).

## Held-out validation from reference lists not in PubMed (2026-10-01)

Full texts: SCCM 2023 RSI guideline (`papers/acquisto2023_sccm-rsi-guideline.pdf`; 114 references) and Fuller 2022 (`papers/fuller2022_crit-care-med_author-manuscript.pdf`; 71 references). Every reference was screened by title, without keyword pre-filtering, and abstracts were checked where needed.

- **Already in the reference set:**
  - SCCM: Groth 2018, Patanwala 2016, CURASMUR 2019, Marsch 2011, April 2018, Hiestand 2011, Larsen 2005, Patanwala 2011 and ED-AWARENESS 2021.
  - Fuller: April 2018 and ED-AWARENESS 2021.
- **New uncertain study:** Laurin 2000 (PMID 11099426), a prospective ED cohort comparing succinylcholine (n=382) and rocuronium (n=138) that recorded complications; whether it reports a listed harm is confirmed at full text. Added as `heldout_uncertain`.
- **Not in PubMed, so not testable:** Kumar et al. and Rao et al. (roc vs sux haemodynamics; setting not stated).
- **Excluded:**
  - NMB vs none (Mosier 2015, Wilcox 2012, Li 1999, Sato/JEAN, Trakulsrichai, Bozeman 2006)
  - sedation-timing outcomes (Korinek, Watt, Billups, Johnson, Kilber, Lembersky)
  - elective or ophthalmic surgery (Chung, Kwon, Mencke, Tang, Taha, Vinik, Chiu)
  - patient weight (Patanwala 2017)

**Recall with Laurin 2000 added:** PubMed (re-run 2026-10-01; 2,810 records, one more than the 21:05 baseline export) and Embase (15,897-record export) each retrieved **19 of 19** reference reports: development 13/13, held-out trials 2/2, uncertain non-randomised 4/4.

**Conclusion.** Both reference lists' comparative rocuronium-vs-succinylcholine evidence in acutely ill adults is already in the development set or retrieved as uncertain held-out studies. They contribute no additional confirmed-eligible non-randomised study, so a held-out recall for confirmed non-randomised studies cannot be computed; every candidate found was retrieved by both databases. Held-out validation is closed.

## PRESS 2015 second review (Sunny Fong, 2026-10-01)

No revisions: both strategies approved as revised after the first pass. Completed form: `search/PRESS_form.md` (PDF alongside).

## Pending before screening (Task 7)

