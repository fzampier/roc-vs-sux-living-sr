import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import inspect_sr  # noqa: E402
from test_calibration import xlsx  # noqa: E402

CHECKS = inspect_sr.load_checks()


def answers(**override):
    """Every item answered: checks No, domains and overall No concerns with a reason; override by item id."""
    out = {}
    for c in CHECKS:
        if c["kind"] == "check":
            out[c["item"]] = ("No", "")
        else:
            out[c["item"]] = ("No concerns", "nothing found")
    for key, value in override.items():
        out[key.replace("_", ".")] = value
    return out


def sheet(study, filled, text_override=None):
    rows = [["Trial", study], ["Support file", "screening/inspect-sr/support/%s.md" % study], [], inspect_sr.HEADER]
    for c in CHECKS:
        response, reasons = filled.get(c["item"], ("", ""))
        text = (text_override or {}).get(c["item"], c["text"])
        rows.append([c["item"], c["domain"], text, c["where"], response, reasons])
    return rows


class Checks(unittest.TestCase):
    def test_twenty_one_checks_four_domains_one_overall(self):
        kinds = [c["kind"] for c in CHECKS]
        self.assertEqual((kinds.count("check"), kinds.count("domain"), kinds.count("overall")), (21, 4, 1))
        self.assertEqual(CHECKS[-1]["item"], "Overall")

    def test_trials_are_the_included_randomised_groups(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ft_final.csv"
            with open(path, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, ["record_id", "study_group", "final", "stratum"])
                w.writeheader()
                w.writerows([{"record_id": "A", "study_group": "b2005", "final": "include", "stratum": "rct"},
                             {"record_id": "B", "study_group": "a2001", "final": "include", "stratum": "rct"},
                             {"record_id": "C", "study_group": "a2001", "final": "include", "stratum": "rct"},
                             {"record_id": "D", "study_group": "c2010", "final": "include", "stratum": "nrs"},
                             {"record_id": "E", "study_group": "d2012", "final": "exclude", "stratum": "rct"}])
            self.assertEqual(inspect_sr.trials(path), ["a2001", "b2005"])


class Import(unittest.TestCase):
    def run_import(self, sheets, studies=("s1",)):
        with tempfile.TemporaryDirectory() as tmp:
            book = Path(tmp) / "form.xlsx"
            xlsx(book, sheets)
            out = Path(tmp) / "human_FGZ.csv"
            warnings = inspect_sr.import_form(book, "FGZ", list(studies), out)
            with open(out, encoding="utf-8") as f:
                return list(csv.DictReader(f)), warnings

    def assertRefused(self, sheets, fragment):
        with self.assertRaises(SystemExit) as caught:
            self.run_import(sheets)
        self.assertIn(fragment, str(caught.exception))

    def test_complete_form_imports(self):
        rows, warnings = self.run_import({"s1": sheet("s1", answers())})
        self.assertEqual(len(rows), 26)
        self.assertEqual(rows[0], {"study": "s1", "item": "1.1", "response": "No", "reasons": ""})
        self.assertEqual(rows[-1]["response"], "No concerns")
        self.assertEqual(warnings, [])

    def test_missing_trial_tab_is_refused(self):
        self.assertRefused({"other": sheet("other", answers())}, "s1")

    def test_edited_check_text_is_refused(self):
        self.assertRefused({"s1": sheet("s1", answers(), {"2.3": "Is the registration fine?"})}, "2.3")

    def test_unknown_response_is_refused(self):
        self.assertRefused({"s1": sheet("s1", answers(**{"1_1": ("Maybe", "unsure")}))}, "Maybe")

    def test_yes_unclear_and_not_applicable_need_a_reason(self):
        for response in ("Yes", "Unclear", "Not applicable"):
            self.assertRefused({"s1": sheet("s1", answers(**{"4_9": (response, "")}))}, "4.9")

    def test_no_needs_no_reason(self):
        rows, _ = self.run_import({"s1": sheet("s1", answers(**{"4_9": ("No", "")}))})
        self.assertEqual(rows[[r["item"] for r in rows].index("4.9")]["response"], "No")

    def test_judgements_need_a_reason(self):
        self.assertRefused({"s1": sheet("s1", answers(D2=("Some concerns", "")))}, "D2")
        self.assertRefused({"s1": sheet("s1", answers(Overall=("No concerns", "")))}, "Overall")

    def test_blank_check_is_refused_without_serious_concerns(self):
        self.assertRefused({"s1": sheet("s1", answers(**{"3_1": ("", "")}))}, "3.1")

    def test_assessment_may_stop_after_serious_concerns(self):
        filled = {"1.1": ("Yes", "retracted 2024"), "D1": ("Serious concerns", "retraction"),
                  "Overall": ("Serious concerns", "retraction")}
        rows, warnings = self.run_import({"s1": sheet("s1", filled)})
        self.assertEqual(len(rows), 26)
        self.assertEqual(warnings, [])

    def test_overall_still_required_after_serious_concerns(self):
        filled = {"1.1": ("Yes", "retracted 2024"), "D1": ("Serious concerns", "retraction")}
        self.assertRefused({"s1": sheet("s1", filled)}, "Overall")

    def test_overall_milder_than_a_domain_is_a_warning(self):
        rows, warnings = self.run_import({"s1": sheet("s1", answers(D4=("Some concerns", "p-values")))})
        self.assertEqual(len(warnings), 1)
        self.assertIn("s1", warnings[0])

    def test_item_ids_resaved_as_numbers_are_accepted(self):
        rows = sheet("s1", answers())
        for row in rows:
            if row and row[0] in ("1.1", "4.10"):
                row[0] = {"1.1": "1.1000000000000001", "4.10": "4.0999999999999996"}[row[0]]
        imported, _ = self.run_import({"s1": rows})
        self.assertEqual([r["item"] for r in imported][:2], ["1.1", "1.2"])
        self.assertIn("4.10", [r["item"] for r in imported])

    def test_case_and_spaces_are_normalised(self):
        rows, _ = self.run_import({"s1": sheet("s1", answers(D3=(" some concerns ", "figure"),
                                                             Overall=("Some Concerns", "figure")))})
        self.assertEqual(rows[[r["item"] for r in rows].index("D3")]["response"], "Some concerns")


def human(folder, reviewer, filled_by_study):
    with open(Path(folder) / ("human_%s.csv" % reviewer), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["study", "item", "response", "reasons"], lineterminator="\n")
        w.writeheader()
        for study, filled in filled_by_study.items():
            for c in CHECKS:
                response, reasons = filled.get(c["item"], ("", ""))
                w.writerow({"study": study, "item": c["item"], "response": response, "reasons": reasons})


def consensus_sheet(study, fgz, sf, agreed, fgz_override=None):
    rows = [["Trial", study], [], inspect_sr.CONSENSUS_HEADER]
    for c in CHECKS:
        f, s, a = fgz[c["item"]], sf[c["item"]], agreed[c["item"]]
        f = (fgz_override or {}).get(c["item"], f)
        rows.append([c["item"], c["domain"], c["text"], f[0], f[1], s[0], s[1], "yes" if f[0] == s[0] else "no",
                     a[0], a[1]])
    return rows


class Consensus(unittest.TestCase):
    FGZ = answers(**{"4_9": ("Yes", "primary p not reproduced"), "D4": ("Some concerns", "4.9"),
                     "Overall": ("Some concerns", "domain 4")})
    SF = answers(**{"4_9": ("Unclear", "GEE p"), "D4": ("No concerns", "explained by the test")})
    AGREED = answers(**{"4_9": ("Yes", "agreed after discussion"), "D4": ("Some concerns", "4.9"),
                        "Overall": ("Some concerns", "domain 4")})

    def run_consensus(self, sheets, fgz=None, sf=None):
        with tempfile.TemporaryDirectory() as tmp:
            human(tmp, "FGZ", {"s1": fgz or self.FGZ})
            human(tmp, "SF", {"s1": sf or self.SF})
            book = Path(tmp) / "consensus.xlsx"
            xlsx(book, sheets)
            warnings = inspect_sr.import_consensus(book, ["s1"], Path(tmp))
            with open(Path(tmp) / "judgements.csv", encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            summary = (Path(tmp) / "summary.md").read_text(encoding="utf-8")
            return rows, summary, warnings

    def test_judgements_keep_both_assessors_and_the_consensus(self):
        rows, summary, _ = self.run_consensus({"s1": consensus_sheet("s1", self.FGZ, self.SF, self.AGREED)})
        row = rows[[r["item"] for r in rows].index("4.9")]
        self.assertEqual((row["fgz"], row["sf"], row["agreed"], row["response"]), ("Yes", "Unclear", "no", "Yes"))
        self.assertEqual(row["guidance"], "v1.1.2")
        self.assertIn("| s1 | No concerns | No concerns | No concerns | Some concerns | Some concerns |", summary)
        self.assertIn("23 of 26", summary)

    def test_assessor_columns_must_match_the_imported_forms(self):
        sheets = {"s1": consensus_sheet("s1", self.FGZ, self.SF, self.AGREED, {"4.9": ("No", "")})}
        with self.assertRaises(SystemExit) as caught:
            self.run_consensus(sheets)
        self.assertIn("4.9", str(caught.exception))

    def test_a_trial_missing_from_an_imported_form_is_refused(self):
        sheets = {"s1": consensus_sheet("s1", self.FGZ, self.SF, self.AGREED)}
        with tempfile.TemporaryDirectory() as tmp:
            human(tmp, "FGZ", {"s1": self.FGZ})
            human(tmp, "SF", {"other": self.SF})
            book = Path(tmp) / "consensus.xlsx"
            xlsx(book, sheets)
            with self.assertRaises(SystemExit) as caught:
                inspect_sr.import_consensus(book, ["s1"], Path(tmp))
        self.assertIn("human_SF.csv has no rows for s1", str(caught.exception))

    def test_consensus_follows_the_same_rules(self):
        agreed = dict(self.AGREED, D4=("Some concerns", ""))
        with self.assertRaises(SystemExit) as caught:
            self.run_consensus({"s1": consensus_sheet("s1", self.FGZ, self.SF, agreed)})
        self.assertIn("D4", str(caught.exception))


try:
    import openpyxl
except ImportError:
    openpyxl = None


@unittest.skipUnless(openpyxl, "openpyxl not installed (the sheet builder needs it)")
class BuiltForm(unittest.TestCase):
    def test_a_built_form_once_filled_imports(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("make_xlsx", inspect_sr.FOLDER / "make_xlsx.py")
        make_xlsx = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(make_xlsx)
        studies = inspect_sr.trials()[:2]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "form.xlsx"
            make_xlsx.build_form(path, "FGZ", studies)
            with self.assertRaises(SystemExit):
                inspect_sr.import_form(path, "FGZ", studies, Path(tmp) / "blank.csv")
            wb = openpyxl.load_workbook(path)
            for study in studies:
                ws = wb[study]
                top = [r for r in range(1, 12) if ws.cell(r, 1).value == "Item"][0]
                for i, c in enumerate(CHECKS, top + 1):
                    ws.cell(i, 5, "No" if c["kind"] == "check" else "No concerns")
                    ws.cell(i, 6, "" if c["kind"] == "check" else "nothing found")
            wb.save(path)
            out = Path(tmp) / "human_FGZ.csv"
            self.assertEqual(inspect_sr.import_form(path, "FGZ", studies, out), [])
            with open(out, encoding="utf-8") as f:
                self.assertEqual(len(list(csv.DictReader(f))), 26 * len(studies))

    def test_a_built_consensus_book_prefills_agreement_and_imports_once_resolved(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("make_xlsx", inspect_sr.FOLDER / "make_xlsx.py")
        make_xlsx = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(make_xlsx)
        study = inspect_sr.trials()[0]
        with tempfile.TemporaryDirectory() as tmp:
            human(tmp, "FGZ", {study: Consensus.FGZ})
            human(tmp, "SF", {study: Consensus.SF})
            path = Path(tmp) / "consensus.xlsx"
            make_xlsx.build_consensus(path, [study], Path(tmp))
            with self.assertRaises(SystemExit) as caught:
                inspect_sr.import_consensus(path, [study], Path(tmp))
            self.assertIn("4.9: no response", str(caught.exception))
            wb = openpyxl.load_workbook(path)
            ws = wb[study]
            top = [r for r in range(1, 12) if ws.cell(r, 1).value == "Item"][0]
            items = [ws.cell(i, 1).value for i in range(top + 1, top + 27)]
            self.assertEqual(ws.cell(top + 1 + items.index("1.1"), 9).value, "No")
            for item, value in (("4.9", ("Yes", "agreed")), ("D4", ("Some concerns", "4.9")),
                                ("Overall", ("Some concerns", "domain 4"))):
                ws.cell(top + 1 + items.index(item), 9, value[0])
                ws.cell(top + 1 + items.index(item), 10, value[1])
            wb.save(path)
            self.assertEqual(inspect_sr.import_consensus(path, [study], Path(tmp)), [])


if __name__ == "__main__":
    unittest.main()
