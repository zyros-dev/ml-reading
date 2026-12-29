"""The figures, redrawn as SVG. Labels allow *italic*, **bold**, _{sub}, ^{sup} and line breaks."""
import html, math, re

CSS = """
/* figures */
figure { margin: 0 0 1.6em; }
figcaption { font: .8em/1.45 var(--sans); color: var(--muted); margin-top: .5em; }
figcaption b { color: var(--ink); font-weight: 600; }
.dia { overflow-x: auto; }
.dia svg { display: block; width: 100%; min-width: 600px; height: auto; font-family: var(--sans); }
.dia text { fill: var(--ink); white-space: pre; } .dia .mut { fill: var(--muted); }
.dia .bx { fill: var(--paper); stroke: var(--todo); } .dia .user { fill: color-mix(in srgb, var(--c1) 22%, var(--paper)); stroke: var(--c1); }
.dia .item { fill: color-mix(in srgb, var(--c2) 22%, var(--paper)); stroke: var(--c2); } .dia .band { fill: var(--code); stroke: none; }
.dia .end { fill: var(--pick); stroke: none; } .dia .ghost { fill: none; stroke: var(--muted); stroke-dasharray: 4 4; }
.dia .ar { stroke: var(--muted); stroke-width: 1.5; fill: none; stroke-linecap: round; stroke-linejoin: round; } .dia .dash { stroke-dasharray: 5 5; }
.dia .ar.u { stroke: var(--c1); } .dia .ar.i { stroke: var(--c2); }
.dia .grid { stroke: var(--line); stroke-width: 1; } .dia .axis { stroke: var(--muted); stroke-width: 1; }
.dia .l1 { stroke: var(--c1); stroke-width: 2; fill: none; } .dia .f1 { fill: var(--c1); } .dia .f2 { fill: var(--c2); } .dia .l2 { stroke: var(--c2); stroke-width: 2; fill: none; }
.dia .pt { stroke: var(--paper); stroke-width: 2; } .dia .hit { fill: transparent; } .dia g.p:hover .pt { stroke: var(--ink); } .dia g.p:hover rect { opacity: .8; }
:root { --c1: #257de0; --c2: #f47230; } :root[data-theme=dark] { --c1: #338ced; --c2: #e76624; }
/* maths, equations, algorithm */
math { font-size: 1.04em; }
.eqn { overflow-x: auto; margin: 0 0 1.05em; }
.eqn table { font: inherit; margin: 0 auto; width: 100%; } .eqn td { border: 0; max-width: none; padding: 4px 3px; vertical-align: middle; white-space: nowrap; }
.eqn td.no { width: 2.6em; color: var(--muted); font: .82em var(--sans); } .eqn td.pad { width: 50%; }
.alg { background: var(--code); border-radius: 6px; padding: 14px 16px; font-size: .88em; }
.alg div { display: grid; grid-template-columns: 2.2em 1fr; min-height: 1.6em; } .alg i { font: 13px/1.9 var(--sans); color: var(--muted); }
.alg .in { padding-left: 1.6em; }
.refs { padding: 0; list-style: none; font-size: .86em; } .refs b { font-weight: 600; }
.note { font: .84em/1.5 var(--sans); background: var(--side); border-radius: 6px; padding: 12px 16px; margin: 0 0 1.6em; }
.table caption { text-align: left; }
"""


def rich(s):
    out, i = "", 0
    for m in re.finditer(r"\*\*(.+?)\*\*|\*(.+?)\*|_\{(.+?)\}|\^\{(.+?)\}", s):
        out += html.escape(s[i:m.start()])
        if m[1]: out += f'<tspan font-weight="600">{html.escape(m[1])}</tspan>'
        elif m[2]: out += f'<tspan font-style="italic">{html.escape(m[2])}</tspan>'
        else:
            d = "4" if m[3] else "-6"
            out += f'<tspan dy="{d}" font-size="72%">{html.escape(m[3] or m[4])}</tspan><tspan dy="{-int(d)}">\u200b</tspan>'
        i = m.end()
    return out + html.escape(s[i:])


