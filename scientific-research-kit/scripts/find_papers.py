#!/usr/bin/env python3
"""find_papers.py - search open paper databases, keep a log of every search, fetch the legal open copies.

search  asks PubMed, Europe PMC and Crossref, merges the answers by DOI into papers.csv, and adds one line per database
        to search-log.csv (date, words, hits, how many were read). Crossref counts loose matches: its hits are not a total.
fetch   for papers marked  yes  in the column "want": saves the open full text as text/<Key>.md with numbered passages
        (^p<section>-<n>), or tries the open PDF into pdf/<Key>.pdf. A paper that is not open gets a letter to its
        author in requests/. It never uses pirate sites and never passes a paywall or a robot check.

A search finds what these databases hold for these words. "Not found" is not proof that nothing exists.

Usage:  python find_papers.py search <folder> "query" [--rows 25] [--years 2016-2026]
        python find_papers.py fetch <folder> [--name "Your name"] [--place "Your faculty"]
        python find_papers.py --selftest
Standard library only. Sends the search words and paper numbers to the databases, nothing about you.
"""
import html, json, os, re, sys, tempfile, time, unicodedata, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kitlib import rows, save_rows, today, utf8, write

EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/"
NCBI = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
CROSS = "https://api.crossref.org/works"
COLS = ["want", "key", "title", "authors", "year", "journal", "type", "doi", "pmid", "pmcid", "open", "warning", "found in", "file", "pdf link", "abstract"]
LOG = ["date", "database", "query", "years", "hits", "read", "error"]
MAX = 60 * 1024 * 1024


def get(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "scientific-research-kit/1.0", "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=40) as r:
                if not r.url.startswith("https://"):
                    raise ValueError("not a secure address")
                data = r.read(MAX + 1)
                if len(data) > MAX:
                    raise ValueError("file too large")
                return data
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503) or i == tries - 1:
                raise
        except urllib.error.URLError:
            if i == tries - 1:
                raise
        time.sleep(2 * (i + 1))


def js(url):
    return json.loads(get(url).decode("utf-8"))


def text_of(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"</?[A-Za-z][^>]*>", " ", s or ""))).strip()


def warn_of(types, title):
    t = " ".join(types).lower() + " " + title.lower()
    return "RETRACTED: do not use" if "retracted publication" in t or title.lower().startswith("retracted") else \
        "correction or notice" if "retraction of publication" in t or "erratum" in t else "preprint" if "preprint" in t else ""


def europe_pmc(q, n, years):
    q2 = f"({q})" + (f" AND PUB_YEAR:[{years[0]} TO {years[1]}]" if years else "")
    d = js(EPMC + "search?" + urllib.parse.urlencode({"query": q2, "format": "json", "resultType": "core", "pageSize": n}))
    out = []
    for r in d["resultList"]["result"]:
        links = (r.get("fullTextUrlList") or {}).get("fullTextUrl", [])
        pdf = next((u["url"] for u in links if u.get("documentStyle") == "pdf" and u.get("availabilityCode") in ("OA", "F")), "")
        types = (r.get("pubTypeList") or {}).get("pubType", [])
        out.append({"title": text_of(r.get("title")), "authors": r.get("authorString", ""), "year": r.get("pubYear", ""),
                    "journal": ((r.get("journalInfo") or {}).get("journal") or {}).get("title", ""), "type": "; ".join(types),
                    "doi": r.get("doi", "").lower(), "pmid": r.get("pmid", ""), "pmcid": r.get("pmcid", ""),
                    "open": "yes" if r.get("isOpenAccess") == "Y" else "no", "pdf link": pdf,
                    "warning": warn_of(types, r.get("title", "")), "abstract": text_of(r.get("abstractText"))})
    return d["hitCount"], out


def pubmed(q, n, years):
    p = {"db": "pubmed", "retmode": "json", "retmax": n, "sort": "relevance", "term": q}
    if years:
        p.update(datetype="pdat", mindate=years[0], maxdate=years[1])
    r = js(NCBI + "esearch.fcgi?" + urllib.parse.urlencode(p))["esearchresult"]
    ids = r.get("idlist", [])
    if not ids:
        return int(r.get("count", 0)), []
    time.sleep(0.4)
    d = js(NCBI + "esummary.fcgi?" + urllib.parse.urlencode({"db": "pubmed", "retmode": "json", "id": ",".join(ids)}))["result"]
    out = []
    for i in ids:
        s = d.get(i) or {}
        a = {x["idtype"]: x["value"] for x in s.get("articleids", [])}
        out.append({"title": text_of(s.get("title")), "authors": ", ".join(x["name"] for x in s.get("authors", [])),
                    "year": s.get("pubdate", "")[:4], "journal": s.get("fulljournalname", ""), "type": "; ".join(s.get("pubtype", [])),
                    "doi": a.get("doi", "").lower(), "pmid": i, "pmcid": a.get("pmc", ""), "open": "", "pdf link": "",
                    "warning": warn_of(s.get("pubtype", []), s.get("title", "")), "abstract": ""})
    return int(r.get("count", 0)), out


