"""Risk-of-bias algorithms in code: RoB 2 (effect of assignment to intervention; guidance of 22 August 2019) and
ROBINS-I V2 (draft guidance of 20 November 2025), transcribed from the figures and tables in papers/methods/.

Each domain function walks its figure node by node and reads only the items on that path; answers to other items
are ignored. A missing, NA or unrecognised answer on the path raises ValueError naming the tool, domain and item.
An answer is recognised at a node when it is on one of the arrows leaving that node, so Y and PY (and N and PN) take
the same branch wherever the figure groups them. The algorithms give the tools' default judgements; both tools let
assessors override a default with a reason.
Page numbers are PDF page positions (they equal the printed page numbers in both documents).
"""

ROB2 = "RoB 2"
ROBINS = "ROBINS-I V2"

LOW, SOME, HIGH = "Low", "Some concerns", "High"
LOW_EXCEPT = "Low except for uncontrolled confounding"
MODERATE, SERIOUS, CRITICAL = "Moderate", "Serious", "Critical"

Y = ("Y", "PY")
N = ("N", "PN")
NI = ("NI",)
SY, WY = ("SY",), ("WY",)
SN, WN = ("SN",), ("WN",)


def _asker(tool, domain, answers):
    """ask(item, *groups) returns the answer to item, which must belong to one of the groups (the arrows leaving
    the figure node); otherwise ValueError."""
    def ask(item, *groups):
        accepted = sum(groups, ())
        value = (answers or {}).get(item)
        if value is None or value == "":
            raise ValueError("%s domain %s, item %s: no answer, but the algorithm needs it" % (tool, domain, item))
        if value not in accepted:
            raise ValueError("%s domain %s, item %s: answer %r is not one the algorithm takes here (%s)"
                             % (tool, domain, item, value, "/".join(accepted)))
        return value
    return ask


def _worst(levels, order):
    return max(levels, key=order.index)


# ---- RoB 2 ----

def _rob2_d1(ask):
    """Figure 1, p.20. The algorithm starts at 1.2 (allocation concealed)."""
    a12 = ask("1.2", Y, N, NI)
    if a12 in N:
        return HIGH
    if a12 in Y:
        if ask("1.1", Y, N, NI) in N:
            return SOME
        return SOME if ask("1.3", Y, N, NI) in Y else LOW  # 1.1 Y/PY/NI
    return HIGH if ask("1.3", Y, N, NI) in Y else SOME  # 1.2 NI


def _rob2_d2(ask):
    """Figure 2, p.33 (effect of assignment). Part 1 (2.1-2.5) and part 2 (2.6-2.7); the domain takes the worse."""
    a21, a22 = ask("2.1", Y, N, NI), ask("2.2", Y, N, NI)  # one node holds both questions
    if a21 in N and a22 in N:
        part1 = LOW
    else:
        a23 = ask("2.3", Y, N, NI)
        if a23 in N:
            part1 = LOW
        elif a23 in NI:
            part1 = SOME
        elif ask("2.4", Y, N, NI) in N:
            part1 = SOME
        else:  # 2.4 Y/PY/NI
            part1 = SOME if ask("2.5", Y, N, NI) in Y else HIGH
    if ask("2.6", Y, N, NI) in Y:
        part2 = LOW
    else:  # 2.6 N/PN/NI
        part2 = SOME if ask("2.7", Y, N, NI) in N else HIGH
    return _worst([part1, part2], [LOW, SOME, HIGH])


def _rob2_d3(ask):
    """Figure 4, p.48. 3.2 has no NI response."""
    if ask("3.1", Y, N, NI) in Y:
        return LOW
    if ask("3.2", Y, N) in Y:
        return LOW
    if ask("3.3", Y, N, NI) in N:
        return LOW
    return SOME if ask("3.4", Y, N, NI) in N else HIGH


def _rob2_d4(ask):
    """Figure 5, p.57. 4.2 N/PN leads to the upper 4.3 node (best level Low); 4.2 NI to the lower one (best level
    Some concerns)."""
    if ask("4.1", Y, N, NI) in Y:
        return HIGH
    a42 = ask("4.2", Y, N, NI)
    if a42 in Y:
        return HIGH
    best = LOW if a42 in N else SOME
    if ask("4.3", Y, N, NI) in N:
        return best
    if ask("4.4", Y, N, NI) in N:
        return best
    return SOME if ask("4.5", Y, N, NI) in N else HIGH


def _rob2_d5(ask):
    """Figure 7, p.67. The algorithm starts at the node holding 5.2 and 5.3; 5.1 is asked only when both are N/PN."""
    a52, a53 = ask("5.2", Y, N, NI), ask("5.3", Y, N, NI)
    if a52 in Y or a53 in Y:
        return HIGH
    if a52 in N and a53 in N:
        return LOW if ask("5.1", Y, N, NI) in Y else SOME
    return SOME  # at least one NI, neither Y/PY


ROB2_DOMAINS = {"1": _rob2_d1, "2": _rob2_d2, "3": _rob2_d3, "4": _rob2_d4, "5": _rob2_d5}


