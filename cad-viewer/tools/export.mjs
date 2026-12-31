#!/usr/bin/env node
// Turns the 3D Builds command's own exports (STL, STEP and body list) into the small
// model file that the fast viewer page loads. No dependencies: Node 18 or later.
//
//   node export.mjs --stl all.stl --step all.step --bodies bodies.txt \
//        --project <root>/project --source <build page link> --out <folder>
//        [--motion motion.json --posed posed.stl]   (both made by refresh.mjs)
import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
import { join } from 'node:path';
import { solidsOf } from './step.mjs';
import { materials } from './motion.mjs';
import { dealFaces } from './paint.mjs';
import { frame, compose, invert, apply, solveMotion, wireStill } from './solve.mjs';

const arg = {};
for (let i = 2; i < process.argv.length; i += 2) arg[process.argv[i].replace(/^--/, '')] = process.argv[i + 1];
const need = (k) => { if (!arg[k]) { console.error('missing --' + k); process.exit(2); } return arg[k]; };

// ---------- the body list ----------
const num = '(-?[\\d.]+(?:e[-+]?\\d+)?)';
const bodyLine = new RegExp(`^"(.+)": about x ${num}\\.\\.${num}, y ${num}\\.\\.${num}, z ${num}\\.\\.${num} mm(?: \\([^)]*\\))?(?:, ${num} mm3)?(?:, ${num} (kg|g|mg))?`);
const bodies = [];
for (const line of readFileSync(need('bodies'), 'utf8').split('\n')) {
  const m = bodyLine.exec(line);
  if (!m) { if (line.trim()) console.warn('skipped a line of the body list:', line.slice(0, 120)); continue; }
  const [x0, x1, y0, y1, z0, z1] = m.slice(2, 8).map(Number);
  bodies.push({
    name: m[1], lo: [x0, y0, z0], hi: [x1, y1, z1], volume: m[8] ? +m[8] : null,
    grams: m[9] ? +m[9] * { kg: 1000, g: 1, mg: 0.001 }[m[10]] : null,
  });
}
if (!bodies.length) { console.error('no bodies in the list'); process.exit(1); }

// ---------- the triangles ----------
const stl = readFileSync(need('stl'));
const triCount = stl.readUInt32LE(80);
if (stl.length < 84 + triCount * 50) { console.error('the STL is cut short'); process.exit(1); }
const tri = new Float32Array(triCount * 9);
{
  const dv = new DataView(stl.buffer, stl.byteOffset, stl.byteLength);
  for (let t = 0, o = 84 + 12, p = 0; t < triCount; t++, o += 14) for (let k = 0; k < 9; k++, o += 4) tri[p++] = dv.getFloat32(o, true);
}

