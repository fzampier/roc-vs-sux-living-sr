import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import rob_algorithms as alg  # noqa: E402

LOW_EXCEPT = "Low except for uncontrolled confounding"


def rob2(domain, **answers):
    return alg.rob2_domain(domain, {k[1:].replace("_", "."): v for k, v in answers.items()})


def robins(domain, **answers):
    return alg.robins_domain(domain, {k[1:].replace("_", "."): v for k, v in answers.items()})


# Keyword arguments name items as q<domain>_<n>: q2_3 is item 2.3.


class Rob2Domain1(unittest.TestCase):
    def test_low(self):
        """RoB 2 guidance Figure 1, p.20: 1.2 Y/PY, 1.1 Y/PY/NI, 1.3 N/PN/NI -> Low."""
        self.assertEqual(rob2("1", q1_1="Y", q1_2="PY", q1_3="N"), "Low")
        self.assertEqual(rob2("1", q1_1="NI", q1_2="Y", q1_3="NI"), "Low")

    def test_high(self):
        """Figure 1, p.20: 1.2 N/PN -> High (1.1 and 1.3 not asked); 1.2 NI with 1.3 Y/PY -> High."""
        self.assertEqual(rob2("1", q1_2="N"), "High")
        self.assertEqual(rob2("1", q1_1="Y", q1_2="NI", q1_3="PY"), "High")

    def test_some_concerns(self):
        """Figure 1, p.20: 1.2 Y/PY with 1.1 N/PN -> Some concerns (1.3 not asked); 1.2 Y/PY, 1.1 Y, 1.3 Y/PY ->
        Some concerns; 1.2 NI with 1.3 N/PN/NI -> Some concerns."""
        self.assertEqual(rob2("1", q1_1="PN", q1_2="Y"), "Some concerns")
        self.assertEqual(rob2("1", q1_1="Y", q1_2="Y", q1_3="Y"), "Some concerns")
        self.assertEqual(rob2("1", q1_1="Y", q1_2="NI", q1_3="NI"), "Some concerns")


class Rob2Domain2(unittest.TestCase):
    def test_low(self):
        """RoB 2 guidance Figure 2, p.33: 2.1 and 2.2 both N/PN (part 1 Low) and 2.6 Y/PY (part 2 Low) -> Low;
        2.3 N/PN also gives part 1 Low."""
        self.assertEqual(rob2("2", q2_1="N", q2_2="PN", q2_6="Y"), "Low")
        self.assertEqual(rob2("2", q2_1="Y", q2_2="Y", q2_3="PN", q2_6="PY"), "Low")

    def test_high(self):
        """Figure 2, p.33: 2.3 Y/PY, 2.4 Y/PY/NI, 2.5 N/PN/NI -> High in part 1; 2.6 N/PN/NI with 2.7 Y/PY/NI ->
        High in part 2; High in either part -> High."""
        self.assertEqual(rob2("2", q2_1="Y", q2_2="N", q2_3="Y", q2_4="NI", q2_5="N", q2_6="Y"), "High")
        self.assertEqual(rob2("2", q2_1="N", q2_2="N", q2_6="NI", q2_7="NI"), "High")

    def test_some_concerns(self):
        """Figure 2, p.33: 2.3 NI -> Some concerns; 2.4 N/PN -> Some concerns; 2.5 Y/PY -> Some concerns; 2.7 N/PN
        -> Some concerns in part 2."""
        self.assertEqual(rob2("2", q2_1="NI", q2_2="N", q2_3="NI", q2_6="Y"), "Some concerns")
        self.assertEqual(rob2("2", q2_1="Y", q2_2="Y", q2_3="Y", q2_4="PN", q2_6="Y"), "Some concerns")
        self.assertEqual(rob2("2", q2_1="Y", q2_2="Y", q2_3="Y", q2_4="Y", q2_5="PY", q2_6="Y"), "Some concerns")
        self.assertEqual(rob2("2", q2_1="N", q2_2="N", q2_6="N", q2_7="PN"), "Some concerns")


