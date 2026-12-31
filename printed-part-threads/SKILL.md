---
name: "printed-part-threads"
description: "Use whenever a 3D printed part needs a screw to hold in it: tri-lobe holes, tee nuts, heat-set inserts, modeled threads or embedded nylocks. Load before modeling or changing any such hole."
---

# Threads in 3D printed parts

Every screw that holds in a printed part uses one of the five hole types below, at the sizes below. Don't use a plain tap-drill hole, a tool's built-in tapped hole or thread at nominal size, or a size from memory.

The first four types copy a custom Onshape feature, "3DP Threaded Holes", as written up on 2026-12-22. Lines marked *(unconfirmed)* are Claude's suggestions, not a tested rule: follow them, but say so when one shapes the part.

## 1. Pick the type

| Type | What it is | Use it for |
|---|---|---|
| Tri-lobe | Three-lobed hole; the screw forms its own thread | Low torque: a circuit board, a power strip, a light component |
| Tee nut | Pocket shaped like the real nut, plus bolt clearance | The strongest choice: bearing mounts, main joints, anything removed often |
| Embedded nylock | Hex pocket plus a clearance hole | Bearing mounts and other loaded joints, and where vibration matters |
| Heat-set insert | Drilled hole with its top half tapered | Blind holes with no access from the back *(unconfirmed)* |
| Modeled thread | Real helical thread with clearance | 1/4-20, M6 and larger *(unconfirmed)* |

- FRC robot parts use #10-32 screws by default. Other builds use M5 and M4, with M5 at the main joints. The Onshape feature opens on M3 or M6, so always set the size.
- Don't model #10-32 or M5 threads: after clearance the crests are only about 0.025 mm wide, too thin to print. Use another type.
- Tell the user which type, size and fit went at each location, and why, in one line.

## 2. Offsets

Total offset per side = base for that size + any extra the user asks for. Make the extra a parameter, so a tight or loose print is fixed with one number.

| Type | Base per side | Status |
|---|---|---|
| Tri-lobe | 0 | Starting value |
| Tee nut, Heat set fit | 0 | The feature's default. Real #6, #8, M3 and M4 nuts did **not** fit prints at 0 |
| Tee nut, Loose fit | 0.254 mm (0.01 in) | Use for #6, #8, M3 and M4 |
| Heat-set insert | 0 | McMaster's drill size |
| Modeled thread | 0.15 mm | A guess until test prints say otherwise |
| Nylock pocket | 0.254 mm *(unconfirmed)* | Borrowed from the Loose fit |

For a size and material that hasn't been printed before, offer a small coupon with the hole at two or three offsets. When they report what fit, propose a change to this table.

## 3. Placement

- Local frame at each hole: +Z points out of the material, and the cut goes toward -Z.
- Start cuts 0.5 mm above the surface (one pitch for a thread) so no thin skin is left. Run through cuts well past the far side.
- **Pull direction** *(unconfirmed)*: put a tee nut or an open nylock pocket on the face opposite the screw head, so tightening pulls it into the plastic, not out.
- **Nut access:** the nut loads from an outside face where it can be seen, through a pocket open to that face, and a printed cap covers the hole. Never make someone slide a nut in from inside, out of sight.
- **Several positions:** where a bolt can sit in more than one place, each place gets its own nut pocket, not one shared slot.
- **Pivots:** a main pivot gets a tee nut, so its bolt is tightened from one side. A tee nut doesn't lock itself, so add threadlocker that is safe for the plastic, or another lock *(unconfirmed)*.
- **Draw the hardware:** inserts, nuts and screws are in the model, at real size, not only their holes.
- Names: type then size, as in `Tri-lobe #10`, `Tee nut M6 loose`, `Insert M3 x 6.4 mm`, `Modeled M8 (x4)`.

Defaults: tri-lobe and modeled thread go through, or 10 mm if blind. Tee nut has its bolt hole on and no extra recess. Inserts are always blind. Modeled thread has a lead-in chamfer.

