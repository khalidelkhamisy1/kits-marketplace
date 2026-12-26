#!/usr/bin/env python3
"""analyse.py - run the tests written in the analysis plan, and nothing else. The plan is locked before the data are opened.

plan.json:
 {"alpha": 0.05, "unit": "rat", "correction": "holm",
  "analyses": [{"id": "A1", "role": "primary", "question": "...", "test": "welch_t", "outcome": "sleep", "group": "arm", "groups": ["Control", "Caffeine"]}]}
unit = the column of the thing that was randomised. The same unit twice in one analysis stops it, unless "average_unit": true.

tests, two groups       welch_t, mann_whitney, paired_t, wilcoxon (paired tests match rows by unit)
three or more groups    anova (+ tukey, or "control": "Control" for dunnett), welch_anova, kruskal (+ pairwise Mann-Whitney, Holm)
counts                  chi_square, fisher (2 x 2). A 2 x 2 table needs "positive": the outcome being counted, for example "died"
two numbers             pearson, spearman  ("outcome" and "with")

lock    writes the plan's fingerprint to plan.lock.json, once. A later change is allowed only as an analysis with
        "role": "exploratory" and "added": "why", and is reported as such.
run     writes results.json and results.md with n, group summaries, effect size, interval, p and adjusted p.
        "Primary" analyses are corrected together (Holm); the program also prints what the test assumes.
check   runs everything again and compares it with results.json.

A p value does not say that the design was right. Repeated measures over time, litters or cages, dose-response curves,
survival curves and missing data need a statistician.

Usage:  python analyse.py lock <plan.json>
        python analyse.py run|check <plan.json> <data.csv> [--decisions decisions.csv]
        python analyse.py --selftest
Needs scipy 1.11 or newer and numpy (ask before installing: pip install scipy numpy).
"""
import json, math, os, re, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kitlib import GAP, filled, number, read, rows, today, utf8, write

TWO = {"welch_t", "mann_whitney", "paired_t", "wilcoxon"}
MANY = {"anova", "welch_anova", "kruskal"}
ASSUME = {"welch_t": "values in each group roughly bell-shaped, or n of about 30 or more; spreads may differ",
          "mann_whitney": "independent values; it compares ranks, not means", "paired_t": "the differences roughly bell-shaped",
          "wilcoxon": "the differences roughly symmetric", "anova": "bell-shaped values and similar spread in all groups",
          "welch_anova": "bell-shaped values; spreads may differ", "kruskal": "independent values; it compares ranks, not means",
          "chi_square": "expected count of 5 or more in the cells", "fisher": "independent subjects", "pearson": "a straight-line relation without outliers",
          "spearman": "a relation that only rises or only falls"}


class Stop(ValueError):
    pass


def core(plan):
    """The locked part: everything except analyses honestly marked as added later."""
    return json.dumps({"alpha": plan.get("alpha", 0.05), "unit": plan.get("unit"), "correction": plan.get("correction", "holm"),
                       "analyses": [a for a in plan["analyses"] if not (a.get("role") == "exploratory" and a.get("added"))]}, sort_keys=True)


def lock_path(p):
    return os.path.join(os.path.dirname(os.path.abspath(p)), "plan.lock.json")


def lock(path):
    import hashlib
    plan = json.loads(read(path))
    ids = [a.get("id") for a in plan["analyses"]]
    if not plan.get("unit"):
        raise Stop('the plan needs "unit": the column of the animal, patient or dish that was randomised')
    if not any(a.get("role") == "primary" for a in plan["analyses"]) or len(set(ids)) < len(ids) or None in ids:
        raise Stop("the plan needs different ids and at least one primary analysis")
    for a in plan["analyses"]:
        if a.get("test") not in ASSUME or not a.get("question"):
            raise Stop(f"{a.get('id')}: needs a question and a test from the list")
    if os.path.exists(lock_path(path)):
        raise Stop("the plan is already locked. Add new analyses as exploratory, with the reason in \"added\"")
    write(lock_path(path), json.dumps({"date": today(), "sha256": hashlib.sha256(core(plan).encode()).hexdigest()}))
    print("plan locked")


def locked(path):
    import hashlib
    if not os.path.exists(lock_path(path)):
        raise Stop("lock the plan first: python analyse.py lock plan.json")
    if json.loads(read(lock_path(path)))["sha256"] != hashlib.sha256(core(json.loads(read(path))).encode()).hexdigest():
        raise Stop("the plan was changed after it was locked. Put it back, and add the new test as exploratory")
    return json.loads(read(path))


