#!/usr/bin/env python3
"""paper_ingest.py - turn papers (PDF, Word, PowerPoint, Excel, HTML, EPUB) into anchored text for search and quotes.

<in>/<paper>.pdf  ->  <out>/<paper>.md : a header (source, sha256, converter, ocr_pages, ingested) then one paragraph
per line ending in an anchor  ^p<page>-<n>  (page 0 when the format has no pages; slide number for PowerPoint), so
a passage can be cited as <out>/<paper>.md#^p3-2 and a quote checked word for word.

  PDF                 PyMuPDF, page by page. A page with almost no text is a scanned image: it is read by
                      Tesseract OCR on this computer (nothing is sent out) and listed in ocr_pages, because OCR can
                      misread a letter or a digit; check an OCR quote against the page image before relying on it.
  other formats       MarkItDown (local conversion only: no plugins, no LLM, no cloud OCR).

Unchanged papers are skipped by hash; a changed paper is converted again and reported.
Needs (ask before installing):  pip install pymupdf "markitdown[docx,pptx,xlsx]"  and, for OCR, Tesseract with the
language files named in OCR_LANG (TESSDATA_PREFIX points at their folder).

Usage:  python paper_ingest.py <in dir> <out dir> [--force]
        python paper_ingest.py --selftest
Env:    OCR_LANG (default eng; for example eng+ara), TESSDATA_PREFIX, MIN_CHARS (default 40: below it a page is scanned)
Exit 0 always on a missing library (prints the install line); exit 1 if any paper failed. Never follows links.
"""
import datetime, hashlib, json, os, re, sys, tempfile
from pathlib import Path

PDF = {".pdf"}
OTHER = {".docx", ".pptx", ".xlsx", ".html", ".htm", ".epub"}
MIN_CHARS = int(os.environ.get("MIN_CHARS", "40"))
OCR_LANG = os.environ.get("OCR_LANG", "eng")


def clean(text):
    """One paragraph on one line: join hyphenated breaks, collapse whitespace."""
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)
    return " ".join(text.split())


def pdf_pages(path):
    """[(page_no, [paragraphs], was_ocr)] for a PDF. Raises ImportError when PyMuPDF is missing."""
    import pymupdf
    out = []
    with pymupdf.open(path) as doc:
        for i, page in enumerate(doc, 1):
            paras = [clean(b[4]) for b in page.get_text("blocks") if b[6] == 0 and clean(b[4])]
            ocr = False
            if sum(len(p) for p in paras) < MIN_CHARS:
                try:
                    tp = page.get_textpage_ocr(language=OCR_LANG, dpi=300, full=True,
                                               tessdata=os.environ.get("TESSDATA_PREFIX"))
                    paras = [clean(b[4]) for b in page.get_text("blocks", textpage=tp) if b[6] == 0 and clean(b[4])]
                    ocr = True
                except Exception as e:  # no Tesseract or no language file: say so, keep going
                    paras = [f"[NEEDS OCR: page {i} is an image and OCR is not available here ({str(e)[:80]})]"]
            out.append((i, paras, ocr))
    return out


def other_pages(path):
    """[(page_no, [paragraphs], False)] via MarkItDown; PowerPoint slides become pages."""
    from markitdown import MarkItDown
    md = MarkItDown(enable_plugins=False).convert_local(str(path)).markdown
    pages, page, cur = {}, 0, []
    for block in re.split(r"\n\s*\n", md):
        m = re.search(r"<!--\s*Slide number:\s*(\d+)\s*-->", block)
        if m:
            page = int(m.group(1))
            block = block.replace(m.group(0), "")
        para = clean(block)
        if para:
            pages.setdefault(page, []).append(para)
    return [(p, paras, False) for p, paras in sorted(pages.items())]


def render(src, sha, converter, pages):
    ocr = [str(p) for p, _, was in pages if was]
    head = ["---", f"source: {src.as_posix()}", f"sha256: {sha}", f"converter: {converter}",
            f"ocr_pages: {','.join(ocr)}", f"ingested: {datetime.date.today().isoformat()}", "---", ""]
    body = [f"{para} ^p{p}-{n}" for p, paras, _ in pages for n, para in enumerate(paras, 1)]
    return "\n".join(head + body) + "\n"


