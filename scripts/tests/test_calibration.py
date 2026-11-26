import contextlib
import csv
import io
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from calibration import FORM_FIELDS, draw, gate, kappa, main, score_reader, write_forms  # noqa: E402
from calibration import import_consensus, import_form  # noqa: E402

REFS = [{"ref_id": "trial", "pmid": "1", "stratum": "RCT", "set": "development"},
        {"ref_id": "cohort", "pmid": "2", "stratum": "NRS", "set": "development"},
        {"ref_id": "laurin", "pmid": "3", "stratum": "NRS", "set": "heldout_uncertain"}]


def records(n):
    rows = [{"record_id": "PM%d" % i, "pmid": str(i), "title": "T%d" % i, "other_titles": "", "year": "2020",
             "journal": "J", "pub_type": "Article", "abstract": "A%d" % i, "abstract_source": ""} for i in range(1, n + 1)]
    rows[5]["abstract"], rows[5]["abstract_source"] = "Fetched from PubMed.", "pubmed"
    return rows


class Draw(unittest.TestCase):
    def test_deterministic_with_all_references_and_no_overlap(self):
        first = draw(records(300), REFS, n=100, seed=7)
        self.assertEqual([r["record_id"] for r in first], [r["record_id"] for r in draw(records(300), REFS, n=100, seed=7)])
        self.assertNotEqual([r["record_id"] for r in first], [r["record_id"] for r in draw(records(300), REFS, n=100, seed=8)])
        ids = [r["record_id"] for r in first]
        self.assertEqual(len(ids), 103)
        self.assertEqual(len(set(ids)), 103)
        self.assertTrue({"PM1", "PM2", "PM3"} <= set(ids))
        refs = {r["record_id"]: r["ref_id"] for r in first if r["is_reference"]}
        self.assertEqual(refs, {"PM1": "trial", "PM2": "cohort", "PM3": "laurin"})

    def test_forms_are_blind_and_carry_the_fetched_abstract(self):
        rows = draw(records(300), REFS, n=297, seed=1)
        with tempfile.TemporaryDirectory() as tmp:
            write_forms(rows, Path(tmp), reviewers=("FGZ", "SF"))
            with open(Path(tmp) / "human_FGZ.csv", newline="", encoding="utf-8") as fh:
                form = list(csv.DictReader(fh))
            self.assertEqual(list(form[0]), FORM_FIELDS)
            for banned in ("is_reference", "ref_id", "stratum", "set"):
                self.assertNotIn(banned, form[0])
            fetched = [r for r in form if r["record_id"] == "PM6"][0]
            self.assertEqual((fetched["abstract"], fetched["abstract_source"]), ("Fetched from PubMed.", "pubmed"))
            self.assertTrue(all(r["decision"] == "" for r in form))
            self.assertTrue((Path(tmp) / "human_SF.csv").exists())
            self.assertEqual(len((Path(tmp) / "ids.txt").read_text().split()), 300)


class Scoring(unittest.TestCase):
    def setUp(self):
        self.set_rows = [{"record_id": "PM1", "is_reference": 1, "stratum": "RCT"},
                         {"record_id": "PM2", "is_reference": 1, "stratum": "NRS"},
                         {"record_id": "PM3", "is_reference": 1, "stratum": "NRS"}] + \
                        [{"record_id": "PM%d" % i, "is_reference": 0, "stratum": ""} for i in range(4, 14)]
        self.consensus = {"PM1": "include", "PM2": "include", "PM3": "exclude"}
        self.consensus.update({"PM%d" % i: "exclude" for i in range(4, 14)})

    def answers(self, **override):
        out = {"PM1": "include", "PM2": "include", "PM3": "include"}
        out.update({"PM%d" % i: "exclude" for i in range(4, 14)})
        out.update(override)
        return out

    def test_perfect_reader_passes(self):
        result = score_reader(self.set_rows, self.consensus, self.answers())
        self.assertEqual((result["reference_rct_missed"], result["enriched_missed"]), (0, 0))
        self.assertAlmostEqual(result["specificity"], 10 / 11)
        self.assertTrue(gate(result)["pass"])

    def test_missed_reference_rct_fails(self):
        result = score_reader(self.set_rows, self.consensus, self.answers(PM1="exclude"))
        self.assertEqual(result["reference_rct_missed"], 1)
        self.assertFalse(gate(result)["pass"])

    def test_reference_the_consensus_excludes_is_not_a_miss(self):
        result = score_reader(self.set_rows, self.consensus, self.answers(PM3="exclude"))
        self.assertEqual(result["enriched_missed"], 0)
        self.assertEqual(result["specificity"], 1.0)

    def test_unsure_counts_as_not_excluded_and_failures_count_as_parse_failures(self):
        result = score_reader(self.set_rows, self.consensus, self.answers(PM2="unsure", PM4=None))
        self.assertEqual(result["enriched_missed"], 0)
        self.assertAlmostEqual(result["parse_failure_rate"], 1 / 13)
        self.assertFalse(gate(result)["pass"])  # 7.7% parse failures

    def test_gate_thresholds(self):
        base = {"reference_rct_missed": 0, "enriched_missed": 1, "specificity": 0.80, "parse_failure_rate": 0.049}
        self.assertTrue(gate(base)["pass"])
        self.assertFalse(gate(dict(base, enriched_missed=2))["pass"])
        self.assertFalse(gate(dict(base, specificity=0.79))["pass"])
        self.assertFalse(gate(dict(base, parse_failure_rate=0.05))["pass"])

    def test_kappa_known_table(self):
        a = ["include"] * 20 + ["include"] * 5 + ["exclude"] * 10 + ["exclude"] * 15
        b = ["include"] * 20 + ["exclude"] * 5 + ["include"] * 10 + ["exclude"] * 15
        self.assertAlmostEqual(kappa(a, b), 0.4)


