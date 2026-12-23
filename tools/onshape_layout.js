// A real design's first two layout sketches from a list of dimensions (roadmap S6; how to use it: docs/onshape_layout.md).
// Makes only what a person can make by hand: Onshape's own Variable features and ordinary sketches. No FeatureScript,
// no library. Load it after tools/onshape_page.js and tools/onshape_rest.js (it uses cx.api and cx.work).
//
//   const L = cx.layout('<part studio id>', VARS)   // VARS: [name, 'L'|'A'|'N', expression, description]
//   await L.variables()                             // adds the ones that are missing, in order
//   const s = L.sketch('Side layout', 'Front'); s.line(...); s.dim(...); await s.add()
//
// Drawing numbers are expressions of the variables ("-#hinge_x + 1 in"): the same text places the line and becomes the
// dimension, so the sketch starts out solved. In JS lengths are inches, angles radians.
(() => {
  const cx = window.cx;
  const IN = 0.0254;
  const TYPE = { L: ['LENGTH', 'lengthValue'], A: ['ANGLE', 'angleValue'], N: ['NUMBER', 'numberValue'] };
  const str = (id, value) => ({ btType: 'BTMParameterString-149', parameterId: id, value });
  const enm = (id, enumName, value) => ({ btType: 'BTMParameterEnum-145', parameterId: id, enumName, value });
  const yes = (id, value) => ({ btType: 'BTMParameterBoolean-144', parameterId: id, value });
  const qty = (id, expression) => ({ btType: 'BTMParameterQuantity-147', parameterId: id, expression });
  const made = (id, name, type) => ({
    btType: 'BTMParameterQueryList-148', parameterId: id,
    queries: [{ btType: 'BTMIndividualQuery-138', queryString: `query=qCreatedBy(makeId("${name}"), EntityType.${type});` }],
  });

  cx.layout = function (eid, vars) {
    const [, d, w] = /\/documents\/(\w+)\/w\/(\w+)/.exec(location.pathname);
    const path = `/partstudios/d/${d}/w/${w}/e/${eid}/features`;
    const val = {};
    const ev = (x) => {
      const js = String(x).replace(/#(\w+)/g, (_, n) => {
        if (!(n in val)) throw new Error(`no variable ${n} in: ${x}`);
        return `(${val[n]})`;
      }).replace(/\bin\b/g, '').replace(/([\d.]+)\s*deg\b/g, '($1*Math.PI/180)').replace(/\b(sqrt|a?cos|a?sin|tan)\(/g, 'Math.$1(');
      const v = (0, eval)(js);
      if (!Number.isFinite(v)) throw new Error(`not a number: ${x}`);
      return v;
    };
    for (const [n, , x] of vars) val[n] = ev(x);
    const post = async (feature) => {
      const r = await cx.api('POST', path + (feature.featureId ? `/featureid/${feature.featureId}` : ''), { btType: 'BTFeatureDefinitionCall-1406', feature });
      return `${feature.name}: ${r.featureState.featureStatus}`;
    };

    const L = { ev, val, log: [] };
    L.list = () => cx.api('GET', path);
    L.variables = async function () {
      const have = new Set((await L.list()).features.map((f) => (f.parameters.find((p) => p.parameterId === 'name') || {}).value));
      for (const [name, t, x, about] of vars) {
        if (have.has(name)) continue;
        const [type, field] = TYPE[t];
        L.log.push(await post({
          btType: 'BTMFeature-134', featureType: 'assignVariable', name: '###name = #value',
          parameters: [enm('mode', 'VariableMode', 'ASSIGNED'), enm('variableType', 'VariableType', type), str('name', name), qty(field, x), str('description', about)],
        }));
      }
      return L.log.filter((l) => !/: OK$/.test(l));
    };
    // change one variable: L.set('hinge_x', '-7 in')
    L.set = async function (name, x) {
      const f = (await L.list()).features.find((q) => q.featureType === 'assignVariable' && q.parameters.some((p) => p.parameterId === 'name' && p.value === name));
      const p = f.parameters.find((q) => q.parameterId === TYPE[vars.find((v) => v[0] === name)[1]][1]);
      const was = p.expression;
      p.expression = x;
      const r = await cx.api('POST', `${path}/featureid/${f.featureId}`, { btType: 'BTFeatureDefinitionCall-1406', feature: f });
      return `${name}: ${was} -> ${x} ${r.featureState.featureStatus}`;
    };

    L.sketch = function (name, plane) {
      const entities = [];
      const constraints = [];
      const pts = {};
      let n = 0;
      const xy = (p) => (typeof p === 'string' ? pts[p] : p.map((c) => (typeof c === 'number' ? c : ev(c))));
      const con = (constraintType, a, b, more = []) => constraints.push({
        btType: 'BTMSketchConstraint-2', constraintType, entityId: `k${++n}`,
        parameters: [str('localFirst', a), ...(b === 'origin' ? [made('externalSecond', 'Origin', 'VERTEX')] : b ? [str('localSecond', b)] : []), ...more],
      });
      // a dimension; a negative expression is turned round, since a sketch dimension is a positive distance
      const pos = (x) => (ev(x) < 0 ? `-(${x})` : x);
      const s = { con, pts, entities, constraints };
      // an end given as a point's name is joined to it
      s.line = (id, a, b, dashed = false) => {
        const [p, q] = [xy(a), xy(b)];
        const len = Math.hypot(q[0] - p[0], q[1] - p[1]);
        entities.push({
          btType: 'BTMSketchCurveSegment-155', entityId: id, startPointId: `${id}.start`, endPointId: `${id}.end`, isConstruction: dashed,
          startParam: 0, endParam: len * IN,
          geometry: { btType: 'BTCurveGeometryLine-117', pntX: p[0] * IN, pntY: p[1] * IN, dirX: (q[0] - p[0]) / len, dirY: (q[1] - p[1]) / len },
        });
        pts[`${id}.start`] = p;
        pts[`${id}.end`] = q;
        if (typeof a === 'string') con('COINCIDENT', `${id}.start`, a);
        if (typeof b === 'string') con('COINCIDENT', `${id}.end`, b);
      };
      s.circle = (id, c, dia, dashed = false) => {
        const [x, y] = xy(c);
        entities.push({
          btType: 'BTMSketchCurve-4', entityId: id, centerId: `${id}.center`, isConstruction: dashed,
          geometry: { btType: 'BTCurveGeometryCircle-115', radius: (ev(dia) / 2) * IN, xCenter: x * IN, yCenter: y * IN, xDir: 1, yDir: 0, clockwise: false },
        });
        pts[`${id}.center`] = [x, y];
        if (typeof c === 'string') con('COINCIDENT', `${id}.center`, c);
      };
      s.point = (id, x, y) => {
        entities.push({ btType: 'BTMSketchPoint-158', entityId: id, x: ev(x) * IN, y: ev(y) * IN, isUserPoint: true, isConstruction: false });
        pts[id] = [ev(x), ev(y)];
      };
      // words on the drawing, `high` tall, at fixed places
      s.text = (id, x, y, high, words) => entities.push({
        btType: 'BTMSketchTextEntity-1761', entityId: id, isConstruction: false, baselineStartX: x * IN, baselineStartY: y * IN,
        baselineDirectionX: 1, baselineDirectionY: 0, ascent: high * IN, parameters: [str('text', words), str('fontName', 'OpenSans-Regular.ttf')],
      });
      s.length = (line, x) => con('LENGTH', line, null, [qty('length', x)]);
      s.diameter = (c, x) => con('DIAMETER', c, null, [qty('length', x)]);
      s.angle = (a, b, x) => con('ANGLE', a, b, [qty('angle', x), yes('aligned', true), yes('clockwise', false)]);
      s.midpoint = (p, line) => constraints.push({
        btType: 'BTMSketchConstraint-2', constraintType: 'MIDPOINT', entityId: `k${++n}`,
        parameters: [str('localMidpoint', p), str('localEntity1', `${line}.start`), str('localEntity2', `${line}.end`)],
      });
      s.x = (p, x, from = 'origin') => con('DISTANCE', p, from, [enm('direction', 'DimensionDirection', 'HORIZONTAL'), qty('length', pos(x))]);
      s.y = (p, x, from = 'origin') => con('DISTANCE', p, from, [enm('direction', 'DimensionDirection', 'VERTICAL'), qty('length', pos(x))]);
      // a dimension can't be negative: a value that changes sign would land on the wrong side of the middle without a
      // word. So a place that may cross the middle is measured from the back of the frame (`back`: a point there)
      s.fromBack = (p, x) => s.x(p, `${x} + #${s.back[1]}`, s.back[0]);
      s.at = (p, x, y) => { s.x(p, x); s.y(p, y); };
      // a rectangle from its low left corner. `like`: another one it matches in size and height, so only x is dimensioned;
      // `beside`: the same but side by side in y (a top view), so only y is dimensioned
      s.rect = (id, x, y, wide, high, { like, beside, dashed = false, crosses = false } = {}) => {
        const [x0, y0, a, b] = [x, y, wide, high].map(ev);
        const c = [[x0, y0], [x0 + a, y0], [x0 + a, y0 + b], [x0, y0 + b]];
        ['bottom', 'right', 'top', 'left'].forEach((e, i) => s.line(`${id}.${e}`, i ? `${id}.${['bottom', 'right', 'top'][i - 1]}.end` : c[0], i < 3 ? c[i + 1] : `${id}.bottom.start`, dashed));
        con('HORIZONTAL', `${id}.bottom`); con('HORIZONTAL', `${id}.top`);
        con('VERTICAL', `${id}.right`); con('VERTICAL', `${id}.left`);
        const as = like || beside;
        const corner = `${id}.bottom.start`;
        if (as) {
          con('EQUAL', `${id}.bottom`, `${as}.bottom`); con('EQUAL', `${id}.left`, `${as}.left`);
          con(like ? 'HORIZONTAL' : 'VERTICAL', corner, `${as}.bottom.start`);
        } else { s.length(`${id}.bottom`, wide); s.length(`${id}.left`, high); }
        if (!beside) (crosses ? s.fromBack : s.x)(corner, x);
        if (!like) s.y(corner, y);
      };
      // adds the sketch, or replaces the one of this name
      s.add = async () => {
        const old = (await L.list()).features.find((f) => f.name === name && f.btType === 'BTMSketch-151');
        const f = { btType: 'BTMSketch-151', featureType: 'newSketch', name, parameters: [made('sketchPlane', plane, 'FACE')], entities, constraints };
        return post(old ? { ...f, featureId: old.featureId } : f);
      };
      return s;
    };

    // where the ends and centres of a sketch really are, in inches: { 'arm_amp.end': [x, y], ... } (on Front y is up)
    L.read = async function (sketchName) {
      const f = (await L.list()).features.find((q) => q.name === sketchName);
      const ids = [];
      for (const q of f.entities) ids.push(...(q.startPointId ? [q.startPointId, q.endPointId] : [q.centerId || q.entityId]));
      const r = await cx.evalFs(`function(context is Context, queries) {
        const sk = makeId("${f.featureId}"); const pl = evOwnerSketchPlane(context, { "entity" : qCreatedBy(sk, EntityType.EDGE) }); var o = {};
        for (var n in ${JSON.stringify(ids)}) { const v = evaluateQuery(context, sketchEntityQuery(sk, EntityType.VERTEX, n));
          if (size(v) > 0) o[n] = worldToPlane(pl, evVertexPoint(context, { "vertex" : v[0] })) / inch; }
        return o; }`, eid);
      if (r.errors.length) throw new Error(r.errors.join('; '));
      return r.result;
    };
    return L;
  };
})();
