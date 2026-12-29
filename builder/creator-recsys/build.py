# /// script
# requires-python = ">=3.10"
# dependencies = ["markdown-it-py", "beautifulsoup4", "lxml"]
# ///
"""Build the creator papers: uv run builder/creator-recsys/build.py <arXiv HTML of 2502.20497v1>

Get the HTML with: curl -L https://arxiv.org/html/2502.20497v1 -o paper.html
Kuaishou's paper is CC BY 4.0, so its text is carried over word for word. The two LinkedIn pieces are not openly
licensed: feedback-shaping.md and linkedin-post.md are rewrites. figures.py draws every figure.
"""
import html, re, sys
from pathlib import Path
from bs4 import BeautifulSoup, Comment, NavigableString
from markdown_it import MarkdownIt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import figures
from common import group, write
if len(sys.argv) != 2:
    raise SystemExit(__doc__)
soup = BeautifulSoup(Path(sys.argv[1]).read_text(), "lxml")
art = soup.select_one("article.ltx_document")
slug = lambda t: re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")
squash = lambda t: re.sub(r"\s+", " ", t).strip()


def words(node_html):
    """(reading length, every word). Tables and references are skimmed, so they count a third towards reading length."""
    s = BeautifulSoup(node_html, "lxml")
    for t in s("title"): t.decompose()
    for m in s("math"): m.replace_with(" x ")
    n = lambda e: len(e.get_text(" ").split())
    skim = sum(n(e) for e in s.select(".table, .refs"))
    return round(n(s) - skim * .67), n(s)


# ---- the Kuaishou paper
home = {}       # id in the paper -> section id here
refs = {}


def clean(e):
    """The paper's markup -> plain HTML, dropping only presentation. Returns a string."""
    if isinstance(e, Comment): return ""
    if isinstance(e, NavigableString): return html.escape(str(e), quote=False)
    kids = lambda x=e: "".join(clean(c) for c in x.children)
    c, name = e.get("class", []), e.name
    if name == "math":
        for a in e.select("annotation, annotation-xml"): a.decompose()
        for s in e.select("semantics"): s.unwrap()
        for x in [e, *e.find_all(True)]:
            x.attrs = {k: v for k, v in x.attrs.items() if k in ("display", "stretchy", "lspace", "rspace", "accent", "mathvariant", "movablelimits", "columnalign", "rowspacing", "columnspacing", "displaystyle", "fence", "separator", "minsize", "maxsize")}
        return str(e)
    if name == "a":
        href = e.get("href", "")
        if href.startswith("#bib."): return f'<a href="#kuaishou/references" title="{html.escape(refs[href[1:]])}">{kids()}</a>'
        if href.startswith("#"): return f'<a href="#{home[href[1:]]}">{kids()}</a>'
        return f'<a href="{html.escape(href)}" target="_blank" rel="noopener">{kids()}</a>'
    if name == "figure":
        cap = f'<figcaption>{kids(e.figcaption)}</figcaption>'
        if e["id"] in figures.KUAISHOU:
            extra = " <span>Redrawn; values read off the original chart.</span>" if e["id"] in ("S1.F1", "S5.F7", "S5.F9") else ""
            return f'<figure>{figures.KUAISHOU[e["id"]]()}{cap.replace("</figcaption>", extra + "</figcaption>")}</figure>'
        if "ltx_float_algorithm" in c:
            out, inside = "", False
            for l in e.select(".ltx_listingline"):
                tag = l.select_one(".ltx_tag_listingline"); no = tag.get_text(); tag.extract()
                body = kids(l).strip(); ends = squash(l.get_text()).startswith("end for")
                if ends: inside = False
                out += f'<div><i>{no}</i><span{" class=in" if inside else ""}>{body}</span></div>'
                if squash(l.get_text()).startswith("for each"): inside = True
            return f'<figure>{cap}<div class="alg">{out}</div></figure>'
        return f'<figure>{cap}<div class="wide table"><table>{"".join(clean(r) for r in e.table.find_all("tr"))}</table></div></figure>'
    if name == "table":       # an equation
        rows = ""
        for r in e.find_all("tr"):
            cells = ""
            for d in r.find_all("td"):
                k = "no" if "ltx_eqn_eqno" in d["class"] else "pad" if any("pad" in x for x in d["class"]) else ""
                span = f' rowspan="{d["rowspan"]}"' if d.get("rowspan") else ""
                cells += f'<td class="{k}"{span}>{clean(d)}</td>'
            rows += f"<tr>{cells}</tr>"
        return f'<div class="eqn"><table>{rows}</table></div>'
    if name == "tr": return "<tr>" + "".join(f'<{d.name}{"".join(f" {k}={chr(34)}{d[k]}{chr(34)}" for k in ("colspan", "rowspan") if d.get(k))}>{clean(d)}</{d.name}>' for d in e.find_all(["td", "th"])) + "</tr>"
    if name == "li":
        tag = e.find("span", class_="ltx_tag_item", recursive=False)
        if tag: tag.extract()
        return f"<li>{kids()}</li>"
    if name == "span" and "ltx_font_bold" in c: return f"<strong>{kids()}</strong>"
    if name == "span" and "ltx_font_italic" in c: return f"<em>{kids()}</em>"
    if name in ("p", "ul", "ol", "em", "strong", "sup", "sub"): return f"<{name}>{kids()}</{name}>" + ("\n" if name != "em" else "")
    return kids()


