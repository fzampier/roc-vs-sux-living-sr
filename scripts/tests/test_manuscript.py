import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import grade  # noqa: E402
import manuscript  # noqa: E402
import synthesis  # noqa: E402
from synthesis import read_csv  # noqa: E402


class Tokens(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v = manuscript.values()

    def test_values_match_sources(self):
        self.assertEqual(self.v["prisma.included"][0], "17")
        self.assertEqual(self.v["prisma.identified"][0], "21,054")
        results = (synthesis.OUTPUT / "rct_results.md").read_text(encoding="utf-8")
        section = results.split("## First-attempt intubation success: MID", 1)[1].split("\n## ", 1)[0]
        primary = [l for l in section.splitlines() if l.startswith("| Primary |")][0].split(" | ")
        self.assertEqual(self.v["rct.first_attempt_success.primary.or"][0], primary[2])
        final = {(r["outcome"], r["body"], r["domain"]): r["final"] for r in read_csv(grade.GRADE / "judgements.csv")}
        self.assertEqual(self.v["grade.first_attempt_success.randomised.statement"][0],
                         final[("first_attempt_success", "randomised", "statement")])
        self.assertEqual(self.v["mid.first_attempt_success"][0], "5")
        self.assertEqual(self.v["dose.curasmur.rocuronium"][0], "1.2")

    def test_every_token_has_a_source(self):
        self.assertTrue(all(value != "" and source for value, source in self.v.values()))

    def test_unknown_token(self):
        with self.assertRaises(synthesis.ScreeningError):
            manuscript.fill("{{no.such.token}}", self.v)

    def test_bare_numbers(self):
        text = "## Methods\nIn 2026 we did 3 things.\n## Results\nOdds {{prisma.included}} and 4 typed [@x2020].\n"
        self.assertEqual(manuscript.bare_numbers(text), ["4"])


class Draft(unittest.TestCase):
    def test_documents_build_and_are_deterministic(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            one, two = manuscript.build(out_dir=a, docx=False), manuscript.build(out_dir=b, docx=False)
            self.assertEqual(sorted(one), ["esm1", "esm2", "manuscript"])
            for name in one:
                text = one[name].read_bytes()
                self.assertEqual(text, two[name].read_bytes(), name)
                self.assertNotIn(b"{{", text, name)
                self.assertNotIn(b"<!-- include", text, name)
            self.assertTrue((Path(a) / "build" / "tokens.csv").exists())

    def test_include_table_options(self):
        table = manuscript.expand("<!-- include-table: screening/rob/accuracy.md :: | Source | RoB 2 overall :: "
                                  "rename=sol>GPT-6.1 Sol :: drop=ROBINS-I V2 triage -->")
        self.assertIn("| GPT-6.1 Sol |", table)
        self.assertNotIn("triage", table)

    def test_include_lettered_notes(self):
        """CCR: a table's bullet notes become footnotes with superscript letters, lettered in header order."""
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "t.md"
            path.write_text("# T\n\nBuilt by x.\n\n| A | B | C |\n|---|---|---|\n| 1 | 2 | 3 |\n\n"
                            "- B: first note.\n- A and C: second note.\n- C: third note.\n", encoding="utf-8")
            text = manuscript.expand("<!-- include: %s :: notes=B;A+C;C -->" % path)
            self.assertIn("| A^a^ | B^b^ | C^a,c^ |", text)
            self.assertNotIn("\n- ", text)
            self.assertEqual([l for l in text.splitlines() if l.startswith("^")],
                             ["^a^ A and C: second note.", "^b^ B: first note.", "^c^ C: third note."])
            for bad in ("B;A+D;C", "B;A"):
                with self.assertRaises(synthesis.ScreeningError):
                    manuscript.expand("<!-- include: %s :: notes=%s -->" % (path, bad))

    def test_manuscript_tables_double_spaced(self):
        """Table cells (Compact) follow the document's line spacing: double in the manuscript, single in the ESMs."""
        styles = ('<w:styles><w:style w:type="paragraph" w:styleId="Compact"><w:name w:val="Compact" />'
                  '<w:pPr><w:spacing w:before="36" w:after="36" /></w:pPr></w:style></w:styles>')
        for _, _, size, line in manuscript.DOCS:
            self.assertIn('w:line="%d"' % line, manuscript._styles(styles, size, line))

    def test_tables_fit_inside_the_margins(self):
        """Table widths come from the section's own page width and margins, so no table crosses the margin."""
        for landscape in (True, False):
            xml = "<w:tbl></w:tbl><w:p><w:pPr><w:sectPr>%s</w:sectPr></w:pPr></w:p>" % manuscript._page(landscape)
            page = 16838 if landscape else 11906
            self.assertEqual(manuscript._text_width(xml), page - 2 * 1417)
        rows = [["Outcome", "Evidence", "Comments"], ["First-attempt intubation success", "Randomised", "x " * 80]]
        self.assertLessEqual(sum(manuscript._column_widths(rows, [1000, 1000, 1000], 14004)), 14004)

    def test_grade_profiles_evidence_column(self):
        """ESM 1 Table S9: the Evidence column holds only the body of evidence, never a domain name."""
        rows = [l for l in manuscript.values()["table.grade_profiles"][0].splitlines() if l.startswith("| ")][1:]
        self.assertTrue(rows)
        self.assertEqual({l.split(" | ")[1] for l in rows}, {"Randomised", "Non-randomised"})

    def test_scrub_and_separators(self):
        """The built Word file carries no local path, repository path or affiliation number in its metadata; counts
        of 1,000 or more get separators."""
        import tempfile, zipfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "a.docx"
            with zipfile.ZipFile(path, "w") as z:
                z.writestr("docProps/custom.xml", '<Properties><property name="csl"><v>/Users/x/ccr.csl</v></property>'
                                                  '</Properties>')
                z.writestr("docProps/core.xml", "<dc:creator>Ann Lee1, Bo Ray2,3</dc:creator>")
                z.writestr("word/document.xml", '<pic descr="analysis/output/figures/prisma.png"/><pic descr="Fig. 1."/>')
            manuscript.scrub(path)
            with zipfile.ZipFile(path) as z:
                self.assertEqual(z.read("docProps/custom.xml").decode(), "<Properties></Properties>")
                self.assertEqual(z.read("docProps/core.xml").decode(), "<dc:creator>Ann Lee, Bo Ray</dc:creator>")
                self.assertEqual(z.read("word/document.xml").decode(), '<pic descr=""/><pic descr="Fig. 1."/>')
        self.assertEqual(manuscript._sep("1/14675 vs 0/15514"), "1/14,675 vs 0/15,514")
        self.assertEqual(manuscript._sep("12/230 vs 1/158"), "12/230 vs 1/158")

    def test_results_numbers_all_from_tokens(self):
        """Hand-typed numbers in the Results are only figure, table and analysis labels, study years, the 28-day
        time point, model versions and the 95% of the confidence intervals."""
        text = (manuscript.MANUSCRIPT / "manuscript.md").read_text(encoding="utf-8")
        allowed = {"1", "1.", "2", "2,", "2.", "3.", "4", "2011", "2011.", "2026", "28", "3.0", "6.1", "95"}
        self.assertEqual(set(manuscript.bare_numbers(text)) - allowed, set())


if __name__ == "__main__":
    unittest.main()
