"""Manuscript build (plan docs/superpowers/plans/2026-11-09-manuscript.md): every number in the text comes from the
repo's outputs, never typed by hand.

- manuscript/manuscript.md holds the text, with numbers as tokens: {{prisma.identified}}, {{rct.cardiac_arrest.primary.or}}.
- values() builds every token from analysis/output/, analysis/grade/, analysis/data/, the R scripts' constants and
  screening/; each token records its source.
- build: for the manuscript and the two supplements (esm1.md, esm2.md): includes expanded, tokens filled
  (manuscript/build/<doc>.md; manuscript/build/tokens.csv lists every token used, its value and source), then pandoc
  to manuscript/<doc>.docx with embedded figures (references from manuscript/references.json, Vancouver). It fails
  on an unknown token or a missing include.
- Includes: <!-- include: path --> (a generated Markdown output, its title and build note dropped, headings one level
  down; with " :: notes=Col+Col;Col;..." the bullet notes after its table become footnotes marked by superscript
  lowercase letters, the n-th entry naming the header cell(s) that carry the n-th note's letter),
  <!-- include-code: path --> (verbatim), <!-- include-table: path :: header prefix :: drop=Col;Col --> (the
  table that starts with that header line), <!-- section-break: portrait|landscape --> (ends a Word section of that
  orientation).
- package: manuscript/package/, every file for co-authors and the journal: the three Word files and each figure as a
  separate file (FGZ 2026-11-09).
Usage: python3 scripts/manuscript.py build | tokens | package
"""
import argparse
import io
import re
import subprocess
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import grade  # noqa: E402
import reporting  # noqa: E402
import synthesis  # noqa: E402
from synthesis import ROOT, ScreeningError, read_csv, write_csv  # noqa: E402

MANUSCRIPT = ROOT / "manuscript"
TOKEN = re.compile(r"\{\{([a-z0-9_.]+)\}\}")
# FGZ 2026-11-09: Times New Roman throughout; manuscript text 11 pt double spaced, tables 9 pt single spaced;
# supplements 9 pt single spaced; no space before or after paragraphs
DOCS = (("manuscript", False, 22, 480), ("esm1", True, 18, 240), ("esm2", True, 18, 240))
TNR = ('<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:eastAsia="Times New Roman" '
       'w:cs="Times New Roman"/>')
INCLUDE = re.compile(r"^<!-- (include|include-code|include-table|section-break): (.*?) -->$", re.M)
A4 = (11906, 16838)  # twentieths of a point
MARGIN = ('<w:pgMar w:top="1417" w:right="1417" w:bottom="1417" w:left="1417" w:header="567" w:footer="567" '
          'w:gutter="0"/>')


def _n(value):
    return "{:,}".format(int(value))


def _r_constant(path, name):
    m = re.search(r"^%s <- (\S+)" % name, (ROOT / path).read_text(encoding="utf-8"), re.M)
    if not m:
        raise ScreeningError("%s: no constant %s" % (path, name))
    return m.group(1)