class ScoreCommand(unittest.TestCase):
    def test_score_reads_set_consensus_forms_and_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            rows = draw(records(10), REFS, n=7, seed=3)
            write_forms(rows, d / "cal")
            decided = {r["record_id"]: ("include" if r["is_reference"] else "exclude") for r in rows}
            for name in ("consensus.csv", "human_FGZ.csv", "human_SF.csv"):
                with open(d / "cal" / name, "w", newline="", encoding="utf-8") as fh:
                    writer = csv.writer(fh)
                    writer.writerow(["record_id", "decision"])
                    writer.writerows(sorted(decided.items()))
            (d / "run" / "glm").mkdir(parents=True)
            with open(d / "run" / "glm" / "0000.jsonl", "w", encoding="utf-8") as fh:
                for rid, decision in decided.items():
                    fh.write(json.dumps({"record_id": rid, "result": {"decision": decision}}) + "\n")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = main(["score", "--run", str(d / "run"), "--set", str(d / "cal" / "set.csv"),
                             "--consensus", str(d / "cal" / "consensus.csv"), "--readers", "glm"])
            self.assertEqual(code, 0)
            text = (d / "run" / "calibration_score.md").read_text(encoding="utf-8")
            self.assertIn("kappa 1.00", text)
            self.assertIn("| glm | 0 | 0 | 100.0% | 100.0% | 0.0% | PASS |", text)


def xlsx(path, sheets):
    """Minimal workbook of inline strings: an Instructions sheet, then one sheet per name in sheets."""
    def sheet(data):
        out = []
        for i, row in enumerate(data, 1):
            cells = "".join('<c r="%s%d" t="inlineStr"><is><t>%s</t></is></c>' % (chr(65 + j), i, escape(str(v)))
                            for j, v in enumerate(row) if v != "")
            out.append('<row r="%d">%s</row>' % (i, cells))
        return ('<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>%s'
                '</sheetData></worksheet>' % "".join(out))
    sheets = dict({"Instructions": [["Read the criteria first."]]}, **sheets)
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("xl/workbook.xml",
                   '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                   'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>%s'
                   '</sheets></workbook>' % "".join('<sheet name="%s" sheetId="%d" r:id="rId%d"/>' % (name, i, i)
                                                    for i, name in enumerate(sheets, 1)))
        z.writestr("xl/_rels/workbook.xml.rels",
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">%s'
                   '</Relationships>' % "".join('<Relationship Id="rId%d" Target="worksheets/sheet%d.xml"/>' % (i, i)
                                                for i in range(1, len(sheets) + 1)))
        for i, data in enumerate(sheets.values(), 1):
            z.writestr("xl/worksheets/sheet%d.xml" % i, sheet(data))


