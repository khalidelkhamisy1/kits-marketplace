#!/usr/bin/env python3
"""style_extra.py - wording checks that Smart Writer's style_lint.py does not make. Run both; they do not repeat each other.

  phrases    stock phrases missing from its list, each with a plainer way that claims no more
  long       a sentence over 45 words, also when it stands alone in its paragraph
  opener     a paragraph of three sentences or more that starts with one study instead of its point
  contrast   more than three sentences in one section that open with However, In contrast, Unlike, While ...

Every line is a place to look, not an error. Nothing here stops a stage, and a score of zero is not the aim.
A change of wording must not change the claim, a number or a group. English drafts only.

Usage:  python style_extra.py <draft.md>        prints the list and writes style-extra.md beside the draft
        python style_extra.py --selftest
"""
import os, re, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kitlib import read, utf8, write

LONG, CONTRASTS = 45, 3
CUT = "cut it"
PHRASES = {
    r"plays? an? (?:key|integral|central|major|vital) role": "say what it does, no more than the source shows", r"cornerstone": "widely used, or say how often",
    r"growing (?:body of )?evidence": "several studies, with their citations", r"shed(?:s|ding)? light": "show, or say what was learned", r"pav(?:e|es|ing) the way": "allow, or cut it",
    r"holds? promise|promising": "say what the result was", r"delv(?:e|es|ing)": "examine", r"underscores|highlights": "shows",
    r"warrants?": "needs, and name the experiment", r"a total of": CUT, r"well-known": "established, with a citation", r"in turn": "split the sentence", r"possess(?:es)?": "have",
    r"fosters?": "promote", r"showcas(?:e|es|ing)": "show", r"testament": CUT, r"utili[sz](?:e|es|ed|ing)": "use", r"embark(?:s|ed)?": "begin", r"streamlin(?:e|es|ed)": "simplify",
    r"it (?:is important to note|is worth mentioning|should be noted|goes without saying)": CUT, r"a large number of": "many, or the number", r"ha(?:s|ve) the ability to": "can",
    r"when it comes to": "for", r"th(?:is section|e following paragraph) will": "cut the signpost", r"it is well known": "the statement with its citation", r"in today's": CUT}
CONTRAST = re.compile(r"^(?:However|In contrast|Unlike|While|Whereas|Conversely|On the other hand)\b")
OPENER = re.compile(r"^(?:In (?:a|an|one|another)\b[^,.]{0,60}\b(?:study|trial|cohort|model)\b|In (?:rats|mice|patients|healthy \w+)\b|(?:A|An|One) (?:\w+[ -]){0,4}(?:study|trial|cohort)\b)", re.I)


def paragraphs(md):
    """(section, line number, text without citations). Front matter, headings, quotes, tables, markers and references are left out."""
    md = re.sub(r"\A---\n.*?\n---\n", lambda m: "\n" * m.group(0).count("\n"), md, flags=re.S)
    sec, buf, start = "", [], 0
    for i, l in enumerate(md.splitlines() + [""], 1):
        plain = l.strip() and not l.lstrip().startswith(("#", ">", "|", "- ", "* ", "\u26a0", "!["))
        if plain:
            start = start or i; buf.append(l.strip()); continue
        if buf and not re.match(r"references|bibliography", sec, re.I):
            yield sec, start, re.sub(r"\s*\[[^\]]*@[^\]]*\]", "", " ".join(buf))
        buf, start = [], 0
        if l.startswith("#"):
            sec = l.lstrip("# ").strip()


def check(md):
    out, contrast = [], {}
    for sec, line, text in paragraphs(md):
        sents = [s for s in re.split(r"(?<=[.!?])\s+(?=[A-Z(])", text) if s]
        if len(sents) > 2 and OPENER.match(sents[0]):
            out.append((line, sec, "the paragraph starts with one study: start with its point", sents[0]))
        for s in sents:
            for rx, way in PHRASES.items():
                for m in re.finditer(r"\b(?:" + rx + r")\b", s, re.I):
                    out.append((line, sec, f"'{m.group(0)}': {way}", s))
            n = len(s.split())
            if n > LONG:
                out.append((line, sec, f"{n} words in one sentence: split it, design first, then result", s))
            if CONTRAST.match(s):
                contrast.setdefault(sec, []).append((line, s))
    out += [(v[CONTRASTS][0], sec, f"{len(v)} sentences open with a contrast word: put some of them inside the sentence", v[CONTRASTS][1]) for sec, v in contrast.items() if len(v) > CONTRASTS]
    return sorted(out, key=lambda x: x[0])


def report(found):
    L = ["# Wording: places to look", "", "Not errors. Keep a sentence that is right as it is. No change may alter a claim, a number or a group.", ""]
    return "\n".join(L + [f"- line {n} ({sec}): {what}\n  > {s[:140]}" for n, sec, what, s in found] + ([] if found else ["Nothing found."])) + "\n"


def selftest():
    bad = ("---\ntitle: growing evidence\n---\n# Introduction\n\nIn a crossover study, caffeine cut sleep. It raised alertness. Growing evidence supports this [@Doe2020].\n\n"
           + "Nurses " + "who worked nights " * 15 + "slept less.\n\n# Results\n\nHowever, a fell. In contrast, b rose. Unlike c, d held. Whereas e fell, f rose.\n\n# References\n\nA promising title.\n")
    got = check(bad); text = " ".join(x[2] for x in got)
    assert [x[0] for x in got] == [6, 6, 8, 12] and all(w in text for w in ("starts with one study", "Growing evidence", "words in one sentence", "4 sentences open")), got
    good = ("# Results\n\nCaffeine delayed sleep onset. In 40 nurses given 200 mg at midnight, onset came 24 min later than with placebo. Total sleep time did not differ.\n\n"
            "However, the delay had gone by the second night.\n")
    assert check(good) == [], check(good)
    print("style_extra selftest ok")
    return 0


def main(argv):
    utf8()
    if "--selftest" in argv:
        return selftest()
    if len(argv) != 1 or not os.path.isfile(argv[0]):
        print(__doc__); return 2
    found = check(read(argv[0])); write(os.path.join(os.path.dirname(os.path.abspath(argv[0])), "style-extra.md"), report(found))
    print(report(found)); print(f"{len(found)} place(s) to look")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