class Rob2Domain3(unittest.TestCase):
    def test_low(self):
        """RoB 2 guidance Figure 4, p.48: 3.1 Y/PY -> Low; 3.2 Y/PY -> Low; 3.3 N/PN -> Low."""
        self.assertEqual(rob2("3", q3_1="PY"), "Low")
        self.assertEqual(rob2("3", q3_1="NI", q3_2="Y"), "Low")
        self.assertEqual(rob2("3", q3_1="N", q3_2="N", q3_3="PN"), "Low")

    def test_high(self):
        """Figure 4, p.48: 3.1 N/PN/NI, 3.2 N/PN, 3.3 Y/PY/NI, 3.4 Y/PY/NI -> High."""
        self.assertEqual(rob2("3", q3_1="N", q3_2="N", q3_3="PY", q3_4="NI"), "High")

    def test_some_concerns(self):
        """Figure 4, p.48: 3.1 N/PN/NI, 3.2 N/PN, 3.3 Y/PY/NI, 3.4 N/PN -> Some concerns."""
        self.assertEqual(rob2("3", q3_1="NI", q3_2="PN", q3_3="Y", q3_4="N"), "Some concerns")

    def test_no_information_is_not_an_answer_to_3_2(self):
        """Figure 4, p.48 and the cribsheet: 3.2 is answered Y/PY/PN/N only."""
        with self.assertRaisesRegex(ValueError, r"RoB 2 domain 3, item 3\.2"):
            rob2("3", q3_1="N", q3_2="NI")


class Rob2Domain4(unittest.TestCase):
    def test_low(self):
        """RoB 2 guidance Figure 5, p.57: 4.1 N/PN/NI, 4.2 N/PN, 4.3 N/PN -> Low; 4.3 Y/PY/NI with 4.4 N/PN ->
        Low."""
        self.assertEqual(rob2("4", q4_1="N", q4_2="N", q4_3="N"), "Low")
        self.assertEqual(rob2("4", q4_1="NI", q4_2="PN", q4_3="Y", q4_4="PN"), "Low")

    def test_high(self):
        """Figure 5, p.57: 4.1 Y/PY -> High (4.2 not asked); 4.2 Y/PY -> High; 4.5 Y/PY/NI -> High."""
        self.assertEqual(rob2("4", q4_1="PY"), "High")
        self.assertEqual(rob2("4", q4_1="N", q4_2="Y"), "High")
        self.assertEqual(rob2("4", q4_1="N", q4_2="NI", q4_3="Y", q4_4="Y", q4_5="NI"), "High")

    def test_some_concerns(self):
        """Figure 5, p.57: 4.2 NI with 4.3 N/PN -> Some concerns; 4.2 N/PN, 4.3-4.4 Y/PY/NI, 4.5 N/PN -> Some
        concerns."""
        self.assertEqual(rob2("4", q4_1="N", q4_2="NI", q4_3="N"), "Some concerns")
        self.assertEqual(rob2("4", q4_1="N", q4_2="N", q4_3="Y", q4_4="NI", q4_5="PN"), "Some concerns")


class Rob2Domain5(unittest.TestCase):
    def test_low(self):
        """RoB 2 guidance Figure 7, p.67: 5.2 and 5.3 both N/PN, then 5.1 Y/PY -> Low."""
        self.assertEqual(rob2("5", q5_1="Y", q5_2="N", q5_3="PN"), "Low")

    def test_high(self):
        """Figure 7, p.67: either 5.2 or 5.3 Y/PY -> High (5.1 not asked)."""
        self.assertEqual(rob2("5", q5_2="N", q5_3="PY"), "High")
        self.assertEqual(rob2("5", q5_2="Y", q5_3="NI"), "High")

    def test_some_concerns(self):
        """Figure 7, p.67: at least one NI but neither Y/PY -> Some concerns (5.1 not asked); both N/PN with 5.1
        N/PN/NI -> Some concerns."""
        self.assertEqual(rob2("5", q5_2="NI", q5_3="N"), "Some concerns")
        self.assertEqual(rob2("5", q5_1="NI", q5_2="N", q5_3="N"), "Some concerns")


