# Mechanism checklist (run once, at the end)

Run this once a mechanism is built, before calling it done. Don't run it while building: the
`CX` lines are the check during the build. Copy the list into the mechanism's notes (or the
commit message), tick each line, and write down any line that is left open and why.

It comes from what the intake missed (2026-12-05): roller spacers sized but never placed,
FRCShaper steps that never ran, a motor 30 deg off its bolts, a roller length nobody chose.

## 1. Intent: is it what we meant?

- [ ] The requirements are written at the top of the `.fs` file: what it does, size (e.g. roller
      width), where it sits (centred? how far out?), ground clearance, motor (X44/X60), ratio.
- [ ] Each requirement is checked against the model, with the number: e.g. "roller 12.75 in,
      wanted >= 12", "centred within 0.05 in".
- [ ] Top and front views were looked at by a person against those requirements.

## 2. Completeness: is everything there?

- [ ] **Every shaft is full**: bearing to bearing, the parts placed (spacers, pulleys, gears,
      hubs, tube) plus the end play add up to the span. Nothing that was only sized.
- [ ] **Every number the code sized has a part**: each gap given to `fillGap` has spacers placed,
      not just a stock length printed on a `CX` line.
- [ ] **Every hole has its part**: fastener, bearing, shaft or a reason (`cxFasteners` summary
      PASS, one fastener per hole).
- [ ] **Every motor** is placed with `cxMotor` (`OK`, bolts on holes) and its plate is cut for
      both X44 and X60 unless there's a reason not to.
- [ ] **Belts and chains** are in, with the centre distance from `cortex/calc`.
- [ ] **Part numbers**: the Parts list has a part number and vendor for every bought part. List
      the "TBD"s.

## 3. Assembly: does it go together?

- [ ] The assembly's parts match the Part Studio's Parts list: nothing missing, no FRCShaper
      duplicates of parts our code placed.
- [ ] Every FRCShaper step that was planned ran. A step that didn't is listed as open.
- [ ] Motors are mated to our named connector ("MC ... face"), not one FRCShaper picked, so the
      code's turn carries through.
- [ ] No mate errors; `shift+L` has no problems.
- [ ] Interference: nothing against the frame, swerve modules or other mechanisms. Contacts (heads
      on plates, threads in nuts, spacer ends) are expected; Part Studio checks tell them apart.
- [ ] What moves, moves: drag it through its range.

## 4. Records

- [ ] Each surprise is a case in `featurescript/test_bench.fs` with its expected `CX` line.
- [ ] Each FRCShaper bug is in `docs/capabilities.md` under "FRCShaper" (problems still open).
- [ ] Plates to cut are nested in a "Cut" Part Studio (derived), not in the feature's studio; each has a real
      material and thickness.
- [ ] New library imports are pinned in `docs/pins.md`.
