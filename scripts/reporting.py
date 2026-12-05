"""Reporting, part 1 (plan docs/superpowers/plans/2026-11-09-reporting.md): the PRISMA 2020 flow counts, the
characteristics of included studies and the risk-of-bias plot data, computed from the repo's files.

- prisma: analysis/output/prisma_counts.csv (every box), prisma.md and prisma.gv (Graphviz text that
  analysis/R/reporting.R renders). Every box is checked against the one before it.
- characteristics: analysis/output/characteristics.md and .csv, one row per included study; cells verbatim from
  screening/extraction/verified.csv.
- rob: analysis/output/rob_plot.csv, one row per result and domain, for analysis/R/reporting.R.
Usage: python3 scripts/reporting.py prisma | characteristics | rob | all
"""
import argparse
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rob as rob_module  # noqa: E402
import synthesis  # noqa: E402
from synthesis import ROOT, TITLES, ScreeningError, read_csv, write_csv  # noqa: E402

SEARCH, SCREENING = ROOT / "search", ROOT / "screening"
OUTPUT = synthesis.OUTPUT
DBREG = ("main", "ctgov", "ictrp")
NAMES = {"curasmur": "CURASMUR", "demasi2025": "DeMasi 2025", "oconnell2026": "O'Connell 2026",
         "nganomo2021": "Nga Nomo 2021", "mccourt1998": "McCourt 1998"}
REASONS = {"population_setting": "Population or setting", "outcomes": "No eligible outcome",
           "report_type": "Report type", "comparison": "Comparison", "design": "Design"}
DESIGNS = {"individual": "RCT", "registry": "Registry", "retrospective_cohort": "Retrospective cohort",
           "prospective_cohort": "Prospective cohort", "secondary_analysis_of_trial": "Secondary analysis of trial data",
           "other": "Other"}
SETTINGS = {"icu": "ICU"}
# FGZ 2026-10-25 (synthesis.NRS_FLAGS) and verified.csv: comparisons that differ from the counts' labels
FLAGS = {"april2018": "Units are intubation encounters.",
         "demasi2025": "Secondary analysis of two randomised trials (DEVICE, laryngoscope; PREOXI, preoxygenation); "
                       "the neuromuscular blocking agent was chosen by clinicians, not randomised.",
         "fuller2022": "Secondary analysis of a before-and-after pilot trial (ED-SED, sedation); the neuromuscular "
                       "blocking agent was not randomised. Group sizes are by agent at intubation; the awareness "
                       "results compare any rocuronium in the emergency department (230) with none (158, mostly "
                       "succinylcholine)."}
# FGZ 2026-11-09: one name per country in the table, "USA" (verified.csv keeps the reports' wording)
COUNTRY_NAMES = (("United States", "USA"),)


def country(value):
    """One name per country; the reports' own wording and the extraction notes stay in verified.csv."""
    for long, short in COUNTRY_NAMES:
        if value == long or value.startswith(long + " "):
            value = short + value[len(long):]
    value = re.sub(r" \((?:country|countries) not named.*\)$", "", value)
    if value.startswith("Not named"):
        return "Not stated"
    return value


def name(study):
    if study in NAMES:
        return NAMES[study]
    i = len(study.rstrip("0123456789"))
    return "%s %s" % (study[:i].capitalize(), study[i:])


def _lines(path, prefix):
    with open(path, encoding="utf-8") as f:
        return sum(1 for line in f if line.startswith(prefix))


def _rows(path, encoding="utf-8"):
    with open(path, newline="", encoding=encoding) as f:
        return list(csv.DictReader(f))


def _check(label, got, expected):
    if got != expected:
        raise ScreeningError("PRISMA: %s is %s, expected %s" % (label, got, expected))


