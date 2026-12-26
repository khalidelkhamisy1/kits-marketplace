#!/usr/bin/env python3
"""check_numbers.py - every number in the draft must exist in the evidence behind it. No model inside.

A sentence that cites papers with cards ([@Key] listed in keys.csv: key,paper) may use only numbers found on the cards
of those papers, in the notes or in the study's own results. Any other sentence is compared with all of them.
It proves the number exists there. It does not prove that it belongs to that group, time or outcome, or that a rise
is not written as a fall.

Usage:  python check_numbers.py <draft.md> --evidence <file> [<file> ...] [--cards cards.txt] [--keys keys.csv] [--allow allowed.txt]
        python check_numbers.py --selftest
allowed.txt: one word or phrase per line that holds a number but is a name (Type 2, Figure S1).
Not checked: headings, tables of contents, citation keys, figure and table numbers, digits inside names (IL-6, CYP3A4).
Exit 0 when every number was found.
"""
import os, re, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cards import FIX, parse
from kitlib import read, rows, utf8, write

DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹٫٪", "01234567890123456789.%")
NUM = re.compile(r"(?<![A-Za-z0-9_.])[-\u2212]?(?:\d{1,3}(?:,\d{3})+|\d+)?(?:[.\u00b7]\d+|(?<=\d))(?![\d])")
KEY = re.compile(r"@([\w:.-]*\w)")
DROP = [re.compile(p, re.I) for p in (
    r"\[[^\]]*@[^\]]*\]", r"\u26a0\ufe0f?[^\n]*", r"https?://\S+", r"\b10\.\d{4,}/\S+", r"\b(?:PMID|PMCID|DOI|NCT|ISBN)[:\s]*\S+",
    r"\b(?:fig(?:ure)?s?|tables?|sections?|eqs?|equations?|supplementary|panels?|phase|stage|grade|arrive)\.?\s*S?\d+[A-Za-z]?(?:\s*(?:,|and|to|[-\u2013])\s*S?\d+[A-Za-z]?)*(?!\s*(?:%|mg|ml|kg|\.\d))",
    r"\b[A-Za-z\u0370-\u03ff][A-Za-z\u0370-\u03ff]*[-\u2013\u2011]?\d+[\w\u0370-\u03ff]*(?:[-\u2013]\d+)?(?!\.\d)", r"\b(?-i:[0-9]+[-\u2011][A-Z][A-Z0-9]*)\b", r"\bp-?\d+\b")]


def canon(n):
    n = n.replace(",", "").replace("\u2212", "-").replace("\u00b7", ".").lstrip("-")
    if n.startswith("."):
        n = "0" + n
    whole, _, frac = n.partition(".")
    frac = frac.rstrip("0")
    return (whole.lstrip("0") or "0") + ("." + frac if frac else "")


def numbers(text):
    return [m.group(0) for m in NUM.finditer(text.translate(DIGITS)) if re.search(r"\d", m.group(0))]


def clean(s, allow):
    for a in allow:                                        # a bare number is a result, not a name: it cannot be waved through
        if not re.search(r"[^\W\d_]", a):
            continue
        s = re.sub(r"(?<!\w)" + re.escape(a) + r"(?!\w)", " ", s, flags=re.I)
    s = DROP[0].sub(" ", s)
    for d in DROP[1:]:
        s = d.sub(" ", s)
    return s


def sentences(md):
    """(line number in the file, sentence). Front matter and the reference list are blanked, so line numbers stay true."""
    blank = lambda m: "\n" * m.group(0).count("\n")
    md = re.sub(r"\A---\n.*?\n---\n", blank, md, flags=re.S)
    md = re.sub(r"^#+[ \t]*(?:references|bibliography|المراجع)\b.*?(?=^#|\Z)", blank, md, flags=re.I | re.M | re.S)
    for i, line in enumerate(md.splitlines(), 1):
        if line.strip() and not line.lstrip().startswith(("#", ">")):
            for s in re.split(r"(?<=[.!?])\s+(?=[A-Z\u0391-\u03a9\[(])", line):
                yield i, s


