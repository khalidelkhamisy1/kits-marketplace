#!/usr/bin/env python3
"""image_model.py - sort pictures (cells, tissue slides, X-rays) into classes, and look at what the model looked at. An add-on.

images.csv: file, unit (patient or animal), label, source (machine, site or batch), split (train | validation | test)

check   before any training: every file opens, no unit and no identical picture sits in two splits, every split has every
        label, and no label comes from one source only (the model would learn the machine, not the disease).
train   a small network trained from the start: brightness 0 to 1, small turns only, dropout, stops when validation stops
        improving. Opens the test part once, at the end. Writes model.pt and result.json.
map     covers one part of a picture at a time and shows where covering it changes the answer: map-<name>.png.
        Bright on a letter, a ruler or an edge means a shortcut. A map can expose a wrong reason; it cannot prove a right one.

The number a model gives is its own probability, not a diagnosis. Pictures of patients need ethics approval and no names on them.
A few hundred pictures give an exercise; a claim needs pictures from another site.

Usage:  python image_model.py check <images.csv>
        python image_model.py train <images.csv> <out folder> [--size 96] [--epochs 40]
        python image_model.py map <images.csv> <out folder> <picture file>
        python image_model.py --selftest
Needs torch, numpy and pillow (ask before installing: pip install torch numpy pillow). check needs pillow only.
"""
import hashlib, json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kitlib import read, rows, save_rows, utf8, write

SPLITS = ("train", "validation", "test")


def check(path):
    from PIL import Image
    data, out, unit, pix = rows(path), [], {}, {}
    if not data:
        return ["the list is empty or missing"]
    for i, r in enumerate(data, 2):
        for c in ("file", "unit", "label", "source", "split"):
            if not r.get(c):
                out.append(f"row {i}: {c} is empty")
        if r.get("split") not in SPLITS:
            out.append(f"row {i}: split must be train, validation or test"); continue
        try:
            with Image.open(os.path.join(os.path.dirname(os.path.abspath(path)), r["file"])) as im:
                im = im.convert("L"); h = hashlib.sha256(im.tobytes() + repr(im.size).encode()).hexdigest()
        except Exception as e:
            out.append(f"row {i}: {r['file']} does not open ({str(e)[:60]})"); continue
        unit.setdefault(r["unit"], set()).add(r["split"]); pix.setdefault(h, []).append(r)
    out += [f"unit {u} is in {' and '.join(sorted(s))}: keep each unit in one split" for u, s in unit.items() if len(s) > 1]
    out += [f"the same picture is in two splits: {', '.join(r['file'] for r in v)}" for v in pix.values() if len({r["split"] for r in v}) > 1]
    out += [f"the same picture has two labels: {', '.join(r['file'] for r in v)}" for v in pix.values() if len({r["label"] for r in v}) > 1]
    labels = sorted({r["label"] for r in data})
    if len(labels) < 2:
        out.append("one label only")
    for s in SPLITS:
        gone = set(labels) - {r["label"] for r in data if r["split"] == s}
        if gone:
            out.append(f"{s} has no picture of: {', '.join(sorted(gone))}")
    for l in labels if len(labels) > 1 else ():
        for s in SPLITS:
            n = len({r["unit"] for r in data if r["label"] == l and r["split"] == s})
            if 0 < n < 5:
                out.append(f"{s}: only {n} unit(s) of {l}; five at least, and many more for a claim")
        share = sum(r["label"] == l for r in data) / len(data)
        for q in sorted({r["source"] for r in data}):
            part = [r["label"] == l for r in data if r["source"] == q]
            if share <= 0.8 and len(part) >= 10 and sum(part) / len(part) > 0.9:
                out.append(f"{sum(part)} of {len(part)} pictures from source {q} are {l}: the model can learn the source instead")
    src = {l: {r["source"] for r in data if r["label"] == l} for l in labels}
    for l in labels:
        others = set().union(*[src[k] for k in labels if k != l]) if len(labels) > 1 else set()
        if not src[l] & others:
            out.append(f"label {l} shares no source with the other labels: the model can learn the source instead")
    return out


