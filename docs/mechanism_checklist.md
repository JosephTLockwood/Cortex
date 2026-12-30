# Mechanism checklist (run once, at the end)

Run this once a real mechanism is built, before calling it done and before anything is cut. While building, the
`real_check` command is the check. Copy the list into the mechanism's notes (or the commit message), tick each line,
and write down any line left open and why.

It comes from things that were missed before: spacers sized but never placed, a step that never ran, a motor 30
degrees off its bolts, a roller length nobody chose.

```
uv run python -m cortex.concept.real_check <mechanism> FILE.sc --full
```

`real_check` works on mechanisms made with the kit (the code that draws plates and joints). For any other design, do
the lines below by looking and measuring.

## 1. Intent: is it what we meant?

- [ ] The requirements are written down (the brief): what it does, size (such as roller width), where it sits, ground
      clearance, motors (X44 / X60), ratio.
- [ ] Each requirement is checked against the model, with the number: "roller 12.75 in, wanted at least 12".
- [ ] A person looked at pictures from the top and the front against those requirements.
- [ ] Every line marked "now" in the rough check (`games/<id>/briefs/<name>_check.md`) is fixed.

## 2. Completeness: is everything there?

- [ ] `real_check --full` passes; it also asks SolidCraft whether every part is a sound solid. Fix the design, never the check.
- [ ] **Every shaft is full**: bearing to bearing, the spacers, pulleys, gears and tube add up to the span.
      Look at `shafts.html`, the picture of them: nothing red.
- [ ] **Every hole has its part**: bolt, shaft, bearing, or a written reason.
- [ ] **Every motor** is placed, its face bolts land on its holes, and you know whether the plate fits X44 and X60.
- [ ] **Belts and chains** are in, at the right centre distance.
- [ ] **Loads**: each part that carries force is in the load list, at least twice as strong as needed. A person
      decides every line that says LOOK.
- [ ] **Pockets**: a person looked over every plate with windows cut in it. No tool here knows its loads.
- [ ] **Wires**: each motor that moves has room for its wire through the whole motion.
- [ ] **Parts list** (`parts.csv`): a part number and vendor for every bought part. List what is missing.

## 3. Motion: does it go together and move?

- [ ] Checked all the way through its motion, not only at the ends.
- [ ] Nothing hits the frame, swerve modules, bumpers or other mechanisms.
- [ ] Changing a size in SolidCraft moves the parts with it (then run `make` again for lengths).

## 4. Records

- [ ] The laser files open, and each plate's material and thickness are written down.
- [ ] What must be prototyped is listed, with the hole positions that let you try other squeezes.
- [ ] Measured numbers are written where the guess was.
- [ ] A surprise (something the check missed) is written down and reported, so the check can learn it.
- [ ] A mentor has looked at it before metal is cut.