class Rob2Overall(unittest.TestCase):
    def test_worst_domain(self):
        """RoB 2 guidance Table 1, p.4: Low only if every domain is Low; Some concerns if any domain has some
        concerns and none is High; High if any domain is High."""
        low = {d: "Low" for d in "12345"}
        self.assertEqual(alg.rob2_overall(low), "Low")
        self.assertEqual(alg.rob2_overall(dict(low, **{"3": "Some concerns"})), "Some concerns")
        self.assertEqual(alg.rob2_overall(dict(low, **{"2": "Some concerns", "5": "High"})), "High")

    def test_several_some_concerns_are_not_escalated(self):
        """Table 1, p.4: High for some concerns in multiple domains is a judgement, so the code leaves it."""
        domains = {d: "Some concerns" for d in "12345"}
        self.assertEqual(alg.rob2_overall(domains), "Some concerns")

    def test_missing_domain_raises(self):
        with self.assertRaisesRegex(ValueError, "domain 4"):
            alg.rob2_overall({"1": "Low", "2": "Low", "3": "Low", "5": "Low"})


class RobinsTriage(unittest.TestCase):
    def test_b2_yes_is_critical(self):
        """ROBINS-I V2 guidance part B, p.9: B1 N/PN, then B2 Y/PY -> Critical."""
        self.assertEqual(alg.robins_triage({"B1": "N", "B2": "PY", "B3": "N"}), "Critical")

    def test_b3_yes_is_critical(self):
        """Part B, p.9: B3 Y/PY -> Critical, whatever B1."""
        self.assertEqual(alg.robins_triage({"B1": "Y", "B3": "PY"}), "Critical")
        self.assertEqual(alg.robins_triage({"B1": "PN", "B2": "N", "B3": "Y"}), "Critical")

    def test_b1_yes_and_b3_no_proceeds(self):
        """Part B, p.9: B1 Y/PY (B2 not asked) and B3 N/PN -> proceed (None); a stray B2 Y is ignored."""
        self.assertIsNone(alg.robins_triage({"B1": "Y", "B3": "PN"}))
        self.assertIsNone(alg.robins_triage({"B1": "PY", "B2": "Y", "B3": "N"}))
        self.assertIsNone(alg.robins_triage({"B1": "N", "B2": "PN", "B3": "N"}))

    def test_triage_needs_b2_after_b1_no_and_always_b3(self):
        with self.assertRaisesRegex(ValueError, r"ROBINS-I V2 domain B \(triage\), item B2"):
            alg.robins_triage({"B1": "N", "B3": "N"})
        with self.assertRaisesRegex(ValueError, "item B3"):
            alg.robins_triage({"B1": "N", "B2": "Y"})
        with self.assertRaisesRegex(ValueError, "item B2"):
            alg.robins_triage({"B1": "N", "B2": "NA", "B3": "N"})


