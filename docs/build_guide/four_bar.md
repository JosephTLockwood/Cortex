# Deploying four-bar intakes, 2024 to 2026

How strong teams build the intake that folds inside the frame and swings out over the bumper on links, and
what to take from it for `cxFourBarIntake` (`featurescript/archetypes/archetypes.fs`) and `cortex/calc/fourbar.py`.
Read 2026-12-15 (view-only, as text; no downloads; no Onshape API). Every claim has its source. Numbers are in
the units the source used; the calc and the block report inches.

**Corrected 2026-12-23: two teams' public CAD does show link lengths.** 955 (2026): 12.11 in driven, 10.98 in passive; 1768 (2026):
about 10.7 and 8.6 in. Measured, with drives and rollers, in `../research/intake_comparison.md`. What follows was true of text alone.

**No strong team writes down its link lengths.** None of the threads, reveal posts or
CAD part lists read here give a link length, a link ratio, a pivot position or a roller angle for a 2024 to 2026
four-bar intake. The public record is *what it is made of, how it is driven and what broke*. The geometry has to
be worked out per robot, which is what the calc is for ("From the sources to the block" below says what it checks).

## What teams built

| Team (year) | What | Source |
|---|---|---|
| 1768 (2026) | "4-Bar Intake": roller plates, side hopper plates and upper links in SRPP; static kicker bars and two powered rollers on two Kraken X60; deploy driven by a MAXSpline shaft under the roller floor; the moving hopper portion rides on the upper links and is under trench height both deployed and retracted | [CD 519386 #1](https://www.chiefdelphi.com/t/team-1768-nashoba-robotics-2026-robot-reveal-nightshift/519386) |
| 6328 (2026) | four-bar with a pin-slot between the lower arm and the kicker plate so it folds flat inside the perimeter; roller and ramp shapes carried from their V3 prototype, plus a third roller in the middle "to eliminate the big dead spot"; most dimensions set to avoid the bumper and hopper floor while deploying | [CD 509595 #382](https://www.chiefdelphi.com/t/frc-6328-mechanical-advantage-2026-build-thread/509595/382) |
| 8626 (2026, REV) | polycarbonate structure; four-bar "allows the intake to reach the desired position when deployed while maintaining a limited footprint when stowed"; kept partly lifted while driving to make room for the hopper; drive is one NEO Vortex, 3:1 MAXPlanetary, then 20T to 80T sprockets (so 12:1 in all) | [CD 509166 #34](https://www.chiefdelphi.com/t/team-8626-cyber-sailors-2026-build-thread-open-alliance/509166/34) |
| 1156 (offseason 2025) | a four-bar intake; the post says the intake and indexer are "a direct copy of 1678" (their 2025 robot); one NEO Vortex deploys it, one drives the rollers | [CD 508834 #1](https://www.chiefdelphi.com/t/1156-off-season-robot-cad-code-and-systemcore-experience/508834) |
| 2079 (2026) | moved to a four-bar intake with a hopper (about 50 fuel); later planned to pull the four-bar in while shooting to squeeze fuel toward the shooter | [CD 509762 #9, #21, #22](https://www.chiefdelphi.com/t/frc-2079-alarm-robotics-2026-rebuilt-build-thread/509762) |
| 254 (2025) | X44 geared to a four-bar, 1.25 in x 0.03 in wall tube jackshaft, 1/4 in polycarbonate plates with spacers and fender washers "so polycarb plates do not crack" | 254 2025 binder p.13, as recorded in [buy_print_make.md](buy_print_make.md); the binder was not re-read for this page (a download needs the lead's OK) |
| 1678 (2022) | the public reference design: four-bar, one Falcon 500 at 30:1, chain to a 32T plate sprocket, torque-transfer shaft to both sides, 1/4 in polycarbonate plates with aluminium at the weak spots, plates hard-stop on each other at both ends | [FRCDesign.org: 1678's Rapid React intake](https://frcdesign-org.pages.dev/mechanism-examples/intake/linkage/1678_2022_intake/) |

Not four-bars, though earlier notes in this repo grouped them with them:
- **REV 2026 Starter Bot.** The build guide's intake is fixed (a 13 in MAXTube with three hex shafts and 2 in
  compliant wheels; the words "four-bar", "pivot" and "deploy" do not occur in the guide). Its optional "Slap Down
  Intake" upgrade has two NEO Vortex (roller and deploy), MAXComposite side plates (0.2 in), a 3:1 and a 4:1
  MAXPlanetary, a 16T hub sprocket, two 48T MAXSpline plate sprockets and #25 chain; the page does not call it a
  four-bar and gives no geometry. Sources: [build guide](https://docs.revrobotics.com/frc-kickoff-concepts/2026/build-guide),
  [upgrades](https://docs.revrobotics.com/frc-kickoff-concepts/2026/upgrades). (`buy_print_make.md` called it a
  "compliant four-bar slap-down"; corrected there.)
- **2056 2025** (`intakes.md` IN6) is a single pivot: the intake rotates about the shaft that also carries the
  roller drive; X44 at 51:1, a jackshaft between the sides, #25 chain with a turnbuckle (2056 2025 binder, intake page).
- **1678 2026** "Single Roller Intake" (`1678-26c-1500`): the instance tree shows 1/2 in hex bearings, a 9T WCP
  sprocket, 32L #35 chain and 2x1 tube plugs; nothing that names links. Not a four-bar on the evidence read
  ([CAD](https://1678.onshape.com/documents/acdaaf42764a293a9452326d/w/f887ef4c6a254c09c73344c3/e/a9684fa7665096e977b19c44)).
  1678's 2025 intake was not opened.
- **5414 (2026)** tried "a lintake and 4-bar" and kept the slapdown "for its comparative simplicity and strength"
  ([CD 508913 #38](https://www.chiefdelphi.com/t/25-26-pearadox-5414-build-blog/508913/38)). **a commenter (team not named)** moved a 2024 four-bar to a single pivot "once we realized we had the room for it", which
  "greatly reduced the complexity" ([CD 513091 #3](https://www.chiefdelphi.com/t/example-videos-of-self-collapsing-4-bar-intakes/513091)).
  **The four-bar earns its place when there is no room for a pivot arm's sweep, or the hopper rides on it.**

## Deploy drive: gears, chain, motor

| Team | Reduction at the deploy link | Motor | Source |
|---|---|---|---|
| 1156 | 2:1 sprockets x 45:1 planetary = **90:1**, up from 2:1 x 25:1 = 50:1 | NEO Vortex | [CD 508834 #4](https://www.chiefdelphi.com/t/1156-off-season-robot-cad-code-and-systemcore-experience/508834/4) |
| 8626 | 3:1 planetary x 80/20 = **12:1** | NEO Vortex | CD 509166 #34 |
| 1678 (2022) | **30:1**, chain to 32T plate sprocket | Falcon 500 | FRCDesign.org page above |
| 254 (2025) | X44 geared to the four-bar; ratio not recorded here | Kraken X44 | binder p.13 via buy_print_make.md |
| 2056 (2025, pivot) | 51:1, chain, jackshaft | Kraken X44 | binder |

- Why 1156 went to 90:1: "the higher reduction lets the motor hold the full weight in brake mode"; the intake must
  stay inside the perimeter at the start of a match without drifting, and "the intake is quite heavy" (CD 508834 #4).
  A commenter there expected "around 100:1 ish for an intake of that mass" (#5). **Holding the stowed intake with
  the motor in brake is the sizing case**, not the deploy move: `fourbar()` reports holding torque and the current
  it takes.
- Both-sides drive: 1678 drove both sides through a torque-transfer shaft "to prevent the entire intake from
  bending under the loads of extension and retraction"; 254 used a tube jackshaft; 2056 a jackshaft (sources above).
- Chain is the last stage because it "absorb[s] shock loads", and "always include a way to tension your chains"
  (FRCDesign.org, 1678 2022). 2056's tensioner was a turnbuckle, 1678 2026 uses #35 chain on a 9T WCP sprocket.
- **Current limits: nothing found for a four-bar.** 2056 kept current limits low on its rack intake so that it
  "collapses instead of loading the teeth" (per `buy_print_make.md`, CD 525183); the idea carries (a four-bar that
  gets hit should give), the number does not. The calc takes a stator limit as an input and defaults to ReCalc's
  arm default (80 A), which is not a team's number.

## Plate material, joints, hard stops

- **Material.** 1/4 in polycarbonate is the standard answer for a four-bar that must take hits: 254 (binder),
  1678 (FRCDesign.org: "the most common intake material due to its strength to weight ratio and ability to return
  to its original shape after deforming"), 2056 (`intakes.md` IN6), 8626 ("most of the structure ... polycarbonate").
  1768 and 6328 used **SRPP** (6328: "the final SRPP version", CD 509595 #490). The community recipe, from a mentor
  designing one: "1/4" Polycarb + Four bar biased to collapse up and in + motors located inside the robot" (CD
  513091 #1); a team that had it says a pneumatic four-bar "could take quite a hit" (#2).
- **Joints.** 254: spacers and fender washers so polycarb does not crack. 2056: aluminium clamp plates, doubled at
  the bearings "so they stay seated as it flexes". 1678 (2022): "screws and washers prevent bearings from popping
  out during impacts"; aluminium reinforcement where the plates break. Our plate rules: `plates.md`.
- **Hard stops.** 1678's plates hard-stop on each other at both ends of travel; this makes programming easier and
  "helps the robot pass inspection by proving that the intake cannot extend past the frame perimeter extension
  limit" (FRCDesign.org). Hard stops also give a pneumatic stroke some margin. No 2024 to 2026 source says more
  than that; `pivots_hardstops.md` has the general rules.

## What broke

- 6328 at its week 0 event (CD 509595 #490): the plates held; **bolts holding the dead axles backed out in matches**
  (fix: loctite); **a hard impact damaged the holes in the leading polycarbonate roller tube** and detached it from
  its dead-axle pulley; and "sporadic issues with raising the intake during matches to agitate fuel in the hopper",
  so they planned a different deploy system. (My reading, not theirs: the four-bar was fine for deploying; the trouble was
  using it as a hopper agitator.)
- 6328 spent "a significant amount of time ... fiddling with the geometry in Onshape" to get the folded and
  deployed poses to clear the bumper and hopper floor (#382). a commenter on 1156's thread asked how the geometry was
  developed and for the master sketch (CD 508834 #5): **the geometry is a sketch problem, solved by iterating**.
- 1156: the first ratio (50:1) "felt a little too light", the intake drifted (CD 508834 #4).
- 1768 (CD 519386 #1): nothing reported broken in the reveal; its design keeps the moving hopper under trench
  height in both poses, which is a clearance rule the block's sweep check should know about.

## From the sources to the block

What `cortex.calc.fourbar` and the block check, and what they leave to the human:

1. **Extension is checked over the whole travel, not at the end poses.** On the example geometries computed for the
   brief the roller reaches its furthest point *mid-swing* (about 9.0 in past the frame, against 6.4 to 7.7 in
   fully deployed): the swing goes out and comes back in. The 2026 limit is 12 in beyond the perimeter
   (R105, `games/rebuilt_2026/rules.yaml`).
2. **The roller turns as the linkage moves** (the coupler turns about 47 to 59 degrees on those examples; a
   parallelogram turns 0). The calc reports how far; whether the roller's ramp or kicker needs to stay level is a
   design choice (6328 added a pin-slot to the kicker plate for exactly this).
3. **Holding torque is what sizes the gearing** (1156's 90:1). Computed by virtual work on the link, roller and
   motor masses: an estimate until the CAD has real masses.
4. **Transmission angle** (how well the coupler pushes the rocker) is reported with a textbook threshold; no team
   source gives one. Not a check that blocks a design.
5. **Not modelled:** hits and side loads, the roller's inertia and what a piece does at the roller (squeeze and
   grip are numbers to prototype, `docs/decisions.md`), friction, chain backlash, flex of polycarbonate.

## Gaps (to read next, if worth it)

- 254 2025 binder p.13 and 254 2026 binder pages (link lengths may be drawn there; needs the lead's OK to download).
- 1678 2025 and 1768 CAD, once public; 1156's CAD is a copy of 1678's 2025 intake (CD 508834 links it).
- Anyone's published current limits or hard-stop construction for a four-bar.
