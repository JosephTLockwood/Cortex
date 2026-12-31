#!/usr/bin/env node
/* Make, check and change a 2D robot sketch from the command line. Node 18 or later, no packages.

  node sketch.cjs new my-robot.json --name "Cargo robot" --length 27 --width 27    a swerve frame to start from
  node sketch.cjs edit my-robot.json steps.json      apply edits: [{"op":"set","at":"parts/roller","to":{...}}, ...]
  node sketch.cjs check my-robot.json                overlaps, height and reach in every position, and the shot
  node sketch.cjs recipe my-robot.json recipe.md     how to draw this robot again, step by step, with every number
  node sketch.cjs page out my-robot.json ...         a folder that opens in any browser, without Claude

Fields and edits are explained in DATA.md. Sizes are inches and degrees. */
const fs = require('fs'), path = require('path'), root = path.join(__dirname, '..', 'page'), M = require(path.join(root, 'model.js')), FL = require(path.join(root, 'flight.js')), { STARTER } = require(path.join(root, 'library.js'));
const stop = (t) => { console.error(t); process.exit(1); }, read = (f) => { try { return JSON.parse(fs.readFileSync(f, 'utf8')); } catch (e) { return stop(`${f}: ${e.message}`); } }, write = (f, t) => { fs.mkdirSync(path.dirname(path.resolve(f)), { recursive: true }); fs.writeFileSync(f, t); };
const n2 = (n) => String(Math.round(n * 100) / 100);

// The page drops what it does not understand. Say so, instead of losing a part without a word.
function load(f) {
  const raw = read(f), s = M.tidy(raw); let lost = 0;
  for (const k of ['groups', 'parts', 'positions', 'dims', 'notes']) for (const id of Object.keys(raw[k] || {})) if (!s[k][id]) { lost++; console.log(`FIX  ${k}/${id} is dropped. A field is missing or misspelled, see DATA.md`); }
  return { s, lost };
}
const names = (s, id) => (id[0] === '#' ? { r: 'rail', s: 'swerve module', w: 'wheel', b: 'bumper' }[id[1]] || id : s.parts[id]?.n || id);
function check(f) {
  const { s, lost } = load(f), r = s.robot, start = Object.entries(s.positions).find(([, p]) => p.start)?.[0]; let bad = lost;
  console.log(`${s.name}: ${Object.keys(s.parts).length} parts, ${Object.values(s.groups).filter((g) => g.j).length} joints, ${Object.keys(s.positions).length} positions`);
  for (const [id, p] of M.inOrder(s.positions)) {
    const W = M.place(s, p.v, (q) => !q.in || q.in.includes(id)), t = M.reach(s, W), max = id === start && r.start ? r.start : r.height, say = [];
    if (max && t.top > max + 0.01) say.push(`${n2(t.top)} in high, the limit is ${max}`); if (r.reach && t.past > r.reach + 0.01) say.push(`${n2(t.past)} in past the frame, the limit is ${r.reach}`);
    if (!p.hang) for (const c of M.clashes(s, W)) say.push(`${names(s, c.a)} and ${names(s, c.b)} overlap by ${n2(c.d)} in ("${M.pair(c.a, c.b)}")`);
    console.log(`${p.n}: ${n2(t.top)} in high, ${n2(Math.max(0, t.past))} in past the frame`); for (const x of say) { bad++; console.log('  FIX  ' + x); }
    for (const [k, q] of Object.entries(s.parts)) if (q.s === 'shot' && q.goal && (!q.pose || q.pose === id)) { const o = FL.solve(s, p.v, k); if (o) console.log(`  shot: ${o.need ? Math.round(o.need.mid ?? o.need) + ' rpm needed' : 'no wheel speed scores from here'}`); }
  }
  console.log(bad ? `${bad} to look at. A pair that is meant to touch goes in "ok", as "a|b"` : 'Nothing overlaps, and it is inside the limits'); return bad;
}

