"""Recompute p-values from reported data, for the INSPECT-SR support files (protocol v1.1).

Plan docs/superpowers/plans/2026-10-06-fulltext-eligibility.md, Task 7. Standard library only: chi-square (with or
without Yates' correction) and Fisher's exact test for a 2x2 table given as events/total per group, Pearson's chi-square
for an r x c table of counts, and Student's or Welch's t-test from means, SDs and group sizes. The t distribution uses
the regularised incomplete beta function; the chi-square distribution its closed form for integer df. GRIM and
GRIMMER (INSPECT-SR check 4.8) test whether a printed mean, SD or percentage is possible for n integer values.
A mismatch with a published p-value is a fact for the assessors, not a judgement.
"""
import math
from fractions import Fraction


def chi2_2x2(a, n1, b, n2, yates=False):
    """(chi-square, p) for a/n1 events vs b/n2 events, 1 degree of freedom."""
    c, d, n = n1 - a, n2 - b, n1 + n2
    margins = (a + b) * (c + d) * n1 * n2
    if margins == 0:
        return 0.0, 1.0
    diff = abs(a * d - b * c)
    if yates:
        diff = max(0.0, diff - n / 2.0)
    x = n * diff ** 2 / margins
    return x, math.erfc(math.sqrt(x / 2.0))


def fisher_2x2(a, n1, b, n2, doubled=False):
    """Two-sided Fisher exact p: the sum over tables with the same margins at most as probable as the observed, or,
    if doubled, twice the smaller one-sided p (another two-sided convention some software prints)."""
    k, n = a + b, n1 + n2

    def prob(x):
        return math.comb(n1, x) * math.comb(n2, k - x) / math.comb(n, k)

    lo, hi = max(0, k - n2), min(k, n1)
    if doubled:
        return min(1.0, 2 * min(sum(prob(x) for x in range(lo, a + 1)), sum(prob(x) for x in range(a, hi + 1))))
    observed = prob(a)
    return min(1.0, sum(prob(x) for x in range(lo, hi + 1) if prob(x) <= observed * (1 + 1e-9)))


def chi2_p(x, df):
    """Upper-tail p of the chi-square distribution with integer df (closed form)."""
    if x <= 0:
        return 1.0
    half = x / 2.0
    if df % 2 == 0:
        term, total = 1.0, 1.0
        for k in range(1, df // 2):
            term *= half / k
            total += term
        return math.exp(-half) * total
    term, total = math.sqrt(x), 0.0
    for k in range(1, (df + 1) // 2):
        total += term
        term *= x / (2 * k + 1)
    return math.erfc(math.sqrt(half)) + math.sqrt(2.0 / math.pi) * math.exp(-half) * total


def chi2_rxc(table):
    """(Pearson chi-square, df, p) for an r x c table of counts; empty rows and columns are dropped."""
    rows = [r for r in table if sum(r)]
    cols = [j for j in range(len(rows[0])) if sum(r[j] for r in rows)]
    rows = [[r[j] for j in cols] for r in rows]
    n = float(sum(sum(r) for r in rows))
    col_tot = [sum(r[j] for r in rows) for j in range(len(cols))]
    x = sum((r[j] - sum(r) * col_tot[j] / n) ** 2 / (sum(r) * col_tot[j] / n)
            for r in rows for j in range(len(cols)))
    df = (len(rows) - 1) * (len(cols) - 1)
    return x, df, chi2_p(x, df) if df else 1.0


def _printed(value):
    """(exact value, half a unit of the last printed digit) from a number as printed, e.g. "8.96"."""
    text = str(value).strip()
    places = len(text.split(".")[1]) if "." in text else 0
    return Fraction(text), Fraction(1, 2 * 10 ** places), places


def _sums(mean, n):
    """Integer totals whose mean over n rounds to the printed mean (a half may round either way)."""
    m, h, _ = _printed(mean)
    return list(range(math.ceil((m - h) * n), math.floor((m + h) * n) + 1))


def grim(mean, n):
    """GRIM (check 4.8): (consistent, informative) for a printed mean of n integer values. Informative only when n
    is below 10 to the number of printed decimals; otherwise every printed mean is possible."""
    return bool(_sums(mean, n)), n < 10 ** _printed(mean)[2]


def grim_percent(percent, n):
    """GRIM for a printed percentage of n participants: (consistent, informative)."""
    p, h, places = _printed(percent)
    k = range(math.ceil((p - h) * n / 100), math.floor((p + h) * n / 100) + 1)
    return bool(k), n < 10 ** (places + 2)


def grimmer(mean, sd, n):
    """GRIMMER (check 4.8): (consistent, informative) for a printed mean and sample SD of n integer values. Needs a
    GRIM-consistent total T and an integer sum of squares Q, with Q and T of the same parity, whose SD rounds to the
    printed SD."""
    s, hs, _ = _printed(sd)
    low, high = max(Fraction(0), s - hs), s + hs
    width = (n - 1) * (high ** 2 - low ** 2)
    consistent = False
    for total in _sums(mean, n):
        q_low = math.ceil((n - 1) * low ** 2 + Fraction(total ** 2, n))
        q_high = math.floor((n - 1) * high ** 2 + Fraction(total ** 2, n))
        if any(q % 2 == total % 2 for q in range(q_low, min(q_high, q_low + 1) + 1)):
            consistent = True
            break
    return consistent, grim(mean, n)[1] or width < 2


def _betacf(a, b, x):
    tiny, c, d = 1e-300, 1.0, 1.0 - (a + b) * x / (a + 1.0)
    d = 1.0 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 1000):
        m2 = 2 * m
        for aa in (m * (b - m) * x / ((a + m2 - 1) * (a + m2)), -(a + m) * (a + b + m) * x / ((a + m2) * (a + m2 + 1))):
            d = 1.0 + aa * d
            d = 1.0 / (d if abs(d) > tiny else tiny)
            c = 1.0 + aa / c
            c = c if abs(c) > tiny else tiny
            h *= d * c
        if abs(d * c - 1.0) < 1e-12:
            break
    return h


def betainc(a, b, x):
    """Regularised incomplete beta I_x(a, b)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    front = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x))
    if x < (a + 1) / (a + b + 2):
        return front * _betacf(a, b, x) / a
    return 1.0 - front * _betacf(b, a, 1 - x) / b


def t_p(t, df):
    """Two-sided p for Student's t with df degrees of freedom."""
    return betainc(df / 2.0, 0.5, df / (df + t * t))


def t_test(m1, s1, n1, m2, s2, n2, welch=False):
    """(t, df, two-sided p) from summary statistics; pooled variance unless welch."""
    v1, v2 = s1 ** 2 / n1, s2 ** 2 / n2
    if welch:
        se = math.sqrt(v1 + v2)
        df = (v1 + v2) ** 2 / (v1 ** 2 / (n1 - 1) + v2 ** 2 / (n2 - 1))
    else:
        df = n1 + n2 - 2
        pooled = ((n1 - 1) * s1 ** 2 + (n2 - 1) * s2 ** 2) / df
        se = math.sqrt(pooled * (1.0 / n1 + 1.0 / n2))
    t = (m1 - m2) / se
    return t, df, t_p(t, df)
