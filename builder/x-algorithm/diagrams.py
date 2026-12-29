"""The README's six ASCII diagrams, redrawn as SVG. Text is the original's; links are written [text](path)."""
import html, re
from PIL import ImageFont

TTC = "/System/Library/Fonts/Avenir Next.ttc"
FACES = {}
for i in range(12):
    try:
        FACES[ImageFont.truetype(TTC, 100, index=i).getname()[1]] = i
    except OSError:
        break
FONT = {w: ImageFont.truetype(TTC, 100, index=FACES[n]) for w, n in {400: "Regular", 600: "Demi Bold"}.items()}
W = 760


def width(s, size, weight=400):
    return FONT[weight].getlength(s) * size / 100 * 1.02


def runs(rich, weight):
    """'plain [link](href) **bold**' -> words; each word is a list of (text, href, weight) pieces with no space between them"""
    words, glue, wide = [], False, False
    for m in re.finditer(r"\[([^\]]+)\]\(([^)]+)\)|\*\*(.+?)\*\*|([^\[*]+|[\[*])", rich):
        text, href, w = (m[1], m[2], weight) if m[1] else (m[3], None, 600) if m[3] else (m[4], None, weight)
        for part in re.findall(r"\s+|\S+", text):
            if part.isspace():
                glue, wide = False, len(part) > 1      # two spaces in the source: a wider gap
            else:
                part, wide = ("\u00a0\u00a0" if wide else "") + part, False
                words[-1].append((part, href, w)) if glue else words.append([(part, href, w)])
                glue = True
    return words


class Fig:
    def __init__(self, title, desc, link, w=W):
        self.o, self.link, self.title, self.desc, self.w = [], link, title, desc, w

    def add(self, s): self.o.append(s)

    def rect(self, x, y, w, h, cls="bx", r=8): self.add(f'<rect class="{cls}" x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}"/>')

    def text(self, x, y, w, rich, size=14, weight=400, cls="", anchor="start", lh=1.42):
        """Draw wrapped text with its top at y; returns the y below it."""
        sp, lines, cur, cw = width(" ", size), [], [], 0
        for word in runs(rich, weight):
            ww = sum(width(t, size, k) for t, _, k in word)
            if cur and cw + sp + ww > w:
                lines.append(cur); cur, cw = [], 0
            cw += (sp if cur else 0) + ww
            cur.append(word)
            assert ww <= w + .5, (rich, ww, w)
        lines.append(cur)
        for i, line in enumerate(lines):
            # merge neighbours that share a style, so links are one piece
            flat = []
            for j, word in enumerate(line):
                for k, (t, h, wt) in enumerate(word):
                    t = (" " if j and not k else "") + t
                    if flat and flat[-1][1:] == [h, wt]: flat[-1][0] += t
                    elif flat and t[0] == " " and h: flat[-1][0] += " "; flat.append([t[1:], h, wt])
                    else: flat.append([t, h, wt])
            body = ""
            for t, h, wt in flat:
                span = f'<tspan{" font-weight=" + chr(34) + "600" + chr(34) if wt == 600 else ""}>{html.escape(t)}</tspan>'
                if h:
                    url = self.link(h)
                    ext = "" if url.startswith("#") else ' target="_blank" rel="noopener"'
                    span = f'<a href="{html.escape(url)}"{ext}>{span}</a>'
                body += span
            self.add(f'<text class="{cls}" x="{x:.1f}" y="{y + i * size * lh + size * 1.02:.1f}" font-size="{size}" text-anchor="{anchor}">{body} </text>')
        return y + len(lines) * size * lh

    def line(self, x1, y1, x2, y2, head=True):
        self.add(f'<line class="ar" x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}"/>')
        if head:
            dx, dy = (x2 > x1) - (x2 < x1), (y2 > y1) - (y2 < y1)
            a, b = (x2 - dx * 7 - dy * 5, y2 - dy * 7 - dx * 5), (x2 - dx * 7 + dy * 5, y2 - dy * 7 + dx * 5)
            self.add(f'<path class="ar" d="M{a[0]:.1f} {a[1]:.1f}L{x2:.1f} {y2:.1f}L{b[0]:.1f} {b[1]:.1f}"/>')

    def down(self, y, x=None, n=22):
        x = x or self.w / 2
        self.line(x, y + 4, x, y + n - 3)
        return y + n

    def chips(self, x, y, w, items, size=13.5):
        cx, h = x, 27
        for t in items:
            tw = min(w, width(t, size) + 20)
            if cx > x and cx + tw > x + w: cx, y = x, y + h + 6
            self.rect(cx, y, tw, h, "chip", 6)
            self.text(cx + 10, y + 4.5, w, t, size)
            cx += tw + 6
        return y + h

    def rows(self, x, y, w, col, items, size=14, gap=5):
        for a, b in items:
            y1 = self.text(x, y, col, a, size, 600)
            y = max(y1, self.text(x + col, y, w - col, b, size)) + gap
        return y - gap

    def boxed(self, x, y, w, draw, cls="bx", pad=14):
        """Draw content, then put a box of the right height behind it."""
        at = len(self.o)
        end = draw(x + pad, y + pad - 2, w - 2 * pad) + pad
        self.rect(x, y, w, end - y, cls)
        self.o.insert(at, self.o.pop())
        return end

    def svg(self, h):
        return (f'<div class="dia"><svg viewBox="0 0 {self.w} {h:.0f}" role="group" aria-label="{html.escape(self.title)}">'
                f'<title>{html.escape(self.title)}</title><desc>{html.escape(self.desc)}</desc>{"".join(self.o)}</svg></div>\n')


