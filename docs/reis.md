# Reis Simpson's design tools

`reis/` is the `skills` folder of [claude-frc-design-tools](https://github.com/Reissimpson/claude-frc-design-tools), MIT licence
([LICENSE](../reis/LICENSE)). His work, not ours. It sits apart from `skills/` so that ours load by themselves and his are read when ours
say so. His rules are the base of how we design; our few changes are in [rules.md](rules.md).

**What we changed in his files**: `robot-sketch/page/model.js` knows `robot.rr`, how far the rear rail is raised, so a piece can come in
under it. `robot-wiring/wires.py` skips wires that are
nowhere near each other before it measures exactly (`boxes`, `apart`, `touching`): the same answers, about 2 to 27 times faster, depending on the wires. `start-frc-robot` stays there unused: our `/cortex:sketch` and `/cortex:build` do that job.

## Getting his updates

`uv run python -m cortex.reis` says whether he has something new. To take it:

1. A work branch: `git switch -c reis-update`
2. `uv run python -m cortex.reis update`. Git merges his changes and keeps ours. If both changed the same lines, it stops and names the file.
3. Read what changed in his scripts before running them, then run our tests.
4. Merge into `main`, try it, and only then `release`. Mentors get it with their next plugin update.

Keep it that way: put our own rules and tools outside `reis/`, and change a file of his only when there is no other way. Write each such
change down here. If it would help everyone, offer it to him.
