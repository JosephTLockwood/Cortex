#!/usr/bin/env node
// Reads the model files, and makes thumb.png, the picture that Claude shows for the viewer page in lists and link previews.
//
//   node card.mjs <folder with model.json and model.bin.txt>
import { readFileSync, writeFileSync } from 'node:fs';
import { gunzipSync, deflateSync, crc32 } from 'node:zlib';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

const unit = (v) => { const l = Math.hypot(...v) || 1; return v.map((x) => x / l); }, hex = (c) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16) / 255);
// The same corner that the viewer shows first: front, right and top, as in Onshape.
const R2 = unit([1, -1, 1]), R0 = unit([1, 1, 0]), R1 = [R2[1] * R0[2] - R2[2] * R0[1], R2[2] * R0[0] - R2[0] * R0[2], R2[0] * R0[1] - R2[1] * R0[0]];

// Reads the points, normals, triangles and lines of each shape, in the order that export.mjs writes them.
export function read(info, kinds, raw) {
  let o = 0; const p3 = (n) => { const a = o; o += 3 * n; return (i) => raw[a + i] | (raw[a + n + i] << 8) | (raw[a + 2 * n + i] << 16); }, unzig = (v) => (v >>> 1) ^ -(v & 1);
  for (const k of kinds) {
    const n = k.v, P = p3(3 * n); k.pos = new Float32Array(3 * n); for (let c = 0; c < 3; c++) for (let i = 0, last = 0; i < n; i++) k.pos[i * 3 + c] = k.lo[c] + k.s * (last += unzig(P(c * n + i)));
    k.nor = new Float32Array(3 * n); const e = [new Uint16Array(n), new Uint16Array(n)]; for (let c = 0; c < 2; c++) for (let i = 0, last = 0; i < n; i++) { const a = o + c * n + i; e[c][i] = last += unzig(raw[a] | (raw[a + 2 * n] << 8)); } o += 4 * n;
    for (let i = 0; i < n; i++) { let x = e[0][i] / 2047 - 1, y = e[1][i] / 2047 - 1; const z = 1 - Math.abs(x) - Math.abs(y); if (z < 0) [x, y] = [(1 - Math.abs(y)) * (x < 0 ? -1 : 1), (1 - Math.abs(x)) * (y < 0 ? -1 : 1)]; const l = Math.hypot(x, y, z); k.nor[i * 3] = x / l; k.nor[i * 3 + 1] = y / l; k.nor[i * 3 + 2] = z / l; }
    const I = p3(k.i); k.idx = new Uint32Array(k.i); for (let i = 0, top = 0; i < k.i; i++) { const d = I(i); k.idx[i] = top - d; if (!d) top++; }
    const L = p3(k.l); k.line = new Uint32Array(k.l); for (let i = 0, last = 0; i < k.l; i++) k.line[i] = last += unzig(L(i));
    if (k.c) { k.dye = new Uint16Array(n); for (let i = 0; i < n; i++) k.dye[i] = raw[o + i] | (raw[o + n + i] << 8); o += 2 * n; }
    const E = p3(k.e); k.rows = new Uint32Array(k.e + 1); for (let i = 0; i < k.e; i++) k.rows[i + 1] = k.rows[i] + E(i); o += 6 * k.e + 3 * k.f; const types = raw.subarray(o, o + k.f); o += k.f; for (const t of types) if (t > 1) o += 20;
  }
}

