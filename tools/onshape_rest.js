// Cortex's REST layer for the Onshape page (R1): Onshape's REST API called from an Onshape tab with the page's own
// sign-in, which costs no API allowance (docs/playbook.md, Rules). Never API keys or OAuth. Load it after
// tools/onshape_page.js, the same way:
//
//   (0,eval)((await (await fetch('http://127.0.0.1:8765/onshape_rest.js')).text()).replace(/^export default.*$/m, ''))
//   cx.work = '<document id of work_document in cortex.local.toml>'   // writes go only there
//
//   await cx.pushRest(file, studio)   -> push featurescript/<file> into Feature Studio `studio` (made if missing), committed:
//                                        no ACE, no real ctrl+s. "pushed <studio> <id> | n chars | <k> features | notices"
//   await cx.runRest(feature, studio, { from, params }) -> add the custom feature to Part Studio `studio` (made if
//                                        missing; a feature already there is read, not added again), then its CX lines:
//                                        "Parts (n) | CX n: OK n PASS n FAIL n WARNING n | OK" (posted to fs_serve)
//   await cx.cxLines(studio)          -> the studio's CX lines (the `cxLines` variable cxSay keeps), as an array
//   await cx.evalFs(script, studio)   -> { console, result }: a FeatureScript lambda run at the end of the studio
//   await cx.features(studio), cx.parts(studio), cx.mass(studio), cx.box(studio) -> read as short text
//   await cx.setParams(studio, feature, { id: value }) -> change a feature's inputs and rebuild
// studio: a tab name or an element id. Every call is one round trip or a few; none clicks the page.

