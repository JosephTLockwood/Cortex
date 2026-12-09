# Cortex

FRC 5712's robot CAD flow in Onshape. Code does everything that can be computed and everything that
doesn't move; FRCShaper connects what moves. No Onshape API calls.

**Testing before kickoff? Start with [TESTING.md](TESTING.md).**

- **`featurescript/`**: our features. Each makes a subsystem's custom parts, places its COTS
  (shafts and spacers from FRCDesign's generators, bearings and motors from FRCDesignLib by
  Onshape's instantiator, with their part numbers), and prints its checks on `CX ...` lines.
- **`docs/`**: `kickoff.md` (the flow from game to chosen robot), `playbook.md` (how a subsystem is built), `capabilities.md` (which tool does each
  job, with the bench results and the placer decision), `pins.md` (library parts at fixed
  versions), `build_guide/` (what strong teams do).
- **`cortex/calc/`**: ratio, belt, chain and gear centre calculators and motor/mechanism gains
  (ports of ReCalc and WPILib), in Python.
- **`tools/`**: a local server and a page helper so Claude can paste code into Onshape and read
  results as text.

Start with [SETUP.md](SETUP.md).

Licences of the ported and called code are in `licenses/`.
