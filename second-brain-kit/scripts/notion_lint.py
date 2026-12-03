#!/usr/bin/env python3
"""notion_lint.py - the wiki_lint checks for a wiki kept in one Notion database. No model inside.

Sources stay local files (read-only); pages live in a Notion database. This script reads the pages through the
Notion API and checks them with code, so a model never grades its own pages.

  status                  raw files NEW / CHANGED / DELETED since their last ingest (same as wiki_lint)
  done <raw> <title...>   record that <raw> was ingested into these page titles (stamps its hash)
  lint                    properties, sources exist, quotes in source, TODO, links inside the wiki, orphans, stale
  --selftest              run on a fake database (no network)

Env: NOTION_TOKEN (an internal integration token, shared with the database; never write it in a file),
NOTION_DB (database id), WIKI_ROOT (.), WIKI_RAW (raw), WIKI_MANIFEST (.wiki/manifest.json),
NOTION_PROP_SOURCES (Sources), NOTION_PROP_UPDATED (Updated), NOTION_HUB (Index,Hot,Log: titles exempt from
property and orphan checks). Quote block text: "exact text" - raw/<file>. Links: @-mentions of other wiki pages.
No token or database id: prints what was not checked and exits 0. Exit 2 = problems found. A crash never blocks.
Standard library only."""
import json, os, pathlib, re, sys, tempfile, urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from wiki_lint import Wiki  # noqa: E402  (status and the manifest are shared with the markdown mode)

API, VERSION = "https://api.notion.com/v1", "2022-06-28"
QUOTE = re.compile(r'^\s*"(.+?)"\s*[—–-]+\s*(\S+)\s*$', re.S)