class Fig:
    def __init__(self, title, w=760): self.o, self.title, self.w = [], title, w
    def add(self, s): self.o.append(s)

    def t(self, x, y, s, size=14, a="middle", cls="", weight=400):
        """Text with its first baseline at y."""
        for i, l in enumerate(s.split("\n")):
            self.add(f'<text class="{cls}" x="{x:.1f}" y="{y + i * size * 1.35:.1f}" font-size="{size}" text-anchor="{a}" font-weight="{weight}">{rich(l)}</text>')

    def mid(self, x, y, s, size=14, **k):
        n = s.count("\n")
        self.t(x, y + size * .35 - n * size * 1.35 / 2, s, size, **k)

    def box(self, x, y, w, h, s="", cls="bx", r=8, size=14, **k):
        self.add(f'<rect class="{cls}" x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}"/>')
        if s: self.mid(x + w / 2, y + h / 2, s, size, **k)

    def store(self, x, y, w, h, s, cls="end", size=14):
        e = 8
        self.add(f'<path class="{cls}" d="M{x} {y+e}a{w/2} {e} 0 0 1 {w} 0v{h-2*e}a{w/2} {e} 0 0 1 {-w} 0z"/><path class="ar" style="stroke-width:1" d="M{x} {y+e}a{w/2} {e} 0 0 0 {w} 0"/>')
        self.mid(x + w / 2, y + h / 2 + e / 2, s, size)

    def ar(self, *pts, cls="", head=True):
        d = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
        self.add(f'<path class="ar {cls}" d="{d}"/>')
        if head:
            (x1, y1), (x2, y2) = pts[-2:]
            a = math.atan2(y2 - y1, x2 - x1)
            p = [(x2 - 8 * math.cos(a + s), y2 - 8 * math.sin(a + s)) for s in (.5, -.5)]
            self.add(f'<path class="ar {cls.replace("dash", "")}" d="M{p[0][0]:.1f} {p[0][1]:.1f}L{x2:.1f} {y2:.1f}L{p[1][0]:.1f} {p[1][1]:.1f}"/>')

    def dot(self, x, y, r, cls): self.add(f'<circle class="{cls}" cx="{x:.1f}" cy="{y:.1f}" r="{r}"/>')

    def vec(self, x, y, n=3, cls="f1", r=5):
        """An embedding drawn as a column of dots."""
        self.box(x - 11, y - n * 9 - 2, 22, n * 18 + 4, r=11)
        for i in range(n): self.dot(x, y + (i - (n - 1) / 2) * 17, r, cls)

    def plot(self, x, y, w, h, xs, ys, xl, yl, xt, yt, xf=str, yf=str):
        sx = lambda v: x + (v - xs[0]) / (xs[1] - xs[0]) * w
        sy = lambda v: y + h - (v - ys[0]) / (ys[1] - ys[0]) * h
        for v in yt:
            self.add(f'<line class="grid" x1="{x}" x2="{x+w}" y1="{sy(v):.1f}" y2="{sy(v):.1f}"/>'); self.t(x - 8, sy(v) + 4.5, yf(v), 12.5, "end", "mut")
        self.add(f'<line class="axis" x1="{x}" x2="{x+w}" y1="{sy(max(ys[0], min(0, ys[1]))):.1f}" y2="{sy(max(ys[0], min(0, ys[1]))):.1f}"/>')
        for v in xt: self.t(sx(v), y + h + 18, xf(v), 12.5, "middle", "mut")
        self.t(x + w / 2, y + h + 38, xl, 13)
        self.t(x - 34, y - 14, yl, 13, "start")
        return sx, sy

    def series(self, sx, sy, pts, tip, cls="1", r=4):
        self.add(f'<path class="l{cls}" d="M' + "L".join(f"{sx(a):.1f} {sy(b):.1f}" for a, b in pts) + '"/>')
        for a, b in pts:
            self.add(f'<g class="p"><title>{html.escape(tip(a, b))}</title><circle class="hit" cx="{sx(a):.1f}" cy="{sy(b):.1f}" r="11"/><circle class="pt f{cls}" cx="{sx(a):.1f}" cy="{sy(b):.1f}" r="{r}"/></g>')

    def bar(self, x, y0, w, h, cls, tip):
        r = min(4, h)
        self.add(f'<g class="p"><title>{html.escape(tip)}</title><path class="f{cls}" d="M{x:.1f} {y0:.1f}v{-(h-r):.1f}q0 {-r} {r} {-r}h{w-2*r:.1f}q{r} 0 {r} {r}v{h-r:.1f}z"/></g>')

    def svg(self, h):
        return (f'<div class="dia"><svg viewBox="0 0 {self.w} {h}" role="img" aria-label="{html.escape(self.title)}">{"".join(self.o)}</svg></div>')


