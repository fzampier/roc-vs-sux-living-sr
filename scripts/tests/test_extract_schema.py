import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import extract_schema as es  # noqa: E402
from screen_ta import ParseError  # noqa: E402


def lf(value, doc="D1", page=3, quote="45 of 83 patients", where="text"):
    return {"value": value, "doc": doc, "page": page, "quote": quote, "where": where}


def rct_outcomes(**over):
    obj = {"outcomes": {"first_attempt_success": {"status": lf("reported"), "definition": lf("first pass"),
                                                  "itt": {"rocuronium_1.2": {"events": lf(45), "total": lf(83)}}}}}
    obj.update(over)
    return obj


class Keys(unittest.TestCase):
    def test_arm_key(self):
        self.assertEqual(es.arm_key("Rocuronium_1.20"), "rocuronium_1.2")
        self.assertEqual(es.arm_key("suxamethonium_1.0 mg/kg"), "succinylcholine_1")
        self.assertEqual(es.arm_key("rocuronium_50mg"), "rocuronium_50mg")
        self.assertEqual(es.arm_key("Rocuronium 1.2 mg/kg"), "rocuronium_1.2")
        self.assertEqual(es.arm_key("rocuronium_0.6/1.2"), "rocuronium_0.6-1.2")

    def test_arm_key_drops_parentheses_and_brackets(self):
        self.assertEqual(es.arm_key("rocuronium (1.2 mg/kg)"), "rocuronium_1.2")
        self.assertEqual(es.arm_key("Suxamethonium [1.5 mg/kg]"), "succinylcholine_1.5")
        self.assertEqual(es.arm_key("rocuronium {0.6}"), "rocuronium_0.6")


class Template(unittest.TestCase):
    def test_types_shown_as_strings(self):
        t = json.loads(es.template("rct", "outcomes"))
        fas = t["outcomes"]["first_attempt_success"]
        self.assertEqual(fas["status"], "cat: reported|not_reported|measured_not_reported")
        self.assertEqual(fas["itt"], {"<arm>": {"events": "int", "total": "int"}})
        self.assertIn("definition_type", t["outcomes"]["any_hypoxaemia"])
        self.assertEqual(sorted(json.loads(es.template("nrs", "characteristics"))["groups"]),
                         ["rocuronium", "succinylcholine"])


class Leaves(unittest.TestCase):
    def test_types(self):
        self.assertEqual(es.typed("12", ("int",), "p"), 12)
        self.assertEqual(es.typed(3.0, ("int",), "p"), 3)
        self.assertEqual(es.typed("0.6", ("num",), "p"), 0.6)
        self.assertEqual(es.typed("icu; ward", ("multi", "icu", "ward"), "p"), ["icu", "ward"])
        self.assertIsNone(es.typed("", ("text",), "p"))
        for bad, t in ((True, ("int",)), (-1, ("int",)), ("12%", ("int",)), ("maybe", ("cat", "a", "b"))):
            with self.assertRaises(ParseError):
                es.typed(bad, t, "p")

    def test_value_needs_doc_page_and_quote_unless_figure(self):
        with self.assertRaises(ParseError):
            es.leaf(lf(45, quote=""), ("int",), "p")
        with self.assertRaises(ParseError):
            es.leaf(lf(45, doc="page 3"), ("int",), "p")
        self.assertEqual(es.leaf(lf(45, quote="", where="figure"), ("int",), "p")["where"], "figure")

    def test_not_reported_needs_nothing(self):
        self.assertEqual(es.leaf({"value": None}, ("int",), "p"), es.NULL)
        self.assertEqual(es.leaf({"value": "not_reported"}, ("cat",) + es.STATUS, "p")["where"], "none")


class Validate(unittest.TestCase):
    def test_flat_paths_and_missing_leaves_as_null(self):
        out = es.validate(rct_outcomes(), "rct", "outcomes")
        fields = out["fields"]
        self.assertEqual(fields["outcomes/first_attempt_success/itt/rocuronium_1.2/events"]["value"], 45)
        self.assertEqual(fields["outcomes/mortality/status"]["value"], "not_reported")
        self.assertIsNone(fields["outcomes/mortality/definition"]["value"])
        self.assertNotIn("outcomes/mortality/itt", " ".join(fields))

    def test_missing_section_and_repeated_arm(self):
        with self.assertRaises(ParseError):
            es.validate({}, "rct", "outcomes")
        obj = rct_outcomes()
        obj["outcomes"]["first_attempt_success"]["itt"] = {"rocuronium_1.2": {}, "Rocuronium_1.20": {}}
        with self.assertRaises(ParseError):
            es.validate(obj, "rct", "outcomes")

    def test_characteristics_need_an_arm(self):
        obj = {k: {} for k in es.CATALOGUE[("rct", "characteristics")]}
        with self.assertRaises(ParseError):
            es.validate(obj, "rct", "characteristics")

    def test_parser_skips_think_and_fences(self):
        text = "<think>{}</think>```json\n%s\n```" % json.dumps(rct_outcomes())
        self.assertIn("outcomes/first_attempt_success/status", es.parser("rct", "outcomes")(text)["fields"])