def ingest(in_dir, out_dir, force=False, out=print):
    in_dir, out_dir = Path(in_dir), Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    mpath = out_dir / ".ingest.json"
    manifest = json.loads(mpath.read_text("utf-8")) if mpath.exists() else {}
    failed = 0
    for f in sorted(in_dir.rglob("*")):
        ext = f.suffix.lower()
        if f.is_symlink() or not f.is_file() or ext not in PDF | OTHER:
            continue
        key = f.relative_to(in_dir).as_posix()
        sha = hashlib.sha256(f.read_bytes()).hexdigest()
        target = out_dir / (str(Path(key).with_suffix("")) + ".md")
        if not force and manifest.get(key) == sha and target.exists():
            continue
        try:
            if ext in PDF:
                import pymupdf
                pages, conv = pdf_pages(f), f"pymupdf {pymupdf.VersionBind}"
            else:
                import markitdown
                pages, conv = other_pages(f), f"markitdown {markitdown.__version__}"
        except ImportError as e:
            out(f"MISSING LIBRARY for {key}: {e.name}. Install (after asking): "
                'pip install pymupdf "markitdown[docx,pptx,xlsx]"')
            continue
        except Exception as e:
            out(f"FAILED {key}: {e}")
            failed += 1
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(render(f, sha, conv, pages), "utf-8")
        state = "CHANGED" if key in manifest else "NEW"
        manifest[key] = sha
        n = sum(len(p) for _, p, _ in pages)
        ocr = [p for p, _, was in pages if was]
        need = sum(1 for _, paras, _ in pages if paras and paras[0].startswith("[NEEDS OCR"))
        out(f"{state} {key} -> {target.as_posix()} ({len(pages)} pages, {n} paragraphs"
            + (f", OCR pages {ocr}" if ocr else "") + (f", {need} pages NEED OCR" if need else "") + ")")
    mpath.write_text(json.dumps(manifest, indent=2, sort_keys=True), "utf-8")
    return failed


def selftest():
    try:
        import pymupdf
    except ImportError:
        print("selftest skipped: PyMuPDF is not installed (pip install pymupdf, after asking)")
        return 0
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        (d / "in").mkdir()
        doc = pymupdf.open()
        p1 = doc.new_page()
        p1.insert_text((72, 72), "Widgets join two parts with a hinge.", fontsize=12)
        p1.insert_text((72, 120), "A second paragraph about item_x.", fontsize=12)
        img_src = pymupdf.open()
        ip = img_src.new_page()
        ip.insert_text((72, 100), "SCANNED HINGE TEXT", fontsize=28)
        pix = ip.get_pixmap(dpi=200)
        p2 = doc.new_page()
        p2.insert_image(p2.rect, pixmap=pix)                      # page 2 is an image only: a scanned page
        doc.save(d / "in" / "paper.pdf")
        lines = []
        assert ingest(d / "in", d / "out", out=lines.append) == 0
        text = (d / "out" / "paper.md").read_text("utf-8")
        assert "Widgets join two parts with a hinge. ^p1-1" in text, text
        assert "^p1-2" in text and "sha256: " in text and "converter: pymupdf" in text
        assert "ocr_pages: 2" in text or "[NEEDS OCR: page 2" in text, text   # OCR ran, or said it could not
        if "ocr_pages: 2" in text:
            assert "HINGE" in text.upper(), text
        lines.clear()
        assert ingest(d / "in", d / "out", out=lines.append) == 0 and lines == [], "unchanged paper is skipped"
        how = "OCR read the scanned page" if "ocr_pages: 2" in text else "no OCR here: the page was flagged"
    print(f"selftest ok: text pages anchored, {how}, unchanged paper skipped")
    return 0


def main(argv):
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    if "--selftest" in argv:
        return selftest()
    args = [a for a in argv if not a.startswith("--")]
    if len(args) != 2:
        print(__doc__)
        return 1
    try:
        return 1 if ingest(args[0], args[1], force="--force" in argv) else 0
    except Exception as e:  # never block a session
        print(f"paper_ingest crashed: {e}")
        return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
