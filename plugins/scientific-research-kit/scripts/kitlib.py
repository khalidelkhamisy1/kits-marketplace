"""Shared helpers of the research kit: UTF-8 output, `Field: value` files, CSV files, stop log. Standard library only."""
import csv, datetime, hashlib, os, re, sys

UNKNOWN = re.compile(r"^(not known yet|not yet|unknown|tbd|todo|\?+|-+|<.*>)?\.?$", re.I)


def utf8():
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")


def read(path):
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        return f.read()


def write(path, text):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def fields(path):
    """{'field name': value} from lines `Name: value` or `- **Name:** value`; a value may go on over indented lines."""
    out, last = {}, None
    if not os.path.exists(path):
        return out
    for line in read(path).splitlines():
        m = re.match(r"^\s*(?:[-*]\s+)?(?:\*\*)?([A-Za-z][A-Za-z /()'-]{1,60}?)(?:\*\*)?\s*:(?:\*\*)?\s*(.*)$", line)
        if m and not line.startswith(("    ", "\t")):
            last = m.group(1).strip().lower()
            out[last] = m.group(2).strip()
        elif last and line.startswith((" ", "\t")) and line.strip():
            out[last] = (out[last] + " " + line.strip()).strip()
        else:
            last = None
    return out


GAP = {"", "na", "n/a", "nan", "null", ".", "-"}          # cells that hold no value; every other word in a number column is a mistake


def filled(value):
    return bool(value) and not UNKNOWN.match(value.strip())


def rows(path):
    """CSV rows as dicts with lower-case, stripped headers. Every value stays text: the word None is a word, not a gap."""
    if not os.path.exists(path):
        return []
    text = read(path)
    head = text.split("\n", 1)[0]
    delim = max(",;\t", key=head.count)                # Excel in some regions saves with ;
    r = csv.reader(text.splitlines(), delimiter=delim)
    try:
        names = [h.strip().lower() for h in next(r)]
    except StopIteration:
        return []
    return [dict(zip(names, [c.strip() for c in row] + [""] * (len(names) - len(row)))) for row in r if any(c.strip() for c in row)]


def save_rows(path, names, data):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:     # BOM: Excel then shows non-Latin letters
        w = csv.DictWriter(f, fieldnames=names, extrasaction="ignore")
        w.writeheader()
        w.writerows(data)


def sha(path):
    """Hash of a text file with line ends made equal, or of raw bytes."""
    with open(path, "rb") as f:
        return hashlib.sha256(f.read().replace(b"\r\n", b"\n")).hexdigest()


def today():
    return datetime.date.today().isoformat()


def number(text):
    """float of a cell, or None. A decimal comma is not guessed: 1,5 is refused, so it is reported."""
    try:
        x = float(str(text).strip().replace("\u2212", "-"))
    except ValueError:
        return None
    return x if abs(x) < float("inf") else None          # nan and inf are not measurements
