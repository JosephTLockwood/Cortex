#!/usr/bin/env node
// Makes a light copy of a viewer's shapes, for phones. A phone gives a page far less memory than a computer does, and it closes
// a page that takes too much. refresh.mjs runs this by itself. To run it on model files that are already there:
//
//   node light.mjs <folder with model.json and model.bin.txt>
//
// It writes light.json, light.bin.txt and detail.bin.txt beside them. Points are taken away where the surface stays within a small distance of
// where it was. Flat faces stay exactly flat, corners stay where they are, and every face and edge keeps its number, so that
// measuring still works. Volume, area and the like are those of the full shapes.
import { gzipSync, gunzipSync } from 'node:zlib';
import { readFileSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const MOST = 650e3, DRAWN = 1500e3, WAYS = [0.15, 0.3, 0.5, 0.8, 1.2, 2];   // triangles in the file, triangles on the screen, and how far a surface may move (mm)
const mark32 = (s) => { let h = 2166136261; for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619); return h >>> 0; };   // the same as in the viewer
const zig = (v) => (v << 1) ^ (v >> 31), unzig = (v) => (v >>> 1) ^ -(v & 1);
const planes = (arr, size) => { const n = arr.length, out = new Uint8Array(n * size); for (let i = 0; i < n; i++) for (let s = 0; s < size; s++) out[s * n + i] = (arr[i] >>> (8 * s)) & 255; return out; };
const unoct = (x, y) => { let z = 1 - Math.abs(x) - Math.abs(y); if (z < 0) [x, y] = [(1 - Math.abs(y)) * (x < 0 ? -1 : 1), (1 - Math.abs(x)) * (y < 0 ? -1 : 1)]; const l = Math.hypot(x, y, z) || 1; return [x / l, y / l, z / l]; };