# ---- Kuaishou
def impact():
    f = Fig("Three line charts. The chance of posting again climbs steeply with the first exposures, likes and comments, then levels off at about 0.93, 0.95 and 0.9.")
    data = [("exposure count", 3000, [0, 1000, 2000, 3000], .93, [(0, 0), (15, .25), (30, .33), (50, .45), (100, .65), (200, .68), (300, .79), (500, .85), (1000, .9), (1500, .925), (2000, .92), (2500, .94), (3000, .93)]),
            ("like count", 300, [0, 100, 200, 300], .95, [(0, 0), (1, .1), (3, .2), (5, .3), (9, .4), (15, .5), (30, .65), (50, .81), (100, .92), (150, .935), (200, .94), (250, .937), (300, .95)]),
            ("comment count", 70, [0, 20, 40, 60], .9, [(0, 0), (1, .1), (2, .2), (3, .3), (5, .4), (7, .5), (10, .75), (20, .89), (30, .9), (40, .91), (50, .87), (60, .89), (70, .875)])]
    for k, (name, mx, xt, top, pts) in enumerate(data):
        x = 40 + k * 254
        sx, sy = f.plot(x, 34, 196, 200, (0, mx), (0, 1), name, "probability", xt, [0, .2, .4, .6, .8, 1], lambda v: f"{v:,}")
        f.add(f'<line class="ar dash" x1="{x}" x2="{x+196}" y1="{sy(top):.1f}" y2="{sy(top):.1f}"/>')
        f.t(x + 196, sy(top) - 9, f"*y* = {top}", 12.5, "end")
        f.series(sx, sy, pts, lambda a, b, n=name: f"{n} {a:,}: probability about {b}")
    return f.svg(282)


def dualrec():
    f = Fig("The DualRec framework in three parts: ordinary user-side recommendation, its creator-side mirror, and the complete system joined by an available user store and a result cache.")
    def retr(x, y, first=None):
        n = 4 if first else 3
        f.box(x - n * 19 - 6, y, n * 38 + 12, 36)
        for i in range(n): f.box(x - n * 19 + i * 38 + 2, y + 6, 34, 24, "", "user" if first and i == 0 else "end", 5)
    for ox, head, src, out, end, cap, c in [(0, "User Request\n*u* ∈ 𝒰", "Item\nSet 𝒞", "𝒞_{*u*}".replace("*", ""), "Recommending 𝒞_{u} to User *u*", "(a) User-Side Recommendation", "item"),
                                   (380, "Item *i* ∈ 𝒞", "User\nSet 𝒰", "𝒰_{i}", "Dispatch Item *i* to users in 𝒰_{i}", "(b) Basic DualRec System", "user")]:
        cx = ox + 200
        f.box(cx - 70, 6, 140, 46, head); f.ar((cx, 52), (cx, 146)); f.store(ox + 24, 68, 84, 60, src, c); f.ar((ox + 108, 100), (cx - 3, 100))
        f.t(cx + 14, 95, "Multiple\nRetrievals", 13, "start"); retr(cx, 148); f.ar((cx, 184), (cx, 212)); f.box(cx - 70, 214, 140, 36, "Ranking")
        f.ar((cx, 250), (cx, 296)); f.t(cx + 14, 278, out, 15, "start"); f.t(cx, 316, end); f.t(cx, 344, cap, 14, weight=600)
    y = 378
    for x, w, h, s in [(0, 216, 440, "Creator-Side\nRecommendation"), (246, 218, 226, "User Availability\nCalculation"), (514, 246, 440, "User-Side\nRecommendation")]:
        f.box(x, y, w, h, "", "band", 10); f.t(x + w / 2, y + 24, s, 14, weight=600)
    a, b, c, t = 108, 355, 642, y + 62
    f.box(a - 70, t, 140, 46, "Item *i* ∈ 𝒞"); f.box(b - 80, t, 160, 46, "User Activity\nPrediction"); f.box(c - 70, t, 140, 46, "User Request\n*u* ∈ 𝒰")
    f.ar((c - 70, t + 23), (b + 82, t + 23), cls="dash"); f.ar((b, t + 46), (b, t + 78), cls="dash"); f.t(b + 12, t + 67, "K̂_{u}", 14, "start")
    f.store(b - 70, t + 80, 140, 62, "Available\nUser Store", "user"); f.ar((b - 70, t + 114), (a + 3, t + 114)); f.t(b - 122, t + 105, "𝒰̃", 15)
    f.ar((a, t + 46), (a, t + 166)); f.t(a - 12, t + 118, "Retrieval", 13, "end"); retr(a, t + 168); f.ar((a, t + 204), (a, t + 232)); f.box(a - 70, t + 234, 140, 36, "Ranking")
    f.store(b - 110, t + 292, 220, 72, "Result Cache\n*u* → 𝒟_{u} = {*i* : *u* ∈ 𝒰_{i}}", "user")
    f.ar((a, t + 270), (a, t + 330), (b - 112, t + 330)); f.t(a + 12, t + 312, "𝒰_{i}", 15, "start")
    f.ar((b, t + 292), (b, t + 144), cls="dash"); f.t(b + 12, t + 224, "|𝒟_{u}| < *Q*", 14, "start")
    f.ar((c, t + 46), (c, t + 166)); retr(c + 6, t + 168, True); f.ar((b + 110, t + 330), (490, t + 330), (490, t + 186), (c - 80, t + 186))
    f.ar((c, t + 204), (c, t + 232)); f.box(c - 70, t + 234, 140, 36, "", "bx"); f.box(c - 70, t + 234, 30, 36, "", "user"); f.mid(c + 12, t + 252, "Ranking"); f.ar((c - 55, t + 204), (c - 55, t + 232), cls="u")
    f.ar((c, t + 270), (c, t + 316)); f.t(c + 12, t + 298, "𝒞_{u}", 15, "start"); f.t(c, t + 338, "Recommending 𝒞_{u}\nto User *u*")
    f.t(380, y + 466, "(c) Complete DualRec System", 14, weight=600)
    return f.svg(y + 478)