export function picture(info, kinds, parts, W = 800, H = 600, ground = 0) {
  const S = 2, w = W * S, h = H * S, depth = new Float32Array(w * h).fill(-1e9), dye = new Float32Array(w * h * 4), paints = (info.paints || []).map(hex), own1 = parts.filter((p) => !p.only), some = own1.filter((p) => !p.off), shown = some.length ? some : own1;
  // Where each point of a part lands, as x and y in pixels and z toward the eye.
  const turn = (m) => { const out = []; for (const R of [R0, R1, R2]) for (let c = 0; c < 4; c++) out.push(R[0] * m[c * 3] + R[1] * m[c * 3 + 1] + R[2] * m[c * 3 + 2]); return out; };
  const lo = [1e9, 1e9], hi = [-1e9, -1e9]; for (const p of shown) { const k = kinds[p.kind], t = p.t = turn(p.m), P = k.pos, step = k.v > 3000 ? 3 : 1; for (let i = 0; i < k.v; i += step) for (let a = 0; a < 2; a++) { const v = t[a * 4] * P[i * 3] + t[a * 4 + 1] * P[i * 3 + 1] + t[a * 4 + 2] * P[i * 3 + 2] + t[a * 4 + 3]; if (v < lo[a]) lo[a] = v; if (v > hi[a]) hi[a] = v; } }
  const f = 0.9 * Math.min(w / (hi[0] - lo[0] || 1), h / (hi[1] - lo[1] || 1)), cx = w / 2 - (f * (lo[0] + hi[0])) / 2, cy = h / 2 + (f * (lo[1] + hi[1])) / 2;
  const glow = unit([1, 1, 1]), shine = [0.031, 0.349, 0.9366];
  const one = (p, clear) => {
    const k = kinds[p.kind], t = p.t, P = k.pos, N = k.nor, n = k.v, X = new Float32Array(n), Y = new Float32Array(n), Z = new Float32Array(n), base = hex(p.color), A = p.alpha || 1;
    for (let i = 0; i < n; i++) { const a = P[i * 3], b = P[i * 3 + 1], c = P[i * 3 + 2]; X[i] = cx + f * (t[0] * a + t[1] * b + t[2] * c + t[3]); Y[i] = cy - f * (t[4] * a + t[5] * b + t[6] * c + t[7]); Z[i] = f * (t[8] * a + t[9] * b + t[10] * c + t[11]); }
    const light = new Float32Array(n * 2); for (let i = 0; i < n; i++) { const a = N[i * 3], b = N[i * 3 + 1], c = N[i * 3 + 2]; let x = t[0] * a + t[1] * b + t[2] * c, y = t[4] * a + t[5] * b + t[6] * c, z = t[8] * a + t[9] * b + t[10] * c; if (z < 0) { x = -x; y = -y; z = -z; } light[i * 2] = 0.53 + 0.53 * Math.max(0, x * glow[0] + y * glow[1] + z * glow[2]); light[i * 2 + 1] = 0.6 * Math.max(0, x * shine[0] + y * shine[1] + z * shine[2]) ** 32; }
    const put = (q, r, g, b, a) => { const o = q * 4, was = dye[o + 3], all = a + was * (1 - a); dye[o] = (r * a + dye[o] * was * (1 - a)) / all; dye[o + 1] = (g * a + dye[o + 1] * was * (1 - a)) / all; dye[o + 2] = (b * a + dye[o + 2] * was * (1 - a)) / all; dye[o + 3] = all; };
    const near = clear ? new Map() : null, I = k.idx;
    for (let q = 0; q < I.length; q += 3) {
      const a = I[q], b = I[q + 1], c = I[q + 2], x0 = X[a], y0 = Y[a], x1 = X[b], y1 = Y[b], x2 = X[c], y2 = Y[c], D = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0); if (D > -1e-9 && !clear) continue; if (!D) continue;   // the far side of a solid is never seen
      const l = Math.max(0, Math.ceil(Math.min(x0, x1, x2) - 0.5)), r = Math.min(w - 1, Math.floor(Math.max(x0, x1, x2) - 0.5)), u = Math.max(0, Math.ceil(Math.min(y0, y1, y2) - 0.5)), d = Math.min(h - 1, Math.floor(Math.max(y0, y1, y2) - 0.5)); if (l > r || u > d) continue; const C = k.dye && k.dye[a] ? paints[k.dye[a] - 1] || base : base;
      for (let y = u; y <= d; y++) for (let x = l; x <= r; x++) {
        const px = x + 0.5, py = y + 0.5, v = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) / D, s = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) / D, e = 1 - v - s; if (v < -1e-6 || s < -1e-6 || e < -1e-6) continue; const z = e * Z[a] + v * Z[b] + s * Z[c], at = y * w + x; if (z <= depth[at]) continue;
        const L = e * light[a * 2] + v * light[b * 2] + s * light[c * 2], G = e * light[a * 2 + 1] + v * light[b * 2 + 1] + s * light[c * 2 + 1], col = [C[0] * L + G, C[1] * L + G, C[2] * L + G];
        if (clear) { const was = near.get(at); if (!was || z > was[0]) near.set(at, [z, ...col]); } else { depth[at] = z; const o = at * 4; dye[o] = col[0]; dye[o + 1] = col[1]; dye[o + 2] = col[2]; dye[o + 3] = 1; }
      }
    }
    if (clear) for (const [at, [, r, g, b]] of near) put(at, r, g, b, A);
    p.lines = () => { for (let r = 0; r + 1 < k.rows.length; r++) {
      let a0 = 1e9, a1 = -1e9, b0 = 1e9, b1 = -1e9; for (let i = k.rows[r]; i < k.rows[r + 1]; i++) { const v = k.line[i]; a0 = Math.min(a0, X[v]); a1 = Math.max(a1, X[v]); b0 = Math.min(b0, Y[v]); b1 = Math.max(b1, Y[v]); } const long = Math.hypot(a1 - a0, b1 - b0); if (long < 9 * S) continue; const ink = Math.min(1, long / (40 * S)) * 0.85;
      for (let i = k.rows[r]; i + 1 < k.rows[r + 1]; i++) { const a = k.line[i], b = k.line[i + 1], many = Math.max(1, Math.ceil(Math.max(Math.abs(X[b] - X[a]), Math.abs(Y[b] - Y[a])))); for (let j = 0; j < many; j++) { const u = j / many, x = X[a] + (X[b] - X[a]) * u, y = Y[a] + (Y[b] - Y[a]) * u, z = Z[a] + (Z[b] - Z[a]) * u + 3; for (const [q, e] of [[Math.floor(x), Math.floor(y)], [Math.floor(x + 0.7), Math.floor(y)]]) { if (q < 0 || e < 0 || q >= w || e >= h) continue; const at = e * w + q; if (z >= depth[at]) put(at, 0, 0, 0, ink * (clear ? 0.6 : 1)); } } }
    } };
  };
  for (const p of shown) if ((p.alpha || 1) >= 1) one(p, false); for (const p of shown) p.lines?.(); for (const p of shown) p.lines = null;
  for (const p of shown.filter((p) => (p.alpha || 1) < 1).sort((a, b) => a.t[11] - b.t[11])) { one(p, true); p.lines(); p.lines = null; }
  // Four small pixels make one. The ground stays clear, so that the page can put its own color behind.
  const px = Buffer.alloc((W * 4 + 1) * H); for (let y = 0; y < H; y++) { px[y * (W * 4 + 1)] = 0; for (let x = 0; x < W; x++) { let r = 0, g = 0, b = 0, a = 0; for (let j = 0; j < S; j++) for (let i = 0; i < S; i++) { const o = ((y * S + j) * w + x * S + i) * 4, k = dye[o + 3]; r += dye[o] * k; g += dye[o + 1] * k; b += dye[o + 2] * k; a += k; } if (ground) { const more = S * S - a; r += ground * more; g += ground * more; b += ground * more; a = S * S; } const o = y * (W * 4 + 1) + 1 + x * 4; if (a) { px[o] = Math.min(255, (r / a) * 255); px[o + 1] = Math.min(255, (g / a) * 255); px[o + 2] = Math.min(255, (b / a) * 255); px[o + 3] = Math.round((a / (S * S)) * 255); } } }
  const chunk = (t, d) => { const b = Buffer.concat([Buffer.from(t, 'latin1'), d]), l = Buffer.alloc(4), c = Buffer.alloc(4); l.writeUInt32BE(d.length); c.writeUInt32BE(crc(b)); return Buffer.concat([l, b, c]); }, head = Buffer.alloc(13); head.writeUInt32BE(W); head.writeUInt32BE(H, 4); head.set([8, 6, 0, 0, 0], 8);
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', head), chunk('IDAT', deflateSync(px, { level: 9 })), chunk('IEND', Buffer.alloc(0))]);
}
const table = Array.from({ length: 256 }, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xedb88320 ^ (n >>> 1) : n >>> 1; return n >>> 0; }), crc = (b) => { if (crc32) return crc32(b); let c = 0xffffffff; for (const v of b) c = table[(c ^ v) & 255] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; };

export function thumb(out) {
  const [info, { kinds }, ...parts] = JSON.parse(readFileSync(join(out, 'model.json'), 'utf8')); if (info.format !== 3) throw Error('the model file is from an older export');
  read(info, kinds, gunzipSync(Buffer.from(readFileSync(join(out, 'model.bin.txt'), 'latin1'), 'base64'))); writeFileSync(join(out, 'thumb.png'), picture(info, kinds, parts, 1200, 630, 0.96));
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) thumb(process.argv[2]);