def prisma_counts(root=ROOT):
    """Every box of the flow diagram, as {key: value}; each box is checked against the boxes before it."""
    search, screening = root / "search", root / "screening"
    c = {}
    c["pubmed"] = _lines(search / "runs/pubmed-2026-10-01.medline.txt", "PMID- ")
    c["embase"] = sum(_lines(p, "ER  -") for p in sorted((search / "runs/embase").glob("*.ris")))
    c["databases"] = c["pubmed"] + c["embase"]
    ctgov = json.loads((search / "runs/ctgov-2026-10-05.json").read_text(encoding="utf-8"))
    _check("ClinicalTrials.gov studies", len(ctgov["studies"]), ctgov["n"])
    c["ctgov"] = len(ctgov["studies"])
    c["ictrp"] = len(_rows(search / "runs/ictrp-2026-10-05.csv", "utf-8-sig"))
    c["registers"] = c["ctgov"] + c["ictrp"]
    c["identified"] = c["databases"] + c["registers"]
    records = len(_rows(screening / "records.csv"))
    ctgov_new = len(_rows(screening / "registry_records.csv"))
    ictrp_new = len(_rows(screening / "registry_records_ictrp.csv"))
    ictrp_skipped = len(_rows(screening / "registry_ictrp_skipped.csv"))
    _check("ICTRP rows", ictrp_new + ictrp_skipped, c["ictrp"])
    c["duplicates_databases"] = c["databases"] - records
    c["duplicates_registers"] = (c["ctgov"] - ctgov_new) + ictrp_skipped
    c["duplicates"] = c["duplicates_databases"] + c["duplicates_registers"]
    ta = _rows(screening / "ta_final.csv")
    dbreg = [r for r in ta if r["batch"] in DBREG]
    c["screened"] = len(dbreg)
    _check("records screened", c["screened"], c["identified"] - c["duplicates"])
    _check("records screened", c["screened"], records + ctgov_new + ictrp_new)
    excluded = [r for r in dbreg if r["final"] == "exclude"]
    c["excluded"] = len(excluded)
    c["excluded_llm"] = sum(r["basis"] == "automated" for r in excluded)
    c["excluded_human"] = c["excluded"] - c["excluded_llm"]
    kept = {r["record_id"] for r in dbreg if r["final"] == "include"}
    c["kept"] = len(kept)
    _check("records kept", c["kept"], c["screened"] - c["excluded"])

    citation_ids = {r["record_id"] for r in ta if r["batch"] == "citations"}
    retrieval = _rows(screening / "fulltext/retrieval.csv")
    ft = {r["record_id"]: r for r in _rows(screening / "fulltext/ft_final.csv")}
    _check("full-text decisions", set(ft), {r["record_id"] for r in retrieval})
    sought = [r for r in retrieval if r["record_id"] not in citation_ids]
    traced = [r for r in sought if r["record_id"] not in kept]
    c["sought"] = len(sought)
    c["sought_traced"] = len(traced)
    _check("reports sought", c["sought"], c["kept"] + c["sought_traced"])
    c["not_retrieved"] = sum(r["status"].startswith("not retrieved") for r in sought)
    assessed = [ft[r["record_id"]] for r in sought if not r["status"].startswith("not retrieved")]
    c["assessed"] = len(assessed)

    links = _rows(search / "citations_links.csv")
    works = {}
    for r in links:
        works.setdefault(r["work"], set()).add(r["status"])
    status = Counter(min(s) if len(s) == 1 else "mixed" for s in works.values())
    c["citation_works"] = len(works)
    c["citation_already_screened"] = status["screened"]
    c["citation_untitled"] = status["untitled"]
    c["citation_seeds"] = status["seed"]
    c["citation_records"] = status["new"]
    cit = [r for r in ta if r["batch"] == "citations"]
    _check("citation records screened", len(cit), c["citation_records"])
    _check("citation works", c["citation_works"], c["citation_records"] + c["citation_already_screened"]
           + c["citation_untitled"] + c["citation_seeds"])
    cit_excluded = [r for r in cit if r["final"] == "exclude"]
    c["citation_excluded"] = len(cit_excluded)
    c["citation_excluded_llm"] = sum(r["basis"] == "automated" for r in cit_excluded)
    c["citation_excluded_human"] = c["citation_excluded"] - c["citation_excluded_llm"]
    cit_kept = {r["record_id"] for r in cit if r["final"] == "include"}
    other = [r for r in retrieval if r["record_id"] in citation_ids]
    c["citation_kept"] = len(cit_kept)
    c["citation_duplicate_reports"] = len(cit_kept - {r["record_id"] for r in other})
    c["other_sought"] = len(other)
    _check("citation reports sought", c["other_sought"], c["citation_kept"] - c["citation_duplicate_reports"])
    c["other_not_retrieved"] = sum(r["status"].startswith("not retrieved") for r in other)
    other_assessed = [ft[r["record_id"]] for r in other if not r["status"].startswith("not retrieved")]
    c["other_assessed"] = len(other_assessed)

    for prefix, rows in (("", assessed), ("other_", other_assessed)):
        final = Counter(r["final"] for r in rows)
        unknown = set(final) - {"exclude", "include", "collated", "ongoing"}
        if unknown:
            raise ScreeningError("PRISMA: full-text decisions %s" % sorted(unknown))
        c[prefix + "reports_excluded"] = final["exclude"]
        for reason, n in sorted(Counter(r["final_fails"] for r in rows if r["final"] == "exclude").items()):
            if reason not in REASONS:
                raise ScreeningError("PRISMA: exclusion reason %r" % reason)
            c["%sexcluded_%s" % (prefix, reason)] = n
        c[prefix + "ongoing"] = final["ongoing"]
        c[prefix + "eligible_reports"] = final["include"] + final["collated"]
        _check(prefix + "reports assessed", len(rows), c[prefix + "reports_excluded"] + c[prefix + "ongoing"]
               + c[prefix + "eligible_reports"])

    eligible = [r for r in ft.values() if r["final"] in ("include", "collated")]
    groups = {r["study_group"] for r in eligible}
    stratum = {r["study_group"]: r["stratum"] for r in eligible if r["final"] == "include"}
    c["eligible_studies"] = len(groups)
    c["eligible_rcts"] = sum(stratum[g] == "rct" for g in groups)
    c["eligible_nrs"] = sum(stratum[g] == "nrs" for g in groups)
    c["eligible_reports_total"] = len(eligible)
    _check("eligible reports", c["eligible_reports_total"], c["eligible_reports"] + c["other_eligible_reports"])
    inspect = _rows(screening / "inspect-sr/judgements.csv")
    serious = {r["study"] for r in inspect if r["kind"] == "overall" and r["response"] == "Serious concerns"}
    rule = {r["study_group"] for r in _rows(screening / "inspect-sr/rule_unregistered.csv")
            if r["rule_applies"] == "yes"}
    c["inspect_consensus"] = len(serious)
    c["inspect_rule"] = len(rule)
    out = serious | rule
    c["inspect_excluded"] = len(out)
    c["inspect_excluded_reports"] = sum(r["study_group"] in out for r in eligible)
    included = groups - out
    c["included"] = len(included)
    c["included_reports"] = c["eligible_reports_total"] - c["inspect_excluded_reports"]
    studies = {r["study"]: r for r in read_csv(root / "screening/extraction/studies.csv")}
    _check("included studies", sorted(included), sorted(studies))
    c["included_rcts"] = sum(studies[s]["stratum"] == "rct" for s in included)
    c["included_nrs"] = sum(studies[s]["stratum"] == "nrs" for s in included)
    c["rcts_primary"] = sum(studies[s]["stratum"] == "rct" and studies[s]["emergency_surgery"] == "no"
                            for s in included)
    c["rcts_emergency_surgery"] = c["included_rcts"] - c["rcts_primary"]
    narrative_rows, _ = synthesis.narrative(read_csv(root / "screening/extraction/verified.csv"),
                                            list(studies.values()), read_csv(root / "screening/rob/judgements.csv"))
    c["nrs_narrative"] = len({r["study"] for r in narrative_rows})
    c["nrs_no_result"] = c["included_nrs"] - c["nrs_narrative"]
    c["awaiting"] = c["not_retrieved"] + c["other_not_retrieved"]
    c["ongoing_total"] = c["ongoing"] + c["other_ongoing"]
    return c


