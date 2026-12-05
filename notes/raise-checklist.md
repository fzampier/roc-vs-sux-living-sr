# RAISE check: reporting AI use in this review

_Checked 2026-10-10 by Claude for FGZ; FGZ's rulings of the same day are at the end. Ruling 3 revised 2026-10-19 (`notes/api-terms.md`)._

## Sources

- **Registered standard** (protocol §Reproducibility, `[@raise]`): the 2025 position statement of Cochrane, Campbell, JBI and CEE (Flemyng et al., *Environ Evid* 2025;14:20; PMID 41174758; doi:10.1186/s13750-025-00374-5). Its Table 1 (based on RAISE 2.1, then in development) sets three duties for evidence synthesists and five reporting items, (a) to (e); the text gives a generic reporting template. Read from the Europe PMC full text on 2026-10-10.
- **Consulted, not cited:** RAISE 1 v4 (recommendations, 23 Sep 2026) and RAISE 3 v4 (selecting and using AI tools; Table 2, the current state of AI tools by task) from OSF (osf.io/fwaud, posted 2026-09-25). Both are marked "draft for consultation and revision". The position statement says the most recent RAISE should be used, so **re-check RAISE before submission**. RAISE 1 v4 4.9.1 to 4.9.3.4 restate items (a) to (e); it adds 4.3 (document use, audit trails, prompt development), 4.5 (no AI authorship), 4.6 (vigilance for AI-generated papers), 4.11 (environmental and societal impact) and 4.12 (feedback to developers).

## AI use by stage

"Judges" means the AI makes or suggests a judgement, which the position statement requires to be reported in full. RAISE 3 v4 classes, from strictest: not acceptable; exploratory and supplementary use; requires validation within the review; human verification required; acceptable for use.

