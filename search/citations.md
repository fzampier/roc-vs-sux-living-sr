# Citation chasing

The protocol (Information sources) says reference lists of included studies and relevant reviews are screened, and
forward citations of included studies are identified. Run by Claude on 2026-10-07 with `scripts/citations.py run`.

## Seeds

- **Included studies, backward and forward:** the 21 included articles in `screening/fulltext/ft_final.csv`.
- **Topic reviews, backward only:** systematic reviews and guidelines whose question includes rocuronium versus
  succinylcholine for intubation (FGZ, 2026-10-07): Perry 2002, Perry 2003 (Cochrane), Karcioglu 2006,
  Lysakowski 2007, Perry 2008 (Cochrane), Tran 2015 (Cochrane), Tran 2017, de Carvalho 2021, the SCCM 2023 RSI
  guideline (full guideline, PMID 37707379) and Mendes 2026. Malhotra 2023 exists only as conference abstracts, so it
  has no reference list.

## Sources

| Source | Backward links | Forward links |
|---|---|---|
| OpenAlex (`referenced_works`; works citing the seed) | 1,014 | 677 |
| Europe PMC (`references`; `citations`) | 942 | 418 |
| Reference lists copied from the PDF text (`search/citations_pdf_refs.csv`) | 68 | — |

- **PDF lists.** Persa 2019 and Makandar 2026 have no deposited reference list. A fresh subagent copied their
  lists from the text layers (38 and 30 entries). 65 entries match the text exactly; the other 3 cross a page
  break and match word for word.
- **Forward cut-off.** The harvest date, 2026-10-07.
- **Archive.** Every response is kept in `search/runs/citations-2026-10-07/`; a re-run reads from there.

## Matching

- **Joining links into works.** Links are joined by PMID, DOI or OpenAlex id, or by the same normalised title
  (at least 20 characters) with years at most one apart. Shorter titles join only with the same year and journal.
- **Against what was already screened.** Each work is matched by PMID, then DOI, then title (years at most one
  apart) against `screening/records.csv`, both registry record files and `screening/fulltext/retrieval.csv`.
  Every link and its outcome is in `search/citations_links.csv`.

| Works | Count |
|---|---|
| Linked works (from 3,119 links) | 1,138 |
| Seeds linked by other seeds | 27 |
| Already screened | 383 |
| No title and no PMID (journal-issue pages, untitled references): nothing to screen | 36 |
| **New, to screen** | **692** (368 backward only, 311 forward only, 13 both) |

The 692 new works are in `screening/citation_records.csv`, in the `records.csv` layout. Abstracts come from
PubMed where a PMID exists, otherwise OpenAlex. 481 records are PubMed records and 514 have an abstract; the
rest are screened on the title, leaning towards inclusion (existing rule). Record ids are `CIPM` + PMID, `CIOA` +
OpenAlex id, or `CIX` + a hash of title, year and journal.

- **Known residual duplicate.** Europe PMC garbles the title of Bhardwaj 1999 (already at full text, on loan), so
  it is among the 692. Records that pass title/abstract screening are checked by hand against the records held
  before full text.

## Screening (2026-10-07)

Same pipeline as the registry batches:
- **Readers.** `ta-v5` in `screening/runs/citations-ta-v5`: GLM 5.3 answered 691 of 692, DeepSeek V4.1 Flash all
  692, with DeepSeek's fingerprint unchanged.
- **Third reader.** GPT-6.1 Sol (`ta-v8`, `screening/runs/citations-ta-v8-sol`) re-screened the 621 dual
  exclusions and kept 43.
- **Adjudication.** Claude adjudicated 109 records with fresh blind subagents.
- **Unsure records.** FGZ decided the 29 marked unsure (`screening/review-2026-10-07/`).

| Outcome | Records |
|---|---|
| Excluded by all three readers | 578 |
| Excluded by the adjudicator | 78 |
| Excluded at FGZ's review (17 his decision, 6 duplicates of screened records, 6 metadata errors) | 29 |
| **To full text** | **7** |

- **To full text:** Patel 1995 (conference abstract; trace the full report), Hankins 2012, Belekar 2013,
  Sutradhar 2017, Ahmad 2020 and Nga Nomo 2021. The 7th is Bhardwaj 1999, a duplicate of EM29458750, already
  at full text and on loan.
- **No trace flags** among the exclusions.
- **Check (b)** was not extended to this batch (FGZ, 2026-10-07; changes log).

## Full text (2026-10-07)

| Report | Retrieval | Readers (`ft-v2`) | FGZ's decision |
|---|---|---|---|
| Belekar 2013 | open-access PDF | include, RCT, emergency surgery | include, RCT, emergency surgery |
| Sutradhar 2017 | open-access PDF | include, RCT, emergency surgery | include, RCT, emergency surgery |
| Ahmad 2020 | open-access PDF | split; adjudicator unsure (ages 12-60) | include, RCT, emergency surgery |
| Nga Nomo 2021 | open-access PDF | exclude, design (before-after allocation) | exclude, design |
| Hankins 2012 | library PDF (FGZ); the readers read the text FGZ pasted from it | exclude, report type (literature-review column) | exclude, report type |
| Patel 1995 | conference abstract; no full report found | rule: exclude, report type | exclude, report type |

- **INSPECT-SR.** The three new trials meet the INSPECT-SR rule for unregistered trials (`screening/inspect-sr/README.md`): serious concerns.
- **No second round.** Their citations are not chased, because they do not reach the synthesis. No study from citation chasing is included in the review.
