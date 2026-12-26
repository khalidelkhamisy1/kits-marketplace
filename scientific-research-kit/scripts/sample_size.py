#!/usr/bin/env python3
"""sample_size.py - how many animals, samples or patients per group, and the power a given number has. Standard library only.

designs and what each needs:
  two-means     --d 0.8                 two separate groups, d = difference / standard deviation
                or --diff 5 --sd 6
  paired        --d 0.6                 before and after in the same subjects, d = mean change / SD of the changes
  anova         --f 0.4 --groups 4      three or more separate groups, one-way
                or --means 10,12,15,15 --sd 4
  proportions   --p1 0.30 --p2 0.15     two separate groups, yes/no outcome
  correlation   --r 0.4
  survival      --hr 0.6 --events-rate 0.5    events-rate = share of all subjects expected to have the event
common:         [--power 0.80] [--alpha 0.05] [--dropout 0.10] [--comparisons 1] [--n 10] [--save sample-size.json] [--source "where the effect size comes from"]

--comparisons k divides alpha by k (Bonferroni) when k comparisons are all primary. --n gives the power for that n per group.
The answer is only as good as the effect size. Take it from a paper or a pilot, use the smallest effect that matters,
and have a statistician read the design: repeated measures, clusters (litter, cage, ward) and unequal groups need more than this.

Usage:  python sample_size.py <design> ...        python sample_size.py --check sample-size.json        python sample_size.py --selftest
"""
import json, math, os, sys
from statistics import NormalDist
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kitlib import read, utf8, write

Z = NormalDist()


def betainc(a, b, x):
    """Regularised incomplete beta function (continued fraction)."""
    if x <= 0 or x >= 1:
        return 0.0 if x <= 0 else 1.0
    front = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x))
    if x > (a + 1) / (a + b + 2):
        return 1 - betainc(b, a, 1 - x)
    tiny, c, d = 1e-300, 1.0, 1 - (a + b) * x / (a + 1)
    d = 1 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 1000):
        for num in (m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m)), -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1))):
            d = 1 + num * d; d = 1 / (d if abs(d) > tiny else tiny)
            c = 1 + num / c; c = c if abs(c) > tiny else tiny
            h *= d * c
        if abs(d * c - 1) < 1e-13:
            break
    return front * h / a


def f_cdf(x, d1, d2):
    return betainc(d1 / 2, d2 / 2, d1 * x / (d1 * x + d2))


def f_crit(alpha, d1, d2):
    lo, hi = 0.0, 1.0
    while f_cdf(hi, d1, d2) < 1 - alpha:
        hi *= 2
    for _ in range(100):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f_cdf(mid, d1, d2) < 1 - alpha else (lo, mid)
    return hi


def f_power(lam, d1, d2, alpha):
    """1 - CDF of the noncentral F at the critical value: a Poisson mixture of beta functions."""
    x = f_crit(alpha, d1, d2)
    y, half, total = d1 * x / (d1 * x + d2), lam / 2, 0.0
    lo = max(0, int(half - 12 * math.sqrt(half + 1)) - 5)
    for j in range(lo, int(half + 12 * math.sqrt(half + 1)) + 30):
        total += math.exp(-half + j * math.log(half) - math.lgamma(j + 1) if half > 0 else (0 if j == 0 else -1e9)) * betainc(d1 / 2 + j, d2 / 2, y)
    return 1 - total


def power(design, o, n, alpha):
    if design == "two-means":
        return f_power(n * o["d"] ** 2 / 2, 1, 2 * n - 2, alpha)
    if design == "paired":
        return f_power(n * o["d"] ** 2, 1, n - 1, alpha)
    if design == "anova":
        k = o["groups"]
        return f_power(o["f"] ** 2 * n * k, k - 1, k * (n - 1), alpha)
    z = Z.inv_cdf(1 - alpha / 2)
    if design == "proportions":
        p, q = o["p1"], o["p2"]
        m = (p + q) / 2
        n = max(math.sqrt(n) - 1 / (abs(p - q) * math.sqrt(n)), 1e-9) ** 2    # Fleiss continuity correction: close to Fisher's exact test
        return Z.cdf((abs(p - q) * math.sqrt(n) - z * math.sqrt(2 * m * (1 - m))) / math.sqrt(p * (1 - p) + q * (1 - q)))
    if design == "correlation":
        return Z.cdf(math.atanh(abs(o["r"])) * math.sqrt(max(n - 3, 0)) - z)
    if design == "survival":
        return Z.cdf(abs(math.log(o["hr"])) * math.sqrt(2 * n * o["events-rate"]) / 2 - z)
    raise ValueError("unknown design: " + design)


def solve(design, o, want, alpha):
    lo = 4 if design == "correlation" else 2
    hi = lo
    while power(design, o, hi, alpha) < want:
        hi *= 2
        if hi > 5_000_000:
            raise ValueError("the effect is too small for any realistic study")
    while lo < hi:
        mid = (lo + hi) // 2
        lo, hi = (lo, mid) if power(design, o, mid, alpha) >= want else (mid + 1, hi)
    return hi


NEED = {"two-means": ["d"], "paired": ["d"], "anova": ["f", "groups"], "proportions": ["p1", "p2"], "correlation": ["r"], "survival": ["hr", "events-rate"]}