// ---------- which triangles belong to which body ----------
// The STL holds one body after another, with bodies that share a shape together, so the order is not
// quite the list's. Triangles that share an edge belong to one body, which cuts the file into closed
// runs. A body is one or more runs that together fill its listed box and have its listed volume.
const bits = new Uint32Array(tri.buffer), corner = new Int32Array(triCount * 3); let corners = 0;
{
  let size = 1 << 16; while (size < triCount * 1.5) size *= 2;
  const table = new Int32Array(size).fill(-1), first = new Int32Array(triCount * 3);
  for (let c = 0; c < triCount * 3; c++) {
    const i = c * 3; let h = Math.imul(bits[i], 73856093) ^ Math.imul(bits[i + 1], 19349663) ^ Math.imul(bits[i + 2], 83492791); h = (h ^ (h >>> 15)) & (size - 1);
    for (;;) { const v = table[h]; if (v < 0) { table[h] = corners; first[corners] = i; corner[c] = corners++; break; } const j = first[v]; if (tri[j] === tri[i] && tri[j + 1] === tri[i + 1] && tri[j + 2] === tri[i + 2]) { corner[c] = v; break; } h = (h + 1) & (size - 1); }
  }
}
const runs = [];
{
  const head = new Int32Array(corners).fill(-1), next = new Int32Array(triCount * 3), tied = new Int32Array(triCount + 1);
  const ends = (e) => corner[e - (e % 3) + ((e % 3) + 1) % 3];
  for (let t = 0; t < triCount; t++) for (let k = 0; k < 3; k++) {
    const from = corner[t * 3 + k], to = corner[t * 3 + (k + 1) % 3]; if (from === to) continue;
    let e = head[to], before = -1; while (e >= 0 && ends(e) !== from) { before = e; e = next[e]; }
    if (e >= 0) { if (before < 0) head[to] = next[e]; else next[before] = next[e]; const s = (e / 3) | 0; if (s < t) { tied[s + 1]++; tied[t + 1]--; } } else { next[t * 3 + k] = head[from]; head[from] = t * 3 + k; }
  }
  for (let t = 1, from = 0, n = 0; t <= triCount; t++) { if (t < triCount) n += tied[t]; if (t === triCount || n === 0) { runs.push({ start: from, end: t }); from = t; } }
  for (const r of runs) {
    r.lo = [1e9, 1e9, 1e9]; r.hi = [-1e9, -1e9, -1e9]; r.area = [0, 0, 0]; r.vol = 0; r.o = [tri[r.start * 9], tri[r.start * 9 + 1], tri[r.start * 9 + 2]];
    for (let i = r.start * 9; i < r.end * 9; i += 9) {
      for (let c = 0; c < 9; c++) { const k = c % 3, v = tri[i + c]; if (v < r.lo[k]) r.lo[k] = v; if (v > r.hi[k]) r.hi[k] = v; }
      const x = tri[i] - r.o[0], y = tri[i + 1] - r.o[1], z = tri[i + 2] - r.o[2], ax = tri[i + 3] - tri[i], ay = tri[i + 4] - tri[i + 1], az = tri[i + 5] - tri[i + 2], bx = tri[i + 6] - tri[i], by = tri[i + 7] - tri[i + 1], bz = tri[i + 8] - tri[i + 2];
      const nx = (ay * bz - az * by) / 2, ny = (az * bx - ax * bz) / 2, nz = (ax * by - ay * bx) / 2; r.area[0] += nx; r.area[1] += ny; r.area[2] += nz; r.vol += (x * nx + y * ny + z * nz) / 3;
    }
  }
}
const printed = (v) => { const s = String(v), d = s.includes('.') ? s.split('.')[1].length : 0; return Math.max(0.06, 0.6 * 10 ** -d); };
for (const B of bodies) { B.tol = [0, 1, 2].map((k) => Math.max(printed(B.lo[k]), printed(B.hi[k]), (B.hi[k] - B.lo[k]) * 0.008)); B.mid = [0, 1, 2].map((k) => (B.lo[k] + B.hi[k]) / 2); }
const blocks = [];
{
  const left = new Set(bodies.keys()); let loose = 0, last = -1;
  const within = (r, B) => { for (let k = 0; k < 3; k++) if (r.lo[k] < B.lo[k] - B.tol[k] || r.hi[k] > B.hi[k] + B.tol[k]) return false; return true; };
  // The best way for a body to begin at a run: how many runs it takes, and how far off its volume and box are.
  const fits = (from, b) => {
    const B = bodies[b], lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; let vol = 0, best = null;
    for (let n = from; n < runs.length && within(runs[n], B); n++) {
      const r = runs[n]; for (let k = 0; k < 3; k++) { lo[k] = Math.min(lo[k], r.lo[k]); hi[k] = Math.max(hi[k], r.hi[k]); }
      vol += r.vol + [0, 1, 2].reduce((s, k) => s + (r.o[k] - B.mid[k]) * r.area[k], 0) / 3;
      const gap = Math.max(...[0, 1, 2].map((k) => Math.max((lo[k] - B.lo[k]) / B.tol[k], (B.hi[k] - hi[k]) / B.tol[k]))); if (gap > 1) continue;
      const err = B.volume ? Math.max(0, Math.abs(vol - B.volume) - 0.6) / Math.max(B.volume, 1) : 0.005;
      if (!best || err < best.err - 1e-4) best = { b, n: n + 1, err }; if (n - from > 3000) break;
    }
    return best;
  };
  for (let n = 0; n < runs.length;) {
    let pick = null; const alike = last < 0 ? null : bodies[last].volume;
    for (const b of left) { const f = fits(n, b); if (!f) continue; f.rank = Math.min(f.err, 0.5) - (f.err < 0.03 ? (bodies[b].volume === alike ? 0.004 : 0) + (b === last + 1 ? 0.002 : 0) : 0); if (!pick || f.rank < pick.rank) pick = f; }
    if (!pick || pick.err > 0.35) {
      if (blocks.length) { blocks.at(-1).end = runs[n].end; loose++; n++; continue; }   // a piece of the body before
      console.error('the first triangles fit none of the listed bodies'); process.exit(1);
    }
    if (pick.err > 0.05) console.warn(`"${bodies[pick.b].name}": its volume is off by ${(pick.err * 100).toFixed(1)}%`);
    blocks.push({ body: pick.b, start: runs[n].start, end: runs[pick.n - 1].end }); left.delete(pick.b); last = pick.b; n = pick.n;
  }
  if (loose) console.log(`${loose} loose surfaces were kept with the body before them`);
  if (left.size) { console.warn(`${left.size} listed bodies have no triangles:`, [...left].slice(0, 8).map((b) => bodies[b].name).join(', ')); if (left.size > bodies.length * 0.05) { console.error('That is too many, so the viewer was left alone.'); process.exit(1); } }
}

