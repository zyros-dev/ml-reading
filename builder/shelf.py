"""Write the index of everything in the library: python3 builder/shelf.py

library.json lists what to show. Lengths come from the summary.json each book's build leaves behind.
"""
import base64, json
from pathlib import Path

HERE = Path(__file__).resolve().parent
groups = json.loads((HERE / "library.json").read_text())
for g in groups:
    g["items"] = [dict(i, **json.loads((HERE / i["folder"] / "summary.json").read_text())) for i in g["items"] if (HERE / i["folder"] / "summary.json").exists()]
page = (HERE / "shelf.html").read_text()
css = (HERE / "reader.css").read_text()
for name, val in dict(ICON=base64.b64encode((HERE / "favicon.svg").read_bytes()).decode(), CSS=css[:css.index("* { box-sizing")],
                      DATA=json.dumps([g for g in groups if g["items"]], ensure_ascii=False).replace("</", "<\\/")).items():
    page = page.replace(f"@@{name}@@", val, 1)
(HERE.parent / "index.html").write_text(page)
