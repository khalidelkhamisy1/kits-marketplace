#!/usr/bin/env python3
"""cards.py - check evidence cards against the papers they quote. No model inside.

Cards file, one card per line (lines starting with # are skipped):
    paper | line | study type | exact quote
paper = file name in 5-evidence/text without .md; line = line number in that file.

OK          the quote is on that line, word for word
MOVED       the quote is in the paper, on another line: correct the line number
FAIL        the quote is not in the paper: delete the card
CUT         the sentence has a word such as "not" or "failed" that the quote leaves out: quote the whole sentence
SECOND-HAND the sentence, in an introduction or discussion, reports other people's work: find the original paper
OCR         the page was read from an image: compare with the page picture, then write  # ocr-checked: paper p<page>
BAD         the line of the card is not in the right form

This proves the words are in the paper. It does not prove that they mean what the card is used for.

Usage:  python cards.py <cards.txt> <text folder> [--draft-support support.csv]
        python cards.py --selftest
--draft-support adds one empty row per card to support.csv for the meaning check, and keeps the rows already there.
Exit 0 only when every card is OK and there is at least one.
"""
import os, re, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kitlib import read, rows, save_rows, utf8, write

FIX = str.maketrans({"\u2010": "-", "\u2011": "-", "\u2013": "-", "\u2212": "-", "\u2019": "'", "\u2018": "'",
                     "\u201c": '"', "\u201d": '"', "\u00a0": " ", "\u2009": " ", "\u202f": " "})
ANCHOR = re.compile(r"\s\^p(\d+)-(\d+)\s*$")
NEG = re.compile(r"\b(not|no|never|neither|nor|without|cannot|failed|fails|lack(?:ed|s)?|unable|absence|unlikely|"
                 r"un(?:changed|affected|altered)|rather than|\w+n't)\b", re.I)
SECTION = re.compile(r"^(?:\d+(?:\.\d+)*\.?\s*)?(abstract|summary|introduction|background|materials and methods|patients and methods|"
                     r"methods|methodology|experimental(?: section)?|results(?: and discussion)?|discussion|conclusions?|references)\b", re.I)
OWN = re.compile(r"\b(our|we|this study|the present (?:study|work)|the current study|here,)\b", re.I)
OTHERS = re.compile(r"\bet al\b|\[\d+(?:\s?[,\u2013-]\s?\d+)*\]|\(\D{2,60}\b(?:19|20)\d\d[a-z]?\)|"
                    r"\b(?:previous(?:ly)?|other|earlier|recent|several|many) (?:studies|study|reports?|work|reported|shown)\b|"
                    r"\b(?:studies have|have been shown|has been (?:shown|reported|suggested)|(?:was|were) reported|it is known)\b", re.I)
SUPPORT = ["card", "paper", "line", "quote", "verdict", "reason"]
MIN = 12


def norm(s):
    return re.sub(r"\s+", " ", ANCHOR.sub("", s).translate(FIX)).strip()


def parse(text):
    out = []
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        p = [x.strip() for x in raw.split("|", 3)]
        ok = len(p) == 4 and p[1].isdigit() and p[0] and not re.search(r"[\\/:]|\.\.", p[0]) and len(norm(p[3].strip('"'))) >= MIN
        out.append({"paper": p[0], "line": int(p[1]), "type": p[2], "quote": norm(p[3].strip('"'))} if ok else {"bad": raw.strip()})
    return out


def section_of(lines, i):
    """Nearest heading-like line above line i (0-based)."""
    for j in range(i, -1, -1):
        t = norm(lines[j]).lstrip("#* ").strip()
        m = SECTION.match(t)
        if m and len(t.split()) <= 8:
            return m.group(1).lower()
    return ""


def sentence_around(line, quote):
    """The full sentences of `line` that hold the quote."""
    a = line.find(quote)
    b = a + len(quote)
    starts = [m.end() for m in re.finditer(r"(?<=[.!?])\s+(?=[A-Z\u0391-\u03a9(\"])", line)]
    s = max([x for x in starts if x <= a], default=0)
    e = min([x for x in starts if x >= b], default=len(line))
    return line[s:e].strip()


