// Cortex's Onshape page helper ("code mode"): load once per page, then each step is one
// javascript_exec that reads or acts and returns a short line of text instead of a screenshot.
// It only reads and clicks the page's own DOM; REST calls are in tools/onshape_rest.js.
//
//   (0,eval)((await (await fetch('http://127.0.0.1:8765/onshape_page.js')).text())
//       .replace(/^export default.*$/m, ''))   // tools/fs_serve.py must be running; Onshape's CSP
//                                               // blocks import() from localhost, fetch+eval works
//   One round (docs/playbook.md): await cx.push(file, studio); a real ctrl+s; await cx.pushed(studio);
//   await cx.run(feature, partStudio) -> "Parts (n) | CX n: OK n PASS n FAIL n WARNING n | Regeneration complete"
//   cx.notices(studio)  -> that studio's CX lines (the panel holds every studio's); cx.post() / cx.watch() send them
//                          to fs_serve; cx.microversions() -> the import lines Onshape moved after a commit
//   cx.tabs() / cx.tab(name) / cx.create(kind, name) / cx.rename(name)
//   cx.tree(), await cx.row(name), cx.mates(), cx.dialog(), cx.measure() -> the assembly, read as text
//   cx.shaper(), cx.card(), cx.shaperButtons(/re/) -> FRCShaper's windows (shadow roots; its buttons need real clicks)
//   cx.text(/re/), cx.click(/re/) -> page text / the smallest visible element matching re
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
  // raw: as printed (for posting); otherwise ?&= are blanked for the extension's output filter. The CX joint
  // line's `value:stow=0,...` needs its '='
  notices(studio, raw = false) {
    let t = allText();
    if (studio) {
      const f = t.indexOf('FeatureScript notices');
      const i = t.indexOf(studio + '\n', f);
      if (i < 0) return [];
      const end = t.indexOf('Result: ', i);
      t = t.slice(i, end < 0 ? undefined : t.indexOf('\n', end) + 1 || undefined);
    }
    return [...(t.match(/CX [^\n]*/g) || []), ...(t.match(/Regeneration[^\n]*/g) || []).slice(-1)].map(raw ? (x) => x : clean);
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
  async post(lines = this.notices(undefined, true)) {
    const r = await fetch('http://127.0.0.1:8765/cx', { method: 'POST', body: lines.join('\n') });
    return `posted ${lines.length} ${r.status}`;
  },
  // post whenever the notices change after a regeneration (every `ms`); cx.unwatch() stops it.
  // studio: post only that element's lines (e.g. 'Part Studio 2')
  watch(ms = 1500, studio) {
    this.unwatch();
    let last = '';
    this._w = setInterval(async () => {
      const n = this.notices(studio, true);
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
  // the open Feature Studio's editor: each studio keeps its own .ace_editor in the page, so take the visible one
  editor() {
    const e = [...document.querySelectorAll('.ace_editor')].find(visible);
    return e ? e.env.editor : null;
  },
  ace(src) {
    this.editor().setValue(src, -1);
    return 'set ' + src.length;
  },
  errors() {
    return this.editor().getSession().getAnnotations().map((a) => `${a.row + 1}: ${a.text}`);
  },

  // ---- whole steps in one call (tabs, menus and the rename box all take synthetic events) ----
  fire(el) {
    for (const t of ['pointerdown', 'mousedown', 'pointerup', 'mouseup', 'click'])
      el.dispatchEvent(new MouseEvent(t, { bubbles: true, cancelable: true, view: window }));
  },
  sleep: (ms) => new Promise((r) => setTimeout(r, ms)),
  async until(f, ms = 20000, step = 300) {
    for (let t = 0; t < ms; t += step) {
      const v = f();
      if (v) return v;
      await this.sleep(step);
    }
    return null;
  },
  tabs() {
    return [...document.querySelectorAll('tab-list-item .os-tab-name')].map((e) => e.textContent.trim());
  },
  // open the tab named `name`; true if it exists
  async tab(name) {
    const n = [...document.querySelectorAll('tab-list-item .os-tab-name')].find((e) => e.textContent.trim() === name);
    if (!n) return false;
    if (!n.closest('tab-list-item').classList.contains('active')) {
      this.fire(n);
      await this.until(() => n.closest('tab-list-item').classList.contains('active'), 8000);
      await this.sleep(800);
    }
    return true;
  },
  // create a tab (kind: 'Part Studio' | 'Feature Studio' | 'Assembly') and rename it; reuses one by name
  async create(kind, name) {
    if (await this.tab(name)) return `reused ${name}`;
    const before = new Set(this.tabs());
    this.fire(document.querySelector('.btn-add-element'));
    const item = await this.until(() => [...document.querySelectorAll('a.dropdown-item')].find((e) => e.textContent.trim() === `Create ${kind}`), 4000);
    if (!item) return `no menu item Create ${kind}`;
    this.fire(item);
    // the new tab is the name that wasn't there; Onshape doesn't always open it, so open it
    const made = await this.until(() => this.tabs().find((t) => !before.has(t)), 10000);
    if (!made) return 'no new tab';
    await this.tab(made);
    await this.sleep(1500);
    const r = await this.rename(name);
    return r === 'renamed' ? `created ${name} ${location.pathname.split('/e/')[1]}` : `created, ${r}`;
  },
  // rename the active tab (its context menu's Rename, then the box)
  async rename(name) {
    const n = [...document.querySelectorAll('tab-list-item.active .os-tab-name')][0];
    const r = n.getBoundingClientRect();
    n.dispatchEvent(new MouseEvent('contextmenu', { bubbles: true, cancelable: true, view: window, button: 2, clientX: r.x + 10, clientY: r.y + 5 }));
    const ren = await this.until(() => [...document.querySelectorAll('li.context-menu-item')].find((e) => e.textContent.trim() === 'Rename'), 3000);
    if (!ren) return `no Rename for ${n.textContent.trim()}`;
    this.fire(ren);
    const inp = await this.until(() => (document.activeElement.classList.contains('rename-tab-input') ? document.activeElement : null), 3000);
    if (!inp) return `no rename box for ${n.textContent.trim()}`;
    inp.value = name;
    inp.dispatchEvent(new Event('input', { bubbles: true }));
    for (const t of ['keydown', 'keypress', 'keyup']) inp.dispatchEvent(new KeyboardEvent(t, { key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true }));
    await this.sleep(800);
    return this.tabs().includes(name) ? 'renamed' : 'rename failed';
  },
  // the notices panel: open it (found by its tooltip, not its position: the top bar shifts)
  async openNotices() {
    if (/FeatureScript notices/.test(document.body.innerText)) return true;
    const b = document.querySelector('.notice-pane-toggle-button');
    if (!b) return false;
    this.fire(b);
    return !!(await this.until(() => /FeatureScript notices/.test(document.body.innerText), 4000));
  },
  // the active tab is unsaved while its '*' shows (the span is always there, hidden by ng-hide)
  dirty() {
    const t = document.querySelector('tab-list-item.active');
    if (!t) return null;
    return [...t.querySelectorAll('span')].some((e) => e.textContent.trim() === '*' && visible(e));
  },
  // the toolbar's Commit: a script click doesn't commit, so this returns where to click for real
  commitAt() {
    const b = [...document.querySelectorAll('.tool.is-button')].find((e) => e.textContent.trim() === 'Commit' && visible(e));
    return b ? this.at(b, b.getBoundingClientRect().width / 2) : null;
  },
  // fetch featurescript/<file> from fs_serve, put it in Feature Studio `studio` (created if missing),
  // commit, and return a one-line summary: dirty mark, editor errors, the studio's notices
  async push(file, studio) {
    // the editor keeps LF only: compare and set without the file's CR
    const src = (await (await fetch('http://127.0.0.1:8765/' + file)).text()).replace(/\r\n/g, '\n');
    if (!/^FeatureScript/.test(src)) return `no file ${file}`;
    const made = await this.create('Feature Studio', studio);
    // a new studio's editor and its new name can take 10 s or more to show; calling push again before the
    // name shows makes a second studio: wait for both
    if (/^created /.test(made)) await this.until(() => this.tabs().includes(studio), 15000);
    if (!(await this.until(() => this.editor(), 20000))) return `${made} | no editor yet: wait, then cx.push again (the studio is there)`;
    if (this.editor().getValue() === src && !this.dirty()) return clean(`${made} | unchanged`);
    this.ace(src);
    this.editor().focus();
    await this.sleep(500);
    const errs = this.errors();
    // a script can't commit: the next step is a real ctrl+s (the editor has focus) or a real click
    // on Commit, which moves with the studio's toolbar (575,51 empty; 421,51 with custom features)
    return clean(`${made} | ${src.length} chars | errors ${errs.length}${errs.length ? ': ' + errs.slice(0, 3).join('; ') : ''} | now ctrl+s (or Commit @${this.commitAt()}), then cx.pushed('${studio}')`);
  },
  // every row of the shown feature list: it is virtual (only rows on screen exist), so it is scrolled through.
  // { loaded, rows, parts, features, featureRows }. A heavy studio draws "Parts (768)" while its header still
  // reads "Features (0)" and no feature row exists yet (C3), so the Parts row alone doesn't mean loaded: loaded
  // is the header's "Features (n)" with n > 0 (it counts Origin and the three planes, so a new studio has 4)
  // and at least n feature rows (the rows above "Parts (n)", without the "Default geometry" folder) drawn.
  // A collapsed folder hides its rows: then featureRows stays below n and cx.run waits for the count to settle.
  async featureRows() {
    const vis = () => [...document.querySelectorAll('.os-list-item-name')].filter(visible);
    const seen = new Set(vis().map((e) => e.textContent.trim()));
    let sc = vis()[0];
    while (sc && !(sc.scrollHeight > sc.clientHeight + 20 && /auto|scroll/.test(getComputedStyle(sc).overflowY))) sc = sc.parentElement;
    if (sc) {
      const was = sc.scrollTop;
      for (let top = 0; top <= sc.scrollHeight; top += sc.clientHeight / 2) {
        sc.scrollTop = top;
        await this.sleep(150);
        vis().forEach((e) => seen.add(e.textContent.trim()));
        // the features are all above "Parts (n)": a 768-part list isn't scrolled through
        if ([...seen].some((r) => /^Parts \(\d+\)/.test(r))) break;
      }
      sc.scrollTop = was;
    }
    const rows = [...seen];
    const pi = rows.findIndex((r) => /^Parts \(\d+\)/.test(r));
    const parts = pi >= 0 ? +/\((\d+)\)/.exec(rows[pi])[1] : null;
    const h = [...document.querySelectorAll('.features-title')].filter(visible).map((e) => /^Features \((\d+)\)/.exec(e.textContent.trim())).find(Boolean);
    const features = h ? +h[1] : null;
    const featureRows = pi >= 0 ? rows.slice(0, pi).filter((r) => r !== 'Default geometry').length : 0;
    return { loaded: pi >= 0 && features > 0 && featureRows >= features, rows, parts, features, featureRows };
  },
  // run a custom feature of this workspace in Part Studio `studio` (made or reused by name): the custom
  // features menu, its OK, the rebuild, the notices; posts the CX lines to fs_serve and returns a summary.
  // It never adds a second copy (C1F): it waits for the studio's whole feature list, reads a feature that is
  // already there, and refuses (adds nothing, says why) when the list hasn't loaded, when it holds two copies,
  // or when a studio it didn't just make has parts and no row of the feature.
  async run(feature, studio, { post = true, ms = 25000, from = null } = {}) {
    const made = await this.create('Part Studio', studio);
    if (/^(no|created,)/.test(made)) return made;
    const fresh = /^created /.test(made);
    await this.sleep(1000);
    // other studios' feature lists stay in the page, hidden: only this one's rows are visible. A studio just
    // switched to draws its tree late (a 145-part studio after 11 s), and a heavy one draws "Parts (n)" before
    // "Features (n)" and its rows (C3): wait for featureRows' loaded (Features (n), n > 0, n rows drawn) and
    // the same rows on two reads in a row. A list whose header has n > 0 but whose rows stop short of n (a
    // collapsed folder) is taken once it reads the same for 5 s.
    let t = { loaded: false, rows: [] };
    let last = null;
    let same = 0;
    for (const t0 = Date.now(); Date.now() - t0 < 25000; await this.sleep(500)) {
      t = await this.featureRows();
      const key = `${t.features}|${t.parts}|${t.rows.slice(0, t.featureRows + 1).join('|')}`;
      same = key === last ? same + 1 : 0;
      last = key;
      if (t.loaded && same >= 1) break;
      if (t.features > 0 && t.parts !== null && same >= 8) { t.loaded = true; break; }
    }
    if (!t.loaded) return clean(`${made} | the feature list hasn't loaded after 25 s (Features (${t.features ?? '-'}), ${t.featureRows ?? 0} feature rows, Parts (${t.parts ?? '-'})): nothing added; cx.run again once it shows`);
    const mine = () => t.rows.filter((r) => r.startsWith(feature));
    if (mine().length > 1) return clean(`${made} | ${mine().length} copies of ${feature} (${mine().join(', ')}): nothing added; delete the newer one, then cx.run again`);
    if (!mine().length && !fresh && t.parts > 0) return clean(`${made} | Parts (${t.parts}) and no ${feature} row: nothing added (unsure it isn't there); use a new Part Studio, or delete what is there`);
    if (!mine().length) {
      const b = [...document.querySelectorAll('.tool.is-button')].find((e) => e.getAttribute('data-bs-original-title') === 'Custom features in this workspace');
      if (!b) return `${made} | no custom features menu`;
      this.fire(b);
      // two studios can define the same name (a concept and its superseded copy): each menu item's
      // context-menu-details is "e<element>::m<microversion>::<function>"; take `from` (an element id),
      // else the studio cx.pushed last, else the only match
      const hits = await this.until(() => {
        const h = [...document.querySelectorAll('span.tool-label')].filter((e) => e.textContent.trim() === feature && visible(e));
        return h.length ? h : null;
      }, 4000);
      if (!hits) return `${made} | no feature ${feature} in the menu (a precondition error hides it: read its Feature Studio's notices)`;
      const el = (e) => ((e.closest('.tool') || e).getAttribute('context-menu-details') || '').split('::')[0].slice(1);
      const want = from || this._pushed;
      let l = hits.length === 1 ? hits[0] : hits.find((e) => el(e) === want);
      if (!l) return `${made} | ${hits.length} features named ${feature}, from elements ${hits.map(el).join(', ')}: pass { from }`;
      this.fire(l.closest('.tool') || l);
      if (!(await this.until(() => [...document.querySelectorAll('.feature-dialog .button-ok')].find(visible), 8000))) return `${made} | no dialog`;
    }
    // OK fired while the preview is still computing is ignored: press it again until the dialog closes.
    // Keep the whole call under the extension's 45 s; if it is still open, call cx.run again.
    const t0 = Date.now();
    while ([...document.querySelectorAll('.feature-dialog')].some(visible)) {
      if (Date.now() - t0 > ms) {
        // right after a Feature Studio commit the menu can still hold the feature's previous
        // microversion; its dialog's OK stays disabled for good. Cancel, reload the page, run again.
        const stuck = [...document.querySelectorAll('.feature-dialog .button-ok')].some((e) => visible(e) && e.classList.contains('disabled'));
        const err = this.featureErrors();
        if (err.length) return `${made} | dialog still open after ${ms / 1000} s: the feature is in error: ${err.join(' / ')}`;
        return `${made} | dialog still open after ${ms / 1000} s: ${stuck ? 'OK is disabled (a stale menu entry, or the feature fails: read its Feature Studio\'s notices): cancel, reload the page, cx.run again' : 'call cx.run again'}`;
      }
      const ok = [...document.querySelectorAll('.feature-dialog .button-ok')].find(visible);
      if (ok) this.fire(ok);
      await this.until(() => ![...document.querySelectorAll('.feature-dialog')].some(visible), 3000);
    }
    await this.sleep(2000);
    await this.openNotices();
    const n = (await this.until(() => { const x = this.notices(studio); return x.some((l) => /^Regeneration/.test(l)) ? x : null; }, 8000)) || this.notices(studio);
    const cxl = n.filter((l) => /^CX /.test(l));
    const parts = this.text(/^Parts \(\d+\)/)[0] || '';
    // a second copy is never added here; if one is there anyway (a slow page), say so
    t = await this.featureRows();
    const dup = mine().length > 1 ? ` | WARNING ${mine().length} copies of ${feature} (${mine().join(', ')}): delete the newer one` : '';
    let posted = '';
    if (post && cxl.length) posted = ' | ' + (await this.post(this.notices(studio, true)));
    const count = (re) => cxl.filter((l) => re.test(l)).length;
    if (!cxl.length && /\(0\)/.test(parts)) {
      const err = [...this.featureErrors(), ...n.filter((l) => /error|not found|cannot|failed/i.test(l))];
      return clean(`${made} | ${parts} | CX 0: the feature failed: ${err.length ? err.join(' / ') : 'no message read: hover its red feature, or read the Feature Studio\'s notices'}${dup}`);
    }
    return clean(`${made} | ${parts} | CX ${cxl.length}: OK ${count(/\bOK\b/)} PASS ${count(/\bPASS\b/)} FAIL ${count(/\bFAIL\b/)} WARNING ${count(/WARNING/)} | ${n.filter((l) => /^Regeneration/.test(l)).pop() || 'no Regeneration line'}${dup}${posted}`);
  },
  // the error texts the page shows for a failed feature: its dialog's message and the feature list's red rows
  featureErrors() {
    const re = /error|not found|cannot|failed|precondition/i;
    const out = new Set();
    for (const e of document.querySelectorAll('.feature-dialog [class*=error], .feature-dialog [class*=message], .os-list-item [class*=error], [class*=feature-error]')) {
      const t = visible(e) ? (e.getAttribute('data-bs-original-title') || e.textContent || '').trim() : '';
      if (t && re.test(t)) out.add(t.slice(0, 200));
    }
    return [...out];
  },
  // from a Part Studio: { element id: microversion } of every Feature Studio in the custom features menu
  // (the version to pin a same-document import at, after a commit); closes the menu again
  async microversions() {
    const b = [...document.querySelectorAll('.tool.is-button')].find((e) => e.getAttribute('data-bs-original-title') === 'Custom features in this workspace');
    if (!b) return 'no custom features menu (open a Part Studio)';
    this.fire(b);
    const items = await this.until(() => {
      const h = [...document.querySelectorAll('span.tool-label')].filter(visible)
        .map((e) => (e.closest('.tool') || e).getAttribute('context-menu-details')).filter(Boolean);
      return h.length ? h : null;
    }, 4000);
    const out = {};
    for (const d of items || []) {
      const [el, mv] = d.split('::');
      if (el && mv) out[el.slice(1)] = mv.slice(1);
    }
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
    return out;
  },
  // after the real click on Commit: the dirty mark and the studio's notices
  async pushed(studio) {
    await this.until(() => this.dirty() === false, 10000);
    await this.sleep(1500);
    await this.openNotices();
    const n = this.notices(studio).filter((l) => !/^Regeneration/.test(l));
    const errs = this.errors();
    const id = location.pathname.split('/e/')[1];
    this._pushed = id;
    return clean(`${studio} ${id} | ${this.dirty() ? 'UNSAVED *' : 'committed'} | errors ${errs.length}${errs.length ? ': ' + errs.slice(0, 3).join('; ') : ''}${n.length ? ' | ' + n.slice(0, 6).join(' / ') : ''}`);
  },
};
export default window.cx;
