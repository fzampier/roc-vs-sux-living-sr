import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import inspect_support  # noqa: E402

MEDLINE = """PMID- 21846380
TI  - Succinylcholine versus rocuronium for rapid sequence intubation in intensive care:
      a prospective, randomized controlled trial.
CIN - Crit Care. 2011 Dec 7;15(6):444. doi: 10.1186/cc10560. PMID: 22196004
EIN - Crit Care. 2012;16(1):401.
      PMID: 22222222
SO  - Crit Care. 2011;15(4):R199.
"""

CTGOV = {"protocolSection": {
    "identificationModule": {"nctId": "NCT00355368"},
    "statusModule": {"overallStatus": "COMPLETED", "studyFirstSubmitDate": "2006-07-18",
                     "startDateStruct": {"date": "2006-07"}, "completionDateStruct": {"date": "2010-08"}},
    "designModule": {"enrollmentInfo": {"count": 401, "type": "ACTUAL"}, "designInfo": {"allocation": "RANDOMIZED"}},
    "outcomesModule": {"primaryOutcomes": [{"measure": "Oxygen desaturation", "timeFrame": "During intubation"}]},
    "armsInterventionsModule": {"armGroups": [{"label": "Rocuronium"}, {"label": "Succinylcholine"}]}},
    "hasResults": False}

ISRCTN = """<allTrials totalCount="1" xmlns="http://www.67bricks.com/isrctn"><fullTrial><trial>
<isrctn dateAssigned="2015-12-04T14:02:47.642Z">11777647</isrctn>
<trialDescription><primaryOutcomes/>
<primaryOutcome>Quality of vocal cords visualisation 60 seconds after relaxant.</primaryOutcome></trialDescription>
<trialDesign><studyDesign>Single-centre randomised parallel trial interventional study</studyDesign>
<secondaryStudyDesign>Randomised parallel trial</secondaryStudyDesign>
<overallEndDate>2016-06-30T00:00:00.000Z</overallEndDate></trialDesign>
<participants><targetEnrolment>60</targetEnrolment><totalFinalEnrolment/>
<recruitmentStart>2013-12-01T00:00:00.000Z</recruitmentStart><recruitmentEnd>2016-06-30T00:00:00.000Z</recruitmentEnd>
<recruitmentStatusOverride/></participants>
<interventions><intervention><description>succinylcholine (1,5 mg/kg) and rocuronium (1,2 mg/kg).</description>
<drugNames>Rocuronium, succinylcholine</drugNames></intervention></interventions>
<results><basicReport/></results>
</trial></fullTrial></allTrials>"""


class Identifiers(unittest.TestCase):
    def test_registry_numbers_are_found_once_each(self):
        text = ("Registered at ClinicalTrials.gov (NCT00355368) and NCT 00355368 again; ISRCTN 11777647; "
                "CTRI/2025/04/085595; EudraCT 2020-005384-31; ChiCTR2000029542; ACTRN12615000123456.")
        self.assertEqual(inspect_support.trial_ids(text),
                         ["NCT00355368", "ISRCTN11777647", "CTRI/2025/04/085595", "2020-005384-31",
                          "ChiCTR2000029542", "ACTRN12615000123456"])


class Notices(unittest.TestCase):
    def test_medline_comment_and_erratum_fields(self):
        self.assertEqual(inspect_support.pubmed_notices(MEDLINE),
                         [("comment in", "Crit Care. 2011 Dec 7;15(6):444. doi: 10.1186/cc10560. PMID: 22196004"),
                          ("erratum in", "Crit Care. 2012;16(1):401. PMID: 22222222")])

    def test_crossref_retraction_for_this_doi(self):
        def get(url):
            self.assertIn("filter=updates:10.1/abc", url)
            return {"message": {"items": [{"DOI": "10.1/notice", "update-to": [
                {"DOI": "10.1/ABC", "type": "retraction", "updated": {"date-parts": [[2024, 5, 2]]}},
                {"DOI": "10.1/other", "type": "correction", "updated": {"date-parts": [[2024, 1, 1]]}}]}]}}
        self.assertEqual(inspect_support.crossref_updates("10.1/abc", get=get),
                         [{"type": "retraction", "notice_doi": "10.1/notice", "date": "2024-05-02"}])


