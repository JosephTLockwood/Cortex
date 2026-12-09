# Plan: to kickoff and through the 2027 season

Written 2026-12-07 with the lead. Two jobs only: **compare robot ideas fast in block CAD**, then **detail the chosen
robot with the hardware helpers** (`cxMotor`, `cxFasteners`, `cxBelt`). Anything that serves neither is out.
Decisions behind this are in `docs/decisions.md` ("Block CAD"); kickoff is expected on Saturday 2027-01-09.

## To do (rewritten 2026-12-08)

**Done** (details in `docs/decisions.md`): library in step, C0.4 (phase 1); joints, `cxElevator`, `cxArm`, the
turret as a yaw joint, sweep checks in FeatureScript (2); replay dropped (3); REEFSCAPE dry run, five concepts A to E

**Now: finish for testers (tonight, 2026-12-08)**, one session, small steps:
2. Hide the mate connectors in what students see.
3. Pose switching fast: a view-only mode that skips the checks.
4. "All" on scoring poses only, lighter; dropped if still cluttered.
5. The kickoff page: no 2D drawings; the capability table, the cycle bars and "Open in Onshape" per concept.
   lead approves).
7. `TESTING.md`: install and setup for mentors and students testing it, and the pitch-to-concept runbook.

**Before kickoff (from testers' feedback)**:
- A fixed-guide block (funnel, ramp, chute: a fixed link the piece passes through). WCP's CC has a ramp from the
  station into its claw; the reef concept left it out because no block draws one.
- Strip what nothing uses (listed for the lead's OK, never deleted blind); remove the HTML pages (`report`, `kickoff`):
  the Onshape poses show what each concept does (the lead, 2026-12-09).
- Looks reach up to ~3 in past the link envelopes the sweep checks use; decide whether the sweeps should see the looks.
- Whatever the testers find.
- Later, if the poses are not enough: export the chosen concepts to simulation software and test there before
  the final CAD, not a richer page.

**Kickoff week (2027-01-09 to 16)**: game pack and field markers (days 1 to 2); students' survey, about 30 ideas
grouped, each group built roughly from a pitch (days 2 to 5); the team picks one from the Onshape poses (by day 7).

**Weeks 2 to 4**: detail the chosen robot with the helpers from the concept's numbers; `docs/mechanism_checklist.md`
once per mechanism. **Season**: revisions from prototypes and testing; a new case in `test_bench.fs` per surprise.

Not planned: MuJoCo contact physics (below), a block-to-detail contract, a staged robot build, KrayonCAD.

## Phase 2: elevator and arm blocks

**What teams build** (WCP's catalogue, read 2026-12-07, no downloads):
- **GreyT Elevator (Cascade) V4**: 2x1 tube, 1/16 in wall, any length up to the 47 in stock tube; carriage at least
  8 in wide; 1, 2 or 3+ stages, each stage's top 1 in above the one it sits in; bearing blocks (WCP-0897) on every
  surface. First stage on **#25H chain** from **22T sprockets** (PD 1.757 in, 5.52 in a turn), upper stages on
  string. Gearbox: any with a 1/2 in hex output; the Single Stage gearbox with an **X60 at 5:1, 5.45:1 or 6:1 gives
  110, 101 or 92 in/s** free for loads up to 45 lb; climbing (155 lb) adds a VersaPlanetary, first stage only.
- **Cascade versus continuous**: WCP sells cascade only. Cascade: every stage moves together, the carriage at n
  times the chain's speed and the chain carrying n times the load. Continuous: one rope, the carriage runs to the
  top of its stage first, then the stages rise; carriage speed equals rope speed, load about 1x. (General FRC
  practice, not from WCP.)
- **GreyT Telescope**: a linear slide of 1 to 4 stages, 0.060 or 0.125 in wall, each stage 1/4 in longer than the
  one before, about 40 in a stage at most (the constant-force springs), string on a 1 in drum, ratchet or friction
  brake. Use: climbers and horizontal extensions.
- **Arms**: the **Rotation SS gearbox**, two stages from 4:1 to 24.17:1, a VersaPlanetary or a chain stage for
  more, the friction brake to hold. WCP's 2023 robot: a 48 in single-stage elevator, a 12 in horizontal elevator,
  an SS-driven arm. Build guide PV1 to PV3: a hard stop on every pivot (it homes the encoder), a large-radius
  sector or sprocket drive, a dead pivot shaft clamped between plates.

**Joints** (one helper): a revolute or prismatic joint with a parent connector, an axis, a range, hard stops and
a value per pose (`stow`, `intake`, `score`... the poses become a list per concept, not the fixed enum). Each
block prints its joints and one box per moving body, and the joint helper sweeps every move (`CX sweep`).

### The `CX joint` / `CX link` format (fixed 2026-12-07)

Enough to rebuild the kinematic chain and sweep between poses without the CAD. Robot frame (origin on the carpet
under the frame centre, +x forward, +y left, +z up), inches and degrees. **Home** is every joint at value 0.

```
CX poses list:stow,intake,l2,l3,l4 shown:l4
CX limits height_max_in:<in> extension_max_in:<in> start_height_max_in:<in>
CX joint name:<arch>.<joint> kind:revolute|prismatic parent:<arch>.<conn>|robot parent_joint:<arch>.<joint>|robot
         axis:<dx>,<dy>,<dz> origin_in:<x>,<y>,<z> range:<lo>..<hi> stops:<lo>..<hi> value:<pose>=<v>,<pose>=<v>,...
         [follows:<arch>.<joint> table:<q>:<v>,<q>:<v>,...]
CX link name:<arch>.<body> joint:<arch>.<joint>|robot box_in:<xmin>,<ymin>,<zmin>,<xmax>,<ymax>,<zmax> [lb:<lb>]
```
(one line each; a joint line is wrapped here only to fit.)

- **Values** are degrees for `revolute`, inches for `prismatic`; `range`, `stops`, `value` and `table` in the same
  unit. A revolute turns by its value about `axis` (right hand); a prismatic slides by its value along `axis`.
- **`axis`** is a unit vector and **`origin_in`** a point on it (for a prismatic, the joint frame's origin), both in
  the robot frame at home.
- **Joint frame**: origin at `origin_in`, axes parallel to the robot frame's at home. A **link**'s box is
  axis-aligned in its joint's frame (corners relative to `origin_in`, at home). `joint:robot` is a body fixed to
  the robot (the frame, the bumpers, an elevator's base): its box is in the robot frame.
- **Chain**: `parent_joint` is the joint that moves the parent connector (`robot`: fixed). Forward kinematics is
  the product of exponentials at home: placement(j) = placement(parent_joint) * screw_j(value_j), where screw_j
  turns or slides about `origin_in`/`axis` as printed (home coordinates). A link point p (home, robot frame:
  `origin_in` + a box corner) is at placement(joint) * p. A joint line comes after its parent joint's.
  `parent` names the connector (mate connector "<arch> <conn>") for the CAD; the reader needs only `parent_joint`.
- **Followers**: a joint with `follows` isn't driven: its value is `table` interpolated at its driver's value
  (piecewise linear, held at the ends). Cascade stages are a straight line (stage k of n at k/n of the carriage);
  continuous rigging is a table with a corner per stage. Its `value` per pose is printed too.
- **`range`** is what the concept may command; **`stops`** are the hard stops (`stops` contains `range`). A pose
  value outside `range` is a WARNING on the block's own check line.
- **Moves**: between two poses every driven joint goes linearly from one value to the other, all starting
  together; followers follow. The moves are the poses in `poses list` order and back from the last to the first
  (stow, intake, l2, ..., l4, stow). A move is checked in steps of 2.5 deg or 0.5 in on its longest joint, at
  most 24 (a longer move takes longer steps), so a rebuild stays fast.
- **`limits`**: the game's (rules.yaml): height at any time, extension past the frame perimeter, and the
  starting height (the `stow` pose).
- **Tips**: an arm's tip at each pose is also printed as `CX exit lane:1 p:<x,y,z m> d:<dx,dy,dz> speed:<m/s>
  setting:<arch>_<pose>` (field frame, the reader in `cortex/concept/cx.py`), so `fly` treats placing as a short
  toss.

- **`CX sweep`** (the lead, 2026-12-07): one line per move, from the joint helper (`cxSweepMove` in
  `archetypes.fs`), the worst value of each check over the move's steps and the step where it happens (0 is the
  `from` pose):
  ```
  CX sweep from:<pose> to:<pose> steps:<n> joints:OK|<joint>:<value>@<step>(past_range|past_stops)
    link_clear_in:<in|none> link_at:<step> pair:<link>/<link>|none frame_clear_in:<in> frame_at:<step>
    bumper_clear_in:<in> bumper_at:<step> floor_clear_in:<in> floor_at:<step> height_in:<in> height_at:<step>
    extension_in:<in> extension_at:<step> OK|WARNING <why; ...>
  ```
  (one line in the notices). `joints`: every joint inside its range at every step (the first that leaves it).
  `link_clear_in`: the least signed gap (negative: they pass into each other) between two links, skipping a
  link and its own joint's, its parent joint's (a fixed link counts as a parent only within its own block), and
  a block's own sliding parts (an elevator's base, stages and carriage: their overlap is the block's own check).
  `frame`, `bumper`, `floor`: from the moving links to the frame up to the deck, the bumpers and the floor.
  `height_in` and `extension_in`: the top of every link and its reach past the frame perimeter (bumpers apart).
  A WARNING (never an error) for a joint past its range, a clearance below 0, extension past the limit, or
  height past the limit.
```
CX poses list:stow,intake,l4 shown:l4
CX joint name:elevator.lift kind:prismatic parent:elevator.mount parent_joint:robot axis:0,0,1 origin_in:-4,0,5 range:0..46 stops:-0.25..46.5 value:stow=0,intake=0,l4=46
CX joint name:elevator.stage2 kind:prismatic parent:elevator.mount parent_joint:robot axis:0,0,1 origin_in:-4,0,5 range:0..23 stops:0..23.25 value:stow=0,intake=0,l4=23 follows:elevator.lift table:0:0,46:23
CX link name:elevator.stage2 joint:elevator.stage2 box_in:-1,-12,0,1,12,38
CX link name:elevator.carriage joint:elevator.lift box_in:-1,-6,0,1,6,8
CX joint name:arm.pivot kind:revolute parent:elevator.carriage parent_joint:elevator.lift axis:0,-1,0 origin_in:-2,0,11 range:-60..120 stops:-65..125 value:stow=90,intake=-45,l4=35
CX link name:arm.arm joint:arm.pivot box_in:-1,-1,-1,20,1,1 lb:4
```

**`cxElevator`**: mast base (x, y), tilt from vertical (0 by default), stages (1 to 3), rigging (cascade or
continuous), retracted height, carriage width, carriage travel, payload lb, X60 count, gear ratio (5:1), sprocket
(22T #25). Connectors: `carriage` (moves), `mount`. Checks at each pose and between poses:
- height of the top stage and the carriage's payload against the game's limit;
- extension past the frame when tilted;
- stage overlap at full travel (a minimum, ESTIMATED until calibrated);
- time from pose to pose on the Kraken curves (`cortex.calc`), carriage speed by rigging;
- holding margin: payload times the rigging factor against the motors' stall force;
- the centre of mass height at each pose (into `CX mass`).

**`cxArm`**: pivot on the frame, on an elevator's `carriage` or on another arm's tip (a wrist), length, an end
effector box, angle per pose, range, hard stops, X60 or X44, reduction (SS gearbox ratio times a sprocket or
sector stage), mass. Connectors: `pivot`, `tip` (moves; a hand-off or an `exit`). Checks:
- angle at each pose inside the range and the hard stops;
- the tip at each pose, in the robot frame and at the stand in the field frame: its `exit` lines go to
  `cortex.concept fly` (a place is a short toss, so placing uses the same reach search as shooting);
- height and extension past the frame per side, at each pose and swept between poses;
- clearance to the bumper, frame and floor swept between poses (the intake's bumper sweep, generalised);
- gravity torque at the worst angle against the motor's stall torque times the reduction;
- time from pose to pose.

**Hand-offs**: `cxHandoff` unchanged: an intake's `handoff_out` to the arm's `tip` at `intake`, and so on.
**Turret**: a revolute joint under the shooter with a travel range; the yaw it needs per stand is a check.

## Phase 4b: capabilities and the kickoff page (agreed 2026-12-08)

station. The lead's kickoff: students fill out a survey, about 30 ideas are grouped, each group is built roughly
with the blocks, and the team compares them visually (`decisions.md`, "Capabilities, not requirements").

**Capabilities, not requirements.** The page measures what each concept can do and shows it side by side; nothing
passes, fails or ranks, and nobody writes a list of what the robot must do (it would narrow the designs before
they are tried). The columns come from the game pack: every way it lets a piece be picked up or scored (markers
and targets), plus stow height, motion times, cycle and weight. The rules (perimeter, height, extension) stay
automatic checks from the manual.

1. **Checks and the table** (1 session). Each column needs its check, all geometry and timing:
   - a target reached from the front or the back (a second tip, or the piece's other end);
   - a pickup reached by an intake or a tip (station, floor, a piece on a field element: algae on the reef);
   - motion times under acceleration limits (a block input with a pack default), not only motor-maximum;
     coral from the station. **Done 2026-12-08** (`decisions.md`, "Phase 4b part 1"): `python -m cortex.concept
     capability --game <id> FILE=Label ...`.
2. **The comparison page** (1 session). The table at the top; a card per concept with a row of side views (one per
   pose, drawn from the `CX link` boxes, the field's targets drawn in), a cycle bar (drive, pickup, move, place;
   estimates marked) and a link to its Onshape tab. **Done 2026-12-08** (`decisions.md`, "Phase 4b part 2"):
   `python -m cortex.concept kickoff --game <id> FILE=Label ...`.
3. **In Onshape** (1 session). A Pose dropdown per concept (Onshape's configurations: stow, intake, each scoring
   pose, "All" as see-through copies), colours by subsystem, the targets drawn in; the Archetypes tab brought up to
   date and the P4 / P5 tabs retired.

Requirements stay possible later, as the team marking a column "must"; nothing is built for that now.

## Phase 3: dropped (2026-12-08, the lead)

The checks between poses moved into the FeatureScript (2026-12-07): Onshape's Animate, named positions and
interference detection need an Assembly with mates and never check while parts move, but our Part Studio code can,
so the joint helper prints a `CX sweep` line per move (phase 2). What was left for phase 3, a self-contained HTML
replay that checks nothing, decides nothing: to show a design, Onshape's assembly animates a joint between its
limits or steps through saved positions. Field reach and flights stay in `cortex/concept/flight` unchanged. The one
useful piece, `fly` / `rate` / `report` reading the joint lines, moved into phase 4. No port of Cerebellum's checks.

A MuJoCo piece-contact view can be reconsidered after the season, as a picture only; it would need the `mujoco`
download and contact tuning.

## How we work

- Phases run in fresh sessions; each ends committed on `lean` with `pytest` green and a short entry in
  `decisions.md` (no results files).
- Onshape: by the page only (`docs/playbook.md`, "One round"); library versions only at milestones (C0.4 at
  phase 1, then kickoff, then the start of detail); concept and robot documents pin those.
