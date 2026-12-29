"""Turn the README markdown into a list of chapters, each a flat list of sections."""
import json, re, posixpath
from pathlib import Path
from markdown_it import MarkdownIt

md = MarkdownIt("commonmark", {"html": True}).enable("table").enable("strikethrough")



def slug(text):
    """GitHub's heading slug, as the book's own links use it."""
    return re.sub(r"\s", "-", re.sub(r"[^-_\w\s]", "", text.strip().lower()))


def plain(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).strip()


def inline_text(tok):
    return "".join(c.content for c in tok.children if c.type in ("text", "code_inline")).strip()


def words_in(tokens, skim=0.33):
    """Reading length: prose in full, code and table cells at a third (they get skimmed). skim=1 counts every word."""
    n, table = 0.0, 0
    for t in tokens:
        if t.type == "table_open": table += 1
        elif t.type == "table_close": table -= 1
        elif t.type == "inline":
            n += len(inline_text(t).split()) * (skim if table else 1)
        elif t.type in ("fence", "code_block"):
            n += len(t.content.split()) * skim
    return round(n)


def blocks(tokens):
    """Group a flat token stream into top-level blocks."""
    out, cur, depth = [], [], 0
    for t in tokens:
        cur.append(t)
        depth += t.nesting
        if depth == 0:
            out.append(cur)
            cur = []
    return out


def is_diagram(t):
    return t.type in ("html_block", "fence") and "┌" in t.content


def load(root, paths, draw):
    """draw(path, n) returns the SVG that replaces the nth ASCII diagram of a file."""
    chapters = []
    for path in paths:
        secs, seen, n = [], {}, 0
        for b in blocks(md.parse((root / path).read_text())):
            if b[0].type == "heading_open":
                title = inline_text(b[1])
                s = slug(title)
                seen[s] = seen.get(s, -1) + 1
                if seen[s]:
                    s = f"{s}-{seen[s]}"
                secs.append(dict(title=title, title_tok=b[1], level=int(b[0].tag[1]), slug=s, blocks=[], added=False))
                continue
            for t in b:
                if is_diagram(t):
                    t.type, t.content, t.hidden = "diagram", draw(path, n), False
                    n += 1
            secs[-1]["blocks"].append(b)
        for x in secs:
            toks = [t for b in x["blocks"] for t in b]
            shown = sum(len(plain(re.sub(r"<(title|desc)>.*?</\1>", "", t.content)).split()) for t in toks if t.type == "diagram")
            x["words"] = words_in(toks) + shown
            x["count"] = words_in(toks, skim=1) + shown
        chapters.append(dict(path=path, sections=secs))
    return chapters
