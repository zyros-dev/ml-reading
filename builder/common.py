"""Shared by every book: grouping sections into pages, and writing the reader."""
import base64, json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BREAK_COST = {1: 0, 2: 0, 3: .15, 4: .5, 5: 1, 6: 1}   # how much worse it is to start a page at a deeper heading


def group(secs, target=2500):
    """Choose the page breaks that come closest to the target length at the shallowest headings."""
    n, best = len(secs), [(0, 0)]
    for end in range(1, n + 1):
        options, w = [], 0
        for start in range(end - 1, -1, -1):
            w += secs[start]["words"]
            first = secs[start]
            cost = ((w - target) / 1000) ** 2 + (max(0, w - target - 500) / 200) ** 2
            if start:
                cost += BREAK_COST[first["level"]] + (.7 if first["added"] else 0)
                if secs[start - 1]["words"] < 15:
                    cost += 3      # don't strand a bare heading at the foot of a page
            options.append((best[start][0] + cost, start))
        best.append(min(options))
    out, end = [], n
    while end:
        start = best[end][1]
        out.insert(0, secs[start:end])
        end = start
    return out


def write(folder, meta, parts, pages, css=""):
    """meta: key (names the saved progress, so never change it), title, intro and about (HTML), search (placeholder)."""
    templates = "".join(f'<template id="p{i}">{h}</template>\n' for i, h in enumerate(pages))
    page = (HERE / "reader.html").read_text()
    data = json.dumps(dict(meta, parts=parts), ensure_ascii=False).replace("</", "<\\/")
    for name, val in dict(TITLE=meta["title"], ICON=base64.b64encode((HERE / "favicon.svg").read_bytes()).decode(),
                          CSS=(HERE / "reader.css").read_text() + css, JS=(HERE / "reader.js").read_text(),
                          DATA=data, PAGES=templates).items():
        page = page.replace(f"@@{name}@@", val, 1)
    out = ROOT / folder / "index.html"
    out.write_text(page)
    # what the index page needs to show progress: section ids and lengths
    secs = [s for p in parts for c in p["chapters"] for s in c["sections"]]
    (HERE / folder / "summary.json").write_text(json.dumps(dict(key=meta["key"], pages=len(pages), sections=[[s[0], s[3]] for s in secs])))
    print(f"{folder}: {len(pages)} pages, index.html {out.stat().st_size / 1e6:.1f} MB")
