# Rebuilding the reader

When the book is updated, fetch it and rebuild:

    git clone --depth 1 https://github.com/stas00/ml-engineering /tmp/ml-engineering
    uv run build.py /tmp/ml-engineering

This rewrites `../index.html` and `../assets/`. Reading progress lives in the browser and is kept.

- `extra_breaks.json`: headings added to long sections. Each entry is "start of a paragraph": "heading to put above it".
  If the author rewrites that paragraph, the build prints a warning and leaves the heading out.
- `reader.html`, `reader.css`, `reader.js`: the reader itself.
