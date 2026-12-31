#!/usr/bin/env node
// Makes a design's viewer: the page, and the files that it loads. Node 18 or later, nothing to install.
//
//   node refresh.mjs --cad <3D Builds command> --project <folder with main.asm.txt> --out <folder for the viewer>
//        [--source <link of the 3D Builds page>] [--title "Name"] [--still yes] [--at <time>] [--keep yes]
//        [--history <folder>, or no] [--groups <file>, or no] [--layer <folder>, or no]
//
// <3D Builds command> is one file that runs it, called as: <command> model.build <folder> '<JSON>'.
// The design is built twice, the second time with every joint moved a little, which shows the viewer what each joint
// carries. --still yes skips that, and the viewer then has no joints.
// Beside the project folder it looks for viewer-history/ (which it makes), viewer-groups.json and viewer-layer/.
// --at is the time of the last save, as in 2026-01-31T18:00:00Z, if that was a while ago.
import { spawn, spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdtempSync, mkdirSync, readFileSync, writeFileSync, existsSync, rmSync, readdirSync, copyFileSync } from 'node:fs';
import { tmpdir, homedir } from 'node:os';
import { join, dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { readBuild, plan, poseText, unitOf } from './motion.mjs';
import { record } from './history.mjs';
import { thumb } from './card.mjs';
import { group } from './groups.mjs';
import { layers } from './layers.mjs';

const arg = {};
for (let i = 2; i < process.argv.length; i += 2) arg[process.argv[i].replace(/^--/, '')] = process.argv[i + 1];
for (const k of ['cad', 'project', 'out']) if (!arg[k]) { console.error('missing --' + k); process.exit(2); }
const saved = resolve(arg.project), beside = (n) => join(saved, '..', n), tmp = mkdtempSync(join(tmpdir(), 'cadview-')), project = wired(), t0 = Date.now(), secs = () => ((Date.now() - t0) / 1000).toFixed(0) + ' s';
// A build can keep its wires out of the 3D model until someone asks for them: `param show_wires: count = 0 in 0..1`. The viewer has
// its own Wires button, so it needs them all. They are switched on in a scratch copy, and the version history keeps the files as saved.
function wired() {
  const files = readdirSync(saved, { withFileTypes: true }).filter((f) => f.isFile()).map((f) => f.name), off = /^([ \t]*param show_wires: count = )0\b/m, texts = new Map(), copy = join(tmp, 'wired', 'project');
  for (const f of files) if (/\.asm\.txt$/.test(f)) { const was = readFileSync(join(saved, f), 'utf8'); if (off.test(was)) texts.set(f, was.replace(off, (all, head) => head + '1')); }
  if (!texts.size) return saved; mkdirSync(copy, { recursive: true }); for (const f of files) if (texts.has(f)) writeFileSync(join(copy, f), texts.get(f)); else copyFileSync(join(saved, f), join(copy, f));
  console.log(`wires switched on for the viewer, in ${texts.size} files of a scratch copy`); return copy;
}
// Each run gets its own scratch folder, because the command may keep files of its own there.
let runs = 0;
function call(where, name, asked) {
  const own = join(tmp, 'run' + runs++); mkdirSync(own); return new Promise((done) => {
    const p = spawn(resolve(arg.cad), [name, where, JSON.stringify({ minutes: 20, json: true, ...asked })], { env: { ...process.env, TMPDIR: own, TMP: own, TEMP: own } }); let out = '', bad = '';
    p.stdout.setEncoding('utf8').on('data', (d) => { out += d; }); p.stderr.setEncoding('utf8').on('data', (d) => { bad += d; }); p.on('error', (e) => done({ errors: [String(e)] }));
    p.on('close', () => { try { const v = JSON.parse(out); done({ ...v, errors: (v.messages || []).filter((m) => m.level === 'ERROR').map((m) => m.text) }); } catch { done({ errors: [(out + bad).slice(0, 3000) || 'the command said nothing'] }); } });
  });
}
const bodiesOf = (v) => (v.parts || []).map((p) => `"${p.name}": about x ${p.xMm.join('..')}, y ${p.yMm.join('..')}, z ${p.zMm.join('..')} mm${p.mm3 != null ? `, ${p.mm3} mm3` : ''}${p.mass ? `, ${p.mass.value} ${p.mass.unit}` : ''}`);

// An export leaves out the colours of single faces, as in "color label.top". In a scratch copy, each of them gets a note on the
// same faces, whose name tells the colour, because notes are exported with the faces that they stand on.
function painted() {
  const files = readdirSync(project, { withFileTypes: true }).filter((f) => f.isFile() && !/\.(stress|mesh)\.txt$/.test(f.name)).map((f) => f.name), copy = join(tmp, 'painted', 'project'), texts = new Map(); let n = 0;
  for (const f of files) if (/\.part\.txt$/.test(f)) { const was = readFileSync(join(project, f), 'utf8'), now = was.replace(/^([ \t]*)color[ \t]+([a-z_][\w.[\]]*)[ \t]+"#([0-9a-f]{6})"[^\n]*$/gim, (line, pad, faces, hex) => `${line}\n${pad}tolerance viewer_paint_${++n}_${hex.toLowerCase()} = profile(${faces}, within: 1 mm)`); if (now !== was) texts.set(f, now); }
  if (!n) return project; mkdirSync(copy, { recursive: true }); for (const f of files) if (texts.has(f)) writeFileSync(join(copy, f), texts.get(f)); else copyFileSync(join(project, f), join(copy, f)); return copy;
}
const stl = join(tmp, 'all.stl'), step = join(tmp, 'all.step'), posed = join(tmp, 'posed.stl'), extra = {};
const build = arg.still ? { joints: [] } : readBuild(project), made = build.joints.length ? plan(build) : null;
const posing = made && Object.fromEntries(poseText(made.pose, made.drivers).split(',').map((t) => { const [k, v] = t.split('='); return [k, v.replace(/([\d.])\s*([a-z]+)$/i, '$1 $2')]; }));
const second = made && call(project, 'model.export', { file: posed, pose: posing }), look = painted(), errors = [];
for (const [name, asked] of [['model.export', { file: stl }], ['model.export', { file: step }], ['model.build', {}]]) { const v = await call(look, name, asked); errors.push(...v.errors); if (name === 'model.build') extra.lines = bodiesOf(v); }
const lines = extra.lines; delete extra.lines;
if (!existsSync(stl) || !lines.length) { console.error([...new Set(errors)].slice(0, 30).join('\n')); console.error('The design did not build, so the viewer was left alone.'); process.exit(1); }
if (errors.length) console.warn('The build names errors, so parts may be missing:\n' + [...new Set(errors)].slice(0, 10).join('\n'));
writeFileSync(join(tmp, 'bodies.txt'), lines.join('\n') + '\n');
console.log(`built in ${secs()}, ${lines.length} bodies${existsSync(step) ? '' : ', no STEP file (titles and colors will be plain)'}`);

if (made) {
  const { drivers } = made; await second;
  // A joint inside a closed loop is driven by another one, and by how much is measured at nine places.
  const free = build.joints.filter((j) => j.free && j.type === 'slide'); extra.curves = {};
  for (const loop of build.loops) for (const J of free.filter((j) => j.node.path.join('.') === loop.path.join('.'))) {
    const near = loop.path.map((p) => p + '.').join(''), lead = drivers.find((d) => d.limit && d.name.startsWith(near)); if (!lead) continue;
    const files = readdirSync(project).filter((f) => /\.(asm|part)\.txt$/.test(f)).sort(), h = createHash('sha256'); for (const f of files) h.update(f).update(readFileSync(join(project, f)));
    const kept = join(homedir(), '.cache', 'cadview', h.digest('hex').slice(0, 24) + '-' + J.name + '.json'); if (existsSync(kept)) { extra.curves[J.name] = JSON.parse(readFileSync(kept, 'utf8')); continue; }
    const own = (n) => n.slice(near.length), part = own([...J.node.path, ...J.b.split('.').slice(0, -1)].join('.')), xs = [...new Set([lead.start, ...Array.from({ length: 9 }, (_, i) => lead.limit[0] + ((lead.limit[1] - lead.limit[0]) * i) / 8)])].sort((a, b) => a - b);
    const middle = async (x) => { const l = bodiesOf(await call(project, 'model.build', { only: loop.file.replace(/\.txt$/, ''), pose: { [own(lead.name)]: `${x} ${unitOf(lead)}` } })).find((s) => s.startsWith(`"${part}"`) || s.startsWith(`"${part}.`) || s.startsWith(`"${part}[`)); return l && /x (\S+)\.\.(\S+), y (\S+)\.\.(\S+), z (\S+)\.\.(\S+) mm/.exec(l).slice(1).map(Number); };
    const got = []; for (const x of xs) got.push([x, await middle(x)]); if (got.some((g) => !g[1])) { console.warn(`${J.name}: could not measure it`); continue; }
    const zero = got.find((g) => g[0] === lead.start)[1], c = { driver: lead.name, values: got.map(([x, b]) => [x, [0, 2, 4].map((k) => (b[k] - zero[k] + b[k + 1] - zero[k + 1]) / 2)]) };
    extra.curves[J.name] = c; mkdirSync(dirname(kept), { recursive: true }); writeFileSync(kept, JSON.stringify(c)); console.log(`measured how ${J.name} follows ${lead.name}, ${secs()}`);
  }
  console.log(existsSync(posed) ? `built again with ${drivers.length} joints moved, ${secs()}` : 'The moved copy gave no STL, so the viewer gets no joints.');
}
writeFileSync(join(tmp, 'motion.json'), JSON.stringify(extra));
const more = [...(arg.title ? ['--title', arg.title] : []), ...(arg.at ? ['--at', arg.at] : []), ...(existsSync(posed) ? ['--posed', posed, '--motion', join(tmp, 'motion.json')] : [])];
const r = spawnSync(process.execPath, ['--max-old-space-size=8000', join(dirname(fileURLToPath(import.meta.url)), 'export.mjs'), '--stl', stl, '--step', step, '--bodies', join(tmp, 'bodies.txt'), '--project', project, '--source', arg.source || '', '--out', arg.out, ...more], { stdio: 'inherit' });
if (r.status || arg.keep) console.log("kept", tmp); else rmSync(tmp, { recursive: true });
if (!r.status) {
  const files = ['model.json', 'model.bin.txt'], sorted = arg.groups || beside('viewer-groups.json');
  // A build that is one long list gets its sub-assemblies from a file, where there is one.
  if (arg.groups !== 'no' && existsSync(sorted)) try { const g = group({ out: arg.out, spec: JSON.parse(readFileSync(sorted, 'utf8')) }); console.log(`sorted into assemblies: ${Object.entries(g.count).map(([k, n]) => `${k} ${n}`).join(', ')}${g.unused.length ? `. No part has these names from ${sorted}: ${g.unused.join(', ')}` : ''}`); } catch (e) { console.error('The parts were not sorted into assemblies:', e.message); }
  if (arg.history !== 'no') try {
    const { fresh, all, old } = record({ out: arg.out, store: arg.history || beside('viewer-history'), project: saved }); files.push('history.json', ...fresh); if (old.length) console.log(`remove from the viewer: ${old.join(', ')}`);
    if (all.length > fresh.length) console.log(`If you left out a publish since the last refresh, publish every file in ${join(arg.out, 'history')} too.`);
  } catch (e) { console.error('The earlier versions were left as they were:', e.message); }
  // Phones open a lighter copy of the shapes. Made last, because it carries the marks that the history gives each shape.
  if (spawnSync(process.execPath, ['--max-old-space-size=8000', join(dirname(fileURLToPath(import.meta.url)), 'light.mjs'), arg.out], { stdio: 'inherit' }).status) console.error('NO LIGHT COPY WAS MADE. Phones would open the full shapes, and a big design may not open there at all.'); else files.push('light.json', 'light.bin.txt', 'detail.bin.txt');
  // What only this design has, on top of the shared viewer: its stress tests, and its own files from viewer-layer/.
  if (arg.layer !== 'no') try { const L = layers({ project: saved, out: arg.out, own: arg.layer || beside('viewer-layer') }); for (const s of L.said) console.log(`layer: ${s}`); files.push(...L.files); console.log(L.files.length ? 'If the viewer has other files under layer/, remove them.' : 'no layer of its own'); } catch (e) { console.error('The layer was not made:', e.message); }
  // The shared viewer comes along each time, so that no design falls behind.
  const base = join(dirname(fileURLToPath(import.meta.url)), 'page'); if (existsSync(join(base, 'viewer.js'))) { for (const f of ['index.html', 'viewer.css', 'viewer.js']) copyFileSync(join(base, f), join(arg.out, f)); files.push('index.html', 'viewer.css', 'viewer.js'); }
  try { thumb(arg.out); files.push('thumb.png'); } catch (e) { console.error('No preview picture was made:', e.message); }
  console.log(`the viewer is in ${arg.out}. Publish:  ${files.join(', ')}`);
}
console.log(`done in ${secs()}`); process.exit(r.status ?? 1);