## 4. Sizes and geometry

### Tri-lobe

The overlap of four discs, cut straight in. With minor and clearance diameters from the table, offset `o`, and `c = minor / 2`:
- three discs of radius `minor + o`, centered `c` from the axis at -90, 30 and 150 degrees
- one disc of radius `clearance / 2 + o`, centered on the axis

The three narrow spots then sit at radius `minor / 2 + o`.

| Size | Minor | Clearance |
|---|---|---|
| #4 | 0.0939 in | 0.1285 in |
| #6 | 0.1140 in | 0.1495 in |
| #8 | 0.1390 in | 0.1770 in |
| #10 | 0.1560 in | 0.2010 in |
| 1/4 | 0.2070 in | 0.2660 in |
| M3 | 2.599 mm | 3.4 mm |
| M4 | 3.422 mm | 4.5 mm |
| M5 | 4.334 mm | 5.5 mm |
| M6 | 5.153 mm | 6.6 mm |

The #10 row is for #10-24. It also takes #10-32, a little tighter: if that drives too hard, add 0.1 mm per side *(unconfirmed)*.

### Heat-set insert (McMaster tapered brass)

With `r = drill / 2 + o` and installed length `L`: radius `r` for a depth of `L + 0.03 in`, and the top `L / 2` tapered 4 degrees per side, so it opens to `r + (L / 2) * tan(4 deg)` at the surface.

| Insert | Short: part, L, drill | Long: part, L, drill |
|---|---|---|
| #4-40 | 93365A120, 0.135 in, 0.152 in | 93365A122, 0.219 in, 0.1406 in |
| #6-32 | 93365A130, 0.150 in, 0.199 in | 93365A132, 0.250 in, 0.185 in |
| #8-32 | 93365A140, 0.185 in, 0.221 in | 93365A142, 0.312 in, 0.2055 in |
| #10-24 | 93365A150, 0.225 in, 0.266 in | 93365A152, 0.375 in, 0.246 in |
| #10-32 | 93365A154, 0.225 in, 0.266 in | 93365A156, 0.375 in, 0.246 in |
| 1/4-20 | 93365A160, 0.300 in, 0.348 in | 93365A162, 0.500 in, 0.316 in |
| M2.5 | 94180A321, 3.4 mm, 0.152 in | 94180A323, 5.6 mm, 0.1406 in |
| M3 | 94180A331, 3.8 mm, 0.199 in | 94180A333, 6.4 mm, 0.185 in |
| M4 | 94180A351, 4.7 mm, 0.221 in | 94180A353, 7.9 mm, 0.199 in |
| M5 | 94180A361, 6.7 mm, 0.302 in | 94180A363, 11.1 mm, 0.277 in |
| M6 | 94180A371, 7.6 mm, 0.348 in | 94180A373, 12.7 mm, 0.316 in |

The longer insert uses the smaller drill. Never swap them.

### Tee nut

Depths are measured into the part from the surface, plus any extra recess. All in mm, each grown by `o` except the bolt hole:
- **Flange:** radius `flangeR + o`, down to `flangeT + o`.
- **Barrel:** radius `barrelR + o`, down to `length + o`.
- **Bolt hole:** diameter `bolt`, through the part.
- **Four prongs**, 90 degrees apart. Each is a flat blade in a radial plane, with a straight inner edge at `uIn - o` and an outer arc of radius `arcR + o` centered at distance `uc` and depth `vc`. Its thickness runs from `-o` to `flangeT + o` on the counterclockwise side of the radial line, seen from above.

