// Shows the stress tests that a build has saved: the solved stress as colors on the part, how it bends, where it is held and pushed.
// It is part of the shared base. layers.mjs makes the files that it reads, so don't change it for one design.
const FORCE = '#c2410c', KG = 9.80665;
export default async function stress(cad) {
  const { tests } = await cad.json('stress.json'); if (!tests?.length) return;
  const names = new Set(cad.parts().map((p) => p.name)), usable = tests.filter((t) => names.has(t.part)); if (!usable.length) return;
  const out = cad.el('div', 'own-body'), colors = cad.el('div'), kept = new Map(); let now = -1, shown = null, marks = [], turn = 0, bend = 1;
  const newtons = (n) => { const lb = n / 4.4482216; return `${lb < 10 ? lb.toFixed(1) : Math.round(lb)} lb (${n < 10 ? n.toFixed(1) : Math.round(n)} N)`; }, factor = (v) => (v >= 100 ? 'over 100' : v.toFixed(2)), weak = (t) => t.factor < t.target;
  const panel = cad.panel('Stress', { icon: 'stress', title: 'The stress tests of this design', open: () => pick(Math.max(0, Math.min(usable.length - 1, cad.saved('stress', 0)))), close });
  const list = cad.list(usable.map((t) => ({ label: t.title, value: factor(t.factor), bad: weak(t) })), pick);
  panel.body.append(colors, cad.row('Test', `Safety factor, needs ${[...new Set(usable.map((t) => t.target))].join(' or ')}`), list, out);
  function clear() { shown?.show(false); shown = null; for (const m of marks) m.remove(); marks = []; }
  function close() { turn++; now = -1; clear(); cad.all(); }
  // The numbers of a test stand in one file, as they come from the solver: whole numbers, each as the step from an earlier one, their bytes in four rows.
  function numbers(raw, { at, bytes, step, stride }) {
    const n = bytes / 4, whole = new Int32Array(n), list = new Float32Array(n);
    for (let i = 0; i < n; i++) { const a = raw[at + i] | (raw[at + n + i] << 8) | (raw[at + 2 * n + i] << 16) | (raw[at + 3 * n + i] << 24); whole[i] = ((a >>> 1) ^ -(a & 1)) + (i < stride ? 0 : whole[i - stride]); list[i] = whole[i] * step; }
    return step === 1 ? whole : list;
  }
  async function pick(n) {
    const me = ++turn, t = usable[n]; list.set(n); cad.save('stress', n); clear(); now = n; if (!kept.has(n)) { out.replaceChildren(cad.note('Loading the stress')); }
    try {
      if (!kept.has(n)) { const raw = await cad.bytes(t.file), get = (k) => numbers(raw, t.rows[k]); if (!kept.has(n)) kept.set(n, cad.mesh({ part: t.part, xyz: get('xyz'), tri: Uint32Array.from(get('tri')), face: get('face'), value: get('stress'), shift: get('move'), low: 0, high: t.peak })); }
    } catch (e) { if (me === turn) out.replaceChildren(cad.note(`This test did not load: ${e.message}`)); return; }
    const m = kept.get(n); if (me !== turn) { if (kept.get(now) !== m) m.show(false); return; } shown = m; m.show(true); cad.only([t.part]);
    // 1, 2 or 5 times a power of ten, so that the bend is easy to see on the part
    const want = t.moves > 0 ? (t.size * 0.06) / t.moves : 1, ten = 10 ** Math.floor(Math.log10(Math.max(1, want))), times = Math.max(1, [5, 2, 1].find((k) => k * ten <= want) * ten || 1); const ways = ['Unbent', 'As it bends', ...(times > 1 ? [`Bend ×${times}`] : [])]; let way = Math.min(bend, ways.length - 1); const draw = () => { m.amount([0, 1, times][way]); for (const a of marks) a.set({ at: m.bent(a.home) }); }, mark = (a) => marks.push(Object.assign(cad.arrow({ part: t.part, ...a }), { home: a.at }));
    for (const f of t.forces) mark({ at: f.at, way: f.way, color: FORCE, text: f.newtons && !/\d ?(lb|N|kg)\b/.test(f.name) ? `${f.name}, ${newtons(f.newtons)}` : f.name }); const held = new Set(); for (const c of t.clamps) { const w = c.name.replace(/ \d+$/, ''); mark({ at: c.at, color: '#1d4ed8', text: held.has(w) ? '' : `Held: ${w.toLowerCase()}` }); held.add(w); }
    mark({ at: t.peakAt, color: '#d62d20', text: `Most stress, ${Math.round(t.peak)} MPa` }); draw();
    const spot = cad.row('Click the part for its stress', ''); here = (x, y) => { const h = m.at(x, y); if (h) { spot.firstChild.textContent = 'Stress where you clicked'; spot.say(`${h.value < 10 ? h.value.toFixed(1) : Math.round(h.value)} MPa`); } };
    colors.replaceChildren(cad.scale({ low: 0, high: t.peak, unit: `Stress in MPa. ${t.material}` })); out.replaceChildren(cad.choice(ways, (k) => { way = bend = k; draw(); }, way), spot,
      cad.row('Bends by up to', cad.length(t.moves)), ...t.factors.map((f) => cad.row(f.name, factor(f.value))), cad.note(`${weak(t) ? `Below the ${t.target} that this test asks for.` : `Meets the ${t.target} that this test asks for.`}${t.rough ? ' The solver calls this answer rough.' : ''} An estimate for a steady load, from the test saved in 3D Builds.`));
  }
  let here = () => {}; cad.on('pick', ({ part, x, y }) => { if (now >= 0 && part === usable[now].part) here(x, y); });
}
