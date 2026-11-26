import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import fulltext  # noqa: E402


class Names(unittest.TestCase):
    def test_slashes_and_punctuation_become_underscores(self):
        self.assertEqual(fulltext.safe_name("ICCTRI/2025/04/085595"), "ICCTRI_2025_04_085595")
        self.assertEqual(fulltext.safe_name("PM21846380"), "PM21846380")


class Registrations(unittest.TestCase):
    def test_json_is_flattened_to_path_value_lines(self):
        obj = {"a": {"b": [{"c": "x"}, {"c": 2}]}, "d": True, "e": None}
        self.assertEqual(fulltext.flatten_json(obj), ["a.b[0].c: x", "a.b[1].c: 2", "d: True"])

    def test_markup_keeps_text_and_drops_scripts(self):
        raw = "<html><head><style>p{}</style><script>var x=1;</script></head>" \
              "<body><p>Primary   outcome</p><p>Intubation success</p></body></html>"
        text = fulltext.markup_text(raw)
        self.assertIn("Primary outcome\nIntubation success", text)
        self.assertNotIn("var x", text)
        self.assertNotIn("p{}", text)


class Pages(unittest.TestCase):
    def test_render_and_split_round_trip(self):
        pages = ["first page\ntext", "second page"]
        text = fulltext.render(pages)
        self.assertTrue(text.startswith("=== Page 1 ==="))
        self.assertIn("=== Page 2 ===", text)
        self.assertEqual(fulltext.split_pages(text), pages)

    def test_pdf_pages_split_on_form_feeds(self):
        def run(cmd, **kwargs):
            self.assertEqual(cmd[0], "pdftotext")
            return subprocess.CompletedProcess(cmd, 0, stdout=b"a\fb\f", stderr=b"")
        self.assertEqual(fulltext.pdf_pages("x.pdf", run=run), ["a", "b"])

    def test_pdf_pages_use_reading_order_not_layout(self):
        seen = []

        def run(cmd, **kwargs):
            seen.append(cmd)
            return subprocess.CompletedProcess(cmd, 0, stdout=b"a\f", stderr=b"")
        fulltext.pdf_pages("x.pdf", run=run)
        self.assertNotIn("-layout", seen[0], "layout mode interleaves two-column text and breaks quotes")

    def test_registration_is_one_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "NCT1_ctgov.json"
            path.write_text(json.dumps({"protocolSection": {"briefTitle": "Roc vs sux"}}), encoding="utf-8")
            self.assertEqual(fulltext.report_pages(path), ["protocolSection.briefTitle: Roc vs sux"])

    def test_plain_text_report_is_one_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "column.txt"
            path.write_text("Title line\n\nBody text.\n", encoding="utf-8")
            self.assertEqual(fulltext.report_pages(path), ["Title line\n\nBody text."])


class Checks(unittest.TestCase):
    TITLE = "Succinylcholine versus rocuronium for rapid sequence intubation in intensive care"

    def test_no_text(self):
        self.assertEqual(fulltext.checks(["", "  "], self.TITLE, "article"), ["no text"])

    def test_low_text_per_page(self):
        problems = fulltext.checks(["succinylcholine versus rocuronium rapid sequence intubation intensive"],
                                   self.TITLE, "article")
        self.assertEqual(len(problems), 1)
        self.assertTrue(problems[0].startswith("low text"))

    def test_title_found_on_first_pages(self):
        page = "Succinylcholine versus rocuronium for rapid sequence intubation in intensive care. " + "x " * 600
        self.assertEqual(fulltext.checks([page], self.TITLE, "article"), [])

    def test_title_missing(self):
        page = "Сукцинилхолин и рокуроний " + "y " * 600
        self.assertEqual(fulltext.checks([page], self.TITLE, "article"), ["title not found on pages 1-2"])

    def test_registrations_skip_the_low_text_rule(self):
        self.assertEqual(fulltext.checks(["succinylcholine versus rocuronium rapid sequence intubation intensive"],
                                         self.TITLE, "registration"), [])


class Build(unittest.TestCase):
    def test_rows_without_a_held_file_are_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            papers, out = Path(tmp) / "papers", Path(tmp) / "text"
            (papers / "registrations").mkdir(parents=True)
            (papers / "registrations" / "NCT1_ctgov.json").write_text(json.dumps({"t": "Rocuronium trial"}),
                                                                      encoding="utf-8")
            rows = [{"record_id": "EMNCT1", "kind": "registration", "title": "Rocuronium trial",
                     "file": "registrations/NCT1_ctgov.json", "status": "held (Claude)"},
                    {"record_id": "EM2", "kind": "conference_abstract", "title": "x", "file": "", "status": "traced"},
                    {"record_id": "PM3", "kind": "article", "title": "y", "file": "tryba1994.pdf",
                     "status": "interlibrary loan requested"}]
            manifest = fulltext.build(rows, papers, out)
            self.assertEqual([m["record_id"] for m in manifest], ["EMNCT1"])
            self.assertEqual(manifest[0]["pages"], 1)
            self.assertTrue((out / "EMNCT1.txt").read_text(encoding="utf-8").startswith("=== Page 1 ==="))


if __name__ == "__main__":
    unittest.main()