| Size (McMaster) | flangeR | flangeT | barrelR | length | uIn | uc | vc | arcR | bolt |
|---|---|---|---|---|---|---|---|---|---|
| #6 (90975A102) | 6.350 | 0.787 | 2.159 | 7.137 | 4.967 | 1.960 | 0.790 | 4.395 | 3.797 |
| #8 (90975A103) | 7.541 | 0.991 | 2.654 | 7.341 | 5.667 | 2.310 | 0.990 | 5.234 | 4.496 |
| #10 (90975A306, A109) | 8.930 | 1.016 | 3.086 | 8.954 | 6.681 | -0.080 | 1.016 | 9.005 | 5.105 |
| 1/4 (90975A307) | 9.525 | 1.270 | 3.874 | 9.208 | 6.326 | -0.050 | 1.270 | 9.575 | 6.756 |
| M3 (DIN 6930) | 6.500 | 1.000 | 2.200 | 5.000 | 5.000 | -0.574 | 0.043 | 7.135 | 3.400 |
| M4 (98965A110) | 7.500 | 0.800 | 2.750 | 6.000 | 6.306 | 2.340 | 0.800 | 5.156 | 4.500 |
| M5 (98965A210) | 8.500 | 1.000 | 3.150 | 8.000 | 7.298 | 3.090 | 1.000 | 5.409 | 5.500 |
| M6 (98965A310) | 9.589 | 1.300 | 3.650 | 10.300 | 6.448 | 2.650 | 1.300 | 6.849 | 6.600 |

### Modeled thread

Right-handed, 60 degrees. With major diameter `D`, pitch `P` and offset `c`: bore radius `(D - 1.0825 P) / 2 + c`, groove root radius `D / 2 + c`, and both flanks moved `c` into the plastic. For a through thread, length = part thickness + one pitch.

| Thread | Most extra offset before the crests vanish |
|---|---|
| #10-24 | 0.07 mm |
| #10-32, M5 x 0.8 | 0.01 mm: don't model these |
| 1/4-20 | 0.12 mm |
| 5/16-18 | 0.15 mm |
| 3/8-16 | 0.18 mm |
| 1/2-13 | 0.26 mm |
| M6 x 1 | 0.06 mm |
| M8 x 1.25 | 0.11 mm |
| M10 x 1.5 | 0.17 mm |

Past that limit, stop and tell the user.

### Embedded nylock

| Nut | Across flats | Height |
|---|---|---|
| #10 | 3/8 in | 15/64 in |
| 1/4-20 | 7/16 in | 5/16 in |
| M3 | 5.5 mm | 4 mm |
| M4 | 7 mm | 5 mm |
| M5 | 8 mm | 5 mm |
| M6 | 10 mm | 6 mm |

These are standard full-height nuts. Thin and flange nuts differ, so check the real one, and any size not listed.

1. Hex pocket: across flats + 2 x offset, and height + offset deep. Clearance hole for the screw through the rest: #10 is 0.201 in; for others use the tri-lobe clearance column.
2. The nylon side faces away from where the screw enters, so the screw meets metal threads first. The screw must come out past the nylon.
3. *Open pocket* (default): the nut drops in from the far face. *Buried pocket*: only if the user wants it. Give the layer height to pause at, and make the pocket tall enough that the nozzle clears the nut.

## 5. Building them in 3D Builds (Partdown)

Built and measured on 2026-12-22: every size came out within 0.01 mm of the tables. Nothing has been printed from these files yet. Save the cutter files a design needs beside its parts, then cut with them. In any other CAD tool, use section 4.

**Tri-lobe**, `spots` being points on the face:

```
let minor = 0.1560 inch
let free = 0.2010 inch
let extra = 0
let lobe_c = minor / 2
let lobe_r = minor + extra
sketch lobe_plan on block.top {
  lobe = circle(r: lobe_r, center: [0, -lobe_c]) & circle(r: lobe_r, center: [lobe_c * cos(30 deg), lobe_c / 2]) & circle(r: lobe_r, center: [-lobe_c * cos(30 deg), lobe_c / 2]) & circle(r: free / 2 + extra)
  holes = repeat(lobe, at: spots)
}
tri_lobes = cut(lobe_plan)
```

Add `depth:` to the cut for a blind hole.

**Heat-set insert:**

