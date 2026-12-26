#!/usr/bin/env python3
"""check_overlap.py - sentences of the draft that repeat 7 or more words in a row from a paper in the text folder.

It compares with the papers on this computer only. It is not a web-wide plagiarism service.
Text inside quotation marks is skipped. names.txt: official titles that must be written as they are, one per line.

Usage:  python check_overlap.py <draft.md> <text folder> [--names names.txt]
        python check_overlap.py --selftest
Exit 0 when nothing is copied.
"""
import glob, os, re, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kitlib import read, utf8, write

N = 7


def words(t):
    return re.findall(r"[^\W_]+", t.lower())


def runs(ws):
    return {" ".join(ws[i:i + N]) for i in range(len(ws) - N + 1)}


def check(draft, sources, names=()):
    body = re.sub(r"\A---\n.*?\n---\n", "", draft, flags=re.S)
    body = re.split(r"^#+\s*(?:references|bibliography)\b", body, flags=re.I | re.M)[0]
    text = " ".join(l for l in body.splitlines() if l.strip() and not l.lstrip().startswith(("#", ">")))
    text = re.sub(r"\[[^\]]*@[^\]]*\]", " ", text)
    text = re.sub(r"[\"\u201c][^\"\u201c\u201d]{10,400}[\"\u201d]", " ", text)
    for n in names:
        text = re.sub(re.escape(n), " ", text, flags=re.I)
    index = {}
    for name, t in sources.items():
        for r in runs(words(re.sub(r"\s\^p\d+-\d+\s*$", "", t, flags=re.M))):
            index.setdefault(r, set()).add(name)
    out = []
    for s in re.split(r"(?<=[.!?])\s+", text):
        hits = {}
        for r in runs(words(s)):
            for name in index.get(r, ()):
                hits[name] = hits.get(name, 0) + 1
        if hits:
            name, n = max(hits.items(), key=lambda kv: kv[1])
            out.append((n + N - 1, name, s.strip()))
    return sorted(out, reverse=True)


def selftest():
    src = {"Doe2020": "Caffeine improves alertness in tired adults through a central effect on wakefulness. ^p1-1"}
    r = check("Caffeine improves alertness in tired adults through a peripheral route [@Doe2020]. My own words follow here.", src)
    assert len(r) == 1 and r[0][:2] == (8, "Doe2020"), r
    assert not check("As they put it, \"caffeine improves alertness in tired adults through a central effect\" [@Doe2020].", src)
    assert not check("See caffeine improves alertness in tired adults through a guide.", src, ["Caffeine improves alertness in tired adults through a"])
    print("check_overlap selftest ok")
    return 0


def main(argv):
    utf8()
    if "--selftest" in argv:
        return selftest()
    names = []
    if "--names" in argv:
        i = argv.index("--names"); p = argv[i + 1]; argv = argv[:i] + argv[i + 2:]
        names = [n.strip() for n in read(p).splitlines() if n.strip()] if os.path.exists(p) else []
    if len(argv) != 2:
        print(__doc__); return 2
    src = {os.path.splitext(os.path.basename(p))[0]: read(p) for p in glob.glob(os.path.join(argv[1], "**", "*.md"), recursive=True)}
    res = check(read(argv[0]), src, names)
    for n, name, s in res:
        print(f"about {n} words in a row from {name}:\n    {s[:240]}")
    print(f"{len(res)} sentence(s) to write in your own words" if res else f"nothing copied from the {len(src)} papers here")
    return 1 if res else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
