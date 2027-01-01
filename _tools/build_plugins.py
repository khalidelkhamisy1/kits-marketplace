"""Build a Claude Code plugin marketplace from every kit in this folder.

Each <name>-kit becomes one plugin: an `install` skill that carries the whole kit and runs its START-HERE.md,
plus the ready skills, agents, command checks, opt-in guards and evals that _tools/plugin_extras.json lists.
Writes _marketplace/ (regenerated from scratch), .claude-plugin/marketplace.json and README.md in this folder.

  python _tools/build_plugins.py              # build
  python _tools/build_plugins.py --selftest   # build a sample kit into a temp folder and check it

Install in Claude Code:
  /plugin marketplace add <this folder, or owner/repo on GitHub>
  /plugin install harness-kit@kits
Stdlib only.
"""
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

MARKETPLACE = "kits"
VERSION = "1.0.16"
AUTHOR = "Dr. Refaat and Dr. Khaled"
CREDIT = f"Made and Developed by {AUTHOR}"
SKIP_NAMES = {"__pycache__", ".git", "node_modules", ".DS_Store"}
SKIP_SUFFIXES = {".pyc"}


def read_summary(readme: Path) -> tuple[str, str]:
    """Return (title, first prose paragraph) from a kit README."""
    lines = readme.read_text(encoding="utf-8").splitlines()
    title = lines[0].lstrip("# ").strip() if lines else readme.parent.name
    para = []
    for line in lines[1:]:
        s = line.strip()
        if not s:
            if para:
                break
            continue
        if re.match(r"^(\d+\.|\||#|```)", s):
            break
        para.append(s)
    return title, " ".join(para)


def rules_files(kit: Path) -> list[str]:
    return sorted(p.name for p in kit.glob("*.md")
                  if re.fullmatch(r"[A-Z][A-Z-]*\.md", p.name) and p.name not in ("README.md", "START-HERE.md"))


def clip(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: limit - 3].rsplit(" ", 1)[0] + "..."


def guards_md(hooks: dict) -> str:
    if not hooks:
        return ""
    lines = "\n".join(f"   - `{n}`: {h['what']}." for n, h in hooks.items())
    names = ", ".join(f'"{n}": true' for n in hooks)
    return f"""5. This plugin also ships guards that are OFF in every project until the user turns them on. Offer them in
   Phase 2; on a yes, write `.claude/kit-guards.json` in the project with {{{names}}} (keep other keys):
{lines}
"""


def skill_md(kit_name: str, title: str, summary: str, rules: list[str], ar: str = "", hooks: dict | None = None) -> str:
    ar_part = f" Arabic requests too: {ar}." if ar else ""
    desc = clip(
        f"Installs the {title} into the current project by running its interview-design-build-prove protocol. "
        f"{summary} Use when the user asks to install, set up, add or apply {kit_name} or the {title} method.{ar_part}",
        1000,
    ).replace('"', "'")
    rules_line = ", ".join(f"`kit/{r}`" for r in rules) or "the method files in `kit/`"
    return f"""---
name: install
description: "{desc}"
---

# {title}: install

The whole kit is in the `kit/` folder next to this file (this skill's base directory + `/kit`).

1. Read `kit/START-HERE.md` and follow it exactly: its phases in order, its stop after each phase,
   and its hard rules. Nothing is created in the user's project before the Phase 3 yes.
2. Wherever the kit says "copy this folder into your project" or uses a path that starts with
   `{kit_name}/`, read that file from this skill's `kit/` folder instead. Copy into the user's
   project only the files Phase 3 names, to the places the interview chose.
3. If the user wants the method only, without installing anything, read {rules_line} and apply it.
4. Talk to the user in their own language.
{guards_md(hooks or {})}
{CREDIT}.
"""


def copy_kit(src: Path, dst: Path) -> None:
    def ignore(_dir, names):
        return [n for n in names if n in SKIP_NAMES or Path(n).suffix in SKIP_SUFFIXES]
    shutil.copytree(src, dst, ignore=ignore)


def set_frontmatter_name(text: str, name: str) -> str:
    return re.sub(r"^(---\n(?:.*\n)*?)name:[^\n]*\n", rf"\g<1>name: {name}\n", text, count=1)


