"""New-dependency check: a package added to the project must exist, not be brand new, and have a person's yes.

A coding agent can invent a package name, and someone else can register that name later. A vulnerability scanner does
not notice: it only knows packages with published flaws. This compares the dependency files with a base commit and
asks the public registry about every new name.

Reads: package.json (npm), requirements*.txt and pyproject.toml (PyPI). Any other dependency file that changed is
reported as "did not run", never as clean.

Usage:  python deps_check.py [--root DIR] [--base REF] [--config FILE]    (default base: HEAD, compared with staged files)
        python deps_check.py --selftest
Config (scan-gate.json, all optional):
  "min_package_age_days": 14
  "approved_dependencies": ["name", ...]     names a person said yes to
  "private_packages": ["@acme/", ...]        name or prefix; never sent to a public registry
Exit: 0 clean, 1 finding, 2 did not run. Stdlib only.
"""
import datetime
import http.client
import json
import re
import subprocess
import sys
import tomllib
import urllib.parse
from pathlib import Path

CLEAN, FINDING, NOT_RUN = 0, 1, 2
UNSUPPORTED = {"cargo.toml", "go.mod", "gemfile", "pom.xml", "build.gradle", "build.gradle.kts", "composer.json",
               "pubspec.yaml", "packages.config", "pipfile", "environment.yml", "setup.py", "setup.cfg",
               "deno.json", "package.swift", "mix.exs", "directory.packages.props"}
UNSUPPORTED_SUFFIX = (".csproj", ".fsproj", ".vbproj")
NPM_KEYS = ("dependencies", "devDependencies", "optionalDependencies", "peerDependencies")


def git(root, *args):
    r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=60)
    if r.returncode:
        raise RuntimeError(f"git {args[0]} failed: {r.stderr.strip()[:200]}")
    return r.stdout


def only(argv, with_value, flags=(), free=0):
    """Raise on anything not understood: a mistyped option must never turn into a check that quietly did less."""
    i = 0
    while i < len(argv):
        if argv[i] in with_value:
            if i + 1 >= len(argv):
                raise ValueError(f"{argv[i]} needs a value")
            i += 1
        elif argv[i] not in flags:
            free -= 1
            if argv[i].startswith("-") or free < 0:
                raise ValueError(f"unknown option {argv[i]}")
        i += 1


def kind(path):
    name = path.rsplit("/", 1)[-1].lower()
    if name == "package.json":
        return "npm"
    if name == "pyproject.toml" or re.fullmatch(r"([\w.-]*[-_.])?requirements[\w.-]*\.(txt|in)", name) \
            or re.search(r"(^|/)requirements/[^/]+\.(txt|in)$", path.lower()):
        return "pypi"
    if name in UNSUPPORTED or name.endswith(UNSUPPORTED_SUFFIX):
        return "unsupported"
    return None


def pep508(line):
    """(name, source): source is 'registry' or the direct reference. None for blanks and options."""
    line = re.sub(r"(^|\s)#.*$", "", line).strip()
    line = re.sub(r"//[^/@\s]+@", "//***@", line)             # a password inside an address is never printed or stored
    if not line:
        return None
    if re.match(r"(-e|--editable)\b", line) or re.match(r"(git\+|https?://|file:)", line):
        return line, "direct"
    if line.startswith("-"):
        if re.match(r"(-r|--requirement|-c|--constraint|--hash)\b", line):
            return None                                       # the other file is listed by git on its own
        return (line, "direct") if "index-url" in line or "find-links" in line else None
    m = re.match(r"([A-Za-z0-9][A-Za-z0-9._-]*)\s*(\[[^\]]*\])?\s*(@)?", line)
    if not m:
        raise ValueError(f"cannot read dependency line: {line[:60]}")
    return re.sub(r"[-_.]+", "-", m.group(1)).lower(), "direct" if m.group(3) else "registry"