// ---------- titles and colours, from the STEP file ----------
// A solid's corners are also corners of the closed run that was cut from it. A body can hold several solids, and a solid can have
// faces of several colours, so each triangle finds its own colour.
const paints = [], paintOf = (c) => { const h = hex(c); let i = paints.indexOf(h); if (i < 0) i = paints.push(h) - 1; return i; };
const hex = (c) => '#' + (c || [0.604, 0.627, 0.651]).map((v) => Math.round(Math.min(1, Math.max(0, v)) * 255).toString(16).padStart(2, '0')).join('');
if (arg.step && existsSync(arg.step)) {
  const solids = solidsOf(arg.step), CELL = 0.05, NEAR = 0.02, book = new Map(), sieve = new Uint8Array(1 << 24), where = (x, y, z) => (Math.imul(x, 73856093) ^ Math.imul(y, 19349663) ^ Math.imul(z, 83492791)) >>> 0, points = [];
  solids.forEach((s, n) => { s.found = new Map(); for (const p of s.points) {
    const id = points.push({ s, p, last: -1 }) - 1, side = p.map((v) => [...new Set([Math.floor((v - NEAR) / CELL), Math.floor((v + NEAR) / CELL)])]);
    for (const x of side[0]) for (const y of side[1]) for (const z of side[2]) { const h = where(x, y, z), l = book.get(h); if (l) l.push(id); else book.set(h, [id]); sieve[h & 0xffffff] = 1; }
  } });
  runs.forEach((r, n) => { for (let i = r.start * 9; i < r.end * 9; i += 3) {
    const h = where(Math.floor(tri[i] / CELL), Math.floor(tri[i + 1] / CELL), Math.floor(tri[i + 2] / CELL)); if (!sieve[h & 0xffffff]) continue;
    for (const id of book.get(h) || []) { const q = points[id]; if (q.last === n || Math.abs(q.p[0] - tri[i]) > NEAR || Math.abs(q.p[1] - tri[i + 1]) > NEAR || Math.abs(q.p[2] - tri[i + 2]) > NEAR) continue; q.last = n; q.s.found.set(n, (q.s.found.get(n) || 0) + 1); }
  } });
  let lost = 0; for (const s of solids) {
    const all = [...s.found].sort((a, b) => b[1] - a[1]), best = all.find(([n, c]) => c === all[0][1] && !runs[n].solid) || all[0]; if (!best || best[1] < Math.max(1, s.points.length * 0.6)) { lost++; continue; }
    // What is left of its corners belongs to the walls of a hollow inside it.
    for (const [n, c] of all) if (n === best[0] || (c > 2 && c + best[1] <= s.points.length)) if (!runs[n].solid) runs[n].solid = s;
  }
  const dealt = new Map(); let blur = 0, many = 0, bare = 0, at = 0;
  for (const B of blocks) {
    while (runs[at].start < B.start) at++; const own = []; for (let n = at; n < runs.length && runs[n].start < B.end; n++) own.push(runs[n]);
    const size = (r) => r.end - r.start, lead = own.filter((r) => r.solid).sort((a, b) => size(b) - size(a))[0]; if (!lead) { bare++; continue; }
    B.title = lead.solid.title; B.product = lead.solid.product; const paint = new Uint16Array(B.end - B.start), area = new Map(), face = new Int32Array(B.end - B.start).fill(-1); B.face = face; B.surf = []; let last = lead.solid;
    for (const r of own) {
      const s = r.solid || last, from = r.start - B.start; last = s; paint.fill(paintOf(s.color), from, r.end - B.start);
      if (s.faces && r.solid) {
        const key = `${size(r)} ${Math.round(r.vol)}`, kept = dealt.get(s.faces) || new Map(); dealt.set(s.faces, kept); let d = kept.get(key); if (!d) kept.set(key, d = dealFaces(s, tri, r.start, r.end));
        if (d.off > 0.2) { blur++; continue; } const base = B.surf.length; for (const f of s.faces) B.surf.push(f.at ? { ...f, at: compose(s.place, f.at) } : f); for (let t = 0; t < d.face.length; t++) { paint[from + t] = paintOf(s.faces[d.face[t]].color); face[from + t] = base + d.face[t]; }
      }
    }
    for (let t = 0; t < paint.length; t++) { const i = (B.start + t) * 9, ax = tri[i + 3] - tri[i], ay = tri[i + 4] - tri[i + 1], az = tri[i + 5] - tri[i + 2], bx = tri[i + 6] - tri[i], by = tri[i + 7] - tri[i + 1], bz = tri[i + 8] - tri[i + 2]; area.set(paint[t], (area.get(paint[t]) || 0) + Math.hypot(ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx)); }
    // The colour that covers most is the part's own. The rest are marked on their triangles.
    const main = [...area].sort((a, b) => b[1] - a[1])[0][0]; B.color = paints[main]; if (area.size > 1) { many++; B.paint = paint.map((v) => (v === main ? 0 : v + 1)); }
  }
  console.log(`${many} parts have several colors${blur ? `, and ${blur} solids could not be split into their faces` : ''}`);
  if (bare) console.log(`${bare} of ${blocks.length} bodies got no title from the STEP file`); if (lost) console.log(`${lost} of ${solids.length} solids in the STEP file match no body`);
}