def _n(value):
    return "{:,}".format(value)


def _reasons(c, prefix):
    keys = sorted((k for k in c if k.startswith(prefix + "excluded_") and k[len(prefix + "excluded_"):] in REASONS),
                  key=lambda k: (-c[k], k))
    return ["  %s (n = %s)" % (REASONS[k[len(prefix + "excluded_"):]], _n(c[k])) for k in keys]


def boxes(c):
    """{box: [lines]} for the flow diagram; the first line is the box's heading."""
    return {
        "identified": ["Records identified from:", "Databases (n = %s)" % _n(c["databases"]),
                       "  PubMed/MEDLINE (n = %s)" % _n(c["pubmed"]), "  Embase (n = %s)" % _n(c["embase"]),
                       "Registers (n = %s)" % _n(c["registers"]),
                       "  ClinicalTrials.gov (n = %s)" % _n(c["ctgov"]), "  WHO ICTRP (n = %s)" % _n(c["ictrp"])],
        "removed": ["Records removed before screening:", "Duplicate records (n = %s)" % _n(c["duplicates"]),
                    "  between databases (n = %s)" % _n(c["duplicates_databases"]),
                    "  registry records already held (n = %s)" % _n(c["duplicates_registers"])],
        "screened": ["Records screened (n = %s)" % _n(c["screened"])],
        "excluded": ["Records excluded (n = %s)" % _n(c["excluded"]),
                     "  by LLM readers or adjudicator (n = %s)" % _n(c["excluded_llm"]),
                     "  by a human reviewer (n = %s)" % _n(c["excluded_human"])],
        "sought": ["Reports sought for retrieval (n = %s)*" % _n(c["sought"])],
        "not_retrieved": ["Reports not retrieved (n = %s)" % _n(c["not_retrieved"])],
        "assessed": ["Reports assessed for eligibility (n = %s)" % _n(c["assessed"])],
        "reports_excluded": ["Reports excluded (n = %s):" % _n(c["reports_excluded"])] + _reasons(c, "")
                            + ["Registrations of ongoing trials (n = %s)" % _n(c["ongoing"])],
        "other_identified": ["Records identified from:",
                             "Citation searching (n = %s)" % _n(c["citation_records"]),
                             "  new among %s linked works" % _n(c["citation_works"])],
        "other_screened": ["Records screened (n = %s)" % _n(c["citation_records"])],
        "other_excluded": ["Records excluded (n = %s)" % _n(c["citation_excluded"]),
                           "  by LLM readers or adjudicator (n = %s)" % _n(c["citation_excluded_llm"]),
                           "  by a human reviewer (n = %s)" % _n(c["citation_excluded_human"])],
        "other_sought": ["Reports sought for retrieval (n = %s)**" % _n(c["other_sought"])],
        "other_not_retrieved": ["Reports not retrieved (n = %s)" % _n(c["other_not_retrieved"])],
        "other_assessed": ["Reports assessed for eligibility (n = %s)" % _n(c["other_assessed"])],
        "other_reports_excluded": ["Reports excluded (n = %s):" % _n(c["other_reports_excluded"])]
                                  + _reasons(c, "other_"),
        "eligible": ["Studies meeting the eligibility criteria (n = %s)" % _n(c["eligible_studies"]),
                     "  randomised trials (n = %s)" % _n(c["eligible_rcts"]),
                     "  non-randomised studies (n = %s)" % _n(c["eligible_nrs"]),
                     "Reports (n = %s)" % _n(c["eligible_reports_total"])],
        "inspect": ["Excluded for serious concerns about trustworthiness (INSPECT-SR): randomised trials "
                    "(n = %s; %s reports)" % (_n(c["inspect_excluded"]), _n(c["inspect_excluded_reports"])),
                    "  at assessment (n = %s)" % _n(c["inspect_consensus"]),
                    "  rule for unregistered trials (n = %s)" % _n(c["inspect_rule"])],
        "included": ["Studies included in review (n = %s)" % _n(c["included"]),
                     "  randomised trials (n = %s)" % _n(c["included_rcts"]),
                     "  non-randomised studies of harms (n = %s)" % _n(c["included_nrs"]),
                     "Reports of included studies (n = %s)" % _n(c["included_reports"])],
        "synthesis": ["Primary randomised analyses (n = %s trials)" % _n(c["rcts_primary"]),
                      "Emergency-surgery trials, sensitivity analysis 1 only (n = %s)"
                      % _n(c["rcts_emergency_surgery"]),
                      "Non-randomised studies with results by agent, narrative synthesis (n = %s)"
                      % _n(c["nrs_narrative"]),
                      "Non-randomised studies with no result by agent (n = %s)" % _n(c["nrs_no_result"])],
        "awaiting": ["Studies awaiting classification (n = %s; not retrieved)" % _n(c["awaiting"]),
                     "Ongoing trials (n = %s)" % _n(c["ongoing_total"])],
    }


