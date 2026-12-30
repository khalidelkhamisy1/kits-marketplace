"""Pack the built plugins into a Windows installer zip people can download and double-click.

  python _tools/build_installer.py              # -> dist/kits-plugins-<version>.zip (run build_plugins.py first)
  python _tools/build_installer.py --selftest

The zip holds the .bat files, install.ps1 and README.txt from _tools/installer/, a copy of the marketplace with every
plugin, minus evals (they stay in the repo), and antigravity/, the same kits as build_antigravity.py converts them.
Stdlib only.
"""
import json
import sys
import tempfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_antigravity  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SKIP_PARTS = {"evals", "__pycache__", ".git"}
FILES = ("install.bat", "uninstall.bat", "install-codex.bat", "uninstall-codex.bat", "install-antigravity.bat",
         "uninstall-antigravity.bat", "install.ps1")


def pack(root: Path, out_dir: Path) -> Path:
    market = json.loads((root / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    version = market["metadata"]["version"]
    inst = root / "_tools" / "installer"
    # Inside the zip the plugins sit next to the manifest, so sources become ./plugins/<name>.
    packed = dict(market, plugins=[dict(p, source=f"./plugins/{p['name']}") for p in market["plugins"]])
    names = "\n".join(f"- {p['name']}: {p['description']}" for p in market["plugins"])
    readme = (inst / "README.txt").read_text(encoding="utf-8").replace("{{VERSION}}", version) \
        .replace("{{PLUGINS}}", names)

    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"kits-plugins-{version}.zip"
    top = f"kits-plugins-{version}"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name in FILES:
            z.write(inst / name, f"{top}/{name}")
        z.writestr(f"{top}/README.txt", "﻿" + readme.replace("\r\n", "\n").replace("\n", "\r\n"))
        z.writestr(f"{top}/marketplace/.claude-plugin/marketplace.json", json.dumps(packed, indent=2))
        for p in market["plugins"]:
            src = root / p["source"]  # a kit that is a plugin of its own sits outside _marketplace/
            for f in sorted(src.rglob("*")):
                rel = Path(p["name"]) / f.relative_to(src)
                if f.is_file() and not SKIP_PARTS & set(rel.parts) and f.suffix != ".pyc":
                    z.write(f, f"{top}/marketplace/plugins/{rel.as_posix()}")
        with tempfile.TemporaryDirectory() as tmp:
            agy = Path(tmp) / "antigravity"
            build_antigravity.build(root, agy)
            if problems := build_antigravity.check(agy):
                sys.exit("Antigravity copy is broken:\n" + "\n".join(problems))
            for f in sorted(agy.rglob("*")):
                if f.is_file():
                    z.write(f, f"{top}/antigravity/{f.relative_to(agy).as_posix()}")
    return out


def selftest() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        inst = root / "_tools" / "installer"
        inst.mkdir(parents=True)
        for name in FILES:
            (inst / name).write_text("x", encoding="utf-8")
        (inst / "README.txt").write_text("v{{VERSION}}\n{{PLUGINS}}\n", encoding="utf-8")
        (root / ".claude-plugin").mkdir()
        (root / ".claude-plugin" / "marketplace.json").write_text(json.dumps({"name": "kits", "metadata": {
            "version": "9.9.9"}, "plugins": [
                {"name": "widget-kit", "source": "./_marketplace/plugins/widget-kit", "description": "Makes widgets."},
                {"name": "own-kit", "source": "./own-kit", "description": "Own plugin."}]}), encoding="utf-8")
        (root / "own-kit").mkdir()
        (root / "own-kit" / "README.md").write_text("o", encoding="utf-8")
        plug = root / "_marketplace" / "plugins" / "widget-kit"
        (plug / "skills" / "install" / "kit").mkdir(parents=True)
        (plug / "skills" / "install" / "SKILL.md").write_text('---\nname: install\ndescription: "d"\n---\n', encoding="utf-8")
        (plug / "skills" / "install" / "kit" / "START-HERE.md").write_text("s", encoding="utf-8")
        for tool in ("claude", "codex"):
            (plug / f".{tool}-plugin").mkdir()
            (plug / f".{tool}-plugin" / "plugin.json").write_text(json.dumps({
                "name": "widget-kit", "version": "9.9.9", "description": "d", "author": {"name": "a"},
                "interface": {"displayName": "Widget Kit"}}), encoding="utf-8")
        (plug / "evals" / "case").mkdir(parents=True)
        (plug / "evals" / "case" / "prompt.md").write_text("p", encoding="utf-8")
        out = pack(root, root / "dist")
        assert out.name == "kits-plugins-9.9.9.zip"
        with zipfile.ZipFile(out) as z:
            files = set(z.namelist())
            top = "kits-plugins-9.9.9/"
            assert {top + n for n in FILES} <= files and top + "marketplace/plugins/widget-kit/skills/install/SKILL.md" in files
            assert top + "marketplace/plugins/own-kit/README.md" in files, "a kit that is its own plugin is packed too"
            assert {top + "antigravity/widget-kit/" + n for n in (
                "plugin.json", ".kits-marketplace", "skills/widget-kit-install/SKILL.md")} <= files, files
            assert not any("/evals/" in f for f in files), files
            m = json.loads(z.read(top + "marketplace/.claude-plugin/marketplace.json"))
            assert m["plugins"][0]["source"] == "./plugins/widget-kit"
            readme = z.read(top + "README.txt").decode("utf-8-sig")
            assert "v9.9.9" in readme and "- widget-kit: Makes widgets." in readme and "\r\n" in readme
    print("selftest OK: zip layout, sources rewritten, evals left out, README filled, Antigravity copy")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
    else:
        print(f"built {pack(ROOT, ROOT / 'dist')}")