class FormImport(unittest.TestCase):
    HEADER = ["#", "Record ID", "Decision", "Note", "Title", "Year", "Journal", "Publication type", "Abstract",
              "Other titles", "Abstract source"]

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        self.rows = draw(records(10), REFS, n=4, seed=3)
        write_forms(self.rows, self.d)
        self.form = self.d / "human_FGZ.csv"

    def tearDown(self):
        self.tmp.cleanup()

    def sheet(self, decisions):
        return [self.HEADER] + [[r["order"], r["record_id"], decisions[i], "note %d" % i if i else "", r["title"],
                                 r["year"], r["journal"], r["pub_type"], r["abstract"], r["other_titles"],
                                 r["abstract_source"]] for i, r in enumerate(self.rows)]

    def test_decisions_and_notes_written_into_the_blank_form(self):
        decisions = ["Include ", "exclude", "unsure", "exclude", "exclude", "include", "exclude"]
        xlsx(self.d / "done.xlsx", {"Screening": self.sheet(decisions)})
        counts = import_form(self.d / "done.xlsx", self.form)
        self.assertEqual(counts, {"include": 2, "exclude": 4, "unsure": 1})
        with open(self.form, newline="", encoding="utf-8") as fh:
            form = list(csv.DictReader(fh))
        self.assertEqual(list(form[0]), FORM_FIELDS)
        self.assertEqual([r["decision"] for r in form], [d.strip().lower() for d in decisions])
        self.assertEqual((form[0]["note"], form[1]["note"]), ("", "note 1"))
        self.assertEqual([r["abstract"] for r in form], [r["abstract"] for r in self.rows])

    def test_blank_or_unknown_decision_is_refused_and_form_left_blank(self):
        for bad in ("", "maybe"):
            decisions = ["exclude"] * 7
            decisions[3] = bad
            xlsx(self.d / "done.xlsx", {"Screening": self.sheet(decisions)})
            with self.assertRaises(SystemExit):
                import_form(self.d / "done.xlsx", self.form)
            with open(self.form, newline="", encoding="utf-8") as fh:
                self.assertTrue(all(r["decision"] == "" for r in csv.DictReader(fh)))

    def test_fill_completes_a_blank_decision_only(self):
        decisions = ["exclude"] * 7
        decisions[3] = ""
        xlsx(self.d / "done.xlsx", {"Screening": self.sheet(decisions)})
        blank_id, other_id = self.rows[3]["record_id"], self.rows[4]["record_id"]
        for fill in ({other_id: "include"}, {"NOPE": "include"}, {blank_id: "maybe"}):
            with self.assertRaises(SystemExit):
                import_form(self.d / "done.xlsx", self.form, fill=fill)
            with open(self.form, newline="", encoding="utf-8") as fh:
                self.assertTrue(all(r["decision"] == "" for r in csv.DictReader(fh)))
        counts = import_form(self.d / "done.xlsx", self.form, fill={blank_id: "Exclude"})
        self.assertEqual(counts, {"include": 0, "exclude": 7, "unsure": 0})

    def test_correct_replaces_a_misspelled_decision_only(self):
        decisions = ["exclude"] * 7
        decisions[3] = "exdlude"
        xlsx(self.d / "done.xlsx", {"Screening": self.sheet(decisions)})
        typo_id, other_id = self.rows[3]["record_id"], self.rows[4]["record_id"]
        with self.assertRaises(SystemExit):
            import_form(self.d / "done.xlsx", self.form)
        for correct in ({other_id: "include"}, {"NOPE": "include"}, {typo_id: "maybe"}):
            with self.assertRaises(SystemExit):
                import_form(self.d / "done.xlsx", self.form, correct=correct)
        counts = import_form(self.d / "done.xlsx", self.form, correct={typo_id: "exclude"})
        self.assertEqual(counts, {"include": 0, "exclude": 7, "unsure": 0})

    def test_edited_text_or_reordered_records_are_refused(self):
        sheet = self.sheet(["exclude"] * 7)
        sheet[2][8] = "Edited abstract."
        xlsx(self.d / "done.xlsx", {"Screening": sheet})
        with self.assertRaises(SystemExit):
            import_form(self.d / "done.xlsx", self.form)
        sheet = self.sheet(["exclude"] * 7)
        sheet[1], sheet[2] = sheet[2], sheet[1]
        xlsx(self.d / "done.xlsx", {"Screening": sheet})
        with self.assertRaises(SystemExit):
            import_form(self.d / "done.xlsx", self.form)