// The order in which a sketch is drawn, with the edits for each step. Applied to an empty sketch they give the same sketch again.
function steps(s) {
  const out = [], set = (at, to) => ({ op: 'set', at, to }), fine = (p) => p.fine, piece = (p) => ['piece', 'field'].includes(p.k) || p.s === 'flow' || p.s === 'shot' || p.s === 'element', put = (n, why, ops, rows = []) => (ops.length ? out.push({ n, why, ops, rows }) : 0), P = Object.entries(s.parts);
  put('Name and frame', 'Everything else is measured from the middle of the frame, on the carpet.', [set('name', s.name), set('robot', s.robot)]);
  put('Mechanisms and their joints', 'Pivots first: they decide the robot. A slide has a direction in degrees, 0 forward and 90 up.', M.inOrder(s.groups).map(([id, g]) => set('groups/' + id, g)), M.inOrder(s.groups).filter(([, g]) => g.j));
  put('Positions', 'One for each thing the robot does in a match.', M.inOrder(s.positions).map(([id, p]) => set('positions/' + id, p)), M.inOrder(s.positions));
  let first = true; for (const [id, g] of [['', { n: 'On the frame' }], ...M.inOrder(s.groups)]) if (put(g.n, first ? 'Rollers and wheels first, then the outlines around them.' : '', P.filter(([, p]) => (p.g || '') === id && !fine(p) && !piece(p)).sort((a, b) => (a[1].s === 'circle' ? 0 : 1) - (b[1].s === 'circle' ? 0 : 1)).map(([k, p]) => set('parts/' + k, p)))) first = false;
  put('Game pieces, field pieces, their way and the shot', 'At real size, each in the positions that use it.', P.filter(([, p]) => !fine(p) && piece(p)).map(([k, p]) => set('parts/' + k, p)));
  put('Detail', 'Motors, brackets, tie tubes and electronics. They stay hidden until Detail is pressed, and count in the overlap check.', P.filter(([, p]) => fine(p)).map(([k, p]) => set('parts/' + k, p)));
  put('Sizes to show', 'Three to five, the ones that matter.', M.inOrder(s.dims).map(([k, d]) => set('dims/' + k, d)));
  put('What may touch, and the climb', 'Pairs that are bolted together or slide in each other.', [...(s.ok?.length ? [set('ok', s.ok)] : []), ...(s.hang ? [set('hang', s.hang)] : [])]); return out;
}
const again = (s) => { const t = { name: '', robot: {}, groups: {}, parts: {}, positions: {}, dims: {}, notes: {}, ok: [] }; for (const x of steps(s)) for (const o of x.ops) { const [a, b] = o.at.split('/'); if (b) t[a][b] = M.copy(o.to); else t[a] = M.copy(o.to); } return M.tidy(t); };
function recipe(f, out) {
  const { s, lost } = load(f); if (lost) stop('Fix the parts above first'); s.notes = {}; if (M.canon(again(s)) !== M.canon(M.tidy(s))) stop('The steps do not give the same sketch. Nothing was written');
  const at = (p) => (p.s === 'circle' ? `middle ${n2(p.u)}, ${n2(p.v)}` : p.s === 'box' ? `middle ${n2(p.u)}, ${n2(p.v)}${p.r ? `, turned ${n2(p.r)}°` : ''}` : p.s === 'bar' ? (p.tie1 && p.tie2 ? `from ${[p.tie1, p.tie2].map((k) => (k[0] === '@' ? `the ${s.groups[k.slice(1)].n} pivot` : names(s, k))).join(' to ')}` : `${n2(p.u)}, ${n2(p.v)} to ${n2(p.u2)}, ${n2(p.v2)}`) : p.pts ? p.pts.map((q) => q.map(n2).join(', ')).join(' / ') : p.of ? 'around ' + p.of.map((k) => names(s, k)).join(', ') + (p.goal ? `. ${p.goal.n || 'Goal'}: ${n2(p.goal.gap)} from the bumper, ${n2(p.goal.up)} up, opening ${n2(p.goal.open)}` : '') : p.s === 'element' ? `${n2(p.u)} from its own distance` : ''), size = (p) => (p.s === 'circle' ? `⌀ ${n2(p.d)}` : p.s === 'box' ? `${n2(p.a)} x ${n2(p.b)}` : p.s === 'bar' || p.s === 'path' ? `${n2(p.t)} thick` : p.d ? `⌀ ${n2(p.d)}` : p.s === 'element' ? 'real size' : 'outline') + (p.rs ? `, corners ${p.rs.map(n2).join(' ')}` : p.rd ? `, corners ${n2(p.rd)}` : ''), wide = (p) => (p.s === 'element' || p.s === 'flow' ? '' : p.mir ? `${n2(p.w0)} to ${n2(p.w1)}, both sides` : `${n2(p.w0)} to ${n2(p.w1)}`), cell = (t) => String(t).replace(/\|/g, '/'), r = s.robot;
  const L = [`# ${s.name}, step by step`, '', `How to draw this robot again. Written by \`sketch.cjs recipe\` from [\`${path.basename(f)}\`](${path.basename(f)}), which holds the same numbers for the tool.`, '', 'Inches and degrees. Side view: the first number is forward from the middle of the frame, the second is up from the carpet. Front view: left, up. Top view: forward, left. Parts on a joint are given with that joint at 0.', ''];
  steps(s).forEach((x, i) => { L.push(`## ${i + 1}. ${x.n}`, ''); if (x.why) L.push(x.why, '');
    if (x.n === 'Name and frame') L.push('| | |', '|---|---|', `| Frame | ${n2(r.l)} long, ${n2(r.w)} wide |`, `| Swerve | ${r.swerve} |`, `| Bumper | ${n2(r.bt)} thick, from ${n2(r.bz[0])} to ${n2(r.bz[1])} up |`, `| Rails | underside ${n2(r.rz)} up |`, `| Limits | ${[r.start && `start ${r.start} high`, r.height && `${r.height} high`, r.reach && `${r.reach} past the frame`, r.weight && `${r.weight} lb`].filter(Boolean).join(', ')} (${r.src || 'no source given'}) |`);
    else if (x.n === 'Mechanisms and their joints') { L.push('| Mechanism | Joint | At | Travel | Rides on |', '|---|---|---|---|---|'); for (const [, g] of x.rows) L.push(`| ${cell(g.n)} | ${g.j.t === 'pivot' ? 'turns' : `slides, ${n2(g.j.a)}°`}${g.j.pl === 'side' ? '' : `, ${g.j.pl} view`} | ${n2(g.j.u)}, ${n2(g.j.v)} | ${n2(g.j.min)} to ${n2(g.j.max)}${g.j.with ? `, follows ${s.groups[g.j.with].n} x ${n2(g.j.x)}` : ''} | ${s.groups[g.up]?.n || 'frame'} |`); const still = Object.values(s.groups).filter((g) => !g.j).map((g) => g.n); if (still.length) L.push('', `Without a joint: ${still.join(', ')}.`); }
    else if (x.n === 'Positions') { const J = M.inOrder(s.groups).filter(([, g]) => g.j && !g.j.with); L.push(`| Position | ${J.map(([, g]) => cell(g.n)).join(' | ')} | What happens |`, `|---|${J.map(() => '---|').join('')}---|`); for (const [, p] of x.rows) L.push(`| ${cell(p.n)} | ${J.map(([k]) => n2(M.num(p.v[k]))).join(' | ')} | ${cell(p.say || '')} |`); }
    else if (x.n === 'Sizes to show') for (const o of x.ops) L.push(`- ${o.to.n || o.at.split('/')[1]}`); else if (x.ops[0].at.startsWith('parts/')) { L.push('| Part | Kind | Size | Where | Across |', '|---|---|---|---|---|'); for (const { to: p } of x.ops) L.push(`| ${cell(p.n)}${p.in ? ` (${p.in.map((k) => s.positions[k]?.n || k).join(', ')})` : ''} | ${p.k} | ${size(p)} | ${cell(at(p))}${p.pl && p.pl !== 'side' ? `, ${p.pl} view` : ''} | ${wide(p)} |`); } else { L.push(...new Set((s.ok || []).map((k) => `- ${k.split('|').map((q) => (q[0] === '@' ? s.groups[q.slice(1)]?.n : names(s, q)) || q).join(' and ')}`))); if (s.hang) L.push('', `The climb, in the front view at joint value 0: the ${s.groups[s.hang.g]?.n || 'climber'} holds the cage at ${s.hang.mid.map(n2).join(', ')}, its chain ends at ${s.hang.eye.map(n2).join(', ')}, and the corner that is held is at ${s.hang.corner.map(n2).join(', ')}. The robot is ${n2(s.hang.lb)} lb with its center of gravity at ${s.hang.cg.map(n2).join(', ')} (forward, left, up). It then hangs and turns with the cage.`); }
    L.push(''); }); write(out, L.join('\n')); console.log(`${out}: ${steps(s).length} steps. Following them gives the same sketch`);
}
function page(out, files) { if (fs.existsSync(out) && fs.readdirSync(out).length) stop(`${out} is not empty`); fs.cpSync(root, out, { recursive: true }); const all = {}; for (const f of files) all[path.basename(f, '.json')] = load(f).s; fs.writeFileSync(path.join(out, 'sketches.js'), 'window.SKETCHES = ' + JSON.stringify(all).replace(/</g, '\\u003c') + ';\n'); const h = path.join(out, 'index.html'), t = fs.readFileSync(h, 'utf8'), mark = '<script src="app.js">'; if (!t.includes(mark)) stop('index.html has changed'); fs.writeFileSync(h, t.replace(mark, '<script src="sketches.js"></script>\n' + mark)); console.log(`Open ${path.join(out, 'index.html')} in a browser. Changes are kept in that browser`); }