def check(draft, evidence, cards_text="", keys=None, allow=()):
    keys = keys or {}
    by_paper = {}
    for c in parse(cards_text):
        if "bad" not in c:
            by_paper.setdefault(c["paper"], set()).update(canon(n) for n in numbers(c["quote"]))
    # Quotes copied into the notes stay tied to their paper: they are not the author's own numbers.
    flat = lambda t: re.sub(r"\s+", " ", t.translate(FIX))
    evidence = flat(evidence)
    for q in sorted((flat(c["quote"]) for c in parse(cards_text) if "bad" not in c), key=len, reverse=True):
        evidence = evidence.replace(q, " ")
    own = {canon(n) for n in numbers(evidence)}
    everything = own.union(*by_paper.values()) if by_paper else own
    out = []
    for line, s in sentences(draft):
        cited = KEY.findall(" ".join(re.findall(r"\[[^\]]*@[^\]]*\]", s)))
        papers = [keys[k] for k in cited if k in keys]
        # ponytail: one unmapped key opens the sentence to all evidence; the citation-verifier reads that source
        pool = own.union(*[by_paper.get(p, set()) for p in papers]) if papers and len(papers) == len(cited) else everything
        for n in numbers(clean(s, allow)):
            if canon(n) not in pool:
                where = "not on the cards of the paper it cites" if canon(n) in everything else "not in any evidence file"
                out.append((line, n, where, s.strip()))
    return out


def selftest():
    cards = "Doe2020 | 7 | trial | Alertness rose by 14% (95% CI 3.50 to 24) in 1,200 volunteers.\nRoe2021 | 3 | trial | Sleep fell by 41 minutes a night.\n"
    keys = {"Doe2020": "Doe2020", "Roe2021": "Roe2021"}
    ok = ("# 3 Results\nAlertness rose by 14% (95% CI 3.5\u201324) in 1200 volunteers [@Doe2020]. IL-6 and CYP3A4 fell (Figure 2). "
          "Type 2 diabetes was excluded.\n\n# References\n99\n")
    assert check(ok, "", cards, keys, ["Type 2"]) == [], check(ok, "", cards, keys, ["Type 2"])
    r = check("Alertness rose by 41% [@Doe2020].", "", cards, keys)
    assert len(r) == 1 and r[0][1] == "41" and "cites" in r[0][2], r          # 41 for 14, a real paper cited
    assert len(check("Sleep fell by 14% [@Roe2021].", "Alertness rose by 14% (95% CI 3.50 to\n24) in 1,200 volunteers.", cards, keys)) == 1      # the number of another paper
    assert [x[1] for x in check("It rose by 15% overall, P = .049.", "P = 0.049", cards, keys)] == ["15"]
    assert check("We gave 2.5 mg/kg to n = 8 rats.", "2.5 mg/kg, n = 8") == []
    assert [x[1] for x in check("We gave 25 mg/kg for 7 days.", "2.5 mg/kg for 7 days")] == ["25"]
    assert [x[1] for x in check("A 5-fold rise.", "3-fold")] == ["5"]
    assert check("زاد بنسبة ١٤٫٥", "14.5") == [] and [x[1] for x in check("وزاد و41 نقطة", "14")] == ["41"]
    assert [x[1] for x in check("It rose by 41%.", "14", allow=["41"])] == ["41"]
    assert [(x[0], x[1]) for x in check("---\ntitle: x\n---\n# References\n1. Doe 1999\n\n# Figure legends\nMean of 77 rats.\n", "")] == [(8, "77")]
    print("check_numbers selftest ok")
    return 0


def main(argv):
    utf8()
    if "--selftest" in argv:
        return selftest()
    opts, cur = {"": []}, ""
    for a in argv:
        if a.startswith("--"):
            cur = a; opts.setdefault(a, [])
        else:
            opts[cur].append(a)
    if len(opts[""]) != 1 or set(opts) - {"", "--evidence", "--cards", "--keys", "--allow"}:
        print(__doc__); return 2
    ev = "\n".join(read(p) for p in opts.get("--evidence", []) if os.path.exists(p))
    one = lambda k: (opts.get(k) or [""])[0]
    cards = read(one("--cards")) if os.path.exists(one("--cards")) else ""
    keys = {r.get("key", ""): r.get("paper", "") for r in rows(one("--keys"))} if one("--keys") else {}
    allow = [a.strip() for a in read(one("--allow")).splitlines() if a.strip() and not a.startswith("#")] if os.path.exists(one("--allow")) else []
    res = check(read(opts[""][0]), ev, cards, keys, allow)
    for line, n, why, s in res:
        print(f"line {line}: {n} is {why}\n    {s[:200]}")
    print(f"{len(res)} number(s) without evidence" if res else "every number was found in the evidence")
    return 1 if res else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