// A thin tube's corners can miss the STEP file's by a hair. Such a part takes its color and title from its own part file.
if (arg.project) { const own = materials(arg.project, 'main.asm', /^[ \t]*color[ \t]+"(#[0-9a-f]{6})"/im), called = materials(arg.project, 'main.asm', /^[ \t]*part[ \t]+"([^"]*)"/m); let n = 0; for (const B of blocks) if (!B.color) { const c = own(bodies[B.body].name); if (c) { B.color = c.toLowerCase(); B.title ||= called(bodies[B.body].name); n++; } } if (n) console.log(`${n} bodies took their color from their part file`); }

// ---------- clear materials ----------
// Polycarbonate is shown as dark gray glass at 25 % opacity. A dark color in the part file is kept, and a light one from before is not.
const CLEAR = [{ is: /^poly-?carb|^lexan\b|^makrolon\b/i, alpha: 0.25, color: '#3a3d42' }], materialOf = arg.project ? materials(arg.project) : () => '';
const bright = (c) => 0.3 * parseInt(c.slice(1, 3), 16) + 0.59 * parseInt(c.slice(3, 5), 16) + 0.11 * parseInt(c.slice(5, 7), 16);
const look = (name, color) => { const m = materialOf(name), C = CLEAR.find((c) => c.is.test(m)); return C ? { color: bright(color) > 110 ? C.color : color, alpha: C.alpha } : { color }; };

