#!/usr/bin/env python3
"""check_data.py - look at every column of a data file before any analysis. No model inside. Changes nothing.

columns.csv describes the file, one row per column of the data:
    column, type (number | whole | group | text | date | id), min, max, allowed (a;b;c), unit, role (outcome | group | unit | input | other), missing ok (yes/no)
role "unit" = the thing that was randomised (animal, patient, dish): repeated values mean repeated measures.

Reports missing cells, text in number columns, impossible values, unknown group names, repeated rows, columns nobody
described. The word None is read as a word, not as a gap. A missing outcome is always reported: ask why before anything else.
A strange value is either real and rare (keep it) or an error (go back to the lab record). The researcher decides, and
writes it in decisions.csv: row, column, value, decision (keep | correct | exclude), new value, reason, by.

Usage:  python check_data.py <data.csv> <columns.csv> [--decisions decisions.csv]
        python check_data.py --selftest
Exit 0 when nothing is open.
"""
import os, re, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kitlib import GAP, filled, number, rows, utf8, write


def check(data, cols, decided=()):
    out, done, gone, data = [], set(), set(), [dict(r) for r in data]
    if not data:
        return [("", "", "the data file is empty or missing")]
    for d in decided:
        i, c, what = d.get("row", ""), d.get("column", "").lower(), d.get("decision", "").lower()
        if what not in ("keep", "correct", "exclude") or not filled(d.get("reason")) or not filled(d.get("by")):
            out.append((i, c, "decisions.csv: needs keep, correct or exclude, a reason and a name")); continue
        if not i.isdigit() or not 2 <= int(i) < len(data) + 2 or c != "row" and c not in data[0]:
            out.append((i, c, "decisions.csv: no such row or column")); continue
        if what == "correct":                              # a corrected value is checked like any other
            data[int(i) - 2][c] = d.get("new value", "")
        elif what == "exclude" and c == "row":
            gone.add(int(i))
        else:
            done.add((i, c))
    spec = {c["column"].lower(): c for c in cols if c.get("column")}
    for h in data[0]:
        if h not in spec:
            out.append(("", h, "column not described in columns.csv"))
    for h, c in spec.items():
        if h not in data[0]:
            out.append(("", h, "described, but not in the data")); continue
        kind, lo, hi = c.get("type", "").lower(), number(c.get("min", "")), number(c.get("max", ""))
        if kind not in ("number", "whole", "group", "text", "date", "id"):
            out.append(("", h, f"type '{kind}' is not known")); continue
        if kind in ("number", "whole") and (lo is None or hi is None):
            out.append(("", h, "give the lowest and highest possible value (min, max)"))
        allowed = {a.strip() for a in c.get("allowed", "").split(";") if a.strip()}
        if kind == "group" and not allowed:
            out.append(("", h, "list the allowed group names"))
        seen = {}
        for i, r in enumerate(data, 2):                       # 2: the row number Excel shows
            v = r.get(h, "")
            if i in gone or (str(i), h) in done:
                continue
            if v.lower() in GAP:
                if c.get("missing ok", "").lower() != "yes" or c.get("role", "").lower() == "outcome":
                    out.append((i, h, "missing" + (" outcome: find out why before leaving it out" if c.get("role", "").lower() == "outcome" else "")))
                continue
            if kind in ("number", "whole"):
                x = number(v)
                if x is None:
                    out.append((i, h, f"'{v}' is not a number"))
                elif kind == "whole" and x != int(x):
                    out.append((i, h, f"{v} is not a whole number"))
                elif lo is not None and x < lo or hi is not None and x > hi:
                    out.append((i, h, f"{v} is outside {c.get('min')} to {c.get('max')}"))
            elif kind == "group" and v not in allowed:
                out.append((i, h, f"'{v}' is not one of {'; '.join(sorted(allowed))}"))
            elif kind == "id":
                if v in seen:
                    out.append((i, h, f"'{v}' is already in row {seen[v]}"))
                seen[v] = i
    first = {}
    for i, r in enumerate(data, 2):
        t = tuple(r.values())
        if i in gone:
            continue
        if t in first and (str(i), "row") not in done:
            out.append((i, "row", f"the same as row {first[t]}"))
        first.setdefault(t, i)
    return out


def selftest():
    cols = [dict(zip(["column", "type", "min", "max", "allowed", "role", "missing ok"], r)) for r in (
        ["rat", "id", "", "", "", "unit", "no"], ["arm", "group", "", "", "Control;Caffeine", "group", "no"],
        ["dose", "number", "0", "50", "", "input", "no"], ["effect", "text", "", "", "", "other", "no"], ["sleep", "number", "0", "24", "", "outcome", "yes"])]
    data = [dict(zip(["rat", "arm", "dose", "effect", "sleep"], r)) for r in (
        ["1", "Control", "0", "None", "8"], ["2", "Caffeine", "-10", "None", "7"], ["3", "caffeine", "10", "None", ""],
        ["3", "Caffeine", "1,5", "None", "90"])]
    got = [(a, b) for a, b, _ in check(data, cols)]
    assert got == [(4, "rat")] * 0 + [(5, "rat"), (4, "arm"), (3, "dose"), (5, "dose"), (4, "sleep"), (5, "sleep")], got
    d = [{"row": "5", "column": "sleep", "decision": "exclude", "reason": "typing error, no record", "by": "MK"}]
    assert (5, "sleep") not in [(a, b) for a, b, _ in check(data, cols, d)]
    fix = lambda v: [{"row": "5", "column": "sleep", "decision": "correct", "new value": v, "reason": "lab book", "by": "MK"}]
    assert (5, "sleep") in [(a, b) for a, b, _ in check(data, cols, fix("250"))] and (5, "sleep") not in [(a, b) for a, b, _ in check(data, cols, fix("9"))]
    assert not [1 for a, _, _ in check(data, cols, [{"row": "5", "column": "row", "decision": "exclude", "reason": "wrong animal", "by": "MK"}]) if a == 5]
    assert check([], cols)
    print("check_data selftest ok")
    return 0


def main(argv):
    utf8()
    if "--selftest" in argv:
        return selftest()
    dec = []
    if "--decisions" in argv:
        i = argv.index("--decisions"); dec = rows(argv[i + 1]); argv = argv[:i] + argv[i + 2:]
    if len(argv) != 2:
        print(__doc__); return 2
    data = rows(argv[0])
    res = check(data, rows(argv[1]), dec)
    for r, c, why in res:
        print(f"{'row ' + str(r) if r else 'file':8} {c}: {why}")
    print(f"\n{len(data)} rows. " + (f"{len(res)} open point(s): the researcher decides each one" if res else "nothing open"))
    return 1 if res else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
