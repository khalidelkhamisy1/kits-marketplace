"""Vendor check: proves the copied skills are still byte for byte what their author published.

vendor/MANIFEST.json holds the SHA-256 of every copied file. A changed, missing or extra file fails.

Usage:  python vendor_check.py [VENDOR_DIR]              default: ../vendor next to this script
        python vendor_check.py VENDOR_DIR --plugin DIR   also check the skills a built plugin ships from it
        python vendor_check.py VENDOR_DIR --write        write a new manifest (only after reading an update's diff)
        python vendor_check.py --selftest
Exit: 0 identical, 1 different, 2 did not run. Stdlib only.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

OURS = {"MANIFEST.json", "SOURCE.md"}          # written by this kit, not by the author


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def found(vendor):
    return {p.relative_to(vendor).as_posix(): p for p in sorted(vendor.rglob("*"))
            if p.is_file() and p.relative_to(vendor).as_posix() not in OURS}


def check(vendor, plugin=None):
    want = json.loads((vendor / "MANIFEST.json").read_text(encoding="utf-8"))["files"]
    if not want:
        raise ValueError("the manifest is empty")
    have, out = found(vendor), []
    for f in sorted(set(want) | set(have)):
        if f not in have:
            out.append(f"{f}: missing")
        elif f not in want:
            out.append(f"{f}: not in the manifest")
        elif digest(have[f]) != want[f]:
            out.append(f"{f}: changed" + (" (line endings only)" if hashlib.sha256(
                have[f].read_bytes().replace(b"\r\n", b"\n")).hexdigest() == want[f] else ""))
    n = 0
    if plugin:
        for f, h in want.items():
            m = re.fullmatch(r"skills/[^/]+/([^/]+)/(.+)", f)
            if m:
                n += 1
                p = plugin / "skills" / m.group(1) / m.group(2)
                if not p.is_file():
                    out.append(f"plugin {m.group(1)}/{m.group(2)}: missing")
                elif digest(p) != h:
                    out.append(f"plugin {m.group(1)}/{m.group(2)}: changed")
        if not n:
            raise ValueError("no skills in the manifest to compare with the plugin")
    return out, len(want), n


def selftest():
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        v, p = Path(t) / "vendor", Path(t) / "plugin"
        for base in (v / "skills/group/widget", p / "skills/widget"):
            base.mkdir(parents=True)
            (base / "SKILL.md").write_bytes(b"---\nname: widget\n---\n")
        write(v)
        assert check(v, p) == ([], 1, 1)
        f = v / "skills/group/widget/SKILL.md"
        f.write_bytes(f.read_bytes().replace(b"\n", b"\r\n"))
        assert "line endings only" in check(v)[0][0]
        f.write_bytes(b"other")
        assert check(v)[0] == ["skills/group/widget/SKILL.md: changed"]
        f.unlink()
        (v / "extra.md").write_bytes(b"x")
        assert len(check(v)[0]) == 2, "one missing, one extra"
        (p / "skills/widget/SKILL.md").write_bytes(b"y")
        assert any(m.startswith("plugin") for m in check(v, p)[0])
        (v / "MANIFEST.json").write_text('{"files": {}}', encoding="utf-8")
        assert main([str(v)]) == 2, "an empty manifest is not a pass"
    print("selftest OK: changed, missing, extra, re-ended and wrongly built files all fail")


def write(vendor):
    files = {f: digest(p) for f, p in found(vendor).items()}
    (vendor / "MANIFEST.json").write_text(json.dumps({"files": files}, indent=1) + "\n", encoding="utf-8", newline="\n")
    return len(files)


def main(argv):
    if "--selftest" in argv:
        selftest()
        return 0
    if "-h" in argv or "--help" in argv:
        print(__doc__)
        return 0
    plugin = Path(argv[argv.index("--plugin") + 1]) if "--plugin" in argv else None
    vendor = Path(argv[0]) if argv and not argv[0].startswith("-") else Path(__file__).resolve().parent.parent / "vendor"
    try:
        if "--write" in argv:
            print(f"manifest written: {write(vendor)} files")
            return 0
        out, n, m = check(vendor, plugin)
    except Exception as e:
        print(f"DID NOT RUN: {e}")
        return 2
    for line in out:
        print(line)
    print(f"{n} vendored files" + (f", {m} built plugin files" if plugin else "") + (f": {len(out)} DIFFERENT" if out else ": all identical"))
    return 1 if out else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