def values():
    """{token: (value, source)}."""
    v = {}

    def put(token, value, source):
        if token in v:
            raise ScreeningError("token %s defined twice" % token)
        v[token] = (str(value), source)

    # PRISMA flow
    for r in read_csv(synthesis.OUTPUT / "prisma_counts.csv"):
        put("prisma." + r["box"], _n(r["n"]), "analysis/output/prisma_counts.csv")
    # minimal important differences, priors, MCMC settings, software
    for outcome, mid in synthesis.MID.items():
        put("mid.%s" % outcome, mid, "scripts/synthesis.py MID (percentage points)")
        put("mid1000.%s" % outcome, mid * 10, "scripts/synthesis.py MID x 10 (per 1,000)")
    put("prior.tau_scale", synthesis.TAU[1], "scripts/synthesis.py TAU")
    put("prior.mu_sd", synthesis.MU, "scripts/synthesis.py MU")
    put("prior.sens6_mu_sd", synthesis.SENS6_MU, "scripts/synthesis.py SENS6_MU")
    for key, (_, scale) in synthesis.SENS5:
        if scale:
            put("prior.%s" % key, scale, "scripts/synthesis.py SENS5")
    put("mcmc.chains", _r_constant("analysis/R/rct.R", "CHAINS"), "analysis/R/rct.R CHAINS")
    put("mcmc.seed", _r_constant("analysis/R/rct.R", "SEED"), "analysis/R/rct.R SEED")
    attempts = re.findall(r"c\(adapt_delta = ([\d.]+), iter = (\d+)\)",
                          (ROOT / "analysis/R/rct.R").read_text(encoding="utf-8"))
    put("mcmc.adapt_delta", attempts[0][0], "analysis/R/rct.R ATTEMPTS[1]")
    put("mcmc.iter", _n(attempts[0][1]), "analysis/R/rct.R ATTEMPTS[1]")
    put("mcmc.warmup", _n(int(attempts[0][1]) // 2), "analysis/R/rct.R (half of iter)")
    session = (synthesis.OUTPUT / "session_info.txt").read_text(encoding="utf-8")
    put("version.r", re.search(r"R version (\S+)", session).group(1), "analysis/output/session_info.txt")
    for package in ("brms", "rstan"):
        put("version." + package, re.search(r"\b%s_([\d.\-]+)" % package, session).group(1),
            "analysis/output/session_info.txt")
    # randomised results: primary and every analysis that was run
    results = {r["analysis"]: r for r in read_csv(synthesis.OUTPUT / "rct_results.csv")}
    for a in read_csv(synthesis.DATA / "analyses.csv"):
        if a["analysis"] not in results:
            continue
        r = results[a["analysis"]]
        base = "rct.%s.%s" % (a["outcome"], a["analysis"].split(":")[1])
        source = "analysis/output/rct_results.csv %s" % a["analysis"]
        put(base + ".or", synthesis._interval(r["or_median"], r["or_low"], r["or_high"], 2), source)
        put(base + ".rd", grade.rd_words(r["rd_per1000_median"], r["rd_per1000_low"], r["rd_per1000_high"]), source)
        benefit, harm = grade.probabilities(a["outcome"], r)
        put(base + ".p_benefit", "%.2f" % float(benefit), source)
        put(base + ".p_harm", "%.2f" % float(harm), source)
        put(base + ".p_any", "%.2f" % float(grade.any_benefit(a["outcome"], r)), source)
        put(base + ".k", a["k"], "analysis/data/analyses.csv %s" % a["analysis"])
        put(base + ".baseline", "%.0f" % (1000 * float(r["p0_median"])), source)
    # arm counts (intention to treat)
    arms = {}
    for a in read_csv(synthesis.DATA / "rct_arms.csv"):
        if a["counts"] == "itt":
            arms.setdefault((a["study"], a["outcome"]), {})[a["agent"]] = "%s/%s" % (a["events"], a["total"])
    for (study, outcome), own in sorted(arms.items()):
        if len(own) == 2:
            put("arms.%s.%s" % (study, outcome), "%s vs %s" % (own["rocuronium"], own["succinylcholine"]),
                "analysis/data/rct_arms.csv (itt)")
            for agent, counts in own.items():  # events/total (percentage), one decimal (Semler 2026-12-01)
                events, total = (int(x) for x in counts.split("/"))
                put("armspct.%s.%s.%s" % (study, outcome, agent), "%s (%.1f%%)" % (counts, 100.0 * events / total),
                    "analysis/data/rct_arms.csv (itt)")
    # GRADE: FGZ's final judgements and the bodies' size
    for r in read_csv(grade.GRADE / "judgements.csv"):
        if r["domain"] in ("certainty", "statement"):
            put("grade.%s.%s.%s" % (r["outcome"], r["body"], r["domain"]), r["final"],
                "analysis/grade/judgements.csv final")
    for r in read_csv(grade.GRADE / "inputs.csv"):
        if r["participants"]:
            key = "body.%s.%s" % (r["outcome"], r["body"])
            put(key + ".participants", _n(r["participants"]), "analysis/grade/inputs.csv")
            put(key + ".studies", len(r["studies"].split(";")), "analysis/grade/inputs.csv")
            put(key + ".events", _n(r["events"]), "analysis/grade/inputs.csv")
    # supplement tables
    strata = {o: "Randomised" for o in synthesis.OUTCOMES}
    for o in ("cardiac_arrest", "bradycardia_arrhythmia", "awareness"):
        strata[o] = "Randomised and non-randomised"
    for o in ("hyperkalaemia", "anaphylaxis", "malignant_hyperthermia"):
        strata[o] = "Non-randomised (and randomised if reported)"
    rows = ["| Outcome | Evidence | Minimal important difference |", "|---|---|---|"]
    for o in synthesis.OUTCOMES:
        rows.append("| %s%s | %s | %s percentage point%s |" % (
            synthesis.TITLES[o], " (primary)" if o == "first_attempt_success" else "", strata[o], synthesis.MID[o],
            "" if synthesis.MID[o] == 1 else "s"))
    put("table.outcomes", "\n".join(rows), "scripts/synthesis.py MID, TITLES; protocol Table 3 strata")
    kinds = {"article": "Article", "conference_abstract": "Conference abstract", "registration": "Trial registration"}
    excluded = sorted((r for r in read_csv(ROOT / "screening/fulltext/ft_final.csv") if r["final"] == "exclude"),
                      key=lambda r: (reporting.name(r["study_group"]), r["kind"]))
    included = {r["study"] for r in read_csv(synthesis.STUDIES)}
    rows = ["| Study | Report | Reason | Note |", "|---|---|---|---|"]
    rows += ["| %s | %s | %s | %s |" % (reporting.name(r["study_group"]), kinds[r["kind"]],
                                        reporting.REASONS[r["final_fails"]],
                                        "Study included through its full report" if r["study_group"] in included
                                        else "")
             for r in excluded]
    put("table.excluded_fulltext", "\n".join(rows), "screening/fulltext/ft_final.csv")
    serious = [r for r in read_csv(ROOT / "screening/inspect-sr/judgements.csv")
               if r["kind"] == "overall" and r["response"] == "Serious concerns"]
    rows = ["| Trial | Basis | Statistics recomputed for the assessors (no judgement) |", "|---|---|---|"]
    rows += ["| %s | Assessment by the first and senior authors, consensus (table above) | \u2014 |"
             % reporting.name(r["study"])
             for r in serious]
    rows += ["| %s | Rule for unregistered trials (published %s, journal not indexed in MEDLINE, no registration) | %s |"
             % (reporting.name(r["study_group"]), r["year"],
                (r["recomputed_statistics"] or "—").replace(" (support file)", ""))
             for r in read_csv(ROOT / "screening/inspect-sr/rule_unregistered.csv") if r["rule_applies"] == "yes"]
    put("table.inspect_excluded", "\n".join(rows), "screening/inspect-sr/judgements.csv, rule_unregistered.csv")
    judged = {}
    for r in read_csv(ROOT / "screening/inspect-sr/judgements.csv"):
        if r["kind"] in ("domain", "overall"):
            judged.setdefault(r["study"], {})[r["item"]] = r["response"] or "not assessed"
    rows = ["| Trial | D1 | D2 | D3 | D4 | Overall |", "|---|---|---|---|---|---|"]
    rows += ["| %s | %s |" % (reporting.name(s), " | ".join(own.get(k, "not assessed") for k in ("D1", "D2", "D3", "D4",
                                                                                                 "Overall")))
             for s, own in sorted(judged.items(), key=lambda kv: reporting.name(kv[0]))]
    put("table.inspect_summary", "\n".join(rows), "screening/inspect-sr/judgements.csv")
    for key, (table, source) in esm_tables().items():
        put(key, table, source)
    # non-randomised: crude counts and adjusted estimates by study, as in the GRADE inputs
    for r in read_csv(grade.GRADE / "inputs.csv"):
        if r["body"] != "non_randomised" or not r["studies"]:
            continue
        for part in r["counts"].split("; "):
            study, counts = part.split(" ", 1)
            put("nrs.%s.%s.counts" % (r["outcome"], study), _sep(counts), "analysis/grade/inputs.csv counts")
        for m in re.finditer(r"(\w+): adjusted (OR [\d.]+ \([\d.]+ to [\d.]+\))", r["estimates"]):
            put("nrs.%s.%s.adjusted" % (r["outcome"], m.group(1)), m.group(2), "analysis/grade/inputs.csv estimates")
    # doses and trustworthiness of the randomised trials
    for a in read_csv(synthesis.DATA / "rct_arms.csv"):
        key = "dose.%s.%s" % (a["study"], a["agent"])
        if a["counts"] == "itt" and key not in v and a["dose_mg_per_kg"]:
            put(key, a["dose_mg_per_kg"], "analysis/data/rct_arms.csv")
    for r in read_csv(ROOT / "screening/inspect-sr/judgements.csv"):
        if r["kind"] == "overall":
            put("inspect.%s" % r["study"], r["response"].lower(), "screening/inspect-sr/judgements.csv")
    # risk of bias: overall judgements by tool
    from collections import Counter
    overall = Counter((r["tool"], r["judgement"]) for r in read_csv(synthesis.ROB) if r["domain"] == "overall")
    for (tool, judgement), n in sorted(overall.items()):
        put("rob.%s.%s" % (tool, judgement.lower().replace(" ", "_")), n, "screening/rob/judgements.csv overall")
    put("rob.rob2.results", sum(n for (t, _), n in overall.items() if t == "rob2"), "screening/rob/judgements.csv")
    put("rob.robins.results", sum(n for (t, _), n in overall.items() if t == "robins"), "screening/rob/judgements.csv")
    # reader accuracy (secondary result): extraction field agreement and risk-of-bias overall agreement
    text = (ROOT / "screening/extraction/accuracy.md").read_text(encoding="utf-8")
    for reader in ("sol", "kimi", "adjudicator"):
        m = re.search(r"^## %s\n.*?^\| \*\*All\*\* \| (\d+) \| (\d+) \| \*\*([\d.]+)\*\* \|" % reader, text,
                      re.S | re.M)
        put("accuracy.extraction.%s" % reader, "%s%% (%s/%s)" % (m.group(3), m.group(2), m.group(1)),
            "screening/extraction/accuracy.md")
    text = (ROOT / "screening/rob/accuracy.md").read_text(encoding="utf-8")
    for label, key in (("sol", "sol"), ("deepseek", "deepseek"), ("Claude's draft", "claude")):
        cells = [c.strip() for c in re.search(r"^\| %s \|(.*)\|$" % re.escape(label), text, re.M).group(1).split("|")]
        put("accuracy.rob.%s.rob2_overall" % key, cells[0], "screening/rob/accuracy.md")
        put("accuracy.rob.%s.robins_overall" % key, cells[3], "screening/rob/accuracy.md")
    return v


def _page(landscape):
    w, h = (A4[1], A4[0]) if landscape else A4
    return '<w:pgSz w:w="%d" w:h="%d"%s/>' % (w, h, ' w:orient="landscape"' if landscape else "") + MARGIN


def _lettered_notes(path, text, notes):
    """CCR table style: the bullet notes after the table become footnotes marked by superscript lowercase letters
    (FGZ 2026-12-03). notes holds one entry per bullet, in order: the header cell(s) its letter goes on, joined by
    '+'. Letters follow the order of the marked cells across the header row; the footnotes are listed in letter
    order, one paragraph each."""
    lines = text.split("\n")
    head = next((i for i, l in enumerate(lines) if l.startswith("|")), None)
    bullets = [i for i, l in enumerate(lines) if l.startswith("- ")]
    if head is None or len(bullets) != len(notes) or bullets != list(range(bullets[0], bullets[0] + len(bullets))):
        raise ScreeningError("%s: %d notes given for %s bullet notes after the table" % (
            path, len(notes), len(bullets) if head is not None else "no table and"))
    cells = [c.strip() for c in lines[head].strip().strip("|").split("|")]
    targets = [n.split("+") for n in notes]
    unknown = sorted({c for t in targets for c in t} - set(cells))
    if unknown:
        raise ScreeningError("%s: no column(s) %s" % (path, unknown))
    letter = {}
    for c in cells:
        for i, t in enumerate(targets):
            if c in t and i not in letter:
                letter[i] = "abcdefghijklmnopqrstuvwxyz"[len(letter)]
    marks = {c: ",".join(sorted(letter[i] for i, t in enumerate(targets) if c in t)) for c in cells}
    lines[head] = "| %s |" % " | ".join("%s^%s^" % (c, marks[c]) if marks[c] else c for c in cells)
    footnotes = "\n\n".join("^%s^ %s" % (letter[i], lines[bullets[i]][2:]) for i in sorted(letter, key=letter.get))
    return "\n".join(lines[:bullets[0]] + [footnotes] + lines[bullets[-1] + 1:])


def _included_markdown(path, notes=None):
    """A generated Markdown output without its title and build note, headings one level down; notes: see
    _lettered_notes."""
    paragraphs = Path(ROOT / path).read_text(encoding="utf-8").strip().split("\n\n")
    kept = [p for p in paragraphs if not p.startswith("# ")
            and not re.search(r"(Built|Generated) by", p)]
    text = re.sub(r"^(#+) ", r"#\1 ", "\n\n".join(kept), flags=re.M)
    return _lettered_notes(path, text, notes) if notes else text


def _included_table(path, header, drop=()):
    lines = Path(ROOT / path).read_text(encoding="utf-8").splitlines()
    start = next((i for i, l in enumerate(lines) if l.startswith(header)), None)
    if start is None:
        raise ScreeningError("%s: no table starting %r" % (path, header))
    table = []
    for line in lines[start:]:
        if not line.startswith("|"):
            break
        table.append([c.strip() for c in line.strip().strip("|").split("|")])
    keep = [i for i, name in enumerate(table[0]) if name not in drop]
    missing = set(drop) - set(table[0])
    if missing:
        raise ScreeningError("%s: no column(s) %s" % (path, sorted(missing)))
    return "\n".join("| %s |" % " | ".join(row[i] if i < len(row) else "" for i in keep) for row in table)


def expand(text):
    """Replace the include and section-break directives."""
    def one(m):
        kind, arg = m.group(1), m.group(2).strip()
        if kind == "include":
            parts = [x.strip() for x in arg.split(" :: ")]
            options = dict(p.split("=", 1) for p in parts[1:])
            return _included_markdown(parts[0], options["notes"].split(";") if "notes" in options else None)
        if kind == "include-code":
            lines = Path(ROOT / arg).read_text(encoding="utf-8").rstrip().splitlines()
            return "```\n%s\n```" % "\n".join(l for l in lines if not l.startswith("# "))
        if kind == "include-table":
            parts = [x.strip() for x in arg.split(" :: ")]
            options = dict(p.split("=", 1) for p in parts[2:])
            table = _included_table(parts[0], parts[1], options["drop"].split(";") if "drop" in options else [])
            for pair in options.get("rename", "").split(";") if options.get("rename") else []:
                old, new = pair.split(">")
                table = table.replace("\n| %s |" % old, "\n| %s |" % new)
            return table
        return '```{=openxml}\n<w:p><w:pPr><w:sectPr>%s</w:sectPr></w:pPr></w:p>\n```' % _page(arg == "landscape")
    return INCLUDE.sub(one, text)


def _set_style(styles, style_id, ppr=None, rpr=None):
    """Replace (or add) the paragraph and run properties of one style."""
    m = re.search(r'<w:style [^>]*w:styleId="%s".*?</w:style>' % style_id, styles, re.S)
    if not m:
        return styles
    block = m.group(0)
    for tag, value in (("pPr", ppr), ("rPr", rpr)):
        if value is None:
            continue
        new = "<w:%s>%s</w:%s>" % (tag, value, tag)
        if re.search(r"<w:%s\s*/>|<w:%s>.*?</w:%s>" % (tag, tag, tag), block, re.S):
            block = re.sub(r"<w:%s\s*/>|<w:%s>.*?</w:%s>" % (tag, tag, tag), new, block, count=1, flags=re.S)
        elif tag == "pPr" and "<w:rPr" in block:
            block = block.replace("<w:rPr", new + "<w:rPr", 1)
        else:
            block = block.replace("</w:style>", new + "</w:style>")
    return styles.replace(m.group(0), block)


def _styles(styles, size, line):
    """Times New Roman everywhere, the base size and line spacing, no space around paragraphs, black headings,
    9-point tables at the document's line spacing (double in the manuscript, as CCR asks; single in the
    supplements)."""
    styles = re.sub(r"<w:rFonts [^>]*/>", TNR, styles)
    styles = re.sub(r"(<w:rPrDefault>\s*<w:rPr>.*?)<w:sz w:val=\"\d+\" />\s*<w:szCs w:val=\"\d+\" />",
                    r'\1<w:sz w:val="%d" /><w:szCs w:val="%d" />' % (size, size), styles, flags=re.S)
    styles = re.sub(r"<w:pPrDefault>.*?</w:pPrDefault>",
                    '<w:pPrDefault><w:pPr><w:spacing w:before="0" w:after="0" w:line="%d" w:lineRule="auto" />'
                    '</w:pPr></w:pPrDefault>' % line, styles, flags=re.S)
    flat = '<w:spacing w:before="0" w:after="0" />'
    for sid in ("BodyText", "FirstParagraph", "Bibliography"):
        styles = _set_style(styles, sid, ppr=flat)
    # table cells (and tight lists) use Compact: the manuscript's tables are double-spaced (CCR; FGZ 2026-12-03)
    styles = _set_style(styles, "Compact", ppr='<w:spacing w:before="0" w:after="0" w:line="%d" w:lineRule="auto" />'
                        % line)
    # Word multiplies a line that holds an inline picture by the line spacing, so a double-spaced figure
    # paragraph is twice the picture's height and breaks the page (FGZ 2026-11-25); LibreOffice does not.
    single = '<w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto" />'
    styles = _set_style(styles, "Figure", ppr=single)
    styles = _set_style(styles, "CaptionedFigure", ppr="<w:keepNext />" + single)
    styles = _set_style(styles, "ImageCaption", ppr='<w:spacing w:before="60" w:after="240" w:line="240" '
                        'w:lineRule="auto" />')
    heading = {"Title": (size + 6, "<w:b />"), "Subtitle": (size, ""), "Heading1": (size + 2, "<w:b />"),
               "Heading2": (size, "<w:b />"), "Heading3": (size, "<w:i />"), "Heading4": (size, "<w:i />")}
    for sid, (sz, weight) in heading.items():
        ppr = ('<w:keepNext /><w:spacing w:before="%d" w:after="0" w:line="240" w:lineRule="auto" />%s'
               % (240 if line > 240 else 120, '<w:jc w:val="center" />' if sid in ("Title", "Subtitle") else ""))
        styles = _set_style(styles, sid, ppr=ppr, rpr='%s%s<w:color w:val="000000" /><w:sz w:val="%d" />'
                            '<w:szCs w:val="%d" />' % (TNR, weight, sz, sz))
    styles = re.sub(r'(w:styleId="VerbatimChar".*?)<w:sz w:val="\d+" />', r"\1", styles, count=1, flags=re.S)
    return styles


def reference_docx(path, landscape, size=22, line=480):
    """pandoc's default Word template on A4 (landscape for the supplements) in Times New Roman, with ruled
    single-spaced 9-point tables."""
    data = subprocess.run(["pandoc", "--print-default-data-file", "reference.docx"], check=True,
                          capture_output=True).stdout
    source = zipfile.ZipFile(io.BytesIO(data))
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as out:
        for item in source.infolist():
            content = source.read(item.filename)
            if item.filename == "word/document.xml":
                content = content.decode().replace("<w:sectPr>", "<w:sectPr>" + _page(landscape), 1).encode()
            elif item.filename == "word/styles.xml":
                styles = content.decode()
                table = re.search(r'<w:style w:type="table"[^>]*w:styleId="Table".*?</w:style>', styles, re.S).group(0)
                ruled = table.replace("<w:qFormat />", '<w:qFormat /><w:rPr><w:sz w:val="18"/><w:szCs w:val="18"/>'
                                      '</w:rPr>', 1).replace(
                    '<w:tblInd w:w="0" w:type="dxa" />',
                    '<w:tblInd w:w="0" w:type="dxa" /><w:tblBorders><w:top w:val="single" w:sz="6" w:space="0" '
                    'w:color="000000"/><w:bottom w:val="single" w:sz="6" w:space="0" w:color="000000"/><w:insideH '
                    'w:val="single" w:sz="2" w:space="0" w:color="999999"/></w:tblBorders>', 1)
                ruled = ruled.replace('w:w="108"', 'w:w="60"')  # narrower cell margins: room for 12 columns
                content = _styles(styles.replace(table, ruled), size, line).encode()
            elif item.filename == "word/theme/theme1.xml":
                content = re.sub(r'(<a:(?:major|minor)Font>\s*<a:latin typeface=")[^"]*"', r'\1Times New Roman"',
                                 content.decode()).encode()
            out.writestr(item, content)
    return path


SEVERITY = {"not serious": "Not serious", "-1": "Serious (\u22121)", "-2": "Very serious (\u22122)",
            "-3": "Extremely serious (\u22123)", "none": "None"}
IMPRECISION = {"-1": "the interval crosses the MID",
               "-2": "the interval includes important effects that would change the conclusion",
               "-3": "both ends of the interval are at least twice the MID in opposite directions"}
ANALYSIS_LABELS = {"primary": "Primary", "sens1": "1. Adding the emergency-surgery trials",
                   "sens3": "3. CURASMUR per-protocol counts", "sens4_absolute": "4. Absolute SpO2 threshold only",
                   "sens4_relative": "4. Relative SpO2 fall only", "sens5_hn025": "5. \u03c4 ~ half-normal(0.25)",
                   "sens5_hn1": "5. \u03c4 ~ half-normal(1)", "sens5_turner": "5. \u03c4: empirical prior (Turner)",
                   "sens6": "6. \u03bc ~ N(0, 10\u00b2)", "sens9": "9. CURASMUR alone (no trustworthiness concerns; "
                   "prehospital, 1.2 mg/kg)", "setting_icu": "Marsch 2011 alone (ICU, 0.6 mg/kg)",
                   "trial_larsen2005": "Larsen 2005 alone (emergency surgery)",
                   "trial_sluga2005": "Sluga 2005 alone (emergency surgery)"}


def _clean(reason):
    """A GRADE reason without the internal ruling tags: what the reader needs is the reason itself."""
    text = re.sub(r"^FGZ \d{4}-\d{2}-\d{2}: ", "", reason)
    text = re.sub(r"\s*\([^()]*(?:[Rr]uling|Claude|FGZ)[^()]*\)", "", text)
    text = re.sub(r"[Rr]uling \d+ not triggered:\s*", "", text)
    text = re.sub(r"[Rr]uling \d+(?: logic)?[:;,]?\s*", "", text)
    text = re.sub(r";\s*\)", ")", text).replace("; ;", ";").strip(" ;,")
    return _minus(text[:1].upper() + text[1:])


def _minus(text):
    return re.sub(r"(?<![\w-])-(?=\d)", "\u2212", text)


def _sep(text):
    """Thousands separators in the counts of a cell (1/14675 -> 1/14,675)."""
    return re.sub(r"\d{4,}", lambda m: "{:,}".format(int(m.group(0))), text)


# Fuller 2022's reported odds ratios compare rocuronium with no rocuronium in the ED (verified.csv notes, FGZ
# 2026-10-25: kept as rocuronium vs succinylcholine and flagged); FGZ 2026-12-04: its counts in the tables are
# those of that contrast (synthesis.NRS_COUNTS)
COMPARATOR = {"fuller2022": "counts and odds ratios compare any rocuronium in the emergency department with none "
                            "(mostly succinylcholine); by agent at intubation 10/217 vs 3/155"}
# GRADE level for a non-randomised body by its ROBINS-I level (GRADE plan ruling 9)
ROBINS_LEVELS = {"-2": "two", "-3": "three"}


def esm_tables():
    """{token: (Markdown table, source)} for ESM 1: trial counts, randomised analyses, non-randomised results and
    the GRADE evidence profiles."""
    out = {}
    trials = ("curasmur", "marsch2011", "larsen2005", "sluga2005")
    arms = {}
    for a in read_csv(synthesis.DATA / "rct_arms.csv"):
        if a["counts"] == "itt":
            arms.setdefault((a["outcome"], a["study"]), {})[a["agent"]] = "%s/%s" % (a["events"], a["total"])
    rows = ["| Outcome | CURASMUR | Marsch 2011 | Larsen 2005\u2020 | Sluga 2005\u2020 |", "|---|---|---|---|---|"]
    for o in synthesis.OUTCOMES:
        cells = [" vs ".join((arms[(o, t)]["rocuronium"], arms[(o, t)]["succinylcholine"])) if (o, t) in arms
                 and len(arms[(o, t)]) == 2 else "\u2014" for t in trials]
        if any(c != "\u2014" for c in cells):
            rows.append("| %s | %s |" % (synthesis.TITLES[o], " | ".join(cells)))
    out["table.rct_counts"] = ("\n".join(rows), "analysis/data/rct_arms.csv (itt)")
    results = {r["analysis"]: r for r in read_csv(synthesis.OUTPUT / "rct_results.csv")}
    freq = {r["analysis"]: r for r in read_csv(synthesis.OUTPUT / "rct_frequentist.csv")}
    analyses = read_csv(synthesis.DATA / "analyses.csv")
    rows = ["| Outcome | Analysis | Trials | OR (95% CrI) | Risk difference per 1,000 (95% CrI) | P(any benefit) "
            "| P(important benefit) | P(important harm) |", "|%s|" % "|".join("-" * w for w in (13, 17, 13, 11, 16, 6, 7, 7))]
    for o in synthesis.OUTCOMES:
        own = {a["analysis"].split(":")[1]: a for a in analyses if a["outcome"] == o}
        first = True
        for key in list(ANALYSIS_LABELS) + ["sens7"]:
            a = own.get(key)
            if not a or (key != "sens7" and a["analysis"] not in results):
                continue
            names = ", ".join(reporting.name(x) for x in a["studies"].split(";") if x)
            if key == "sens7":
                f = freq.get(a["analysis"])
                if not f:
                    continue
                cell = "Mantel\u2013Haenszel %s" % synthesis._interval(f["mh_or"], f["mh_low"], f["mh_high"], 2)
                if f["reml_hk_or"]:
                    cell += "; REML, Hartung\u2013Knapp %s" % synthesis._interval(f["reml_hk_or"], f["reml_hk_low"],
                                                                                f["reml_hk_high"], 2)
                row = ["7. Frequentist (95% confidence intervals)", names, cell, "\u2014", "\u2014", "\u2014",
                       "\u2014"]
            else:
                r = results[a["analysis"]]
                benefit, harm = grade.probabilities(o, r)
                row = [ANALYSIS_LABELS[key], names, synthesis._interval(r["or_median"], r["or_low"], r["or_high"], 2),
                       grade.rd_words(r["rd_per1000_median"], r["rd_per1000_low"], r["rd_per1000_high"]),
                       "%.2f" % float(grade.any_benefit(o, r)), "%.2f" % float(benefit), "%.2f" % float(harm)]
            rows.append("| %s | %s |" % (synthesis.TITLES[o] if first else "", " | ".join(row)))
            first = False
    out["table.rct_analyses"] = ("\n".join(rows), "analysis/output/rct_results.csv, rct_frequentist.csv")
    verified, studies = read_csv(synthesis.VERIFIED), read_csv(synthesis.STUDIES)
    narrative, _ = synthesis.narrative(verified, studies, read_csv(synthesis.ROB))
    rows = ["| Outcome | Study | Rocuronium | Succinylcholine | Reported estimate | Risk of bias | Definition |",
            "|%s|" % "|".join("-" * w for w in (11, 9, 7, 7, 16, 7, 30))]
    last = None
    for r in narrative:
        if r["study"] in COMPARATOR:
            r = dict(r, estimates="%s; %s" % (r["estimates"].replace(", rocuronium vs succinylcholine", ""),
                                              COMPARATOR[r["study"]]))
        rows.append("| %s | %s | %s | %s | %s | %s | %s |" % (
            synthesis.TITLES[r["outcome"]] if r["outcome"] != last else "", reporting.name(r["study"]),
            _sep(r["rocuronium"]) or "\u2014", _sep(r["succinylcholine"]) or "\u2014",
            _minus(r["estimates"]) or "\u2014", r["rob"],
            r["definition"].replace("|", "/").replace("paralyzed", "paralysed") or "\u2014"))
        last = r["outcome"]
    out["table.nrs"] = ("\n".join(rows), "screening/extraction/verified.csv via synthesis.narrative")
    inputs = {(r["outcome"], r["body"]): r for r in read_csv(grade.GRADE / "inputs.csv")}
    judged = grade.load_judgements(read_csv(grade.GRADE / "judgements.csv"), list(inputs.values()))
    domains = ("risk_of_bias", "inconsistency", "indirectness", "imprecision", "publication_bias")
    rows = ["| Outcome | Evidence | Studies (participants) | Risk of bias | Inconsistency | Indirectness | Imprecision "
            "| Publication bias | Certainty | Reasons for rating down |",
            "|%s|" % "|".join("-" * w for w in (10, 7, 7, 8, 9, 9, 9, 9, 7, 25))]
    absent = []
    for (o, body), own in judged.items():
        r = inputs[(o, body)]
        label = "Randomised" if body == "randomised" else "Non-randomised"
        if own["certainty"]["final"] == grade.NO_EVIDENCE:
            absent.append("%s (%s)" % (synthesis.TITLES[o].lower(), label.lower()))
            continue
        reasons = []
        for d in domains + ("upgrading",):
            if d not in own or own[d]["final"] in ("not serious", "none"):
                continue
            if d == "imprecision" and body == "randomised":
                why = "RD %s against an MID of %s per 1,000: %s" % (
                    grade.rd_words(r["rd_median"], r["rd_low"], r["rd_high"]), r["mid_per1000"],
                    IMPRECISION[own[d]["final"]])
            else:
                why = _clean(own[d]["draft_reason"] if own[d]["final_reason"].endswith(grade.ACCEPTED)
                             else own[d]["final_reason"])
            name = d.replace("_", " ").capitalize()
            if d == "risk_of_bias" and body == "non_randomised":
                name = "Risk of bias (ROBINS-I), rated down %s levels" % ROBINS_LEVELS[own[d]["final"]]
            reasons.append("%s: %s" % (name, why.rstrip(".")))
        n = len(r["studies"].split(";"))
        rows.append("| %s | %s | %s | %s | %s |" % (
            synthesis.TITLES[o], label, "%s (%s)" % (n, "{:,}".format(int(r["participants"]))),
            " | ".join(SEVERITY[own[d]["final"]] for d in domains), "%s | %s" % (
                own["certainty"]["final"].capitalize(), ". ".join(reasons) + "." if reasons else "\u2014")))
    note = "No evidence: %s." % "; ".join(absent)
    out["table.grade_profiles"] = ("\n".join(rows) + "\n\n" + note[:1].upper() + note[1:],
                                   "analysis/grade/judgements.csv final, inputs.csv")
    return out


def fill(text, vals):
    """Replace every {{token}}; raise on an unknown token."""
    unknown = sorted({t for t in TOKEN.findall(text) if t not in vals})
    if unknown:
        raise ScreeningError("unknown token(s): %s" % ", ".join(unknown))
    return TOKEN.sub(lambda m: vals[m.group(1)][0], text)


def bare_numbers(text, section="Results"):
    """Digits written by hand in a section (outside tokens), for review: a number in the Results should come from a
    token."""
    m = re.search(r"^## %s\n(.*?)(?=^## |\Z)" % section, text, re.S | re.M | re.I)  # headings may be in capitals
    body = TOKEN.sub("", m.group(1)) if m else ""
    body = re.sub(r"\[@[^\]]*\]", "", body)
    return sorted(set(re.findall(r"(?<![\w.])\d[\d,.]*", body)))


def _column_widths(rows, grid, total, char=92, pad=130):
    """Column widths (twentieths of a point) that fill `total`: pandoc's proportions, then every column is given
    room for its longest word, taken from the columns that have room to spare."""
    widths = [total * g / sum(grid) for g in grid]
    cols = [[r[i] for r in rows if i < len(r)] for i in range(len(grid))]
    need = [max([sum(1.6 if ch.isupper() else 1 for ch in w) for c in col for w in c.split()] or [1]) * char + pad
            for col in cols]
    short = sum(max(n - w, 0) for n, w in zip(need, widths))
    spare = sum(max(w - n, 0) for n, w in zip(need, widths))
    if 0 < short <= spare:
        widths = [n if w < n else w - (w - n) * short / spare for n, w in zip(need, widths)]
    elif short > spare:  # too many columns for every longest word: share the page by longest word
        widths = [total * n / sum(need) for n in need]
    return [int(w) for w in widths]


def _text_width(xml):
    """Text width, in twips, of the first section in xml: page width minus that section's left and right margins,
    so tables stay inside the margins (until 2026-12-03 a fixed 2 cm a side was taken off, against margins of
    2.5 cm, and tables ran about 1 cm into the right margin)."""
    sect = re.search(r"<w:sectPr\b.*?</w:sectPr>", xml, re.S)
    if not sect:
        return None
    width = re.search(r'<w:pgSz [^>]*w:w="(\d+)"', sect.group(0))
    margins = [re.search(r'<w:pgMar [^>]*w:%s="(\d+)"' % side, sect.group(0)) for side in ("left", "right")]
    return int(width.group(1)) - sum(int(m.group(1)) for m in margins)


def fit_tables(path):
    """Give every table explicit widths that fill its section's text width. pandoc writes a narrow column grid and
    no cell widths, which LibreOffice stretches to the page but Word does not (FGZ 2026-11-25: tables 'messed up'
    in Word)."""
    source = zipfile.ZipFile(path)
    items = [(i, source.read(i.filename)) for i in source.infolist()]
    source.close()
    xml = dict((i.filename, c) for i, c in items)["word/document.xml"].decode()

    def one(m):
        total = _text_width(xml[m.end():]) or _text_width(xml)
        rows = [["".join(re.findall(r"<w:t[ >][^<]*", c)) for c in re.findall(r"<w:tc>.*?</w:tc>", r, re.S)]
                for r in re.findall(r"<w:tr>.*?</w:tr>", m.group(0), re.S)]
        rows = [[re.sub(r"<w:t[^>]*>", "", c) for c in r] for r in rows]
        grid = [int(g) for g in re.findall(r'<w:gridCol w:w="(\d+)"', m.group(0))]
        widths = _column_widths(rows, grid, total)
        table = re.sub(r"<w:tblW [^>]*/>", '<w:tblW w:type="dxa" w:w="%d" />' % sum(widths), m.group(0), count=1)
        table = re.sub(r"<w:tblGrid>.*?</w:tblGrid>", "<w:tblGrid>%s</w:tblGrid>" % "".join(
            '<w:gridCol w:w="%d" />' % w for w in widths), table, count=1, flags=re.S)

        def row(r):
            cells = iter(widths)
            return re.sub(r"<w:tcPr />", lambda _: '<w:tcPr><w:tcW w:w="%d" w:type="dxa" /></w:tcPr>' % next(cells),
                          r.group(0))
        return re.sub(r"<w:tr>.*?</w:tr>", row, table, flags=re.S)

    xml = re.sub(r"<w:tbl>.*?</w:tbl>", one, xml, flags=re.S)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as out:
        for item, content in items:
            out.writestr(item, xml.encode() if item.filename == "word/document.xml" else content)


def scrub(path):
    """Take out of a built Word file what a journal should not get: the local path of the citation style (pandoc's
    custom properties), repository paths as picture descriptions, and affiliation numbers in the author field."""
    with zipfile.ZipFile(path) as source:
        items = [(i, source.read(i.filename)) for i in source.infolist()]
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as out:
        for item, content in items:
            if item.filename == "docProps/custom.xml":
                content = re.sub(r"<property [^>]*>.*?</property>", "", content.decode(), flags=re.S).encode()
            elif item.filename == "docProps/core.xml":
                content = re.sub(r"<dc:creator>(.*?)</dc:creator>", lambda m: "<dc:creator>%s</dc:creator>"
                                 % re.sub(r"(?<=[A-Za-z])\d+(?:,\d+)*", "", m.group(1)), content.decode()).encode()
            elif item.filename == "word/document.xml":
                content = re.sub(r'descr="[^"]*/figures/[^"]*"', 'descr=""', content.decode()).encode()
            out.writestr(item, content)


def build(source_dir=MANUSCRIPT, out_dir=MANUSCRIPT, docx=True):
    """Build every document in DOCS; returns {name: filled Markdown path}."""
    vals = values()
    build_dir = Path(out_dir) / "build"
    build_dir.mkdir(parents=True, exist_ok=True)
    filled, used = {}, set()
    for name, landscape, size, line in DOCS:
        raw = expand((Path(source_dir) / ("%s.md" % name)).read_text(encoding="utf-8"))
        used |= set(TOKEN.findall(raw))
        filled[name] = build_dir / ("%s.md" % name)
        # the journal wants superscript citation numbers: no space between the word and the citation
        text = re.sub(r" (\[@[^\]\n]+\])", r"\1", fill(raw, vals))
        filled[name].write_text(text.replace("SpO2", "SpO~2~"), encoding="utf-8")
        if docx:
            cmd = ["pandoc", str(filled[name]), "-o", str(Path(out_dir) / ("%s.docx" % name)), "--resource-path",
                   str(ROOT), "--reference-doc", str(reference_docx(build_dir / ("reference_%s.docx" % name),
                                                                     landscape, size, line))]
            refs = MANUSCRIPT / "references.json"
            if refs.exists():
                cmd += ["--citeproc", "--bibliography", str(refs), "--csl", str(MANUSCRIPT / "ccr.csl")]
            subprocess.run(cmd, check=True)
            fit_tables(Path(out_dir) / ("%s.docx" % name))
            scrub(Path(out_dir) / ("%s.docx" % name))
    write_csv(build_dir / "tokens.csv", ["token", "value", "source"],
              [{"token": t, "value": vals[t][0], "source": vals[t][1]} for t in sorted(used)])
    return filled


PACKAGE = (("manuscript.docx", "NMB-RSI_manuscript.docx"), ("esm1.docx", "NMB-RSI_ESM1.docx"),
           ("esm2.docx", "NMB-RSI_ESM2_AI-use.docx"))
FIGURES = (("prisma.pdf", "Figure1_PRISMA_flow.pdf"), ("prisma.png", "Figure1_PRISMA_flow.png"),
           ("forest_primary.pdf", "Figure2_first-attempt_success.pdf"),
           ("forest_primary.png", "Figure2_first-attempt_success.png"),
           ("forest_secondary.pdf", "Figure3_secondary_outcomes.pdf"),
           ("forest_secondary.png", "Figure3_secondary_outcomes.png"),
           ("benefit_harm.pdf", "Figure4_probability_of_important_difference.pdf"),
           ("benefit_harm.png", "Figure4_probability_of_important_difference.png"),
           ("rob2.pdf", "ESM1_FigureS1_RoB2.pdf"), ("robins.pdf", "ESM1_FigureS2_ROBINS-I.pdf"))


def package(out_dir=MANUSCRIPT / "package"):
    """Copy the built Word files and the figures into one folder."""
    import shutil
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    pairs = [(MANUSCRIPT / a, b) for a, b in PACKAGE] + [(synthesis.OUTPUT / "figures" / a, b) for a, b in FIGURES]
    missing = [str(a) for a, _ in pairs if not a.exists()]
    if missing:
        raise ScreeningError("package: missing %s (run build and the R figures first)" % ", ".join(missing))
    for source, name in pairs:
        shutil.copyfile(source, out_dir / name)
        # the journal prefers TIFF: a 300 dpi copy of each main figure (macOS sips)
        if name.startswith("Figure") and name.endswith(".png") and shutil.which("sips"):
            subprocess.run(["sips", "-s", "format", "tiff", "-s", "formatOptions", "lzw", "-s", "dpiWidth", "300",
                            "-s", "dpiHeight", "300", str(out_dir / name), "--out",
                            str(out_dir / (name[:-4] + ".tif"))], check=True, capture_output=True)
    return sorted(p.name for p in out_dir.iterdir())


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["build", "tokens", "package"])
    args = parser.parse_args(argv)
    if args.command == "package":
        for name in package():
            print("manuscript/package/%s" % name)
        return 0
    if args.command == "tokens":
        for token, (value, source) in sorted(values().items()):
            print("%s = %s  [%s]" % (token, value, source))
        return 0
    paths = build()
    print("wrote %s" % ", ".join("manuscript/%s.docx" % n for n in paths))
    numbers = bare_numbers(Path(MANUSCRIPT / "manuscript.md").read_text(encoding="utf-8"))
    if numbers:
        print("numbers typed by hand in the Results (check each): %s" % ", ".join(numbers))
    return 0


if __name__ == "__main__":
    sys.exit(main())
