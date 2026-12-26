#!/usr/bin/env python3
"""model_eval.py - predict or group from a table, and judge it fairly. An add-on for data with enough rows.

settings.json: {"task": "class" | "number" | "groups", "target": "ill", "positive": "yes", "unit": "patient",
                "inputs": ["age", "bmi"], "zero is missing": ["bmi"], "pass mark": {"recall": 0.80}, "split by": "hospital"}

What it does so the score can be believed:
  - gaps are filled and columns scaled inside each training part, never before the split
  - rows of the same unit never sit in training and test together; "split by" is optional and names something wider, such as the hospital
  - an input that nearly equals the answer, or an id column used as an input, stops the run
  - the score is a repeated cross-validation next to a baseline that ignores the inputs
  - classes: recall, precision and specificity with the counts, not accuracy alone
  - groups: tries 2 to 6 groups beside made-up data that has no groups; the method always returns groups
  - the interval comes from drawing the units again, so ten patients with twenty rows each count as ten
The pass mark is written before running. Improving again and again on one score makes that score worthless.
Prediction is not cause. A model from one hospital or strain needs a test on another.

Usage:  python model_eval.py <settings.json> <data.csv> <out.json> [--decisions decisions.csv]        python model_eval.py --selftest
Needs scikit-learn, pandas and numpy (ask before installing: pip install scikit-learn pandas numpy).
"""
import json, os, sys, warnings
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kitlib import GAP, number, read, rows, utf8, write


class Stop(Exception):
    pass


def frame(s, data):
    import numpy as np, pandas as pd
    d = pd.DataFrame(data)
    s["inputs"] = [c.lower() for c in s["inputs"]]
    need = s["inputs"] + [s["unit"].lower()] + ([s["target"].lower()] if s["task"] != "groups" else [])
    miss = [c for c in need if c not in d]
    if miss:
        raise Stop("no such column: " + ", ".join(miss))
    if s["unit"].lower() in s["inputs"] or (s.get("target") or "").lower() in s["inputs"]:
        raise Stop("the id or the answer is among the inputs")
    X = pd.DataFrame(index=d.index); num, cat = [], []
    for c in s["inputs"]:
        v = d[c].map(lambda t: number(t) if t != "" else np.nan)
        texts = d[c][(d[c] != "") & v.isna()]
        if len(texts) == 0:
            X[c] = v.astype(float); num.append(c)
            if c in [z.lower() for z in s.get("zero is missing", [])]:
                X.loc[X[c] == 0, c] = np.nan
        elif len(texts) == (d[c] != "").sum():
            X[c] = d[c].replace("", "missing").astype(object); cat.append(c)
        else:
            raise Stop(f"column {c} mixes numbers and words: clean it first")
    return d, X, num, cat


def prep(num, cat):
    from sklearn.compose import ColumnTransformer
    from sklearn.impute import SimpleImputer
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import OneHotEncoder, StandardScaler
    return ColumnTransformer([("n", make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True), StandardScaler()), num), ("c", OneHotEncoder(handle_unknown="ignore"), cat)])


def leak(X, y, num, cat):
    import numpy as np
    from sklearn.metrics import roc_auc_score
    for c in num:
        if y.nunique() == 2 and y[X[c].notna()].nunique() == 2:
            auc = roc_auc_score(y[X[c].notna()], X[c].dropna())
            if max(auc, 1 - auc) > 0.98:
                raise Stop(f"input {c} alone separates the two answers: was the answer made from it? Take it out")
        ok = X[c].notna()
        if ok.sum() > 5 and X[c][ok].nunique() > 1 and y[ok].nunique() > 1 and abs(np.corrcoef(X[c][ok], y[ok])[0, 1]) > 0.98:
            raise Stop(f"input {c} is almost the same as the answer: this is a leak, take it out")
    for c in cat:
        if X[c].nunique() > 0.5 * len(X):
            raise Stop(f"input {c} has a different word in most rows: it works like an id, take it out")
        if y.nunique() == 2 and 1 < X[c].nunique() <= 10 and all(y[X[c] == v].nunique() == 1 for v in X[c].unique()):
            raise Stop(f"input {c} gives the answer away in every row: this is a leak, take it out")


def folds(task, y, g, seed):
    from sklearn.model_selection import GroupKFold, StratifiedGroupKFold
    k = min(5, g.nunique())
    if task == "class":
        k = min(k, min(g[y == c].nunique() for c in y.unique()))
        if k < 2:
            raise Stop("too few cases of one class")
        return StratifiedGroupKFold(k, shuffle=True, random_state=seed)
    return GroupKFold(k, shuffle=True, random_state=seed)