def apply_decisions(data, dec):
    out, drop = [dict(r) for r in data], set()
    for d in dec:
        i, c, what = (number(d.get("row", "")) or 0), d.get("column", "").lower(), d.get("decision", "").lower()
        if what not in ("keep", "correct", "exclude") or not filled(d.get("reason")) or not filled(d.get("by")) or not 2 <= i < len(out) + 2 \
                or c != "row" and c not in out[int(i) - 2] or what == "correct" and (c == "row" or not d.get("new value")):
            raise Stop(f"decisions.csv, row {d.get('row')} {c}: needs a real row and column, a decision, a reason, a name, and a new value when it corrects")
        if what == "correct":
            out[int(i) - 2][c] = d["new value"]
        elif what == "exclude" and c == "row":
            drop.add(int(i) - 2)
        elif what == "exclude":
            out[int(i) - 2][c] = ""
    return [r for i, r in enumerate(out) if i not in drop]


def cell(a, r, c):
    """The number in a cell, or None for a gap. A word or '<0.5' is not a gap: leaving it out would shift the mean."""
    x = number(r[c])
    if x is None and r[c].lower() not in GAP:
        raise Stop(f"{a['id']}: '{r[c]}' in column {c} is not a number. Decide on it in decisions.csv. Values below a detection limit need a statistician")
    return x


def others(a, data, g, names):
    """Rows whose group is not in this analysis: counted. A name that differs only by capitals or spaces is a typing mistake."""
    flat, n = {re.sub(r"\W", "", x.lower()): x for x in names}, {}
    for r in data:
        if r[g] and r[g] not in names:
            key = re.sub(r"\W", "", r[g].lower())
            if key in flat:
                raise Stop(f"{a['id']}: group '{r[g]}' looks like '{flat[key]}' written in another way. Correct it")
            n[r[g]] = n.get(r[g], 0) + 1
    return n


def values(data, a, unit):
    """{group: {unit: value}} for a numeric outcome; missing cells are counted, never filled."""
    col, g = a["outcome"].lower(), a["group"].lower()
    for c in (col, g, unit):
        if c not in data[0]:
            raise Stop(f"{a['id']}: no column '{c}' in the data")
    names = a.get("groups") or sorted({r[g] for r in data if r[g]})
    others(a, data, g, names)
    out, miss, many = {n: {} for n in names}, 0, {}
    for r in data:
        if r[g] not in out:
            continue
        x = cell(a, r, col)
        if x is None:
            miss += 1; continue
        if not r[unit]:
            raise Stop(f"{a['id']}: a row has no {unit}")
        many.setdefault((r[g], r[unit]), []).append(x)
    if any(len(v) > 1 for v in many.values()) and not a.get("average_unit"):
        raise Stop(f"{a['id']}: the same {unit} appears more than once. Repeated measures of one {unit} are not separate subjects. "
                   'Use one value each, or write "average_unit": true to use the mean per unit')
    if a["test"] not in ("paired_t", "wilcoxon") and len({u for _, u in many}) < len(many):
        raise Stop(f"{a['id']}: the same {unit} is in more than one group. {a['test']} is for separate subjects: use a paired test for two "
                   "conditions; three or more conditions on the same subjects need a statistician")
    for (n, u), v in many.items():
        out[n][u] = sum(v) / len(v)
    small = [n for n, v in out.items() if len(v) < 3]
    if small:
        raise Stop(f"{a['id']}: fewer than 3 values in {', '.join(small)}")
    return out, miss


def rnd(x, k=6):
    return None if x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x))) else float(f"{float(x):.{k}g}")


def summary(g):
    import numpy as np
    return {n: {"n": len(v), "mean": rnd(np.mean(list(v.values()))), "sd": rnd(np.std(list(v.values()), ddof=1)),
                "median": rnd(np.median(list(v.values()))), "q1": rnd(np.percentile(list(v.values()), 25)), "q3": rnd(np.percentile(list(v.values()), 75))} for n, v in g.items()}


def holm(ps):
    order, out, top = sorted(range(len(ps)), key=lambda i: ps[i]), [0] * len(ps), 0
    for k, i in enumerate(order):
        top = max(top, min(1, ps[i] * (len(ps) - k))); out[i] = top
    return out


