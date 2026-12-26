#!/usr/bin/env python3
"""gate.py - a stage is finished when this program says so, not when a model says so.

Usage:  python gate.py <project> --status            what is closed, what changed since, what is next
        python gate.py <project> --stage N           check stage N; close it when nothing is open
        python gate.py <project> --make-check        build 7-paper/researcher-check.csv for the researcher to fill in Excel
        python gate.py <project> --reviewed          record the cited sentences the citation-verifier has just read
        python gate.py <project> --stop "step | model | what is done | what is missing"     log a step a model did not finish
        python gate.py --selftest
Closed stages are kept in logs/stages.json with a fingerprint of their files. A changed file opens its stage again.
"""
import csv, hashlib, io, json, os, re, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cards, check_numbers, check_overlap, novelty, sample_size
from kitlib import fields, filled, number, read, rows, save_rows, today, utf8, write

STAGE = {1: "1-define", 2: "2-question", 3: "3-design", 4: "4-assays", 5: "5-evidence", 6: "6-results", 7: "7-paper", 8: "8-submit"}
MARK = re.compile(r"\b(AUTHOR-INPUT|NEEDS-CITATION|NO-SOURCE|DISPUTED)\b")
CHECK = ["id", "part", "sentence", "evidence", "right (yes/no)", "checked by", "note"]


def P(root, *a):
    return os.path.join(root, *a)


def need_fields(path, names, unknown_ok=()):
    f = fields(path)
    if not f:
        return [f"{os.path.basename(path)} is missing or empty"]
    out = [f"{os.path.basename(path)}: fill in '{n}'" for n in names if not filled(f.get(n.lower()))]
    return out + [f"{os.path.basename(path)}: '{n}' is empty; write a value or 'not known yet'" for n in unknown_ok if not f.get(n.lower()) or f[n.lower()].startswith("<")]


def needed(root):
    v = fields(P(root, STAGE[1], "define.md")).get("stages needed", "")
    n = sorted({int(x) for x in re.findall(r"[1-8]", v)} | {1}) if filled(v) else list(range(1, 9))
    return n


def judged(root, n):
    """Every point of the second reading has an answer."""
    p = P(root, STAGE[n], "judge.md")
    t = read(p) if os.path.exists(p) else ""
    pts = re.findall(r"^[^\w\n]*POINT[ \t]*(\d+)[^\w\n:]*:", t, re.M)
    ans = {m[0] for m in re.findall(r"^[^\w\n]*ANSWER[ \t]*(\d+)[^\w\n:]*:[* \t]*(\w.{1,})", t, re.M)}
    return ["judge.md is missing (agent judge)"] if not pts else [f"judge.md: point {i} has no answer from the researcher" for i in pts if i not in ans]


def g1(root):
    p = P(root, STAGE[1], "define.md")
    out = need_fields(p, ["Field", "Study type", "Output", "Ethics status", "Stages needed", "Confirmed by"],
                      ["Degree or job", "Budget", "Equipment at hand", "Assays sent out", "Supervisor's requirements", "Deadline", "Paper language"])
    f, st = fields(p), needed(root)
    o, e = f.get("output", "").lower(), f.get("ethics status", "").lower()
    if filled(f.get("stages needed")) and not re.fullmatch(r"[1-8](\s*[,،]\s*[1-8])*\.?", f["stages needed"].strip()):
        out.append("define.md: write Stages needed as single numbers with commas: 1, 2, 5, 7, 8")
    if filled(o):
        if 7 in st and 5 not in st:
            out.append("define.md: writing (7) needs the evidence stage (5)")
        if ("research paper" in o or "original" in o) and not {3, 6} <= set(st):
            out.append("define.md: a research paper needs stages 3 and 6")
    if filled(e) and not re.match(r"\W*(approved|submitted|not needed)", e):
        out.append("define.md: Ethics status starts with: approved + number, submitted, or not needed + why")
    return out


