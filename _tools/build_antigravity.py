"""Turn the built plugins into Google Antigravity plugins.

  python _tools/build_antigravity.py <folder>            # write them there (run build_plugins.py first)
  python _tools/build_antigravity.py --install           # write them into ~/.gemini/config/plugins
  python _tools/build_antigravity.py --uninstall [<folder>]
  python _tools/build_antigravity.py --selftest

What changes on the way, and why:
  - plugin.json sits at the plugin's root: that file is what the app looks for.
  - every kit has a skill called `install`; here it is `<kit>-install`, so the kits do not hide each other.
  - agents get Antigravity's tool names and no model.
  - hooks are left out: they speak another tool's event format and would do nothing, silently.
A kit that is a plugin of its own (own .claude-plugin folder) is skipped: its checks are such hooks.
Every folder written here carries a .kits-marketplace file with the kit's name. A folder without it, a renamed copy
and a link are never touched. Stdlib only.
"""
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOME = Path.home() / ".gemini" / "config" / "plugins"
MARK = ".kits-marketplace"
TOOLS = {"Read": ["read_file"], "Glob": ["read_file"], "Grep": ["read_file"], "Edit": ["edit_file"], "Write": ["write_file"],
         "Bash": ["run_command", "manage_task"], "WebSearch": ["search_web"], "WebFetch": ["search_web"]}
NOTE = """
In Antigravity: this skill is called `{kit}-install`. Where a kit file names a Claude Code hook, command or setting, use
Antigravity's own (`.agents/hooks.json`, `AGENTS.md`), and tell the user plainly when there is no equivalent.
"""


def convert_text(text: str) -> str:
    """Names of skills and scripts as they are in the Antigravity copy."""
    text = re.sub(r"(<kit>|\b[a-z]+(?:-[a-z]+)*-kit):install\b", r"\1-install", text)
    return re.sub(r"\b[a-z]+(?:-[a-z]+)*-kit:([a-z][a-z-]+)", r"\1", text)


def convert_agent(text: str) -> str:
    head, body = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S).groups()
    fields = dict(re.findall(r"^(\w+):[ ]*(.*)$", head, re.M))
    # An agent with no tools line may use everything; the kits' only one runs check scripts and never edits files.
    given = re.split(r",\s*", fields["tools"]) if fields.get("tools") else ["Read", "Bash"]
    tools = list(dict.fromkeys(t for g in given for t in TOOLS[g.strip()]))
    return (f"---\nname: {fields['name']}\ndescription: {fields['description']}\nsubagent: true\nmainAgent: false\n"
            f"tools: [{', '.join(tools)}]\n---\n{body}")


def rewrite(path: Path, change) -> None:
    old = path.read_bytes().decode("utf-8")
    new = change(old.replace("\r\n", "\n"))
    if new != old.replace("\r\n", "\n"):  # untouched files keep their bytes
        path.write_bytes(new.encode("utf-8"))


