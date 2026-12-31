// Tells which face of a STEP solid each triangle was cut from, so that it gets that face's colour.
import { invert, apply } from './solve.mjs';

const NEAR = 0.012, OTHER = 0.3, MISS = 100;   // mm, the price of going on to another face, and the price of a corner that lies 1 mm off
// How far a point is from a surface, and which way the surface looks there, both in the surface's own axes.
const way = [0, 0, 0], off = {
  plane: (x, y, z) => { way[0] = way[1] = 0; way[2] = 1; return Math.abs(z); },
  cylinder: (x, y, z, S) => { const d = Math.sqrt(x * x + y * y) || 1e-9; way[0] = x / d; way[1] = y / d; way[2] = 0; return Math.abs(d - S.r); },
  cone: (x, y, z, S) => { const d = Math.sqrt(x * x + y * y) || 1e-9, a = Math.abs((d - S.r) * S.cos - z * S.sin), b = Math.abs((-d - S.r) * S.cos - z * S.sin), k = (a <= b ? S.cos : -S.cos) / d; way[0] = x * k; way[1] = y * k; way[2] = -S.sin; return Math.min(a, b); },
  sphere: (x, y, z, S) => { const d = Math.sqrt(x * x + y * y + z * z) || 1e-9; way[0] = x / d; way[1] = y / d; way[2] = z / d; return Math.abs(d - S.r); },
  torus: (x, y, z, S) => { const d = Math.sqrt(x * x + y * y) || 1e-9, w = d - S.r, e = Math.sqrt(w * w + z * z) || 1e-9; way[0] = (w * x) / d / e; way[1] = (w * y) / d / e; way[2] = z / e; return Math.abs(e - S.q); },
};

