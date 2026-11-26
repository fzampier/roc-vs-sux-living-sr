"""Deduplicate the PubMed and Embase baseline exports into one record table (screening/).

Auto-merges only on unambiguous keys (PMID or DOI unique within each source; identical title + year + first
author + publication class). Every other plausible pair goes to screening/dedup_review.csv for a decision by hand.
Rules: docs/superpowers/plans/2026-10-01-screening-dedup.md.
"""
import argparse
import collections
import csv
import difflib
import glob
import hashlib
import itertools
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ris_recall import norm_doi  # noqa: E402
from sources import fold, load_embase, load_pubmed, title_key  # noqa: E402

PUBMED = "search/runs/pubmed-2026-10-01.medline.txt"
PMID_LIST = "search/runs/pubmed-2026-10-01-pmids.txt"
EMBASE = "search/runs/embase/embase_batch*.ris"
REFS = "search/reference_set.csv"
OUT = "screening"

AUTO_TITLE_MIN_TOKENS = 5
DOI_REVIEW_SIMILARITY = 0.80
FUZZY_SIMILARITY = 0.90
FUZZY_JACCARD = 0.6
FUZZY_INDEX_TOKENS = 3
# A pair found by several rules keeps the first rule in this order.
RULE_ORDER = ("pmid", "doi", "title", "manual", "pmid-nonunique", "doi-class", "doi-nonunique", "title-review",
              "title-conflict", "fuzzy")
AUTO_RULES = ("pmid", "doi", "title")


class DedupError(Exception):
    pass


def similarity(a, b):
    return round(difflib.SequenceMatcher(None, a["tkey"], b["tkey"]).ratio(), 3)


def differing_pmids(a, b):
    return bool(a["pmid"] and b["pmid"] and a["pmid"] != b["pmid"])


def class_conflict(a, b):
    """A registry record or conference abstract is never the same report as a record of another class."""
    return a["pub_class"] != b["pub_class"] and {"registry", "conference"} & {a["pub_class"], b["pub_class"]}


def journal_key(r):
    """Letters only, so 'Eur J Anaesthesiol' (PubMed) and 'Eur. J. Anaesthesiol.' (Embase) agree."""
    return re.sub(r"[^a-z]", "", fold(r["journal"]).lower())


def _years_within(a, b, gap):
    if not (a["year"] and b["year"]):
        return True
    return abs(int(a["year"]) - int(b["year"])) <= gap


def _groups(recs, field):
    groups = collections.defaultdict(list)
    for i, r in enumerate(recs):
        if r[field]:
            groups[r[field]].append(i)
    return [(key, idx) for key, idx in groups.items() if len(idx) > 1]


def _unique_per_source(recs, idx):
    return max(collections.Counter(recs[i]["src"] for i in idx).values()) == 1


def _key_pairs(recs, field, out):
    for key, idx in _groups(recs, field):
        unique = _unique_per_source(recs, idx)
        for i, j in itertools.combinations(idx, 2):
            a, b = recs[i], recs[j]
            if field == "pmid":
                out.append((i, j, "pmid" if unique else "pmid-nonunique", key))
            elif differing_pmids(a, b):
                continue
            elif unique:
                out.append((i, j, "doi-class" if class_conflict(a, b) else "doi", key))
            elif not class_conflict(a, b) and similarity(a, b) >= DOI_REVIEW_SIMILARITY:
                out.append((i, j, "doi-nonunique", key))


def _title_pairs(recs, out):
    for key, idx in _groups(recs, "tkey"):
        for i, j in itertools.combinations(idx, 2):
            a, b = recs[i], recs[j]
            if differing_pmids(a, b) or class_conflict(a, b):
                continue
            auto = (a["year"] and a["year"] == b["year"] and a["author_key"] and a["author_key"] == b["author_key"]
                    and a["pub_class"] == b["pub_class"] and len(key.split()) >= AUTO_TITLE_MIN_TOKENS
                    and journal_key(a) and journal_key(a) == journal_key(b)
                    and not (a["doi"] and b["doi"] and a["doi"] != b["doi"]))
            out.append((i, j, "title" if auto else "title-review", key))


def _fuzzy_pairs(recs, out):
    tokens = [set(r["tkey"].split()) for r in recs]
    df = collections.Counter(t for ts in tokens for t in ts)
    index = collections.defaultdict(list)
    for i, ts in enumerate(tokens):
        for t in sorted(ts, key=lambda t: (df[t], t))[:FUZZY_INDEX_TOKENS]:
            index[t].append(i)
    seen = set()
    for idx in index.values():
        for i, j in itertools.combinations(idx, 2):
            if (i, j) in seen:
                continue
            seen.add((i, j))
            a, b = recs[i], recs[j]
            if a["tkey"] == b["tkey"] or differing_pmids(a, b) or class_conflict(a, b) or not _years_within(a, b, 1):
                continue
            if len(tokens[i] & tokens[j]) / len(tokens[i] | tokens[j]) < FUZZY_JACCARD:
                continue
            if similarity(a, b) >= FUZZY_SIMILARITY:
                out.append((i, j, "fuzzy", ""))