def similarity():
    f = Fig("Four similarity-based retrievals. u2u2i and i2u2u call the same user similarity service; u2i2i and i2i2u call the same item similarity service.")
    U, I = "user", "item"
    P = [(120, 0, "User *u* ∈ 𝒰", "Similar Users\n*S*^{U}(*u*)", "Historical Interacted Items\n⋃_{u′∈Sᵁ(u)} *H*^{U}(*u*′)", "(a) *u2u2i*", 0, U),
         (640, 0, "User *u* ∈ 𝒰", "Historical Interacted Items\n*H*^{U}(*u*)", "Similar Items\n⋃_{i∈Hᵁ(u)} *S*^{I}(*i*)", "(b) *u2i2i*", 1, I),
         (120, 262, "Item *i* ∈ 𝒞", "Similar Items\n*S*^{I}(*i*)", "Historical Interacted Users\n⋃_{i′∈Sᴵ(i)} *H*^{I}(*i*′)", "(c) *i2i2u*", 0, I),
         (640, 262, "Item *i* ∈ 𝒞", "Historical Interacted Users\n*H*^{I}(*i*)", "Similar Users\n⋃_{u∈Hᴵ(i)} *S*^{U}(*u*)", "(d) *i2u2u*", 1, U)]
    f.box(296, 78, 168, 60, "User Similarity\nService", U, 30, weight=600); f.box(296, 340, 168, 60, "Item Similarity\nService", I, 30, weight=600)
    for x, y, a, b, c, cap, at, kind in P:
        f.box(x - 60, y + 4, 120, 32, a); f.ar((x, y + 36), (x, y + 58)); f.box(x - 112, y + 60, 224, 56, b, kind if at == 0 else "bx"); f.ar((x, y + 116), (x, y + 138))
        f.box(x - 112, y + 140, 224, 62, c, kind if at == 1 else "bx"); f.t(x, y + 226, cap, 14)
        yy = y + (88 if at == 0 else 171); side = 1 if x < 380 else -1
        tx, ty = (380 - side * 84, 108) if kind == U else (380 - side * 84, 370)
        if abs(yy - ty) > 100: tx, ty = 380 - side * 40, 140 if kind == U else 338
        f.ar((x + side * 112, yy), (tx - (2 * side if abs(yy - ty) < 100 else 0), ty), cls="u" if kind == U else "i")
    return f.svg(496)