class Retries(unittest.TestCase):
    def test_a_rate_limited_request_is_retried(self):
        import io
        import urllib.error
        calls, waits = [], []

        class Response(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

        def open_url(request, timeout):
            calls.append(request.full_url)
            if len(calls) == 1:
                raise urllib.error.HTTPError(request.full_url, 429, "Too Many Requests", {"Retry-After": "2"}, None)
            return Response(b'{"message": {"items": []}}')
        self.assertEqual(inspect_support._get_json("https://x/y", open_url=open_url, sleep=waits.append),
                         {"message": {"items": []}})
        self.assertEqual((len(calls), waits), (2, [2.0]))


class Registrations(unittest.TestCase):
    def test_ctgov_fields(self):
        fields = inspect_support.ctgov_fields(CTGOV)
        self.assertEqual(fields["registered"], "2006-07-18")
        self.assertEqual(fields["start"], "2006-07")
        self.assertEqual(fields["enrolment"], "401 (ACTUAL)")
        self.assertEqual(fields["primary outcomes"], "Oxygen desaturation (During intubation)")
        self.assertEqual(fields["arms"], "Rocuronium; Succinylcholine")

    def test_isrctn_fields(self):
        fields = inspect_support.isrctn_fields(ISRCTN)
        self.assertEqual(fields["registered"], "2015-12-04 (date ISRCTN assigned)")
        self.assertEqual(fields["start"], "2013-12-01")
        self.assertEqual(fields["completion"], "2016-06-30")
        self.assertEqual(fields["status"], "")
        self.assertEqual(fields["allocation"], "Randomised parallel trial")
        self.assertEqual(fields["enrolment"], "60 (target)")
        self.assertEqual(fields["primary outcomes"], "Quality of vocal cords visualisation 60 seconds after relaxant.")
        self.assertEqual(fields["interventions"], "Rocuronium, succinylcholine: succinylcholine (1,5 mg/kg) and "
                                                  "rocuronium (1,2 mg/kg).")
        self.assertEqual(fields["results posted"], "no")

    def test_held_isrctn_record_is_parsed_in_the_support_file(self):
        rows = [{"record_id": "EM1", "kind": "article", "study_group": "s", "status": "held", "pmid": "", "doi": "",
                 "first_author": "A", "year": "2019", "title": "T", "file": "a.pdf"},
                {"record_id": "IC1", "kind": "registration", "study_group": "s", "status": "held", "pmid": "",
                 "doi": "", "first_author": "", "year": "2015", "title": "R",
                 "file": "registrations/ISRCTN11777647_isrctn.xml"}]
        original = inspect_support.fulltext.read_text, inspect_support.read_registration
        inspect_support.fulltext.read_text = lambda rid: "ISRCTN11777647"
        inspect_support.read_registration = lambda path: ISRCTN
        try:
            text = inspect_support.build("s", rows, medline=lambda pmids: "", crossref=lambda url: {})
        finally:
            inspect_support.fulltext.read_text, inspect_support.read_registration = original
        self.assertIn("### ISRCTN11777647 (held)", text)
        self.assertIn("| start | 2013-12-01 | |", text)
        self.assertNotIn("(see the file)", text)


class Markdown(unittest.TestCase):
    def test_every_section_and_the_no_judgement_line(self):
        reports = [{"record_id": "PM21846380", "first_author": "Marsch", "year": "2011", "pmid": "21846380",
                    "doi": "10.1186/cc10363", "title": "Succinylcholine versus rocuronium", "kind": "article"}]
        text = inspect_support.support_markdown(
            "marsch2011", reports, {"PM21846380": []}, {"PM21846380": []},
            {"NCT00355368": inspect_support.ctgov_fields(CTGOV)}, ["NCT00355368"])
        for heading in ("## Reports", "## Post-publication notices", "## Registration",
                        "## Recomputed statistics", "## Integer-data consistency (GRIM and GRIMMER)",
                        "Oxygen desaturation"):
            self.assertIn(heading, text)
        self.assertIn("None found", text)
        self.assertIn("makes no INSPECT-SR judgement", text)



class NoticesByPmid(unittest.TestCase):
    def test_split_per_record(self):
        text = "PMID- 1\nEIN - Erratum one\n\nPMID- 2\nTI  - no notices\n"
        out = inspect_support.notices_by_pmid(["1", "2"], medline=lambda pmids: text)
        self.assertEqual(out, {"1": [("erratum in", "Erratum one")], "2": []})


if __name__ == "__main__":
    unittest.main()
