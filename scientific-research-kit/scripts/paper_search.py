#!/usr/bin/env python3
"""paper_search.py - find the passages that answer a question, across every ingested paper. No model inside.

The retrieval half of RAG: BM25 ranking (the classic search-engine score) over the anchored paragraphs that
paper_ingest.py writes. It returns exact passages with their citation <file>#^p<page>-<n>, so the answer is written
from them and each one goes into the ledger's Evidence table word for word. No embeddings, no index to keep in
sync, the same answer every run. Arabic is normalised (diacritics, alef and ya forms) so spelling variants match.

Usage:  python paper_search.py <papers md dir> "question words" [--top 8] [--json]
        python paper_search.py --selftest
Exit 0; prints "no match" when nothing scores. Standard library only.
"""
import json, math, re, sys, tempfile
from collections import Counter
from pathlib import Path

ANCHOR = re.compile(r"\s\^p(\d+)-(\d+)\s*$")
WORD = re.compile(r"\w+", re.UNICODE)
DIACRITICS = re.compile(r"[\u064b-\u065f\u0670\u0640]")
STOP = set("the a an of and or to in on for with by is are was were be this that these those it as at from "
           "we our their its not no than then which who what how".split()) | {"\u0641\u064a", "\u0645\u0646", "\u0639\u0644\u0649", "\u0639\u0646", "\u0625\u0644\u0649",
                                                                             "\u0627\u0644\u0649", "\u0648", "\u0623\u0648", "\u062b\u0645", "\u0647\u0630\u0627", "\u0647\u0630\u0647"}


def norm_ar(w):
    w = DIACRITICS.sub("", w)
    return w.translate(str.maketrans("\u0623\u0625\u0622\u0671\u0649\u0629", "\u0627\u0627\u0627\u0627\u064a\u0647"))


def tokens(text):
    out = []
    for w in WORD.findall(text.lower()):
        w = norm_ar(w)
        if len(w) > 1 and w not in STOP:
            out.append(w[2:] if w.startswith("\u0627\u0644") and len(w) > 4 else w)   # Arabic definite article
    return out


def load(md_dir):
    """[(file, page, n, text, ocr)] for every anchored paragraph under md_dir."""
    out = []
    for f in sorted(Path(md_dir).rglob("*.md")):
        text = f.read_text("utf-8", errors="replace")
        m = re.search(r"^ocr_pages:\s*(.*)$", text, re.M)
        ocr = {int(x) for x in (m.group(1).split(",") if m else []) if x.strip().isdigit()}
        for line in text.splitlines():
            a = ANCHOR.search(line)
            if a:
                page = int(a.group(1))
                out.append((f.as_posix(), page, int(a.group(2)), line[:a.start()].strip(), page in ocr))
    return out


def search(paras, query, top=8, k1=1.5, b=0.75):
    docs = [Counter(tokens(p[3])) for p in paras]
    if not docs:
        return []
    avg = sum(sum(d.values()) for d in docs) / len(docs)
    q = set(tokens(query))
    df = {t: sum(1 for d in docs if t in d) for t in q}
    scored = []
    for p, d in zip(paras, docs):
        length, s = sum(d.values()), 0.0
        for t in q:
            if d[t]:
                idf = math.log(1 + (len(docs) - df[t] + 0.5) / (df[t] + 0.5))
                s += idf * d[t] * (k1 + 1) / (d[t] + k1 * (1 - b + b * length / avg))
        s *= min(1.0, length / 8)   # a heading or caption fragment names a topic; it is not evidence for it
        if s > 0:
            scored.append((round(s, 3), p))
    scored.sort(key=lambda x: -x[0])
    return scored[:top]


def selftest():
    with tempfile.TemporaryDirectory() as d:
        Path(d, "a.md").write_text("---\nsource: in/a.pdf\nocr_pages: 2\n---\n\n"
                                   "Widgets join two parts with a hinge. ^p1-1\n"
                                   "The hinge wears out after many cycles. ^p2-1\n"
                                   "Unrelated text about item_x pricing. ^p3-1\n", "utf-8")
        Path(d, "b.md").write_text("---\nsource: in/b.docx\nocr_pages: \n---\n\n"
                                   "\u062a\u0633\u062a\u062e\u062f\u0645 \u0627\u0644\u0645\u0641\u0635\u0644\u0629 \u0644\u0631\u0628\u0637 \u062c\u0632\u0623\u064a\u0646. ^p0-1\n", "utf-8")
        paras = load(d)
        assert len(paras) == 4
        hits = search(paras, "hinge cycles")
        assert hits[0][1][1:3] == (2, 1) and hits[0][1][4] is True, hits      # best passage first, OCR flagged
        assert all(h[1][3] != "Unrelated text about item_x pricing." for h in hits)
        ar = search(paras, "\u0645\u0641\u0635\u0644\u0647")                                           # ta marbuta spelled as ha
        assert ar and ar[0][1][2] == 1 and ar[0][1][0].endswith("b.md"), ar
        assert search(paras, "zzz") == []
        Path(d, "c.md").write_text("Hinge cycles ^p9-1\nThe hinge cycles we measured show wear after ten "
                                   "thousand cycles in every widget we tested. ^p9-2\n", "utf-8")
        assert search(load(d), "hinge cycles")[0][1][1:3] == (9, 2), "a sentence beats a bare heading"
    print("selftest ok: best passage ranks first, OCR flag carried, Arabic spelling variants match, no false hits")
    return 0


def main(argv):
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    if "--selftest" in argv:
        return selftest()
    args = [a for a in argv if not a.startswith("--")]
    top = int(argv[argv.index("--top") + 1]) if "--top" in argv else 8
    if "--top" in argv:
        args.remove(str(top))
    if len(args) != 2:
        print(__doc__)
        return 1
    hits = search(load(args[0]), args[1], top)
    if "--json" in argv:
        print(json.dumps([{"score": s, "cite": f"{p[0]}#^p{p[1]}-{p[2]}", "page": p[1], "ocr": p[4],
                           "passage": p[3]} for s, p in hits], ensure_ascii=False, indent=1))
        return 0
    if not hits:
        print("no match")
    for i, (s, p) in enumerate(hits, 1):
        flag = "  [OCR: check against the page image]" if p[4] else ""
        print(f"{i}. {p[0]}#^p{p[1]}-{p[2]}  (page {p[1]}, score {s}){flag}\n   \"{p[3][:400]}\"")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
