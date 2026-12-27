"""System map check: refuses a system map with a missing or empty decision, or a part added without a reason.

It reads the "Decisions" and "Parts added" tables of the map (templates/system-map.md). Every decision in DECISIONS needs one
row with an answer of three words or more, or the path of a document that exists; "does not apply" needs "because" and a reason.
Every added part needs all its cells. Answers may be in any language; the headings, the names in backticks, "does not apply,
because", "(guess)" and "None." stay in English. "(guess)" marks an answer the agent filled in by itself: allowed while designing, refused with --final.

It reads the page only. It cannot see a false answer, a guess that is not marked, or a part that was added in the code and
not on the page: the person and the reviewer look for those.

Usage:  python system_check.py docs/system-map.md
        python system_check.py docs/system-map.md --final     an answer still marked (guess) fails too
        python system_check.py --selftest
Exit: 0 complete, 1 something is missing, 2 did not run (no map, unreadable). Stdlib only.
"""
import re
import sys
import tempfile
from pathlib import Path

DECISIONS = ("access", "secrets", "twice", "test-data", "way-back", "backup", "outside-down", "cost-limit", "alert", "busiest")
PART_COLUMNS = 4
GUESS = re.compile(r"[(\[]\s*guess[^)\]]*[)\]]", re.I)
SKIP = re.compile(r"\b((does not|doesn['’]t) apply|not applicable)\b", re.I)
REASON = re.compile(r"\bbecause\s+\w+\W+\w+", re.I)
DOC = re.compile(r"(?:`|\]\()([^`()]+\.(?:md|txt|html))(?:#[^)`]*)?[`)]", re.I)
DASHES = re.compile(r"^[\s|:-]*-[\s|:-]*$")


def words(cell):
    """Words in any language, without the guess marker."""
    return len(re.findall(r"\w+", GUESS.sub("", cell)))


def section(text, name):
    m = re.search(rf"^##[ \t]+{name}[ \t]*$(.*?)(?=^##[ \t]|\Z)", text, re.I | re.M | re.S)
    return m and m.group(1)


def rows(body):
    """(cells of every table row under a heading, whether the table is well formed). Header and dashes are left out."""
    lines = [ln.strip() for ln in body.splitlines() if ln.strip().startswith("|")]
    table = [[c.strip() for c in re.split(r"(?<!\\)\|", ln.removeprefix("|").removesuffix("|"))] for ln in lines]
    return table[2:], not lines or (len(lines) > 1 and bool(DASHES.match(lines[1])))


def check(text, exists):
    """exists(path) -> bool. Returns (problems, guesses)."""
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    out, guesses = [], []
    if "{{" in text:
        out.append("a {{placeholder}} is not filled")

    body = section(text, "Decisions")
    if body is None:
        out.append("no '## Decisions' section")
    found = {}
    table, formed = rows(body or "")
    if not formed:
        out.append("Decisions: the second line of the table is not dashes")
    for r in table:
        key = re.match(r"`([^`]+)`", r[0])
        if not key or key.group(1) not in DECISIONS:
            out.append(f"unknown decision row: {r[0] or '(empty)'}")
        elif key.group(1) in found:
            out.append(f"{key.group(1)}: more than one row")
        else:
            found[key.group(1)] = " ".join(r[1:])
    for key in DECISIONS:
        if key not in found:
            out.append(f"{key}: no row")
            continue
        answer = found[key]
        if GUESS.search(answer):
            guesses.append(key)
        if SKIP.search(answer) and not REASON.search(answer):
            out.append(f"{key}: 'does not apply' without 'because' and a reason")
        elif words(answer) < 3 and not DOC.search(answer):
            out.append(f"{key}: no answer")
        out += [f"{key}: `{p}` does not exist" for p in DOC.findall(answer) if not exists(p)]

    body = section(text, "Parts added")
    if body is None:
        out.append("no '## Parts added' section")
        return out, guesses
    parts, formed = rows(body)
    none = re.search(r"^None\.?\s*$", body, re.I | re.M)
    if not formed:
        out.append("Parts added: the second line of the table is not dashes")
    if not parts and not none:
        out.append("Parts added: neither a part nor the line None.")
    if parts and none:
        out.append("Parts added: a part and the line None.")
    for r in parts:
        name = r[0] or "(no name)"
        if len(r) != PART_COLUMNS:
            out.append(f"part {name}: {len(r)} cells, {PART_COLUMNS} expected")
        elif not words(r[0]) or any(words(c) < 2 for c in r[1:]):
            out.append(f"part {name}: part, signal, cheaper step and new problem all need words")
        if any(GUESS.search(c) for c in r):
            guesses.append(f"part {name}")
    return out, guesses


def looker(folder):
    """A path on the page counts from the page's own folder or from any folder above it, up to the repository."""
    def exists(p):
        for base in (folder, *folder.parents):
            if (base / p).is_file():
                return True
            if (base / ".git").exists():
                return False
        return False
    return exists