def parse(path, text):
    """{name: 'registry' | 'direct'} for one dependency file."""
    if not text.strip():
        return {}
    out = {}
    if kind(path) == "npm":
        data = json.loads(text)
        for key in NPM_KEYS:
            for name, spec in (data.get(key) or {}).items():
                spec = str(spec)
                if spec.startswith("npm:"):                   # alias: the real package is after npm:
                    name, spec = re.sub(r"(?<=.)@[^@/]*$", "", spec[4:]), "x"
                if spec.startswith(("workspace:", "file:", "link:")):
                    continue
                out[name] = "direct" if re.match(r"(git|https?:|github:|gitlab:|bitbucket:|[\w.-]+/[\w.-]+)", spec) else "registry"
        return out
    lines = text.splitlines()
    if path.lower().endswith(".toml"):
        data = tomllib.loads(text)
        proj = data.get("project") or {}
        lines = list(proj.get("dependencies") or [])
        groups = [*(proj.get("optional-dependencies") or {}).values(), *(data.get("dependency-groups") or {}).values(),
                  (data.get("build-system") or {}).get("requires") or [],
                  ((data.get("tool") or {}).get("uv") or {}).get("dev-dependencies") or []]
        lines += [d for g in groups for d in g if isinstance(d, str)]
        poetry = (data.get("tool") or {}).get("poetry") or {}
        tables = [poetry.get("dependencies") or {}, poetry.get("dev-dependencies") or {},
                  *[(g or {}).get("dependencies") or {} for g in (poetry.get("group") or {}).values()]]
        for t in tables:
            for name, spec in t.items():
                if name.lower() != "python" and not (isinstance(spec, dict) and "path" in spec):
                    direct = isinstance(spec, dict) and ({"git", "url"} & set(spec))
                    out[re.sub(r"[-_.]+", "-", name).lower()] = "direct" if direct else "registry"
    for line in lines:
        got = pep508(line)
        if got:
            out[got[0]] = got[1]
    return out


def lookup(eco, name):
    """First publish date from the public registry, or None when the name does not exist. Raises on no answer."""
    host, path = (("registry.npmjs.org", "/" + urllib.parse.quote(name, safe="@")) if eco == "npm"
                  else ("pypi.org", f"/pypi/{urllib.parse.quote(name, safe='')}/json"))
    conn = http.client.HTTPSConnection(host, timeout=20)      # fixed host: a package name can never change where this goes
    try:
        conn.request("GET", path, headers={"User-Agent": "deps-check", "Accept": "application/json"})
        r = conn.getresponse()
        if r.status == 404:
            return None
        if r.status != 200:
            raise RuntimeError(f"registry answered {r.status}")
        data = json.loads(r.read(80_000_000))
    finally:
        conn.close()
    if eco == "npm":
        stamp = (data.get("time") or {}).get("created")
    else:
        stamps = [f["upload_time_iso_8601"] for files in (data.get("releases") or {}).values() for f in files]
        stamp = min(stamps) if stamps else None
    if not stamp:
        raise RuntimeError("registry gave no publish date")
    return datetime.datetime.fromisoformat(stamp.replace("Z", "+00:00")).date()


def tree(root, ref):
    """Dependency files at a commit (ref) or in the index (None)."""
    out = git(root, "ls-files", "-z") if ref is None else git(root, "ls-tree", "-r", "-z", "--name-only", ref)
    return {f for f in out.split("\0") if f and kind(f) and "node_modules/" not in f}


def show(root, ref, path):
    return git(root, "show", f"{ref or ''}:{path}")


