"""Ticket check: refuses a ticket that nobody could prove finished or safe.

Every ticket needs, in any order:
  - at least one acceptance criterion:   - [ ] ...
  - a security line:                     **Security:** <one exact condition>   and   **Security test:** <its test>
                                or:      **Security: none, because** <reason>
  - a check for the owner:               **Owner check:** do <this> on screen, expect <that>
                                or:      **Owner check: none, because** <reason>

Usage:  python ticket_check.py FILE_OR_FOLDER ...     a folder means its */issues/*.md files
        gh issue view 12 --json body -q .body | python ticket_check.py -
        python ticket_check.py --selftest
Exit: 0 all good, 1 a ticket is incomplete, 2 did not run (no ticket found, unreadable file). Stdlib only.
"""
import re
import sys
from pathlib import Path

VAGUE = re.compile(r"^\W*(tbd|todo|n/?a|yes|ok|none|later|secure|be secure|make it secure|follow best practices?|safe|works?|it works"
                   r"|<[^>]*>|\.{3})\W*$", re.I)


def field(text, name):
    """(value, none_reason) for a **Name:** line or a ## Name section; (None, None) when absent."""
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    m = re.search(rf"^\W*{name}\s*:?\W*none\s*,?\s*because\b[*_: \t]*(.*)$", text, re.I | re.M)
    if m:
        return None, m.group(1).strip()
    m = re.search(rf"^[\s>*_-]*{name}\s*:[*_ \t]*(.*)$", text, re.I | re.M)
    if m:
        return m.group(1).strip(), None
    m = re.search(rf"^#+\s*{name}\s*$\n+(.+?)(?=^#|\Z)", text, re.I | re.M | re.S)
    return (m.group(1).strip(), None) if m else (None, None)


def good(value, words=3):
    return bool(value) and not VAGUE.match(value) and len(re.findall(r"\w+", re.sub(r"<[^>]*>", "", value))) >= words


def check(text):
    out = []
    criteria = [c for c in re.findall(r"^[ \t]*[-*][ \t]*\[[ xX]\][ \t]*(.*)$", text, re.M)]
    if not any(good(c, 2) and not re.match(r"(acceptance )?criterion \d+$", c.strip(), re.I) for c in criteria):
        out.append("no acceptance criterion (- [ ] ...)")
    sec, none = field(text, "Security")
    if none is not None:
        if not good(none):
            out.append("'Security: none' needs a real reason")
    elif not good(sec):
        out.append("no exact security condition (**Security:** ...), or 'Security: none, because ...'")
    else:
        test, _ = field(text, "Security test")
        if not good(test):
            out.append("the security condition has no test (**Security test:** ...)")
    own, none = field(text, "Owner check")
    if none is not None:
        if not good(none):
            out.append("'Owner check: none' needs a real reason")
    elif not good(own, 5):
        out.append("no owner check (**Owner check:** do this on screen, expect that)")
    return out


def tickets(args):
    for a in args:
        p = Path(a)
        if p.is_dir():
            yield from sorted(f for f in p.rglob("*.md") if f.parent.name == "issues")
        else:
            yield p


def selftest():
    good_one = ("# 01: Invoices\n- [ ] The list shows my invoices\n\n**Security:** a signed-in user is refused another user's invoice\n"
                "**Security test:** user B asks for A's invoice id and gets a refusal\n"
                "**Owner check:** open Invoices, expect only your own three rows\n")
    assert check(good_one) == [], check(good_one)
    assert check(good_one.replace("**Security test:**", "**Note:**")) == ["the security condition has no test (**Security test:** ...)"]
    assert check(good_one.replace("a signed-in user is refused another user's invoice", "make it secure"))
    assert check(good_one.replace("- [ ] The list shows my invoices", "- [ ] Acceptance criterion 1"))
    assert check(good_one.replace("open Invoices, expect only your own three rows", "TBD"))
    none = "- [ ] Page title is new\n**Security: none, because** only public text changes\n**Owner check:** open the home page and expect the new title\n"
    assert check(none) == [], check(none)
    assert check(none.replace("only public text changes", ""))
    head = "- [ ] Title is new\n## Security\na visitor is refused the page\n## Security test\nopen it signed out, expect refusal\n## Owner check\nopen the page and expect the new title\n"
    assert check(head) == [], check(head)
    empty = good_one.replace("- [ ] The list shows my invoices", "- [ ]")
    assert check(empty) == ["no acceptance criterion (- [ ] ...)"], "an empty box is not a criterion"
    assert len(check("just an idea")) == 3
    assert main(["no-such-file.md"]) == 2 and main([]) == 2
    print("selftest OK: missing, empty, vague and template-only fields fail; complete tickets pass; no ticket is not a pass")


def main(argv):
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8", errors="replace")
    if "-h" in argv or "--help" in argv:
        print(__doc__)
        return 0
    try:
        texts = [("ticket", sys.stdin.read())] if argv == ["-"] else [(str(p), p.read_text(encoding="utf-8")) for p in tickets(argv)]
    except (OSError, UnicodeError) as e:
        print(f"DID NOT RUN: {e}")
        return 2
    if not any(t.strip() for _, t in texts):
        print("DID NOT RUN: no ticket found")
        return 2
    bad = 0
    for name, text in texts:
        problems = check(text)
        bad += bool(problems)
        print(f"{name}: " + ("ok" if not problems else "; ".join(problems)))
    print(f"{len(texts)} tickets, {bad} incomplete")
    return 1 if bad else 0


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
        sys.exit(0)
    sys.exit(main(sys.argv[1:]))