def two_tower():
    f = Fig("Two-tower retrieval. Training is shared. User-side inference searches an index of items; creator-side inference searches an index of users.")
    f.dot(150, 34, 7, "f1"); f.t(164, 39, "logit", 13, "start", "mut")
    for x, s, c in [(76, "User *u*", "f1"), (224, "Item *i*", "f2")]:
        f.ar((x, 88), (150 + (x - 150) * .1, 44)); f.box(x - 40, 90, 80, 24, r=12)
        for i in range(3): f.dot(x + (i - 1) * 22, 102, 5, c)
        for i in range(4):
            for j in range(3): f.ar((x + (i - 1.5) * 20, 144), (x + (j - 1) * 22, 110), head=False)
        for i in range(4): f.dot(x + (i - 1.5) * 20, 148, 5, "bx")
        f.ar((x, 184), (x, 158)); f.box(x - 44, 186, 88, 30, "Concat")
        for d in (-18, 18):
            f.ar((x + d, 240), (x + d, 219))
            for k in range(4): f.box(x + d - 7, 242 + k * 14, 14, 14, "", "end" if k % 2 == 0 else "bx", 0)
        f.t(x, 322, s)
    f.t(150, 354, "(a) Training", 14, weight=600)
    for y, q, qc, store, ix, top, cap, ic in [(0, "User *u*", "f1", "Item\nSet 𝒞", "Item\nANN Index", "Top items", "(b) User-Side Inference", "item"), (196, "Item *i*", "f2", "User\nSet 𝒰", "User\nANN Index", "Top users", "(c) Creator-Side Inference", "user")]:
        f.t(320, y + 30, f"**Online:**\n{'User' if y == 0 else 'Item'} Request", 13.5, "start"); f.t(320, y + 104, "**Offline:**\nBuild Index", 13.5, "start")
        f.t(472, y + 42, q); f.ar((502, y + 37), (536, y + 37)); f.vec(550, y + 37, cls=qc); f.ar((562, y + 37), (640, y + 37), (640, y + 80))
        f.store(436, y + 84, 72, 56, store, ic); f.ar((508, y + 113), (536, y + 113)); f.vec(550, y + 113, cls="f2" if ic == "item" else "f1"); f.ar((562, y + 113), (606, y + 113))
        f.store(608, y + 82, 130, 60, ix, ic); f.ar((704, y + 82), (704, y + 36)); f.t(704, y + 26, top); f.t(560, y + 170, cap, 14, weight=600)
    f.ar((284, 150), (308, 100), cls="u"); f.ar((284, 200), (308, 250), cls="u")
    return f.svg(378)


def prediction():
    f = Fig("The prediction model. The same model is trained twice on each sample, once with the item ID and once with it dropped, and the two losses are added.")
    cells = lambda x, y, n, dash=False: [f.box(x + i * 24, y, 24, 24, "", "ghost" if dash else "end" if i % 2 == 0 else "bx", 0) for i in range(n)]
    f.dot(380, 24, 13, "bx"); f.ar((371, 24), (389, 24), head=False); f.ar((380, 15), (380, 33), head=False)
    for x, loss, emb, a, ax in [(190, "Loss", "Top\nEmbedding", "end", 268), (570, "Augmented Loss", "Augmented Top\nEmbedding", "start", 492)]:
        s = 1 if x < 380 else -1
        f.ar((x + s * 10, 92), (380 - s * 15, 31)); f.t(ax, 52, loss, 14, a); f.dot(x, 98, 11, "f1"); f.ar((x, 146), (x, 113)); cells(x - 48, 148, 4)
        f.t(x - 60 if x < 380 else x + 60, 158, emb, 14, "end" if x < 380 else "start"); f.ar((x, 206), (x, 175))
        f.add(f'<path class="bx" d="M{x-44} 208h88l26 76h-140z"/>'); f.mid(x, 248, "Model")
    f.ar((254, 246), (506, 246), cls="dash", head=False); f.t(380, 238, "Share")
    f.t(380, 130, "Label"); f.ar((354, 124), (205, 102), cls="dash"); f.ar((406, 124), (555, 102), cls="dash")
    cells(40, 344, 4); f.t(88, 392, "Item Id"); f.ar((104, 338), (150, 290))
    f.box(182, 324, 396, 96, "", "ghost", 12); cells(214, 344, 2); f.t(238, 392, "Similar\nItems"); cells(330, 344, 2); f.t(354, 385, "Historical\nInteracted Users", 13)
    f.box(456, 344, 84, 24, r=12); f.dot(480, 356, 7, "bx"); f.dot(516, 356, 7, "bx"); f.t(498, 385, "Other\nFeatures", 13)
    f.ar((300, 322), (228, 290)); f.ar((460, 322), (532, 290)); cells(624, 344, 4, True); f.t(672, 392, "Drop\nItem Id", weight=600); f.ar((656, 338), (610, 290))
    return f.svg(424)