def check(root, base="HEAD", cfg=None, look=lookup, today=None):
    """[(status, message)]; an empty list means nothing new. base None: every package in use counts as new."""
    cfg = cfg or {}
    today = today or datetime.datetime.now(datetime.timezone.utc).date()
    min_age = int(cfg.get("min_package_age_days", 14))
    approved = {a.lower() for a in cfg.get("approved_dependencies", [])}
    private = tuple(p.lower() for p in cfg.get("private_packages", []))
    if base == "HEAD" and subprocess.run(["git", "-C", str(root), "rev-parse", "-q", "--verify", "HEAD"],
                                         capture_output=True).returncode:
        base = None                                           # first commit: everything is new
    before = tree(root, base) if base else set()
    out, new = [], {}
    old = {"npm": set(), "pypi": set()}                       # (name, source): same name from another place is new
    now = tree(root, None)
    for f in before:
        if kind(f) in old:
            try:
                old[kind(f)] |= set(parse(f, show(root, base, f)).items())
            except ValueError:
                pass                                          # an unreadable old file only makes more names count as new
    for f in sorted(now):
        text = show(root, None, f)
        if f in before and text == show(root, base, f):
            continue
        if kind(f) == "unsupported":
            out.append((NOT_RUN, f"{f} changed and this script cannot read it: check its new packages by hand"))
            continue
        try:
            names = parse(f, text)
        except ValueError as e:
            out.append((NOT_RUN, f"{f}: cannot be read ({e})"))
            continue
        for name, source in names.items():
            if (name, source) not in old[kind(f)]:            # ponytail: a direct address changed to another address is not seen
                new[(kind(f), name)] = (source, f)
    for (eco, name), (source, f) in sorted(new.items()):
        ok = (f"direct:{name}" if source == "direct" else name).lower() in approved
        if name.lower().startswith(private) and private:
            out.append((CLEAN, f"{name} ({f}): private package, not looked up"))
            continue
        if source == "direct":
            out.append((CLEAN if ok else FINDING, f"{name} ({f}): does not come from the package registry"
                        + (", approved" if ok else f"; needs a person's yes, as \"direct:{name}\" in approved_dependencies")))
            continue
        try:
            first = look(eco, name)
        except Exception as e:                                # no answer is not a pass
            out.append((NOT_RUN, f"{name} ({f}): no answer from the {eco} registry ({e})"))
            continue
        if first is None:
            out.append((FINDING, f"{name} ({f}): NO SUCH PACKAGE on {eco}. The name may be invented; do not install it"))
        elif (today - first).days < min_age:
            out.append((FINDING, f"{name} ({f}): first published {first}, less than {min_age} days ago"))
        elif not ok:
            out.append((FINDING, f"{name} ({f}): exists since {first}; new here, needs a person's yes, then add it to "
                                 "approved_dependencies"))
        else:
            out.append((CLEAN, f"{name} ({f}): exists since {first}, approved"))
    return out


def worst(rows):
    states = {s for s, _ in rows}
    return NOT_RUN if NOT_RUN in states else FINDING if FINDING in states else CLEAN