(() => {
  const cx = window.cx || (window.cx = {});
  const clean = (s) => String(s).replace(/[?&=]/g, ' ');
  const ids = () => {
    const m = /\/documents\/(\w+)\/w\/(\w+)/.exec(location.pathname);
    if (!m) throw new Error('not in an Onshape document workspace');
    return { d: m[1], w: m[2] };
  };
  const xsrf = () => decodeURIComponent((document.cookie.match(/(?:^|; )XSRF-TOKEN=([^;]*)/) || [])[1] || '');

  // one REST call with the page's sign-in. Writes only in cx.work (set it from cortex.local.toml).
  cx.api = async function (method, path, body) {
    const { d } = ids();
    if (method !== 'GET' && cx.work !== d) throw new Error(`refused: writes go only in cx.work (now ${cx.work || 'unset'}), this page is ${d}`);
    const r = await fetch('/api/v17' + path, {
      method,
      credentials: 'same-origin',
      headers: { Accept: 'application/json', ...(body ? { 'Content-Type': 'application/json' } : {}), ...(method !== 'GET' ? { 'X-XSRF-TOKEN': xsrf() } : {}) },
      body: body ? JSON.stringify(body) : undefined,
    });
    const t = await r.text();
    if (!r.ok) throw new Error(`${method} ${path.split('?')[0]}: ${r.status} ${t.slice(0, 200)}`);
    return t ? JSON.parse(t) : null;
  };

  // FeatureScript values as plain JS (numbers with units keep their SI value)
  const fsv = (v) => {
    if (!v || typeof v !== 'object') return v;
    const t = (v.btType || '').split('.').pop();
    if (/Array/.test(t)) return v.value.map(fsv);
    if (/Map/.test(t)) return Object.fromEntries(v.value.map((kv) => [String(fsv(kv.key)), fsv(kv.value)]));
    if (/Undefined/.test(t)) return undefined;
    return 'value' in v ? v.value : v;
  };

  cx.elements = async function () {
    const { d, w } = ids();
    return cx.api('GET', `/documents/d/${d}/w/${w}/elements`);
  };
  // an element by tab name or id: { id, name, elementType, microversionId }
  cx.element = async function (studio, type) {
    const els = await cx.elements();
    const hit = els.filter((e) => (e.id === studio || e.name === studio) && (!type || e.elementType === type));
    if (hit.length > 1) throw new Error(`${hit.length} tabs named ${studio}: pass an element id`);
    return hit[0] || null;
  };
  // a Part Studio or Feature Studio by name, made if missing: [element, made]
  cx.studio = async function (type, name) {
    const have = await cx.element(name, type);
    if (have) return [have, false];
    const { d, w } = ids();
    const kind = type === 'PARTSTUDIO' ? 'partstudios' : 'featurestudios';
    const r = await cx.api('POST', `/${kind}/d/${d}/w/${w}`, { name });
    return [{ id: r.id, name, elementType: type }, true];
  };
  const eid = async (studio) => {
    const e = await cx.element(studio);
    if (!e) throw new Error(`no tab ${studio}`);
    return e.id;
  };

  cx.evalFs = async function (script, studio) {
    const { d, w } = ids();
    const e = await eid(studio);
    // evaluation changes nothing, but it is a POST: allowed in any document we can read
    const r = await fetch(`/api/v17/partstudios/d/${d}/w/${w}/e/${e}/featurescript`, {
      method: 'POST',
      credentials: 'same-origin',
      headers: { Accept: 'application/json', 'Content-Type': 'application/json', 'X-XSRF-TOKEN': xsrf() },
      body: JSON.stringify({ script, queries: {} }),
    });
    if (!r.ok) throw new Error(`featurescript: ${r.status} ${(await r.text()).slice(0, 200)}`);
    const j = await r.json();
    const errs = (j.notices || []).map((n) => n.message);
    return { console: j.console || '', result: fsv(j.result), errors: [...new Set(errs)] };
  };

  // the studio's CX lines: cxSay keeps them in the `cxLines` variable (library L1.9 on); null if there is none
  cx.cxLines = async function (studio) {
    const r = await cx.evalFs('function(context is Context, queries) { return try silent(getVariable(context, "cxLines")); }', studio);
    return Array.isArray(r.result) ? r.result : null;
  };

  cx.features = async function (studio) {
    const { d, w } = ids();
    const f = await cx.api('GET', `/partstudios/d/${d}/w/${w}/e/${await eid(studio)}/features`);
    return f.features.map((x) => `${x.name} [${x.featureType}] ${(f.featureStates[x.featureId] || {}).featureStatus || ''}${x.suppressed ? ' suppressed' : ''}`);
  };
  cx.parts = async function (studio) {
    const { d, w } = ids();
    return (await cx.api('GET', `/parts/d/${d}/w/${w}/e/${await eid(studio)}`)).length;
  };
  cx.box = async function (studio) {
    const { d, w } = ids();
    const b = await cx.api('GET', `/partstudios/d/${d}/w/${w}/e/${await eid(studio)}/boundingboxes`);
    const i = (v) => Math.round((v / 0.0254) * 100) / 100;
    return `x ${i(b.lowX)}..${i(b.highX)} y ${i(b.lowY)}..${i(b.highY)} z ${i(b.lowZ)}..${i(b.highZ)} in`;
  };
  cx.mass = async function (studio) {
    const { d, w } = ids();
    const m = await cx.api('GET', `/partstudios/d/${d}/w/${w}/e/${await eid(studio)}/massproperties?massAsGroup=true`);
    const b = Object.values(m.bodies || {})[0] || {};
    return b.mass ? `mass ${Math.round(b.mass[0] * 2.20462 * 100) / 100} lb, centroid ${b.centroid.slice(0, 3).map((v) => Math.round((v / 0.0254) * 100) / 100).join(',')} in` : 'no mass (no material set?)';
  };

  // featurescript/<file> into Feature Studio `studio`, committed in one POST
  cx.pushRest = async function (file, studio) {
    const src = (await (await fetch('http://127.0.0.1:8765/' + file)).text()).replace(/\r\n/g, '\n');
    if (!/^FeatureScript/.test(src)) return `no file ${file}`;
    const { d, w } = ids();
    const [el, made] = await cx.studio('FEATURESTUDIO', studio);
    const path = `/featurestudios/d/${d}/w/${w}/e/${el.id}`;
    const cur = await cx.api('GET', path);
    if (cur.contents === src) return clean(`${studio} ${el.id} | unchanged`);
    await cx.api('POST', path, { contents: src, serializationVersion: cur.serializationVersion, sourceMicroversion: cur.sourceMicroversion, rejectMicroversionSkew: false });
    // the specs say whether it compiled: a studio that fails to compile exports no features
    const specs = await cx.api('GET', `/featurestudios/d/${d}/w/${w}/e/${el.id}/featurespecs`);
    const names = (specs.featureSpecs || []).map((s) => s.featureTypeName || s.featureType);
    cx._pushed = el.id;
    return clean(`${made ? 'created' : 'pushed'} ${studio} ${el.id} | ${src.length} chars | ${names.length} features${names.length ? ': ' + names.slice(0, 6).join(', ') : ' (a compile error? open the studio)'}`);
  };

  // add custom feature `feature` (its function name) to Part Studio `studio`; never a second copy
  cx.runRest = async function (feature, studio, { from = null, params = {}, post = true } = {}) {
    const { d, w } = ids();
    const [ps, made] = await cx.studio('PARTSTUDIO', studio);
    const fpath = `/partstudios/d/${d}/w/${w}/e/${ps.id}/features`;
    const list = await cx.api('GET', fpath);
    const mine = list.features.filter((x) => x.featureType === feature);
    if (mine.length > 1) return clean(`${studio} | ${mine.length} copies of ${feature}: nothing added; delete the newer one`);
    let status;
    if (mine.length) {
      status = (list.featureStates[mine[0].featureId] || {}).featureStatus;
    } else {
      // the defining Feature Studio's spec gives the namespace and every input's default (REST fills none in)
      const fsId = from || cx._pushed;
      if (!fsId) return `${studio} | which Feature Studio defines ${feature}? pass { from: <element id> } (or cx.pushRest first)`;
      const sp = await spec(fsId, feature);
      if (!sp) return `${studio} | no feature ${feature} in Feature Studio ${fsId} (a compile error, or the name is the menu label: use the function name)`;
      const r = await cx.api('POST', fpath, {
        feature: { btType: 'BTMFeature-134', featureType: feature, name: sp.featureTypeName || feature, namespace: sp.namespace, parameters: inputs(sp, params) },
        serializationVersion: list.serializationVersion, sourceMicroversion: list.sourceMicroversion, rejectMicroversionSkew: false,
      });
      status = r.featureState && r.featureState.featureStatus;
    }
    return clean(await report(studio, ps.id, status, made, post));
  };

  // the feature spec of function `feature` in Feature Studio `fsId`
  async function spec(fsId, feature) {
    const { d, w } = ids();
    const s = await cx.api('GET', `/featurestudios/d/${d}/w/${w}/e/${fsId}/featurespecs`);
    return (s.featureSpecs || []).find((x) => x.featureType === feature) || null;
  }
  // one input set to v, shaped by its spec's default: a quantity takes an expression ("24 in", 3), an enum its
  // value name ("STOW" or "CxPose.STOW"), a boolean or string its value
  function setInput(base, v) {
    const p = { ...base };
    if (/Quantity/.test(p.btType)) {
      delete p.value;
      delete p.units;
      p.expression = String(v);
    } else if (/Enum/.test(p.btType)) p.value = String(v).split('.').pop();
    else p.value = v;
    return p;
  }
  // every input of a spec: its default, or the value given
  function inputs(sp, values = {}) {
    const known = new Set(sp.parameters.map((p) => p.parameterId));
    const bad = Object.keys(values).filter((k) => !known.has(k));
    if (bad.length) throw new Error(`no input ${bad.join(', ')} in ${sp.featureType} (inputs: ${[...known].join(', ')})`);
    return sp.parameters.filter((p) => p.defaultValue).map((p) => {
      const base = { ...p.defaultValue, parameterId: p.parameterId };
      return p.parameterId in values ? setInput(base, values[p.parameterId]) : base;
    });
  }

  cx.setParams = async function (studio, feature, values) {
    const { d, w } = ids();
    const e = await eid(studio);
    const list = await cx.api('GET', `/partstudios/d/${d}/w/${w}/e/${e}/features`);
    const f = list.features.find((x) => x.name === feature || x.featureType === feature || x.featureId === feature);
    if (!f) return `no feature ${feature} in ${studio}`;
    const sp = await spec(f.namespace.split('::')[0].slice(1), f.featureType);
    if (!sp) return `no spec for ${f.featureType}`;
    const all = inputs(sp, values);
    for (const [id] of Object.entries(values)) {
      const i = f.parameters.findIndex((p) => p.parameterId === id);
      const p = all.find((x) => x.parameterId === id);
      if (i < 0) f.parameters.push(p);
      else f.parameters[i] = { ...p, nodeId: f.parameters[i].nodeId };
    }
    const r = await cx.api('POST', `/partstudios/d/${d}/w/${w}/e/${e}/features/featureid/${f.featureId}`, {
      feature: f, serializationVersion: list.serializationVersion, sourceMicroversion: list.sourceMicroversion, rejectMicroversionSkew: false,
    });
    return clean(await report(studio, e, r.featureState && r.featureState.featureStatus, false, true));
  };

  // the summary cx.run gives, read over REST: parts, the CX counts, the feature's status
  async function report(studio, e, status, made, post) {
    const parts = await cx.parts(e);
    // a library before cxSay (L1.8 and older) keeps no variable: then the lines are only in the notices panel
    // (open the studio, cx.notices(studio)); never guessed from the panel here, it holds every studio's lines
    let lines = await cx.cxLines(e);
    const from = lines === null ? ' (no cxLines variable: a library before cxSay, or the feature failed; read cx.notices)' : '';
    lines = lines || [];
    const count = (re) => lines.filter((l) => re.test(l)).length;
    let posted = '';
    if (post && lines.length) {
      const r = await fetch('http://127.0.0.1:8765/cx', { method: 'POST', body: lines.join('\n') }).catch(() => null);
      posted = r ? ` | posted ${lines.length} ${r.status}` : ' | fs_serve not running: not posted';
    }
    return `${made ? 'created' : 'reused'} ${studio} ${e} | Parts (${parts}) | CX ${lines.length}${from}: OK ${count(/\bOK\b/)} PASS ${count(/\bPASS\b/)} FAIL ${count(/\bFAIL\b/)} WARNING ${count(/WARNING/)} | ${status || 'no status'}${posted}`;
  }
})();
export default window.cx;