def find_pairs(recs):
    """(auto_edges, review_pairs): lists of (i, j, rule, key, similarity) with i < j, sorted, one row per pair."""
    found = []
    _key_pairs(recs, "pmid", found)
    _key_pairs(recs, "doi", found)
    _title_pairs(recs, found)
    _fuzzy_pairs(recs, found)
    best = {}
    for i, j, rule, key in found:
        if (i, j) not in best or RULE_ORDER.index(rule) < RULE_ORDER.index(best[(i, j)][0]):
            best[(i, j)] = (rule, key)
    pairs = [(i, j, rule, key, similarity(recs[i], recs[j])) for (i, j), (rule, key) in sorted(best.items())]
    auto = [p for p in pairs if p[2] in AUTO_RULES]
    review = [p for p in pairs if p[2] not in AUTO_RULES]
    # Title edges must not chain two PMIDs (or two PubMed records) into one cluster, as with a guideline
    # co-published in two journals: inside any such cluster every title edge goes to hand review instead.
    roots = cluster(len(recs), auto)
    bad = {root for root, idx in members(roots).items() if _conflict(recs, idx)}
    demoted = [p for p in auto if p[2] == "title" and roots[p[0]] in bad]
    auto = [p for p in auto if p not in demoted]
    review += [(i, j, "title-conflict", key, sim) for i, j, _rule, key, sim in demoted]
    roots = cluster(len(recs), auto)
    review = sorted(p for p in review if roots[p[0]] != roots[p[1]])
    return auto, review


def cluster(n, edges):
    """Union-find over edges; each record's root is the lowest index in its component."""
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for edge in edges:
        a, b = find(edge[0]), find(edge[1])
        if a != b:
            parent[max(a, b)] = min(a, b)
    return [find(i) for i in range(n)]


def _conflict(recs, idx):
    if len({recs[i]["pmid"] for i in idx if recs[i]["pmid"]}) > 1:
        return "two PMIDs"
    if sum(recs[i]["src"] == "pubmed" for i in idx) > 1:
        return "two PubMed records"
    return ""


def members(roots):
    groups = collections.defaultdict(list)
    for i, root in enumerate(roots):
        groups[root].append(i)
    return groups


def check_invariants(recs, roots, distinct_pairs):
    for _root, idx in sorted(members(roots).items()):
        problem = _conflict(recs, idx)
        if problem:
            raise DedupError("cluster holds %s: %s" % (problem, ", ".join(recs[i]["src_id"] for i in idx)))
    for i, j in distinct_pairs:
        if roots[i] == roots[j]:
            raise DedupError("pair decided distinct was merged through other records: %s, %s"
                             % (recs[i]["src_id"], recs[j]["src_id"]))


# ---- review file, record table, reference check, CLI ----

REVIEW_FIELDS = ["a_id", "b_id", "rule", "similarity", "decision", "reviewer", "note"] + [
    "%s_%s" % (side, f) for f in ("title", "year", "author", "journal", "type", "doi", "pmid") for side in "ab"]
DECISIONS = ("", "duplicate", "distinct")
RECORD_FIELDS = ["record_id", "in_pubmed", "in_embase", "pmid", "embase_an", "doi", "year", "first_author", "title",
                 "other_titles", "journal", "pub_type", "language", "abstract", "source_ids"]
LOG_FIELDS = ["record_id", "a_id", "b_id", "rule", "key"]
REF_FIELDS = ["ref_id", "pmid", "record_id", "in_pubmed", "in_embase", "other_matches", "status"]


