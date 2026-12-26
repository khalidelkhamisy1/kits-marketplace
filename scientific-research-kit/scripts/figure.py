#!/usr/bin/env python3
"""figure.py - honest figures from the cleaned data. Every point is shown; the mean carries a 95% interval, never a bare bar.

groups    one outcome by group                        --outcome sleep --group arm --unit rat [--order "Control,Caffeine"]
relation  two numbers with a straight line fitted     --x dose --y sleep --unit rat [--no-line]
course    an outcome over time, one line per group    --time day --outcome weight --group arm --unit rat   (mean and 95% interval)

unit = the animal, patient or dish. Its repeated readings are averaged first, as the analysis does; n counts units, not readings.
In "groups", the same unit in two groups is joined by a line.

Usage:  python figure.py groups|relation|course <data.csv> <out.png> ... [--label "Sleep (hours)"] [--xlabel "..."] [--decisions decisions.csv]
        python figure.py --selftest
Writes the PNG at 300 dpi, an SVG beside it, and <out>.legend.md with n, what the bars mean and what still has to be filled in.
Needs matplotlib, numpy and scipy (ask before installing: pip install matplotlib numpy scipy).
"""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kitlib import number, rows, utf8, write

COLOURS = ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00", "#56B4E9", "#000000"]      # safe for colour-blind readers
MARKS = "os^Dv<P"


def ci(v):
    import numpy as np
    from scipy import stats as st
    return st.t.ppf(0.975, len(v) - 1) * np.std(v, ddof=1) / len(v) ** 0.5 if len(v) > 1 else float("nan")


def per_unit(data, unit, keys, nums):
    """One row per unit and condition: the mean of its readings. Returns the rows and whether anything was averaged."""
    if any(not r[unit] for r in data):
        raise ValueError("a row has no " + unit)
    by = {}
    for r in data:
        v = [number(r[c]) for c in nums]
        if None not in v:
            by.setdefault((r[unit], *[r[k] for k in keys]), []).append(v)
    return [dict(zip([unit, *keys], k), **{c: str(sum(x[i] for x in v) / len(v)) for i, c in enumerate(nums)}) for k, v in by.items()], any(len(v) > 1 for v in by.values())


def draw(kind, data, out, o):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt, numpy as np
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "svg.fonttype": "none", "font.family": "DejaVu Sans"})
    fig, ax = plt.subplots(figsize=(3.5, 3.0), layout="constrained")
    col = lambda k: o[k].lower()
    note = []
    data, averaged = per_unit(data, col("unit"), {"groups": lambda: [col("group")], "course": lambda: [col("group"), col("time")], "relation": lambda: []}[kind](),
                              [col("x"), col("y")] if kind == "relation" else [col("outcome")])
    if kind in ("groups", "course"):
        names = [n.strip() for n in o["order"].split(",")] if "order" in o else list(dict.fromkeys(r[col("group")] for r in data if r[col("group")]))
    if kind == "groups":
        rng = np.random.default_rng(1)
        at = {}
        for i, n in enumerate(names):
            for r in data:
                if r[col("group")] == n:
                    at.setdefault(r[col("unit")], []).append((i, number(r[col("outcome")])))
        for p in at.values():
            if len(p) > 1:
                ax.plot(*zip(*p), color="grey", lw=0.6, alpha=0.6, zorder=0)
        joined = any(len(p) > 1 for p in at.values())
        for i, n in enumerate(names):
            v = [x for x in (number(r[col("outcome")]) for r in data if r[col("group")] == n) if x is not None]
            if not v:
                raise ValueError(f"no values for group {n}")
            ax.scatter(i + (0 if joined else rng.uniform(-0.13, 0.13, len(v))) + np.zeros(len(v)), v, s=16, color=COLOURS[i % 7], marker=MARKS[i % 7], alpha=0.65, linewidths=0)
            ax.errorbar(i, np.mean(v), yerr=ci(v), fmt="_", color="black", ms=18, capsize=4, lw=1.2)
            note.append(f"{n}, n = {len(v)}")
        ax.set_xticks(range(len(names)), names); ax.set_xlim(-0.5, len(names) - 0.5); ax.set_ylabel(o.get("label", o["outcome"])); ax.set_xlabel(o.get("xlabel", ""))
        text = f"Each point is one {o['unit']}; the line is the mean and the bars are its 95% confidence interval" + (f"; grey lines join the same {o['unit']}" if joined else "")
    elif kind == "relation":
        p = [(number(r[col("x")]), number(r[col("y")])) for r in data]
        x, y = map(np.array, zip(*[q for q in p if None not in q]))
        if len(x) < 3 or np.ptp(x) == 0:
            raise ValueError("fewer than 3 points, or the x value never changes between units")
        ax.scatter(x, y, s=16, color=COLOURS[0], alpha=0.7, linewidths=0)
        text = f"Each point is one {o['unit']}"
        if "no-line" not in o:
            b, a = np.polyfit(x, y, 1); g = np.linspace(x.min(), x.max(), 100)
            s = np.sqrt(((y - a - b * x) ** 2).sum() / (len(x) - 2)); from scipy import stats as st
            h = st.t.ppf(0.975, len(x) - 2) * s * np.sqrt(1 / len(x) + (g - x.mean()) ** 2 / ((x - x.mean()) ** 2).sum())
            ax.plot(g, a + b * g, color="black", lw=1.2); ax.fill_between(g, a + b * g - h, a + b * g + h, color="grey", alpha=0.25, lw=0)
            text += f"; the line is a straight-line fit (y = {a:.4g} {'+' if b >= 0 else '-'} {abs(b):.4g} x) and the band is the 95% interval of the line"
        note.append(f"n = {len(x)}"); ax.set_xlabel(o.get("xlabel", o["x"])); ax.set_ylabel(o.get("label", o["y"]))
    else:
        for i, n in enumerate(names):
            by = {}
            for r in data:
                t, v = number(r[col("time")]), number(r[col("outcome")])
                if r[col("group")] == n and t is not None and v is not None:
                    by.setdefault(t, []).append(v)
            t = sorted(by)
            ax.errorbar(t, [np.mean(by[k]) for k in t], yerr=[ci(by[k]) for k in t], color=COLOURS[i % 7], marker=MARKS[i % 7], ms=4, capsize=2.5, lw=1.2, label=n)
            c = sorted({len(by[k]) for k in t}); note.append(f"{n}, n = {c[0]}" + (f" to {c[-1]}" if len(c) > 1 else "") + " per time")
        ax.legend(frameon=False, fontsize=8); ax.set_xlabel(o.get("xlabel", o["time"])); ax.set_ylabel(o.get("label", o["outcome"]))
        text = "Means with 95% confidence intervals"
    if averaged:
        text += f"; repeated readings of one {o['unit']} were averaged first"
    base = os.path.splitext(out)[0]
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    fig.savefig(base + ".png", dpi=300); fig.savefig(base + ".svg"); plt.close(fig)
    leg = f"**Figure X. [What the figure shows, in one sentence.]** {text}. {'; '.join(note)}. [State the test, and the meaning of any symbol.]\n"
    write(base + ".legend.md", leg)
    return leg