| Stage | AI (as logged) | Dates | Role | RAISE 3 v4 class | Validation and human oversight | Evidence |
|---|---|---|---|---|---|---|
| Protocol, scoping searches, references | Claude Opus 5.5 (`claude-opus-5-5`, Anthropic), Claude Code | 10-01; v1.1 10-06 | Proposed the design, drafted the text | Drafting a protocol: human verification required | FGZ approved each section and made every design decision; references fetched from PubMed, never cited from memory | Protocol §Use of AI; `scripts/fetch_csl.py` |
| Search strategies; PRESS first pass | Claude Opus 5.5 | 10-01 | Built and revised the strategies (judges) | Search development by an LLM: exploratory and supplementary, needs information specialist input | No information specialist. PRESS second pass by SF (no revisions); recall 19/19 reference reports in PubMed and Embase; held-out validation | `search/PRESS_form.md`, `search/validation.md` |
| Deduplication | Rule-based scripts drafted by Claude; 162 near-duplicate pairs decided by Claude | 10-01 | Rules: mechanical. Pairs: judges | Rule-based deduplication: acceptable. Claude's pair decisions: not covered | Deterministic, byte-identical re-runs; every pair has a one-clause note; FGZ checked the deduplication code (10-10) | `screening/dedup_review.csv`, `dedup_summary.md` |
| Calibration screening by FGZ | Codex (OpenAI) | 10-02 | Read each record aloud and typed FGZ's spoken decision; no judgement | Interface only | Decisions are FGZ's | Changes log 10-03 |
| Title and abstract screening | Readers GLM 5.3 (`glm-5.3`, Z.ai) and DeepSeek V4.1 Flash (`deepseek-flash`, DeepSeek, fingerprint `aeb56401…`); third reader of dual exclusions GPT-6.1 Sol (`gpt-6.1-sol`, OpenAI); adjudicator Claude Opus 5.5 (fresh subagents) | 10-03 to 10-07 | Judges eligibility | Study selection by LLMs: requires validation within the review | Prespecified gate against the FGZ and SF consensus (119 records); run-to-run repeatability; check (a) on reference records (failed on Li 2021, triggering the third reader); check (b), SF's audit of 250 exclusions; FGZ decided unsure records | `screening/calibration/README.md`, `screening/audit-2026-10-05/`, `screening/ta_final.csv` |
| Models calibrated, not used in the full run | GLM 5.3-Flash, GLM 5.3-FlashX, GPT 6-Luna (failed the gate); Kimi 3.0 (passed, dropped for cost) | 10-03, 10-04 | — | — | Gate results reported | Calibration README; changes log |
| Full-text eligibility | GPT-6.1 Sol and DeepSeek V4.1 Flash (`ft-v2`); adjudicator Claude; GLM 5.3 replaced after 3/42 failures (`ft-v1` archived) | 10-06, 10-07 | Judges eligibility, with quotes | Study selection: requires validation within the review | Quotes checked against the text; FGZ checked 100% of decisions | `screening/fulltext/`, `ft_final.csv` |
| Non-English full text | Readers on Gribkov 2013 (Russian) | 10-06 | Judges eligibility | Machine reading of non-English studies: human verification required | Excluded on the readers' reason; FGZ confirmed the exclusion (10-10) | `ft_final.csv` |
| Citation chasing, registry searches | Rule-based scripts drafted by Claude; records screened as above | 10-05, 10-07 | Mechanical | Acceptable | — | `search/citations.md`, `search/registries.md` |
| INSPECT-SR support and consensus | Claude Opus 5.5; statistics by fresh subagents with `stats_check.py` | 10-06 to 10-10 | Facts only; at the consensus, showed guidance passages and drafted reasons from the assessors' decisions | Closest: quality assessment, requires validation; humans judged | FGZ and SF judged independently and in consensus; FGZ ruled the consensus support not a departure (10-10) | `screening/inspect-sr/` |
| Code | Every script drafted by Claude | throughout | Mechanical once verified | Code drafting by an LLM: human verification required | FGZ checked the code (10-10); 337 unit tests and the pre-commit checks | `scripts/`, `scripts/tests/` |
| Extraction | GPT-6.1 Sol (`gpt-6.1-sol`, OpenAI) and Kimi 3.0 (`kimi-k3`, Moonshot), text layers and page images (`ex-v2`, `ex-v3`); adjudicator Claude Opus 5.5 (fresh subagents); DeepSeek V4.1 Flash failed the gate and was replaced (`ex-v1` smoke test archived) | 10-11 to 10-14 | Judges values | Requires validation within the review | Gate on the 4 RCTs and 4 randomly drawn NRS (≥85% field agreement, no fabricated number): Sol 92.1%, Kimi 94.3%, Claude 100%, DeepSeek 80.1% (failed); SF verified every number (FGZ covered Groth 2018); over all 17 studies Sol 89.7%, Kimi 92.3%, Claude 98.6% (`accuracy.md`) | `screening/extraction/gate.md`, `gate-kimi.md`, `accuracy.md`; changes log 10-11 to 10-18 |
| Risk of bias | Readers GPT-6.1 Sol (`gpt-6.1-sol`, OpenAI) and DeepSeek V4.1 Flash (`deepseek-flash`, DeepSeek), both on text layers and page images (prompt `rob-v2`; Kimi 3.0 dropped on 10-19 for its data terms; GLM 5.3, tried first, gave no answer in the smoke test, run `rob-v1`) answer the signalling questions; Claude Opus 5.5 settles disagreements and drafts judgements (plan `docs/superpowers/plans/2026-10-19-rob.md`) | 10-19 to 11-08 | Judges; its judgements only score the readers | Risk of bias by LLMs: requires validation within the review | SF and Fernanda assess blind to the readers and the draft, then reach consensus; FGZ settles ties (changes log 10-19, 10-25, 11-08). No stage gate (FGZ, 10-10). Each reader's judgements (the algorithm on its own answers) and Claude's draft are scored against the final judgements (protocol §Reproducibility; FGZ, 10-19: follow the protocol and RAISE). Overall agreement: RoB 2 Sol 3/24, DeepSeek 12/24, Claude's draft 8/24; ROBINS-I V2 9/17, 10/17, 10/17 | Protocol §Risk of bias; `screening/rob/judgements.csv`, `screening/rob/accuracy.md` |
| Meta-analysis | R code (brms, meta) and Python data preparation, drafted and run by Claude | 10-25 to 11-08 | Mechanical | Rule-based analysis: acceptable; code drafting: human verification required | FGZ conducts the analyses (protocol §Authors): he re-ran the R code, "all good" (11-09). Every posterior OR checked by an independent grid calculation (within 2%) | Protocol §Data synthesis; plan `docs/superpowers/plans/2026-10-25-synthesis.md`; `analysis/` |
| GRADE and summary-of-findings tables | Claude drafted every judgement and the table layout | 11-09 | Judges (suggests certainty ratings) | Not listed for LLMs; drafting that interprets results: exploratory and supplementary | FGZ made the final judgements outcome by outcome; he changed one draft (mortality imprecision −2 to −3, under his ruling 10) and chose the table's wording; kept as declared (FGZ, 10-10) | Protocol §Other uses; `analysis/grade/judgements.csv`, `analysis/output/grade_profiles.md`, `sof.md` |
| Manuscript | Claude drafts Methods and Results (FGZ 2026-11-09); every number filled by script from the repo's outputs; Results use FGZ's final GRADE statements verbatim; no Discussion | 11-09 on | Drafts text, including text that summarises results across studies | RAISE 3 v4 draft: exploratory and supplementary; must not summarise results across studies. Registered statement (Flemyng 2025, Table 1, checked word for word 2026-11-09): "Authors can use AI within their syntheses and to prepare their manuscript"; use that drafts "text that summarizes the overall strength of evidence" or involves "synthesis of data from two or more studies" must be declared. FGZ follows the registered statement, with declaration | FGZ revises; SF reviews and adds the rest of the manuscript (FGZ 2026-11-09); declared in ESM 2 | Plan `docs/superpowers/plans/2026-11-09-manuscript.md` |

