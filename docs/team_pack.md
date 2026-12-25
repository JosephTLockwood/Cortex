# Team packs

A **team pack** is a folder, `teams/<number>/`, with what a team shares: its robot facts, its design rules and the
parts it likes. Claude reads it before designing, so it guesses less and designs the way the team builds. Packs are
kept in git, so teams can share and copy them. What is personal (which team you are on) is in your
`cortex.local.toml`.

## Make one

1. Copy `teams/5712/` to `teams/<your number>/` and set `[team] number` in your `cortex.local.toml` to it.
2. **`team.toml`**:
   - `[team]`: number, name and `part_prefix` (the start of your own part numbers);
   - `[robot]`: motors, controller, frame size, swerve modules, rails, and how you make parts;
   - `[design] mode`: `custom` (our own plates and printed parts) or `cots` (tube and bought mechanisms only; not
     built yet).
3. **`standards.md`**: your rules, each with its reason, so Claude can judge a case it doesn't cover. Start from
   5712's and change what differs: fasteners, bearings and shafts, materials, how you make parts, CAD habits.
4. **`inventory.yaml`**: preferred parts by role (`bearings`, `standoffs`, `belts`, `pulleys`, `wheels`, `tube`...),
   each `{part: <vendor part number>, what: <description>}`, with `lengths`, `note` and `on_hand: true/false` where
   they help. List only what you want a design to reach for first; Claude says when it has to go outside the list.
5. Check it: `uv run pytest tests/test_config.py` (every pack has its files, no discontinued part).

## How Claude uses it

- The brief ([brief_template.md](brief_template.md)) restates your mode, motors and frame, and asks before going
  against a rule.
- Parts come from `inventory.yaml` first; gaps are sized to its stock lengths.
- Your own part numbers start with `part_prefix`.