```
let ins_d = 0.246 inch
let ins_len = 0.375 inch
insert_drill = hole(block.top, at: spots, d: ins_d, depth: ins_len + 0.03 inch)
insert_taper = hole(block.top, at: spots, d: ins_d, depth: ins_len / 2, draft: 4 deg)
```

**Nylock, open pocket:**

```
sketch nylock_plan on block.bottom { hexes = repeat(ngon(6, across: 0.375 inch + 2 * 0.254), at: spots) }
nylock_pocket = cut(nylock_plan, depth: 15/64 inch + 0.254)
nylock_screw = hole(block.bottom, at: spots, d: 0.201 inch)
```

**Tee nut and modeled thread** use a cutter file. Name the size and fit in the `use` line, and set `origin:` from the table for a hole at `[x, y, z]` on that face:

```
use nut = part("tee_nut_cutter.part", size: 2, clear: 0.254, reach: 40)
use screw = part("thread_cutter.part", size: 2, len: 11.27)
tee_nut = cut(import: nut, origin: place(origin: [-x, y, z], z: [0, 0, -1], x: [1, 0, 0]))
more_tee_nuts = repeat(tee_nut, at: [[x, y, z], [x + 30, y, z]])
```

| Face | `origin: place(...)` |
|---|---|
| top | `origin: [-x, -y, -z], z: [0, 0, 1], x: [1, 0, 0]` |
| bottom | `origin: [-x, y, z], z: [0, 0, -1], x: [1, 0, 0]` |
| front | `origin: [-x, -z, y], z: [0, 1, 0], x: [1, 0, 0]` |
| back | `origin: [-x, z, -y], z: [0, -1, 0], x: [1, 0, 0]` |
| right | `origin: [-y, -z, -x], z: [0, 1, 0], x: [0, 0, 1]` |
| left | `origin: [-y, z, x], z: [0, -1, 0], x: [0, 0, -1]` |

In `repeat`, the first point is the original's own. Modeled threads take a few seconds each time, so add them last.

`tee_nut_cutter.part`:

```
partdown 2
part "Tee nut cutter" {
  material "PLA"
  param size: count = 2 in 0..7 "0 #6, 1 #8, 2 #10, 3 1/4, 4 M3, 5 M4, 6 M5, 7 M6"
  param clear: length = 0.254 in 0..1 "Clearance per side"
  param recess: length = 0 in 0..20 "Extra recess"
  param reach: length = 60 in 1..300 "Bolt hole depth from the surface"
  let flange_r = [6.350, 7.541, 8.930, 9.525, 6.500, 7.500, 8.500, 9.589][size] + clear
  let t = [0.787, 0.991, 1.016, 1.270, 1.000, 0.800, 1.000, 1.300][size]
  let barrel_r = [2.159, 2.654, 3.086, 3.874, 2.200, 2.750, 3.150, 3.650][size] + clear
  let len = [7.137, 7.341, 8.954, 9.208, 5.000, 6.000, 8.000, 10.300][size]
  let u_in = [4.967, 5.667, 6.681, 6.326, 5.000, 6.306, 7.298, 6.448][size] - clear
  let uc = [1.960, 2.310, -0.080, -0.050, -0.574, 2.340, 3.090, 2.650][size]
  let vc = [0.790, 0.990, 1.016, 1.270, 0.043, 0.800, 1.000, 1.300][size] + recess
  let arc_r = [4.395, 5.234, 9.005, 9.575, 7.135, 5.156, 5.409, 6.849][size] + clear
  let bolt_d = [3.797, 4.496, 5.105, 6.756, 3.400, 4.500, 5.500, 6.600][size]
  let v_top = recess + t / 2
  let v_tip = vc + sqrt(arc_r * arc_r - (u_in - uc) * (u_in - uc))
  let u_rim = uc + sqrt(arc_r * arc_r - (v_top - vc) * (v_top - vc))

  // Flange pocket, started 0.5 above the surface so the cut leaves no skin.
  sketch flange_plan on xy(0.5) { disc = circle(r: flange_r) }
  flange = extrude(flange_plan, 0.5 + recess + t + clear, down: true)
  // Threaded barrel of the nut.
  sketch barrel_plan on xy { disc = circle(r: barrel_r) }
  barrel = extrude(barrel_plan, recess + len + clear, down: true)
  // Bolt clearance, with no added offset.
  sketch bolt_plan on xy { disc = circle(d: bolt_d) }
  bolt = extrude(bolt_plan, reach, down: true)
  // Four prongs, each on the counterclockwise side of its radial line.
  sketch prong_plan on xz(clear) { blade = path([u_in, -v_top], line([u_in, -v_tip]), arc([u_rim, -v_top], center: [uc, -vc], way: ccw)) }
  prong = extrude(prong_plan, t + 2 * clear, down: true)
  prongs = spin(prong, count: 4, about: z)
}
```