## Reporting items (position statement Table 1; RAISE 1 v4 4.9)

| Item | Status | Evidence | Gap |
|---|---|---|---|
| (a) Name, version and dates of each AI tool | Mostly ready | Every call logs provider, model and timestamp (`run.json`, archives) | Only DeepSeek returns a version fingerprint; GLM and OpenAI return an alias, so silent version changes cannot be detected (tracker, "changed (partial)"). Claude's sessions are named in CLAUDE.md, not in a run log |
| (b) Purpose and stages affected; how used, with modifications | Ready to write | The table above; prompts `ta-v1` to `ta-v8`, `ft-v1`, `ft-v2` | Write the supplementary table from the inventory above |
| (c) Justification, validation and verification; inputs, outputs and code public | Partly ready | Calibration gate and scores, repeatability, checks (a) and (b), FGZ's 100% full-text check; FGZ checked the code | Reader accuracy against the final data is done for extraction and risk of bias (`accuracy.md` in `screening/extraction/` and `screening/rob/`; tracker). Outputs go public as a separate supplementary file (below) |
| (d) Authors' interests in the tools; the tools' funding | Ready | FGZ, 10-10: the authors have no interests in any of the AI tools | State that each tool is a commercial product of its provider |
| (e) Limitations, potential biases and their impact | Partly ready | Changes log, tracker | See the list below |

Duties beyond the five items:
- **Accountability (4.1, 4.2):** protocol §Use of AI states FGZ's responsibility.
- **Documentation (4.3):** prompts versioned, raw outputs archived, changes log kept.
- **No AI authorship (4.5):** met.
- **AI-generated papers (4.6):** INSPECT-SR covers trustworthiness of included trials.
- **Ethics and law (position statement row 3; 4.10):** open, see below.
- **Environmental impact (4.11):** token counts per run in `notes/api-costs.md`, usable as a proxy.
- **Feedback to developers (4.12):** GLM 5.3's parse failures and truncated reasoning were not reported to Z.ai.

## Limitations for item (e)

- **Temperature.** Temperature 0 was not available for Kimi 3.0, DeepSeek in thinking mode, GPT 6-Luna or GPT-6.1 Sol (tracker, "changed"). Run-to-run variation was measured on the calibration set (GLM kappa 0.87, DeepSeek 0.79).
- **Versions.** Version drift is undetectable for GLM and OpenAI models (item a).
- **Reader misses.** The two readers dual-excluded reference trials (Fuller 2022, Li 2021, Groth 2018). This triggered the prespecified third reader; Li 2021 reached full text through FGZ's review.
- **Claude's stacked roles.** Claude wrote the protocol, prompts and code; built the searches; adjudicates; prepared the INSPECT-SR material; and is planned to draft risk-of-bias, GRADE and the manuscript. Its errors are not independent across stages.
- **Searches without a specialist.** No information specialist was involved; the mitigations are PRESS review and recall validation.
- **Non-English text.** Machine reading of non-English text (Gribkov 2013; FGZ confirmed the exclusion).

