"""Synthesis check: independent check of analysis/output/rct_results.csv by numerical integration (stdlib only).

Symmetric binomial-normal model: logit p = alpha_i -/+ theta_i/2, alpha_i ~ N(0, 2.5^2), theta_i ~ N(mu, tau^2).
Per trial, L_i(theta) = int Bin(data | alpha, theta) N(alpha; 0, 2.5^2) d alpha on a theta grid; then
M_i(mu, tau) = int L_i(theta) N(theta; mu, tau^2) d theta; posterior(mu, tau) = prior * prod M_i. One trial: theta = mu.
Also checks, against the raw counts, the OR's direction against the pooled crude proportions, and flags a fit not
accepted. A difference above 3% on the log scale is flagged.
Usage: python3 scripts/rct_grid_check.py > analysis/output/rct_grid_check.txt
"""
import csv
import math
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
arms = list(csv.DictReader(open(root / "analysis/data/rct_arms.csv")))
manifest = list(csv.DictReader(open(root / "analysis/data/analyses.csv")))
results = {r["analysis"]: r for r in csv.DictReader(open(root / "analysis/output/rct_results.csv"))}
turner = {r["outcome"]: r for r in csv.DictReader(open(root / "analysis/data/turner_priors.csv"))}

A = [-16 + i * 0.05 for i in range(441)]          # alpha: -16 to 6
TH = [-6 + i * 0.05 for i in range(241)]           # theta: -6 to 6
MU = TH                                            # mu on the same grid
TAU = [0.01 + i * 0.05 for i in range(60)]         # tau: up to 3


def log1pexp(x):
    return x + math.log1p(math.exp(-x)) if x > 0 else math.log1p(math.exp(x))


def loglik(e, n, logit):
    return e * logit - n * log1pexp(logit)


def trial(a, study, counts):
    rows = [r for r in arms if r["study"] == study and r["outcome"] == a["outcome"] and r["counts"] == counts]
    by = {r["agent"]: (int(r["events"]), int(r["total"])) for r in rows}
    return by["rocuronium"], by["succinylcholine"]


cache = {}


def L(roc, sux):
    """log L_i(theta) on TH, alpha integrated out."""
    if (roc, sux) in cache:
        return cache[(roc, sux)]
    pa = [-x * x / (2 * 2.5 ** 2) for x in A]
    out = []
    for t in TH:
        v = [pa[j] + loglik(roc[0], roc[1], x + t / 2) + loglik(sux[0], sux[1], x - t / 2) for j, x in enumerate(A)]
        m = max(v)
        out.append(m + math.log(sum(math.exp(y - m) for y in v)))
    cache[(roc, sux)] = out
    return out


def median_from(grid, w):
    """median with each point's mass spread evenly over its cell"""
    h = grid[1] - grid[0]
    s = sum(w)
    c = 0.0
    for x, y in zip(grid, w):
        if c + y >= s / 2:
            return x - h / 2 + (s / 2 - c) / y * h
        c += y


joint_cache = {}


def joint(key, logs):
    """prod_i M_i(mu, tau) on TAU x MU (scaled), theta_i integrated out with a normalised kernel."""
    if key in joint_cache:
        return joint_cache[key]
    dth = TH[1] - TH[0]
    lik = [[math.exp(x - max(l)) for x in l] for l in logs]
    out = []
    for tau in TAU:
        half = int(6 * tau / dth) + 1
        kern = [math.exp(-(o * dth) ** 2 / (2 * tau * tau)) for o in range(-half, half + 1)]
        ks = sum(kern)
        kern = [k / ks for k in kern]
        row = [1.0] * len(MU)
        for li in lik:
            for j in range(len(MU)):
                acc = 0.0
                for o, kv in enumerate(kern):
                    idx = j + o - half
                    if 0 <= idx < len(TH):
                        acc += li[idx] * kv
                row[j] *= acc
        out.append(row)
    joint_cache[key] = out
    return out


def check(a):
    studies, counts = a["studies"].split(";"), a["counts"].split(";")
    data = [trial(a, s, c) for s, c in zip(studies, counts)]
    logs = [L(*d) for d in data]
    mu_sd = float(a["mu_sd"])
    if a["model"] == "fixed":
        lp = [logs[0][j] - MU[j] ** 2 / (2 * mu_sd ** 2) for j in range(len(MU))]
        m = max(lp)
        return math.exp(median_from(MU, [math.exp(x - m) for x in lp]))
    # tau prior (density on tau)
    if a["tau_prior"] == "half_normal":
        s = float(a["tau_scale"])
        ptau = [-t * t / (2 * s * s) for t in TAU]
    else:
        tm, ts = float(turner[a["outcome"]]["log_tau2_mean"]) / 2, float(turner[a["outcome"]]["log_tau2_sd"]) / 2
        ptau = [-math.log(t) - (math.log(t) - tm) ** 2 / (2 * ts * ts) for t in TAU]
    like = joint(tuple(data), logs)
    post_mu = [0.0] * len(MU)
    for it in range(len(TAU)):
        for j in range(len(MU)):
            post_mu[j] += like[it][j] * math.exp(ptau[it] - MU[j] ** 2 / (2 * mu_sd ** 2))
    return math.exp(median_from(MU, post_mu))


def crude(a):
    studies, counts = a["studies"].split(";"), a["counts"].split(";")
    data = [trial(a, s, c) for s, c in zip(studies, counts)]
    er = sum(d[0][0] for d in data) / sum(d[0][1] for d in data)
    es = sum(d[1][0] for d in data) / sum(d[1][1] for d in data)
    zero = [s for s, d in zip(studies, data) if d[0][0] == 0 and d[1][0] == 0]
    return er, es, zero


bad = []
print("%-42s %8s %8s %6s  %s" % ("analysis", "brms", "grid", "diff", "crude roc vs sux"))
for a in manifest:
    if a["status"] != "run" or a["model"] not in ("fixed", "random"):
        continue
    r = results.get(a["analysis"])
    if r is None:
        bad.append(a["analysis"] + ": no result")
        continue
    g = check(a)
    b = float(r["or_median"])
    er, es, zero = crude(a)
    flag = ""
    if abs(math.log(b / g)) > 0.03:
        flag += " GRID"
    if (er - es) * (b - 1) < 0 and abs(b - 1) > 0.02:
        flag += " DIRECTION"
    if r["accepted"] != "TRUE":
        flag += " NOT-ACCEPTED"
    print("%-42s %8.3f %8.3f %6.3f  %.4f vs %.4f%s%s" % (a["analysis"], b, g, b - g, er, es,
                                                      " zero:" + ",".join(zero) if zero else "", flag))
    if flag:
        bad.append(a["analysis"] + flag)
print("\nflags:", bad or "none")