def one(a, data, unit, alpha):
    import numpy as np
    from scipy import stats as st
    t, res, conf = a["test"], {}, 1 - alpha
    if t in TWO | MANY:
        g, miss = values(data, a, unit)
        names = list(g)
        if t in TWO and len(names) != 2:
            raise Stop(f"{a['id']}: {t} needs exactly two groups")
        if t in MANY and len(names) < 3:
            raise Stop(f"{a['id']}: {t} needs three groups or more")
        x = [np.array(list(g[n].values())) for n in names]
        if all(np.ptp(v) == 0 for v in x):
            raise Stop(f"{a['id']}: every group has one constant value")
        res.update(missing=miss, groups=summary(g))
        out_of = others(a, data, a["group"].lower(), names)
        if out_of:
            res["rows of other groups, not used here"] = ", ".join(f"{n}: {c}" for n, c in out_of.items())
        floor = {"mann_whitney": lambda: 2 / math.comb(sum(map(len, x)), len(x[0])),
                 "wilcoxon": lambda: 2 / 2 ** len([u for u in g[names[0]] if u in g[names[1]]]),
                 "kruskal": lambda: min(2 / math.comb(len(p) + len(q), len(p)) for i, p in enumerate(x) for q in x[:i]) * len(x) * (len(x) - 1) / 2}.get(t, lambda: 0)()
        if floor > alpha:
            res["warning"] = f"with so few subjects {'the pairs below' if t == 'kruskal' else 'this test'} can never reach P < {alpha:g} (the lowest possible is {floor:.2g}). The result says nothing for or against an effect"
        if t in ("paired_t", "wilcoxon"):
            both = [u for u in g[names[0]] if u in g[names[1]]]
            if len(both) < 3:
                raise Stop(f"{a['id']}: fewer than 3 pairs")
            d = np.array([g[names[1]][u] - g[names[0]][u] for u in both])
            res["pairs"], res["unpaired left out"] = len(both), len(g[names[0]]) + len(g[names[1]]) - 2 * len(both)
            if t == "paired_t":
                r = st.ttest_1samp(d, 0); ci = r.confidence_interval(conf)
                res.update(statistic=rnd(r.statistic), df=len(d) - 1, p=rnd(r.pvalue), effect={"name": f"mean change, {names[1]} minus {names[0]}", "value": rnd(d.mean()),
                           "low": rnd(ci.low), "high": rnd(ci.high)}, standardised={"name": "dz", "value": rnd(d.mean() / d.std(ddof=1)) if d.std(ddof=1) else None})
            else:
                r = st.wilcoxon(d)
                res.update(statistic=rnd(r.statistic), p=rnd(r.pvalue), effect={"name": f"median change, {names[1]} minus {names[0]}", "value": rnd(np.median(d))})
        elif t == "welch_t":
            r = st.ttest_ind(x[1], x[0], equal_var=False); ci = r.confidence_interval(conf)
            s = math.sqrt(((len(x[0]) - 1) * x[0].var(ddof=1) + (len(x[1]) - 1) * x[1].var(ddof=1)) / (len(x[0]) + len(x[1]) - 2))
            j = 1 - 3 / (4 * (len(x[0]) + len(x[1]) - 2) - 1)
            res.update(statistic=rnd(r.statistic), df=rnd(r.df), p=rnd(r.pvalue), effect={"name": f"difference in means, {names[1]} minus {names[0]}",
                       "value": rnd(x[1].mean() - x[0].mean()), "low": rnd(ci.low), "high": rnd(ci.high)}, standardised={"name": "Hedges g", "value": rnd(j * (x[1].mean() - x[0].mean()) / s)})
        elif t == "mann_whitney":
            r = st.mannwhitneyu(x[1], x[0], alternative="two-sided")
            hl = np.median(np.subtract.outer(x[1], x[0]))
            res.update(statistic=rnd(r.statistic), p=rnd(r.pvalue), effect={"name": f"Hodges-Lehmann shift, {names[1]} minus {names[0]}", "value": rnd(hl)},
                       standardised={"name": f"chance that a value of {names[1]} is the higher one", "value": rnd(r.statistic / (len(x[0]) * len(x[1])))})
        else:
            allv = np.concatenate(x)
            ssb = sum(len(v) * (v.mean() - allv.mean()) ** 2 for v in x); ssw = sum(((v - v.mean()) ** 2).sum() for v in x)
            k, N = len(x), len(allv)
            if t == "anova":
                r = st.f_oneway(*x); res.update(statistic=rnd(r.statistic), df=[k - 1, N - k], p=rnd(r.pvalue))
                msw = ssw / (N - k)
                res["standardised"] = {"name": "omega squared", "value": rnd(max(0, (ssb - (k - 1) * msw) / (ssb + ssw + msw)))}
                res["spread check (Levene p)"] = rnd(st.levene(*x, center="median").pvalue)
                if (res["spread check (Levene p)"] or 1) < 0.05:
                    res["warning"] = "the groups differ in spread, and this test assumes they do not. Add welch_anova as exploratory, and report both"
                if a.get("control"):
                    if a["control"] not in names:
                        raise Stop(f"{a['id']}: no group called {a['control']}")
                    c = names.index(a["control"]); rest = [i for i in range(k) if i != c]
                    d = st.dunnett(*[x[i] for i in rest], control=x[c], random_state=20260101); ci = d.confidence_interval(conf)
                    res["pairs table"] = [{"pair": f"{names[i]} minus {names[c]}", "difference": rnd(x[i].mean() - x[c].mean()), "low": rnd(ci.low[m], 3), "high": rnd(ci.high[m], 3),
                                           "p adjusted (Dunnett)": rnd(d.pvalue[m], 3)} for m, i in enumerate(rest)]
                else:
                    d = st.tukey_hsd(*x); ci = d.confidence_interval(conf)
                    res["pairs table"] = [{"pair": f"{names[j]} minus {names[i]}", "difference": rnd(x[j].mean() - x[i].mean()), "low": rnd(ci.low[j][i]), "high": rnd(ci.high[j][i]),
                                           "p adjusted (Tukey)": rnd(d.pvalue[i][j])} for i in range(k) for j in range(i + 1, k)]
            elif t == "welch_anova":
                if any(v.var(ddof=1) == 0 for v in x):
                    raise Stop(f"{a['id']}: one group has no spread at all; Welch's test cannot weigh it")
                w = np.array([len(v) / v.var(ddof=1) for v in x]); m = np.array([v.mean() for v in x]); gm = (w * m).sum() / w.sum()
                lam = sum((1 - wi / w.sum()) ** 2 / (len(v) - 1) for wi, v in zip(w, x))
                F = ((w * (m - gm) ** 2).sum() / (k - 1)) / (1 + 2 * (k - 2) / (k * k - 1) * lam); df2 = (k * k - 1) / (3 * lam)
                res.update(statistic=rnd(F), df=[k - 1, rnd(df2)], p=rnd(st.f.sf(F, k - 1, df2)))
                pw = [(i, j) for i in range(k) for j in range(i + 1, k)]
                rs = [st.ttest_ind(x[j], x[i], equal_var=False) for i, j in pw]; adj = holm([r.pvalue for r in rs])
                res["pairs table"] = [{"pair": f"{names[j]} minus {names[i]}", "difference": rnd(x[j].mean() - x[i].mean()), "p adjusted (Welch, Holm)": rnd(p)} for (i, j), p in zip(pw, adj)]
            else:
                r = st.kruskal(*x); res.update(statistic=rnd(r.statistic), df=k - 1, p=rnd(r.pvalue), standardised={"name": "epsilon squared", "value": rnd(r.statistic / (N - 1))})
                pw = [(i, j) for i in range(k) for j in range(i + 1, k)]
                adj = holm([st.mannwhitneyu(x[j], x[i], alternative="two-sided").pvalue for i, j in pw])
                res["pairs table"] = [{"pair": f"{names[j]} minus {names[i]}", "median difference": rnd(np.median(x[j]) - np.median(x[i])), "p adjusted (Mann-Whitney, Holm)": rnd(p)} for (i, j), p in zip(pw, adj)]
    else:
        c1, c2 = (a["outcome"].lower(), (a.get("with") or a.get("group", "")).lower())
        for c in (c1, c2, unit):
            if c not in data[0]:
                raise Stop(f"{a['id']}: no column '{c}' in the data")
        gap = lambda r: r[c1].lower() in GAP or r[c2].lower() in GAP
        if a.get("groups"):
            others(a, data, c2, a["groups"])
        use = [r for r in data if not gap(r) and (not a.get("groups") or r[c2] in a["groups"])]
        res["missing"] = len([r for r in data if gap(r)])
        if len({r[unit] for r in use}) < len(use):
            raise Stop(f"{a['id']}: the same {unit} appears more than once")
        if t in ("chi_square", "fisher"):
            R, C = a.get("groups") or sorted({r[c2] for r in use}), sorted({r[c1] for r in use})
            others(a, use, c1, C[:1])
            if len(R) < 2 or len(C) < 2:
                raise Stop(f"{a['id']}: needs two groups and two outcomes at least")
            if len(R) == len(C) == 2:
                if a.get("positive") not in C:
                    raise Stop(f"{a['id']}: add \"positive\" to the plan: which of {C} is being counted?")
                C.sort(key=lambda c: c != a["positive"])
            tab = np.array([[sum(r[c2] == i and r[c1] == j for r in use) for j in C] for i in R])
            res["table"] = {i: dict(zip(C, map(int, tab[k]))) for k, i in enumerate(R)}
            if t == "fisher":
                if tab.shape != (2, 2):
                    raise Stop(f"{a['id']}: fisher here is for 2 x 2 tables")
                p = st.fisher_exact(tab).pvalue
            else:
                q = st.chi2_contingency(tab, correction=tab.shape == (2, 2)); p = q.pvalue
                res.update(statistic=rnd(q.statistic), df=int(q.dof), standardised={"name": "Cramer V", "value": rnd(math.sqrt(st.chi2_contingency(tab, correction=False).statistic / (tab.sum() * (min(tab.shape) - 1))))})
                if (q.expected_freq < 5).mean() > 0.2 or q.expected_freq.min() < 1:
                    res["warning"] = "small expected counts: the chi-square p is not reliable, plan Fisher's test for a 2 x 2 table"
            res["p"] = rnd(p)
            if tab.shape == (2, 2):
                o = st.contingency.odds_ratio(tab[::-1]); ci = o.confidence_interval(conf); q = tab[:, 0] / tab.sum(axis=1)
                res["share"] = f"{C[0]}: {100 * q[1]:.1f}% of {R[1]}, {100 * q[0]:.1f}% of {R[0]}, difference {100 * (q[1] - q[0]):.1f} percentage points"
                res["effect"] = {"name": f"odds ratio of {C[0]}, {R[1]} against {R[0]} (odds, not chance)", "value": rnd(o.statistic, 4), "low": rnd(ci.low, 4), "high": rnd(ci.high, 4)}
        else:
            pr = [(cell(a, r, c1), cell(a, r, c2)) for r in use]
            if len(pr) < 4:
                raise Stop(f"{a['id']}: fewer than 4 pairs of numbers")
            u, v = map(np.array, zip(*pr))
            if np.ptp(u) == 0 or np.ptp(v) == 0:
                raise Stop(f"{a['id']}: one column never changes")
            r = st.pearsonr(u, v) if t == "pearson" else st.spearmanr(u, v)
            res.update(n=len(pr), p=rnd(r.pvalue), effect={"name": "Pearson r" if t == "pearson" else "Spearman rho", "value": rnd(r.statistic)})
            if t == "pearson":
                ci = r.confidence_interval(conf); res["effect"].update(low=rnd(ci.low), high=rnd(ci.high))
    return res