class Strict(unittest.TestCase):
    def test_unknown_key_raises(self):
        with self.assertRaises(ParseError):
            es.validate({"outcomes": {"bogus": {}}}, "rct", "outcomes")
        obj = rct_outcomes()
        obj["outcomes"]["first_attempt_success"]["itt_pp"] = {}
        with self.assertRaises(ParseError):
            es.validate(obj, "rct", "outcomes")
        with self.assertRaises(ParseError):
            es.validate(dict(rct_outcomes(), extra={}), "rct", "outcomes")

    def test_nrs_group_case_and_notes(self):
        obj = {"outcomes": {"cardiac_arrest": {"counts": {"Rocuronium": {"events": lf(1), "total": lf(10)}}}},
               "notes": "x"}
        out = es.validate(obj, "nrs", "outcomes")
        self.assertEqual(out["fields"]["outcomes/cardiac_arrest/counts/rocuronium/events"]["value"], 1)
        self.assertEqual(out["notes"], "x")
        obj["outcomes"]["cardiac_arrest"]["counts"]["rocuronium "] = {}
        with self.assertRaises(ParseError):
            es.validate(obj, "nrs", "outcomes")

    def test_not_reported_only_for_status(self):
        self.assertEqual(es.leaf({"value": "not_reported"}, ("text",), "p"), es.NULL)

    def test_not_reported_null_for_every_non_status_type(self):
        for t in (("int",), ("num",), ("bool",), ("cat", "a", "b"), ("multi", "a", "b"), ("text",)):
            self.assertEqual(es.leaf({"value": "not_reported"}, t, "p"), es.NULL)
        self.assertEqual(es.leaf({"value": "Not_Reported "}, ("int",), "p"), es.NULL)
        self.assertEqual(es.leaf({"value": "not_reported"}, ("cat",) + es.STATUS, "p")["value"], "not_reported")

    def test_notes_key_case_insensitive(self):
        self.assertEqual(es.validate(dict(rct_outcomes(), Notes="x"), "rct", "outcomes")["notes"], "x")

    def test_no_nan_or_inf(self):
        for bad in (float("nan"), float("inf"), "nan", "inf", "-Infinity"):
            with self.assertRaises(ParseError):
                es.typed(bad, ("num",), "p")


STATUS_T = ("cat",) + es.STATUS


