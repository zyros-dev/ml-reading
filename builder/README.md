# Rebuilding

Each book has a folder here with its own `build.py`, which writes `../<book>/index.html`:

    git clone --depth 1 https://github.com/stas00/ml-engineering /tmp/ml-engineering
    uv run ml-engineering/build.py /tmp/ml-engineering

    git clone --depth 1 https://github.com/xai-org/x-algorithm /tmp/x-algorithm
    uv run x-algorithm/build.py /tmp/x-algorithm

    curl -L https://arxiv.org/html/2502.20497v1 -o /tmp/kuaishou.html
    uv run creator-recsys/build.py /tmp/kuaishou.html

Then rebuild the index with `python3 shelf.py`. Reading progress lives in the browser and is kept.

- `reader.html`, `reader.css`, `reader.js`, `common.py`: the reader, shared by every book. Rebuild all of them after a change.
- `library.json`, `shelf.html`: what the index lists, and how it looks.
- `ml-engineering/extra_breaks.json`: headings added to long sections. Each entry is "start of a paragraph": "heading to put
  above it". If the author rewrites that paragraph, the build prints a warning and leaves the heading out.
- `creator-recsys/*.md`: the two LinkedIn write-ups. `{{name}}` places a drawing from `figures.py`.

To add a book, write a `build.py` that calls `write()` in `common.py`, and add an entry to `library.json`.
