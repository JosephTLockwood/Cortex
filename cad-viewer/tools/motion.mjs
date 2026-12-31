// Reads the joints and named poses of a 3D Builds project from its assembly files, and plans the
// extra poses that show how each group of parts moves.
import { readFileSync, existsSync } from 'node:fs';
import { join } from 'node:path';

const UNIT = { deg: 1, rad: 180 / Math.PI, turn: 360, mm: 1, cm: 10, m: 1000, um: 0.001, in: 25.4, inch: 25.4, inches: 25.4, ft: 304.8, foot: 304.8, feet: 304.8 };
const rad = Math.PI / 180;
const FN = { min: Math.min, max: Math.max, abs: Math.abs, sqrt: Math.sqrt, floor: Math.floor, ceil: Math.ceil, round: Math.round, sin: (a) => Math.sin(a * rad), cos: (a) => Math.cos(a * rad), tan: (a) => Math.tan(a * rad), asin: (v) => Math.asin(v) / rad, acos: (v) => Math.acos(v) / rad, atan: (v) => Math.atan(v) / rad, atan2: (a, b) => Math.atan2(a, b) / rad };
const MOVING = /^(revolute|prismatic|cylindrical|pin_slot|planar|parallel|ball)$/;

// One statement for each line, with bracketed ones joined and comments gone.
function statements(text) {
  const out = []; let now = '', depth = 0;
  for (const raw of text.split('\n')) {
    let line = '', quoted = false;
    for (let i = 0; i < raw.length; i++) { const c = raw[i]; if (c === '"') quoted = !quoted; if (!quoted && c === '/' && raw[i + 1] === '/') break; line += c; if (!quoted) { if (c === '(' || c === '[') depth++; else if (c === ')' || c === ']') depth--; } }
    now += (now ? ' ' : '') + line.trim(); if (depth <= 0) { if (now) out.push(now); now = ''; depth = 0; }
  }
  return out;
}
// Splits "a, b: c" at its top-level commas into plain and named values.
export function args(s) {
  const plain = [], named = {}; let depth = 0, quoted = false, from = 0; const bits = [];
  for (let i = 0; i <= s.length; i++) { const c = s[i]; if (c === '"') quoted = !quoted; if (quoted) continue; if (c === '(' || c === '[') depth++; else if (c === ')' || c === ']') depth--; if (i === s.length || (c === ',' && !depth)) { const b = s.slice(from, i).trim(); if (b) bits.push(b); from = i + 1; } }
  for (const b of bits) { const m = /^([a-z_][\w.]*(?:\[\d+\])?)\s*:\s*(.*)$/s.exec(b); if (m) named[m[1]] = m[2].trim(); else plain.push(b); }
  return { plain, named };
}
// Plain arithmetic with units. Lengths come out in mm and angles in degrees. Throws on anything else.
export function sum(text, look = () => { throw Error('no names here'); }) {
  const re = /\s*(?:(\d+\.?\d*(?:e[-+]?\d+)?|\.\d+)\s*([a-z]+)?(?![\w.])|(\d+\.?\d*)|([a-z_]\w*(?:\.[a-z_]\w*)*)|(.))/giy, toks = []; let m;
  const s = text.trim(); re.lastIndex = 0;
  while (re.lastIndex < s.length && (m = re.exec(s))) { if (m[1] !== undefined) { if (m[2] && !(m[2] in UNIT)) throw Error('unit ' + m[2]); toks.push(+m[1] * (m[2] ? UNIT[m[2]] : 1)); } else if (m[3] !== undefined) toks.push(+m[3]); else if (m[4]) toks.push({ id: m[4] }); else toks.push(m[5]); }
  let p = 0; const eat = (c) => { if (toks[p] !== c) throw Error(`expected ${c} in ${text}`); p++; };
  const atom = () => {
    const t = toks[p++]; let v;
    if (typeof t === 'number') v = t; else if (t === '-') return -atom(); else if (t === '+') return atom();
    else if (t === '(') { v = expr(); eat(')'); } else if (t === '[') { v = []; while (toks[p] !== ']') { v.push(expr()); if (toks[p] === ',') p++; } p++; }
    else if (t?.id) { if (toks[p] === '(' && FN[t.id]) { p++; const a = []; while (toks[p] !== ')') { a.push(expr()); if (toks[p] === ',') p++; } p++; v = FN[t.id](...a); } else v = t.id === 'pi' ? Math.PI : look(t.id); if (typeof v === 'number' && toks[p]?.id in UNIT) v *= UNIT[toks[p++].id]; }
    else throw Error('cannot read ' + text);
    while (toks[p] === '[') { p++; const i = expr(); eat(']'); v = v[i]; } return v;
  };
  const term = () => { let v = atom(); while (toks[p] === '*' || toks[p] === '/') v = toks[p++] === '*' ? v * atom() : v / atom(); return v; };
  const expr = () => { let v = term(); while (toks[p] === '+' || toks[p] === '-') v = toks[p++] === '+' ? v + term() : v - term(); return v; };
  const v = expr(); if (p !== toks.length || (typeof v === 'number' && !Number.isFinite(v))) throw Error('cannot read ' + text); return v;
}

