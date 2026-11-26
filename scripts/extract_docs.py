"""Extraction set, gate draw, study documents, page images and post-publication notices (protocol v1.1).

Plan docs/superpowers/plans/2026-10-11-extraction.md, Tasks 1-2. The set is every study included at full text
(screening/fulltext/ft_final.csv) less the randomised trials judged serious concerns with INSPECT-SR (consensus in
judgements.csv; the rule for unregistered trials in rule_unregistered.csv). A study's documents are its included and
collated reports (articles first, then registrations) and the supplements in screening/extraction/supplements.csv:
D1, D2, ... are sent at extraction; R1, R2, ... are kept for risk of bias. Every page of every PDF is rendered to PNG
and committed with the texts, so the exact input of every reader call is on record (RAISE).
Usage: python3 scripts/extract_docs.py build | notices
"""
import argparse
import csv
import datetime
import hashlib
import random
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fulltext  # noqa: E402

ROOT = fulltext.ROOT
FOLDER = ROOT / "screening" / "extraction"
FT_FINAL = ROOT / "screening" / "fulltext" / "ft_final.csv"
JUDGEMENTS = ROOT / "screening" / "inspect-sr" / "judgements.csv"
RULE = ROOT / "screening" / "inspect-sr" / "rule_unregistered.csv"
SUPPLEMENTS = FOLDER / "supplements.csv"
PAGES = FOLDER / "pages"
TEXT = FOLDER / "text"
DPI = 150
GATE_SEED = 20261011  # FGZ, 2026-10-11: every RCT plus 4 NRS
STUDY_FIELDS = ["study", "stratum", "emergency_surgery", "gate"]
DOC_FIELDS = ["study", "label", "kind", "record_id", "file", "use", "text_path", "text_sha256", "pages", "images",
              "images_dir", "images_sha256", "problems"]


def excluded_rcts(judgement_rows, rule_rows):
    out = {r["study"] for r in judgement_rows if r["kind"] == "overall" and r["response"] == "Serious concerns"}
    return out | {r["study_group"] for r in rule_rows if r["outcome"] == "serious concerns"}


def extraction_studies(ft_rows, excluded):
    """{study: {"stratum", "emergency_surgery", "reports"}} in ft_final order: included and collated reports."""
    studies = {}
    for r in ft_rows:
        if r["final"] not in ("include", "collated") or r["study_group"] in excluded:
            continue
        info = studies.setdefault(r["study_group"], {"stratum": "", "emergency_surgery": "", "reports": []})
        info["reports"].append(r["record_id"])
        if r["final"] == "include":
            info["stratum"] = info["stratum"] or r["stratum"]
            info["emergency_surgery"] = info["emergency_surgery"] or r["emergency_surgery"]
    return studies


def gate_draw(studies, seed=GATE_SEED, k=4):
    """Every RCT, then k NRS drawn with random.Random(seed).sample over the NRS ids in ascending order."""
    rcts = sorted(s for s, info in studies.items() if info["stratum"] == "rct")
    nrs = sorted(s for s, info in studies.items() if info["stratum"] == "nrs")
    return rcts + sorted(random.Random(seed).sample(nrs, k))


def study_documents(study, info, retrieval_rows, supplement_rows):
    by_id = {r["record_id"]: r for r in retrieval_rows}
    reports = [by_id[rid] for rid in info["reports"]]
    docs = [{"record_id": r["record_id"], "kind": r["kind"], "file": r["file"], "use": "extraction"}
            for r in sorted(reports, key=lambda r: r["kind"] == "registration")]
    docs += [{"record_id": "", "kind": s["kind"], "file": s["file"], "use": s["use"]}
             for s in supplement_rows if s["study_group"] == study]
    counts = {"extraction": 0, "rob": 0}
    for doc in docs:
        counts[doc["use"]] += 1
        doc.update(study=study, label="%s%d" % ("D" if doc["use"] == "extraction" else "R", counts[doc["use"]]))
    return docs


def document_pages(path, run=subprocess.run):
    """fulltext.report_pages, plus Word files (.docx, .doc) as one page through macOS textutil."""
    if Path(path).suffix.lower() in (".docx", ".doc"):
        out = run(["textutil", "-convert", "txt", "-stdout", str(path)], stdout=subprocess.PIPE, check=True,
                  universal_newlines=True)
        return [out.stdout.strip()]
    return fulltext.report_pages(path)


def page_images(folder):
    """The page images in a folder, in page order (pdftoppm pads numbers to the page count's width)."""
    return sorted(Path(folder).glob("p-*.png"), key=lambda p: int(re.search(r"(\d+)\.png$", p.name).group(1)))


def render_pages(pdf, out_dir, run=subprocess.run, dpi=DPI):
    """PNG of every page (pdftoppm), p-N.png; images already rendered are kept."""
    out_dir = Path(out_dir)
    if not page_images(out_dir):
        out_dir.mkdir(parents=True, exist_ok=True)
        run(["pdftoppm", "-r", str(dpi), "-png", str(pdf), str(out_dir / "p")], check=True)
    return page_images(out_dir)


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _rel(path):
    return str(Path(path).resolve().relative_to(ROOT))


