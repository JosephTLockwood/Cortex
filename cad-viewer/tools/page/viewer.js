'use strict';
{
const $ = (id) => document.getElementById(id);
// How often the page closed itself while it did something. A day later that is forgotten, since closing the app at the wrong moment looks the same.
const tally = { get(k) { const v = store.get(k, 0); return v && v.at > Date.now() - 864e5 ? v.n : 0; }, set(k, n) { store.set(k, n ? { n, at: Date.now() } : 0); } };
const MADE = 'Dec 24, 4:50 PM';
const store = { get(k, d) { try { return JSON.parse(localStorage.getItem('cadview.' + k)) ?? d; } catch { return d; } }, set(k, v) { if (store.shut) return; try { localStorage.setItem('cadview.' + k, JSON.stringify(v)); } catch { /* private window */ } } };

// ---------------------------------------------------------------- small maths
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const add = (a, b, s = 1) => [a[0] + b[0] * s, a[1] + b[1] * s, a[2] + b[2] * s];
const unit = (a) => { const l = Math.hypot(...a) || 1; return a.map((x) => x / l); };
const qmul = (a, b) => [a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0], a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2]];
const qaxis = (v, t) => { const s = Math.sin(t / 2); return [v[0] * s, v[1] * s, v[2] * s, Math.cos(t / 2)]; };
const qnorm = (q) => { const l = Math.hypot(...q); return q.map((x) => x / l); };
// rows of the matrix that takes the world to the screen: right, up, toward the viewer
const qrows = ([x, y, z, w]) => [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]];
const qfrom = (toward, up) => {
  const t = unit(toward), r = unit(cross(up, t)), u = cross(t, r), m = [r, u, t], tr = r[0] + u[1] + t[2];
  if (tr > 0) { const s = Math.sqrt(tr + 1) * 2; return [(m[2][1] - m[1][2]) / s, (m[0][2] - m[2][0]) / s, (m[1][0] - m[0][1]) / s, s / 4]; }
  const i = r[0] > u[1] && r[0] > t[2] ? 0 : u[1] > t[2] ? 1 : 2, j = (i + 1) % 3, k = (i + 2) % 3;
  const s = Math.sqrt(1 + m[i][i] - m[j][j] - m[k][k]) * 2, q = [0, 0, 0, (m[k][j] - m[j][k]) / s];
  q[i] = s / 4; q[j] = (m[j][i] + m[i][j]) / s; q[k] = (m[k][i] + m[i][k]) / s; return q;
};
// A placement is 12 numbers: three columns, then the origin.
const move = (F, p) => [F[0] * p[0] + F[3] * p[1] + F[6] * p[2] + F[9], F[1] * p[0] + F[4] * p[1] + F[7] * p[2] + F[10], F[2] * p[0] + F[5] * p[1] + F[8] * p[2] + F[11]];
const swing = (F, v) => [F[0] * v[0] + F[3] * v[1] + F[6] * v[2], F[1] * v[0] + F[4] * v[1] + F[7] * v[2], F[2] * v[0] + F[5] * v[1] + F[8] * v[2]];
const unmove = (F, p) => { const q = [p[0] - F[9], p[1] - F[10], p[2] - F[11]]; return [0, 3, 6].map((c) => F[c] * q[0] + F[c + 1] * q[1] + F[c + 2] * q[2]); };
const both = (A, B) => [...swing(A, B.slice(0, 3)), ...swing(A, B.slice(3, 6)), ...swing(A, B.slice(6, 9)), ...move(A, B.slice(9))];
const slerp = (a, b, t) => { let d = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3]; if (d < 0) { b = b.map((x) => -x); d = -d; } if (d > 0.9995) return qnorm(a.map((x, i) => x + (b[i] - x) * t)); const o = Math.acos(d), s = Math.sin(o); return a.map((x, i) => (x * Math.sin((1 - t) * o) + b[i] * Math.sin(t * o)) / s); };

// ---------------------------------------------------------------- state
let info, kinds = [], parts = [], gl, prog = {}, ready = false;
const hidden = new Set(), ghost = new Set(), picked = new Set(); let isolated = null, alone = false, only = '', hover = -1, freshParts = [];
const cam = { q: [0, 0, 0, 1], at: [0, 0, 0], s: 1 };            // s: millimetres to a pixel
let box = { lo: [0, 0, 0], hi: [1, 1, 1] }, cut = { on: false, n: [1, 0, 0], d: 0 }, explode = 0, measuring = false, mm = true, wheelFlip = store.get('wheel', false), edges = store.get('edges', true);
const PHONE = matchMedia('(max-width:760px),(max-height:500px) and (pointer:coarse)'), phone = () => PHONE.matches; let touchy = matchMedia('(pointer:coarse)').matches;
const ICON = {
  list: '<path d="M8.5 6.5h11M8.5 12h11M8.5 17.5h11M4.5 6.5h.01M4.5 12h.01M4.5 17.5h.01"/>', fit: '<path d="M4 9V6.5A2.5 2.5 0 0 1 6.5 4H9M15 4h2.5A2.5 2.5 0 0 1 20 6.5V9M20 15v2.5a2.5 2.5 0 0 1-2.5 2.5H15M9 20H6.5A2.5 2.5 0 0 1 4 17.5V15"/>',
  motion: '<path d="M4 8h9M18 8h2M4 16h2M11 16h9"/><circle cx="15.5" cy="8" r="2.5"/><circle cx="8.5" cy="16" r="2.5"/>', explode: '<rect x="4" y="4" width="6" height="6" rx="1.5"/><rect x="14" y="4" width="6" height="6" rx="1.5"/><rect x="4" y="14" width="6" height="6" rx="1.5"/><rect x="14" y="14" width="6" height="6" rx="1.5"/>',
  wires: '<path d="M4 4.500v3a4.500 4.500 0 0 0 4.500 4.500h7a4 4 0 0 1 4 4v3.500M9 4.500v1.500a2.500 2.500 0 0 0 2.500 2.500h4a4.500 4.500 0 0 1 4 2.500"/><circle cx="4" cy="3.500" r="1.200"/>',
  edges: '<path d="M12 3.5 19.5 7.700v8.600L12 20.5l-7.5-4.200V7.700zM4.5 7.700 12 12l7.5-4.300M12 12v8.5"/>', eye: '<path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z"/><circle cx="12" cy="12" r="3"/>', eyeoff: '<path d="M9 5.900A9 9 0 0 1 12 5.5C18 5.5 21.5 12 21.5 12a16 16 0 0 1-3 3.700M6 7.600A16 16 0 0 0 2.5 12S6 18.5 12 18.5a9 9 0 0 0 4.200-1M4 4l16 16"/>',
  mic: '<rect x="9" y="3.500" width="6" height="11" rx="3"/><path d="M5.500 11.500a6.500 6.500 0 0 0 13 0M12 18v3"/>', pen: '<path d="M4.500 19.500l1-4.200L16.300 4.500a1.700 1.700 0 0 1 2.400 0l.8.8a1.700 1.700 0 0 1 0 2.400L8.700 18.500zM14.300 6.500l3.200 3.200"/>', arrow: '<path d="M5 19 18.500 5.500M10 5h9v9"/>', rub: '<path d="M9 19.500h11M5.200 14.800l8.700-9a1.600 1.600 0 0 1 2.300 0l3.600 3.600a1.600 1.600 0 0 1 0 2.300l-7.600 7.800H9.300l-4.100-3.300a1 1 0 0 1 0-1.400zM9.500 10.300l6 5.700"/>', thick: '<path d="M5 8h14" stroke-width="1.500"/><path d="M5 15.500h14" stroke-width="4.500"/>',
  stress: '<path d="M4 9.500c5 0 10.500 1.500 14.500 7M4 14.500c4 0 8 1 11 4.500M4 6.500v11M18.500 16.500 15 19M17.500 3.500v7M15 8l2.500 2.500L20 8"/>',
  sim: '<path d="M4.200 17.500a9 9 0 1 1 15.600 0"/><path d="M12 13.500l4-4.500"/><circle cx="12" cy="13.500" r="1.600"/><path d="M12 4.500v2M4.500 11l1.900.600M19.500 11l-1.900.600"/>',
  bare: '<path d="M14 4h6v6M20 4l-6.5 6.5M10 20H4v-6M4 20l6.5-6.5"/>', back: '<path d="M20 10h-6V4M14 10l6-6M4 14h6v6M10 14l-6 6"/>', undo: '<path d="M8 5 4 9l4 4M4 9h10.5a5 5 0 0 1 0 10H11"/>', help: '<circle cx="12" cy="12" r="8.5"/><path d="M9.700 9.600a2.400 2.400 0 1 1 3.400 2.300c-.8.400-1.100.9-1.100 1.700M12 16.600h.01"/>', menu: '<path d="M4.5 7.5h15M4.5 12h15M4.5 16.5h15"/>',
  close: '<path d="M6.5 6.5l11 11M17.5 6.5l-11 11"/>', plus: '<path d="M12 5v14M5 12h14"/>', home: '<path d="M4 11.5 12 4.5l8 7M6.5 9.800V19h11V9.800"/>', zoom: '<circle cx="10.5" cy="10.5" r="6"/><path d="M15 15l5 5"/>', left: '<path d="M14.5 6l-6 6 6 6"/>', down: '<path d="M7 10l5 5 5-5"/>', chev: '<path d="M9 5l7 7-7 7"/>',
  isolate: '<rect x="8.5" y="8.5" width="7" height="7" rx="1.5"/><path d="M4 7.5V5.5A1.5 1.5 0 0 1 5.5 4h2M16.5 4h2A1.5 1.5 0 0 1 20 5.5v2M20 16.5v2a1.5 1.5 0 0 1-1.5 1.5h-2M7.5 20h-2A1.5 1.5 0 0 1 4 18.5v-2"/>', ghost: '<circle cx="9.5" cy="12" r="5.5"/><circle cx="14.5" cy="12" r="5.5"/>',
  // Drawn for this page after what they show in Onshape: a round part cut open, a tape measure, a pair of scales, a line of versions.
  section: '<path d="M12 7 7 9.700v11l5-3.200zM12 7l5 2.700v11l-5-3.200z" class="f"/><path d="M7 9.700C5 9 3.800 7.900 3.800 6.700 3.800 4.600 7.500 3 12 3s8.200 1.600 8.200 3.700c0 1.200-1.200 2.300-3.200 3L12 7 7 9.700v11c-2-.700-3.200-1.800-3.200-3V6.700M17 9.700v11c2-.700 3.200-1.800 3.200-3V6.700M12 7v10.5L7 20.700M12 17.500l5 3.200"/><path d="M7.300 14.800l4.500-5M7.300 18.300l4.500-5M16.700 14.800l-4.500-5M16.700 18.300l-4.500-5" stroke-width="1.1"/>',
  measure: '<path d="M3 13h9.500V19.500H3z" class="f"/><path d="M10 13V8.500M10 8.500C10 6.300 12.500 4.500 15.500 4.500S21 6.300 21 8.500v7c0 2.300-2.200 4-5 4H3V13h12.500c3 0 5.500-1.900 5.500-4.300"/><ellipse cx="15.500" cy="8.600" rx="2.400" ry="1.500"/><path d="M6 19.500v-2.300M9 19.500v-3.200M12 19.500v-2.300M15 19.500v-3.200"/>',
  mass: '<path d="M3 13.500h6.500a3.250 2.800 0 0 1-6.500 0zM14.500 13.500H21a3.250 2.800 0 0 1-6.500 0z" class="f"/><path d="M12 4v15.500M8 20h8M5.500 5.500h13M6.250 5.500 3 13.500h6.500zM17.750 5.500l-3.250 8H21zM3 13.500a3.250 2.800 0 0 0 6.500 0M14.500 13.500a3.250 2.800 0 0 0 6.500 0"/>',
  ball: '<circle cx="12" cy="12" r="8.5"/><path d="M7.200 9.800A5.500 5.500 0 0 1 10.600 6.700"/>', history: '<circle cx="6" cy="5.500" r="2.300"/><circle cx="6" cy="18.500" r="2.300"/><circle cx="12" cy="11" r="1.900"/><path d="M6 7.800v8.400M6 14.500c0-2.500 1.500-3.500 4.100-3.500M12.500 5.500H20.500M16.500 11h4M12.500 18.500h8"/>', note: '<path d="M12 4.500c4.900 0 8.500 2.900 8.500 6.700S16.900 18 12 18c-.900 0-1.800-.100-2.600-.300L5 20.200l.900-4C4.400 15 3.500 13.200 3.500 11.200 3.500 7.400 7.100 4.500 12 4.500z"/><path d="M8.500 9.800h7M8.500 13h4.500"/>',
  amin: '<path d="M5 12h14M12 2.5V8.5M9.5 6 12 8.5 14.5 6M12 21.5v-6M9.5 18l2.5-2.5 2.5 2.5"/>', amax: '<path d="M5 3.5h14M5 20.5h14M12 6v12M9.5 8.5 12 6l2.5 2.5M9.5 15.5 12 18l2.5-2.5"/>', toX: '<path d="M6 6l12 12M18 10v8h-8"/>', toY: '<path d="M6 18 18 6M10 6h8v8"/>', toZ: '<path d="M12 20V4M6 10l6-6 6 6"/>',
};
const icon = (n) => `<svg class="i" viewBox="0 0 24 24" aria-hidden="true">${ICON[n]}</svg>`;
for (const b of document.querySelectorAll('[data-i]')) b.insertAdjacentHTML('afterbegin', icon(b.dataset.i));
// The filled part of a slider.
const slide = (r, v) => { if (v !== undefined) r.value = v; r.style.setProperty('--p', `${(100 * (r.value - r.min)) / (r.max - r.min || 1)}%`); };
addEventListener('input', (e) => { if (e.target.type === 'range') slide(e.target); }, true);
// Lengths are kept in millimetres, angles in degrees and masses in grams, and shown in the units that are picked.
const LEN = { mm: [1, 'Millimeter'], cm: [10, 'Centimeter'], m: [1000, 'Meter'], in: [25.4, 'Inch'], ft: [304.8, 'Foot'], yd: [914.4, 'Yard'] }, POWER = { len: 1, area: 2, vol: 3, four: 4 }; let len = 'mm', turnUnit = store.get('angle', 'deg');
const scaled = (v, u) => (u === 'mass' ? v / MASS[inMass()] : u === 'spin' ? v / MASS[inMass()] / LEN[len][0] ** 2 : u === 'ang' && turnUnit === 'rad' ? (v * Math.PI) / 180 : POWER[u] ? v / LEN[len][0] ** POWER[u] : v);
const unitOf = (u) => (u === 'mass' ? inMass() : u === 'spin' ? `${inMass()}·${len}²` : u === 'ang' ? turnUnit : POWER[u] ? len + ['', '²', '³', '⁴'][POWER[u] - 1] : '');
const brief = (n, u) => (Math.abs(n) < 1e-9 ? '0.000' : (Math.abs(n) < 1e-3 && !['len', 'ang', 'area'].includes(u)) || Math.abs(n) >= (u === 'spin' || u === 'four' ? 1e6 : 1e8) ? n.toExponential(3) : n.toFixed(3).replace(/^-(0\.000)$/, '$1')).replace('-', '−');
const say = (v, u) => `${brief(scaled(v, u), u)} ${unitOf(u)}`.trim();
const tell1 = (v, u) => { const n = scaled(v, u); return `${n.toFixed(n >= 100 ? 1 : n >= 1 || !n ? 2 : 3)} ${unitOf(u)}`; };
// A number to click: once for all of its digits, again for the short form. Either way it is copied.
function number(v, u, rough) {
  const n = scaled(v, u), short = brief(n, u), all = String(+n.toPrecision(12)).replace('-', '−'), b = document.createElement('b'), t = document.createElement('small'); b.textContent = short; t.textContent = unitOf(u) + (rough ? ' (approximate)' : ''); b.title = 'Click for every digit, and to copy it';
  b.onclick = async (e) => { e.stopPropagation(); const on = b.classList.toggle('whole'); b.textContent = on ? all : short; const c = b.textContent.replace('−', '-'); try { await navigator.clipboard.writeText(c); hint(`Copied ${c}`); } catch { const r = document.createRange(); r.selectNodeContents(b); getSelection().removeAllRanges(); getSelection().addRange(r); } }; return [b, t];
}
let span = 0, W = 1, H = 1, dpr = 1, dirty = false, stale = 2, views, centre = [0, 0, 0];
const undo = [];
let scene = ''; const guests = new Set();                        // the pose whose own parts are shown, and those brought up without it
let joints = [], vals = [], acts = -1, carried = new Set(), states = [], stateAt = 0, byHand = false, peek = false, hiddenHover = -1, rowOver = null, handled = -1;

// ---------------------------------------------------------------- loading
// A file of shapes comes as text, is unpacked while it arrives, and never stands in memory more than once. Phones have little of it.
const plainOf = (text) => { if (Uint8Array.fromBase64) return Uint8Array.fromBase64(text); const s = atob(text), out = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) out[i] = s.charCodeAt(i); return out; };
// The page asks for the files that every opening needs before this script is there. Each answer serves once.
// Another page of its owner can hold this viewer in a frame and say in the address where a design's files are (README, "Inside another page").
const FILES = globalThis.files || '', bring = (url) => fetch(FILES + url, { cache: 'no-cache' });
const ask = async (url) => { const early = globalThis.ahead?.get(url); globalThis.ahead?.delete(url); return (early && (await early)) || bring(url); };
async function unzip(url, total, say, size = 0) {                // total: how long the file is, size: how long it is once unpacked, where that is known
  const r = await ask(url); if (!r.ok) throw Error(`${url} answered ${r.status}`);
  const ds = new DecompressionStream('gzip'), put = ds.writable.getWriter(), take = ds.readable.getReader(), latin = new TextDecoder('latin1'), rd = r.body ? r.body.getReader() : null;
  const filled = (async () => {
    let all = new Uint8Array(size || 1 << 20), n = 0; for (;;) { const { done, value } = await take.read(); if (done) break; if (n + value.length > all.length) { if (size) throw Error(`${url} is longer than it should be`); const more = new Uint8Array(Math.max(all.length * 2, n + value.length)); more.set(all.subarray(0, n)); all = more; } all.set(value, n); n += value.length; }
    if (size && n !== size) throw Error(`${url} is shorter than it should be`); return size ? all : all.slice(0, n);
  })(); filled.catch(() => {});
  let left = '', n = 0; const give = async (bytes) => { const text = left + latin.decode(bytes), cut = text.length - (text.length % 4); left = text.slice(cut); if (cut) await put.write(plainOf(text.slice(0, cut))); };
  if (rd) for (;;) { const { done, value } = await rd.read(); if (done) break; n += value.length; say(Math.min(1, n / total)); await give(value); } else await give(new Uint8Array(await r.arrayBuffer()));
  await put.close(); return filled;
}
// ---- closer: the full shapes of what is being looked at ----
// A phone opens the light copy. Once the model stands still, the parts that take up most of the screen get their full shapes, as many as
// fit in the room for them, and those that went out of sight give theirs back. They come from a file in which each shape is packed by itself.
const ROOM = 300e3, DRAWS = 600e3, burnt = tally.get('closer'), CARE = ['pos', 'nor', 'idx', 'line', 'rows', 'first', 'type1', 'round', 'tris', 'edges', 'wide', 'type', 'wrap', 'lists', 'shared', 'v', 'i', 'l', 'true', 'was', 'shut'];
const nigh = { file: null, due: 0, busy: false, ready: false, turn: 0, off1: false };
const mayCloser = () => slim && slim.detail && lean === 1 && !fell && burnt < 2 && stops < 2 && !nigh.off1 && !past.at && !past.against;
const putOn = (k, from) => { for (const c of CARE) k[c] = from[c]; };
function dropCloser(k, gone) { if (!k.plain) return; putOn(k, k.plain); if (!gone) for (const [f, x] of k.bin) gl[f](x); k.plain = k.bin = null; k.rich = 0; stale = 2; }
function closerSoon() { clearTimeout(nigh.due); if (mayCloser()) nigh.due = setTimeout(closer, 900); }
const base = () => kinds.reduce((s, K) => { const k = K.plain || K; return s + (k.i / 3) * K.uses.reduce((t, i) => t + inView[i], 0); }, 0);
async function wantCloser() {                                              // which kinds should have their full shapes now, the most visible first
  if ((slim.far * dpr) / cam.s < 0.4) return []; const later1 = idsIn(0, 0, W, H, false, false, 'later'); stale = 2; const at = await later1, seen1 = new Map();
  for (let y = 1; y < H; y += 3) for (let x = 1; x < W; x += 3) { const i = at(x, y); if (i >= 0) seen1.set(parts[i].kind, (seen1.get(parts[i].kind) || 0) + 1); }
  const share = 1 + Math.max(burnt, stops); let room = ROOM / share, draws = Math.min(DRAWS, Math.max(0, 2200e3 - base())) / share; const out = [];
  for (const [n] of [...seen1].filter(([, c]) => c > 2).sort((a, b) => b[1] - a[1])) { const k = kinds[n], F = slim.full[n]; if (!F || k.cable) continue; const t = F.i / 3, d = t * k.uses.reduce((s, i) => s + inView[i], 0); if (!slim.detail.has(n)) continue; if (t > room || d > draws) continue; room -= t; draws -= d; out.push(n); }
  return out;
}
async function closer() {
  if (!ready || !mayCloser()) return; if (nigh.busy) { nigh.again = true; return; } if (!nigh.ready || gear || drag || pinch || tick0() || document.hidden || easel.n || waiting()) return closerSoon();
  const mine = kinds; let list = []; nigh.busy = true; nigh.again = false; try { list = await wantCloser(); } catch (e) { console.warn('what is in view is not known', e); } finally { nigh.busy = false; } if (mine !== kinds || !ready) return; if (nigh.again || gear || drag || pinch || tick0()) return closerSoon();
  const turn = ++nigh.turn; for (const n of list) kinds[n].wish = turn; const load = list.filter((n) => !kinds[n].plain); if (!load.length) return;
  // Room first: the ones that were wanted longest ago go.
  let held = kinds.reduce((s, k) => s + (k.rich || 0), 0) + load.reduce((s, n) => s + slim.full[n].i / 3, 0); for (const k of kinds.filter((k) => k.plain && k.wish !== turn).sort((a, b) => a.wish - b.wish)) { if (held <= ROOM / (1 + Math.max(burnt, stops))) break; held -= k.rich; dropCloser(k); }
  nigh.busy = true; nigh.again = false; doing('full shapes'); tally.set('closer', burnt + 1);
  try {
    if (!nigh.file) nigh.file = await packedFile('detail.bin.txt'); if (mine !== kinds || !ready) return; let last = performance.now(), a1 = aideNew(refining, () => {});
    for (const n of load) {
      const [a, b] = slim.detail.get(n), F = { ...slim.full[n], uses: kinds[n].uses, base: kinds[n].base }, bin = [], gz = nigh.file.slice(a, b), k = kinds[n]; let raw = null, d = null;
      if (a1) try { d = await aideAsk(a1, { do: 'fine', n, gz, k: slim.full[n], format: info.format }); } catch { a1 = null; } if (mine !== kinds || !ready) return; if (!d) raw = new Uint8Array(await new Response(gz.stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
      if (mine !== kinds || !ready) return; if (nigh.again) break;
      if (d) { let at = 0; Object.assign(F, { pos: d.pos, nor: d.nor, line: d.line, idx: d.tris[0], first: d.first, shut: d.shut, wide: d.wide, type1: k.type1, round: k.round, rows: k.rows.map((r, i) => { const o = { at, end: d.ends[i], a: r.a, b: r.b }; at = o.end; return o; }) }); unpack(F, d); } else if (decodeOne(F, raw, 0) !== raw.length) throw Error('the full shapes do not match'); F.true = F.was = undefined; dress(F, bin); gl.bindVertexArray(null);
      k.plain = { base: k.base }; for (const c of CARE) k.plain[c] = k[c]; putOn(k, F); k.bin = bin; stale = 2; k.rich = F.i / 3; k.wish = turn; await new Promise((f) => setTimeout(f, k.rich > 5e4 ? 60 : 8)); last = performance.now(); if (drag || pinch || gear) { nigh.again = true; break; }
    }
    quietly(); if (measuring && things.length) { measured(); paintMeasure(); }
  } catch (e) { nigh.off1 = true; console.warn('the full shapes did not come', e); } finally { if (mine === kinds && nigh.ready) aideGone(); nigh.busy = false; if (nigh.again) closerSoon(); setTimeout(() => { if (!nigh.busy) tally.set('closer', burnt); }, 4000); }
}
const tick0 = () => movers.length > 0 || playing >= 0 || !!feed || !!shot;
async function packedFile(url) {                                 // the file as it is, still packed, kept outside the page's own memory
  const r = await bring(url); if (!r.ok) throw Error(`${url} answered ${r.status}`); const rd = r.body.getReader(), latin = new TextDecoder('latin1'), list = []; let left = '';
  for (;;) { const { done, value } = await rd.read(); if (done) break; const t = left + latin.decode(value), cut = t.length - (t.length % 4); left = t.slice(cut); if (cut) list.push(plainOf(t.slice(0, cut))); } return new Blob(list);
}
addEventListener('pagehide', () => { if (nigh.file || nigh.busy) tally.set('closer', burnt); });
// How much this device can take: 0 opens everything, 1 the light copy of the shapes, 2 the light copy in a plainer picture. A phone
// starts at 1. If the page closed itself while it opened, the next try goes one lower.
// A page that ends while it is being looked at was closed by the phone, for want of memory. That is counted, and so is a picture that
// stopped. After one of them the page asks for less: two pixels to a point, not three. After the next it leaves out the full shapes too.
const alive = store.get('alive', 0), cutOff = touchy && alive > Date.now() - 6e5; if (cutOff) tally.set('stops', tally.get('stops') + 1); let stops = touchy ? tally.get('stops') : 0;
const living = (on) => { if (touchy) store.set('alive', on ? Date.now() : 0); }; addEventListener('pagehide', () => living(false)); document.addEventListener('visibilitychange', () => { if (document.hidden) { saveView(); living(false); } else { backAt = performance.now(); if (ready) living(true); else if (gone) gone(); } }); let backAt = -1e9, gone = null;
// Where the page was, so that it opens there again after such an end.
let viewDue = 0; function saveView() { clearTimeout(viewDue); viewDue = 0; if (lean && ready && !past.at && !past.against) { store.set('last', { of: info.source || info.title, at: Date.now(), s: keep() }); living(!document.hidden); } }
// If the page is closed by the phone, the next one can tell what it was doing. Its owner's Claude reads that from the owner's own data.
let did = ''; const doing = (w) => { if (lean && w !== did) { did = w; store.set('did', w); } }, ends = store.get('ends', []); if (cutOff) { ends.push({ at: Date.now(), did: store.get('did', ''), made: store.get('made', ''), page: 'closed' }); store.set('ends', ends.slice(-8)); } store.set('made', MADE);
const ended = (page) => { ends.push({ at: Date.now(), did, made: MADE, page }); store.set('ends', ends.slice(-8)); };
// A phone may forget what a page stores in the browser, so the record is kept in its owner's own data. A step that is known to be heavy is
// written down before it starts and struck out once the page has lived through it. What is still there at the next opening went wrong.
const opened2 = store.get('times', 0) + 1; store.set('times', opened2); let step1 = null, stepDue = 0, earlier1 = false;
async function report() { if (!lean || !me || !cloud || !canWrite || !earlier1) return; try { await cloud.doc(`data/users/${me}/health`).set({ kind: 'health', when: Date.now(), made: MADE, of: info.title, chip: chipName, screen: [W, H, devicePixelRatio, cv.width, cv.height], lean, stops, burnt, fell, tries, low, rate: Math.round(rate), triangles: Math.round(onScreen), calls: sweep.per || 0, opened: opened2, step: step1, ends: ends.slice(-8) }); } catch (e) { console.warn('health', e.code || e); } }
function heavy1(name) { if (!lean) return; const fresh1 = !step1; step1 = { name, at: Date.now() }; clearTimeout(stepDue); stepDue = setTimeout(() => { step1 = null; report(); }, 6000); if (fresh1) report(); }
function earlier(was) {
  if (earlier1) return; earlier1 = true; const have = new Set(ends.map((e) => e.at)); if (Array.isArray(was?.ends)) ends.unshift(...was.ends.filter((e) => e && !have.has(e.at))); ends.sort((a, b) => a.at - b.at);
  if (was?.step?.name) ends.push({ at: was.step.at, did: String(was.step.name).slice(0, 60), made: was.made || '', page: 'gone within 6 s' }); ends.splice(0, Math.max(0, ends.length - 8)); store.set('ends', ends);
  if (lean === 1 && !stops && ends.filter((e) => e.made === MADE && e.at > Date.now() - 864e5).length > 1) { stops = 1; size(); }
}
const leftWell = () => { if (step1) { step1 = null; report(); } }; addEventListener('pagehide', leftWell); document.addEventListener('visibilitychange', () => { if (document.hidden) leftWell(); });
const viewSoon = () => { if (lean) { clearTimeout(viewDue); viewDue = setTimeout(saveView, 700); } };
const lastView = () => { const l = store.get('last', null); return l && l.of === (info.source || info.title) && l.at > Date.now() - 9e5 ? l.s : null; };
// On a computer one such end is not enough, because a program that shows this page may simply have been closed. A second one in a row is.
const tried = store.get('opening', 0), tries = touchy ? tried : Math.max(0, tried - 1), lean = Math.min(2, (touchy ? 1 : 0) + tries + (tally.get('moving') > 1 ? 1 : 0)); let slim = null, slimText = '';
addEventListener('pagehide', () => store.set('opening', 0));
const unoct = (x, y) => { const z = 1 - Math.abs(x) - Math.abs(y); return unit(z < 0 ? [(1 - Math.abs(y)) * (x < 0 ? -1 : 1), (1 - Math.abs(x)) * (y < 0 ? -1 : 1), z] : [x, y, z]); };
// Lines go from the longest to the shortest, so that those too short to see from far away can be left undrawn. A line counts with
// its whole length, however many pieces it is made of. From far away, points closer together than a cell are passed over.
function strokes(k, bits) {
  const P = k.pos, L = k.line, R = k.rows, cell = bits ? 2 ** bits : 0, size = new Uint8Array(R.length), count = new Uint32Array(40);
  const pieces = (r, put) => { let a = r.at, n = 0; for (let i = r.at + 1; i < r.end; i++) { const p = L[a] * 4, q = L[i] * 4; if (cell && i < r.end - 1 && Math.abs(P[p] - P[q]) < cell && Math.abs(P[p + 1] - P[q + 1]) < cell && Math.abs(P[p + 2] - P[q + 2]) < cell) continue; if (put) put(n, L[a], L[i]); n++; a = i; } return n; };
  R.forEach((r, i) => { if (r.size === undefined) { const lo = [1e9, 1e9, 1e9], hi = [-1, -1, -1]; for (let n = r.at; n < r.end; n++) for (let c = 0; c < 3; c++) { const v = P[L[n] * 4 + c]; if (v < lo[c]) lo[c] = v; if (v > hi[c]) hi[c] = v; } r.size = (hi[0] - lo[0]) ** 2 + (hi[1] - lo[1]) ** 2 + (hi[2] - lo[2]) ** 2; } count[size[i] = 39 - Math.min(39, Math.ceil(Math.log2(r.size + 1)))] += pieces(r); });
  const upTo = new Uint32Array(40), next = new Uint32Array(40); for (let i = 0, n = 0; i < 40; i++) { next[i] = n; n += count[i]; upTo[i] = n; } const list = new (k.v > 65535 ? Uint32Array : Uint16Array)(upTo[39] * 2);
  R.forEach((r, i) => { const from = next[size[i]]; next[size[i]] += pieces(r, (n, a, b) => { list[(from + n) * 2] = a; list[(from + n) * 2 + 1] = b; }); }); return { list, upTo };
}
// Coarser copies of a part, for when it is small on the screen. All points in one cell become one, so nothing moves by more than a cell.
const CELLS = [0, 5, 6, 7, 8, 9, 10, 11, 12, 13];
function coarser(k, b) {                                         // adds the next one to k.tris and k.edges
  const P = k.pos, N = k.nor, n = k.v, size = 1 << Math.ceil(Math.log2(n * 1.5 + 8)), seat = new Int32Array(size), stand = new Int32Array(n), home = new Int32Array(n);
  {
    const deal = (out, fine) => { seat.fill(-1); for (let i = 0; i < n; i++) { const p = i * 4, x = P[p] >> b, y = P[p + 1] >> b, z = P[p + 2] >> b, w = fine ? (N[i * 2] >> 10) * 8 + (N[i * 2 + 1] >> 10) + P[p + 3] * 64 : 0; let h = Math.imul(x, 73856093) ^ Math.imul(y, 19349663) ^ Math.imul(z, 83492791) ^ Math.imul(w, 2654435761); h = (h ^ (h >>> 15)) & (size - 1); for (;;) { const s = seat[h]; if (s < 0) { seat[h] = out[i] = i; break; } const q = s * 4; if (P[q] >> b === x && P[q + 1] >> b === y && P[q + 2] >> b === z && (!fine || ((N[s * 2] >> 10) === (N[i * 2] >> 10) && (N[s * 2 + 1] >> 10) === (N[i * 2 + 1] >> 10) && P[q + 3] === P[p + 3]))) { out[i] = s; break; } h = (h + 1) & (size - 1); } } };
    deal(home, false); deal(stand, true); const I = k.tris.at(-1), out = new I.constructor(I.length); let m = 0;
    for (let t = 0; t < I.length; t += 3) { const x = home[I[t]], y = home[I[t + 1]], z = home[I[t + 2]]; if (x === y || y === z || x === z) continue; out[m++] = stand[I[t]]; out[m++] = stand[I[t + 1]]; out[m++] = stand[I[t + 2]]; }
    k.tris.push(m < I.length * 0.85 ? out.slice(0, m) : I); const e = strokes(k, b), old = k.edges.at(-1); k.edges.push(e.list.length < old.list.length * 0.85 ? e : old);
  }
}
// Whether a shape is closed all around with its faces turned outward. Then nothing of its inside can be seen, and half the triangles need no drawing.
function closed(k) {
  const P = k.pos, X = k.idx; let x = 0, y = 0, z = 0, A = 0, V = 0; for (let t = 0; t < X.length; t += 3) { const a = X[t] * 4, b = X[t + 1] * 4, c = X[t + 2] * 4, ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2], nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx; x += nx; y += ny; z += nz; A += Math.sqrt(nx * nx + ny * ny + nz * nz); V += nx * P[a] + ny * P[a + 1] + nz * P[a + 2]; }
  return V > 0 && Math.hypot(x, y, z) < 1e-3 * A;
}
function decode(raw) { let o = 0; for (const k of kinds) { o = decodeOne(k, raw, o); k.uses = []; } if (o !== raw.length) throw Error('the model file does not match its parts list'); }
function decodeOne(k, raw, o) {
  const p3 = (n) => { const a = o, b = o + n, c = o + 2 * n; o += 3 * n; return (i) => raw[a + i] | (raw[b + i] << 8) | (raw[c + i] << 16); };
  const unzig = (v) => (v >>> 1) ^ -(v & 1);
  {
    const n = k.v, wide = n > 65535, P = p3(n * 3); k.pos = new Uint16Array(n * 4);
    for (let c = 0; c < 3; c++) for (let i = 0, last = 0; i < n; i++) k.pos[i * 4 + c] = last += unzig(P(c * n + i));
    k.nor = new Uint16Array(n * 2); if (info.format > 1) { for (let c = 0; c < 2; c++) for (let i = 0, last = 0; i < n; i++) { const a = o + c * n + i; k.nor[i * 2 + c] = last += unzig(raw[a] | (raw[a + 2 * n] << 8)); } o += 4 * n; }
    else { for (let c = 0; c < 2; c++) for (let i = 0, last = 0; i < n; i++) { last = (last + raw[o + c * n + i]) & 255; k.nor[i * 2 + c] = Math.round((last / 255) * 4094); } o += 2 * n; }
    const A = wide ? Uint32Array : Uint16Array, I = p3(k.i); k.idx = new A(k.i); for (let i = 0, top = 0; i < k.i; i++) { const d = I(i); k.idx[i] = top - d; if (!d) top++; }
    const E = p3(k.l), line = new A(k.l); for (let i = 0, last = 0; i < k.l; i++) line[i] = last += unzig(E(i));
    if (k.c) { const map = k.map; for (let i = 0; i < n; i++) { const c = raw[o + i] | (raw[o + n + i] << 8); k.pos[i * 4 + 3] = c && map ? map[c - 1] || 0 : c; } o += 2 * n; }   // which of the design's colours a point has, or 0 for the part's own
    // Lines run along a row of points, from corner to corner. A model from before format 3 has only loose pieces, and no faces.
    if (info.format > 2) {
      const e = p3(k.e), sides = p3(2 * k.e), count = p3(k.f), F = k.f; k.type1 = raw.slice(o, o += F); k.rows = []; for (let i = 0, a = 0; i < k.e; i++) k.rows.push({ at: a, end: a += e(i), a: sides(i), b: sides(k.e + i) });
      k.first = new Uint32Array(F + 1); for (let f = 0; f < F; f++) k.first[f + 1] = k.first[f] + count(f); const round = []; k.type1.forEach((t, f) => { if (t > 1) round.push(f); }); const R = round.length, word = new DataView(new ArrayBuffer(4)), real = (i) => { for (let b = 0; b < 4; b++) word.setUint8(b, raw[o + b * 4 * R + i]); return word.getFloat32(0, true); }, half = (i) => (raw[o + 16 * R + i] | (raw[o + 18 * R + i] << 8)) / 32767 - 1;
      k.round = new Map(); round.forEach((f, i) => { k.round.set(f, { point: [real(i), real(R + i), real(2 * R + i)], r: real(3 * R + i), axis: unoct(half(i), half(R + i)) }); }); o += 20 * R; if (k.was) k.true = raw.slice(o, o += 3 * (F + k.e));
    } else { k.rows = []; for (let i = 0; i < k.l; i += 2) k.rows.push({ at: i, end: i + 2, a: 0, b: 0 }); }
    k.shut = closed(k); k.line = line; k.edges = [strokes(k, 0)]; k.tris = [k.idx];
    k.wide = wide;
  }
  return o;
}

// ---------------------------------------------------------------- drawing
const VS = (line, want = '') => `#version 300 es
${want}precision highp float; precision highp int;
layout(location=0) in vec4 p; layout(location=1) in vec2 n;
#ifdef MASS
uniform highp sampler2D state; uniform int row;
#else
layout(location=2) in vec4 a; layout(location=3) in vec4 b; layout(location=4) in vec4 c; layout(location=5) in vec4 col; layout(location=6) in vec2 who;
#endif
uniform sampler2D dyes; uniform vec4 lo; uniform vec2 nudge; uniform vec3 R0,R1,R2,at; uniform vec4 fit;
#ifdef WN
out mediump vec3 N;
#endif
#ifdef WV
out vec3 V;
#endif
#ifdef WC
EVEN out mediump vec4 C;
#endif
#ifdef WI
EVEN out float I;
#endif

#ifdef TWO
#define SIDE (nudge*float((gl_InstanceID&1)*2-1))
#else
#define SIDE nudge
#endif
void main(){
#ifdef MASS
 ivec2 z=ivec2(n); int j=((z.x>>12)|((z.y>>12)<<4))*4; vec4 a=texelFetch(state,ivec2(j,row),0), b=texelFetch(state,ivec2(j+1,row),0), c=texelFetch(state,ivec2(j+2,row),0), col=texelFetch(state,ivec2(j+3,row),0); vec2 who=vec2(0.,col.w); col.w=1.; vec3 q=p.xyz;
#else
 vec3 q=lo.xyz+p.xyz*lo.w;
#endif
 vec3 w=vec3(dot(a.xyz,q)+a.w,dot(b.xyz,q)+b.w,dot(c.xyz,q)+c.w); vec3 d=w-at;
#ifdef WV
 V=w;
#endif
#ifdef WN
#ifdef TWO
 vec2 e=vec2(ivec2(n)&4095)/2047.-1.;
#else
 vec2 e=n/2047.-1.;
#endif
 vec3 m=vec3(e,1.-abs(e.x)-abs(e.y)); if(m.z<0.) m.xy=(1.-abs(m.yx))*vec2(m.x>=0.?1.:-1.,m.y>=0.?1.:-1.); m=normalize(m);
 m=vec3(dot(a.xyz,m),dot(b.xyz,m),dot(c.xyz,m)); N=vec3(dot(R0,m),dot(R1,m),dot(R2,m));
#ifdef MASS
 N=normalize(N);
#endif
#endif
 vec2 g=SIDE; gl_Position=vec4(dot(R0,d)*fit.x+g.x,dot(R1,d)*fit.y+g.y,-dot(R2,d)*fit.z${line ? '-fit.w' : ''},1.); 
#ifdef WC
 int k=int(p.w+.5)-1; C=vec4(mix(k<0?col.rgb:texelFetch(dyes,ivec2(k%256,k/256),0).rgb,vec3(1.,.42,.05),who.y),col.a);
#endif
#ifdef WI
 I=who.x;
#endif
#ifdef MASS
 if(who.y<0.) gl_Position=vec4(2.,2.,2.,1.);
#endif
}`;
// All points of a triangle carry the same color and number. Safari turns every list of triangles around on the graphics chip, for each
// drawing of each shape, when such a value is "flat" and is taken from the last point, as WebGL has it. A robot has thousands of those lists.
// Taken from the first point there is nothing to turn around, and that is what a computer asks for. A phone does without "flat".
let flatly = true; const evenly = () => `#define EVEN ${flatly ? 'flat' : ''}\n`;
const FS = {
  solid: `precision highp float; in mediump vec3 N; EVEN in mediump vec4 C;
#ifdef WV
in vec3 V;
#endif
uniform vec4 cut; uniform float glow; out vec4 o;
void main(){
#ifdef CUT
 if(dot(V,cut.xyz)>cut.w) discard;
#endif
 vec3 c=mix(C.rgb,vec3(1.,.62,.06),glow);
#ifdef CUT
 if(!gl_FrontFacing){ float h=step(.72,fract((gl_FragCoord.x+gl_FragCoord.y)/14.)); o=vec4(mix(mix(c,vec3(1.),.3),mix(c,vec3(1.),.1),h),C.a); return; }
#endif
 vec3 n=normalize(N); if(!gl_FrontFacing) n=-n;
 float k=.53+.53*max(dot(n,vec3(.57735)),0.), s=.6*pow(max(dot(n,vec3(.031,.349,.9366)),0.),32.);
 o=vec4(c*k+s,C.a); }`,
  // A line that is seen almost end on changes depth within one pixel. It goes back by that much, or it would show through what is in front.
  line: `precision highp float; EVEN in mediump vec4 C;
#ifdef WV
in vec3 V;
#endif
uniform vec4 cut; uniform vec4 fit; out vec4 o;
#ifdef BACK
layout(depth_greater) out highp float gl_FragDepth;
#endif
void main(){
#ifdef CUT
 if(dot(V,cut.xyz)>cut.w) discard;
#endif
 float z=gl_FragCoord.z, d=length(vec2(dFdx(z),dFdy(z))); gl_FragDepth=z+d*(d>10.*fit.w?3.:.75); o=vec4(vec3(0.),C.a<.999?C.a*.9:1.); }`,
  id: `precision highp float; EVEN in float I;
#ifdef WV
in vec3 V;
#endif
uniform vec4 cut; out vec4 o;
void main(){
#ifdef CUT
 if(dot(V,cut.xyz)>cut.w) discard;
#endif
 float i=floor(I+1.5); o=vec4(mod(i,256.),mod(floor(i/256.),256.),floor(i/65536.),255.)/255.; }`,
};
function build(vs, fs) {
  const p = gl.createProgram(), sh = [];
  for (const [t, s] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) { const x = gl.createShader(t); gl.shaderSource(x, s); gl.compileShader(x); gl.attachShader(p, x); sh.push(x); }
  gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(p) || sh.map((x) => gl.getShaderInfoLog(x)).join(' '));
  const u = {}; for (const n of ['lo', 'R0', 'R1', 'R2', 'at', 'fit', 'cut', 'nudge', 'glow', 'state', 'row']) u[n] = gl.getUniformLocation(p, n); return { p, u };
}
// Each of the three kinds of drawing has a program for a whole design and one for a design that is cut.
function program(n) {
  const key = n + (cut.on ? '+' : ''), joint1 = n.endsWith('*'); if (prog[key]) return prog[key]; if (joint1) n = n.slice(0, -1); const top = '#version 300 es\n', cuts = evenly() + (cut.on ? '#define CUT\n#define WV\n' : ''), want = evenly() + (joint1 ? '#define MASS\n' : '') + (lean ? '#define TWO\n' : '') + (cut.on ? '#define WV\n' : '') + { solid: '#define WN\n#define WC\n', line: '#define WC\n', id: '#define WI\n' }[n];
  if (n === 'line' && gl.getExtension('EXT_conservative_depth')) try { return prog[key] = build(VS(1, want), top + '#extension GL_EXT_conservative_depth : require\n#define BACK\n' + cuts + FS.line); } catch { /* the plain one does the same, only slower */ }
  return prog[key] = build(VS(n === 'line', want), top + cuts + FS[n]);
}
let paper = [1, 1, 1]; const readPaper = () => { const c = getComputedStyle(document.body).backgroundColor.match(/[\d.]+/g); if (c) paper = c.slice(0, 3).map((v) => v / 255); };
const junk = [];                                                 // what to give back to the graphics card when another version is opened
const pickBuf = { w: 0, h: 0 }, STEP = 18, stock = { b: null, list: null }, ride = (k, n) => { gl.bindBuffer(gl.ARRAY_BUFFER, stock.b); for (let i = 0; i < 5; i++) gl.vertexAttribPointer(2 + i, i < 4 ? 4 : 2, gl.FLOAT, false, STEP * 4, (k.base + n) * STEP * 4 + i * 16); };                       // numbers to each drawn part
const flipped = (k) => k.uses.some((i) => { const m = parts[i].m; return dot(cross(m.slice(0, 3), m.slice(3, 6)), m.slice(6, 9)) < 0; });
function setupGL() {
  gl = $('gl').getContext('webgl2', { antialias: !lean, depth: !lean, alpha: false, preserveDrawingBuffer: false, powerPreference: 'high-performance' });
  if (!gl) throw Error('this browser has WebGL 2 turned off');
  const who = gl.getExtension('WEBGL_debug_renderer_info'); chipName = String(gl.getParameter(who ? who.UNMASKED_RENDERER_WEBGL : gl.RENDERER) || '').replace(/^ANGLE \((.*)\)$/, '$1').replace(/ (Direct3D|OpenGL|vs_).*$/, '').slice(0, 90);
  const first1 = gl.getExtension('WEBGL_provoking_vertex'); if (first1) first1.provokingVertexWEBGL(first1.FIRST_VERTEX_CONVENTION_WEBGL); flatly = !lean;
  prog = {}; for (const n of ['solid', 'line', 'id']) program(n); readPaper();
  const dyes = info.paints || [], wide = 256, tall = Math.ceil(dyes.length / wide) || 1, px = new Uint8Array(wide * tall * 4); dyes.forEach((c, i) => { px.set([1, 3, 5].map((j) => parseInt(c.slice(j, j + 2), 16)), i * 4); });
  const sheet1 = gl.createTexture(); junk.push(['deleteTexture', sheet1]); gl.bindTexture(gl.TEXTURE_2D, sheet1); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, wide, tall, 0, gl.RGBA, gl.UNSIGNED_BYTE, px); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.NEAREST], [gl.TEXTURE_MAG_FILTER, gl.NEAREST], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
  // Where every part stands is one list for all kinds, sent in one go. A list for each kind meant hundreds of them at every step of a movement.
  let many = 0; stock.b = gl.createBuffer(); junk.push(['deleteBuffer', stock.b]); stock.list = new Float32Array(Math.max(1, kinds.reduce((s, k) => s + k.uses.length, 0)) * STEP); gl.bindBuffer(gl.ARRAY_BUFFER, stock.b); gl.bufferData(gl.ARRAY_BUFFER, stock.list, gl.DYNAMIC_DRAW);
  if (lean) shelve(); for (const k of kinds) { k.base = many; many += k.uses.length; dress(k, lean ? junk : (k.bin1 = [])); k.flip = flipped(k); }
  gl.bindVertexArray(null);
}
// A phone gives every buffer at least a page of memory of its own, and a robot has thousands of shapes and lists. So the shapes lie one
// after the other in a few large ones. A cable that bends and a full shape that comes and goes keep their own.
function shelve() {
  for (const k of kinds) { k.home = null; k.mass = false; k.flip = flipped(k); } together1();
  let list = [], size1 = 0; const put = () => {
    if (!list.length) return; const all = new Uint8Array(size1), b = gl.createBuffer(); junk.push(['deleteBuffer', b]); let o = 0;
    for (const k of list) { k.home = { b, at: o }; all.set(new Uint8Array(k.pos.buffer, k.pos.byteOffset, k.pos.byteLength), o); o += k.pos.byteLength; all.set(new Uint8Array(k.nor.buffer, k.nor.byteOffset, k.nor.byteLength), o); o += k.nor.byteLength; }
    gl.bindVertexArray(null); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, all, gl.STATIC_DRAW); list = []; size1 = 0;
  };
  for (const k of kinds) { if (k.cable || k.home) continue; const n = k.pos.byteLength + k.nor.byteLength; if (size1 + n > 4e6) put(); list.push(k); size1 += n; } put();
}
// ---- drawn together ----
// Each drawing costs a phone about the same, however small the shape is, and most shapes of a robot occur only once. Those are
// drawn together, up to 256 parts at a time, except where the full shape of a part stands in for the light one. Where each part stands and its color are in a small table (state), and
// each point carries its part's number in the four bits of its direction that are free. A part that is away is put outside the picture.
let mass = null, viewing = false;
function together1() {
  massGone(); const fit = kinds.filter((k) => !k.cable && k.shut && !k.flip && k.v < 2e4 && k.i && k.uses.length && k.uses.length < 5), join = fit.filter((k) => k.uses.length === 1); let room = 15e4;
  for (const k of fit.filter((k) => k.uses.length > 1).sort((a, b) => a.v * a.uses.length - b.v * b.uses.length)) { const more = k.v * (k.uses.length - 1); if (more > room) break; room -= more; join.push(k); } if (join.length < 24) return;
  mass = { shelves: [], table: null, tex: null, size: 0, turn: 0, filled: false }; let list = [], n = 0; const put = () => {
    if (!list.length) return; const all = new Uint16Array(n * 6), b = gl.createBuffer(), vao = gl.createVertexArray(); junk.push(['deleteBuffer', b], ['deleteVertexArray', vao]);
    list.forEach((e, id) => { const { k, off } = e; all.set(k.pos, off * 4); for (let v = 0, o = (n * 2 + off) * 2; v < k.v; v++, o += 2) { all[o] = k.nor[v * 2] | ((id & 15) << 12); all[o + 1] = k.nor[v * 2 + 1] | ((id >> 4) << 12); } k.home ||= { b, at: off * 8, no: n * 8 + off * 4 }; k.mass = true; });
    gl.bindVertexArray(vao); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, all, gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 4, gl.UNSIGNED_SHORT, false, 8, 0); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 2, gl.UNSIGNED_SHORT, false, 4, n * 8); gl.bindVertexArray(null);
    mass.shelves.push({ vao, list, maps: new Map(), on: new Uint8Array(list.length), now: null }); list = []; n = 0;
  };
  for (const k of join.sort((a, b) => a.s - b.s)) for (const i of k.uses) { if (list.length === 256 || n + k.v > 65535) put(); list.push({ k, i, off: n }); n += k.v; } put();
  mass.table = new Float32Array(1024 * 4 * mass.shelves.length); mass.tex = gl.createTexture(); junk.push(['deleteTexture', mass.tex]); gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, mass.tex); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA32F, 1024, mass.shelves.length); for (const q of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, q, gl.NEAREST); gl.activeTexture(gl.TEXTURE0);
}
function massGone() { if (mass) for (const h of mass.shelves) for (const L of h.maps.values()) gl.deleteBuffer(L.b); mass = null; }
function massFill() {                                            // the table, from the places that the parts have for the usual drawing
  const T = mass.table, Q = stock.list; mass.shelves.forEach((h, row) => h.list.forEach(({ k, i }, id) => {
    const slot = parts[i].slot, o = (row * 256 + id) * 16, on = slot >= 0 && slot < k.many[0] && (gear || !k.plain); h.on[id] = on ? 1 : 0; if (!on) { T[o + 15] = -1; return; } const q = (k.base + slot) * STEP;
    for (let r = 0; r < 12; r += 4) { const a = Q[q + r], b = Q[q + r + 1], c = Q[q + r + 2]; T[o + r] = a * k.s; T[o + r + 1] = b * k.s; T[o + r + 2] = c * k.s; T[o + r + 3] = a * k.lo[0] + b * k.lo[1] + c * k.lo[2] + Q[q + r + 3]; } T[o + 12] = Q[q + 12]; T[o + 13] = Q[q + 13]; T[o + 14] = Q[q + 14]; T[o + 15] = Q[q + 17];
  })); gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, mass.tex); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, 1024, mass.shelves.length, gl.RGBA, gl.FLOAT, T); gl.activeTexture(gl.TEXTURE0); mass.filled = true; mass.still = !gear;
}
function massList(h, lv, mode) {                                 // the triangles or lines of a whole shelf, as coarse as asked
  const key = lv * 2 + mode; let L = h.maps.get(key); if (L) { L.used = mass.turn; return L; }
  const short = lv ? 3.2 * 2 ** CELLS[lv] : 0, at = new Uint32Array(h.list.length + 1), bits = h.list.map(({ k }, id) => { const j = k.plain || k, n = Math.min(lv, j.tris.length - 1), E = j.edges[n], l = mode ? E.list : j.tris[n], c = mode ? 2 * E.upTo[39 - Math.max(0, Math.min(39, Math.ceil(Math.log2(short * short + 1))))] : l.length; at[id + 1] = at[id] + c; return l; }), all = new Uint16Array(at[bits.length]);
  bits.forEach((l, id) => { const off = h.list[id].off; for (let o = at[id], e = at[id + 1], j = 0; o < e; o++, j++) all[o] = l[j] + off; });
  if (mass.size + all.byteLength > 12e6) for (const g of mass.shelves) for (const [x, M] of g.maps) if (M.used < mass.turn - 30) { gl.deleteBuffer(M.b); mass.size -= M.size; g.maps.delete(x); if (g.now === M.b) g.now = null; }
  L = { b: gl.createBuffer(), at, size: all.byteLength, used: mass.turn }; mass.size += L.size; h.maps.set(key, L); gl.bindVertexArray(null); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, L.b); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, all, gl.STATIC_DRAW); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, null); return L;
}
let nudged = [0, 0];
function massDraw(mode, two) {
  const P = program(mode ? 'line*' : 'solid*'), G = GEARS[gear], c0 = G.cell * (gear ? 1 : Math.min(1, 2 / dpr)) * thrift * cam.s; uniforms(P); gl.uniform1i(P.u.state, 2); if (mode) gl.uniform2f(P.u.nudge, ...nudged); mass.turn++;
  if (!mode && !cut.on) gl.enable(gl.CULL_FACE); let calls = 0;
  mass.shelves.forEach((h, row) => {
    if (!h.on.includes(1)) return; gl.uniform1i(P.u.row, row); let L = null, was = -1, from = 0, to = 0; const put = () => {
      if (was < 0) return; const a = L.at[from], n = L.at[to + 1] - a; was = -1; if (!n) return; gl.bindVertexArray(h.vao); if (h.now !== L.b) { gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, L.b); h.now = L.b; }
      if (two) gl.drawElementsInstanced(gl.LINES, n, gl.UNSIGNED_SHORT, a * 2, 2); else gl.drawElements(mode ? gl.LINES : gl.TRIANGLES, n, gl.UNSIGNED_SHORT, a * 2); calls++;
    };
    for (let id = 0; id < h.list.length; id++) {
      if (!h.on[id]) continue; const k = h.list[id].k, cell = Math.log2(c0 / k.s), lv = cell < CELLS[1] ? 0 : Math.min(CELLS.length - 1, Math.floor(cell) - CELLS[1] + 1) & ~1;
      if (lv !== was || L.at[id] - L.at[to + 1] > 1500) { put(); was = lv; L = massList(h, lv, mode); from = id; } to = id;
    } put();
  });
  if (!mode) gl.disable(gl.CULL_FACE); gl.bindVertexArray(null); sweep.calls = (sweep.calls || 0) + calls;
}
// The lists of triangles and lines that the next picture needs and that aren't there yet go up together.
function stockUp(want) {
  let size1 = 0; for (const [, , list] of want) size1 += (list.byteLength + 3) & ~3; const all = new Uint8Array(size1), b = gl.createBuffer(); junk.push(['deleteBuffer', b]); let o = 0;
  for (const [, k, list] of want) { all.set(new Uint8Array(list.buffer, list.byteOffset, list.byteLength), o); k.lists.set(list, { b, at: o }); o += (list.byteLength + 3) & ~3; }
  gl.bindVertexArray(null); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, b); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, all, gl.STATIC_DRAW); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, null);
}
function dress(k, bin) {                                         // puts a shape on the graphics card. "bin" collects what to give back later
    const buf = (t, d) => { const b = gl.createBuffer(); bin.push(['deleteBuffer', b]); gl.bindBuffer(t, b); gl.bufferData(t, d, gl.STATIC_DRAW); return b; }; gl.bindVertexArray(null);
    const own = bin !== junk || !k.home, vp = own ? buf(gl.ARRAY_BUFFER, k.pos) : k.home.b, vn = own ? buf(gl.ARRAY_BUFFER, k.nor) : k.home.b, po = own ? 0 : k.home.at, no = own ? 0 : k.home.no ?? po + k.pos.byteLength, made = [], lists = new Map(); k.vp = vp; k.vn = vn; k.lists = lists; k.shared = !own;
    // Readies a list for drawing and says where in its buffer it starts. "two" draws each part twice, for the two sides of a line.
    k.wrap = (list, two = 0) => {
      let L = lists.get(list); if (!L) { gl.bindVertexArray(null); lists.set(list, L = { b: buf(gl.ELEMENT_ARRAY_BUFFER, list), at: 0 }); } let V = made[two];
      if (!V) {
        V = made[two] = { v: gl.createVertexArray(), b: null }; bin.push(['deleteVertexArray', V.v]); gl.bindVertexArray(V.v);
        gl.bindBuffer(gl.ARRAY_BUFFER, vp); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 4, gl.UNSIGNED_SHORT, false, 8, po);
        gl.bindBuffer(gl.ARRAY_BUFFER, vn); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 2, gl.UNSIGNED_SHORT, false, 4, no);
        for (let i = 0; i < 5; i++) { gl.enableVertexAttribArray(2 + i); gl.vertexAttribDivisor(2 + i, two ? 2 : 1); } ride(k, 0);
      } else gl.bindVertexArray(V.v);
      if (V.b !== L.b) { gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, L.b); V.b = L.b; } return L.at;
    };
    k.type = k.wide ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT;
}
// Some parts, such as a game piece, belong to a few poses and are away in the others.
// Others, such as the wires, are off until their button is pressed.
const layerOn = new Set(), idle = (i) => parts[i].off !== undefined && !layerOn.has(parts[i].off);
const extra = (i) => !!parts[i].only || parts[i].side === 'was', away = (i) => (diff ? !!parts[i].mark && parts[i].mark !== 'color' && side !== 'both' && (parts[i].side === 'was') !== (side === 'before') : (idle(i) || (extra(i) && !parts[i].only.includes(scene))) && !guests.has(i)), invite = (list) => { if (list.every((i) => extra(i) || idle(i))) for (const i of list) if (away(i)) guests.add(i); bendAll(); };
const seen = (i) => !hidden.has(i) && !away(i) && !(isolated && !isolated.has(i));
let inView = new Uint8Array(0), chipName = '';
// Each kind's list has the solid parts first, then the parts of a clear material, then the faded ones.
function refill(mode = 'view', near = null) {                                 // 'pick' leaves out the hidden parts that a held Shift shows, and 'hidden' draws only those
  // "near" is a box on the screen, and only the parts that could be in it are drawn. That keeps pointing at a part quick in a large build.
  viewing = mode === 'view'; const spook = mode === 'view' && peek, [r, u] = qrows(cam.q), tiny = GEARS[gear].tiny, e = explode, S = 1 / cam.s, c = cam.at, R0 = dot(r, c), U0 = dot(u, c); let same = mode === 'view' && stale < 2;
  parts.forEach((p, i) => {
    const m = p.mid, x = p.push, a = m[0] + x[0] * e, b = m[1] + x[1] * e, d = m[2] + x[2] * e, h = p.rad * S, X = W / 2 + (r[0] * a + r[1] * b + r[2] * d - R0) * S, Y = H / 2 - (u[0] * a + u[1] * b + u[2] * d - U0) * S; let on = 1;
    if (near) {
      if (X + h < near[0] - 2 || X - h > near[0] + near[2] + 2 || Y + h < near[1] - 2 || Y - h > near[1] + near[3] + 2) on = 0;
      else { let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; for (const q of p.corners) { const f = q[0] + x[0] * e, g = q[1] + x[1] * e, l = q[2] + x[2] * e, v = W / 2 + (r[0] * f + r[1] * g + r[2] * l - R0) * S, w = H / 2 - (u[0] * f + u[1] * g + u[2] * l - U0) * S; if (v < x0) x0 = v; if (v > x1) x1 = v; if (w < y0) y0 = w; if (w > y1) y1 = w; } if (x1 < near[0] - 2 || x0 > near[0] + near[2] + 2 || y1 < near[1] - 2 || y0 > near[1] + near[3] + 2) on = 0; }
    } else if (mode === 'view' && (2 * h < tiny || X + h < 0 || X - h > W || Y + h < 0 || Y - h > H)) on = 0;
    if (inView[i] !== on) { inView[i] = on; same = false; }
  });
  stale = mode === 'view' ? 0 : 2; if (same) return;             // the camera moved, and the same parts are in view
  for (const k of kinds) {
    let n = 0; k.many = [0, 0, 0];
    for (const pass of [0, 1, 2]) for (const i of k.uses) {
      const p = parts[i], gone = hidden.has(i); if (!pass) p.slot = -1; if (away(i) || (own.covers.has(i) && mode === 'view' && seen(i))) continue; if (mode === 'hidden' ? !gone : gone && !spook) continue;
      const beside = mode !== 'hidden' && !gone && isolated && !isolated.has(i); if (beside && alone) continue; const dim = mode !== 'hidden' && (beside || gone || ghost.has(i) || own.dull.has(i) || (diff && !p.mark)); const glass = p.alpha < 1; if ((dim ? 2 : glass && mode !== 'hidden' ? 1 : 0) !== pass || !inView[i]) continue;
      const m = p.m, x = p.push, c = own.tints.get(i) || p.rgb, lit = picked.has(i) || rolled.has(i) ? 0.62 : gone && i === hiddenHover ? 0.8 : 0;
      const Q = stock.list, o = (k.base + n) * STEP; for (let r = 0; r < 3; r++) { Q[o + r * 4] = m[r]; Q[o + r * 4 + 1] = m[r + 3]; Q[o + r * 4 + 2] = m[r + 6]; Q[o + r * 4 + 3] = m[r + 9] + x[r] * explode; Q[o + 12 + r] = c[r]; }
      Q[o + 15] = beside ? 0.07 : gone && dim ? (i === hiddenHover ? 0.55 : 0.16) : dim ? (glass || (diff && !p.mark) ? 0.1 : 0.28) : !glass ? 1 : lit ? Math.max(0.6, p.alpha) : p.alpha; Q[o + 16] = i; Q[o + 17] = lit; p.slot = n++;
      k.many[pass]++;
    }
  }
  gl.bindBuffer(gl.ARRAY_BUFFER, stock.b); gl.bufferData(gl.ARRAY_BUFFER, stock.list, gl.DYNAMIC_DRAW); if (mass) { mass.filled = false; if (viewing) massFill(); }
}
function uniforms(P) {
  const [r, u, t] = qrows(cam.q), reach = Math.max(span, Math.hypot(box.hi[0] - box.lo[0], box.hi[1] - box.lo[1], box.hi[2] - box.lo[2])) * (1 + explode * 1.5) * (joints.length ? 2 : 1) + Math.hypot(...add(cam.at, centre, -1));
  gl.useProgram(P.p); gl.uniform3fv(P.u.R0, r); gl.uniform3fv(P.u.R1, u); gl.uniform3fv(P.u.R2, t); gl.uniform3fv(P.u.at, jog ? add(add(cam.at, r, (jog[0] * cam.s * W) / PW), u, (jog[1] * cam.s * H) / PH) : cam.at);
  gl.uniform4f(P.u.fit, 2 / (W * cam.s), 2 / (H * cam.s), 1 / reach, (0.6 * cam.s) / reach + 1e-6);
  if (cut.on) gl.uniform4f(P.u.cut, ...cut.n, cut.d); else gl.uniform4f(P.u.cut, 0, 0, 0, 1);
}
function sweep(P, mode, from, two = false) { const hide = (lean || gear > 2) && !mode && !from && !cut.on; let culls = false; const keen = gear ? 1 : Math.min(1, 2 / dpr);                                  // from: 0 the solid parts, 1 those of a clear material, 2 the faded ones
  const work = [], want = [], joined = lean && !from && viewing && mass?.filled && mass.still === !gear && (nigh.ready || lean > 1);
  for (const K of kinds) {
    if (joined && K.mass && (gear || !K.plain)) continue;
    const k = (lean ? gear : gear > 2) && K.plain ? K.plain : K, n = K.many[from]; if (!n || !(mode ? k.l : k.i)) continue;
    const G = GEARS[gear], cell = Math.log2((G.cell * keen * thrift * cam.s) / K.s), at = cell < CELLS[1] ? 0 : Math.min(k.tris.length - 1, Math.floor(cell) - CELLS[1] + 1), short = (G.short * keen * Math.min(thrift, 3) * cam.s) / K.s, E = k.edges[at], list = mode ? E.list : k.tris[at];
    const count = mode ? 2 * E.upTo[39 - Math.max(0, Math.min(39, Math.ceil(Math.log2(short * short + 1))))] : list.length; if (!count) continue;
    const w = [K, k, list, count, n]; work.push(w); if (k.shared && !k.lists.has(list)) want.push(w);
  }
  if (want.length) stockUp(want); sweep.calls = (sweep.calls || 0) + work.length;
  for (const [K, k, list, count, n] of work) {
    const skip = from ? K.many[0] + (from > 1 ? K.many[1] : 0) : 0;
    if (hide && culls !== (k.shut && !K.flip)) { culls = !culls; if (culls) gl.enable(gl.CULL_FACE); else gl.disable(gl.CULL_FACE); }
    gl.uniform4f(P.u.lo, ...K.lo, K.s); const at = k.wrap(list, two ? 1 : 0);
    if (skip) ride(k, skip);
    gl.drawElementsInstanced(mode ? gl.LINES : gl.TRIANGLES, count, k.type, at, two ? 2 * n : n);
    if (skip) ride(k, 0);
  }
  if (culls) gl.disable(gl.CULL_FACE); if (joined) { try { massDraw(mode, two); } catch (e) { console.warn('each part is drawn by itself', e); massGone(); gl.disable(gl.CULL_FACE); redraw(true); } gl.useProgram(P.p); }
}
// While something moves, the picture is drawn with less fine detail than when it stands still. How much less depends on how fast
// this computer or phone turned out to be. The lines stay on in every gear.
// cell: how far a point may shift, short: the shortest line, tiny: the smallest part (all in pixels). res: the most real pixels to one of the page's.
const GEARS = [{ cell: 0.5, short: 1.6, tiny: 0.8, res: 9 }, { cell: 1, short: 2.4, tiny: 1.2, res: 9 }, { cell: 1.5, short: 3.5, tiny: 2, res: 1.4 }, { cell: 2.2, short: 5, tiny: 3, res: 1.2 }, { cell: 3, short: 8, tiny: 4, res: 1 }, { cell: 4.5, short: 12, tiny: 5, res: 0.75 }];
let gear = 0, low = 1, lively = false, drew = false, beating = 0, slow = 16, ticks = 0, rest = 0, viewKey = '', first = null, capped = false, rate = 0;
function pace() {
  const key = [...cam.q, ...cam.at, cam.s, W, H].join(), moved = (key !== viewKey && viewKey) || lively; if (key !== viewKey) { viewKey = key; stale = Math.max(stale, 1); } lively = false; if (!moved) return; drew = true;
  if (gear !== low) { gear = low; stale = 2; } if (!beating) { ticks = 0; slow = 16; beating = 1; requestAnimationFrame(beat); } stopSoon();
}
function stopSoon() { clearTimeout(rest); rest = setTimeout(() => { if (drag?.moved || pinch) { if (performance.now() - lastMove < 260) return stopSoon(); } gear = 0; beating = 0; quietly(); closerSoon(); viewSoon(); }, 150); }
// Counts the time from one screen refresh to the next while pictures are being drawn, and changes gear when they come too slowly.
let lastMove = 0, hiccup = false, up1 = 0; const climbs = [];       // up1: the finer gear that was tried again last, climbs: how often each of them turned out too slow
function beat(t) {
  if (!beating) return; if (beating > 1 && drew) { const gap = Math.min(250, t - beating), alone1 = gap > 45 && gap > slow * 2.5 && !hiccup; hiccup = alone1; if (!alone1) { slow += (gap - slow) * (ticks < 6 ? 0.3 : 0.12); ticks++; rate = 1000 / slow; } } if (drew) lastMove = performance.now(); drew = false; beating = t; requestAnimationFrame(beat);
  if (low > 1 && ticks > 80 && slow < 18.5 && nigh.ready && !(climbs[low - 1] > 1)) { low--; up1 = low; ticks = 0; first = null; capped = false; store.set('gear', low); return; }
  if (capped || ticks < 7 || slow < 23 || (!nigh.ready && slow < 60) || nigh.busy) return; if (up1 === low) climbs[low] = (climbs[low] || 0) + 1; if (!first) first = { low, slow };
  if (low < GEARS.length - 1) low++; else { capped = true; if (slow > first.slow * 0.85) low = first.low; }                          // no gear helps, so it is the screen that is slow, as in a phone's battery saver
  ticks = 0; store.set('gear', low);
}
// The coarser copies are made in spare moments after the first picture.
let refining = 0;
const inOrder1 = () => kinds.map((k, n) => n).filter((n) => !kinds[n].cable).sort((a, b) => kinds[b].i * kinds[b].uses.length - kinds[a].i * kinds[a].uses.length);
function refine() {
  const run = ++refining; aideGone(); nigh.ready = false; if (!lean && slim) return whole(run);
  const a = aideNew(run, () => slowly(run)), list = inOrder1(), mine = kinds; if (!a) return slowly(run); let out = 0;
  const give = () => { while (out < (lean ? 2 : 6) && list.length) { const n = list.shift(), k = kinds[n]; if (k.tris.length > 1) continue; out++; const at = new Uint32Array(k.rows.length); k.rows.forEach((r, i) => { at[i] = r.end; }); a.postMessage({ do: 'one', n, lean, k: { v: k.v, i: k.i, l: k.l, pos: k.pos, nor: k.nor, idx: k.idx, line: k.line, s: k.s, lo: k.lo, top: k.top, body: k.body || (k.b || !k.top ? 1 : null) }, ends: at }); } if (!out) { aideGone(); nigh.ready = true; closerSoon(); quietly(); } };
  a.onmessage = ({ data: d }) => { if (run !== refining || mine !== kinds) return; out--; const k = kinds[d.n]; unpack(k, d); if (d.body && !k.body) k.body = d.body; give(); }; give();
}
// The same without a helper, in the moments when the page has nothing else to do.
function slowly(run) {
  aideGone(); const list = inOrder1().map((n) => kinds[n]).filter((k) => k.tris.length < CELLS.length), later = globalThis.requestIdleCallback || ((f) => setTimeout(() => f({ timeRemaining: () => 8 }), 30)); let k = list.shift();
  const go = (idle) => { if (run !== refining) return; do { if (!k) { nigh.ready = true; closerSoon(); return quietly(); } further(k, lean); if (k.tris.length === CELLS.length) k = list.shift(); } while (!drag && idle.timeRemaining() > 4); later(go, { timeout: 300 }); }; later(go, { timeout: 300 });
}
const further = (k, plain) => { if (plain && k.tris.length % 2) { k.tris.push(k.tris.at(-1)); k.edges.push(k.edges.at(-1)); } else coarser(k, CELLS[k.tris.length]); };
// ---- the helper: a second thread, so that the page never waits for this work ----
// It makes the coarser copies, and on a computer it also unpacks the full shapes. Its program is made of the functions here that it needs.
let aide = null; const aideGone = () => { const a = aide; aide = null; if (a) { a.terminate(); a.left?.(); } }, aideAsk = (a, m) => new Promise((yes, no) => { a.left = () => no(Error('the helper is gone')); a.onmessage = (e) => { a.left = null; yes(e.data); }; a.postMessage(m); });
function aideNew(run, failed) {
  try {
    const url = URL.createObjectURL(new Blob([`'use strict'; let info = {}; const unit = ${unit}, unoct = ${unoct}, plainOf = ${plainOf}, CELLS = ${JSON.stringify(CELLS)}, further = ${further};\n${[strokes, coarser, closed, decodeOne, bodyOf, aideWork].join('\n')}\naideWork();`], { type: 'text/javascript' }));
    const a = aide = new Worker(url); setTimeout(() => URL.revokeObjectURL(url), 20000); a.onerror = (e) => { e.preventDefault?.(); console.warn('the helper stopped', e.message || ''); if (a === aide) aideGone(); if (run === refining) failed(); }; return a;
  } catch (e) { console.warn('no helper here', e); aide = null; return null; }
}
function aideWork() {
  // A list that is the same as the one before it goes as a 0.
  const reply = (n, k, more) => { const tris = k.tris.map((t, i) => (i && t === k.tris[i - 1] ? 0 : t)), edges = k.edges.map((e, i) => (i && e === k.edges[i - 1] ? 0 : e)), m = { n, tris, edges, ...more }, back = new Set(); if (!more.pos) { tris[0] = edges[0] = 0; } for (const t of [...tris, ...edges.map((e) => e.list), more.pos, more.nor, more.line, more.first, more.ends]) if (t) back.add(t.buffer); postMessage(m, [...back]); };
  const whole1 = (k) => { const ends = new Uint32Array(k.rows.length); k.rows.forEach((r, i) => { ends[i] = r.end; }); return { pos: k.pos, nor: k.nor, line: k.line, first: k.first, ends, shut: k.shut, wide: k.wide }; };
  let raw = null, size = 0, put = null, take = null, turn = Promise.resolve(), job = null;
  const work = {
    one({ n, k, ends, lean }) { k.rows = []; let at = 0; for (const end of ends) { k.rows.push({ at, end }); at = end; } k.tris = [k.idx]; k.edges = [strokes(k, 0)]; while (k.tris.length < CELLS.length) further(k, lean); reply(n, k, { body: k.body ? null : bodyOf(k) }); },
    async fine({ n, gz, k, format }) { info = { format }; const all = new Uint8Array(await new Response(gz.stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()); if (decodeOne(k, all, 0) !== all.length) throw Error('the full shapes do not match'); reply(n, k, whole1(k)); },
    file(d) { job = d; info = { format: d.format }; raw = new Uint8Array(d.bytes); const z = new DecompressionStream('gzip'); put = z.writable.getWriter(); const rd = z.readable.getReader(); take = (async () => { for (;;) { const { done, value } = await rd.read(); if (done) return; if (size + value.length > raw.length) throw Error('the file is longer than it should be'); raw.set(value, size); size += value.length; } })(); take.catch(() => {}); },
    bytes(d) { return put.write(plainOf(d.text)); },
    async end() {
      await put.close(); await take; if (size !== raw.length) throw Error('the file is shorter than it should be'); let o = 0; for (const k of job.kinds) o = decodeOne(k, raw, o); if (o !== size) throw Error('the file does not match its parts list'); raw = null;
      for (const n of job.order) { const k = job.kinds[n]; while (k.tris.length < CELLS.length) further(k, 0); reply(n, k, whole1(k)); job.kinds[n] = null; } postMessage({ all: true });
    },
  };
  onmessage = ({ data: d }) => { turn = turn.then(() => work[d.do](d)); turn.catch((e) => { setTimeout(() => { throw e; }); }); };
}
function unpack(k, d) { const T = d.tris[0] ? [] : [k.tris[0]], E = d.edges[0] ? [] : [k.edges[0]]; d.tris.forEach((t, i) => { if (i || t) T.push(t || T[i - 1]); }); d.edges.forEach((e, i) => { if (i || e) E.push(e || E[i - 1]); }); k.tris = T; k.edges = E; }
// The full shapes on a computer. They take the place of the light ones a few at a time, the largest first, between the pictures.
async function whole(run) {
  const mine = kinds, full = slim.full, order = inOrder1(), ripe = []; let all = false, busy = false, shown = performance.now(); const live = () => run === refining && mine === kinds && ready;
  const swap = (d) => {
    const k = kinds[d.n], F = full[d.n]; for (const [f, x] of k.bin1 || []) gl[f](x); Object.assign(k, { v: F.v, i: F.i, l: F.l, pos: d.pos, nor: d.nor, line: d.line, idx: d.tris[0], first: d.first, shut: d.shut, wide: d.wide, true: undefined, was: undefined }); let at = 0; for (let i = 0; i < d.ends.length; i++) { const r = k.rows[i]; r.at = at; at = r.end = d.ends[i]; } unpack(k, d); dress(k, (k.bin1 = []));
  };
  const some = () => {
    busy = false; if (!live()) return; const t = performance.now(), most = drag || gear || tick0() ? 3 : 9; if (ripe.length) { do swap(ripe.shift()); while (ripe.length && performance.now() - t < most); gl.bindVertexArray(null); stale = 2; }
    if (ripe.length) more(); else if (all) { aideGone(); slim = false; nigh.ready = true; if (measuring && things.length) { measured(); paintMeasure(); } if (cut.on) clashSoon(); return quietly(); } if (t - shown > 350 && !gear) { shown = t; redraw(true); }
  };
  const more = () => { if (!busy) { busy = true; requestAnimationFrame(() => setTimeout(some)); } }, plain = async (e) => {   // the same without a helper
    console.warn('the full shapes come the slow way', e?.message || ''); if (!live()) return; try { const raw = await unzip('model.bin.txt', info.packed || 1e6, () => {}, info.bytes || 0); if (!live()) return; let o = 0; for (let n = 0; n < full.length; n++) { const F = { ...full[n] }; o = decodeOne(F, raw, o); if (kinds[n].tris[0].length !== F.i || kinds[n].v !== F.v) swap({ n, pos: F.pos, nor: F.nor, line: F.line, first: F.first, shut: F.shut, wide: F.wide, ends: F.rows.map((r) => r.end), tris: F.tris, edges: F.edges }); if (n % 12 === 11) { await new Promise((f) => setTimeout(f)); if (!live()) return; } } slim = false; stale = 2; redraw(true); slowly(run); } catch (e2) { console.warn('the full shapes did not come', e2); if (live()) { hint('The finest detail did not load. Reload the page to get it', false, 8000); slowly(run); } }
  };
  const a = aideNew(run, plain); if (!a) return plain(); a.onmessage = ({ data: d }) => { if (!live()) return; if (d.all) all = true; else ripe.push(d); more(); };
  try {
    a.postMessage({ do: 'file', format: info.format, bytes: info.bytes, kinds: full.map((k) => ({ ...k })), order }); const r = await bring('model.bin.txt'); if (!r.ok) throw Error(`it answered ${r.status}`); const rd = r.body.getReader(), latin = new TextDecoder('latin1'); let left = '';
    for (;;) { const { done, value } = await rd.read(); if (!live()) return void rd.cancel(); if (done) break; const t = left + latin.decode(value), cut = t.length - (t.length % 4); left = t.slice(cut); if (cut) a.postMessage({ do: 'bytes', text: t.slice(0, cut) }); } a.postMessage({ do: 'end' });
  } catch (e) { if (live()) { aideGone(); plain(e); } }
}
// Lines are as thick as in other CAD programs: one pixel, or two thin ones side by side on a screen with fine pixels.
// On a phone, a picture gets only so many triangles: fewer while it moves. Where there are more, small detail goes first.
let thrift = 1; function economy() {
  thrift = 1; if (!lean) return; const most = gear ? 800e3 : 2400e3, G = GEARS[gear], keen = gear ? 1 : Math.min(1, 2 / dpr);
  for (const t of [1, 1.4, 2, 2.8, 4, 5.6, 8, 11]) { let n = 0; for (const K of kinds) { const k = gear && K.plain ? K.plain : K, many = K.many[0] + K.many[1] + K.many[2]; if (!many) continue; const cell = Math.log2((G.cell * keen * t * cam.s) / K.s); n += (many * (cell < CELLS[1] ? k.i : k.tris[Math.min(k.tris.length - 1, Math.floor(cell) - CELLS[1] + 1)].length)) / 3; } thrift = t; economy.n = n; if (n <= most) break; }
}
function drawLines(from) { const P = program('line'); uniforms(P); if (lean) { const h = gear > 1 || PW <= 1.4 * W ? 0 : PW > 2.4 * W ? 0.5 : 0.35; nudged = [(h * 2) / PW, (h * 1.2) / PH]; gl.uniform2f(P.u.nudge, ...nudged); return sweep(P, 1, from, h > 0); } for (const n of PW > 2.4 * W ? [-0.5, 0.5] : PW > 1.4 * W ? [-0.35, 0.35] : [0]) { gl.uniform2f(P.u.nudge, (n * 2) / PW, (n * 1.2) / PH); sweep(P, 1, from); } }
// On a phone the canvas never changes its size while the model moves. A new size means new memory for the picture, at the start and at
// the end of every movement, and a phone that is short of it then shows nothing at all. So everything is drawn into one picture beside
// the canvas, in its corner when it has to be quick, and copied over. The canvas has no smoothing of its own either, which takes four times
// the memory. Once the model stands still, the same view is drawn a few times, each shifted by a part of a pixel, and their mean is shown.
const easel = { f: null, c: null, d: null, mf: null, mt: null, w: 0, h: 0, n: 0, due: false, shown: false, p: null }, JOG = [[0, 0], [-0.375, 0.125], [0.375, -0.125], [0.125, 0.375], [-0.125, -0.375], [-0.25, -0.125], [0.25, 0.25], [0.0, -0.25]];
let PW = 1, PH = 1, jog = null, calmly = false;                    // how many real pixels the picture has, the shift, and whether to keep the old picture until the new one is finished
const passes = () => (lean > 1 || low > 2 || stops || economy.n > 5e5 ? 4 : 8), quietly = () => { calmly = true; redraw(true); };
function setEasel(w, h) {
  if (easel.w === w && easel.h === h && easel.f) return; for (const [f, x] of [['deleteFramebuffer', 'f'], ['deleteTexture', 'c'], ['deleteRenderbuffer', 'd'], ['deleteFramebuffer', 'mf'], ['deleteTexture', 'mt']]) if (easel[x]) gl[f](easel[x]);
  const sheet = () => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8, w, h); for (const k of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, k, gl.NEAREST); for (const k of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, k, gl.CLAMP_TO_EDGE); return t; }, board = (t) => { const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); return f; };
  easel.w = w; easel.h = h; gl.activeTexture(gl.TEXTURE1); easel.mt = sheet(); easel.mf = board(easel.mt); easel.c = sheet(); easel.f = board(easel.c); easel.d = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, easel.d); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, w, h); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, easel.d); gl.activeTexture(gl.TEXTURE0);
}
// The graphics card gets the next picture only when it is done with the last one. Pictures that pile up take memory, and a phone stops a page for that.
function mark() { if (!lean) return; if (easel.sync) gl.deleteSync(easel.sync); easel.sync = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0); easel.asked = performance.now(); gl.flush(); }
function waiting() { if (!lean || !easel.sync || !gl) return false; if (performance.now() - easel.asked < 1500 && gl.clientWaitSync(easel.sync, 0, 0) === gl.TIMEOUT_EXPIRED) return true; gl.deleteSync(easel.sync); easel.sync = null; return false; }
// Two fingers move and size the view without turning it, and then the picture that is there only shifts and stretches. Nothing is drawn
// again until the fingers rest or lift, unless much of the screen has run empty.
function slideOver() {
  const L = easel.last; if (!lean || !pinch || !L || lively || cam.q.some((v, i) => v !== L.q[i]) || L.w !== W || L.h !== H) return false;
  const z = L.s / cam.s, [r, u] = qrows(cam.q), d = add(L.at, cam.at, -1), cx = W / 2 + dot(r, d) / cam.s, cy = H / 2 + dot(u, d) / cam.s, x0 = cx - (W * z) / 2, y0 = cy - (H * z) / 2, x1 = x0 + W * z, y1 = y0 + H * z; if (z > 2.5 || z < 0.45 || Math.min(x1, W) - Math.max(x0, 0) < W * 0.4 || Math.min(y1, H) - Math.max(y0, 0) < H * 0.4) return false;
  if (easel.n) { easel.n = 0; calmly = false; } const from = L.mean ? easel.mf : easel.f, a = Math.max(0, x0), b = Math.max(0, y0), c = Math.min(W, x1), e = Math.min(H, y1), kx = L.pw / (x1 - x0), ky = L.ph / (y1 - y0), sx = cv.width / W, sy = cv.height / H;
  gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.disable(gl.SCISSOR_TEST); gl.clearColor(...paper, 1); gl.clear(gl.COLOR_BUFFER_BIT); gl.bindFramebuffer(gl.READ_FRAMEBUFFER, from); gl.blitFramebuffer(Math.round((a - x0) * kx), Math.round((b - y0) * ky), Math.round((c - x0) * kx), Math.round((e - y0) * ky), Math.round(a * sx), Math.round(b * sy), Math.round(c * sx), Math.round(e * sy), gl.COLOR_BUFFER_BIT, gl.LINEAR); gl.bindFramebuffer(gl.FRAMEBUFFER, null); easel.shown = true; easel.slid = (easel.slid || 0) + 1; return true;
}
function present(from) { gl.bindFramebuffer(gl.READ_FRAMEBUFFER, from); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, null); gl.blitFramebuffer(0, 0, PW, PH, 0, 0, cv.width, cv.height, gl.COLOR_BUFFER_BIT, PW === cv.width && PH === cv.height ? gl.NEAREST : gl.LINEAR); gl.bindFramebuffer(gl.FRAMEBUFFER, null); easel.shown = true; }
function blend(n) {                                              // the picture goes into the mean of n pictures
  if (!easel.p) { easel.p = build('#version 300 es\nvoid main(){ gl_Position=vec4(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.,0.,1.); }', '#version 300 es\nprecision highp float; uniform sampler2D dyes; out vec4 o; void main(){ o=vec4(texelFetch(dyes,ivec2(gl_FragCoord.xy),0).rgb,1.); }').p; gl.useProgram(easel.p); gl.uniform1i(gl.getUniformLocation(easel.p, 'dyes'), 1); easel.v = gl.createVertexArray(); }
  gl.bindFramebuffer(gl.FRAMEBUFFER, easel.mf); gl.viewport(0, 0, PW, PH); gl.useProgram(easel.p); gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, easel.c); gl.activeTexture(gl.TEXTURE0); gl.disable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE); if (n > 1) { gl.enable(gl.BLEND); gl.blendColor(0, 0, 0, 1 / n); gl.blendFunc(gl.CONSTANT_ALPHA, gl.ONE_MINUS_CONSTANT_ALPHA); } else gl.disable(gl.BLEND);
  gl.bindVertexArray(easel.v); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.bindVertexArray(null); gl.disable(gl.BLEND); gl.enable(gl.DEPTH_TEST);
}
function smooth() { if (easel.due) return; easel.due = true; requestAnimationFrame(() => { easel.due = false; if (!ready || dirty || gear || !easel.n) return; if (!waiting()) { pass(); mark(); } if (easel.n) smooth(); }); }
function pass() { const n = easel.n + 1; jog = JOG[n - 1]; scenery(); jog = null; blend(n); if (n >= passes()) { easel.n = 0; calmly = false; present(easel.mf); easel.last.mean = true; doing('resting'); } else easel.n = n; }
function finish() { if (!lean) return; easel.last.mean = false; if (!easel.n) { blend(1); easel.n = 1; } while (easel.n) pass(); }   // all at once, for a picture that is to be kept
function draw() {
  dirty = false; if (!ready) return; const slid = pinch && !lively && slideOver(); pace(); if (slid) { doing('panning'); drawCube(); drawMarks(); drawNotes(); drawArrows(); drawGrip(); drawRoller(); drawKnife(); drawPullers(); return; }
  if (stale) refill(); if (lean) { economy(); if (gear && did !== 'position') doing(pinch ? 'panning, drawn again' : 'turning'); }
  const fine = Math.min(dpr, lean ? (gear > 3 ? 1.4 : gear ? 2 : 9) : GEARS[gear].res), w = Math.round(W * fine), h = Math.round(H * fine), w1 = lean ? Math.round(W * dpr) : w, h1 = lean ? Math.round(H * dpr) : h; if (cv.width !== w1 || cv.height !== h1) { cv.width = w1; cv.height = h1; easel.shown = false; } PW = w; PH = h; if (lean) setEasel(w1, h1);
  sweep.calls = 0; scenery(); sweep.per = sweep.calls; easel.n = 0; if (lean) { easel.last = { q: [...cam.q], at: [...cam.at], s: cam.s, w: W, h: H, pw: PW, ph: PH, mean: false }; if (gear) { calmly = false; present(easel.f); } else { if (!calmly || !easel.shown) present(easel.f); blend(1); easel.n = 1; smooth(); } mark(); }
  drawCube(); drawMarks(); drawNotes(); drawArrows(); drawGrip(); drawRoller(); drawKnife(); drawPullers();
}
function scenery() { if (!lean) return paint1(); try { paint1(); } catch (e) { if (scenery.bad) throw e; scenery.bad = true; console.warn('drawing', e); nigh.off1 = true; for (const k of kinds) dropCloser(k); ended(`drawing: ${e.message}`); setTimeout(report, 500); stale = 2; refill(); paint1(); } }
function paint1() {
  gl.bindFramebuffer(gl.FRAMEBUFFER, lean ? easel.f : null); gl.viewport(0, 0, PW, PH); gl.disable(gl.SCISSOR_TEST);
  gl.clearColor(...paper, 1); gl.depthMask(true); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL); gl.disable(gl.BLEND); gl.disable(gl.CULL_FACE);
  gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(1, 1);
  const P = program('solid'); uniforms(P); sweep(P, 0, 0); gl.disable(gl.POLYGON_OFFSET_FILL); drawBalls(); drawOwn(); drawFaces(); drawClash();
  const glass = kinds.some((k) => k.many[1]), faded = kinds.some((k) => k.many[2]); if (edges) { drawLines(0); if (glass) drawLines(1); }
  if (glass || faded) {
    gl.enable(gl.BLEND); gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false);
    // Of a clear sheet only the near side is drawn, so that it counts once.
    uniforms(P); if (glass) { gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(1, 1); gl.enable(gl.CULL_FACE); sweep(P, 0, 1); gl.disable(gl.CULL_FACE); gl.disable(gl.POLYGON_OFFSET_FILL); }
    if (faded) { sweep(P, 0, 2); if (edges && !isolated) drawLines(2); }
    // In a section the inside shows too, but only where the near side is cut away.
    if (glass && cut.on) {
      uniforms(P); gl.enable(gl.CULL_FACE); gl.depthMask(true); gl.colorMask(false, false, false, false); sweep(P, 0, 1);
      gl.depthMask(false); gl.colorMask(true, true, true, true); gl.cullFace(gl.FRONT); sweep(P, 0, 1); gl.cullFace(gl.BACK); gl.disable(gl.CULL_FACE);
    }
    gl.depthMask(true); gl.disable(gl.BLEND);
  }
  drawGhostBall(); gl.bindVertexArray(null); if (lean) gl.invalidateFramebuffer(gl.FRAMEBUFFER, [gl.DEPTH_ATTACHMENT]);
}
const redraw = (restock) => { if (restock) stale = 2; if (!dirty) { dirty = true; requestAnimationFrame(whenFree); } };
function whenFree() { if (!dirty) return; if (ready && waiting() && !pinch) return requestAnimationFrame(whenFree); draw(); }
// Movements that run together, such as the joints and the camera, take their steps one after the other and then share one picture.
let movers = [];
function nextFrame(f) { if (!movers.length) requestAnimationFrame((now) => { const list = movers; movers = []; for (const g of list) g(now); atOnce(); }); movers.push(f); }
const atOnce = () => { if (!dirty) return; if (ready && waiting()) requestAnimationFrame(whenFree); else draw(); };                    // for steps that already run at a screen refresh

// ---------------------------------------------------------------- what is under the pointer
function idsIn(x, y, w, h, through, only, ask) {                   // through: true looks past clear and faded parts, 'faded' only past those
  refill(only ? 'hidden' : 'pick', [x, y, Math.max(1, w), Math.max(1, h)]);
  if (pickBuf.w !== W || pickBuf.h !== H) {
    if (pickBuf.f) { gl.deleteFramebuffer(pickBuf.f); gl.deleteRenderbuffer(pickBuf.c); gl.deleteRenderbuffer(pickBuf.d); }
    pickBuf.f = gl.createFramebuffer(); pickBuf.c = gl.createRenderbuffer(); pickBuf.d = gl.createRenderbuffer(); pickBuf.w = W; pickBuf.h = H;
    gl.bindFramebuffer(gl.FRAMEBUFFER, pickBuf.f);
    gl.bindRenderbuffer(gl.RENDERBUFFER, pickBuf.c); gl.renderbufferStorage(gl.RENDERBUFFER, gl.RGBA8, W, H); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.RENDERBUFFER, pickBuf.c);
    gl.bindRenderbuffer(gl.RENDERBUFFER, pickBuf.d); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, W, H); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, pickBuf.d);
  }
  x = Math.max(0, Math.min(W - 1, Math.round(x))); y = Math.max(0, Math.min(H - 1, Math.round(H - y - h))); w = Math.max(1, Math.min(W - x, Math.round(w))); h = Math.max(1, Math.min(H - y, Math.round(h)));
  gl.bindFramebuffer(gl.FRAMEBUFFER, pickBuf.f); gl.viewport(0, 0, W, H); gl.enable(gl.SCISSOR_TEST); gl.scissor(x, y, w, h);
  gl.clearColor(0, 0, 0, 0); gl.depthMask(true); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.enable(gl.DEPTH_TEST); gl.disable(gl.BLEND);
  const P = program('id'); uniforms(P); sweep(P, 0, 0); if (!only && through !== true) { sweep(P, 0, 1); if (!isolated && !through) sweep(P, 0, 2); }
  const px = new Uint8Array(w * h * 4), wait1 = ask === 'later' && gl.createBuffer(); if (wait1) { gl.bindBuffer(gl.PIXEL_PACK_BUFFER, wait1); gl.bufferData(gl.PIXEL_PACK_BUFFER, px.length, gl.STREAM_READ); gl.readPixels(x, y, w, h, gl.RGBA, gl.UNSIGNED_BYTE, 0); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null); } else gl.readPixels(x, y, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px);
  gl.bindVertexArray(null); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.disable(gl.SCISSOR_TEST);
  const which = (a, b) => { const i = Math.round(a) - x, j = Math.round(H - b - 1) - y; if (i < 0 || j < 0 || i >= w || j >= h) return -1; const o = (i + j * w) * 4; return px[o] + px[o + 1] * 256 + px[o + 2] * 65536 - 1; };   // which part is at a place, for many places at once
  if (wait1) return (async () => {                                 // the page goes on while the graphics chip works
    const s = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0), t = performance.now(); gl.flush(); do await new Promise((f) => setTimeout(f, 8)); while (ready && performance.now() - t < 1500 && gl.clientWaitSync(s, 0, 0) === gl.TIMEOUT_EXPIRED);
    gl.deleteSync(s); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, wait1); gl.getBufferSubData(gl.PIXEL_PACK_BUFFER, 0, px); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null); gl.deleteBuffer(wait1); return which;
  })(); if (ask) return which;
  const s = new Set(); for (let i = 0; i < px.length; i += 4) { const v = px[i] + px[i + 1] * 256 + px[i + 2] * 65536; if (v) s.add(v - 1); } return s;
}
const partAt = (x, y, through) => { if (!ready || x < 0 || y < 0 || x >= W || y >= H) return -1; const [i = -1] = idsIn(x, y, 1, 1, through); return i; };
const hiddenAt = (x, y) => { if (!ready || !hidden.size || x < 0 || y < 0 || x >= W || y >= H) return -1; const [i = -1] = idsIn(x, y, 1, 1, false, true); return i; };
const toWorld = (x, y) => { const [r, u] = qrows(cam.q); return add(add(cam.at, r, (x - W / 2) * cam.s), u, (H / 2 - y) * cam.s); };
const toScreen = (p) => { const [r, u] = qrows(cam.q), d = add(p, cam.at, -1); return [W / 2 + dot(r, d) / cam.s, H / 2 - dot(u, d) / cam.s]; };
// The exact point and face on a part that is known to be under the pointer.
function hit(i, x, y) {
  const p = parts[i], k = kinds[p.kind], m = p.m, t = qrows(cam.q)[2], sh = p.push.map((v) => v * explode);
  const o = add(toWorld(x, y), t, 1e5), lp = (v) => [0, 3, 6].map((c) => m[c] * v[0] + m[c + 1] * v[1] + m[c + 2] * v[2]);
  const O = lp([o[0] - m[9] - sh[0], o[1] - m[10] - sh[1], o[2] - m[11] - sh[2]]).map((v, c) => (v - k.lo[c]) / k.s), D = lp(t.map((v) => -v)).map((v) => v / k.s);
  const back = (v) => { const q = v.map((c, j) => c * k.s + k.lo[j]); return [0, 1, 2].map((j) => m[j] * q[0] + m[3 + j] * q[1] + m[6 + j] * q[2] + m[9 + j] + sh[j]); };
  let best = null; const P = k.pos, X = k.idx, v = (n) => [P[n * 4], P[n * 4 + 1], P[n * 4 + 2]];
  for (let j = 0; j < X.length; j += 3) {
    const a = X[j] * 4, b = X[j + 1] * 4, c = X[j + 2] * 4;
    const e0 = P[b] - P[a], e1 = P[b + 1] - P[a + 1], e2 = P[b + 2] - P[a + 2], f0 = P[c] - P[a], f1 = P[c + 1] - P[a + 1], f2 = P[c + 2] - P[a + 2];
    const h0 = D[1] * f2 - D[2] * f1, h1 = D[2] * f0 - D[0] * f2, h2 = D[0] * f1 - D[1] * f0, det = e0 * h0 + e1 * h1 + e2 * h2; if (Math.abs(det) < 1e-12) continue;
    const s0 = O[0] - P[a], s1 = O[1] - P[a + 1], s2 = O[2] - P[a + 2], u = (s0 * h0 + s1 * h1 + s2 * h2) / det; if (u < -1e-6 || u > 1.000001) continue;
    const q0 = s1 * e2 - s2 * e1, q1 = s2 * e0 - s0 * e2, q2 = s0 * e1 - s1 * e0, w = (D[0] * q0 + D[1] * q1 + D[2] * q2) / det; if (w < -1e-6 || u + w > 1.000001) continue;
    const far = (f0 * q0 + f1 * q1 + f2 * q2) / det; if (best && far >= best.far) continue;
    const at = add(o, t, -far); if (cut.on && dot(at, cut.n) > cut.d) continue;
    best = { far, at, j };
  }
  if (!best) return null;
  const T = [0, 1, 2].map((c) => back(v(X[best.j + c]))), n = unit(cross(add(T[1], T[0], -1), add(T[2], T[0], -1)));
  // On a curved face the corners of the triangle look different ways.
  const w = [0, 1, 2].map((c) => { const q = X[best.j + c] * 2, x = k.nor[q] / 2047 - 1, y = k.nor[q + 1] / 2047 - 1, z = 1 - Math.abs(x) - Math.abs(y); return unit(z < 0 ? [(1 - Math.abs(y)) * (x < 0 ? -1 : 1), (1 - Math.abs(x)) * (y < 0 ? -1 : 1), z] : [x, y, z]); });
  return { j: best.j, at: best.at, n: dot(n, t) < 0 ? n.map((c) => -c) : n, corners: T, round: Math.min(dot(w[0], w[1]), dot(w[1], w[2]), dot(w[0], w[2])) < 0.9995 };
}

// ---------------------------------------------------------------- moving the view
let flight = 0; const calm = matchMedia('(prefers-reduced-motion: reduce)');
// A phone goes straight to a position of a heavy design, without the parts sliding there. So does any device where the page closed itself during a slide.
const fell = tally.get('moving'); let landing = 0, onScreen = 0;
const jumps = () => calm.matches || jumping, jumpy = () => fell > 0 || (lean > 0 && (onScreen ||= kinds.reduce((s, k) => s + (k.i / 3) * k.uses.length, 0)) > 1e6); let jumping = false;
function watchMove() { tally.set('moving', fell + 1); clearTimeout(landing); landing = setTimeout(() => tally.set('moving', fell), 4000); }
addEventListener('pagehide', () => { if (landing) tally.set('moving', fell); });
function fly(to, span = 260) {
  if (to.s) raised = to.up || 0; const from = { q: cam.q, at: cam.at, s: cam.s }, t0 = performance.now(), me = ++flight, ms = jumps() ? 0 : span;
  const step = (now) => { if (me !== flight) return; const t = ms ? Math.min(1, Math.max(0, (now - t0) / ms)) : 1, e = 1 - (1 - t) ** 3;
    if (to.q) cam.q = slerp(from.q, to.q, e); if (to.at) cam.at = from.at.map((v, i) => v + (to.at[i] - v) * e); if (to.s) cam.s = from.s * (to.s / from.s) ** e;
    redraw(); if (t < 1) nextFrame(step); };
  wheelLeft = 0; step(t0 + (ms ? 1 : 0));
}
const room = () => (phone() ? (!sideCard() || sideCard().offsetWidth > W * 0.7 ? 0 : sideCard().getBoundingClientRect().right) : (document.body.classList.contains('nopanel') ? 0 : 290) + (sideCard() ? 332 : 0));
// On a phone the tools open as a sheet from below. The model moves up to stay in sight, and comes back down when the sheet closes.
const FOOT = 74; let sheetNow = '', raised = 0, tucked = null;
const covered = () => { const el = sheetNow === 'parts' ? $('panel') : sheetNow === 'views' ? $('states') : phone() ? sideCard() : null; if (!el) return FOOT; const r = el.getBoundingClientRect(); return r.width > W * 0.7 && r.height ? Math.min(H * 0.7, H - r.top) : FOOT; };
function sheet(name) {
  if (name && name === sheetNow) name = ''; sheetNow = name; if (name) { document.body.dataset.sheet = name; closeCards(); } else delete document.body.dataset.sheet; document.body.classList.toggle('nopanel', name !== 'parts'); $('menu').hidden = true;
  $('d-menu').setAttribute('aria-expanded', name === 'menu' || name === 'parts'); $('d-views').setAttribute('aria-expanded', name === 'views'); if (name === 'menu') $('b-undo').disabled = !undo.length;
  if (!ready) return; const foot = covered(), up = (foot - FOOT) / 2, by = up - raised, now = { ...cam }; if (!by) return;
  // All of the design was in sight, and would not be any more, so it is made to fit above the sheet. Closing the sheet undoes that.
  if (tucked && sameView(cam, tucked.to)) { const from = tucked.from; tucked = null; if (up <= 0) { fly(from, 180); raised = 0; return; } }
  const list = shown(), all = (h) => list.every((i) => parts[i].corners.every((c) => { const [x, y] = toScreen(add(c, parts[i].push, explode)); return x > -4 && x < W + 4 && y > -4 && y < h + 4; })), whole = all(H - FOOT + 12), at = add(cam.at, qrows(cam.q)[1], -by * cam.s); cam.at = at; const fits = all(H - foot + 12); Object.assign(cam, now);
  if (whole && !fits && up > 0) { const to = fitTo(list); tucked = { from: now, to: { ...now, ...to } }; fly(to, 180); } else { tucked = null; fly({ at }, 180); raised = up; }
}
// Closing the panel of a tool keeps what the tool does. A small pill stands for it, which opens the panel again or ends the tool.
const opened = new Set(['part']), CARDS = { section: ['p-section'], measure: ['p-measure'], mass: ['p-mass'], part: ['info', 'mate'] }; let pillKey = '', partWas = false;
const TOOLS = {
  section: { icon: 'section', on: () => cut.on, say: () => ['Section', long(Math.max(0, cutSpan[1] - cut.d))], end: () => setCut(false) },
  measure: { icon: 'measure', on: () => measuring, say: () => { const f = facts.find((f) => f.p) || facts.find((f) => f.v !== undefined); return f ? [f.name, say(f.v, f.u)] : [things.length ? called(things[0]) : 'Pick faces, edges or corners', '']; }, end: () => setMeasure(false) },
  mass: { icon: 'mass', on: () => massing, say: () => [massTab === 'face' ? 'Face' : picked.size ? (picked.size === 1 ? label([...picked][0]) : `${picked.size} parts`) : 'Mass', weight && !weight.faces ? tell1(weight.M, 'mass') : ''], end: () => setMass(false) },
  past: { icon: 'history', on: () => !!(past.at || past.against), say: () => (past.against ? ['Comparing with', clock(versionOf(past.against))] : ['Version of', clock(versionOf(past.at))]), end: () => travel('', '') },
  part: { icon: 'edges', on: () => !measuring && !massing && (picked.size > 0 || acts >= 0), say: () => [picked.size > 1 ? `${picked.size} parts` : picked.size ? label([...picked][0]) : jointName(acts), acts >= 0 ? nice(acts, vals[acts]) : ''], end: () => { picked.clear(); mate(-1); changed(); } },
};
function paintTools() {
  const part = TOOLS.part.on(); if (phone() && part && !partWas) opened.delete('section'); partWas = part; const wish = { 'p-section': cut.on && opened.has('section'), 'p-measure': measuring && opened.has('measure'), 'p-mass': massing && opened.has('mass'), info: part && opened.has('part') && picked.size > 0, mate: part && opened.has('part') && acts >= 0 };
  for (const id in wish) if ($(id).hidden === wish[id]) $(id).hidden = !wish[id]; for (const [n, on] of [['section', cut.on], ['measure', measuring], ['mass', massing]]) $('b-' + n).setAttribute('aria-pressed', on);
  const list = Object.keys(TOOLS).filter((n) => !opened.has(n) && TOOLS[n].on()).map((n) => [n, ...TOOLS[n].say()]), key = JSON.stringify(list); if (key === pillKey) return; pillKey = key;
  const old = new Map([...$('pills').children].map((p) => [p.dataset.tool, p])); $('pills').replaceChildren(...list.map(([n, a, b]) => {
    let p = old.get(n); if (!p) { p = document.createElement('div'); p.className = 'pill'; p.dataset.tool = n; p.innerHTML = `<button type="button">${icon(TOOLS[n].icon)}<span></span><b></b></button><button type="button" class="round">${icon('close')}</button>`; p.children[0].onclick = () => openTool(n); p.children[0].title = 'Open the panel'; p.children[1].onclick = () => TOOLS[n].end(); p.children[1].setAttribute('aria-label', { section: 'Turn off the section', measure: 'Stop measuring', mass: 'Stop weighing', part: 'Let go of this part', past: 'Back to the latest version' }[n]); }
    p.querySelector('span').textContent = a; p.querySelector('b').textContent = b; return p; }));
}
function openTool(n) { if (n === 'past') { if (sheetNow) sheet(''); card('p-history', 'b-history'); return paintHistory(); } if (n !== 'part') for (const o of ['section', 'measure', 'mass']) if (o !== n) opened.delete(o); if (phone() && n === 'section') opened.delete('part'); opened.add(n); if (sheetNow) sheet(''); if (n === 'mass') paintMass(); paintTools(); redraw(); }
function shut(n) { opened.delete(n); paintTools(); redraw(); }
const press = (n, start) => { if (sheetNow) sheet(''); if (!TOOLS[n].on()) start(); else if (!opened.has(n)) openTool(n); else TOOLS[n].end(); };
const setBare = (on) => { if (on && sheetNow) sheet(''); document.body.classList.toggle('bare', on); $('b-back').hidden = !on; if (on && !touchy) $('b-back').title = 'Bring the controls back (H)'; };
// On a phone, a panel can be pushed down by its top to close it.
let push = null; addEventListener('pointerdown', (e) => { const h = e.target.closest?.('.head'), box = h?.closest('.card,#panel'); if (!phone() || !box || e.target.closest('button')) return; push = { box, y: e.clientY, d: 0 }; try { h.setPointerCapture(e.pointerId); } catch { /* already gone */ } });
addEventListener('pointermove', (e) => { if (!push) return; push.d = Math.max(0, e.clientY - push.y); push.box.style.transform = push.d ? `translateY(${push.d}px)` : ''; });
for (const t of ['pointerup', 'pointercancel']) addEventListener(t, () => { if (!push) return; const { box, d } = push; push = null; box.style.transform = ''; if (d < 44) return; const n = Object.keys(CARDS).find((k) => CARDS[k].includes(box.id)); if (n) shut(n); else if (box.id === 'panel') sheet(''); else closeCards(); });
PHONE.addEventListener('change', () => { sheet(''); if (!phone() && store.get('panel', true)) document.body.classList.remove('nopanel'); });
function fitTo(list, q = cam.q) {
  const [r, u, t] = qrows(q), lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9];
  for (const i of list) for (const c of parts[i].corners) { const w = add(c, parts[i].push, explode); [r, u, t].forEach((a, k) => { const v = dot(a, w); lo[k] = Math.min(lo[k], v); hi[k] = Math.max(hi[k], v); }); }
  if (lo[0] > hi[0]) return {};
  const left = room(), wide = !phone(), top = wide ? 60 : 12, foot = wide ? $('states').offsetHeight + 22 : covered() + 6, s = Math.max((hi[0] - lo[0]) / Math.max(80, (W - left) * 0.88), (hi[1] - lo[1]) / Math.max(80, (H - top - foot) * 0.95), 1e-4);
  const mid = [0, 1, 2].map((k) => (lo[k] + hi[k]) / 2); mid[0] -= (left / 2) * s; mid[1] += ((top - foot) / 2) * s;
  return { s, at: [0, 1, 2].map((k) => r[k] * mid[0] + u[k] * mid[1] + t[k] * mid[2]), up: wide ? 0 : (covered() - FOOT) / 2 };
}
const shown = () => parts.map((_, i) => i).filter(seen);
const look = (name) => { const q = views[name]; fly({ q, ...fitTo(shown(), q) }); };
const fit = () => fly(fitTo(shown()));
function turn(axis, angle, about = centre) { const [r, u] = qrows(cam.q); spin(axis ? u : r, angle, about); }
function spin(world, angle, about) {
  const d = qaxis(world, angle), before = qrows(cam.q), rel = add(about, cam.at, -1), v = before.map((a) => dot(a, rel));
  cam.q = qnorm(qmul(cam.q, d)); const now = qrows(cam.q);
  cam.at = [0, 1, 2].map((k) => about[k] - (now[0][k] * v[0] + now[1][k] * v[1] + now[2][k] * v[2]));
}
function step(axis, degrees) { const save = { ...cam }; turn(axis, (degrees * Math.PI) / 180, toWorld(W / 2, H / 2)); const to = { q: cam.q, at: cam.at }; Object.assign(cam, save); fly(to); }
function zoom(f, x = W / 2, y = H / 2) { const a = toWorld(x, y); cam.s = Math.min(1e3, Math.max(1e-4, cam.s * f)); const b = toWorld(x, y); cam.at = add(cam.at, add(a, b, -1)); flight++; redraw(); }
// A notch of a mouse wheel is a big step, so it is spread over a few pictures. A trackpad sends many small ones, which are taken as they come.
let wheelLeft = 0, wheelAt = 0; const wheelTo = [0, 0];
function roll(l, x, y) {
  wheelTo[0] = x; wheelTo[1] = y; if (calm.matches || (Math.abs(l) < 0.06 && !wheelLeft)) return zoom(Math.exp(l), x, y); wheelLeft += l; if (wheelAt) return; wheelAt = performance.now();
  const go = (now) => { const d = Math.max(4, Math.min(250, now - wheelAt)), part = Math.abs(wheelLeft) < 0.003 ? wheelLeft : wheelLeft * (1 - Math.exp(-d / 38)); wheelAt = now; wheelLeft -= part; if (part) { zoom(Math.exp(part), ...wheelTo); atOnce(); } if (wheelLeft) requestAnimationFrame(go); else wheelAt = 0; }; requestAnimationFrame(go);
}
let faced = null;
function normalTo() {
  const i = partAt(ptr.x, ptr.y); let h = i >= 0 ? hit(i, ptr.x, ptr.y) : null; if (!h) h = lastFace; if (!h) return hint('Point at a face, then press N');
  const [, up, t] = qrows(cam.q); let n = h.n; if (faced && dot(faced, n) > 0.999 && dot(t, n) > 0.999) n = n.map((v) => -v); faced = h.n;
  const best = views.axes.map((a) => [a, dot(a, up)]).filter(([a]) => Math.abs(dot(a, n)) < 0.7).sort((a, b) => b[1] - a[1])[0][0]; fly({ q: qfrom(n, best) });
}
let lastFace = null, clicked = null;                             // clicked: the face that a part was picked by, in the part's own axes

// ---------------------------------------------------------------- hiding and showing
const remember = () => { undo.push([[...hidden], [...ghost], isolated && [...isolated], [...vals], alone, only, scene, [...guests]]); if (undo.length > 60) undo.shift(); };
const changed = () => { redraw(true); paintTree(); paintInfo(); if (cut.on) clashSoon(); $('d-all').hidden = !(hidden.size || ghost.size || isolated); $('b-showall').disabled = $('d-all').hidden; if (massing) massSoon(); tellOuter(); };
function target() { if (picked.size) return [...picked]; return pointed() >= 0 ? [hover] : []; }
// Y acts on what is under the pointer. A part that is picked together with others takes them along.
function under() { if (rowOver) return rowOver.list; if (pointed() >= 0) return picked.has(hover) ? [...picked] : [hover]; return [...picked]; }
function hide(list) { if (!list.length) return hint('Point at a part first'); remember(); for (const i of list) { hidden.add(i); picked.delete(i); } hover = rowOver || touchy ? -1 : partAt(ptr.x, ptr.y); if (!picked.size) mate(-1); changed(); const gone = list.length === 1 ? `${label(list[0])} hidden` : `${list.length} parts hidden`; if (touchy) hint(gone, true); else hint(list.length === 1 ? `${gone}. Shift+Y brings it back` : `${gone}. Ctrl+Z brings them back`); }
function unhide() {
  if (!hidden.size) return hint('Nothing is hidden'); const list = rowOver ? rowOver.list.filter((i) => hidden.has(i)) : [hiddenAt(ptr.x, ptr.y)].filter((i) => i >= 0);
  if (!list.length) return hint(`No hidden part under the pointer. Show all brings back ${hidden.size === 1 ? 'the hidden one' : `all ${hidden.size}`}`);
  show(list); hiddenHover = peek ? hiddenAt(ptr.x, ptr.y) : -1; hint(list.length === 1 ? `${label(list[0])} is back` : `${list.length} parts are back`);
}
// Holding Shift shows the hidden parts faintly, so that there is something to point at.
let peekDue = 0; function peeking(on) { clearTimeout(peekDue); if (!on) { if (peek) { peek = false; hiddenHover = -1; redraw(true); } return; } if (peek || !hidden.size) return; peekDue = setTimeout(() => { if (!hidden.size) return; peek = true; hiddenHover = hiddenAt(ptr.x, ptr.y); redraw(true); }, 140); }
function show(list) { remember(); invite(list); for (const i of list) hidden.delete(i); changed(); }
// Opens one branch of the parts list by itself. The rest is hidden, and the list holds only that branch.
function openOnly(n) {
  if (!n || !n.key) return leave(); remember(); invite(n.list); for (const i of n.list) hidden.delete(i); isolated = new Set(n.list); alone = true; only = n.kids.size ? n.key : only; picked.clear(); mate(-1); hover = -1; if ($('search').value) $('search').value = ''; fillTree(); $('tree').scrollTop = 0; changed(); fly(fitTo(n.list));
}
function leave(again = true) { if (!isolated) return; if (again) remember(); const wide = alone; isolated = null; alone = false; only = ''; fillTree(); changed(); if (wide) fit(); }
const branch = (key) => { let n = root; if (key) for (let found = true; found && n.key !== key;) { found = false; for (const c of n.kids.values()) if (c.key === key || key.startsWith(c.key + '.') || key.startsWith(c.key + '[')) { n = c; found = true; break; } } return n.key === key ? n : root; };
function isolate(list) { if (isolated && !list.length) return leave(); if (!list.length) return hint('Pick or point at a part first'); remember(); invite(list); for (const i of list) hidden.delete(i); isolated = new Set(list); alone = false; picked.clear(); hover = -1; changed(); hint(touchy ? 'Isolated. Show all brings the rest back' : 'Isolated. Press Esc to bring the rest back'); }
function fade(list) { if (!list.length) return hint('Pick or point at a part first'); remember(); const on = !list.every((i) => ghost.has(i)); for (const i of list) on ? ghost.add(i) : ghost.delete(i); picked.clear(); changed(); }
function showAll() { remember(); hidden.clear(); ghost.clear(); if (isolated) leave(false); changed(); }
function back() { const s = undo.pop(); if (!s) return; hidden.clear(); s[0].forEach((i) => hidden.add(i)); ghost.clear(); s[1].forEach((i) => ghost.add(i)); isolated = s[2] && new Set(s[2]); alone = s[4]; scene = s[6]; guests.clear(); s[7].forEach((i) => guests.add(i)); bendAll(); if (only !== s[5]) { only = s[5]; fillTree(); } changed(); if (s[3].some((v, j) => v !== vals[j])) glide(s[3]); }

// ---------------------------------------------------------------- words
const plain = (s) => { const t = s.replace(/_/g, ' ').trim(); return t.charAt(0).toUpperCase() + t.slice(1); };
const label = (i) => { const p = parts[i], end = p.path[p.path.length - 1], n = /\[(\d+)\]$/.exec(end); return plain(end.replace(/\[\d+\]$/, '')) + (n ? ` ${+n[1] + 1}` : ''); };
const long = (v) => (mm ? `${v.toFixed(v < 100 ? 2 : 1)} mm` : `${(v / 25.4).toFixed(3)} in`);
const heavy = (g) => (mm ? (g >= 1000 ? `${(g / 1000).toFixed(2)} kg` : `${+g.toFixed(1)} g`) : `${(g / 453.592).toFixed(g > 4536 ? 1 : 3)} lb`);
let hintTimer; function hint(t, undoable = false, ms = 2600) { if (!undoable && phone() && !$('p-sim').hidden) return; $('hint').textContent = t; if (undoable) { const b = document.createElement('button'); b.type = 'button'; b.textContent = 'Undo'; b.onclick = () => { $('hint').hidden = true; back(); }; $('hint').append(b); } $('hint').hidden = false; clearTimeout(hintTimer); hintTimer = setTimeout(() => { $('hint').hidden = true; }, undoable ? 4500 : ms); }
function paintInfo() {
  const list = [...picked]; paintTools(); if (!list.length) return;
  const g = list.reduce((s, i) => s + (parts[i].grams || 0), 0), one = parts[list[0]];
  $('i-title').textContent = list.length === 1 ? label(list[0]) : `${list.length} parts`;
  $('i-body').textContent = list.length === 1 ? [one.title && one.title !== label(list[0]) ? one.title : '', one.path.length > 1 ? 'In ' + wayTo(one).slice(0, -1).join(' / ') : '', one.size.map((v) => long(v)).join(' × '), g ? heavy(g) : '', kinds[one.kind].uses.length > 1 ? `${kinds[one.kind].uses.length} of these in the build` : '', joints.length && !chain(list[0]).length ? 'Does not move' : '', one.only ? `${when(list[0])}. Not part of the design, so it is not weighed` : ''].filter(Boolean).join('. ') : g ? `${heavy(g)} together` : '';
  $('i-ghost').lastChild.textContent = list.every((i) => ghost.has(i)) ? 'Solid' : 'Fade';
}

// ---------------------------------------------------------------- joints
// Every joint is stored as it stands in the drawn position. A part's place is its joint's motion, on top of the motion of whatever carries that joint.
const leadOf = (j) => { for (let n = 0; j >= 0 && n < 50; n++) { const J = joints[j]; if (J.fixed) j = J.parent; else if (J.follow === undefined) return j; else j = J.follow; } return -1; };
function chain(i) { const out = []; let j = parts[i].j ?? -1; for (let n = 0; j >= 0 && n < 50; n++) { const d = leadOf(j); if (d >= 0 && !out.includes(d)) out.push(d); j = joints[j].parent; } return out; }
function along(curve, x, sharp) {                                // a smooth line through the measured points, or straight ones with corners
  let k = 0; while (k < curve.length - 2 && x > curve[k + 1][0]) k++; const [x0, y0] = curve[k], [x1, y1] = curve[k + 1], h = x1 - x0, t = Math.max(0, Math.min(1, (x - x0) / h)); if (sharp) return y0 + (y1 - y0) * t;
  const slope = (n) => { const a = curve[Math.max(0, n - 1)], b = curve[Math.min(curve.length - 1, n + 1)]; return (b[1] - a[1]) / (b[0] - a[0]); }, m0 = slope(k) * h, m1 = slope(k + 1) * h;
  return (2 * t ** 3 - 3 * t * t + 1) * y0 + (t ** 3 - 2 * t * t + t) * m0 + (3 * t * t - 2 * t ** 3) * y1 + (t ** 3 - t * t) * m1;
}
const shift = (j, V) => { const J = joints[j]; if (J.fixed) return 0; if (J.follow === undefined) return V[j] - J.at; if (J.curve) return along(J.curve, V[J.follow] ?? 0, J.sharp); return shift(J.follow, V) * J.ratio; };
const STILL = [1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0];
function placeOf(j, V) {
  if (j < 0) return STILL; const J = joints[j], d = shift(j, V), up = placeOf(J.parent, V), a = J.axis; if (!d) return up;
  if (J.type === 'slide') return both(up, [1, 0, 0, 0, 1, 0, 0, 0, 1, a[0] * d, a[1] * d, a[2] * d]);
  const t = (d * Math.PI) / 180, c = Math.cos(t), s = Math.sin(t), k = 1 - c, [x, y, z] = a, R = [c + x * x * k, y * x * k + z * s, z * x * k - y * s, x * y * k - z * s, c + y * y * k, z * y * k + x * s, x * z * k + y * s, y * z * k - x * s, c + z * z * k, 0, 0, 0], q = swing(R, J.point);
  return both(up, [...R.slice(0, 9), J.point[0] - q[0], J.point[1] - q[1], J.point[2] - q[2]]);
}
// Cables that bend. Each end belongs to a joint, and the cable between them is made anew whenever one of the two has moved. It is a shape like
// any other, with the same number of points all the time, so that it can be picked, cut and measured like the rest.
let ropes = [];
const ease = (a, b, u, v, t) => { const t2 = t * t, t3 = t2 * t; return [0, 1, 2].map((k) => (2 * t3 - 3 * t2 + 1) * a[k] + (t3 - 2 * t2 + t) * u[k] + (3 * t2 - 2 * t3) * b[k] + (t3 - t2) * v[k]); };
const acrossOf = (d) => unit(cross(d, Math.abs(d[2]) < 0.8 ? [0, 0, 1] : [1, 0, 0]));
function ropeOf(C, A, da, B, db, side) {                         // the middle line of a slack cable: as long as it really is, leaving both ends the way they point
  const N = C.steps, run = (m) => { const u = da.map((v) => v * m), v = db.map((x) => -x * m), Q = []; for (let i = 0; i <= N; i++) Q.push(ease(A, B, u, v, i / N)); return Q; }, long1 = (Q) => { let l = 0; for (let i = 1; i < Q.length; i++) l += Math.hypot(Q[i][0] - Q[i - 1][0], Q[i][1] - Q[i - 1][1], Q[i][2] - Q[i - 1][2]); return l; };
  let lo = 1, hi = C.length * 6; for (let n = 0; n < 24; n++) { const m = (lo + hi) / 2; if (long1(run(m)) < C.length) lo = m; else hi = m; } const Q = run(lo), T = Q.map((_, i) => unit(add(Q[Math.min(N, i + 1)], Q[Math.max(0, i - 1)], -1))); T[0] = da; T[N] = db.map((v) => -v);
  let w = add(side, da, -dot(side, da)); w = Math.hypot(...w) < 0.2 ? acrossOf(da) : unit(w); const S = [w]; for (let i = 1; i <= N; i++) { w = add(w, T[i], -dot(w, T[i])); w = Math.hypot(...w) < 1e-6 ? acrossOf(T[i]) : unit(w); S.push(w); } return { Q, T, S };
}
function chainOf(C, A, da, B) {                                  // a straight leg from the first end, half a circle, and a straight leg back to the other end
  const d = add(B, A, -1), h = dot(d, da), n = add(d, da, -h), gap = Math.hypot(...n), out = gap > 1 ? n.map((v) => v / gap) : acrossOf(da), r = gap / 2, x = Math.max(0, h, (C.length - Math.PI * r + h) / 2), all = 2 * x - h + Math.PI * r;
  return { all, side: cross(da, out), at: (s) => { if (s <= x) return [add(A, da, s), da]; const a = s - x; if (a < Math.PI * r) { const t = a / r, c = add(add(A, da, x), out, r); return [add(add(c, out, -r * Math.cos(t)), da, r * Math.sin(t)), add(out.map((v) => v * Math.sin(t)), da, Math.cos(t))]; } return [add(add(add(A, da, x), out, gap), da, -(a - Math.PI * r)), da.map((v) => -v)]; } };
}
// The points, faces and lines that never change: tubes with a flat end each, or the boxes of a chain.
function rigCables() {
  ropes = []; if (past.against) return; for (const C of info.cables || []) {
    const n = C.part ? parts.findIndex((p) => p.name === C.part) : -1, loop = C.say === 'loop', X = [], first = [0], type1 = [], rows = [], line = []; let v = 0; const row = (l, a, b) => { rows.push({ at: line.length, end: line.length + l.length, a, b }); line.push(...l); };
    if (loop) { C.steps = lean ? 32 : 48; C.sides = lean ? 7 : 12; const M = C.steps, K = C.sides; for (const _ of C.wires) { for (let i = 0; i < M; i++) for (let k = 0; k < K; k++) { const a = v + i * K + k, b = v + i * K + ((k + 1) % K), c = a + K, d = b + K; X.push(a, b, d, a, d, c); } first.push(X.length / 3); type1.push(0); const f = type1.length - 1, z = v + (M + 1) * K; for (const e of [0, 1]) { const o = z + e * K; for (let k = 1; k < K - 1; k++) if (e) X.push(o, o + k, o + k + 1); else X.push(o, o + k + 1, o + k); first.push(X.length / 3); type1.push(1); row([...Array(K).keys(), 0].map((k) => o + k), f, f + 1 + e); } v = z + 2 * K; } }
    else { C.links = Math.max(4, Math.min(160, Math.round(C.length / Math.max(12, C.size[1] * 1.3)))); for (let b = 0; b < C.links * 2 - 1; b++) { for (let f = 0; f < 6; f++) { const o = v + f * 4; X.push(o, o + 1, o + 2, o, o + 2, o + 3); first.push(X.length / 3); type1.push(1); } const f0 = type1.length - 6; for (let f = 0; f < 2; f++) for (let k = 0; k < 4; k++) row([v + f * 4 + k, v + f * 4 + ((k + 1) % 4)], f0 + f, f0 + 2 + k); for (let k = 0; k < 4; k++) row([v + 8 + k * 4, v + 8 + k * 4 + 3], f0 + 2 + k, f0 + 2 + ((k + 3) % 4)); v += 24; } }
    const wide = v > 65535, I = wide ? Uint32Array : Uint16Array, k = { cable: C, v, i: X.length, l: line.length, e: rows.length, f: type1.length, lo: [0, 0, 0], s: 1, pos: new Uint16Array(v * 4), nor: new Uint16Array(v * 2), idx: new I(X), line: new I(line), rows, first: new Uint32Array(first), type1: new Uint8Array(type1), round: new Map(), wide, shut: true, uses: [] };
    if (loop) { info.paints ||= []; const each = v / C.wires.length; C.wires.forEach(([c], w) => { let q = info.paints.indexOf(c); if (q < 0) q = info.paints.push(c) - 1; for (let i = 0; i < each; i++) k.pos[(w * each + i) * 4 + 3] = q + 1; }); }
    // Which way the wires lie side by side: along the hinge that the cable bends around, if there is one.
    const over = (a, b) => { const l = []; for (let j = a; j >= 0; j = joints[j].parent) l.push(j); for (let j = b; j >= 0; j = joints[j].parent) { if (l.includes(j)) break; if (joints[j].type === 'turn') return j; } return -1; }, h = [over(C.a.j, C.b.j), over(C.b.j, C.a.j)].find((j) => j >= 0); C.side = h === undefined ? null : joints[h].axis;
    const kind = kinds.push(k) - 1; if (n >= 0) { const p = parts[n], old = kinds[p.kind], m = p.m; try { const b = bodyOf({ ...old, top: old.top || topOf(old) }); k.body = { ...b, c: move(m, b.c), S: leaned(b.S, m) }; } catch { /* it is weighed as it is drawn */ } Object.assign(p, { kind, m: STILL, j: undefined, rope: k }); } else parts.push({ name: C.name, title: '', kind, color: C.color || C.wires?.[0]?.[0] || '#2b2d30', m: STILL, off: C.off, rope: k, drawn: true });
    const p = parts[n >= 0 ? n : parts.length - 1]; delete p.j; if (C.color) p.color = C.color; ropes.push(p); bend(p, true);
  }
}
const leaned = (S, m) => { const R = [0, 1, 2].map((a) => [m[a], m[a + 3], m[a + 6]]), H = R.map((q) => [0, 1, 2].map((b) => q[0] * S[0][b] + q[1] * S[1][b] + q[2] * S[2][b])); return H.map((q) => R.map((w) => dot(q, w))); };
function bend(p, now) {                                          // puts the points where the ends say, and hands them to the graphics card
  const k = p.rope, C = k.cable, Fa = placeOf(C.a.j, vals), Fb = placeOf(C.b.j, vals), key = Fa.join() + Fb.join(); if (k.key === key) return; k.key = key;
  const A = move(Fa, C.a.p), B = move(Fb, C.b.p), da = unit(swing(Fa, C.a.out)), db = unit(swing(Fb, C.b.out)), n = k.v, at = new Float32Array(n * 3), dir = new Float32Array(n * 3); let o = 0; const put = (q, m) => { at[o] = q[0]; at[o + 1] = q[1]; at[o + 2] = q[2]; dir[o] = m[0]; dir[o + 1] = m[1]; dir[o + 2] = m[2]; o += 3; };
  if (C.say === 'loop') {
    const { Q, T, S } = ropeOf(C, A, da, B, db, C.side ? swing(Fa, C.side) : cross(da, add(B, A, -1))), K = C.sides, M = C.steps, all = C.wires.reduce((s, w) => s + w[1], 0); let off = -all / 2;
    for (const [, d] of C.wires) {
      const mid = off + d / 2; off += d; const ring = (i, face) => { const w = S[i], u = cross(T[i], w), c = add(Q[i], w, mid); for (let j = 0; j < K; j++) { const t = (j / K) * 2 * Math.PI, m = [0, 1, 2].map((q) => w[q] * Math.cos(t) + u[q] * Math.sin(t)); put(add(c, m, d / 2), face || m); } };
      for (let i = 0; i <= M; i++) ring(i); ring(0, T[0].map((v) => -v)); ring(M, T[M]);
    }
  } else {
    const L = chainOf(C, A, da, B), step = L.all / C.links, box1 = (s, len1, w, h) => { const [c, t] = L.at(s), x = L.side, y = cross(t, x), q = (a, b, e) => [0, 1, 2].map((j) => c[j] + t[j] * a * len1 / 2 + x[j] * b * w / 2 + y[j] * e * h / 2), neg = (v) => v.map((j) => -j); const f = [[1, 1], [1, -1], [-1, -1], [-1, 1]]; for (const [b, e] of f) put(q(-1, b, e), neg(t)); for (const [b, e] of [...f].reverse()) put(q(1, b, e), t); for (let j = 0; j < 4; j++) { const [b, e] = f[j], [b2, e2] = f[(j + 1) % 4], m = j === 0 ? x : j === 1 ? neg(y) : j === 2 ? neg(x) : y; put(q(-1, b, e), m); put(q(1, b, e), m); put(q(1, b2, e2), m); put(q(-1, b2, e2), m); } };
    for (let l = 0; l < C.links; l++) box1((l + 0.5) * step, step * 0.86, C.size[0], C.size[1]); for (let l = 1; l < C.links; l++) box1(l * step, step * 0.5, C.size[0] * 0.8, C.size[1] * 0.7);
  }
  const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (let i = 0; i < n * 3; i++) { const c = i % 3; if (at[i] < lo[c]) lo[c] = at[i]; if (at[i] > hi[c]) hi[c] = at[i]; }
  const s = Math.max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) / 65535 || 1e-6; k.lo = lo; k.s = s; k.top = hi.map((v, c) => Math.min(65535, Math.round((v - lo[c]) / s)));
  for (let i = 0; i < n; i++) { for (let c = 0; c < 3; c++) k.pos[i * 4 + c] = Math.min(65535, Math.round((at[i * 3 + c] - lo[c]) / s)); let x = dir[i * 3], y = dir[i * 3 + 1]; const z = dir[i * 3 + 2], l = Math.abs(x) + Math.abs(y) + Math.abs(z); x /= l; y /= l; if (z < 0) [x, y] = [(1 - Math.abs(y)) * (x < 0 ? -1 : 1), (1 - Math.abs(x)) * (y < 0 ? -1 : 1)]; k.nor[i * 2] = Math.round((x + 1) * 2047); k.nor[i * 2 + 1] = Math.round((y + 1) * 2047); }
  if (!k.tris) { k.tris = [k.idx]; k.edges = [strokes(k, 0)]; } if (now) return;
  if (k.vp && gl) { gl.bindVertexArray(null); gl.bindBuffer(gl.ARRAY_BUFFER, k.vp); gl.bufferSubData(gl.ARRAY_BUFFER, 0, k.pos); gl.bindBuffer(gl.ARRAY_BUFFER, k.vn); gl.bufferSubData(gl.ARRAY_BUFFER, 0, k.nor); }
  for (let c = 0; c < 8; c++) { const q = [0, 1, 2].map((a) => (c >> a & 1 ? hi[a] : lo[a])); p.corners[c] = q; p.corners0[c] = [...q]; } p.mid = p.mid0 = lo.map((v, c) => (v + hi[c]) / 2); p.rad = Math.hypot(...add(p.corners[0], p.mid, -1));
}
function bendAll() { for (const p of ropes) if (!away(parts.indexOf(p))) bend(p); }
// The button of everything that starts out off.
function flipLayer(name) { heavy1(`${name} ${layerOn.has(name) ? 'off' : 'on'}`); if (layerOn.has(name)) layerOn.delete(name); else layerOn.add(name); parts.forEach((p, i) => { if (p.off === name) guests.delete(i); }); bendAll(); for (const i of [...picked]) if (away(i)) picked.delete(i); paintLayers(); changed(); closerSoon(); }
function paintLayers() {
  const list = info.layers || []; for (const b of $('bar').querySelectorAll('.layer')) if (!list.includes(b.dataset.n)) b.remove();
  for (const n of list) { let b = [...$('bar').querySelectorAll('.layer')].find((x) => x.dataset.n === n); if (!b) { b = el('button', 'layer', el('span', '', n)); b.dataset.n = n; b.title = `Show or hide: ${n.toLowerCase()}`; b.setAttribute('aria-label', n); b.insertAdjacentHTML('afterbegin', icon('wires')); b.onclick = () => flipLayer(n); $('b-showall').before(b); } b.setAttribute('aria-pressed', layerOn.has(n)); }
}
function settle() {                                              // puts every part where the joints say
  const at = joints.map((_, j) => placeOf(j, vals));
  for (const p of parts) if (p.j !== undefined) { const F = at[p.j]; p.m = both(F, p.m0); p.mid = move(F, p.mid0); for (let c = 0; c < 8; c++) { const q = p.corners0[c], w = p.corners[c]; for (let k = 0; k < 3; k++) w[k] = F[k] * q[0] + F[3 + k] * q[1] + F[6 + k] * q[2] + F[9 + k]; } }
  bendAll(); lively = true; redraw(true); if (own.ears.move.length) tellOwn('move'); if (fuel.length && !shot) wake(); if (one) checkOne(); paintMate(); if (cut.on) clashSoon(); if (massing) massSoon(); if (things.length) { clearTimeout(recount); recount = setTimeout(() => { const h = factHeld; measured(); factHeld = h; paintMeasure(); redraw(); }, 90); }
}
const clampTo = (j, v) => { const l = joints[j].limit; return l ? Math.max(l[0], Math.min(l[1], v)) : v; };
const nice = (j, v) => { const J = joints[j]; if (J.type === 'slide') return long(Math.abs(v) < 0.005 ? 0 : v).replace('-', '−'); const w = J.limit ? v : ((((v + 180) % 360) + 360) % 360) - 180; return `${(Math.abs(w) < 0.05 ? 0 : w).toFixed(1).replace(/\.0$/, '').replace('-', '−')}°`; };
const speak = (s) => plain(s).replace(/\b[a-z](?=\d+\b)/g, (c) => c.toUpperCase());
const jointName = (j) => speak(joints[j].name.split('.').pop());
let tween = 0, playing = -1;
const halt = () => { tween++; if (playing >= 0) { playing = -1; paintMate(); } };
function set(j, v) { vals[j] = clampTo(j, v); byHand = true; settle(); paintStates(); }
function glide(to) {                                             // moves every joint to its new value together
  halt(); const from = [...vals], me = tween, t0 = performance.now(), ms = jumps() || !ready ? 0 : 650;
  const tick = (now) => { if (me !== tween) return; const t = ms ? Math.min(1, Math.max(0, (now - t0) / ms)) : 1, e = t < 0.5 ? 4 * t ** 3 : 1 - (2 - 2 * t) ** 3 / 2; vals = from.map((v, j) => v + (to[j] - v) * e); if (t === 1) vals = [...to]; settle(); if (t < 1) nextFrame(tick); };
  tick(t0);
}
function play(j) {                                               // sweeps a joint through its travel, over and over
  if (playing === j) return halt(); halt(); remember(); playing = j; byHand = true; paintStates(); const me = tween, l = joints[j].limit, from = vals[j], t0 = performance.now(), mid = l && (l[0] + l[1]) / 2, half = l && (l[1] - l[0]) / 2, a0 = l && half ? Math.asin(Math.max(-1, Math.min(1, (from - mid) / half))) : 0;
  const tick = (now) => { if (me !== tween) return; const t = Math.max(0, now - t0) / 1000; vals[j] = l ? mid + half * Math.sin(a0 + t * 1.5) : from + t * (joints[j].type === 'turn' ? 120 : 20); settle(); atOnce(); requestAnimationFrame(tick); }; requestAnimationFrame(tick); paintMate();
}
// The joint that is up for moving. Its parts take a warm tint.
function mate(j) { if (j !== acts && playing >= 0) halt(); acts = j; carried = new Set(); if (j >= 0) parts.forEach((_, i) => { if (chain(i).includes(j)) carried.add(i); }); paintMate(); redraw(true); }
function mateFor(i) { handled = i; if (massing) return; const c = i >= 0 ? chain(i) : []; mate(c.includes(acts) ? acts : c[0] ?? -1); }
let chips = '';
function paintMate() {
  paintTools(); if (!$('p-motion').hidden) for (const { j, range, out } of sliders) { if (document.activeElement !== range || !range.matches(':active')) slide(range, vals[j]); out.textContent = nice(j, vals[j]); }
  if (acts < 0) return; const J = joints[acts], l = J.limit, list = handled >= 0 ? chain(handled) : [acts], c = list.includes(acts) ? list : [acts], key = c.join() + '|' + acts;
  if (key !== chips) { chips = key; $('m-chain').hidden = c.length < 2; $('m-chain').replaceChildren(...c.map((j) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = jointName(j); b.setAttribute('aria-pressed', j === acts); b.onclick = () => mate(j); return b; })); }
  $('m-title').textContent = jointName(acts); const where = J.name.split('.').slice(0, -1).map(plain).join(' / '); $('m-where').textContent = [where, `${carried.size} ${carried.size === 1 ? 'part moves' : 'parts move'}`].filter(Boolean).join('. ');
  const lo = l ? l[0] : J.type === 'turn' ? -180 : J.at - 200, hi = l ? l[1] : J.type === 'turn' ? 180 : J.at + 200, r = $('m-val'); r.min = lo; r.max = hi; r.step = (hi - lo) / 1000; if (!r.matches(':active')) slide(r, l || J.type !== 'turn' ? vals[acts] : ((((vals[acts] + 180) % 360) + 360) % 360) - 180);
  if (document.activeElement !== $('m-num')) $('m-num').value = nice(acts, vals[acts]); $('m-range').textContent = l ? `${nice(acts, l[0])} to ${nice(acts, l[1])}` : 'No end stops'; $('m-play').textContent = playing === acts ? 'Stop' : 'Play'; $('m-play').setAttribute('aria-pressed', playing === acts);
}
// Finds the value that brings a grabbed point nearest to the pointer. "at" is that point in the drawn position, on joint g.
function pull(d, g, at, x, y, v) {
  const V = [...vals], see = (u) => { V[d] = u; return toScreen(move(placeOf(g, V), at)); };
  const l = joints[d].limit, off = (u) => { const p = see(u); return Math.hypot(p[0] - x, p[1] - y); }, dig = (v) => { for (let n = 0; n < 8; n++) { const a = see(v), b = see(v + 0.05), e = [(b[0] - a[0]) / 0.05, (b[1] - a[1]) / 0.05], q = e[0] ** 2 + e[1] ** 2; if (q < 1e-3) break; const most = joints[d].type === 'turn' ? 25 : 1e9, dv = Math.max(-most, Math.min(most, ((x - a[0]) * e[0] + (y - a[1]) * e[1]) / (q + 1e-3))); v = clampTo(d, v + dv); if (Math.abs(dv) < 1e-3) break; } return v; };
  v = dig(v); if (!l) return v; const far = off(v); if (far < 14) return v;
  // Stuck short of the pointer, as at the turning point of a linkage. Look along the whole travel for a clearly better place.
  let best = v, least = far; for (let k = 0; k <= 24; k++) { const u = l[0] + ((l[1] - l[0]) * k) / 24, o = off(u); if (o < least) { least = o; best = u; } } if (least > far * 0.7) return v; return dig(best);
}
// The handle on the model: an arc for a turn or a line for a slide, with a knob to drag.
const NSVG = 'http://www.w3.org/2000/svg', grip = {}; let knob = null;
for (const [n, t] of [['ring', 'path'], ['halo', 'path'], ['track', 'path'], ['run', 'path'], ['spoke', 'path'], ['dot', 'circle']]) { grip[n] = document.createElementNS(NSVG, t); grip[n].setAttribute('class', 'g-' + n); $('grip').append(grip[n]); } grip.dot.setAttribute('r', touchy ? 17 : 11);
function drawGrip() {
  const on = acts >= 0 && !measuring && !massing; $('grip').style.display = on ? '' : 'none'; $('g-tag').hidden = !on; knob = null; if (!on) return;
  const J = joints[acts], up = placeOf(J.parent, vals), now = vals[acts] - J.at, l = J.limit, a = J.axis, line = (list) => 'M' + list.map((p) => toScreen(p).map((v) => v.toFixed(1)).join(' ')).join('L');
  let lo, hi, spot, spine;
  if (J.type === 'turn') {
    if (!J.arm) { const c = [0, 0, 0]; let n = 0; parts.forEach((p) => { if (p.j === acts) { n++; for (let k = 0; k < 3; k++) c[k] += p.corners0.reduce((s, q) => s + q[k], 0) / 8; } }); let v = c.map((x, k) => x / (n || 1) - J.point[k]); v = add(v, a, -dot(v, a)); J.far = Math.hypot(...v); if (J.far < 2) v = cross(a, Math.abs(a[0]) < 0.8 ? [1, 0, 0] : [0, 1, 0]); J.arm = unit(v); }
    const wide = l ? ((l[1] - l[0]) * Math.PI) / 180 : 6, r = Math.max(76, Math.min(230, 100 / Math.max(wide, 0.01)), Math.min(150, (J.far * 1.2) / cam.s)) * cam.s, side = cross(a, J.arm); spot = (d) => { const t = (d * Math.PI) / 180; return move(up, add(add(J.point, J.arm, r * Math.cos(t)), side, r * Math.sin(t))); };
    lo = l ? l[0] - J.at : now - 180; hi = l ? l[1] - J.at : now + 180; if (hi - lo > 360) hi = lo + 360; spine = move(up, J.point);
  } else { const reach = 130 * cam.s; spot = (d) => move(up, add(J.point, a, d)); lo = l ? l[0] - J.at : now - reach; hi = l ? l[1] - J.at : now + reach; }
  const steps = J.type === 'turn' ? Math.max(2, Math.ceil((hi - lo) / 4)) : 1, arc = (x, y, n) => Array.from({ length: n + 1 }, (_, i) => spot(x + ((y - x) * i) / n)), track = line(arc(lo, hi, steps)), zero = Math.max(lo, Math.min(hi, l ? lo : 0));
  grip.ring.setAttribute('d', J.type === 'turn' ? line(arc(0, 360, 72)) : ''); grip.halo.setAttribute('d', track); grip.track.setAttribute('d', track); grip.run.setAttribute('d', l ? line(arc(zero, now, Math.max(1, J.type === 'turn' ? Math.ceil(Math.abs(now - zero) / 4) : 1))) : ''); grip.spoke.setAttribute('d', spine ? line([spine, spot(now)]) : '');
  const at = toScreen(spot(now)); grip.dot.setAttribute('cx', at[0]); grip.dot.setAttribute('cy', at[1]); const t = $('g-tag'); t.textContent = `${jointName(acts)} ${nice(acts, vals[acts])}`; t.style.left = Math.max(60, Math.min(W - 60, at[0])) + 'px'; t.style.top = Math.max(40, at[1]) + 'px';
  knob = unmove(placeOf(acts, vals), spot(now));
}
grip.dot.addEventListener('pointerdown', (e) => { if (e.button || !knob) return; e.stopPropagation(); e.preventDefault(); grip.dot.setPointerCapture(e.pointerId); if (e.pointerType === 'touch') document.body.classList.add('busy'); halt(); remember(); flight++; const at = toScreen(move(placeOf(acts, vals), knob)); drag = null; grip.held = { d: acts, at: knob, dx: at[0] - e.clientX, dy: at[1] - e.clientY }; });
grip.dot.addEventListener('pointermove', (e) => { const h = grip.held; if (h) set(h.d, pull(h.d, h.d, h.at, e.clientX + h.dx, e.clientY + h.dy, vals[h.d])); });
for (const t of ['pointerup', 'pointercancel']) grip.dot.addEventListener(t, () => { grip.held = null; document.body.classList.remove('busy'); });

// ---------------------------------------------------------------- states
const mineKey = () => 'states.' + mark32(info.source || info.title);
const goal = (values) => joints.map((J, j) => { const v = values.find(([k]) => k === j); return J.follow === undefined && !J.fixed ? (v ? v[1] : J.at) : 0; });
function listStates() {
  const drivers = joints.map((_, j) => j).filter((j) => joints[j].follow === undefined && !joints[j].fixed), name = new Map(drivers.map((j) => [joints[j].name, j]));
  states = [...(joints.length ? [{ name: 'As drawn', values: [] }] : []), ...(info.poses || []).map((p) => ({ name: speak(p.name), scene: p.name, values: p.values }))];
  if (joints.length && states.length === 1) for (const j of drivers) for (const v of joints[j].limit || []) if (Math.abs(v - joints[j].at) > 1e-6) states.push({ name: `${jointName(j)} ${nice(j, v)}`, values: [[j, v]] });
  for (const s of ownViews()) states.push({ name: s.name, mine: true, scene: s.scene, cam: s.cam, hidden: s.hidden, cut: s.cut, values: Object.entries(s.values).filter(([n]) => name.has(n)).map(([n, v]) => [name.get(n), v]) });
}
// If a state would carry the design out of a view that holds all of it, the camera backs off with it, and comes back when there is room again.
let backed = null; const sameView = (a, b) => Math.abs(a.s / b.s - 1) < 1e-6 && a.at.every((v, i) => Math.abs(v - b.at[i]) < 1e-3) && a.q.every((v, i) => Math.abs(v - b.q[i]) < 1e-6);
function follow(V, was = shown()) {
  const list = shown(), at = joints.map((_, j) => placeOf(j, V)), then = (i) => (parts[i].j === undefined ? parts[i].corners : parts[i].corners0.map((c) => move(at[parts[i].j], c)));
  const all = (of, from = list) => from.every((i) => of(i).every((c) => { const [x, y] = toScreen(add(c, parts[i].push, explode)); return x > room() - 4 && x < W + 4 && y > 50 && y < H - 50; })), now = { ...cam };
  if (backed && sameView(cam, backed.to)) { Object.assign(cam, backed.from); const fine = all(then); Object.assign(cam, now); if (fine) { fly(backed.from, 650); backed = null; return; } } else backed = null;
  if (all(then) || !(backed || all((i) => parts[i].corners, was))) return;
  const keep = list.map((i) => parts[i].corners); list.forEach((i) => { parts[i].corners = then(i); }); const to = { q: cam.q, ...fitTo(list) }; list.forEach((i, n) => { parts[i].corners = keep[n]; });
  backed = { from: backed ? backed.from : now, to }; fly(to, 650);
}
function goState(n) {
  if (!states.length) return; doing('position'); n = ((n % states.length) + states.length) % states.length; heavy1(`position ${states[n].name}`); watchMove(); jumping = jumpy(); remember(); if ((fuel.length || feed) && !(loads() && n === fuelPose())) { fuel = []; shot = feed = null; load = ''; paintBalls(); } const S = states[n], was = shown(); stateAt = n; byHand = false; const to = goal(S.values); scene = S.scene || ''; for (const i of [...guests]) if (!idle(i)) guests.delete(i); for (const i of [...picked]) if (away(i)) picked.delete(i); if (parts.some((p) => p.only)) changed();
  if (S.cam) { backed = null; fly(S.cam, 650); if (S.hidden) { const gone = new Set(S.hidden); hidden.clear(); parts.forEach((p, i) => { if (gone.has(p.name)) hidden.add(i); }); changed(); } if (S.cut) { cut.used = true; setCut(true, S.cut.n, S.cut.d, S.cut.at); } else if (cut.on) setCut(false); } else follow(to, was);
  glide(to); jumping = false; paintStates();
}
// Free takes the joints back to where they were last left by hand, and brings up a slider for each.
function goFree() { if (byHand && !$('p-motion').hidden) return closeCards(); if (phone()) sheet(''); if (!byHand && free) { remember(); byHand = true; watchMove(); jumping = jumpy(); follow(free); glide(free); jumping = false; } byHand = true; if ($('p-motion').hidden) card('p-motion', 'b-motion'); paintStates(); paintMate(); hint('Drag any moving part, or use the sliders'); }
let free = null, strip = '';
function paintStates() {
  tellOuter();
  if (byHand) free = [...vals]; const key = JSON.stringify([byHand, stateAt, load, states.map((s) => s.name)]); if (key === strip) return; strip = key; $('d-name').textContent = byHand ? 'Free move' : states[stateAt]?.name || 'Views';
  const chip = (text, on, f, cls) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = text; b.className = cls || ''; b.setAttribute('aria-pressed', on); b.onclick = f; return b; }, list = [];
  if (joints.length) list.push(chip('Free move', byHand, goFree));
  states.forEach((s, n) => { const on = !byHand && n === stateAt, b = chip(s.name, on, () => goState(n)); if (!s.mine) return list.push(b); const d = document.createElement('span'), x = chip('×', false, () => { dropView(s.name); if (stateAt >= n) stateAt = Math.max(0, stateAt - 1); listStates(); paintStates(); }, 'x'); x.removeAttribute('aria-pressed'); x.setAttribute('aria-label', `Remove ${s.name}`); x.title = `Remove ${s.name}`; d.append(b, x); list.push(d); });
  if (loads()) { const n = (info.fuel.name || 'Balls'); list.push(chip(`Load ${n.toLowerCase()}`, load === 'full', () => { if (phone()) sheet(''); fillFuel(); }, 'fuel')); if (info.fuel.path) list.push(chip('Shoot', load === 'shot', () => { if (phone()) sheet(''); shootFuel(); }, 'fuel')); }
  $('st-list').replaceChildren(...list); $('st-list').querySelector('[aria-pressed=true]')?.scrollIntoView({ block: 'nearest', inline: 'nearest' });
}
// A saved view keeps the joints, the camera, the cut and what is hidden.
function saveState() {
  const own = ownViews(), said = $('st-new').value.trim() || `View ${own.length + 1}`, values = {}; joints.forEach((J, j) => { if (J.follow === undefined && !J.fixed) values[J.name] = +vals[j].toFixed(4); });
  const done = keepView({ name: said, values, scene, cam: { q: [...cam.q], at: [...cam.at], s: cam.s }, hidden: names(hidden), cut: cut.on ? { n: cut.n, d: cut.d, at: cut.at } : null }); $('st-new').value = ''; listStates(); stateAt = states.findIndex((s) => s.mine && s.name === said); byHand = false; closeCards(); paintStates(); done.then((t) => hint(t));
}
const sliders = [];
function listJoints() {
  let head = null; const out = []; sliders.length = 0;
  joints.forEach((J, j) => {
    if (J.follow !== undefined || J.fixed) return; const where = J.name.split('.').slice(0, -1).map(plain).join(' / '); if (where !== head) { head = where; if (where) { const h = document.createElement('h3'); h.textContent = where; out.push(h); } }
    const d = document.createElement('div'), b = document.createElement('button'), o = document.createElement('output'), g = document.createElement('input'), l = J.limit; d.className = 'jt'; b.type = 'button'; b.textContent = jointName(j); b.onclick = () => { picked.clear(); handled = -1; mate(j); changed(); };
    g.type = 'range'; g.min = l ? l[0] : J.type === 'turn' ? -180 : J.at - 200; g.max = l ? l[1] : J.type === 'turn' ? 180 : J.at + 200; g.step = (g.max - g.min) / 1000; g.setAttribute('aria-label', jointName(j)); g.onpointerdown = () => { halt(); remember(); mate(j); }; g.oninput = () => { halt(); set(j, +g.value); };
    d.append(b, o, g); out.push(d); sliders.push({ j, range: g, out: o });
  }); $('jt-list').replaceChildren(...out);
}

// ---------------------------------------------------------------- the parts list
let root; const openRows = new Set();
function grow() {
  root = { key: '', kids: new Map(), list: [] };
  parts.forEach((p, i) => {
    let n = root; n.list.push(i);
    p.path.forEach((w, d) => {
      const base = w.replace(/\[\d+\]$/, ''), steps = base === w ? [w] : [base, w];
      for (const s of steps) { const key = n.key + (n.key ? '.' : '') + s; if (!n.kids.has(s)) n.kids.set(s, { key, name: s, kids: new Map(), list: [], depth: d }); n = n.kids.get(s); n.list.push(i); }
    });
  });
  const tidy = (n) => { for (const [k, c] of n.kids) { tidy(c); if (c.kids.size === 1 && c.list.length === 1) { const only = [...c.kids.values()][0]; if (/\[\d+\]$/.test(only.name)) c.kids = only.kids; } if (!c.kids.size) c.part = c.list[0]; n.kids.set(k, c); } }; tidy(root);
}
const rows = [], when = (i) => `Shown in ${[...new Set(parts[i].only)].map(speak).join(', ')}`;
function row(n, depth) {
  const el = document.createElement('div'); el.className = 'node'; el.setAttribute('role', 'treeitem'); el.style.paddingLeft = depth * 14 + 'px';
  const tw = document.createElement('button'); tw.type = 'button'; tw.className = 'tw';
  if (n.kids.size) { const open = openRows.has(n.key); tw.innerHTML = icon('chev'); tw.setAttribute('aria-label', open ? 'Close' : 'Open'); el.setAttribute('aria-expanded', open); tw.onclick = (e) => { e.stopPropagation(); open ? openRows.delete(n.key) : openRows.add(n.key); fillTree(); }; } else { tw.style.visibility = 'hidden'; }
  const sw = document.createElement('span'); sw.className = 'sw'; sw.style.background = parts[n.list[0]].color; if (n.kids.size) sw.style.display = 'none';
  const nm = document.createElement('span'); nm.className = 'nm'; const m = /\[(\d+)\]$/.exec(n.name); nm.textContent = info.names?.[n.key] || (n.kids.size || !m ? plain(n.name.replace(/\[\d+\]$/, '')) + (m ? ` ${+m[1] + 1}` : '') : label(n.list[0]));
  const c = document.createElement('span'); c.className = 'n'; if (n.list.length > 1) c.textContent = n.list.length;
  const eye = document.createElement('button'); eye.type = 'button'; eye.className = 'eye';
  eye.onclick = (e) => { e.stopPropagation(); n.list.some((i) => !hidden.has(i) && !away(i)) ? hide(n.list) : show(n.list); };
  el.append(tw, sw, nm, c); if (n.kids.size) { const b = document.createElement('button'); b.type = 'button'; b.className = real(n) ? 'only asm' : 'only'; b.textContent = 'Open'; b.setAttribute('aria-label', `Open ${nm.textContent} by itself`); b.onclick = (e) => { e.stopPropagation(); openOnly(n); }; el.append(b); } el.append(eye);
  el.onclick = () => { const all = n.list.every((i) => picked.has(i)); for (const i of n.list) all ? picked.delete(i) : picked.add(i); mateFor(all ? [...picked].at(-1) ?? -1 : n.list[0]); changed(); };
  el.ondblclick = (e) => { if (!e.target.closest('button')) openOnly(n); }; el.title = n.list.every((i) => parts[i].only) ? when(n.list[0]) : n.kids.size ? 'Double-click to open only this' : '';
  el.oncontextmenu = (e) => { e.preventDefault(); if (!n.list.every((i) => picked.has(i))) { picked.clear(); n.list.forEach((i) => picked.add(i)); changed(); } menu(e.clientX, e.clientY, null); };
  el.onpointerenter = (e) => { if (e.pointerType !== 'touch') rowOver = n; }; el.onpointerleave = () => { rowOver = null; };
  rows.push({ el, n, eye }); return el;
}
// The assemblies of a design: every branch that holds more than copies of one part, two levels deep. A design that is built as one
// long list can have its parts sorted into assemblies by export.mjs, which writes the branch as g and its title in names.
const pathOf = (p) => (p.g ? [...p.g.split('.'), p.name.split('.').pop()] : p.name.split('.')), wayTo = (p) => p.path.map((w, d) => info.names?.[p.path.slice(0, d + 1).join('.')] || plain(w));
const slug = (key) => key.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, ''), real = (n) => n.kids.size > 0 && (!!info.names?.[n.key] || (n.list.length > 1 && [...n.kids.values()].some((c) => !/\[\d+\]$/.test(c.name))));
function branches(n = root, deep = 9) { const out = []; for (const c of n.kids.values()) if (real(c)) { out.push(c); if (deep > 1) out.push(...branches(c, deep - 1)); } return out; }
const linked = () => { const h = slug(decodeURIComponent(location.hash.slice(1))); return h && branches().find((n) => slug(n.key) === h); };
addEventListener('hashchange', () => { if (!ready) return; const n = linked(); if (n) openOnly(n); else if (alone && !location.hash.slice(1)) leave(); });
// A page that shows this one inside it hears which part is picked, which assembly is open and the position, and can ask for an assembly.
let outer = null, outerSaid = '', outerDue = 0, askedFor = null;
function tellOuter() {
  if (!outer) return; clearTimeout(outerDue); outerDue = setTimeout(() => {
    if (!ready) return; const last = [...picked].at(-1), now = { part: last === undefined ? '' : parts[last].name, name: last === undefined ? '' : label(last), more: Math.max(0, picked.size - 1), at: alone && only ? slug(only) : '', pose: byHand || !joints.length ? '' : states[stateAt]?.name || '' }, text = JSON.stringify(now);
    if (text === outerSaid) return; outerSaid = text; try { Promise.resolve(outer.emit?.(now)).catch(() => {}); } catch { /* nobody listens */ }
  }, 150);
}
function openWanted() {
  if (!ready || askedFor === null) return; const h = slug(askedFor); askedFor = null; if (!h) { if (alone) leave(); return; }
  if (alone && only && slug(only) === h) return; const n = branches().find((b) => slug(b.key) === h); if (n) openOnly(n);
}
const heed = (v) => {
  if (typeof v?.focus === 'string') { askedFor = v.focus.replace(/^#/, '').slice(0, 200); openWanted(); }
  if (typeof v?.pose === 'string' || typeof v?.pick === 'string') { sought = v; showWanted(); }
};
let sought = null; function showWanted() {
  if (!ready || !sought) return; const { pose, pick } = sought; sought = null; const n = typeof pose === 'string' ? states.findIndex((s) => s.name.toLowerCase() === pose.toLowerCase()) : -1; if (n >= 0) goState(n);
  if (typeof pick === 'string') { const w = pick ? who1(pick) : []; if (!pick || w.length) { picked.clear(); w.forEach((i) => picked.add(i)); mateFor(w.length === 1 ? w[0] : -1); changed(); if (w.length) { const to = fitTo(w); fly({ ...to, s: Math.max(to.s * 2.5, 1e-3) }); } } }
}
// In a frame of its owner's own page there is no "embed", so the two pages write to each other. Only words marked "cadviewer" count, and
// nothing about the design is said before that page has answered.
const post = (v, to) => { try { parent.postMessage(v, to); } catch { /* it is gone */ } };
if (FILES && parent !== globalThis) {
  let to = ''; addEventListener('message', (e) => { if (e.source !== parent || !['hello', 'show'].includes(e.data?.cadviewer)) return; to = e.origin && e.origin !== 'null' ? e.origin : '*'; if (!outer) { outer = { emit: (now) => post({ cadviewer: 'now', ...now }, to) }; outerSaid = ''; } if (e.data.cadviewer === 'hello') outerSaid = ''; heed(e.data); tellOuter(); });
  post({ cadviewer: 'ready' }, '*');
}
async function beside(e) { if (!e) return; outer = e; try { e.onInput?.(heed); heed(await e.input?.()); } catch { /* not inside another page */ } tellOuter(); }
// Where the list is, with a way back to each level above.
function trail(n) {
  const el = document.createElement('div'); el.className = 'trail'; const steps = [root]; for (let at = root; at !== n;) { at = [...at.kids.values()].find((c) => c.key === n.key || n.key.startsWith(c.key + '.') || n.key.startsWith(c.key + '[')); steps.push(at); }
  steps.forEach((s, i) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = s === root ? 'All parts' : nodeName(s); if (s === n) b.setAttribute('aria-current', 'true'); b.onclick = () => openOnly(s); if (i) el.append('/'); el.append(b); }); return el;
}
function fillTree() {
  const words = $('search').value.toLowerCase().split(/\s+/).filter(Boolean), out = document.createDocumentFragment(); rows.length = 0; let count = 0;
  if (words.length) { for (let i = 0; i < parts.length && count < 300; i++) { const p = parts[i], t = (p.name.replace(/_/g, ' ') + ' ' + p.name + ' ' + p.title).toLowerCase(); if (words.every((w) => t.includes(w))) { count++; out.append(row({ key: p.name, name: p.path[p.path.length - 1], kids: new Map(), list: [i] }, 0)); } } if (!count) { const d = document.createElement('p'); d.style.padding = '0 12px'; d.textContent = 'No part has that name.'; out.append(d); } }
  else { const walk = (n, d) => { for (const c of n.kids.values()) { out.append(row(c, d)); if (c.kids.size && openRows.has(c.key)) walk(c, d + 1); } }; const top = branch(only); if (top !== root) out.append(trail(top)); walk(top, 0); }
  rowOver = null; $('tree').replaceChildren(out); paintTree();
}
function paintTree() {
  const tagged = new Set(notes.filter((n) => !n.done).map((n) => n.part));
  for (const { el, n, eye } of rows) { const off = n.list.every((i) => !seen(i)), hid = n.list.every((i) => hidden.has(i) || away(i)); el.classList.toggle('off', off); el.classList.toggle('hid', hid); el.classList.toggle('sel', n.list.every((i) => picked.has(i))); el.classList.toggle('noted', n.list.some((i) => tagged.has(parts[i].name))); if (eye.dataset.s !== String(hid)) { eye.dataset.s = hid; eye.innerHTML = icon(hid ? 'eyeoff' : 'eye'); eye.title = hid ? 'Show' : 'Hide'; eye.setAttribute('aria-label', `${eye.title} ${eye.parentNode.querySelector('.nm').textContent}`); } }
  const all = parts.reduce((s, p) => s + !(p.only || p.side === 'was'), 0), v = parts.reduce((s, p, i) => s + (!(p.only || p.side === 'was') && seen(i)), 0); $('count').textContent = diff || v === all ? `${diff ? all : v} parts` : `${v} of ${all} shown`;
}

// ---------------------------------------------------------------- section and explode
let cutSpan = [0, 1], cutSheet = null;
// "at" is where the arrow stands. The sheet is the outline of the cut, a rectangle around the whole design.
function setCut(on, n, d, at) {
  cut.on = on; if (on && (($('p-balls').hidden && !sideCard()) || phone())) closeCards();
  if (on) {
    if (n) {
      cut.n = n; const v = [], u = unit(cross(n, views.axes.slice().sort((a, b) => Math.abs(dot(a, n)) - Math.abs(dot(b, n)))[0])), w = cross(n, u), span = [n, u, w].map(() => [1e9, -1e9]);
      for (const p of parts) for (const c of p.corners) [n, u, w].forEach((a, k) => { const x = dot(c, a); if (x < span[k][0]) span[k][0] = x; if (x > span[k][1]) span[k][1] = x; });
      cutSpan = span[0]; cut.d = d ?? (cutSpan[0] + cutSpan[1]) / 2; const pad = 0.03 * Math.max(span[1][1] - span[1][0], span[2][1] - span[2][0]); cutSheet = [[0, 0], [1, 0], [1, 1], [0, 1]].map(([a, b]) => add(u.map((x) => x * (span[1][a] + (a ? pad : -pad))), w, span[2][b] + (b ? pad : -pad)));
      cut.at = at || add(u.map((x) => (x * (span[1][0] + span[1][1])) / 2), w, (span[2][0] + span[2][1]) / 2);
    }
    paintCut(true);
  }
  paintTools(); redraw(); clashSoon();
}
function paintCut(again) { if (!again && ready) clashSoon(); slide($('s-cut'), (1000 * (cut.d - cutSpan[0])) / (cutSpan[1] - cutSpan[0] || 1)); if (!opened.has('section')) paintTools(); $('s-out').textContent = long(Math.max(0, cutSpan[1] - cut.d)) + ' cut away'; for (const b of $('axes').children) b.classList.toggle('on', Math.abs(cut.n[b.dataset.axis]) > 0.999); }
// With a part picked, the cut starts on the face that was clicked. With nothing picked it starts through the middle.
function cutHere(face) {
  const i = [...picked].at(-1); if (!face && picked.size) { const F = i !== undefined && clicked && clicked.i === i ? parts[i].m : null; if (F) face = { at: move(F, clicked.at), n: unit(swing(F, clicked.n)), round: clicked.round }; else { const m = [0, 1, 2].map((k) => parts[i].corners.reduce((s, c) => s + c[k], 0) / 8), t = qrows(cam.q)[2], n = views.axes.slice().sort((a, b) => dot(b, t) - dot(a, t))[0]; face = { at: m, n }; } }
  if (!face) return toggleCut(); const n = face.round ? views.axes.slice().sort((a, b) => dot(b, face.n) - dot(a, face.n))[0] : face.n; picked.clear();   // a round face is cut square to the design
  mate(-1); cut.used = true; setCut(true, n, dot(face.at, n) - 0.02, face.at); openTool('section'); changed(); hint('Drag the arrow to move the cut through');
}
function toggleCut() { if (cut.on) return setCut(false); if (picked.size) return cutHere(); setCut(true, cut.used ? cut.n : views.right3, cut.used ? cut.d : undefined, cut.used ? cut.at : null); cut.used = true; openTool('section'); }
const knife = {}; for (const [n, t] of [['sheet', 'polygon'], ['halo', 'path'], ['arrow', 'path'], ['grab', 'path']]) { knife[n] = document.createElementNS('http://www.w3.org/2000/svg', t); knife[n].setAttribute('class', 'k-' + n); $('knife').append(knife[n]); }
function drawKnife() {
  const live = cut.on && opened.has('section'); $('knife').style.display = live ? '' : 'none'; if (!live || !cutSheet) return; const n = cut.n, foot = add(cut.at, n, cut.d - dot(cut.at, n)), a = toScreen(foot), b = toScreen(add(foot, n, 100 * cam.s)), v = [b[0] - a[0], b[1] - a[1]], l = Math.hypot(...v);
  // Seen end on, the arrow has no direction on the screen, so it points up and keeps a length that can be grabbed.
  const e = l > 6 ? v.map((x) => x / l) : [0, dot(n, qrows(cam.q)[2]) > 0 ? -1 : 1], long = Math.max(46, l * 0.95), at = (f, s) => `${(a[0] + e[0] * f - e[1] * s).toFixed(1)} ${(a[1] + e[1] * f + e[0] * s).toFixed(1)}`;
  knife.dir = e; knife.rate = Math.max(l / 100, 0.35) / cam.s; const shape = `M${at(0, -2.5)}L${at(long - 20, -2.5)}L${at(long - 20, -10)}L${at(long, 0)}L${at(long - 20, 10)}L${at(long - 20, 2.5)}L${at(0, 2.5)}Z`;
  knife.sheet.setAttribute('points', cutSheet.map((c) => toScreen(add(c, n, cut.d)).map((x) => x.toFixed(1)).join()).join(' ')); knife.halo.setAttribute('d', shape); knife.arrow.setAttribute('d', shape); knife.grab.setAttribute('d', `M${at(-8, 0)}L${at(long + 8, 0)}`);
}
knife.grab.addEventListener('pointerdown', (e) => { if (e.button) return; e.stopPropagation(); e.preventDefault(); knife.grab.setPointerCapture(e.pointerId); if (e.pointerType === 'touch') document.body.classList.add('busy'); flight++; knife.held = { x: e.clientX, y: e.clientY, d: cut.d, e: knife.dir, r: knife.rate }; });
knife.grab.addEventListener('pointermove', (e) => { const h = knife.held; if (!h) return; cut.d = Math.max(cutSpan[0], Math.min(cutSpan[1], h.d + ((e.clientX - h.x) * h.e[0] + (e.clientY - h.y) * h.e[1]) / h.r)); paintCut(); lively = true; redraw(); });
for (const t of ['pointerup', 'pointercancel']) knife.grab.addEventListener(t, () => { knife.held = null; document.body.classList.remove('busy'); });
// ---------------------------------------------------------------- measure
// What can be measured is a face, an edge or a corner. Each is kept with its part, so the numbers follow when the part moves.
let things = [], sense = null, facts = [], factOn = -1, factHeld = -1, recount = 0;
const spanOf = (p) => { const k = kinds[p.kind]; return Math.max(0.012, 2 * k.s); };
const inPart = (k, v) => [k.lo[0] + k.pos[v * 4] * k.s, k.lo[1] + k.pos[v * 4 + 1] * k.s, k.lo[2] + k.pos[v * 4 + 2] * k.s];
const awayFrom = (p, c, a) => { const d = add(p, c, -1); return add(d, a, -dot(d, a)); };   // from a line to a point, square to the line
const rowPoints = (k, r) => { const out = []; for (let i = r.at; i < r.end; i++) out.push(inPart(k, k.line[i])); return out; };
function circleOf(k, r, P, near) {
  const T = near * 1.5, fits = (c, a, rad) => P.every((p) => { const d = add(p, c, -1); return Math.abs(dot(d, a)) < T && Math.abs(Math.hypot(...awayFrom(p, c, a)) - rad) < T; });
  for (const f of [r.a, r.b]) {
    const S = k.round?.get(f), t = k.type1?.[f]; if (!S || t === 4) continue; const h = P.reduce((s, p) => s + dot(add(p, S.point, -1), S.axis), 0) / P.length, c = add(S.point, S.axis, h), rad = t === 2 ? S.r : P.reduce((s, p) => s + Math.hypot(...awayFrom(p, c, S.axis)), 0) / P.length;
    if (rad > T && fits(c, S.axis, rad)) return { c, a: S.axis, r: rad };
  }
  if (P.length < 5) return null; const A = P[0], B = P[Math.floor(P.length / 3)], C = P[Math.floor((2 * P.length) / 3)], u = add(B, A, -1), v = add(C, A, -1), n = cross(u, v), q = dot(n, n); if (q < 1e-9) return null;
  const c = add(add(A, cross(n, u), dot(v, v) / (2 * q)), cross(v, n), dot(u, u) / (2 * q)), a = unit(n), rad = P.reduce((s, p) => s + Math.hypot(...add(p, c, -1)), 0) / P.length; return rad < 1e4 && fits(c, a, rad) ? { c, a, r: rad } : null;
}
// In the light copy an area or a length comes out a little small. It carries the figures that put this right.
const fullSize = (k, at, n, i) => (k.true ? (k.true[at + i] | (k.true[at + n + i] << 8) | (k.true[at + 2 * n + i] << 16)) / 4e6 : 1);
function edgeThing(i, n) {
  const k = kinds[parts[i].kind], near = spanOf(parts[i]), r = k.rows[n], P = rowPoints(k, r), A = P[0], Z = P.at(-1), way = add(Z, A, -1), l = Math.hypot(...way), e = { i, type: 'edge', rows: [P], id: `${i} e${n}` };
  if (l > 1e-6 && P.every((p) => Math.hypot(...awayFrom(p, A, unit(way))) < near)) return { ...e, line: { at: A, a: unit(way) }, length: l };
  const c = circleOf(k, r, P, near); let length = P.reduce((s, p, j) => (j ? s + Math.hypot(...add(p, P[j - 1], -1)) : 0), 0);
  if (c) {
    // A rim that the file holds as two or more arcs is still one circle.
    const meet = (p, q) => Math.hypot(...add(p, q, -1)) < near * 2, ids = [n]; let a = A, z = Z;
    for (let more = true; more && !meet(a, z);) { more = false; for (let m = 0; m < k.rows.length; m++) { if (ids.includes(m)) continue; const R = k.rows[m], h = inPart(k, k.line[R.at]), t = inPart(k, k.line[R.end - 1]); if (!meet(h, z) && !meet(t, z)) continue; const Q = rowPoints(k, R), d = circleOf(k, R, Q, near); if (!d || Math.abs(d.r - c.r) > near * 2 || !meet(d.c, c.c)) continue; ids.push(m); e.rows.push(Q); z = meet(h, z) ? t : h; more = true; break; } }
    const full = meet(a, z), all = full ? e : { ...e, rows: [P] }; if (!full) length = P.reduce((s, p, j) => { if (!j) return 0; const w = Math.hypot(...add(p, P[j - 1], -1)); return s + 2 * c.r * Math.asin(Math.min(1, w / 2 / c.r)); }, 0);
    return { ...all, id: `${i} e${full ? Math.min(...ids) : n}`, circle: c, full, length: full ? 2 * Math.PI * c.r : length };
  }
  return { ...e, length: length * fullSize(k, 3 * k.f, k.e, n), rough: true };
}
function faceThing(i, f) {
  const k = kinds[parts[i].kind], t = k.type1[f], S = k.round.get(f), I = k.idx, tris = []; let area = 0, sum = [0, 0, 0]; const seen = new Set(), turns = [];
  for (let j = k.first[f] * 3; j < k.first[f + 1] * 3; j += 3) {
    const T = [inPart(k, I[j]), inPart(k, I[j + 1]), inPart(k, I[j + 2])], n = cross(add(T[1], T[0], -1), add(T[2], T[0], -1)), l = Math.hypot(...n); tris.push(T); if (l < 1e-9) continue; let a = l / 2; sum = add(sum, n);
    if (t === 2) { const flat = Math.abs(dot(add(T[0], S.point, -1), n)) / l / S.r, h = Math.acos(Math.min(1, flat)); if (h > 1e-6) a *= h / Math.sin(h); for (const p of T) { const d = awayFrom(p, S.point, S.axis); turns.push(d); } } area += a;
  }
  const e = { i, type: 'face', f, id: `${i} f${f}`, tris, area: area * fullSize(k, 0, k.f, f), rough: t === 0 || t > 2, rows: k.rows.filter((r) => (r.a === f) !== (r.b === f)).map((r) => rowPoints(k, r)) };
  if (t === 1) e.plane = { at: tris[0][0], a: unit(sum) };
  if (t === 4) e.ball = { c: S.point, r: S.r };
  if (S && t !== 4) {
    let lo = 1e9, hi = -1e9; for (const T of tris) for (const p of T) { const h = dot(add(p, S.point, -1), S.axis); lo = Math.min(lo, h); hi = Math.max(hi, h); }
    e.axis = { at: add(S.point, S.axis, (lo + hi) / 2), a: S.axis }; if (t === 2) { e.tube = { ...e.axis, r: S.r }; const u = unit(cross(S.axis, Math.abs(S.axis[0]) < 0.8 ? [1, 0, 0] : [0, 1, 0])), w = cross(S.axis, u), bins = new Uint8Array(360); for (const T of tris) { const g = T.map((p) => { const d = awayFrom(p, S.point, S.axis); return Math.atan2(dot(d, w), dot(d, u)); }), base = g[0], off = g.map((x) => { let y = x - base; while (y > Math.PI) y -= 2 * Math.PI; while (y < -Math.PI) y += 2 * Math.PI; return y; }), a = Math.floor(((base + Math.min(...off)) * 180) / Math.PI), b = Math.ceil(((base + Math.max(...off)) * 180) / Math.PI); for (let q = a; q < b; q++) bins[((q % 360) + 360) % 360] = 1; } e.full = bins.every(Boolean); }
  }
  return e;
}
const faceAt = (k, j) => { const t = j / 3; let a = 0, b = k.first.length - 1; while (b - a > 1) { const m = (a + b) >> 1; if (k.first[m] <= t) a = m; else b = m; } return a; };
// What a click at this place would take: a corner first, then an edge, then the face.
function probe(x, y) {
  if (!ready || x < 0 || y < 0 || x >= W || y >= H) return null; const REACH = touchy ? 11 : 7, t = qrows(cam.q)[2], found = [];
  const span = [x - REACH, y - REACH, 2 * REACH + 1, 2 * REACH + 1], front = idsIn(...span, 'faded'); if ([...front].some((i) => parts[i].alpha < 1)) for (const i of idsIn(...span, true)) front.add(i);   // what is behind a clear part can be measured too
  for (const i of [...front].slice(0, 8)) {
    const p = parts[i], k = kinds[p.kind], sh = p.push.map((v) => v * explode), [r, u] = qrows(cam.q), o = add(move(p.m, k.lo), sh), flat = (a) => [0, 3, 6].map((c) => (a[0] * p.m[c] + a[1] * p.m[c + 1] + a[2] * p.m[c + 2]) * (k.s / cam.s)), X = flat(r), Y = flat(u), d = add(o, cam.at, -1), x0 = W / 2 + dot(r, d) / cam.s, y0 = H / 2 - dot(u, d) / cam.s, P = k.pos, L = k.line;
    k.rows.forEach((R, n) => {
      let ax = 0, ay = 0, best = REACH, spot = null;
      for (let j = R.at; j < R.end; j++) { const v = L[j] * 4, bx = x0 + X[0] * P[v] + X[1] * P[v + 1] + X[2] * P[v + 2], by = y0 - Y[0] * P[v] - Y[1] * P[v + 1] - Y[2] * P[v + 2]; if (j > R.at) { const ex = bx - ax, ey = by - ay, q = Math.max(0, Math.min(1, ((x - ax) * ex + (y - ay) * ey) / (ex * ex + ey * ey || 1))), far = Math.hypot(ax + ex * q - x, ay + ey * q - y); if (far < best) { best = far; spot = [L[j - 1], L[j], q]; } } ax = bx; ay = by; }
      if (!spot) return; const at = add(move(p.m, inPart(k, spot[0])).map((v, c) => v * (1 - spot[2]) + move(p.m, inPart(k, spot[1]))[c] * spot[2]), sh); found.push({ far: best, i, at, take: () => edgeThing(i, n) });
      if (L[R.at] !== L[R.end - 1]) for (const v of [L[R.at], L[R.end - 1]]) { const w = add(move(p.m, inPart(k, v)), sh), s = toScreen(w), far = Math.hypot(s[0] - x, s[1] - y); if (far < REACH) found.push({ far: far - 3.5, i, at: w, v, take: () => ({ i, type: 'corner', id: `${i} p${inPart(k, v).map((c) => c.toFixed(2))}`, p: inPart(k, v), rows: [] }) }); }
    });
  }
  found.sort((a, b) => a.far - b.far); let tries = 0;
  for (const c of found) {                                         // the nearest one that is not behind something
    if (++tries > 6) break; if (cut.on && dot(c.at, cut.n) > cut.d + 1e-3) continue; const s = toScreen(c.at), own = dot(t, c.at); let open = false;
    for (const [dx, dy] of [[0, 0], [2, 1], [-2, -1], [-1, 2], [1, -2]]) { const j = partAt(s[0] + dx, s[1] + dy, true); if (j < 0) { open = true; break; } const h = hit(j, s[0] + dx, s[1] + dy); if (!h || dot(t, h.at) < own + 1.5 * cam.s + 0.02) { open = true; break; } } if (open) return c.take();
  }
  const i = partAt(x, y), h = i >= 0 ? hit(i, x, y) : null; return h ? faceThing(i, faceAt(kinds[parts[i].kind], h.j)) : null;
}

// ---- distances between two of them
const segPoint = (p, a, b) => { const d = add(b, a, -1), l = dot(d, d); return add(a, d, l ? Math.max(0, Math.min(1, dot(add(p, a, -1), d) / l)) : 0); };
function triPoint(p, a, b, c) {
  const ab = add(b, a, -1), ac = add(c, a, -1), ap = add(p, a, -1), d1 = dot(ab, ap), d2 = dot(ac, ap); if (d1 <= 0 && d2 <= 0) return a; const bp = add(p, b, -1), d3 = dot(ab, bp), d4 = dot(ac, bp); if (d3 >= 0 && d4 <= d3) return b;
  const vc = d1 * d4 - d3 * d2; if (vc <= 0 && d1 >= 0 && d3 <= 0) return add(a, ab, d1 / (d1 - d3 || 1)); const cp = add(p, c, -1), d5 = dot(ab, cp), d6 = dot(ac, cp); if (d6 >= 0 && d5 <= d6) return c;
  const vb = d5 * d2 - d1 * d6; if (vb <= 0 && d2 >= 0 && d6 <= 0) return add(a, ac, d2 / (d2 - d6 || 1)); const va = d3 * d6 - d5 * d4; if (va <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0) return add(b, add(c, b, -1), (d4 - d3) / (d4 - d3 + d5 - d6 || 1));
  const n = 1 / (va + vb + vc || 1); return add(add(a, ab, vb * n), ac, vc * n);
}
function segSeg(a, b, c, d) {
  const u = add(b, a, -1), v = add(d, c, -1), w = add(a, c, -1), A = dot(u, u), E = dot(v, v), f = dot(v, w), cl = (x) => Math.max(0, Math.min(1, x)); let s = 0, t = 0; if (A < 1e-12) t = E < 1e-12 ? 0 : cl(f / E); else { const g = dot(u, w); if (E < 1e-12) s = cl(-g / A); else { const B = dot(u, v), n = A * E - B * B; s = n > 1e-12 * A * E ? cl((B * f - g * E) / n) : 0; t = (B * s + f) / E; if (t < 0) { t = 0; s = cl(-g / A); } else if (t > 1) { t = 1; s = cl((B - g) / A); } } } return [add(a, u, s), add(c, v, t)];
}
const through = (a, b, T) => { const n = cross(add(T[1], T[0], -1), add(T[2], T[0], -1)), x = dot(add(a, T[0], -1), n), y = dot(add(b, T[0], -1), n); if (x * y > 0 || x === y) return null; const p = add(a, add(b, a, -1), x / (x - y)), q = triPoint(p, ...T); return Math.hypot(...add(p, q, -1)) < 1e-6 ? p : null; };
function near2(A, B) {                                           // the two nearest points of two points, pieces of line or triangles
  let best = null, least = Infinity; const say = (p, q) => { const d = add(p, q, -1), l = dot(d, d); if (l < least) { least = l; best = [p, q]; } }, sides = (X) => (X.length === 3 ? [[X[0], X[1]], [X[1], X[2]], [X[2], X[0]]] : X.length === 2 ? [X] : []);
  if (A.length === 3) for (const q of B) say(triPoint(q, ...A), q); if (B.length === 3) for (const p of A) say(p, triPoint(p, ...B)); const a = sides(A), b = sides(B);
  if (A.length === 1 && B.length === 1) say(A[0], B[0]); if (A.length === 1) for (const s of B.length < 3 ? b : []) say(A[0], segPoint(A[0], ...s)); if (B.length === 1) for (const s of A.length < 3 ? a : []) say(segPoint(B[0], ...s), B[0]); for (const s of a) for (const u of b) say(...segSeg(...s, ...u));
  if (B.length === 3) for (const s of a) { const p = through(...s, B); if (p) say(p, p); } if (A.length === 3) for (const s of b) { const p = through(...s, A); if (p) say(p, p); } return [least, best];
}
function bundle(list) {                                          // boxes in boxes, so that most pairs need no look
  const items = list.map((X) => { const lo = [0, 1, 2].map((c) => Math.min(...X.map((p) => p[c]))), hi = [0, 1, 2].map((c) => Math.max(...X.map((p) => p[c]))); return { X, lo, hi }; });
  const make = (l) => { if (l.length === 1) return l[0]; const lo = [0, 1, 2].map((c) => l.reduce((m, q) => Math.min(m, q.lo[c]), 1e9)), hi = [0, 1, 2].map((c) => l.reduce((m, q) => Math.max(m, q.hi[c]), -1e9)), w = hi.map((v, c) => v - lo[c]), c = w.indexOf(Math.max(...w)); l.sort((a, b) => a.lo[c] + a.hi[c] - b.lo[c] - b.hi[c]); const m = l.length >> 1; return { lo, hi, kids: [make(l.slice(0, m)), make(l.slice(m))], size: Math.max(...w) }; }; return make(items);
}
function nearest(A, B) {
  const gap = (a, b) => { let s = 0; for (let c = 0; c < 3; c++) { const d = Math.max(0, a.lo[c] - b.hi[c], b.lo[c] - a.hi[c]); s += d * d; } return s; }; let least = Infinity, best = null;
  const go = (a, b, g) => { if (g >= least) return; if (!a.kids && !b.kids) { const [d, pq] = near2(a.X, b.X); if (d < least) { least = d; best = pq; } return; } const next = a.kids && (!b.kids || a.size >= b.size) ? a.kids.map((k) => [k, b]) : b.kids.map((k) => [a, k]); for (const [d, x, y] of next.map(([x, y]) => [gap(x, y), x, y]).sort((p, q) => p[0] - q[0])) go(x, y, d); }; go(A, B, gap(A, B)); return best;
}
function furthest(P, Q) {
  let best = null, most = -1; const from = (p, L) => { let m = -1, q = null; for (const v of L) { const d = (p[0] - v[0]) ** 2 + (p[1] - v[1]) ** 2 + (p[2] - v[2]) ** 2; if (d > m) { m = d; q = v; } } return [m, q]; };
  if (P.length * Q.length < 2e6) { for (const p of P) { const [m, q] = from(p, Q); if (m > most) { most = m; best = [p, q]; } } return best; }
  for (let n = 0; n < 26; n++) { const d = [((n + 1) % 3) - 1, (Math.floor((n + 1) / 3) % 3) - 1, Math.floor((n + 1) / 9) - 1]; let p = P.reduce((a, b) => (dot(b, d) > dot(a, d) ? b : a)), q = null, last = -1; for (let g = 0; g < 12; g++) { const [, a] = from(p, Q); q = a; const [m, b] = from(q, P); p = b; if (m <= last + 1e-9) break; last = m; } if (last > most) { most = last; best = [p, q]; } } return best;
}
// One of them where it stands now, with its true shape beside the triangles that stand in for it.
function placed(e) {
  if (e.now?.m === parts[e.i].m) return e.now; const F = parts[e.i].m, at = (p) => move(F, p), ray = (r) => r && { ...r, at: at(r.at), a: swing(F, r.a) }, N = { m: F, e };
  N.line = ray(e.line); N.plane = ray(e.plane); N.axis = ray(e.axis); N.tube = ray(e.tube); N.circle = e.circle && { r: e.circle.r, c: at(e.circle.c), a: swing(F, e.circle.a) }; N.ball = e.ball && { r: e.ball.r, c: at(e.ball.c) }; if (e.p) N.p = at(e.p);
  N.rows = e.rows.map((r) => r.map(at)); const list = e.type === 'corner' ? [[N.p]] : e.type === 'edge' ? N.rows.flatMap((r) => r.slice(1).map((p, j) => [r[j], p])) : e.tris.map((t) => t.map(at)); N.points = [...new Map(list.flat().map((p) => [p.map((v) => v.toFixed(3)).join(), p])).values()]; N.tree = bundle(list);
  N.centre = N.p || N.circle?.c || N.ball?.c; N.way = N.line || N.plane || N.axis || (N.circle && { at: N.circle.c, a: N.circle.a }); N.flat = !!(N.plane || N.circle) && !N.axis;
  N.onto = N.tube ? (q) => { const c = add(N.tube.at, N.tube.a, dot(add(q, N.tube.at, -1), N.tube.a)), d = add(q, c, -1); return Math.hypot(...d) < 1e-6 ? null : add(c, unit(d), N.tube.r); } : N.circle ? (q) => { const d = awayFrom(q, N.circle.c, N.circle.a); return Math.hypot(...d) < 1e-6 ? null : add(N.circle.c, unit(d), N.circle.r); } : N.ball ? (q) => { const d = add(q, N.ball.c, -1); return Math.hypot(...d) < 1e-6 ? null : add(N.ball.c, unit(d), N.ball.r); } : N.plane ? (q) => add(q, N.plane.a, -dot(add(q, N.plane.at, -1), N.plane.a)) : N.line ? (q) => add(N.line.at, N.line.a, dot(add(q, N.line.at, -1), N.line.a)) : null;
  return (e.now = N);
}
function closest(A, B) {
  const [p0, q0] = nearest(A.tree, B.tree); let p = p0, q = q0; if (Math.hypot(...add(p, q, -1)) < 1e-6 || !(A.tube || A.circle || A.ball || B.tube || B.circle || B.ball)) return [p, q];
  for (let n = 0; n < 12; n++) { const a = A.onto ? A.onto(q) : p, b = a && (B.onto ? B.onto(a) : q); if (!a || !b) return [p0, q0]; p = a; q = b; if (Math.hypot(...add(p, p0, -1)) > 0.2 || Math.hypot(...add(q, q0, -1)) > 0.2) return [p0, q0]; } return [p, q];
}
// The numbers, in the order that Onshape lists them. A distance has two ends, and is drawn on the model.
function reckon() {
  facts = []; const L = things.map(placed), tell = (name, v, u, more) => facts.push({ name, v, u, ...more }), gap = (name, p, q) => facts.push({ name, v: Math.hypot(...add(q, p, -1)), u: 'len', p, q });
  if (L.length === 1) {
    const N = L[0], e = N.e; if (N.p) tell('Point', undefined, '', { at: N.p }); if (e.area) tell('Area', e.area, 'area', { rough: e.rough }); if (e.type === 'edge') tell('Length', e.length, 'len', { rough: e.rough }); if (N.circle || N.tube || N.ball) { const r = (N.circle || N.tube || N.ball).r; tell('Diameter', 2 * r, 'len'); tell('Radius', r, 'len'); } if (!N.p && N.centre) tell('Center', undefined, '', { at: N.centre }); if (N.axis) tell('Axis through', undefined, '', { at: N.axis.at });
  } else if (L.length === 2) {
    const [A, B] = L, ca = A.centre, cb = B.centre, xa = A.axis, xb = B.axis, a = A.way, b = B.way;
    const foot = (r, p) => add(r.at, r.a, dot(add(p, r.at, -1), r.a)); let even = false;
    if (a && b) { const c = Math.min(1, Math.abs(dot(a.a, b.a))), s = Math.hypot(...cross(a.a, b.a)); let t = (Math.atan2(s, c) * 180) / Math.PI; if (A.flat !== B.flat) t = 90 - t; if (Math.abs(t) < 5e-4) t = 0; tell('Angle', t, 'ang'); even = t === 0; }
    if (A.e.area && B.e.area) tell('Area', A.e.area + B.e.area, 'area', { rough: A.e.rough || B.e.rough }); else if (A.e.type === 'edge' && B.e.type === 'edge') tell('Length', A.e.length + B.e.length, 'len', { rough: A.e.rough || B.e.rough });
    if (ca && cb && !(A.p && B.p)) gap('Center dist', ca, cb); else if (xa && cb) gap('Center axis dist', foot(xa, cb), cb); else if (xb && ca) gap('Center axis dist', ca, foot(xb, ca));
    else if (xa && xb) { const n = cross(xa.a, xb.a), q = dot(n, n), d = add(xb.at, xa.at, -1); if (q < 1e-10) gap('Center axes dist', foot(xa, xb.at), xb.at); else gap('Perp axes dist', add(xa.at, xa.a, dot(cross(d, xb.a), n) / q), add(xb.at, xb.a, dot(cross(d, xa.a), n) / q)); }
    if (even && A.plane && (B.plane || B.line)) gap('Parallel dist', A.onto(B.way.at), B.way.at); else if (even && B.plane && A.line) gap('Parallel dist', A.line.at, B.onto(A.line.at)); else if (even && A.line && B.line) gap('Parallel dist', A.onto(B.line.at), B.line.at);
    const m = closest(A, B); if (A.p && B.p) gap('Distance', ...m); else { gap('Min dist', ...m); gap('Max dist', ...furthest(A.points, B.points)); }
  }
  if (L.length > 2) {
    const F = L.filter((N) => N.e.area), E = L.filter((N) => N.e.type === 'edge'); if (F.length) tell('Total area', F.reduce((s, N) => s + N.e.area, 0), 'area', { rough: F.some((N) => N.e.rough) }); if (E.length) tell('Total length', E.reduce((s, N) => s + N.e.length, 0), 'len', { rough: E.some((N) => N.e.rough) });
  }
  if (only1) { const all = facts.length; facts = facts.filter((f) => f.name.toLowerCase().includes(only1)); if (all && !facts.length) tell('This pick has no such measurement', undefined, 'none'); }
}
let only1 = '';                                                  // the one type of measurement to show, or all
const called = (e) => { const N = e, what = e.type === 'corner' ? 'Corner' : e.type === 'edge' ? (N.circle ? (e.full ? 'Round edge' : 'Arc') : 'Edge') : N.tube ? 'Round face' : 'Face'; return `${what} of ${label(e.i)}`; };
function paintMeasure() {
  $('me-list').replaceChildren(...(things.length ? things.map((e, n) => pickRow(called(e), '', () => { things.splice(n, 1); measured(); }, wayTo(parts[e.i]).join(' / '))) : [el('li', 'none', el('span', '', 'Pick faces, edges or corners'))]));
  const out = []; facts.forEach((f, n) => {
    const row = line(f.name + (f.u === 'none' ? '' : ':'), ...(f.v === undefined ? [] : number(f.v, f.u, f.rough))); out.push(row); const hold = (r, k) => { if (!f.p) return; r.classList.add('live'); r.onpointerenter = () => { factOn = n + k; redraw(); }; r.onpointerleave = () => { factOn = -1; redraw(); }; r.onclick = () => { factHeld = factHeld === n + k ? -1 : n + k; paintMeasure(); redraw(); }; if (factHeld === n + k) r.classList.add('held'); }; hold(row, 0);
    const xyz = f.p ? add(f.q, f.p, -1) : f.at; if (xyz) 'XYZ'.split('').forEach((c, j) => { const r = el('div', 'fact axis', el('span', 'c' + c, c)); r.insertAdjacentHTML('beforeend', icon(f.name.startsWith('Min') ? 'amin' : f.name.startsWith('Max') ? 'amax' : 'to' + c).replace('class="i"', `class="i c${c}"`)); r.append(...number(xyz[j], 'len')); hold(r, 0.5); out.push(r); });
  });
  if (things.length > 2) out.push(el('p', '', 'Pick just two for the distances between them.')); $('me-out').replaceChildren(...out); $('me-units').value = len; $('me-clear').hidden = !things.length; paintTools();
}
function measured() { factOn = -1; factHeld = -1; try { reckon(); } catch (e) { facts = []; console.error(e); } paintMeasure(); redraw(); }
function setMeasure(on) {
  if (on && info.format < 3) return hint('This model was made before measuring was added. It needs a refresh first'); if (on && massing) setMass(false); measuring = on; things = []; sense = null; cv.style.cursor = '';
  if (on) { picked.clear(); mate(-1); if (phone()) { for (const o of ['section', 'measure', 'mass']) opened.delete(o); } else openTool('measure'); changed(); } measured(); paintInfo();
}
function take(x, y) { const e = probe(x, y); sense = null; if (!e) things = []; else { const n = things.findIndex((t) => t.id === e.id); if (n >= 0) things.splice(n, 1); else things.push(e); } measured(); }
const NS = 'http://www.w3.org/2000/svg'; let sketch = '';
function drawMarks() {
  const box = $('pins'), show = (measuring || massing) && explode === 0; if (!show) { if (sketch) { box.replaceChildren(); sketch = ''; } return; }
  const line = (P) => { let d = '', lx = 1e9, ly = 1e9; P.forEach((p, i) => { const [x, y] = toScreen(p); if (i && i < P.length - 1 && Math.abs(x - lx) + Math.abs(y - ly) < 1.5) return; d += `${i ? 'L' : 'M'}${x.toFixed(1)} ${y.toFixed(1)}`; lx = x; ly = y; }); return d; }; let svg = '', tag = '';
  const outline = (e, cls) => { const N = placed(e); if (N.rows.length) svg += `<path class="${cls}" d="${N.rows.map(line).join('')}"/>`; for (const c of N.p ? [N.p] : N.circle ? [N.circle.c] : []) { const [x, y] = toScreen(c); svg += N.p ? `<circle class="m-dot" cx="${x}" cy="${y}" r="4.5"/>` : `<path class="m-mid" d="M${x - 5} ${y}H${x + 5}M${x} ${y - 5}V${y + 5}"/>`; } };
  for (const e of measuring ? things : flats) outline(e, 'm-line'); if (sense && !things.some((e) => e.id === sense.id)) outline(sense, 'm-sense');
  const lead = facts.findIndex((f) => f.p), pick = factOn >= 0 ? factOn : factHeld >= 0 ? factHeld : lead, f = facts[Math.floor(pick)];
  if (f?.p) {
    const { p, q } = f, legs = pick % 1 !== 0; if (legs) { let a = p; 'XYZ'.split('').forEach((c, j) => { const b = [...a]; b[j] = q[j]; svg += `<path class="m-leg c${c}" d="${line([a, b])}"/>`; a = b; }); } else svg += `<path class="m-halo" d="${line([p, q])}"/><path class="m-gap" d="${line([p, q])}"/>`;
    for (const c of [p, q]) { const [x, y] = toScreen(c); svg += `<circle class="m-end" cx="${x}" cy="${y}" r="3"/>`; } const a = toScreen(p), b = toScreen(q); tag = `<b style="left:${Math.max(room() + 80, Math.min(W - 80, (a[0] + b[0]) / 2))}px;top:${Math.max(40, Math.min(H - 20, (a[1] + b[1]) / 2))}px">${f.name} ${say(f.v, f.u)}</b>`;
  }
  if (massing && weight && (weight.M || weight.faces)) { const [x, y] = toScreen(weight.C).map((v) => +v.toFixed(1)); svg += `<circle class="c-ring" cx="${x}" cy="${y}" r="10"/><circle class="c-disc" cx="${x}" cy="${y}" r="9"/><path class="c-ink" d="M${x} ${y}v-9a9 9 0 0 1 9 9zM${x} ${y}v9a9 9 0 0 1-9-9z"/>`; }
  const now = `<svg xmlns="${NS}">${svg}</svg>${tag}`; if (now !== sketch) { sketch = now; box.innerHTML = now; }
}
// The faces that are being measured are drawn once more in orange, over the part.
function drawFaces() {
  if (!(measuring || flats.length) || explode) return; const list = (measuring ? things : flats).filter((e) => e.type === 'face' && parts[e.i].slot >= 0); if (!list.length) return; const S = program('solid'); uniforms(S); gl.uniform1f(S.u.glow, 0.8); gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(-1, -2);
  for (const e of list) { const p = parts[e.i], k = kinds[p.kind], wide = k.type === gl.UNSIGNED_INT ? 4 : 2; gl.uniform4f(S.u.lo, ...k.lo, k.s); const at = k.wrap(k.idx); ride(k, p.slot); gl.drawElementsInstanced(gl.TRIANGLES, (k.first[e.f + 1] - k.first[e.f]) * 3, k.type, at + k.first[e.f] * 3 * wide, 1); ride(k, 0); }
  gl.uniform1f(S.u.glow, 0); gl.disable(gl.POLYGON_OFFSET_FILL);
}
function closeCards(but) { for (const c of ['p-explode', 'p-keys', 'p-motion', 'p-states', 'p-notes', 'p-history', 'p-balls', 'p-sim', ...own.cards.map((o) => o.id)]) if (c !== but) $(c).hidden = true; if (rollOn >= 0 && $('p-sim').hidden) { rollOn = -1; rolled.clear(); redraw(true); } for (const b of ['b-keys', 'b-motion', 'st-open', 'b-notes', 'b-history', 'b-balls', 'b-sim', ...own.cards.map((o) => o.but)]) $(b).setAttribute('aria-pressed', false); $('b-explode').setAttribute('aria-pressed', explode > 0); }
function card(id, btn) { const open = $(id).hidden; if (id === 'p-states') $('hint').hidden = true; closeCards(id); $(id).hidden = !open; $(btn).setAttribute('aria-pressed', open || (btn === 'b-explode' && explode > 0)); }

// ---------------------------------------------------------------- mass
// Volume, middle and spread of one kind of part, added up over its triangles as thin pyramids. In millimetres, around the middle of its box.
function bodyOf(k) {
  if (k.body) return k.body; if (k.b) { const [V, A, dV, dA, x, y, z, a, b, c, d, e, f] = k.b; return (k.body = { V, A, dV, dA, c: [x, y, z], S: [[a, b, c], [b, d, e], [c, e, f]] }); } const P = k.pos, X = k.idx, s = k.s, m = k.top.map((v) => v / 2), n = k.v, N = new Float32Array(n * 3); let V = 0, A = 0, x = 0, y = 0, z = 0, xx = 0, yy = 0, zz = 0, xy = 0, xz = 0, yz = 0, dV = 0, dA = 0;
  for (let i = 0; i < n; i++) { const w = unoct(k.nor[i * 2] / 2047 - 1, k.nor[i * 2 + 1] / 2047 - 1); N[i * 3] = w[0]; N[i * 3 + 1] = w[1]; N[i * 3 + 2] = w[2]; }
  for (let t = 0; t < X.length; t += 3) {
    const i = X[t], j = X[t + 1], l = X[t + 2], ax = (P[i * 4] - m[0]) * s, ay = (P[i * 4 + 1] - m[1]) * s, az = (P[i * 4 + 2] - m[2]) * s, bx = (P[j * 4] - m[0]) * s, by = (P[j * 4 + 1] - m[1]) * s, bz = (P[j * 4 + 2] - m[2]) * s, cx = (P[l * 4] - m[0]) * s, cy = (P[l * 4 + 1] - m[1]) * s, cz = (P[l * 4 + 2] - m[2]) * s;
    const v = (ax * (by * cz - bz * cy) + ay * (bz * cx - bx * cz) + az * (bx * cy - by * cx)) / 6, X4 = ax + bx + cx, Y4 = ay + by + cy, Z4 = az + bz + cz, w = v / 20; V += v; x += (v * X4) / 4; y += (v * Y4) / 4; z += (v * Z4) / 4;
    xx += w * (X4 * X4 + ax * ax + bx * bx + cx * cx); yy += w * (Y4 * Y4 + ay * ay + by * by + cy * cy); zz += w * (Z4 * Z4 + az * az + bz * bz + cz * cz); xy += w * (X4 * Y4 + ax * ay + bx * by + cx * cy); xz += w * (X4 * Z4 + ax * az + bx * bz + cx * cz); yz += w * (Y4 * Z4 + ay * az + by * bz + cy * cz);
    const ux = bx - ax, uy = by - ay, uz = bz - az, vx = cx - ax, vy = cy - ay, vz = cz - az, a = Math.hypot(uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx) / 2; A += a;
    // On a round face the triangles cut the corners. The turn of the surface along each side tells by how much.
    let sag = 0, most = 0; for (const [p, q, L] of [[i, j, Math.hypot(ux, uy, uz)], [i, l, Math.hypot(vx, vy, vz)], [j, l, Math.hypot(cx - bx, cy - by, cz - bz)]]) { const d = Math.hypot(N[p * 3] - N[q * 3], N[p * 3 + 1] - N[q * 3 + 1], N[p * 3 + 2] - N[q * 3 + 2]); if (d > 0.003) { sag = Math.max(sag, (L * d) / 8); most = Math.max(most, d); } } dV += (a * sag * 2) / 3; dA += (a * most * most) / 24;
  }
  const f = V < 0 ? -1 : 1; V *= f; const c = V > 1e-9 ? [(f * x) / V, (f * y) / V, (f * z) / V] : [0, 0, 0], S = [[f * xx - V * c[0] * c[0], f * xy - V * c[0] * c[1], f * xz - V * c[0] * c[2]], [0, f * yy - V * c[1] * c[1], f * yz - V * c[1] * c[2]], [0, 0, f * zz - V * c[2] * c[2]]]; S[1][0] = S[0][1]; S[2][0] = S[0][2]; S[2][1] = S[1][2];
  return (k.body = { V, A, S, dV, dA, c: c.map((v, a) => k.lo[a] + m[a] * s + v) });
}
let massing = false, massTab = 'part', flats = [], weight = null, massDue = 0, allShares = false, about = '', given = {}, vary = false, withHidden = store.get('mass.hidden', true);
const MATTER = [['Aluminum 6061', 2.7], ['Steel', 7.85], ['Stainless steel', 8], ['Titanium', 4.43], ['Brass', 8.5], ['Polycarbonate', 1.2], ['Acetal (Delrin)', 1.41], ['HDPE', 0.95], ['Nylon', 1.14], ['ABS', 1.04], ['PLA', 1.24], ['PETG', 1.27], ['TPU', 1.21], ['Carbon fiber', 1.55], ['Plywood', 0.68], ['Rubber', 1.2]];
const MASS = { g: 1, kg: 1000, oz: 28.349523125, lb: 453.59237 }; let massUnit = store.get('mass.unit', '');
const inMass = () => massUnit || (mm ? 'kg' : 'lb');
// The mass comes from the design. A mass or a material that is set here counts only in this browser.
const massOf = (i) => { const o = given[parts[i].name]; return o?.g !== undefined ? o.g : o?.d ? (bodyOf(kinds[parts[i].kind]).V * o.d) / 1000 : parts[i].grams || null; };
const wanted = () => { const l = picked.size ? [...picked] : (alone && isolated ? [...isolated] : parts.map((_, i) => i)).filter((i) => !extra(i) && !parts[i].drawn); return withHidden ? l : l.filter(seen); };
const inertia = (S) => { const t = S[0][0] + S[1][1] + S[2][2]; return S.map((r, a) => r.map((v, b) => (a === b ? t : 0) - v)); };
function weigh(list) {
  let M = 0, V = 0, A = 0, dV = 0, dA = 0, dM = 0; const C = [0, 0, 0], none = [], all = [];
  for (const i of list) { const B = bodyOf(kinds[parts[i].kind]), g = massOf(i); V += B.V; A += B.A; dV += B.dV; dA += B.dA; if (!g) { none.push(i); continue; } const c = move(parts[i].m, B.c); M += g; if (!given[parts[i].name]) dM += 0.05; for (let a = 0; a < 3; a++) C[a] += g * c[a]; all.push([i, B, g, c]); }
  for (let a = 0; a < 3; a++) C[a] /= M || 1; const S = [[0, 0, 0], [0, 0, 0], [0, 0, 0]];
  for (const [i, B, g, c] of all) { const m = parts[i].m, r = [0, 1, 2].map((a) => [m[a], m[a + 3], m[a + 6]]), d = add(c, C, -1), f = B.V > 1e-9 ? g / B.V : 0, half = r.map((q) => [0, 1, 2].map((b) => q[0] * B.S[0][b] + q[1] * B.S[1][b] + q[2] * B.S[2][b])); for (let a = 0; a < 3; a++) for (let b = 0; b < 3; b++) S[a][b] += f * dot(half[a], r[b]) + g * d[a] * d[b]; }
  return { M, V, A, C, I: inertia(S), none, dV, dA, dM, n: list.length };
}
// The same, seen from another point.
const moved = (I, M, d) => { const l = dot(d, d); return I.map((r, a) => r.map((v, b) => v + M * ((a === b ? l : 0) - d[a] * d[b]))); };
function principal(I) {                                          // the three moments around the axes that a loose part would spin about
  const a = I.map((r) => [...r]); for (let n = 0; n < 40; n++) { let p = 0, q = 1; for (const [x, y] of [[0, 2], [1, 2]]) if (Math.abs(a[x][y]) > Math.abs(a[p][q])) { p = x; q = y; } if (Math.abs(a[p][q]) < 1e-12 * (Math.abs(a[0][0]) + Math.abs(a[1][1]) + Math.abs(a[2][2]) || 1)) break; const t = (a[q][q] - a[p][p]) / (2 * a[p][q]), u = (t < 0 ? -1 : 1) / (Math.abs(t) + Math.hypot(t, 1)), c = 1 / Math.hypot(u, 1), s = u * c; for (let k = 0; k < 3; k++) { const x = a[k][p], y = a[k][q]; a[k][p] = c * x - s * y; a[k][q] = s * x + c * y; } for (let k = 0; k < 3; k++) { const x = a[p][k], y = a[q][k]; a[p][k] = c * x - s * y; a[q][k] = s * x + c * y; } }
  return [a[0][0], a[1][1], a[2][2]].sort((x, y) => x - y);
}
// What is picked, in as few names as can be: a whole assembly counts as one.
function heads(set) { const out = [], walk = (n) => { if (n.key && n.list.every((i) => set.has(i))) out.push(n); else for (const c of n.kids.values()) if (c.list.some((i) => set.has(i))) walk(c); }; if (set.size) walk(root); return out; }
const nodeName = (n) => { if (!n.kids.size) return label(n.list[0]); if (info.names?.[n.key]) return info.names[n.key]; const m = /\[(\d+)\]$/.exec(n.name); return plain(n.name.replace(/\[\d+\]$/, '')) + (m ? ` ${+m[1] + 1}` : ''); };
const el = (tag, cls, ...kids) => { const x = document.createElement(tag); if (cls) x.className = cls; if (tag === 'button') x.type = 'button'; x.append(...kids); return x; };
const line = (name, ...rest) => el('div', 'fact', name, ...rest);
const choose = (list, now, f, say) => { const s = el('select'); s.setAttribute('aria-label', say); for (const [v, t] of list) { const o = el('option', '', t); o.value = v; s.append(o); } s.value = now; s.onchange = () => f(s.value); return s; };
const toggle = (on, f, say) => { const s = document.createElement('input'); s.type = 'checkbox'; s.checked = on; s.setAttribute('aria-label', say); s.onchange = () => f(s.checked); return s; };
const nine = (I, u) => { const g = el('div', 'grid9'); I.forEach((r, a) => r.forEach((v, b) => { const c = Math.abs(v) < 1e-9 * (I[0][0] + I[1][1] + I[2][2]) ? 0 : v; g.append(el('div', '', el('span', '', `L${'xyz'[a]}${'xyz'[b]}`), number(c, u)[0])); })); return g; };
const keepGiven = () => store.set('mass.' + mark32(info.source || info.title), given);
function setMass(on) { if (on && measuring) setMeasure(false); massing = on; flats = []; massTab = 'part'; if (on) { mate(-1); openTool('mass'); } else { weight = null; const l = [...picked].at(-1) ?? -1; mateFor(l); } changed(); }
function massSoon() { if (!massing) return; if (massTab === 'part') weight = weigh(wanted()); clearTimeout(massDue); massDue = setTimeout(paintMass, 90); }
function takeFlat(x, y) { const i = partAt(x, y), h = i >= 0 ? hit(i, x, y) : null; if (!h) flats = []; else { const e = faceThing(i, faceAt(kinds[parts[i].kind], h.j)), n = flats.findIndex((t) => t.id === e.id); if (n >= 0) flats.splice(n, 1); else flats.push(e); } paintMass(); redraw(); }
function pickRow(name, more, drop, title) { const li = el('li', '', el('span', '', name)); if (more) li.append(el('em', '', more)); if (title) li.title = title; if (drop) { const x = el('button'); x.innerHTML = icon('close'); x.setAttribute('aria-label', `Remove ${name}`); x.onclick = drop; li.append(x); } return li; }
function paintMass() {
  if (!massing) return; for (const b of $('ma-tab').children) b.setAttribute('aria-pressed', b.dataset.tab === massTab); $('ma-clear').hidden = !(massTab === 'face' ? flats.length : picked.size);
  if (massTab === 'face') return paintFlats(); const list = wanted(), W = (weight = weigh(list)), own = heads(picked), out = [], u = inMass();
  $('ma-list').replaceChildren(...(own.length ? own.slice(0, 40).map((n) => pickRow(nodeName(n), tell1(n.list.reduce((s, i) => s + (massOf(i) || 0), 0), 'mass'), () => { n.list.forEach((i) => picked.delete(i)); changed(); }, wayTo({ path: n.key.split('.') }).join(' / '))) : [pickRow(alone && only ? nodeName(branch(only)) : 'Everything', `${list.length} parts`), el('li', 'none', el('span', '', 'Pick parts to weigh only those'))]));
  if (W.none.length) { const w = el('p', 'warn', `${W.none.length === 1 ? `${label(W.none[0])} has` : `${W.none.length} parts have`} no mass in the design, so ${W.none.length === 1 ? 'it is' : 'they are'} left out.`), b = el('button', 'link', W.none.length === 1 ? 'Pick it' : 'Pick them'); b.onclick = () => { picked.clear(); W.none.forEach((i) => picked.add(i)); changed(); }; w.append(b); out.push(w); }
  const range = (v, d, k) => (vary ? [el('small', 'push', `± ${say(d, k)}`)] : []), set = list.filter((i) => given[parts[i].name]), forced = picked.size && list.some((i) => given[parts[i].name]?.g !== undefined);
  const unitPick = choose(Object.keys(MASS).map((k) => [k, k]), u, (v) => { massUnit = v; store.set('mass.unit', v); paintMass(); paintTools(); }, 'Mass unit');
  if (forced) { const n = el('input'); n.id = 'ma-num'; n.type = 'text'; n.inputMode = 'decimal'; n.setAttribute('aria-label', 'Mass'); n.value = +(W.M / MASS[u]).toFixed(4); n.onchange = () => { const g = parseFloat(n.value.replace(',', '.')) * MASS[u]; if (g > 0) force(list, g); else paintMass(); }; n.onkeydown = (e) => { if (e.key === 'Enter') n.blur(); }; out.push(line('Mass:', n, el('span', '', unitPick))); }
  else out.push(line('Mass:', number(W.M, 'mass')[0], el('span', '', unitPick), ...range(W.M, W.dM, 'mass')));
  out.push(line('Volume:', ...number(W.V, 'vol'), ...range(W.V, W.dV, 'vol')), line('Surface area:', ...number(W.A, 'area'), ...range(W.A, W.dA, 'area'))); if (W.V && !W.none.length) out.push(line('Average density:', number((W.M / W.V) * 1000, 'plain')[0], el('small', '', 'g/cm³')));
  if (W.M) { out.push(line('Center of mass:')); 'XYZ'.split('').forEach((c, a) => { const r = el('div', 'fact axis', el('span', 'c' + c, c)); r.insertAdjacentHTML('beforeend', icon('to' + c).replace('class="i"', `class="i c${c}"`)); r.append(...number(W.C[a], 'len')); out.push(r); }); }
  if (picked.size) {
    const g = el('div', 'group'), ds = new Set(list.map((i) => given[parts[i].name]?.d || '')), d = ds.size === 1 ? [...ds][0] : 'mixed';
    g.append(el('label', 'line', 'Material', choose([['', forced ? 'Mass is set by hand' : 'From the design'], ...(d === 'mixed' ? [['mixed', 'Mixed']] : []), ...MATTER.map(([n, r]) => [r + '|' + n, `${n}, ${r} g/cm³`])], d ? (d === 'mixed' ? d : `${d}|${given[parts[list[0]].name].n}`) : '', (v) => { if (v === 'mixed') return; const [r, n] = v.split('|'); for (const i of list) if (v) given[parts[i].name] = { d: +r, n }; else delete given[parts[i].name]; keepGiven(); paintMass(); redraw(); }, 'Material')));
    g.append(el('label', 'line', 'Override mass', toggle(!!forced, (on) => { if (on) return force(list, W.M || W.V * 0.001, true); for (const i of list) delete given[parts[i].name]; keepGiven(); paintMass(); redraw(); }, 'Override mass'))); if (set.length) g.append(el('p', '', 'What you set here counts in this browser only. The design keeps its own mass.')); out.push(g);
  }
  if (W.M) {
    const g = el('div', 'group'), turns = joints.map((J, j) => j).filter((j) => joints[j].type === 'turn' && !joints[j].fixed && joints[j].follow === undefined); if (about && about !== 'origin' && !turns.includes(+about)) about = '';
    g.append(el('label', 'line', 'Inertia about', choose([['', 'Center of mass'], ['origin', 'Origin'], ...turns.map((j) => [j, `${jointName(j)} axis`])], about, (v) => { about = v; paintMass(); }, 'Moments of inertia about')), el('h3', '', `${u}·${len}²`));
    let I = W.I; if (about) { const J = about === 'origin' ? null : joints[+about], up = J && placeOf(J.parent, vals), p = J ? move(up, J.point) : [0, 0, 0], a = J && unit(swing(up, J.axis)); I = moved(W.I, W.M, add(W.C, p, -1)); if (J) g.append(line('Around that axis:', ...number(a.reduce((s, v, r) => s + v * dot(I[r], a), 0), 'spin'))); }
    g.append(nine(I, 'spin')); if (!about) { const q = el('div', 'grid9'); principal(W.I).forEach((v, a) => q.append(el('div', '', el('span', '', `P${'xyz'[a]}`), number(v, 'spin')[0]))); g.append(el('h3', '', 'Principal moments'), q); } out.push(g);
  }
  let top = own.length === 1 ? own[0] : own.length ? null : branch(alone ? only : ''); while (top && top.kids.size === 1) top = [...top.kids.values()][0]; const kids = top ? [...top.kids.values()] : own, keepIt = new Set(list);
  if (kids.length > 1 && W.M) {
    const g = el('div', 'group shares'), rows = kids.map((n) => [n, n.list.reduce((s, i) => s + (keepIt.has(i) ? massOf(i) || 0 : 0), 0)]).filter((r) => r[1]).sort((a, b) => b[1] - a[1]), copy = el('button', 'link', 'Copy table'); g.append(el('div', 'line', 'Breakdown', copy));
    copy.onclick = async () => { const t = [`Name\tParts\tMass (${u})\tShare`, ...rows.map(([n, m]) => `${nodeName(n)}\t${n.list.length}\t${(m / MASS[u]).toFixed(4)}\t${((100 * m) / W.M).toFixed(1)}%`)].join('\n'); try { await navigator.clipboard.writeText(t); hint('Copied, ready to paste into a sheet'); } catch { hint('The browser did not allow copying'); } };
    for (const [n, m] of allShares ? rows : rows.slice(0, 6)) { const f = (100 * m) / W.M, b = el('button', '', el('span', '', nodeName(n)), el('span', '', tell1(m, 'mass')), el('span', '', `${f.toFixed(f < 9.95 ? 1 : 0)}%`)), bar = el('i'); bar.style.setProperty('--p', f + '%'); b.append(bar); b.title = 'Weigh only this'; b.onclick = () => { picked.clear(); n.list.forEach((i) => picked.add(i)); changed(); $('p-mass').scrollTop = 0; }; g.append(b); }
    if (rows.length > 6) { const b = el('button', 'link', allShares ? 'Show fewer' : `Show all ${rows.length}`); b.style.display = 'block'; b.onclick = () => { allShares = !allShares; paintMass(); }; g.append(b); } out.push(g);
  }
  const g = el('div', 'group'); g.append(el('label', 'line', 'Count hidden parts', toggle(withHidden, (v) => { withHidden = v; store.set('mass.hidden', v); paintMass(); redraw(); }, 'Count hidden parts')), el('label', 'line', 'Show calculation variance', toggle(vary, (v) => { vary = v; paintMass(); }, 'Show calculation variance'))); out.push(g);
  $('ma-out').replaceChildren(...out); paintTools();
}
// Sets the mass of what is picked. Several parts share a new total in the proportion they had.
function force(list, g, focus) { const now = weigh(list), all = list.map((i) => [i, now.M ? (massOf(i) || 0) / now.M : bodyOf(kinds[parts[i].kind]).V / (now.V || 1)]); for (const [i, f] of all) given[parts[i].name] = { g: f * g }; keepGiven(); paintMass(); redraw(); if (focus) { $('ma-num')?.focus(); $('ma-num')?.select(); } }
function paintFlats() {
  const out = []; $('ma-list').replaceChildren(...(flats.length ? flats.map((e, n) => pickRow(called(e), '', () => { flats.splice(n, 1); paintMass(); redraw(); })) : [el('li', 'none', el('span', '', 'Pick one or more faces'))]));
  if (flats.length) {
    let A = 0, L = 0; const C = [0, 0, 0], S = [[0, 0, 0], [0, 0, 0], [0, 0, 0]], T = [];
    for (const e of flats) { const F = parts[e.i].m, k = kinds[parts[e.i].kind], once = new Set(); A += e.area; k.rows.forEach((r, n) => { if ((r.a === e.f) === (r.b === e.f)) return; const E = edgeThing(e.i, n); if (once.has(E.id)) return; once.add(E.id); L += E.length; }); for (const t of e.tris) { const [a, b, c] = t.map((p) => move(F, p)), w = Math.hypot(...cross(add(b, a, -1), add(c, a, -1))) / 2; T.push([a, b, c, w]); for (let d = 0; d < 3; d++) C[d] += (w * (a[d] + b[d] + c[d])) / 3; } }
    const sum = T.reduce((s, t) => s + t[3], 0) || 1; for (let d = 0; d < 3; d++) C[d] /= sum;
    for (const [a, b, c, w] of T) { const p = add(a, C, -1), q = add(b, C, -1), r = add(c, C, -1), z = [0, 1, 2].map((d) => p[d] + q[d] + r[d]); for (let x = 0; x < 3; x++) for (let y = 0; y < 3; y++) S[x][y] += (w / 12) * (z[x] * z[y] + p[x] * p[y] + q[x] * q[y] + r[x] * r[y]); }
    const I = inertia(S), N = placed(flats[0]).plane, level = N && flats.every((e) => { const P = placed(e).plane; return P && Math.abs(dot(P.a, N.a)) > 0.99999 && Math.abs(dot(add(P.at, N.at, -1), N.a)) < 0.02; });
    out.push(line('Surface area:', ...number(A, 'area')), line('Perimeter:', ...number(L, 'len')), line('Center:')); 'XYZ'.split('').forEach((c, a) => { const r = el('div', 'fact axis', el('span', 'c' + c, c)); r.insertAdjacentHTML('beforeend', icon('to' + c).replace('class="i"', `class="i c${c}"`)); r.append(...number(C[a], 'len')); out.push(r); });
    const g = el('div', 'group', el('h3', '', `Area moments of inertia, ${len}⁴`), nine(I, 'four')); if (level) g.append(line('Polar moment:', ...number(N.a.reduce((s, v, r) => s + v * dot(I[r], N.a), 0), 'four'))); out.push(g); weight = { C, faces: true };
  } else weight = null;
  $('ma-out').replaceChildren(...out); paintTools();
}

// ---------------------------------------------------------------- view cube
const FACES = [['Front', 'rotateY(0deg)'], ['Back', 'rotateY(180deg)'], ['Right', 'rotateY(90deg)'], ['Left', 'rotateY(-90deg)'], ['Top', 'rotateX(90deg)'], ['Bottom', 'rotateX(-90deg)']];
function drawCube() {
  // The cube is drawn with X right, Y down and Z toward the viewer when seen from the front.
  const R = qrows(cam.q), F = qrows(views.front), m = [0, 1, 2].map((i) => [0, 1, 2].map((j) => dot(R[i], F[j]))), s = [1, -1, 1];
  const c = []; for (let j = 0; j < 3; j++) { for (let i = 0; i < 3; i++) c.push((m[i][j] * s[i] * s[j]).toFixed(5)); c.push(0); } $('cubein').style.transform = `matrix3d(${c.join()},0,0,0,1)`;
}
for (const [n, t] of FACES) { const b = document.createElement('button'); b.type = 'button'; b.textContent = n; b.style.transform = `${t} translateZ(28px)`; b.onclick = () => look(n.toLowerCase()); $('cubein').append(b); }

// ---------------------------------------------------------------- menu
function menu(x, y, face) {
  const t = target(), items = [];
  if (t.length && !noNotes) items.push(['Draw on it', 'D', () => penOn(t.at(-1), face && clicked?.i === t.at(-1) ? clicked.at : null)], ['Add a note', '', () => writeNote(t.at(-1), face && clicked?.i === t.at(-1) ? clicked.at : null)]);
  if (t.length) items.push(['Hide', 'Y', () => hide(t)], ['Isolate', 'Shift+I', () => isolate(t)], [t.every((i) => ghost.has(i)) ? 'Make solid' : 'Fade', 'Shift+T', () => fade(t)], ['Mass properties', '', () => { if (!picked.size) t.forEach((i) => picked.add(i)); setMass(true); }], ['Zoom to', '', () => fly(fitTo(t))]);
  if (face) items.push(['Look straight at this face', 'N', () => { lastFace = face; fly({ q: qfrom(face.n, views.axes.filter((a) => Math.abs(dot(a, face.n)) < 0.7).sort((a, b) => dot(b, qrows(cam.q)[1]) - dot(a, qrows(cam.q)[1]))[0]) }); }], ['Section here', 'Shift+X', () => cutHere(face)]);
  const c = t.length ? chain(t.at(-1)) : []; if (c.length) items.unshift(...c.slice(0, 3).map((j) => [`Move ${jointName(j)}`, '', () => { picked.clear(); picked.add(t.at(-1)); handled = t.at(-1); mate(j); changed(); }]));
  const h = hiddenAt(x, y); if (h >= 0) items.push([`Show ${label(h)}`, 'Shift+Y', () => { show([h]); }]); if (hidden.size || ghost.size || isolated) items.push(['Show all', '', showAll]); items.push(['Zoom to fit', 'F', fit]);
  $('menu').replaceChildren(...items.map(([a, k, f]) => { const b = document.createElement('button'); b.type = 'button'; b.setAttribute('role', 'menuitem'); b.append(a); const kb = document.createElement('kbd'); kb.textContent = k; b.append(kb); b.onclick = () => { $('menu').hidden = true; f(); }; return b; }));
  $('menu').hidden = false; const r = $('menu').getBoundingClientRect(); $('menu').style.left = Math.max(4, Math.min(x, innerWidth - r.width - 6)) + 'px'; $('menu').style.top = Math.max(4, Math.min(y, innerHeight - r.height - 6)) + 'px';
}

// ---------------------------------------------------------------- mouse, touch and keys
const ptr = { x: 0, y: 0 }, touches = new Map(); let drag = null, zoomBox = false, hoverDue = false, pinch = null;
const cv = $('gl');
// While measuring, an edge or a corner under the pointer shows that a click would take it. Faces stay as they are.
let sensed = 0, senseDue = 0; function feel() { if (!measuring || drag) return; const e = probe(ptr.x, ptr.y), next = e && e.type !== 'face' ? e : null; sensed = performance.now(); if (next?.id !== sense?.id) { sense = next; redraw(); } }
const UNSURE = -2; let restDue = 0; const pointed = () => { if (hover === UNSURE) hover = partAt(ptr.x, ptr.y); return hover; };
function rested() { if (D) { cv.style.cursor = 'crosshair'; return; } if (drag || measuring || !ready || beating) { if (beating && !drag) restDue = setTimeout(rested, 120); return; } const i = pointed(); if (!zoomBox) cv.style.cursor = i >= 0 && chain(i).length ? 'grab' : ''; }
cv.addEventListener('contextmenu', (e) => e.preventDefault());
cv.addEventListener('mousedown', (e) => { if (e.button === 1) e.preventDefault(); });
cv.addEventListener('pointerdown', (e) => {
  if (!ready) return; $('menu').hidden = true; touchy = e.pointerType === 'touch'; wheelLeft = 0; if (sheetNow === 'menu') sheet(''); cv.focus({ preventScroll: true }); try { cv.setPointerCapture(e.pointerId); } catch { /* already gone */ } flight++; ptr.x = e.clientX; ptr.y = e.clientY;
  if (e.pointerType === 'touch') {
    if (e.isPrimary) { touches.clear(); pinch = null; }              // the first finger. One that the phone never reported as lifted is forgotten
    touches.set(e.pointerId, [e.clientX, e.clientY]);
    clearTimeout(holding); if (touches.size === 2) { squeeze(); cage.box = around1(); drag = null; tapped = null; live1 = null; document.body.classList.add('busy'); redraw(); return; }
    if (touches.size > 2) { pinch = null; return; }
  }
  if (D && (touchy || e.button === 0)) { drag = { kind: 'ink' }; inkDown(e); return; }
  if (one && !measuring && (touchy || e.button === 0) && onOne(e.clientX, e.clientY)) { drag = { kind: 'ball', x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, moved: false, touch: touchy, button: e.button, from: one.p }; return; }
  const kind = touchy ? 'turn' : e.button === 2 ? (e.ctrlKey || e.metaKey ? 'pan' : 'turn') : e.button === 1 ? 'pan' : 'box', movable = !measuring && !zoomBox && joints.length > 0 && (touchy || e.button === 0);
  const on = movable || kind === 'turn' ? partAt(e.clientX, e.clientY) : -1, way = movable && on >= 0 ? chain(on) : [], joint = way.includes(acts) ? acts : touchy ? -1 : way[0] ?? -1;
  if (touchy && !measuring && on >= 0) holding = setTimeout(() => held(e, on), 380);
  if (joint >= 0 && grab(e, on, joint)) return;
  drag = { kind, x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, moved: false, touch: e.pointerType === 'touch', button: e.button, zoom: zoomBox };
  if (kind === 'turn') { const h = on >= 0 && hit(on, e.clientX, e.clientY); drag.about = h ? h.at : toCentre(); }
});
let holding = 0, tapped = null;
function squeeze() { const [a, b] = [...touches.values()]; pinch = { d: Math.max(24, Math.hypot(a[0] - b[0], a[1] - b[1])), x: (a[0] + b[0]) / 2, y: (a[1] + b[1]) / 2 }; }
// With fingers the model cannot be pushed off the screen: a piece of it as wide as a thumb stays in view.
const around1 = () => { const l = shown(), lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (const i of l) for (const c of parts[i].corners) for (let k = 0; k < 3; k++) { const v = c[k] + parts[i].push[k] * explode; if (v < lo[k]) lo[k] = v; if (v > hi[k]) hi[k] = v; } return l.length ? [0, 1, 2, 3, 4, 5, 6, 7].map((n) => [0, 1, 2].map((k) => (n >> k & 1 ? hi[k] : lo[k]))) : null; };
function cage() {
  if (!cage.box) return; let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; for (const c of cage.box) { const [x, y] = toScreen(c); if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
  const mx = Math.min(110, (x1 - x0) * 0.45), my = Math.min(110, (y1 - y0) * 0.45), dx = x1 < mx ? mx - x1 : x0 > W - mx ? W - mx - x0 : 0, dy = y1 < my + 60 ? my + 60 - y1 : y0 > H - my - 90 ? H - my - 90 - y0 : 0; if (!dx && !dy) return; const [r, u] = qrows(cam.q); cam.at = add(add(cam.at, r, -dx * cam.s), u, dy * cam.s); redraw();
}
// Takes hold of a part to move it along its joint.
function grab(e, on, joint) {
  const h = hit(on, e.clientX, e.clientY); if (!h) return false; const at = add(h.at, parts[on].push, -explode), g = parts[on].j;
  drag = { kind: 'mate', joint, g, on, at: unmove(placeOf(g, vals), at), x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, moved: false, touch: touchy, button: e.button }; const s = toScreen(at); drag.dx = s[0] - e.clientX; drag.dy = s[1] - e.clientY; return true;
}
// A finger that rests on a part takes hold of it, if it can move. Lifting it again without a move brings up the menu.
function held(e, on) {
  if (!drag || drag.moved || pinch || touches.size !== 1) return; const way = chain(on), j = way.includes(acts) ? acts : way[0] ?? -1; try { navigator.vibrate?.(12); } catch { /* not allowed here */ }
  picked.clear(); picked.add(on); if (sheetNow) sheet(''); if (j >= 0 && grab(e, on, j)) { drag.held = true; handled = on; mate(j); changed(); return hint(`Drag to move ${jointName(j)}`); }
  drag = null; mate(-1); changed(); menu(e.clientX, e.clientY, hit(on, e.clientX, e.clientY));
}
const toCentre = () => { const l = shown(); if (!l.length) return centre; const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (const i of l) for (const c of parts[i].corners) for (let k = 0; k < 3; k++) { lo[k] = Math.min(lo[k], c[k]); hi[k] = Math.max(hi[k], c[k]); } return lo.map((v, k) => (v + hi[k]) / 2); };
cv.addEventListener('pointermove', (e) => {
  ptr.x = e.clientX; ptr.y = e.clientY;
  if (touches.has(e.pointerId)) touches.set(e.pointerId, [e.clientX, e.clientY]);
  if (pinch && touches.size === 2) { const [a, b] = [...touches.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]), x = (a[0] + b[0]) / 2, y = (a[1] + b[1]) / 2, [r, u] = qrows(cam.q); cam.at = add(add(cam.at, r, -(x - pinch.x) * cam.s), u, (y - pinch.y) * cam.s); zoom(pinch.d / Math.max(d, 24), x, y); cage(); pinch = { d: Math.max(d, 24), x, y }; return; }
  if (!drag) {
    if (e.pointerType === 'touch') return; hover = UNSURE; clearTimeout(restDue); restDue = setTimeout(rested, 70);
    if ((peek || measuring) && !hoverDue) { hoverDue = true; requestAnimationFrame(() => { hoverDue = false; if (drag) return; if (peek) { const h = hiddenAt(ptr.x, ptr.y); if (h !== hiddenHover) { hiddenHover = h; redraw(true); } } if (measuring) { const now = performance.now(); if (now - sensed < 45) { clearTimeout(senseDue); senseDue = setTimeout(feel, 60); } else feel(); } }); } return;
  }
  if (drag.kind === 'ink') return inkMove(e);
  const dx = e.clientX - drag.x, dy = e.clientY - drag.y; if (!drag.moved && Math.hypot(e.clientX - drag.x0, e.clientY - drag.y0) < (drag.touch ? 9 : 4)) return; if (!drag.moved) { clearTimeout(holding); tapped = null; if (drag.touch) document.body.classList.add('busy'); if (drag.touch && drag.kind === 'turn') { drag.moved = true; drag.x = e.clientX; drag.y = e.clientY; return; } } if (!drag.moved && drag.kind === 'mate') { halt(); remember(); if (picked.size && !picked.has(drag.on)) picked.clear(); hover = -1; handled = drag.on; mate(drag.joint); changed(); cv.style.cursor = 'grabbing'; } drag.moved = true; drag.x = e.clientX; drag.y = e.clientY;
  if (drag.kind === 'turn') { turn(1, dx * 0.0085, drag.about); turn(0, dy * 0.0085, drag.about); redraw(); }
  else if (drag.kind === 'mate') set(drag.joint, pull(drag.joint, drag.g, drag.at, e.clientX + drag.dx, e.clientY + drag.dy, vals[drag.joint]));
  else if (drag.kind === 'ball') { if (one) { const [r, u] = qrows(cam.q); moveOne(add(add(drag.from, r, (e.clientX - drag.x0) * cam.s), u, -(e.clientY - drag.y0) * cam.s)); } }
  else if (drag.kind === 'pan') { const [r, u] = qrows(cam.q); cam.at = add(add(cam.at, r, -dx * cam.s), u, dy * cam.s); redraw(); }
  else { const b = $('band'); b.hidden = false; b.style.left = Math.min(drag.x0, e.clientX) + 'px'; b.style.top = Math.min(drag.y0, e.clientY) + 'px'; b.style.width = Math.abs(e.clientX - drag.x0) + 'px'; b.style.height = Math.abs(e.clientY - drag.y0) + 'px'; }
});
const lift = (e) => {
  clearTimeout(holding); touches.delete(e.pointerId); if (!touches.size) document.body.classList.remove('busy'); if (pinch || touches.size === 2) { if (touches.size === 2) squeeze(); else pinch = null; drag = null; return; }
  const d = drag; drag = null; $('band').hidden = true; if (d?.kind === 'ink') { if (e.type === 'pointercancel') live1 = null; return inkUp(); } if (D && d && !d.moved) return; if (d?.kind === 'ball') { if (!d.moved && $('p-balls').hidden) { if (sheetNow) sheet(''); card('p-balls', 'b-balls'); paintBalls(); } return; } if (d?.kind === 'mate') cv.style.cursor = 'grab'; if (!d || e.type === 'pointercancel') return;
  if (d.moved) {
    if (d.kind !== 'box') return; const x = Math.min(d.x0, e.clientX), y = Math.min(d.y0, e.clientY), w = Math.abs(e.clientX - d.x0), h = Math.abs(e.clientY - d.y0);
    if (d.zoom) { zoomBox = false; cv.style.cursor = ''; fly({ at: toWorld(x + w / 2, y + h / 2), s: cam.s * Math.max(w / W, h / H, 0.01) }); return; }
    if (measuring) return; for (const i of idsIn(x, y, w, h)) picked.add(i); mateFor([...picked].at(-1) ?? -1); changed(); return;
  }
  const i = partAt(e.clientX, e.clientY, e.altKey), face = i >= 0 ? hit(i, e.clientX, e.clientY) : null; if (face) { lastFace = face; const F = parts[i].m; clicked = { i, round: face.round, at: unmove(F, add(face.at, parts[i].push, -explode)), n: unmove(F, add(face.n, F.slice(9))) }; }
  if (d.held) { $('hint').hidden = true; return menu(e.clientX, e.clientY, face); }
  if (d.button === 2) { if (i >= 0 && !picked.has(i)) { picked.clear(); picked.add(i); mateFor(i); changed(); } menu(e.clientX, e.clientY, face); return; }
  if (d.button === 1) return; if (sim && tapRoller(e.clientX, e.clientY, i)) return;
  if (own.ears.pick.length && !measuring && !massing) tellOwn('pick', { part: i >= 0 ? parts[i].name : '', x: e.clientX, y: e.clientY });
  if (measuring) return take(e.clientX, e.clientY); if (massing && massTab === 'face') return takeFlat(e.clientX, e.clientY);
  if (d.touch) {                                                 // two quick taps zoom to a part, or fit everything
    if (sheetNow) sheet(''); const now = e.timeStamp, again = tapped && now - tapped.t < 320 && Math.hypot(e.clientX - tapped.x, e.clientY - tapped.y) < 32; tapped = again ? null : { t: now, x: e.clientX, y: e.clientY };
    if (again) { if (i < 0) return fit(); picked.clear(); picked.add(i); mateFor(i); changed(); const to = fitTo([i]); return fly({ ...to, s: Math.max(to.s, Math.min(to.s * 2.2, cam.s * 0.6)) }); }
  }
  if (i < 0) picked.clear(); else if (picked.has(i)) picked.delete(i); else picked.add(i); hover = -1; mateFor(i >= 0 && picked.has(i) ? i : [...picked].at(-1) ?? -1); changed();
};
cv.addEventListener('pointerup', lift); cv.addEventListener('pointercancel', lift);
cv.addEventListener('pointerleave', () => { if (!drag) { ptr.x = ptr.y = -1; } if (!drag) hover = -1; });
cv.addEventListener('dblclick', (e) => { if (touchy || D) return; const i = partAt(e.clientX, e.clientY); if (i < 0) fit(); });
cv.addEventListener('wheel', (e) => { e.preventDefault(); if (!ready) return; const d = e.deltaY * (e.deltaMode === 1 ? 30 : e.deltaMode === 2 ? 300 : 1) * (wheelFlip && !e.ctrlKey ? -1 : 1); roll(Math.max(-120, Math.min(120, d)) * (e.ctrlKey ? 0.01 : 0.0022), e.clientX, e.clientY); }, { passive: false });

const KEYS = [
  ['Right-drag', 'Turn'], ['Middle-drag', 'Move (or Ctrl+right-drag)'], ['Wheel', 'Zoom at the pointer'], ['Click', 'Pick a part, and show the joint that moves it'], ['Section, on a picked part', 'Cut along the clicked face, then drag the arrow'], ['Drag a part', 'Move its joint'], ['Left-drag', 'Pick everything in a box, from an empty spot'], ['Alt+click', 'Pick through see-through parts'], ['Test ball, at the top', 'Drag one ball around to test a fit'],
  ['Space', 'Clear what is picked'], ['Y', 'Hide the part under the pointer'], ['Shift+Y', 'Show the hidden part under the pointer'], ['Hold Shift', 'See the hidden parts faintly'], [', and .', 'Last position, next position'], ['P', 'Play the joint, or stop it'], ['Shift+I', 'Isolate'], ['Double-click in the list', 'Open only that assembly or part. Esc goes back'], ['D', 'Draw on the part under the pointer, for Claude'], ['Shift+T', 'Fade, to see through a part'], ['Shift+X', 'Section view'], ['[', 'Measure. Then click faces, edges or corners'], ['F', 'Zoom to fit'], ['H', 'Hide all controls, or bring them back'], ['W', 'Zoom to a box you draw'], ['Z, Shift+Z', 'Zoom out, zoom in'], ['N', 'Look straight at a face, again to flip'],
  ['Shift+1, 2', 'Front, back'], ['Shift+3, 4', 'Left, right'], ['Shift+5, 6', 'Top, bottom'], ['Shift+7', 'Isometric'], ['Arrows', 'Turn 15°, with Shift 90°'], ['Ctrl+Z', 'Undo a hide, a show or a move'], ['Alt+C', 'Search parts'], ['Esc', 'Leave a tool'],
];
const FINGERS = [
  ['One finger', 'Turn'], ['Push a panel down', 'Close it. A pill keeps its place'], ['Two fingers', 'Move and zoom'], ['Tap a part', 'Pick it, and show what moves it'], ['Hold a part, then drag', 'Move it'], ['Hold, then let go', 'Draw on that part, and more'], ['Tap twice', 'Zoom to a part, or fit everything from an empty spot'], ['Only, in the parts list', 'Open just that assembly'], ['Test ball, in the menu', 'Drag one ball around to test a fit'],
];
function keysHelp() {
  $('keylist').replaceChildren(...(touchy ? FINGERS : KEYS).flatMap(([k, t]) => { const a = document.createElement('dt'), b = document.createElement('dd'); a.textContent = k; b.textContent = t; return [a, b]; })); $('k-turn').hidden = touchy;
  $('k-gfx').textContent = `Graphics: ${chipName || 'not known'}. ${rate ? `${Math.min(240, Math.round(rate))} pictures a second in the last movement, ` : ''}speed step ${low} of ${GEARS.length - 1}. Viewer from ${MADE}${lean ? `, ${slim ? 'light copy' : 'full shapes'}, detail ${lean}, ${kinds.filter((k) => k.plain).length} parts in full${nigh.off1 || burnt || stops ? ' (limited)' : ''}, ${cv.width} by ${cv.height}` : ''}${stops ? `, stopped ${stops} times` : ''}${fell ? `, ${fell} of them in a movement` : ''}.`;
}
$('k-title').textContent = touchy ? 'Gestures' : 'Shortcuts';
const SIDES = { Digit1: 'front', Digit2: 'back', Digit3: 'left', Digit4: 'right', Digit5: 'top', Digit6: 'bottom', Digit7: 'isometric' };
addEventListener('keydown', (e) => {
  if (!ready) return; const typing = e.target.matches?.('textarea,input:not([type=range]):not([type=checkbox])'), c = e.code, sh = e.shiftKey, cmd = e.ctrlKey || e.metaKey; let used = true;
  if (typing) { if (c === 'Escape') { if ($('search').value) { $('search').value = ''; fillTree(); } else cv.focus(); } return; }
  if (e.target.matches?.('input') && c.startsWith('Arrow')) return; if (e.target.matches?.('button') && (c === 'Space' || c === 'Enter')) return;
  if (D && (c === 'Escape' || (cmd && c === 'KeyZ'))) { e.preventDefault(); return c === 'Escape' ? shutPen() : inkUndo(); }
  const arrow = { ArrowLeft: [1, -1], ArrowRight: [1, 1], ArrowUp: [0, -1], ArrowDown: [0, 1] }[c];
  if (cmd && c === 'KeyZ' && !sh) back();
  else if (arrow && cmd) { const [r, u] = qrows(cam.q), v = 40 * cam.s; cam.at = add(cam.at, arrow[0] ? r : u, arrow[0] ? -arrow[1] * v : arrow[1] * v); redraw(); }
  else if (cmd) return;
  else if (arrow) step(arrow[0], arrow[1] * (sh ? 90 : 15));
  else if (e.altKey && c === 'KeyC') { document.body.classList.remove('nopanel'); $('search').focus(); }
  else if (e.altKey) return;
  else if (sh && SIDES[c]) look(SIDES[c]);
  else if (c === 'KeyY') sh ? unhide() : hide(under());
  else if (c === 'KeyD' && !sh && !noNotes) { if (!D) { const i = under().at(-1) ?? -1, h = i >= 0 && i === pointed() ? hit(i, ptr.x, ptr.y) : null; penOn(i, h && unmove(parts[i].m, add(h.at, parts[i].push, -explode))); } }
  else if ((c === 'Comma' || c === 'Period') && joints.length) goState(stateAt + (c === 'Period' ? 1 : byHand ? 0 : -1));
  else if (c === 'KeyP' && !sh && acts >= 0) play(acts);
  else if (c === 'KeyI' && sh) isolate(target());
  else if (c === 'KeyT' && sh) fade(target());
  else if (c === 'KeyX' && sh) toggleCut();
  else if (c === 'KeyZ') { fly((() => { const s = cam.s * (sh ? 0.8 : 1.25); return { s }; })()); }
  else if (c === 'KeyF' && !sh) fit();
  else if (c === 'KeyH' && !sh) setBare(!document.body.classList.contains('bare'));
  else if (c === 'KeyN' && !sh) normalTo();
  else if (c === 'KeyW' && !sh) { zoomBox = true; cv.style.cursor = 'zoom-in'; hint('Drag a box to zoom into'); }
  else if (c === 'BracketLeft') setMeasure(!measuring);
  else if (e.key === '?') { keysHelp(); card('p-keys', 'b-keys'); }
  else if (c === 'Space') { if (measuring) { things = []; measured(); } picked.clear(); mate(-1); changed(); }
  else if (c === 'Escape') { if (!$('menu').hidden) $('menu').hidden = true; else if (zoomBox) { zoomBox = false; cv.style.cursor = ''; } else if (document.body.classList.contains('bare')) setBare(false); else if (measuring) setMeasure(false); else if (massing) setMass(false); else if (!$('p-keys').hidden || !$('p-states').hidden) closeCards(); else if (picked.size || acts >= 0) { picked.clear(); mate(-1); changed(); } else if (isolated) leave(); else if (cut.on) setCut(false); }
  else used = false;
  if (used) e.preventDefault();
});
addEventListener('keydown', (e) => { if (e.key === 'Shift' && ready && !e.ctrlKey && !e.metaKey && !e.altKey && !e.target.matches?.('textarea,input:not([type=range]):not([type=checkbox])')) peeking(true); else if (e.key !== 'Shift' && !peek) clearTimeout(peekDue); });
addEventListener('keyup', (e) => { if (e.key === 'Shift') peeking(false); }); addEventListener('blur', () => peeking(false));
addEventListener('pointerdown', (e) => { if (!$('menu').contains(e.target)) $('menu').hidden = true; }, true);
// After a mouse click on a button the keys go back to the model, so Space and Y work at once.
addEventListener('click', (e) => { if (e.detail && e.target.closest?.('button,.node') && !e.target.closest('#st-open') && !document.activeElement?.matches('textarea')) cv.focus({ preventScroll: true }); });
$('b-fit').onclick = fit; $('b-iso').onclick = () => look('isometric'); $('b-section').onclick = () => press('section', toggleCut); $('b-measure').onclick = () => press('measure', () => setMeasure(true)); $('b-mass').onclick = () => press('mass', () => setMass(true)); $('i-mass').onclick = () => setMass(true); $('s-shut').onclick = () => shut('section'); $('i-fold').onclick = () => shut('part'); $('x-shut').onclick = () => closeCards(); $('b-bare').onclick = () => setBare(true); $('b-back').onclick = () => setBare(false);
$('ma-off').onclick = () => shut('mass'); $('ma-clear').onclick = () => { flats = []; picked.clear(); changed(); }; $('ma-tab').onclick = (e) => { const t = e.target.dataset.tab; if (!t || t === massTab) return; if (t === 'face' && info.format < 3) return hint('This model was made before faces were added. It needs a refresh first'); massTab = t; flats = []; paintMass(); redraw(); };
for (const [k, [, n]] of Object.entries(LEN)) { const o = document.createElement('option'); o.value = k; o.textContent = n; $('me-units').append(o); } for (const [k, n] of [['point', 'Position'], ['center', 'Center distance'], ['min', 'Min distance'], ['max', 'Max distance'], ['parallel', 'Parallel distance'], ['length', 'Length'], ['diameter', 'Diameter'], ['radius', 'Radius'], ['angle', 'Angle'], ['area', 'Surface area']]) { const o = document.createElement('option'); o.value = k; o.textContent = n; $('me-type').append(o); }
$('me-type').onchange = () => { only1 = $('me-type').value; measured(); }; $('me-angle').value = turnUnit; $('me-angle').onchange = () => { turnUnit = $('me-angle').value; store.set('angle', turnUnit); measured(); };
 $('b-showall').onclick = showAll; $('me-off').onclick = () => (things.length ? shut('measure') : setMeasure(false)); $('me-clear').onclick = () => { things = []; measured(); }; $('me-units').onchange = () => setUnits($('me-units').value);
$('b-motion').onclick = () => { card('p-motion', 'b-motion'); paintMate(); }; $('jt-off').onclick = () => closeCards(); $('jt-reset').onclick = () => goState(0);
$('m-val').onpointerdown = () => { halt(); remember(); }; $('m-val').oninput = () => { halt(); set(acts, +$('m-val').value); }; $('m-play').onclick = () => play(acts); $('m-reset').onclick = () => { remember(); const to = [...vals]; to[acts] = joints[acts].at; byHand = to.some((v, j) => Math.abs(v - goal(states[stateAt].values)[j]) > 1e-6); glide(to); paintStates(); }; $('m-off').onclick = () => { mate(-1); };
$('m-num').onfocus = () => $('m-num').select(); $('m-num').onchange = () => { const t = $('m-num').value.replace('−', '-'), n = parseFloat(t.replace(',', '.')); if (Number.isFinite(n)) { remember(); const to = [...vals]; to[acts] = clampTo(acts, joints[acts].type === 'slide' && (/in|"/.test(t) || (!mm && !/mm/.test(t))) ? n * 25.4 : n); byHand = true; glide(to); paintStates(); } $('m-num').blur(); paintMate(); }; $('m-num').onkeydown = (e) => { if (e.key === 'Enter') $('m-num').blur(); };
$('st-open').onclick = () => { if (phone()) sheet(''); card('p-states', 'st-open'); if (!$('p-states').hidden) $('st-new').focus(); }; $('st-save').onsubmit = (e) => { e.preventDefault(); saveState(); };
$('b-explode').onclick = () => card('p-explode', 'b-explode'); $('b-keys').onclick = () => { keysHelp(); card('p-keys', 'b-keys'); }; $('k-off').onclick = () => closeCards(); $('s-off').onclick = () => setCut(false);
$('b-edges').setAttribute('aria-pressed', edges); $('b-edges').onclick = () => { edges = !edges; store.set('edges', edges); $('b-edges').setAttribute('aria-pressed', edges); redraw(); };
$('d-menu').onclick = () => sheet(sheetNow === 'parts' ? '' : 'menu'); $('d-views').onclick = () => sheet('views'); $('p-off').onclick = () => sheet(''); $('d-all').onclick = showAll; $('b-undo').onclick = back;
$('i-more').onclick = () => { const on = $('info').classList.toggle('more'); $('i-more').setAttribute('aria-expanded', on); };
$('looks').append(...['Isometric', 'Front', 'Right', 'Top', 'Back', 'Left', 'Bottom'].map((n) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = n === 'Isometric' ? '3D' : n; b.setAttribute('aria-label', n); b.onclick = () => look(n.toLowerCase()); return b; }));
// In the menu sheet, a switch leaves the sheet open, and everything else closes it.
$('bar').addEventListener('click', (e) => { const b = e.target.closest('button'); if (phone() && b && !['b-edges', 'b-units', 'b-panel', 'b-undo'].includes(b.id) && sheetNow === 'menu') sheet(''); });
$('b-panel').onclick = () => { if (phone()) return sheet('parts'); document.body.classList.toggle('nopanel'); store.set('panel', !document.body.classList.contains('nopanel')); };
function setUnits(u) { len = u; mm = u.endsWith('m'); store.set('mm', mm); store.set('len', u); $('u-now').textContent = u; if (measuring) { const h = factHeld; measured(); factHeld = h; paintMeasure(); } if (massing) paintMass(); paintInfo(); paintCut(); paintMate(); listStates(); paintStates(); paintSim(true); redraw(); }
$('b-units').onclick = () => setUnits(mm ? 'in' : 'mm');
$('x-amt').oninput = () => { explode = $('x-amt').value / 100; $('b-explode').setAttribute('aria-pressed', true); lively = true; redraw(true); if (cut.on) clashSoon(); }; $('x-off').onclick = () => { explode = 0; slide($('x-amt'), 0); closeCards(); redraw(true); if (cut.on) clashSoon(); };
$('s-cut').oninput = () => { cut.d = cutSpan[0] + ($('s-cut').value / 1000) * (cutSpan[1] - cutSpan[0]); paintCut(); lively = true; redraw(); };
$('i-cut').onclick = () => cutHere();
$('s-flip').onclick = () => setCut(true, cut.n.map((v) => -v), -cut.d, cut.at);
$('axes').onclick = (e) => { const a = e.target.dataset.axis; if (a) setCut(true, [0, 1, 2].map((k) => (k === +a ? (a === '1' ? -1 : 1) : 0))); };
$('i-hide').onclick = () => hide([...picked]); $('i-iso').onclick = () => isolate([...picked]); $('i-ghost').onclick = () => fade([...picked]); $('i-zoom').onclick = () => fly(fitTo([...picked]));
$('search').oninput = fillTree; $('k-wheel').checked = wheelFlip; $('k-wheel').onchange = () => { wheelFlip = $('k-wheel').checked; store.set('wheel', wheelFlip); };
$('showfresh').onclick = () => { picked.clear(); freshParts.forEach((i) => picked.add(i)); changed(); fly(fitTo(freshParts)); };
function size() { dpr = Math.min(lean === 1 && !stops ? 2.5 : 2, devicePixelRatio || 1); W = Math.max(1, innerWidth); H = Math.max(1, innerHeight); redraw(true); }
addEventListener('resize', size);
cv.addEventListener('webglcontextlost', (e) => {
  e.preventDefault(); mass = null; if (!ready) return; const seen1 = !document.hidden && performance.now() - backAt > 3000; saveView(); ended('picture stopped'); setTimeout(report, 1500); ready = false; easel.n = 0; easel.sync = null; for (const k of kinds) dropCloser(k, true); if (lean && seen1) { stops++; tally.set('stops', stops); } 
  gone = () => { clearTimeout(stopped); $('l-text').textContent = 'Getting the picture back'; $('l-bar').style.width = '0'; stopped = setTimeout(() => { if (ready) return; $('load').hidden = false;
    // It opens again by itself, but not over and over.
    stopped = setTimeout(() => { if (ready) return; if (lean && store.get('again', 0) < Date.now() - 6e4) { store.set('again', Date.now()); living(true); return location.reload(); } store.set('opening', Math.min(3, tried + 1)); $('l-text').textContent = 'The picture stopped. Tap to open it again'; $('load').style.pointerEvents = 'auto'; $('load').onclick = () => location.reload(); }, 3500); }, 300); };
  if (!document.hidden) gone();
}); matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => { readPaper(); redraw(); }); new MutationObserver(() => { readPaper(); redraw(); }).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme', 'class', 'style'] }); cv.addEventListener('webglcontextrestored', () => { clearTimeout(stopped); if (!kinds.length) return; $('load').hidden = true; kinds.forEach((k) => { k.many = [0, 0, 0]; }); pickBuf.w = 0; pickBuf.f = null; ballBuf = null; gone = null; for (const m of own.meshes) m.gpu = null; for (const x of ['f', 'c', 'd', 'mf', 'mt', 'p', 'sync', 'last']) easel[x] = null; easel.shown = false; setupGL(); ready = true; size(); if (!nigh.ready && lean < 2) refine(); else closerSoon(); });

// ---------------------------------------------------------------- clashes
// While a section is open, the parts that it cuts are checked against each other in the plane of the cut.
let clash = store.get('clash', true), clashes = [], clashDue = 0, clashRun = 0, clashBusy = false, clashOpen = false, clashFits = false;
const clashing = () => cut.on && clash && explode === 0;
function clashSoon() { clashRun++; clearTimeout(clashDue); clashBusy = clashing(); if (!clashBusy) { if (clashes.length) { clashes = []; redraw(); } return paintClash(); } clashes.fresh = false; clashDue = setTimeout(findClashes, 200); }
// Where a part meets the plane, as directed pieces of line with its material on one side: u0, w0, u1, w1.
function slice(i, n, d, u, w) {
  const p = parts[i], k = kinds[p.kind], m = p.m, t = m.slice(9), N = [0, 3, 6].map((c) => m[c] * n[0] + m[c + 1] * n[1] + m[c + 2] * n[2]), D = d - dot(n, t), U = [0, 3, 6].map((c) => m[c] * u[0] + m[c + 1] * u[1] + m[c + 2] * u[2]), Z = [0, 3, 6].map((c) => m[c] * w[0] + m[c + 1] * w[1] + m[c + 2] * w[2]), u0 = dot(u, t), w0 = dot(w, t);
  const P = k.pos, s = k.s, far = new Float32Array(k.v), a = N[0] * s, b = N[1] * s, c = N[2] * s, e = dot(N, k.lo) - D; for (let v = 0, o = 0; v < k.v; v++, o += 4) far[v] = P[o] * a + P[o + 1] * b + P[o + 2] * c + e;
  const X = k.idx, out = [], point = (g, h) => { const f = far[g] / (far[g] - far[h]), q = [0, 1, 2].map((r) => k.lo[r] + s * (P[g * 4 + r] + (P[h * 4 + r] - P[g * 4 + r]) * f)); out.push(u0 + dot(U, q), w0 + dot(Z, q)); };
  for (let o = 0; o < X.length; o += 3) {
    const x = X[o], y = X[o + 1], z = X[o + 2], A = far[x] >= 0, B = far[y] >= 0, C = far[z] >= 0; if (A === B && B === C) continue;
    if (A !== B && A !== C) { if (A) { point(x, y); point(x, z); } else { point(x, z); point(x, y); } } else if (B !== A && B !== C) { if (B) { point(y, z); point(y, x); } else { point(y, x); point(y, z); } } else if (C) { point(z, x); point(z, y); } else { point(z, y); point(z, x); }
  }
  const S = new Float64Array(out), lo = [1e9, 1e9], hi = [-1e9, -1e9]; for (let o = 0; o < S.length; o++) { const c1 = o & 1; if (S[o] < lo[c1]) lo[c1] = S[o]; if (S[o] > hi[c1]) hi[c1] = S[o]; } return { i, S, lo, hi };
}
// The area that two cuts share, row by row. Rows run through the middle between corners, so a thin sliver is not stepped over.
function shared(A, B) {
  const lo = [0, 1].map((c) => Math.max(A.lo[c], B.lo[c])), hi = [0, 1].map((c) => Math.min(A.hi[c], B.hi[c])); if (hi[0] - lo[0] < 0.04 || hi[1] - lo[1] < 0.04) return null;
  const near = (S) => { const out = []; for (let o = 0; o < S.length; o += 4) if (Math.max(S[o + 1], S[o + 3]) > lo[1] && Math.min(S[o + 1], S[o + 3]) < hi[1]) out.push(o); return out; }, a = near(A.S), b = near(B.S); if (!a.length || !b.length) return null;
  const ys = new Set([lo[1], hi[1]]); for (let r = 1; r < 48; r++) ys.add(lo[1] + ((hi[1] - lo[1]) * r) / 48); for (const [S, l] of [[A.S, a], [B.S, b]]) for (const o of l) for (const y of [S[o + 1], S[o + 3]]) if (y > lo[1] && y < hi[1] && ys.size < 900) ys.add(Math.round(y * 1e3) / 1e3);
  const Y = [...ys].sort((x, y) => x - y), rows = []; for (let r = 1; r < Y.length; r++) if (Y[r] - Y[r - 1] > 1e-4) rows.push([(Y[r] + Y[r - 1]) / 2, Y[r - 1], Y[r]]); if (!rows.length) return null;
  const fill = (S, l) => { const at = rows.map(() => []); for (const o of l) { const up = S[o + 3] > S[o + 1], y0 = up ? S[o + 1] : S[o + 3], y1 = up ? S[o + 3] : S[o + 1]; let f = 0, g = rows.length; while (f < g) { const h = (f + g) >> 1; if (rows[h][0] < y0) f = h + 1; else g = h; } for (; f < rows.length && rows[f][0] < y1; f++) at[f].push([S[o] + ((S[o + 2] - S[o]) * (rows[f][0] - S[o + 1])) / (S[o + 3] - S[o + 1]), up ? 1 : -1]); } return at.map((x) => { x.sort((p, q) => p[0] - q[0]); const out = []; let c = 0, from = 0; for (const [v, s] of x) { const was = c; c += s; if (!was && c) from = v; else if (was && !c && v - from > 1e-6) out.push([from, v]); } return out; }); };
  const FA = fill(A.S, a), FB = fill(B.S, b), strips = []; let area = 0; const l2 = [1e9, 1e9], h2 = [-1e9, -1e9];
  rows.forEach(([, y0, y1], r) => { for (const [p, q] of FA[r]) for (const [s, t] of FB[r]) { const x0 = Math.max(p, s), x1 = Math.min(q, t); if (x1 - x0 < 0.03) continue; area += (x1 - x0) * (y1 - y0); strips.push([x0, y0, x1, y1]); l2[0] = Math.min(l2[0], x0); h2[0] = Math.max(h2[0], x1); l2[1] = Math.min(l2[1], y0); h2[1] = Math.max(h2[1], y1); } });
  if (!strips.length || area < 0.05) return null; const size = [h2[0] - l2[0], h2[1] - l2[1]], xs = new Set(); for (let c = 0; c < 48; c++) xs.add(l2[0] + (size[0] * (c + 0.5)) / 48); for (const s of strips) if (xs.size < 160) xs.add(Math.round((s[0] + s[2]) * 50) / 100);
  // How deep it goes: the widest place, taken as the shorter of its reach along the row and across the rows.
  let deep = 0; for (const x of xs) { let run = [], top = -1e9; const end = () => { if (run.length) { const tall = run.at(-1)[3] - run[0][1]; for (const s of run) deep = Math.max(deep, Math.min(tall, s[2] - s[0])); } run = []; }; for (const s of strips) if (s[0] <= x && s[2] >= x) { if (s[1] - top > 1e-6) end(); run.push(s); top = s[3]; } end(); }
  return deep < 0.05 ? null : { strips, area, deep, size, mid: [(l2[0] + h2[0]) / 2, (l2[1] + h2[1]) / 2] };
}
async function findClashes() {
  const run = ++clashRun, n = cut.n, d = cut.d, u = unit(cross(n, views.axes.slice().sort((a, b) => Math.abs(dot(a, n)) - Math.abs(dot(b, n)))[0])), w = cross(n, u), cuts = [], found = []; let t = performance.now();
  const breathe = async () => { if (performance.now() - t < 14) return true; await new Promise((f) => setTimeout(f)); t = performance.now(); return run === clashRun; };
  for (let i = 0; i < parts.length; i++) { if (!seen(i) || parts[i].side === 'was') continue; let lo = 1e9, hi = -1e9; for (const c of parts[i].corners) { const v = dot(c, n); if (v < lo) lo = v; if (v > hi) hi = v; } if (lo >= d || hi <= d) continue; const c = slice(i, n, d, u, w); if (c.S.length) cuts.push(c); if (!(await breathe())) return; }
  cuts.sort((a, b) => a.lo[0] - b.lo[0]);
  for (let a = 0; a < cuts.length; a++) for (let b = a + 1; b < cuts.length && cuts[b].lo[0] < cuts[a].hi[0]; b++) { if (cuts[b].lo[1] >= cuts[a].hi[1] || cuts[b].hi[1] <= cuts[a].lo[1]) continue; const s = shared(cuts[a], cuts[b]); if (s) found.push({ a: cuts[a].i, b: cuts[b].i, ...s }); if (!(await breathe())) return; }
  if (run !== clashRun) return; const to = (x, y) => add(add(n.map((v) => v * d), u, x), w, y);
  // Threads are drawn as plain rods and holes, so a screw always overlaps its nut a little. Those are listed apart.
  const small = (c) => c.deep < 0.3 || (c.deep < 0.9 && [c.a, c.b].some((i) => FITS.test(parts[i].name.split('.').pop().replace(/_/g, ' ') + ' ' + parts[i].title)));
  clashes = found.map((c) => ({ ...c, at: to(...c.mid), fit: small(c) })).sort((a, b) => a.fit - b.fit || b.deep - a.deep); clashes.fresh = true; clashBusy = false; clashes.tri = [false, true].map((fit) => { const tri = []; for (const c of clashes) if (c.fit === fit) for (const [x0, y0, x1, y1] of c.strips) { const q = [to(x0, y0), to(x1, y0), to(x1, y1), to(x0, y1)]; for (const v of [0, 1, 2, 0, 2, 3]) tri.push(...q[v]); } return tri; }); redraw(); paintClash();
}
function drawClash() {
  if (!clashing() || !clashes.fresh || !clashes.tri || !(clashes.tri[0].length || clashFits)) return;  const P = prog.flat || (prog.flat = flat()); uniforms(P); gl.bindVertexArray(null);
  if (clashes.vao === undefined || clashes.gl !== gl) { const shape = new Float32Array(clashFits ? clashes.tri.flat() : clashes.tri[0]); clashes.gl = gl; clashes.many = shape.length / 3; clashes.vao = gl.createVertexArray(); gl.bindVertexArray(clashes.vao); const b = gl.createBuffer(); junk.push(['deleteBuffer', b], ['deleteVertexArray', clashes.vao]); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, shape, gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0); }
  gl.bindVertexArray(clashes.vao); gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(-2, -8); gl.drawArrays(gl.TRIANGLES, 0, clashes.many); gl.disable(gl.POLYGON_OFFSET_FILL); gl.bindVertexArray(null);
}
const FITS = /screw|bolt|nut\b|nuts\b|insert|thread|rivet|bearing|shcs|bhcs|fhcs|\btap|standoff|stud|bushing|shaft|axle|\bpin\b|dowel/i;
const flat = () => build(`#version 300 es
precision highp float; layout(location=0) in vec3 p; uniform vec3 R0,R1,R2,at; uniform vec4 fit; void main(){ vec3 d=p-at; gl_Position=vec4(dot(R0,d)*fit.x,dot(R1,d)*fit.y,-dot(R2,d)*fit.z-fit.w,1.); }`, `#version 300 es
precision highp float; out vec4 o; void main(){ o=vec4(.93,.07,.16,1.); }`);
// Copies of one part that touch copies of another count as one line.
function paintClash() {
  if ($('p-section').hidden) return; const real = clashes.filter((c) => !c.fit), fits = clashes.length - real.length, sw = $('s-clash'); sw.checked = clash; const many = new Map(); for (const c of clashes) { const key = c.fit + ' ' + [parts[c.a].kind, parts[c.b].kind].sort().join(); if (!many.has(key)) many.set(key, []); many.get(key).push(c); }
  $('s-said').textContent = !clash ? '' : explode ? 'Put the parts back together to check' : clashBusy && !clashes.length ? 'Checking' : real.length ? `${real.length} ${real.length === 1 ? 'place' : 'places'} in this cut where parts overlap` : 'No clashes in this cut'; if (clash && slim && real.length) $('s-said').textContent += '. The shapes are simplified here, so check overlaps under 1 mm on a computer';
  const list = [...many.values()].filter((g) => !g[0].fit || clashFits), row = (g) => { const c = g[0], b = el('button', '', el('span', '', `${label(c.a)} and ${label(c.b)}`), el('em', '', g.length > 1 ? `${g.length} places` : `${tell1(c.deep, 'len')} deep`)); b.title = [c.a, c.b].map((i) => parts[i].path.map(plain).join(' / ')).join('\n'); let at = 0; b.onclick = () => { const q = g[at++ % g.length]; picked.clear(); picked.add(q.a); picked.add(q.b); changed(); fly({ q: Math.abs(dot(cut.n, qrows(cam.q)[2])) > 0.35 ? cam.q : qfrom(cut.n, views.axes.filter((a) => Math.abs(dot(a, cut.n)) < 0.7)[0]), at: q.at, s: Math.max(...q.size, 12) / 110 }); }; return b; };
  $('s-list').hidden = !clash || !clashes.length; $('s-list').replaceChildren(...list.slice(0, clashOpen ? 200 : 6).map(row)); if (list.length > 6 && !clashOpen) { const b = el('button', 'link', `Show all ${list.length}`); b.onclick = () => { clashOpen = true; paintClash(); }; $('s-list').append(b); }
  if (fits) { const b = el('button', 'link', clashFits ? 'Hide threads and tight fits' : `Show ${fits} ${fits === 1 ? 'thread or tight fit' : 'threads and tight fits'}`); b.onclick = () => { clashFits = !clashFits; clashes.vao = undefined; paintClash(); redraw(); }; $('s-list').append(b); }
}
$('s-clash').onchange = () => { clash = $('s-clash').checked; store.set('clash', clash); clashSoon(); };

// ---------------------------------------------------------------- balls
// Game balls that the viewer draws itself: a robot full of them, a shot that empties it, and one ball to drag around for a fit check.
// They are no parts of the design. info.fuel says how large they are, where they lie and which way they leave.
const BR = () => (info.fuel?.d || 150) / 2, YELLOW = '#f2c418', rgbOf = (c) => [1, 3, 5].map((j) => parseInt(c.slice(j, j + 2), 16) / 255);
let feed = null, gateRoad = null, fuel = [], one = null, load = '', beatAt = 0, walls = null, near1 = [], shot = null, still = 0, floorZ = 0;
// Which joint with end stops carries a part. Rollers that only spin count as standing still, because a spinning roller fills the same space.
const holder = (j) => { for (let n = 0; j >= 0 && n < 50; n++) { const l = leadOf(j); if (l >= 0 && (joints[l].limit || joints[l].type === 'slide')) return j; j = joints[j].parent; } return -1; };
// How far it is to the nearest surface, on a grid around everything that moves as one. Each cell knows the nearest of many points on the surfaces.
function gridOf(list, lo, hi, C = 11) {
  const n = [0, 1, 2].map((k) => Math.max(2, Math.ceil((hi[k] - lo[k]) / C))), N = n[0] * n[1] * n[2], at = new Int32Array(N).fill(-1), own = new Int16Array(N), P3 = new Float32Array(N * 3), far = new Float32Array(N).fill(1e9), nx = n[0], nxy = n[0] * n[1], h = 7;
  let mine = -1; const put = (x, y, z) => {
    const i = ((x - lo[0]) / C) | 0, j = ((y - lo[1]) / C) | 0, k = ((z - lo[2]) / C) | 0; if (x < lo[0] || y < lo[1] || z < lo[2] || i >= n[0] || j >= n[1] || k >= n[2]) return;
    const c = i + nx * j + nxy * k, d = (x - lo[0] - (i + 0.5) * C) ** 2 + (y - lo[1] - (j + 0.5) * C) ** 2 + (z - lo[2] - (k + 0.5) * C) ** 2; if (d < far[c]) { far[c] = d; at[c] = c; own[c] = mine; P3[c * 3] = x; P3[c * 3 + 1] = y; P3[c * 3 + 2] = z; }
  };
  for (const i of list) {
    const p = parts[i], K = kinds[p.kind], k = K.plain ? { ...K.plain, s: K.s, lo: K.lo } : K, m = p.m0; mine = p.j ?? -1; let lv = 0; while (lv + 1 < k.tris.length && 2 ** CELLS[lv + 1] * k.s < 3) lv++;
    const X = k.tris[lv], P = k.pos, W3 = new Float32Array(k.v * 3); for (let v = 0; v < k.v; v++) { const a = k.lo[0] + P[v * 4] * k.s, b = k.lo[1] + P[v * 4 + 1] * k.s, c = k.lo[2] + P[v * 4 + 2] * k.s; W3[v * 3] = m[0] * a + m[3] * b + m[6] * c + m[9]; W3[v * 3 + 1] = m[1] * a + m[4] * b + m[7] * c + m[10]; W3[v * 3 + 2] = m[2] * a + m[5] * b + m[8] * c + m[11]; }
    for (let t = 0; t < X.length; t += 3) {
      let a = X[t] * 3, b = X[t + 1] * 3, c = X[t + 2] * 3; const L = (p, q) => Math.hypot(W3[p] - W3[q], W3[p + 1] - W3[q + 1], W3[p + 2] - W3[q + 2]); let ab = L(a, b), bc = L(b, c), ca = L(c, a);
      if (bc >= ab && bc >= ca) { [a, b, c] = [b, c, a]; ab = bc; } else if (ca >= ab) { [a, b, c] = [c, a, b]; ab = ca; } if (ab < h * 0.6) { put(W3[a], W3[a + 1], W3[a + 2]); continue; }
      const ux = W3[b] - W3[a], uy = W3[b + 1] - W3[a + 1], uz = W3[b + 2] - W3[a + 2], vx = W3[c] - W3[a], vy = W3[c + 1] - W3[a + 1], vz = W3[c + 2] - W3[a + 2], tall = Math.hypot(uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx) / (ab || 1), rows = Math.ceil(tall / h);
      for (let r = 0; r <= rows; r++) { const w = rows ? r / rows : 0, many = Math.ceil((ab * (1 - w)) / h); for (let q = 0; q <= many; q++) { const u = many ? (q / many) * (1 - w) : 0; put(W3[a] + ux * u + vx * w, W3[a + 1] + uy * u + vy * w, W3[a + 2] + uz * u + vz * w); } }
    }
  }
  const near = []; for (let k = -1; k < 2; k++) for (let j = -1; j < 2; j++) for (let i = -1; i < 2; i++) if (k < 0 || (!k && (j < 0 || (!j && i < 0)))) near.push([i, j, k, i + nx * j + nxy * k]);
  for (const s of [1, -1]) for (let r = 0; r < N; r++) {
    const c = s > 0 ? r : N - 1 - r, i = c % nx, j = ((c / nx) | 0) % n[1], k = (c / nxy) | 0, x = lo[0] + (i + 0.5) * C, y = lo[1] + (j + 0.5) * C, z = lo[2] + (k + 0.5) * C; let best = far[c], who = at[c];
    for (const [di, dj, dk, o] of near) { const a = i + s * di, b = j + s * dj, e = k + s * dk; if (a < 0 || b < 0 || e < 0 || a >= n[0] || b >= n[1] || e >= n[2]) continue; const w = at[c + s * o]; if (w < 0 || w === who) continue; const d = (P3[w * 3] - x) ** 2 + (P3[w * 3 + 1] - y) ** 2 + (P3[w * 3 + 2] - z) ** 2; if (d < best) { best = d; who = w; } }
    far[c] = best; at[c] = who;
  }
  return { lo, C, n, nx, nxy, at, P3, own };
}
// The surface points nearest to a place, one for each way that something is near.
const hitsAt = new Int32Array(8);
function nearSpot(G, p, reach, use) {
  const x = (p[0] - G.lo[0]) / G.C - 0.5, y = (p[1] - G.lo[1]) / G.C - 0.5, z = (p[2] - G.lo[2]) / G.C - 0.5, i = Math.floor(x), j = Math.floor(y), k = Math.floor(z); if (i < 0 || j < 0 || k < 0 || i + 1 >= G.n[0] || j + 1 >= G.n[1] || k + 1 >= G.n[2]) return 1e9;
  let many = 0, least = 1e9; for (let c = 0; c < 8; c++) { const w = G.at[i + (c & 1) + G.nx * (j + ((c >> 1) & 1)) + G.nxy * (k + (c >> 2))]; let old = w < 0; for (let q = 0; q < many && !old; q++) old = hitsAt[q] === w; if (old) continue; hitsAt[many++] = w; const a = p[0] - G.P3[w * 3], b = p[1] - G.P3[w * 3 + 1], e = p[2] - G.P3[w * 3 + 2], d = Math.sqrt(a * a + b * b + e * e); if (d < least) least = d; if (use && d < reach && d > 1e-6) use(a / d, b / d, e / d, d, G.own[w]); } return least;
}
function buildWalls() {
  if (walls?.of === parts) return walls; const F = info.fuel, R = BR(), pad = 2.4 * R, groups = new Map(), lo = F.lo.map((v) => v - pad), hi = F.hi.map((v) => v + pad); for (const p of [...(F.path || []), ...(F.intake?.path || []).filter((p) => p.at(-2) < F.hi[1] + pad)]) { const q = p.length > 2 ? p : [0, ...p]; for (let k = p.length > 2 ? 0 : 1; k < 3; k++) { lo[k] = Math.min(lo[k], q[k] - pad); hi[k] = Math.max(hi[k], q[k] + pad); } }
  parts.forEach((p, i) => { if (extra(i) || p.off !== undefined || p.rad < 7) return; const j = holder(p.j ?? -1); if (!groups.has(j)) groups.set(j, []); groups.get(j).push(i); });
  walls = { of: parts, list: [] }; gateRoad = null; for (const [j, list] of groups) {
    const a = [1e9, 1e9, 1e9], b = [-1e9, -1e9, -1e9]; for (const i of list) for (const c of parts[i].corners0) for (let k = 0; k < 3; k++) { a[k] = Math.min(a[k], c[k]); b[k] = Math.max(b[k], c[k]); } if (j < 0) for (let k = 0; k < 3; k++) { a[k] = Math.max(a[k], lo[k]); b[k] = Math.min(b[k], hi[k]); } else if (Math.max(b[0] - a[0], b[1] - a[1], b[2] - a[2]) < 25) continue;
    walls.list.push({ j, lead: leadOf(j), G: gridOf(list, a.map((v) => v - R - 14), b.map((v) => v + R + 14)) });
  }
  floorZ = Math.min(...parts.filter((p) => !p.only).flatMap((p) => p.corners0.map((c) => c[2]))); return walls;
}
const standing = (V) => walls.list.map((w) => ({ ...w, F: placeOf(w.j, V) }));
const free1 = (at, p) => { let d = 1e9; for (const w of at) d = Math.min(d, nearSpot(w.G, w.j < 0 ? p : unmove(w.F, p), 0)); return d; };
// How fast every turning roller turns now, so that its surface can carry the balls that it touches: its axis, a point on it, and radians a second.
function turning(V, spin) { const out = joints.map(() => null); if (spin?.length) joints.forEach((J, j) => { if (J.type !== 'turn' || J.fixed) return; let k = 1, l = j; for (let n = 0; joints[l].follow !== undefined && n < 50; n++) { k *= joints[l].ratio ?? 1; l = joints[l].follow; } const s = spin.find(([q]) => q === l); if (!s) return; const F = placeOf(j, V), w = (s[1] * k * Math.PI) / 180; out[j] = { p: move(F, J.point), w: swing(F, unit(J.axis)).map((v) => v * w) }; }); return out; }
// One small step in time. Balls are soft, so they push back a little at a time rather than bounce.
let press1 = 0;
function tickBalls(list, at, dt, o) {
  const R = BR(), D = 2 * R, touch = (b, a, c, e, d, soft, w, j) => {
    const s = (R - d) * soft; b.p[0] += a * s; b.p[1] += c * s; b.p[2] += e * s;
    // Foam grips: the ball tends to move along with the surface that it presses on, which moves if that is a roller.
    const T = o.turns?.[j]; let x = b.p[0] - b.q[0], y = b.p[1] - b.q[1], z = b.p[2] - b.q[2]; if (T) { const r0 = b.p[0] - a * d - T.p[0], r1 = b.p[1] - c * d - T.p[1], r2 = b.p[2] - e * d - T.p[2], q = T.w; x -= (q[1] * r2 - q[2] * r1) * dt; y -= (q[2] * r0 - q[0] * r2) * dt; z -= (q[0] * r1 - q[1] * r0) * dt; }
    const h = x * a + y * c + z * e; x -= h * a; y -= h * c; z -= h * e; const l = Math.hypot(x, y, z); if (l > 1e-9) { const g = Math.min(1, ((o.run ? (T ? sim.grip : sim.rub * 0.6) : T ? 1 : 0.25) * s) / l); b.p[0] -= x * g; b.p[1] -= y * g; b.p[2] -= z * g; } if (o.run && !o.turn && w.lead === o.sweep && o.sweep !== undefined) pushBack(o.run, b, [b.p[0] - a * d, b.p[1] - c * d, b.p[2] - e * d], [a, c, e], R - d);
    if (e > 0.3) b.down = true; if (w.lead === o.sweep && o.sweep !== undefined && R - d > press1) press1 = R - d; };
  for (const b of list) { b.q = [...b.p]; if (b.s !== undefined) continue; b.v[2] -= 9810 * dt; const l = Math.hypot(...b.v), f = l > 4000 && !b.out ? 4000 / l : 1; for (let k = 0; k < 3; k++) { b.v[k] *= f; b.p[k] += b.v[k] * dt; } b.down = false; }
  for (let n = 0; n < (feed ? FIRM : 4); n++) {
    o.turn = n;
    for (let i = 0; i < list.length; i++) for (let j = i + 1; j < list.length; j++) { const a = list[i], b = list[j]; if (a.out || b.out) continue; const x = b.p[0] - a.p[0], y = b.p[1] - a.p[1], z = b.p[2] - a.p[2], d2 = x * x + y * y + z * z; if (d2 >= D * D || d2 < 1e-6) continue; const d = Math.sqrt(d2), A = a.s === undefined, B = b.s === undefined, s = ((D - d) * 0.45 * (A && B ? 1 : 2)) / d; if (A) { a.p[0] -= x * s; a.p[1] -= y * s; a.p[2] -= z * s; if (z < -0.4 * d) a.down = true; } if (B) { b.p[0] += x * s; b.p[1] += y * s; b.p[2] += z * s; if (z > 0.4 * d) b.down = true; } }
    for (const b of list) { if (b.s !== undefined || b.out) continue; for (const w of at) { if (w.j < 0) nearSpot(w.G, b.p, R, (x, y, z, d, j) => touch(b, x, y, z, d, 0.4, w, j)); else nearSpot(w.G, unmove(w.F, b.p), R, (x, y, z, d, j) => { const g = swing(w.F, [x, y, z]); touch(b, g[0], g[1], g[2], d, 0.4, w, j); }); } if (o.lo) for (let k = 0; k < 3; k++) b.p[k] = Math.max(o.lo[k] + R, Math.min(o.hi[k] - R, b.p[k])); if (b.p[2] < floorZ + R) { b.p[2] = floorZ + R; b.down = true; } }
  }
  if ((!shot || shot.hold) && info.fuel?.path) { gateRoad ??= roadOf(info.fuel.path); const [a, c] = gateRoad.P, w = unit(add(c, a, -1)); if (gateRoad.flat) w[0] = 0; for (const b of list) { if (b.s !== undefined || Math.hypot(gateRoad.flat ? 0 : b.p[0] - a[0], b.p[1] - a[1], b.p[2] - a[2]) > 2.6 * R) continue; const f = dot(add(b.p, gateRoad.flat ? [b.p[0], a[1], a[2]] : a, -1), w); if (f > 0) b.p = add(b.p, w, -f); } }   // the kicker stands still, so nothing gets past it
  let fast = 0; for (const b of list) { if (b.s !== undefined) continue; for (let k = 0; k < 3; k++) b.v[k] = ((b.p[k] - b.q[k]) / dt) * (b.out ? 1 : b.down ? 0.975 : 0.998); fast = Math.max(fast, Math.hypot(...b.v)); } return fast;
}
// Fills the space: a ball goes into the lowest place that is free and can be reached, then they all settle, and what room is left is filled again.
function fillUp(V) {
  buildWalls(); const F = info.fuel, R = BR(), at = standing(V), S = 14, n = [0, 1, 2].map((k) => Math.max(1, Math.floor((F.hi[k] - F.lo[k] - 2 * R) / S) + 1)), spot = (i, j, k) => [F.lo[0] + R + i * S, F.lo[1] + R + j * S, F.lo[2] + R + k * S], open = new Uint8Array(n[0] * n[1] * n[2]), id = (i, j, k) => i + n[0] * (j + n[1] * k);
  for (let k = 0; k < n[2]; k++) for (let j = 0; j < n[1]; j++) for (let i = 0; i < n[0]; i++) open[id(i, j, k)] = free1(at, spot(i, j, k)) > R - 3 ? 1 : 0;
  let main = [], mark = 1; for (let s = 0; s < open.length; s++) { if (open[s] !== 1) continue; mark++; const pool = [s]; open[s] = mark; for (let q = 0; q < pool.length; q++) { const c = pool[q], i = c % n[0], j = ((c / n[0]) | 0) % n[1], k = (c / n[0] / n[1]) | 0; for (const [a, b, e] of [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]]) { const x = i + a, y = j + b, z = k + e; if (x < 0 || y < 0 || z < 0 || x >= n[0] || y >= n[1] || z >= n[2]) continue; const w = id(x, y, z); if (open[w] === 1) { open[w] = mark; pool.push(w); } } } if (pool.length > main.length) main = pool; }
  const spots = main.map((c) => spot(c % n[0], ((c / n[0]) | 0) % n[1], (c / n[0] / n[1]) | 0)).sort((a, b) => a[2] - b[2] || a[1] - b[1] || a[0] - b[0]), list = [], o = { lo: F.lo, hi: F.hi };
  for (let round = 0; round < 7; round++) { let more = 0; for (const p of spots) if (list.every((b) => (b.p[0] - p[0]) ** 2 + (b.p[1] - p[1]) ** 2 + (b.p[2] - p[2]) ** 2 > (2 * R - 4) ** 2)) { list.push({ p: [...p], v: [0, 0, 0] }); more++; } if (round && !more) break; for (let t = 0; t < 130; t++) tickBalls(list, at, 1 / 240, o); }
  // What only the box held up, over the intake's mouth say, falls out now and doesn't count.
  let kept = list; for (let t = 0; t < 300; t++) { tickBalls(kept, at, 1 / 240, {}); if (t % 20 === 19) kept = kept.filter((b) => b.p[2] > F.lo[2] + R - 12 && b.p[1] < F.hi[1] + R && b.p[1] > F.lo[1] - R); }
  for (const b of kept) b.v = [0, 0, 0]; return kept;
}
const loads = () => !!info.fuel?.pose; const fuelPose = () => states.findIndex((s) => !s.mine && s.scene === info.fuel.pose);
function busy1(f) { hint('Loading the balls', false, 9000); setTimeout(() => { f(); }, 60); }
function fillFuel(then) {
  const F = info.fuel, n = fuelPose(); if (n < 0) return; shot = feed = null; fuel = []; if (one) dropOne(); goState(n); busy1(() => { const S = states[n]; load = 'full'; if (F.intake) return takeIn(then); fuel = fillUp(goal(S.values)); fuel.full = fuel.length; hint(`${fuel.length} balls fit, by a settling estimate`, false, 4000); paintBalls(); strip = ''; paintStates(); redraw(); if (then) setTimeout(then, calm.matches ? 50 : 750); });
}
// The intake pulls balls in, lane beside lane, for as long as they still go in. A lane waits when the ball at its front would have to squeeze the ones inside too much.
const SQUEEZE = 0.05, FIRM = 8; function takeIn(then) {
  buildWalls(); const F = info.fuel, D1 = 2 * BR(), r = roadOf(F.intake.path), many = r.flat ? Math.max(1, Math.floor((F.hi[0] - F.lo[0] + 2) / D1)) : 1, gap = (F.hi[0] - F.lo[0]) / many; halt(); $('hint').hidden = true;
  feed = { t: 0, r, still: 0, then, lanes: Array.from({ length: many }, (_, n) => ({ x: r.flat ? F.lo[0] + gap * (n + 0.5) : 0, next: n % 2 ? 0.09 : 0 })), spin: spinOf(F.intake.spin), me: tween, done: 0 }; remember(); byHand = true; fuel.full = 0; paintBalls(); strip = ''; paintStates(); paintSim(true);
  if (calm.matches) { for (let n = 0; n < 60 * 16 && feed; n++) advance(1 / 60); redraw(); } else wake(true);
}
function stepFeed(dt) {
  const S = feed, r = S.r, R = BR(), D1 = 2 * R, v = info.fuel.intake.speed || 1200; S.t += dt; let moved = 0; for (const [j, w] of S.spin) vals[j] += w * dt;
  if (S.done) { S.done += dt; if (S.done > 0.9) endFeed(); return; }
  for (const L of S.lanes) {
    const mine1 = fuel.filter((b) => b.lane === L).sort((a, b) => b.s - a.s); let front = 1e9;
    for (const b of mine1) { const s = Math.min(b.s + v * dt, front - D1 * 0.97), p = onRoad(r, s, L.x); let worst = 0; for (const a of fuel) if (a.s === undefined) { const x = a.p[0] - p[0], y = a.p[1] - p[1], z = a.p[2] - p[2], d = Math.hypot(x, y, z); if (d < D1) { const ahead = onRoad(r, Math.min(r.all, s + 5), L.x); if ((ahead[1] - p[1]) * y + (ahead[2] - p[2]) * z + (ahead[0] - p[0]) * x >= 0 || s >= r.all - 5) worst = Math.max(worst, D1 - d); } }
      if (s > b.s && (worst < D1 * SQUEEZE || b.s < r.all * 0.3)) { moved += b.s > r.all * 0.45 ? s - b.s : 0; b.s = s; b.p = p; } front = b.s; if (b.s >= r.all) { const d = unit(add(r.P.at(-1), r.P.at(-2), -1)); b.v = d.map((x) => x * v); b.q = [...b.p]; delete b.s; delete b.lane; front = r.all + D1 * 0.6; } }
    L.next -= dt; const last = mine1.at(-1); if (L.next <= 0 && (!last || last.s === undefined || last.s > D1 * 1.02)) { fuel.push({ s: 0, lane: L, p: onRoad(r, 0, L.x), v: [0, 0, 0] }); L.next = 0.02; }
  }
  S.still = moved < v * dt * 0.08 ? S.still + dt : Math.max(0, S.still - dt * 2); if (S.still > 0.9 || S.t > 14) { S.done = 0.001; fuel = fuel.filter((b) => b.s === undefined); }
}
function endFeed() { setTimeout(() => { if (!shot) paintSim(true); }, 0);
  const F = info.fuel, R = BR(), then = feed.then; feed = null; fuel = fuel.filter((b) => b.s === undefined && b.p[2] > F.lo[2] + R - 12 && b.p[1] < F.hi[1] + R && b.p[1] > F.lo[1] - R); fuel.full = fuel.length; hint(`${fuel.length} balls fit, by an estimate with soft balls`, false, 5000); paintBalls(); strip = ''; paintStates(); if (then) setTimeout(then, 500);
}
function emptyFuel() { fuel = []; shot = feed = null; load = ''; halt(); paintBalls(); strip = ''; paintStates(); redraw(); }
// The way out: a line past the kicker and the drum. A ball keeps its place across the robot unless the line has all three numbers.
const spinOf = (l) => (l || []).map(([n, v]) => [joints.findIndex((j) => j.name === n), v]).filter(([j]) => j >= 0);
function roadOf(path) { const P = path.map((p) => (p.length > 2 ? p : [0, ...p])), flat = path[0].length < 3, len1 = [0]; for (let i = 1; i < P.length; i++) len1.push(len1[i - 1] + Math.hypot(...add(P[i], P[i - 1], -1))); return { P, flat, len1, all: len1.at(-1) }; }
function onRoad(r, s, x) { let i = 1; while (i < r.P.length - 1 && r.len1[i] < s) i++; const t = (s - r.len1[i - 1]) / (r.len1[i] - r.len1[i - 1]), p = add(r.P[i - 1], add(r.P[i], r.P[i - 1], -1), t); if (r.flat) p[0] = x; return p; }
function shootFuel() {
  if (!loads() || !info.fuel.path) return; if (shot || feed || seeking) return; if (load !== 'full' || !fuel.length) return again() || fillFuel(shootFuel); if (sim) begin = { of: parts, list: fuel.map((b) => ({ p: [...b.p], v: [...b.v] })), full: fuel.full, vals: [...vals] }; halt(); remember(); byHand = true; load = 'shot'; const F = info.fuel, name = (n) => joints.findIndex((j) => j.name === n);
  shot = { t: 0, gone: 0, all: fuel.length, road: roadOf(F.path), spin: spinOf(F.spin), sweep: F.sweep ? { j: name(F.sweep.joint), to: F.sweep.to, rate: 0 } : null, me: tween }; if (shot.sweep && shot.sweep.j < 0) shot.sweep = null; if (shot.sweep) shot.sweep.rate = (shot.sweep.to - vals[shot.sweep.j]) / 2.2; if (sim) { shot.run = newRun(); shot.run.way = begin.way ??= touchesOf(shot.road); } paintSim(true); wake(); paintBalls(); strip = ''; paintStates();
}
function stepShot(dt, at) {
  if (shot.run) return stepRun(dt); const S = shot, r = S.road, R = BR(), F = info.fuel, D = 2 * R; S.t += dt; for (const b of fuel) {
    if (b.s !== undefined) { const last = r.len1.at(-2), k = Math.max(0, Math.min(1, (b.s - last * 0.75) / (r.all - last * 0.75))), v = 900 + (Math.min(F.speed || 8000, 5000) - 900) * k * k; b.s += v * dt; if (b.s >= r.all) { const d = unit(add(r.P.at(-1), r.P.at(-2), -1)); b.p = onRoad(r, r.all, b.p[0]); b.v = d.map((x) => x * (F.speed || 8000)); b.out = 0.001; delete b.s; S.gone++; } else { const p = onRoad(r, b.s, b.p[0]), w = Math.max(0, 1 - (b.s - b.s0) / 110); b.p = add(p, b.off, w); if (r.flat) b.p[0] = p[0]; } continue; }
    if (b.out) { b.out += dt; continue; }
    const e = r.P[0], off = Math.hypot(r.flat ? 0 : b.p[0] - e[0], b.p[1] - e[1], b.p[2] - e[2]), dir = unit(add(r.P[1], e, -1)), past1 = dot(add(b.p, r.flat ? [b.p[0], e[1], e[2]] : e, -1), r.flat ? [0, dir[1], dir[2]] : dir);
    if ((off < R * 0.75 || (past1 > 0 && off < R * 1.6)) && !fuel.some((a) => a !== b && a.s !== undefined && a.s < D * 0.97 && Math.abs(a.p[0] - b.p[0]) < D * 0.9)) { b.s = Math.max(0, Math.min(r.len1[1], past1)); b.s0 = b.s; b.off = add(b.p, onRoad(r, b.s, b.p[0]), -1); }
  }
  fuel = Object.assign(fuel.filter((b) => !b.out || b.out < 1.6), { full: fuel.full, said: fuel.said });
  for (const [j, v] of S.spin) vals[j] += v * dt; const s = S.sweep; if (s && !S.go && (S.t > 4 || (S.t > 0.7 && fuel.filter((b) => !b.out).length < S.all * 0.45))) S.go = true; if (s && S.go && s.to !== vals[s.j]) { const slow1 = press1 > R * 0.24 ? 0.06 : press1 > R * 0.12 ? 0.4 : 1, v = vals[s.j] + s.rate * dt * slow1; vals[s.j] = s.rate > 0 ? Math.min(s.to, v) : Math.max(s.to, v); }
}
const inside = () => fuel.filter((b) => !b.out && b.s === undefined).length;
function endShot() { if (shot.run) return endRun(); const low = fuel.filter((b) => !b.out && b.s === undefined && b.p[2] < info.fuel.lo[2]).length, left = inside() - low, n = shot.gone, rest = [left && `${left} stayed in`, low && `${low} fell on the floor`].filter(Boolean); fuel.said = [`${n} of ${shot.all} went out`, ...rest].join(', '); shot = null; paintBalls(); strip = ''; paintStates(); hint(fuel.said, false, 6000); }
function wake(now) { still = 0; if (beatAt || (!fuel.length && !now)) return; beatAt = performance.now(); requestAnimationFrame(rollBalls); }
function rollBalls(now) {
  if ((!fuel.length && !feed) || !ready) { beatAt = 0; return; } const dt = Math.min(0.034, Math.max(0.001, (now - beatAt) / 1000)); beatAt = now; if (shot && shot.me !== tween) { shot = null; paintBalls(); paintSim(); } if (feed && feed.me !== tween) emptyFuel();
  const fast = advance(dt); if (!shot && !feed && fuel.some((b) => b.out)) { for (const b of fuel) if (b.out) b.out += dt; fuel = Object.assign(fuel.filter((b) => !b.out || b.out < 1.6), { full: fuel.full, said: fuel.said }); } lively = true; redraw(); atOnce(); still = fast < 25 && !shot && !feed ? still + dt : 0; if (still > 0.4) { beatAt = 0; return; } requestAnimationFrame(rollBalls);
}
function advance(dt) {
  let many = Math.max(1, Math.round(dt * 240)), h = dt / many; if (shot?.run) { shot.run.rest += dt * sim.pace; h = 1 / 240; many = Math.floor(shot.run.rest / h); shot.run.rest -= many * h; if (!many) return 100; } const sweep = shot?.sweep ? shot.sweep.j : undefined, o = shot ? { sweep, run: shot.run } : {}, spin1 = shot?.spin || (feed && !feed.done && feed.spin); let at = standing(vals), fast = 0;
  for (let i = 0; i < many; i++) { press1 = 0; if (spin1) o.turns = turning(vals, spin1); fast = tickBalls(fuel.filter((b) => !b.out || b.out < 9), at, h, o); if (shot) { stepShot(h, at); if (sweep !== undefined) at = standing(vals); } if (feed) stepFeed(h); }
  if (feed || spin1) settle(); if (shot?.run) { settle(); if (runOver()) endShot(); else liveSim(); } else if (shot) { settle(); if (!inside() && !fuel.some((b) => b.s !== undefined)) { if (!shot.sweep || shot.sweep.to === vals[shot.sweep.j]) endShot(); } else { shot.stuck = shot.gone === shot.was ? (shot.stuck || 0) + dt : 0; shot.was = shot.gone; if (shot.stuck > 2) endShot(); } }
  return fast;
}

// ---- the simulation: motors, gearing, grip and the timing of a shot
// Every motor pushes as hard as its current limit and the battery allow, against everything that turns with it, its own rotor and the balls. A ball on its
// way out is a round body with a mass and a spin. Each roller and guide that squeezes it can push it along with the grip times the squeeze, and no harder:
// past that it slips. What a roller gives the ball it takes from its motor. How far each roller squeezes the ball is measured from the model's own shapes.
// Motor figures at 12 V are from WestCoast Products. The turning weight inside a motor (i, in kg m2) isn't published, so it is a guess from its size.
const MOTOR = { 'Kraken X60': { rpm: 6000, nm: 7.09, a: 366, i: 3.3e-5 }, 'Kraken X44': { rpm: 7758, nm: 4.11, a: 279, i: 8.6e-6 } }, RPM = 60 / (2 * Math.PI), BATT = { v: 12, ohm: 0.02 }, WAY = 4, FINE = 4;
let sim = null, begin = null, seeking = 0, runs = [], liveAt = 0, simRows = [], rolled = new Set(), rollOn = -1, rollBack = null;
const teeth = (s) => [...String(s).matchAll(/(\d+(?:\.\d+)?)\s*[:/]\s*(\d+(?:\.\d+)?)/g)].map((m) => [+m[1], +m[2]]).filter(([a, b]) => a > 0 && b > 0), reduction = (s) => teeth(s).reduce((r, [a, b]) => (r * b) / a, 1);
// How many turns a joint makes for one turn of the joint that drives it, or 0 if that one doesn't drive it.
const perTurn = (j, lead) => { let k = 1; for (let n = 0; n < 50; n++) { if (j === lead) return Math.abs(k); if (joints[j]?.follow === undefined) return 0; k *= joints[j].ratio ?? 1; j = joints[j].follow; } return 0; };
// The settings: every motor, then the current limit in amps, the grip of the rollers and of the fixed guides, and the pounds that squeeze a ball half an inch.
const simKey = () => 'sim.' + mark32((info.source || info.title) + JSON.stringify(info.fuel.motors)), fresh1 = () => ({ m: info.fuel.motors.map((M) => ({ u: M.at, gear: M.gear, from: M.from || 0 })), amps: 60, ready: true, grip: 0.8, rub: 0.4, firm: 12.5 });
const copy1 = (s) => ({ m: s.m.map((v) => ({ u: v.u, gear: v.gear, from: v.from })), amps: s.amps, ready: s.ready, grip: s.grip, rub: s.rub, firm: s.firm }), same1 = (a, b) => JSON.stringify(copy1(a)) === JSON.stringify(copy1(b));
const partsOn = (q) => parts.map((_, i) => i).filter((i) => { if (extra(i)) return false; for (let j = parts[i].j ?? -1, n = 0; j >= 0 && n < 50; n++) { if (j === q) return true; j = joints[j].parent; } return false; });
function startSim() {
  const F = info.fuel; runs = []; rolled.clear(); rollOn = -1; $('b-sim').hidden = true; if (!F?.motors?.length || !F.path || !loads()) { $('p-sim').hidden = true; return; } const find = (n) => joints.findIndex((J) => J.name === n), signs = new Map([...(F.intake?.spin || []), ...(F.spin || [])].map(([n, v]) => [find(n), Math.sign(v) || 1]));
  const list = F.motors.map((M) => ({ ...M, js: M.joints.map(find).filter((j) => j >= 0), is: MOTOR[M.type] })).map((M) => {
    M.rolls = (F.rollers || []).map((r) => ({ ...r, j: find(r.joint) })).map((r) => ({ ...r, k: Math.max(0, ...M.js.map((j) => perTurn(r.j, j))) })).filter((r) => r.k > 0); M.throws = M.rolls.some((r) => r.does === 'throws'); M.sweeps = !!F.sweep && M.js.includes(find(F.sweep.joint));
    // How hard it is to get going, seen from the joint that it drives: everything that turns with it, in kg m2, and for an arm its weight too.
    M.J = 0; M.turns = []; joints.forEach((J, q) => { if (J.type !== 'turn') return; const k = Math.max(0, ...M.js.map((j) => perTurn(q, j))); if (!k) return; M.turns.push([q, k]); const on = partsOn(q); if (!on.length) return; const w = weigh(on), a = unit(J.axis), d = add(w.C, J.point, -1), I = moved(w.I, w.M, d); M.J += dot(a, I.map((r) => dot(r, a))) * 1e-9 * k * k; if (M.sweeps && M.js.includes(q)) M.load = { kg: w.M / 1000, C: w.C, j: q }; });
    const bed = M.rolls.find((r) => !r.does && F.spin?.some(([q]) => perTurn(r.j, find(q)))); M.floor = bed && !M.sweeps ? (bed.k * bed.d) / 2000 : 0; M.J = Math.max(M.J, 1e-5); return M; }).filter((M) => M.is && M.js.length);
  if (!list.length) return; sim = { list, signs, pace: 1, ...fresh1(), g: F.grams || 215, rolls: list.flatMap((M, n) => M.rolls.map((r) => Object.assign(r, { n }))) };
  const own = store.get(simKey(), null); if (own?.m?.length === sim.m.length && own.m.every((v) => Number.isFinite(v.u) && Number.isFinite(v.from) && teeth(v.gear).length)) { const old = copy1({ ...fresh1(), ...own }); if (['amps', 'grip', 'rub', 'firm'].every((k) => old[k] >= 0)) Object.assign(sim, old); }
  // The joints that carry each roller: those at its speed that hold something of its size.
  for (const r of sim.rolls) r.js = [r.j, ...list[r.n].turns.filter(([j, k]) => Math.abs(k - r.k) < 1e-6 && !sim.rolls.some((q) => q.j === j) && partsOn(j).some((i) => Math.abs(wide1(i, j) - r.d / 2) < 2.5 && long1(i, j) > 150)).map(([j]) => j)];
  $('b-sim').hidden = false;
}
// How far a part reaches from the axis of a joint, taken as round: half of its size across the axis.
function wide1(i, j) { const J = joints[j], a = unit(J.axis), k = [0, 1, 2].filter((q) => Math.abs(a[q]) < 0.7), c = parts[i].corners0; return Math.max(...k.map((q) => Math.max(...c.map((p) => Math.abs(p[q] - J.point[q]))))); }
const long1 = (i, j) => { const a = unit(joints[j].axis), v = parts[i].corners0.map((c) => dot(c, a)); return Math.max(...v) - Math.min(...v); };
const turnsOf = (n, u = sim.m[n].u) => ((sim.list[n].is.rpm * u) / 100) / reduction(sim.m[n].gear);                       // rpm of the joint at that setting
const newRun = () => ({ t: 0, rest: 0, q: sim.list.map((M, n) => (M.throws && sim.ready ? turnsOf(n) / RPM : 0)), low: 1e9, v: [], keep: [], fast: [], slid: [], first: 0, last: 0, volt: BATT.v, sag: BATT.v, load: sim.list.map(() => 0), push: 0, tick: 0, arm: null, roll: sim.rolls.map(() => ({ t: 0, slip: 0, balls: 0, low: 1e9, on: -1, off: -1 })), set: copy1(sim) });
const surface = (does, run) => { const v = sim.list.flatMap((M, n) => M.rolls.filter((r) => r.does === does).map((r) => run.q[n] * r.k * r.d / 2)); return v.length ? v.reduce((a, b) => a + b, 0) / v.length : 0; };   // mm a second
// What touches a ball at each place along the way out, measured across the robot: rollers and fixed walls, on which side, and how far each squeezes it once
// the ball has found its place between them.
function touchesOf(r) {
  buildWalls(); const R = BR(), at = standing(vals), F = info.fuel, T = turning(vals, sim.list.flatMap((M) => M.js.map((j) => [j, (sim.signs.get(j) || 1) * (180 / Math.PI)]))), out = [], xs = r.flat ? Array.from({ length: 21 }, (_, i) => F.lo[0] + R + ((F.hi[0] - F.lo[0] - 2 * R) * i) / 20) : [0];
  for (let s = 0; s <= r.all + WAY; s += WAY) {
    const d = unit(add(onRoad(r, Math.min(r.all, s + 3), 0), onRoad(r, Math.max(0, s - 3), 0), -1)), all = new Map();
    for (const x of xs) { const q = onRoad(r, Math.min(s, r.all), x), seen1 = new Map(); for (const w of at) { const use = (a, b, e, far, j) => {
      const g = w.j < 0 ? [a, b, e] : swing(w.F, [a, b, e]), side = r.flat ? Math.sign(d[1] * g[2] - d[2] * g[1]) : 1; if (r.flat && Math.abs(g[0]) > 0.6) return; const key = `${T[j] ? j : -1} ${side}`, old = seen1.get(key); if (old && old.in >= R - far) return;
      let v = 0; if (T[j]) { const p = add(add(q, g, -far), T[j].p, -1); v = dot(cross(T[j].w, p), d); } seen1.set(key, { j: T[j] ? j : -1, side, in: R - far, v }); };
      nearSpot(w.G, w.j < 0 ? q : unmove(w.F, q), R + 8, use); } for (const [k, c] of seen1) { if (!all.has(k)) all.set(k, []); all.get(k).push(c); } }
    const list = [...all.values()].filter((l) => l.length > xs.length / 3).map((l) => l.sort((a, b) => a.in - b.in)[l.length >> 1]).map((c) => { const n = c.j < 0 ? -1 : sim.list.findIndex((M) => M.turns.some(([j]) => j === c.j)), k = n < 0 ? 0 : sim.list[n].turns.find(([j]) => j === c.j)[1]; return { ...c, n, v: n < 0 ? 0 : (c.v / 1000), r: n < 0 ? -1 : sim.rolls.findIndex((q) => q.js.includes(c.j)) }; });
    // The ball moves over until both sides push equally hard.
    let a = -40, b = 40; const sum = (x, side) => list.reduce((t, c) => t + (c.side === side ? Math.max(0, c.in - side * x) : 0), 0); for (let i = 0; i < 24; i++) { const x = (a + b) / 2; if (sum(x, 1) > sum(x, -1)) a = x; else b = x; }
    for (const c of list) c.in = Math.max(0, c.in - (c.side * (a + b)) / 2); out.push({ g: d[2] * 9.81, on: list.filter((c) => c.in > 0.05) });
  }
  return out;
}
const stiff = () => (sim.firm * 4.448) / 12.7;                      // N for each mm that the whole ball is squeezed
function stepRun(dt) {
  const S = shot, X = S.run, r = S.road, R = BR(), D = 2 * R, kg = sim.g / 1000, m1 = R / 1000, spun = 0.4 * kg * m1 * m1; S.t = X.t += dt; X.way ??= touchesOf(r);
  // The pile lies on the floor rollers and rubs on them, and it pushes back on the arm that plunges into it. The arm has its own weight to lift too.
  const pile = fuel.reduce((n, b) => n + (!b.out && b.s === undefined ? 1 : 0), 0) * kg * 9.81 * 0.6 * sim.grip; X.tick++;
  sim.list.forEach((M, n) => { let t = M.floor ? pile * M.floor : 0; if (M.sweeps) { t = X.push; if (M.load) { const J = joints[M.load.j], F = placeOf(M.load.j, vals), d = add(move(F, M.load.C), J.point, -1), w = cross(d, [0, 0, -9.81 * M.load.kg]); t -= (dot(w, J.axis) / 1000) * Math.sign(S.sweep.to - vals[S.sweep.j] || 1); } } X.load[n] += (t - X.load[n]) * 0.3; }); X.push = 0;
  const J1 = sim.list.map((M, n) => M.J + M.n * M.is.i * reduction(sim.m[n].gear) ** 2), h = dt / FINE;
  const drive = () => { let amps = 0; sim.list.forEach((M, n) => {
    const G = reduction(sim.m[n].gear), wf = M.is.rpm / RPM, goal1 = X.t >= sim.m[n].from || (M.throws && sim.ready) ? (wf * sim.m[n].u) / 100 / G : 0; let q = X.q[n]; if (M.sweeps && S.sweep.to === vals[S.sweep.j]) { X.q[n] = 0; return; }
    let I = goal1 || q ? Math.max(-1, Math.min(1, (goal1 - q) / (0.02 * goal1 + 0.1))) * sim.amps : 0; if (I > 0) I = Math.min(I, Math.max(0, M.is.a * (X.volt / 12 - (q * G) / wf)));
    const was = q; q += ((M.n * I * (M.is.nm / M.is.a) * G * 0.9 - (q > 0 || goal1 ? X.load[n] : 0)) / J1[n]) * h; if (was < goal1 && q > goal1) q = goal1; X.q[n] = Math.max(0, q); if (I > 0) amps += (M.n * I * 12 * (I / M.is.a + (q * G) / wf)) / X.volt; }); X.volt += (Math.max(4, BATT.v - BATT.ohm * amps) - X.volt) * 0.25; X.sag = Math.min(X.sag, X.volt); };
  // The balls that lie at the kicker go in.
  const feeds = surface('feeds', X), e = r.P[0], dir = unit(add(r.P[1], e, -1)); S.hold = feeds < 200;
  for (const b of fuel) {
    if (b.out) { b.out += dt; continue; } if (S.hold || b.s !== undefined) continue; const off = Math.hypot(r.flat ? 0 : b.p[0] - e[0], b.p[1] - e[1], b.p[2] - e[2]), past1 = dot(add(b.p, r.flat ? [b.p[0], e[1], e[2]] : e, -1), r.flat ? [0, dir[1], dir[2]] : dir);
    if ((off < R * 0.75 || (past1 > 0 && off < R * 1.6)) && !fuel.some((a) => a !== b && a.s !== undefined && a.s < D * 0.97 && Math.abs(a.p[0] - b.p[0]) < D * 0.9)) { b.s = Math.max(0, Math.min(r.len1[1], past1)); b.s0 = b.s; b.u = Math.max(0, Math.min(2, dot(b.v, dir) / 1000)); b.w = 0; b.slid = 0; b.seen = 0; b.off = add(b.p, onRoad(r, b.s, b.p[0]), -1); }
  }
  // u is how fast a ball goes, in m a second, and w how fast it spins. Every push is worked out from all the others that act at the same time.
  const K = stiff() * 2; for (let f = 0; f < FINE; f++) {
    drive(); const go = fuel.filter((b) => b.s !== undefined), pairs = [], hits = []; if (!go.length) continue;
    for (const b of go) { const W = X.way[Math.min(X.way.length - 1, Math.round(b.s / WAY))]; b.u -= W.g * h; for (const c of W.on) hits.push({ b, c, j: 0, most: K * c.in * (c.n < 0 ? sim.rub : sim.grip) * h, eff: 1 / (1 / kg + (m1 * m1) / spun + (c.n < 0 ? 0 : (c.v * c.v) / J1[c.n])) }); for (const a of go) if (a !== b && a.s >= b.s && a.s - b.s < D * 0.975 && Math.abs(a.p[0] - b.p[0]) < D * 0.9 && (a.s > b.s || a.p[0] > b.p[0])) pairs.push([b, a]); }
    for (let i = 0; i < 6; i++) {
      for (const H of hits) { const { b, c } = H, j = Math.max(-H.most, Math.min(H.most, H.j + ((c.n < 0 ? 0 : X.q[c.n] * c.v) - b.u - c.side * b.w * m1) * H.eff)), d = j - H.j; H.j = j; b.u += d / kg; b.w += (c.side * m1 * d) / spun; if (c.n >= 0) X.q[c.n] = Math.max(0, X.q[c.n] - (d * c.v) / J1[c.n]); }
      for (const [b, a] of pairs) if (b.u > a.u) b.u = a.u = (a.u + b.u) / 2;
    }
    for (const { b, c } of hits) { if (c.r < 0) continue; const Q = X.roll[c.r], q = sim.rolls[c.r], v = X.q[c.n] * c.v, slips = Math.abs(v - b.u - c.side * b.w * m1) > Math.max(0.2, 0.05 * Math.abs(v)); Q.t += h; Q.on = X.t; if (slips) { Q.slip += h; Q.off = X.t; } Q.low = Math.min(Q.low, X.q[c.n] * q.k * RPM); if (!(b.seen & (1 << c.r))) { b.seen |= 1 << c.r; Q.balls++; } if (q.does === 'throws') { b.hit ??= X.t; b.top = (b.now === f + X.t ? b.top : 0) || v; b.now = f + X.t; if (slips && b.mark !== b.now) { b.mark = b.now; b.slid += h; } } }
    for (const b of go.sort((a, c) => c.s - a.s)) {
      let s = b.s + b.u * 1000 * h; for (const a of go) if (a !== b && a.s !== undefined && a.s > b.s && Math.abs(a.p[0] - b.p[0]) < D * 0.9) s = Math.min(s, Math.max(b.s, a.s - D * 0.97)); if (s < 0) { s = 0; b.u = Math.max(0, b.u); } b.s = s;
      if (b.s >= r.all) { const d = unit(add(r.P.at(-1), r.P.at(-2), -1)); b.p = onRoad(r, r.all, b.p[0]); b.v = d.map((x) => x * b.u * 1000); b.out = 0.001; delete b.s; S.gone++; X.v.push(b.u * 1000); if (b.top > 0) X.keep.push(b.u / b.top); if (b.hit !== undefined) { X.fast.push(X.t - b.hit); X.slid.push(b.slid); } if (!X.first) X.first = X.t; X.last = X.t; }
    }
  }
  for (const b of fuel) if (b.s !== undefined) { const p = onRoad(r, b.s, b.p[0]), w = Math.max(0, 1 - (b.s - b.s0) / 110); b.p = add(p, b.off, w); if (r.flat) b.p[0] = p[0]; }
  const thrower = sim.list.findIndex((M) => M.throws); if (thrower >= 0 && fuel.some((b) => b.hit !== undefined)) X.low = Math.min(X.low, X.q[thrower] * RPM); fuel = Object.assign(fuel.filter((b) => !b.out || b.out < 1.6), { full: fuel.full, said: fuel.said });
  // The rollers turn at their real speed for the balls. What is drawn turns slower, or it would only flicker.
  S.spin = sim.list.flatMap((M, n) => (M.sweeps ? [] : M.js.map((j) => [j, (sim.signs.get(j) || 1) * X.q[n] * (180 / Math.PI)]))); for (const [j, v] of S.spin) vals[j] += Math.max(-1500, Math.min(1500, v)) * dt;
  const s = S.sweep, w = sim.list.findIndex((M) => M.sweeps); if (s && s.to !== vals[s.j]) { const v = Math.sign(s.to - vals[s.j]) * (w >= 0 ? X.q[w] * (180 / Math.PI) : X.t > 0.3 ? Math.abs(s.rate) : 0) * dt; if (v) vals[s.j] = v > 0 ? Math.min(s.to, vals[s.j] + v) : Math.max(s.to, vals[s.j] + v); X.arm = s.to === vals[s.j] ? null : { p: move(placeOf(s.j, vals), joints[s.j].point), a: unit(joints[s.j].axis).map((x) => x * Math.sign(s.to - vals[s.j])) }; }
}
// A ball of the pile is squeezed by d mm against the arm at p. It pushes back that much harder, along n. Of all the places where one ball touches, the deepest counts.
function pushBack(X, b, p, n, d) { if (!X.arm || d <= 0) return; const f = -2 * stiff() * d / 1000, t = -dot(cross(add(p, X.arm.p, -1), n), X.arm.a) * f; if (b.tick === X.tick) { if (d <= b.deep) return; X.push -= b.lean; } b.tick = X.tick; b.deep = d; b.lean = t; X.push += t; }
// It is over when nothing is left, or nothing has come out for two seconds after everything was set going.
function runOver() { const S = shot, X = S.run, up = !S.sweep || S.sweep.to === vals[S.sweep.j]; if (up && !inside() && !fuel.some((b) => b.s !== undefined)) return true; return X.t > 20 || X.t - Math.max(X.last, ...X.set.m.map((v) => v.from), 0.5) > 2; }
const mean1 = (l) => (l.length ? l.reduce((a, b) => a + b, 0) / l.length : 0);
function tally1() { const X = shot.run, low = fuel.filter((b) => !b.out && b.s === undefined && b.p[2] < info.fuel.lo[2]).length, n = shot.gone; return { n, all: shot.all, low, left: shot.all - n - low, t: X.last, first: X.first, rate: X.last ? n / X.last : 0, vlo: X.v.length ? Math.min(...X.v) : 0, vhi: Math.max(0, ...X.v), keep: mean1(X.keep), fast: mean1(X.fast), slid: mean1(X.slid), dip: X.low, sag: X.sag, roll: X.roll, set: X.set }; }
const fps = (v) => (mm ? `${(v / 1000).toFixed(1)} m/s` : `${(v / 304.8).toFixed(0)} ft/s`), rpm1 = (v) => Math.round(v / 10 ** (v > 999 ? 1 : 0)) * 10 ** (v > 999 ? 1 : 0), many1 = (v) => rpm1(v).toLocaleString('en-US'), secs = (v) => `${v.toFixed(2)} s`, thou = (v) => `${Math.round(v * 1000)} ms`;
function endRun() { const T = tally1(); shot = null; runs = [T, ...runs.filter((q) => !same1(q.set, T.set))].slice(0, 5); fuel.said = `${T.n} of ${T.all} out in ${secs(T.t)}, ${T.rate.toFixed(1)} a second`; paintBalls(); strip = ''; paintStates(); paintSim(true); if ($('p-sim').hidden) hint(fuel.said, false, 6000); redraw(); }
function stopRun() { if (!shot) return; shot = null; fuel = Object.assign(fuel.filter((b) => !b.out && b.s === undefined), { full: fuel.full }); paintBalls(); strip = ''; paintStates(); paintSim(true); redraw(); }
// Another go from the same filled robot, so that two settings can be compared.
function again() {
  if (!sim || !begin || begin.of !== parts) return false; goState(fuelPose()); const me = tween; setTimeout(() => { if (me !== tween || shot || feed) return; restore1(); shootFuel(); }, jumps() ? 60 : 720); return true;
}
function restore1() { fuel = Object.assign(begin.list.map((b) => ({ p: [...b.p], v: [...b.v] })), { full: begin.full }); vals = [...begin.vals]; load = 'full'; settle(); }
// One shot worked out without showing it. Everything is put back afterwards.
function tryRun(set, nudge = 0) {
  const keep1 = { fuel, shot, vals, load, m: copy1(sim), pace: sim.pace }, F = info.fuel; Object.assign(sim, copy1({ ...copy1(sim), ...set })); fuel = Object.assign(begin.list.map((b, i) => ({ p: b.p.map((v, k) => v + (nudge ? 4 * Math.sin(nudge * 97 + i * 31 + k * 57) : 0)), v: [...b.v] })), { full: begin.full }); vals = [...begin.vals];
  const j = F.sweep ? joints.findIndex((q) => q.name === F.sweep.joint) : -1; shot = { t: 0, gone: 0, all: fuel.length, road: roadOf(F.path), spin: [], sweep: j >= 0 ? { j, to: F.sweep.to, rate: (F.sweep.to - vals[j]) / 2.2 } : null }; shot.run = newRun(); shot.run.way = begin.way ??= touchesOf(shot.road); let at = standing(vals), T;
  try { for (let n = 0; n < 4800 && !runOver(); n++) { press1 = 0; tickBalls(fuel.filter((b) => !b.out), at, 1 / 240, { sweep: j >= 0 ? j : undefined, turns: turning(vals, shot.spin), run: shot.run }); stepRun(1 / 240); fuel = Object.assign(fuel.filter((b) => !b.out), { full: fuel.full }); at = standing(vals); } T = tally1(); } finally { ({ fuel, shot, vals, load } = keep1); Object.assign(sim, keep1.m); sim.pace = keep1.pace; }
  return T;
}
// Tries many starts and speeds of the joint that pushes the balls, with the motors of the shooter as they are set. Each is tried three times with the balls
// lying a little differently, because a setting that only works once is no good. The one that empties the robot every time, and soonest, stays.
async function seek() {
  if (seeking) { seeking = 0; return paintSim(true); } if (shot || feed) return; if (!begin || begin.of !== parts) { if (load === 'full' && fuel.length) begin = { of: parts, list: fuel.map((b) => ({ p: [...b.p], v: [...b.v] })), full: fuel.full, vals: [...vals] }; else return fillFuel(seek); }
  const w = sim.list.findIndex((M) => M.sweeps); if (w < 0) return; const me = (seeking = Date.now()), one1 = copy1(sim), starts = [0, 0.1, 0.25, 0.5], us = [8, 10, 12, 14, 17, 21], jobs = us.flatMap((u) => starts.map((from) => { const s = copy1(one1); s.m[w].u = u; s.m[w].from = from; return s; })); let top = null; paintSim(true);
  for (let n = 0; n < jobs.length; n++) { $('z-seek').textContent = `Stop, ${n + 1} of ${jobs.length}`; const three = []; for (let k = 0; k < 3; k++) { await new Promise((f) => setTimeout(f, 0)); if (seeking !== me || !ready) return; three.push(tryRun(jobs[n], k)); } const T = three[0]; T.worst = Math.min(...three.map((q) => q.n)); T.mean = three.reduce((a, q) => a + q.t, 0) / 3; if (!top || T.worst > top.worst || (T.worst === top.worst && T.mean < top.mean)) top = T; }
  seeking = 0; Object.assign(sim, copy1(top.set)); keepSim(); runs = [top, ...runs.filter((q) => !same1(q.set, top.set))].slice(0, 5); paintSim(true); if ($('p-sim').hidden) hint(`Fastest: ${top.n} of ${top.all} out in ${secs(top.t)}. Press Shoot to see it`, false, 6000);
}
const keepSim = () => store.set(simKey(), same1(sim, fresh1()) ? null : copy1(sim));
const field = (value, name, f, cls) => { const i = el('input', cls); i.type = 'text'; i.inputMode = 'decimal'; i.autocomplete = 'off'; i.value = value; i.setAttribute('aria-label', name); i.onfocus = () => i.select(); i.onchange = () => { f(i.value); i.blur(); keepSim(); paintSim(true); }; i.onkeydown = (e) => { e.stopPropagation(); if (e.key === 'Enter' || e.key === 'Escape') i.blur(); }; return i; };
const numberIn = (t) => parseFloat(String(t).replace(/,(?=\d{3}\b)/g, '').replace(',', '.'));

// ---- one roller: what it does, beside the place where it touches the balls
const simOpen = () => !!sim && !$('p-sim').hidden, rpmNow = (r) => (shot?.run ? shot.run.q[r.n] * RPM : turnsOf(r.n)) * r.k, rimNow = (r) => (rpmNow(r) * Math.PI * r.d) / 60;
function rollerOn(n) { rollOn = n; rolled.clear(); if (n >= 0) { const r = sim.rolls[n]; for (const j of r.js) parts.forEach((p, i) => { if (p.j === j && Math.abs(wide1(i, j) - r.d / 2) < 2.5) rolled.add(i); }); if (!rolled.size) for (const j of r.js) parts.forEach((p, i) => { if (p.j === j) rolled.add(i); }); } paintSim(true); redraw(true); }
// Where each of its axes is, and where it touches the balls: the way out, or the way in, or else the top.
function spotsOf(r) {
  const F = info.fuel, R = BR(), roads = [F.path, F.intake?.path].filter(Boolean).map(roadOf); return r.js.map((j) => { const at = placeOf(j, vals), P = move(at, joints[j].point), a = swing(at, unit(joints[j].axis)); let top = null;
    for (const w of roads) for (let s = 0; s <= w.all; s += 6) { const p = onRoad(w, s, P[0]); if (!w.flat) continue; const d = Math.hypot(p[1] - P[1], p[2] - P[2]); if (d < R + r.d / 2 + 12 && (!top || d < top.d - 0.01)) top = { d, to: unit(add(p, P, -1)), go: unit(add(onRoad(w, Math.min(w.all, s + 4), P[0]), onRoad(w, Math.max(0, s - 4), P[0]), -1)) }; }
    const to = top ? top.to : [0, 0, 1], side = unit(cross(a, to)), go = top && dot(top.go, side) < 0 ? side.map((v) => -v) : side; return { P, a, p: add(P, to, r.d / 2), to, go, real: !!top, d: top ? top.d - r.d / 2 : 1e9 }; });
}
const spinSvg = {}; function drawRoller() {
  const box1 = $('spin'), tag = $('spin-tag'), on = rollOn >= 0 && simOpen() && ready; box1.style.display = on ? '' : 'none'; tag.hidden = !on; if (!on) return; const r = sim.rolls[rollOn], all = spotsOf(r), best = all.reduce((a, b) => (b.d < a.d ? b : a)), px = (p) => toScreen(p).map((v) => v.toFixed(1)).join(' ');
  if (!spinSvg.ring) for (const [n, t] of [['ring', 'path'], ['halo', 'path'], ['line', 'path'], ['tip', 'path'], ['dot', 'circle']]) { const x = document.createElementNS('http://www.w3.org/2000/svg', t); x.setAttribute('class', 'sp-' + n); box1.append(x); spinSvg[n] = x; }
  spinSvg.ring.setAttribute('d', all.map((s) => { const u = s.to, v = unit(cross(s.a, u)); return 'M' + Array.from({ length: 25 }, (_, i) => px(add(add(s.P, u, (r.d / 2) * Math.cos((i * Math.PI) / 12)), v, (r.d / 2) * Math.sin((i * Math.PI) / 12)))).join('L') + 'Z'; }).join(''));
  const a = toScreen(best.p), f = toScreen(add(best.p, best.go, 100)), l = Math.hypot(f[0] - a[0], f[1] - a[1]) || 1, x = (f[0] - a[0]) / l, y = (f[1] - a[1]) / l, long1 = Math.min(1, l / 12) * 46, b = [a[0] + x * long1, a[1] + y * long1], d = `M${a[0].toFixed(1)} ${a[1].toFixed(1)}L${b[0].toFixed(1)} ${b[1].toFixed(1)}`;
  spinSvg.halo.setAttribute('d', d); spinSvg.line.setAttribute('d', d); spinSvg.tip.setAttribute('d', `M${(b[0] + x * 9).toFixed(1)} ${(b[1] + y * 9).toFixed(1)}L${(b[0] - y * 6).toFixed(1)} ${(b[1] + x * 6).toFixed(1)}L${(b[0] + y * 6).toFixed(1)} ${(b[1] - x * 6).toFixed(1)}Z`); spinSvg.dot.setAttribute('cx', a[0]); spinSvg.dot.setAttribute('cy', a[1]); spinSvg.dot.setAttribute('r', 5);
  sayRoller(); const low = phone() && $('p-sim').offsetWidth > W * 0.7; tag.classList.toggle('flat', low); if (low) { tag.style.left = `${W / 2}px`; tag.style.top = `${Math.round($('p-sim').getBoundingClientRect().top - tag.offsetHeight - 8)}px`; return; } const w = tag.offsetWidth / 2 + 8, up = Math.min(a[1], b[1]) - 14, tall = tag.offsetHeight; tag.style.left = `${Math.max(room() + w, Math.min(W - w, a[0]))}px`; tag.style.top = `${(up - tall < 8 ? Math.max(a[1], b[1]) + 14 : up - tall).toFixed(0)}px`;
}
function sayRoller() { const tag = $('spin-tag'), r = sim.rolls[rollOn]; if (!r) return; const Q = shot?.run?.roll[rollOn], now = shot?.run?.t, hold1 = Q && now - Q.on < 0.12 ? (now - Q.off < 0.03 ? ', slipping' : ', gripping') : ''; const t = [r.name, `${fps(rimNow(r))} at the fuel`, `${many1(rpmNow(r))} rpm${hold1}`]; if (tag.children.length !== 3) tag.replaceChildren(el('small', ''), el('b', ''), el('small', '')); t.forEach((s, i) => { if (tag.children[i].textContent !== s) tag.children[i].textContent = s; }); }
// A tap on the model picks the roller there. Seen from the side a roller counts even where a plate covers it.
function rollerAt(x, y, i) {
  const j = i >= 0 ? parts[i].j : -1, own = sim.rolls.findIndex((r) => r.js.includes(j)); let top = -1, far = 1e9; const [, , eye1] = qrows(cam.q); sim.rolls.forEach((r, n) => { for (const s of r.js) { const at = placeOf(s, vals); if (Math.abs(dot(swing(at, unit(joints[s].axis)), eye1)) < 0.9) continue; const p = toScreen(move(at, joints[s].point)), d = Math.hypot(p[0] - x, p[1] - y) - r.d / 2 / cam.s; if (d < (touchy ? 14 : 5) && d < far) { far = d; top = n; } } }); return top >= 0 ? top : own;
}
function tapRoller(x, y, i) { if (!simOpen() || measuring || massing) return false; const n = rollerAt(x, y, i); if (n >= 0) { if (picked.size) { picked.clear(); changed(); } if (acts >= 0) mate(-1); rollerOn(n === rollOn ? -1 : n); simRows.find((q) => q.rolls)?.show?.(); return true; } if (rollOn >= 0) rollerOn(-1); return phone(); }

// ---- its panel
// From the side, with all of the robot in sight above the panel, in the position that holds the balls.
function sideOn() { if (!ready || !views.right) return; const was = vals, n = fuelPose(); let to; try { if (n >= 0 && !shot) { vals = goal(states[n].values); settle(); } to = fitTo(shown(), views.right); } finally { vals = was; settle(); } fly({ q: views.right, ...to }, 380); }
function rowsOf(n) {                                              // the speed of every roller behind this motor, at its setting or, during a shot, right now
  const M = sim.list[n], run = shot?.run, base1 = run ? run.q[n] * RPM : turnsOf(n); if (M.sweeps) { const deg = base1 * 6; return [['Arm', `${Math.round(deg)}° a second`], [run ? 'Up' : 'Fully up', run ? `${Math.round(Math.abs(vals[M.js[0]] - (begin ? begin.vals[M.js[0]] : 0)))} of ${Math.round(sweepWay(M))}°` : `${secs(sim.m[n].from + sweepWay(M) / Math.max(1, turnsOf(n) * 6))} after Shoot`]]; }
  return M.rolls.map((r) => [r.name, `${many1(base1 * r.k)} rpm, ${fps((base1 * r.k * Math.PI * r.d) / 60)}`, sim.rolls.indexOf(r)]);
}
const sweepWay = (M) => { const s = states[fuelPose()], v = s ? goal(s.values)[M.js[0]] : joints[M.js[0]].at; return Math.abs(info.fuel.sweep.to - v); };
const sayRows = (live) => simRows.forEach(({ n, out, motor, pct, start }) => { const M = sim.list[n]; if (motor) motor.textContent = `${many1(live ? shot.run.q[n] * RPM * reduction(sim.m[n].gear) : (M.is.rpm * sim.m[n].u) / 100)} rpm`; if (!live && pct) pct.value = `${+sim.m[n].u.toFixed(1)}%`; if (!live && start) start.value = `${sim.m[n].from.toFixed(2)} s`; rowsOf(n).forEach(([, t], k) => { if (out[k] && out[k].textContent !== t) out[k].textContent = t; }); });
function liveSim() { if ($('p-sim').hidden || performance.now() - liveAt < 95) return; liveAt = performance.now(); sayRows(true); $('z-out').firstChild.textContent = secs(shot.run.t); $('z-out').lastChild.textContent = `${shot.gone} of ${shot.all} out`; }
const fact = (a, t, cls) => el('div', 'fact2' + (cls ? ' ' + cls : ''), a, el('b', '', t)), note1 = (t, c) => el('p', c || '', t);
// A setting with a slider, a box to type in, and its name.
function knob1(name, value, lo, hi, step, show, set1) { const g = el('input'); g.type = 'range'; g.min = lo; g.max = Math.max(hi, value); g.step = step; g.setAttribute('aria-label', name); slide(g, value); const box1 = field(show(value), `${name}, typed`, (t) => { const v = numberIn(t); if (v >= 0) set1(v); }); g.oninput = () => { set1(+g.value); slide(g); box1.value = show(+g.value); paintSim(true); }; g.onchange = () => { keepSim(); g.blur(); paintSim(true); }; return { g, box1, row: el('div', 'knob', el('label', 'line', el('span', '', name), box1), g) }; }
function paintSim(all) {
  if (!sim || $('p-sim').hidden) return; const load1 = !!feed; $('z-run').disabled = load1 || !!seeking; $('z-run').textContent = shot ? 'Stop' : 'Shoot'; $('z-seek').disabled = !!shot || load1; if (!seeking) $('z-seek').textContent = 'Find fastest'; $('z-reset').hidden = same1(sim, fresh1()); for (const b of $('z-pace').children) b.setAttribute('aria-pressed', +b.dataset.v === sim.pace); if (!all && !shot) return;
  const T = runs.find((q) => same1(q.set, sim)), last = runs[0]; $('z-out').replaceChildren(el('b', 'big', shot ? secs(shot.run?.t || 0) : T ? secs(T.t) : '0.00 s'), el('span', '', shot ? `${shot.gone} of ${shot.all} out` : load1 ? 'Loading fuel' : seeking ? 'Trying settings' : T ? `${T.n} of ${T.all} out` : last ? `Changed. Last ${secs(last.t)}` : 'Not shot yet')); $('p-sim').classList.toggle('runs', !!shot);
  $('z-said').replaceChildren(...(T && !shot ? [...(T.left + T.low ? [note1([T.left && `${T.left} stayed in`, T.low && `${T.low} fell on the floor`].filter(Boolean).join(', '), 'warn')] : []), fact('Rate', `${T.rate.toFixed(1)} balls a second`), fact('Leaves at', `${fps(T.vlo)}${fps(T.vhi) !== fps(T.vlo) ? ` to ${fps(T.vhi)}` : ''}`), fact('Against the rollers', `${Math.round(T.keep * 100)}% of their speed`), fact('Time to speed up a ball', thou(T.fast)), fact('Slipping for', `${thou(T.slid)} of that`), fact('Drum slows to', `${many1(T.dip)} rpm`), fact('Battery drops to', `${T.sag.toFixed(1)} V`)] : []));
  if (document.activeElement?.closest?.('#p-sim') && document.activeElement.type === 'range') return sayRows(!!shot);
  simRows = []; const order = sim.list.map((_, n) => n).sort((a, b) => !!sim.list[b].sweeps - !!sim.list[a].sweeps); $('z-list').replaceChildren(...order.map((n) => {
    const M = sim.list[n], set1 = sim.m[n], motor = el('output', '', ''), top = M.sweeps ? 60 : 100, g = el('input'), out = [], G = reduction(set1.gear), typed = (t) => { const v = numberIn(t); if (v > 0) set1.u = Math.min(100, /rpm/i.test(t) || v > 100 ? (100 * v) / M.is.rpm : v); };
    g.type = 'range'; g.min = 1; g.max = Math.max(top, set1.u); g.step = 1; g.setAttribute('aria-label', `${M.name}, percent`); slide(g, set1.u); g.oninput = () => { set1.u = +g.value; slide(g); paintSim(true); }; g.onchange = () => { keepSim(); g.blur(); paintSim(true); };
    const pct = field(`${+set1.u.toFixed(1)}%`, `${M.name}, percent or rpm`, typed), rows = rowsOf(n).map(([a, t, ri]) => { const o = el('b', '', t); out.push(o); if (ri === undefined) return el('div', 'fact2', a, o); const b = el('button', 'fact2 roll', el('span', '', a), o); b.setAttribute('aria-pressed', ri === rollOn); b.title = 'Show it on the robot'; b.onclick = () => rollerOn(ri === rollOn ? -1 : ri); const Q = T && !shot ? T.roll[ri] : null; if (ri !== rollOn) return b; const each = Q?.balls ? Q.t / Q.balls : 0; return el('div', 'on1', b, note1(shot ? 'Watch it at the arrow. Slow the playback to see it slip' : !T ? 'Shoot to see how it grips the fuel' : !Q.balls ? 'It does not touch the fuel on the way out' : `Touches each ball for ${thou(each)}, slipping for ${thou(Q.slip / Q.balls)}. Slows to ${many1(Q.low)} rpm`)); });
    const gear = el('label', 'line', el('span', '', 'Gearing'), field(teeth(set1.gear).map((p) => p.join(':')).join(' '), `${M.name}, teeth of each pair, driving to driven`, (t) => { if (teeth(t).length) set1.gear = teeth(t).map((p) => p.join(':')).join(' '); }, 'wide'), el('em', '', `${+G.toFixed(2)} to 1`)), head = [el('h3', '', M.sweeps ? 'Intake plunge' : M.name), el('small', '', `${M.n > 1 ? `${M.n} ` : ''}${M.type}${M.n > 1 ? 's' : ''}`)], row = { n, out, motor, pct, rolls: M.rolls.length }; simRows.push(row);
    if (M.sweeps) { const wait = knob1('Delay', set1.from, 0, 2, 0.05, (v) => `${v.toFixed(2)} s`, (v) => { set1.from = Math.min(10, v); }); row.start = wait.box1; return el('div', 'motor', ...head, wait.row, el('div', 'knob', el('div', 'line', el('span', '', 'Speed'), motor, pct), g), ...rows, gear); }
    const when = M.throws ? el('label', 'line', el('span', '', 'At speed before the shot'), toggle(sim.ready, (on) => { sim.ready = on; keepSim(); paintSim(true); }, 'At speed before the shot')) : el('label', 'line', el('span', '', 'Starts after'), field(`${+set1.from.toFixed(2)} s`, `${M.name} starts after, seconds`, (t) => { const v = numberIn(t); if (v >= 0) set1.from = Math.min(10, v); }));
    return el('div', 'motor', ...head, g, el('div', 'line', el('span', '', 'Motor'), motor, pct), ...rows, gear, when);
  })); sayRows(!!shot);
  const old = runs.filter((q) => q !== T), say1 = (q) => { const w = sim.list.findIndex((M) => M.sweeps), t = q.set.m.map((v, n) => (v.u !== sim.m[n].u ? `${sim.list[n].name.toLowerCase()} ${+v.u.toFixed(1)}%` : '')).filter(Boolean); if (w >= 0 && q.set.m[w].from !== sim.m[w].from) t.push(`waits ${q.set.m[w].from} s`); if (q.set.grip !== sim.grip) t.push(`grip ${q.set.grip}`); if (q.set.amps !== sim.amps) t.push(`${q.set.amps} A`); return t.join(', ') || 'other settings'; };
  $('z-more').replaceChildren(...(old.length ? [el('h3', '', 'Earlier tries'), ...old.map((q) => { const b = el('button', 'try', el('b', '', secs(q.t)), el('span', '', `${q.n} of ${q.all}, ${say1(q)}`)); b.title = 'Use these settings'; b.onclick = () => { Object.assign(sim, copy1(q.set)); keepSim(); paintSim(true); }; return b; })] : []),
    el('div', 'motor', el('h3', '', 'Grip and power'), el('small', ''), knob1('Grip of the rollers', sim.grip, 0.1, 1.5, 0.05, (v) => (+v).toFixed(2), (v) => { sim.grip = Math.min(3, v); }).row, knob1('Grip of the fixed guides', sim.rub, 0, 1.5, 0.05, (v) => (+v).toFixed(2), (v) => { sim.rub = Math.min(3, v); }).row, knob1('Squeezes a ball 1/2 in', sim.firm, 4, 30, 0.5, (v) => `${+(+v).toFixed(1)} lb`, (v) => { sim.firm = Math.max(0.5, Math.min(100, v)); }).row, knob1('Current limit, each motor', sim.amps, 10, 120, 5, (v) => `${Math.round(v)} A`, (v) => { sim.amps = Math.max(1, Math.min(400, v)); }).row),
    note1('An estimate, for comparing settings. Nobody has published the grip of a fuel ball, so both grips are guesses. Set them to what you measure. Other teeth or speeds here do not change the design.'));
}
$('b-sim').onclick = () => {
  if (!$('p-sim').hidden) { closeCards(); return; } if (phone()) { if (acts >= 0) mate(-1); if (picked.size) { picked.clear(); changed(); } } card('p-sim', 'b-sim'); $('hint').hidden = true; paintSim(true); $('p-sim').scrollTop = 0;
  setTimeout(() => { if (!simOpen()) return; if (!shot && !feed && !(load === 'full' && fuel.length) && !(begin && begin.of === parts)) fillFuel(); sideOn(); }, 0);
};
$('z-off').onclick = () => closeCards(); $('z-run').onclick = () => { if (shot) return stopRun(); $('p-sim').scrollTop = 0; shootFuel(); paintSim(true); }; $('z-seek').onclick = () => { seek(); paintSim(); }; $('z-reset').onclick = () => { Object.assign(sim, fresh1()); keepSim(); paintSim(true); };
$('z-pace').onclick = (e) => { const v = +e.target.dataset.v; if (v) { sim.pace = v; paintSim(); } };

// ---- sliders under a finger
// A finger that lands on a slider may want to scroll. So on a touch screen a slider only moves once the finger goes sideways, and then from where it was.
let rail = null; const coarse = matchMedia('(pointer:coarse)');
addEventListener('pointerdown', (e) => {
  rail = null; if (!coarse.matches || e.target.matches?.('input,button,select,textarea') || !e.target.closest) return; const home = e.target.closest('.card,#panel,#states'); if (!home) return;
  for (const g of home.querySelectorAll('input[type=range]')) { const b = g.getBoundingClientRect(); if (g.disabled || !b.width || e.clientX < b.left - 14 || e.clientX > b.right + 14 || e.clientY < b.top - 4 || e.clientY > b.bottom + 4 || !e.target.contains(g)) continue; rail = { g, id: e.pointerId, x: e.clientX, y: e.clientY, w: Math.max(40, b.width - 28), on: false }; break; }
});
addEventListener('pointermove', (e) => {
  if (!rail || e.pointerId !== rail.id) return; const g = rail.g, dx = e.clientX - rail.x, dy = e.clientY - rail.y; if (!g.isConnected) { rail = null; return; }
  if (!rail.on) { if (Math.hypot(dx, dy) < 6) return; if (Math.abs(dx) < Math.abs(dy) * 1.2) { rail = null; return; } rail.on = true; rail.x = e.clientX; g.focus({ preventScroll: true }); g.onpointerdown?.(e); rail.v = +g.value; return; }
  g.value = rail.v + ((e.clientX - rail.x) / rail.w) * (g.max - g.min); slide(g); g.dispatchEvent(new Event('input', { bubbles: true }));
});
for (const t of ['pointerup', 'pointercancel']) addEventListener(t, () => { const r = rail; rail = null; if (!r?.on) return; r.g.dispatchEvent(new Event('change', { bubbles: true })); r.g.blur(); });

// ---- one ball
// The nearest places on the parts around a ball, exactly, from their own triangles. Hidden parts don't count.
function around(c, r, reach) {
  const out = [], R = r + reach, q = [0, 0, 0];
  parts.forEach((p, i) => {
    if (!seen(i) || p.side === 'was') return; const o = p.corners; for (let k = 0; k < 3; k++) { let a = 1e9, b = -1e9; for (const x of o) { if (x[k] < a) a = x[k]; if (x[k] > b) b = x[k]; } if (c[k] < a - R || c[k] > b + R) return; }
    const k = kinds[p.kind], s = k.s, L = unmove(p.m, c).map((v, n) => (v - k.lo[n]) / s), P = k.pos, X = k.idx, [x, y, z] = L; let most = (R / s) ** 2, hit1 = false, far = R / s;
    for (let t = 0; t < X.length; t += 3) {
      const a = X[t] * 4, b = X[t + 1] * 4, e = X[t + 2] * 4, ax = P[a], bx = P[b], cx = P[e]; if ((ax < x - far && bx < x - far && cx < x - far) || (ax > x + far && bx > x + far && cx > x + far)) continue; const ay = P[a + 1], by = P[b + 1], cy = P[e + 1]; if ((ay < y - far && by < y - far && cy < y - far) || (ay > y + far && by > y + far && cy > y + far)) continue; const az = P[a + 2], bz = P[b + 2], cz = P[e + 2]; if ((az < z - far && bz < z - far && cz < z - far) || (az > z + far && bz > z + far && cz > z + far)) continue;
      const ux = bx - ax, uy = by - ay, uz = bz - az, vx = cx - ax, vy = cy - ay, vz = cz - az, px = x - ax, py = y - ay, pz = z - az, d1 = ux * px + uy * py + uz * pz, d2 = vx * px + vy * py + vz * pz; let u, w;
      if (d1 <= 0 && d2 <= 0) u = w = 0; else {
        const d3 = d1 - (ux * ux + uy * uy + uz * uz), d4 = d2 - (ux * vx + uy * vy + uz * vz), d5 = d1 - (ux * vx + uy * vy + uz * vz), d6 = d2 - (vx * vx + vy * vy + vz * vz), vc = d1 * d4 - d3 * d2, vb = d5 * d2 - d1 * d6, va = d3 * d6 - d5 * d4;
        if (d3 >= 0 && d4 <= d3) { u = 1; w = 0; } else if (vc <= 0 && d1 >= 0 && d3 <= 0) { u = d1 / (d1 - d3); w = 0; } else if (d6 >= 0 && d5 <= d6) { u = 0; w = 1; } else if (vb <= 0 && d2 >= 0 && d6 <= 0) { u = 0; w = d2 / (d2 - d6); } else if (va <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0) { w = (d4 - d3) / (d4 - d3 + (d5 - d6)); u = 1 - w; } else { const n = 1 / (va + vb + vc || 1); u = vb * n; w = vc * n; }
      }
      const hx = ax + ux * u + vx * w, hy = ay + uy * u + vy * w, hz = az + uz * u + vz * w, d = (hx - x) ** 2 + (hy - y) ** 2 + (hz - z) ** 2; if (d < most) { most = d; far = Math.sqrt(d); hit1 = true; q[0] = hx; q[1] = hy; q[2] = hz; }
    }
    if (hit1) out.push({ i, d: far * s, at: move(p.m, q.map((v, n) => k.lo[n] + v * s)) });
  });
  return out.sort((a, b) => a.d - b.d);
}
let checkDue = 0; function checkOne(now) { if (!one) return; if (!now) { if (!checkDue) checkDue = requestAnimationFrame(() => { checkDue = 0; checkOne(true); }); return; } lively = true; near1 = around(one.p, one.r, 30); one.deep = near1.length ? one.r - near1[0].d : -1e9; paintNear(); redraw(); }
function putOne() {
  const r = one ? one.r : (store.get('ball', 0) || 2 * BR()) / 2; let p = loads() ? info.fuel.lo.map((v, k) => (v + info.fuel.hi[k]) / 2) : null; if (loads() && walls && fuel.length) p = [p[0], p[1], info.fuel.hi[2] + r * 1.3]; if (!p) { const l = shown(), mid = toCentre(), t = qrows(cam.q)[2]; let far = 0; for (const i of l) for (const c of parts[i].corners) far = Math.max(far, dot(add(c, mid, -1), t)); p = add(mid, t, far + r); }
  one = { p, r, deep: -1e9 }; picked.clear(); mate(-1); changed(); checkOne(true); paintBalls(); hint(touchy ? 'Drag the ball, or pull one of its arrows' : 'Drag the ball, or pull one of its arrows to keep it on a line', false, 4500);
}
function dropOne() { one = null; near1 = []; paintBalls(); redraw(); }
// Moves the ball there. With "stop at parts", it is pushed out of what it would go into, and slides along it.
function moveOne(p) {
  if ($('q-stop').checked) { const from = one.p, way = add(p, from, -1), steps = Math.min(12, Math.max(1, Math.ceil(Math.hypot(...way) / (one.r * 0.5)))); let at = from; for (let n = 1; n <= steps; n++) { at = add(at, way, 1 / steps); for (let k = 0; k < 6; k++) { const c = around(at, one.r, 0.01)[0]; if (!c || c.d >= one.r - 0.02) break; at = add(at, c.d > 1e-3 ? add(at, c.at, -1).map((v) => v / c.d) : unit(add(from, p, -1)), one.r - c.d); } } p = at; }
  one.p = p; checkOne(); lively = true; redraw();
}
const onOne = (x, y) => { if (!one) return false; const s = toScreen(one.p); return Math.hypot(s[0] - x, s[1] - y) < Math.max(one.r / cam.s, touchy ? 24 : 12); };
const pullers = [[1, 0, 0], [0, 1, 0], [0, 0, 1]].flatMap((a, k) => [1, -1].map((s) => { const g = document.createElementNS(NSVG, 'path'); g.setAttribute('class', `b-ax b-${'xyz'[k]}`); $('ball').append(g); const axis = a.map((v) => v * s); let hold = null;
  g.addEventListener('pointerdown', (e) => { if (e.button) return; e.stopPropagation(); e.preventDefault(); g.setPointerCapture(e.pointerId); if (e.pointerType === 'touch') document.body.classList.add('busy'); flight++; const [r, u] = qrows(cam.q); hold = { x: e.clientX, y: e.clientY, p: one.p, w: [dot(r, axis) / cam.s, -dot(u, axis) / cam.s] }; });
  g.addEventListener('pointermove', (e) => { if (!hold || !one) return; const l = hold.w[0] ** 2 + hold.w[1] ** 2; if (l < 1e-6) return; moveOne(add(hold.p, axis, ((e.clientX - hold.x) * hold.w[0] + (e.clientY - hold.y) * hold.w[1]) / l)); });
  for (const t of ['pointerup', 'pointercancel']) g.addEventListener(t, () => { hold = null; document.body.classList.remove('busy'); }); return { g, axis }; }));
function drawPullers() {
  $('ball').style.display = one ? '' : 'none'; if (!one) return; const c = toScreen(one.p), [r, u] = qrows(cam.q), R = one.r / cam.s;
  for (const { g, axis } of pullers) { const x = dot(r, axis), y = -dot(u, axis), l = Math.hypot(x, y); if (l < 0.25) { g.setAttribute('d', ''); continue; } const a = [c[0] + x * R + (x / l) * 5, c[1] + y * R + (y / l) * 5], L = 20 + 18 * l, b = [a[0] + (x / l) * L, a[1] + (y / l) * L], n = [-y / l, x / l], h = (w, d) => `${(b[0] - (x / l) * d + n[0] * w).toFixed(1)} ${(b[1] - (y / l) * d + n[1] * w).toFixed(1)}`; g.setAttribute('d', `M${a[0].toFixed(1)} ${a[1].toFixed(1)}L${h(0, 9)}M${h(5.5, 10)}L${h(0, 0)}L${h(-5.5, 10)}Z`); }
}

// ---- drawing and the panel
const ballProgram = () => build(`#version 300 es
precision highp float; layout(location=0) in vec4 b; layout(location=1) in vec4 c; uniform vec3 R0,R1,R2,at; uniform vec4 fit; out vec2 q; flat out vec4 B; flat out vec4 K; flat out float px;
void main(){ vec2 s=vec2(gl_VertexID&1,gl_VertexID>>1)*2.-1.; vec3 d=b.xyz-at; B=b; K=c; px=b.w*fit.w; q=s*1.03; gl_Position=vec4((dot(R0,d)+q.x*b.w)*fit.x,(dot(R1,d)+q.y*b.w)*fit.y,0.,1.); }`, `#version 300 es
precision highp float; in vec2 q; flat in vec4 B; flat in vec4 K; flat in float px; uniform vec3 R0,R1,R2,at; uniform vec4 fit; uniform vec4 cut; uniform vec2 nudge; out vec4 o;
void main(){ float l=dot(q,q); if(l>1.) discard; float z=sqrt(1.-l); vec3 n=vec3(q,z), v=B.xyz+B.w*(R0*n.x+R1*n.y+R2*n.z); vec3 c=K.rgb;
 if(dot(v,cut.xyz)>cut.w){ n.z=-z; v=B.xyz+B.w*(R0*n.x+R1*n.y+R2*n.z); if(dot(v,cut.xyz)>cut.w) discard; n=-n; float h=step(.72,fract((gl_FragCoord.x+gl_FragCoord.y)/14.)); c=mix(mix(c,vec3(1.),.3),mix(c,vec3(1.),.1),h); }
 else { float k=.53+.53*max(dot(n,vec3(.57735)),0.), s=.25*pow(max(dot(n,vec3(.031,.349,.9366)),0.),32.); c=c*k+s; if(nudge.x>0.&&(1.-sqrt(l))*px<nudge.x) c=vec3(0.); }
 gl_FragDepth=.5-.5*dot(R2,v-at)*fit.z; o=vec4(c,K.a); }`);
let ballBuf = null;
function drawBalls() {
  if (!fuel.length && !one) return; const P = prog.ball || (prog.ball = ballProgram()), list = fuel.map((b) => [b.p, BR(), fuelRgb(), 1]); if (one) list.push([one.p, one.r, one.deep > 0.05 ? [0.9, 0.2, 0.2] : fuelRgb(), 1]);
  uniforms(P); const reach = Math.max(span, Math.hypot(...add(box.hi, box.lo, -1))); gl.uniform4f(P.u.fit, 2 / (W * cam.s), 2 / (H * cam.s), reachOf(reach), PW / W / cam.s); gl.uniform2f(P.u.nudge, edges ? (PW > 1.4 * W ? 1.7 : 1.1) : 0, 0);
  if (!ballBuf || ballBuf.gl !== gl || ballBuf.many < list.length) { const v = gl.createVertexArray(), b = gl.createBuffer(), many = list.length + 40; junk.push(['deleteBuffer', b], ['deleteVertexArray', v]); gl.bindVertexArray(v); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, many * 32, gl.DYNAMIC_DRAW); for (const n of [0, 1]) { gl.enableVertexAttribArray(n); gl.vertexAttribPointer(n, 4, gl.FLOAT, false, 32, n * 16); gl.vertexAttribDivisor(n, 1); } ballBuf = { gl, v, b, many }; }
  const D = new Float32Array(list.length * 8); list.forEach(([p, r, c, a], i) => D.set([...p, r, ...c, a], i * 8)); gl.bindVertexArray(ballBuf.v); gl.bindBuffer(gl.ARRAY_BUFFER, ballBuf.b); gl.bufferSubData(gl.ARRAY_BUFFER, 0, D); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, list.length); gl.bindVertexArray(null);
}
// The one ball shows faintly through whatever stands before it, so that it cannot get lost.
function drawGhostBall() {
  if (!one || !prog.ball) return; const P = prog.ball; uniforms(P); gl.uniform4f(P.u.fit, 2 / (W * cam.s), 2 / (H * cam.s), reachOf(Math.max(span, Math.hypot(...add(box.hi, box.lo, -1)))), PW / W / cam.s); gl.uniform4f(P.u.cut, 0, 0, 0, 1); gl.uniform2f(P.u.nudge, 1.6, 0);
  gl.bindVertexArray(ballBuf.v); gl.bindBuffer(gl.ARRAY_BUFFER, ballBuf.b); gl.bufferSubData(gl.ARRAY_BUFFER, 0, new Float32Array([...one.p, one.r, ...(one.deep > 0.05 ? [0.9, 0.2, 0.2] : fuelRgb()), 0.3])); gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false); gl.depthFunc(gl.GREATER); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, 1); gl.depthFunc(gl.LEQUAL); gl.depthMask(true); gl.disable(gl.BLEND); gl.bindVertexArray(null);
}
const fuelRgb = () => rgbOf(info.fuel?.color || YELLOW), reachOf = (r) => 1 / (r * (1 + explode * 1.5) * (joints.length ? 2 : 1) + Math.hypot(...add(cam.at, centre, -1)));
function paintBalls() {
  const F = info.fuel, n = fuel.full || 0, word = F?.name || 'Ball'; $('q-name').textContent = F ? word : 'Test ball'; $('q-robot').hidden = !loads(); if (loads()) { $('q-said').textContent = feed ? 'The intake is pulling them in' : shot ? 'Shooting' : load === 'full' ? `${n} balls fit, by an estimate with soft balls` : load === 'shot' ? fuel.said || '' : 'Fill the robot, then shoot'; $('q-load').textContent = fuel.length ? 'Reload' : 'Load the robot'; $('q-shoot').hidden = !F.path; $('q-shoot').disabled = !!shot || !!feed; $('q-empty').hidden = !fuel.length; }
  $('q-add').textContent = one ? 'Remove the ball' : 'Add one ball'; $('q-one').hidden = !one; $('b-balls').querySelector('span').textContent = F ? word : 'Test ball'; if (document.activeElement !== $('q-size')) $('q-size').value = long(2 * (one ? one.r : (store.get('ball', 0) || 2 * BR()) / 2)); if (one) paintNear();
}
function paintNear() {
  const hits = near1.filter((n) => n.d < one.r - 0.05), rows = (hits.length ? hits.slice(0, 5) : near1.slice(0, 3)).map((n) => { const b = el('button', '', el('span', '', parts[n.i].path.length > 1 ? `${label(n.i)}, ${plain(parts[n.i].path.at(-2)).toLowerCase()}` : label(n.i)), el('em', '', n.d < one.r - 0.05 ? `${tell1(one.r - n.d, 'len')} deep` : `${tell1(Math.max(0, n.d - one.r), 'len')} gap`)); b.title = parts[n.i].path.map(plain).join(' / '); b.onclick = () => { picked.clear(); picked.add(n.i); changed(); }; return b; });
  $('q-near').textContent = hits.length ? `Goes into ${hits.length === 1 ? '1 part' : `${hits.length} parts`}` : near1.length ? 'Clear. Nearest parts:' : 'Clear all around'; $('q-near').classList.toggle('bad', hits.length > 0); $('q-list').hidden = !rows.length; $('q-list').replaceChildren(...rows);
}
$('b-balls').onclick = () => { card('p-balls', 'b-balls'); paintBalls(); }; $('q-off').onclick = () => closeCards(); $('q-load').onclick = () => { if (phone()) closeCards(); fillFuel(); }; $('q-shoot').onclick = () => { if (phone()) closeCards(); shootFuel(); }; $('q-empty').onclick = emptyFuel; $('q-add').onclick = () => (one ? dropOne() : putOne());
$('q-size').onchange = () => { const v = $('q-size').value.trim().replace(',', '.'), m = /^([\d.]+)\s*(mm|cm|m|in|ft|yd|")?$/i.exec(v), d = m && +m[1] * LEN[m[2] === '"' ? 'in' : (m[2] || len).toLowerCase()][0]; if (d > 1 && d < 5000) { store.set('ball', Math.abs(d - 2 * BR()) < 0.01 ? 0 : d); if (one) { one.r = d / 2; checkOne(true); } redraw(); } $('q-size').blur(); paintBalls(); };
$('q-size').onkeydown = (e) => { e.stopPropagation(); if (e.key === 'Enter') $('q-size').blur(); }; $('q-stop').onchange = () => { if (one) moveOne(one.p); };

// ---------------------------------------------------------------- what is kept online
// Saved views belong to the person who made them, and follow them to any device. Notes are for the owner and the people
// who were given more than a look. Everyone else who opens the design gets no sign of them.
let cloud = null, me = '', who = null, mine = null, notes = [], canWrite = true, noNotes = false, people = {}; const withoutNotes = () => { noNotes = true; canWrite = false; notes = []; $('b-notes').hidden = true; $('p-notes').hidden = true; paintNotes(); };
const ownViews = () => (mine ? mine : store.get(mineKey(), [])), viewDoc = (name) => cloud.doc(`data/users/${me}/view-${mark32(name)}`);
function relist() { const was = states[stateAt]?.name; listStates(); stateAt = Math.max(0, states.findIndex((s) => s.name === was)); strip = ''; paintStates(); }
async function keepView(v) { if (mine) try { mine = [...mine.filter((s) => s.name !== v.name), v]; await viewDoc(v.name).set(JSON.parse(JSON.stringify({ kind: 'view', ...v, when: Date.now() }))); return `${v.name} saved. It is there on every device you sign in on`; } catch (e) { console.warn(e); } store.set(mineKey(), [...store.get(mineKey(), []).filter((s) => s.name !== v.name), v]); return `${v.name} saved in this browser`; }
async function dropView(name) { store.set(mineKey(), store.get(mineKey(), []).filter((q) => q.name !== name)); if (mine) { mine = mine.filter((s) => s.name !== name); try { await viewDoc(name).delete(); } catch (e) { console.warn(e); } } }
// The way back to the page of all designs: only someone who keeps its address in their own private data here ("home") sees the button.
function homeward(url) { const ok = typeof url === 'string' && url.startsWith('https://claude.ai/'); for (const a of document.querySelectorAll('.home')) { if (ok) a.href = url; else a.removeAttribute('href'); a.hidden = !ok; } }
async function connect() {
  if (FILES) return withoutNotes(); const C = globalThis.claude; if (!C?.use || connect.done) return; connect.done = true; const use = (n) => C.use(n).catch(() => null);
  use('embed').then(beside);
  const [d, u] = await Promise.all([use('db'), use('user')]); if (!d) return withoutNotes(); cloud = d; who = u; me = (await u?.id?.()) || ''; canWrite = (await u?.can?.('data.write')) !== false; let brought = false;
  if (canWrite) { use('comments').then((c) => { sayer = c; canSend(); }); use('dictation').then(hearing); d.collection('ink').onSnapshot((s) => { inks = new Map(s.docs.map((x) => [x.id, x.data()]).filter(([, v]) => Array.isArray(v.strokes) && Array.isArray(v.views))); paintNotes(); }, (e) => console.warn('ink', e.code)); }
  if (!canWrite) withoutNotes(); else d.collection('notes').onSnapshot((s) => { notes = s.docs.map((x) => ({ ...x.data(), id: x.id })).filter((n) => typeof n.text === 'string'); paintNotes(); named(); setTimeout(greet, 500); }, (e) => { console.warn('notes', e.code); if (/perm|denied|forbid/i.test(e.code)) withoutNotes(); });
  setTimeout(report, 2500); if (me) d.collection('data/users/' + me).onSnapshot((s) => {
    if (!s.metadata.fromCache) earlier(s.docs.find((x) => x.id === 'health')?.data());
    homeward(s.docs.find((x) => x.id === 'home')?.data()?.url);
    mine = s.docs.map((x) => x.data()).filter((v) => v.kind === 'view' && typeof v.name === 'string' && v.values).sort((a, b) => (a.when || 0) - (b.when || 0)); if (ready) relist();
    // Views that were saved in this browser before go along, once.
    if (!s.metadata.fromCache && !brought) { brought = true; const old = store.get(mineKey(), []).filter((v) => !mine.some((m) => m.name === v.name)); if (old.length) (async () => { for (const v of old) await viewDoc(v.name).set(JSON.parse(JSON.stringify({ kind: 'view', ...v, when: Date.now() }))); store.set(mineKey(), []); })().catch((e) => console.warn(e)); }
  }, (e) => { console.warn('views', e.code); mine = null; if (ready) relist(); });
}
async function named() { const ids = [...new Set(notes.map((n) => n.by).filter((i) => i && i !== me && !(i in people)))]; if (!ids.length || !who?.profiles) return; try { people = { ...people, ...(await who.profiles(ids)) }; paintNotes(); } catch { /* names stay out */ } }

// ---------------------------------------------------------------- notes and drawings on parts
// The review: a note or a drawing is for Claude until it is done, then it is back here to check, and it is finished once it looks good.
let writing = null, noteOn = '', noteDone = false, notePins = store.get('pins', true), pinKey = '', sending = 'off', sayer = null, shelf = null, inks = new Map(), greeted = false; const pinned = new Map();
const noteSpot = (n) => { const i = parts.findIndex((p) => p.name === n.part && p.side !== 'was'); return i < 0 ? null : { i, at: move(parts[i].m, Array.isArray(n.at) && n.at.length === 3 && n.at.every(Number.isFinite) ? unmove(parts[i].m0, n.at) : unmove(parts[i].m0, parts[i].mid0)) }; };
const stage = (n) => (!n.done ? 'open' : !n.ok && (n.answer || n.doneBy === 'claude') ? 'check' : 'over'), inOrder = (s) => notes.filter((n) => stage(n) === s).sort((a, b) => String(a.when).localeCompare(String(b.when))), openNotes = () => [...inOrder('check'), ...inOrder('open')];
const partName = (full) => plain(String(full).split('.').pop().replace(/\[(\d+)\]$/, (m, d) => ` ${+d + 1}`)), newId = () => 'n' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
function writeNote(i, spot, old) {                               // spot: the clicked point, in the part's own axes
  if (!canWrite) return hint('Only people who can edit this design can add notes'); writing = old ? { ...old } : { part: parts[i].name, at: move(parts[i].m0, spot || unmove(parts[i].m, parts[i].mid)).map((v) => +v.toFixed(3)) };
  if ($('p-notes').hidden) { if (sheetNow) sheet(''); card('p-notes', 'b-notes'); } const again = old && stage(old) === 'check'; $('n-for').textContent = again ? `What is still off on ${partName(writing.part)}?` : `On ${partName(writing.part)}`; $('n-form').hidden = false; $('n-text').value = again ? '' : old?.text || ''; paintNotes(); $('n-text').focus();
}
const keepAt = async (path, data) => { try { if (!cloud) throw Error('not connected'); const doc = cloud.doc(path); if (data === null) await doc.delete(); else await doc.set(data); return true; } catch (e) { console.warn(e); hint(cloud ? 'That could not be saved. Try again in a moment' : 'Notes work when the page is opened on claude.ai while signed in'); return false; } }, keepNote = (id, data) => keepAt('notes/' + id, data);
// A note that comes back after Claude's answer keeps what was said before.
function reopened(n, text) { const { id, answer, doneBy, doneAt, ok, sent, ...rest } = n, talk = [...(Array.isArray(n.talk) ? n.talk : [])]; if (answer) talk.push({ by: 'claude', text: String(answer), when: doneAt || '' }); if (text) talk.push({ by: me, text, when: new Date().toISOString() }); return { ...rest, done: false, talk: talk.slice(-12) }; }
const context = () => ({ version: info.savedAt || '', pose: Object.fromEntries(joints.map((J, j) => [J.name, +vals[j].toFixed(2)]).filter((_, j) => joints[j].follow === undefined && !joints[j].fixed)) });
// Speaking in place of typing. The words go into the box as they come, and stay there to be changed.
let mic = null, micOn = '', guess = '', hush = false;
const putGuess = (t) => { const f = $(micOn); if (!f) return; if (guess && f.value.endsWith(guess)) f.value = f.value.slice(0, -guess.length); t = f.value ? (/\s$/.test(f.value) || /^\s/.test(t) || !t ? t : ' ' + t) : t.trimStart(); guess = t; f.value = (f.value + t).slice(0, 4000); f.scrollTop = f.scrollHeight; if (D && f.value.trim()) plainAsk(); paintPens(); };
function hearing(d) {
  mic = d; for (const id of ['d-mic', 'n-mic']) $(id).hidden = !d; if (!d) return;
  d.onPartial(({ text }) => { if (!hush) putGuess(text); }); d.onFinal(({ text }) => { if (hush) return; putGuess(''); putGuess(text); guess = ''; });
  d.onState(({ state, reason }) => { const on = state === 'starting' || state === 'listening'; for (const id of ['d', 'n']) { const b = $(id + '-mic'); b.setAttribute('aria-pressed', on && micOn === id + '-text'); b.title = b.ariaLabel = on ? 'Stop listening' : 'Speak instead of typing'; } if (state !== 'idle') return; guess = ''; if (reason === 'unavailable') for (const id of ['d-mic', 'n-mic']) $(id).hidden = true; const why = { unavailable: 'Speaking is not available here. Type instead', not_granted: 'The microphone is off for this page. Its Permissions menu turns it on', rate_limited: 'The microphone is busy. Try again in a moment', upstream_error: 'That was not heard. Try again, or type' }[reason]; if (why) hint(why, false, 6000); });
  for (const id of ['d', 'n']) { $(id + '-mic').onclick = () => { if (d.active()) return void d.stop(); micOn = id + '-text'; guess = ''; hush = false; d.start().catch((e) => console.warn('dictation', e.code)); }; $(id + '-text').addEventListener('input', () => { if (d.active() && !hush) { hush = true; guess = ''; d.stop(); } }); }
}
const heard = async () => { if (mic?.active()) await mic.stop().catch(() => {}); };
async function saveNote() {
  await heard();
  const t = $('n-text').value.trim(); if (!t || !writing) return; const { id, ...rest } = writing, again = id && stage(writing) === 'check', b = $('n-save'); b.disabled = true;
  const data = again ? reopened(writing, t.slice(0, 4000)) : { ...rest, text: t.slice(0, 4000), by: rest.by || me, when: rest.when || new Date().toISOString(), done: false, ...(id ? {} : context()) }; delete data.sent; if (!id) data.pictures = await photos([], data);
  const ok = await keepNote(id || newId(), data); b.disabled = false; if (!ok) return; writing = null; $('n-form').hidden = true; paintNotes();
}
function goNote(n, look = true) {
  noteOn = n.id; const s = noteSpot(n), v = inks.get(n.id)?.views?.at(-1); if (s && look) { if (hidden.has(s.i)) show([s.i]); picked.clear(); if (!v) { picked.add(s.i); mateFor(s.i); } else mate(-1); changed(); if (v && n.pose) { const to = joints.map((J, j) => (J.name in n.pose && J.follow === undefined && !J.fixed ? +n.pose[J.name] : vals[j])); if (to.some((x, j) => Math.abs(x - vals[j]) > 0.01)) { remember(); byHand = true; glide(to); paintStates(); } } const f = v ? { q: v.q, at: v.at, s: v.s * Math.max(1, v.w / W, v.h / H) } : fitTo([s.i]); fly(v ? f : { s: Math.max(f.s, cam.s * 0.25), at: s.at }); }
  if ($('p-notes').hidden && !phone()) card('p-notes', 'b-notes'); paintNotes(); $('n-list').querySelector('.on')?.scrollIntoView({ block: 'nearest' });
}
// The version that a note was written on, if the design has changed since.
const versionThen = (n) => { const t = Date.parse(n.version || n.when), v = book.versions.find((q) => Date.parse(q.at) <= t + 1000); return v && v !== book.versions[0] ? v.id : ''; };
async function flip(n) { const then = versionThen(n); if (!then) return; const cam0 = { ...cam }; await travel(past.at === then ? '' : then, ''); Object.assign(cam, cam0); card('p-notes', 'b-notes'); if ($('p-notes').hidden) card('p-notes', 'b-notes'); noteOn = n.id; paintNotes(); redraw(true); }
function paintNotes() {
  if (!ready) return; const check = inOrder('check'), live = inOrder('open'), old = inOrder('over').reverse(), number = new Map(openNotes().map((n, k) => [n.id, k + 1])); $('n-count').textContent = check.length || live.length || ''; $('n-count').hidden = !(check.length + live.length); $('n-count').classList.toggle('back', check.length > 0); redraw(); paintTree(); if ($('p-notes').hidden) return;
  const act = (t, f, cls = 'link') => { const b = el('button', cls, t); b.type = 'button'; b.onclick = f; return b; };
  const one = (n) => {
    const s = noteSpot(n), d = new Date(n.when), st = stage(n), box = el('div', 'note' + (n.id === noteOn ? ' on' : '') + (st === 'over' ? ' done' : '')), by = !n.by || n.by === me ? '' : n.by === 'claude' ? 'Claude' : people[n.by]?.name || 'Someone', { id, ...data } = n, ink = inks.get(id);
    const top = el('button', 'to', el('i', '', st === 'over' ? '✓' : String(number.get(id))), el('span', '', partName(n.part)), el('small', '', [by, st === 'open' && n.sent ? 'sent' : '', Number.isNaN(+d) ? '' : d.toLocaleDateString(undefined, { month: 'short', day: 'numeric' })].filter(Boolean).join(', '))); top.onclick = () => goNote(n); top.disabled = !s && !ink; if (top.disabled) top.title = 'That part is no longer in the design';
    box.append(top); if (n.text) box.append(el('p', '', n.text)); if (ink?.strokes?.length) { const c = el('p', 'inked'); for (const k of new Set(ink.strokes.map((q) => q.c))) { const dot1 = el('i'); dot1.style.background = PENS[k] || PENS.red; c.append(dot1); } c.append('Drawing'); box.append(c); }
    for (const q of Array.isArray(n.talk) ? n.talk : []) box.append(el('p', q.by === 'claude' ? 'reply' : '', String(q.text || ''))); if (n.answer) box.append(el('p', 'reply', String(n.answer)));
    if (!canWrite) return box; const acts = el('div', 'acts'), then = st === 'check' && versionThen(n);
    if (st === 'check') acts.append(act('Looks good', async () => { if (await keepNote(id, { ...data, ok: true })) hint('Finished'); }), act('Not yet', () => writeNote(-1, null, n)), ...(then ? [act(past.at === then ? 'Show after' : 'Show before', () => flip(n))] : []));
    else if (st === 'open') acts.append(act(ink && !n.text ? 'Add words' : 'Edit', () => (ink ? penOn(noteSpot(n)?.i ?? 0, null, n) : writeNote(-1, null, n))), ...(ink || !noteSpot(n) ? [] : [act('Draw', () => penOn(noteSpot(n)?.i ?? 0, null, n))]), act('Done', () => keepNote(id, { ...data, done: true, ok: true })));
    else acts.append(act('Open again', () => keepNote(id, { ...reopened(n), done: false })));
    acts.append(act('Delete', async () => { const was = inks.get(id); if (!(await keepNote(id, null))) return; if (was) await keepAt('ink/' + id, null); hint('Deleted'); $('hint').append(act('Undo', async () => { $('hint').hidden = true; if (was) await keepAt('ink/' + id, was); keepNote(id, data); }, '')); })); box.append(acts); return box; };
  const list = [], fresh = live.filter((n) => !n.sent);
  if (check.length) list.push(el('h3', '', check.length === 1 ? 'Claude changed this. Is it right?' : `Claude changed these ${check.length}. Are they right?`), ...check.map(one));
  if (live.length) list.push(el('h3', '', 'For Claude'), ...live.map(one));
  if (!list.length && !writing) list.push(el('p', 'none', touchy ? 'Hold a part, then let go, to draw on it or add a note.' : 'Right-click a part to draw on it or add a note.'));
  if (old.length) { list.push(act(noteDone ? 'Hide what is finished' : `Show ${old.length} finished`, () => { noteDone = !noteDone; paintNotes(); })); if (noteDone) list.push(...old.map(one)); } $('n-list').replaceChildren(...list); $('n-pins').checked = notePins;
  const b = $('n-send'); b.hidden = !fresh.length || sending !== 'available'; b.textContent = fresh.length === 1 ? 'Send 1 to Claude' : `Send ${fresh.length} to Claude`; $('n-wait').hidden = !live.length; $('n-wait').textContent = !b.hidden ? 'Claude starts on them right away.' : fresh.length ? 'Saved. Claude reads these before the next change.' : 'Sent. The answers come back here to check.';
}
// Hands the open ones over at once. They stay in the list, so the next round finds them even if nobody presses this.
async function canSend() { try { sending = sayer ? await sayer.canSendToClaude() : 'off'; } catch { sending = 'off'; } if (!$('p-notes').hidden) paintNotes(); }
async function sendNotes() {
  const list = inOrder('open').filter((n) => !n.sent), b = $('n-send'); if (!list.length || !sayer) return; b.disabled = true; b.textContent = 'Sending';
  const say = (n) => { const last = Array.isArray(n.talk) && n.talk.filter((q) => q.by !== 'claude').at(-1)?.text; return `- ${partName(n.part)}: ${[last || n.text, inks.has(n.id) && (last || n.text ? '(see the drawing)' : 'see the drawing')].filter(Boolean).join(' ')}`.slice(0, 330); };
  let text = `Please work on my review of "${info.title}": ${list.length === 1 ? '1 note' : `${list.length} notes`}.\n${list.map(say).join('\n')}`; while (new TextEncoder().encode(text).length > 3700) text = text.slice(0, -200); text += '\nThe full notes are in this page\'s "notes" collection, with the pictures of my drawings. Steps: README, "The review".';
  try { await sayer.sendToClaude({ anchor: await sayer.anchorFor($('b-notes')), text }); const at = new Date().toISOString(); for (const { id, ...data } of list) await keepNote(id, { ...data, sent: at }); hint('Sent to Claude'); } catch (e) { console.warn(e); hint(e.code === 'consent_required' ? 'Not sent, because this page may not comment for you. The notes are saved' : 'It could not be sent now. The notes are saved, and Claude reads them before the next change', false, 6000); } b.disabled = false; canSend();
}
function greet() { if (greeted || !ready || !$('p-notes').hidden || document.body.classList.contains('drawing')) return; const n = inOrder('check'); if (!n.length) return; greeted = true; hint(n.length === 1 ? 'Claude answered 1 note' : `Claude answered ${n.length} notes`, false, 9000); const b = el('button', '', 'Check'); b.onclick = () => { $('hint').hidden = true; if ($('p-notes').hidden) { if (sheetNow) sheet(''); card('p-notes', 'b-notes'); } goNote(n[0]); }; $('hint').append(b); }

// ---- the pen
const PENS = { red: '#e5372b', orange: '#f08c00', green: '#1f9d45', blue: '#2563eb', purple: '#8b3fd6', black: '#1d1d1f' }; let pen = { tool: 'pen', c: 'red', w: 3.5, ...store.get('pen', {}) }, D = null;
const viewNow = () => ({ q: cam.q.map((v) => +v.toFixed(5)), at: cam.at.map((v) => +v.toFixed(2)), s: +cam.s.toFixed(5), w: Math.round(W), h: Math.round(H) });
// D: the drawing that is open. on: the part it is about. steps: what undo takes back.
function penOn(i, spot, old) {
  if (!canWrite || i < 0) return hint(canWrite ? 'Click a part first, then draw on it' : 'Only people who can edit this design can draw on it'); if (measuring) setMeasure(false); if (massing) setMass(false); if (explode) $('x-off').click(); if (sheetNow) sheet(''); closeCards(); writing = null; $('n-form').hidden = true; $('hint').hidden = true;
  const ink = old && inks.get(old.id), kept = !old && shelf?.part === parts[i].name ? shelf : null; shelf = null; D = kept || { part: parts[i].name, at: move(parts[i].m0, spot || unmove(parts[i].m, parts[i].mid)).map((v) => +v.toFixed(3)), old, text: old && stage(old) === 'open' ? old.text || '' : '', strokes: ink ? JSON.parse(JSON.stringify(ink.strokes)) : [], views: ink ? [...ink.views] : [], steps: [] };
  noteOn = old?.id || ''; plainAsk(); $('d-text').value = D.text; $('d-for').textContent = partName(D.part); picked.clear(); mate(-1); changed(); document.body.classList.add('drawing'); $('draw').hidden = false; if (ink) goNote(old); paintPens(); cv.style.cursor = 'crosshair'; redraw();
}
const plainAsk = () => { $('d-text').classList.remove('ask'); $('d-text').placeholder = mic ? 'Say or type what should change' : 'Type what should change'; $('d-save').textContent = 'Save'; };
function shutPen(why) {
  if (!D) return; heard(); const was = D; D = null; live1 = null; document.body.classList.remove('drawing'); $('draw').hidden = true; cv.style.cursor = ''; redraw(); if (why === 'saved') return; was.text = $('d-text').value;
  if (was.steps.length) { shelf = was; hint('Drawing put away', false, 7000); const b = el('button', '', 'Bring it back'); b.onclick = () => { $('hint').hidden = true; const i = parts.findIndex((p) => p.name === was.part); shelf = null; penOn(Math.max(0, i), null, was.old); if (D) Object.assign(D, { strokes: was.strokes, views: was.views, steps: was.steps, at: was.at, part: was.part }); $('d-text').value = was.text; paintPens(); redraw(); }; $('hint').append(b); }
}
function paintPens() {
  for (const [id, t] of [['d-pen', 'pen'], ['d-arrow', 'arrow'], ['d-rub', 'rub']]) $(id).setAttribute('aria-pressed', pen.tool === t); for (const b of $('d-colors').children) b.setAttribute('aria-pressed', b.dataset.c === pen.c); $('d-thick').setAttribute('aria-pressed', pen.w > 5); $('d-undo').disabled = !D?.steps.length; $('d-save').disabled = !D || !(D.strokes.length || $('d-text').value.trim()); store.set('pen', pen);
}
let live1 = null;                                               // the line that is being drawn, still flat on the screen
function inkDown(e) { if (pen.tool === 'rub') { live1 = { rub: true, gone: 0 }; return inkMove(e); } live1 = { k: pen.tool, c: pen.c, w: pen.w, s: [[e.clientX, e.clientY]] }; drawInk(); }
function inkMove(e) {
  if (!live1) return; const evs = e.getCoalescedEvents?.() || []; for (const v of evs.length ? evs : [e]) {
    if (live1.rub) { const hitOne = D.strokes.findIndex((s) => inkSpots(s).some((p, n, l) => n && toLine([v.clientX, v.clientY], l[n - 1], p) < 11)); if (hitOne >= 0) { D.steps.push(['rub', hitOne, D.strokes[hitOne]]); D.strokes.splice(hitOne, 1); paintPens(); } }
    else { const l = live1.s.at(-1); if (live1.k === 'arrow') live1.s = [live1.s[0], [v.clientX, v.clientY]]; else if (Math.hypot(v.clientX - l[0], v.clientY - l[1]) > 1.5) live1.s.push([v.clientX, v.clientY]); }
  } drawInk();                                                   // the lines alone, so that the pen keeps up on a big model
}
const toLine = (p, a, b) => { const x = b[0] - a[0], y = b[1] - a[1], l = x * x + y * y, t = l ? Math.max(0, Math.min(1, ((p[0] - a[0]) * x + (p[1] - a[1]) * y) / l)) : 0; return Math.hypot(p[0] - a[0] - x * t, p[1] - a[1] - y * t); };
function thin(l, far) { if (l.length < 3) return l; let most = 0, at = 0; for (let n = 1; n < l.length - 1; n++) { const d = toLine(l[n], l[0], l.at(-1)); if (d > most) { most = d; at = n; } } return most > far ? [...thin(l.slice(0, at + 1), far).slice(0, -1), ...thin(l.slice(at), far)] : [l[0], l.at(-1)]; }
// Lays a finished line onto the part that it is about, so that it stays there when the model turns. Where it leaves the part, it goes on at the same depth.
function inkUp() {
  const s = live1; live1 = null; if (!s || s.rub) return redraw(); let l = s.k === 'arrow' ? s.s : thin(s.s, 0.7); for (let far = 1; l.length > 70; far += 0.6) l = thin(s.s, far); const long1 = l.reduce((t, p, n) => t + (n ? Math.hypot(p[0] - l[n - 1][0], p[1] - l[n - 1][1]) : 0), 0); if (s.k === 'arrow' && long1 < 12) return redraw(); if (long1 < 2) l = [l[0], [l[0][0] + 0.8, l[0][1]]];
  if (s.k === 'pen' && long1 > 40 && Math.hypot(l[0][0] - l.at(-1)[0], l[0][1] - l.at(-1)[1]) < Math.max(18, long1 * 0.12)) l.push(l[0]); const main = parts.findIndex((p) => p.name === D.part), X0 = Math.max(0, Math.floor(Math.min(...l.map((p) => p[0]))) - 1), Y0 = Math.max(0, Math.floor(Math.min(...l.map((p) => p[1]))) - 1), seen1 = idsIn(X0, Y0, Math.min(W, Math.max(...l.map((p) => p[0])) + 2) - X0, Math.min(H, Math.max(...l.map((p) => p[1])) + 2) - Y0, false, false, true), under1 = l.map(([x, y]) => seen1(x, y)), often = new Map(); for (const i of s.k === 'arrow' ? [under1[1]] : under1) if (i >= 0) often.set(i, (often.get(i) || 0) + 1);
  const t = qrows(cam.q)[2], depth = (i, p) => { const h = i >= 0 && seen(i) ? hit(i, ...p) : null; return h ? dot(h.at, t) : null; }; let on = main, z = l.map((p) => depth(main, p)), most = [...often].sort((a, b) => b[1] - a[1])[0]?.[0] ?? -1;
  if (s.k === 'arrow' && most >= 0 && most !== main) { on = most; z = l.map((p) => depth(on, p)); } else if (z.every((v) => v === null) && most >= 0) { const mid = [l.reduce((a, p) => a + p[0], 0) / l.length, l.reduce((a, p) => a + p[1], 0) / l.length], a = main >= 0 && toScreen(parts[main].mid), about = a && Math.hypot(a[0] - mid[0], a[1] - mid[1]) < long1 / 3; if (!about) { on = most; z = l.map((p) => depth(on, p)); } }
  if (on < 0) on = 0; const base = dot(parts[on].mid, t); if (s.k === 'arrow') { z[1] ??= base; z[0] = z[1]; } const known = z.map((v, n) => (v === null ? -1 : n)).filter((n) => n >= 0);
  z = z.map((v, n) => { if (v !== null) return v; if (!known.length) return base; const a = known.filter((k) => k < n).at(-1), b = known.find((k) => k > n); return a === undefined ? z[b] : b === undefined ? z[a] : z[a] + ((z[b] - z[a]) * (n - a)) / (b - a); });
  const P = parts[on], pts = l.map(([x, y], n) => { const w = toWorld(x, y); return move(P.m0, unmove(P.m, add(w, t, z[n] - dot(w, t)))).map((v) => +v.toFixed(2)); }), v = viewNow(), same = D.views.findIndex((q) => JSON.stringify([q.q, q.at, q.s]) === JSON.stringify([v.q, v.at, v.s])); if (same < 0) D.views.push(v);
  // What a line goes around, for whoever reads the note without the picture.
  const shut1 = s.k === 'pen' && long1 > 40 && Math.hypot(l[0][0] - l.at(-1)[0], l[0][1] - l.at(-1)[1]) < Math.max(18, long1 * 0.12); let round = [];
  if (shut1) { const xs = l.map((p) => p[0]), ys = l.map((p) => p[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys), n = new Map(); for (let a = 0.5; a < 9; a++) for (let b = 0.5; b < 9; b++) { const x = x0 + ((x1 - x0) * a) / 9, y = y0 + ((y1 - y0) * b) / 9; let odd = false; for (let i = 0, j = l.length - 1; i < l.length; j = i++) if (l[i][1] > y !== l[j][1] > y && x < ((l[j][0] - l[i][0]) * (y - l[i][1])) / (l[j][1] - l[i][1]) + l[i][0]) odd = !odd; if (odd) { const i = seen1(x, y); if (i >= 0) n.set(i, (n.get(i) || 0) + 1); } } round = [...n].sort((a, b) => b[1] - a[1]).slice(0, 8).map(([i]) => parts[i].name); }
  const touches1 = [...often].sort((a, b) => b[1] - a[1]).slice(0, 6).map(([i]) => parts[i].name); D.strokes.push({ k: s.k, c: s.c, w: s.w, on: P.name, t: unmoveWay(P, t), v: same < 0 ? D.views.length - 1 : same, p: pts.flat(), ...(shut1 && { shut: true }), ...(round.length && { round }), ...(touches1.length && { over: touches1 }) }); D.steps.push(['add']); paintPens(); redraw();
}
// A direction in the part's own axes, and back.
const unmoveWay = (P, t) => { const a = unmove(P.m, t), b = unmove(P.m, [0, 0, 0]); return a.map((v, k) => +(v - b[k]).toFixed(4)); };
function inkUndo() { const s = D?.steps.pop(); if (!s) return; if (s[0] === 'add') D.strokes.pop(); else D.strokes.splice(s[1], 0, s[2]); paintPens(); redraw(); }
const inkSpots = (s) => { const i = parts.findIndex((p) => p.name === s.on && p.side !== 'was'), out = []; for (let n = 0; n < s.p.length; n += 3) { const q = s.p.slice(n, n + 3); out.push(toScreen(i < 0 ? q : move(parts[i].m, unmove(parts[i].m0, q)))); } return out; };
const facing = (s) => { const i = parts.findIndex((p) => p.name === s.on && p.side !== 'was'); if (i < 0 || !s.t) return 1; const a = move(parts[i].m, s.t), b = move(parts[i].m, [0, 0, 0]); return dot(add(a, b, -1), qrows(cam.q)[2]); };
const wayOf = (l, k, w) => { const f = (p) => `${p[0].toFixed(1)} ${p[1].toFixed(1)}`; if (k === 'arrow') { const [a, b] = [l[0], l.at(-1)], x = b[0] - a[0], y = b[1] - a[1], n = Math.hypot(x, y) || 1, u = [x / n, y / n], h = Math.min(9 + 2.2 * w, n * 0.6), e = (s) => f([b[0] - u[0] * h - s * u[1] * h * 0.6, b[1] - u[1] * h + s * u[0] * h * 0.6]); return `M${f(a)}L${f(b)}M${e(1)}L${f(b)}L${e(-1)}`; } if (l.length < 3) return `M${l.map(f).join('L')}`; let d = `M${f(l[0])}`; for (let n = 1; n < l.length - 1; n++) d += `Q${f(l[n])} ${f([(l[n][0] + l[n + 1][0]) / 2, (l[n][1] + l[n + 1][1]) / 2])}`; return d + `L${f(l.at(-1))}`; };
function lines() {                                              // every line to show now, as [path, color, width, strength]
  const out = [], put = (s) => { const way = facing(s); out.push([wayOf(inkSpots(s), s.k, s.w), PENS[s.c] || PENS.red, s.w, way > 0.12 ? 1 : 0.22]); }; if (D) D.strokes.forEach(put); else if (!measuring && !explode && !document.body.classList.contains('bare')) for (const n of notePins ? openNotes() : notes.filter((q) => q.id === noteOn)) { const s = noteSpot(n), ink = inks.get(n.id); if (ink && (n.id === noteOn || !s || seen(s.i))) ink.strokes?.forEach(put); }
  if (live1?.s) out.push([wayOf(live1.s, live1.k, live1.w), PENS[live1.c], live1.w, 1]); return out;
}
let inkKey = ''; function drawInk() {
  const l = lines(), key = JSON.stringify(l); if (key === inkKey) return; inkKey = key; $('ink').replaceChildren(...l.flatMap(([d, c, w, a]) => [[c === PENS.black ? '#fffc' : '#fff9', w + 2.4], [c, w]].map(([color, wide]) => { const p = document.createElementNS(NSVG, 'path'); p.setAttribute('d', d); p.setAttribute('stroke', color); p.setAttribute('stroke-width', wide); if (a < 1) p.setAttribute('opacity', a); return p; })));
}
// A picture of the model with the lines on it, from each view that was drawn in. It goes along with the note, so that Claude sees what was meant.
const shoot1 = (paths, spot) => new Promise((done) => { draw(); if (gear) { gear = 0; stale = 2; draw(); } finish(); const wide = Math.min(1500, cv.width), k = wide / cv.width, c = document.createElement('canvas'); c.width = wide; c.height = Math.round(cv.height * k); const x = c.getContext('2d'); x.fillStyle = getComputedStyle(document.body).backgroundColor; x.fillRect(0, 0, c.width, c.height); x.drawImage(cv, 0, 0, c.width, c.height); const z = c.width / W; x.scale(z, z); x.lineCap = x.lineJoin = 'round';
  for (const [d, color, w, a] of paths) for (const [col, wide1] of [['#fff', w + 2.4], [color, w]]) { x.globalAlpha = a; x.strokeStyle = col; x.lineWidth = wide1; x.stroke(new Path2D(d)); } x.globalAlpha = 1; if (spot) { x.fillStyle = '#e5372b'; x.strokeStyle = '#fff'; x.lineWidth = 2.5; x.beginPath(); x.arc(spot[0], spot[1], 8, 0, 7); x.fill(); x.stroke(); } c.toBlob(done, 'image/jpeg', 0.86); });
async function photos(strokes, note) {
  const out = []; let store1 = null; try { store1 = await globalThis.claude?.use?.('assets'); } catch { /* none here */ } if (!store1) return out; const was = { ...cam };
  try { const views1 = strokes.length ? [...new Set(strokes.map((s) => s.v))].slice(-4) : [-1], shots = []; for (const v of views1) { if (v >= 0) { const q = D.views[v]; Object.assign(cam, { q: q.q, at: q.at, s: q.s * Math.max(1, q.w / W, q.h / H) }); } const i = parts.findIndex((p) => p.name === note.part); shots.push(shoot1(strokes.map((s) => [wayOf(inkSpots(s), s.k, s.w), PENS[s.c] || PENS.red, s.w, facing(s) > 0.12 ? 1 : 0.2]), strokes.length || i < 0 ? null : toScreen(move(parts[i].m, unmove(parts[i].m0, note.at))))); } Object.assign(cam, was); draw(); for (const b of await Promise.all(shots)) if (b) out.push((await store1.upload(b)).id); }
  catch (e) { console.warn('picture', e); } Object.assign(cam, was); redraw(); return out;
}
// The drawing in words: what each line is, where it is, and which parts it goes over or around.
const inWords = (s) => { const at = [0, 1, 2].map((k) => s.p.filter((_, n) => n % 3 === k)), lo = at.map((l) => Math.min(...l)), hi = at.map((l) => Math.max(...l)), r = (l) => l.map((v) => Math.round(v)).join(', '), over = s.over?.length ? `, over ${s.over.join(', ')}` : ''; return s.k === 'arrow' ? `${s.c} arrow that points at (${r(s.p.slice(-3))}) on ${s.on}, from the side (${r(s.p.slice(0, 3))})` : s.shut ? `${s.c} loop, from (${r(lo)}) to (${r(hi)}), around ${(s.round || [s.on]).join(', ')}${over}` : `${s.c} line, from (${r(s.p.slice(0, 3))}) to (${r(s.p.slice(-3))})${over}`; };
async function saveInk() {
  await heard(); if (!D) return; if (D.strokes.length && !$('d-text').value.trim() && !D.asked && !(D.old && D.old.text)) { D.asked = true; $('d-text').classList.add('ask'); $('d-text').placeholder = mic ? 'Say or type what the drawing means' : 'Type what the drawing means'; $('d-save').textContent = 'Save anyway'; return $('d-text').focus(); } const text = $('d-text').value.trim().slice(0, 4000); if (!D.strokes.length && !text) return; const b = $('d-save'); b.disabled = true; b.textContent = 'Saving'; const o = D.old, again = o && stage(o) === 'check', id = o?.id || newId(), { id: _, ...rest } = o || {};
  const data = { ...(again ? reopened(o, text) : { ...rest, part: rest.part || D.part, at: rest.at || D.at, text, by: rest.by || me, when: rest.when || new Date().toISOString(), done: false }), ...context(), drawing: D.strokes.map(inWords).slice(0, 40) }; delete data.sent; data.pictures = await photos(D.strokes, data);
  const ok = (D.strokes.length ? await keepAt('ink/' + id, { strokes: D.strokes, views: D.views }) : true) && (await keepNote(id, JSON.parse(JSON.stringify(data)))); b.textContent = 'Save'; b.disabled = false; if (!ok) return; shutPen('saved'); noteOn = id; if (phone()) return hint('Saved in Review, for Claude'); if ($('p-notes').hidden) card('p-notes', 'b-notes'); paintNotes();
}
for (const [c, v] of Object.entries(PENS)) { const b = el('button'); b.type = 'button'; b.dataset.c = c; b.title = b.ariaLabel = c[0].toUpperCase() + c.slice(1); b.style.setProperty('--c', v); b.onclick = () => { pen.c = c; if (pen.tool === 'rub') pen.tool = 'pen'; paintPens(); }; $('d-colors').append(b); }
for (const [id, t] of [['d-pen', 'pen'], ['d-arrow', 'arrow'], ['d-rub', 'rub']]) $(id).onclick = () => { pen.tool = t; paintPens(); };
$('d-thick').onclick = () => { pen.w = pen.w > 5 ? 3.5 : 7; paintPens(); }; $('d-undo').onclick = inkUndo; $('d-no').onclick = () => shutPen(); $('draw').onsubmit = (e) => { e.preventDefault(); saveInk(); }; $('d-text').oninput = () => { if ($('d-text').value.trim()) plainAsk(); paintPens(); }; $('d-text').onkeydown = (e) => { e.stopPropagation(); if (e.key === 'Escape') cv.focus(); if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); saveInk(); } };

// The numbers on the model. That of a drawing stands where its first line ends, so that it covers nothing.
const inkSpot = (n) => { const s = inks.get(n.id)?.strokes?.[0], i = s ? parts.findIndex((p) => p.name === s.on && p.side !== 'was') : -1; if (i < 0) return null; const m = s.k === 'arrow' ? 0 : [...s.p.keys()].filter((k) => k % 3 === 2).reduce((a, k) => (s.p[k] > s.p[a] ? k : a), 2) - 2; return { i, at: move(parts[i].m, unmove(parts[i].m0, s.p.slice(m, m + 3))) }; };
function drawNotes() {
  drawInk(); const list = notePins && !D && !measuring && explode === 0 && !document.body.classList.contains('bare') ? openNotes().map((n, k) => ({ n, k, s: inkSpot(n) || noteSpot(n) })).filter((x) => x.s && seen(x.s.i) && (!cut.on || dot(x.s.at, cut.n) <= cut.d + 0.05)) : [], key = list.map((x) => x.n.id + x.k + stage(x.n) + (x.n.id === noteOn)).join();
  if (key !== pinKey) { pinKey = key; pinned.clear(); $('tags').replaceChildren(...list.map(({ n, k }) => { const b = el('button', (n.id === noteOn ? 'on' : '') + (stage(n) === 'check' ? ' back' : ''), String(k + 1)); b.title = n.text || 'Drawing'; b.setAttribute('aria-label', `Note ${k + 1}`); b.onclick = () => { if ($('p-notes').hidden) card('p-notes', 'b-notes'); goNote(notes.find((q) => q.id === n.id) || n, false); }; pinned.set(n.id, b); return b; })); }
  for (const { n, s } of list) { const [x, y] = toScreen(s.at); pinned.get(n.id).style.transform = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px)`; }
  const rings = clashing() && clashes.fresh ? clashes.filter((c) => !c.fit || clashFits).slice(0, 60) : []; let d = ''; for (const c of rings) { const [x, y] = toScreen(c.at), r = Math.max(9, Math.max(...c.size) / cam.s / 2 + 5); if (r < 60) d += `M${(x - r).toFixed(1)} ${y.toFixed(1)}a${r.toFixed(1)} ${r.toFixed(1)} 0 1 0 ${(2 * r).toFixed(1)} 0a${r.toFixed(1)} ${r.toFixed(1)} 0 1 0 ${(-2 * r).toFixed(1)} 0`; } $('rings').firstElementChild.setAttribute('d', d);
}
$('n-form').onsubmit = (e) => { e.preventDefault(); saveNote(); }; $('n-text').onkeydown = (e) => { e.stopPropagation(); if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) saveNote(); if (e.key === 'Escape') $('n-no').click(); }; $('n-no').onclick = () => { heard(); writing = null; $('n-form').hidden = true; paintNotes(); }; $('n-pins').onchange = () => { notePins = $('n-pins').checked; store.set('pins', notePins); redraw(); };
$('n-draw').onclick = () => { const w = writing; if (!w) return; const i = parts.findIndex((p) => p.name === w.part), t = $('n-text').value; penOn(Math.max(0, i), w.id ? null : unmove(parts[Math.max(0, i)].m0, w.at), w.id ? notes.find((n) => n.id === w.id) : null); if (D && t) { $('d-text').value = t; paintPens(); } };
$('b-notes').onclick = () => { card('p-notes', 'b-notes'); paintNotes(); if (!$('p-notes').hidden) canSend(); }; $('n-off').onclick = () => { $('n-no').click(); closeCards(); }; $('n-send').onclick = sendNotes;

// ---------------------------------------------------------------- earlier versions
// The newest version is in model.json. An earlier one is in the history folder, with only those shapes that the newest one lacks.
let book = { versions: [], packs: [] }, past = { at: '', against: '' }, diff = null, side = 'both'; const texts = new Map(), packs = new Map(), PACKS = 3;
const MARK = { new: ['Added', '#2da44e'], gone: ['Removed', '#e5484d'], shape: ['Changed shape', '#f0a020'], moved: ['Moved', '#3e7bfa'], color: ['New color', '#a15ee0'] };
const versionOf = (id) => (id ? book.versions.find((v) => v.id === id) : book.versions[0]), clock = (v) => { const d = new Date(v.at); return `${d.toLocaleDateString(undefined, { month: 'short', day: 'numeric' })}, ${d.toLocaleTimeString(undefined, { hour: 'numeric', minute: '2-digit' })}`; };
let quick = false;                                               // a computer shows the light copy for the moment that the full shapes take to come
async function modelAt(id) {
  const v = id && versionOf(id), file = v?.file || 'model.json'; if (id && !v) throw Error('that version is no longer kept');
  if (!texts.has(file)) texts.set(file, file === 'model.json' ? await (async (r) => { if (!r.ok) throw Error(`${file} answered ${r.status}`); return r.text(); })(await ask(file)) : new TextDecoder().decode(await unzip(file, 1e6, () => {}))); const got = JSON.parse(texts.get(file)); if (file === 'model.json') texts.delete(file); const M = { info: got[0], kinds: got[1].kinds, parts: got.slice(2) };
  if (!lean && !quick) return M; if (file === 'model.json' && slim === null) { slim = false; try { const r = await ask('light.json'); if (r.ok) { slimText = await r.text(); const L = JSON.parse(slimText); if (L.of === mark32(JSON.stringify(M.kinds.map((k) => [k.v, k.i])))) slim = { packed: L.packed, bytes: L.bytes, far: L.far || 1, full: M.kinds, detail: L.detail && new Map(L.detail.map(([n, a, b]) => [n, [a, b]])) }; } } catch (e) { console.warn('no light copy', e); } }
  if (!slim) return M; const thin = JSON.parse(slimText).kinds; if (file === 'model.json') M.kinds = thin; else { const by = new Map(thin.map((k) => [k.h, k])); M.kinds = M.kinds.map((k) => by.get(k.h) || k); } return M;
}
const shapesOf = (I, tell) => (slim ? unzip('light.bin.txt', slim.packed, tell, slim.bytes) : unzip('model.bin.txt', I.packed || 1e6, tell, I.bytes || 0));
function lengths(list, raw) { let o = 0; return list.map((k) => { const from = o; o += 13 * k.v + 3 * k.i + 3 * k.l + (k.c ? 2 * k.v : 0) + 9 * k.e + 3 * k.f; const T = raw.subarray(o, o + k.f); o += k.f; let n = 0; for (const t of T) if (t > 1) n++; o += 20 * n; if (k.was) o += 3 * (k.f + k.e); return [k.h, from, o]; }); }
// Puts together what is asked for: one version, or one version with the parts of another that differ.
async function gather(at, against, tell) {
  quick = !lean && !at && !against; if (!lean) slim = null; if (!at && !against) { const M = await modelAt(''); return { ...M, raw: () => shapesOf(M.info, tell) }; }
  const A = await modelAt(at), B = against ? await modelAt(against) : null, first = new Map(A.kinds.map((k, n) => [k.h, n])); A.info.paints = [...(A.info.paints || [])];
  if (B) {
    const J = A.info.joints || [], same = (B.info.joints || []).map((j) => { const n = J.findIndex((q) => q.name === j.name && q.type === j.type); return n < 0 ? undefined : n; }), kindAt = B.kinds.map((k) => { if (!first.has(k.h)) { first.set(k.h, A.kinds.length); A.kinds.push(k); } return first.get(k.h); });
    for (const p of A.parts) p.side = 'now'; for (const p of B.parts) if (!p.only) A.parts.push({ ...p, kind: kindAt[p.kind], j: p.j === undefined ? undefined : same[p.j], side: 'was' }); A.parts = A.parts.filter((p) => !p.only);
  }
  // The assemblies are those of the newest version, so that both versions stand in the same list.
  const top = await modelAt(''), sorted = new Map(top.parts.map((p) => [p.name, p.g])); if (top.info.names) A.info.names = { ...A.info.names, ...top.info.names }; for (const p of A.parts) p.g = sorted.get(p.name) || p.g;
  return { ...A, raw: async () => {
    const want = new Set(A.kinds.map((k) => k.h)), got = new Map(), live = await modelAt(''), files = book.packs.filter((p) => p.shapes.some(([h]) => want.has(h))); let n = 0; const all = files.length + 1;
    if (live.kinds.some((k) => want.has(k.h))) { const raw = await shapesOf(live.info, (f) => tell(f / all)); for (const [h, a, b] of lengths(live.kinds, raw)) if (want.has(h)) got.set(h, { b: raw.subarray(a, b), paints: live.info.paints || [] }); }
    for (const p of files) { n++; const raw = await unzip(p.file, 1e6, (f) => tell((n + f) / all)); let o = 0; for (const [h, l] of p.shapes) { if (want.has(h) && !got.has(h)) got.set(h, { b: raw.subarray(o, o + l), paints: p.paints }); o += l; } }
    const L = A.info.paints, parts1 = A.kinds.map((k) => { const g = got.get(k.h); if (!g) throw Error('a shape of that version is missing'); if (k.c) k.map = B ? [] : g.paints.map((c) => { const x = L.indexOf(c); return x < 0 ? L.push(c) : x + 1; }); return g.b; }), raw = new Uint8Array(parts1.reduce((s, b) => s + b.length, 0)); let o = 0; for (const b of parts1) { raw.set(b, o); o += b.length; } return raw;
  } };
}
// Tells apart what is new, gone, changed in shape, moved or painted. A part counts as the same when its name, its shape and its place are.
function sortOut() {
  const old = new Map(parts.filter((p) => p.side === 'was').map((p) => [p.name, p])), close = (a, b, f, z = 0) => Math.abs(a - b) <= f * Math.max(Math.abs(a), Math.abs(b)) + z, drop = new Set();
  const turned = (p, B) => { const r = [0, 1, 2].map((a) => [p.m[a], p.m[a + 3], p.m[a + 6]]), h = r.map((q) => [0, 1, 2].map((b) => q[0] * B.S[0][b] + q[1] * B.S[1][b] + q[2] * B.S[2][b])); return h.map((q) => r.map((x) => dot(q, x))); };
  for (const p of parts) {
    if (p.side !== 'now') continue; const q = old.get(p.name); if (!q) { p.mark = 'new'; continue; } old.delete(p.name); const a = kinds[p.kind], b = kinds[q.kind], still = p.m.every((v, k) => Math.abs(v - q.m[k]) < (k < 9 ? 1e-5 : 5e-3));
    if (a !== b || !still) {
      const X = bodyOf(a), Y = bodyOf(b), size = Math.cbrt(X.V || 1), alike = (a.was?.[1] ?? a.i) === (b.was?.[1] ?? b.i) && a.f === b.f && a.e === b.e ? 3e-4 : 3e-6, one = a === b || (close(X.V, Y.V, alike) && close(X.A, Y.A, alike * 3) && principal(X.S).every((v, k) => close(v, principal(Y.S)[k], alike * 4, X.V * size * size * 1e-5)));
      const c = move(p.m, X.c), d = move(q.m, Y.c), T = turned(p, X), U = turned(q, Y), w = T[0][0] + T[1][1] + T[2][2]; p.far = q.far = Math.hypot(...add(c, d, -1)); if (!one) p.mark = q.mark = 'shape'; else if (p.far > 0.05 || T.some((r, i) => r.some((v, k) => Math.abs(v - U[i][k]) > 2e-3 * w + 1e-9))) p.mark = q.mark = 'moved';
    }
    if (!p.mark) { drop.add(q); if (p.color !== q.color || (p.alpha || 1) !== (q.alpha || 1)) p.mark = 'color'; }
  }
  for (const q of old.values()) q.mark = 'gone'; parts = parts.filter((p) => !drop.has(p)); diff = {}; for (const m in MARK) diff[m] = []; parts.forEach((p, i) => { if (p.mark && (p.side === 'now' || p.mark === 'gone')) diff[p.mark].push(i); });
}
function paintSides() { for (const p of parts) if (p.side) { p.glass ??= p.alpha || 1; const c = p.mark ? (p.side === 'was' && side === 'both' ? '#e5484d' : MARK[p.mark][1]) : p.color; p.rgb = [1, 3, 5].map((j) => parseInt(c.slice(j, j + 2), 16) / 255); p.alpha = p.side === 'was' && p.mark !== 'gone' && side === 'both' ? 0.3 : p.mark ? p.glass : 1; } }
function setSide(s) { side = s; paintSides(); for (const i of [...picked]) if (away(i)) picked.delete(i); changed(); paintHistory(); }
const lost = () => { refining++; aideGone(); massGone(); for (const k of kinds) { dropCloser(k); for (const [f, x] of k.bin1 || []) gl[f](x); k.bin1 = null; } for (const [f, x] of junk.splice(0)) gl[f](x); };
let travelling = false;
async function travel(at, against) {
  if (travelling || (at === past.at && against === past.against)) return; travelling = true; halt(); if (measuring) setMeasure(false); if (massing) setMass(false); const s = { ...keep(), at, against, side: 'both' }, open = !$('p-history').hidden; if (!s.cut.on) delete s.cut; ready = false; $('load').hidden = false; $('l-text').textContent = 'Loading that version'; $('l-bar').style.width = '0';
  try { await start(s); } catch (e) { console.error(e); await start({ ...s, at: '', against: '' }); hint(`That version could not be opened: ${e.message}`); } travelling = false; if (open) { $('p-history').hidden = false; $('b-history').setAttribute('aria-pressed', true); } paintHistory();
}
function paintHistory() {
  paintTools(); if ($('p-history').hidden) return; const now = versionOf(past.at), old = versionOf(past.against), out = [], btn = (t, f, cls = 'link') => { const b = el('button', cls, t); b.onclick = f; return b; }, kg = (v) => (v.grams ? tell1(v.grams, 'mass') : '');
  if (diff) {
    const seg = el('div', 'seg'); seg.setAttribute('role', 'group'); for (const [k, t] of [['before', 'Before'], ['both', 'Both'], ['now', 'After']]) { const b = btn(t, () => setSide(k), ''); b.setAttribute('aria-pressed', side === k); seg.append(b); } out.push(el('p', 'span', `${clock(old)} to ${clock(now)}${now === book.versions[0] ? ', the latest' : ''}`), seg);
    const dm = (now.grams || 0) - (old.grams || 0); if (Math.abs(dm) >= 1) out.push(el('p', 'span', `Mass ${dm > 0 ? '+' : '−'}${tell1(Math.abs(dm), 'mass')}, now ${kg(now)}`)); let any = false;
    for (const m in MARK) { const l = diff[m]; if (!l.length) continue; any = true; const h = el('h3', '', el('i'), `${MARK[m][0]}, ${l.length}`); h.firstChild.style.background = MARK[m][1]; const same = new Set(l.map((i) => parts[i].name)), rows1 = heads(new Set(parts.map((_, i) => i).filter((i) => same.has(parts[i].name)))), box = el('div', 'diffs'); for (const n of rows1.slice(0, 60)) { const L = n.list.filter((i) => l.includes(i)), b = btn('', () => { picked.clear(); L.forEach((i) => picked.add(i)); mateFor(-1); changed(); fly(fitTo(L)); }, ''); b.append(el('span', '', nodeName(n)), el('em', '', m === 'moved' && parts[L[0]].far > 0.05 ? tell1(parts[L[0]].far, 'len') : L.length > 1 ? `${L.length} parts` : '')); b.title = wayTo({ path: n.key.split('.') }).join(' / '); box.append(b); } if (rows1.length > 60) box.append(el('p', '', `and ${rows1.length - 60} more`)); out.push(h, box); }
    if (!any) out.push(el('p', '', 'No part differs between these two.')); out.push(btn('Stop comparing', () => travel(past.at, ''), 'soft'));
  } else {
    if (past.at) out.push(el('p', 'span', `You are looking at ${clock(now)}.`), btn('Back to the latest', () => travel('', ''), 'soft'));
    if (!book.versions.length) out.push(el('p', '', 'Versions are kept from the next update of this design on.')); else if (book.versions.length === 1) out.push(el('p', '', 'This is the first version that was kept. The next update adds another.'));
    book.versions.forEach((v, n) => {
      const here = v === now, box = el('div', 'ver' + (here ? ' on' : ''), el('b', '', v.title || 'Update'), el('small', '', [n ? clock(v) : `Latest, ${clock(v)}`, `${v.parts} parts`, kg(v)].filter(Boolean).join(' · '))); if (v.reason) box.title = v.reason; const acts = el('div', 'acts'); if (!here) acts.append(btn('View', () => travel(n ? v.id : '', '')), btn('Compare', () => { const a = book.versions.indexOf(now), [late, early] = a < n ? [a, n] : [n, a]; travel(late ? book.versions[late].id : '', book.versions[early].id); }));
      else if (n && v.source) acts.append(btn('Go back to this one', async () => { const t = `Roll "${info.title}" back to the version of ${clock(v)} (${v.title || 'no title'}, version ${v.id}). Keep the versions after it in the history.`; try { await navigator.clipboard.writeText(t); hint('Copied. Paste it to Claude to put the 3D model back', false, 6000); } catch { hint(t, false, 15000); } })); if (acts.children.length) box.append(acts); out.push(box);
    });
  }
  $('h-out').replaceChildren(...out);
}
$('b-history').onclick = () => { card('p-history', 'b-history'); paintHistory(); }; $('h-off').onclick = () => closeCards();

// ---------------------------------------------------------------- start
const mark32 = (s) => { let h = 2166136261; for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619); return h >>> 0; };
const names = (set) => [...set].map((i) => parts[i].name);
const keep = () => (ready ? { v: 1, hash: location.hash, ...past, side, cam: { ...cam }, hidden: names(hidden), ghost: names(ghost), picked: names(picked), isolated: isolated && names(isolated), alone, only, cut: { ...cut }, folded: !opened.has('section'), explode, joints: Object.fromEntries(joints.map((J, j) => [J.name, vals[j]])), mate: joints[acts]?.name, state: byHand ? null : states[stateAt]?.name, stateAt, scene, open: [...openRows], layers: [...layerOn], panel: !document.body.classList.contains('nopanel'), search: $('search').value } : {});
const topOf = (k) => { const top = [0, 0, 0]; for (let j = 0; j < k.pos.length; j++) { const c = j & 3; if (c < 3 && k.pos[j] > top[c]) top[c] = k.pos[j]; } return top; };
let told = false;
async function library() { if (book.versions.length) return; try { const r = await bring('history.json'); if (r.ok) book = await r.json(); } catch { /* none are kept yet */ } if (ready) paintHistory(); }
let stopped = 0;
// ---------------------------------------------------------------- a design's own layer
// This file is the base: it is the same in every viewer, and nobody changes it for one design. What only one design needs, such as
// a simulation of its own, lives in the folder "layer" beside its model. layer/layer.js exports functions, and each gets the object
// "cad" from below. That object is all that a layer knows of the base, so the base can change under it. What "cad" offers is written down in the
// README, "A design's own layer". Things may be added to it, but none may be renamed or taken away.
const own = { cards: [], meshes: new Set(), covers: new Set(), tints: new Map(), dull: new Set(), arrows: new Set(), ears: { pick: [], move: [], stop: [] }, run: 0, mod: undefined, said: '' };
const who1 = (name) => { const out = []; parts.forEach((p, i) => { if (p.name === name || (p.name.startsWith(name) && '.['.includes(p.name[name.length]))) out.push(i); }); return out; }, whoAll = (list) => [...new Set([list].flat().flatMap(who1))];
const ownOpen = () => own.cards.find((o) => !o.card.hidden && o.name), sideCard = () => (!$('p-sim').hidden ? $('p-sim') : ownOpen()?.card);
const broke = (e) => { console.warn('the layer of this design', e); hint('Something in this design\'s own panel did not work. The rest is fine', false, 6000); }, tellOwn = (what, v) => { for (const f of own.ears[what]) try { f(v); } catch (e) { broke(e); } };
// The panels of a layer look and behave like the others. A button in the bar opens each.
function ownPanel(name, { icon: pic = 'sim', title = name, open, close } = {}) {
  let o = own.cards.find((c) => !c.name); if (!o) {
    const n = own.cards.length, card1 = el('section', 'card own'), off = el('button', 'round'), but = el('button', '', el('span')); o = { id: `p-own${n}`, but: `b-own${n}`, card: card1, button: but, head: el('h2'), body: el('div', 'own-body') };
    card1.id = o.id; but.id = o.but; card1.hidden = true; off.insertAdjacentHTML('afterbegin', icon('close')); off.setAttribute('aria-label', 'Close'); card1.append(el('div', 'head', o.head, off), o.body); $('p-sim').after(card1); (own.cards.at(-1)?.button || $('b-sim')).after(but); own.cards.push(o);
    off.onclick = () => closeCards(); but.onclick = () => { if (phone() && card1.hidden) { if (acts >= 0) mate(-1); if (picked.size) { picked.clear(); changed(); } } card(o.id, o.but); };
    new MutationObserver(() => { const on = !card1.hidden; if (on === o.on || !o.name) return; o.on = on; if (on) card1.scrollTop = 0; try { (on ? o.open : o.close)?.(); } catch (e) { broke(e); } }).observe(card1, { attributes: true, attributeFilter: ['hidden'] });
  }
  Object.assign(o, { name, open, close, on: false }); o.button.querySelector('svg')?.remove(); o.button.insertAdjacentHTML('afterbegin', icon(pic in ICON ? pic : 'sim')); o.button.querySelector('span').textContent = name; o.button.title = title; o.button.hidden = false; o.button.setAttribute('aria-pressed', false); o.head.textContent = name; o.card.setAttribute('aria-label', name); o.body.replaceChildren();
  return { body: o.body, open: () => { if (o.card.hidden) o.button.click(); }, close: () => { if (!o.card.hidden) closeCards(); }, get isOpen() { return !o.card.hidden; } };
}
// A mesh of a layer, with a value at each point that becomes a color: stress, heat, wear. It is given in the place where the design was drawn, moves with the
// part that it belongs to, and is shown in place of it.
const HEAT = ['#2b4fd8', '#1fa9dc', '#3dba62', '#f2d22e', '#f08a24', '#d62d20'];
function ownMesh({ part = '', xyz, tri, value = null, shift = null, face = null, low = 0, high = 1, colors = HEAT, bands = 0, amount = 0, cover = true }) {
  const i = part ? who1(part)[0] ?? -1 : -1; if (part && i < 0) throw Error(`no part is called ${part}`); const n = xyz.length / 3, V = new Float32Array(n * 7), T = tri instanceof Uint32Array ? tri : Uint32Array.from(tri);
  for (let v = 0; v < n; v++) { for (let c = 0; c < 3; c++) { V[v * 7 + c] = xyz[v * 3 + c]; if (shift) V[v * 7 + 3 + c] = shift[v * 3 + c]; } V[v * 7 + 6] = value ? value[v] : low; }
  const m = { i, n, V, T, rim: rims(V, T, face), low, high, colors, bands, amount, cover, shown: true, gpu: null }; own.meshes.add(m); ownCovers();
  return { show(on = true) { m.shown = !!on; ownCovers(); }, amount(v) { m.amount = +v || 0; redraw(true); }, range(a, b) { m.low = a; m.high = b; redraw(true); }, values(list) { for (let v = 0; v < n; v++) V[v * 7 + 6] = list[v]; m.fresh = true; redraw(true); },
    // a place of the unbent mesh, where it is as drawn now
    bent(q) { if (!m.amount) return [...q]; let near = 0, d2 = 1e30; for (let v = 0; v < n; v++) { const o = v * 7, d = (V[o] - q[0]) ** 2 + (V[o + 1] - q[1]) ** 2 + (V[o + 2] - q[2]) ** 2; if (d < d2) { d2 = d; near = o; } } return q.map((c, k) => c + V[near + 3 + k] * m.amount); },
    at: (x, y) => meshAt(m, x, y), remove() { if (!own.meshes.delete(m)) return; if (m.gpu) for (const [f, x] of m.gpu.bin) gl[f](x); m.gpu = null; ownCovers(); } };
}
function ownCovers() { own.covers = new Set([...own.meshes].filter((m) => m.shown && m.cover && m.i >= 0).map((m) => m.i)); if (ready) redraw(true); }
// The black lines of a mesh: where two faces meet, or where it bends sharply when nobody says which face a triangle is of.
function rims(V, T, face) {
  const side1 = new Map(), out = [], n = T.length / 3, way = (t) => { const [a, b, c] = [0, 1, 2].map((k) => { const o = T[t * 3 + k] * 7; return [V[o], V[o + 1], V[o + 2]]; }), x = cross(add(b, a, -1), add(c, a, -1)), l = Math.hypot(...x) || 1; return x.map((v) => v / l); };
  for (let t = 0; t < n; t++) for (let k = 0; k < 3; k++) { const a = T[t * 3 + k], b = T[t * 3 + ((k + 1) % 3)], key = a < b ? a * 4294967296 + b : b * 4294967296 + a, was = side1.get(key); if (was === undefined) side1.set(key, t); else { side1.delete(key); if (face ? face[t] !== face[was] : dot(way(t), way(was)) < 0.9) out.push(a, b); } }
  for (const key of side1.keys()) out.push(Math.floor(key / 4294967296), key % 4294967296); return Uint32Array.from(out);
}
const frameOf = (i) => { const p = parts[i], F = p?.j !== undefined ? [...placeOf(p.j, vals)] : [...STILL]; if (p && explode) for (let c = 0; c < 3; c++) F[9 + c] += p.push[c] * explode; return F; };
function ownProgram(line) {
  const key = `own${line ? '-' : ''}`; if (prog[key]) return prog[key]; const P = build(`#version 300 es
precision highp float; layout(location=0) in vec3 p; layout(location=1) in vec3 d; layout(location=2) in float s; uniform vec3 M[4]; uniform float amount; uniform vec3 R0,R1,R2,at; uniform vec4 fit; uniform vec2 nudge; out vec3 V; out float S;
void main(){ vec3 q=p+d*amount; V=M[0]*q.x+M[1]*q.y+M[2]*q.z+M[3]; S=s; vec3 e=V-at; gl_Position=vec4(dot(R0,e)*fit.x+nudge.x,dot(R1,e)*fit.y+nudge.y,-dot(R2,e)*fit.z${line ? '-fit.w' : ''},1.); }`, `#version 300 es
precision highp float; in vec3 V; in float S; uniform vec3 R0,R1,R2; uniform vec4 cut; uniform vec3 C[6]; uniform vec3 span; out vec4 o;
void main(){ if(dot(V,cut.xyz)>cut.w) discard;
${line ? 'o=vec4(0.,0.,0.,1.);' : ` float t=clamp((S-span.x)/max(span.y-span.x,1e-9),0.,1.); if(span.z>0.) t=(floor(min(t,.9999)*span.z)+.5)/span.z; t*=5.; int a=int(min(floor(t),4.)); vec3 c=mix(C[a],C[a+1],t-float(a));
 if(!gl_FrontFacing&&cut.w<1e8&&dot(cut.xyz,cut.xyz)>.5){ float h=step(.72,fract((gl_FragCoord.x+gl_FragCoord.y)/14.)); o=vec4(mix(mix(c,vec3(1.),.3),mix(c,vec3(1.),.1),h),1.); return; }
 vec3 n=normalize(cross(dFdx(V),dFdy(V))); n=vec3(dot(R0,n),dot(R1,n),dot(R2,n)); if(n.z<0.) n=-n; o=vec4(c*(.6+.44*max(dot(n,vec3(.57735)),0.)),1.);`} }`);
  P.w = Object.fromEntries(['M', 'amount', 'C', 'span'].map((n) => [n, gl.getUniformLocation(P.p, n)])); return prog[key] = P;
}
function drawOwn() {
  const list = [...own.meshes].filter((m) => m.shown && (m.i < 0 || seen(m.i))); if (!list.length) return;
  for (const m of list) if (!m.gpu) {
    const v = gl.createVertexArray(), b = gl.createBuffer(), t = gl.createBuffer(), r = gl.createBuffer(); m.gpu = { v, b, t, r, bin: [['deleteVertexArray', v], ['deleteBuffer', b], ['deleteBuffer', t], ['deleteBuffer', r]] };
    gl.bindVertexArray(v); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, m.V, gl.DYNAMIC_DRAW); [[0, 3, 0], [1, 3, 12], [2, 1, 24]].forEach(([n, c, o]) => { gl.enableVertexAttribArray(n); gl.vertexAttribPointer(n, c, gl.FLOAT, false, 28, o); }); gl.bindVertexArray(null); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, t); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, m.T, gl.STATIC_DRAW); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, r); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, m.rim, gl.STATIC_DRAW); m.fresh = false;
  } else if (m.fresh) { gl.bindBuffer(gl.ARRAY_BUFFER, m.gpu.b); gl.bufferSubData(gl.ARRAY_BUFFER, 0, m.V); m.fresh = false; }
  for (const line of edges ? [0, 1] : [0]) {
    const P = ownProgram(line); uniforms(P); if (!line) { gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(1, 1); }
    for (const m of list) { gl.uniform3fv(P.w.M, frameOf(m.i)); gl.uniform1f(P.w.amount, m.amount); if (!line) { gl.uniform3fv(P.w.C, m.colors.flatMap(rgbOf)); gl.uniform3f(P.w.span, m.low, m.high, m.bands); } gl.bindVertexArray(m.gpu.v); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, line ? m.gpu.r : m.gpu.t);
      if (!line) { gl.drawElements(gl.TRIANGLES, m.T.length, gl.UNSIGNED_INT, 0); continue; } for (const n of PW > 1.4 * W ? [-0.35, 0.35] : [0]) { gl.uniform2f(P.u.nudge, (n * 2) / PW, (n * 1.2) / PH); gl.drawElements(gl.LINES, m.rim.length, gl.UNSIGNED_INT, 0); } }
    if (!line) gl.disable(gl.POLYGON_OFFSET_FILL);
  } gl.bindVertexArray(null);
}
// The value under a place on the screen: the point of the mesh that is nearest to the eye there.
function meshAt(m, x, y) {
  const F = frameOf(m.i), t = qrows(cam.q)[2], O = unmove(F, toWorld(x, y)), D = [0, 3, 6].map((c) => F[c] * t[0] + F[c + 1] * t[1] + F[c + 2] * t[2]), V = m.V, T = m.T; let best = null, far = -1e30;
  const P = (o) => [V[o] + V[o + 3] * m.amount, V[o + 1] + V[o + 4] * m.amount, V[o + 2] + V[o + 5] * m.amount];
  for (let j = 0; j < T.length; j += 3) { const a = T[j] * 7, b = T[j + 1] * 7, c = T[j + 2] * 7, A = P(a), e = add(P(b), A, -1), f = add(P(c), A, -1), h = cross(D, f), det = dot(e, h); if (Math.abs(det) < 1e-12) continue; const s = add(O, A, -1), u = dot(s, h) / det; if (u < 0 || u > 1) continue; const q = cross(s, e), v = dot(D, q) / det; if (v < 0 || u + v > 1) continue; const l = dot(f, q) / det; if (cut.on && dot(move(F, add(O, D, l)), cut.n) > cut.d) continue;
    if (l > far) { far = l; const w = 1 - u - v, mix = (k) => V[a + k] * w + V[b + k] * u + V[c + k] * v; best = { value: mix(6), shift: [mix(3), mix(4), mix(5)], at: [mix(0), mix(1), mix(2)] }; } }
  return best;
}
// Arrows and words of a layer, over the model.
function ownArrow({ part = '', at, way = null, text = '', color = '', size = 64 }) { const a = { i: part ? who1(part)[0] ?? -1 : -1, at, way, text, color, size }; own.arrows.add(a); redraw(); return { set(v) { Object.assign(a, v); redraw(); }, remove() { own.arrows.delete(a); redraw(); } }; }
function drawArrows() {
  let out = ''; const boxes = [], low = own.arrows.size && phone() && sideCard()?.offsetWidth > W * 0.7 ? sideCard().getBoundingClientRect().top - 10 : H - 80, [r, u] = own.arrows.size ? qrows(cam.q) : [], esc = (t) => String(t).replace(/[&<>"]/g, (c) => `&#${c.charCodeAt(0)};`);
  for (const a of own.arrows) {
    if (a.i >= 0 && !seen(a.i)) continue; const F = frameOf(a.i), [x, y] = toScreen(move(F, a.at)), fill = /^#[0-9a-f]{6}$/i.test(a.color) ? a.color : 'var(--ink)'; let tx = x, ty = y - 12;
    if (a.way) { const w = swing(F, a.way), l = Math.hypot(...w) || 1, dx = (dot(r, w) / l) * a.size, dy = (-dot(u, w) / l) * a.size, L = Math.hypot(dx, dy); if (L > 14) { const ex = dx / L, ey = dy / L, sx = x - dx, sy = y - dy, bx = x - ex * 11, by = y - ey * 11; out += `<path d="M${sx.toFixed(1)} ${sy.toFixed(1)}L${bx.toFixed(1)} ${by.toFixed(1)}" style="stroke:${fill}"/><path class="tip" d="M${x.toFixed(1)} ${y.toFixed(1)}L${(bx - ey * 5.5).toFixed(1)} ${(by + ex * 5.5).toFixed(1)}L${(bx + ey * 5.5).toFixed(1)} ${(by - ex * 5.5).toFixed(1)}Z" style="fill:${fill}"/>`; tx = sx - ex * 10; ty = sy - ey * 14 + 4; } else out += `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="6" style="stroke:${fill}"/><circle class="tip" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="2" style="fill:${fill}"/>`; } else out += `<circle class="tip" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="4" style="fill:${fill}"/>`;
    if (a.text) {                                                   // words keep off each other, off the panels and off the view cube
      const half = String(a.text).length * 3.5 + 6, left = room() + half, right = W - half, x0 = Math.max(left, Math.min(right, tx)), y0 = Math.max(24, ty);
      const free = (X, Y) => X >= left && X <= right && Y >= 24 && Y <= low && !(X + half > W - 100 && Y < (phone() ? 96 : 152)) && !(phone() && X - half < 118 && Y < 80) && !(!phone() && Y < 78) && !boxes.some((b) => Math.abs(b[0] - X) < b[2] + half && Math.abs(b[1] - Y) < 21);
      let spot = null, near = 1e9; for (let n = 0; n < 11; n++) for (const v of n ? [-21 * n, 21 * n] : [0]) for (const h of [0, -50, 50, -100, 100, -160, 160]) { const d = Math.hypot(v, h * 0.8); if (d < near && free(x0 + h, y0 + v)) { near = d; spot = [x0 + h, y0 + v]; } }
      if (!spot) continue; const [qx, qy] = spot;                    // no room at all: the panel still says it
      boxes.push([qx, qy, half]); out += `<text x="${qx.toFixed(1)}" y="${qy.toFixed(1)}">${esc(a.text)}</text>`;
    }
  }
  if (out !== own.said) { own.said = out; $('own').innerHTML = out; }
}
const fileOwn = async (name) => { if (!/^[\w-][\w./-]*$/.test(name) || name.includes('..')) throw Error(`not a file of the layer: ${name}`); return name; };
function cadFor() {
  const row = (name, value) => { const b = el('b', '', String(value)), r = el('div', 'fact2', el('span', '', name), b); return Object.assign(r, { say(v) { b.textContent = v; } }); }, key = (k) => `layer.${mark32(info.source || info.title)}.${k}`;
  return Object.freeze({
    version: 1, el, title: info.title, get phone() { return phone(); },
    // files of the folder "layer"
    json: async (name) => { const r = await ask(`layer/${await fileOwn(name)}`); if (!r.ok) throw Error(`${name} answered ${r.status}`); return r.json(); }, bytes: async (name) => unzip(`layer/${await fileOwn(name)}`, 1e6, () => {}),
    // the design
    parts: () => parts.map((p, i) => ({ name: p.name, label: label(i), title: p.title, box: [0, 1].map((h) => [0, 1, 2].map((c) => (h ? Math.max : Math.min)(...p.corners.map((q) => q[c])))) })),
    joints: () => joints.map((J, j) => ({ name: J.name, label: jointName(j), turns: J.type === 'turn', value: vals[j], min: J.limit?.[0], max: J.limit?.[1], free: J.follow === undefined && !J.fixed })), poses: () => states.filter((s) => !s.cam).map((s) => s.name),
    move(to, smooth = false) { const next = joints.map((J, j) => (J.name in to ? clampTo(j, +to[J.name]) : vals[j])); byHand = true; if (smooth) glide(next); else { halt(); vals = next; settle(); } paintStates(); }, pose(name) { const n = states.findIndex((s) => s.name === name); if (n >= 0) goState(n); return n >= 0; },
    // how it looks
    color(map) { own.tints.clear(); for (const [n, c] of Object.entries(map || {})) for (const i of who1(n)) own.tints.set(i, rgbOf(c)); redraw(true); }, fade(list) { own.dull = new Set(whoAll(list || [])); redraw(true); },
    only(list, { zoom = true, faint = false } = {}) { const w = whoAll(list || []); if (!w.length) return leave(); remember(); invite(w); for (const i of w) hidden.delete(i); isolated = new Set(w); alone = !faint; only = ''; picked.clear(); hover = -1; mate(-1); changed(); if (zoom) fly(fitTo(w)); }, all: () => leave(), look(list) { const w = whoAll(list); if (w.length) fly(fitTo(w)); }, redraw: () => redraw(true),
    mesh: ownMesh, arrow: ownArrow, heat: HEAT,
    // step(seconds since the last one, seconds since the start) for each picture, until it returns false. The answer stops it.
    run(step) { const me = ++own.run, t0 = performance.now(); let was = t0; const next = (now) => { if (me !== own.run) return; const dt = Math.max(0, Math.min(0.05, (now - was) / 1000)); was = now; let more = false; try { more = step(dt, Math.max(0, now - t0) / 1000) !== false; } catch (e) { broke(e); } lively = true; redraw(); if (more) nextFrame(next); else own.run++; }; nextFrame(next); return () => { if (me === own.run) own.run++; }; },
    // things for a panel
    panel: ownPanel, row, note: (t) => el('p', 'none', t), button: (t, f) => { const b = el('button', 'soft', t); b.onclick = f; return b; },
    slider(name, { min = 0, max = 1, step = 'any', value = min, say: words = (v) => String(+(+v).toFixed(2)) } = {}, f = () => {}) { const i = el('input'), r = row(name, words(value)); i.type = 'range'; Object.assign(i, { min, max, step }); i.setAttribute('aria-label', name); slide(i, value); i.oninput = () => { slide(i); r.say(words(+i.value)); f(+i.value); }; const box = el('div', 'knob', r, i); return Object.assign(box, { set(v) { slide(i, v); r.say(words(v)); } }); },
    choice(names1, f, now = 0) { const box = el('div', 'seg'), set1 = (n) => [...box.children].forEach((b, k) => b.setAttribute('aria-pressed', k === n)); names1.forEach((t, n) => { const b = el('button', '', t); b.onclick = () => { set1(n); f(n); }; box.append(b); }); set1(now); return Object.assign(box, { set: set1 }); },
    list(rows, f, now = 0) { const box = el('div', 'own-list'), set1 = (n) => [...box.children].forEach((b, k) => b.setAttribute('aria-pressed', k === n)); rows.forEach((q, n) => { const b = el('button', 'fact2 roll', el('span', '', q.label), el('b', q.bad ? 'bad' : '', q.value ?? '')); b.onclick = () => { set1(n); f(n); }; box.append(b); }); set1(now); return Object.assign(box, { set: set1 }); },
    scale({ low = 0, high = 1, unit = '', colors = HEAT, say: words = (v) => String(+v.toPrecision(3)) }) { const bar = el('i'), nums = el('div', '', ...[0, 0.25, 0.5, 0.75, 1].map((t) => el('span', '', words(low + (high - low) * t)))); bar.style.background = `linear-gradient(90deg,${colors.filter((c) => /^#[0-9a-f]{6}$/i.test(c)).join()})`; return el('div', 'own-scale', bar, nums, el('small', '', unit)); },
    // words, numbers and memory
    hint: (t) => hint(String(t)), length: (v) => long(v), save: (k, v) => store.set(key(k), v), saved: (k, d = null) => store.get(key(k), d),
    // pick: {part, x, y} after a click on the model, move: after a joint moved, stop: before the design is loaded again
    on(what, f) { if (!own.ears[what]) throw Error(`no such event: ${what}`); own.ears[what].push(f); },
  });
}
function ownClear() { tellOwn('stop'); own.run++; for (const m of own.meshes) if (m.gpu && gl) for (const [f, x] of m.gpu.bin) gl[f](x); own.meshes.clear(); own.covers.clear(); own.tints.clear(); own.dull.clear(); own.arrows.clear(); for (const l of Object.values(own.ears)) l.length = 0; for (const o of own.cards) { o.name = ''; o.on = false; o.card.hidden = o.button.hidden = true; } }
async function ownLayer() {
  if (own.mod === null || past.at || past.against) return; const mine = kinds;
  if (!own.mod) try { own.mod = await import(new URL(`${FILES}layer/layer.js`, document.baseURI).href); } catch (e) { own.mod = null; if (!/fetch|import|load/i.test(e?.message || '')) broke(e); return; }
  if (!ready || mine !== kinds) return; for (const f of Object.values(own.mod)) if (typeof f === 'function') try { await f(cadFor()); } catch (e) { broke(e); } if (new URLSearchParams(location.search).get('open')) own.cards.find((o) => o.name.toLowerCase() === new URLSearchParams(location.search).get('open').toLowerCase())?.button.click();
}

async function start(saved) {
  const opened1 = !told && !saved.v;
  if (!told) { store.set('opening', Math.min(3, tried + 1)); setTimeout(() => { if (ready) store.set('opening', 0); }, 20000); }
  const t0 = performance.now(); size();
  const say = (t, f) => { $('l-text').textContent = t; $('l-bar').style.width = Math.round(f * 100) + '%'; };
  if (saved.at || saved.against) await library(); const M = await gather(saved.at || '', saved.against || '', (f) => say(`Loading ${parts.length || ''} parts`, f * 0.9)); if (gl) lost();
  ownClear(); past = { at: saved.at || '', against: saved.against || '' }; diff = null; side = 'both'; ({ info, kinds, parts } = M); for (const s of [hidden, ghost, picked, guests, carried]) s.clear(); isolated = null; alone = false; only = ''; hover = hiddenHover = handled = acts = -1; undo.length = 0; freshParts = []; things = []; flats = []; clicked = lastFace = rowOver = sense = null; scene = ''; byHand = false; stateAt = 0; free = null; strip = chips = pillKey = pinKey = ''; clashes = []; fuel = []; one = null; shot = feed = null; load = ''; walls = null; ballBuf = null; near1 = []; sim = begin = null; seeking = 0; pickBuf.w = 0; sliders.length = 0; cut.on = false; explode = 0; joints = info.joints || []; vals = joints.map((J) => (J.follow === undefined && !J.fixed ? J.at : 0));
  $('title').textContent = info.title; document.title = info.title;
  const when = new Date(info.savedAt), day = when.toLocaleDateString() === new Date().toLocaleDateString() ? 'today' : when.toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
  $('change').textContent = `${past.at ? 'Version of' : 'Updated'} ${day} at ${when.toLocaleTimeString(undefined, { hour: 'numeric', minute: '2-digit' })}${info.change.title ? ': ' + info.change.title : ''}`; $('change').title = info.change.reason || '';
  if (/^https:\/\/claude\.ai\//.test(info.source)) { $('source').href = info.source; $('source').hidden = false; }
  if (opened1 && (cutOff || store.get('again', 0) > Date.now() - 3e4)) saved = lastView() || saved;
  decode(await M.raw()); if (past.against) { for (const k of kinds) k.top = topOf(k); sortOut(); paintSides(); }
  layerOn.clear(); for (const n of saved.layers || []) if (info.layers?.includes(n)) layerOn.add(n); rigCables(); paintLayers();
  const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9];
  parts.forEach((p, i) => {
    const k = kinds[p.kind], m = p.m; k.uses.push(i); p.path = pathOf(p); if (!k.top) k.top = topOf(k);
    p.corners = []; for (let c = 0; c < 8; c++) { const q = [0, 1, 2].map((a) => k.lo[a] + (c >> a & 1 ? k.top[a] * k.s : 0)); p.corners.push([0, 1, 2].map((j) => m[j] * q[0] + m[3 + j] * q[1] + m[6 + j] * q[2] + m[9 + j])); }
    p.m0 = p.m; p.corners0 = p.corners.map((c) => [...c]); p.mid = p.mid0 = [0, 1, 2].map((j) => p.corners.reduce((s, c) => s + c[j], 0) / 8); p.rad = Math.hypot(...add(p.corners[0], p.mid, -1)); p.push = [0, 0, 0]; if (p.only) span = Math.max(span, 2 * p.rad + 2 * Math.hypot(...p.mid)); else for (const c of p.corners) for (let j = 0; j < 3; j++) { lo[j] = Math.min(lo[j], c[j]); hi[j] = Math.max(hi[j], c[j]); }
    if (!p.side) p.rgb = [1, 3, 5].map((j) => parseInt(p.color.slice(j, j + 2), 16) / 255);
  });
  inView = new Uint8Array(parts.length); low = Math.max(1, Math.min(GEARS.length - 1, store.get('gear', 1) - 1));
  box = { lo, hi }; centre = lo.map((v, k) => (v + hi[k]) / 2);
  // Exploding moves each subsystem away from the middle, and each part a little way from its subsystem.
  const heads = new Map(); for (const p of parts) if (!p.only) { const h = p.path.length > 1 ? p.path.slice(0, -1).join('.') : ''; if (!heads.has(h)) heads.set(h, []); heads.get(h).push(p); }
  for (const list of heads.values()) { const c = [0, 1, 2].map((k) => list.reduce((s, p) => s + p.mid[k], 0) / list.length); for (const p of list) p.push = [0, 1, 2].map((k) => (c[k] - centre[k]) * 0.9 + (p.mid[k] - c[k]) * 0.9); }
  const Y = info.up === 'y', ax = (x, y, z) => (Y ? [x, z, -y] : [x, y, z]), up = ax(0, 0, 1);
  views = { front: qfrom(ax(0, -1, 0), up), back: qfrom(ax(0, 1, 0), up), left: qfrom(ax(-1, 0, 0), up), right: qfrom(ax(1, 0, 0), up), top: qfrom(up, ax(0, 1, 0)), bottom: qfrom(ax(0, 0, -1), ax(0, -1, 0)), isometric: qfrom(ax(1, -1, 1), up), right3: ax(1, 0, 0), axes: [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]] };
  setupGL(); grow(); if (root.kids.size <= 3) for (const c of root.kids.values()) if (c.kids.size) openRows.add(c.key);
  mm = store.get('mm', info.units !== 'imperial'); len = store.get('len', ''); if (!LEN[len] || len.endsWith('m') !== mm) len = mm ? 'mm' : 'in'; $('u-now').textContent = len; given = store.get('mass.' + mark32(info.source || info.title), {});
  if (phone() || !(saved.panel ?? store.get('panel', true))) document.body.classList.add('nopanel');
  const index = new Map(parts.map((p, i) => [p.name, i]).reverse()), fill = (set, l) => { for (const n of l || []) if (index.has(n)) set.add(index.get(n)); };
  $('b-motion').hidden = !joints.length; $('states').hidden = false; startSim(); listStates(); if (joints.length) listJoints(); paintStates();
  cam.q = views.isometric; Object.assign(cam, fitTo(shown())); doing('opening');
  if (saved.v === 1) {
    if (joints.length && saved.joints) { joints.forEach((J, j) => { if (J.name in saved.joints && J.follow === undefined && !J.fixed) vals[j] = clampTo(j, saved.joints[J.name]); }); const n = states.findIndex((s) => s.name === saved.state); stateAt = Math.max(0, n < 0 ? Math.min(saved.stateAt || 0, states.length - 1) : n); byHand = n < 0; scene = saved.scene || ''; settle(); handled = [...picked].at(-1) ?? -1; mate(joints.findIndex((J) => J.name === saved.mate)); }
    Object.assign(cam, saved.cam); fill(hidden, saved.hidden); fill(ghost, saved.ghost); fill(picked, saved.picked); if (saved.isolated) { isolated = new Set(); fill(isolated, saved.isolated); if (!isolated.size) isolated = null; else { alone = !!saved.alone; only = saved.only || ''; } }
    explode = saved.explode || 0; slide($('x-amt'), explode * 100); $('b-explode').setAttribute('aria-pressed', explode > 0); openRows.clear(); for (const k of saved.open || []) openRows.add(k); $('search').value = saved.search || ''; if (saved.side && diff) { side = saved.side; paintSides(); } if (saved.cut?.on) { cut.used = true; setCut(true, saved.cut.n, saved.cut.d, saved.cut.at); if (!saved.folded) opened.add('section'); paintTools(); }
  }
  $('fresh').hidden = true; if (!past.at && !past.against) {
  // What has moved or changed since this browser last had the build open.
  const id = 'seen.' + mark32(info.source || info.title), sig = {}; for (const p of parts) { const k = kinds[p.kind]; sig[mark32(p.name)] = mark32([p.m0.map((v) => Math.round(v * 100)), ...(k.was || [k.v, k.i]), k.lo, p.color].join()); }
  const old = store.get(id, null); if (old && old.at !== info.savedAt) freshParts = parts.map((_, i) => i).filter((i) => !idle(i) && old.sig[mark32(parts[i].name)] !== sig[mark32(parts[i].name)]); else if (old) freshParts = (old.fresh || []).map((n) => index.get(n)).filter((i) => i !== undefined);
  store.set(id, { at: info.savedAt, sig, fresh: freshParts.slice(0, 2000).map((i) => parts[i].name) });
  if (freshParts.length) { $('fresh').hidden = false; $('showfresh').textContent = `${freshParts.length === 1 ? '1 part' : freshParts.length + ' parts'} changed since your last visit. Show ${freshParts.length === 1 ? 'it' : 'them'}`; }
  }
  { const n = saved.hash === location.hash ? null : linked(); if (n) { hidden.clear(); ghost.clear(); invite(n.list); isolated = new Set(n.list); alone = true; only = n.key; Object.assign(cam, fitTo(n.list)); undo.length = 0; } }
  ready = true; setTimeout(greet, 900); fillTree(); paintInfo(); paintStates(); paintNotes(); paintTools(); paintBalls(); paintSim(true); $('load').hidden = true; redraw(true); if (lean < 2) refine(); library(); connect(); if (cut.on) clashSoon(); openWanted(); showWanted(); setTimeout(ownLayer, told ? 0 : 250);
  setTimeout(() => { if (ready) store.set('opening', 0); }, 6000);
  if (told) { /* once is enough */ } else if (fell) hint('The page closed itself during a movement, so parts now go straight to a position', false, 7000); else if (tries) hint('The page closed itself last time, so it opened with less detail', false, 6000); else if (/swiftshader|llvmpipe|basic render|software/i.test(chipName)) hint('This browser is not using the graphics card, so turning will be slow. Look for "graphics acceleration" in the browser settings', false, 9000);
  else if (phone() && !store.get('taught', false)) { store.set('taught', true); hint('One finger turns, two fingers move and zoom. Hold a part to move it', false, 6000); }
  if (!told && cutOff) hint(stops > 1 ? 'The page closed itself again, so it now shows the lighter shapes' : 'The page closed itself, so it now asks for less memory. This is where you were', false, 6000); living(!document.hidden); told = true; globalThis.cadview = { own, get cad() { return cadFor(); }, get D() { return D; }, get lean() { return { lean, slim, tries, fell }; }, get closer() { return { full: kinds.filter((k) => k.plain).length, rich: kinds.reduce((s, k) => s + (k.rich || 0), 0), busy: nigh.busy, ready: nigh.ready, off: nigh.off1, burnt }; }, get inks() { return inks; }, get notes() { return notes; }, penOn, saveInk, stage, inWords, get fuel() { return fuel; }, get one() { return one; }, get near1() { return near1; }, get shot() { return shot; }, get feed() { return feed; }, get walls() { return walls; }, advance, fillFuel, shootFuel, get sim() { return sim; }, tryRun, seek, get begin() { return begin; }, paintSim, putOne, moveOne, around, buildWalls, travel, setSide, get diff() { return diff; }, get past() { return past; }, get book() { return book; }, get clashes() { return clashes; }, get notes() { return notes; }, set notes(n) { notes = n; paintNotes(); }, writeNote, setCut, set, seen, ms: Math.round(performance.now() - t0), parts, kinds, cam, picked, hidden, draw, toScreen, partAt, hit, joints, states, goState, get vals() { return vals; }, get active() { return acts; }, get facts() { return facts; }, get weight() { return weight; }, weigh, bodyOf, principal, get things() { return things; }, probe, get freshParts() { return freshParts; }, slowTo(g) { low = g; }, get pace() { return { gear, low, slow, ticks, rate, capped, width: PW }; }, get mass() { return mass && { on: mass.filled, parts: mass.shelves.reduce((s, h) => s + h.list.length, 0), shelves: mass.shelves.length, mb: mass.size / 1e6 }; }, set massOff(v) { if (v) massGone(); }, get calls() { return sweep.per; }, get easel() { return { n: easel.n, w: easel.w, stops, calmly, passes: passes(), slid: easel.slid || 0, thrift, tri: economy.n, did, ends, shut: kinds.filter((k) => k.shut).length }; }, report, waiting, saveView, finish, cage, flipLayer, get ropes() { return ropes; }, set gear(g) { gear = g; stale = 2; } };
}
const go = (s) => start(s || {}).catch((e) => { if (FILES) post({ cadviewer: 'failed', why: String(e?.message || 'it did not open').slice(0, 200) }, '*'); $('l-text').textContent = `The model did not load: ${e.message}. Reload the page to try again.`; console.error(e); });
// A page that goes gives its memory back at once. A phone can otherwise hold two of them for a while, as when a new version opens.
addEventListener('pagehide', () => { if (!lean || !gl) return; ready = false; try { gl.getExtension('WEBGL_lose_context')?.loseContext(); } catch { /* already gone */ } cv.width = cv.height = 1; }); addEventListener('pageshow', (e) => { if (e.persisted && lean) location.reload(); });
// After everything above has tidied up: a page or frame that was taken away writes nothing more, or the next opening would take it for a crash.
addEventListener('pagehide', () => { store.shut = true; }); addEventListener('pageshow', () => { store.shut = false; });
const hot = FILES ? null : globalThis.claude?.hot; hot?.snapshot?.(keep); if (hot?.ready) hot.ready(go); else go(hot?.data);
}