def compute(design, o):
    o = dict(o)
    if design not in NEED:
        raise ValueError("design must be one of: " + ", ".join(NEED))
    if design in ("two-means", "paired") and "d" not in o and "diff" in o and "sd" in o:
        o["d"] = abs(o["diff"]) / o["sd"]
    if design == "anova" and "f" not in o and "means" in o and "sd" in o:
        m = o["means"]; g = sum(m) / len(m)
        o["f"] = math.sqrt(sum((x - g) ** 2 for x in m) / len(m)) / o["sd"]; o["groups"] = len(m)
    miss = [k for k in NEED[design] if k not in o]
    if miss:
        raise ValueError(f"{design} needs --" + ", --".join(miss))
    alpha0, want, drop, k = o.get("alpha", 0.05), o.get("power", 0.8), o.get("dropout", 0.0), int(o.get("comparisons", 1))
    if not (0 < alpha0 < 0.5 and 0.5 <= want < 1 and 0 <= drop < 0.9 and k >= 1):
        raise ValueError("alpha 0-0.5, power 0.5-1, dropout 0-0.9 as fractions, comparisons 1 or more")
    if design == "anova" and (o["groups"] < 2 or o["groups"] != int(o["groups"])) or design == "survival" and not (0 < o["events-rate"] <= 1 and o["hr"] > 0 and o["hr"] != 1) \
            or design == "correlation" and not 0 < abs(o["r"]) < 1 or design == "proportions" and not (0 < o["p1"] < 1 and 0 < o["p2"] < 1 and o["p1"] != o["p2"]) \
            or design in ("two-means", "paired") and not o["d"] or design == "anova" and not o["f"]:
        raise ValueError("an effect size is out of range or zero")
    if "groups" in o:
        o["groups"] = int(o["groups"])
    alpha = alpha0 / k
    n = solve(design, o, want, alpha)
    groups = {"paired": 1, "correlation": 1}.get(design, o.get("groups", 2))
    recruit = math.ceil(n / (1 - drop) - 1e-9)
    out = {"n per group": n, "recruit per group": recruit, "groups": groups, "recruit in total": recruit * groups,
           "alpha used": round(alpha, 6), "power reached": round(power(design, o, n, alpha), 4)}
    if design in ("two-means", "paired", "anova"):
        out["effect size"] = round(o["f"] if design == "anova" else o["d"], 4)
    if "n" in o:
        out["power with n = %d" % o["n"]] = round(power(design, o, int(o["n"]), alpha), 4)
    return out


def selftest():
    c = lambda design, **o: compute(design, o)["n per group"]
    # reference values: Cohen 1988 tables / G*Power
    assert c("two-means", d=0.5) == 64 and c("two-means", d=0.8) == 26 and c("two-means", d=0.2) == 394
    assert c("two-means", d=0.5, power=0.9) == 86 and c("paired", d=0.5) == 34
    assert c("anova", f=0.25, groups=4) == 45 and c("anova", f=0.4, groups=3) == 22
    assert c("correlation", r=0.3) == 85, c("correlation", r=0.3)
    assert abs(c("proportions", p1=0.3, p2=0.15) - 134) <= 1, c("proportions", p1=0.3, p2=0.15)   # 121 uncorrected, 134 corrected
    assert abs(2 * c("survival", hr=0.6, **{"events-rate": 0.5}) * 0.5 - 121) <= 1                # Schoenfeld: 121 events
    assert compute("two-means", {"diff": 5, "sd": 10})["n per group"] == 64
    assert compute("two-means", {"d": 0.5, "dropout": 0.1})["recruit per group"] == 72
    assert compute("two-means", {"d": 0.5, "comparisons": 3})["n per group"] > 80
    try:
        compute("two-means", {"d": 0}); raise SystemExit("zero effect accepted")
    except ValueError:
        pass
    print("sample_size selftest ok")
    return 0


def main(argv):
    utf8()
    if "--selftest" in argv:
        return selftest()
    if argv[:1] == ["--check"] and len(argv) == 2:
        s = json.loads(read(argv[1]))
        same = compute(s["design"], s["input"]) == s["result"]
        print("sample size: same answer when calculated again" if same else "sample size: the saved numbers do not match their inputs")
        return 0 if same else 1
    if not argv or argv[0].startswith("--") or len(argv) % 2 == 0:
        print(__doc__); return 2
    o, save, source = {}, None, ""
    try:
        for k, v in zip(argv[1::2], argv[2::2]):
            k = k.lstrip("-")
            if k == "save": save = v
            elif k == "source": source = v
            elif k == "means": o[k] = [float(x) for x in v.split(",")]
            elif k in {"d", "diff", "sd", "f", "groups", "p1", "p2", "r", "hr", "events-rate", "power", "alpha", "dropout", "comparisons", "n"}: o[k] = float(v)
            else: raise ValueError("unknown option --" + k)
        res = compute(argv[0], o)
    except ValueError as e:
        print(f"cannot calculate: {e}"); return 2
    for k, v in res.items():
        print(f"{k}: {v}")
    if argv[0] == "anova":
        print("note: this is enough to see that the groups differ somewhere. If the question is each treatment against one control, use two-means "
              "with --comparisons <number of treatments>; it asks for more subjects")
    if save:
        if not source:
            print("not saved: add --source with the paper, card or pilot the effect size comes from"); return 1
        write(save, json.dumps({"design": argv[0], "input": o, "result": res, "effect size source": source}, indent=1, ensure_ascii=False))
        print("saved " + save)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
