"""Pack the built plugins into a Windows installer zip people can download and double-click.

  python _tools/build_installer.py              # -> dist/kits-plugins-<version>.zip (run build_plugins.py first)
  python _tools/build_installer.py --selftest

The zip holds install.bat / uninstall.bat / install.ps1 / README.txt from _tools/installer/ and a copy of the
marketplace with every plugin, minus evals (tests stay in the repo). Stdlib only.
"""
import json
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP_PARTS = {"evals", "__pycache__", ".git"}


def pack(root: Path, out_dir: Path) -> Path:
    market = json.loads((root / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    version = market["metadata"]["version"]
    inst = root / "_tools" / "installer"
    plugins_dir = root / "_marketplace" / "plugins"
    # Inside the zip the plugins sit next to the manifest, so sources become ./plugins/<name>.
    packed = dict(market, plugins=[dict(p, source=f"./plugins/{p['name']}") for p in market["plugins"]])
    names = "\n".join(f"- {p['name']}: {p['description']}" for p in market["plugins"])
    readme = (inst / "README.txt").read_text(encoding="utf-8").replace("{{VERSION}}", version) \
        .replace("{{PLUGINS}}", names)

    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"kits-plugins-{version}.zip"
    top = f"kits-plugins-{version}"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name in ("install.bat", "uninstall.bat", "install-codex.bat", "uninstall-codex.bat", "install.ps1"):
            z.write(inst / name, f"{top}/{name}")
        z.writestr(f"{top}/README.txt", "﻿" + readme.replace("\r\n", "\n").replace("\n", "\r\n"))
        z.writestr(f"{top}/marketplace/.claude-plugin/marketplace.json", json.dumps(packed, indent=2))
        for p in market["plugins"]:
            src = plugins_dir / p["name"]
            for f in sorted(src.rglob("*")):
                rel = f.relative_to(plugins_dir)
                if f.is_file() and not SKIP_PARTS & set(rel.parts) and f.suffix != ".pyc":
                    z.write(f, f"{top}/marketplace/plugins/{rel.as_posix()}")
    return out


def selftest() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        inst = root / "_tools" / "installer"
        inst.mkdir(parents=True)
        for name in ("install.bat", "uninstall.bat", "install-codex.bat", "uninstall-codex.bat", "install.ps1"):
            (inst / name).write_text("x", encoding="utf-8")
        (inst / "README.txt").write_text("v{{VERSION}}\n{{PLUGINS}}\n", encoding="utf-8")
        (root / ".claude-plugin").mkdir()
        (root / ".claude-plugin" / "marketplace.json").write_text(json.dumps({"name": "kits", "metadata": {
            "version": "9.9.9"}, "plugins": [{"name": "widget-kit", "source": "./_marketplace/plugins/widget-kit",
                                              "description": "Makes widgets."}]}), encoding="utf-8")
        plug = root / "_marketplace" / "plugins" / "widget-kit"
        (plug / "skills" / "install").mkdir(parents=True)
        (plug / "skills" / "install" / "SKILL.md").write_text("s", encoding="utf-8")
        (plug / "evals" / "case").mkdir(parents=True)
        (plug / "evals" / "case" / "prompt.md").write_text("p", encoding="utf-8")
        out = pack(root, root / "dist")
        assert out.name == "kits-plugins-9.9.9.zip"
        with zipfile.ZipFile(out) as z:
            files = set(z.namelist())
            top = "kits-plugins-9.9.9/"
            assert top + "install.bat" in files and top + "install-codex.bat" in files and top + "marketplace/plugins/widget-kit/skills/install/SKILL.md" in files
            assert not any("/evals/" in f for f in files), files
            m = json.loads(z.read(top + "marketplace/.claude-plugin/marketplace.json"))
            assert m["plugins"][0]["source"] == "./plugins/widget-kit"
            readme = z.read(top + "README.txt").decode("utf-8-sig")
            assert "v9.9.9" in readme and "- widget-kit: Makes widgets." in readme and "\r\n" in readme
    print("selftest OK: zip layout, sources rewritten, evals left out, README filled")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
    else:
        print(f"built {pack(ROOT, ROOT / 'dist')}")