// The shapes as export.mjs packed them.
function open(kinds, raw) {
  let o = 0; const p3 = (n) => { const a = o; o += 3 * n; return (i) => raw[a + i] | (raw[a + n + i] << 8) | (raw[a + 2 * n + i] << 16); };
  const all = kinds.map((k) => { const from = o;
    const n = k.v, P = p3(n * 3), pos = new Int32Array(n * 3), nor = new Int32Array(n * 2), idx = new Uint32Array(k.i), line = new Uint32Array(k.l);
    for (let c = 0; c < 3; c++) for (let i = 0, last = 0; i < n; i++) pos[i * 3 + c] = last += unzig(P(c * n + i));
    for (let c = 0; c < 2; c++) for (let i = 0, last = 0; i < n; i++) nor[i * 2 + c] = last += unzig(raw[o + c * n + i] | (raw[o + (c + 2) * n + i] << 8)); o += 4 * n;
    const I = p3(k.i); for (let i = 0, top = 0; i < k.i; i++) { const d = I(i); idx[i] = top - d; if (!d) top++; } const E = p3(k.l); for (let i = 0, last = 0; i < k.l; i++) line[i] = last += unzig(E(i));
    const dye = k.c ? Uint16Array.from({ length: n }, (_, i) => raw[o + i] | (raw[o + n + i] << 8)) : null; if (k.c) o += 2 * n;
    const e = p3(k.e), sides = p3(2 * k.e), f = p3(k.f), ends = Array.from({ length: k.e }, (_, i) => e(i)), side = Array.from({ length: 2 * k.e }, (_, i) => sides(i)), counts = Array.from({ length: k.f }, (_, i) => f(i));
    const type = raw.subarray(o, o + k.f); o += k.f; let round = 0; for (const t of type) if (t > 1) round++; const tail = raw.subarray(o, o + 20 * round); o += 20 * round;
    return { own: raw.subarray(from, o), meta: k, n, pos, nor, idx, line, dye, ends, side, counts, type, tail };
  });
  if (o !== raw.length) throw Error('model.bin.txt does not match model.json'); return all;
}
// The same sums as in the viewer's Mass tool, over the full shape.
function bodyOf(K) {
  const { pos: P, idx: X, n } = K, s = K.meta.s, top = [0, 0, 0]; for (let i = 0; i < P.length; i++) if (P[i] > top[i % 3]) top[i % 3] = P[i]; const m = top.map((v) => v / 2), N = new Float32Array(n * 3); let V = 0, A = 0, x = 0, y = 0, z = 0, xx = 0, yy = 0, zz = 0, xy = 0, xz = 0, yz = 0, dV = 0, dA = 0;
  for (let i = 0; i < n; i++) N.set(unoct(K.nor[i * 2] / 2047 - 1, K.nor[i * 2 + 1] / 2047 - 1), i * 3);
  for (let t = 0; t < X.length; t += 3) {
    const i = X[t] * 3, j = X[t + 1] * 3, l = X[t + 2] * 3, ax = (P[i] - m[0]) * s, ay = (P[i + 1] - m[1]) * s, az = (P[i + 2] - m[2]) * s, bx = (P[j] - m[0]) * s, by = (P[j + 1] - m[1]) * s, bz = (P[j + 2] - m[2]) * s, cx = (P[l] - m[0]) * s, cy = (P[l + 1] - m[1]) * s, cz = (P[l + 2] - m[2]) * s;
    const v = (ax * (by * cz - bz * cy) + ay * (bz * cx - bx * cz) + az * (bx * cy - by * cx)) / 6, X4 = ax + bx + cx, Y4 = ay + by + cy, Z4 = az + bz + cz, w = v / 20; V += v; x += (v * X4) / 4; y += (v * Y4) / 4; z += (v * Z4) / 4;
    xx += w * (X4 * X4 + ax * ax + bx * bx + cx * cx); yy += w * (Y4 * Y4 + ay * ay + by * by + cy * cy); zz += w * (Z4 * Z4 + az * az + bz * bz + cz * cz); xy += w * (X4 * Y4 + ax * ay + bx * by + cx * cy); xz += w * (X4 * Z4 + ax * az + bx * bz + cx * cz); yz += w * (Y4 * Z4 + ay * az + by * bz + cy * cz);
    const ux = bx - ax, uy = by - ay, uz = bz - az, vx = cx - ax, vy = cy - ay, vz = cz - az, a = Math.hypot(uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx) / 2; A += a;
    let sag = 0, most = 0; for (const [p, q, L] of [[i, j, Math.hypot(ux, uy, uz)], [i, l, Math.hypot(vx, vy, vz)], [j, l, Math.hypot(cx - bx, cy - by, cz - bz)]]) { const d = Math.hypot(N[p] - N[q], N[p + 1] - N[q + 1], N[p + 2] - N[q + 2]); if (d > 0.003) { sag = Math.max(sag, (L * d) / 8); most = Math.max(most, d); } } dV += (a * sag * 2) / 3; dA += (a * most * most) / 24;
  }
  const f = V < 0 ? -1 : 1; V *= f; const c = V > 1e-9 ? [(f * x) / V, (f * y) / V, (f * z) / V] : [0, 0, 0], sum = (q, a, b) => f * q - V * c[a] * c[b];
  return { top, body: [V, A, dV, dA, ...c.map((v, a) => K.meta.lo[a] + m[a] * s + v), sum(xx, 0, 0), sum(xy, 0, 1), sum(xz, 0, 2), sum(yy, 1, 1), sum(yz, 1, 2), sum(zz, 2, 2)].map((v) => +v.toPrecision(9)) };
}

// The area of every face and the length of every edge, worked out as the viewer's Measure tool does it: triangles on a round face count as bent.
function areasOf(K, idx, counts) {
  const { pos: P, type, tail } = K, s = K.meta.s, lo = K.meta.lo, round = []; type.forEach((t, f) => { if (t > 1) round.push(f); }); const R = round.length, word = new DataView(new ArrayBuffer(4)), real = (i) => { for (let b = 0; b < 4; b++) word.setUint8(b, tail[b * 4 * R + i]); return word.getFloat32(0, true); }, half = (i) => (tail[16 * R + i] | (tail[18 * R + i] << 8)) / 32767 - 1, order = new Map(round.map((f, i) => [f, i])); let t = 0;
  return counts.map((c, f) => {
    let area = 0; const bent = type[f] === 2 && order.get(f), at = type[f] === 2 && [real(bent), real(R + bent), real(2 * R + bent)], r = at && real(3 * R + bent);
    for (let i = 0; i < c; i++, t++) {
      const p = [0, 1, 2].map((q) => [0, 1, 2].map((a) => lo[a] + P[idx[t * 3 + q] * 3 + a] * s)), u = p[1].map((v, a) => v - p[0][a]), v = p[2].map((w, a) => w - p[0][a]), n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], l = Math.hypot(...n); if (l < 1e-9) continue; let a = l / 2;
      if (at) { const flat = Math.abs(n.reduce((m, w, q) => m + w * (p[0][q] - at[q]), 0)) / l / r, h = Math.acos(Math.min(1, flat)); if (h > 1e-6) a *= h / Math.sin(h); } area += a;
    } return area;
  });
}
function runsOf(K, line, ends) { const P = K.pos; let o = 0; return ends.map((e) => { let l = 0; for (let i = o + 1; i < o + e; i++) l += Math.hypot(...[0, 1, 2].map((a) => P[line[i] * 3 + a] - P[line[i - 1] * 3 + a])); o += e; return l; }); }
const share = (full, thin) => Uint32Array.from(full, (v, i) => { const q = v / thin[i]; return Math.abs(q - 1) < 1e-6 || !(q > 0 && q < 4) ? 4e6 : Math.round(q * 4e6); });

