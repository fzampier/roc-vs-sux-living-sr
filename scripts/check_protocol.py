"""Check the protocol Markdown for required PRISMA-P sections and leftover placeholders."""
import re
import sys
from pathlib import Path

REQUIRED = [
    "Registration", "Authors and contributions", "Amendments", "Support",
    "Rationale", "Objectives",
    "Eligibility criteria", "Information sources", "Search strategy",
    "Data management", "Selection process", "Data collection process", "Use of large language models",
    "Data items", "Outcomes and prioritisation", "Risk of bias in individual studies",
    "Data synthesis", "Meta-biases", "Confidence in cumulative evidence", "Living review plan",
    "Ethics and dissemination", "References",
]
PLACEHOLDER = re.compile(r"\b(TBD|TODO|FIXME|XXX)\b|\[insert|lorem ipsum", re.I)
HEADING = re.compile(r"^#{1,4}\s+(.+?)\s*(\{[^}]*\})?\s*$", re.M)


def headings(text):
    return [m.group(1).strip().lower() for m in HEADING.finditer(text)]


def check(text):
    have = set(headings(text))
    problems = ["missing section: %s" % h for h in REQUIRED if h.lower() not in have]
    for number, line in enumerate(text.splitlines(), 1):
        if PLACEHOLDER.search(line):
            problems.append("placeholder on line %d: %s" % (number, line.strip()[:80]))
    return problems


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    path = Path(args[0] if args else "protocol/protocol.md")
    problems = check(path.read_text(encoding="utf-8"))
    for problem in problems:
        print(problem)
    print("OK" if not problems else "%d problem(s)" % len(problems))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