FOOTNOTES = [
    "* Includes the full report of Ramsey 2023, traced from its conference abstract, which was kept at title and "
    "abstract.",
    "** Seven records kept; one was a duplicate of a report already sought (Bhardwaj 1999).",
    "LLM, large language model.",
]


NBSP = "\u00a0"
WRAP = 38  # characters per line at 10 pt in a 2.9-inch box
# the PRISMA 2020 template's grid: columns A, B (databases and registers) and C, D (other methods); rows top down
GRID = {"identified": ("A", 1), "removed": ("B", 1), "other_identified": ("C", 1),
        "screened": ("A", 2), "excluded": ("B", 2), "other_screened": ("C", 2), "other_excluded": ("D", 2),
        "sought": ("A", 3), "not_retrieved": ("B", 3), "other_sought": ("C", 3), "other_not_retrieved": ("D", 3),
        "assessed": ("A", 4), "reports_excluded": ("B", 4), "other_assessed": ("C", 4),
        "other_reports_excluded": ("D", 4),
        "eligible": ("A", 5), "inspect": ("B", 5), "included": ("A", 6), "awaiting": ("B", 6),
        "synthesis": ("A", 7)}
COLUMNS = {"A": 1.6, "B": 4.75, "C": 8.15, "D": 11.3}
BOX_WIDTH, LINE, PAD, GAP = 2.9, 0.18, 0.22, 0.38