`thread_cutter.part`:

```
partdown 2
part "Thread cutter" {
  material "PLA"
  param size: count = 2 in 0..9 "0 #10-24, 1 #10-32, 2 1/4-20, 3 5/16-18, 4 3/8-16, 5 1/2-13, 6 M5, 7 M6, 8 M8, 9 M10"
  param extra: length = 0 in -0.15..0.3 "Extra offset per side"
  param len: length = 12 in 2..200 "Thread length"
  let d = [4.826, 4.826, 6.35, 7.9375, 9.525, 12.7, 5, 6, 8, 10][size]
  let p = [1.0583333333333331, 0.79375, 1.27, 1.411111111111111, 1.5875, 1.9538461538461538, 0.8, 1, 1.25, 1.5][size]
  let c = 0.15 + extra
  let d1 = d - 1.0825318 * p
  let r_minor = d1 / 2 + c
  let r_major = d / 2 + c
  let crest = p / 4 - 2 * c * tan(30 deg)
  let e = min(0.05, crest / 3)
  let u_in = r_minor - e
  let v_in = 3 * p / 8 + c / cos(30 deg) - tan(30 deg) * (u_in - d1 / 2)
  let v_root = 3 * p / 8 + c / cos(30 deg) - tan(30 deg) * (r_major - d1 / 2)
  let r_top = r_major + 0.25

  // Bore at the printed minor diameter, one pitch above the surface.
  sketch bore_plan on xy(p) { disc = circle(r: r_minor) }
  bore = extrude(bore_plan, len + p, down: true)
  // 90 degree lead-in.
  sketch cone_plan on xz { half = polygon([[0, 0.5], [r_top + 0.5, 0.5], [r_top, 0], [r_minor - e, r_minor - e - r_top], [0, r_minor - e - r_top]]) }
  lead_in = revolve(cone_plan, axis: y)
  // Right-handed 60 degree groove, wound up from the bottom.
  sketch groove_plan on xz { tooth = polygon([[u_in, -len - v_in], [r_major, -len - v_root], [r_major, -len + v_root], [u_in, -len + v_in]]) }
  groove = sweep(groove_plan, along: helix(pitch: p, turns: (len + p) / p))
}
```

## 6. Checks

- Solid plastic all around the pocket, clear of edges, other holes and lightening pockets.
- Thick plastic below and around any bearing the screws hold, so the bearing can't break through. Raise the bearing to make room if needed.
- Part thick enough: tee nut `length`, insert `L + 0.03 in`, or nut height, plus at least 2 mm of plastic beyond it *(unconfirmed)*.
- A straight path for the driver, for the nut to go in, and for the soldering iron on heat-set parts.
- Rerun the load tests after adding a tee nut, because its pocket weakens the part. Seat it as far from the loaded face as the part allows.
- The screw load doesn't pull the layers apart, if another print orientation avoids it *(unconfirmed)*.
- Say the fit is as designed and not yet printed, unless the user has said it fits.