def net(k):
    from torch import nn
    b = lambda i, o: [nn.Conv2d(i, o, 3, padding=1), nn.BatchNorm2d(o), nn.ReLU(), nn.MaxPool2d(2)]
    return nn.Sequential(*b(1, 16), *b(16, 32), *b(32, 64), nn.AdaptiveAvgPool2d(1), nn.Flatten(), nn.Dropout(0.4), nn.Linear(64, k))


def load(path, r, size):
    import numpy as np, torch
    from PIL import Image
    with Image.open(os.path.join(os.path.dirname(os.path.abspath(path)), r["file"])) as im:
        return torch.from_numpy(np.asarray(im.convert("L").resize((size, size)), dtype="float32").copy() / 255)[None]


def turned(x):
    """Small turns and shifts only: no mirror pictures, because left and right can matter."""
    import torch, torch.nn.functional as F
    a = (torch.rand(len(x)) - 0.5) * 0.35; c, s = a.cos(), a.sin(); t = (torch.rand(2, len(x)) - 0.5) * 0.12
    m = torch.stack([torch.stack([c, -s, t[0]], 1), torch.stack([s, c, t[1]], 1)], 1)
    return F.grid_sample(x, F.affine_grid(m, x.shape, align_corners=False), padding_mode="border", align_corners=False)


def train(path, out, size=96, epochs=40):
    import torch
    bad = check(path)
    if bad:
        print("\n".join(bad)); print("not trained: correct the list first"); return 1
    if os.path.exists(os.path.join(out, "result.json")):
        print("a result is already here, and its test part was opened. Use a new folder, and say in the paper how many times you tried."); return 1
    torch.manual_seed(1); data = rows(path); labels = sorted({r["label"] for r in data})
    P = {}
    for s in SPLITS:
        d = [r for r in data if r["split"] == s]
        P[s] = (torch.stack([load(path, r, size) for r in d]), torch.tensor([labels.index(r["label"]) for r in d]))
    m = net(len(labels)); y = P["train"][1]; w = len(y) / (len(labels) * torch.bincount(y, minlength=len(labels)).float())
    opt = torch.optim.AdamW(m.parameters(), 2e-3, weight_decay=1e-3); loss = torch.nn.CrossEntropyLoss(weight=w); best, keep, wait = 1e9, None, 0

    def out_of(x):
        m.eval()
        with torch.no_grad():
            return torch.cat([m(b) for b in x.split(64)])
    for e in range(epochs):
        m.train()
        for i in torch.randperm(len(y)).split(16):
            if len(i) > 1:
                opt.zero_grad(); loss(m(turned(P["train"][0][i])), y[i]).backward(); opt.step()
        v = float(loss(out_of(P["validation"][0]), P["validation"][1]))
        if v < best - 1e-4:
            best, keep, wait = v, {k: t.clone() for k, t in m.state_dict().items()}, 0
        else:
            wait += 1
            if wait >= 8:
                break
    m.load_state_dict(keep); res = {"labels": labels, "size": size, "epochs run": e + 1}
    for s in SPLITS:
        p, t = out_of(P[s][0]).argmax(1), P[s][1]
        res[s] = {"units": {l: len({r["unit"] for r in data if r["split"] == s and r["label"] == l}) for l in labels}, "pictures": len(t), "right": int((p == t).sum()), "recall": {l: round(float((p[t == k] == k).float().mean()), 3) for k, l in enumerate(labels)},
                  "table (rows are the true label)": {l: {n: int(((t == k) & (p == j)).sum()) for j, n in enumerate(labels)} for k, l in enumerate(labels)}}
    c = torch.bincount(P["test"][1], minlength=len(labels)); res["always the commonest label"] = f"{int(c.max())} of {int(c.sum())} right in the test part"
    os.makedirs(out, exist_ok=True); torch.save(m.state_dict(), os.path.join(out, "model.pt")); write(os.path.join(out, "result.json"), json.dumps(res, indent=1, ensure_ascii=False))
    print(json.dumps(res, indent=1, ensure_ascii=False)); return 0