def wrap(lines, width=WRAP):
    """Wrap each line without breaking a count '(n = ...)'. An indented line becomes a dash item; its continuation
    lines are indented under the text."""
    import textwrap
    out = []
    for line in lines:
        sub = line.startswith(" ")
        text = re.sub(r"\(n = ([^)]*)\)", lambda m: "(n" + NBSP + "=" + NBSP + m.group(1).replace(" ", NBSP) + ")",
                      line.strip())
        body = textwrap.wrap(text, width - (2 if sub else 0), break_on_hyphens=False) or [""]
        out.append(("\u2013 " if sub else "") + body[0])
        out += [NBSP * (3 if sub else 2) + rest for rest in body[1:]]
    return out


def _dot_label(lines):
    def esc(s):
        return s.replace("\\", "\\\\").replace('"', '\\"')
    return "".join(esc(line) + "\\l" for line in lines)


def layout(c):
    """({box: (x, y, height, lines)}, {row: bottom}, bottom of the grid) in inches, y downwards from 0."""
    text = {k: wrap(v) for k, v in boxes(c).items()}
    if set(text) != set(GRID):
        raise ScreeningError("PRISMA: boxes %s not on the grid" % sorted(set(text) ^ set(GRID)))
    heights = {k: LINE * len(v) + PAD for k, v in text.items()}
    y, out, bottoms = 0.75, {}, {}
    for row in sorted({r for _, r in GRID.values()}):
        own = [k for k, (_, r) in GRID.items() if r == row]
        h = max(heights[k] for k in own)
        for k in own:
            out[k] = (COLUMNS[GRID[k][0]], y + h / 2, heights[k], text[k])
        bottoms[row] = y + h
        y += h + GAP
    return out, bottoms, y