def selftest():
    def page(parts="None.\n", **change):
        cells = {d: "a full sentence about it" for d in DECISIONS} | {"access": "see `docs/access.md`"} | change
        return ("# Map\n## Decisions\n| Decision | Answer |\n|---|---|\n"
                + "".join(f"| `{k}` words | {v} |\n" for k, v in cells.items() if v is not None) + "\n## Parts added\n" + parts)

    def problems(text):
        return check(text, lambda p: p == "docs/access.md")[0]

    head = "| Part | Signal | Cheaper | Problem |\n|---|---|---|---|\n"
    assert problems(page()) == [], problems(page())
    assert problems("") == ["no '## Decisions' section"] + [f"{d}: no row" for d in DECISIONS] + ["no '## Parts added' section"]
    assert problems(page(backup=None)) == ["backup: no row"]
    for empty in ("", "TBD", "none", "-", "yes", "(guess)", "\u0644\u0627 \u064a\u0646\u0637\u0628\u0642"):
        assert problems(page(backup=empty)) == ["backup: no answer"], empty
    assert problems(page(alert="does not apply")) == ["alert: 'does not apply' without 'because' and a reason"]
    for bare in ("Does not apply, because x", "doesn’t apply to this app", "Not applicable to this app"):
        assert len(problems(page(alert=bare))) == 1, bare
    assert problems(page(alert="\u0631\u0633\u0627\u0644\u0629 \u0644\u0635\u0627\u062d\u0628 \u0627\u0644\u0645\u062d\u0644")) == [], "answers may be in any language"
    assert problems(page(alert="does not apply, because only I use it")) == []
    for gone in ("see `docs/gone.md`", "[matrix](docs/gone.md)", "`docs/gone.md#part`"):
        assert problems(page(access=gone)) == ["access: `docs/gone.md` does not exist"], gone
    assert problems(page(backup="{{how much may be lost}}")) == ["a {{placeholder}} is not filled"]
    assert problems(page() + "<!-- {{X}} -->") == []
    assert problems(page().replace("| `alert` words", "| `backup` words")) == ["backup: more than one row", "alert: no row"]
    assert problems(page().replace("`alert`", "`alarm`")) == ["unknown decision row: `alarm` words", "alert: no row"]
    assert problems(page("")) == ["Parts added: neither a part nor the line None."]
    assert problems(page(head + "| Queue | a report takes 40 s | made it faster | sent twice: request key |\n")) == []
    assert problems(page(head + "| Cache |  | none | stale |\n")) == ["part Cache: part, signal, cheaper step and new problem all need words"]
    assert problems(page(head + "| Cache | slow |\n")) == ["part Cache: 2 cells, 4 expected"]
    row = "| Queue | a report takes 40 s | made it faster | sent twice: request key |\n"
    assert problems(page(head + row + "\nNone.\n")) == ["Parts added: a part and the line None."]
    assert "Parts added: the second line of the table is not dashes" in problems(page(head.splitlines(True)[0] + row + row))
    for mark in ("(guess)", "[Guess]", "(guessed)", "(guess, not confirmed)"):
        assert check(page(backup="one day may be lost " + mark), lambda p: True) == ([], ["backup"]), mark
    assert problems(page().replace("## Parts added", "## Parts")) == ["no '## Parts added' section"]
    with tempfile.TemporaryDirectory() as d:
        docs = Path(d) / "docs"
        docs.mkdir()
        (Path(d) / ".git").mkdir()
        m = docs / "map.md"
        assert main([str(m)]) == 2, "no map"
        m.write_text(page(), encoding="utf-8")
        assert main([str(m)]) == 1, "the access matrix is missing"
        (docs / "access.md").write_text("x", encoding="utf-8")
        assert main([str(m)]) == 0
        m.write_bytes(page().replace("\n", "\r\n").encode())
        assert main([str(m)]) == 0, "Windows line endings"
        m.write_text(page(backup="one day may be lost (guess)"), encoding="utf-8")
        assert main([str(m)]) == 0 and main([str(m), "--final"]) == 1
        template = Path(__file__).resolve().parent.parent / "templates" / "system-map.md"
        if template.is_file():   # absent when only the scripts were copied into a project
            m.write_text(template.read_text(encoding="utf-8"), encoding="utf-8")
            assert main([str(m)]) == 1, "the template itself is not an answer"
            assert not [p for p in check(template.read_text(encoding="utf-8"), lambda p: True)[0] if "row" in p], "template and script name the same decisions"
    print("selftest OK: missing, empty, doubled and reasonless answers fail; no map is not a pass")


def main(argv):
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8", errors="replace")
    final = "--final" in argv
    argv = [a for a in argv if a != "--final"]
    if len(argv) != 1 or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if argv and argv[0] in ("-h", "--help") else 2
    path = Path(argv[0])
    try:
        problems, guesses = check(path.read_text(encoding="utf-8-sig"), looker(path.resolve().parent))
    except (OSError, UnicodeError) as e:
        print(f"DID NOT RUN: {e}")
        return 2
    if final:
        problems += [f"{g}: still a guess, the person has not confirmed it" for g in guesses]
    print("\n".join(problems + [f"{len(DECISIONS)} decisions, {len(guesses)} marked as a guess, {len(problems)} problems"]))
    return 1 if problems else 0


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
        sys.exit(0)
    sys.exit(main(sys.argv[1:]))