def crossref(q, n, years):
    p = {"query.bibliographic": q, "rows": n}
    f = "type:journal-article" + (f",from-pub-date:{years[0]},until-pub-date:{years[1]}" if years else "")
    m = js(CROSS + "?" + urllib.parse.urlencode(dict(p, filter=f)))["message"]
    out = []
    for r in m["items"]:
        title = text_of((r.get("title") or [""])[0])
        year = ((r.get("issued") or {}).get("date-parts") or [[None]])[0][0]
        out.append({"title": title, "authors": ", ".join(f"{a.get('family', a.get('name', ''))} {a.get('given', '')[:1]}".strip() for a in r.get("author", [])),
                    "year": str(year or ""), "journal": (r.get("container-title") or [""])[0], "type": r.get("type", ""),
                    "doi": r.get("DOI", "").lower(), "pmid": "", "pmcid": "", "open": "", "pdf link": "",
                    "warning": warn_of([], title), "abstract": text_of(r.get("abstract"))})
    return m["total-results"], out


def plain(s):
    return re.sub(r"[^A-Za-z]", "", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode())


def merge(table, new, source):
    """Add new papers; the same paper is known by DOI, PubMed number or title."""
    tk = lambda r: re.sub(r"\W", "", r["title"].lower())
    seen = {}
    for r in table:
        for k in (r["doi"], r["pmid"] and "p" + r["pmid"], tk(r)):
            if k:
                seen[k] = r
    used, added = {r["key"].lower() for r in table}, 0
    for r in new:
        if not r["title"]:
            continue
        old = next((seen[k] for k in (r["doi"], r["pmid"] and "p" + r["pmid"], tk(r)) if k and k in seen), None)
        if old:
            for c, v in r.items():
                if v and (not old.get(c) or (c == "warning" and v.startswith("RETR"))):
                    old[c] = v
            if source not in old["found in"]:
                old["found in"] += "; " + source
            continue
        base = (plain(r["authors"].split(",")[0].split(" ")[0]) or "Anon") + (r["year"] or "0000")
        key, i = base, 0
        while key.lower() in used:                          # Windows and macOS see DeWitt2020 and Dewitt2020 as one file
            key = base + "bcdefghijklmnopqrstuvwxyz"[i] if i < 25 else f"{base}x{i}"
            i += 1
        used.add(key.lower())
        r = dict(r, key=key, want="", file="", **{"found in": source})
        table.append(r); added += 1
        for k in (r["doi"], r["pmid"] and "p" + r["pmid"], tk(r)):
            if k:
                seen[k] = r
    return added


def search(folder, q, n, years):
    table, log = rows(os.path.join(folder, "papers.csv")), rows(os.path.join(folder, "search-log.csv"))
    failed = 0
    for name, f in (("PubMed", pubmed), ("Europe PMC", europe_pmc), ("Crossref", crossref)):
        line = {"date": today(), "database": name, "query": q, "years": "-".join(years) if years else "", "hits": "", "read": "", "error": ""}
        try:
            hits, got = f(q, n, years)
            line.update(hits=hits, read=len(got))
            print(f"{name}: {hits} hits, {len(got)} read, {merge(table, got, name)} new")
        except Exception as e:
            failed += 1
            line["error"] = str(e)[:120]
            print(f"{name}: did not answer ({e}). The search is not complete; run it again.")
        log.append(line)
    save_rows(os.path.join(folder, "papers.csv"), COLS, table)
    save_rows(os.path.join(folder, "search-log.csv"), LOG, log)
    print(f"{len(table)} papers in papers.csv. Write yes in the column 'want' for the ones to fetch.")
    return 1 if failed == 3 else 0


def xml_text(data, r):
    """Open full text (JATS) as numbered passages with the section titles kept as lines of their own."""
    root = ET.fromstring(data)
    for bad in ("xref", "sup"):
        for x in root.iter(bad):
            if bad == "xref" and x.get("ref-type") == "bibr" and x.text and re.fullmatch(r"\s*\d+\s*", x.text):
                x.text = f"[{x.text.strip()}]"
    flat = lambda e: re.sub(r"\s+", " ", "".join(e.itertext())).strip()
    out, sec = [], 0

    def add(t, n):
        if t:
            out.append(f"{t} ^p{sec}-{n}")

    def table(e):
        yield flat(e.find("label")) + " " + flat(e.find("caption")) if e.find("caption") is not None and e.find("label") is not None else ""
        for tr in e.iter("tr"):
            yield " | ".join(flat(c) for c in tr if c.tag in ("td", "th"))

    def walk(e, n):
        for c in e:
            if c.tag in ("title", "p"):
                n += 1; add(flat(c), n)
            elif c.tag == "table-wrap":
                for t in table(c):
                    n += 1; add(t, n)
            elif c.tag in ("sec", "fig", "caption", "list", "list-item", "boxed-text", "disp-quote"):
                n = walk(c, n)
        return n
    ab = root.find(".//article-meta/abstract")
    if ab is not None:
        out.append("Abstract ^p0-1"); walk(ab, 1)
    body = root.find(".//body")
    if body is None:
        return ""
    for c in body:
        sec += 1
        walk(c, 0) if c.tag == "sec" else walk([c], 0)
    head = ["---", f"source: Europe PMC open full text {r['pmcid']}", f"doi: {r['doi']}", f"title: {r['title']}", "ocr_pages: ",
            "pages: none; ^p<section>-<n> counts sections of the online text", f"fetched: {today()}", "---", ""]
    return "\n".join(head + out) + "\n"


