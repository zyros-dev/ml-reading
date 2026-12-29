# /// script
# requires-python = ">=3.10"
# dependencies = ["markdown-it-py", "pygments", "pillow"]
# ///
"""Build the pages: uv run builder/x-algorithm/build.py <path to a git checkout of xai-org/x-algorithm>

Writes x-algorithm/index.html. The README text is untouched; diagrams.py holds the redrawn diagrams.
"""
import base64, html, json, os, re, subprocess, sys
from pathlib import Path
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name
from pygments.util import ClassNotFound
import diagrams
from parse import load, md, slug

HERE = Path(__file__).resolve().parent
OUT = HERE.parent.parent / "x-algorithm"
sys.path.insert(0, str(HERE.parent))
from common import group, write
if len(sys.argv) != 2 or not (Path(sys.argv[1]) / "phoenix/README.md").exists():
    raise SystemExit(__doc__)
BOOK = Path(sys.argv[1]).resolve()
git = lambda *a: subprocess.run(["git", "-C", str(BOOK), *a], capture_output=True, text=True, check=True).stdout.strip()
FILES = set(git("ls-tree", "-r", "--name-only", "HEAD").split("\n"))
DIRS = {str(p) for f in FILES for p in Path(f).parents}
GITHUB = "https://github.com/xai-org/x-algorithm"
REF = git("rev-parse", "HEAD")
PATHS = ["README.md", "phoenix/README.md", "phoenix/TRAINING.md", "phoenix/QUICKSTART.md"]
PARTS = [("The whole system", ["README.md"]), ("Phoenix, the machine learning", ["phoenix/"])]
problems = []


def key_of(path):
    return "main" if path == "README.md" else re.sub(r"/README$", "", path.removesuffix(".md")).replace("/", "-").lower()


# Section ids need no rendering, so work them out first: diagrams link to sections too.
def draw(path, n):
    return diagrams.DIAGRAMS[path][n](lambda href: resolve(href, "README.md" if path == "README.md" else path))


by_path, anchors = {p: key_of(p) for p in PATHS}, {}


def resolve(href, path):
    """A link in a README -> a link in these pages, or to the file on GitHub."""
    if re.match(r"^[a-z][a-z0-9+.-]*:", href, re.I):
        return href
    target, _, frag = href.partition("#")
    rel = path if not target else os.path.normpath(os.path.join(os.path.dirname(path), target))
    page = rel if rel in by_path else os.path.join(rel, "README.md")
    if page in by_path:
        if not frag:
            return "#" + first[page]
        if (page, frag) not in anchors:
            problems.append(f"{path}: no heading for {href}")
        return "#" + anchors.get((page, frag), first[page])
    if rel not in FILES and rel not in DIRS:
        problems.append(f"{path}: missing file {href}")
    return f"{GITHUB}/{'tree' if rel in DIRS else 'blob'}/{REF}/{rel}" + (f"#{frag}" if frag else "")


first = {}
for p in PATHS:      # a first pass without drawing, only to learn the headings
    for s in load(BOOK, [p], lambda *a: "")[0]["sections"]:
        anchors[p, s["slug"]] = f"{key_of(p)}/{s['slug']}"
        first.setdefault(p, f"{key_of(p)}/{s['slug']}")
chapters = load(BOOK, PATHS, draw)
for c in chapters:
    for s in c["sections"]:
        s["id"] = f"{key_of(c['path'])}/{s['slug']}"


# ---- rendering
def fence(self, tokens, i, opts, env):
    t = tokens[i]
    lang = (t.info.split() or [""])[0]
    try:
        body = highlight(t.content, get_lexer_by_name(lang, stripnl=False), HtmlFormatter(nowrap=True)) if lang else html.escape(t.content)
    except ClassNotFound:
        body = html.escape(t.content)
    return f'<pre class="wide"><code>{body}</code></pre>\n'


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
md.add_render_rule("diagram", lambda self, tokens, i, opts, env: tokens[i].content)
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


# ---- pages
pages, parts = [], [dict(title=t, chapters=[]) for t, _ in PARTS]
for c in chapters:
    for g in group(c["sections"]):
        for s in g:
            s["page"] = len(pages)
        pages.append("".join(render(s, c["path"]) for s in g))
    part = next(i for i, (_, pre) in enumerate(PARTS) if any(c["path"].startswith(p) for p in pre))
    parts[part]["chapters"].append(dict(
        title=c["sections"][0]["title"], src=f'{GITHUB}/blob/{REF}/{c["path"]}',
        sections=[[s["id"], s["title"], s["level"], s["words"], s["page"], s["count"]] for s in c["sections"]]))

write("x-algorithm", dict(
    key="x-algorithm-reader", title="X's For You algorithm", search="Search the docs",
    intro="X’s own documentation for its For You feed, with the ASCII diagrams redrawn. Each block below is one page, sized by how long it takes to read.",
    about=f'Text from <a href="{GITHUB}" target="_blank">xai-org/x-algorithm</a>, version {git("log", "-1", "--format=%h")} of '
          f'{git("log", "-1", "--format=%cd", "--date=format:%-d %B %Y")}, under the <a href="https://www.apache.org/licenses/LICENSE-2.0" target="_blank">Apache License 2.0</a>. '
          'The text is unchanged; the diagrams were redrawn as SVG. Links to code open on GitHub.'), parts, pages, diagrams.CSS)
for p in problems:
    print("problem:", p)