def codiverted():
    f = Fig("User-diverted experiment: both user groups draw on both creator pools. Co-diverted experiment: each user group sees only its own creators.")
    f.t(180, 20, "User diverted experiment", 14, weight=600); f.t(580, 20, "User-Creator co-diverted experiment", 14, weight=600)
    for x, s, c in [(20, "User base", "bx"), (210, "User exp", "item"), (420, "User base", "bx"), (610, "User exp", "item")]: f.box(x, 40, 130, 48, s, c)
    for x, s, c in [(20, "Creator pool-1", "bx"), (210, "Creator pool-2", "bx"), (420, "Creator base", "bx"), (610, "Creator exp", "item")]: f.box(x, 170, 130, 48, s, c)
    f.ar((80, 88), (80, 168)); f.ar((90, 88), (262, 168)); f.ar((285, 88), (285, 168), cls="i"); f.ar((270, 88), (98, 168), cls="i")
    f.ar((485, 88), (485, 168)); f.ar((675, 88), (675, 168), cls="i"); f.t(684, 133, "treatment", 13, "start")
    f.ar((380, 10), (380, 250), head=False); f.ar((580, 40), (580, 218), cls="dash", head=False); f.t(180, 246, "(a)"); f.t(580, 246, "(b)")
    return f.svg(258)


def dac():
    f = Fig("Line chart of the gain in daily active creators over about three weeks, starting near zero and reaching about 2.9%.")
    v = [-.2, -.3, 0, -.8, .1, .4, .25, .2, .5, .3, 1.4, 1.3, 1.7, .7, .5, .6, 1.5, 2.3, 2.1, 2.0, 2.7, 2.9, 2.8]
    sx, sy = f.plot(60, 34, 680, 230, (-.5, 22.5), (-1, 3), "Date", "DAC Gain(%)", [0, 5, 10, 15, 20], [-1, 0, 1, 2, 3], yf=lambda v: f"{v:.2f}%".replace("-", "−"))
    f.series(sx, sy, list(enumerate(v)), lambda a, b: f"Day {a}: about {b:+.1f}%", r=4.5); f.t(sx(21), sy(2.9) - 14, "+2.9%", 13, weight=600)
    return f.svg(312)


def coverage():
    f = Fig("Bar chart of new item coverage: user-side two-tower 13.6%, creator-side two-tower 41.7%, creator-side two-tower with UAC 82.3%.")
    sx, sy = f.plot(60, 34, 680, 210, (0, 3), (0, 100), "", "new item coverage", [], [0, 20, 40, 60, 80, 100], yf=lambda v: f"{v}%")
    for i, (s, v) in enumerate([("User-Side Two-Tower", 13.6), ("Creator-Side Two-Tower", 41.7), ("Creator-Side Two-Tower with UAC", 82.3)]):
        f.bar(sx(i + .5) - 45, sy(0), 90, sy(0) - sy(v), "1", f"{s}: {v}%"); f.t(sx(i + .5), sy(v) - 8, f"{v}%", 14, weight=600); f.t(sx(i + .5), sy(0) + 20, s, 13)
    return f.svg(274)


def matching():
    f = Fig("Grouped bars of users by how many items they were matched with. Without the store most users get none; with it most get between 1 and 50.")
    sx, sy = f.plot(60, 64, 680, 220, (0, 3), (0, 3), "Size of User Matching Set", "#Users (millions)", [], [0, 1, 2, 3], yf=lambda v: str(v * 10))
    f.box(330, 8, 12, 12, "", "f1", 2); f.t(348, 19, "without user availability store", 13, "start"); f.box(550, 8, 12, 12, "", "f2", 2); f.t(568, 19, "with user availability store", 13, "start")
    for i, (s, a, b) in enumerate([("0", 2.57, .77), ("1-50", .28, 2.01), (">50", .11, .07)]):
        for x, v, c, n in [(-62, a, "1", "without"), (2, b, "2", "with")]:
            f.bar(sx(i + .5) + x, sy(0), 60, sy(0) - sy(v), c, f"{s} items, {n} the store: about {v*10:.1f} million users"); f.t(sx(i + .5) + x + 30, sy(v) - 7, f"{v*10:.1f}", 13)
        f.t(sx(i + .5), sy(0) + 18, s, 13)
    return f.svg(332)


