#!/usr/bin/env node
// Puts together the folder "layer" of a design: what only this design has on top of the shared viewer.
//
//   node layers.mjs --project <folder of the build's files> --out <folder with model.json> [--own <folder>]
//
// It takes the shared layer "Stress" when the build has solved stress tests, and every file of <folder>,
// which is where a design's own layer is kept: viewer-layer/ beside the project folder. refresh.mjs runs it.
import { existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync, copyFileSync, rmSync } from 'node:fs';
import { gunzipSync, gzipSync } from 'node:zlib';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url)), OK = /^[A-Za-z0-9_-][A-Za-z0-9_.-]*\.(js|json|txt|png|jpg|svg|css)$/;
const middle = (face) => { const m = /from \[([^\]]+)\] to \[([^\]]+)\]/.exec(face); if (!m) return null; const [a, b] = [m[1], m[2]].map((t) => t.split(',').map(Number)); return a.map((v, k) => (v + b[k]) / 2); };
const mean = (list) => (list.length ? [0, 1, 2].map((k) => list.reduce((s, p) => s + p[k], 0) / list.length) : null), round = (p, d = 2) => p.map((v) => +v.toFixed(d));

function solved(file) {                                          // the answer of a test, as 3D Builds saves it
  const text = readFileSync(file, 'utf8'), raw = gunzipSync(Buffer.from(text.slice(text.indexOf(',') + 1), 'base64')), end = raw.indexOf(10), head = JSON.parse(raw.subarray(0, end).toString()); let at = end + 1;
  const fill = (x) => { if (typeof x !== 'object' || x === null) return x; if ('$bytes' in x) { const b = raw.subarray(at, at + x.$bytes); at += x.$bytes; return b; } for (const k of Object.keys(x)) x[k] = fill(x[k]); return x; }; return fill(head);
}
function widest(b, step) { const n = b.length / 4, last = [0, 0, 0]; let most = 0; const p = [0, 0, 0]; for (let i = 0; i < n; i++) { const a = b[i] | (b[n + i] << 8) | (b[2 * n + i] << 16) | (b[3 * n + i] << 24), c = i % 3; last[c] += (a >>> 1) ^ -(a & 1); p[c] = last[c] * step; if (c === 2) most = Math.max(most, Math.hypot(...p)); } return most; }

