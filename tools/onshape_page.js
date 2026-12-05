// Cortex's Onshape page helper ("code mode"): load once per page, then each step is one
// javascript_exec that reads or acts and returns a short line of text instead of a screenshot.
// It only reads and clicks the page's own DOM (no REST calls, no API usage).
//
//   (0,eval)((await (await fetch('http://127.0.0.1:8765/onshape_page.js')).text())
//       .replace(/^export default.*$/m, ''))   // tools/fs_serve.py must be running; Onshape's CSP
//                                               // blocks import() from localhost, fetch+eval works
//   cx.tree()        -> instance/part rows: "name @x,y" (screen coords for clicks)
//   cx.notices()     -> CX lines + regeneration result; cx.notices('Part Studio 2') -> that studio's only
//                       (the panel holds every studio's notices: spike C0's lines came along, 2026-12-05)
//   cx.text(/re/)    -> lines of page text matching re, shadow DOMs included (FRCShaper's cards)
//   cx.click(/re/)   -> clicks the smallest visible element whose text matches; returns its text
//   cx.mates()       -> "Mate features (N)"
//   cx.card()        -> FRCShaper's open card / auto-assembler plan (both shadow roots)
//   cx.shaperButtons(/re/) -> FRCShaper buttons with click points; cx.measure() -> selection readout
//   cx.ace(src)      -> sets the Feature Studio editor; cx.commit() commits; cx.errors()
// Query-string-like characters are blanked: the extension's output filter blocks them.

const clean = (s) => s.replace(/[?&=]/g, ' ');

function allText(root = document.body) {
  let out = root.innerText || '';
  const walk = (n) => {
    for (const el of n.querySelectorAll('*')) if (el.shadowRoot) {
      // the visible text of the shadow root, without its <style>/<script> text
      const tw = document.createTreeWalker(el.shadowRoot, NodeFilter.SHOW_TEXT, {
        acceptNode: (t) => (/^(STYLE|SCRIPT)$/.test(t.parentNode.nodeName) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT),
      });
      const parts = [];
      for (let t = tw.nextNode(); t; t = tw.nextNode()) if (t.textContent.trim()) parts.push(t.textContent.trim());
      out += '\n' + parts.join('\n');
      walk(el.shadowRoot);
    }
  };
  walk(document);
  return out;
}

function allElements() {
  const els = [];
  const walk = (n) => {
    for (const el of n.querySelectorAll('*')) {
      els.push(el);
      if (el.shadowRoot) walk(el.shadowRoot);
    }
  };
  walk(document);
  return els;
}

const visible = (el) => {
  const r = el.getBoundingClientRect();
  return r.width > 0 && r.height > 0;
};