class RobinsDomain1(unittest.TestCase):
    def test_low_except_for_uncontrolled_confounding(self):
        """ROBINS-I V2 guidance Domain 1 Variant A flowchart, p.20: 1.1 Y/PY, 1.3 N/PN/NI, 1.2 Y/PY, 1.4 N/PN ->
        Low risk of bias except for concerns about uncontrolled confounding."""
        self.assertEqual(robins("1", q1_1="Y", q1_3="N", q1_2="PY", q1_4="N"), LOW_EXCEPT)
        self.assertEqual(robins("1", q1_1="PY", q1_3="NI", q1_2="Y", q1_4="PN"), LOW_EXCEPT)

    def test_critical(self):
        """p.20: 1.1 SN/NI with 1.4 Y/PY -> Critical; 1.3 Y/PY with 1.4 Y/PY -> Critical; 1.3 Y/PY, 1.4 N/PN, 1.2
        SN/WN/NI -> Critical."""
        self.assertEqual(robins("1", q1_1="SN", q1_4="Y"), "Critical")
        self.assertEqual(robins("1", q1_1="WN", q1_3="PY", q1_4="PY"), "Critical")
        self.assertEqual(robins("1", q1_1="Y", q1_3="Y", q1_4="N", q1_2="WN"), "Critical")

    def test_moderate_and_serious(self):
        """p.20: 1.1 Y/PY, 1.2 WN, 1.4 N/PN -> Moderate; 1.1 WN, 1.2 Y/PY/WN, 1.4 N/PN -> Moderate; 1.1 SN/NI with
        1.4 N/PN -> Serious; 1.2 SN/NI -> Serious; 1.3 Y/PY, 1.4 N/PN, 1.2 Y/PY -> Serious."""
        self.assertEqual(robins("1", q1_1="Y", q1_3="N", q1_2="WN", q1_4="N"), "Moderate")
        self.assertEqual(robins("1", q1_1="WN", q1_3="PN", q1_2="Y", q1_4="PN"), "Moderate")
        self.assertEqual(robins("1", q1_1="WN", q1_3="NI", q1_2="WN", q1_4="N"), "Moderate")
        self.assertEqual(robins("1", q1_1="NI", q1_4="N"), "Serious")
        self.assertEqual(robins("1", q1_1="Y", q1_3="N", q1_2="SN"), "Serious")
        self.assertEqual(robins("1", q1_1="Y", q1_3="Y", q1_4="N", q1_2="PY"), "Serious")
        self.assertEqual(robins("1", q1_1="Y", q1_3="N", q1_2="Y", q1_4="Y"), "Serious")


class RobinsDomain2(unittest.TestCase):
    def test_low(self):
        """ROBINS-I V2 guidance flowchart p.28: 2.1 Y/PY (or 2.2 Y/PY, or 2.3 SY), 2.4 N/PN, 2.5 N/PN -> Low."""
        self.assertEqual(robins("2", q2_1="Y", q2_4="N", q2_5="PN"), "Low")
        self.assertEqual(robins("2", q2_1="N", q2_2="PY", q2_4="PN", q2_5="N"), "Low")
        self.assertEqual(robins("2", q2_1="NI", q2_2="N", q2_3="SY", q2_4="N", q2_5="N"), "Low")

    def test_critical(self):
        """p.28: 2.3 N/PN then 2.4 SY/WY/NI -> Critical; 2.3 WY/NI then 2.4 SY -> Critical; 2.5 Y/PY/NI after the
        bottom 2.5 node -> Critical."""
        self.assertEqual(robins("2", q2_1="N", q2_2="N", q2_3="N", q2_4="WY"), "Critical")
        self.assertEqual(robins("2", q2_1="NI", q2_2="PN", q2_3="WY", q2_4="SY"), "Critical")
        self.assertEqual(robins("2", q2_1="N", q2_2="N", q2_3="PN", q2_4="N", q2_5="Y"), "Critical")

    def test_moderate_and_serious(self):
        """p.28: top 2.4 WY/NI then 2.5 N/PN -> Moderate; top 2.4 SY goes to the bottom 2.5 node, so 2.5 N/PN ->
        Serious; top 2.5 Y/PY/NI -> Moderate; middle 2.4 N/PN then 2.5 Y/PY/NI -> Serious."""
        self.assertEqual(robins("2", q2_1="Y", q2_4="WY", q2_5="N"), "Moderate")
        self.assertEqual(robins("2", q2_1="Y", q2_4="SY", q2_5="N"), "Serious")
        self.assertEqual(robins("2", q2_1="Y", q2_4="N", q2_5="NI"), "Moderate")
        self.assertEqual(robins("2", q2_1="N", q2_2="N", q2_3="NI", q2_4="PN", q2_5="PY"), "Serious")

    def test_yes_is_not_an_answer_to_2_4(self):
        """p.28 and p.26: 2.4 is answered SY/WY/PN/N/NI."""
        with self.assertRaisesRegex(ValueError, r"ROBINS-I V2 domain 2, item 2\.4"):
            robins("2", q2_1="Y", q2_4="Y", q2_5="N")