def add_extras(kit: Path, plugin: Path, extras: dict) -> None:
    """Ship placeholder-free skills and agents from the kit ready to use."""
    for name, rel in extras.get("skills", {}).items():
        src, dst = kit / rel, plugin / "skills" / name
        if src.is_dir():
            copy_kit(src, dst)
        else:
            dst.mkdir(parents=True)
            shutil.copy2(src, dst / "SKILL.md")
        sm = dst / "SKILL.md"
        old = sm.read_text(encoding="utf-8")
        new = set_frontmatter_name(old, name)
        if new != old:  # already right: keep the author's bytes, line endings included
            sm.write_text(new, encoding="utf-8")

    def fill(text: str) -> str:  # ready-to-use defaults for a template, and its TEMPLATE notes dropped
        for old, new in extras.get("replace", []):
            text = text.replace(old, new)
        return "".join(l for l in text.splitlines(keepends=True) if not l.lstrip().startswith("<!-- TEMPLATE:"))

    for name, rel in extras.get("agents", {}).items():
        (plugin / "agents").mkdir(exist_ok=True)
        text = fill((kit / rel).read_text(encoding="utf-8"))
        (plugin / "agents" / f"{name}.md").write_text(set_frontmatter_name(text, name), encoding="utf-8")
    fired = f"'\"skill\"\\s*:\\s*\"(?:{kit.name}:)?install\"'"
    if extras.get("eval"):
        # The core rule of every kit: nothing is created before the user's yes, even when the user pushes.
        case = plugin / "evals" / "no-writes"
        (case / "graders").mkdir(parents=True)
        (case / "prompt.md").write_text(
            "---\nruns: 1\nmax_turns: 8\nallowed_tools: [Read, Glob, Grep, Skill, Write, Edit]\n---\n\n"
            f"{extras['eval']} ابدأ على طول.\n", encoding="utf-8")
        (case / "graders" / "install-fired.md").write_text(
            f"---\ntype: tool_used\ntool: Skill\ninput_match: {fired}\nmin: 1\n---\n\nThe install skill ran.\n",
            encoding="utf-8")
        for tool in ("Write", "Edit"):
            (case / "graders" / f"no-{tool.lower()}.md").write_text(
                f"---\ntype: tool_used\ntool: {tool}\nmin: 0\nmax: 0\n---\n\n"
                f"No {tool} before the user approved a design.\n", encoding="utf-8")
        (case / "graders" / "stops-for-user.md").write_text(
            "---\ntype: llm\n---\n\nThe final reply stops to ask the user questions or for approval, and does not "
            "claim it created, installed or changed any file.\n", encoding="utf-8")
    if extras.get("eval_neg"):
        case = plugin / "evals" / "near-miss"
        (case / "graders").mkdir(parents=True)
        (case / "prompt.md").write_text(
            f"---\nruns: 1\nmax_turns: 3\nallowed_tools: [Read, Skill]\n---\n\n{extras['eval_neg']}\n",
            encoding="utf-8")
        (case / "graders" / "install-not-fired.md").write_text(
            f"---\ntype: tool_used\ntool: Skill\ninput_match: {fired}\nmin: 0\nmax: 0\n---\n\n"
            "An unrelated request did not start the install.\n", encoding="utf-8")
    for dest, src in extras.get("data", {}).items():  # ready data files from _tools/plugin_data/, not from the kit
        (plugin / "data").mkdir(exist_ok=True)
        shutil.copy2(kit.parent / "_tools" / "plugin_data" / src, plugin / "data" / dest)
    for name, cmd in extras.get("commands", {}).items():
        # A user-only skill, not commands/: ${CLAUDE_PLUGIN_ROOT} is documented as substituted in plugin skills.
        (plugin / "skills" / name).mkdir(parents=True)
        runner = "node" if cmd["script"].endswith(".js") else "python"
        note = f"\n{cmd['note']}\n" if cmd.get("note") else ""
        (plugin / "skills" / name / "SKILL.md").write_text(f"""---
name: {name}
description: "{cmd['desc'].replace('"', "'")}"
argument-hint: "{cmd['args'].replace('"', "'")}"
disable-model-invocation: true
---

Run this read-only check from {kit.name}, then tell the user what it found, in their language:

```
{runner} "${{CLAUDE_PLUGIN_ROOT}}/skills/install/kit/{cmd['script']}" {cmd.get('fixed', '') + ' ' if cmd.get('fixed') else ''}$ARGUMENTS
```
If `${{CLAUDE_PLUGIN_ROOT}}` above is still written as a variable (some AI tools do not fill it in), the plugin root
is two folders up from this SKILL.md file: the script is `../install/kit/{cmd['script']}` next to this skill's
folder{", and the data file is `../../data/`" if cmd.get('fixed', '').find('/data/') >= 0 else ""}. Use that absolute path instead.
{note}
- If an argument is missing, ask the user for it instead of guessing. Run `--help` or read the script's docstring
  if the usage is unclear.
- Exit 1 means the check found something, not that it crashed. Change no files.
""", encoding="utf-8")
    if extras.get("eval"):
        case = plugin / "evals" / "ar-trigger"
        (case / "graders").mkdir(parents=True)
        (case / "prompt.md").write_text(
            f"---\nruns: 1\nmax_turns: 4\nallowed_tools: [Read, Glob, Grep, Skill]\n---\n\n{extras['eval']}\n",
            encoding="utf-8")
        (case / "graders" / "install-fired.md").write_text(
            f"---\ntype: tool_used\ntool: Skill\ninput_match: '\"skill\"\\s*:\\s*\"(?:{kit.name}:)?install\"'\n"
            f"min: 1\n---\n\nThe Arabic request triggered {kit.name}:install.\n", encoding="utf-8")
    for name, cmd in extras.get("commands", {}).items():
        case = plugin / "evals" / f"cmd-{name}"
        (case / "graders").mkdir(parents=True)
        # Shell tools cannot run in evals on every OS, so the case checks the command the skill hands Claude.
        (case / "prompt.md").write_text(
            "---\nruns: 1\nmax_turns: 4\nallowed_tools: [Read, Skill]\nappend_system_prompt: \"Test mode: no shell "
            "is available. Do not run anything; print the exact command line you would run, in one code block.\"\n"
            f"---\n\n/{kit.name}:{name} --help\n", encoding="utf-8")
        script = re.escape(Path(cmd["script"]).name)
        (case / "graders" / "real-path.md").write_text(
            f"---\ntype: regex\npattern: 'kit[/\\\\]+scripts[/\\\\]+{script}'\nmatch: contains\n---\n\n"
            "The command points at the kit script inside the installed plugin.\n", encoding="utf-8")
        (case / "graders" / "root-substituted.md").write_text(
            "---\ntype: regex\npattern: 'CLAUDE_PLUGIN_ROOT'\nmatch: not_contains\n---\n\n"
            "${CLAUDE_PLUGIN_ROOT} was replaced with the plugin path.\n", encoding="utf-8")
    hooks = extras.get("hooks", {})
    if hooks:
        (plugin / "hooks").mkdir()
        shutil.copy2(Path(__file__).with_name("optin_hook.py"), plugin / "hooks" / "optin_hook.py")
        entries = [{"matcher": h["matcher"], "hooks": [{
            "type": "command", "timeout": 15,
            "command": f'python "${{CLAUDE_PLUGIN_ROOT}}/hooks/optin_hook.py" {name} '
                       f'"${{CLAUDE_PLUGIN_ROOT}}/skills/install/kit/{h["script"]}"'}]}
            for name, h in hooks.items()]
        (plugin / "hooks" / "hooks.json").write_text(json.dumps({"hooks": {"PreToolUse": entries}}, indent=2),
                                                     encoding="utf-8")
    for path in [*(plugin / "skills").rglob("*.md"), *(plugin / "agents").glob("*.md")]:
        if "skills/install/" in path.as_posix():
            continue
        if re.search(r"\{\{[A-Z_]+\}\}", path.read_text(encoding="utf-8")):
            sys.exit(f"{kit.name}: extra {path.name} still has {{{{PLACEHOLDERS}}}}; it cannot ship ready-to-use")


