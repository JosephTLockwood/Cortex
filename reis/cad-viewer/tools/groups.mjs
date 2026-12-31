#!/usr/bin/env node
// Sorts the parts of a design into sub-assemblies, for a build whose main assembly is one long list.
//
//   node groups.mjs --out <folder with model.json and model.bin.txt> --spec <groups file>
//
// refresh.mjs runs it by itself when viewer-groups.json is beside the project folder. A build that is made of
// assembly files already has its sub-assemblies: a file with titles alone gives them better names there. The file holds, in the order in which they are to be listed:
//   { "chassis.steering": { "title": "Steering", "parts": ["rack", "tie_rod*"] }, ... }
// A dot puts one assembly in another. * stands for any letters, and a name without [0] at its end stands for every copy. A part that no
// line names, such as a screw, goes with the part that it touches, so that only the main parts have to be listed.
import { readFileSync, writeFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';
import { read } from './card.mjs';

const titles = (spec) => Object.fromEntries(Object.entries(spec).filter(([, s]) => s.title).map(([k, s]) => [k, s.title])), text = (info, kinds, parts) => '[\n' + [info, kinds, ...parts].map((x) => JSON.stringify(x)).join(',\n') + '\n]\n';

export function group({ out, spec }) {
  const file = join(out, 'model.json'), [info, { kinds }, ...parts] = JSON.parse(readFileSync(file, 'utf8')), tests = Object.entries(spec).flatMap(([g, s]) => (s.parts || []).map((p) => [g, new RegExp('^' + p.replace(/[.+?^${}()|\\[\]]/g, '\\$&').replace(/\*/g, '.*') + (/\]$/.test(p) ? '' : '(\\[\\d+\\])?') + '$'), p])), used = new Set(), rest = [];
  if (!tests.length) { info.names = titles(spec); const plain = JSON.parse(readFileSync(file, 'utf8'))[1]; writeFileSync(file, text(info, plain, parts)); return { count: {}, by: 0, unused: [] }; }
  const place = (p, a, i) => { const m = p.m; return [0, 1, 2].map((j) => m[j] * a[i] + m[3 + j] * a[i + 1] + m[6 + j] * a[i + 2] + m[9 + j]); };
  for (const p of parts) { delete p.g; if (p.only) continue; const own = p.name, end = own.split('.').pop(), t = tests.find(([, r]) => r.test(own) || r.test(end)); if (t) { p.g = t[0]; used.add(t); } else rest.push(p); }
  if (rest.length) {
    read(info, kinds, gunzipSync(Buffer.from(readFileSync(join(out, 'model.bin.txt'), 'latin1'), 'base64')));
    const C = 12, cells = new Map(), key = (q) => q.map((v) => Math.floor(v / C)).join();
    parts.forEach((p, n) => { if (!p.g) return; const P = kinds[p.kind].pos; for (let i = 0; i < P.length; i += 3) { const q = place(p, P, i), k = key(q); let l = cells.get(k); if (!l) cells.set(k, (l = [])); l.push(q[0], q[1], q[2], n); } });
    for (const p of rest) {
      const P = kinds[p.kind].pos, many = P.length / 3, votes = new Map(), step = Math.max(1, Math.floor(many / 60)); let best = [1e9, -1];
      for (let i = 0; i < many; i += step) { const q = place(p, P, i * 3), c = q.map((v) => Math.floor(v / C)); let near = [1e9, -1]; for (let x = -1; x < 2; x++) for (let y = -1; y < 2; y++) for (let z = -1; z < 2; z++) { const l = cells.get([c[0] + x, c[1] + y, c[2] + z].join()); if (l) for (let j = 0; j < l.length; j += 4) { const d = Math.hypot(l[j] - q[0], l[j + 1] - q[1], l[j + 2] - q[2]); if (d < near[0]) near = [d, l[j + 3]]; } } if (near[1] >= 0) { const g = parts[near[1]].g; votes.set(g, (votes.get(g) || 0) + 1 / (0.3 + near[0])); if (near[0] < best[0]) best = near; } }
      if (votes.size) p.near = [...votes].sort((a, b) => b[1] - a[1])[0][0];
      else { const at = [0, 1, 2].map((j) => p.m[9 + j]); for (const [n, o] of parts.entries()) if (o.g) { const d = Math.hypot(...at.map((v, j) => v - o.m[9 + j])); if (d < best[0]) best = [d, n]; } p.near = best[1] < 0 ? '' : parts[best[1]].g; }
    }
    for (const p of rest) { if (p.near) p.g = p.near; delete p.near; }
  }
  // Two parts of one assembly must not share a name, or the list would show them as one.
  const taken = new Set(); for (const p of parts) if (p.g) { const k = `${p.g}.${p.name.split('.').pop()}`; if (taken.has(k)) throw Error(`two parts named ${k}`); taken.add(k); }
  const order = Object.keys(spec), rank = (p) => (p.g ? order.indexOf(p.g) : order.length); parts.forEach((p, i) => { p.i = i; }); parts.sort((a, b) => rank(a) - rank(b) || a.i - b.i); for (const p of parts) delete p.i;
  info.names = titles(spec);
  const plain = JSON.parse(readFileSync(file, 'utf8'))[1]; writeFileSync(file, text(info, plain, parts));
  const count = {}; for (const p of parts) if (!p.only) count[p.g || 'left out'] = (count[p.g || 'left out'] || 0) + 1; return { count, by: rest.length, unused: tests.filter((t) => !used.has(t)).map((t) => t[2]) };
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) { const arg = {}; for (let i = 2; i < process.argv.length; i += 2) arg[process.argv[i].replace(/^--/, '')] = process.argv[i + 1]; console.log(group({ out: arg.out, spec: JSON.parse(readFileSync(arg.spec, 'utf8')) })); }
