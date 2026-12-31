// Every degree of the arm, and which frame widths clear. node sweep.cjs
const M = require('../robot-sketch/page/model.js'), fs = require('fs'), path = require('path');
const load = () => M.tidy(JSON.parse(fs.readFileSync(path.join(__dirname, 'low-arm-2024.json'), 'utf8')));
const hits = (s) => { const all = new Map(); let top = 0, past = 0; for (let a = 11; a <= 114; a++) { const W = M.place(s, { arm: a }, (p) => !p.in || p.k === 'piece'), r = M.reach(s, W); top = Math.max(top, r.top); past = Math.max(past, r.past); for (const c of M.clashes(s, W)) { const k = c.a + ' / ' + c.b; if (!all.has(k)) all.set(k, [a, +c.d.toFixed(2)]); } } return { top, past, all: [...all] }; };
console.log('as drawn', JSON.stringify(hits(load())));
for (const w of [30, 31, 31.5]) { const s = load(); s.robot.w = w; console.log(w, JSON.stringify(hits(s).all)); }