def g2(root):
    d = P(root, STAGE[2])
    out = need_fields(P(d, "question.md"), ["Question", "Population or model", "Intervention or exposure", "Comparison", "Outcome", "Why it matters", "What is already known", "What is missing", "Shown to", "Chosen by"])
    near, log = novelty.project(root)
    miss, res = novelty.compute(near, log)
    out += miss
    out += [f"nearest.csv: {r['paper']}: fill in doi or pmid, and what is different" for r in near if r.get("paper") and not (filled(r.get("doi or pmid")) and filled(r.get("different")))]
    if res and (not os.path.exists(P(d, "novelty.md")) or read(P(d, "novelty.md")).strip() != novelty.render(res).strip()):
        out.append("novelty.md is missing or does not match nearest.csv (novelty.py .)")
    text = read(P(d, "question.md")) if os.path.exists(P(d, "question.md")) else ""
    if re.search(r"\b(first (?:ever|study|time)|never been|no one has|no study has|nobody has)\b", text, re.I):
        out.append("question.md: 'first' or 'never studied' cannot be proved. Write: not found in the searches of <date>")
    return out + judged(root, 2)


def g3(root):
    d = P(root, STAGE[3])
    out = need_fields(P(d, "design.md"), ["Hypothesis", "Design", "Groups", "Primary outcome", "Experimental unit", "Random allocation", "Blinding", "Exclusion rules", "Confounders",
                                          "Smallest effect that matters", "Planned analysis", "Read by"])
    s = P(d, "sample-size.json")
    if not os.path.exists(s):
        by = filled(fields(P(d, "design.md")).get("sample size by a statistician"))
        return out + ([] if by else ["sample-size.json is missing (sample_size.py ... --save), or fill in 'Sample size by a statistician' in design.md"]) + judged(root, 3)
    try:
        j = json.loads(read(s))
        if sample_size.compute(j["design"], j["input"]) != j["result"]:
            out.append("sample-size.json: the saved numbers do not match their inputs")
        if not filled(j.get("effect size source")):
            out.append("sample-size.json: say where the effect size comes from")
    except Exception as e:
        out.append(f"sample-size.json cannot be read ({e})")
    return out + judged(root, 3)


def g4(root):
    a = [r for r in rows(P(root, STAGE[4], "assays.csv")) if r.get("assay")]
    if not a:
        return ["assays.csv is empty"]
    out, total = [], 0.0
    for r in a:
        d = r.get("decision", "").lower()
        if d not in ("keep", "drop"):
            out.append(f"{r['assay']}: decision is keep or drop"); continue
        if not filled(r.get("reason")):
            out.append(f"{r['assay']}: give the reason")
        if d == "keep":
            if not (filled(r.get("question it answers")) and filled(r.get("if the result is negative"))):
                out.append(f"{r['assay']}: say which question it answers and what a negative result would change")
            n, c = number(r.get("samples")), number(r.get("cost per sample"))
            if n is None or c is None or n < 0 or c < 0:
                out.append(f"{r['assay']}: samples and cost per sample are numbers")
            else:
                total += n * c
    b = fields(P(root, STAGE[1], "define.md")).get("budget", "")
    m = re.search(r"\d[\d,]*(?:\.\d+)?", re.sub(r"(?<=\d)[ \u00a0\u202f](?=\d{3}\b)", "", b.translate(check_numbers.DIGITS)))
    if m and total > float(m.group(0).replace(",", "")):
        out.append(f"the kept assays cost {total:,.0f}, more than the budget {b}")
    if not filled(fields(P(root, STAGE[4], "decision.md")).get("decided by")):
        out.append("decision.md: 'Decided by' is the researcher's name")
    return out + judged(root, 4)


def g5(root):
    d = P(root, STAGE[5]); c = P(d, "cards.txt")
    if not os.path.exists(c):
        return ["cards.txt is missing"]
    res = cards.check(read(c), P(d, "text"))
    out = [f"card {s}: {x.get('paper', x.get('bad', ''))[:60]} line {x.get('line', '?')}: {w}" for s, x, w in res if s != "OK"]
    if not res:
        out.append("no cards yet")
    sup = {r.get("card"): r for r in rows(P(d, "support.csv"))}
    for s, x, _ in res:
        if "bad" not in x:
            r = sup.get(cards.card_id(x)) or {}
            v = r.get("verdict", "").lower()
            if v != "supported" or not filled(r.get("reason")) or r.get("quote") != x["quote"]:
                out.append(f"support.csv: {cards.card_id(x)}: " + ("no meaning check yet" if not v else "the quote changed after the meaning check" if v == "supported" and filled(r.get("reason"))
                           else f"'{v}': correct or delete the card" if v != "supported" else "give the reason"))
    if not filled(fields(P(d, "coverage.md")).get("papers against our view")):
        out.append("coverage.md: name the papers that disagree, or say which search found none")
    return out


