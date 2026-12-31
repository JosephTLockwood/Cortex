#!/usr/bin/env node
// Keeps the earlier versions of a design, so that its viewer can show and compare them, and so that the 3D model can go back to one.
//
//   node history.mjs list --history <folder>
//   node history.mjs restore --history <folder> --version <id> --to <empty folder>
//
// refresh.mjs adds a version by itself, with the model's own files. <folder> is viewer-history/ beside the project folder.
// The viewer gets history.json, one small file for each earlier version, and "packs" that hold the shapes that the newest
// version no longer has. A shape is kept once.
import { readFileSync, writeFileSync, existsSync, mkdirSync, readdirSync, unlinkSync, copyFileSync, statSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { gzipSync, gunzipSync } from 'node:zlib';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

const MOST = 30, ROOM = 6e7;
const sha = (b) => createHash('sha256').update(b).digest('hex'), pack = (b) => gzipSync(b, { level: 9 }).toString('base64'), open = (t) => gunzipSync(Buffer.from(t, 'base64'));
const readModel = (text) => { const [info, { kinds }, ...parts] = JSON.parse(text); return { info, kinds, parts }; };
export const writeModel = (m) => '[\n' + [m.info, { kinds: m.kinds }, ...m.parts].map((x) => JSON.stringify(x)).join(',\n') + '\n]\n';

// Cuts the shape file into the bytes of each shape, and gives each one a name that is made from what it holds. A shape's bytes
// give its face colors as places in the design's list of colors, so the colors themselves count toward the name.
export function shapes(m, raw) {
  let o = 0; const out = new Map();
  for (const k of m.kinds) {
    const from = o, dye = o + 13 * k.v + 3 * k.i + 3 * k.l; o = dye + (k.c ? 2 * k.v : 0) + 9 * k.e + 3 * k.f; const types = raw.subarray(o, o + k.f); o += k.f; let round = 0; for (const t of types) if (t > 1) round++; o += 20 * round;
    const h = createHash('sha256').update(raw.subarray(from, dye)).update(raw.subarray(dye + (k.c ? 2 * k.v : 0), o)).update(JSON.stringify([k.lo, k.s]));
    if (k.c) { const used = new Uint16Array(k.v); for (let i = 0; i < k.v; i++) used[i] = raw[dye + i] | (raw[dye + k.v + i] << 8); h.update([...used].map((v) => (v ? m.info.paints[v - 1] : '')).join()); }
    k.h = h.digest('hex').slice(0, 14); out.set(k.h, raw.subarray(from, o));
  }
  if (o !== raw.length) throw Error('the shape file does not match its parts list'); return out;
}
const same = (a, b) => { const s = (m) => sha(JSON.stringify([m.kinds.map((k) => k.h), m.parts, m.info.joints, m.info.poses, m.info.cables])); return s(a) === s(b); };
const idOf = (at) => at.replace(/\D/g, '').slice(0, 14);

function keepFiles(store, id, project) {
  const list = {}; for (const f of readdirSync(project, { withFileTypes: true })) if (f.isFile()) { const b = readFileSync(join(project, f.name)), h = sha(b); list[f.name] = h; const to = join(store, 'files', h); if (!existsSync(to)) writeFileSync(to, b); }
  writeFileSync(join(store, 'source', id + '.json'), JSON.stringify(list)); return Object.keys(list).length;
}

// Takes the model that was just made in "out", and puts the one that it replaces among the earlier versions.
export function record({ out, store, project }) {
  for (const d of ['', 'live', 'history', 'files', 'source']) mkdirSync(join(store, d), { recursive: true });
  const book = join(store, 'history.json'), H = existsSync(book) ? JSON.parse(readFileSync(book, 'utf8')) : { versions: [], packs: [] };
  const now = readModel(readFileSync(join(out, 'model.json'), 'utf8')), raw = open(readFileSync(join(out, 'model.bin.txt'), 'latin1')), have = shapes(now, raw); writeFileSync(join(out, 'model.json'), writeModel(now)); const id = idOf(now.info.savedAt); let fresh = [];
  const live = join(store, 'live', 'model.json');
  if (existsSync(live)) {
    const was = readModel(readFileSync(live, 'utf8')), old = shapes(was, open(readFileSync(join(store, 'live', 'model.bin.txt'), 'latin1'))), last = idOf(was.info.savedAt), head = H.versions.find((v) => v.id === last);
    if (!same(was, now)) {
      if (head) { head.file = `history/${last}.txt`; writeFileSync(join(store, head.file), pack(JSON.stringify([was.info, { kinds: was.kinds }, ...was.parts]))); fresh.push(head.file); }
    } else { H.versions = H.versions.filter((v) => v.id !== last); if (existsSync(join(store, 'source', last + '.json'))) unlinkSync(join(store, 'source', last + '.json')); }
    // Every shape that an earlier version uses is in the newest model or in a pack.
    const packed = new Set(H.packs.flatMap((p) => p.shapes.map((s) => s[0]))), gone = [...old].filter(([h]) => !have.has(h) && !packed.has(h));
    if (gone.length) { const file = `history/${last}-shapes.txt`; writeFileSync(join(store, file), pack(Buffer.concat(gone.map((g) => g[1])))); H.packs.push({ file, paints: was.info.paints || [], shapes: gone.map(([h, b]) => [h, b.length]) }); fresh.push(file); }
  }
  const grams = now.parts.reduce((s, p) => s + (p.only ? 0 : p.grams || 0), 0);
  H.versions = [{ id, at: now.info.savedAt, title: now.info.change?.title || '', reason: now.info.change?.reason || '', parts: now.parts.filter((p) => !p.only).length, grams: Math.round(grams), ...(project ? { source: true } : {}) }, ...H.versions.filter((v) => v.id !== id)];
  // The oldest ones go once there are too many of them, or once they take too much room for the page.
  const before = new Set([...H.versions.map((v) => v.file), ...H.packs.map((p) => p.file)].filter(Boolean)), room = (f) => statSync(join(store, f)).size; for (;;) {
    const used = new Set(); for (const v of H.versions) if (v.file) for (const k of JSON.parse(open(readFileSync(join(store, v.file), 'latin1')))[1].kinds) used.add(k.h);
    H.packs = H.packs.filter((p) => p.shapes.some((s) => used.has(s[0]))); if (H.versions.length < 3 || (H.versions.length <= MOST && [...H.versions.map((v) => v.file).filter(Boolean), ...H.packs.map((p) => p.file)].reduce((s, f) => s + room(f), 0) <= ROOM)) break; H.versions.pop();
  }
  copyFileSync(join(out, 'model.json'), live); copyFileSync(join(out, 'model.bin.txt'), join(store, 'live', 'model.bin.txt')); writeFileSync(book, JSON.stringify(H));
  // The model's own files, so that the design can be put back.
  if (project) keepFiles(store, id, project);
  const keep = new Set([...H.versions.map((v) => v.file), ...H.packs.map((p) => p.file)].filter(Boolean)); mkdirSync(join(out, 'history'), { recursive: true }); for (const f of keep) copyFileSync(join(store, f), join(out, f)); writeFileSync(join(out, 'history.json'), JSON.stringify(H));
  const size = [...keep].reduce((s, f) => s + statSync(join(store, f)).size, 0); console.log(`${H.versions.length} versions kept, ${(size / 1e6).toFixed(1)} MB for the earlier ones`); return { fresh: fresh.filter((f) => keep.has(f)), all: [...keep], old: [...before].filter((f) => !keep.has(f) && !fresh.includes(f)), count: H.versions.length };
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const [, , what, ...rest] = process.argv, arg = {}; for (let i = 0; i < rest.length; i += 2) arg[rest[i].replace(/^--/, '')] = rest[i + 1];
  const store = arg.history; if (!store) { console.error('missing --history'); process.exit(2); } const book = join(store, 'history.json'); if (!existsSync(book)) { console.error('no versions are kept for that design'); process.exit(1); } const H = JSON.parse(readFileSync(book, 'utf8'));
  if (what === 'list') for (const v of H.versions) console.log(v.id, v.at, `${v.parts} parts`, existsSync(join(store, 'source', v.id + '.json')) ? 'can be put back' : 'to look at only', v.title);
  else if (what === 'restore') {
    const file = join(store, 'source', arg.version + '.json'); if (!arg.to || !existsSync(file)) { console.error(arg.to ? 'the files of that version were not kept' : 'missing --to'); process.exit(1); }
    mkdirSync(arg.to, { recursive: true }); if (readdirSync(arg.to).length) { console.error('that folder is not empty'); process.exit(1); }
    const list = JSON.parse(readFileSync(file, 'utf8')); for (const [n, h] of Object.entries(list)) copyFileSync(join(store, 'files', h), join(arg.to, n)); console.log(`${Object.keys(list).length} files of version ${arg.version} are in ${arg.to}`);
  } else { console.error('say list or restore'); process.exit(2); }
}