def run(plan, data):
    if not data:
        raise Stop("the data file is empty or missing")
    alpha, unit, out = plan.get("alpha", 0.05), plan["unit"].lower(), []
    for a in plan["analyses"]:
        out.append(dict({"id": a["id"], "role": a.get("role", "secondary"), "question": a["question"], "test": a["test"], "outcome": a["outcome"]},
                        **({"added after the plan": a["added"]} if a.get("added") else {}), **one(a, data, unit, alpha), **{"assumes": ASSUME[a["test"]]}))
    prim = [r for r in out if r["role"] == "primary"]
    for r, p in zip(prim, holm([r["p"] for r in prim])):
        r["p adjusted for the primary analyses (Holm)"] = rnd(p)
    return out


def same(a, b):
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(map(same, a, b))
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return math.isclose(a, b, rel_tol=1e-3, abs_tol=2e-3 if abs(a) < 1 and abs(b) < 1 and a != 0 else 1e-9)
    return a == b


def pfmt(p):
    return "P < 0.001" if p < 0.001 else f"P = {p:.3f}" if p < 0.2 else f"P = {p:.2f}"


def table(res, alpha, dec=()):
    L = ["# Results", "", f"Intervals are {100 * (1 - alpha):g}%. Every number here was calculated by analyse.py from the cleaned data.", ""]
    if dec:
        L += ["## Decisions on the data", "", "| Row | Column | Was | Decision | Now | Reason | By |", "|---" * 7 + "|"] + ["| " + " | ".join(d.get(k, "") for k in ("row", "column", "value", "decision", "new value", "reason", "by")) + " |" for d in dec] + [""]
    for r in res:
        L += [f"## {r['id']} ({r['role']}): {r['question']}", ""]
        if r.get("added after the plan"):
            L += [f"Added after the plan was locked: {r['added after the plan']}. Report it as exploratory.", ""]
        if "groups" in r:
            L += ["| Group | n | Mean | SD | Median | Q1 to Q3 |", "|---|---|---|---|---|---|"] + [f"| {g} | {s['n']} | {s['mean']:.4g} | {s['sd']:.4g} | {s['median']:.4g} | {s['q1']:.4g} to {s['q3']:.4g} |" for g, s in r["groups"].items()] + [""]
        if "table" in r:
            C = list(next(iter(r["table"].values())))
            L += ["| | " + " | ".join(C) + " |", "|---" * (len(C) + 1) + "|"] + [f"| {g} | " + " | ".join(str(v[c]) for c in C) + " |" for g, v in r["table"].items()] + [""]
        if r.get("share"):
            L.append("- " + r["share"])
        e, s = r.get("effect"), r.get("standardised")
        if e and e["value"] is not None:
            L.append(f"- {e['name']}: {e['value']:.4g}" + (f" (interval {e['low']:.4g} to {e['high']:.4g})" if e.get("low") is not None and e.get("high") is not None else ""))
        if s and s["value"] is not None:
            L.append(f"- {s['name']}: {s['value']:.3g}")
        adj = r.get("p adjusted for the primary analyses (Holm)")
        L.append(f"- {r['test']}: {pfmt(r['p'])}" + (f", adjusted {pfmt(adj)}" if adj is not None and adj != r["p"] else ""))
        L += [f"- {k}: {r[k]}" for k in ("missing", "pairs", "unpaired left out", "rows of other groups, not used here", "spread check (Levene p)", "warning") if r.get(k) not in (None, 0) or k == "missing"]
        L += [f"- assumes: {r['assumes']}", ""]
        if "pairs table" in r:
            h = list(r["pairs table"][0])
            L += ["| " + " | ".join(h) + " |", "|---" * len(h) + "|"] + ["| " + " | ".join(str(x[c]) for c in h) + " |" for x in r["pairs table"]] + [""]
    return "\n".join(L)