def convert(plugin: Path, dest: Path) -> None:
    kit = plugin.name
    dest.mkdir(parents=True)
    (dest / MARK).write_text(kit, encoding="utf-8")
    for part in ("skills", "agents", "data"):
        if (plugin / part).is_dir():
            shutil.copytree(plugin / part, dest / part, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    own = f"{kit}-install"
    (dest / "skills" / "install").rename(dest / "skills" / own)

    def install_skill(text: str) -> str:
        text = text.replace("name: install\n", f"name: {own}\n", 1)
        return re.sub(r"\n5\. This plugin also ships guards.*?(?=\n\n|\Z)", "", text, flags=re.S).rstrip("\n") + "\n" + NOTE.format(kit=kit)

    for md in dest.rglob("*.md"):
        if "vendor" not in md.relative_to(dest).parts:
            rewrite(md, convert_text)
    rewrite(dest / "skills" / own / "SKILL.md", install_skill)
    for md in dest.glob("skills/*/SKILL.md"):
        rewrite(md, lambda t: t.replace("skills/install/kit", f"skills/{own}/kit").replace("../install/kit", f"../{own}/kit"))
    for md in dest.glob("agents/*.md"):
        rewrite(md, convert_agent)

    claude = json.loads((plugin / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    codex = json.loads((plugin / ".codex-plugin" / "plugin.json").read_text(encoding="utf-8"))
    manifest = {"name": kit, "displayName": codex["interface"]["displayName"], "description": claude["description"],
                "version": claude["version"], "author": claude["author"]}
    (dest / "plugin.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def is_link(p: Path) -> bool:
    """A symlink, or a Windows junction (Path.is_junction needs Python 3.12)."""
    return p.is_symlink() or bool(getattr(p.lstat(), "st_reparse_tag", 0))


def remove(folder: Path) -> list[str]:
    """Remove every plugin this script or the installer wrote into folder."""
    ours = sorted(p.parent for p in folder.glob(f"*/{MARK}")
                  if not is_link(p.parent) and p.read_text(encoding="utf-8").strip() == p.parent.name)
    for p in ours:
        for child in p.iterdir():  # the mark goes last, so a removal that stops halfway can be run again
            if child.name != MARK:
                shutil.rmtree(child) if child.is_dir() else child.unlink()
        shutil.rmtree(p)
    return [p.name for p in ours]


def build(root: Path, folder: Path) -> tuple[list[str], list[str]]:
    """-> (kits written, kits left alone because the user has another plugin under that name)."""
    plugins = sorted(p for p in (root / "_marketplace" / "plugins").iterdir() if p.is_dir())
    if not plugins:
        sys.exit("no built plugins: run _tools/build_plugins.py first")
    remove(folder)
    done, kept = [], []
    for plugin in plugins:
        if (folder / plugin.name).exists():
            kept.append(plugin.name)
            continue
        convert(plugin, folder / plugin.name)
        done.append(plugin.name)
    return done, kept


def check(folder: Path) -> list[str]:
    """Problems in a folder of converted plugins (empty = good)."""
    problems, seen = [], {}
    for plugin in sorted(p.parent for p in folder.glob(f"*/{MARK}")):
        if json.loads((plugin / "plugin.json").read_text(encoding="utf-8"))["name"] != plugin.name:
            problems.append(f"{plugin.name}: name differs from its folder")
        for sm in plugin.glob("skills/*/SKILL.md"):
            text, name = sm.read_text(encoding="utf-8"), sm.parent.name
            if not re.match(rf"---\n(?:.*\n)*?name: {re.escape(name)}\n", text):
                problems.append(f"{plugin.name}: skill {name} has another name inside")
            if name in seen:
                problems.append(f"{plugin.name}: skill {name} is also in {seen[name]}")
            seen[name] = plugin.name
            for rel in re.findall(r"`(\.\./[\w./-]+/kit/[\w./-]+)`", text):
                if not (sm.parent / rel).exists():
                    problems.append(f"{plugin.name}: skill {name} points at a missing {rel}")
            if "skills/install/" in text or "kit-guards.json" in text:
                problems.append(f"{plugin.name}: skill {name} still speaks of the Claude Code layout")
        if not (plugin / "skills" / f"{plugin.name}-install" / "kit" / "START-HERE.md").exists():
            problems.append(f"{plugin.name}: kit files missing")
    return problems


def selftest() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root, out = Path(tmp) / "repo", Path(tmp) / "plugins"
        for kit in ("widget-kit", "gadget-kit"):
            p = root / "_marketplace" / "plugins" / kit
            (p / "skills/install/kit/scripts").mkdir(parents=True)
            (p / "skills/install/kit/vendor").mkdir()
            (p / "skills/install/SKILL.md").write_text(
                '---\nname: install\ndescription: "d"\n---\n\n4. Talk.\n5. This plugin also ships guards, see '
                "`.claude/kit-guards.json`:\n   - `g`: x.\n\nCredit.\n", encoding="utf-8")
            (p / "skills/install/kit/START-HERE.md").write_text(
                "Use `<kit>:install`, `/widget-kit:install`, `/vibe-coding-kit:to-spec`.\n", encoding="utf-8")
            (p / "skills/install/kit/vendor/v.md").write_bytes(b"/widget-kit:install\r\n")
            (p / "skills/install/kit/scripts/w.py").write_text("", encoding="utf-8")
            (p / ".claude-plugin").mkdir()
            (p / ".codex-plugin").mkdir()
            m = {"name": kit, "version": "1", "description": "d", "author": {"name": "a"}}
            (p / ".claude-plugin/plugin.json").write_text(json.dumps(m), encoding="utf-8")
            (p / ".codex-plugin/plugin.json").write_text(json.dumps(dict(m, interface={"displayName": "W"})), encoding="utf-8")
        w = root / "_marketplace/plugins/widget-kit"
        (w / "skills/w-check").mkdir()
        (w / "skills/w-check/SKILL.md").write_text(
            '---\nname: w-check\ndescription: "d"\n---\n"${CLAUDE_PLUGIN_ROOT}/skills/install/kit/scripts/w.py" or '
            "`../install/kit/scripts/w.py`\n", encoding="utf-8")
        for sub in ("agents", "hooks", "evals"):
            (w / sub).mkdir()
        (w / "agents/a.md").write_text('---\nname: a\ndescription: "x: y"\nmodel: haiku\ntools: Read, Grep, WebFetch\n---\nBody\n',
                                       encoding="utf-8")
        (w / "agents/b.md").write_text("---\nname: b\ndescription: d\n---\nBody\n", encoding="utf-8")

        (out / "gadget-kit").mkdir(parents=True)  # the user's own plugin under the same name
        (out / "gadget-kit/mine.txt").write_text("mine", encoding="utf-8")
        assert build(root, out) == (["widget-kit"], ["gadget-kit"])
        assert build(root, out) == (["widget-kit"], ["gadget-kit"]), "a second run replaces our own copy"
        assert (out / "gadget-kit/mine.txt").exists() and check(out) == [], check(out)
        sm = (out / "widget-kit/skills/widget-kit-install/SKILL.md").read_text(encoding="utf-8")
        assert "name: widget-kit-install\n" in sm and "guards" not in sm and "Credit." in sm and "4. Talk." in sm, sm
        start = (out / "widget-kit/skills/widget-kit-install/kit/START-HERE.md").read_text(encoding="utf-8")
        assert start == "Use `<kit>-install`, `/widget-kit-install`, `/to-spec`.\n", start
        assert (out / "widget-kit/skills/widget-kit-install/kit/vendor/v.md").read_bytes() == b"/widget-kit:install\r\n"
        a = (out / "widget-kit/agents/a.md").read_text(encoding="utf-8")
        assert 'description: "x: y"\n' in a and "tools: [read_file, search_web]\n" in a and "model" not in a, a
        assert "tools: [read_file, run_command, manage_task]\n" in (out / "widget-kit/agents/b.md").read_text(encoding="utf-8")
        assert not (out / "widget-kit/hooks").exists() and not (out / "widget-kit/evals").exists()
        shutil.copytree(out / "widget-kit", out / "my-widget")  # the user's edited copy carries our mark
        assert remove(out) == ["widget-kit"] and (out / "my-widget/plugin.json").exists(), "a renamed copy is the user's"
        shutil.rmtree(out / "my-widget")
        build(root, out)
        (out / "widget-kit/skills/widget-kit-install/kit/scripts/w.py").unlink()
        assert any("missing" in p for p in check(out)), "a broken script path is found"
        assert remove(out) == ["widget-kit"] and (out / "gadget-kit/mine.txt").exists(), "never touch the user's own"
    print("selftest OK: names, paths, agents, vendor bytes, second run, the user's own plugin kept, uninstall")


def main(args: list[str]) -> int:
    if "--selftest" in args:
        selftest()
        return 0
    if not args or args[0].startswith("-") and args[0] not in ("--install", "--uninstall"):
        print(__doc__)
        return 2
    if args[0] == "--uninstall":
        gone = remove(Path(args[1]) if len(args) > 1 else HOME)
        print(f"removed {len(gone)} plugins. Restart Antigravity.")
        return 0
    folder = HOME if args[0] == "--install" else Path(args[0])
    done, kept = build(ROOT, folder)
    problems = check(folder)
    print(f"wrote {len(done)} plugins into {folder}. Restart Antigravity if they do not show.")
    if kept:
        print("left alone, you have another plugin with this name: " + ", ".join(kept))
    print("\n".join(problems) if problems else "check OK")
    return 1 if problems or kept else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
