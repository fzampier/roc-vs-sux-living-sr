import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import extract_docs  # noqa: E402

FT = [
    {"record_id": "PM1", "study_group": "trial", "final": "include", "stratum": "rct", "emergency_surgery": "no"},
    {"record_id": "NCT1", "study_group": "trial", "final": "collated", "stratum": "rct", "emergency_surgery": ""},
    {"record_id": "PM2", "study_group": "bad", "final": "include", "stratum": "rct", "emergency_surgery": "no"},
    {"record_id": "PM3", "study_group": "cohort", "final": "include", "stratum": "nrs", "emergency_surgery": "no"},
    {"record_id": "PM4", "study_group": "gone", "final": "exclude", "stratum": "nrs", "emergency_surgery": ""},
]


class Set(unittest.TestCase):
    def test_excluded_rcts_from_consensus_and_rule(self):
        judgements = [{"study": "bad", "kind": "overall", "response": "Serious concerns"},
                      {"study": "trial", "kind": "overall", "response": "Some concerns"},
                      {"study": "bad", "kind": "check", "response": "Serious concerns"}]
        rule = [{"study_group": "ruled", "outcome": "serious concerns"},
                {"study_group": "trial", "outcome": "assessed with the forms"}]
        self.assertEqual(extract_docs.excluded_rcts(judgements, rule), {"bad", "ruled"})

    def test_extraction_studies(self):
        out = extract_docs.extraction_studies(FT, {"bad"})
        self.assertEqual(list(out), ["trial", "cohort"])
        self.assertEqual(out["trial"], {"stratum": "rct", "emergency_surgery": "no", "reports": ["PM1", "NCT1"]})

    def test_gate_draw_takes_every_rct_and_k_nrs(self):
        studies = {s: {"stratum": "nrs"} for s in "fedcba"}
        studies.update({"t2": {"stratum": "rct"}, "t1": {"stratum": "rct"}})
        first = extract_docs.gate_draw(studies, seed=1, k=2)
        self.assertEqual(first[:2], ["t1", "t2"])
        self.assertEqual(len(first), 4)
        self.assertEqual(first, extract_docs.gate_draw(dict(reversed(list(studies.items()))), seed=1, k=2))


class Documents(unittest.TestCase):
    def test_reports_then_registrations_then_supplements(self):
        retrieval = [{"record_id": "NCT1", "kind": "registration", "file": "registrations/NCT1_ctgov.json"},
                     {"record_id": "PM1", "kind": "article", "file": "a.pdf"}]
        supps = [{"study_group": "trial", "file": "a_supp.docx", "kind": "supplement", "use": "extraction"},
                 {"study_group": "trial", "file": "a_sap.pdf", "kind": "sap", "use": "rob"},
                 {"study_group": "other", "file": "x.pdf", "kind": "supplement", "use": "extraction"}]
        info = {"reports": ["NCT1", "PM1"]}
        docs = extract_docs.study_documents("trial", info, retrieval, supps)
        self.assertEqual([(d["label"], d["file"]) for d in docs],
                         [("D1", "a.pdf"), ("D2", "registrations/NCT1_ctgov.json"), ("D3", "a_supp.docx"),
                          ("R1", "a_sap.pdf")])

    def test_word_files_through_textutil(self):
        calls = []

        def run(cmd, **kw):
            calls.append(cmd)
            return subprocess.CompletedProcess(cmd, 0, stdout="Table S1\nrocuronium 10\n")
        self.assertEqual(extract_docs.document_pages(Path("s.docx"), run=run), ["Table S1\nrocuronium 10"])
        self.assertEqual(calls[0][:4], ["textutil", "-convert", "txt", "-stdout"])

    def test_render_pages_once(self):
        calls = []

        def run(cmd, **kw):
            calls.append(cmd)
            for n in (1, 2):
                Path(cmd[-1] + "-%d.png" % n).write_bytes(b"png")
            return subprocess.CompletedProcess(cmd, 0)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "a"
            first = extract_docs.render_pages(Path("a.pdf"), out, run=run)
            again = extract_docs.render_pages(Path("a.pdf"), out, run=run)
        self.assertEqual([p.name for p in first], ["p-1.png", "p-2.png"])
        self.assertEqual(len(calls), 1)
        self.assertEqual([p.name for p in again], ["p-1.png", "p-2.png"])
        self.assertEqual(calls[0][:4], ["pdftoppm", "-r", "150", "-png"])


class Notices(unittest.TestCase):
    def test_table_lists_every_article_with_its_notices(self):
        studies = {"trial": {"stratum": "rct", "reports": ["PM1", "NCT1"]}}
        retrieval = [{"record_id": "PM1", "kind": "article", "study_group": "trial", "pmid": "111",
                      "doi": "10.1/x"},
                     {"record_id": "NCT1", "kind": "registration", "study_group": "trial", "pmid": "", "doi": ""}]
        medline = lambda pmids: "PMID- 111\nEIN - Ann Emerg Med. 2020;1:2. PMID: 999\n"  # noqa: E731
        crossref = lambda url: {"message": {"items": []}}  # noqa: E731
        text = extract_docs.notices_markdown(studies, retrieval, medline=medline, crossref=crossref,
                                             today="2026-10-11")
        self.assertIn("| trial | PM1 | 111 | 10.1/x | erratum in: Ann Emerg Med. 2020;1:2. PMID: 999 | none |", text)
        self.assertNotIn("NCT1", text)
