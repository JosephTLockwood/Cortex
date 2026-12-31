// What the Add menu holds. Sizes in inches. Those marked "their CAD" were read from the manufacturer's own file.
// at: [forward, up] for a side view shape, or [forward, left] for one seen from above. w: from and to across it.
const EL = (typeof module !== 'undefined' ? require('./model.js') : M).EL;
const LIBRARY = [
  ['Shapes', [
    { n: 'Roller', k: 'roller', s: 'circle', d: 2, w0: -11, w1: 11 },
    { n: 'Tube, 2 x 1', k: 'frame', s: 'bar', u2: 12, t: 2, w0: -0.5, w1: 0.5 },
    { n: 'Tube, 1 x 1', k: 'frame', s: 'bar', u2: 12, t: 1, w0: -0.5, w1: 0.5 },
    { n: 'Uprights, pair', k: 'frame', s: 'box', a: 2, b: 24, w0: 11, w1: 12, mir: true },
    { n: 'Crossbar, 1 x 1', k: 'frame', s: 'box', a: 1, b: 1, w0: -12, w1: 12 },
    { n: 'Side plates, pair', k: 'plate', s: 'box', a: 8, b: 6, w0: 11.75, w1: 12, mir: true },
    { n: 'Polycarbonate panel', k: 'poly', s: 'bar', u2: 12, t: 0.25, w0: -11.5, w1: 11.5 },
    { n: 'Curved ramp', k: 'printed', s: 'path', pts: [[6, -5], [-5, -5], [-5, 6]], t: 0.125, rd: 6, w0: -11.5, w1: 11.5 },
    { n: 'Box', k: 'other', s: 'box', a: 4, b: 3, w0: -2, w1: 2 },
    { n: 'Hex shaft, 1/2 in', k: 'shaft', s: 'circle', d: 0.5, w0: -12.5, w1: 12.5 },
    { n: 'Reserved space', k: 'space', s: 'box', a: 6, b: 6, w0: -3, w1: 3 }]],
  ['Rollers and wheels', [
    { n: 'Wheel, 2 in', k: 'roller', s: 'circle', d: 2, w0: -0.5, w1: 0.5 }, { n: 'Wheel, 3 in', k: 'roller', s: 'circle', d: 3, w0: -0.5, w1: 0.5 }, { n: 'Wheel, 4 in', k: 'roller', s: 'circle', d: 4, w0: -0.5, w1: 0.5 },
    { n: 'Drum, 4 in', k: 'roller', s: 'circle', d: 4, w0: -11, w1: 11 }, { n: 'Star roller, 5 in', k: 'roller', s: 'circle', d: 5, w0: -11.8, w1: 11.8 }, { n: 'Sprocket or gear, 3 in', k: 'roller', s: 'circle', d: 3, w0: 11, w1: 11.3 }]],
  ['Motors', [
    { n: 'Kraken X60', k: 'motor', s: 'circle', d: 2.4, w0: 8, w1: 11.4, note: '2.4 in across. From their CAD' }, { n: 'Kraken X44', k: 'motor', s: 'circle', d: 1.9, w0: 8.5, w1: 11.4, note: '1.9 in across. From their CAD' },
    { n: 'MAXPlanetary stage', k: 'motor', s: 'box', a: 2.3, b: 2.3, w0: 9, w1: 11, note: 'Size to check' }]],
  ['Electronics', [
    { n: 'Battery, lying', k: 'elec', c: 'black', s: 'box', a: 7.1, b: 3, w0: -3.3, w1: 3.3, lb: 13.35, note: '7.1 x 6.6 x 3 in. From their CAD' }, { n: 'Battery, upright', k: 'elec', c: 'black', s: 'box', a: 3, b: 6.6, w0: -3.57, w1: 3.57, lb: 13.35, note: '7.1 x 6.6 x 3 in. From their CAD' },
    { n: 'Power hub, REV PDH', k: 'elec', s: 'box', a: 4.4, b: 1.6, w0: -4.45, w1: 4.45, note: '8.9 x 4.4 x 1.6 in. From their CAD' }, { n: 'Systemcore', k: 'elec', c: 'dark', s: 'box', a: 2.8, b: 1.1, w0: -2.7, w1: 2.7, note: '5.4 x 2.8 x 1.1 in. From their CAD' },
    { n: 'Radio, VH-109', k: 'elec', c: 'dark', s: 'box', a: 1.2, b: 2.1, w0: -2.3, w1: 2.3, note: '4.6 x 2.1 x 1.2 in, V1.5. From their CAD' }, { n: 'Main breaker', k: 'elec', c: 'dark', s: 'box', a: 1.7, b: 2, w0: -1.5, w1: 1.5, note: '3 x 2 x 1.7 in. From their CAD' },
    { n: 'Limelight 4', k: 'elec', c: 'dark', s: 'box', a: 1.3, b: 1.9, w0: -1.6, w1: 1.6, note: '3.2 x 1.9 x 1.3 in. From their CAD' }]],
  ['Game pieces', [
    { n: 'Fuel, 2026', k: 'piece', c: 'yellow', s: 'circle', d: 5.91, w0: -2.95, w1: 2.95 }, { n: 'Coral, end on, 2025', k: 'piece', c: 'white', s: 'circle', d: 4.5, w0: -5.94, w1: 5.94 }, { n: 'Coral, side on, 2025', k: 'piece', c: 'white', s: 'box', a: 11.88, b: 4.5, w0: -2.25, w1: 2.25 }, { n: 'Algae, 2025', k: 'piece', c: 'teal', s: 'circle', d: 16.25, w0: -8.1, w1: 8.1 },
    { n: 'New ball', k: 'piece', c: 'orange', s: 'circle', d: 9, w0: -4.5, w1: 4.5 }, { n: 'New box', k: 'piece', c: 'orange', s: 'box', a: 11, b: 11, w0: -5.5, w1: 5.5 }]],
  ['Field', [
    { n: 'Wall or goal', k: 'field', s: 'box', a: 4, b: 30, w0: -20, w1: 20 }, { n: 'Pipe or bar', k: 'field', s: 'bar', u2: 10, v2: 6, t: 1.66, w0: -0.83, w1: 0.83 }, ...['hub', 'trench', 'bump', 'tower', 'depot', 'outpost', 'reef', 'net', 'processor'].map((e) => ({ n: EL[e].n + ', ' + EL[e].game, k: 'field', s: 'element', e }))]],
  ['Helpers', [
    { n: 'Helper point', k: 'guide', s: 'circle', d: 0.4, w0: -0.5, w1: 0.5 }, { n: 'Helper line', k: 'guide', s: 'bar', u2: 12, t: 0.1, w0: -0.5, w1: 0.5 }, { n: 'Way of a game piece', k: 'guide', s: 'flow', d: 5.91 }, { n: 'Helper circle', k: 'guide', s: 'circle', d: 6, w0: -0.5, w1: 0.5 }]],
];
// Where a new robot starts: chassis and the electronics every robot needs, laid out low, ready to be moved.
const STARTER = (name, l = 27, w = 27) => ({ name, robot: { l, w, bt: 3.5, bz: [1.75, 6.25], rz: 1.75, swerve: 'mk5n', per: 110, height: 30, start: 30, reach: 12, weight: 115, src: '2026 rules, until the 2027 manual is out' },
  groups: { elec: { n: 'Electronics', o: 1 } }, ok: [], notes: {}, dims: {},
  parts: { battery: { fine: true, n: 'Battery', k: 'elec', c: 'black', s: 'box', g: 'elec', u: -7.5, v: 5.2, a: 3, b: 6.6, w0: -3.57, w1: 3.57, lb: 13.35 }, pdh: { fine: true, n: 'Power hub', k: 'elec', s: 'box', g: 'elec', u: 0, v: 2.8, a: 4.4, b: 1.6, w0: -4.45, w1: 4.45 }, core: { fine: true, n: 'Systemcore', k: 'elec', c: 'dark', s: 'box', g: 'elec', u: 4.2, v: 2.5, a: 2.8, b: 1.1, w0: -2.7, w1: 2.7 }, radio: { fine: true, n: 'Radio', k: 'elec', c: 'dark', s: 'box', g: 'elec', u: 7, v: 2.9, a: 1.2, b: 2.1, w0: -2.3, w1: 2.3 }, breaker: { fine: true, n: 'Main breaker', k: 'elec', c: 'dark', s: 'box', g: 'elec', u: 9.2, v: 2.8, a: 1.7, b: 2, w0: -1.5, w1: 1.5 } },
  positions: { start: { n: 'Start', o: 1, v: {}, start: true } } });
if (typeof module !== 'undefined') module.exports = { LIBRARY, STARTER };
