// Reads a STEP assembly just far enough to know each solid's name, colour and place.
import { readFileSync } from 'node:fs';

const NAMED = { red: '1,0,0', green: '0,1,0', blue: '0,0,1', yellow: '1,1,0', magenta: '1,0,1', cyan: '0,1,1', black: '0,0,0', white: '1,1,1' };
const words = (s) => [...s.matchAll(/'((?:[^']|'')*)'/g)].map((m) => m[1].replace(/''/g, "'").replace(/\\X2\\([0-9A-F]+)\\X0\\/g, (_, h) => h.match(/.{4}/g).map((c) => String.fromCharCode(parseInt(c, 16))).join('')).replace(/\\X\\([0-9A-F]{2})/g, (_, h) => String.fromCharCode(parseInt(h, 16))));

// Gives [{ title, color: [r, g, b] | null, points: [[x, y, z], ...], faces, place }], one for each solid as placed. The points are
// some of its corners. The faces each have a colour and a surface in the solid's own
// axes, and the place that takes those axes to the assembly's.
export function solidsOf(file) {
  const text = readFileSync(file, 'latin1'), from = new Map(), kept = new Map(), byType = {};
  const head = /#(\d+)\s*=\s*([A-Z_0-9]*)\s*\(/y;
  for (let i = text.indexOf('DATA;') + 5; i > 4 && i < text.length;) {
    while (i < text.length && text.charCodeAt(i) <= 32) i++;
    head.lastIndex = i; const m = head.exec(text); let j = text.indexOf(';', i); if (j < 0) break;
    if (m) {
      // a semicolon inside a quoted name does not end the line
      const quote = text.indexOf("'", i); if (quote >= 0 && quote < j) while (text.slice(i, j).split("'").length % 2 === 0) { const k = text.indexOf(';', j + 1); if (k < 0) break; j = k; }
      from.set(+m[1], [i, j]);
      if (/^(PRODUCT_DEFINITION|NEXT_ASSEMBLY_USAGE_OCCURRENCE|SHAPE_DEFINITION_REPRESENTATION|SHAPE_REPRESENTATION_RELATIONSHIP|CONTEXT_DEPENDENT_SHAPE_REPRESENTATION|STYLED_ITEM|OVER_RIDING_STYLED_ITEM|SURFACE_PROFILE_TOLERANCE|SHAPE_ASPECT_RELATIONSHIP|GEOMETRIC_ITEM_SPECIFIC_USAGE)$/.test(m[2])) (byType[m[2]] ||= []).push(+m[1]);
    }
    i = j + 1;
  }
  const get = (n) => {
    let e = kept.get(n); if (e) return e; const at = from.get(n); if (!at) return null;
    const s = text.slice(at[0], at[1]), o = s.indexOf('('), t = s.slice(s.indexOf('=') + 1, o).trim(), body = s.slice(o + 1, s.lastIndexOf(')'));
    kept.set(n, e = { t, s: body, r: [...body.replace(/'(?:[^']|'')*'/g, "''").matchAll(/#(\d+)/g)].map((x) => +x[1]) }); return e;
  };
  const vec = (n) => get(n).s.replace(/'(?:[^']|'')*'/g, '').match(/-?[\d.]+(?:E[-+]?\d+)?/gi).slice(-3).map(Number);
  const paint = new Map();
  const colour = (n, d = 0) => {
    if (paint.has(n)) return paint.get(n); const e = get(n); let c = null;
    if (e && d < 9) { if (e.t === 'COLOUR_RGB') c = vec(n).join(); else if (e.t.startsWith('DRAUGHTING')) c = NAMED[words(e.s)[0]] || null; else for (const r of e.r) if ((c = colour(r, d + 1))) break; }
    paint.set(n, c); return c;
  };
  const colorOf = new Map(), repsOf = new Map(), linked = new Map(), kids = new Map(), product = new Map();
  const more = (m, k, v) => { const l = m.get(k); if (l) l.push(v); else m.set(k, [v]); };
  for (const n of byType.STYLED_ITEM || []) { const e = get(n), c = colour(e.r[0]); if (c) colorOf.set(e.r.at(-1), c); }
  for (const n of byType.OVER_RIDING_STYLED_ITEM || []) { const e = get(n), c = colour(e.r[0]); if (c) colorOf.set(e.r.at(-2), c); }
  // The notes that refresh.mjs adds for the colours of single faces.
  const notes = (byType.SURFACE_PROFILE_TOLERANCE || []).map((n) => [get(n), /viewer_paint_\d+_([0-9a-f]{6})/.exec(get(n).s)?.[1]]).filter(([, hex]) => hex);
  if (notes.length) {
    const inside = new Map(), faceOf = new Map(); for (const n of byType.SHAPE_ASPECT_RELATIONSHIP || []) { const [a, b] = get(n).r; more(inside, a, b); } for (const n of byType.GEOMETRIC_ITEM_SPECIFIC_USAGE || []) { const e = get(n); more(faceOf, e.r[0], e.r.at(-1)); }
    for (const [e, hex] of notes) { const c = [0, 2, 4].map((k) => parseInt(hex.slice(k, k + 2), 16) / 255).join(), mark = (a, d) => { for (const f of faceOf.get(a) || []) colorOf.set(f, c); if (d < 4) for (const b of inside.get(a) || []) mark(b, d + 1); }; for (const a of e.r.slice(1)) mark(a, 0); }
  }
  for (const n of byType.PRODUCT_DEFINITION || []) { const p = get(get(get(n).r[0])?.r[0]), w = p ? words(p.s) : []; product.set(n, w[1]?.trim() || w[0] || ''); }
  for (const n of byType.SHAPE_REPRESENTATION_RELATIONSHIP || []) { const [a, b] = get(n).r.slice(-2); more(linked, a, b); more(linked, b, a); }
  for (const n of byType.SHAPE_DEFINITION_REPRESENTATION || []) { const e = get(n); more(repsOf, get(e.r[0])?.r.at(-1), e.r[1]); }
  // Placements, as 12 numbers: three columns and an origin.
  const place = (n) => {
    const [o, z, x] = get(n).r, O = vec(o), Z = z ? vec(z) : [0, 0, 1], X = x ? vec(x) : [1, 0, 0], un = (v) => { const l = Math.hypot(...v); return v.map((c) => c / l); };
    const c = un(Z), d = X[0] * c[0] + X[1] * c[1] + X[2] * c[2], a = un(X.map((v, k) => v - d * c[k])), b = [c[1] * a[2] - c[2] * a[1], c[2] * a[0] - c[0] * a[2], c[0] * a[1] - c[1] * a[0]];
    return [...a, ...b, ...c, ...O];
  };
  const mul = (A, p) => [0, 1, 2].map((k) => A[k] * p[0] + A[3 + k] * p[1] + A[6 + k] * p[2] + A[9 + k]);
  const back = (A, p) => { const q = [p[0] - A[9], p[1] - A[10], p[2] - A[11]]; return [0, 1, 2].map((k) => A[k * 3] * q[0] + A[k * 3 + 1] * q[1] + A[k * 3 + 2] * q[2]); };
  // Millimetres to one unit of a shape's own file, which can be in inches.
  const scales = new Map(), unitOf = (rep) => {
    const ctx = get(rep)?.r.at(-1); if (scales.has(ctx)) return scales.get(ctx); let f = 1;
    for (const u of get(ctx)?.r || []) { const e = get(u); if (!e || !/LENGTH_UNIT/.test(e.t + e.s)) continue; const w = /CONVERSION_BASED_UNIT\s*\(\s*'([^']*)/.exec(e.s)?.[1].toUpperCase(), si = /SI_UNIT\s*\(\s*(\$|\.\w+\.)/.exec(e.s)?.[1]; f = w ? { INCH: 25.4, FOOT: 304.8, MILLIMETRE: 1 }[w] ?? 1 : { $: 1000, '.MILLI.': 1, '.CENTI.': 10, '.MICRO.': 0.001 }[si] ?? 1; }
    scales.set(ctx, f); return f;
  };
  // Angles are in degrees in some files and in radians in others.
  const turns = new Map(), degreeOf = (rep) => { const ctx = get(rep)?.r.at(-1); if (!turns.has(ctx)) turns.set(ctx, (get(ctx)?.r || []).some((u) => { const e = get(u); return e && /PLANE_ANGLE_UNIT/.test(e.t + e.s) && /'DEG/i.test(e.s); }) ? 1 : 180 / Math.PI); return turns.get(ctx); };
  const sized = (A, f) => A.map((v, i) => (i > 8 ? v * f : v));
  const moveOf = new Map();
  for (const n of byType.CONTEXT_DEPENDENT_SHAPE_REPRESENTATION || []) {
    const [rr, shape] = get(n).r, nauo = get(shape)?.r.at(-1), link = get(rr), idt = link?.r.map(get).find((x) => x?.t === 'ITEM_DEFINED_TRANSFORMATION'); if (!idt) continue;
    let [a, b] = idt.r.slice(-2), [inner, outer] = link.r; const mine = repsOf.get(get(nauo)?.r[1]) || [], kin = (r) => mine.includes(r) || (linked.get(r) || []).some((x) => mine.includes(x));
    if (!kin(inner) && kin(outer)) [inner, outer] = [outer, inner];
    // Some programs write the two places the other way round, so look at whose list each one is in.
    const has = (r, x) => get(r)?.r.includes(x); if (has(outer, a) && !has(inner, a) && !(has(outer, b) && !has(inner, b))) [a, b] = [b, a];
    const A = sized(place(a), unitOf(inner)), B = sized(place(b), unitOf(outer)); moveOf.set(nauo, (p) => mul(B, back(A, p)));
  }
  const roots = new Set(product.keys());
  for (const n of byType.NEXT_ASSEMBLY_USAGE_OCCURRENCE || []) { const e = get(n), w = words(e.s); more(kids, e.r[0], { n, b: e.r[1], title: (w[1] || '').trim() }); roots.delete(e.r[1]); }
  // A face's surface: what kind, where, and its sizes, with a box that holds the face.
  const surface = (n, f, degree) => {
    let e = get(n); while (e && !/^ADVANCED_FACE|^FACE_SURFACE/.test(e.t)) e = get(e.r.at(-1)); const at = e && get(e.r.at(-1)), lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; if (!at) return { kind: 'free' };
    const hold = (p, r = 0) => p.forEach((v, k) => { lo[k] = Math.min(lo[k], (v - r) * f); hi[k] = Math.max(hi[k], (v + r) * f); }), numbers = (x) => (x.s.replace(/'(?:[^']|'')*'/g, '').replace(/#\d+/g, '').match(/-?[\d.]+(?:E[-+]?\d+)?/gi) || []).map(Number);
    const kind = { PLANE: 'plane', CYLINDRICAL_SURFACE: 'cylinder', CONICAL_SURFACE: 'cone', TOROIDAL_SURFACE: 'torus', SPHERICAL_SURFACE: 'sphere' }[at.t], v = kind ? numbers(at) : [], S = { kind: kind || 'free' };
    if (kind) Object.assign(S, { at: sized(place(at.r[0]), f), r: (v[0] || 0) * f, q: kind === 'cone' ? v[1] * degree : (v[1] || 0) * f });
    if (kind === 'sphere' || kind === 'torus') hold(place(at.r[0]).slice(9), v[0] + (v[1] || 0)); else if (/B_SPLINE_SURFACE/.test(at.t + at.s)) { for (const p of at.r) if (get(p)?.t === 'CARTESIAN_POINT') hold(vec(p)); }
    else {
      let open = false; const curve = (n, d = 0) => { const c = get(n); if (!c || d > 4) open = true; else if (c.t === 'LINE') return; else if (c.t === 'CIRCLE' || c.t === 'ELLIPSE') hold(place(c.r[0]).slice(9), Math.max(...numbers(c))); else if (/B_SPLINE_CURVE/.test(c.t + c.s)) { for (const p of c.r) if (get(p)?.t === 'CARTESIAN_POINT') hold(vec(p)); } else if (/^(SURFACE_CURVE|SEAM_CURVE|INTERSECTION_CURVE|TRIMMED_CURVE)$/.test(c.t)) curve(c.r[0], d + 1); else open = true; };
      const walk = (n, d) => { const x = get(n); if (!x || d > 6) return; if (x.t === 'VERTEX_POINT') hold(vec(x.r[0])); else if (x.t === 'EDGE_CURVE') { walk(x.r[0], d + 1); walk(x.r[1], d + 1); curve(x.r[2]); } else if (/LOOP|BOUND|EDGE/.test(x.t)) x.r.forEach((r) => walk(r, d + 1)); };
      e.r.slice(0, -1).forEach((b) => walk(b, 0)); if (open) return S;
    }
    return lo[0] > hi[0] ? S : { ...S, lo, hi };
  };
  const own = new Map();
  const solids = (pd) => {
    if (own.has(pd)) return own.get(pd); const out = [], seen = new Set(), todo = [...(repsOf.get(pd) || [])];
    while (todo.length) {
      const rep = todo.shift(), e = get(rep); if (seen.has(rep) || !e) continue; seen.add(rep); const f = unitOf(rep), degree = degreeOf(rep); todo.push(...(linked.get(rep) || []));
      for (const i of e.r) {
        const s = get(i); if (!s || !/^(MANIFOLD_SOLID_BREP|BREP_WITH_VOIDS|FACETED_BREP|SHELL_BASED_SURFACE_MODEL)$/.test(s.t)) continue;
        const faces = s.r.flatMap((sh) => (/SHELL/.test(get(sh)?.t) ? get(sh).r : [])), tally = new Map();
        for (const f of faces) { const c = colorOf.get(f); if (c) tally.set(c, (tally.get(c) || 0) + 1); }
        // A face without a colour of its own has the solid's.
        const base = colorOf.get(i) || colorOf.get(rep), plain = faces.length - [...tally.values()].reduce((a, b) => a + b, 0); if (plain && base) tally.set(base, (tally.get(base) || 0) + plain);
        const top = [...tally].sort((a, b) => b[1] - a[1])[0], c = top ? top[0] : base;
        // Corners from faces spread over the whole solid, so that they are on no other solid's surface.
        const points = new Map(), dig = (n, d) => { const x = get(n); if (!x || d > 7) return false; if (x.t === 'VERTEX_POINT') { const isNew = !points.has(x.r[0]); if (isNew) points.set(x.r[0], vec(x.r[0])); return isNew; } return /FACE|LOOP|BOUND|EDGE/.test(x.t) && x.r.some((r) => dig(r, d + 1)); };
        for (let n = 0, step = Math.max(1, faces.length / 24); n < faces.length; n += step) dig(faces[Math.floor(n)], 0);
        out.push({ faces: faces.map((n) => ({ color: (colorOf.get(n) || base || c || '0.604,0.627,0.651').split(',').map(Number), ...surface(n, f, degree) })), color: c || null, name: words(s.s)[0] || '', points: [...points.values()].map((p) => p.map((v) => v * f)) });
      }
    }
    own.set(pd, out); return out;
  };
  const list = [];
  const walk = (pd, title, moves, d) => {
    const go = (p) => moves.reduceRight((q, f) => f(q), p), o = go([0, 0, 0]), whole = [[1, 0, 0], [0, 1, 0], [0, 0, 1]].flatMap((v) => go(v).map((c, k) => c - o[k])).concat(o);
    for (const s of solids(pd)) list.push({ faces: s.faces, place: whole, title: title || product.get(pd) || '', product: product.get(pd) || '', color: s.color && s.color.split(',').map(Number), points: s.points.map(go) });
    if (d < 40) for (const k of kids.get(pd) || []) walk(k.b, !k.title || /^NAUO\d*$/.test(k.title) ? product.get(k.b) : k.title, moveOf.has(k.n) ? [...moves, moveOf.get(k.n)] : moves, d + 1);
  };
  for (const r of roots) walk(r, '', [], 0);
  return list;
}
