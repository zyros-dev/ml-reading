# /// script
# requires-python = ">=3.10"
# dependencies = ["markdown-it-py", "pygments", "pillow"]
# ///
"""Build the reader: uv run build.py <path to an ml-engineering checkout>

Writes ../index.html and ../assets/. extra_breaks.json holds the headings added on top of the author's own.
"""
import base64, hashlib, html, json, os, re, shutil, subprocess, sys
from pathlib import Path
from PIL import Image
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name
from pygments.util import ClassNotFound
from parse import load, md, slug

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
if len(sys.argv) != 2 or not (Path(sys.argv[1]) / "chapters-md.txt").exists():
    raise SystemExit(__doc__)
BOOK = Path(sys.argv[1]).resolve()
GITHUB = "https://github.com/stas00/ml-engineering"
PARTS = [("Start here", ["README.md"]), ("Insights", ["insights/"]), ("Hardware", ["compute/", "storage/", "network/"]),
         ("Orchestration", ["orchestration/"]), ("Training", ["training/"]), ("Inference", ["inference/"]),
         ("Development", ["debug/", "testing/"]), ("Miscellaneous", [""])]
PAGE_WORDS = 2500      # what a page aims for
BREAK_COST = {1: 0, 2: 0, 3: .15, 4: .5, 5: 1, 6: 1}   # how much worse it is to start a page at a deeper heading

chapters = load(BOOK, json.loads((HERE / "extra_breaks.json").read_text()))
problems = []


def key_of(path):
    return re.sub(r"/README$|\.md$", "", path.removesuffix(".md")).replace("/", "-").lower() or "about"


# ---- ids, and every anchor a link in the book may use
anchors, by_path = {}, {}
ANCHOR = re.compile(r'<a id="([^"]+)"></a>')
for c in chapters:
    c["key"] = "about" if c["path"] == "README.md" else key_of(c["path"])
    by_path[c["path"]] = c
    pending = []
    for s in c["sections"]:
        s["id"] = f'{c["key"]}/{s["slug"]}'
        for name in [s["slug"], s["slug"].strip("-"), *pending]:
            anchors.setdefault((c["path"], name), s["id"])
        pending = []
        for i, b in enumerate(s["blocks"]):
            ids = [m for t in b for m in ANCHOR.findall(t.content or "")]
            if ids and i == len(s["blocks"]) - 1:
                pending = ids          # sits just above the next heading, so it names that heading
                s["blocks"] = s["blocks"][:-1]
            else:
                for m in ids:
                    anchors.setdefault((c["path"], m), s["id"])


def resolve(href, path):
    """A link in the book -> a link in the reader, or to GitHub for scripts and other files."""
    if re.match(r"^[a-z][a-z0-9+.-]*:", href, re.I):
        return href
    target, _, frag = href.partition("#")
    rel = path if not target else os.path.normpath(os.path.join(os.path.dirname(path), target))
    if (BOOK / rel).is_dir() and (BOOK / rel / "README.md").exists():
        rel = os.path.normpath(os.path.join(rel, "README.md"))
    if rel in by_path:
        if not frag:
            return "#" + by_path[rel]["sections"][0]["id"]
        hit = anchors.get((rel, frag)) or anchors.get((rel, frag.lower().strip("-")))
        if not hit:
            problems.append(f"{path}: no heading for {href}")
            hit = by_path[rel]["sections"][0]["id"]
        return "#" + hit
    if not (BOOK / rel).exists():
        problems.append(f"{path}: missing file {href}")
    kind = "tree" if (BOOK / rel).is_dir() else "blob"
    return f"{GITHUB}/{kind}/master/{rel}" + (f"#{frag}" if frag else "")


assets = OUT / "assets"
if assets.exists():
    shutil.rmtree(assets)
assets.mkdir()


def image(src, path):
    if re.match(r"^https?:", src):
        problems.append(f"{path}: remote image {src}")
        return src, ""
    f = (BOOK / os.path.dirname(path) / src).resolve()
    if not f.exists():
        problems.append(f"{path}: missing image {src}")
        return src, ""
    name = hashlib.sha1(str(f.relative_to(BOOK)).encode()).hexdigest()[:6] + "-" + f.name
    shutil.copy(f, assets / name)
    if f.suffix == ".svg":
        return "assets/" + name, ""
    w, h = Image.open(f).size
    return "assets/" + name, f' width="{w}" height="{h}"'