def selftest():
    try:
        import scipy
    except ImportError:
        print("analyse selftest skipped: scipy is not installed (ask first: pip install scipy numpy)")
        return 0
    A, B, C = [5.1, 4.9, 6.2, 5.8, 6.0], [6.8, 7.1, 6.5, 7.9, 7.0], [5.0, 5.2, 5.1, 5.6, 5.4]
    data = [{"rat": f"{g}{i}", "arm": g, "sleep": str(v), "w": str(v * 2 + i % 2), "ill": "yes" if v > 6 else "no"} for g, vs in (("A", A), ("B", B), ("C", C)) for i, v in enumerate(vs)]
    P = lambda **k: {"unit": "rat", "analyses": [dict({"id": "A1", "role": "primary", "question": "q", "outcome": "sleep", "group": "arm"}, **k)]}
    r = run(P(test="welch_t", groups=["A", "B"]), data)[0]
    assert abs(r["effect"]["value"] - 1.46) < 1e-6 and r["effect"]["low"] < 1.46 < r["effect"]["high"] and 0.001 < r["p"] < 0.01, r
    for t in MANY:
        r = run(P(test=t), data)[0]
        assert r["p"] < 0.01 and len(r["pairs table"]) == 3, (t, r)
    r = run(P(test="anova", control="A"), data)[0]
    assert len(r["pairs table"]) == 2 and r["pairs table"][0]["p adjusted (Dunnett)"] < 0.01
    assert run(P(test="mann_whitney", groups=["A", "B"]), data)[0]["p"] < 0.02
    assert run(P(test="fisher", outcome="ill", positive="yes", groups=["A", "B"]), data)[0]["p"] < 0.2
    assert run(P(test="pearson", **{"with": "w"}), data)[0]["effect"]["value"] > 0.9
    pair = [{"rat": str(i), "arm": g, "sleep": str(v)} for g, vs in (("before", A), ("after", B)) for i, v in enumerate(vs)]
    r = run(P(test="paired_t", groups=["before", "after"]), pair)[0]
    assert r["pairs"] == 5 and abs(r["effect"]["value"] - 1.46) < 1e-6
    dead = [{"rat": f"{g}{i}", "arm": g, "end": "died" if i < k else "lived"} for g, k in (("Control", 10), ("Drug", 2)) for i in range(20)]
    r = run(P(test="fisher", outcome="end", positive="died", groups=["Control", "Drug"]), dead)[0]
    assert r["effect"]["value"] < 0.2 and "10.0% of Drug, 50.0% of Control, difference -40.0" in r["share"], r
    r = run(P(test="mann_whitney", groups=["A", "B"]), [d for d in data if d["rat"][1] in "012"])[0]; assert "never reach" in r["warning"]
    for bad, word in ((data + [data[0]], "more than once"), ([dict(d, sleep="5") for d in data], "constant"), ([dict(d, rat=d["rat"][1]) for d in data], "more than one group"),
                      ([dict(data[0], sleep="<0.5")] + data[1:], "not a number"), ([dict(data[0], arm="a ")] + data[1:], "another way")):
        try:
            run(P(test="welch_t", groups=["A", "B"]), bad); raise SystemExit("accepted: " + word)
        except Stop as e:
            assert word in str(e), e
    assert [round(p, 3) for p in holm([0.01, 0.04, 0.03])] == [0.03, 0.06, 0.06]
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, "plan.json"); plan = P(test="welch_t", groups=["A", "B"])
        write(f, json.dumps(plan)); lock(f); locked(f)
        plan["analyses"].append({"id": "X", "role": "exploratory", "added": "seen in the plot", "question": "q", "test": "kruskal", "outcome": "sleep", "group": "arm"})
        write(f, json.dumps(plan)); assert len(locked(f)["analyses"]) == 2
        plan["analyses"][0]["test"] = "mann_whitney"; write(f, json.dumps(plan))
        try:
            locked(f); raise SystemExit("changed plan accepted")
        except Stop:
            pass
    dd = apply_decisions(data, [{"row": "2", "column": "sleep", "decision": "correct", "new value": "5.0", "reason": "lab book", "by": "MK"}, {"row": "3", "column": "row", "decision": "exclude", "reason": "died before dosing", "by": "MK"}])
    try:
        apply_decisions(data, [{"row": "7", "column": "row", "decision": "exclude"}]); raise SystemExit("silent exclusion accepted")
    except Stop:
        pass
    assert dd[0]["sleep"] == "5.0" and len(dd) == 14
    assert "P = " in table(run(P(test="welch_t", groups=["A", "B"]), data), 0.05)
    print("analyse selftest ok")
    return 0


