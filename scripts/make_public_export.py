"""Public deposit: copy the shareable part of this private repository into <out dir> (outside the repo).

Left out on purpose: source PDFs (papers/), database exports and the records file with abstracts (search/runs/,
screening/records.csv), full-text layers and page images, raw reader answers (screening/runs/, which quote records and
full texts), reviewer workbooks (.xlsx/.docx, which carry titles and abstracts), correspondence, co-author reviews,
working notes and the manuscript text. Any CSV with an abstract column (records.csv and the like) is replaced by
<name>_ids.csv without its title, journal and abstract columns.

Usage: python3 scripts/make_public_export.py <out dir>
"""
import csv
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INCLUDE_DIRS = ("protocol", "search", "screening", "analysis", "scripts")
INCLUDE_FILES = ("notes/changes-log.md", "notes/raise-checklist.md", "notes/api-costs.md",
                 "manuscript/references.csv", "manuscript/references.json", "manuscript/references_manual.json",
                 "manuscript/references_corrections.json", "manuscript/ccr.csl")
# Peer review (R1): analysis code, results and figures only. Reviewer reports, letter, returned forms and manuscript stay out.
R1 = "manuscript/revision_R1/"
INCLUDE_FILES += tuple(R1 + f for f in ("sensitivity_R1.R", "figures_R1.R", "rob_figures_R1.R", "output/joint.csv",
                 "output/baselines.csv", "output/thresholds.csv", "output/check_against_paper.csv",
                 "output/rob_added.csv", "output/grade_compare.md", "output/prisma_R1.gv")
                 + tuple("figures/%s.%s" % (f, x) for f in ("prisma", "forest_primary", "forest_secondary",
                                                              "benefit_harm", "rob2", "robins") for x in ("pdf", "png")))
EXCLUDE_PREFIXES = ("protocol/build/", "search/runs/", "screening/runs/",
                    "screening/extraction/pages/", "screening/extraction/text/", "screening/extraction/image-check/",
                    "screening/fulltext/text/", "screening/rob/not-used/", "screening/inspect-sr/support/",
                    "scripts/tests/glyphs.pdf")
EXCLUDE_SUFFIXES = (".xlsx", ".docx", ".ris", ".nbib")
PDF_ALLOWED = ("protocol/", "search/PRESS_form.pdf", "analysis/output/figures/", R1 + "figures/")
TEXT_COLUMNS = ("title", "other_titles", "journal", "abstract", "abstract_source")

README = """# Rocuronium versus succinylcholine for emergency tracheal intubation in acutely ill adults

Living systematic review and Bayesian meta-analysis. PROSPERO CRD420261527371. This is the public deposit of the
first version (v1.1, with the additions made during peer review): protocol, search strategies, screening decisions, extracted data, risk-of-bias and GRADE
judgements, prompts and analysis code.

| Path | Contents |
|---|---|
| `protocol/` | Registered protocol (versions 1.0 and 1.1) and PROSPERO fields |
| `search/` | Search strategies, PRESS review, validation, registry and citation searches |
| `screening/` | Prompts, calibration, title/abstract and full-text decisions, trustworthiness (INSPECT-SR), extraction, risk of bias |
| `analysis/` | Arm-level data, R code, results, figures, GRADE |
| `scripts/` | Python code for every step (standard library; tests in `scripts/tests/`) |
| `notes/` | Changes after registration, RAISE checklist, API costs |
| `manuscript/` | Reference metadata and citation style; the manuscript is added at publication |
| `manuscript/revision_R1/` | Added in v1.1, during peer review: sensitivity analyses, revised figures, risk of bias for two results, independent GRADE ratings |

Version 1.1 changes no primary analysis and no final GRADE rating. The risk-of-bias judgements for two results (failed intubation
needing a rescue airway in Marsch 2011; pacing in Simmer 2026) are in `manuscript/revision_R1/output/rob_added.csv`,
not in `screening/rob/judgements.csv`. With the first at high risk, sensitivity analysis 2 for rescue airway is CURASMUR
alone (the same as sensitivity analysis 9). The figures in `analysis/output/figures/` are those of v1.0; the current
ones are in `manuscript/revision_R1/figures/`.

Not included, for copyright and licence reasons: the full texts of the studies, the database exports and the
records files with abstracts (identifiers are in the `screening/*_ids.csv` files), the text layers and page images sent to
the language models, the models' raw answers (which quote those texts) and the reviewers' workbooks. They are
available from the corresponding author where the licences allow. Because those files are absent, seven of the
tests in `scripts/tests/` cannot run here; the others pass (`python3 -m unittest discover -s scripts/tests`).

Licence: code under MIT; everything else under CC BY 4.0 (`LICENSE`), except text taken from the assessment tools:
the signalling questions and guidance of RoB 2 and ROBINS-I V2 (`screening/prompts/rob-*/questions.csv`) and the
INSPECT-SR checks (`screening/inspect-sr/checks.csv`) belong to their authors and stay under their own licences.

Contact: Fernando G. Zampieri, Department of Critical Care Medicine, University of Alberta.
"""

