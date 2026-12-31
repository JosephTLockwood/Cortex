// Finds each joint's axis, and the parts that it carries, by comparing the design in two poses.
import { readFileSync } from 'node:fs';
import { readBuild, plan, seat } from './motion.mjs';

// A placement is 12 numbers: three columns, then the origin.
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
export const apply = (F, p) => [F[0] * p[0] + F[3] * p[1] + F[6] * p[2] + F[9], F[1] * p[0] + F[4] * p[1] + F[7] * p[2] + F[10], F[2] * p[0] + F[5] * p[1] + F[8] * p[2] + F[11]];
export function frame([a, b, c]) {
  const u = [0, 1, 2].map((k) => b[k] - a[k]), l = Math.hypot(...u); if (l < 1e-6) return null; const x = u.map((v) => v / l), w = [0, 1, 2].map((k) => c[k] - a[k]), h = dot(w, x), v = w.map((q, k) => q - h * x[k]), n = Math.hypot(...v); if (n < 1e-4 * l || n < 1e-5) return null;
  const y = v.map((q) => q / n); return [...x, ...y, ...cross(x, y), ...a];
}
export const invert = (F) => { const c = [F.slice(0, 3), F.slice(3, 6), F.slice(6, 9)], o = F.slice(9); return [F[0], F[3], F[6], F[1], F[4], F[7], F[2], F[5], F[8], ...c.map((v) => -dot(v, o))]; };
export const compose = (A, B) => [0, 3, 6].flatMap((i) => [0, 1, 2].map((k) => A[k] * B[i] + A[3 + k] * B[i + 1] + A[6 + k] * B[i + 2])).concat(apply(A, B.slice(9)));
const STILL = [1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0];

// The turn and shift that best take points P onto Q (Horn's method).
function fit(P, Q) {
  const n = P.length, a = [0, 0, 0], b = [0, 0, 0]; for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) { a[k] += P[i][k] / n; b[k] += Q[i][k] / n; }
  const S = Array.from({ length: 3 }, () => [0, 0, 0]); for (let i = 0; i < n; i++) for (let j = 0; j < 3; j++) for (let k = 0; k < 3; k++) S[j][k] += (P[i][j] - a[j]) * (Q[i][k] - b[k]);
  const [[xx, xy, xz], [yx, yy, yz], [zx, zy, zz]] = S;
  const N = [[xx + yy + zz, yz - zy, zx - xz, xy - yx], [yz - zy, xx - yy - zz, xy + yx, zx + xz], [zx - xz, xy + yx, yy - xx - zz, yz + zy], [xy - yx, zx + xz, yz + zy, zz - xx - yy]];
  const V = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]];
  for (let round = 0; round < 60; round++) {
    let off = 0; for (let p = 0; p < 4; p++) for (let q = p + 1; q < 4; q++) off += N[p][q] ** 2; if (off < 1e-24 * (N[0][0] ** 2 + N[1][1] ** 2 + N[2][2] ** 2 + N[3][3] ** 2 + 1e-30)) break;
    for (let p = 0; p < 4; p++) for (let q = p + 1; q < 4; q++) { if (!N[p][q]) continue; const h = (N[q][q] - N[p][p]) / (2 * N[p][q]), t = (h < 0 ? -1 : 1) / (Math.abs(h) + Math.hypot(1, h)), c = 1 / Math.hypot(1, t), s = t * c; for (let k = 0; k < 4; k++) { const x = N[k][p], y = N[k][q]; N[k][p] = c * x - s * y; N[k][q] = s * x + c * y; } for (let k = 0; k < 4; k++) { const x = N[p][k], y = N[q][k]; N[p][k] = c * x - s * y; N[q][k] = s * x + c * y; } for (let k = 0; k < 4; k++) { const x = V[k][p], y = V[k][q]; V[k][p] = c * x - s * y; V[k][q] = s * x + c * y; } }
  }
  const j = [0, 1, 2, 3].reduce((m, k) => (N[k][k] > N[m][m] ? k : m), 0), [w, x, y, z] = V.map((r) => r[j]);
  const R = [1 - 2 * (y * y + z * z), 2 * (x * y + z * w), 2 * (x * z - y * w), 2 * (x * y - z * w), 1 - 2 * (x * x + z * z), 2 * (y * z + x * w), 2 * (x * z + y * w), 2 * (y * z - x * w), 1 - 2 * (x * x + y * y), 0, 0, 0];
  const c = apply(R, a); return [...R.slice(0, 9), b[0] - c[0], b[1] - c[1], b[2] - c[2]];
}
// Turn angle in degrees, unit axis, a point on the axis, and the shift along it.
function screw(F) {
  const v = [F[5] - F[7], F[6] - F[2], F[1] - F[3]], s = Math.hypot(...v) / 2, c = (F[0] + F[4] + F[8] - 1) / 2, angle = Math.atan2(s, c), t = F.slice(9);
  if (s < 1e-7 && c > 0) { const l = Math.hypot(...t); return { angle: 0, axis: l > 1e-9 ? t.map((x) => x / l) : [0, 0, 1], point: [0, 0, 0], along: l }; }
  const axis = v.map((x) => x / (2 * s)), along = dot(t, axis), p = t.map((x, k) => x - along * axis[k]), w = cross(axis, p), h = 1 / Math.tan(angle / 2);
  return { angle: (angle * 180) / Math.PI, axis, point: p.map((x, k) => (x + h * w[k]) / 2), along };
}
const round = (v, d) => v.map((x) => +x.toFixed(d) + 0);

