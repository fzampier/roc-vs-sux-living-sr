# Rocuronium versus succinylcholine for emergency tracheal intubation in acutely ill adults

Living systematic review and Bayesian meta-analysis. PROSPERO CRD420261527371. This is the public deposit of the
first version: protocol, search strategies, screening decisions, extracted data, risk-of-bias and GRADE
judgements, prompts and analysis code.

| Path | Contents |
|---|---|
| `protocol/` | Registered protocol (versions 1.0 and 1.1) and PROSPERO fields |
| `search/` | Search strategies, PRESS review, validation, registry and citation searches |
| `screening/` | Prompts, calibration, title/abstract and full-text decisions, trustworthiness (INSPECT-SR), extraction, risk of bias |
| `analysis/` | Arm-level data, R code, results, figures, GRADE |
| `scripts/` | Python code for every step (standard library; tests in `scripts/tests/`) |
| `notes/` | Changes after registration, RAISE checklist, API costs |
| `manuscript/` | Reference metadata and citation style only; the manuscript is added at publication |

Not included, for copyright and licence reasons: the full texts of the studies, the database exports and the
records files with abstracts (identifiers are in the `screening/*_ids.csv` files), the text layers and page images sent to
the language models, the models' raw answers (which quote those texts) and the reviewers' workbooks. They are
available from the corresponding author where the licences allow. Because those files are absent, seven of the
tests in `scripts/tests/` cannot run here; the others pass (`python3 -m unittest discover -s scripts/tests`).

Licence: code under MIT; everything else under CC BY 4.0 (`LICENSE`), except text taken from the assessment tools:
the signalling questions and guidance of RoB 2 and ROBINS-I V2 (`screening/prompts/rob-*/questions.csv`) and the
INSPECT-SR checks (`screening/inspect-sr/checks.csv`) belong to their authors and stay under their own licences.

Contact: Fernando G. Zampieri, Department of Critical Care Medicine, University of Alberta.
