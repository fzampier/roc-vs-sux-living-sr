"""Render a briefing Markdown file to Word: narrower margins, 10.5 pt body, 8 pt tables (needs pandoc).

Usage (from the repo root): python3 scripts/render_briefing.py notes/briefing-2026-11-05.md notes/briefing-2026-11-05.docx
"""
import os, re, subprocess, sys, tempfile, zipfile

md, out = sys.argv[1], sys.argv[2]
tmp = tempfile.mkdtemp()
ref = os.path.join(tmp, "ref.docx")
subprocess.run(["pandoc", "-o", ref, "--print-default-data-file", "reference.docx"], check=True)


def rewrite(path, edits):
    """Rewrite members of a docx zip with functions name -> f(text) -> text."""
    with zipfile.ZipFile(path) as z:
        items = [(i, z.read(i.filename)) for i in z.infolist()]
    with zipfile.ZipFile(path + ".new", "w", zipfile.ZIP_DEFLATED) as z:
        for info, data in items:
            if info.filename in edits:
                data = edits[info.filename](data.decode("utf-8")).encode("utf-8")
            z.writestr(info, data)
    os.replace(path + ".new", path)


def styles(s):
    s = s.replace('<w:sz w:val="24" />\n        <w:szCs w:val="24" />',
                  '<w:sz w:val="21" />\n        <w:szCs w:val="21" />', 1)
    assert 'w:val="21"' in s
    return s


def section(s):
    new = ('<w:sectPr><w:pgSz w:w="12240" w:h="15840"/>'
           '<w:pgMar w:top="1080" w:right="1080" w:bottom="1080" w:left="1080" '
           'w:header="720" w:footer="720" w:gutter="0"/>')
    assert s.count("<w:sectPr>") == 1
    return s.replace("<w:sectPr>", new)


rewrite(ref, {"word/styles.xml": styles, "word/document.xml": section})
subprocess.run(["pandoc", md, "-o", out, "--reference-doc", ref,
                "--resource-path", os.path.dirname(md)], check=True)

SZ = '<w:sz w:val="16"/><w:szCs w:val="16"/>'


AFTER_SZ = re.compile(r"<w:(highlight|u|effect|bdr|shd|fitText|vertAlign|rtl|cs|em|lang|eastAsianLayout|specVanish|oMath)\b")


def with_size(rpr_body):
    """Insert sz/szCs in schema order (after b, i, color...; before u, vertAlign, lang...)."""
    if "<w:sz " in rpr_body:
        return rpr_body
    m = AFTER_SZ.search(rpr_body)
    i = m.start() if m else len(rpr_body)
    return rpr_body[:i] + SZ + rpr_body[i:]


def small_tables(s):
    def run(m):
        if m.group(2) is None:
            return m.group(1) + "<w:rPr>" + SZ + "</w:rPr>"
        return m.group(1) + "<w:rPr>" + with_size(m.group(3)) + "</w:rPr>"

    def table(m):
        return re.sub(r"(<w:r>\s*)(<w:rPr>(.*?)</w:rPr>)?", run, m.group(0), flags=re.S)
    s, n = re.subn(r"<w:tbl>.*?</w:tbl>", table, s, flags=re.S)
    assert n >= 4, n
    return s


rewrite(out, {"word/document.xml": small_tables})
print("wrote", out)
