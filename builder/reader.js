const $ = s => document.querySelector(s);
const heading = id => document.getElementById('at:' + id);
const el = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; };

// ---- the book: sections -> tree, pages
const sections = {}, pages = [], chapters = [];
for (const part of BOOK.parts) for (const ch of part.chapters) {
  ch.index = chapters.length; ch.pages = []; chapters.push(ch);
  const stack = [];
  ch.nodes = ch.sections.map(([id, title, level, words, page, count]) => {
    const n = sections[id] = { id, title, level, words, page, count, ch, kids: [], up: null };
    while (stack.length && stack.at(-1).level >= level) stack.pop();
    if (stack.length) { n.up = stack.at(-1); n.up.kids.push(n); }
    stack.push(n);
    if (!pages[page]) { pages[page] = { n: page, ch, nodes: [], words: 0 }; ch.pages.push(pages[page]); }
    pages[page].nodes.push(n); pages[page].words += words;
    return n;
  });
}
const mins = w => Math.max(1, Math.round(w / 220));
const time = w => { const m = mins(w); return m < 60 ? `${m} min` : `${Math.floor(m / 60)} h ${m % 60} min`; };

// total of a section and everything beneath it: 'count' is every word, 'words' is reading length (code and tables count less)
const total = (n, k) => n.kids.reduce((t, x) => t + total(x, k), n[k]);
const lengthOf = n => {
  const c = total(n, 'count'), w = total(n, 'words');
  return c ? `${c.toLocaleString('en')} word${c > 1 ? 's' : ''}, ${w < 110 ? 'under 1 min' : time(w)}` : '';
};

// ---- saved state. Read marks are kept per section, so they survive a rebuild that regroups pages.
const KEY = 'ml-engineering-reader';
let canSave = true;
const load = () => { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch { return {}; } };
let S = Object.assign({ read: {}, last: null, size: 0, theme: null, side: true }, load());
const save = () => { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch { canSave = false; } };
save();
addEventListener('storage', e => { if (e.key === KEY) { const l = S.last; S = Object.assign(S, load()); S.last = l; paint(); } });

const isRead = p => p.nodes.every(n => S.read[n.id]);
const setRead = (p, on) => { for (const n of p.nodes) on ? S.read[n.id] = 1 : delete S.read[n.id]; save(); paint(); };
// fraction read of a section including everything beneath it, weighted by length
function done(n) {
  let all = 0, got = 0;
  (function walk(x) { const w = x.words + 1; all += w; if (S.read[x.id]) got += w; x.kids.forEach(walk); })(n);
  return got / all;
}

// ---- sidebar
const opened = new Set();
let cur = null, here = null;
function row(n, isChap) {
  const f = done(n), open = opened.has(n.id), li = el('li');
  const r = el('div', { className: 'row' + (isChap ? ' chap' : '') + (f > .999 ? ' done' : '') + (n === here ? ' here' : '') });
  const t = el('button', { className: 'twist' + (n.kids.length ? '' : ' none'), ariaLabel: (open ? 'Collapse ' : 'Expand ') + n.title, ariaExpanded: open });
  t.onclick = () => { open ? opened.delete(n.id) : opened.add(n.id); paintTree(); };
  const d = el('span', { className: 'dot' }); d.style.setProperty('--p', f * 100 + '%');
  r.append(t, d, el('a', { href: '#' + n.id, textContent: n.title }));
  li.append(r);
  if (open && n.kids.length) li.append(el('ul', {}, ...n.kids.map(k => row(k))));
  return li;
}
function paintTree() {
  const tree = $('#tree'), y = tree.scrollTop;
  tree.replaceChildren(...BOOK.parts.flatMap(p => [el('h2', { textContent: p.title }), el('ul', {}, ...p.chapters.map(c => row(c.nodes[0], true)))]));
  tree.scrollTop = y;
}
function setHere(n) {
  if (n === here) return;
  here = n;
  for (let x = n; x; x = x.up) opened.add(x.id);
  paintTree();
  const r = $('#tree .here');
  if (r) {
    const b = r.getBoundingClientRect(), t = $('#tree').getBoundingClientRect();
    if (b.top < t.top + 40 || b.bottom > t.bottom - 60) $('#tree').scrollTop += b.top - t.top - t.height / 3;
  }
}
const segs = ch => el('div', { className: 'segs' }, ...ch.pages.map(p => {
  const a = el('a', { href: '#' + p.nodes[0].id, title: `${p.nodes[0].title}, ${time(p.words)}`, tabIndex: -1,
    className: p === cur ? 'h' : '' });
  const got = p.nodes.reduce((t, n) => t + (S.read[n.id] ? n.words + 1 : 0), 0) / (p.words + p.nodes.length);
  a.style.setProperty('--p', got * 100 + '%');
  a.style.flexGrow = Math.max(p.words, 60); return a;
}));
function paint() {
  const all = pages.reduce((a, p) => a + p.words, 0), left = pages.reduce((a, p) => a + (isRead(p) ? 0 : p.words), 0);
  $('#total').textContent = canSave ? `${Math.round(100 * (1 - left / all))}% read, ${time(left)} left` : "This browser is blocking storage, so progress won't be saved";
  paintTree();
  $('#strip').replaceChildren(...(cur ? [segs(cur.ch)] : []));
  cur ? paintFoot() : paintHome();
}