class RobinsDomain3(unittest.TestCase):
    def test_low(self):
        """ROBINS-I V2 guidance flowchart p.32: part A 3.1 Y/PY with 3.2 N/PN/NI (Low) and part B 3.3 N/PN (Low) ->
        all Low -> Low; 3.4 N/PN also gives part B Low."""
        self.assertEqual(robins("3", q3_1="Y", q3_2="N", q3_3="N"), "Low")
        self.assertEqual(robins("3", q3_1="PY", q3_2="NI", q3_3="Y", q3_4="PN"), "Low")

    def test_critical(self):
        """p.32: 3.1 SN (part A Serious), 3.6 N/PN/NI, 3.7 N/PN/NI, 3.8 Y/PY -> Critical."""
        self.assertEqual(robins("3", q3_1="SN", q3_3="N", q3_6="N", q3_7="NI", q3_8="Y"), "Critical")

    def test_moderate_and_serious(self):
        """p.32: 3.1 WN/NI -> Moderate; 3.2 Y/PY -> Moderate; 3.3 NI -> Moderate; 3.5 Y/PY (part B Serious) with
        3.6 Y/PY -> Moderate; 3.7 Y/PY -> Moderate; 3.8 N/PN/NI -> Serious."""
        self.assertEqual(robins("3", q3_1="WN", q3_3="N"), "Moderate")
        self.assertEqual(robins("3", q3_1="Y", q3_2="PY", q3_3="N"), "Moderate")
        self.assertEqual(robins("3", q3_1="Y", q3_2="N", q3_3="NI"), "Moderate")
        self.assertEqual(robins("3", q3_1="Y", q3_2="N", q3_3="Y", q3_4="Y", q3_5="Y", q3_6="PY"), "Moderate")
        self.assertEqual(robins("3", q3_1="SN", q3_3="N", q3_6="NI", q3_7="Y"), "Moderate")
        self.assertEqual(robins("3", q3_1="Y", q3_2="N", q3_3="PY", q3_4="PY", q3_5="PY", q3_6="N", q3_7="N",
                                q3_8="NI"), "Serious")


class RobinsDomain4(unittest.TestCase):
    def test_low(self):
        """ROBINS-I V2 guidance flowchart p.38: 4.1-4.3 all Y/PY -> Low; 4.5 N/PN -> Low; 4.9 or 4.10 Y/PY -> Low;
        top 4.11 Y/PY -> Low."""
        self.assertEqual(robins("4", q4_1="Y", q4_2="PY", q4_3="Y"), "Low")
        self.assertEqual(robins("4", q4_1="Y", q4_2="N", q4_3="Y", q4_4="Y", q4_5="PN"), "Low")
        self.assertEqual(robins("4", q4_1="Y", q4_2="N", q4_3="Y", q4_4="N", q4_7="Y", q4_8="PY", q4_9="Y"), "Low")
        self.assertEqual(robins("4", q4_1="NI", q4_2="Y", q4_3="Y", q4_4="PN", q4_7="PN", q4_10="PY"), "Low")
        self.assertEqual(robins("4", q4_1="Y", q4_2="N", q4_3="Y", q4_4="NI", q4_5="Y", q4_6="PY", q4_11="Y"),
                         "Low")

    def test_critical(self):
        """p.38: 4.6 SN (or 4.9/4.10 SN) leads to the bottom 4.11 node; 4.11 N/PN there -> Critical."""
        self.assertEqual(robins("4", q4_1="N", q4_2="Y", q4_3="Y", q4_4="Y", q4_5="Y", q4_6="SN", q4_11="N"),
                         "Critical")
        self.assertEqual(robins("4", q4_1="Y", q4_2="N", q4_3="Y", q4_4="N", q4_7="NI", q4_10="SN", q4_11="PN"),
                         "Critical")

    def test_moderate_and_serious(self):
        """p.38: top 4.11 N/PN -> Moderate; middle 4.11 (4.6, 4.9 or 4.10 WN/NI) Y/PY -> Moderate, N/PN -> Serious;
        4.8 N/PN/NI -> Serious; bottom 4.11 Y/PY -> Serious."""
        self.assertEqual(robins("4", q4_1="Y", q4_2="N", q4_3="Y", q4_4="Y", q4_5="Y", q4_6="Y", q4_11="N"),
                         "Moderate")
        self.assertEqual(robins("4", q4_1="Y", q4_2="N", q4_3="Y", q4_4="N", q4_7="N", q4_10="WN", q4_11="Y"),
                         "Moderate")
        self.assertEqual(robins("4", q4_1="Y", q4_2="N", q4_3="Y", q4_4="N", q4_7="Y", q4_8="Y", q4_9="NI",
                                q4_11="PN"), "Serious")
        self.assertEqual(robins("4", q4_1="Y", q4_2="N", q4_3="Y", q4_4="N", q4_7="Y", q4_8="NI"), "Serious")
        self.assertEqual(robins("4", q4_1="Y", q4_2="N", q4_3="Y", q4_4="Y", q4_5="NI", q4_6="SN", q4_11="Y"),
                         "Serious")


