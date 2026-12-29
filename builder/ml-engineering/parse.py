"""Turn the ml-engineering markdown into a list of chapters, each a flat list of sections."""
import json, re, posixpath
from pathlib import Path
from markdown_it import MarkdownIt

md = MarkdownIt("commonmark", {"html": True}).enable("table").enable("strikethrough")

# chapters-md.txt is the author's own order; Book Building only matters for making the PDF.
SKIP = {"build/README.md"}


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


def load(book, extra_breaks):
    chapters, unused = [], {(f, k) for f, v in extra_breaks.items() for k in v}
    for path in (book / "chapters-md.txt").read_text().split():
        if path in SKIP:
            continue
        text = (book / path).read_text()
        text = re.sub(r"<!-- not-in-ebook-start -->.*?<!-- not-in-ebook-end -->\n?", "", text, flags=re.S)
        secs, seen = [], {}
        adds = extra_breaks.get(path, {})
        for b in blocks(md.parse(text)):
            if b[0].type == "heading_open":
                title = inline_text(b[1])
                s = slug(title)
                seen[s] = seen.get(s, -1) + 1
                if seen[s]:
                    s = f"{s}-{seen[s]}"
                secs.append(dict(title=title, title_tok=b[1], level=int(b[0].tag[1]), slug=s, blocks=[], added=False))
                continue
            if not secs:
                raise SystemExit(f"{path}: content before the first heading")
            line = b[0].map[0] if b[0].map else None
            raw = text.split("\n")[line].strip() if line is not None else ""
            for key, title in adds.items():
                if (path, key) in unused and raw.startswith(key):
                    unused.discard((path, key))
                    base = next(x for x in reversed(secs) if not x["added"])
                    secs.append(dict(title=title, title_tok=None, level=min(base["level"] + 1, 6),
                                     slug="part-" + slug(title), blocks=[], added=True))
            secs[-1]["blocks"].append(b)
        for x in secs:
            x["words"] = words_in([t for b in x["blocks"] for t in b])
            x["count"] = words_in([t for b in x["blocks"] for t in b], skim=1)
        chapters.append(dict(path=path, sections=secs))
    if unused:
        print("WARNING: these added breaks no longer match the book:", *sorted(unused), sep="\n  ")
    return chapters