def http(path, body=None):
    req = urllib.request.Request(API + path, data=None if body is None else json.dumps(body).encode(),
                                 method="GET" if body is None else "POST", headers={
                                     "Authorization": "Bearer " + os.environ["NOTION_TOKEN"],
                                     "Notion-Version": VERSION, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def norm(i): return (i or "").replace("-", "").lower()
def plain(rich): return "".join(t.get("plain_text", "") for t in rich or [])


class NotionWiki:
    def __init__(self, root, db, get=http):
        self.w, self.db, self.get = Wiki(root), db, get
        self.p_src = os.environ.get("NOTION_PROP_SOURCES", "Sources")
        self.p_upd = os.environ.get("NOTION_PROP_UPDATED", "Updated")
        self.hubs = {h.strip().lower() for h in os.environ.get("NOTION_HUB", "Index,Hot,Log").split(",")}

    def pages(self):
        out, cursor = [], None
        while True:
            body = {"page_size": 100, **({"start_cursor": cursor} if cursor else {})}
            r = self.get(f"/databases/{self.db}/query", body)
            out += r.get("results", [])
            if not r.get("has_more"): return out
            cursor = r.get("next_cursor")

    def blocks(self, bid, depth=0):
        out, cursor = [], None
        while True:
            r = self.get(f"/blocks/{bid}/children?page_size=100" + (f"&start_cursor={cursor}" if cursor else ""))
            for b in r.get("results", []):
                out.append(b)
                if b.get("has_children") and depth < 3: out += self.blocks(b["id"], depth + 1)
            if not r.get("has_more"): return out
            cursor = r.get("next_cursor")

    def done(self, raw, titles):
        p = self.w.root / raw
        if not p.exists(): print("no such file:", raw); return 1
        m = self.w.load(); m[raw] = {"sha": self.w.sha(p), "pages": titles}
        self.w.manifest.parent.mkdir(parents=True, exist_ok=True)
        self.w.manifest.write_text(json.dumps(m, indent=2, sort_keys=True), "utf-8"); return 0

    def lint(self):
        errs, info = [], {}
        for pg in self.pages():
            props = pg.get("properties", {})
            title = next((plain(v.get("title")) for v in props.values() if v.get("type") == "title"), "").strip()
            info[norm(pg["id"])] = {"title": title or "(untitled)", "props": props, "inbound": 0}
        for pid, pg in info.items():
            t, props, hub = pg["title"], pg["props"], pg["title"].lower() in self.hubs
            text, mentions, quotes = [], [], []
            for b in self.blocks(pid):
                rich = (b.get(b.get("type"), {}) or {}).get("rich_text", [])
                text.append(plain(rich))
                mentions += [norm(x["mention"]["page"]["id"]) for x in rich
                             if x.get("type") == "mention" and x["mention"].get("type") == "page"]
                if b.get("type") == "quote": quotes.append(plain(rich))
            for m in mentions:
                if m in info:
                    if m != pid: info[m]["inbound"] += 1
                else: errs.append(f"{t}: link to a page outside the wiki database ({m[:8]})")
            if hub: continue
            if not t or t == "(untitled)": errs.append(f"{pid[:8]}: page has no title")
            src = plain((props.get(self.p_src) or {}).get("rich_text"))
            upd = ((props.get(self.p_upd) or {}).get("date") or {}).get("start")
            if not src.strip(): errs.append(f"{t}: '{self.p_src}' is empty")
            if not upd: errs.append(f"{t}: '{self.p_upd}' is empty")
            for s in re.findall(r"[^\s,\[\]\"']+/[^\s,\[\]\"']+", src):
                if not (self.w.root / s).exists(): errs.append(f"{t}: source {s} does not exist")
            for q in quotes:
                m = QUOTE.match(q)
                if not m: errs.append(f'{t}: quote without a source line -> "{q[:50]}"'); continue
                f = self.w.root / m.group(2)
                if not f.exists(): errs.append(f"{t}: quote cites missing {m.group(2)}")
                elif " ".join(m.group(1).split()) not in " ".join(f.read_text("utf-8").split()):
                    errs.append(f'{t}: QUOTE NOT IN SOURCE -> "{m.group(1)[:50]}" ({m.group(2)})')
            if "TODO" in "\n".join(text): errs.append(f"{t}: unresolved TODO")
        errs += [f"{p['title']}: orphan (no other wiki page mentions it)" for p in info.values()
                 if p["inbound"] == 0 and p["title"].lower() not in self.hubs]
        for k, v in self.w.load().items():
            if (self.w.root / k).exists() and self.w.sha(self.w.root / k) != v["sha"]:
                errs.append(f"{k}: changed since ingest, pages stale: {', '.join(v['pages'])}")
        return errs


def fake_db():
    """A two-page database and its blocks, shaped like the Notion API's replies."""
    def page(pid, title, src="raw/widget.md", upd="2026-01-01"):
        return {"id": pid, "properties": {
            "Name": {"type": "title", "title": [{"plain_text": title}]},
            "Sources": {"type": "rich_text", "rich_text": [{"plain_text": src}] if src else []},
            "Updated": {"type": "date", "date": {"start": upd} if upd else None}}}

    def txt(s): return {"type": "text", "plain_text": s}
    def ment(pid): return {"type": "mention", "plain_text": "@x", "mention": {"type": "page", "page": {"id": pid}}}
    pages = [page("aaaa-1", "Widget"), page("bbbb-2", "Hinge")]
    blocks = {"aaaa1": [{"id": "q1", "type": "quote", "quote": {"rich_text": [txt('"joins two parts" - raw/widget.md')]}},
                        {"id": "p1", "type": "paragraph", "paragraph": {"rich_text": [txt("See "), ment("bbbb-2")]}}],
              "bbbb2": [{"id": "p2", "type": "paragraph", "paragraph": {"rich_text": [ment("aaaa-1")]}}]}

    def get(path, body=None):
        if path.startswith("/databases/"): return {"results": pages, "has_more": False}
        bid = norm(path.split("/")[2])
        return {"results": blocks.get(bid, []), "has_more": False}
    return pages, blocks, page, txt, ment, get


def selftest():
    with tempfile.TemporaryDirectory() as d:
        r = pathlib.Path(d); (r / "raw").mkdir()
        (r / "raw/widget.md").write_text("The widget joins two parts with a hinge.", "utf-8")
        pages, blocks, page, txt, ment, get = fake_db()
        os.environ.pop("WIKI_MANIFEST", None); os.environ.pop("WIKI_RAW", None)
        n = NotionWiki(r, "db1", get)
        assert n.done("raw/widget.md", ["Widget", "Hinge"]) == 0
        assert n.lint() == [], n.lint()
        blocks["aaaa1"][0]["quote"]["rich_text"] = [txt('"invented in 1941" - raw/widget.md')]
        blocks["aaaa1"].append({"id": "p3", "type": "paragraph", "paragraph": {"rich_text": [txt("TODO "), ment("zzzz-9")]}})
        pages.append(page("cccc-3", "Lonely", src="raw/gone.md", upd=None))
        (r / "raw/widget.md").write_text("Edited after ingest.", "utf-8")
        got = "\n".join(n.lint())
        for want in ("QUOTE NOT IN SOURCE", "outside the wiki database", "unresolved TODO", "'Updated' is empty",
                     "source raw/gone.md does not exist", "Lonely: orphan", "changed since ingest, pages stale"):
            assert want in got, f"missing: {want}\n{got}"
    print("selftest ok: clean Notion wiki passes, 7 planted faults caught")
    return 0


def main(argv):
    if "--selftest" in argv: return selftest()
    root = os.environ.get("WIKI_ROOT", ".")
    c, a = (argv[0] if argv else ""), argv[1:]
    try:
        if c == "status": n = len(Wiki(root).status()); print(f"pending: {n}", file=sys.stderr); return 0
        if c == "done" and len(a) >= 2: return NotionWiki(root, os.environ.get("NOTION_DB", "")).done(a[0], a[1:])
        if c == "lint":
            if not (os.environ.get("NOTION_TOKEN") and os.environ.get("NOTION_DB")):
                print("notion_lint: NOTION_TOKEN or NOTION_DB not set, so the Notion pages were NOT checked. "
                      "Set both, or say the lint was skipped.", file=sys.stderr)
                return 0
            errs = NotionWiki(root, os.environ["NOTION_DB"]).lint()
            for e in errs: print(e, file=sys.stderr)
            print(f"lint: {len(errs)} problem(s)", file=sys.stderr)
            return 2 if errs else 0
    except Exception as e:  # a crash never blocks the session
        print(f"notion_lint crashed: {e}", file=sys.stderr); return 0
    print(__doc__); return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
