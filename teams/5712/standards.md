# 5712's design standards

The team's own rules, on top of Reis's (`docs/rules.md`). Rules that hold for every team using Cortex are in `docs/decisions.md`. Each rule
says why, so a case it doesn't cover can be judged.

## Robot

- **Motors: Kraken X60 and Kraken X44 only.** One motor family, one controller vendor (CTRE), spares shared.
- **Controller: SystemCore**, not a roboRIO.
- **Chassis: 26 x 26 in frame perimeter, SDS MK5n**, rails 2x1 on edge, not joined at the corners; all four rails at
  one height, the bumper the same height all round. 26 x 26 in is this season's default, not a rule.
- **MK5n layout B at back-left**; L plate below the frame (FRCDesignLib's default). Measured numbers are in
  `docs/decisions.md`.

## Making parts

- **We make our own parts, laser and 3D print first** (2026-12-11). Router, laser, CNC and 3D printers in house;
  laser-cut plates and printed parts take minutes, machined parts hours or days, so design for those two and machine
  only what must be. No outside fab.
- **Material 6061-T6** for plate and tube unless a part says otherwise; 1/4 in plate for bearing and motor plates,
  1/8 in polycarbonate for guides.
- **Fasteners: #10-32 button heads with Nylocks**, lengths from the grip (`cortex/calc/hardware.py`).
- **Bearings and shafts: 1/2 in hex** in WCP-0783 flanged bearings (1.125 in OD) in 1/4 in plates, WCP-0799
  collars. MAXSpline for long arms and intake pivots, as Reis's rulebook says (2026-12-31).
- **Gaps sized to stock**: every standoff, spacer stack and belt plane at a length in `inventory.yaml`.

## CAD conventions (the build mentor's)

- Folders, Part Studio / Assembly structure and part names as the build mentor sets them.
- **Part numbers `5712-<season>-<subsystem>-<nn>`** (`part_prefix` in `team.toml`); mirror-identical parts share
  one. Description = stock and process ("1/4 in 6061 plate, laser").

## Software numbers

- **Gains in Phoenix 6 units first** (per rotor and per mechanism rotation), SI second. Sanity check: a Kraken's
  rotor kV is about 0.12 V/(rot/s).
- **Inches in reports.**