## Ethics, law and data

- **Content sent to model providers.** Database abstracts (Embase, PubMed) and full texts went to the APIs of Z.ai, DeepSeek, OpenAI and Moonshot, and Claude Code subagents read full texts under FGZ's Claude account. The reports came from several sources, not all through the University of Alberta. `notes/api-terms.md` sets out what each provider received and when, with its terms during the calls (read 2026-10-19). Under those terms and FGZ's account settings, OpenAI, Z.ai, DeepSeek and Anthropic do not use the content for training. FGZ turned off training at OpenAI, DeepSeek and Anthropic more than six months before the runs, and stored no OpenAI completions. Moonshot may use it, since only a written agreement restricts that and there is none. No provider promised zero retention, and there was no enterprise agreement (FGZ, 2026-10-19). The 10-10 statement that every model ran under no data retention is withdrawn. This record is internal and is not reported in the paper (ruling 3, revised 2026-10-19).
- **Personal data (ICTRP).** Checked 2026-10-10: `screening/registry_records_ictrp.csv` holds title and summary fields only, with no contact fields. None of its 957 records contains an email address. The ICTRP export with investigator contacts (`search/runs/`) was not sent to any model.

## Public outputs (item c; FGZ confirmed 10-10, as a separate supplementary file)

Release:
- prompts, schemas and code;
- per-record decisions and reasons from every reader and the adjudicator, keyed by record id, PMID or DOI, without abstract or full text;
- calibration and audit scores.

Keep private, as already planned: `screening/runs/` request bodies, abstracts and full-text layers.

## Two supplementary files (FGZ, 2026-10-10)

The paper has two supplements, kept apart:
- **ESM 1, the usual supplement.** Search strategies, PRISMA material, excluded studies with reasons, INSPECT-SR, risk of bias, extracted data, extra analyses.
- **ESM 2, AI use, reported following the position statement (RAISE).** Everything on AI goes here:
  - the stage-by-stage table above;
  - items (a) to (e);
  - prompts and model settings;
  - calibration, repeatability and audit results;
  - per-record decisions and reasons;
  - limitations;
  - the no-interests statement.

The main text keeps one short AI-use paragraph that points to ESM 2.

## Rulings (FGZ, 2026-10-10)

1. **GRADE and summary-of-findings drafting by Claude:** no change; reported as declared in the protocol.
2. **Risk of bias:** FGZ's and SF's independent review is sufficient; no stage gate.
3. **Licences and data:** all models were called through their APIs under no data retention; nothing more to report. **Revised 2026-10-19 (FGZ):** the no-data-retention statement is withdrawn, and the paper makes no data-retention claim. Each provider's terms during the calls are kept as an internal record (`notes/api-terms.md`), not reported in the paper. Licences: the reports came from several sources, not all through the University of Alberta; the Copyright Office was not consulted.
4. **Interests (item d):** none.
5. **Public outputs:** as proposed, in ESM 2, the AI-use supplement, kept apart from the usual supplement (ESM 1).
6. **Deduplication:** FGZ checked the deduplication code (tracker, open decision 3).
7. **Gribkov 2013:** exclude, confirmed.
8. **Code:** FGZ checked the other code as well.
9. **RAISE version:** left to Claude. Cite the registered position statement; at submission, re-check RAISE and cite its current version beside it (OSF, in `references_manual.json`). **Done 2026-11-28:** OSF re-checked (osf.io/fwaud; RAISE 1, 2 and 3 v4 of 23 September 2026, posted 2026-09-25, one revision each; no journal version in PubMed), so v4 is still current. Cited as `raise2026` in `manuscript/references_manual.json` beside `raise` (main text, Methods and Discussion; ESM 2). ESM 2 now has a RAISE 3 column, checked against the RAISE 3 v4 text (it supersedes the classes in the table above where they differ: GRADE is not listed for language models; Results and abstract drafting is exploratory, and RAISE 3 does not recommend summarising results across studies), the extraction gate threshold in Table S2, and Table S4 for RAISE 1 4.1, 4.3, 4.5, 4.6, 4.11 and 4.12 (FGZ's choices, 2026-11-28). Not in Table S4: 4.4 (the RAISE 3 column covers it), 4.7 and 4.8 (the main-text declaration), 4.10 (ruling 3).