def request_path(link):
    f = Fig("Request path diagram", "Steps run top to bottom.", link)
    f.rect(190, 2, 380, 40, "end", 20); f.text(380, 11, 360, "For You feed request", 15, 600, anchor="middle")
    y0 = f.down(42)
    at = len(f.o)
    f.text(20, y0 + 12, 700, "Home Mixer  [home-mixer/](home-mixer/)", 16, 600)
    y = y0 + 46

    def step(title, draw):
        def inner(x, y, w):
            y = f.text(x, y, w, title, 15, 600)
            return draw(x, y + 7, w)
        return lambda y: f.boxed(36, y, W - 72, inner)

    def sources(x, y, w):
        lw = 268
        top = y
        def left(x, y, w):
            y = f.text(x, y, w, "In-network", 14, 600, "mut") + 4
            y = f.text(x, y, w, "[Thunder](thunder/)", 14, 600)
            return f.text(x, y, w, "recent posts from the accounts the viewer follows", 14)
        def right(x, y, w):
            y = f.text(x, y, w, "Out-of-network", 14, 600, "mut") + 4
            return f.rows(x, y, w, 150, [("[Phoenix retrieval](phoenix/)", "retrieval model"), ("[SimClusters](simclusters/)", "cluster similarity"),
                                         ("[Popular posts](home-mixer/sources/popular_posts_source.rs)", "shared list")], gap=2)
        a = f.boxed(x, top, lw, left, "in", 12)
        b = f.boxed(x + lw + 12, top, w - lw - 12, right, "in", 12)
        return max(a, b)

    def post_filters(x, y, w):
        y = f.rows(x, y, w, 200, [("[VFCandidateHydrator](home-mixer/candidate_hydrators/vf_candidate_hydrator.rs)", "asks [visibility-filtering/](visibility-filtering/) per post and viewer"),
                                  ("[VFFilter](home-mixer/filters/vf_filter.rs)", "removes the posts it said to drop"),
                                  ("[DedupConversationFilter](home-mixer/filters/dedup_conversation_filter.rs)", "collapses branches of one conversation")]) + 8
        f.line(x + 226, y + 10, x + 202, y + 10)
        return f.text(x + 234, y, w - 234, "these labels come from the Labeling Path", 14, 400, "mut")

    chips = lambda *a: lambda x, y, w: f.chips(x, y, w, a)
    post = [
        step("1. [Query hydration](home-mixer/query_hydrators/)", chips("user action sequence — the viewer's recent engagements, and the main input to the model", "following list",
             "blocks and mutes", "muted keywords", "posts already seen and served", "followed topics, etc.")),
        step("2. [Candidate sources](home-mixer/sources/) — queried in parallel", sources),
        step("3. [Candidate hydration](home-mixer/candidate_hydrators/)", chips("post text and media", "author details and account labels", "quoted post", "language", "engagement counts", "subscription status, etc.")),
        step("4. [Pre-scoring filters](home-mixer/filters/)", chips("duplicates across sources", "older than 48 hours", "the viewer's own posts", "blocked and muted accounts", "muted keywords",
             "already seen or served", "subscriber-only posts the viewer cannot access, etc.")),
        step("5. Scoring", lambda x, y, w: f.rows(x, y, w, 130, [
            ("[PhoenixScorer](home-mixer/scorers/phoenix_scorer.rs)", "a probability for each action the viewer might take"),
            ("[RankingScorer](home-mixer/scorers/value_model.rs)", "weighted sum, then repeated-author decay, an out-of-network discount, a new-author boost"),
            ("[VMRanker](home-mixer/scorers/vm_ranker.rs)", "calls the scoring/reranking service in [vm-ranker/](vm-ranker/)")])),
        step("6. Selection — [TopKScoreSelector](home-mixer/selectors/top_k_score_selector.rs)", lambda x, y, w: f.text(x, y, w, "sort by final score, keep the top K")),
        step("7. [Post-selection filters](home-mixer/filters/) — after the order is fixed", post_filters)]

    def others(x, y, w):
        y = f.text(x, y, w, "the ranked posts are one source here; the others add non-post items:") + 7
        y = f.chips(x, y, w, ["ads", "Who to Follow", "prompts", "push-to-home, etc."]) + 9
        return f.text(x, y, w, "[BlenderSelector](home-mixer/selectors/blender_selector.rs) interleaves them. The default [ads blender](home-mixer/ads/partition_organic_blender.rs) reorders posts for ad adjacency. Who to Follow and prompts go at fixed positions.")
    blend = [lambda y: f.boxed(36, y, W - 72, others),
             step("[Side effects](home-mixer/side_effects/) — after the response is sent", chips("record which posts were served", "refresh the post cache", "log ad and client events, etc."))]

    for name, group in [("Post pipeline  [PhoenixCandidatePipeline](home-mixer/candidate_pipeline/phoenix_candidate_pipeline.rs)", post),
                        ("Blending pipeline  [ForYouCandidatePipeline](home-mixer/candidate_pipeline/for_you_candidate_pipeline.rs)", blend)]:
        top, a2 = y, len(f.o)
        y = f.text(36, y + 12, 690, name, 15, 600) + 8
        for i, g in enumerate(group):
            y = g(y)
            if i < len(group) - 1: y = f.down(y)
        y += 14
        f.rect(20, top, W - 40, y - top, "band", 10); f.o.insert(a2, f.o.pop())
        y += 14
    f.rect(2, y0, W - 4, y - y0 + 2, "out", 12); f.o.insert(at, f.o.pop())
    y = f.down(y + 2)
    f.rect(190, y, 380, 40, "end", 20); f.text(380, y + 9, 360, "Ranked For You timeline", 15, 600, anchor="middle")
    return f.svg(y + 42)