class ConsensusImport(unittest.TestCase):
    TEXT = ["Title", "Year", "Journal", "Publication type", "Abstract", "Other titles", "Abstract source"]
    AGREED = ["#", "Record ID", "Decision (both)", "FGZ note", "SF note"] + TEXT
    DISAGREEMENTS = ["#", "Record ID", "FGZ", "SF", "Consensus", "Consensus note", "FGZ note", "SF note"] + TEXT

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        self.rows = draw(records(10), REFS, n=4, seed=3)
        write_forms(self.rows, self.d)
        self.fgz = ["include", "exclude", "exclude", "unsure", "exclude", "include", "exclude"]
        self.sf = ["include", "exclude", "unsure", "unsure", "include", "include", "exclude"]
        for who, decisions in (("FGZ", self.fgz), ("SF", self.sf)):
            with open(self.d / ("human_%s.csv" % who), "w", newline="", encoding="utf-8") as fh:
                writer = csv.DictWriter(fh, fieldnames=FORM_FIELDS, extrasaction="ignore", lineterminator="\n")
                writer.writeheader()
                writer.writerows(dict(r, decision=d, note="") for r, d in zip(self.rows, decisions))
        self.resolved = {2: "exclude", 4: "unsure"}

    def tearDown(self):
        self.tmp.cleanup()

    def text(self, r):
        return [r["title"], r["year"], r["journal"], r["pub_type"], r["abstract"], r["other_titles"],
                r["abstract_source"]]

    def sheets(self):
        agreed, disagreements = [self.AGREED], [self.DISAGREEMENTS]
        for i, r in enumerate(self.rows):
            a, b = self.fgz[i], self.sf[i]
            if a == b:
                agreed.append([r["order"], r["record_id"], a, "", ""] + self.text(r))
            else:
                disagreements.append([r["order"], r["record_id"], a, b, self.resolved.get(i, ""), "talked", "", "SF said so"]
                                     + self.text(r))
        return {"Disagreements": disagreements, "Agreed": agreed}

    def run_import(self, sheets):
        xlsx(self.d / "consensus_done.xlsx", sheets)
        return import_consensus(self.d / "consensus_done.xlsx", self.d)

    def test_agreed_plus_resolved_in_set_order(self):
        counts = self.run_import(self.sheets())
        self.assertEqual(counts, {"agreed": 5, "resolved": 2, "include": 2, "exclude": 3, "unsure": 2})
        with open(self.d / "consensus.csv", newline="", encoding="utf-8") as fh:
            out = list(csv.DictReader(fh))
        self.assertEqual([r["record_id"] for r in out], [r["record_id"] for r in self.rows])
        self.assertEqual([r["decision"] for r in out],
                         ["include", "exclude", "exclude", "unsure", "unsure", "include", "exclude"])
        self.assertEqual([r["basis"] for r in out][2:5], ["resolved", "agreed", "resolved"])
        self.assertEqual((out[2]["note"], out[3]["note"]), ("talked", ""))

    def refused(self, sheets):
        with self.assertRaises(SystemExit):
            self.run_import(sheets)
        self.assertFalse((self.d / "consensus.csv").exists())

    def test_blank_or_unknown_consensus_is_refused(self):
        for bad in ("", "maybe"):
            self.resolved[4] = bad
            self.refused(self.sheets())

    def test_decisions_that_do_not_match_the_forms_are_refused(self):
        sheets = self.sheets()
        sheets["Agreed"][1][2] = "exclude"  # both forms say include
        self.refused(sheets)
        sheets = self.sheets()
        sheets["Disagreements"][1][3] = "include"  # SF said unsure
        self.refused(sheets)
        sheets = self.sheets()
        sheets["Disagreements"].append(sheets["Agreed"].pop(1)[:2] + ["include", "include", "include", "", "", ""]
                                       + self.text(self.rows[0]))  # forms agree
        self.refused(sheets)

    def test_missing_duplicate_or_unknown_records_are_refused(self):
        sheets = self.sheets()
        del sheets["Agreed"][2]
        self.refused(sheets)
        sheets = self.sheets()
        sheets["Agreed"].append(sheets["Agreed"][2])
        self.refused(sheets)
        sheets = self.sheets()
        sheets["Agreed"][2][1] = "PM999"
        self.refused(sheets)

    def test_edited_record_text_is_refused(self):
        sheets = self.sheets()
        sheets["Disagreements"][1][12] = "Edited abstract."
        self.refused(sheets)


if __name__ == "__main__":
    unittest.main()


class XlsxSheets(unittest.TestCase):
    def test_sheet_names_in_workbook_order(self):
        from calibration import xlsx_sheets
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "b.xlsx"
            xlsx(path, {"A": [["x"]], "B": [["y"]]})
            self.assertEqual(xlsx_sheets(path), ["Instructions", "A", "B"])
