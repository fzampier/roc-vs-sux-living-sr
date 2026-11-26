import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import registries  # noqa: E402


def study(nct, brief="Rocuronium vs succinylcholine for RSI", summary="A trial.", detail="", submitted="2012-03-04"):
    description = {"briefSummary": summary}
    if detail:
        description["detailedDescription"] = detail
    return {"protocolSection": {"identificationModule": {"nctId": nct, "briefTitle": brief, "officialTitle": "Official"},
                                "descriptionModule": description,
                                "statusModule": {"studyFirstSubmitDate": submitted}}}


class CtgovRecord(unittest.TestCase):
    def test_matches_the_embase_layout_of_registry_records(self):
        row = registries.ctgov_record(study("NCT01474252", summary="Short.", detail="Longer."))
        self.assertEqual(row["record_id"], "CTNCT01474252")
        self.assertEqual((row["title"], row["other_titles"], row["year"]), ("Rocuronium vs succinylcholine for RSI", "", "2012"))
        self.assertEqual((row["journal"], row["pub_type"]), ("clinicaltrials.gov", "Clinical Trial"))
        self.assertEqual(row["abstract"], "Brief Summary, Short. Detailed Description, Longer.")
        self.assertEqual(row["source_ids"], "ctgov:NCT01474252")
        self.assertEqual(list(row), registries.RECORD_FIELDS)

    def test_no_detailed_description(self):
        self.assertEqual(registries.ctgov_record(study("NCT1", summary="Only this."))["abstract"], "Brief Summary, Only this.")


class NewRecords(unittest.TestCase):
    def test_registrations_already_in_the_records_are_skipped(self):
        existing = [{"record_id": "EMNCT00000001", "embase_an": "NCT00000001"}, {"record_id": "PM1", "embase_an": ""}]
        new, overlap = registries.new_records([study("NCT00000001"), study("NCT00000002")], existing)
        self.assertEqual([r["record_id"] for r in new], ["CTNCT00000002"])
        self.assertEqual(overlap, ["NCT00000001"])


def ictrp(trial_id, title="Rocuronium vs succinylcholine in the ED", secondary="", register="ChiCTR", **extra):
    row = {"TrialID": trial_id, "Public title": title, "Scientific title": title, "Date registration": "20/09/2026",
           "Source Register": register, "Study type": "Interventional", "Study design": "Randomized parallel",
           "Phase": "4", "Countries": "China", "Condition": "Emergency intubation",
           "Intervention": "Rocuronium:1.2 mg/kg;Succinylcholine:1.5 mg/kg;", "Inclusion agemin": "18",
           "Inclusion agemax": "", "Inclusion Criteria": "Adults;<br>Emergency RSI", "Exclusion Criteria": "",
           "Primary outcome": "First-pass success;", "Secondary outcome": "", "Target size": "200",
           "Recruitment Status": "Recruiting", "Secondary ID": secondary}
    row.update(extra)
    return row


class IctrpRecord(unittest.TestCase):
    def test_fields_become_a_labelled_abstract(self):
        row = registries.ictrp_record(ictrp("ChiCTR2600000001", **{"Scientific title": "A randomised trial"}))
        self.assertEqual(row["record_id"], "ICChiCTR2600000001")
        self.assertEqual((row["title"], row["other_titles"], row["year"]),
                         ("Rocuronium vs succinylcholine in the ED", "A randomised trial", "2026"))
        self.assertEqual((row["journal"], row["pub_type"]), ("WHO ICTRP: ChiCTR", "Trial registration"))
        self.assertTrue(row["abstract"].startswith("Study type: Interventional. Study design: Randomized parallel."))
        self.assertIn("Intervention: Rocuronium:1.2 mg/kg;Succinylcholine:1.5 mg/kg;", row["abstract"])
        self.assertIn("Inclusion criteria: Adults; Emergency RSI.", row["abstract"])
        self.assertIn("Ages: 18 to (not stated).", row["abstract"])
        self.assertNotIn("Exclusion criteria", row["abstract"])  # empty fields are left out
        self.assertEqual(row["source_ids"], "ictrp:ChiCTR2600000001")
        self.assertEqual(list(row), registries.RECORD_FIELDS)

    def test_html_entities_are_decoded(self):
        row = registries.ictrp_record(ictrp("CTRI/2009/091/000002", **{"Inclusion Criteria": "ASA 1 &amp; 2"}))
        self.assertIn("Inclusion criteria: ASA 1 & 2.", row["abstract"])

    def test_same_scientific_title_is_not_repeated(self):
        self.assertEqual(registries.ictrp_record(ictrp("ChiCTR2600000001"))["other_titles"], "")


class IctrpNewRecords(unittest.TestCase):
    def test_registrations_already_held_are_skipped(self):
        rows = [ictrp("NCT00000001"), ictrp("ISRCTN12345678", secondary="NCT00000002"), ictrp("ChiCTR2600000003")]
        new, skipped = registries.ictrp_new_records(rows, held={"NCT00000001", "NCT00000002"})
        self.assertEqual([r["record_id"] for r in new], ["ICChiCTR2600000003"])
        self.assertEqual(sorted(s["TrialID"] for s in skipped), ["ISRCTN12345678", "NCT00000001"])

    def test_eu_country_copies_and_cross_registrations_collapse_to_one_record(self):
        rows = [ictrp("EUCTR2015-001668-21-FR", register="EU Clinical Trials Register"),
                ictrp("EUCTR2015-001668-21-DE", register="EU Clinical Trials Register"),
                ictrp("CTIS2025-521946-82-00", secondary="2015-001668-21", register="Clinical Trials Information System"),
                ictrp("ACTRN12620000001234")]
        new, skipped = registries.ictrp_new_records(rows, held=set())
        self.assertEqual(sorted(r["record_id"] for r in new), ["ICACTRN12620000001234", "ICCTIS2025-521946-82-00"])
        self.assertEqual(len(skipped), 2)
        self.assertTrue(all(s["reason"].startswith("same trial as") for s in skipped))

    def test_identifiers(self):
        self.assertEqual(registries.registry_ids("EUCTR2015-001668-21-FR", "NCT01234567; 2025-521405-40-01; ISRCTN12345678"),
                         {"EUDRACT:2015-001668-21", "NCT01234567", "EUCT:2025-521405-40-01", "ISRCTN12345678"})


if __name__ == "__main__":
    unittest.main()