def labeling_path(link):
    f = Fig("Labeling path diagram", "Steps run top to bottom.", link)

    def stage(y, title, draw, last=False):
        def inner(x, y, w):
            return draw(x, f.text(x, y, w, title, 16, 600) + 9, w)
        y = f.boxed(2, y, W - 4, inner, "band", 18)
        return y if last else f.down(y)

    def understanding(x, y, w):
        cw = (w - 14) / 2
        def col(head, items, c):
            return lambda x, y, w: f.rows(x, f.text(x, y, w, head, 14, 600, "mut") + 5, w, c, items)
        a = lambda: f.boxed(x, y, cw, col("Posts and media", [("[grox/](grox/)", "classifiers for text and media"), ("[media-model-proxy/](media-model-proxy/)", "image and video models"),
                            ("[clip/](clip/)", "image and text embeddings the media models use")], 142), "bx")
        b = lambda: f.boxed(x + cw + 14, y, cw, col("Accounts", [("[agatha/](agatha/)", "blocks and reports relative to favorites"), ("[bdsm/](bdsm/)", "inauthentic behavior"),
                            ("[user-cred-v2/](user-cred-v2/)", "PageRank over follow and engagement edges")], 104), "bx")
        return max(a(), b())

    def rules(x, y, w):
        for i, t in enumerate(["[scarecrow/](scarecrow/) reacts to events as they happen. Embeds [botmaker/](botmaker/) as its rule engine and loads rules from [botmaker-rules/scarecrow/](botmaker-rules/scarecrow/). A rule reads: on this event, if these conditions hold, apply this label.",
                  "[abuse-enforcement-service/](abuse-enforcement-service/) reads model scores about an account. Its rules label the account or its posts, challenge it, or suspend it. It does not re-apply an action overturned on appeal ([abuse-ledger-service/](abuse-ledger-service/)).",
                  "[safety-label-user-agg/](safety-label-user-agg/) labels an account for what its posts collected."]):
            y = f.boxed(x, y, w, lambda x, y, w: f.text(x, y, w, t)) + 9
        return y - 9

    def tagged(x, y, w, items, col, arrows=False):
        for name, cls, t in items:
            f.rect(x, y, col, 26, cls, 6); f.text(x + col / 2, y + 3.5, col, name, 13.5, 600, anchor="middle")
            tx = x + col + (44 if arrows else 14)
            if arrows: f.line(x + col + 7, y + 13, tx - 8, y + 13)
            y = max(y + 26, f.text(tx, y + 3, x + w - tx, t)) + 8
        return y - 8

    def visibility(x, y, w):
        y = f.text(x, y, w, "for each post and viewer, one of four answers:") + 8
        y = tagged(x, y, w, [("Allow", "t-ok", "show the post normally"), ("Notice", "t-warn", "show the post with a notice attached to it"),
                             ("Interstitial", "t-warn", "show it behind an interstitial the viewer can tap through, e.g. for adult or graphic media"), ("Drop", "t-no", "do not show it")], 104) + 12
        return f.text(x, y, w, "the rules read the labels above, plus whether the viewer blocks, mutes or follows the author, whether that account is protected, suspended or deactivated, subscriber-only status, and the viewer's settings and country. Some rules drop a post only when it is a recommendation from an account the viewer does not follow — spam caught at high recall, for instance. The same post is allowed to a follower.")

    y = stage(2, "1. Content understanding — happens continuously, not on the request path", understanding)
    y = stage(y, "2. Labeling rules", rules)
    y = stage(y, "3. Storage", lambda x, y, w: f.text(x, y, w, "labels are written to storage, and read back on the request path"))
    y = stage(y, "4. Visibility filtering  [visibility-filtering/](visibility-filtering/)", visibility)
    y = stage(y, "5. [Post-selection filters](home-mixer/filters/)  [VFFilter](home-mixer/filters/vf_filter.rs), [AncillaryVFFilter](home-mixer/filters/ancillary_vf_filter.rs)", lambda x, y, w: tagged(x, y, w, [
        ("drop", "t-no", "the post is removed after ranking, and so is any post whose ancestor in the thread, quoted post or reposted post was itself dropped"),
        ("interstitial", "t-warn", "the post stays in the feed; nothing in this repository draws the interstitial"),
        ("notice", "t-warn", "the post stays in the feed; nothing in this repository draws the notice")], 104, True), True)
    return f.svg(y + 2)


