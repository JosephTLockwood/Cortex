# The `CX joint` / `CX link` / `CX sweep` format

Fixed 2026-12-07. Read by `cortex/concept/cx.py` and printed by `featurescript/archetypes/archetypes.fs`.

Enough to rebuild the kinematic chain and sweep between poses without the CAD. Robot frame (origin on the carpet
under the frame centre, +x forward, +y left, +z up), inches and degrees. **Home** is every joint at value 0.

```
CX poses list:stow,intake,l2,l3,l4 shown:l4
CX limits height_max_in:<in> extension_max_in:<in> start_height_max_in:<in> bumper_gap_in:<in>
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
- **Mate connectors** (library L1.4): the rig makes a pair at every joint, at the shown pose, named "<joint> parent"
  (on a part of the link it rides) and "<joint> child" (on a part it moves), origin on the axis, z along it. One
  line each, `CX mate joint:<arch>.<joint> kind:<kind> parent:named|made|none child:named|made|none pose:<pose>`
  (`none`: no part rides that side, no connector; the Python reader skips it).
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
  starting height (the `stow` pose); `bumper_gap_in` is the concept's: the least clearance a pose may leave to the
  bumpers (a `check <arm> pose` WARNING under it; 0: only passing through warns).
- **Tips**: an arm's tip at each pose is also printed as `CX exit lane:1 p:<x,y,z m> d:<dx,dy,dz> speed:<m/s>
  setting:<arch>_<pose>` (field frame, the reader in `cortex/concept/cx.py`), so `fly` treats placing as a short
  toss.
- **Release points and held points on any joint** (`d.exits`: `cxExit`; `d.holds`: `cxHoldOn`; pieces plan
  step 1): an exit prints `CX arch exit name:<exit> joint:<joint> lanes:<n> aim:<joint>|none`, its hold
  `CX hold arch:<exit> joint:<joint> at_in dir length_in:0 ends:front speed poses kind:shot|place` (home frame;
  `kind:shot` above 2.5 m/s, ESTIMATED: `verdict` then judges the concept by its arcs), and one `CX exit` line per
  lane and setting, `setting:<exit>_<pose>`, or `<exit>_<pose>@<v>` with the aim joint at `<v>` inside the pose
  (`Rig.setting_values`; no sweeps run between aim values, and they are not yet checked against the limits). A
  `cxHoldOn` hold prints `CX hold arch:<the joint's arch> joint:<joint> ...` with a full `dir`. The reach search
  flies an exit printed under 2.5 m/s no faster than its own speed, and exits of different lane counts apart.
- **The intake and hopper as rig pieces** (`d.intake`: a `cxIntakeSpec` or `cxIntakeKeys(fs, d)`; `d.hopper`: a
  `cxHopperSpec` or `cxHopperKeys(fs, d, entry)`; pieces plan step 2): the intake prints `CX arch intake pose:home
  ...`, its joint `intake.pivot` (revolute about -y, deg above level, values from `values` or `intakeDeg` at the
  `intake` pose and `stowDeg` elsewhere), links `intake.arm_r|arm_l|roller|motor_roller` on it and
  `intake.tower_r|tower_l|motor_pivot` fixed, and a hold at its mouth `CX hold arch:intake joint:intake.pivot ...
  length_in:0 speed:0 poses:<intake poses>`. The hopper prints its template lines and fixed links
  `hopper.floor|wall_r|wall_l|feeder|motor_floor`. Then, as the template prints them: `CX handoff
  intake.handoff_out->hopper.handoff_in ...`, `CX handoff hopper.handoff_out-><meet name> ...` when
  `d.hopper.meet = { name, joint, p, z, pose }` is given (the feeder's top placed there), and `CX check hopper
  holds:<n> preload:<n>` when `d.preload` is.
- **Shooter recipes** (`d.recipes`: `cxHoodShooter` or `cxRollerBox`, each from the template's shooter spec
  `cxShooterKeys(fs, d)`; pieces plan step 3): a recipe is joints, links, rollers, plates and an exit like any other,
  so it prints their usual lines (`CX joint`, `CX link name:custom.<name>_motor...` and `roller.`/`plate.` links,
  `CX plate`, `CX arch exit`, `CX hold ... kind:shot`, `CX exit`), plus one `CX recipe name:<name>
  kind:hood|rollers on_joint:<parent joint> aim:<aim joint> lanes:<n> width_in ...` line (hood: `axle_in
  wheel_d_in hood_range_deg settings entry_in mass_lb`; rollers: `pivot_in roller_d_in reach_in angle_range_deg
  settings mass_lb`) and its `CX motor arch:<name> role:flywheel|rollers ...` line. The hood shooter's hood is a real
  revolute joint `<name>.hood` about the axle (values per pose, `cxHoodValues`: the score hood, stowed at the lowest
  top); the roller box turns on `<name>.pivot`. Its exits are the template's for the same keys, one per hood value:
  `setting:<name>_<pose>@<deg>` where the template prints `setting:hood_<deg>` (aim values, never poses). A turret is
  `cxTurretOn` (a joint about z flagged `aim:"yaw"`) under either: the rig prints the template's `CX arch turret
  axis_in yaw_deg travel_deg joint:<joint> pose:<pose>` at the yaw its exits are printed at, and the lanes turn with
  it. `recipe.entry` (`{ name, joint, p, z }`) goes in `d.hopper.meet` (with a `pose`) or a `d.handoffs`.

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