def occlusion(path, out, pic):
    import numpy as np, torch
    from PIL import Image
    info = json.loads(read(os.path.join(out, "result.json"))); size = info["size"]; m = net(len(info["labels"]))
    m.load_state_dict(torch.load(os.path.join(out, "model.pt"), weights_only=True)); m.eval()
    x = load(path, {"file": pic}, size); step, win = max(size // 16, 1), size // 6; heat, seen = torch.zeros(size, size), torch.zeros(size, size)
    with torch.no_grad():
        p = m(x[None]).softmax(1)[0]; k = int(p.argmax())
        for i in range(0, size - win + 1, step):
            for j in range(0, size - win + 1, step):
                z = x.clone(); z[0, i:i + win, j:j + win] = x.mean(); d = float(p[k] - m(z[None]).softmax(1)[0, k])
                heat[i:i + win, j:j + win] += d; seen[i:i + win, j:j + win] += 1
    h = (heat / seen.clamp(min=1)).clamp(min=0); h = (h / h.max() if h.max() > 0 else h).numpy(); g = x[0].numpy() * 0.6
    rgb = np.stack([np.clip(g + h * 0.6, 0, 1), g, np.clip(g - h * 0.2, 0, 1)], 2)
    f = os.path.join(out, "map-" + os.path.splitext(os.path.basename(pic))[0] + ".png")
    Image.fromarray((rgb * 255).astype("uint8")).resize((480, 480)).save(f)
    print(f"{f}: the model says {info['labels'][k]} ({float(p[k]):.2f}). Red marks the parts it used. Is that the right place?")
    return h


def selftest():
    try:
        import numpy as np, torch
        from PIL import Image
    except ImportError as e:
        print(f"image_model selftest skipped: {e.name} is not installed (ask first: pip install torch numpy pillow)")
        return 0
    torch.set_num_threads(2); r = np.random.default_rng(1)
    with tempfile.TemporaryDirectory() as d:
        data = []
        for i in range(120):
            a = r.normal(90, 12, (48, 48)); l = "spot" if i % 2 else "plain"
            if i % 2:
                a[12:24, 12:24] += 110
            Image.fromarray(a.clip(0, 255).astype("uint8")).save(os.path.join(d, f"{i}.png"))
            data.append({"file": f"{i}.png", "unit": f"u{i}", "label": l, "source": "AB"[(i // 2) % 2], "split": "train" if i < 80 else "validation" if i < 100 else "test"})
        p, C = os.path.join(d, "images.csv"), ["file", "unit", "label", "source", "split"]
        save_rows(p, C, data); assert check(p) == [], check(p)
        import io, contextlib
        with contextlib.redirect_stdout(io.StringIO()):
            assert train(p, os.path.join(d, "o"), 48, 15) == 0 and train(p, os.path.join(d, "o"), 48, 1) == 1
            h = occlusion(p, os.path.join(d, "o"), "101.png")
        res = json.loads(read(os.path.join(d, "o", "result.json"))); assert res["test"]["right"] >= 18, res
        assert h[10:26, 10:26].mean() > 2 * h.mean(), "the map must be brightest on the spot"
        b = [dict(x) for x in data]; b[85]["unit"] = "u1"
        for x in b:
            x["source"] = "A" if x["label"] == "spot" else "B"
        one = [dict(x, source="A" if x["label"] == "spot" or x["file"] == "0.png" else "B") for x in data]
        save_rows(p, C, one); assert "learn the source" in " ".join(check(p))
        save_rows(p, C, b); bad = " ".join(check(p)); assert "unit u1" in bad and "shares no source" in bad, bad
    print("image_model selftest ok")
    return 0


def main(argv):
    utf8()
    if "--selftest" in argv:
        return selftest()
    o = {}
    for k in ("--size", "--epochs"):
        if k in argv:
            i = argv.index(k); o[k[2:]] = int(argv[i + 1]); argv = argv[:i] + argv[i + 2:]
    try:
        if len(argv) == 2 and argv[0] == "check":
            bad = check(argv[1]); print("\n".join(bad) if bad else "the picture list is sound"); return 1 if bad else 0
        if len(argv) == 3 and argv[0] == "train":
            return train(argv[1], argv[2], **o)
        if len(argv) == 4 and argv[0] == "map":
            occlusion(argv[1], argv[2], argv[3]); return 0
    except ImportError as e:
        print(f"{e.name} is not installed. Ask the researcher, then: pip install torch numpy pillow"); return 3
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