// Takes points away, one after the other. A point goes onto one of its neighbours. A point inside a face can go anywhere on that
// face, one on an edge only along that edge, and one where three faces meet stays.
class Thin {
  constructor(K) {
    this.K = K; const { pos, idx, dye, n } = K, nt = idx.length / 3, s = K.meta.s, seat = new Map(), at = new Uint32Array(n), P = [];
    for (let v = 0; v < n; v++) { const key = pos[v * 3] * 4294967296 + pos[v * 3 + 1] * 65536 + pos[v * 3 + 2]; let p = seat.get(key); if (p === undefined) { seat.set(key, p = seat.size); P.push(pos[v * 3] * s, pos[v * 3 + 1] * s, pos[v * 3 + 2] * s); } at[v] = p; }
    this.P = Float64Array.from(P); const np = this.np = seat.size; this.at = at; this.W = Uint32Array.from(idx); this.T = Uint32Array.from(idx, (v) => at[v]); this.live = new Uint8Array(nt).fill(1); this.gone = new Uint8Array(np); this.held = new Uint8Array(np); this.Q = new Float64Array(np * 10);
    this.face = new Float64Array(nt); { let t = 0; K.counts.forEach((c, f) => { for (let i = 0; i < c; i++, t++) this.face[t] = f + (dye ? dye[idx[t * 3]] * 16777216 : 0); }); }
    const near = this.near = Array.from({ length: np }, () => []), { T, Q } = this;
    for (let t = 0; t < nt; t++) {
      const a = T[t * 3], b = T[t * 3 + 1], c = T[t * 3 + 2]; if (a === b || b === c || a === c) { this.live[t] = 0; continue; } near[a].push(t); near[b].push(t); near[c].push(t);
      const N = this.normal(a, b, c), l = Math.hypot(...N); if (l < 1e-12) continue; const [x, y, z] = N.map((v) => v / l), d = -(x * this.P[a * 3] + y * this.P[a * 3 + 1] + z * this.P[a * 3 + 2]), q = [x * x, x * y, x * z, x * d, y * y, y * z, y * d, z * z, z * d, d * d]; for (const p of [a, b, c]) for (let k = 0; k < 10; k++) Q[p * 10 + k] += q[k];
    }
    let o = 0; for (const e of K.ends) { this.held[at[K.line[o]]] = 1; this.held[at[K.line[o + e - 1]]] = 1; o += e; }
    this.count = 0; for (const x of this.live) this.count += x;
  }
  normal(a, b, c) { const P = this.P, ux = P[b * 3] - P[a * 3], uy = P[b * 3 + 1] - P[a * 3 + 1], uz = P[b * 3 + 2] - P[a * 3 + 2], vx = P[c * 3] - P[a * 3], vy = P[c * 3 + 1] - P[a * 3 + 1], vz = P[c * 3 + 2] - P[a * 3 + 2]; return [uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx]; }
  cost(u, v) { const Q = this.Q, P = this.P, x = P[v * 3], y = P[v * 3 + 1], z = P[v * 3 + 2], i = u * 10; return Q[i] * x * x + 2 * Q[i + 1] * x * y + 2 * Q[i + 2] * x * z + 2 * Q[i + 3] * x + Q[i + 4] * y * y + 2 * Q[i + 5] * y * z + 2 * Q[i + 6] * y + Q[i + 7] * z * z + 2 * Q[i + 8] * z + Q[i + 9]; }
  // Whether u may go onto v: the surface keeps its sheets and its edges, and no triangle turns over.
  fits(u, v, faces) {
    const { T, near, face } = this, both = []; for (const t of near[u]) if (T[t * 3] === v || T[t * 3 + 1] === v || T[t * 3 + 2] === v) both.push(t);
    if (both.length !== 2 || (faces.size === 2 ? face[both[0]] === face[both[1]] : false)) return null; const ring = new Set(); for (const t of near[v]) for (let c = 0; c < 3; c++) ring.add(T[t * 3 + c]); let shared = 0; const mine = new Set(); for (const t of near[u]) for (let c = 0; c < 3; c++) { const p = T[t * 3 + c]; if (p !== u && p !== v && !mine.has(p)) { mine.add(p); if (ring.has(p)) shared++; } } if (shared !== 2) return null;
    for (const t of near[u]) { if (both.includes(t)) continue; const a = T[t * 3], b = T[t * 3 + 1], c = T[t * 3 + 2], A = this.normal(a, b, c), B = this.normal(a === u ? v : a, b === u ? v : b, c === u ? v : c), l = Math.hypot(...A) * Math.hypot(...B); if (A[0] * B[0] + A[1] * B[1] + A[2] * B[2] < 0.5 * l || (l === 0 && Math.hypot(...A) > 0)) return null; }
    return both;
  }
  // The corner of v that stands in for a corner of u: one on the same face, with the nearest direction.
  corner(v, f, w) { const { T, W, near, face } = this, N = this.K.nor; let best = -1, least = Infinity; for (const t of near[v]) { if (face[t] !== f) continue; for (let c = 0; c < 3; c++) if (T[t * 3 + c] === v) { const q = W[t * 3 + c], d = Math.abs(N[q * 2] - N[w * 2]) + Math.abs(N[q * 2 + 1] - N[w * 2 + 1]); if (d < least) { least = d; best = q; } } } return best; }
  sweep(far) {
    const { T, W, near, face, gone, held, Q } = this, most = far * far; let done = 0;
    for (let u = 0; u < this.np; u++) {
      if (gone[u] || held[u] || !near[u].length) continue; const faces = new Set(); for (const t of near[u]) faces.add(face[t]); if (faces.size > 2) continue;
      const list = new Map(); for (const t of near[u]) for (let c = 0; c < 3; c++) { const p = T[t * 3 + c]; if (p !== u && !list.has(p)) { const e = this.cost(u, p); if (e <= most) list.set(p, e); } } if (!list.size) continue;
      for (const [v] of [...list].sort((a, b) => a[1] - b[1])) {
        const both = this.fits(u, v, faces); if (!both) continue; const put = near[u].filter((t) => !both.includes(t)), stand = put.map((t) => { const c = T[t * 3] === u ? 0 : T[t * 3 + 1] === u ? 1 : 2; return [t, c, this.corner(v, face[t], W[t * 3 + c])]; }); if (stand.some((x) => x[2] < 0)) continue;
        for (const [t, c, w] of stand) { T[t * 3 + c] = v; W[t * 3 + c] = w; near[v].push(t); }
        for (const t of both) { this.live[t] = 0; this.count--; for (let c = 0; c < 3; c++) { const p = T[t * 3 + c]; if (p !== u) near[p] = near[p].filter((x) => x !== t); } }
        for (let k = 0; k < 10; k++) Q[v * 10 + k] += Q[u * 10 + k]; gone[u] = 1; near[u] = []; done++; break;
      }
    }
    return done;
  }
  run(far) { for (const f of [far / 8, far / 4, far / 2, far, far, far]) if (this.sweep(f) < this.np / 500) continue; }
  // Packs it as export.mjs does.
  // By how much the area of each face and the length of each edge got smaller, so that the viewer can still give the full figures.
  scale(idx, counts) { this.areas ??= areasOf(this.K, this.K.idx, this.K.counts); const now = areasOf(this.K, idx, counts); return share(this.areas, now); }
  stretch(lines, ends) { this.runs ??= runsOf(this.K, this.K.line, this.K.ends); return share(this.runs, runsOf(this.K, lines, ends)); }
  pack() {
    const { K, T, W, live, gone, at } = this, k = K.meta, idx = [], of = new Map(), from = [], use = (w) => { let i = of.get(w); if (i === undefined) { of.set(w, i = from.length); from.push(w); } return i; }, counts = [], stand = new Map(); let t = 0;
    for (const c of K.counts) { let n = 0; for (let i = 0; i < c; i++, t++) if (live[t]) { for (let q = 0; q < 3; q++) { const w = W[t * 3 + q]; idx.push(use(w)); if (!stand.has(T[t * 3 + q])) stand.set(T[t * 3 + q], w); } n++; } counts.push(n); }
    const lines = [], ends = []; let o = 0; for (const e of K.ends) { let n = 0; for (let i = o; i < o + e; i++) { const p = at[K.line[i]]; if (gone[p]) continue; lines.push(use(stand.get(p) ?? K.line[i])); n++; } ends.push(n); o += e; }
    const nv = from.length, dp = new Int32Array(nv * 3), dn = new Int32Array(nv * 2), di = new Uint32Array(idx.length), dl = new Int32Array(lines.length);
    for (let c = 0; c < 3; c++) for (let i = 0, last = 0; i < nv; i++) { const v = K.pos[from[i] * 3 + c]; dp[c * nv + i] = zig(v - last); last = v; } for (let c = 0; c < 2; c++) for (let i = 0, last = 0; i < nv; i++) { const v = K.nor[from[i] * 2 + c]; dn[c * nv + i] = zig(v - last); last = v; }
    for (let i = 0, top = 0; i < idx.length; i++) { di[i] = top - idx[i]; if (idx[i] === top) top++; } for (let i = 0, last = 0; i < lines.length; i++) { dl[i] = zig(lines[i] - last); last = lines[i]; }
    const { top, body } = this.whole ??= bodyOf(K);
    return { meta: { ...k, v: nv, i: idx.length, l: lines.length, top, was: [k.v, k.i], b: body }, bytes: [planes(dp, 3), planes(dn, 2), planes(di, 3), planes(dl, 3), ...(K.dye ? [planes(Uint16Array.from(from, (w) => K.dye[w]), 2)] : []), planes(Uint32Array.from(ends), 3), planes(Uint32Array.from(K.side), 3), planes(Uint32Array.from(counts), 3), K.type, K.tail, planes(this.scale(idx.map((i) => from[i]), counts), 3), planes(this.stretch(lines.map((i) => from[i]), ends), 3)] };
  }
}

