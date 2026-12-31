// Where a piece goes after it leaves the shooter, and which wheel speed takes it into the goal. No page code in here, so tools/ can use it with node as well.
// Seen from the side, straight at the goal. s is the distance along the shot from where the piece leaves, h is the height above the carpet, in inches and seconds.
// Counted in: gravity and air drag on a ball (drag factor 0.47). Left out: spin, wobble, and a wheel that slows down during the shot.
const FL = ((M) => {
const G = 386.09, AIR = 1.2, CD = 0.47, DT = 0.008;
// The hub's numbers are from the 2026 manual: 47 in square, a 41.7 in opening that faces up, its front edge 72 in off the carpet, 158.6 in from the alliance wall.
const GOALS = { hub: { n: 'Hub, 2026', gap: 96, up: 72, open: 41.7, tilt: 0, deep: 47, room: 158.6 } };
const PCT = 90, WT = 0.47; // how much of the wheel's surface speed the piece gets, and the weight of a fuel ball in pounds
// Where, how steep and which way it leaves, in the sketch's own X and Z.
function launch(s, vals, id) {
  const p = s.parts[id], q = M.shot(s, p), m = M.frames(s, vals)[p.g] || M.frames(s, {})[''], a = M.at(m, [q.c[0], 0, q.c[1]]), b = M.at(m, [q.c[0] + q.w[0], 0, q.c[1] + q.w[1]]), w = [b[0] - a[0], b[2] - a[2]], wheel = p.of[0][0] === '@' ? null : s.parts[p.of[0]], r = p.d / 2 * 0.0254, kg = (p.wt || WT) * 0.45359;
  return { x: a[0], z: a[2], dir: w[0] < 0 ? -1 : 1, up: Math.asin(M.clamp(w[1], -1, 1)), dia: wheel ? wheel.d : 4, r: p.d / 2, k: AIR * CD * Math.PI * r * r / (2 * kg) * 0.0254, pct: p.pct || PCT, half: s.robot.l / 2 + (s.robot.bumper ? s.robot.bt : 0) };
}
const speed = (L, rpm) => rpm / 60 * Math.PI * L.dia * L.pct / 100, rpmOf = (L, v) => v * 60 / (Math.PI * L.dia * L.pct / 100);
// The goal along the shot: its face, and the near and far edge of its opening.
function edges(L, g) { const c = Math.cos(g.tilt * M.R), n = Math.sin(g.tilt * M.R), face = L.half + g.gap - L.dir * L.x, a = [face + Math.max(0, (g.deep - g.open * c) / 2), g.up]; return { face, a, b: [a[0] + g.open * c, a[1] + g.open * n], inward: [n, -c] }; }
const toX = (L, s) => L.x + L.dir * s;
// One flight. each gets every step; it ends when that says so, or on the carpet.
function fly(L, v, each) { let s = 0, h = L.z, x = v * Math.cos(L.up), y = v * Math.sin(L.up), t = 0; for (let n = 0; n < 1500; n++) { const f = L.k * Math.hypot(x, y), mx = x - f * x * DT / 2, my = y - (G + f * y) * DT / 2, e = L.k * Math.hypot(mx, my), s1 = s + mx * DT, h1 = h + my * DT; x -= e * mx * DT; y -= (G + e * my) * DT; t += DT; if (each(s, h, s1, h1, t, x, y)) return; s = s1; h = h1; if (h < 0) return; } }
const heightAt = (L, v, x) => { let o = -1e6, last = 0; fly(L, v, (s, h, s1, h1) => { last = s1; if (s1 >= x) { o = h + (h1 - h) * (x - s) / (s1 - s || 1); return true; } }); return o === -1e6 ? o + last : o; };
// The speed that takes the middle of the piece through a point, or 0 when the angle is too flat for it.
function through(L, x, z) { if (x <= 0 || L.z + x * Math.tan(L.up) <= z + 0.01 || L.up >= Math.PI / 2 - 0.001) return 0; let a = 10, b = 200; while (heightAt(L, b, x) < z) { b *= 1.6; if (b > 6000) return 0; } for (let n = 0; n < 15; n++) { const m = (a + b) / 2; if (heightAt(L, m, x) < z) a = m; else b = m; } return b; }
const off = (p, a, b) => { const dx = b[0] - a[0], dy = b[1] - a[1], n = dx * dx + dy * dy, t = n ? M.clamp(((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / n, 0, 1) : 0; return Math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy); };
// Does it go in? why: '' for yes, or short, long, below (still climbing when it gets there).
function test(L, v, g, keep) {
  const { a, b, inward } = edges(L, g), pts = [[0, L.z]], N = [b[0] - a[0], b[1] - a[1]]; let near = 1e9, far = 1e9, hit = null, wall = false, top = L.z, cross = null, vy = 0;
  fly(L, v, (s, h, s1, h1, t, x, y) => { if (keep) pts.push([s1, h1]); top = Math.max(top, h1); if (hit) return h1 < g.up - 16 || s1 > b[0]; near = Math.min(near, off(a, [s, h], [s1, h1])); far = Math.min(far, off(b, [s, h], [s1, h1])); if (!wall && s < a[0] && s1 >= a[0]) { const e = h + (h1 - h) * (a[0] - s) / (s1 - s); if (e < a[1]) { wall = true; vy = y; return true; } } if (cross === null && y < 0 && h >= g.up && h1 < g.up) cross = s + (s1 - s) * (h - g.up) / (h - h1); const p = (s - a[0]) * inward[0] + (h - a[1]) * inward[1], q = (s1 - a[0]) * inward[0] + (h1 - a[1]) * inward[1]; if (p <= 0 && q > 0) { const k = p / (p - q), e = [s + (s1 - s) * k, h + (h1 - h) * k], u = ((e[0] - a[0]) * N[0] + (e[1] - a[1]) * N[1]) / (N[0] ** 2 + N[1] ** 2); if (u >= 0 && u <= 1) hit = { at: e, t, v: Math.hypot(x, y), steep: Math.atan2(-y, x) / M.R }; } if (!keep) return s1 > b[0] + 60; });
  const spare = Math.min(near, far) - L.r, ok = !!hit && spare >= 0; let why = '', by = 0; if (!ok) { why = wall ? (vy > 0 ? 'below' : 'short') : hit ? (near < far ? 'short' : 'long') : 'long'; if (cross !== null) by = why === 'long' ? cross - (b[0] - L.r) : a[0] + L.r - cross; } return { ok, why, by: Math.max(0, by), spare, near, far, hit, top, pts };
}
// The slowest, the best and the fastest speed that go in from here, or null. The best one is as far from the near edge as from the far one.
function band(L, g) {
  const { a, b } = edges(L, g), c = Math.cos(g.tilt * M.R), n = Math.sin(g.tilt * M.R), at = (k) => through(L, a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k), q = L.r / g.open, v1 = at(1 - q); if (!v1 || q >= 0.5) return null; const v0 = at(q) || v1 * 0.7, ok = (v) => test(L, v, g).ok;
  let lo = v0, hi = v1; for (let i = 0; i < 9; i++) { const v = (lo + hi) / 2, t = test(L, v, g); if (t.why === 'below' || t.why === 'short' || (t.why !== 'long' && t.near < t.far)) lo = v; else hi = v; } let mid = (lo + hi) / 2; if (!ok(mid)) { mid = 0; for (let i = 0; i <= 12 && !mid; i++) if (ok(v0 + (v1 - v0) * i / 12)) mid = v0 + (v1 - v0) * i / 12; if (!mid) return null; }
  const end = (yes, no) => { if (ok(no)) return no; for (let i = 0; i < 8; i++) { const v = (yes + no) / 2; if (ok(v)) yes = v; else no = v; } return yes; }; return { lo: end(mid, v0 * 0.94), mid, hi: end(mid, v1 * 1.04) };
}
// Every distance in steps, with the wheel speeds that go in from there. It only depends on the shooter and the goal, so it is kept.
const kept = new Map(), STEP = 6, FAR = 300;
function table(L, g) { const key = [L.x, L.z, L.dir, L.up, L.dia, L.r, L.k, L.pct, L.half, g.up, g.open, g.tilt, g.deep].map((n) => n.toFixed(4)).join(); if (kept.has(key)) return kept.get(key); const out = []; for (let gap = 0; gap <= FAR; gap += STEP) { const b = band(L, { ...g, gap }); out.push(b ? { gap, lo: rpmOf(L, b.lo), mid: rpmOf(L, b.mid), hi: rpmOf(L, b.hi) } : { gap }); } if (kept.size > 40) kept.clear(); kept.set(key, out); return out; }
// The nearest and farthest place from which it goes in: with ok(row) deciding, and the ends found between the steps.
function span(L, g, ok) { const T = table(L, g), i = T.findIndex(ok); if (i < 0) return null; let k = i; while (k + 1 < T.length && ok(T[k + 1])) k++; const one = (gap) => { const b = band(L, { ...g, gap }); return b ? { gap, lo: rpmOf(L, b.lo), mid: rpmOf(L, b.mid), hi: rpmOf(L, b.hi) } : { gap }; }, end = (yes, no) => { for (let n = 0; n < 6; n++) { const m = (yes + no) / 2; if (ok(one(m))) yes = m; else no = m; } return yes; }; return [i ? end(T[i].gap, T[i - 1].gap) : 0, k + 1 < T.length ? end(T[k].gap, T[k + 1].gap) : T[k].gap]; }
const spans = new Map();
// Everything there is to say about one shot.
// quick: leave out the reach when it is not known yet, for while something is being dragged.
function solve(s, vals, id, quick) {
  const p = s.parts[id], L = launch(s, vals, id), g = p.goal, o = { L, g, id, top: p.top || 0 }; if (!g) { o.rpm = p.rpm || 0; o.v = speed(L, o.rpm); o.now = { ok: false, why: '', pts: [[0, L.z]], top: L.z }; if (o.v) { const a = []; let t = L.z; fly(L, o.v, (x, h, x1, h1) => { a.push([x1, h1]); t = Math.max(t, h1); }); o.now.pts.push(...a); o.now.top = t; } return o; }
  const b = band(L, g); o.need = b ? { lo: rpmOf(L, b.lo), mid: rpmOf(L, b.mid), hi: rpmOf(L, b.hi) } : null; o.auto = !p.rpm; o.rpm = p.rpm || o.need?.mid || p.top || 1500; o.v = speed(L, o.rpm); o.now = test(L, o.v, g, true); o.e = edges(L, g);
  const key = JSON.stringify([L, { ...g, gap: 0 }, o.top, p.rpm ? o.rpm : 0]); if (!spans.has(key) && !quick) { if (spans.size > 60) spans.clear(); spans.set(key, [span(L, g, (r) => r.mid !== undefined && (!o.top || r.mid <= o.top)), p.rpm ? span(L, g, (r) => r.mid !== undefined && r.lo <= o.rpm && r.hi >= o.rpm) : null]); } if (spans.has(key)) [o.reach, o.here] = spans.get(key);
  o.room = g.room ? Math.max(0, g.room - 2 * L.half) : 0; /* bumper to goal with the robot's back against the wall */ return o;
}
return { G, GOALS, PCT, WT, launch, speed, rpmOf, edges, toX, fly, through, test, band, table, span, solve };
})(typeof module !== 'undefined' ? require('./model.js') : M);
if (typeof module !== 'undefined') module.exports = FL;