export function layers({ project, out, own, home = join(HERE, 'layers') }) {
  const to = join(out, 'layer'), M = JSON.parse(readFileSync(join(out, 'model.json'), 'utf8')), kinds = M[1].kinds, parts = new Map(M.slice(2).map((p) => [p.name, p])), said = [], tests = []; rmSync(to, { recursive: true, force: true }); const files = [], put = (name, text) => { mkdirSync(to, { recursive: true }); writeFileSync(join(to, name), text); files.push(`layer/${name}`); };
  for (const f of readdirSync(project).filter((f) => f.endsWith('.stress.txt')).sort()) {
    const name = f.slice(0, -'.stress.txt'.length); try {
      const T = JSON.parse(readFileSync(join(project, `${name}.test.txt`), 'utf8')), S = solved(join(project, f)), A = S.answer, part = T.body || (parts.size === 1 ? [...parts.keys()][0] : ''), p = parts.get(part); if (!p) { said.push(`${T.title}: left out, because no part is called ${part || 'anything in the test'}`); continue; }
      // The test stands in the part's own axes. It is shown only where those are the axes of the design as it is drawn.
      const k = kinds[p.kind], far = p.size.map((s, c) => { const box = [0, 1].map((h) => k.lo[c] + (h ? s : 0)); return Math.max(Math.abs(p.m[9 + c] + box[0] - S.solid.box[0][c]), Math.abs(p.m[9 + c] + box[1] - S.solid.box[1][c])); }), flat = [1, 0, 0, 0, 1, 0, 0, 0, 1].every((v, c) => Math.abs(v - p.m[c]) < 1e-4);
      if (!flat || Math.max(...far) > 0.6) { said.push(`${T.title}: left out, because the part has changed or stands turned (${Math.max(...far).toFixed(1)} mm off). Run the test again, or give the part the axes of the design`); continue; }
      const rows = {}, blocks = []; let at = 0; for (const [key, q, stride] of [['xyz', A.skin.xyz, 3], ['tri', A.skin.tri, 1], ['face', A.skin.face, 1], ['stress', A.stress, 1], ['move', A.move, 3]]) { rows[key] = { at, bytes: q.bytes.length, step: q.step, stride }; blocks.push(q.bytes); at += q.bytes.length; }
      const factors = A.figures.filter((g) => /factor/i.test(g.name)), n = tests.length + 1, file = `stress-${n}.txt`; if (!factors.length) { said.push(`${T.title}: left out, because it has no safety factor`); continue; }
      const forces = T.forces.map((q) => { const v = (q.newtons || []).map(Number), l = Math.hypot(...v), where = (Array.isArray(q.spot) && q.spot.map(Number)) || mean((q.faces || []).map(middle).filter(Boolean)); return where && { name: q.name, at: round(where), way: l ? round(v.map((c) => c / l), 4) : null, newtons: l ? +l.toFixed(1) : 0 }; }).filter(Boolean), clamps = T.clamps.map((q) => { const where = mean((q.faces || []).map(middle).filter(Boolean)); if (where && q.between) ['x', 'y', 'z'].forEach((c, k) => { const b = q.between[c]?.map(Number); if (b?.length === 2 && b.every(Number.isFinite)) where[k] = (b[0] + b[1]) / 2; }); return where && { name: q.name, at: round(where) }; }).filter(Boolean);
      put(file, gzipSync(Buffer.concat(blocks), { level: 9 }).toString('base64')); tests.push({ title: T.title, part, file, material: S.solid.material || T.partMaterial || '', target: T.target ?? 1, factor: Math.min(...factors.map((g) => g.value)), factors, peak: A.peak, peakAt: round(A.peakAt), moves: widest(A.move.bytes, A.move.step), size: S.solid.size, rough: !!A.isRough, forces, clamps, rows });
    } catch (e) { said.push(`${name}: left out, ${e.message}`); }
  }
  const scripts = []; if (tests.length) { put('stress.json', JSON.stringify({ tests })); put('stress.js', readFileSync(join(home, 'stress.js'), 'utf8')); scripts.push('stress'); said.push(`${tests.length} stress tests: ${tests.map((t) => t.title).join(', ')}`); }
  if (own && existsSync(own)) for (const f of readdirSync(own, { withFileTypes: true }).filter((f) => f.isFile() && !f.name.startsWith('.') && f.name !== 'README.md').map((f) => f.name).sort()) { if (!OK.test(f) || f === 'layer.js' || files.includes(`layer/${f}`)) { said.push(`${f}: left out, its name can't be used`); continue; } mkdirSync(to, { recursive: true }); copyFileSync(join(own, f), join(to, f)); files.push(`layer/${f}`); if (f.endsWith('.js') && !f.endsWith('.part.js')) scripts.push(f.slice(0, -3)); }
  if (scripts.length) put('layer.js', `// Made by layers.mjs from the files beside it.\n${scripts.map((s, n) => `import f${n} from './${s}.js';\n`).join('')}export { ${scripts.map((_, n) => `f${n}`).join(', ')} };\n`);
  return { files, said };
}
if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const a = {}; for (let i = 2; i < process.argv.length; i += 2) a[process.argv[i].replace(/^--/, '')] = process.argv[i + 1]; const { files, said } = layers({ project: a.project, out: a.out, own: a.own }); for (const s of said) console.log(s); console.log(files.length ? `publish to the viewer: ${files.join(', ')}` : 'this design has no layer of its own');
}