module.exports = { steps, again }; if (require.main === module) {
  const [, , what, file, ...rest] = process.argv, opt = (k, d) => { const i = rest.indexOf('--' + k); return i < 0 ? d : rest[i + 1]; };
  if (what === 'new' && file) { if (fs.existsSync(file)) stop(`${file} is there already`); const l = +opt('length', 27), w = +opt('width', 27); if (!(l > 8 && l < 60 && w > 8 && w < 60)) stop('The frame needs a length and a width between 8 and 60 in'); write(file, JSON.stringify(M.tidy(STARTER(opt('name', 'New robot'), l, w)), null, 1)); console.log(file); }
  else if (what === 'edit' && file && rest[0]) { const { s } = load(file), p = Object.values(s.positions).find((q) => q.start) || {}, did = M.apply(s, p.v || {}, read(rest[0])); for (const b of did.bad) console.log('FIX  ' + b); write(file, JSON.stringify(s, null, 1)); console.log(`${did.count} edits made`); if (did.bad.length) process.exitCode = 1; }
  else if (what === 'check' && file) process.exitCode = check(file) ? 1 : 0; else if (what === 'recipe' && file && rest[0]) recipe(file, rest[0]); else if (what === 'page' && file && rest.length) page(file, rest);
  else stop(fs.readFileSync(__filename, 'utf8').split('*/')[0].split('/*')[1]);
}