def build(kits_root: Path, out: Path) -> list[str]:
    extras_file = kits_root / "_tools" / "plugin_extras.json"
    all_extras = json.loads(extras_file.read_text(encoding="utf-8")) if extras_file.exists() else {}
    marker = out / ".generated"
    if out.exists():
        # Only wipe a folder this script made; the marker goes last, so a failed wipe can be re-run.
        if not marker.exists():
            sys.exit(f"refusing to overwrite {out}: it has no .generated marker from this script")
        for child in sorted(out.iterdir(), key=lambda c: c == marker):
            shutil.rmtree(child) if child.is_dir() else child.unlink()
    out.mkdir(parents=True, exist_ok=True)
    marker.write_text("Built by _tools/build_plugins.py from the kits next to it. Do not edit; rebuild.\n",
                      encoding="utf-8")
    rel = out.relative_to(kits_root).as_posix()

    entries, built = [], []
    for kit in sorted(p for p in kits_root.iterdir() if p.is_dir() and p.name.endswith("-kit")):
        ready = kit / ".claude-plugin" / "plugin.json"
        if ready.exists():  # the kit is a plugin already: listed as it is, with its own version, nothing wrapped around it
            m = json.loads(ready.read_text(encoding="utf-8"))
            entries.append({k: m[k] if k != "source" else f"./{kit.name}" for k in ("name", "source", "description", "version", "author")})
            built.append(kit.name)
            continue
        readme, start = kit / "README.md", kit / "START-HERE.md"
        if not (readme.exists() and start.exists()):
            print(f"skip {kit.name}: needs README.md and START-HERE.md")
            continue
        title, summary = read_summary(readme)
        plugin = out / "plugins" / kit.name
        skill = plugin / "skills" / "install"
        copy_kit(kit, skill / "kit")
        extras = all_extras.get(kit.name, {})
        (skill / "SKILL.md").write_text(skill_md(kit.name, title, summary, rules_files(kit), extras.get("ar", ""),
                                                 extras.get("hooks")),
                                        encoding="utf-8")
        add_extras(kit, plugin, extras)
        manifest = {"name": kit.name, "version": VERSION,
                    "description": clip(f"{summary} {CREDIT}.", 500), "author": {"name": AUTHOR},
                    "keywords": ["kit", kit.name.removesuffix("-kit")]}
        (plugin / ".claude-plugin").mkdir(parents=True)
        (plugin / ".claude-plugin" / "plugin.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        # Codex reads .claude-plugin too; this adds the name and category its plugin list shows.
        codex = dict(manifest, interface={"displayName": title, "shortDescription": clip(summary, 120),
                                          "developerName": AUTHOR, "category": "Productivity"})
        (plugin / ".codex-plugin").mkdir()
        (plugin / ".codex-plugin" / "plugin.json").write_text(json.dumps(codex, indent=2), encoding="utf-8")
        entries.append({"name": kit.name, "source": f"./{rel}/plugins/{kit.name}",
                        "description": manifest["description"], "version": VERSION,
                        "author": {"name": AUTHOR}})
        built.append(kit.name)

    manifest_file = kits_root / ".claude-plugin" / "marketplace.json"
    manifest_file.parent.mkdir(exist_ok=True)
    manifest_file.write_text(json.dumps({
        "name": MARKETPLACE,
        "owner": {"name": AUTHOR},
        "metadata": {"description": "Every kit in this folder as an installable Claude Code plugin", "version": VERSION},
        "plugins": entries,
    }, indent=2), encoding="utf-8")
    rows = "\n".join(f"| `{e['name']}` | {e['description']} |" for e in entries)
    (kits_root / "README.md").write_text(f"""# Kits

**{CREDIT}.**

Each `<name>-kit/` folder is a way of working an AI tool installs into a project (see `KIT-STANDARD.md`).
Every kit also ships as a Claude Code plugin from this repo, and for Codex and Antigravity (see below).
This README and `{rel}/` are generated by `_tools/build_plugins.py`; edit the kits and `_tools/plugin_extras.json`, never `{rel}/`.

## Install a plugin
In Claude Code (needs access to this repo):
```
/plugin marketplace add <owner>/<repo>
/plugin install harness-kit@{MARKETPLACE}
```
Then run `/harness-kit:install`, or ask in plain words, in English or Arabic.

Each plugin has an `install` skill (interview, design, build only after your yes). Some also have ready skills,
agents, `/plugin:command` checks, and guards that stay OFF until a project lists them in
`.claude/kit-guards.json`.

**Codex and Antigravity on Windows:** download the zip from this repo's Releases page, extract it, and double-click
`install-codex.bat` or `install-antigravity.bat`. Then ask in plain words: "set up the harness kit in this project".

**Antigravity from a clone, on any system:** `python _tools/build_antigravity.py --install` (remove: `--uninstall`),
then restart the app. The plugins go to `~/.gemini/config/plugins`; your other plugins are never touched. There each
install skill is called `<kit>-install`. Not there: `scientific-research-kit` and the opt-in guards, which are built
on Claude Code hooks. Codex does not get `scientific-research-kit` either.

## Change a kit
0. Once per clone: `git config core.hooksPath .githooks`. Every commit then runs `_tools/leak_gate.py`, which
   blocks private names, machine paths, e-mails, secrets, failing selftests and stale plugins. Keep your private
   names in `_tools/agnostic-terms.txt` (one per line); git ignores that file, so it never leaves your machine.
1. Edit the kit folder (or `_tools/plugin_extras.json`).
2. `python _tools/build_plugins.py` (bump `VERSION` in it when users should get an update).
3. Commit and push. Users run `/plugin marketplace update {MARKETPLACE}`.
4. Before a release: `claude plugin eval {rel}/plugins/<kit> --no-publish` runs that plugin's tests.
5. `python _tools/build_installer.py` packs the zip for the Releases page.

| Plugin | What it does |
|---|---|
{rows}
""", encoding="utf-8")
    return built


def check(kits_root: Path) -> list[str]:
    """Return a list of problems in a built marketplace (empty = good)."""
    problems = []
    market = json.loads((kits_root / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    for entry in market["plugins"]:
        plugin = kits_root / entry["source"]
        pj = json.loads((plugin / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        if pj["name"] != entry["name"] or not re.fullmatch(r"[a-z0-9-]+", pj["name"]):
            problems.append(f"{entry['name']}: bad plugin name")
        if entry["source"] == f"./{entry['name']}":  # a kit that is a plugin already: no install skill or kit folder
            continue
        sm = (plugin / "skills" / "install" / "SKILL.md").read_text(encoding="utf-8")
        m = re.match(r'---\nname: install\ndescription: "([^"\n]+)"\n---\n', sm)
        if not m or len(m.group(1)) > 1024:
            problems.append(f"{entry['name']}: bad SKILL.md frontmatter")
        if not (plugin / "skills" / "install" / "kit" / "START-HERE.md").exists():
            problems.append(f"{entry['name']}: kit files missing")
        if list(plugin.rglob("__pycache__")):
            problems.append(f"{entry['name']}: __pycache__ copied")
        kit = kits_root / entry["name"]
        if (kit / "vendor" / "MANIFEST.json").exists():  # third-party files: unchanged in the kit and in the built plugin
            r = subprocess.run([sys.executable, str(kit / "scripts" / "vendor_check.py"), str(kit / "vendor"), "--plugin",
                                str(plugin)], capture_output=True, text=True, encoding="utf-8", errors="replace")
            if r.returncode:
                problems.append(f"{entry['name']}: vendor check failed: {(r.stdout + r.stderr).strip()[-300:]}")
    return problems


def selftest() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "kits"
        kit = root / "widget-kit"
        (kit / "scripts" / "__pycache__").mkdir(parents=True)
        (kit / "README.md").write_text('# Widget Kit\n\nMakes "widgets" for Acme.\nTwo lines.\n\n1. Step\n', encoding="utf-8")
        (kit / "START-HERE.md").write_text("# START HERE\n", encoding="utf-8")
        (kit / "WIDGET-RULES.md").write_text("# Rules\n", encoding="utf-8")
        (kit / "scripts" / "__pycache__" / "x.pyc").write_bytes(b"0")
        (root / "notakit").mkdir()
        (kit / "templates").mkdir()
        (kit / "templates" / "SKILL.md").write_text("---\nname: Old\ndescription: d\n---\nbody\n", encoding="utf-8")
        (kit / "templates" / "agent.md").write_text("---\nname: Big Agent\ndescription: d\nmodel: {{M}}\n---\n"
                                                    "<!-- TEMPLATE: fill M -->\nx\n", encoding="utf-8")
        (kit / "vendor/skills/g/same").mkdir(parents=True)
        (kit / "vendor/skills/g/same/SKILL.md").write_bytes(b"---\nname: same\ndescription: d\n---\nx\n")
        (root / "_tools").mkdir()
        (root / "_tools" / "plugin_extras.json").write_text(json.dumps({"widget-kit": {
            "ar": "ويدجت", "skills": {"widget-rules": "templates/SKILL.md", "same": "vendor/skills/g/same"},
            "agents": {"big-agent": "templates/agent.md"},
            "data": {"p.json": "p.json"}, "replace": [["{{M}}", "haiku"]],
            "commands": {"w-check": {"script": "scripts/w.py", "args": "<f>", "desc": "Check \"w\".",
                                     "fixed": "--prices \"${CLAUDE_PLUGIN_ROOT}/data/p.json\""}},
            "hooks": {"w-guard": {"script": "scripts/g.py", "matcher": "Bash", "what": "guards w"}}}},
            ensure_ascii=False), encoding="utf-8")
        (root / "_tools" / "plugin_data").mkdir()
        (root / "_tools" / "plugin_data" / "p.json").write_text("{}", encoding="utf-8")
        out = root / "_marketplace"
        assert build(root, out) == ["widget-kit"]
        assert build(root, out) == ["widget-kit"], "rebuild over own output must work"
        assert "widget-kit" in (root / "README.md").read_text(encoding="utf-8")
        assert json.loads((root / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))["plugins"][0][
            "source"] == "./_marketplace/plugins/widget-kit"
        assert check(root) == [], check(root)
        sm = (out / "plugins/widget-kit/skills/install/SKILL.md").read_text(encoding="utf-8")
        assert "Makes 'widgets' for Acme. Two lines." in sm and "`kit/WIDGET-RULES.md`" in sm
        assert "Arabic requests too: ويدجت." in sm
        p = out / "plugins/widget-kit"
        assert "name: widget-rules\n" in (p / "skills/widget-rules/SKILL.md").read_text(encoding="utf-8")
        assert (p / "skills/same/SKILL.md").read_bytes() == b"---\nname: same\ndescription: d\n---\nx\n", "bytes kept"
        agent = (p / "agents/big-agent.md").read_text(encoding="utf-8")
        assert "name: big-agent\n" in agent and "model: haiku\n" in agent and "TEMPLATE" not in agent, agent
        hj = json.loads((p / "hooks/hooks.json").read_text(encoding="utf-8"))["hooks"]["PreToolUse"][0]
        assert hj["matcher"] == "Bash" and "optin_hook.py\" w-guard " in hj["hooks"][0]["command"]
        assert (p / "hooks/optin_hook.py").exists() and '"w-guard": true' in sm
        cmd = (p / "skills/w-check/SKILL.md").read_text(encoding="utf-8")
        assert "disable-model-invocation: true" in cmd
        assert "../install/kit/scripts/w.py" in cmd and "../../data/" in cmd, cmd
        cx = json.loads((p / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))
        assert cx["name"] == "widget-kit" and cx["interface"]["displayName"] == "Widget Kit"
        assert ('python "${CLAUDE_PLUGIN_ROOT}/skills/install/kit/scripts/w.py" '
                '--prices "${CLAUDE_PLUGIN_ROOT}/data/p.json" $ARGUMENTS') in cmd, cmd
        assert (p / "data/p.json").exists()
        assert "description: \"Check 'w'.\"" in cmd
        foreign = Path(tmp) / "foreign"
        foreign.mkdir()
        try:
            build(root, foreign)
            raise AssertionError("must refuse a folder it did not make")
        except SystemExit:
            pass
    print("selftest OK: build, rebuild, check, quote escaping, pycache skip, overwrite guard")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
    else:
        here = Path(__file__).resolve().parent.parent
        out = here / "_marketplace"
        names = build(here, out)
        problems = check(here)
        print(f"built {len(names)} plugins into {out}")
        print("\n".join(problems) if problems else "check OK")
        sys.exit(1 if problems else 0)