// ---------- one mesh for each different part ----------
// Two bodies are the same part when a turn and a shift take every triangle of one onto the other.
const kinds = [], parts = [], alike = new Map();
const point = (i) => [tri[i], tri[i + 1], tri[i + 2]];
for (const B of blocks) {
  const s = B.start * 9, n = (B.end - B.start) * 9, L = bodies[B.body];
  // Three far-apart corners give the turn. The same three are used on every copy.
  const key = `${n} ${Math.round(Math.log(Math.max(L.volume || 1, 1)) * 200)}`; let kind = -1, m = null;
  for (const near of [0, -1, 1]) for (const k of alike.get(`${n} ${Math.round(Math.log(Math.max(L.volume || 1, 1)) * 200) + near}`) || []) {
    if (kind >= 0) break; const K = kinds[k], T = frame(K.picks.map((i) => point(s + i))); if (!T) continue; let same = (K.paint?.length ?? 0) === (B.paint?.length ?? 0) && (!K.paint || K.paint.every((v, i) => v === B.paint[i])); const F = compose(T, K.inv), step = Math.max(3, Math.floor(n / 1800) * 3);
    for (let i = 0; i < n && same; i += step) { const q = apply(F, [K.local[i] + K.o[0], K.local[i + 1] + K.o[1], K.local[i + 2] + K.o[2]]); same = Math.abs(q[0] - tri[s + i]) < 0.02 && Math.abs(q[1] - tri[s + i + 1]) < 0.02 && Math.abs(q[2] - tri[s + i + 2]) < 0.02; }
    if (same) { kind = k; const o = apply(F, K.o); m = [...F.slice(0, 9), ...o]; }
  }
  if (kind < 0) {
    const o = point(s); let a = 0, b = 0, d = -1; for (let i = 0; i < n; i += 3) { const q = (tri[s + i] - o[0]) ** 2 + (tri[s + i + 1] - o[1]) ** 2 + (tri[s + i + 2] - o[2]) ** 2; if (q > d) { d = q; a = i; } }
    const A = point(s + a), e = [0, 1, 2].map((k) => (A[k] - o[k]) / Math.sqrt(d || 1)); d = -1;
    for (let i = 0; i < n; i += 3) { const v = [tri[s + i] - o[0], tri[s + i + 1] - o[1], tri[s + i + 2] - o[2]], h = v[0] * e[0] + v[1] * e[1] + v[2] * e[2], q = v[0] ** 2 + v[1] ** 2 + v[2] ** 2 - h * h; if (q > d) { d = q; b = i; } }
    const local = new Float32Array(n), mid = L.mid.slice(); for (let i = 0; i < n; i++) local[i] = tri[s + i] - mid[i % 3];
    const T = frame([o, A, point(s + b)]); kind = kinds.length; kinds.push({ local, o: mid, picks: [0, a, b], inv: T && invert(T), paint: B.paint, face: B.face, surf: B.surf });
    if (T) alike.set(key, [...(alike.get(key) || []), kind]); m = [1, 0, 0, 0, 1, 0, 0, 0, 1, ...mid];
  }
  B.part = { at: B.body, name: L.name, title: B.title || '', kind, ...look(L.name, B.color || hex()), m: m.map((v, i) => +v.toFixed(i < 9 ? 7 : 4)), grams: L.grams, size: [0, 1, 2].map((k) => +(L.hi[k] - L.lo[k]).toFixed(3)) }; parts.push(B.part);
}

// ---------- the joints ----------
let joints = [], poses = [], fuel, layers, cables;
if (arg.motion && arg.posed && existsSync(arg.posed)) ({ joints, poses, fuel, layers, cables } = solveMotion(arg, blocks, bodies, tri, triCount));
else if (arg.project) ({ layers, cables } = wireStill(arg.project, blocks, bodies));

parts.sort((a, b) => a.at - b.at); for (const p of parts) delete p.at;