def prisma_dot(c):
    """Graphviz text for the flow diagram, rendered with neato at fixed positions (analysis/R/reporting.R)."""
    boxes_at, bottoms, bottom = layout(c)

    def pos(x, y):
        return '"%.3f,%.3f!"' % (x, -y)
    lines = ["digraph prisma {",
             '  graph [layout=neato, splines=line, fontname="Helvetica"];',
             '  node [shape=box, fontname="Helvetica", fontsize=10, style=filled, fillcolor="white", '
             'fixedsize=true, width=%.2f, margin="0.1,0.06"];' % BOX_WIDTH,
             "  edge [arrowsize=0.6];"]
    span = COLUMNS["B"] - COLUMNS["A"] + BOX_WIDTH
    lines.append('  head_db [label="Identification of studies via databases and registers", fillcolor="#f6d55c", '
                 "fontsize=11, width=%.2f, height=0.4, pos=%s];" % (span, pos((COLUMNS["A"] + COLUMNS["B"]) / 2,
                                                                               0.3)))
    lines.append('  head_other [label="Identification of studies via other methods", fillcolor="#d9d9d9", '
                 "fontsize=11, width=%.2f, height=0.4, pos=%s];" % (span, pos((COLUMNS["C"] + COLUMNS["D"]) / 2,
                                                                               0.3)))
    for key, (x, y, h, text) in boxes_at.items():
        lines.append('  %s [label="%s", height=%.3f, pos=%s];' % (key, _dot_label(text), h, pos(x, y)))
    vertical = [("identified", "screened"), ("screened", "sought"), ("sought", "assessed"),
                ("eligible", "included"), ("included", "synthesis"),
                ("other_identified", "other_screened"), ("other_screened", "other_sought"),
                ("other_sought", "other_assessed")]
    side = [("identified", "removed"), ("screened", "excluded"), ("sought", "not_retrieved"),
            ("assessed", "reports_excluded"), ("eligible", "inspect"), ("other_screened", "other_excluded"),
            ("other_sought", "other_not_retrieved"), ("other_assessed", "other_reports_excluded")]
    lines += ["  %s -> %s;" % e for e in vertical + side]
    # other methods join the databases column between the assessed and eligible rows
    join_y = bottoms[GRID["assessed"][1]] + GAP / 2
    lines += ['  join_a [shape=point, width=0.01, height=0.01, label="", pos=%s];' % pos(COLUMNS["A"], join_y),
              '  join_c [shape=point, width=0.01, height=0.01, label="", pos=%s];' % pos(COLUMNS["C"], join_y),
              "  assessed -> join_a [arrowhead=none];", "  other_assessed -> join_c [arrowhead=none];",
              "  join_c -> join_a [arrowhead=none];", "  join_a -> eligible;"]
    width = COLUMNS["D"] - COLUMNS["A"] + BOX_WIDTH
    notes = wrap(FOOTNOTES, int(WRAP * width / BOX_WIDTH))
    lines.append('  footnotes [shape=plaintext, fillcolor="none", fontsize=9, width=%.2f, height=%.3f, label="%s", '
                 "pos=%s];" % (width, LINE * len(notes) + PAD, _dot_label(notes),
                               pos((COLUMNS["A"] + COLUMNS["D"]) / 2, bottom + (LINE * len(notes) + PAD) / 2)))
    lines.append("}")
    return "\n".join(lines) + "\n"


def prisma_markdown(c):
    out = ["# PRISMA 2020 flow: counts", "",
           "Built by `python3 scripts/reporting.py prisma` from the search and screening files (plan "
           "`docs/superpowers/plans/2026-11-09-reporting.md`). Every box is checked against the boxes before it; "
           "the figure is drawn by `Rscript analysis/R/reporting.R` from `prisma.gv`.", ""]
    for key, text in boxes(c).items():
        out.append("- **%s**: %s" % (key.replace("_", " "), "; ".join(("\u2013 " if t.startswith(" ") else "")
                                                                     + t.strip() for t in text)))
    out += [""] + ["- %s" % f for f in FOOTNOTES]
    return "\n".join(out) + "\n"


def write_prisma(out_dir=OUTPUT, root=ROOT):
    c = prisma_counts(root)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    write_csv(out_dir / "prisma_counts.csv", ["box", "n"], [{"box": k, "n": v} for k, v in c.items()])
    (out_dir / "prisma.md").write_text(prisma_markdown(c), encoding="utf-8")
    (out_dir / "prisma.gv").write_text(prisma_dot(c), encoding="utf-8")
    return c


# ---------- characteristics of included studies

CHAR_WIDTHS = (9, 9, 9, 11, 8, 5, 6, 14, 6, 14, 17, 14)  # relative column widths in Word
CHAR_FIELDS = ["study", "design", "setting", "countries", "period", "sites", "rocuronium_n", "rocuronium_dose",
               "succinylcholine_n", "succinylcholine_dose", "outcomes", "note"]


