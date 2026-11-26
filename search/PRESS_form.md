---
title: "PRESS 2015 peer review of electronic search strategies"
subtitle: "Rocuronium versus succinylcholine for emergency tracheal intubation in acutely ill adults (living systematic review)"
date: "1 October 2026"
---

# Strategies reviewed

| Item | Detail |
|------|----------------|
| Databases | MEDLINE via PubMed (`search/pubmed.txt`, 16 lines); Embase via Ovid (`search/embase_ovid.txt`, 64 lines) |
| Structure | Block A (randomised trials): neuromuscular blocker terms AND intubation terms AND Cochrane RCT filter, with no setting filter. Block B (non-randomised harms): (rocuronium AND succinylcholine, or any neuromuscular blocker AND harm terms) AND intubation or ventilation terms AND setting terms, excluding case reports. Final line = A OR B |
| Filters | Cochrane Handbook technical supplement v6.5, used verbatim (`search/filters.md`): PubMed box 3.b (2008, sensitivity- and precision-maximising), with one documented addition (`randomised[tiab]`); Embase box 3.f (2023, Ovid) |
| PubMed run | 1 October 2026: 2,809 records. Recall 100% for the development set (13 reports of 12 studies), the held-out trials (2 of 2) and the uncertain held-out studies (3 of 3) |
| Embase run | Not yet executed when reviewed; Ovid syntax errors found when it is run are corrected and logged in `notes/changes-log.md` |
| First pass | Claude Opus 5.5 (Anthropic), with FGZ, 1 October 2026 |
| Second review | Sunny Fong (SF), 1 October 2026 |

# Review by element

Ratings: **No revisions**, **Revision(s) suggested**, **Revision(s) required**.

| PRESS element | First pass (Claude): checks and changes | Second review (SF) |
|------|----------------|------|
| 1. Translation of the research question | All eligibility concepts mapped. Block A has no setting limit, so setting is judged at screening. **Changed:** added air-medical synonyms `aeromedical` and `HEMS` to the setting block. **Noted, unchanged:** Block B requires a setting term, so cohorts defined only by a condition (for example myocardial infarction or COVID-19) may be missed; both examples found so far are ineligible | No revisions |
| 2. Boolean and proximity operators | Nesting checked: PubMed #8, #15, #16; Embase 11, 24, 27, 63, 64. NOT is used only for animal-only records and, in Block B, case reports. No changes | No revisions |
| 3. Subject headings | MeSH and Emtree headings for drugs, intubation, ventilation, harms and settings checked. **Changed:** added "Drug-Related Side Effects and Adverse Reactions"[Mesh] (PubMed #11) and `exp adverse drug reaction/` (Embase 15) | No revisions |
| 4. Text word searching | Brand names, truncation, hyphen variants and British spelling checked. **Changed:** added `asystol*`, `awake*` and `allerg*` (PubMed #10; Embase 16) | No revisions |
| 5. Spelling, syntax and line numbers | PubMed reported no unmatched or ignored terms. Embase line references re-checked after renumbering the Cochrane filter (lines 28–62; final lines 63–64). No changes | No revisions |
| 6. Limits and filters | No language or date limits. Cochrane filters used verbatim, with one documented addition. No changes | No revisions |

# Overall evaluation

| Reviewer | Overall rating | Comments |
|------|------|----------------|
| First pass (Claude) | Revision(s) suggested | Additions above applied and re-validated (recall unchanged at 100%; 2,809 records) |
| Second review (SF) | **No revisions** | Approved both strategies as revised after the first pass; no comments on individual elements (reported by FGZ, 1 October 2026) |

**Addendum (1 October 2026, after the review):** Ovid rejected Cochrane Embase box 3.f line 23 as published ("Unbalanced index indicators"). It was rewritten without the nested field tag, keeping its meaning: `(((case adj control$) and random$) not randomi?ed controlled).ti,ab.`.

Reference: McGowan J, Sampson M, Salzwedel DM, Cogo E, Foerster V, Lefebvre C. PRESS Peer Review of Electronic Search Strategies: 2015 Guideline Statement. J Clin Epidemiol. 2016;75:40–6 (PMID 27005575).