def paper():
    secs = []
    add = lambda title, level, sid, body, head=None: secs.append(dict(title=title, head=head or html.escape(title), level=level, id="kuaishou/" + sid, body=body, added=False))
    for li in art.select("li.ltx_bibitem"): refs[li["id"]] = squash(" ".join(b.get_text(" ") for b in li.select(".ltx_bibblock")))
    sids = {}
    for s in art.select("section"):
        t = squash(s.find(re.compile("^h[2-4]$")).get_text())
        sid = "kuaishou/" + slug(t)
        sids[s["id"]] = (t, sid.split("/")[1])
        for x in [s, *s.select("[id]")]: home[x["id"]] = sid      # inner sections overwrite outer ones as we go down
    names = ", ".join(squash(n.get_text()) for n in art.select(".ltx_personname"))
    affil = "; ".join(dict.fromkeys(", ".join(squash(x.get_text()) for x in a.select(".ltx_affiliation_institution, .ltx_affiliation_city, .ltx_affiliation_country")) for a in art.select(".ltx_role_affiliation")))
    title = squash(art.h1.get_text())
    front = (f"<p>{names}<br>{affil}</p>" f'<p>{squash(art.select_one(".ltx_role_booktitle").get_text())}. <a href="https://doi.org/10.1145/3701716.3715215" target="_blank">doi.org/10.1145/3701716.3715215</a></p>'
             '<div class="note">The full text of <a href="https://arxiv.org/abs/2502.20497" target="_blank">arXiv 2502.20497</a>, unchanged, under <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank">CC BY 4.0</a>. The nine figures were redrawn for this edition, and the authors’ email addresses are left out.</div>')
    add(title, 1, "top", front)
    ab = art.select_one(".ltx_abstract")
    kw = art.select_one(".ltx_keywords")
    add("Abstract", 2, "abstract", "".join(clean(p) for p in ab.find_all("p")) + f"<p><strong>Keywords:</strong> {squash(kw.get_text()).removeprefix('Keywords:').strip()}</p>")
    for s in art.select("section"):
        t, sid = sids[s["id"]]
        if s["id"] == "bib":
            body = '<ul class="refs">' + "".join(f'<li><b>{squash(li.select_one(".ltx_tag_bibitem").get_text())}</b> ' + " ".join(clean(b) for b in li.select(".ltx_bibblock")) + "</li>\n" for li in s.select("li.ltx_bibitem")) + "</ul>"
        else:
            body = "".join(clean(c) for c in s.children if c.name not in ("section", "h2", "h3", "h4"))
        h = s.find(re.compile("^h[2-4]$"))
        add(t, int(h.name[1]), sid, body.strip(), clean(h))
    return title, secs


# ---- the rewrites
md = MarkdownIt("commonmark", {"html": True}).enable("table")


def rewrite(name):
    secs, toks = [], md.parse((HERE / f"{name}.md").read_text())
    heads = [i for i, t in enumerate(toks) if t.type == "heading_open"]
    for a, b in zip(heads, heads[1:] + [len(toks)]):
        t = toks[a + 1].content
        body = md.renderer.render(toks[a + 3:b], md.options, {})
        body = body.replace("<table>", '<div class="wide table"><table>').replace("</table>", "</table></div>")
        body = re.sub(r"<p>\{\{(\w+)\}\}</p>", lambda m: f"<figure>{getattr(figures, m[1])()}</figure>", body)
        level = int(toks[a].tag[1])
        secs.append(dict(title=t, head=html.escape(t), level=level, id=f"{name}/{'top' if level == 1 else slug(t)}", body=body, added=False))
    return secs[0]["title"], secs


chapters = [("Kuaishou", *paper()), ("LinkedIn", *rewrite("feedback-shaping")), ("LinkedIn", *rewrite("linkedin-post"))]
pages, parts = [], []
for part, title, secs in chapters:
    for s in secs: s["words"], s["count"] = words(s["body"])
    for g in group(secs, 2000):
        for s in g: s["page"] = len(pages)
        pages.append("".join(f'<section data-id="{s["id"]}"><h{s["level"]} id="at:{s["id"]}">{s["head"]}</h{s["level"]}>\n{s["body"]}</section>\n' for s in g))
        print(f'  page {len(pages)}: {sum(s["count"] for s in g)} words, from "{g[0]["title"]}"')
    if not parts or parts[-1]["title"] != part: parts.append(dict(title=part, chapters=[]))
    parts[-1]["chapters"].append(dict(title=title, sections=[[s[k] for k in ("id", "title", "level", "words", "page", "count")] for s in secs]))
write("creator-recsys", dict(
    key="creator-recsys-reader", title="Recommending for creators", search="Search the papers",
    intro="Three accounts of ranking a feed for the person who posted as well as the person scrolling. Each block below is one page of about 2,000 words.",
    about='Kuaishou’s paper is reproduced in full from <a href="https://arxiv.org/abs/2502.20497" target="_blank">arXiv</a> under <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank">CC BY 4.0</a>, with its figures redrawn. '
          'The two LinkedIn pieces are not openly licensed, so they are rewritten here with new drawings and link to the originals.'), parts, pages, figures.CSS)