def run(s, data):
    import numpy as np
    from sklearn.base import clone
    from sklearn.dummy import DummyClassifier, DummyRegressor
    from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
    from sklearn.linear_model import LogisticRegression, Ridge
    from sklearn.pipeline import make_pipeline
    s = dict(s); d, X, num, cat = frame(s, data)
    warn = []
    if s["task"] == "groups":
        from sklearn.cluster import KMeans
        from sklearn.metrics import adjusted_rand_score, silhouette_score
        if d[s["unit"].lower()].duplicated().any():
            raise Stop("one row per unit is needed for grouping")
        Z = prep(num, cat).fit_transform(X); Z = Z.toarray() if hasattr(Z, "toarray") else Z
        rng, out = np.random.default_rng(1), []
        cov = np.atleast_2d(np.cov(Z.T))
        for k in range(2, min(7, len(Z) // 5 + 1)):
            m = KMeans(k, n_init=10, random_state=1).fit(Z); again = []
            for _ in range(20):
                i = rng.choice(len(Z), int(0.8 * len(Z)), replace=False)
                again.append(adjusted_rand_score(m.labels_[i], KMeans(k, n_init=5, random_state=2).fit(Z[i]).labels_))
            none = []
            for i in range(20):
                q = rng.multivariate_normal(Z.mean(0), cov, len(Z)); none.append(silhouette_score(q, KMeans(k, n_init=5, random_state=i).fit(q).labels_))
            real = silhouette_score(Z, m.labels_)
            out.append({"groups": k, "separation (silhouette)": round(float(real), 3), "highest separation in 20 made-up sets without groups": round(float(max(none)), 3),
                        "more separate than no groups": bool(real > max(none)), "same groups again (0 to 1)": round(float(np.mean(again)), 3), "sizes": np.bincount(m.labels_).tolist()})
        if not out:
            raise Stop("too few rows for grouping")
        return {"task": "groups", "rows": len(d), "tried": out, "read this": "do not claim groups unless they are more separate than data without groups, and come back in 0.75 or more of the repeats. Do not give the groups names of patient types without outside proof."}
    y = d[s["target"].lower()]
    if (y == "").any():
        raise Stop(f"{(y == '').sum()} rows have no answer: ask why before leaving them out")
    if s["task"] == "class":
        kinds = sorted(set(y))
        if len(kinds) != 2 or any(k.lower() in GAP | {"unknown"} for k in kinds):
            raise Stop(f"the answer column must hold exactly two answers; it holds {', '.join(kinds[:8])}")
        if s.get("positive") not in kinds:
            raise Stop("'positive' must be one of the answers")
        y = (y == s["positive"]).astype(int)
        models = {"baseline": DummyClassifier(strategy="most_frequent"), "logistic": LogisticRegression(max_iter=2000, class_weight="balanced"), "forest": RandomForestClassifier(200, class_weight="balanced", random_state=1, min_samples_leaf=3)}
        few = min(d[s["unit"].lower()][y == c].nunique() for c in (0, 1))
        if few < 10 * len(X.columns):
            warn.append(f"{few} {s['unit']}s in the smaller class for {len(X.columns)} inputs: an exercise, not evidence")
    else:
        v = y.map(number)
        if v.isna().any():
            raise Stop("the answer has words in it")
        y = v.astype(float)
        models = {"baseline": DummyRegressor(), "ridge": Ridge(), "forest": RandomForestRegressor(200, random_state=1, min_samples_leaf=3)}
        few = d[s["unit"].lower()].nunique()
        if few < 10 * len(X.columns):
            warn.append(f"{few} {s['unit']}s for {len(X.columns)} inputs: an exercise, not evidence")
    leak(X, y, num, cat)
    warn += [f"input {c} is a different whole number in every row: is it a record number?" for c in num if len(d) > 20 and X[c].is_unique and (X[c].dropna() % 1 == 0).all()]
    u = d[s["unit"].lower()]; g = d[(s.get("split by") or s["unit"]).lower()]
    if (u == "").any() or (g == "").any():
        raise Stop("a row has no unit, or no value in 'split by'")
    if (g.groupby(u).nunique() > 1).any():
        raise Stop(f"'split by' puts one {s['unit']} on both sides. It must be wider than the unit, such as the hospital")
    def score(y, pred):
        if s["task"] == "class":
            tp, fp, fn, tn = [int(((pred == a) & (y == b)).sum()) for a, b in ((1, 1), (1, 0), (0, 1), (0, 0))]
            return {"recall": tp / (tp + fn) if tp + fn else np.nan, "precision": tp / (tp + fp) if tp + fp else 0, "specificity": tn / (tn + fp) if tn + fp else np.nan, "accuracy": (tp + tn) / len(y), "missed": fn, "false alarms": fp}
        return {"r2": 1 - ((y - pred) ** 2).sum() / ((y - y.mean()) ** 2).sum() if np.ptp(y) else np.nan, "typical error": np.abs(y - pred).mean()}
    Y, where, rng, res = y.to_numpy(), [np.flatnonzero(g == k) for k in g.unique()], np.random.default_rng(1), {}
    for name, m in models.items():
        per = []
        for seed in range(5):
            pred = np.zeros(len(y))
            for tr, te in folds(s["task"], y, g, seed).split(X, y, g):
                pred[te] = make_pipeline(prep(num, cat), clone(m)).fit(X.iloc[tr], y.iloc[tr]).predict(X.iloc[te])
            per.append(score(Y, pred))
        boot = []
        for _ in range(500):
            i = np.concatenate([where[j] for j in rng.integers(0, len(where), len(where))]); boot.append(score(Y[i], pred[i]))
        res[name] = {k: dict({"mean": round(float(np.mean([p[k] for p in per])), 3)}, **({} if k in ("missed", "false alarms") else
                     {"95% interval": [round(float(q), 3) for q in np.nanpercentile([b[k] for b in boot], [2.5, 97.5])]})) for k in per[0]}
    mark = s.get("pass mark") or {}
    if not mark:
        raise Stop('write a "pass mark" before running, for example {"recall": 0.8}')
    bad = [k for k in mark if k not in res["baseline"]]
    if bad:
        raise Stop("pass mark not known: " + ", ".join(bad))
    better = lambda k, a, b: a <= b if k in ("typical error", "missed", "false alarms") else a >= b
    passed = {n: all(better(k, r[k]["mean"], v) for k, v in mark.items()) for n, r in res.items()}
    if passed.get("baseline"):
        warn.append("the baseline also passes the mark: the mark proves nothing")
    if s["task"] == "class" and any(r["accuracy"]["mean"] > 0.99 for n, r in res.items() if n != "baseline"):
        warn.append("a nearly perfect score: look for a leak before believing it")
    return {"task": s["task"], "rows": len(d), "units": int(u.nunique()), "scores (5 repeats of cross-validation)": res, "pass mark": mark, "passed": passed, "warnings": warn}


def selftest():
    try:
        import numpy as np, sklearn, pandas
    except ImportError as e:
        print(f"model_eval selftest skipped: {e.name} is not installed (ask first: pip install scikit-learn pandas numpy)")
        return 0
    r = np.random.default_rng(3); data = []
    for i in range(160):
        a, b = r.normal(), r.normal(); data.append({"patient": str(i // 2), "a": f"{a:.3f}", "b": f"{b:.3f}" if i % 9 else "", "sex": "f" if i % 2 else "m", "ill": "yes" if a + r.normal() * 0.4 > 0 else "no", "copy": f"{a:.3f}"})
        data[-1]["num"] = f"{2 * a + r.normal() * 0.5:.3f}"
    s = {"task": "class", "target": "ill", "positive": "yes", "unit": "patient", "inputs": ["a", "b", "sex"], "pass mark": {"recall": 0.75}}
    out = run(s, data); assert out["passed"]["logistic"] and out["scores (5 repeats of cross-validation)"]["logistic"]["precision"]["mean"] > 0.7, out
    out = run(dict(s, task="number", target="num", **{"pass mark": {"r2": 0.7}}), data); assert out["passed"]["ridge"] and not out["passed"]["baseline"]
    sick = [dict(d, sugar=str(160 + i % 7 if d["ill"] == "yes" else 90 + i % 9)) for i, d in enumerate(data)]
    for more, rowsin in (({"inputs": ["sugar", "b"]}, sick), ({"split by": "sample"}, [dict(d, sample=str(i)) for i, d in enumerate(data)]), ({}, [dict(data[0], ill="Yes")] + data[1:])):
        try:
            run(dict(s, **more), rowsin); raise SystemExit(f"accepted {more}")
        except Stop:
            pass
    for bad in (dict(s, task="number", target="copy", **{"pass mark": {"r2": 0.7}}), dict(s, inputs=["patient", "a"]), {k: v for k, v in s.items() if k != "pass mark"}):
        try:
            run(bad, data); raise SystemExit("accepted a leak or a missing mark")
        except Stop:
            pass
    one = [dict(d, patient=str(i)) for i, d in enumerate(data)]
    t = run({"task": "groups", "unit": "patient", "inputs": ["a"]}, one)["tried"][0]; assert t["separation (silhouette)"] > 0.5 and not t["more separate than no groups"], t
    two = [dict(d, a=str(float(d["a"]) + 9 * (i % 2))) for i, d in enumerate(one)]
    assert run({"task": "groups", "unit": "patient", "inputs": ["a"]}, two)["tried"][0]["more separate than no groups"]
    print("model_eval selftest ok")
    return 0


def main(argv):
    utf8(); warnings.filterwarnings("ignore")
    if "--selftest" in argv:
        return selftest()
    dec = []
    if "--decisions" in argv:
        i = argv.index("--decisions"); dec = rows(argv[i + 1]); argv = argv[:i] + argv[i + 2:]
    if len(argv) != 3:
        print(__doc__); return 2
    if os.path.exists(argv[2]):
        print("a result is already in this file. Use a new name, and say in the paper how many settings you tried"); return 1
    try:
        from analyse import apply_decisions
        out = run(json.loads(read(argv[0])), apply_decisions(rows(argv[1]), dec))
    except ImportError as e:
        print(f"{e.name} is not installed. Ask the researcher, then: pip install scikit-learn pandas numpy"); return 3
    except (Stop, KeyError, ValueError) as e:
        print(f"stopped: {e}"); return 1
    write(argv[2], json.dumps(out, indent=1, ensure_ascii=False)); print(json.dumps(out, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