# ---- rendering
def fence(self, tokens, i, opts, env):
    t = tokens[i]
    lang = (t.info.split() or [""])[0]
    try:
        body = highlight(t.content, get_lexer_by_name(lang, stripnl=False), HtmlFormatter(nowrap=True)) if lang else html.escape(t.content)
    except ClassNotFound:
        body = html.escape(t.content)
    return f'<pre class="wide"><code>{body}</code></pre>\n'


def img(self, tokens, i, opts, env):
    t = tokens[i]
    src, dims = image(t.attrs["src"], env["path"])
    return f'<img src="{html.escape(src)}" alt="{html.escape(t.content)}"{dims} loading="lazy">'


def link(self, tokens, i, opts, env):
    href = resolve(tokens[i].attrs["href"], env["path"])
    ext = "" if href.startswith("#") else ' target="_blank" rel="noopener"'
    return f'<a href="{html.escape(href)}"{ext}>'


def raw_html(self, tokens, i, opts, env):
    # the book writes placeholders like <jobid> bare in a few places, which a browser would swallow
    t = tokens[i].content
    return t if re.match(r"</?(br|a|img|b|i|sub|sup|details|summary|div|p)\b|<!--", t) else html.escape(t)


md.add_render_rule("html_inline", raw_html)
md.add_render_rule("fence", fence)
md.add_render_rule("code_block", fence)
md.add_render_rule("image", img)
md.add_render_rule("link_open", link)
md.add_render_rule("table_open", lambda *a: '<div class="wide table"><table>\n')
md.add_render_rule("table_close", lambda *a: "</table></div>\n")


def render(s, path):
    env = {"path": path}
    head = md.renderer.renderInline(s["title_tok"].children, md.options, env) if s["title_tok"] else html.escape(s["title"])
    cls = ' class="added" title="Heading added in this edition"' if s["added"] else ""
    body = md.renderer.render([t for b in s["blocks"] for t in b], md.options, env)
    # "at:" keeps the browser from jumping to the heading itself, which would undo the restored position
    return f'<section data-id="{s["id"]}"><h{s["level"]} id="at:{s["id"]}"{cls}>{head}</h{s["level"]}>\n{body}</section>\n'


# ---- group sections into pages, choosing the breaks that come closest to PAGE_WORDS at the shallowest headings
def group(secs):
    n, best = len(secs), [(0, 0)]
    for end in range(1, n + 1):
        options, w = [], 0
        for start in range(end - 1, -1, -1):
            w += secs[start]["words"]
            first = secs[start]
            cost = ((w - PAGE_WORDS) / 1000) ** 2 + (max(0, w - 3000) / 200) ** 2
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


pages, parts = [], [dict(title=t, chapters=[]) for t, _ in PARTS]
for c in chapters:
    for g in group(c["sections"]):
        for s in g:
            s["page"] = len(pages)
        pages.append(dict(html="".join(render(s, c["path"]) for s in g)))
    part = next(i for i, (_, pre) in enumerate(PARTS) if any(c["path"].startswith(p) for p in pre))
    parts[part]["chapters"].append(dict(
        title=c["sections"][0]["title"], src=f'{GITHUB}/blob/master/{c["path"]}',
        sections=[[s["id"], s["title"], s["level"], s["words"], s["page"], s["count"]] for s in c["sections"]]))

git = lambda *a: subprocess.run(["git", "-C", str(BOOK), *a], capture_output=True, text=True).stdout.strip()
data = dict(parts=parts, commit=git("log", "-1", "--format=%h"), date=git("log", "-1", "--format=%cd", "--date=format:%-d %B %Y"))
templates = "".join(f'<template id="p{i}">{p["html"]}</template>\n' for i, p in enumerate(pages))
page = (HERE / "reader.html").read_text()
for name, val in dict(ICON=base64.b64encode((HERE / "favicon.svg").read_bytes()).decode(), CSS=(HERE / "reader.css").read_text(), JS=(HERE / "reader.js").read_text(),
                      DATA=json.dumps(data, ensure_ascii=False).replace("</", "<\\/"), PAGES=templates).items():
    page = page.replace(f"@@{name}@@", val, 1)
(OUT / "index.html").write_text(page)

sizes = [sum(s["words"] for s in g) for c in chapters for g in group(c["sections"])]
print("page words:", sorted(sizes))
nsec = sum(len(c["sections"]) for c in chapters)
print(f"{len(chapters)} chapters, {nsec} sections ({sum(s['added'] for c in chapters for s in c['sections'])} added), "
      f"{len(pages)} pages, {len(list(assets.iterdir()))} images, index.html {(OUT / 'index.html').stat().st_size / 1e6:.1f} MB")
for p in problems:
    print("problem:", p)