def selftest():
    import tempfile
    day = datetime.date(2026, 1, 20)
    known = {"widget-lib": datetime.date(2020, 1, 1), "fresh-lib": datetime.date(2026, 1, 18), "acme-http": day.replace(year=2019)}

    def fake(eco, name):
        if name == "offline-lib":
            raise RuntimeError("timeout")
        assert not name.startswith("@acme/"), "a private name was sent to the registry"
        return known.get(name)
    assert parse("requirements.txt", "Widget_Lib[x]>=1 # c\n-r other.txt\n\n") == {"widget-lib": "registry"}
    assert parse("requirements-dev.txt", "x @ https://acme.test/x.whl\n") == {"x": "direct"}
    assert parse("a/package.json", '{"dependencies":{"a":"^1","b":"acme/b","c":"npm:real@1"}}') == {
        "a": "registry", "b": "direct", "real": "registry"}
    assert parse("pyproject.toml", '[project]\ndependencies=["a>1"]\n[tool.poetry.dependencies]\npython="3"\nb="1"\n') == {
        "a": "registry", "b": "registry"}
    with tempfile.TemporaryDirectory() as t:
        root = Path(t)
        g = lambda *a: git(root, "-c", "user.name=t", "-c", "user.email=t", *a)
        g("init", "-q")
        (root / "requirements.txt").write_text("widget-lib\n", encoding="utf-8")
        g("add", "-A")
        assert worst(check(root, look=fake, today=day)) == FINDING, "first commit: names are new"
        g("commit", "-q", "--no-verify", "-m", "one")
        assert check(root, look=fake, today=day) == [], "nothing new"

        def after(text, cfg=None, name="requirements.txt"):
            (root / name).write_text(text, encoding="utf-8")
            g("add", "-A")
            rows = check(root, cfg=cfg, look=fake, today=day)
            return worst(rows), " ".join(m for _, m in rows)
        s, m = after("widget-lib\ninvented-lib\n", {"approved_dependencies": ["invented-lib"]})
        assert s == FINDING and "NO SUCH PACKAGE" in m, "approval cannot make an invented name pass"
        assert after("widget-lib\nfresh-lib\n", {"approved_dependencies": ["fresh-lib"]})[0] == FINDING
        assert after("widget-lib\nacme-http\n")[0] == FINDING, "old package, no yes yet"
        assert after("widget-lib\nacme-http\n", {"approved_dependencies": ["acme-http"]})[0] == CLEAN
        assert after("widget-lib\noffline-lib\n")[0] == NOT_RUN, "no answer is not a pass"
        assert after("widget-lib\n")[0] == CLEAN
        assert after('{"dependencies":{"@acme/ui":"1"}}', {"private_packages": ["@acme/"]}, "package.json")[0] == CLEAN
        assert after("{broken", None, "package.json")[0] == NOT_RUN
        lib = '{"dependencies":{"widget-lib":"%s"}}'
        after(lib % "^4", None, "package.json")
        g("commit", "-q", "--no-verify", "-m", "two")
        moved = lib % "github:someone/widget-lib"
        assert after(moved, {"approved_dependencies": ["widget-lib"]}, "package.json")[0] == FINDING, "same name, new source"
        assert after(moved, {"approved_dependencies": ["direct:widget-lib"]}, "package.json")[0] == CLEAN
        after(lib % "^4", None, "package.json")
        (root / "requirements").mkdir()
        for f in ("requirements/base.txt", "dev-requirements.txt"):
            assert after("invented-lib\n", None, f)[0] == FINDING, f
            assert after("", None, f)[0] == CLEAN
        for line in ("--extra-index-url https://ci:TOK" + "EN9" + "@" + "pkgs.example.com/simple", "git+https://me:TOK" + "EN9" + "@" + "example.com/x.git",
                     "??? https://me:TOK" + "EN9" + "@" + "example.com"):
            s, m = after(line + "\n", None, "dev-requirements.txt")
            assert s != CLEAN and "EN9" not in m, "a password inside an address is never printed"
        after("", None, "dev-requirements.txt")
        assert len(check(root, None, look=fake, today=day)) == 2, "no base: every package is compared"
        (root / "package.json").unlink()
        assert after("[dependencies]\nx='1'\n", None, "Cargo.toml")[0] == NOT_RUN, "unknown file type is not a pass"
    assert main(["--bas", "x"]) == NOT_RUN, "a mistyped option is not ignored"
    print("selftest OK: invented name, brand-new package, missing yes, no answer and unreadable file all stop; "
          "approved package passes; private names stay private")


def main(argv):
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8", errors="replace")
    if "--selftest" in argv:
        selftest()
        return 0
    if "-h" in argv or "--help" in argv:
        print(__doc__)
        return 0
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    try:
        only(argv, {"--root", "--base", "--config"})
        root = Path(opt("--root", "."))
        cfg_file = Path(opt("--config", root / "scan-gate.json"))
        cfg = json.loads(cfg_file.read_text(encoding="utf-8")) if cfg_file.is_file() else {}
        rows = check(root, opt("--base", "HEAD"), cfg)
    except Exception as e:
        print(f"DID NOT RUN: {e}")
        return NOT_RUN
    label = {CLEAN: "ok", FINDING: "FINDING", NOT_RUN: "DID NOT RUN"}
    for s, m in rows:
        print(f"{label[s]}: {m}")
    print("new dependencies: " + (label[worst(rows)] if rows else "none"))
    return worst(rows)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