export function solveMotion(arg, blocks, bodies, tri, triCount) {
  const extra = JSON.parse(readFileSync(arg.motion, 'utf8')), build = readBuild(arg.project), warn = (t) => console.warn('joints:', t); plan(build); for (const s of build.odd) warn(`cannot read the line "viewer: ${s}"`);
  const stl = readFileSync(arg.posed); if (stl.readUInt32LE(80) !== triCount) { warn('the moved copy has other triangles, so the viewer gets no joints'); return { joints: [], poses: [], ...wireStill(arg.project, blocks, bodies) }; }
  const spot = (i) => { const o = 84 + Math.floor(i / 9) * 50 + 12 + (i % 9) * 4; return [stl.readFloatLE(o), stl.readFloatLE(o + 4), stl.readFloatLE(o + 8)]; };

  // Groups of bodies that move as one, starting with the largest bodies because those show a turn best.
  const still = { F: STILL, P: [], Q: [], list: [] }, groups = [still]; let odd = 0;
  const order = blocks.map((B, i) => [i, Math.hypot(...[0, 1, 2].map((k) => bodies[B.body].hi[k] - bodies[B.body].lo[k]))]).sort((a, b) => b[1] - a[1]);
  const groupOf = new Array(blocks.length).fill(null);
  for (const [i] of order) {
    const B = blocks[i], n = (B.end - B.start) * 3, step = Math.max(1, Math.floor(n / 240)), P = [], Q = [];
    for (let c = 0; c < n; c += step) { const at = (B.start * 3 + c) * 3; P.push([tri[at], tri[at + 1], tri[at + 2]]); Q.push(spot(at)); }
    let best = null, off = 0.03; for (const g of groups) { let worst = 0; for (let c = 0; c < P.length && worst < off; c++) { const q = apply(g.F, P[c]); worst = Math.max(worst, Math.hypot(q[0] - Q[c][0], q[1] - Q[c][1], q[2] - Q[c][2])); } if (worst < off) { off = worst; best = g; } }
    if (!best) {
      const F = fit(P, Q); let worst = 0; for (let c = 0; c < P.length; c++) { const q = apply(F, P[c]); worst = Math.max(worst, Math.hypot(q[0] - Q[c][0], q[1] - Q[c][1], q[2] - Q[c][2])); }
      if (worst > 0.05) { odd++; best = still; } else groups.push(best = { F, P: [], Q: [], list: [] });
    } else if (best !== still && best.P.length < 6000) { best.P.push(...P); best.Q.push(...Q); best.F = fit(best.P, best.Q); }
    if (best !== still && !best.P.length) { best.P.push(...P); best.Q.push(...Q); }
    best.list.push(i); groupOf[i] = best;
  }
  if (odd) warn(`${odd} bodies change shape when the joints move, and stay put in the viewer`);

  const nameOf = blocks.map((B) => bodies[B.body].name), under = (at) => nameOf.map((n, i) => (n === at || n.startsWith(at + '.') || n.startsWith(at + '[') ? i : -1)).filter((i) => i >= 0);
  const found = new Map(), listOf = (at) => { if (!found.has(at)) found.set(at, under(at)); return found.get(at); }, bodyWith = (at) => listOf(at).length > 0;
  const groupAt = (at) => { if (!at) return still; const c = new Map(); for (const i of listOf(at)) c.set(groupOf[i], (c.get(groupOf[i]) || 0) + 1); return [...c].sort((a, b) => b[1] - a[1])[0]?.[0] || still; };
  const made = [], byName = new Map();
  for (const J of build.joints) {
    if (J.kind === 'ball') { warn(`${J.name} is a ball joint, which the viewer cannot move yet`); continue; }
    // A set of copies on one joint gives a group each.
    const at = seat(J.b, J.node, bodyWith), kids = [...new Set(listOf(at || '').map((i) => groupOf[i]))].filter((g) => g !== still && !g.joint);
    if (!at || !kids.length) { if (!J.follows) warn(`${J.name} carries no part that moved`); continue; }
    const lead = J.follows && byName.get(J.follows), home = groupAt(seat(J.a, J.node, bodyWith));
    for (const g of kids) {
      const want = J.free ? null : J.follows ? (J.ratio !== null && lead ? Math.abs(lead.J.step * J.ratio) : null) : Math.abs(J.step);
      const test = (p) => { const s = screw(compose(invert(p.F), g.F)), v = J.type === 'turn' ? s.angle : s.along, other = J.type === 'turn' ? Math.abs(s.along) : s.angle; let w = want; if (w !== null && J.type === 'turn') { w %= 360; if (w > 180) w = 360 - w; } return { s, v, ok: other < 0.05 && v > 1e-3 && (w === null || Math.abs(v - w) < 0.03) }; };
      let p = home, r = test(home); if (!r.ok) for (const q of groups) if (q !== g && q !== home) { const t = test(q); if (t.ok) { p = q; r = t; break; } }
      if (!r.ok) { warn(`${J.name} did not move as its line says (${r.v.toFixed(3)} instead of ${want?.toFixed(3)}), so the viewer leaves it out`); continue; }
      const back = !J.free && !J.follows && J.step < 0 ? -1 : 1, axis = r.s.axis.map((x) => x * back), mid = [0, 1, 2].map((k) => g.P.reduce((s, q) => s + q[k], 0) / g.P.length);
      const o = J.type === 'turn' ? r.s.point : mid, h = dot([0, 1, 2].map((k) => mid[k] - o[k]), axis);
      const m = { J, g, p, name: kids.length > 1 ? nameOf[g.list[0]] : J.name, axis, point: J.type === 'turn' ? o.map((x, k) => x + h * axis[k]) : mid, moved: r.v };
      g.joint = m; made.push(m); if (!byName.has(J.name)) byName.set(J.name, m);
    }
  }
  // Parents come before their children, so that the viewer can work down the list.
  const sorted = [], put = (m, d = 0) => { if (!m || sorted.includes(m) || d > 60) return; put(m.p.joint, d + 1); const lead = m.J.follows && byName.get(m.J.follows); if (lead && lead !== m) put(lead, d + 1); if (!sorted.includes(m)) sorted.push(m); }; for (const m of made) put(m);
  const place = new Map(sorted.map((m, i) => [m, i]));
  const joints = sorted.map((m) => {
    const { J } = m, out = { name: m.name, type: J.type, axis: round(m.axis, 6), point: round(m.point, 4), parent: m.p.joint ? place.get(m.p.joint) : -1, at: 0 };
    if (J.follows) { const lead = byName.get(J.follows); if (!lead) return { ...out, fixed: true }; const said = J.ratio === null ? null : Math.abs(J.ratio), got = m.moved / Math.abs(lead.J.step); out.follow = place.get(lead); out.ratio = +((said !== null && (J.type === lead.J.type)) ? said : got).toFixed(7);
      if (lead.J.step < 0) out.ratio = -out.ratio; if (J.type === 'turn' && said !== null && (Math.abs(lead.J.step) * said) % 360 > 180) out.ratio = -out.ratio; return out; }
    if (J.free) { const c = extra.curves?.[J.name], lead = c && byName.get(c.driver); if (!lead) { warn(`${J.name} is moved by a loop that was not measured`); return { ...out, fixed: true }; } out.follow = place.get(lead); out.curve = c.values.map(([x, shift]) => [x, +dot(shift, m.axis).toFixed(3)]); return out; }
    out.at = +J.start.toFixed(4); if (J.limit) out.limit = J.limit.map((v) => +v.toFixed(4)); if (J.kind !== 'revolute' && J.kind !== 'prismatic') warn(`${J.name} also slides, and the viewer only turns it`); return out;
  });
  for (const m of sorted) for (const i of m.g.list) blocks[i].part.j = place.get(m);
  // A joint that another one picks up on its way, such as the next stage of a lift. It stands still until then, so its line has a corner.
  for (const P of build.picks) {
    const n = joints.findIndex((j) => j.name === P.name), l = joints.findIndex((j) => j.name === P.lead), J = joints[n], L = joints[l];
    if (!J || !L || n === l || J.follow !== undefined || L.follow !== undefined || J.fixed || L.fixed) { warn(`${P.name} cannot follow ${P.lead}, because one of them is no joint of its own`); continue; }
    const [lo, hi] = L.limit || [Math.min(L.at, P.from), P.from + 1e4], most = J.limit || [-1e9, 1e9], go = (x) => Math.max(most[0], Math.min(most[1], Math.max(0, x - P.from) * P.ratio)), full = P.from + (P.ratio > 0 ? most[1] : most[0]) / P.ratio;
    const at = [...new Set([lo, P.from, full, hi])].filter((x) => x >= lo && x <= hi).sort((a, b) => a - b); if (Math.abs(go(L.at) - J.at) > 0.5) warn(`${P.name} is drawn at ${J.at}, and ${P.lead} at ${L.at} would put it at ${go(L.at).toFixed(1)}`);
    for (const p of build.poses) if (P.name in p.values && P.lead in p.values && Math.abs(go(p.values[P.lead]) - p.values[P.name]) > 0.5) warn(`pose ${p.name} has ${P.name} at ${p.values[P.name]}, and ${P.lead} at ${p.values[P.lead]} would put it at ${go(p.values[P.lead]).toFixed(1)}`);
    J.follow = l; J.curve = at.map((x) => [+x.toFixed(4), +(go(x) - J.at).toFixed(4)]); J.sharp = true; J.at = 0; delete J.limit;
  }
  const loose = groups.filter((g) => g !== still && !g.joint); if (loose.length) warn(`${loose.reduce((s, g) => s + g.list.length, 0)} bodies moved with no joint found: ${loose.slice(0, 4).map((g) => nameOf[g.list[0]]).join(', ')}`);
  // Parts that are there in some poses only, such as a game piece in the robot's hand.
  for (const S of build.shows) {
    const real = S.poses.filter((n) => build.poses.some((p) => p.name === n)); for (const n of S.poses) if (!real.includes(n)) warn(`there is no pose ${n} to show ${S.parts.join(', ')} in`);
    for (const at of S.parts) { const list = listOf(at); if (!list.length) warn(`there is no part ${at} to show`); for (const i of list) blocks[i].part.only = [...new Set([...(blocks[i].part.only || []), ...real])]; }
  }
  const poses = build.poses.map((p) => ({ name: p.name, values: Object.entries(p.values).map(([n, v]) => [joints.findIndex((j) => j.name === n && j.follow === undefined), +v.toFixed(4)]).filter(([i]) => i >= 0) })).filter((p) => p.values.length);
  // A game ball that the viewer draws: how it is loaded and which way it leaves. Without a place to load it, the viewer only takes over its size.
  let fuel; if (build.fuel?.d) {
    fuel = build.fuel; const own = (n) => joints.some((j) => j.name === n && j.follow === undefined && !j.fixed);
    if (fuel.pose && !poses.some((p) => p.name === fuel.pose)) { warn(`there is no pose ${fuel.pose} to load the balls in`); delete fuel.pose; }
    for (const w of [fuel, fuel.intake]) if (w?.spin) w.spin = w.spin.filter(([n]) => own(n) || warn(`${n} is no joint of its own, so it does not turn for the ${w === fuel ? 'shot' : 'intake'}`)); if (fuel.sweep && !own(fuel.sweep.joint)) { warn(`${fuel.sweep.joint} is no joint of its own, so it does not push the balls`); delete fuel.sweep; }
    if (fuel.motors) { fuel.motors = fuel.motors.filter((M) => { M.joints = M.joints.filter((n) => own(n) || warn(`${n} is no joint of its own, so the motor ${M.name} does not drive it`)); if (!['Kraken X60', 'Kraken X44'].includes(M.type)) return void warn(`the viewer has no figures for the motor ${M.type}`); return M.joints.length; }); fuel.rollers = (fuel.rollers || []).filter((r) => joints.some((j) => j.name === r.joint) || warn(`the roller ${r.name} is on ${r.joint}, which is no joint`)); if (!fuel.motors.length) { delete fuel.motors; delete fuel.rollers; } }
  } else if (Object.keys(build.fuel || {}).length) warn('the lines about balls need one that gives the size, such as "viewer: ball Fuel, size 150"');
  const wiring = wire(build, { joints, poses, blocks, listOf, warn });
  const free = joints.filter((j) => j.follow === undefined && !j.fixed).length;
  console.log(`${free} joints to move, ${joints.length - free} that follow them, ${poses.length} named poses`);
  if (fuel) console.log(`balls: ${fuel.name}, ${fuel.d} mm${fuel.pose ? `, loaded in ${fuel.pose}` : ''}${fuel.intake ? `, taken in with ${fuel.intake.spin.length} joints turning` : ''}${fuel.path ? `, shot with ${fuel.spin.length} joints turning${fuel.sweep ? ` and ${fuel.sweep.joint} pushing` : ''}` : ''}${fuel.motors ? `, ${fuel.motors.length} sets of motors and ${fuel.rollers.length} rollers to simulate` : ''}`);
  return { joints, poses, fuel, ...wiring };
}
// Wiring that stays hidden until its button is pressed, and the cables that bend.
export function wire(build, to) {
  const { layers, cables: all } = build, { blocks, listOf, warn } = to, names = [...new Set(layers.map((l) => l.name))];
  for (const L of layers) for (const at of L.parts) { const list = listOf(at); if (!list.length) warn(`there is no part ${at} to leave off as ${L.name}`); for (const i of list) blocks[i].part.off = L.name; }
  const cables = all.map((C) => cableOf(C, { ...to, layers })).filter(Boolean);
  if (names.length) console.log(`off at first: ${names.map((n) => `${n}, ${blocks.filter((b) => b.part.off === n).length} parts`).join('; ')}`); if (cables.length) console.log(`cables that bend: ${cables.map((c) => c.name).join(', ')}`);
  return { layers: names, cables };
}
// The same for a design in which nothing moves.
export function wireStill(project, blocks, bodies) {
  const build = readBuild(project), nameOf = blocks.map((B) => bodies[B.body].name), listOf = (at) => nameOf.map((n, i) => (n === at || n.startsWith(at + '.') || n.startsWith(at + '[') ? i : -1)).filter((i) => i >= 0);
  return wire(build, { joints: [], poses: [], blocks, listOf, warn: (t) => console.warn('wiring:', t) });
}

