# Plan

Cortex was rewritten on 2026-12-31: Claude now sketches and builds in Claude artifacts, and there is no CAD program to install. The way
before that (drawing in SolidCraft) is in git, up to commit `6c7b7fe`.

## Before kickoff (Saturday 2027-01-09), in this order

1. **Try the install on a clean computer**: plugin, then `/cortex:sketch` straight away (it sets itself up).
2. **One mentor** goes from setup to a 2D sketch without help. Fix what stops them.
3. **Cut one real piece**: the arm's hinge plate, in wood on the laser. Motor, bearing and tube go on it.
4. **Practice day** on a made-up game, start to finish, with the clock running.

No new tools until those are done.

The trial robot (the 2024 low arm, `trial/`) proved the way and stops here. **Don't build from it**: its battery isn't held down, the
battery's terminals sit 1/4 in over bare metal, and the arm's pin hits a shelf. Its STEP file opened whole in SolidCraft; its hinge plate
opened in Onshape with the right hole size.

## Next

- Weigh an MK5n and a Systemcore: no published weight was found.
- Measure how long a Kraken holds an arm before it is too hot. `cortex.calc.power` has to guess it.
- Try bars of our own prints until they break: PLA, PETG and the carbon ones, sliced as we slice them.
- Shooting with air drag and spin, once a prototype has given numbers.
- Try Reis's `cad-viewer` on a whole robot, if 3D Builds is slow to open for someone.

Something else turns up: write it here, and don't start on it.