def check(cards_text, folder):
    out, ocr_ok = [], set(re.findall(r"^#\s*ocr-checked:\s*(\S+)\s+p(\d+)", cards_text, re.M))
    for c in parse(cards_text):
        if "bad" in c:
            out.append(("BAD", c, f"expected: paper | line | study type | quote of {MIN}+ letters"))
            continue
        path = os.path.join(folder, c["paper"] + ".md")
        if not os.path.exists(path):
            out.append(("FAIL", c, "no such paper in the text folder"))
            continue
        lines = read(path).splitlines()
        if not any(ANCHOR.search(l) for l in lines):
            out.append(("FAIL", c, "the text file has no page marks: make it with find_papers.py fetch or paper_ingest.py"))
            continue
        q = c["quote"]
        whole = re.compile((r"(?<!\w)" if re.match(r"\w", q) else "") + re.escape(q) + (r"(?!\w)" if re.search(r"\w$", q) else ""))
        hit = lambda n: 0 < n <= len(lines) and ANCHOR.search(lines[n - 1]) and whole.search(norm(lines[n - 1]))
        if not hit(c["line"]):
            other = next((n for n in range(1, len(lines) + 1) if hit(n)), None)
            out.append(("MOVED", c, f"it is on line {other}") if other else ("FAIL", c, "these words are not in the paper"))
            continue
        full = norm(lines[c["line"] - 1])
        sent = sentence_around(full, q)
        lost = sorted({w.lower() for w in NEG.findall(sent)} - {w.lower() for w in NEG.findall(q)})
        page = ANCHOR.search(lines[c["line"] - 1]).group(1)
        m = re.search(r"^ocr_pages:\s*(.*)$", "\n".join(lines[:12]), re.M)
        if lost:
            out.append(("CUT", c, f"the sentence also says {', '.join(lost)}: \"{sent[:200]}\""))
        elif re.match(r"introduction|background|discussion", section_of(lines, c["line"] - 1)) and OTHERS.search(sent) and not OWN.search(sent):
            out.append(("SECOND-HAND", c, "it reports other people's work: find and card the original paper"))
        elif m and page in re.findall(r"\d+", m.group(1)) and (c["paper"], page) not in ocr_ok:
            out.append(("OCR", c, f"page {page} was read from an image: compare the quote with the picture"))
        else:
            out.append(("OK", c, ""))
    return out


def card_id(c):
    return f"{c['paper']}:{c['line']}:{c['quote'][:40]}"


def draft_support(cards_text, path):
    have = {r.get("card"): r for r in rows(path)}
    data = []
    for c in parse(cards_text):
        if "bad" not in c:
            old = have.get(card_id(c)) or {}               # a longer quote is a new card: its old verdict does not count
            data.append(old if old.get("quote") == c["quote"] else {"card": card_id(c), "paper": c["paper"], "line": c["line"], "quote": c["quote"]})
    save_rows(path, SUPPORT, data)
    return len(data)


def selftest():
    with tempfile.TemporaryDirectory() as d:
        write(os.path.join(d, "Doe2020.md"), "---\nocr_pages: 4\n---\n"
              "Introduction ^p1-1\nCaffeine improved alertness in several trials [4]. ^p1-2\nResults ^p2-1\n"
              "Caffeine did not significantly reduce sleep time (P = 0.41). Alertness rose by 12% in our volunteers. ^p2-2\n"
              "Scanned words about caffeine here. ^p4-1\n")
        t = ("# note\nDoe2020 | 7 | trial | Alertness rose by 12% in our volunteers.\n"
             "Doe2020 | 7 | trial | significantly reduce sleep time (P = 0.41)\n"
             "Doe2020 | 6 | trial | Alertness rose by 12%\nDoe2020 | 7 | trial | Alertness rose by 21%\n"
             "Doe2020 | 5 | review | Caffeine improved alertness in several trials [4].\n"
             "Doe2020 | 8 | trial | Scanned words about caffeine here.\nNope2000 | 1 | trial | any quote at all\nrubbish\n"
             "Doe2020 | 7 | trial | Caffeine did not significantly reduce sleep time (P = 0.41).\n")
        got = [s for s, _, _ in check(t, d)]
        assert got == ["OK", "CUT", "MOVED", "FAIL", "SECOND-HAND", "OCR", "FAIL", "BAD", "OK"], got
        assert check(t + "# ocr-checked: Doe2020 p4\n", d)[5][0] == "OK"
        p = os.path.join(d, "support.csv")
        assert draft_support(t, p) == 8
        r = rows(p); r[0]["verdict"] = "supported"; save_rows(p, SUPPORT, r)
        draft_support(t, p)
        assert rows(p)[0]["verdict"] == "supported", "a finished row is kept"
    print("cards selftest ok")
    return 0


def main(argv):
    utf8()
    if "--selftest" in argv:
        return selftest()
    sup = argv[argv.index("--draft-support") + 1] if "--draft-support" in argv else None
    args = [a for a in argv if not a.startswith("--") and a != sup]
    if len(args) != 2:
        print(__doc__); return 2
    text = read(args[0])
    res = check(text, args[1])
    for status, c, why in res:
        print(f"{status:11} {c.get('paper', '')} line {c.get('line', '?')}  {c.get('quote', c.get('bad', ''))[:70]}" + (f"\n            {why}" if why else ""))
    bad = sum(s != "OK" for s, _, _ in res)
    print(f"\n{len(res) - bad} of {len(res)} cards OK")
    if sup:
        print(f"{draft_support(text, sup)} rows in {sup}, waiting for the meaning check")
    return 1 if bad or not res else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