def characteristics(verified_rows, studies_rows, analyses_rows, narrative_rows):
    """One row per included study. Outcomes: those with a result in this review (a randomised analysis, a result
    reported beside one, or a row of the non-randomised narrative table)."""
    value = {(r["study"], r["path"]): r["verified"] for r in verified_rows}
    used = {(s, a["outcome"]) for a in analyses_rows if a["family"] in ("primary", "sens1", "narrative")
            for s in a["studies"].split(";") if s}
    used |= {(r["study"], r["outcome"]) for r in narrative_rows}
    rows = []
    order = sorted(studies_rows, key=lambda r: (r["stratum"] != "rct", r["emergency_surgery"] == "yes", r["study"]))
    for s in order:
        study = s["study"]

        def get(path):
            return value.get((study, path), "")
        arms = sorted({p.split("/")[1] for (st, p) in value if st == study and p.startswith("arms/")})
        row = {"study": name(study), "design": DESIGNS.get(get("study/design"), get("study/design")),
               "setting": "; ".join(SETTINGS.get(x, x.replace("_", " ")) for x in get("study/setting").split("; ")
                                    if x),
               "countries": country(get("study/countries")),
               "period": " to ".join(sorted({x for x in (get("study/recruitment_start"),
                                                        get("study/recruitment_end")) if x})),
               "sites": get("study/sites")}
        for agent in synthesis.AGENTS:
            if arms:
                arm = [a for a in arms if get("arms/%s/agent" % a) == agent]
                if len(arm) != 1:
                    raise ScreeningError("%s: %d %s arms" % (study, len(arm), agent))
                row[agent + "_n"] = get("arms/%s/n_analysed_itt" % arm[0])
                row[agent + "_dose"] = get("arms/%s/dose" % arm[0])
            else:
                row[agent + "_n"] = get("groups/%s/n" % agent)
                row[agent + "_dose"] = get("groups/%s/dose" % agent)
        row["outcomes"] = "; ".join(TITLES[o] for o in synthesis.OUTCOMES if (study, o) in used)
        notes = []
        unreported = [TITLES[o] for o in synthesis.OUTCOMES if get("outcomes/%s/status" % o) == "measured_not_reported"]
        if unreported:
            notes.append("Measured, not reported: %s." % "; ".join(unreported))
        if s["stratum"] == "rct" and s["emergency_surgery"] == "yes":
            notes.append("Emergency surgery: sensitivity analysis 1 only.")
        if study in FLAGS:
            notes.append(FLAGS[study])
        row["note"] = " ".join(notes)
        rows.append(row)
    return rows


def _dose(text):
    """A dose cell for the table: without pointers to the source report's own tables and pages, and with en dashes
    in ranges (verified.csv keeps the extraction's wording)."""
    text = re.sub(r"; Table \d+, page \d+\)", ")", text).replace("(Table 1 median", "(median")
    return re.sub(r"(?<=\d)-(?=\d)", "\u2013", text)


def _count(text):
    return "{:,}".format(int(text)) if text.isdigit() else text


def characteristics_markdown(rows):
    head = ["Study", "Design", "Setting", "Country", "Period", "Sites", "Rocuronium n", "Rocuronium dose",
            "Succinylcholine n", "Succinylcholine dose", "Outcomes with results in this review", "Note"]
    out = ["# Characteristics of included studies", "",
           "Built by `python3 scripts/reporting.py characteristics` from `screening/extraction/verified.csv` "
           "(cells as verified, with one name per country; n is the number analysed for trials and the group size "
           "for non-randomised studies).", "",
           "| %s |" % " | ".join(head), "|%s|" % "|".join("-" * w for w in CHAR_WIDTHS)]
    shown = {"rocuronium_dose": _dose, "succinylcholine_dose": _dose, "rocuronium_n": _count,
             "succinylcholine_n": _count}
    for r in rows:
        out.append("| %s |" % " | ".join((shown.get(f, str)(r[f]) or "—").replace("|", "/").replace("\n", " ")
                                         for f in CHAR_FIELDS))
    return "\n".join(out) + "\n"


def write_characteristics(out_dir=OUTPUT):
    verified, studies = read_csv(synthesis.VERIFIED), read_csv(synthesis.STUDIES)
    narrative_rows, _ = synthesis.narrative(verified, studies, read_csv(synthesis.ROB))
    rows = characteristics(verified, studies, read_csv(synthesis.DATA / "analyses.csv"), narrative_rows)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    write_csv(out_dir / "characteristics.csv", CHAR_FIELDS, rows)
    (out_dir / "characteristics.md").write_text(characteristics_markdown(rows), encoding="utf-8")
    return rows


# ---------- risk-of-bias plot data

ROB_FIELDS = ["tool", "group", "result", "study", "outcome", "column", "column_title", "judgement"]
# FGZ 2026-11-09: RoB 2 rows grouped by where each result is used (protocol: emergency-surgery trials in sensitivity
# analysis 1 only)
ROB_GROUPS = {"primary": "Primary analyses", "sens1": "Sensitivity analysis 1 only (emergency-surgery trials)",
              "narrative": "Reported beside the analysis, not pooled", "nrs": "Narrative synthesis"}
NOT_ASSESSED_TRIAGE = "Not assessed (Critical at triage)"


