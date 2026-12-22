"""Map check: refuses a back-end map that is unfilled or names a function, constraint or test that does not exist.

It reads the "Rules" and "Actions" tables of the map (templates/backend-map.md). Each row needs a home and a test, in
backticks. The name of a home must appear in a tracked or new file that is neither a document nor a test; the name of a test
in a test file (a tests, spec or e2e folder, or a name such as test_x, x_test, x.spec, XTest). A row with "(planned)" in its
first cell is counted and skipped. It finds names, also in a comment or an old table change. It cannot tell whether the
function still enforces the rule: the test does that.

Usage:  python map_check.py docs/backend-map.md
        python map_check.py docs/backend-map.md --final     a planned row fails too
        python map_check.py --selftest
Exit: 0 all found, 1 something is missing, 2 did not run (no map, no rows, not a git repository). Stdlib only.
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

EMPTY = re.compile(r"^\W*(tbd|todo|n/?a|none|unknown|later)?\W*$", re.I)
DOC = {".md", ".mdx", ".txt", ".rst"}
TEST_FILE = re.compile(r"(^|/)(tests?|specs?|__tests__|e2e)/|(^|/)test[_-][^/]*$|[_.-](test|spec)s?\.\w+$")
TEST_CLASS = re.compile(r"(^|/)Test[A-Z][^/]*$|[a-z0-9](Tests?|Spec)\.\w+$")
CODE_FILE = re.compile(r"\.(py|jsx?|tsx?|mjs|cjs|php|rb|go|rs|java|kt|cs|swift|dart|vue|svelte|sql)$", re.I)
COLUMNS = {"Rules": ("home", "test"), "Actions": ("home", "succeeds together", "sent twice", "two at once", "test")}


def rows(text, section):
    """[{column: cell}] of the first table under '## section'; None when there is no such section."""
    m = re.search(rf"^##\s*{section}\s*$(.*?)(?=^## |\Z)", text, re.I | re.M | re.S)
    if not m:
        return None
    table = [[c.strip() for c in re.split(r"(?<!\\)\|", ln.strip().removeprefix("|").removesuffix("|"))]
             for ln in re.search(r"(?:^[ \t]*\|.*(?:\n|\Z))*", m.group(1)[max(m.group(1).find("|"), 0):], re.M).group(0).splitlines()]
    if len(table) < 3:
        return []
    head = [h.lower() for h in table[0]]
    return [dict(zip(head, r + [""] * len(head))) for r in table[2:]]


def names(cell):
    """Last part of each backticked name: `orders.place(c, n)` and `orders.py::place` give place; a sentence stays whole."""
    found = []
    for n in re.findall(r"`([^`]+)`", cell):
        n, head = n.strip(), n.split("(")[0].strip()
        found.append(n if CODE_FILE.search(n) or " " in head else re.split(r"[.:#/\\>]", head)[-1])
    return [n for n in found if n]


def present(name, texts):
    return any(re.search(rf"(?<!\w){re.escape(name)}(?!\w)", t) for t in texts)


def check(text, files):
    """files: {path: content}. Returns (problems, number of rows, planned rows)."""
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    source = {p: t for p, t in files.items() if Path(p).suffix.lower() not in DOC}
    tests = {p: t for p, t in source.items() if TEST_FILE.search(p.lower()) or TEST_CLASS.search(p)}
    code = {p: t for p, t in source.items() if p not in tests}
    out, count, planned = [], 0, []
    for section, needed in COLUMNS.items():
        table = rows(text, section)
        if table is None:
            out.append(f"no '## {section}' section")
            continue
        if not table:
            out.append(f"'## {section}' has no row")
            continue
        out += [f"'## {section}' has no '{c}' column" for c in needed if c not in table[0]]
        for r in table:
            count += 1
            label = next(iter(r.values())) or f"{section} row {count}"
            if "(planned)" in label.lower():
                planned.append(label)
                continue
            for column, cell in r.items():
                if column not in ("home", "test") and EMPTY.match(cell):
                    out.append(f"{label}: '{column}' is empty")
            for column, where in (("home", code), ("test", tests)):
                wanted = names(r.get(column, ""))
                if not wanted:
                    out.append(f"{label}: no {column} in backticks")
                for n in wanted:
                    if CODE_FILE.search(n):
                        out.append(f"{label}: {column} `{n}` is a file; name the function, constraint or test")
                    elif not present(n, where.values()):
                        out.append(f"{label}: {column} `{n}` not found in the {'code' if column == 'home' else 'tests'}")
    if "{{" in text:
        out.append("a {{placeholder}} is not filled")
    return out, count, planned


def repo_files(folder):
    def git(*a):
        return subprocess.run(["git", "-C", str(folder), *a], capture_output=True, check=True, timeout=60).stdout.decode("utf-8")
    root = Path(git("rev-parse", "--show-toplevel").strip())
    found = {}
    for p in git("-C", str(root), "ls-files", "-coz", "--exclude-standard").split("\0"):
        f = root / p
        if p and f.is_file() and f.stat().st_size < 1_000_000:   # ponytail: larger files are data or bundles, not source
            data = f.read_bytes()
            if b"\0" not in data:
                found[p] = data.decode("utf-8", errors="replace")
    return found


def selftest():
    a_map = ("# Map\n## Rules\n| Rule | Home | Test |\n|---|---|---|\n| Stock stays above zero | `stock.take_stock()` | `test_last_item` |\n"
             "## Actions\n| Action | Home | Succeeds together | Sent twice | Two at once | Test |\n|---|---|---|---|---|---|\n"
             "| Order | `place_order` | none, because one row | same order | locked | `test_order` |\n")
    files = {"app/stock.py": "def take_stock(): ...\ndef place_order(): ...", "tests/a.py": "def test_last_item(): ...\ndef test_order(): ...",
             "docs/map.md": a_map}
    assert check(a_map, files) == ([], 2, []), check(a_map, files)
    gone = dict(files, **{"app/stock.py": "def place_order(): ...\ndef take_stock_old(): ..."})
    assert check(a_map, gone)[0] == ["Stock stays above zero: home `take_stock` not found in the code"], "the map or a longer name is no proof"
    only_test = dict(files, **{"app/stock.py": "def place_order(): ...", "tests/a.py": files["tests/a.py"] + "\ntake_stock()"})
    assert len(check(a_map, only_test)[0]) == 1, "a home that only a test mentions does not exist"
    assert check(a_map, dict(files, **{"tests/a.py": "def test_order(): ..."}))[0] == ["Stock stays above zero: test `test_last_item` not found in the tests"]
    assert check(a_map.replace("same order", ""), files)[0] == ["Order: 'sent twice' is empty"]
    assert check(a_map.replace("`test_order`", "yes"), files)[0] == ["Order: no test in backticks"]
    assert check(a_map.replace("## Actions", "## Other"), files)[0] == ["no '## Actions' section"]
    assert check(a_map + "{{X}}", files)[0] and not check(a_map + "<!-- {{X}} -->", files)[0]
    assert names("`take_stock(c, qty)` `a.py::b` `Shop#c` `refuses a second (late) payment` `shop.py`") == [
        "take_stock", "b", "c", "refuses a second (late) payment", "shop.py"]
    assert "is a file" in check(a_map.replace("`place_order`", "`app/stock.py`"), files)[0][0]
    odd = {"app/latest.py": files["app/stock.py"], "specials/inspect.py": files["tests/a.py"]}
    assert [p.split(" ")[-1] for p in check(a_map, odd)[0]] == ["tests", "tests"], "latest is code, specials holds no tests"
    for p in ("src/a.spec.ts", "a_test.go", "test_a.py", "src/__tests__/a.js", "src/ShopTest.java", "TestShop.cs"):
        assert check(a_map, {"app/stock.py": files["app/stock.py"], p: files["tests/a.py"]})[0] == [], p
    late = a_map.replace("| Order |", "| Order (planned) |").replace("`place_order`", "`later`")
    assert check(late, files) == ([], 2, ["Order (planned)"])
    assert check(a_map.replace("Two at once", "Other"), files)[0] == ["'## Actions' has no 'two at once' column"]
    assert check(a_map.replace("| Stock stays above zero | `stock.take_stock()` | `test_last_item` |\n", ""), files)[0] == ["'## Rules' has no row"]
    assert check(a_map.replace("## Actions", "\n| Note | By |\n|---|---|\n| x | y |\n## Actions"), files)[0] == [], "a second table is not read"
    with tempfile.TemporaryDirectory() as d:
        m = Path(d) / "map.md"
        assert main([str(m)]) == 2, "no map"
        m.write_text(a_map, encoding="utf-8")
        assert main([str(m)]) == 2, "not a repository"
        subprocess.run(["git", "init", "-q", d], check=True)
        assert main([str(m)]) == 1, "the names exist nowhere"
        for p, t in files.items():
            (Path(d) / p).parent.mkdir(exist_ok=True)
            (Path(d) / p).write_text(t, encoding="utf-8")
        assert main([str(m)]) == 0
        m.write_text(late, encoding="utf-8")
        assert main([str(m)]) == 0 and main([str(m), "--final"]) == 1
        m.write_text("## Rules\n## Actions\n", encoding="utf-8")
        assert main([str(m)]) == 2, "no rows is not a pass"
    print("selftest OK: missing homes, tests, cells and sections fail; an empty map or no repository is not a pass")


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
        text = path.read_text(encoding="utf-8-sig")
        problems, count, planned = check(text, repo_files(path.resolve().parent))
    except (OSError, UnicodeError, subprocess.SubprocessError) as e:
        print(f"DID NOT RUN: {e}")
        return 2
    if not count:
        print("DID NOT RUN: the map has no rule and no action")
        return 2
    if final:
        problems += [f"{p}: still planned" for p in planned]
    print("\n".join(problems + [f"{count} rows, {len(planned)} planned and not checked, {len(problems)} problems"]))
    return 1 if problems else 0


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
        sys.exit(0)
    sys.exit(main(sys.argv[1:]))