def prog(root, name, *a):
    """Run a program of the kit with the project's own Python (.venv) when it has one."""
    own = [P(root, ".venv", "Scripts", "python.exe"), P(root, ".venv", "bin", "python")]
    py = os.environ.get("RESEARCH_KIT_PYTHON") or next((p for p in own if os.path.exists(p)), sys.executable)
    r = subprocess.run([py, P(HERE, name), *a], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    return r.returncode, (r.stdout + r.stderr).strip().splitlines()


def statistician(root):
    """What is still missing in statistician.md; None when no statistician does the analysis."""
    p = P(root, STAGE[6], "statistician.md")
    if not filled(fields(p).get("statistician")):
        return None
    return need_fields(p, ["Method", "Program and version", "Plan written before the data were opened", "Sent on"])


def plan_ready(root):
    return os.path.exists(P(root, STAGE[6], "plan.lock.json")) or statistician(root) == []


def g6(root):
    d = P(root, STAGE[6]); raw = P(d, "raw", "data.csv")
    if not os.path.exists(raw):
        return ["raw/data.csv is missing (one row per animal, patient or dish; one column per measurement)"]
    by = statistician(root)
    if by is None and not os.path.exists(P(d, "plan.lock.json")):
        return ["the analysis plan is not locked (analyse.py lock), and statistician.md names nobody"]
    out = by or []
    code, text = prog(root, "check_data.py", raw, P(d, "columns.csv"), "--decisions", P(d, "decisions.csv"))
    if code:
        out += ["data: " + t for t in text if t][:12]
    if by is not None:
        r = P(d, "results.md")
        if not os.path.exists(r) or len(read(r).split()) < 20:
            out.append("results.md: put the statistician's results here, with every number")
        return out + need_fields(P(d, "reading.md"), ["What the primary result says", "What it does not say", "Read by"]) + judged(root, 6)
    code, text = prog(root, "analyse.py", "check", P(d, "plan.json"), raw, "--decisions", P(d, "decisions.csv"))
    if code:
        out += ["results: " + t for t in text[-2:]]
    return out + need_fields(P(d, "reading.md"), ["What the primary result says", "What it does not say", "Read by"]) + judged(root, 6)


def paper(root):
    d = P(root, STAGE[7])
    return d, (read(P(d, "draft.md")) if os.path.exists(P(d, "draft.md")) else "")


def cited(text):
    return {hashlib.sha256(re.sub(r"\s+", " ", s).strip().encode()).hexdigest()[:16] for _, s in check_numbers.sentences(text) if "[@" in s}


def evidence_text(root, d):
    ev = [P(root, STAGE[6], "results.md"), P(root, STAGE[3], "design.md"), P(d, "notes.md")]
    return "\n".join(read(p) for p in ev if os.path.exists(p))


def check_rows(root):
    """Sentences only a person can clear: all of the abstract and conclusion, and every sentence with a number."""
    d, text = paper(root); out, part = [], ""
    allow = allowed(d); keys = {r.get("key", ""): r.get("paper", "") for r in rows(P(d, "keys.csv"))}
    c = P(root, STAGE[5], "cards.txt"); quotes = {}
    for x in cards.parse(read(c)) if os.path.exists(c) else []:
        if "bad" not in x:
            quotes.setdefault(x["paper"], []).append(x["quote"])
    path, above = [], {}                                   # above[line] = its heading with the headings over it
    for i, l in enumerate(text.splitlines(), 1):
        if l.startswith("#"):
            level = len(l) - len(l.lstrip("#")); path = [h for h in path if h[0] < level] + [(level, l.lstrip("# ").strip())]
        above[i] = " / ".join(h for _, h in path)
    for i, s in check_numbers.sentences(text):
        part = above.get(i, "")
        if re.search(r"abstract|summary|conclusion|ملخص|خلاصة|استنتاج", part, re.I) or check_numbers.numbers(check_numbers.clean(s, allow)):
            ks = check_numbers.KEY.findall(" ".join(re.findall(r"\[[^\]]*@[^\]]*\]", s)))
            ev = " || ".join(q for k in ks for q in quotes.get(keys.get(k, k), [])) or ("open the paper of " + ", ".join(ks) if ks else "your own results or notes")
            s = re.sub(r"\s+", " ", s).strip()
            out.append({"id": "s" + hashlib.sha256((s + ev).encode()).hexdigest()[:12], "part": part, "sentence": s, "evidence": ev})
    return out


def allowed(d):
    p = P(d, "allowed.txt")
    return [a.strip() for a in read(p).splitlines() if a.strip() and not a.startswith("#")] if os.path.exists(p) else []


def make_check(root):
    p = P(root, STAGE[7], "researcher-check.csv"); old = {r.get("id"): r for r in rows(p)}
    new = [dict(old.get(r["id"], {}), **r) for r in check_rows(root)]
    save_rows(p, CHECK, new); return new


def g7(root):
    d, text = paper(root)
    if len(text.split()) < 50:
        return ["draft.md is missing or nearly empty"]
    out = [f"draft.md: {k} marker still open ({n})" for k, n in sorted({m: len(re.findall(m, text)) for m in MARK.findall(text)}.items())]
    keys = {r.get("key", ""): r.get("paper", "") for r in rows(P(d, "keys.csv"))}
    c = P(root, STAGE[5], "cards.txt")
    for line, n, why, s in check_numbers.check(text, evidence_text(root, d), read(c) if os.path.exists(c) else "", keys, allowed(d)):
        out.append(f"draft.md line {line}: {n} is {why}")
    td = P(root, STAGE[5], "text")
    src = {f[:-3]: read(P(td, f)) for f in os.listdir(td) if f.endswith(".md")} if os.path.isdir(td) else {}
    names = [x.strip() for x in read(P(d, "names.txt")).splitlines() if x.strip()] if os.path.exists(P(d, "names.txt")) else []
    out += [f"copied, about {n} words in a row from {name}: {s[:80]}" for n, name, s in check_overlap.check(text, src, names)]
    if "[@" not in text:
        out.append("draft.md cites nothing")
    bib, vr, cr, rv = (P(d, n) for n in ("references.bib", "verify-report.md", "citation-review.md", "review.md"))
    if not os.path.exists(bib):
        out.append("references.bib is missing (citation-finder)")
    else:
        have = set(re.findall(r"^\s*@\w+\{\s*([^,\s]+)", read(bib), re.M))
        used = set(check_numbers.KEY.findall(" ".join(re.findall(r"\[[^\]]*@[^\]]*\]", text))))
        out += [f"[@{k}] is not in references.bib" for k in sorted(used - have)]
        if not os.path.exists(vr) or os.path.getmtime(vr) < os.path.getmtime(bib):
            out.append("verify-report.md is missing or older than references.bib (verify_refs.py)")
        elif re.search(r"\|\s*FAIL\s*\|", read(vr)) or not re.search(r"\*\*0 FAIL\*\*", read(vr)):
            out.append("verify-report.md: a reference failed")
    if not os.path.exists(cr):
        out.append("citation-review.md is missing (citation-verifier)")
    else:
        t = read(cr)
        for w in ("DOES NOT SUPPORT", "MEANING CHANGED"):
            m = re.search(r"(\d+)\W{0,4}\s*" + w, t)
            if not m and w == "DOES NOT SUPPORT":
                out.append("citation-review.md has no support count")
            elif m and int(m.group(1)):
                out.append(f"citation-review.md: {m.group(1)} {w}")
        j = P(root, "logs", "cited.json")
        seen = set(json.loads(read(j))) if os.path.exists(j) else set()
        n = len(cited(text) - seen)
        if n:
            out.append(f"{n} cited sentence(s) were never read by the citation-verifier, or changed after it")
    if not os.path.exists(rv):
        out.append("review.md is missing (reviewer)")
    else:
        m = re.search(r"MAJOR\W{0,4}:\W{0,4}\s*(\d+)", read(rv)); a = P(d, "author-decisions.md")
        done = len(set(re.findall(r"^[ \t]*(?:[-*][ \t]*)?MAJOR[ \t]*(\d+)[ \t]*:[ \t]*\w.{1,}", read(a), re.M))) if os.path.exists(a) else 0
        if not m:
            out.append("review.md has no count of MAJOR points")
        elif int(m.group(1)) > done:
            out.append(f"review.md: {m.group(1)} MAJOR point(s), {done} answered by the researcher in author-decisions.md")
    chk = {r.get("id"): r for r in rows(P(d, "researcher-check.csv"))}
    want = check_rows(root)
    left = [r for r in want if not (filled(chk.get(r["id"], {}).get("checked by")) and chk[r["id"]].get("right (yes/no)", "").lower() in ("yes", "y"))]
    if left:
        out.append(f"researcher-check.csv: {len(left)} of {len(want)} sentences wait for the researcher (gate.py --make-check, then Excel)")
    return out


def g8(root):
    d = P(root, STAGE[8]); c = [r for r in rows(P(d, "checklist.csv")) if r.get("item")]
    out = need_fields(P(d, "journal.md"), ["Journal", "Instructions for authors read on", "Word limit", "Journal's rule on AI tools", "Chosen by"])
    if len(c) < 10:
        out.append("checklist.csv: list what the journal asks for (10 items at least)")
    out += [f"checklist: {r['item']}: {r.get('state') or 'empty'}" for r in c if r.get("state", "").lower() not in ("done", "not needed") or not filled(r.get("where or why"))]
    use = [r for r in rows(P(root, "logs", "ai-use.csv")) if r.get("tool")]
    dis = read(P(d, "disclosure.md")) if os.path.exists(P(d, "disclosure.md")) else ""
    if len(dis.split()) < 25 or "<Write" in dis:
        out.append("disclosure.md: write the statement on the use of AI")
    out += [f"disclosure.md does not name {t}" for t in sorted({r["tool"] for r in use}) if t.lower() not in dis.lower()]
    out += [f"ai-use.csv: who checked '{r.get('used for')}'?" for r in use if not filled(r.get("checked by"))]
    if not os.path.exists(P(d, "cover-letter.md")) or len(read(P(d, "cover-letter.md")).split()) < 80 or "<Write" in read(P(d, "cover-letter.md")):
        out.append("cover-letter.md is missing or unfinished")
    q = P(d, "questions.md")
    n = len(re.findall(r"^Answer:[ \t*]*\S.{19,}", read(q), re.M)) if os.path.exists(q) else 0
    if n < 10:
        out.append(f"questions.md: {n} of 10 expected questions have an answer")
    return out


CHECKS = {1: g1, 2: g2, 3: g3, 4: g4, 5: g5, 6: g6, 7: g7, 8: g8}
SKIP = re.compile(r"(^|[\\/])(requests|pdf|Papers Examples|My Papers Style|__pycache__)([\\/]|$)|~\$|draft\.previous\.md$|style-report\.md$|style-extra\.md$|story-skeleton\.md$|papers\.csv$|search-log\.csv$")


def fingerprint(root, n):
    h = hashlib.sha256()
    for base, dirs, files in os.walk(P(root, STAGE[n])):
        dirs.sort()
        for f in sorted(files):
            p = P(base, f); rel = os.path.relpath(p, root)
            if not SKIP.search(rel):
                with open(p, "rb") as x:
                    h.update(rel.replace("\\", "/").encode() + b"\0" + x.read().replace(b"\r\n", b"\n") + b"\0")
    return h.hexdigest()


def state(root):
    """{stage: 'closed' | 'changed' | 'open'} for the stages this project needs."""
    p = P(root, "logs", "stages.json"); s = {}
    if os.path.exists(p):
        try:
            s = json.loads(read(p))
        except ValueError:
            s = {}
    return {n: "open" if str(n) not in s else "closed" if s[str(n)]["files"] == fingerprint(root, n) else "changed" for n in needed(root)}


def before(root, n):
    return [k for k, v in state(root).items() if k < n and v != "closed"]


def close(root, n):
    early = before(root, n)
    if early:
        return [f"stage {k} ({STAGE[k]}) is not closed yet" for k in early]
    if n not in needed(root):
        return [f"stage {n} is not in 'Stages needed' of define.md"]
    out = CHECKS[n](root)
    if out:
        return out
    p = P(root, "logs", "stages.json"); s = json.loads(read(p)) if os.path.exists(p) else {}
    new = fingerprint(root, n)
    if s.get(str(n), {}).get("files") != new:              # what was built on the old files has to be checked again
        s = {k: v for k, v in s.items() if int(k) < n}
    s[str(n)] = {"date": today(), "files": new}
    write(p, json.dumps(s, indent=1))
    return []


def status(root):
    st = state(root)
    L = [f"stage {n} {STAGE[n][2:]:9} {v}" for n, v in st.items()]
    nxt = next((n for n, v in st.items() if v != "closed"), None)
    L.append(f"next: stage {nxt}, command /research {nxt}" if nxt else "all stages are closed")
    stops = [r for r in rows(P(root, "logs", "stops.csv")) if r.get("step") and not r.get("solved")]
    return "\n".join(L + [f"unfinished step: {r['step']} ({r['missing']})" for r in stops])


def stop(root, line):
    a = [x.strip() for x in line.split("|")]
    if len(a) != 4:
        return "write it as: step | model | what is done | what is missing"
    p = P(root, "logs", "stops.csv")
    save_rows(p, ["date", "step", "model", "done", "missing", "solved"], rows(p) + [dict(zip(["step", "model", "done", "missing"], a), date=today())])
    return "logged. The researcher chooses what happens next"


def selftest():
    with tempfile.TemporaryDirectory() as r:
        w = lambda rel, t: write(P(r, rel), t)
        assert any("Field" in x for x in g1(r)) or g1(r)
        w("1-define/define.md", "Field: pharmacy\nStudy type: review\nOutput: review article\nEthics status: not needed, published papers only\nStages needed: 1, 5\nConfirmed by: M K\n"
          "Degree or job: MSc\nBudget: not known yet\nEquipment at hand: none\nAssays sent out: none\nSupervisor's requirements: none\nDeadline: not known yet\nPaper language: English\n")
        assert close(r, 5) == ["stage 1 (1-define) is not closed yet"]
        assert close(r, 1) == [] and state(r) == {1: "closed", 5: "open"}
        w("5-evidence/text/Doe2020.md", "Results ^p1-1\nAlertness rose by 12% in our volunteers. ^p1-2\n")
        w("5-evidence/cards.txt", "Doe2020 | 2 | trial | Alertness rose by 12% in our volunteers.\n")
        w("5-evidence/coverage.md", "Papers against our view: none found in the search of 3 May\n")
        assert "no meaning check yet" in close(r, 5)[0]
        s = P(r, "5-evidence", "support.csv"); cards.draft_support(read(P(r, "5-evidence", "cards.txt")), s)
        x = rows(s); x[0].update(verdict="supported", reason="same group and outcome"); save_rows(s, cards.SUPPORT, x)
        assert close(r, 5) == [], CHECKS[5](r)
        w("5-evidence/cards.txt", "Doe2020 | 2 | trial | Alertness rose by 21% in our volunteers.\n")
        assert state(r)[5] == "changed" and close(r, 5)
        w("1-define/define.md", read(P(r, "1-define/define.md")).replace("pharmacy", "")); assert state(r)[1] == "changed" and close(r, 1)
        assert "logged" in stop(r, "cards | a model | 3 cards | 2 cards") and "unfinished step: cards" in status(r)
    print("gate selftest ok")
    return 0


def main(argv):
    utf8()
    if "--selftest" in argv:
        return selftest()
    if len(argv) < 2 or not os.path.isdir(argv[0]):
        print(__doc__); return 2
    root, what = argv[0], argv[1]
    if what == "--status":
        print(status(root)); return 0
    if what == "--stage" and len(argv) == 3 and argv[2] in "12345678":
        out = close(root, int(argv[2]))
        print("\n".join(["NOT CLOSED"] + ["- " + x for x in out[:40]] + ([f"- and {len(out) - 40} more"] if len(out) > 40 else [])) if out else f"PASS: stage {argv[2]} is closed")
        return 1 if out else 0
    if what == "--make-check":
        n = make_check(root); print(f"{len(n)} sentences in 7-paper/researcher-check.csv. The researcher opens it in Excel, compares, and fills in the last columns"); return 0
    if what == "--reviewed":
        d, text = paper(root); cr = P(d, "citation-review.md")
        if not os.path.exists(cr) or os.path.getmtime(cr) < os.path.getmtime(P(d, "draft.md")):
            print("the draft is newer than citation-review.md: run the citation-verifier on it first"); return 1
        write(P(root, "logs", "cited.json"), json.dumps(sorted(cited(text)))); print("recorded"); return 0
    if what == "--stop" and len(argv) == 3:
        m = stop(root, argv[2]); print(m); return 0 if m.startswith("logged") else 2
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
