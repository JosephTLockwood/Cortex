---
name: concept
description: Quick 3D block concept of a robot in Onshape from a pitch, about 10 minutes, with a Pose dropdown and what it reaches and stow height. Use to try an idea at kickoff.
model: opus
argument-hint: "<game id> <one-line pitch>"
---

# Concept (quick speed)

> **Where things are.** Docs, FeatureScript and tools are in the Cortex folder (`${CLAUDE_PLUGIN_ROOT}`, or the
> open folder when it is a Cortex checkout); paths like `docs/kickoff.md` are inside it. The person's work is in the
> open folder: `cortex.local.toml`, `games/`, `featurescript/concepts/`, `tests/concept/data/`. Run a docs command
> `uv run python ...` as `./cx python ...` (no `./cx`: run `/cortex:setup`; in a Cortex checkout, `uv run` works as is).

A rough "Crayola CAD" robot to compare ideas, not to build from. Read `cortex.local.toml`, the team pack, then
`docs/kickoff.md` ("Days 2 to 5", steps 3 to 5, with its key tables) and from `docs/playbook.md` only "Before
starting", "Setup", "One round", "A Pose configuration" and "FeatureScript traps" (the rest is for detail). Chrome
must be in front; load the Claude in Chrome tools in one ToolSearch call.

1. **Brief first.** If `games/<id>/briefs/<name>.md` doesn't exist, run `/cortex:brief` and wait for the answers.
2. **Search first**: the brief fixed the archetype, the search sizes it. An elevator, arm or telescope concept:
   `./cx python -m cortex.concept search --game <id> --targets <the brief's targets> --json --draft` (`docs/kickoff.md`,
   step 3). `draft` in the JSON is each shape's moves checked on this computer: build only a shape whose draft has no
   WARNING, and show its pictures (`.cache/draft/`) before building. Its ranking puts the simplest shape that clears 1 in of margin first (`rank` 1 in the JSON; fewer moving
   joints beat more margin), and each richer shape says what its extra joints add (`adds`: "a wrist adds 2.6 in of
   margin"). Start from rank 1's keys; offer a richer shape only when the brief's goals need what it adds, and say
   what it adds. When two shapes work, offer both. A shooter: `./cx python -m
   cortex.concept shooter --game <id> --target <target> --height <the lowest roof> --lanes <lanes> --speed-max <the brief's exit_speed_ft_s>` (`--kind rollers` for a top and bottom roller box; about 2 min,
   run it in the background): the axle height and hood angles whose gravity arcs go in from the most distances (the flattest of
   those near the most first), as keys (a fixed hood, or a hood range). A search with no result says why and by how much: put that in the brief.
3. **Write** `featurescript/concepts/<name>.fs`: `cxConceptDefaults()` + `cxConceptBuild()` for a shooter robot,
   `cxRigDefaults()` + `cxRigConceptBuild()` for an elevator or arm robot (`docs/rig_concept_example.md`). A mechanism
   the library has no recipe for is put together from the rig's pieces (pivots, slides, links, held points); a rough
   custom block only when the pieces can't make it. Never add a library block for one game. Check every default against the library before using it.
4. **Lint, then push and run**: `./cx python tools/fs_lint.py featurescript/concepts/<name>.fs` must print no
   errors before a push. Then in the work document, one Part Studio per concept named after it: `cx.push`, a real `ctrl+s`,
   `cx.pushed`, `cx.run` (`docs/playbook.md`, "One round"). New tabs only; never edit the library, the benches or
   another concept. Add the Pose configuration (`docs/playbook.md`, "A Pose configuration").
5. **Record** the `CX` lines in `tests/concept/data/<name>_cx.txt` (only the shown configuration's set).
6. **Report** in inches (geometry: gravity arcs, no times or weights): shooters `fly`; arms and elevators `capability` (about 2 min, run it in the
   background) then `drawn`. End with the **verdict**: `./cx python -m cortex.concept verdict --game <id> --brief
   games/<id>/briefs/<name>.md --file tests/concept/data/<name>_cx.txt`, a line per goal (met, missed) and a
   summary. No goal is met in a pose whose build warns of a collision or a limit, nor a place let go more than
   1.5 in short, nor a pickup taken from a scoring pose: a miss says which. Lead the report with its summary line: a
   clean build is not a good robot. Say what it can't do and every question that came up. Anything ambiguous mid-build is
   asked, with the default you'd take.

Pin every library import to a version (`docs/pins.md`). Every surprise becomes a case in
`featurescript/test_bench.fs` with its expected `CX` line (`docs/commands.md`). Next: `/cortex:compare`.