// ---------- weld, find sharp edges, pack ----------
const SHARP = Math.cos((28 * Math.PI) / 180), FINE = 4094;   // FINE: steps of a normal, an even number so that straight up is exact
const chunks = []; let bytes = 0, triOut = 0, facesOut = 0;
const push = (u8) => { chunks.push(u8); bytes += u8.length; };
const planes = (arr, size) => { const n = arr.length, out = new Uint8Array(n * size); for (let i = 0; i < n; i++) for (let s = 0; s < size; s++) out[s * n + i] = (arr[i] >>> (8 * s)) & 255; return out; };
const zig = (v) => (v << 1) ^ (v >> 31);
const octal = (x, y, z, fine) => { const s = Math.abs(x) + Math.abs(y) + Math.abs(z) || 1; let u = x / s, v = y / s; if (z < 0) { const a = (1 - Math.abs(v)) * (u >= 0 ? 1 : -1), b = (1 - Math.abs(u)) * (v >= 0 ? 1 : -1); u = a; v = b; } return [Math.round((u * 0.5 + 0.5) * fine), Math.round((v * 0.5 + 0.5) * fine)]; };
// The sides that two triangles share, as a flat list of point, point, triangle, triangle.
function edgesOf(P, live, points) {
  const head = new Int32Array(points).fill(-1), next = new Int32Array(P.length), out = [];
  for (const t of live) for (let c = 0; c < 3; c++) {
    const a = P[t * 3 + c], b = P[t * 3 + ((c + 1) % 3)]; let e = head[b], before = -1; while (e >= 0 && P[e - (e % 3) + ((e % 3) + 1) % 3] !== a) { before = e; e = next[e]; }
    if (e >= 0) { if (before < 0) head[b] = next[e]; else next[before] = next[e]; out.push(a, b, t, (e / 3) | 0); } else { next[t * 3 + c] = head[a]; head[a] = t * 3 + c; }
  }
  return out;
}
const TYPES = { plane: 1, cylinder: 2, cone: 3, sphere: 4, torus: 5 };
// Gives each triangle the number of its face. Triangles that the STEP file says nothing of are parted at the sharp sides.
function facesOf(K, pair, live, FN, area) {
  const n = FN.length / 3, base = K.surf?.length || 0, up = Int32Array.from({ length: base + n }, (_, i) => i), top = (i) => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; }, of = (t) => (K.face && K.face[t] >= 0 ? K.face[t] : base + t);
  const same = (a, b) => { const A = K.surf[a], B = K.surf[b]; if (A === B) return true; if (!A.at || A.kind !== B.kind || A.kind === 'plane' || Math.abs(A.r - B.r) > 1e-3 || Math.abs(A.q - B.q) > 1e-3) return false; const d = [0, 1, 2].map((k) => B.at[9 + k] - A.at[9 + k]), z = A.at.slice(6, 9), along = d[0] * z[0] + d[1] * z[1] + d[2] * z[2], far = Math.hypot(...d), turn = Math.abs(z[0] * B.at[6] + z[1] * B.at[7] + z[2] * B.at[8]); return A.kind === 'sphere' ? far < 2e-3 : turn > 0.999999 && (A.kind === 'cylinder' ? far * far - along * along < 4e-6 : far < 2e-3); };
  for (let i = 0; i < pair.length; i += 4) {
    const t = pair[i + 2], o = pair[i + 3], a = of(t), b = of(o), A = top(a), B = top(b); if (A === B) continue;
    const bend = FN[t * 3] * FN[o * 3] + FN[t * 3 + 1] * FN[o * 3 + 1] + FN[t * 3 + 2] * FN[o * 3 + 2];
    if (a >= base && b >= base ? bend > SHARP || area[t] < 1e-7 || area[o] < 1e-7 : a < base && b < base ? bend > SHARP && same(a, b) : false) up[A] = B;
  }
  const names = new Map(), face = new Int32Array(n), surf = [], flat = [];
  for (const t of live) { const r = top(of(t)); let f = names.get(r); if (f === undefined) { names.set(r, f = surf.length); surf.push(r < base ? K.surf[r] : null); } face[t] = f; }
  for (const t of live) { const f = face[t], v = [FN[t * 3], FN[t * 3 + 1], FN[t * 3 + 2]]; if (!surf[f]) { if (flat[f] === undefined) flat[f] = v; else if (flat[f] && flat[f][0] * v[0] + flat[f][1] * v[1] + flat[f][2] * v[2] < 0.99999) flat[f] = null; } }
  return { face, surf: surf.map((s, f) => (s ? { type: s.at ? TYPES[s.kind] : 0, r: s.r, axis: s.at?.slice(6, 9), point: s.at?.slice(9).map((v, k) => v - K.o[k]) } : { type: flat[f] ? 1 : 0 })) };
}
function chainsOf(pair, face, P, points) {
  const list = [], many = new Uint8Array(points), at = new Map(), out = [];
  for (let i = 0; i < pair.length; i += 4) { const a = face[pair[i + 2]], b = face[pair[i + 3]]; if (a === b) continue; const n = list.push({ p: pair[i], q: pair[i + 1], a: Math.min(a, b), b: Math.max(a, b) }) - 1; for (const v of [pair[i], pair[i + 1]]) { if (many[v] < 9) many[v]++; const l = at.get(v); if (l) l.push(n); else at.set(v, [n]); } }
  const used = new Uint8Array(list.length), on = (v, s) => (many[v] !== 2 ? -1 : at.get(v).find((n) => !used[n] && list[n].a === s.a && list[n].b === s.b) ?? -1);
  const walk = (n, from) => { const s = list[n], row = [from]; let v = from; while (n >= 0) { used[n] = 1; const L = list[n]; v = L.p === v ? L.q : L.p; row.push(v); n = on(v, s); } out.push({ points: row, a: s.a, b: s.b }); };
  const open = (v, s) => many[v] !== 2 || at.get(v).some((n) => list[n].a !== s.a || list[n].b !== s.b);
  list.forEach((s, n) => { if (used[n]) return; if (open(s.p, s)) walk(n, s.p); else if (open(s.q, s)) walk(n, s.q); }); list.forEach((s, n) => { if (!used[n]) walk(n, s.p); });
  return out;
}
for (const K of kinds) {
  const L = K.local, nt = L.length / 9, lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9];
  for (let i = 0; i < L.length; i++) { const k = i % 3; if (L[i] < lo[k]) lo[k] = L[i]; if (L[i] > hi[k]) hi[k] = L[i]; }
  const span = Math.max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2], 1e-6), q = 65535 / span;
  const Q = new Uint16Array(L.length); for (let i = 0; i < L.length; i++) Q[i] = Math.round((L[i] - lo[i % 3]) * q);
  // points
  const pid = new Map(), P = new Uint32Array(nt * 3);
  for (let i = 0; i < nt * 3; i++) { const key = Q[i * 3] * 4294967296 + Q[i * 3 + 1] * 65536 + Q[i * 3 + 2]; let v = pid.get(key); if (v === undefined) pid.set(key, v = pid.size); P[i] = v; }
  // face normals from the exact points
  const FN = new Float32Array(nt * 3), area = new Float32Array(nt), live = [];
  for (let t = 0; t < nt; t++) {
    const o = t * 9, ax = L[o + 3] - L[o], ay = L[o + 4] - L[o + 1], az = L[o + 5] - L[o + 2], bx = L[o + 6] - L[o], by = L[o + 7] - L[o + 1], bz = L[o + 8] - L[o + 2];
    const x = ay * bz - az * by, y = az * bx - ax * bz, z = ax * by - ay * bx, l = Math.hypot(x, y, z);
    area[t] = l; if (l > 0) { FN[t * 3] = x / l; FN[t * 3 + 1] = y / l; FN[t * 3 + 2] = z / l; }
    if (P[t * 3] !== P[t * 3 + 1] && P[t * 3 + 1] !== P[t * 3 + 2] && P[t * 3] !== P[t * 3 + 2]) live.push(t);
  }
  const pair = edgesOf(P, live, pid.size), { face, surf } = facesOf(K, pair, live, FN, area);
  live.sort((a, b) => face[a] - face[b] || a - b);
  // corner normals: average the neighbours that bend less than the sharp angle
  const around = Array.from({ length: pid.size }, () => []);
  for (const t of live) for (let c = 0; c < 3; c++) around[P[t * 3 + c]].push(t);
  const vid = new Map(), pos = [], nor = [], idx = [], dyes = [];
  const anyOf = new Uint32Array(pid.size);
  for (const t of live) for (let c = 0; c < 3; c++) {
    const p = P[t * 3 + c]; let x = 0, y = 0, z = 0;
    for (const o of around[p]) { const d = FN[t * 3] * FN[o * 3] + FN[t * 3 + 1] * FN[o * 3 + 1] + FN[t * 3 + 2] * FN[o * 3 + 2]; if (o === t || d > SHARP) { x += FN[o * 3] * area[o]; y += FN[o * 3 + 1] * area[o]; z += FN[o * 3 + 2] * area[o]; } }
    const l = Math.hypot(x, y, z) || 1, [u, v] = octal(x / l, y / l, z / l, FINE), dye = K.paint ? K.paint[t] : 0, key = `${dye} ${p} ${u} ${v}`;
    let i = vid.get(key);
    if (i === undefined) { vid.set(key, i = vid.size); const s = (t * 3 + c) * 3; pos.push(Q[s], Q[s + 1], Q[s + 2]); nor.push(u, v); if (K.paint) dyes.push(dye); anyOf[p] = i; }
    idx.push(i);
  }
  // Each line is where two faces meet, from one corner of the part to the next, and carries the numbers of its two faces.
  const chains = chainsOf(pair, face, P, pid.size), lines = chains.flatMap((c) => c.points.map((p) => anyOf[p])), ends = chains.map((c) => c.points.length), sides = [...chains.map((c) => c.a), ...chains.map((c) => c.b)];
  const counts = new Uint32Array(surf.length); for (const t of live) counts[face[t]]++;
  const nv = pos.length / 3;
  const dp = new Int32Array(pos.length); for (let k = 0; k < 3; k++) for (let i = 0, last = 0; i < nv; i++) { dp[k * nv + i] = zig(pos[i * 3 + k] - last); last = pos[i * 3 + k]; }
  const dn = new Int32Array(nor.length); for (let k = 0; k < 2; k++) for (let i = 0, last = 0; i < nv; i++) { dn[k * nv + i] = zig(nor[i * 2 + k] - last); last = nor[i * 2 + k]; }
  const di = new Uint32Array(idx.length); for (let i = 0, top = 0; i < idx.length; i++) { di[i] = top - idx[i]; if (idx[i] === top) top++; }
  const dl = new Int32Array(lines.length); for (let i = 0, last = 0; i < lines.length; i++) { dl[i] = zig(lines[i] - last); last = lines[i]; }
  K.meta = { ...(K.paint && { c: 1 }), v: nv, i: idx.length, l: lines.length, e: chains.length, f: surf.length, lo: lo.map((x) => +x.toFixed(5)), s: +(span / 65535).toPrecision(9) };
  triOut += idx.length / 3;
  push(planes(dp, 3)); push(planes(dn, 2)); push(planes(di, 3)); push(planes(dl, 3)); if (K.paint) push(planes(Uint16Array.from(dyes), 2));
  push(planes(Uint32Array.from(ends), 3)); push(planes(Uint32Array.from(sides), 3)); push(planes(counts, 3)); push(Uint8Array.from(surf, (f) => f.type));
  // A round face also has a point on its axis, the axis and the radius, for measuring.
  const round = surf.filter((f) => f.type > 1), real = new Float32Array(round.length * 4), axes = new Uint16Array(round.length * 2); round.forEach((f, i) => { [...f.point, f.r].forEach((v, k) => { real[k * round.length + i] = v; }); const [u, v] = octal(...f.axis, 65534); axes[i] = u; axes[round.length + i] = v; });
  push(planes(new Uint32Array(real.buffer), 4)); push(planes(axes, 2)); facesOut += surf.length;
}
const raw = new Uint8Array(bytes); { let o = 0; for (const c of chunks) { raw.set(c, o); o += c.length; } }
const packed = gzipSync(raw, { level: 9 });

