"""Full-text report texts: one text file per report in screening/fulltext/retrieval.csv, with page markers.

Plan docs/superpowers/plans/2026-10-06-fulltext-eligibility.md, Task 1. PDFs go through pdftotext (poppler) in reading order (layout mode interleaves columns), one page
per form feed; registry records (ClinicalTrials.gov or ICTRP JSON, ISRCTN XML, EU CTR HTML) and plain text supplied by a
reviewer become one page of text.
Only the main report is used: supplements are for extraction. Each text is checked for an empty or thin text layer
and for the report's title on its first pages; flagged files are inspected by hand (and OCR'd if scanned).
Usage: python3 scripts/fulltext.py build
"""
import argparse
import csv
import hashlib
import html.parser
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAPERS = ROOT / "papers"
RETRIEVAL = ROOT / "screening" / "fulltext" / "retrieval.csv"
TEXTS = ROOT / "screening" / "fulltext" / "text"
PAGE = "=== Page %d ==="
PAGE_LINE = re.compile(r"^=== Page (\d+) ===$", re.M)
MIN_CHARS_PER_PAGE = 800
MANIFEST_FIELDS = ["record_id", "file", "kind", "pages", "chars", "sha256", "problems"]
BLOCK_TAGS = {"p", "div", "br", "tr", "li", "h1", "h2", "h3", "h4", "h5", "h6", "table", "section", "title"}


def safe_name(record_id):
    return re.sub(r"[^A-Za-z0-9]", "_", record_id)


def pdf_pages(path, run=subprocess.run):
    out = run(["pdftotext", "-enc", "UTF-8", str(path), "-"], capture_output=True, check=True)
    pages = out.stdout.decode("utf-8", "replace").split("\f")
    if pages and not pages[-1].strip():
        pages = pages[:-1]
    return pages


def flatten_json(obj, prefix=""):
    lines = []
    if isinstance(obj, dict):
        for key, value in obj.items():
            lines += flatten_json(value, "%s.%s" % (prefix, key) if prefix else str(key))
    elif isinstance(obj, list):
        for i, value in enumerate(obj):
            lines += flatten_json(value, "%s[%d]" % (prefix, i))
    elif obj is not None:
        lines.append("%s: %s" % (prefix, obj))
    return lines


class _Text(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip += 1
        elif tag in BLOCK_TAGS:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.skip = max(0, self.skip - 1)
        elif tag in BLOCK_TAGS:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def markup_text(raw):
    parser = _Text()
    parser.feed(raw)
    lines = (re.sub(r"[ \t\r\f\v]+", " ", line).strip() for line in "".join(parser.parts).split("\n"))
    return "\n".join(line for line in lines if line)


def report_pages(path):
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return pdf_pages(path)
    raw = path.read_text(encoding="utf-8", errors="replace")
    if suffix == ".json":
        return ["\n".join(flatten_json(json.loads(raw)))]
    if suffix in (".xml", ".html", ".htm"):
        return [markup_text(raw)]
    if suffix == ".txt":  # text supplied by a reviewer when no PDF is held
        return [raw.strip()]
    raise ValueError("no text reader for %s" % path.name)


def render(pages):
    return "\n".join("%s\n%s" % (PAGE % i, page.rstrip("\n")) for i, page in enumerate(pages, 1)) + "\n"


def split_pages(text):
    marks = list(PAGE_LINE.finditer(text))
    pages = []
    for i, mark in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        pages.append(text[mark.end() + 1:end].rstrip("\n"))
    return pages


def _words(text):
    return re.findall(r"[^\W\d_]{4,}", text.lower())


def checks(pages, title, kind):
    if not any(page.strip() for page in pages):
        return ["no text"]
    problems = []
    mean = sum(len(page.strip()) for page in pages) / len(pages)
    if kind == "article" and mean < MIN_CHARS_PER_PAGE:
        problems.append("low text (%d chars/page)" % mean)
    wanted = _words(title)[:8]
    found = set(_words(" ".join(pages[:2])))
    if wanted and sum(word in found for word in wanted) < len(wanted) / 2:
        problems.append("title not found on pages 1-2")
    return problems


def held(row):
    return bool(row.get("file")) and row.get("status", "").startswith("held")


def build(rows, papers_dir=PAPERS, out_dir=TEXTS):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = []
    for row in rows:
        if not held(row):
            continue
        pages = report_pages(Path(papers_dir) / row["file"])
        text = render(pages)
        (out_dir / (safe_name(row["record_id"]) + ".txt")).write_text(text, encoding="utf-8")
        manifest.append({"record_id": row["record_id"], "file": row["file"], "kind": row["kind"],
                         "pages": len(pages), "chars": len(text),
                         "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                         "problems": "; ".join(checks(pages, row.get("title", ""), row["kind"]))})
    return manifest


def load_manifest(path=TEXTS / "manifest.csv"):
    return list(csv.DictReader(open(path, encoding="utf-8")))


def read_text(record_id, folder=TEXTS):
    return (Path(folder) / (safe_name(record_id) + ".txt")).read_text(encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["build"])
    args = parser.parse_args(argv)
    rows = list(csv.DictReader(open(RETRIEVAL, encoding="utf-8")))
    manifest = build(rows)
    with open(TEXTS / "manifest.csv", "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=MANIFEST_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(manifest)
    flagged = [m for m in manifest if m["problems"]]
    print("wrote %d texts to %s; %d flagged" % (len(manifest), TEXTS.relative_to(ROOT), len(flagged)))
    for m in flagged:
        print("  %s (%s): %s" % (m["record_id"], m["file"], m["problems"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