class Lenient(unittest.TestCase):
    """A reader's single slip must not discard a whole unit (final review, section A)."""

    def test_nested_notes_fold_into_the_top_level_notes(self):
        obj = rct_outcomes(notes="top")
        fas = obj["outcomes"]["first_attempt_success"]
        fas["status"]["notes"] = "leaf note"
        fas["itt"]["notes"] = "arm container note"
        fas["itt"]["rocuronium_1.2"]["Notes"] = {"k": 1}
        obj["outcomes"]["mortality"] = {"status": lf("reported"), "notes": "90-day: 12 vs 14"}
        out = es.validate(obj, "rct", "outcomes")
        self.assertEqual(out["notes"].split("\n"), [
            "top", "outcomes/first_attempt_success/status: leaf note",
            "outcomes/first_attempt_success/itt: arm container note",
            'outcomes/first_attempt_success/itt/rocuronium_1.2: {"k": 1}',
            "outcomes/mortality: 90-day: 12 vs 14"])
        self.assertFalse([p for p in out["fields"] if "notes" in p])
        self.assertEqual(out["fields"]["outcomes/mortality/status"]["value"], "reported")

    def test_nested_notes_without_top_level_notes(self):
        obj = rct_outcomes()
        obj["outcomes"]["mortality"] = {"notes": "other time points: 90 days", "itt": {"notes": ""}}
        self.assertEqual(es.validate(obj, "rct", "outcomes")["notes"], "outcomes/mortality: other time points: 90 days")

    def test_a_leading_own_type_label_is_removed(self):
        self.assertEqual(es.typed("multi: prehospital", ("multi",) + es.SETTINGS, "p"), ["prehospital"])
        self.assertEqual(es.typed("cat: Individual", ("cat", "individual", "cluster"), "p"), "individual")
        self.assertEqual(es.typed("int: 12", ("int",), "p"), 12)
        self.assertEqual(es.typed("text: abc", ("text",), "p"), "abc")
        self.assertEqual(es.typed("Time: 3 min", ("text",), "p"), "Time: 3 min")
        self.assertIsNone(es.typed("text: not_reported", ("text",), "p"))
        self.assertIsNone(es.typed("cat: not_reported", ("cat", "individual", "cluster"), "p"))
        self.assertEqual(es.typed(["multi: icu", "ward"], ("multi",) + es.SETTINGS, "p"), ["icu", "ward"])
        with self.assertRaises(ParseError):  # only the field's own kind is stripped
            es.typed("int: 5", ("num",), "p")

    def test_options_and_where_match_case_insensitively_and_store_the_canonical_spelling(self):
        self.assertEqual(es.typed(" Individual ", ("cat", "individual", "cluster"), "p"), "individual")
        self.assertEqual(es.typed("or", ("cat",) + es.MEASURES, "p"), "OR")
        self.assertEqual(es.typed("ICU; Ward", ("multi",) + es.SETTINGS, "p"), ["icu", "ward"])
        self.assertEqual(es.typed(["Emergency_Department"], ("multi",) + es.SETTINGS, "p"), ["emergency_department"])
        self.assertEqual(es.leaf({"value": "Not_Reported"}, STATUS_T, "p")["value"], "not_reported")
        got = es.leaf(lf("Reported", where=" Table "), STATUS_T, "p")
        self.assertEqual((got["value"], got["where"]), ("reported", "table"))
        for bad in (lf(45, where=None), lf(45, where="page")):
            with self.assertRaises(ParseError):
                es.leaf(bad, ("int",), "p")

    def test_text_list_is_joined(self):
        self.assertEqual(es.typed(["age < 18", 2, " pregnancy "], ("text",), "p"), "age < 18; 2; pregnancy")
        for bad in ([["nested"]], [True], [{"a": 1}]):
            with self.assertRaises(ParseError):
                es.typed(bad, ("text",), "p")

    def test_empty_list_in_place_of_an_object(self):
        obj = rct_outcomes()
        obj["outcomes"]["mortality"] = []
        obj["outcomes"]["first_attempt_success"]["per_protocol"] = []
        fields = es.validate(obj, "rct", "outcomes")["fields"]
        self.assertEqual(fields["outcomes/mortality/status"]["value"], "not_reported")
        for bad in ("none", [1], [{}]):
            obj["outcomes"]["mortality"] = bad
            with self.assertRaises(ParseError):
                es.validate(obj, "rct", "outcomes")
        with self.assertRaises(ParseError):  # a leaf is not an object container
            es.leaf([], ("int",), "p")

    def test_int_takes_an_integral_numeric_string(self):
        self.assertEqual(es.typed("12.0", ("int",), "p"), 12)
        self.assertEqual(es.typed(" 7 ", ("int",), "p"), 7)
        for bad in ("12.5", "-1", "nan", "inf", "1e400", "12 patients"):
            with self.assertRaises(ParseError):
                es.typed(bad, ("int",), "p")

    def test_bool_takes_booleans_true_false_and_excel_one_zero(self):
        for raw, want in ((True, True), (False, False), ("TRUE", True), (" false ", False), ("1", True), ("0", False)):
            self.assertIs(es.typed(raw, ("bool",), "p"), want)
        for bad in ("yes", "2", 1, 0.0):
            with self.assertRaises(ParseError):
                es.typed(bad, ("bool",), "p")

    def test_every_scored_type_round_trips_through_fmt(self):
        cases = ((12, ("int",)), (1.2, ("num",)), (0.05, ("num",)), ("OR", ("cat",) + es.MEASURES),
                 ("not_reported", STATUS_T), (["icu", "ward"], ("multi",) + es.SETTINGS), (True, ("bool",)),
                 (False, ("bool",)))
        self.assertEqual({t[0] for _, t in cases}, set(es.SCORED))
        for value, t in cases:
            self.assertEqual(es.typed(es.fmt(value), t, "p"), value, (value, t))


class Paths(unittest.TestCase):
    def test_leaf_type_and_arm_prefix(self):
        path = "outcomes/first_attempt_success/itt/rocuronium_1.2/events"
        self.assertEqual(es.leaf_type("rct", "outcomes", path), ("int",))
        self.assertEqual(es.arm_prefix("rct", "outcomes", path), "outcomes/first_attempt_success/itt/rocuronium_1.2")
        self.assertIsNone(es.arm_prefix("rct", "outcomes", "outcomes/mortality/status"))
        self.assertEqual(es.arm_prefix("rct", "characteristics", "arms/rocuronium_1.2/n_randomised"),
                         "arms/rocuronium_1.2")
        self.assertEqual(es.part_of(path), "outcomes")
        self.assertEqual(es.part_of("arms/x/agent"), "characteristics")
        with self.assertRaises(KeyError):
            es.leaf_type("rct", "outcomes", "outcomes/nonsense/status")

    def test_fmt(self):
        self.assertEqual([es.fmt(v) for v in (None, 1.20, 3, True, ["icu", "ward"])],
                         ["", "1.2", "3", "true", "icu; ward"])