LETTER = """To: the corresponding author of the paper below (address on the journal's page)
Subject: Request for a copy of your paper

Dear Dr {author},

I am a researcher{place}. I am preparing a review of published work and would like to read your paper:

{title}
{journal}, {year}. https://doi.org/{doi}

I do not have access to it through a library. Would you kindly send me a copy for my own study?

With thanks,
{name}
"""


def fetch(folder, name, place):
    path = os.path.join(folder, "papers.csv")
    table = rows(path)
    todo = [r for r in table if r["want"].lower() in ("yes", "y", "x", "1") and not r["file"]]
    if not todo:
        print("nothing to fetch: write yes in the column 'want' of papers.csv")
        return 1
    for r in todo:
        if r["warning"].startswith("RETR"):
            print(f"{r['key']}: retracted, not fetched"); continue
        got, down = "", False
        if r["pmcid"]:
            try:
                t = xml_text(get(EPMC + r["pmcid"] + "/fullTextXML"), r)
                if len(t) > 3000:
                    got = f"text/{r['key']}.md"; write(os.path.join(folder, got), t)
            except Exception as e:
                down = down or getattr(e, "code", 500) >= 500
                print(f"{r['key']}: no open text ({str(e)[:80]})")
        if not got and r["pdf link"].startswith("https://"):
            try:
                data = get(r["pdf link"])
                if data[:5] == b"%PDF-":
                    got = f"pdf/{r['key']}.pdf"
                    os.makedirs(os.path.join(folder, "pdf"), exist_ok=True)
                    with open(os.path.join(folder, got), "wb") as f:
                        f.write(data)
            except Exception as e:
                print(f"{r['key']}: the PDF link did not open ({str(e)[:80]})")
        if not got and down:
            print(f"{r['key']}: the server did not answer, so an open copy may exist. Run fetch again later, or open "
                  f"https://pmc.ncbi.nlm.nih.gov/articles/{r['pmcid']}/ yourself")
        elif got:
            r["file"] = got; print(f"{r['key']}: saved {got}")
        else:
            write(os.path.join(folder, "requests", r["key"] + ".txt"), LETTER.format(
                author=r["authors"].split(",")[0].split(" ")[0] or "Author", title=r["title"], journal=r["journal"], year=r["year"],
                doi=r["doi"], name=name or "[your name]", place=f" at {place}" if place else ""))
            print(f"{r['key']}: no open copy. Try your library, or send requests/{r['key']}.txt yourself")
        time.sleep(0.5)
    save_rows(path, COLS, table)
    return 0


def selftest():
    a = {"title": "Caffeine and sleep.", "authors": "D\u00f6e J, Roe K", "year": "2020", "journal": "J", "type": "", "doi": "10.1/x", "pmid": "", "pmcid": "", "open": "", "pdf link": "", "warning": "", "abstract": ""}
    t = []
    assert merge(t, [a, dict(a, doi="10.1/y", title="Another one")], "Crossref") == 2 and [r["key"] for r in t] == ["Doe2020", "Doe2020b"]
    assert merge(t, [dict(a, pmid="5", warning="RETRACTED: do not use")], "PubMed") == 0
    assert t[0]["pmid"] == "5" and t[0]["warning"].startswith("RETR") and t[0]["found in"] == "Crossref; PubMed"
    x = (b"<article><front><article-meta><abstract><p>Short view.</p></abstract></article-meta></front><body><sec><title>Results</title>"
         b"<p>Alertness rose by 12% <xref ref-type='bibr'>4</xref>.</p><table-wrap><label>T1</label><caption><p>Times</p></caption>"
         b"<table><tr><td>A</td><td>5</td></tr></table></table-wrap></sec></body></article>")
    s = xml_text(x, {"pmcid": "PMC1", "doi": "10.1/x", "title": "T"})
    assert "Results ^p1-1\nAlertness rose by 12% [4]. ^p1-2" in s and "A | 5 ^p1-4" in s and "Short view. ^p0-2" in s, s
    print("find_papers selftest ok (no network used)")
    return 0


def main(argv):
    utf8()
    if "--selftest" in argv:
        return selftest()
    opt = {}
    for k in ("--rows", "--years", "--name", "--place"):
        if k in argv:
            i = argv.index(k); opt[k] = argv[i + 1]; argv = argv[:i] + argv[i + 2:]
    if len(argv) == 3 and argv[0] == "search":
        y = opt.get("--years")
        if y and not re.fullmatch(r"\d{4}-\d{4}", y):
            print("--years looks like 2016-2026"); return 2
        return search(argv[1], argv[2], min(int(opt.get("--rows", 25)), 100), y.split("-") if y else None)
    if len(argv) == 2 and argv[0] == "fetch":
        return fetch(argv[1], opt.get("--name", ""), opt.get("--place", ""))
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