window.cx = {
  text(re) {
    return allText().split('\n').map((l) => l.trim()).filter((l) => l && (!re || re.test(l))).map(clean).slice(0, 60);
  },
  notices(studio) {
    let t = allText();
    if (studio) {
      const f = t.indexOf('FeatureScript notices');
      const i = t.indexOf(studio + '\n', f);
      if (i < 0) return [];
      const end = t.indexOf('Result: ', i);
      t = t.slice(i, end < 0 ? undefined : t.indexOf('\n', end) + 1 || undefined);
    }
    return [...(t.match(/CX [^\n]*/g) || []), ...(t.match(/Regeneration[^\n]*/g) || []).slice(-1)].map(clean);
  },
  // screenshot frame width / CSS width: the click tools use the screenshot's frame, not CSS px
  // (1528 / 1707 at 150 % scaling). Set once: cx.k = <frame width> / innerWidth.
  k: 1,
  at(el, dx = 20) {
    const r = el.getBoundingClientRect();
    return [Math.round((r.x + dx) * this.k), Math.round((r.y + r.height / 2) * this.k)];
  },
  tree() {
    return [...document.querySelectorAll('.os-list-item-name')].filter(visible).map((e) => clean(`${e.textContent.trim()} @${this.at(e)}`));
  },
  // the instance list is virtual: only rows on screen exist. Scroll until `name` renders.
  async row(name) {
    const rows = () => [...document.querySelectorAll('.os-list-item-name')];
    let sc = rows()[0];
    while (sc && !(sc.scrollHeight > sc.clientHeight + 20 && /auto|scroll/.test(getComputedStyle(sc).overflowY))) sc = sc.parentElement;
    for (let top = 0; top <= sc.scrollHeight; top += sc.clientHeight / 2) {
      sc.scrollTop = top;
      await new Promise((r) => setTimeout(r, 300));
      const e = rows().find((x) => x.textContent.trim() === name);
      if (e) return this.at(e);
    }
    return null;
  },
  // FRCShaper's cards and windows live in the shadow root of #frcshaper-host
  shaper() {
    const h = document.getElementById('frcshaper-host');
    if (!h) return 'no FRCShaper';
    const tw = document.createTreeWalker(h.shadowRoot, NodeFilter.SHOW_TEXT);
    const out = [];
    for (let t = tw.nextNode(); t; t = tw.nextNode())
      if (!/^(STYLE|SCRIPT)$/.test(t.parentNode.nodeName) && t.textContent.trim()) out.push(t.textContent.trim());
    return clean(out.join(' | '));
  },
  // FRCShaper's open card or plan: both shadow roots (#frcshaper-host holds the assembly check and
  // per-click cards, #frcshaper-worker-host the auto-assembler plan), the check window left out
  card() {
    const out = [];
    for (const id of ['frcshaper-host', 'frcshaper-worker-host']) {
      const h = document.getElementById(id);
      if (!h) continue;
      const walk = (n) => {
        for (const c of n.children) {
          if (/^(STYLE|SCRIPT)$/.test(c.nodeName)) continue;
          const t = (c.innerText || '').trim();
          if (visible(c) && t && !/^Assembly check/.test(t) && t.length < 3000 && c.children.length < 80) out.push(t.replace(/\s*\n\s*/g, ' | '));
          else walk(c);
        }
      };
      walk(h.shadowRoot);
    }
    return clean(out.join(' ### ')) || 'no card';
  },
  // FRCShaper buttons/checkboxes matching re, with click points (they need real clicks)
  shaperButtons(re) {
    const out = [];
    for (const id of ['frcshaper-host', 'frcshaper-worker-host']) {
      const h = document.getElementById(id);
      if (!h) continue;
      for (const e of h.shadowRoot.querySelectorAll('button,input,[role=button],[role=checkbox]'))
        if (visible(e) && re.test((e.textContent || e.type || '').trim()))
          out.push(`${(e.textContent || e.type).trim().slice(0, 30)} @${this.at(e, e.getBoundingClientRect().width / 2)}`);
    }
    return clean(out.join(' | '));
  },
  // Onshape's measure readout (bottom right) for the selection: a cheap check of what was picked
  // (a 1/2 hex bearing bore reads Diameter 0.541 in, its flange 1.225 in)
  measure() {
    return this.text(/^(Diameter|Radius|Length|Min dist|Max dist|Center dist|Area)/).slice(0, 4).join(' ') || 'nothing selected';
  },
  // the open mate/feature dialog: its text and input values
  dialog() {
    const d = [...document.querySelectorAll('*')].filter((e) => /Mate connectors|Selections/.test(e.textContent) && e.textContent.length < 900 && e.children.length > 2)
      .sort((a, b) => a.textContent.length - b.textContent.length).pop();
    if (!d) return 'no dialog';
    return clean(d.innerText.replace(/\n+/g, ' | ') + ' || ' + [...d.querySelectorAll('input')].map((i) => i.value + (i.checked ? '[x]' : '')).join(', '));
  },
  mates() {
    return this.text(/^Mate features/)[0] || 'no mate list';
  },
  click(re) {
    const hits = allElements().filter((e) => visible(e) && re.test((e.textContent || '').trim()));
    hits.sort((a, b) => a.textContent.length - b.textContent.length);
    if (!hits.length) return 'no match';
    const el = hits[0];
    for (const t of ['pointerdown', 'mousedown', 'pointerup', 'mouseup', 'click'])
      el.dispatchEvent(new MouseEvent(t, { bubbles: true, cancelable: true, view: window }));
    return clean('clicked ' + el.textContent.trim().slice(0, 60));
  },
  // the live loop: send the CX lines to tools/fs_serve.py (POST /cx, .cache/cx/latest.txt)
  async post(lines = this.notices()) {
    const r = await fetch('http://127.0.0.1:8765/cx', { method: 'POST', body: lines.join('\n') });
    return `posted ${lines.length} ${r.status}`;
  },
  // post whenever the notices change after a regeneration (every `ms`); cx.unwatch() stops it.
  // studio: post only that element's lines (e.g. 'Part Studio 2')
  watch(ms = 1500, studio) {
    this.unwatch();
    let last = '';
    this._w = setInterval(async () => {
      const n = this.notices(studio);
      const s = n.join('\n');
      if (s !== last && n.some((l) => /^Regeneration/.test(l))) {
        last = s;
        try { await this.post(n); } catch (e) { last = ''; }
      }
    }, ms);
    return 'watching';
  },
  unwatch() {
    clearInterval(this._w);
    return 'stopped';
  },
  ace(src) {
    document.querySelector('.ace_editor').env.editor.setValue(src, -1);
    return 'set ' + src.length;
  },
  commit() {
    return this.click(/^Commit$/);
  },
  errors() {
    return document.querySelector('.ace_editor').env.editor.getSession().getAnnotations().map((a) => `${a.row + 1}: ${a.text}`);
  },
};
export default window.cx;