def rob_group(tool, study, outcome, analyses_rows):
    """Where a result is used: the primary analysis, sensitivity analysis 1 only, reported beside (not pooled), or
    the non-randomised narrative synthesis."""
    if tool == "robins":
        return "nrs"
    for family in ("primary", "sens1", "narrative"):
        if any(a["family"] == family and a["outcome"] == outcome and study in a["studies"].split(";")
               for a in analyses_rows):
            return family
    raise ScreeningError("%s %s: assessed but in no analysis" % (study, outcome))


def rob_plot_rows(rob_rows, analyses_rows):
    """One row per result and column (domains, then overall), labelled 'Study: outcome', grouped by use."""
    by_result = {}
    for r in rob_rows:
        by_result.setdefault((r["tool"], r["study"], r["outcome"]), {})[r["domain"]] = r["judgement"]
    group = {k: rob_group(k[0], k[1], k[2], analyses_rows) for k in by_result}
    order = list(ROB_GROUPS)
    out = []
    for (tool, study, outcome) in sorted(by_result, key=lambda k: (k[0], order.index(group[k]), name(k[1]),
                                                                    synthesis.OUTCOMES.index(k[2]))):
        own = by_result[(tool, study, outcome)]
        domains = list(rob_module.DOMAINS[tool])
        for d in domains + ["overall"]:
            if d == "B":
                title = "Triage"
            elif d == "overall":
                title = "Overall"
            else:
                title = "D%s: %s" % (d, rob_module.DOMAINS[tool][d])
            judgement = own.get(d, "")
            if not judgement:
                if tool == "robins" and own.get("B") == "Critical" and d != "overall":
                    judgement = NOT_ASSESSED_TRIAGE
                else:
                    raise ScreeningError("%s %s %s: no judgement for %s" % (tool, study, outcome, d))
            out.append({"tool": tool, "group": ROB_GROUPS[group[(tool, study, outcome)]],
                        "result": "%s: %s" % (name(study), TITLES[outcome]), "study": study,
                        "outcome": outcome, "column": "Triage" if d == "B" else ("Overall" if d == "overall"
                                                                                  else "D" + d),
                        "column_title": title, "judgement": judgement})
    return out


def not_assessed(grade_inputs):
    """[(tool, 'Study: outcome')] for results in the synthesis with no risk-of-bias judgement."""
    out = []
    for r in grade_inputs:
        for part in r["rob"].split("; ") if r["rob"] else []:
            study, _, judgement = part.partition(": ")
            if judgement == "not assessed":
                out.append(("rob2" if r["body"] == "randomised" else "robins",
                            "%s: %s" % (name(study), TITLES[r["outcome"]])))
    return out


def rob_captions(plot_rows, grade_inputs):
    """[{tool, line}]: the domain titles, the triage note and the results with no assessment."""
    out = []
    for tool in ("rob2", "robins"):
        titles = []
        for r in plot_rows:
            if r["tool"] == tool and r["column_title"] not in titles and r["column"] not in ("Triage", "Overall"):
                titles.append(r["column_title"])
        out += [{"tool": tool, "line": t} for t in titles]
        if tool == "robins":
            out.append({"tool": tool, "line": "Triage: Part B of ROBINS-I V2. Results judged Critical at triage "
                                              "were not assessed further (dash)."})
        missing = [label for t, label in not_assessed(grade_inputs) if t == tool]
        if missing:
            out.append({"tool": tool, "line": "In the synthesis but not assessed: %s." % "; ".join(missing)})
    return out


def write_rob(out_dir=OUTPUT):
    rows = rob_plot_rows(read_csv(synthesis.ROB), read_csv(synthesis.DATA / "analyses.csv"))
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    write_csv(out_dir / "rob_plot.csv", ROB_FIELDS, rows)
    write_csv(out_dir / "rob_captions.csv", ["tool", "line"],
              rob_captions(rows, read_csv(ROOT / "analysis/grade/inputs.csv")))
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["prisma", "characteristics", "rob", "all"])
    parser.add_argument("--out", help="output folder (default analysis/output)")
    args = parser.parse_args(argv)
    out = Path(args.out) if args.out else OUTPUT
    if args.command in ("prisma", "all"):
        c = write_prisma(out)
        print("prisma: %d identified, %d screened, %d studies included" % (c["identified"], c["screened"],
                                                                           c["included"]))
    if args.command in ("characteristics", "all"):
        print("characteristics: %d studies" % len(write_characteristics(out)))
    if args.command in ("rob", "all"):
        print("rob: %d rows" % len(write_rob(out)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
