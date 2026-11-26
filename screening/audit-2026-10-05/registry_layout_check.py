"""ClinicalTrials.gov records are screened in Embase's layout (brief summary and detailed description), so arms,
interventions and outcomes are not shown. List the registrations that name both rocuronium and succinylcholine
somewhere in the archived registration but not both in the screened title and abstract, with their arms, design and
final title/abstract decision. Writes registry_layout_check.csv next to this file. Standard library only.

Run from the repo root: python3 screening/audit-2026-10-05/registry_layout_check.py
"""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ROC = re.compile(r"rocuron|zemuron|esmeron", re.I)
SUX = re.compile(r"succinyl|suxameth|scoline|anectine|quelicin|lysthenon", re.I)
ANY = re.compile(ROC.pattern + "|" + SUX.pattern, re.I)
FIELDS = ["record_id", "final", "study_type", "allocation", "conditions", "brief_title", "arms", "interventions",
          "roc_arm_vs_sux_arm"]


def main():
    studies = json.loads((ROOT / "search/runs/ctgov-2026-10-05.json").read_text(encoding="utf-8"))["studies"]
    by_nct = {s["protocolSection"]["identificationModule"]["nctId"]: s["protocolSection"] for s in studies}
    final = {r["record_id"]: r["final"] for r in csv.DictReader(open(ROOT / "screening/ta_final.csv", encoding="utf-8"))}
    held, unnamed, rows = 0, 0, []
    for path, batch in (("screening/registry_records.csv", "ctgov"), ("screening/records.csv", "main")):
        for r in csv.DictReader(open(ROOT / path, encoding="utf-8")):
            m = re.match(r"^(?:CT|EM)(NCT\d{8})$", r["record_id"])
            if not m or m.group(1) not in by_nct:
                continue
            held += 1
            p, shown = by_nct[m.group(1)], r["title"] + " " + r["abstract"]
            if batch == "ctgov" and not ANY.search(shown):
                unnamed += 1
            full = json.dumps(p)
            if not (ROC.search(full) and SUX.search(full)) or (ROC.search(shown) and SUX.search(shown)):
                continue
            ai, design = p.get("armsInterventionsModule", {}), p.get("designModule", {})
            labels = [a.get("label", "") for a in ai.get("armGroups", [])]
            rows.append({
                "record_id": r["record_id"], "final": final.get(r["record_id"], ""),
                "study_type": design.get("studyType", ""),
                "allocation": (design.get("designInfo") or {}).get("allocation", ""),
                "conditions": "; ".join(p.get("conditionsModule", {}).get("conditions", [])),
                "brief_title": p["identificationModule"].get("briefTitle", ""),
                "arms": "; ".join(labels),
                "interventions": "; ".join(i.get("name", "") for i in ai.get("interventions", [])),
                "roc_arm_vs_sux_arm": int(any(ROC.search(a) and not SUX.search(a) for a in labels)
                                          and any(SUX.search(a) and not ROC.search(a) for a in labels)),
            })
    rows.sort(key=lambda row: row["record_id"])
    with open(Path(__file__).with_name("registry_layout_check.csv"), "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print("registrations held: %d; ctgov-batch records naming neither drug in the screened text: %d; "
          "both drugs registered but not both shown: %d (roc arm vs sux arm: %s)" % (
              held, unnamed, len(rows), ", ".join(r["record_id"] for r in rows if r["roc_arm_vs_sux_arm"]) or "none"))


if __name__ == "__main__":
    main()
