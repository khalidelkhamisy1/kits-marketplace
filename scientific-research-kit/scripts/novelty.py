#!/usr/bin/env python3
"""novelty.py - how far the question stands from the nearest paper that was found, from 0 to 100. No model inside.

2-question/nearest.csv: paper, doi or pmid, population, intervention, comparison, outcome, method, different
Each of the five parts is marked against the question:  same | close | different
    same = 1, close = one half, different = 0.   Likeness = the sum out of 5.
    Novelty = 100 minus the likeness of the MOST alike paper. All five parts weigh the same.

0 means a paper that was found has already asked this question. 100 means that no paper that was found shares any part.
It measures distance from the papers that were FOUND. It does not prove that nobody did the study, and it does not say
that the question is worth asking: a silly question can score 100.
No number is given before three different searches, two databases that answered, and five papers compared.

Usage:  python novelty.py <project>          prints the result and writes 2-question/novelty.md
        python novelty.py --selftest
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kitlib import filled, rows, utf8, write

PARTS = ["population", "intervention", "comparison", "outcome", "method"]
WORTH = {"same": 1, "close": 0.5, "different": 0}


def compute(near, log):
    """(missing, result): why there is no number yet, or the number and how it was reached."""
    log = [r for r in log if r.get("query") and not r.get("error")]
    near = [r for r in near if r.get("paper")]
    q, d, out = {r["query"].lower() for r in log}, {r["database"] for r in log}, []
    if len(q) < 3:
        out.append(f"{len(q)} different searches; at least 3")
    if len(d) < 2:
        out.append("search in at least two databases that answered")
    if len(near) < 5:
        out.append(f"nearest.csv: {len(near)} papers; compare the question with the 5 nearest at least")
    for r in near:
        bad = [p for p in PARTS if r.get(p, "").lower() not in WORTH]
        if bad:
            out.append(f"nearest.csv: {r['paper']}: write same, close or different under {', '.join(bad)}")
    if out:
        return out, None
    like = sorted(((sum(WORTH[r[p].lower()] for p in PARTS) / 5, r) for r in near), key=lambda x: -x[0])
    return [], {"novelty": round(100 * (1 - like[0][0])), "like": like, "searches": len(q), "databases": sorted(d)}


def render(res):
    n, top = res["novelty"], res["like"][0][1]
    say = "This question has been asked: the nearest paper is the same in every part." if n == 0 else \
        "A small step from the nearest paper. Say plainly why the difference matters." if n < 40 else \
        "Clearly apart from the nearest paper." if n < 70 else "Far from everything found. Check that the searches used the right words before trusting this."
    L = [f"# Novelty: {n}%", "", say, "", f"Nearest paper: {top['paper']} ({top.get('doi or pmid', '')}). What differs: {top.get('different', '')}", "",
         "| Paper | " + " | ".join(p.capitalize() for p in PARTS) + " | Alike |", "|---" * 7 + "|"]
    L += [f"| {r['paper']} | " + " | ".join(r[p].lower() for p in PARTS) + f" | {100 * s:.0f}% |" for s, r in res["like"]]
    L += ["", f"Counted from {len(res['like'])} papers, {res['searches']} searches, in {', '.join(res['databases'])}.",
          "This is the distance from the papers that were found. It does not prove that nobody did the study, and it does not say the question is worth asking.",
          "Do not put this number in the paper."]
    return "\n".join(L) + "\n"


def project(root):
    return rows(os.path.join(root, "2-question", "nearest.csv")), rows(os.path.join(root, "5-evidence", "search-log.csv")) + rows(os.path.join(root, "2-question", "search-log.csv"))


def selftest():
    log = [{"query": f"q{i}", "database": d, "error": ""} for i in range(3) for d in ("PubMed", "Crossref")]
    P = lambda *m: dict(zip(PARTS, m), paper="p", different="x")
    far, near = P(*["different"] * 5), P("same", "same", "same", "close", "different")
    assert compute([far] * 4 + [near], log)[1]["novelty"] == 30 and compute([far] * 5, log)[1]["novelty"] == 100
    assert compute([far] * 4 + [P(*["same"] * 5)], log)[1]["novelty"] == 0
    assert "30%" in render(compute([far] * 4 + [near], log)[1])
    for bad in (([far] * 4, log), ([far] * 5, log[:2]), ([far] * 5, [dict(r, database="PubMed") for r in log]), ([far] * 4 + [P("same", "maybe", "same", "same", "same")], log)):
        assert compute(*bad)[1] is None
    print("novelty selftest ok")
    return 0


def main(argv):
    utf8()
    if "--selftest" in argv:
        return selftest()
    if len(argv) != 1 or not os.path.isdir(argv[0]):
        print(__doc__); return 2
    miss, res = compute(*project(argv[0]))
    if miss:
        print("no number yet:\n" + "\n".join("- " + m for m in miss)); return 1
    write(os.path.join(argv[0], "2-question", "novelty.md"), render(res)); print(render(res))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
