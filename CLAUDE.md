# Cortex

How Hemlock Gray Matter (FRC 5712) designs robots with Claude: a moving 2D sketch first, then the whole robot in 3D with the makers' own
parts, both as Claude artifacts. People read `README.md`; this file is for you. The lead is not a CAD person: plain words in pages and
messages, and one clear recommendation.

**Code and work are two folders.** This folder (the plugin, or a checkout) holds the docs and tools. The person's work folder (the open
one, with `cortex.local.toml`) holds settings, `games/` and `robots/`; `cortex/paths.py` finds it. Run tools there as `./cx python -m ...`
(the startup hook writes `./cx`).

**First, read `cortex.local.toml`** (personal, git-ignored): `[team] number` picks the team pack `teams/<number>/`. Missing: do
`skills/setup/SKILL.md` first, then what was asked.

## The way it goes

1. **Game**: rules, pieces and field, each rule with its page (`/cortex:kickoff`).
2. **Ideas**: the students', and two or three good robots that solved the same problem (rulebook, section 11). Designing for a past
   game: never from robots of that year, in any file here or online.
3. **2D sketches** of 3 to 5 ideas; the user picks one or two (`/cortex:sketch`).
4. **Prototype** what is uncertain; measured numbers go back into the sketch.
5. **Full 3D**, one mechanism at a time (`/cortex:build`).
6. **Checks** (`/cortex:check`), then 7. **rounds** of corrections.
8. **Release**: a mentor signs, then cut, build and measure the real robot (`/cortex:release`).

**Stop for the user's yes after 3 and before 8.**

## Rules that always hold

- **Ask, don't guess.** Ask the brief's open questions before drawing, each with the default you'd take.
- **Label the numbers that matter** with one word: measured, datasheet, rule, calculated or guess. Weights are the makers' or weighed.
- **Reis's rules in `reis/` are the base**, and `docs/rules.md` is the short list of what we change. Add to it only for a reason.
- Geometry says whether it fits, sums whether a motor and a part can take it, a prototype what the game piece does.
- **Downloads need the user's OK**: name, source and size first. Makers' CAD never goes into git. Never ask for or type a password.
- Never call a design safe or ready to cut. Never report a check as passed that wasn't run.
- Inches and pounds in reports. Don't edit a design another session is using.

## Where to look

`docs/tools.md` every tool and when to use it; `docs/kickoff.md` the first week; `docs/build_guide/` what strong
teams measured, for when the rulebook has no answer; `docs/decisions.md` what the team decided; `docs/plan.md` what is next; `reis/` the drawing tools we use.

Changing Cortex itself: `uv run --extra concept pytest -q` and `uv run ruff check .` have to pass. Mentors get the `release` branch.