def rob2_domain(domain, answers):
    """Default RoB 2 judgement for one domain ("1".."5"): Low, Some concerns or High."""
    domain = str(domain)
    if domain not in ROB2_DOMAINS:
        raise ValueError("%s has no domain %r" % (ROB2, domain))
    return ROB2_DOMAINS[domain](_asker(ROB2, domain, answers))


def rob2_overall(domains):
    """Overall RoB 2 judgement (Table 1, p.4): High if any domain is High, otherwise Some concerns if any domain has
    some concerns, otherwise Low. Table 1 also allows High when several domains have some concerns "in a way that
    substantially lowers confidence in the result"; that is the assessors' judgement and is not coded here."""
    order = [LOW, SOME, HIGH]
    levels = []
    for d in sorted(ROB2_DOMAINS):
        level = (domains or {}).get(d)
        if level not in order:
            raise ValueError("%s overall: domain %s judgement %r is not one of %s" % (ROB2, d, level, "/".join(order)))
        levels.append(level)
    return _worst(levels, order)


# ---- ROBINS-I V2 ----

def robins_triage(answers):
    """Part B, p.9: "If the answer to either B2 or B3 is 'Yes' or 'Probably yes', the result should be considered to
    be at 'Critical risk of bias' and no further assessment is required." B2 is asked only if B1 is N/PN; B1 and B3
    are always read. Returns "Critical" or None (proceed to the domains)."""
    ask = _asker(ROBINS, "B (triage)", answers)
    critical = False
    if ask("B1", Y, N) in N:
        critical = ask("B2", Y, N) in Y
    if ask("B3", Y, N) in Y:
        critical = True
    return CRITICAL if critical else None


def _robins_d1(ask):
    """Domain 1 Variant A (intention-to-treat effect), flowchart p.20. Read order 1.1, 1.3, 1.2, 1.4; Variant A has no
    plain Low, its best level is Low except for concerns about uncontrolled confounding."""
    a11 = ask("1.1", Y, WN, SN, NI)
    if a11 in SN + NI:
        return CRITICAL if ask("1.4", Y, N) in Y else SERIOUS
    if ask("1.3", Y, N, NI) in Y:  # post-intervention variables controlled for: bottom 1.4, then bottom 1.2
        if ask("1.4", Y, N) in Y:
            return CRITICAL
        return SERIOUS if ask("1.2", Y, WN, SN, NI) in Y else CRITICAL  # SN/WN/NI
    a12 = ask("1.2", Y, WN, SN, NI)
    if a12 in SN + NI:
        return SERIOUS
    if a11 in Y and a12 in Y:  # upper 1.4
        return SERIOUS if ask("1.4", Y, N) in Y else LOW_EXCEPT
    return SERIOUS if ask("1.4", Y, N) in Y else MODERATE  # middle 1.4: 1.1 Y/PY with 1.2 WN, or 1.1 WN


def _robins_d2(ask):
    """Flowchart p.28. 2.1-2.3 lead to one of three 2.4 nodes (top, middle, bottom); each 2.4 node leads to one of
    three 2.5 nodes or to Critical; each step down the figure is one level worse."""
    if ask("2.1", Y, N, NI) in Y or ask("2.2", Y, N, NI) in Y:
        node = "top"
    else:
        a23 = ask("2.3", SY, WY, N, NI)
        node = "top" if a23 in SY else "bottom" if a23 in N else "middle"  # WY/NI: middle
    a24 = ask("2.4", SY, WY, N, NI)
    if node == "top":
        nxt = "top" if a24 in N else "bottom" if a24 in SY else "middle"
    elif node == "middle":
        if a24 in SY:
            return CRITICAL
        nxt = "middle" if a24 in N else "bottom"
    else:
        if a24 not in N:  # SY/WY/NI
            return CRITICAL
        nxt = "bottom"
    no_errors = ask("2.5", Y, N, NI) in N
    return {"top": (LOW, MODERATE), "middle": (MODERATE, SERIOUS),
            "bottom": (SERIOUS, CRITICAL)}[nxt][0 if no_errors else 1]


def _robins_d3(ask):
    """Flowchart p.32. Part A (3.1-3.2) and part B (3.3-3.5) each give Low, Moderate or Serious. Across A and B: all
    Low gives Low; at worst Moderate gives Moderate; at least one Serious goes on to 3.6-3.8."""
    a31 = ask("3.1", Y, WN, SN, NI)
    if a31 in Y:
        part_a = MODERATE if ask("3.2", Y, N, NI) in Y else LOW
    elif a31 in SN:
        part_a = SERIOUS
    else:  # WN/NI
        part_a = MODERATE
    a33 = ask("3.3", Y, N, NI)
    if a33 in N:
        part_b = LOW
    elif a33 in NI:
        part_b = MODERATE
    else:
        a34 = ask("3.4", Y, N, NI)
        if a34 in N:
            part_b = LOW
        elif a34 in NI:
            part_b = MODERATE
        else:
            part_b = SERIOUS if ask("3.5", Y, N, NI) in Y else MODERATE
    if SERIOUS not in (part_a, part_b):
        return _worst([part_a, part_b], [LOW, MODERATE])
    if ask("3.6", Y, N, NI) in Y:
        return MODERATE
    if ask("3.7", Y, N, NI) in Y:
        return MODERATE
    return CRITICAL if ask("3.8", Y, N, NI) in Y else SERIOUS