def two_stage(link):
    f = Fig("Two-stage recommendation pipeline", "A user request goes through retrieval, then ranking, then becomes the feed.", link)
    f.rect(2, 2, W - 4, 196, "band", 12); f.text(W / 2, 16, 700, "Recommendation pipeline", 16, 600, anchor="middle")
    f.rect(22, 82, 108, 64, "end"); f.text(76, 93, 100, "User", 15, 600, anchor="middle"); f.text(76, 114, 100, "Request", 15, 600, anchor="middle")
    for x, a, b, c, d in [(174, "Stage 1:", "Retrieval", "(Two-Tower)", "Millions → 1000s"), (420, "Stage 2:", "Ranking", "(Transformer)", "1000s → Ranked")]:
        f.rect(x, 56, 202, 118, "bx"); m = x + 101
        f.text(m, 66, 190, a, 13.5, 400, "mut", "middle"); f.text(m, 85, 190, b, 17, 600, anchor="middle"); f.text(m, 110, 190, c, 14, anchor="middle")
        f.rect(x + 28, 137, 146, 26, "chip", 6); f.text(m, 140.5, 190, d, 13.5, 600, anchor="middle")
    f.rect(666, 88, 74, 52, "end"); f.text(703, 104, 70, "Feed", 15, 600, anchor="middle")
    for a, b in [(134, 169), (380, 415), (626, 661)]: f.line(a, 114, b, 114)
    return f.svg(200)


