"""Extraction schemas: field catalogue, reader templates, leaf validation and flat paths (protocol v1.1, Data items
and Outcomes and prioritisation).

Plan docs/superpowers/plans/2026-10-11-extraction.md, Task 3. One catalogue per stratum (rct, nrs) and part
(characteristics, outcomes). Every extracted value is a leaf {"value", "doc", "page", "quote", "where"}; value null
means not reported. The prompt part files show `template()`, and a test keeps them identical. Paths join keys with
"/" because arm keys contain dots (rocuronium_1.2). Missing leaves count as not reported.
"""
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import screen_ft  # noqa: E402
import screen_ta  # noqa: E402
from screen_ta import ParseError  # noqa: E402

ARM = "<arm>"
WHERE = ("text", "table", "figure")
SCORED = ("int", "num", "cat", "multi", "bool")
STATUS = ("reported", "not_reported", "measured_not_reported")
SETTINGS = ("prehospital", "emergency_department", "icu", "ward", "emergency_surgery", "other")
MEASURES = ("OR", "RR", "HR", "RD", "other")
GROUPS = ("rocuronium", "succinylcholine")
RCT_OUTCOMES = ("first_attempt_success", "mortality", "cardiac_arrest", "severe_hypoxaemia", "any_hypoxaemia",
                "hypotension", "bradycardia_arrhythmia", "aspiration", "failed_intubation_rescue", "awareness",
                "hyperkalaemia", "anaphylaxis", "malignant_hyperthermia")
NRS_OUTCOMES = ("cardiac_arrest", "bradycardia_arrhythmia", "awareness", "hyperkalaemia", "anaphylaxis",
                "malignant_hyperthermia")
OTHER_MEASURES = ("length_of_stay", "ventilator_free_days", "icu_free_days", "intubating_conditions",
                  "time_to_intubation", "number_of_attempts")
NULL = {"value": None, "doc": "", "page": None, "quote": "", "where": "none"}


def T(kind, *options):
    return (kind,) + options


STUDY = {"setting": T("multi", *SETTINGS), "countries": T("text"), "sites": T("int"),
         "recruitment_start": T("text"), "recruitment_end": T("text"),
         "inclusion_criteria": T("text"), "exclusion_criteria": T("text")}
BASELINE = {"age_mean": T("num"), "age_sd": T("num"), "age_median": T("num"), "age_iqr_low": T("num"),
            "age_iqr_high": T("num"), "male_n": T("int"), "indication": T("text"), "severity": T("text"),
            "haemodynamics": T("text"), "vasopressor_n": T("int"), "induction_agent": T("text")}
AIRWAY = {"laryngoscope": T("text"), "operator_profession": T("text"), "operator_experience": T("text"),
          "preoxygenation": T("text"), "sugammadex": T("text"), "opioid": T("text"),
          "other_cointerventions": T("text")}
COUNTS = {"events": T("int"), "total": T("int")}
EFFECT = {"measure": T("cat", *MEASURES), "direction": T("cat", "roc_vs_sux", "sux_vs_roc"), "estimate": T("num"),
          "ci_low": T("num"), "ci_high": T("num")}
OUTCOME = {"status": T("cat", *STATUS), "definition": T("text"), "time_window": T("text")}


def _rct_outcome(name):
    out = dict(OUTCOME, itt={ARM: COUNTS}, per_protocol={ARM: COUNTS}, effect=dict(EFFECT, adjusted_for=T("text")))
    if name == "any_hypoxaemia":
        out["definition_type"] = T("cat", "relative", "absolute", "other")
    return out


CATALOGUE = {
    ("rct", "characteristics"): {
        "study": dict(STUDY, design=T("cat", "individual", "cluster", "stepped_wedge", "default_policy"),
                      registration_ids=T("text")),
        "arms": {ARM: dict({"agent": T("text"), "dose": T("text"), "dose_mg_per_kg": T("num"),
                            "n_randomised": T("int"), "n_analysed_itt": T("int"), "n_analysed_pp": T("int")},
                           **BASELINE)},
        "airway": AIRWAY,
        "cluster": {"n_clusters": T("int"), "n_periods": T("int"), "icc": T("num"), "model": T("text"),
                    "time_adjusted": T("bool"), "agent_use_by_condition": T("text")},
        "other_measures": {key: T("text") for key in OTHER_MEASURES}},
    ("rct", "outcomes"): {"outcomes": {name: _rct_outcome(name) for name in RCT_OUTCOMES}},
    ("nrs", "characteristics"): {
        "study": dict(STUDY, design=T("cat", "prospective_cohort", "retrospective_cohort", "registry", "case_control",
                                      "secondary_analysis_of_trial", "other"),
                      data_source=T("text"), site_names=T("text"), comparator_composition=T("text")),
        "groups": {group: dict({"n": T("int"), "dose": T("text")}, **BASELINE) for group in GROUPS},
        "airway": AIRWAY},
    ("nrs", "outcomes"): {"outcomes": {name: dict(OUTCOME, counts={group: COUNTS for group in GROUPS},
                                                  unadjusted=EFFECT,
                                                  adjusted=dict(EFFECT, method=T("text"), covariates=T("text")))
                                       for name in NRS_OUTCOMES}},
}


