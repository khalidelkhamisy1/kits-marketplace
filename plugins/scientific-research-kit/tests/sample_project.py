#!/usr/bin/env python3
"""A made-up study goes through all eight stages. Before each stage passes, its planted mistakes must be stopped.
All names, papers and numbers here are invented. Stage 6 needs scipy; without it that stage is reported as skipped."""
import json, os, subprocess, sys, tempfile, time
KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(KIT, "scripts"), os.path.join(KIT, "hooks")]
import cards, gate, guard_hook, new_project, novelty, sample_size
from kitlib import read, rows, save_rows, write


def main():
    try:
        import scipy; have = True
    except ImportError:
        have = False
    tmp = tempfile.TemporaryDirectory(); r = os.path.join(tmp.name, "caffeine study"); new_project.make(r)
    W = lambda p, t: write(os.path.join(r, p), t)
    A = lambda p, t: W(p, read(os.path.join(r, p)) + t)
    caught = []

    def fill(p, **kv):
        t = read(os.path.join(r, p)).splitlines()
        for k, v in kv.items():
            i = next(i for i, l in enumerate(t) if l.lower().startswith(k.replace("_", " ").lower() + ":")); t[i] = t[i].split(":")[0] + ": " + v
        W(p, "\n".join(t) + "\n")

    def refuse(n, word, what):
        out = " / ".join(gate.close(r, n)); assert word in out, (what, out); caught.append(what)

    def ok(n):
        out = gate.close(r, n); assert out == [], (n, out)

    def hook(tool, **inp):
        return guard_hook.judge({"tool_name": tool, "tool_input": inp, "cwd": r}) or ""

    # 1
    refuse(1, "Field", "empty define file")
    assert "Stage 1" in hook("Write", file_path="7-paper/draft.md"); caught.append("writing the paper before stage 1 is closed")
    t = read(os.path.join(r, "1-define/define.md"))
    for k, v in (("Field:", "pharmacology"), ("Degree or job:", "MSc"), ("Study type:", "animal"), ("Output:", "research paper"), ("Budget:", "5,000 EGP"), ("Equipment at hand:", "none"),
                 ("Assays sent out:", "ELISA"), ("Ethics status:", "maybe later"), ("Supervisor's requirements:", "none"), ("Deadline:", "not known yet"), ("Paper language:", "English"),
                 ("Stages needed:", "1, 2, 3, 4, 5, 6, 7, 8"), ("Confirmed by:", "M K")):
        t = "\n".join(f"{k} {v}" if l.startswith(k) else l for l in t.splitlines())
    W("1-define/define.md", t); refuse(1, "Ethics", "unclear ethics status")
    W("1-define/define.md", t.replace("maybe later", "not approved yet")); refuse(1, "Ethics", "study without approval")
    W("1-define/define.md", t.replace("maybe later", "approved, number 12/2026").replace("1, 2, 3, 4, 5, 6, 7, 8", "1-8")); refuse(1, "single numbers", "stages written as 1-8, which would skip six of them")
    W("1-define/define.md", t.replace("maybe later", "approved, number 12/2026")); ok(1)
    # 2
    fill("2-question/question.md", Question="Does caffeine raise alertness in tired rats?", Population_or_model="tired adult rats", Intervention_or_exposure="caffeine", Comparison="vehicle", Outcome="alertness score",
         Why_it_matters="night work", What_is_already_known="it does in people (Doe2020)", What_is_missing="this is the first study in rats", Shown_to="Dr S, 3 May", Chosen_by="M K")
    P = [{"paper": f"Doe202{i}", "doi or pmid": f"10.1/{i}", "population": "different", "intervention": "same", "comparison": "same", "outcome": "close", "method": "close", "different": "people, not rats"} for i in range(5)]
    save_rows(os.path.join(r, "2-question/nearest.csv"), list(P[0]), P)
    LOG = [{"date": "3 May", "database": d, "query": "caffeine", "hits": "9", "read": "9", "error": ""} for d in ("PubMed", "Europe PMC")]
    LOG += [dict(q, query=w) for w in ("coffee rats", "alertness") for q in LOG]
    save_rows(os.path.join(r, "5-evidence/search-log.csv"), list(LOG[0]), LOG[::2]); refuse(2, "two databases", "search in one database only")
    save_rows(os.path.join(r, "5-evidence/search-log.csv"), list(LOG[0]), LOG); refuse(2, "novelty.md is missing", "no novelty percentage"); W("2-question/novelty.md", novelty.render(novelty.compute(*novelty.project(r))[1]).replace("40%", "90%", 1)); refuse(2, "does not match", "novelty percentage raised by hand")
    assert novelty.main([r]) == 0; refuse(2, "'first'", "claim to be the first study")
    fill("2-question/question.md", What_is_missing="not found in the searches of 3 May"); refuse(2, "judge.md", "no second reading")
    J = "Read on: 3 May\nPOINT 1: the nearest paper used another score\nANSWER 1:\nPOINT 2: the age of the rats is not given anywhere\nANSWER 2: adult rats of 10 weeks, added to the design\n"; W("2-question/judge.md", J); refuse(2, "point 1", "second reading left without an answer")
    J = J.replace("ANSWER 1:", "ANSWER 1: the two scores measure the same thing, Dr S agrees"); W("2-question/judge.md", J); ok(2)
    # 3
    fill("3-design/design.md", Hypothesis="Caffeine 10 mg/kg raises the score", Design="two parallel groups", Groups="vehicle; caffeine 10 mg/kg", Primary_outcome="alertness score at 2 h", Experimental_unit="rat, one per cage",
         Random_allocation="computer list", Blinding="scorer blind", Exclusion_rules="illness before dosing", Confounders="time of day, blocked", Smallest_effect_that_matters="1.5 SD, Doe2020 line 2", Planned_analysis="Welch t test", Read_by="Dr S, 5 May")
    W("3-design/judge.md", J); o = {"d": 1.5, "power": 0.8}; res = sample_size.compute("two-means", o)
    W("3-design/sample-size.json", json.dumps({"design": "two-means", "input": o, "result": dict(res, **{"n per group": 5}), "effect size source": "Doe2020 line 2"})); refuse(3, "do not match", "sample size changed by hand")
    W("3-design/sample-size.json", json.dumps({"design": "two-means", "input": o, "result": res, "effect size source": "Doe2020 line 2"})); ok(3)
    keep = {p: read(os.path.join(r, p)) for p in ("3-design/design.md", "3-design/sample-size.json")}
    os.remove(os.path.join(r, "3-design/sample-size.json")); assert "sample-size.json is missing" in " ".join(gate.g3(r))
    fill("3-design/design.md", Sample_size_by_a_statistician="Dr T, 6 May, mixed model, 9 per group"); assert gate.g3(r) == [], gate.g3(r)      # a design the program does not cover
    for p, v in keep.items():
        W(p, v)
    # 4
    H = "assay,question it answers,if the result is negative,sample,samples,cost per sample,where,decision,reason\n"
    W("4-assays/judge.md", J); fill("4-assays/decision.md", Decided_by="M K")
    W("4-assays/assays.csv", H + "alertness score,the primary one,no effect,rat,16,0,here,keep,primary\nELISA,mechanism,mechanism dropped,serum,16,900,outside,keep,cheap\n"); refuse(4, "more than the budget", "assays above the budget")
    W("4-assays/assays.csv", H + "alertness score,the primary one,no effect,rat,16,0,here,keep,primary\nELISA,mechanism,mechanism dropped,serum,16,200,outside,keep,one marker\nPCR,,,,,,,drop,answers the same question\n"); ok(4)
    # 5
    W("5-evidence/text/Doe2020.md", "Introduction ^p1-1\nCaffeine helped in earlier studies [3]. ^p1-2\nResults ^p2-1\nAlertness rose by 14% (95% CI 4 to 24) in the caffeine group. ^p2-2\nCaffeine did not significantly reduce sleep time in this trial. ^p2-3\n")
    W("5-evidence/text/Roe2021.md", "Results ^p1-1\nReaction time fell by 41 ms after caffeine in 30 nurses. ^p1-2\n")
    good = "Doe2020 | 4 | human trial | Alertness rose by 14% (95% CI 4 to 24) in the caffeine group.\nRoe2021 | 2 | human trial | Reaction time fell by 41 ms after caffeine in 30 nurses.\n"
    for bad, word, what in (("Doe2020 | 4 | t | Alertness rose by 41% (95% CI 4 to 24)", "card FAIL", "card with a wrong number"), ("Doe2020 | 2 | t | Alertness rose by 14% (95% CI 4 to 24)", "card MOVED", "card on the wrong line"),
                            ("Doe2020 | 5 | t | significantly reduce sleep time in this trial.", "card CUT", "quote with the 'not' cut off"), ("Doe2020 | 2 | t | Caffeine helped in earlier studies [3].", "SECOND-HAND", "quote about other people's work"),
                            ("Poe1999 | 4 | t | Alertness rose by 14% in all", "no such paper", "card from a paper that is not here")):
        W("5-evidence/cards.txt", good + bad + "\n"); refuse(5, word, what)
    W("5-evidence/cards.txt", good); s = os.path.join(r, "5-evidence/support.csv"); cards.draft_support(good, s); refuse(5, "no meaning check", "cards without a meaning check")
    cards.draft_support(good.replace("Reaction time fell by 41 ms after caffeine in 30 nurses.", "Reaction time fell by 41 ms after caffeine"), s); x = rows(s); x[1]["verdict"] = "not supported"; save_rows(s, cards.SUPPORT, x)
    cards.draft_support(good, s); assert rows(s)[1]["verdict"] == ""      # a longer quote is judged again
    x = rows(s)
    for q in x:
        q.update(verdict="supported", reason="adults, 2 h")
    x[0]["verdict"] = "not supported"; save_rows(s, cards.SUPPORT, x); refuse(5, "not supported", "card the second reading rejected")
    x[0]["verdict"] = "supported"; save_rows(s, cards.SUPPORT, x); refuse(5, "disagree", "no word on papers that disagree")
    fill("5-evidence/coverage.md", Papers_against_our_view="none found, search of 3 May: caffeine no effect"); ok(5)
    # 6
    raw = [["rat", "arm", "score"]] + [[f"r{i}", "vehicle" if i < 8 else "caffeine", str(round((5 if i < 8 else 7) + (i % 4) * 0.4, 1))] for i in range(16)]
    csvt = lambda d: "\n".join(",".join(q) for q in d) + "\n"
    assert "Lock" in hook("Read", file_path="6-results/raw/data.csv") and "Lock" in hook("Bash", command="head 6-results/raw/data.csv"); caught.append("opening the data before the plan is locked")
    empty = read(os.path.join(r, "6-results/statistician.md")); assert not gate.plan_ready(r)
    W("6-results/statistician.md", "Statistician: Dr T\nMethod: mixed model\nProgram and version: R 4.4\nPlan written before the data were opened: yes, 6 May\nSent on: 9 May\n")
    assert gate.plan_ready(r) and "results.md: put" in " ".join(gate.g6(r) if os.path.exists(os.path.join(r, "6-results/raw/data.csv")) else (W("6-results/raw/data.csv", csvt(raw)), gate.g6(r))[1])
    W("6-results/statistician.md", empty)
    assert "Lock" in hook("Grep", pattern="r1", path="6-results/raw")
    bad = [list(q) for q in raw]; bad[3][2] = "-52"; W("6-results/raw/data.csv", csvt(bad)); refuse(6, "not locked", "no locked plan")
    W("6-results/columns.csv", "column,type,min,max,allowed,unit,role,missing ok\nrat,id,,,,,unit,no\narm,group,,,vehicle;caffeine,,group,no\nscore,number,0,10,,points,outcome,no\n")
    plan = {"unit": "rat", "analyses": [{"id": "A1", "role": "primary", "question": "Is the score higher?", "test": "welch_t", "outcome": "score", "group": "arm", "groups": ["vehicle", "caffeine"]}]}
    W("6-results/plan.json", json.dumps(plan)); W("6-results/judge.md", J); fill("6-results/reading.md", What_the_primary_result_says="higher score", What_it_does_not_say="nothing about people", Read_by="M K")
    run = lambda *a: subprocess.run([sys.executable, os.path.join(KIT, "scripts", "analyse.py"), *a], cwd=r, capture_output=True, text=True, encoding="utf-8")
    assert run("lock", "6-results/plan.json").returncode == 0
    assert "never changed" in hook("Edit", file_path="6-results/raw/data.csv") and "never changed" in hook("Bash", command="sed -i s/-52/5/ 6-results/raw/data.csv"); caught.append("changing the raw data")
    if have:
        refuse(6, "outside 0 to 10", "impossible value in the data")
        W("6-results/decisions.csv", "row,column,value,decision,new value,reason,by\n4,score,-52,correct,5.8,lab book page 9,M K\n")
        go = ("6-results/plan.json", "6-results/raw/data.csv", "--decisions", "6-results/decisions.csv")
        assert run("run", *go).returncode == 0
        md = read(os.path.join(r, "6-results/results.md")); W("6-results/results.md", md.replace("P < 0.001", "P < 0.0001")); refuse(6, "do not match", "result changed by hand"); W("6-results/results.md", md)
        plan["analyses"][0]["test"] = "mann_whitney"; W("6-results/plan.json", json.dumps(plan)); refuse(6, "changed after it was locked", "test changed after the lock")
        plan["analyses"][0]["test"] = "welch_t"; W("6-results/plan.json", json.dumps(plan)); ok(6)
        eff = json.loads(read(os.path.join(r, "6-results/results.json")))[0]["effect"]["value"]
    else:
        print("stage 6 skipped: scipy is not installed here"); gate.CHECKS[6] = lambda root: []; ok(6); W("7-paper/notes.md", "difference 2 points"); eff = 2
    # 7
    draft = lambda s: f"---\ntitle: x\n---\n\n# Abstract\n\n## Background\nTired rats need help.\n\n## Results\nCaffeine raised the score by {eff:g} points in rats.\n\n# Introduction\n{s}\nMen and women often work at night and must stay awake through long shifts, and this costs them sleep, attention and health in ways that hospitals know well and rarely measure with care.\n\n# Results\nThe score was higher by {eff:g} points.\n\n# Conclusion\nThe drug helped tired rats in this model.\n"
    base = "In people, alertness went up by 14% [@Doe2020]."
    W("7-paper/keys.csv", "key,paper\nDoe2020,Doe2020\nRoe2021,Roe2021\n"); bib = "@article{Doe2020,\n title={x}\n}\n"; W("7-paper/references.bib", bib)
    W("7-paper/verify-report.md", "- Result: **0 FAIL**, 0 WARN, 1 PASS\n| Doe2020 | PASS | |\n"); W("7-paper/review.md", "- MAJOR: 2  \u00b7  MINOR: 2\n"); W("7-paper/author-decisions.md", "MAJOR 1:\nMAJOR 2: we added the limit to the discussion\n")
    for s_, word, what in (("In people, alertness went up by 41% [@Doe2020].", "41 is not on the cards", "41 for 14, with a real paper cited"), ("In people, alertness went up by 17% [@Doe2020].", "17 is not in any", "number from nowhere"),
                           ("Alertness rose by 14% (95% CI 4 to 24) in the caffeine group [@Doe2020].", "copied", "sentence copied from a paper"), (base + " It is safe [@Ghost2019].", "[@Ghost2019] is not in", "citation without a reference"),
                           (base + "\n\u26a0\ufe0f NO-SOURCE", "NO-SOURCE", "open marker")):
        W("7-paper/draft.md", draft(s_)); refuse(7, word, what)
    W("7-paper/draft.md", draft(base)); time.sleep(0.02); W("7-paper/citation-review.md", "- Support: 1 SUPPORTS, 0 PARTIAL, 1 DOES NOT SUPPORT\n"); refuse(7, "1 DOES NOT SUPPORT", "source that does not support the sentence")
    W("7-paper/citation-review.md", "- Support: 1 SUPPORTS, 0 PARTIAL, 0 DOES NOT SUPPORT\n"); refuse(7, "never read by the citation-verifier", "cited sentence nobody verified")
    import io, contextlib
    with contextlib.redirect_stdout(io.StringIO()):
        assert gate.main([r, "--reviewed"]) == 0
    W("7-paper/verify-report.md", "- Result: **1 FAIL**, 0 WARN, 0 PASS\n| Doe2020 | FAIL | RETRACTED |\n"); refuse(7, "a reference failed", "retracted reference")
    W("7-paper/verify-report.md", "- Result: **0 FAIL**, 0 WARN, 1 PASS\n| Doe2020 | PASS | |\n")
    refuse(7, "2 MAJOR point(s), 1 answered", "reviewer's point without an answer"); W("7-paper/author-decisions.md", "MAJOR 1: the dose is now given in the methods\nMAJOR 2: we added the limit to the discussion\n")
    refuse(7, "wait for the researcher", "nobody read the key sentences")
    assert "Only the researcher" in hook("Write", file_path="7-paper/researcher-check.csv") and hook("Bash", command="echo yes >> 7-paper/researcher-check.csv"); caught.append("a model filling in the researcher's check")
    c = gate.make_check(r); assert any("Tired rats need" in q["sentence"] for q in c) and any("helped tired rats" in q["sentence"] for q in c) and len(c) >= 4 and any("14%" in q["evidence"] for q in c)
    for q in c:
        q.update({"right (yes/no)": "yes", "checked by": "M K"})
    save_rows(os.path.join(r, "7-paper/researcher-check.csv"), gate.CHECK, c); ok(7)
    # 8
    refuse(8, "disclosure", "no AI statement")
    fill("8-submit/journal.md", Journal="J", Instructions_for_authors_read_on="3 May", Word_limit="4000", **{"Journal's_rule_on_AI_tools": "statement", "Chosen_by": "M K"})
    save_rows(os.path.join(r, "8-submit/checklist.csv"), ["item", "state", "where or why"], [dict(q, state="done", **{"where or why": "page 1"}) for q in rows(os.path.join(r, "8-submit/checklist.csv"))])
    W("logs/ai-use.csv", "date,tool,used for,checked by\n3 May,Claude,drafting,M K\n"); W("8-submit/cover-letter.md", "word " * 90); W("8-submit/questions.md", "".join(f"Question {i}: why did you choose this dose?\nAnswer:\n" for i in range(12))); refuse(8, "0 of 10", "questions left without answers"); W("8-submit/questions.md", "".join(f"Question {i}: why?\nAnswer: because the design needed it, see page {i}\n" for i in range(10)))
    W("8-submit/disclosure.md", "word " * 30); refuse(8, "does not name Claude", "AI tool left out of the statement"); W("8-submit/disclosure.md", "Claude helped with drafting. " + "word " * 30); ok(8)
    assert all(v == "closed" for v in gate.state(r).values())
    # after closing
    assert "Only the kit" in hook("Write", file_path="logs/stages.json") and hook("Bash", command="echo {} > logs/stages.json") and hook("Bash", command="python -c \"open('logs/stages.json','w')\""); caught.append("closing a stage by editing the record")
    A("5-evidence/coverage.md", "new line\n"); assert gate.state(r)[5] == "changed" and "Stage 5" in hook("Edit", file_path="7-paper/draft.md"); caught.append("working on after an earlier stage changed")
    for free in (dict(command="python \"C:/kit/scripts/gate.py\" . --stage 5"), dict(command="git status"), dict(command="ls 7-paper"), dict(command="cat logs/stages.json"), dict(command="grep \"open\" 5-evidence/papers.csv")):
        assert hook("Bash", **free) == "", free
    assert gate.close(r, 5) == [] and gate.state(r)[6] == gate.state(r)[7] == "open"; caught.append("a paper left closed on evidence that changed")
    assert guard_hook.judge({"tool_name": "Write", "tool_input": {"file_path": os.path.join(tmp.name, "other.txt")}, "cwd": tmp.name}) is None
    tmp.cleanup(); print(f"sample project: all eight stages closed; {len(caught)} planted mistakes stopped:"); print("\n".join("  - " + q for q in caught))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); sys.exit(main())
