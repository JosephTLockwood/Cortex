# Brief: <concept letter and name>

Copy to `games/<id>/briefs/<concept>.md` before drawing anything. Fill it from the pitch, the game pack
(`uv run python -m cortex.concept brief --game <id>`) and the team's folder (`teams/<number>/`: rules and parts), then
ask the open questions in chat.
**Nothing is built until the user has answered or said "take the defaults".** A question that comes up during the
build goes back here as a new numbered question and is asked; it is never a silent guess.

## Pitch

<the user's words, unchanged>

## What I understood

- **Robot type**: shooter / elevator / arm / elevator + arm / other; the example it starts from (`docs/kickoff.md`).
- **Every piece, picked up**: where (floor, station, ...), from which side, through which mechanism.
- **Every piece, scored**: which target marker, from where the robot stands, how (shot, placed, dropped).
- **Each piece, hard or soft**: picks the roller (hard: compliant wheels on a hex shaft; soft: firm smooth roller).
  Squeeze and softness are numbers to prototype, never a check.
- **Positions**: start, each pickup, each scoring place (the names the drawing will use).
- **Frame and drive**: perimeter, swerve modules (from the team's folder unless the pitch says otherwise).
- **Motors**: which and where; only those the team allows.
- **Build style**: tube and kits, or our own plates and printed parts.
- **Limits that bite**: start height, how far it may reach out, pieces held (the game's rules).

## Open questions

Numbered; each says the default it would take and why. Ask about anything the pitch leaves out, where two
readings would give different robots, or where the default goes against a team rule.

1. <question>. Default: <answer> (<why>).

## Decisions

One row for each choice that would give a different robot. How to decide: `docs/choosing.md`. Two or three options
each, from the game and the students, at least one unlike the others. **No other team's robot in here** unless the
user asked for one after the ideas were drawn. A new idea counts the same as a familiar one.

| Decision | Our options | Riskiest part of each | Picked | Why | What would change it |
|---|---|---|---|---|---|
| <how the piece gets over the bumper> | <...; ...> | <...; ...> | <...> | <...> | <...> |

## Goals

What the robot must do. Each goal is something the drawing can show, and the report says for each one whether it is
met. Set them from the pitch and the game: its rules, what each score is worth, how far apart things are, how many
pieces it lets you hold. A drawing where nothing collides can still miss every goal: check each one. Times and
weights need measured pieces and real parts, so don't guess them here.

- score: <targets, by the names `brief --game <id>` lists>
- pickup: <pickups, by those names>
- holds: <pieces held at once>
- height: <the lowest roof it must drive under during a match, in; leave out if the game has none>

## Answers

<the user's answers, numbered to match; "defaults" when the user takes them all>