def main(argv):
    utf8()
    if "--selftest" in argv:
        return selftest()
    dec = []
    if "--decisions" in argv:
        i = argv.index("--decisions"); dec = rows(argv[i + 1]); argv = argv[:i] + argv[i + 2:]
    try:
        if len(argv) == 2 and argv[0] == "lock":
            lock(argv[1]); return 0
        if len(argv) == 3 and argv[0] in ("run", "check"):
            plan = locked(argv[1])
            try:
                res = run(plan, apply_decisions(rows(argv[2]), dec))
            except ImportError as e:
                print(f"{e.name} is not installed. Ask the researcher, then: pip install scipy numpy"); return 3
            here = os.path.dirname(os.path.abspath(argv[1])); out = os.path.join(here, "results.json")
            if argv[0] == "check":
                ok = os.path.exists(out) and same(json.loads(read(out)), json.loads(json.dumps(res))) and \
                    os.path.exists(os.path.join(here, "results.md")) and read(os.path.join(here, "results.md")).strip() == table(res, plan.get("alpha", 0.05), dec).strip()
                print("results: same answer when calculated again" if ok else "results: the saved results do not match the data and plan. Run again")
                return 0 if ok else 1
            write(out, json.dumps(res, indent=1, ensure_ascii=False)); write(os.path.join(here, "results.md"), table(res, plan.get("alpha", 0.05), dec))
            print(table(res, plan.get("alpha", 0.05), dec)); return 0
    except (Stop, KeyError, json.JSONDecodeError) as e:
        print(f"stopped: {e}" if not isinstance(e, KeyError) else f"stopped: the plan is missing {e}"); return 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