// ---------- the text beside it ----------
const readJson = (f) => { try { return JSON.parse(readFileSync(join(arg.project, f), 'utf8')); } catch { return {}; } };
const design = arg.project ? readJson('design.json') : {}, change = arg.project ? readJson('change.json') : {};
const out = need('out'); mkdirSync(out, { recursive: true });
const model = {
  format: 3, title: String(arg.title || design.title || 'CAD build'), source: arg.source || '', units: design.units || 'engineering',
  savedAt: (arg.at ? new Date(arg.at) : new Date()).toISOString(), change: { title: String(change.title || ''), reason: String(change.reason || '') },
  bytes: raw.length, packed: Math.ceil(packed.length / 3) * 4, triangles: triOut, up: design.up === 'y' ? 'y' : 'z',
  joints, poses, fuel, layers: layers?.length ? layers : undefined, cables: cables?.length ? cables : undefined, paints, kinds: kinds.map((k) => k.meta), parts,
};
writeFileSync(join(out, 'model.json'), '[\n' + [JSON.stringify({ ...model, kinds: undefined, parts: undefined }), JSON.stringify({ kinds: model.kinds }), ...parts.map((p) => JSON.stringify(p))].join(',\n') + '\n]\n');
writeFileSync(join(out, 'model.bin.txt'), packed.toString('base64'));
console.log(`${parts.length} parts, ${kinds.length} different, ${triOut} triangles, ${facesOut} faces, ${(packed.length / 1e6).toFixed(2)} MB packed`);