def write_csv(path, fields, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def read_review(path):
    if not Path(path).exists():
        return {}
    with open(path, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    for row in rows:
        row["decision"] = (row.get("decision") or "").strip().lower()
        if row["decision"] not in DECISIONS:
            raise DedupError("unknown decision %r for %s / %s" % (row["decision"], row["a_id"], row["b_id"]))
    return {(row["a_id"], row["b_id"]): row for row in rows}


def review_rows(recs, pairs, previous):
    rows = []
    for i, j, rule, _key, sim in pairs:
        a, b = recs[i], recs[j]
        row = {"a_id": a["src_id"], "b_id": b["src_id"], "rule": rule, "similarity": sim}
        old = previous.get((a["src_id"], b["src_id"]), {})
        row.update({f: old.get(f, "") for f in ("decision", "reviewer", "note")})
        for side, r in (("a", a), ("b", b)):
            row.update({side + "_title": r["title"], side + "_year": r["year"], side + "_author": r["author"],
                        side + "_journal": r["journal"], side + "_type": r["pub_type"], side + "_doi": r["doi"],
                        side + "_pmid": r["pmid"]})
        rows.append(row)
    return rows


def _primary(recs, idx):
    pubmed = [i for i in idx if recs[i]["src"] == "pubmed"]
    if pubmed:
        return pubmed[0]
    return min(idx, key=lambda i: (-len(recs[i]["abstract"]), recs[i]["src_id"]))


def build_records(recs, roots):
    out = []
    for _root, idx in members(roots).items():
        idx = sorted(idx, key=lambda i: recs[i]["src_id"])
        p = recs[_primary(recs, idx)]
        local = p["src_id"].split(":", 1)[1]
        others = {}
        for i in idx:
            if recs[i]["tkey"] != p["tkey"]:
                others.setdefault(recs[i]["tkey"], recs[i]["title"])
        out.append({
            "record_id": ("PM" if p["src"] == "pubmed" else "EM") + local,
            "in_pubmed": int(any(recs[i]["src"] == "pubmed" for i in idx)),
            "in_embase": int(any(recs[i]["src"] == "embase" for i in idx)),
            "pmid": next((recs[i]["pmid"] for i in idx if recs[i]["pmid"]), ""),
            "embase_an": ";".join(recs[i]["src_id"].split(":", 1)[1] for i in idx if recs[i]["src"] == "embase"),
            "doi": p["doi"] or next((recs[i]["doi"] for i in idx if recs[i]["doi"]), ""),
            "year": p["year"], "first_author": p["author"], "title": p["title"],
            "other_titles": " || ".join(sorted(others.values())),
            "journal": p["journal"], "pub_type": p["pub_type"], "language": p["language"],
            "abstract": p["abstract"] or max((recs[i]["abstract"] for i in idx), key=len),
            "source_ids": ";".join(recs[i]["src_id"] for i in idx),
        })
    return sorted(out, key=lambda r: r["record_id"])


def check_references(records, ref_rows):
    title_index = collections.defaultdict(set)
    for r in records:
        for title in [r["title"]] + [t for t in r["other_titles"].split(" || ") if t]:
            title_index[title_key(title)].add(r["record_id"])
    results = []
    for ref in ref_rows:
        pmid = (ref.get("pmid") or "").strip()
        hits = [r for r in records if pmid and r["pmid"] == pmid]
        hit_ids = {r["record_id"] for r in hits}
        doi = norm_doi(ref["doi"]) if ref.get("doi") else ""
        related = {r["record_id"] for r in records if doi and r["doi"] == doi}
        related |= title_index.get(title_key(ref.get("title") or ""), set())
        row = {"ref_id": ref["ref_id"], "pmid": pmid, "record_id": ";".join(sorted(hit_ids)),
               "in_pubmed": hits[0]["in_pubmed"] if len(hits) == 1 else "",
               "in_embase": hits[0]["in_embase"] if len(hits) == 1 else "",
               "other_matches": ";".join(sorted(related - hit_ids))}
        if len(hits) != 1:
            row["status"] = "FAIL: %d records carry this PMID" % len(hits)
        elif not (hits[0]["in_pubmed"] and hits[0]["in_embase"]):
            row["status"] = "FAIL: not flagged in both sources"
        else:
            row["status"] = "ok"
        results.append(row)
    return results


def _sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return "\n".join(lines)


def summary(inputs, recs, records, edges, review, refs):
    n_pubmed = sum(r["src"] == "pubmed" for r in recs)
    both = sum(r["in_pubmed"] and r["in_embase"] for r in records)
    tally = collections.Counter((row["rule"], row["decision"]) for row in review)
    rules = sorted({rule for rule, _ in tally}, key=RULE_ORDER.index)
    no_abstract = sum(not r["abstract"] for r in records)
    ref_ok = sum(row["status"] == "ok" for row in refs)
    parts = [
        "# Deduplication summary (PubMed + Embase baseline)",
        "Generated by `python3 scripts/dedup.py`; rules in `docs/superpowers/plans/2026-10-01-screening-dedup.md`.",
        "## Inputs\n\n" + _table(["File", "Records", "SHA-256"], inputs),
        "## PRISMA counts\n\n" + _table(["Step", "Records"], [
            ("Identified: PubMed (MEDLINE)", n_pubmed), ("Identified: Embase (Ovid)", len(recs) - n_pubmed),
            ("Identified: total", len(recs)), ("Duplicates removed", len(recs) - len(records)),
            ("Records after deduplication", len(records))]),
        "## Source overlap\n\n" + _table(["Retrieved by", "Records"], [
            ("PubMed and Embase", both), ("PubMed only", sum(r["in_pubmed"] for r in records) - both),
            ("Embase only", sum(r["in_embase"] for r in records) - both)]),
        "## Merge edges by rule\n\n" + _table(["Rule", "Edges"], sorted(
            collections.Counter(e["rule"] for e in edges).items(), key=lambda kv: RULE_ORDER.index(kv[0]))),
        "## Hand review of near-duplicates (`dedup_review.csv`)\n\n" + _table(
            ["Rule", "Pairs", "Duplicate", "Distinct"],
            [(rule, sum(v for (r, _), v in tally.items() if r == rule), tally[(rule, "duplicate")],
              tally[(rule, "distinct")]) for rule in rules]
            + [("**all**", len(review), sum(v for (_, d), v in tally.items() if d == "duplicate"),
                sum(v for (_, d), v in tally.items() if d == "distinct"))]),
        "## Records without an abstract\n\n%d of %d records have no abstract (%d of them carry a PMID)." % (
            no_abstract, len(records), sum(not r["abstract"] and bool(r["pmid"]) for r in records)),
        "## Reference set (`search/reference_set.csv`)\n\n%d of %d reference reports map to exactly one record "
        "found in both PubMed and Embase.\n\n" % (ref_ok, len(refs))
        + _table(REF_FIELDS, [[row[f] for f in REF_FIELDS] for row in refs]),
    ]
    return "\n\n".join(parts) + "\n"


def _load(args):
    recs = load_pubmed(args.pubmed)
    pmids = [r["pmid"] for r in recs]
    if len(set(pmids)) != len(pmids):
        raise DedupError("PubMed export repeats a PMID")
    if args.pmid_list:
        listed = {line.strip() for line in Path(args.pmid_list).read_text(encoding="utf-8").splitlines()
                  if line.strip() and not line.startswith("#")}
        if listed != set(pmids):
            raise DedupError("PubMed export (%d) does not match the PMID list (%d)" % (len(pmids), len(listed)))
    embase = load_embase(args.embase)
    ans = [r["src_id"] for r in embase]
    if len(set(ans)) != len(ans):
        raise DedupError("Embase export repeats an accession number")
    inputs = [(args.pubmed, len(recs), _sha256(args.pubmed))]
    for path in args.embase:
        inputs.append((path, sum(1 for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
                                 if line.startswith("ER  -")), _sha256(path)))
    return recs + embase, inputs


def run(args):
    recs, inputs = _load(args)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    auto, pairs = find_pairs(recs)
    previous = read_review(out / "dedup_review.csv")
    review = review_rows(recs, pairs, previous)
    write_csv(out / "dedup_review.csv", REVIEW_FIELDS, review)
    stale = set(previous) - {(row["a_id"], row["b_id"]) for row in review}
    if stale:
        print("dropped %d review rows that no longer apply" % len(stale))
    pending = sum(not row["decision"] for row in review)
    print("%d records; %d auto-merge edges; %d review pairs, %d pending" % (len(recs), len(auto), len(review), pending))
    if pending:
        for name in ("records.csv", "dedup_log.csv", "dedup_summary.md"):
            if (out / name).exists():
                (out / name).unlink()
        print("decide every pending pair in %s, then re-run" % (out / "dedup_review.csv"))
        return 3
    manual = [(i, j, "manual", "", sim) for (i, j, _r, _k, sim), row in zip(pairs, review)
              if row["decision"] == "duplicate"]
    distinct = [(i, j) for (i, j, *_), row in zip(pairs, review) if row["decision"] == "distinct"]
    roots = cluster(len(recs), auto + manual)
    check_invariants(recs, roots, distinct)
    records = build_records(recs, roots)
    record_of = {}
    for r in records:
        for sid in r["source_ids"].split(";"):
            record_of[sid] = r["record_id"]
    edges = sorted(({"record_id": record_of[recs[i]["src_id"]], "a_id": recs[i]["src_id"], "b_id": recs[j]["src_id"],
                     "rule": rule, "key": key} for i, j, rule, key, _sim in auto + manual),
                   key=lambda e: (e["record_id"], e["a_id"], e["b_id"]))
    with open(args.refs, newline="", encoding="utf-8") as fh:
        refs = check_references(records, list(csv.DictReader(fh)))
    write_csv(out / "records.csv", RECORD_FIELDS, records)
    write_csv(out / "dedup_log.csv", LOG_FIELDS, edges)
    text = summary(inputs, recs, records, edges, review, refs)
    (out / "dedup_summary.md").write_text(text, encoding="utf-8")
    print(text)
    return 4 if any(row["status"] != "ok" for row in refs) else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pubmed", default=PUBMED)
    parser.add_argument("--pmid-list", default=PMID_LIST)
    parser.add_argument("--embase", nargs="+", default=sorted(glob.glob(EMBASE)))
    parser.add_argument("--refs", default=REFS)
    parser.add_argument("--out", default=OUT)
    args = parser.parse_args(argv)
    try:
        return run(args)
    except DedupError as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