// ---- pages
function paintFoot() {
  const p = cur, ch = p.ch, i = ch.pages.indexOf(p), read = isRead(p), prev = pages[p.n - 1], next = pages[p.n + 1];
  const left = ch.pages.reduce((a, x) => a + (x === p || isRead(x) ? 0 : x.words), 0);
  const btn = el('button', { textContent: read ? 'Mark page as unread' : 'Mark page as read' });
  btn.onclick = () => { held = read; setRead(p, !read); };
  const card = (x, cls, label) => el('a', { className: cls, href: '#' + x.nodes[0].id }, el('small', { textContent: label }), el('b', { textContent: x.nodes[0].title }));
  const nav = el('div', { className: 'nav' });
  if (prev) nav.append(card(prev, 'prev', 'Previous'));
  if (next) {
    const a = card(next, 'next', next.ch === ch ? `Next, ${time(next.words)}` : 'Next chapter');
    a.onclick = () => { if (!held) setRead(p, true); };
    nav.append(a);
  }
  $('#foot').replaceChildren(el('div', { className: 'state' },
    el('span', { textContent: `Page ${i + 1} of ${ch.pages.length}` + (left ? `, ${time(left)} left in this chapter` : ', nothing else left in this chapter') }), btn), nav);
}
function paintHome() {
  const box = $('#page'), last = S.last && sections[S.last.id];
  const go = el('a', { className: 'go', href: '#' + (last ? last.id : pages[0].nodes[0].id), textContent: last ? `Continue: ${last.title}` : 'Start reading' });
  if (last) go.onclick = e => { e.preventDefault(); resume(); };
  const map = el('div', { className: 'map' });
  for (const part of BOOK.parts) {
    map.append(el('h2', { textContent: part.title }));
    for (const ch of part.chapters) map.append(el('div', { className: 'c' },
      el('a', { href: '#' + ch.nodes[0].id, textContent: ch.title }), segs(ch),
      el('span', { textContent: time(ch.pages.reduce((a, p) => a + p.words, 0)) })));
  }
  const reset = el('button', { textContent: 'Clear reading progress' });
  reset.onclick = () => { if (confirm('Clear all reading progress? This cannot be undone.')) { S.read = {}; S.last = null; save(); paint(); } };
  const src = el('a', { href: 'https://github.com/stas00/ml-engineering', textContent: 'Machine Learning Engineering Open Book', target: '_blank' });
  const lic = el('a', { href: 'https://creativecommons.org/licenses/by-sa/4.0/', textContent: 'CC BY-SA 4.0', target: '_blank' });
  $('#foot').replaceChildren();
  box.replaceChildren(el('h1', { textContent: 'Machine Learning Engineering' }),
    el('p', { className: 'intro', textContent: 'By Stas Bekman. Each bar below is a chapter and each block is one page, sized by how long it takes to read.' }), go, map,
    el('p', { className: 'about' }, 'Text from the ', src, `, version ${BOOK.commit} of ${BOOK.date}, licensed `, lic,
      '. This edition splits long sections further; headings set in lighter type were added and are not the author’s. Links to scripts open on GitHub. Keys: ← and → turn pages, / searches, b hides the sidebar. Drag the bars beside the sidebar and the text to change their widths.'),
    el('p', { className: 'about' }, reset));
}
let held = false, moving = false;
function show(id, y) {
  const n = sections[id];
  document.body.classList.toggle('home', !n);
  if (!n) {
    cur = null; here = null; document.title = 'Machine Learning Engineering';
    $('#crumbs').replaceChildren(); paint(); scrollTo(0, y || 0); return;
  }
  const p = pages[n.page], box = $('#page');
  if (cur !== p) {
    cur = p; held = false;
    box.replaceChildren($('#p' + p.n).content.cloneNode(true));
    for (const x of p.nodes) heading(x.id).dataset.length = lengthOf(x);   // drawn by CSS, so search and copy ignore it
    for (const pre of box.querySelectorAll('pre')) {
      const wrap = el('div', { className: 'codebox wide' }), b = el('button', { className: 'copy', textContent: 'Copy' });
      b.onclick = async () => { try { await navigator.clipboard.writeText(pre.innerText); b.textContent = 'Copied'; } catch { b.textContent = 'Copy failed'; } setTimeout(() => b.textContent = 'Copy', 1500); };
      pre.replaceWith(wrap); wrap.append(pre, b);
    }
    const up = []; for (let x = p.nodes[0].up; x; x = x.up) up.unshift(x);
    $('#crumbs').replaceChildren(...(up.length ? up : [p.nodes[0]]).map(x => el('a', { href: '#' + x.id, textContent: x.title })));
    document.title = p.nodes[0].title;
    paint();
    box.focus({ preventScroll: true });
  }
  moving = true;
  if (y != null) scrollTo(0, y);
  else if (n === p.nodes[0]) scrollTo(0, 0);
  else heading(id).scrollIntoView();
  setHere(n);
  requestAnimationFrame(() => { moving = false; track(true); save(); });
}
// Position is stored as section + offset, so it holds when the window or text size changes.
function track(keep) {
  if (!cur) return;
  let n = cur.nodes[0];
  for (const x of cur.nodes) if (heading(x.id).getBoundingClientRect().top < 130) n = x;
  if (keep !== true) setHere(n);
  S.last = { id: n.id, dy: Math.round(scrollY - heading(n.id).offsetTop) };
}
// A section counts as read once its end has been on screen and you spent a fair part of its reading time on it.
const seen = {};
setInterval(() => {
  if (!cur || held || document.visibilityState !== 'visible') return;
  let hit = false;
  for (const n of cur.nodes) {
    if (S.read[n.id]) continue;
    const b = heading(n.id).parentElement.getBoundingClientRect();
    if (b.bottom < 60 || b.top > innerHeight) continue;
    const s = seen[n.id] ||= { t: 0, end: false };
    s.t++; s.end ||= b.bottom < innerHeight - 10;
    if (s.end && s.t >= Math.min(45, Math.max(2, n.words / 220 * 60 * .2))) { S.read[n.id] = 1; hit = true; }
  }
  if (hit) { save(); paint(); }
}, 1000);
let tick = 0, saver = 0;
addEventListener('scroll', () => {
  if (moving || tick) return;
  tick = requestAnimationFrame(() => { tick = 0; track(); });
  clearTimeout(saver); saver = setTimeout(save, 300);
}, { passive: true });
addEventListener('pagehide', save);
function resume() {
  const l = S.last, at = l && sections[l.id];
  if (!at) return;
  history.pushState(null, '', '#' + l.id);
  show(l.id);
  scrollTo(0, heading(l.id).offsetTop + l.dy);
}