def _robins_d4(ask):
    """Flowchart p.38. One node holds 4.1-4.3. 4.7's response options (p.35) have no N, but its arrow to 4.10 is
    labelled N/PN/NI, so N is taken. Three 4.11 nodes: top (from 4.6 Y/PY), middle (WN/NI from 4.6, 4.9 or 4.10)
    and bottom (SN from 4.6, 4.9 or 4.10)."""
    complete = [ask(item, Y, N, NI) for item in ("4.1", "4.2", "4.3")]
    if all(a in Y for a in complete):
        return LOW
    if ask("4.4", Y, N, NI) not in N:  # complete case analysis: Y/PY/NI
        if ask("4.5", Y, N, NI) in N:
            return LOW
        a46 = ask("4.6", Y, WN, SN, NI)
        node = "top" if a46 in Y else "bottom" if a46 in SN else "middle"
    else:
        if ask("4.7", Y, N, NI) in Y:  # imputation
            if ask("4.8", Y, N, NI) not in Y:
                return SERIOUS
            method = ask("4.9", Y, WN, SN, NI)
        else:  # alternative method
            method = ask("4.10", Y, WN, SN, NI)
        if method in Y:
            return LOW
        node = "bottom" if method in SN else "middle"
    evidence = ask("4.11", Y, N) in Y
    return {"top": (MODERATE, LOW), "middle": (SERIOUS, MODERATE),
            "bottom": (CRITICAL, SERIOUS)}[node][1 if evidence else 0]


def _robins_d5(ask):
    """Flowchart p.41. 5.1 N/PN leads to the upper 5.2 node, 5.1 NI to the lower one (best level Moderate)."""
    a51 = ask("5.1", Y, N, NI)
    if a51 in Y:
        return SERIOUS
    if a51 in N:
        if ask("5.2", Y, N, NI) in N:
            return LOW
        a53 = ask("5.3", SY, WY, N, NI)
        return LOW if a53 in N else SERIOUS if a53 in SY else MODERATE  # WY/NI: Moderate
    if ask("5.2", Y, N, NI) in N:
        return MODERATE
    return SERIOUS if ask("5.3", SY, WY, N, NI) in SY else MODERATE  # WY/N/PN/NI: Moderate


def _robins_d6(ask):
    """Flowchart p.47. 6.2-6.4 (one node) are read only when 6.1 is N/PN/NI. The arrow "One Y/PY, or all NI" is
    taken before "At least one NI, but none Y/PY", so all three NI gives Serious."""
    if ask("6.1", Y, N, NI) in Y:
        return LOW
    selected = [ask(item, Y, N, NI) for item in ("6.2", "6.3", "6.4")]
    yes = sum(1 for a in selected if a in Y)
    if yes >= 2:
        return CRITICAL
    if yes == 1 or all(a in NI for a in selected):
        return SERIOUS
    if any(a in NI for a in selected):
        return MODERATE
    return LOW  # all N/PN


ROBINS_DOMAINS = {"1": _robins_d1, "2": _robins_d2, "3": _robins_d3, "4": _robins_d4, "5": _robins_d5,
                  "6": _robins_d6}


def robins_domain(domain, answers):
    """Default ROBINS-I V2 judgement for one domain ("1".."6"): Low (domains 2-6), Low except for uncontrolled
    confounding (domain 1 only), Moderate, Serious or Critical."""
    domain = str(domain)
    if domain not in ROBINS_DOMAINS:
        raise ValueError("%s has no domain %r" % (ROBINS, domain))
    return ROBINS_DOMAINS[domain](_asker(ROBINS, domain, answers))


def robins_overall(domains):
    """Overall ROBINS-I V2 judgement (table p.49; guidance note 17, p.48): the worst domain. Low except for
    uncontrolled confounding when domain 1 has that and every other domain is Low; V2 has no plain Low overall.
    The table also allows Serious when several domains are Moderate, and Critical when several are Serious; that is
    the assessors' judgement and is not coded here. A result found Critical at triage (part B) never reaches this."""
    order = [LOW, LOW_EXCEPT, MODERATE, SERIOUS, CRITICAL]
    levels = []
    for d in sorted(ROBINS_DOMAINS):
        allowed = order[1:] if d == "1" else [LOW] + order[2:]
        level = (domains or {}).get(d)
        if level not in allowed:
            raise ValueError("%s overall: domain %s judgement %r is not one of %s"
                             % (ROBINS, d, level, "/".join(allowed)))
        levels.append(level)
    return _worst(levels, order)  # domain 1 is never plain Low, so the best result is Low except ...