# ---- LinkedIn, new drawings for the rewritten pages
def loop():
    f = Fig("The feedback loop: a creator posts, the feed shows it, viewers react, the creator is notified and is more likely to post again.")
    B = [(20, "Creator posts"), (210, "Feed ranks it\nfor each viewer"), (400, "Viewers like,\ncomment, share"), (590, "Creator is\nnotified")]
    for i, (x, s) in enumerate(B):
        f.box(x, 14, 150, 56, s, "item" if i in (0, 3) else "user")
        if i < 3: f.ar((x + 150, 42), (x + 188, 42))
    f.ar((665, 70), (665, 112), (95, 112), (95, 72), cls="i"); f.t(380, 104, "more likely to post again", 13.5)
    f.ar((285, 166), (285, 72)); f.t(285, 184, "The one place LinkedIn can steer the loop", 13.5)
    return f.svg(196)


def curve():
    f = Fig("Sketch of the method. The chance of posting rises with feedback but flattens, so the gain from one more reaction is large at the start and small later.")
    for ox, t in [(40, "1. Chance of posting next week"), (420, "2. Gain from one more reaction")]:
        f.t(ox, 20, t, 14, "start", weight=600); f.add(f'<path class="axis" fill="none" d="M{ox} 40V230H{ox+300}"/>'); f.t(ox + 150, 252, "feedback received", 13, cls="mut")
    P = lambda a: 1 - math.exp(-a / 60)
    xy = lambda a: (40 + a, 222 - 165 * P(a))
    f.add('<path class="l1" d="M' + "L".join("%.1f %.1f" % xy(a) for a in range(0, 296, 5)) + '"/>')
    for a, s in [(15, "big step"), (200, "small step")]:
        (x1, y1), (x2, y2) = xy(a), xy(a + 35)
        f.ar((x1, y1), (x2, y1), (x2, y2), cls="i", head=False); f.t(x2 + 8, (y1 + y2) / 2 + 5 if a < 100 else y1 + 18, s, 13, "start" if a < 100 else "middle")
    f.add('<path class="l2" d="M' + "L".join(f"{420+a:.1f} {222-165*math.exp(-a/60):.1f}" for a in range(0, 296, 5)) + '"/>')
    f.t(520, 120, "fitted curve:\n*e*^{ τ·feedback + b}", 14, "start"); f.ar((345, 130), (405, 130)); f.t(375, 120, "slope", 13)
    f.t(380, 282, "Sketch of the shape, not measured data.", 12.5, cls="mut")
    return f.svg(290)


def score():
    f = Fig("The feed score is a weighted sum of value to the viewer and value to the creator. Creator value is the chance the viewer reacts times how much that creator needs the reaction.")
    f.box(20, 60, 130, 60, "Feed score", "end", weight=600); f.mid(172, 90, "=", 20); f.box(194, 60, 170, 60, "*α* × value to\nthe viewer", "user"); f.mid(386, 90, "+", 20)
    f.box(408, 14, 336, 152, "", "band"); f.t(576, 38, "(1 − *α*) × value to the creator", 14, weight=600)
    f.box(424, 58, 140, 64, "chance this viewer\nreacts", "user"); f.mid(577, 90, "×", 18); f.box(590, 58, 140, 64, "creator’s feedback\nsensitivity", "item"); f.t(576, 148, "low for people who already get plenty", 13, cls="mut")
    return f.svg(174)


def star(f, x, y, r, d, ego, alt):
    for k in range(6):
        a = math.radians(60 * k + 30); f.ar((x, y), (x + d * math.cos(a), y + d * math.sin(a)), head=False)
    for k in range(6):
        a = math.radians(60 * k + 30); f.dot(x + d * math.cos(a), y + d * math.sin(a), r, alt)
    f.dot(x, y, r + 3, ego)