class RobinsDomain5(unittest.TestCase):
    def test_low(self):
        """ROBINS-I V2 guidance flowchart p.41: 5.1 N/PN, then 5.2 N/PN -> Low, or 5.2 Y/PY/NI with 5.3 N/PN ->
        Low."""
        self.assertEqual(robins("5", q5_1="N", q5_2="PN"), "Low")
        self.assertEqual(robins("5", q5_1="PN", q5_2="Y", q5_3="N"), "Low")

    def test_serious(self):
        """p.41: 5.1 Y/PY -> Serious (5.2 not asked); 5.3 SY -> Serious."""
        self.assertEqual(robins("5", q5_1="Y"), "Serious")
        self.assertEqual(robins("5", q5_1="N", q5_2="NI", q5_3="SY"), "Serious")
        self.assertEqual(robins("5", q5_1="NI", q5_2="Y", q5_3="SY"), "Serious")

    def test_moderate(self):
        """p.41: upper 5.3 WY/NI -> Moderate; 5.1 NI with 5.2 N/PN -> Moderate; lower 5.3 WY/N/PN/NI -> Moderate."""
        self.assertEqual(robins("5", q5_1="N", q5_2="Y", q5_3="WY"), "Moderate")
        self.assertEqual(robins("5", q5_1="NI", q5_2="N"), "Moderate")
        self.assertEqual(robins("5", q5_1="NI", q5_2="PY", q5_3="N"), "Moderate")


class RobinsDomain6(unittest.TestCase):
    def test_low(self):
        """ROBINS-I V2 guidance flowchart p.47: 6.1 Y/PY -> Low (6.2-6.4 not asked); 6.1 N/PN/NI with 6.2-6.4 all
        N/PN -> Low."""
        self.assertEqual(robins("6", q6_1="Y"), "Low")
        self.assertEqual(robins("6", q6_1="NI", q6_2="N", q6_3="PN", q6_4="N"), "Low")

    def test_critical(self):
        """p.47: two or more of 6.2-6.4 Y/PY -> Critical."""
        self.assertEqual(robins("6", q6_1="N", q6_2="Y", q6_3="PY", q6_4="N"), "Critical")

    def test_moderate_and_serious(self):
        """p.47: at least one NI but none Y/PY -> Moderate; one Y/PY -> Serious; all NI -> Serious (the arrow
        "One Y/PY, or all NI")."""
        self.assertEqual(robins("6", q6_1="NI", q6_2="NI", q6_3="N", q6_4="PN"), "Moderate")
        self.assertEqual(robins("6", q6_1="PN", q6_2="N", q6_3="Y", q6_4="NI"), "Serious")
        self.assertEqual(robins("6", q6_1="N", q6_2="NI", q6_3="NI", q6_4="NI"), "Serious")