// Where a joint's parts stand for given values of the joints, by the same rules as the viewer.
function placeOf(joints, j, V) {
  const shift = (j) => { const J = joints[j]; if (J.fixed) return 0; if (J.follow === undefined) return V[j] - J.at; if (J.curve) { const c = J.curve, x = V[J.follow] ?? 0; let n = 0; while (n < c.length - 2 && x > c[n + 1][0]) n++; const [a, p] = c[n], [b, q] = c[n + 1] || c[n]; return b === a ? p : p + (q - p) * Math.max(0, Math.min(1, (x - a) / (b - a))); } return shift(J.follow) * J.ratio; };
  if (j < 0) return STILL; const J = joints[j], d = shift(j), up = placeOf(joints, J.parent, V), a = J.axis; if (J.type === 'slide') return compose(up, [1, 0, 0, 0, 1, 0, 0, 0, 1, ...a.map((v) => v * d)]);
  const t = (d * Math.PI) / 180, c = Math.cos(t), s = Math.sin(t), k = 1 - c, [x, y, z] = a, R = [c + x * x * k, y * x * k + z * s, z * x * k - y * s, x * y * k - z * s, c + y * y * k, z * y * k + x * s, x * z * k + y * s, y * z * k - x * s, c + z * z * k, 0, 0, 0], q = apply(R, J.point); return compose(up, [...R.slice(0, 9), ...J.point.map((v, n) => v - q[n])]);
}
// A cable between two assemblies: which joints carry its ends, and where those are in the drawn position. Every pose is tried, to tell where the length is wrong.
function cableOf(C, { joints, poses, blocks, listOf, warn, layers }) {
  const carrier = (at) => { const list = listOf(at); if (!list.length) { warn(`there is no part ${at} for an end of ${C.name}`); return null; } const line = (j) => { const l = []; for (; j >= 0; j = joints[j].parent) l.unshift(j); return l; }; let c = null; for (const i of list) { const l = line(blocks[i].part.j ?? -1); c = c ? c.filter((v, n) => v === l[n]) : l; } return c.length ? c.at(-1) : -1; };
  const zero = joints.map(() => 0), end = (e) => { const j = carrier(e.on); if (j === null) return null; const F = invert(placeOf(joints, j, zero)), o = apply(F, [0, 0, 0]); return { j, p: round(apply(F, e.p), 3), out: round(apply(F, e.out).map((v, k) => v - o[k]), 6) }; }, a = end(C.a), b = end(C.b); if (!a || !b) return null;
  const at = (e, V) => { const F = placeOf(joints, e.j, V), o = apply(F, [0, 0, 0]); return [apply(F, e.p), apply(F, e.out).map((v, k) => v - o[k])]; }, short = [], odd = [];
  for (const p of [{ name: 'as drawn', values: [] }, ...poses]) {
    const V = joints.map((J) => (J.follow === undefined && !J.fixed ? J.at : 0)); for (const [j, v] of p.values) V[j] = v; const [A, da] = at(a, V), [B, db] = at(b, V), d = B.map((v, k) => v - A[k]), far = Math.hypot(...d);
    if (C.say === 'loop') { if (far > C.length * 0.98) short.push(`${p.name} by ${Math.max(1, Math.ceil(far * 1.02 - C.length))} mm`); continue; }
    const h = dot(d, da), side = Math.hypot(...d.map((v, k) => v - h * da[k])), leg = (C.length - (Math.PI * side) / 2 - Math.abs(h)) / 2; if (leg < 0) short.push(`${p.name} by ${Math.ceil(-2 * leg)} mm`); if (Math.abs(side - 2 * C.radius) > 1) odd.push(`${p.name}, legs ${side.toFixed(1)} mm apart`); if (dot(da, db) < 0.995) odd.push(`${p.name}, ends not parallel`);
  }
  if (short.length) warn(`${C.name} is too short in ${short.join('; ')}`); if (odd.length) warn(`${C.name} is no chain of radius ${C.radius} in ${odd.slice(0, 4).join('; ')}`);
  const own = listOf(C.name); if (own.length > 1) warn(`${C.name} names ${own.length} parts, and only one can be its drawing at rest`); const off = blocks[own[0]]?.part.off || layers.find((l) => l.parts.some((p) => C.name === p || C.name.startsWith(p + '.')))?.name || (new Set(layers.map((l) => l.name)).size === 1 ? layers[0].name : undefined);
  if (layers.length && !off) warn(`${C.name} is in none of the groups that are off, so it always shows`);
  return { name: C.name, ...(own.length === 1 && { part: blocks[own[0]].part.name }), ...(off && { off }), say: C.say, a, b, length: +C.length.toFixed(3), ...(C.say === 'loop' ? { wires: C.wires } : { radius: C.radius, size: C.size, color: C.color }) };
}