def ego():
    f = Fig("Ego clusters. In treatment clusters the connections get the new feed ranking, in control clusters they get the old one, and only the member in the middle is measured.")
    for x, t, s, c in [(190, "Control cluster", "Connections see the old ranking", "bx"), (570, "Treatment cluster", "Connections see the new ranking", "f1")]:
        f.t(x, 20, t, 14, weight=600); star(f, x, 122, 15, 74, "f2", c); f.t(x, 236, s, 13.5)
    f.ar((300, 122), (214, 122), cls="i"); f.ar((460, 122), (546, 122), cls="i"); f.t(380, 112, "Compare only\nthese two members", 13.5)
    return f.svg(248)


def system():
    f = Fig("System architecture. A daily offline pipeline turns tracking data into per-creator utilities, which are pushed to an online store and combined with viewer utilities when the feed is ranked.")
    f.box(0, 0, 370, 300, "", "band", 10); f.box(390, 0, 370, 300, "", "band", 10); f.t(18, 26, "Offline, every day (HDFS and Spark)", 14, "start", weight=600); f.t(408, 26, "Online, every feed load", 14, "start", weight=600)
    f.box(18, 46, 150, 48, "Tracking data"); f.ar((168, 70), (200, 70)); f.box(202, 46, 150, 48, "Generate features"); f.ar((250, 94), (250, 200))
    f.ar((230, 94), (230, 145), (170, 145)); f.box(18, 120, 150, 50, "Train the\npCreate model"); f.ar((93, 170), (93, 225), (200, 225)); f.t(104, 215, "models", 13, "start", "mut")
    f.box(202, 202, 150, 50, "Score, estimate\nsensitivity", "item"); f.ar((352, 227), (406, 227)); f.t(379, 288, "", 13)
    f.store(408, 194, 140, 66, "Online\nfeature store", "end"); f.ar((478, 194), (478, 178)); f.box(408, 120, 140, 56, "Fetch creator\nsensitivity", "item"); f.ar((548, 227), (592, 227))
    f.box(594, 200, 150, 54, "Score viewer\nutilities", "user"); f.ar((669, 200), (669, 178)); f.ar((548, 148), (592, 148)); f.box(594, 120, 150, 56, "Combine into\nfinal scores"); f.ar((669, 120), (669, 96)); f.box(594, 46, 150, 48, "Ranked feed", "end")
    f.ar((594, 70), (560, 70), (560, 330), (93, 330), (93, 300), head=False); f.t(380, 322, "what members do next becomes tomorrow’s tracking data", 13); f.ar((93, 330), (93, 304))
    return f.svg(340)


def shift():
    f = Fig("About 8% of all feedback moved from the top 0.1% of creators to the bottom 98%.")
    f.box(20, 30, 230, 70, "Top 0.1% of creators\nalready flooded", "item"); f.box(510, 30, 230, 70, "Bottom 98% of creators\noften hear nothing", "user")
    f.ar((254, 65), (506, 65), cls="i"); f.t(380, 52, "about 8%", 18, weight=600); f.t(380, 88, "of all feedback moved", 13.5)
    return f.svg(112)


def halfway():
    f = Fig("Why an ordinary A/B test fails here: when viewers are split at random, every creator's audience is a mix of both groups, so all creators get the same diluted treatment.")
    for x, t, pat, s in [(190, "Creator A", "010110", "3 of 6 viewers treated"), (570, "Creator B", "101001", "3 of 6 viewers treated")]:
        f.t(x, 20, t, 14, weight=600)
        for k in range(6):
            a = math.radians(60 * k + 30); f.ar((x, 116), (x + 70 * math.cos(a), 116 + 70 * math.sin(a)), head=False); f.dot(x + 70 * math.cos(a), 116 + 70 * math.sin(a), 14, "f1" if pat[k] == "1" else "bx")
        f.dot(x, 116, 18, "f2"); f.t(x, 224, s, 13.5)
    f.t(380, 100, "Nothing to\ncompare", 15, weight=600)
    f.dot(268, 252, 7, "f1"); f.t(282, 257, "new ranking", 13, "start"); f.dot(398, 252, 7, "bx"); f.t(412, 257, "old ranking", 13, "start")
    return f.svg(266)


KUAISHOU = {"S1.F1": impact, "S1.F2": dualrec, "S3.F3": similarity, "S3.F4": two_tower, "S3.F5": prediction, "S5.F6": codiverted, "S5.F7": dac, "S5.F8": coverage, "S5.F9": matching}