class RobinsOverall(unittest.TestCase):
    def setUp(self):
        self.low = dict({d: "Low" for d in "23456"}, **{"1": LOW_EXCEPT})

    def test_low_except_for_uncontrolled_confounding(self):
        """ROBINS-I V2 guidance overall table, p.49: Low except for uncontrolled confounding in Domain 1 and Low in
        all other domains."""
        self.assertEqual(alg.robins_overall(self.low), LOW_EXCEPT)

    def test_worst_domain(self):
        """p.49 and guidance note 17, p.48: Moderate if any domain is Moderate and none Serious or Critical; Serious
        if any is Serious and none Critical; Critical if any is Critical."""
        self.assertEqual(alg.robins_overall(dict(self.low, **{"4": "Moderate"})), "Moderate")
        self.assertEqual(alg.robins_overall(dict(self.low, **{"1": "Moderate", "6": "Serious"})), "Serious")
        self.assertEqual(alg.robins_overall(dict(self.low, **{"2": "Serious", "3": "Critical"})), "Critical")

    def test_several_domains_are_not_escalated(self):
        """p.49: several Moderate -> Serious, and several Serious -> Critical, are judgements the code leaves."""
        self.assertEqual(alg.robins_overall({d: "Moderate" for d in "123456"}), "Moderate")
        self.assertEqual(alg.robins_overall({d: "Serious" for d in "123456"}), "Serious")

    def test_domain_1_has_no_plain_low(self):
        """p.3 and p.19: Domain 1's best level is Low except for uncontrolled confounding."""
        with self.assertRaisesRegex(ValueError, "domain 1"):
            alg.robins_overall(dict(self.low, **{"1": "Low"}))
        with self.assertRaisesRegex(ValueError, "domain 6"):
            alg.robins_overall({d: self.low[d] for d in "12345"})


class Paths(unittest.TestCase):
    def test_algorithm_ignores_items_off_path(self):
        """Answers to items the figure does not reach on this path change nothing and raise nothing."""
        self.assertEqual(rob2("3", q3_1="Y", q3_2="N", q3_3="whatever", q3_4="NA"), "Low")
        self.assertEqual(rob2("1", q1_1="Y", q1_2="N", q1_3="Y"), "High")
        self.assertEqual(rob2("5", q5_1="NA", q5_2="Y", q5_3="N"), "High")
        self.assertEqual(robins("6", q6_1="Y", q6_2="Y", q6_3="Y", q6_4="Y"), "Low")
        self.assertEqual(robins("1", q1_1="SN", q1_2="NA", q1_3="Y", q1_4="N"), "Serious")
        self.assertEqual(robins("4", q4_1="Y", q4_2="Y", q4_3="Y", q4_4="NA", q4_11="N"), "Low")
        self.assertIsNone(alg.robins_triage({"B1": "Y", "B2": "NA", "B3": "N", "1.1": "SN"}))

    def test_missing_on_path_item_raises(self):
        """An item on the path that is missing, NA or not a recognised response raises ValueError naming the tool,
        domain and item."""
        with self.assertRaisesRegex(ValueError, r"RoB 2 domain 2, item 2\.6"):
            rob2("2", q2_1="N", q2_2="N")
        with self.assertRaisesRegex(ValueError, r"RoB 2 domain 4, item 4\.3"):
            rob2("4", q4_1="N", q4_2="N", q4_3="NA")
        with self.assertRaisesRegex(ValueError, r"ROBINS-I V2 domain 3, item 3\.3"):
            robins("3", q3_1="Y", q3_2="N")
        with self.assertRaisesRegex(ValueError, r"ROBINS-I V2 domain 1, item 1\.4"):
            robins("1", q1_1="SN", q1_4="NI")
        with self.assertRaisesRegex(ValueError, r"ROBINS-I V2 domain 5, item 5\.1"):
            robins("5", q5_1="maybe")

    def test_unknown_domain_raises(self):
        with self.assertRaises(ValueError):
            alg.rob2_domain("6", {})
        with self.assertRaises(ValueError):
            alg.robins_domain("B", {})


if __name__ == "__main__":
    unittest.main()