export function light({ out }) {
  const text = readFileSync(join(out, 'model.json'), 'utf8'), [info, { kinds }, ...parts] = JSON.parse(text); if (info.format !== 3) return null;
  const shapes = open(kinds, gunzipSync(Buffer.from(readFileSync(join(out, 'model.bin.txt'), 'latin1'), 'base64'))).map((K) => new Thin(K)), uses = kinds.map(() => 0); for (const p of parts) uses[p.kind]++;
  const sums = () => [shapes.reduce((s, K) => s + K.count, 0), shapes.reduce((s, K, i) => s + K.count * uses[i], 0)]; let far = 0;
  for (const w of WAYS) { for (const K of shapes) K.run(far = w); const [a, b] = sums(); if (a <= MOST && b <= DRAWN) break; }
  const done = shapes.map((K) => K.pack()), raw = Buffer.concat(done.flatMap((d) => d.bytes.map((b) => Buffer.from(b.buffer, b.byteOffset, b.length)))), packed = gzipSync(raw, { level: 9 }).toString('base64'), [stored, drawn] = sums();
  // The full shapes again, each packed by itself, so that a phone can open just those of the parts that are being looked at.
  const more = [], index = []; let at = 0; shapes.forEach((K, i) => { if (K.count >= K.K.idx.length / 3) return; const z = gzipSync(K.K.own, { level: 9 }); index.push([i, at, at += z.length]); more.push(z); });
  const detail = Buffer.concat(more).toString('base64');
  // "of" tells which shapes it belongs to. A page that finds a light copy of other shapes opens the full ones.
  writeFileSync(join(out, 'light.json'), JSON.stringify({ of: mark32(JSON.stringify(kinds.map((k) => [k.v, k.i]))), bytes: raw.length, packed: packed.length, triangles: stored, far, detail: index, kinds: done.map((d) => d.meta) })); writeFileSync(join(out, 'light.bin.txt'), packed); writeFileSync(join(out, 'detail.bin.txt'), detail);
  return { files: ['light.json', 'light.bin.txt', 'detail.bin.txt'], stored, drawn, far, packed: packed.length, detail: detail.length };
}
if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) { const t = Date.now(), r = light({ out: process.argv[2] }); console.log(r ? `light copy: ${r.stored} triangles (${r.drawn} on the screen), within ${r.far} mm, ${(r.packed / 1e6).toFixed(1)} MB, and ${(r.detail / 1e6).toFixed(1)} MB of details, ${((Date.now() - t) / 1000).toFixed(0)} s` : 'these model files are from older tools; refresh the viewer first'); }
