"""Leak check for an agnostic kit: finds traces of the project the kit was extracted from.

Flags, per file and line:
  term    a word from agnostic-terms.txt (next to this script) or from --terms FILE (one per line, # comments)
  path    an absolute machine path (C:\\..., /home/..., /Users/...)
  email   an e-mail address
  script  a non-Latin letter (kits are written in English; a quoted name or rule from the source leaked)
Usage:  python agnostic_check.py KIT_DIR [--terms FILE]   -> findings, exit 0 clean / 1 leaks
        python agnostic_check.py --selftest
Stdlib only.
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEXT = {".md", ".py", ".js", ".mjs", ".ts", ".tsx", ".swift", ".json", ".txt", ".yaml", ".yml", ".toml", ".html", ".csv", ".sh", ".ps1"}
PATTERNS = {
    "path": re.compile(r"\b[A-Za-z]:[\\/][\w ]|/(?:home|Users)/\w"),
    "email": re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"),
    "script": re.compile(r"[^\x00-\u024F\u2000-\u2BFF\uFE00-\uFE0F\U0001F000-\U0001FFFF]"),  # ponytail: Latin + punctuation/symbols/emoji allowed
}


def load_terms(*files):
    terms = []
    for f in files:
        if f and Path(f).is_file():
            terms += [t.strip() for t in Path(f).read_text(encoding="utf-8").splitlines()
                      if t.strip() and not t.lstrip().startswith("#")]
    return terms


# Kits for one field, by name. Only these words, these sample texts and non-Latin letters are let through, only there.
# Every other private term, machine path and e-mail address is still a leak.
FIELD_KITS = {"scientific-research-kit": {
    "terms": {"anthropic", "dose", "europe pmc", "pharmacolog", "pmcid", "pmid", "receptor"},
    "texts": ["you@example.com", "C:\\Users\\<you>", "ncbi.nlm.nih.gov/home/about"],
    "kinds": {"script"}}}


def check(kit, terms):
    field = FIELD_KITS.get(Path(kit).resolve().name, {})
    terms = [t for t in terms if t.lower() not in field.get("terms", ())]
    term_re = re.compile("|".join(re.escape(t) for t in terms), re.I) if terms else None
    found = []
    # Third-party files copied unchanged, listed by hash in a MANIFEST.json: their author's product names are not our leak.
    vendored = set()
    for m in Path(kit).rglob("MANIFEST.json"):
        listed = json.loads(m.read_text(encoding="utf-8"))
        if isinstance(listed, dict) and isinstance(listed.get("files"), dict):
            vendored |= {m, *(m.parent / f for f in listed["files"])}
    for p in sorted(Path(kit).rglob("*")):
        if not p.is_file() or p.suffix.lower() not in TEXT:
            continue
        for n, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            for sample in field.get("texts", ()):
                line = line.replace(sample, "")
            hits = [("term", term_re.search(line))] if term_re and p not in vendored else []
            hits += [(k, rx.search(line)) for k, rx in PATTERNS.items() if k not in field.get("kinds", ())]
            for kind, m in hits:
                if m:
                    found.append(f"{p.relative_to(kit).as_posix()}:{n}: [{kind}] {m.group(0)!r} in: {line.strip()[:100]}")
    return found


def selftest():
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        k = Path(t)
        (k / "README.md").write_text("Generic kit. Fill {{PROJECT_NAME}}.\n", encoding="utf-8")
        (k / "bad.md").write_text("Built for Acme Corp.\nSee D:\\work\\x.\nMail a@b.com\nقاعدة\n", encoding="utf-8")
        out = check(k, ["acme corp"])
        kinds = sorted(re.search(r"\[(\w+)\]", f).group(1) for f in out)
        (k / "vendor").mkdir()
        (k / "vendor" / "MANIFEST.json").write_text('{"files": {"a.md": "0"}}', encoding="utf-8")
        (k / "vendor" / "ours.md").write_text("Acme Corp\n", encoding="utf-8")
        (k / "vendor" / "a.md").write_text("Acme Corp\nD:\\work\\x\n", encoding="utf-8")
        extra = [f for f in check(k, ["acme corp"]) if f not in out]
        f = k / "scientific-research-kit"
        f.mkdir()
        (f / "a.md").write_text("Dose, \u062f\u0648\u0627\u0621, you@example.com\nAcme Corp\nD:\\work\\x\nMail a@b.com\n", encoding="utf-8")
        ours = [x.split(": ")[0] + re.search(r"\[\w+\]", x).group(0) for x in check(f, ["acme corp", "dose"])]
        ok = ours == ["a.md:2[term]", "a.md:3[path]", "a.md:4[email]"] and [f.split(": ")[0] for f in extra] == ["vendor/a.md:2", "vendor/ours.md:1"] and "[path]" in extra[0] and kinds == ["email", "path", "script", "term"] and all(f.startswith("bad.md") for f in out)
    print("agnostic_check selftest " + ("ok" if ok else f"FAIL {out}"))
    return 0 if ok else 1


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows consoles default to cp1252
    if argv == ["--selftest"]:
        return selftest()
    if not argv or argv[0].startswith("-"):
        print(__doc__)
        return 2
    extra = argv[argv.index("--terms") + 1] if "--terms" in argv else None
    found = check(Path(argv[0]), load_terms(HERE / "agnostic-terms.txt", extra))
    for i, f in enumerate(found, 1):
        print(f"{i}. {f}")
    print(f"{len(found)} leaks in {argv[0]}")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