def ranking_model(link):
    f = Fig("Phoenix ranking model", "Three inputs at the bottom feed the transformer; its candidate outputs become the logits at the top.", link)
    f.rect(2, 2, W - 4, 592, "band", 12); f.text(380, 16, 700, "Phoenix ranking model", 16, 600, anchor="middle")
    f.rect(170, 50, 420, 62, "end"); f.text(380, 60, 400, "Output logits", 16, 600, anchor="middle"); f.text(380, 84, 410, "[B, num_candidates, num_actions] + dwell regression", 14, anchor="middle")
    f.line(380, 174, 380, 117); f.text(394, 125, 200, "Unembedding", 14, 400, "mut"); f.text(394, 144, 200, "Projection", 14, 400, "mut")
    f.rect(230, 178, 300, 64); f.text(380, 189, 290, "Extract Candidate Outputs", 15, 600, anchor="middle"); f.text(380, 211, 290, "(positions after history)", 14, anchor="middle")
    f.line(380, 280, 380, 247)
    f.rect(210, 284, 340, 104); f.text(380, 295, 330, "Transformer", 17, 600, anchor="middle"); f.text(380, 320, 330, "(with special masking)", 14, anchor="middle")
    f.rect(230, 347, 300, 28, "t-no", 6); f.text(380, 351.5, 296, "Candidates CANNOT attend to each other", 13.5, 600, anchor="middle")
    xs = [(22, "User Tokens", "[B, 2]", "Hashes + Profile Features"), (270, "History Embeddings", "[B, S, D]", "Posts + Authors + Actions + SIDs + Context"), (518, "Candidates Embeddings", "[B, C, D]", "Posts + Authors + SIDs + Context")]
    for x, a, b, c in xs:
        m = x + 110
        f.line(m, 446, m, 424 if m != 380 else 393, m == 380)
        f.rect(x, 450, 220, 124); f.text(m, 463, 210, a, 15, 600, anchor="middle"); f.text(m, 487, 210, b, 14, 400, "mut", "middle"); f.text(m, 522, 190, c, 14, anchor="middle")
    f.line(132, 424, 628, 424, False)
    return f.svg(596)