// "tri" holds the solid's triangles from "start" to "end". Those of one face come one after another, but the faces can come in
// any order. Gives a face number for each triangle, and what share of the triangles lie on no face.
export function dealFaces(solid, tri, start, end) {
  const n = end - start, F = solid.faces, home = invert(solid.place), ids = new Map(), points = [], corner = new Int32Array(n * 3);
  for (let i = 0; i < n * 3; i++) { const o = (start * 3 + i) * 3, key = tri[o] + ',' + tri[o + 1] + ',' + tri[o + 2]; let v = ids.get(key); if (v === undefined) { ids.set(key, v = points.length); points.push(apply(home, [tri[o], tri[o + 1], tri[o + 2]])); } corner[i] = v; }
  const order = points.map((_, i) => i).sort((a, b) => points[a][0] - points[b][0]), xs = Float64Array.from(order, (i) => points[i][0]), at = (x) => { let a = 0, b = xs.length; while (a < b) { const m = (a + b) >> 1; if (xs[m] < x) a = m + 1; else b = m; } return a; };
  const users = new Int32Array(points.length + 1), used = new Int32Array(n * 3); for (const v of corner) users[v + 1]++; for (let i = 0; i < points.length; i++) users[i + 1] += users[i]; { const next = users.slice(); corner.forEach((v, c) => { used[next[v]++] = (c / 3) | 0; }); }
  const look = new Float64Array(n * 3); for (let t = 0; t < n; t++) { const [a, b, c] = [0, 1, 2].map((k) => points[corner[t * 3 + k]]), u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], v = [c[0] - a[0], c[1] - a[1], c[2] - a[2]], w = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], l = Math.hypot(...w); if (l > 1e-7) for (let k = 0; k < 3; k++) look[t * 3 + k] = w[k] / l; }
  const whole = Math.hypot(...[0, 1, 2].map((k) => points.reduce((m, p) => Math.max(m, p[k]), -1e9) - points.reduce((m, p) => Math.min(m, p[k]), 1e9))) || 1;

  // Which faces each triangle could be from, as a chain of (face, price) for each triangle. Where several fit, the closest is the likeliest, then the smallest.
  // Two faces that run smoothly into each other are only microns apart beside their seam, so without the miss the seam is drawn as a jagged line.
  let size = 1 << 16, faceOf = new Int32Array(size), price = new Float32Array(size), next = new Int32Array(size), many = 0; const head = new Int32Array(n).fill(-1), hits = new Uint8Array(n), miss = new Float64Array(n), seen = new Int32Array(n).fill(-1);
  F.forEach((face, f) => {
    const S = { ...face, cos: Math.cos((face.q * Math.PI) / 180), sin: Math.sin((face.q * Math.PI) / 180) }, how = off[S.kind], G = S.at && invert(S.at), lo = S.lo || [-1e9, -1e9, -1e9], hi = S.hi || [1e9, 1e9, 1e9], pad = 0.02, spread = S.lo ? Math.min(1, Math.hypot(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) / whole) : 1, cost = (how ? 0 : 0.03) + 0.003 * spread, strict = S.kind === 'plane' ? 0.985 : 0.6;
    for (let i = at(lo[0] - pad), stop = at(hi[0] + pad); i < stop; i++) {
      const v = order[i], p = points[v]; if (p[1] < lo[1] - pad || p[1] > hi[1] + pad || p[2] < lo[2] - pad || p[2] > hi[2] + pad) continue;
      const gap = !how ? 0 : how(G[0] * p[0] + G[3] * p[1] + G[6] * p[2] + G[9], G[1] * p[0] + G[4] * p[1] + G[7] * p[2] + G[10], G[2] * p[0] + G[5] * p[1] + G[8] * p[2] + G[11], S); if (gap > NEAR) continue;
      for (let u = users[v]; u < users[v + 1]; u++) {
        const t = used[u]; if (seen[t] !== f) { seen[t] = f; hits[t] = 0; miss[t] = 0; } if (gap > miss[t]) miss[t] = gap; if (++hits[t] < 3) continue;
        if (how) { // the triangle must also lie flat on the surface, and not only touch it with its corners
          const a = points[corner[t * 3]], b = points[corner[t * 3 + 1]], c = points[corner[t * 3 + 2]], x = (a[0] + b[0] + c[0]) / 3, y = (a[1] + b[1] + c[1]) / 3, z = (a[2] + b[2] + c[2]) / 3, l = look.subarray(t * 3, t * 3 + 3), A = S.at;
          how(G[0] * x + G[3] * y + G[6] * z + G[9], G[1] * x + G[4] * y + G[7] * z + G[10], G[2] * x + G[5] * y + G[8] * z + G[11], S);
          if ((l[0] || l[1] || l[2]) && Math.abs((A[0] * way[0] + A[3] * way[1] + A[6] * way[2]) * l[0] + (A[1] * way[0] + A[4] * way[1] + A[7] * way[2]) * l[1] + (A[2] * way[0] + A[5] * way[1] + A[8] * way[2]) * l[2]) < strict) continue;
        }
        if (many === size) { size *= 2; const grow = (a) => { const b = new a.constructor(size); b.set(a); return b; }; faceOf = grow(faceOf); price = grow(price); next = grow(next); }
        faceOf[many] = f; price[many] = cost + MISS * miss[t]; next[many] = head[t]; head[t] = many++;
      }
    }
  });

  // The cheapest way through all the triangles in turn.
  const from = new Int32Array(many).fill(-1), held = new Int32Array(F.length).fill(-1), total = new Float64Array(many), rowOf = new Int32Array(many); let before = [], best = -1, least = 0, none = 0;
  for (let t = 0; t < n; t++) {
    if (head[t] < 0) { none++; continue; } const list = []; let b = -1, l = Infinity;
    for (let e = head[t]; e >= 0; e = next[e]) {
      const h = held[faceOf[e]], stay = h >= 0 ? total[h] : Infinity, move = least + OTHER; from[e] = stay <= move ? h : best; total[e] = Math.min(stay, move) + price[e]; rowOf[e] = t; list.push(e); if (total[e] < l) { l = total[e]; b = e; }
    }
    for (const e of before) held[faceOf[e]] = -1; for (const e of list) held[faceOf[e]] = e; before = list; best = b; least = l;
  }
  const face = new Int32Array(n).fill(-1); for (let e = best; e >= 0; e = from[e]) face[rowOf[e]] = faceOf[e];
  for (let t = 1; t < n; t++) if (face[t] < 0) face[t] = face[t - 1]; for (let t = n - 2; t >= 0; t--) if (face[t] < 0) face[t] = face[t + 1];
  return { face, off: none / n };
}