// What a model says to the viewer alone, in comment lines that the build passes over:
//   // viewer: stage_lift follows lift from 686            the second joint waits until the first one has come that far
//   // viewer: stage_lift follows lift from 686, ratio 2   and then goes twice as fast
//   // viewer: show coral, reef only in score_l1, score_l2  parts that are seen in those poses alone
//   // viewer: ball Fuel, size 150, color #f2c418        a game ball that the viewer draws by itself, and the three lines that use it
//   // viewer: load in intake_down from [-303, -150, 110] to [303, 640, 556]
//   // viewer: shoot along [5, 232], [-74, 196.5], [-172.6, 360] at 8000, turning shooter.shoot -2400, kicker.feed 2000, then intake.swing to 125
//   // viewer: take in along [900, 76], [640, 76], [440, 262] at 1100, turning intake.suck 2400
// and two more kinds, one line for each motor and each roller, for the Simulation panel. The percent and the start in seconds are where its sliders begin:
//   // viewer: motor Drum, 4 x Kraken X60, driving shooter.shoot by 24:48, at 57
//   // viewer: motor Kicker and floor, 2 x Kraken X44, driving kicker.feed and hopper.convey by 18:36, at 55, from 0.1
//   // viewer: roller Drum, size 104, on shooter.shoot, throws       (or feeds, for the wheels that roll the ball along a fixed guide)
// and three for wiring. The parts named by "off" are hidden until the button of that name is pressed. A loop is a slack cable of one length, and a chain is an
// energy chain. Both are drawn by the viewer between two assemblies, as they stand. Points are in the design's own axes with every joint at 0, "out" is the way the
// cable leaves that end, and a part of the same name is taken for its drawing at rest and gives it its mass:
//   // viewer: off wiring, elevator_arm.arm.wiring as Wires
//   // viewer: loop wiring.arm_loop from elevator_arm.carriage [0, 60, 400] out [0, 0, -1] to elevator_arm.arm [0, 90, 420] out [0, 1, 0], length 320, wires #c8202a 3.9, #17181a 3.9
//   // viewer: chain wiring.lift_chain from drivebase [120, 0, 200] out [0, 0, 1] to elevator_arm.carriage [120, 76, 300] out [0, 0, 1], radius 38, size 25 x 18, length 1100
function notes(text) {
  const layers = [], cables = [], END = String.raw`([\w.\[\]]+?)\s+(\[[^\]]+\])\s+out\s+(\[[^\]]+\])`, LOOP = new RegExp(String.raw`^(loop|chain)\s+([\w.]+)\s+from\s+${END}\s+to\s+${END}\s*,\s*(.+)$`);
  const picks = [], shows = [], odd = [], balls = [], list = (s) => s.split(',').map((v) => v.trim()).filter(Boolean);
  for (const [, s] of text.matchAll(/^[ \t]*\/\/[ \t]*viewer:[ \t]*(.*?)[ \t]*$/gm)) {
    let m; if ((m = /^([\w.]+)\s+follows\s+([\w.]+)\s+from\s+(.+?)(?:,\s*ratio:?\s+(.+))?$/.exec(s))) picks.push({ name: m[1], lead: m[2], from: m[3], ratio: m[4] || '1' });
    else if ((m = /^show\s+(.+?)\s+(?:only\s+)?in\s+(.+)$/.exec(s))) shows.push({ parts: list(m[1]), poses: list(m[2]) });
    else if ((m = /^off\s+(.+?)\s+as\s+(.+)$/.exec(s))) layers.push({ parts: list(m[1]), name: m[2] });
    else if ((m = LOOP.exec(s))) {
      const more = m[9], get = (w) => new RegExp(String.raw`(?:^|,)\s*${w}:?\s+([^,]+)`).exec(more)?.[1].trim(), wires = [...(/(?:^|,)\s*wires?:?\s+(.+)$/.exec(more)?.[1] || '').matchAll(/(#[0-9a-f]{6})\s+([^,#]+)/gi)].map((w) => [w[1].toLowerCase(), w[2].trim()]);
      cables.push({ s, say: m[1], name: m[2], a: { on: m[3], p: m[4], out: m[5] }, b: { on: m[6], p: m[7], out: m[8] }, length: get('length'), radius: get('radius'), size: get('size'), color: get('colou?r')?.toLowerCase(), wires });
    }
    else if ((m = /^ball\s+([^,]+?)\s*,\s*size:?\s+(.+?)(?:,\s*colou?r:?\s+(#[0-9a-f]{6}))?(?:,\s*weight:?\s+([\d.]+))?$/i.exec(s))) balls.push({ s, say: 'ball', name: m[1], size: m[2], color: m[3]?.toLowerCase(), weight: m[4] });
    else if ((m = /^motor\s+([^,]+?)\s*,\s*(\d+)\s*x\s+([^,]+?)\s*,\s*driving\s+(.+?)\s+by\s+([\d.:\s]+?)\s*,\s*at\s+([\d.]+)(?:\s*,\s*from\s+([\d.]+))?$/.exec(s))) balls.push({ s, say: 'motor', name: m[1], n: +m[2], type: m[3], joints: m[4].split(/\s+and\s+/), gear: m[5].trim(), at: +m[6], from: +(m[7] || 0) });
    else if ((m = /^roller\s+([^,]+?)\s*,\s*size:?\s+(.+?)\s*,\s*on\s+([\w.]+)(?:\s*,\s*(throws|feeds))?$/.exec(s))) balls.push({ s, say: 'roller', name: m[1], size: m[2], joint: m[3], does: m[4] });
    else if ((m = /^load\s+in\s+(\w+)\s+from\s+(\[.+\])\s+to\s+(\[.+\])$/.exec(s))) balls.push({ s, say: 'load', pose: m[1], lo: m[2], hi: m[3] });
    else if ((m = /^take\s+in\s+along\s+(\[.+\])\s+at\s+(.+?)(?:,\s*turning\s+(.+))?$/.exec(s))) balls.push({ s, say: 'take', path: m[1], speed: m[2], turning: list(m[3] || '') });
    else if ((m = /^shoot\s+along\s+(\[.+\])\s+at\s+(.+?)(?:,\s*turning\s+(.+?))?(?:,\s*then\s+([\w.]+)\s+to\s+(.+))?$/.exec(s))) balls.push({ s, say: 'shoot', path: m[1], speed: m[2], turning: list(m[3] || ''), sweep: m[4], to: m[5] });
    else odd.push(s);
  }
  return { picks, shows, odd, balls, layers, cables };
}

function openFile(project, file, given = {}, outer = null) {
  const at = [join(project, file + '.txt'), join(project, file)].find(existsSync), text = at ? readFileSync(at, 'utf8') : '';
  const defs = new Map(), uses = new Map(), frames = new Map(), joints = [], poses = [], closes = [], memo = new Map();
  for (const s of statements(text)) {
    let m;
    if ((m = /^param\s+(\w+)\s*:\s*\w+\s*=\s*(.*)$/.exec(s))) defs.set(m[1], m[2].replace(/\s+"[^"]*"\s*$/, '').replace(/\s+in\s+-?[\d.(].*\.\..*$/, ''));
    else if ((m = /^let\s+(\w+)\s*=\s*(.*)$/.exec(s))) defs.set(m[1], m[2]);
    else if ((m = /^use\s+(\w+)\s*=\s*(assembly|part)\s*\((.*)\)\s*$/.exec(s))) { const a = args(m[3]); uses.set(m[1], { kind: m[2], file: (a.plain[0] || '').replace(/"/g, ''), given: a.named }); }
    else if ((m = /^frame\s+(\w+)\s*=\s*(.*)$/.exec(s))) frames.set(m[1], m[2]);
    else if ((m = /^(joint|close)\s+(\w+)\s*=\s*(\w+)\s*\((.*)\)\s*$/.exec(s))) { const a = args(m[4]); (m[1] === 'joint' ? joints : closes).push({ name: m[2], type: m[3], a: a.plain[0], b: a.plain[1], ...a.named }); }
    else if ((m = /^pose\s+(\w+)\s*=\s*\[(.*)\]\s*$/.exec(s))) poses.push({ name: m[1], values: args(m[2]).named });
  }
  const A = { file, uses, frames, joints, poses, closes, said: notes(text), kids: new Map() };
  A.value = (id) => {
    if (memo.has(id)) { const v = memo.get(id); if (v instanceof Error) throw v; return v; }
    memo.set(id, Error('goes round in a circle: ' + id));
    const [head, ...rest] = id.split('.'); let v;
    if (rest.length) { const u = uses.get(head); if (!u) throw Error('no ' + head); v = A.kid(head).value(rest.join('.')); }
    else if (head in given) v = sum(given[head], outer.value); else if (defs.has(head)) v = sum(defs.get(head), A.value); else throw Error('no value for ' + id);
    memo.set(id, v); return v;
  };
  A.kid = (n) => { if (!A.kids.has(n)) { const u = uses.get(n); A.kids.set(n, openFile(project, u.file, u.given, A)); } return A.kids.get(n); };
  return A;
}
const tryNumber = (s, A) => { try { const v = sum(s, A.value); return typeof v === 'number' ? v : null; } catch { return null; } };
function range(s, A) {
  if (!s) return null; let depth = 0, cut = -1; for (let i = 0; i < s.length - 1; i++) { if ('(['.includes(s[i])) depth++; if (')]'.includes(s[i])) depth--; if (!depth && s[i] === '.' && s[i + 1] === '.') { cut = i; break; } }
  if (cut < 0) return null; let lo = s.slice(0, cut).trim(); const hi = s.slice(cut + 2).trim(), unit = /[\d.]\s*([a-z]+)$/.exec(hi)?.[1]; if (unit in UNIT && /^-?[\d.]+$/.test(lo)) lo += ' ' + unit;
  const a = tryNumber(lo, A), b = tryNumber(hi, A); return a === null || b === null ? null : [Math.min(a, b), Math.max(a, b)];
}

// Every moving joint in the design, with names as the build command takes them, and the poses to offer.
export function readBuild(project, main = 'main.asm') {
  const top = openFile(project, main), joints = [], poses = [], loops = [], picks = [], shows = [], odd = [], fuel = {}, layers = [], cables = [];
  const walk = (A, path, up, own) => {
    const full = (n) => [...path, n].join('.'), node = { A, path, up, own };
    for (const J of A.joints) if (MOVING.test(J.type)) {
      const turns = J.type !== 'prismatic', follows = J.follows && full(J.follows);
      const g = J.ratio !== undefined ? tryNumber(J.ratio, A) : null, per = J.per_turn !== undefined ? tryNumber(J.per_turn, A) : null;
      joints.push({ name: full(J.name), type: turns ? 'turn' : 'slide', kind: J.type, node, a: J.a, b: J.b, limit: range(J.limit, A), at: J.at === undefined ? null : tryNumber(J.at, A), follows, ratio: g, per, free: J.free === 'true' || J.type === 'ball' });
    }
    for (const P of A.said.picks) { const from = tryNumber(P.from, A), ratio = tryNumber(P.ratio, A); if (from === null || !ratio) odd.push(`${P.name} follows ${P.lead} from ${P.from}`); else picks.push({ name: full(P.name), lead: full(P.lead), from, ratio }); }
    for (const S of A.said.shows) shows.push({ parts: S.parts.map(full), poses: S.poses }); odd.push(...A.said.odd);
    for (const L of A.said.layers) layers.push({ name: L.name, parts: L.parts.map(full) });
    for (const C of A.said.cables) try {
      const num = (s) => { const v = sum(s, A.value); if (typeof v !== 'number') throw Error('no number'); return v; }, spot = (s) => { const v = sum(s, A.value); if (!Array.isArray(v) || v.length !== 3 || !v.every(Number.isFinite)) throw Error('no point'); return v; }, end = (e) => { const out = spot(e.out), l = Math.hypot(...out); if (!l) throw Error('no direction'); return { on: full(e.on), p: spot(e.p), out: out.map((x) => x / l) }; };
      const c = { name: full(C.name), say: C.say, a: end(C.a), b: end(C.b), length: num(C.length) }; if (C.say === 'loop') { c.wires = C.wires.map(([k, d]) => [k, num(d)]); if (!c.wires.length) throw Error('no wires'); } else { const [w, h] = C.size.split(/\s+x\s+/); Object.assign(c, { radius: num(C.radius), size: [num(w), num(h)], color: C.color || '#2b2d30' }); } cables.push(c);
    } catch { odd.push(C.s); }
    for (const B of A.said.balls) try {
      const num = (s) => { const v = sum(s, A.value); if (typeof v !== 'number') throw Error('no number'); return +v.toFixed(3); }, spots = (s, sizes) => { const v = sum(`[${s}]`, A.value); if (!v.length || !v.every((p) => Array.isArray(p) && sizes.includes(p.length) && p.length === v[0].length && p.every(Number.isFinite))) throw Error('no points'); return v.map((p) => p.map((x) => +x.toFixed(3))); };
      if (B.say === 'ball') Object.assign(fuel, { name: B.name, d: num(B.size), ...(B.color && { color: B.color }), ...(B.weight && { grams: +B.weight }) });
      else if (B.say === 'motor') (fuel.motors ||= []).push({ name: B.name, n: B.n, type: B.type, joints: B.joints.map(full), gear: B.gear, at: B.at, from: B.from });
      else if (B.say === 'roller') (fuel.rollers ||= []).push({ name: B.name, d: num(B.size), joint: full(B.joint), ...(B.does && { does: B.does }) });
      else if (B.say === 'load') { const [a] = spots(B.lo, [3]), [b] = spots(B.hi, [3]); Object.assign(fuel, { pose: B.pose, lo: a.map((v, k) => Math.min(v, b[k])), hi: a.map((v, k) => Math.max(v, b[k])) }); }
      else { const path = spots(B.path, [2, 3]); if (path.length < 2) throw Error('one point only'); const way = { path, speed: num(B.speed), spin: B.turning.map((t) => { const m = /^([\w.]+)\s+(.+)$/.exec(t); return [full(m[1]), num(m[2])]; }) }; if (B.say === 'take') fuel.intake = way; else Object.assign(fuel, way, { ...(B.sweep && { sweep: { joint: full(B.sweep), to: num(B.to) } }) }); }
    } catch { odd.push(B.s); }
    if (A.closes.length) loops.push({ path, file: A.file });
    for (const P of A.poses) { const values = {}; for (const [k, v] of Object.entries(P.values)) { const n = tryNumber(v, A); if (n !== null) values[full(k)] = n; } if (Object.keys(values).length) poses.push({ name: P.name, depth: path.length, from: path.join('.'), values }); }
    for (const [n, u] of A.uses) if (u.kind === 'assembly' && u.file.endsWith('.asm')) walk(A.kid(n), [...path, n], node, n);
  };
  walk(top, [], null, null);
  const least = Math.min(...poses.map((p) => p.depth)); return { joints, loops, picks, shows, odd, fuel, layers, cables, poses: poses.filter((p) => p.depth === least), hasJoints: joints.length > 0 };
}

// Finds the material that a body's part file names, from the body's name in the design. Empty when it names none.
export function materials(project, main = 'main.asm', word = /^[ \t]*material[ \t]+"([^"]*)"/m) {
  const top = openFile(project, main), known = new Map();
  const named = (file) => { if (!known.has(file)) { const at = [join(project, file + '.txt'), join(project, file)].find(existsSync); known.set(file, (at && word.exec(readFileSync(at, 'utf8'))?.[1]) || ''); } return known.get(file); };
  return (name) => { let A = top; for (const step of name.split('.')) { const u = A.uses.get(step.replace(/\[.*$/, '')); if (!u) return ''; if (u.kind === 'part') return named(u.file); A = A.kid(step.replace(/\[.*$/, '')); } return ''; };
}

// A pose that moves every driven joint by its own amount, so that each group of parts shows which joints carry it.
export function plan(build) {
  const drivers = build.joints.filter((j) => !j.follows && !j.free); const pose = {};
  drivers.forEach((j, i) => { const d = j.type === 'turn' ? 6 + ((i * 0.61) % 9) : 5 + ((i * 0.73) % 11), at = j.at ?? (j.limit ? Math.max(j.limit[0], Math.min(j.limit[1], 0)) : 0); j.start = at; j.step = j.limit && at + d > j.limit[1] && at - d >= j.limit[0] ? -d : d; pose[j.name] = +(at + j.step).toFixed(4); });
  return { pose, drivers };
}
// The 3D Builds command of 2026-12-25 and later refuses a pose without units.
export const unitOf = (j) => (j.type === 'turn' ? 'deg' : 'mm');
export const poseText = (pose, drivers = []) => Object.entries(pose).map(([k, v]) => { const j = drivers.find((d) => d.name === k); return `${k}=${v}${j ? unitOf(j) : ''}`; }).join(',');

// Follows a frame's name to the body that it sits on. The answer is the start of a body's name, or null for the ground.
export function seat(ref, node, bodyWith, deep = 0) {
  if (!node || !ref || deep > 30) return null; const { A, path, up, own } = node; const segs = ref.trim().split('.'), head = segs[0].replace(/\[\d+\]$/, '');
  if (A.uses.has(head)) {
    for (let n = segs.length; n > 0; n--) { const at = [...path, ...segs.slice(0, n)].join('.'); if ((n > 1 || A.uses.get(head).kind === 'part' || segs.length === 1) && bodyWith(at)) return at; }
    const at = [...path, segs[0]].join('.'); return A.uses.get(head).kind === 'assembly' ? base({ A: A.kid(head), path: [...path, head], up: node, own: head }, bodyWith, deep + 1) ?? null : bodyWith(at) ? at : null;
  }
  if (A.frames.has(head)) for (const m of A.frames.get(head).matchAll(/([a-z_]\w*)(\[\d+\])?((?:\.[a-z_]\w*(?:\[\d+\])?)*)/gi)) if (A.uses.has(m[1]) && m[3]) { const at = seat(m[0], node, bodyWith, deep + 1); if (at) return at; }
  return base(node, bodyWith, deep + 1);
}
// What a whole subassembly is fixed to.
function base(node, bodyWith, deep) {
  const { up, own } = node; if (!up || deep > 30) return null;
  const J = up.A.joints.find((j) => j.b && j.b.split('.')[0].replace(/\[\d+\]$/, '') === own); if (!J) return null;
  return J.type === 'fixed' ? seat(J.a, up, bodyWith, deep + 1) : [...up.path, ...J.b.split('.').slice(0, -1)].join('.');
}