def attention_mask(link):
    f = Fig("Attention mask visualization", "User and history rows can attend to user and history only. Each candidate row can also attend to itself, but to no other candidate.", link)
    f.text(380, 4, 700, "Attention mask visualization", 16, 600, anchor="middle")
    c, h, X, Y = 38, 30, 132, 112
    cols = [X] + [X + 48 + i * c for i in range(7)] + [X + 48 + 7 * c + 10 + i * c for i in range(7)]
    f.text(X, 38, 400, "Keys (what we attend TO)", 14, 600, "mut"); f.line(X + 182, 49, cols[-1] + c, 49)
    for x, w, t in [(X, c, "User"), (cols[1], 7 * c, "History (S positions)"), (cols[8], 7 * c, "Candidates (C positions)")]:
        f.text(x + w / 2, 78, 260, t, 14, 600, anchor="middle")
    rows, y = [], Y
    for name, n in [("U", 1), ("Hist", 4), ("Cands", 7)]:
        if name == "Cands":
            f.text(cols[8] + 3.5 * c, y - 3, 266, "Diagonal only (self-attend)", 13.5, 400, "mut", "middle"); y += 20
        f.text(X - 12, y + n * h / 2 - 10, 80, name, 14, 600, anchor="end")
        for i in range(n):
            for j, x in enumerate(cols):
                ok = j < 8 or (name == "Cands" and j - 8 == i)
                f.rect(x + 1, y + 1, c - 2, h - 2, "yes" if ok else "nope", 4)
                f.add(f'<text class="{"ty" if ok else "tn"}" x="{x + c / 2:.1f}" y="{y + 20:.1f}" font-size="14" text-anchor="middle">{"✓" if ok else "✗"} </text>')
            y += h
        y += 10
    f.line(34, Y + 90, 34, y - 14)
    f.text(6, Y + 62, 70, "Queries", 14, 600, "mut")
    y += 8
    f.rect(X, y, 24, 22, "yes", 4); f.add(f'<text class="ty" x="{X + 12}" y="{y + 16}" font-size="14" text-anchor="middle">✓ </text>'); f.text(X + 32, y + 1, 250, "= Can attend (1)")
    f.rect(X + 200, y, 24, 22, "nope", 4); f.add(f'<text class="tn" x="{X + 212}" y="{y + 16}" font-size="14" text-anchor="middle">✗ </text>'); f.text(X + 232, y + 1, 250, "= Cannot attend (0)")
    y = f.text(X, y + 38, 200, "Legend:", 14, 600) + 2
    y = f.rows(X, y, W - X - 4, 206, [("User + History:", "Full bidirectional attention among themselves"), ("Candidates → User/History:", "Candidates CAN attend to user and history"),
                                      ("Candidates → Candidates:", "Candidates CANNOT attend to each other (only self)")])
    return f.svg(y + 4)


def outputs(link):
    f = Fig("Multi-action output", "The output holds one prediction per action.", link)
    f.text(380, 4, 740, "**Output:** [B, num_candidates, num_actions] (+ continuous-action heads)", 15, anchor="middle")
    f.down(28, n=28)
    for i, t in enumerate(["Like", "Repost", "Reply", "Click", "..."]):
        f.rect(140 + i * 97, 60, 92, 40, "bx"); f.text(186 + i * 97, 69, 90, t, 15, 600, anchor="middle")
    return f.svg(102)


# file -> its diagrams in order
DIAGRAMS = {"README.md": [request_path, labeling_path], "phoenix/README.md": [two_stage, ranking_model, attention_mask, outputs]}
CSS = """
/* diagrams */
.dia { overflow-x: auto; margin: 0 0 1.4em; }
.dia svg { display: block; width: 100%; min-width: 620px; height: auto; font-family: var(--sans); }
.dia text { fill: var(--ink); white-space: pre; } .dia .mut { fill: var(--muted); }
.dia a { fill: var(--link); } .dia a tspan { fill: var(--link); } .dia a:hover { text-decoration: underline; }
.dia rect { stroke-width: 1; stroke: var(--line); fill: var(--paper); }
.dia .out { fill: none; stroke: var(--todo); } .dia .band { fill: var(--code); } .dia .in { fill: var(--code); stroke: none; }
.dia .chip { fill: var(--side); stroke: none; } .dia .end { fill: var(--pick); stroke: none; }
.dia .ar { stroke: var(--muted); stroke-width: 1.5; fill: none; stroke-linecap: round; stroke-linejoin: round; }
.dia .t-ok, .dia .yes { stroke: none; fill: color-mix(in srgb, var(--read) 26%, var(--paper)); }
.dia .t-warn { stroke: none; fill: color-mix(in srgb, var(--here) 28%, var(--paper)); }
.dia .t-no { stroke: none; fill: color-mix(in srgb, #d04a3a 24%, var(--paper)); }
.dia .nope { stroke: none; fill: var(--code); } .dia .tn { fill: var(--muted); }
"""