# Zenodo reads this file when a GitHub release is made: the six authors in title-page order, each with the first
# affiliation on the title page.
UOFA = "Department of Critical Care Medicine, University of Alberta, Edmonton, Alberta, Canada"
ZENODO = {
    "title": "Rocuronium versus succinylcholine for emergency tracheal intubation in acutely ill adults: "
             "living systematic review and Bayesian meta-analysis (protocol, data and code)",
    "upload_type": "dataset",
    "description": "Public deposit of the first version of the living systematic review (PROSPERO CRD420261527371): "
                   "protocol, search strategies, screening decisions, extracted data, risk-of-bias and GRADE "
                   "judgements, prompts and analysis code. Version 1.1 adds the analyses, figures and "
                   "judgements made during peer review.",
    "version": "1.1",
    "creators": [
        {"name": "Fong, Sunny", "affiliation": UOFA},
        {"name": "DeMasi, Stephanie C.", "affiliation": "Department of Emergency Medicine, Vanderbilt University "
                                                        "Medical Center, Nashville, Tennessee, United States"},
        {"name": "Rosa, Regis G.", "affiliation": "Internal Medicine Department, Hospital Moinhos de Vento, Porto "
                                                  "Alegre, Brazil"},
        {"name": "Semler, Matthew W.", "affiliation": "Vanderbilt Institute for Clinical and Translational Research, "
                                                      "Vanderbilt University Medical Center, Nashville, Tennessee, "
                                                      "United States"},
        {"name": "Bagshaw, Sean M.", "affiliation": UOFA},
        {"name": "Zampieri, Fernando G.", "affiliation": UOFA},
    ],
    "license": "cc-by-4.0",
    "keywords": ["rocuronium", "succinylcholine", "rapid sequence intubation", "systematic review", "meta-analysis"],
}

# FGZ 2026-12-04: every co-author has confirmed, so the copyright line names all six authors.
LICENSE = """Code (the .py and .R files): MIT License

Copyright (c) 2026 Sunny Fong, Stephanie C. DeMasi, Regis G. Rosa, Matthew W. Semler, Sean M. Bagshaw, Fernando G. Zampieri

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

Everything else (protocol, search strategies, prompts, decisions, extracted
data, judgements, tables, results and figures): Creative Commons Attribution 4.0 International (CC BY 4.0),
https://creativecommons.org/licenses/by/4.0/

The verbatim quotations from the included reports that the records contain
remain the copyright of their publishers and are not covered by either licence.
"""


def wanted(rel):
    if rel in INCLUDE_FILES:
        return True
    if not rel.startswith(tuple(d + "/" for d in INCLUDE_DIRS)):
        return False
    if rel.startswith(EXCLUDE_PREFIXES) or rel.lower().endswith(EXCLUDE_SUFFIXES):
        return False
    if rel.lower().endswith(".pdf") and not rel.startswith(PDF_ALLOWED):
        return False
    return True


def has_abstracts(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return "abstract" in [c.lower() for c in next(csv.reader(fh), [])]


def strip_text(source, target):
    """A records file without its title, journal and abstract columns: identifiers only."""
    with open(source, newline="", encoding="utf-8") as src, open(target, "w", newline="", encoding="utf-8") as dst:
        reader = csv.DictReader(src)
        keep = [c for c in reader.fieldnames if c.lower() not in TEXT_COLUMNS]
        writer = csv.writer(dst)
        writer.writerow(keep)
        for row in reader:
            writer.writerow([row[c] for c in keep])


def main(out):
    out = Path(out).resolve()
    if ROOT in out.parents or out == ROOT:
        sys.exit("the export folder must be outside the repository")
    if out.exists() and any(p.name != ".git" for p in out.iterdir()):
        sys.exit("%s is not empty" % out)
    tracked = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout.decode()
    files = [f for f in tracked.split("\0") if f and wanted(f)]
    stripped = []
    for rel in files + ["screening/records.csv"]:
        (out / rel).parent.mkdir(parents=True, exist_ok=True)
        if rel.endswith(".csv") and has_abstracts(ROOT / rel):
            strip_text(ROOT / rel, out / (rel[:-4] + "_ids.csv"))
            stripped.append(rel)
        else:
            shutil.copyfile(ROOT / rel, out / rel)
    (out / "README.md").write_text(README, encoding="utf-8")
    (out / "LICENSE").write_text(LICENSE, encoding="utf-8")
    (out / ".zenodo.json").write_text(json.dumps(ZENODO, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (out / ".gitignore").write_text("__pycache__/\n.DS_Store\n", encoding="utf-8")
    # leak check: no column of abstracts, no stray PDF or workbook
    for path in out.rglob("*"):
        rel = path.relative_to(out).as_posix()
        if path.is_file() and not rel.startswith(".git/"):
            if path.suffix.lower() in EXCLUDE_SUFFIXES or (path.suffix.lower() == ".pdf"
                                                              and not rel.startswith(PDF_ALLOWED)):
                sys.exit("leak check: %s" % rel)
            if path.suffix == ".csv":
                with open(path, newline="", encoding="utf-8") as fh:
                    if "abstract" in [c.lower() for c in next(csv.reader(fh), [])]:
                        sys.exit("leak check: %s has an abstract column" % rel)
    print("exported %d files to %s; identifiers only for: %s" % (len(files) + 3, out, ", ".join(stripped)))


if __name__ == "__main__":
    main(sys.argv[1])