def build(studies, retrieval_rows, supplement_rows, papers=fulltext.PAPERS, texts=fulltext.TEXTS, pages_dir=PAGES,
          text_dir=TEXT, run=subprocess.run):
    """Rows of documents.csv: each document's text (reports: the full-text stage's text layer; supplements: built
    here), its page images, and sha256 of both (images: of their sha256s joined in page order)."""
    rows = []
    for study, info in studies.items():
        for doc in study_documents(study, info, retrieval_rows, supplement_rows):
            source = Path(papers) / doc["file"]
            if doc["record_id"]:
                text_path = Path(texts) / (fulltext.safe_name(doc["record_id"]) + ".txt")
                pages = fulltext.split_pages(text_path.read_text(encoding="utf-8"))
            else:
                pages = document_pages(source, run=run)
                text_path = Path(text_dir) / (fulltext.safe_name(Path(doc["file"]).stem) + ".txt")
                text_path.parent.mkdir(parents=True, exist_ok=True)
                text_path.write_text(fulltext.render(pages), encoding="utf-8")
            images, images_dir = [], ""
            if source.suffix.lower() == ".pdf":
                folder = Path(pages_dir) / fulltext.safe_name(Path(doc["file"]).stem)
                images, images_dir = render_pages(source, folder, run=run), _rel(folder)
            problems = []
            if images and len(images) != len(pages):
                problems.append("%d page images for %d text pages" % (len(images), len(pages)))
            rows.append(dict(doc, text_path=_rel(text_path), text_sha256=_sha(text_path.read_bytes()),
                             pages=len(pages), images=len(images), images_dir=images_dir,
                             images_sha256=_sha("".join(_sha(p.read_bytes()) for p in images).encode())
                             if images else "", problems="; ".join(problems)))
    return rows


def _read(path):
    return list(csv.DictReader(open(path, encoding="utf-8")))


def _write(path, fields, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n", extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def current_set():
    return extraction_studies(_read(FT_FINAL), excluded_rcts(_read(JUDGEMENTS), _read(RULE)))


def notices_markdown(studies, retrieval_rows, medline=None, crossref=None, today=None):
    """Post-publication notices of every article of every study: PubMed notice fields and Crossref updates."""
    import inspect_support
    by_id = {r["record_id"]: r for r in retrieval_rows}
    articles = [by_id[rid] for info in studies.values() for rid in info["reports"] if by_id[rid]["kind"] == "article"]
    by_pmid = inspect_support.notices_by_pmid([r["pmid"] for r in articles if r["pmid"]], medline)
    lines = ["# Post-publication notices of the reports going to extraction", "",
             "_Searched %s by `python3 scripts/extract_docs.py notices`: PubMed notice fields (erratum, retraction, "
             "expression of concern, comment, update) and Crossref works that update each DOI. A correction found "
             "here is added to `supplements.csv` (use `extraction`) before extraction._"
             % (today or datetime.date.today().isoformat()), "",
             "| Study | Report | PMID | DOI | PubMed notices | Crossref updates |", "|---|---|---|---|---|---|"]
    for r in articles:
        pubmed = "; ".join("%s: %s" % notice for notice in by_pmid.get(r["pmid"], [])) or "none"
        updates = inspect_support.crossref_updates(r["doi"], get=crossref)
        crossref_text = "; ".join("%s %s (%s)" % (u["type"], u["notice_doi"], u["date"]) for u in updates) or "none"
        lines.append("| %s | %s | %s | %s | %s | %s |" % (r["study_group"], r["record_id"], r["pmid"] or "-",
                                                         r["doi"] or "-", pubmed, crossref_text))
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["build", "notices"])
    args = parser.parse_args(argv)
    studies = current_set()
    retrieval = _read(fulltext.RETRIEVAL)
    if args.command == "notices":
        (FOLDER / "notices.md").write_text(notices_markdown(studies, retrieval), encoding="utf-8")
        print("wrote screening/extraction/notices.md")
        return 0
    gate = set(gate_draw(studies))
    _write(FOLDER / "studies.csv", STUDY_FIELDS,
           [{"study": s, "stratum": i["stratum"], "emergency_surgery": i["emergency_surgery"],
             "gate": "yes" if s in gate else "no"} for s, i in studies.items()])
    rows = build(studies, retrieval, _read(SUPPLEMENTS))
    _write(FOLDER / "documents.csv", DOC_FIELDS, rows)
    print("studies: %d (gate: %s); documents: %d; page images: %d; problems: %d"
          % (len(studies), ", ".join(sorted(gate)), len(rows), sum(r["images"] for r in rows),
             sum(1 for r in rows if r["problems"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
