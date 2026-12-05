# Spike C0 results (2026-12-05)

`spike/c0/fly_cx.py` is superseded by `uv run python -m cortex.concept fly --watch` (step 2, same
numbers on the same posted lines, plus the reach search). Kept as the spike's record.

The first step of `docs/concept_plan.md`: a concept robot written as FeatureScript in Onshape, on
the official field, its shots flown by Cerebellum's Python against the real field mesh, with the
numbers coming back from Onshape through the page and no API calls. **It passed on every check
it ran.** Two items in the plan's risk table weren't tried; they're at the end.

## What was built

- Onshape document **"Cortex Concept Spike C0"** (made in FRC Team 5712, moved to the lead's own
  documents afterwards), new for the spike:
  `https://cad.onshape.com/documents/7f6aaea9a5efda226b1ac1a4/w/e98e6fb0e183f7c453f19d18`
  - Feature Studio 1: `featurescript/spike_concept.fs`
  - Part Studio 1: one "Cortex concept spike" feature. It builds the frame block (26 x 26 in) and
    the 4-lane shooter block (big_shooter's numbers), adds the exit mate connectors, draws 4 shot
    arcs as 3D curves and the red HUB opening from Cerebellum's marker, and prints `CX` lines.
  - Assembly 1: Part Studio 1 plus the **official field** `FE-2026: REBUILT Playing Field` at
    version V7 (document `8a691e28680da30504859fce`, version `889972710f0061d31c1296df`, element
    `f4e47c668796f504844c94a0`, the same pin Cerebellum's `game.yaml` uses).
- `tools/fs_serve.py`: new `POST /cx` endpoint that writes the page's `CX` lines to
  `.cache/cx/latest.txt` (plus `log.txt`). Everything else stays read-only.
- `tools/onshape_page.js`: `cx.post()`, `cx.watch()` and `cx.unwatch()`.
- `spike/c0/fly_cx.py`: parses the lines and flies them with Cerebellum's `fly` and `_robust`
  (run under Cerebellum's environment). Nothing has been ported yet.

## Results

| Check | Result |
|---|---|
| Concept as one FeatureScript | 1 push (`cx.ace`) + Commit + insert. One compile error: `box` is a reserved word, which the playbook already lists |
| FeatureScript flight vs Cerebellum's `fly` (same drag model, 0.02 s step) | **Agree to 0.01 in** on all 4 lanes (closest approach to the HUB centre), at 6.25 and 7.0 m/s |
| Same shot as Cerebellum's `big_shooter` (77 deg hood, 49 in from the HUB, 20.5 ft/s) | Cerebellum: "clean, not robust, window 2.5 ft/s". Spike: all 4 lanes CLEAN on the field mesh, not robust, clean window 18.9 to 21.3 ft/s (2.4 ft/s at 0.125 m/s steps). **Same verdict** |
| Live loop: edit in Onshape, result in Python | Changing exit speed 6.25 → 7 in the feature dialog: `cx.watch` posted on its own, and the watcher re-flew in **0.3 s** (lanes 1 CLEAN, 2 RIM, 3-4 MISS). Page → `127.0.0.1` POST returned 200 (CORS and private-network preflight OK) |
| Official field in an Assembly | Inserted from the pinned V7 version URL ("Other documents", paste URL) in about **30 s**. It lands at the assembly origin, so the field frame and the Part Studio frame are the same with **no mates** |
| Field frame = Cerebellum's STEP frame | Cerebellum's red_hub opening (measured on the STEP mesh) sits centred in the official HUB funnel in the top view. **Visual only**: about 0.4 in a pixel, within about 1 in |
| API counter (personal) | 1,256 / 2,500 before and after: **unchanged** |
| Cost | About 45 browser calls end to end, mostly one-time setup: creating the document, finding the custom-feature menu, the insert dialog, the field. A second concept in the same document would need about 5 (push, commit, insert or edit, read) |

## Learned (for the playbook)

- A custom feature from a Feature Studio **in the same document** isn't found by Search tools
  (`alt+c`). It's in the toolbar's last menu (the `{⚙}` icon with a dropdown, right before
  "Search tools").
- `cx.commit()` found "Commit", but the first commit had a compile error, so the tab kept its `*`.
  When `*` is there, read the Feature Studio's notices: `cx.errors()` returned nothing for that
  parse error.
- Insert dialog → Other documents → home icon, then paste the version URL into the search and
  press Return. The pinned version opens directly.
- The field document also has lighter assemblies ("Block CAD", "Team Practice Field", "Event Test
  Area") that may be enough for concept work.

## Not tried (still open from the plan's risk table)

- **Derived field geometry and `evRaycast` in FeatureScript.** The field is only in the Assembly,
  so the Part Studio's arcs aren't tested against it. The Python mesh does that job here.
- **KrayonCAD driven by code.** Not tried. The blocks are our own.
- **A measured frame check**, rather than the visual one: measure Cerebellum's HUB opening edge
  against the funnel edge with Onshape's measure tool.

The document's exit speed was left at 7 m/s from the live-loop test (Cerebellum's best shot is 6.25).