def selftest():
    try:
        import matplotlib, scipy
    except ImportError as e:
        print(f"figure selftest skipped: {e.name} is not installed (ask first: pip install matplotlib numpy scipy)")
        return 0
    data = [{"rat": f"{a}{i}", "arm": a, "day": str(d), "dose": str(i), "y": str(v + d + i * 0.3)} for a, v in (("Control", 5), ("Caffeine", 7)) for d in (1, 2, 3) for i in range(4)]
    with tempfile.TemporaryDirectory() as t:
        for kind, o in (("groups", {"outcome": "y", "group": "arm", "unit": "rat"}), ("relation", {"x": "dose", "y": "y", "unit": "rat"}), ("course", {"time": "day", "outcome": "y", "group": "arm", "unit": "rat"})):
            leg = draw(kind, data, os.path.join(t, kind + ".png"), o)
            assert os.path.getsize(os.path.join(t, kind + ".png")) > 5000 and "95%" in leg and "n = " in leg
            assert ("averaged" in leg) == (kind != "course") and (kind == "relation" or "n = 4" in leg), leg
    print("figure selftest ok")
    return 0


def main(argv):
    utf8()
    if "--selftest" in argv:
        return selftest()
    o, pos, i = {}, [], 0
    while i < len(argv):
        if argv[i] == "--no-line":
            o["no-line"] = "1"
        elif argv[i].startswith("--") and i + 1 < len(argv):
            o[argv[i][2:]] = argv[i + 1]; i += 1
        else:
            pos.append(argv[i])
        i += 1
    need = {"groups": ("outcome", "group", "unit"), "relation": ("x", "y", "unit"), "course": ("time", "outcome", "group", "unit")}
    if len(pos) != 3 or pos[0] not in need or any(k not in o for k in need[pos[0]]):
        print(__doc__); return 2
    data = rows(pos[1])
    if "decisions" in o:
        from analyse import apply_decisions
        data = apply_decisions(data, rows(o["decisions"]))
    try:
        print(draw(pos[0], data, pos[2], o))
    except ImportError as e:
        print(f"{e.name} is not installed. Ask the researcher, then: pip install matplotlib numpy scipy"); return 3
    except (KeyError, ValueError) as e:
        print(f"no figure: check the column names and values ({e})"); return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