def _type_text(t):
    return t[0] + (": " + "|".join(t[1:]) if len(t) > 1 else "")


def _template_node(node):
    return _type_text(node) if isinstance(node, tuple) else {k: _template_node(v) for k, v in node.items()}


def template(stratum, part):
    """The answer structure shown to readers, each leaf as its type ("int", "cat: a|b")."""
    return json.dumps(_template_node(CATALOGUE[(stratum, part)]), indent=1, ensure_ascii=False)


def arm_key(raw):
    """Agent, underscore, dose as reported: rocuronium_1.2, succinylcholine_1, rocuronium_50mg. Parentheses and
    brackets are dropped first ("rocuronium (1.2 mg/kg)"); a slash would break the path, so it becomes a hyphen."""
    key = re.sub(r"[\s()\[\]{}]+", "", str(raw).lower())
    key = key.replace("suxamethonium", "succinylcholine").replace("mg/kg", "")
    key = re.sub(r"(?<=[a-z])(?=\d)", "_", key).replace("/", "-")
    return re.sub(r"\d+(?:\.\d+)?", lambda m: "%g" % float(m.group()), key)


def _number(value):
    """A finite float from a number or a numeric string; None otherwise (booleans included)."""
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        return None
    try:
        number = float(value)
    except (ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def _option(value, options):
    """The catalogue's spelling of an option given in any case, with spaces around it; None if none matches."""
    return {o.lower(): o for o in options}.get(value.strip().lower()) if isinstance(value, str) else None


def _scalar(value):
    return isinstance(value, (str, int, float)) and not isinstance(value, bool)


def _unlabel(value, kind):
    """A string without a leading own type label ("multi: icu" -> "icu"); None if nothing is left."""
    if isinstance(value, str) and value.lstrip().lower().startswith(kind + ":"):
        value = value.lstrip()[len(kind) + 1:].lstrip()
        return value or None
    return value


def typed(value, t, path):
    """A value of type t, leniently: options in any case (stored as catalogued), "12.0" as an int, "true", "1" or
    "0" as a bool (Excel stores TRUE as 1), and a list of strings or numbers as text joined with "; "."""
    kind = t[0]
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    value = _unlabel(value, kind)  # the type label echoed into the value ("multi: icu")
    if value is None:
        return None
    if isinstance(value, str) and value.strip().lower() == "not_reported" and t[1:] != STATUS:
        return None
    if kind == "bool":
        if isinstance(value, bool):
            return value
        flag = {"true": True, "1": True, "false": False, "0": False}.get(value.strip().lower()) \
            if isinstance(value, str) else None
        if flag is not None:
            return flag
    if kind == "int" and not isinstance(value, bool):
        exact = isinstance(value, int) or (isinstance(value, str) and value.strip().isdecimal())
        number = int(value) if exact else _number(value)
        if number is not None and number >= 0 and number == int(number):
            return int(number)
    if kind == "num" and _number(value) is not None:
        return _number(value)
    if kind == "cat" and _option(value, t[1:]):
        return _option(value, t[1:])
    if kind == "multi":
        items = value.split(";") if isinstance(value, str) else value
        if isinstance(items, list):
            items = [_unlabel(i, kind) if isinstance(i, str) else i for i in items]
        if isinstance(items, list):
            items = [_option(str(i), t[1:]) if str(i).strip() else "" for i in items]
            if any(items) and None not in items:
                return sorted({i for i in items if i})
    if kind == "text" and isinstance(value, list) and all(_scalar(i) for i in value):
        return "; ".join(s for s in (str(i).strip() for i in value) if s) or None
    if kind == "text" and _scalar(value):
        return str(value).strip()
    raise ParseError("%s: %r is not a valid %s" % (path, value, _type_text(t)))


def leaf(raw, t, path):
    """A validated leaf. A value needs a document label and a page and, unless read from a figure, a quote. An
    outcome status left null is not_reported, so the two readers' silences compare equal."""
    if not isinstance(raw, dict) or "value" not in raw:
        raise ParseError("%s must be an object with a value" % path)
    value = typed(raw["value"], t, path)
    if value is None and t[1:] == STATUS:
        value = "not_reported"
    if value is None or value == "not_reported":
        return dict(NULL, value=value)
    where, doc, quote = raw.get("where"), raw.get("doc"), raw.get("quote") or ""
    where = _option(where, WHERE) or where
    if where not in WHERE:
        raise ParseError("%s: where must be one of %s" % (path, "/".join(WHERE)))
    if not isinstance(doc, str) or not re.match(r"^D\d+$", doc.strip()):
        raise ParseError("%s: doc must be a document label (D1, D2, ...), got %r" % (path, doc))
    if not isinstance(quote, str):
        raise ParseError("%s: quote must be text" % path)
    if not quote.strip() and where != "figure":
        raise ParseError("%s has a value but no quote" % path)
    return {"value": value, "doc": doc.strip(), "page": screen_ft._page(raw.get("page")), "quote": quote.strip(),
            "where": where}


def _join(path, key):
    return path + "/" + key if path else key


def _match(obj, node, path, allow=()):
    """Answer keys matched to catalogue keys after strip and lower; an unknown or colliding key is an error."""
    out = {}
    for raw_key, child in obj.items():
        key = str(raw_key).strip().lower()
        if key in allow:
            continue
        if key not in node:
            raise ParseError("%s: unknown key %r" % (path or "answer", raw_key))
        if key in out:
            raise ParseError("%s: key %r repeated after normalising" % (path or "answer", raw_key))
        out[key] = child
    return out


def _note_text(note):
    return note.strip() if isinstance(note, str) else json.dumps(note, ensure_ascii=False)


def _pop_notes(obj, path, notes):
    """obj without its "notes" keys (any case); each non-empty note is kept as "<path>: <text>"."""
    for raw_key in [k for k in obj if str(k).strip().lower() == "notes"]:
        text = _note_text(obj[raw_key]) if obj[raw_key] not in (None, [], {}) else ""
        if text:
            notes.append("%s: %s" % (path, text))
    return {k: v for k, v in obj.items() if str(k).strip().lower() != "notes"}


def _walk(obj, node, path, out, notes):
    """Flatten obj into out (path -> leaf). A "notes" key at any level goes to notes, never to a field; an empty
    list stands for an empty object."""
    if isinstance(node, tuple):
        if isinstance(obj, dict):
            obj = _pop_notes(obj, path, notes)
        out[path] = leaf(obj if obj is not None else {"value": None}, node, path)
        return
    obj = {} if obj is None or obj == [] else obj
    if not isinstance(obj, dict):
        raise ParseError("%s must be an object" % (path or "answer"))
    obj = _pop_notes(obj, path, notes) if path else obj
    if ARM in node:
        keys = {}
        for raw_key, child in obj.items():
            key = arm_key(raw_key)
            if not key or key in keys:
                raise ParseError("%s: arm key %r is empty or repeated" % (path, raw_key))
            keys[key] = child
        for key, child in keys.items():
            _walk(child, node[ARM], _join(path, key), out, notes)
        return
    obj = _match(obj, node, path)
    for key, child in node.items():
        _walk(obj.get(key), child, _join(path, key), out, notes)


def validate(obj, stratum, part):
    """{"fields": {path: leaf}, "notes": text}: the top-level notes, then "<path>: <text>" for each note given
    inside the answer, one per line."""
    if not isinstance(obj, dict):
        raise ParseError("answer must be an object")
    node = CATALOGUE[(stratum, part)]
    sections = _match(obj, node, "", allow=("notes",))
    absent = [key for key in node if key not in sections]
    if absent:
        raise ParseError("missing section(s): %s" % ", ".join(absent))
    fields, nested = {}, []
    _walk(sections, node, "", fields, nested)
    if (stratum, part) == ("rct", "characteristics") and not any(p.startswith("arms/") for p in fields):
        raise ParseError("arms: at least one arm is needed")
    notes = next((v for k, v in obj.items() if str(k).strip().lower() == "notes" and v), "")
    notes = notes if isinstance(notes, str) else json.dumps(notes, ensure_ascii=False)
    return {"fields": fields, "notes": "\n".join(([notes] if notes else []) + nested)}


def parser(stratum, part):
    """parse(text) for screen_ta.run_calls: the first JSON object that validates."""
    def parse(text):
        text = re.sub(r"```(?:json)?", "", screen_ta.THINK.sub("", text or ""))
        problem = "no JSON object"
        for block in screen_ta._objects(text):
            for candidate in (block, screen_ta.TRAILING_COMMA.sub(r"\1", block)):
                try:
                    obj = json.loads(candidate)
                except ValueError:
                    continue
                if isinstance(obj, dict):
                    try:
                        return validate(obj, stratum, part)
                    except ParseError as exc:
                        problem = str(exc)
                break
        raise ParseError(problem)
    return parse


def leaf_type(stratum, part, path):
    node = CATALOGUE[(stratum, part)]
    for key in path.split("/"):
        if not isinstance(node, dict):
            raise KeyError(path)
        node = node.get(key, node.get(ARM))
        if node is None:
            raise KeyError(path)
    if not isinstance(node, tuple):
        raise KeyError(path)
    return node


def part_of(path):
    return "outcomes" if path.startswith("outcomes/") else "characteristics"


def arm_prefix(stratum, part, path):
    """The path up to and including the arm key, for a field of an arm; None otherwise."""
    node, keys = CATALOGUE[(stratum, part)], path.split("/")
    for i, key in enumerate(keys):
        if isinstance(node, dict) and ARM in node and key not in node:
            return "/".join(keys[:i + 1])
        node = node[key] if isinstance(node, dict) and key in node else node.get(ARM) if isinstance(node, dict) else node
    return None


def fmt(value):
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float):
        return ("%.6f" % value).rstrip("0").rstrip(".")
    if isinstance(value, list):
        return "; ".join(value)
    return str(value)


def main(argv=None):
    stratum, part = (argv or sys.argv[1:])[1:3]
    print(template(stratum, part))
    return 0


if __name__ == "__main__":
    sys.exit(main())