// ---- navigation. Each history entry remembers its scroll position so Back returns to where you were.
history.scrollRestoration = 'manual';
const route = () => decodeURIComponent(location.hash.slice(1));
document.addEventListener('click', e => {
  const a = e.target.closest('a[href^="#"]');
  if (!a || e.defaultPrevented || e.metaKey || e.ctrlKey || e.shiftKey) return;
  e.preventDefault();
  if (a.closest('#side') && innerWidth <= 900) side(false);
  visit(a.getAttribute('href').slice(1));
});
function visit(id) {
  history.replaceState({ y: scrollY }, '');
  if (route() !== id) history.pushState(null, '', '#' + id);
  show(id); save();
}
addEventListener('popstate', () => show(route(), history.state?.y));

// ---- search
let index = null, sel = -1;
function buildIndex() {
  index = pages.flatMap(p => [...$('#p' + p.n).content.querySelectorAll('section')].map(s => {
    const text = [...s.children].slice(1).map(x => x.textContent).join(' ').replace(/\s+/g, ' ');
    const n = sections[s.dataset.id];
    return { n, text, low: text.toLowerCase(), title: n.title.toLowerCase() };
  }));
}
function marked(text, terms) {
  const out = [], re = new RegExp(terms.map(t => t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|'), 'gi');
  let i = 0;
  for (const m of text.matchAll(re)) { out.push(text.slice(i, m.index), el('mark', { textContent: m[0] })); i = m.index + m[0].length; }
  return [...out, text.slice(i)];
}
function search() {
  const q = $('#q').value.trim().toLowerCase(), hits = $('#hits'), on = q.length > 1;
  hits.hidden = !on; $('#tree').hidden = on; sel = -1;
  if (!on) { CSS.highlights?.delete('found'); return; }
  if (!index) buildIndex();
  const terms = q.split(/\s+/), res = [];
  for (const x of index) {
    let score = 0, ok = true;
    for (const t of terms) {
      const inT = x.title.includes(t), c = x.low.split(t).length - 1;
      if (!inT && !c) { ok = false; break; }
      score += (inT ? 20 : 0) + Math.min(c, 8);
    }
    if (ok) { if (terms.length > 1) score += (x.title.includes(q) ? 40 : 0) + (x.low.includes(q) ? 15 : 0); res.push([score, x]); }
  }
  res.sort((a, b) => b[0] - a[0]);
  hits.replaceChildren(el('p', { textContent: res.length ? `${res.length} section${res.length > 1 ? 's' : ''}` + (res.length > 60 ? ', showing the best 60' : '') : 'Nothing found. Try fewer or shorter words.' }),
    ...res.slice(0, 60).map(([, x]) => {
      const at = Math.max(0, x.low.includes(q) ? x.low.indexOf(q) : Math.min(...terms.map(t => x.low.indexOf(t)).filter(i => i >= 0), x.low.length));
      const from = Math.max(0, at - 50), bit = (from ? '…' : '') + x.text.slice(from, from + 150);
      const a = el('a', { className: 'hit', href: '#' + x.n.id }, el('b', {}, ...marked(x.n.title, terms)), el('i', { textContent: x.n.ch.title }), el('p', {}, ...marked(bit, terms)));
      a.addEventListener('click', e => { if (e.metaKey || e.ctrlKey) return; e.preventDefault(); if (innerWidth <= 900) side(false); visit(x.n.id); light(x.n.id, terms); });
      return a;
    }));
  hits.scrollTop = 0;
}
// mark the search words on the page and bring the first one into view
function light(id, terms) {
  if (!window.Highlight) return;
  const sec = $(`section[data-id="${CSS.escape(id)}"]`), ranges = [], w = document.createTreeWalker(sec, NodeFilter.SHOW_TEXT);
  while (w.nextNode()) {
    const low = w.currentNode.data.toLowerCase();
    for (const t of terms) for (let i = low.indexOf(t); i >= 0; i = low.indexOf(t, i + t.length)) {
      const r = new Range(); r.setStart(w.currentNode, i); r.setEnd(w.currentNode, i + t.length); ranges.push(r);
    }
  }
  CSS.highlights.set('found', new Highlight(...ranges));
  const top = ranges.length ? Math.min(...ranges.map(r => r.getBoundingClientRect().top)) : 0;
  if (top > innerHeight - 80) scrollBy(0, top - innerHeight / 3);
}
$('#q').addEventListener('input', search);
$('#q').addEventListener('keydown', e => {
  const all = [...document.querySelectorAll('.hit')];
  if (e.key === 'Escape') { $('#q').value = ''; search(); $('#q').blur(); }
  else if (e.key === 'Enter') (all[sel] || all[0])?.click();
  else if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
    e.preventDefault(); all[sel]?.classList.remove('sel');
    sel = Math.max(0, Math.min(all.length - 1, sel + (e.key === 'ArrowDown' ? 1 : -1)));
    all[sel]?.classList.add('sel'); all[sel]?.scrollIntoView({ block: 'nearest' });
  }
});

// ---- preferences, keys, image zoom
function side(on) { document.body.classList.toggle('noside', !on); if (innerWidth > 900) { S.side = on; save(); } }
$('#toggle').onclick = () => side(document.body.classList.contains('noside'));
$('#shade').onclick = () => side(false);
function size(d) {
  S.size = Math.max(-4, Math.min(8, S.size + d)); save();
  const l = S.last;
  document.documentElement.style.setProperty('--size', S.size ? `${(innerWidth > 900 ? 19 : 18) + S.size}px` : '');
  if (d && cur && l) scrollTo(0, heading(l.id).offsetTop + l.dy);
}
$('#smaller').onclick = () => size(-1);
$('#larger').onclick = () => size(1);
// ---- page width. Whatever is at the top of the window stays there while the text reflows.
const grip = $('#grip'), sheet = $('#sheet');
let pin = null;
function pinTop() {
  const blocks = [...document.querySelectorAll('#page section > *, #page li, #page tr')];
  const e = blocks.find(b => b.getBoundingClientRect().bottom > 70 && !b.querySelector('li, tr'));
  pin = e && { e, top: e.getBoundingClientRect().top };
}
// A drag bar on the right edge of a box: sets a CSS width, remembers it, double-click resets it.
function sizer(bar, box, key, prop, min, max) {
  const set = px => {
    S[key] = px == null ? null : Math.round(Math.max(min, Math.min(max(), px)));
    document.documentElement.style.setProperty(prop, S[key] ? S[key] + 'px' : '');
    if (pin && scrollY > 0) scrollBy(0, pin.e.getBoundingClientRect().top - pin.top);
  };
  const nudge = px => { pinTop(); set(px); save(); };
  bar.onpointerdown = e => {
    if (e.button) return;
    e.preventDefault(); bar.setPointerCapture(e.pointerId); pinTop();
    const off = box.getBoundingClientRect().right - e.clientX;
    document.body.classList.add('sizing'); bar.classList.add('on');
    bar.onpointermove = m => set(m.clientX + off - box.getBoundingClientRect().left);
    bar.onlostpointercapture = () => { bar.onpointermove = null; document.body.classList.remove('sizing'); bar.classList.remove('on'); save(); };
  };
  bar.ondblclick = () => nudge(null);
  bar.onkeydown = e => {
    const d = { ArrowLeft: -20, ArrowRight: 20 }[e.key];
    if (d) { e.preventDefault(); e.stopPropagation(); nudge(box.offsetWidth + d); }
  };
  if (S[key]) document.documentElement.style.setProperty(prop, S[key] + 'px');
}
const main = sheet.parentElement;
sizer(grip, sheet, 'width', '--page', 360, () => main.clientWidth - 2 * parseFloat(getComputedStyle(main).paddingLeft));
sizer($('#sidegrip'), $('#side'), 'sideWidth', '--w', 220, () => Math.min(640, innerWidth - 460));
const sys = matchMedia('(prefers-color-scheme: dark)');
function theme() {
  const dark = S.theme ? S.theme === 'dark' : sys.matches;
  document.documentElement.dataset.theme = dark ? 'dark' : 'light';
  $('#theme').textContent = dark ? 'Light' : 'Dark';
}
sys.onchange = theme;
$('#theme').onclick = () => { S.theme = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark'; save(); theme(); };
addEventListener('keydown', e => {
  if (e.metaKey || e.ctrlKey || e.altKey || e.target.matches('input, textarea') || $('#zoom').open) return;
  if (e.key === '/') { e.preventDefault(); side(true); $('#q').focus(); $('#q').select(); }
  else if (e.key === 'b') $('#toggle').click();
  else if (e.key === 'ArrowRight') $('#foot .next')?.click();
  else if (e.key === 'ArrowLeft') $('#foot .prev')?.click();
});
$('#page').addEventListener('click', e => {
  if (e.target.tagName !== 'IMG' || e.target.closest('a')) return;
  const i = $('#zoom img'); i.src = e.target.src; i.alt = e.target.alt; i.style.setProperty('--nw', e.target.naturalWidth + 'px'); $('#zoom').showModal();
});
$('#zoom').onclick = () => $('#zoom').close();

theme(); size(0); side(innerWidth > 900 && S.side);
// Opening the file with no address picks up where you stopped; a reload keeps its place too.
if (S.last && sections[S.last.id] && (!location.hash || cur === null && sections[route()]?.page === sections[S.last.id].page)) {
  const l = S.last; history.replaceState(null, '', '#' + l.id); show(l.id);
  scrollTo(0, heading(l.id).offsetTop + l.dy);
} else show(route());
