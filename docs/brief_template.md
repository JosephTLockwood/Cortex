# Brief: <concept letter and name>

Copy to `games/<id>/briefs/<concept>.md` before writing any concept or detail file. Fill it from the pitch, the
game pack (`brief --game <id>`) and the team pack (`teams/<number>/`: standards, inventory, examples, mode), then
ask the open questions in chat.
**Nothing is built until the user has answered or said "take the defaults".** A question that comes up during the
build goes back here as a new numbered question and is asked; it is never a silent guess.

## Pitch

<the user's words, unchanged>

## What I understood

- **Robot type**: shooter / elevator / arm / elevator + arm / other; the example it starts from (`docs/kickoff.md`).
- **Every piece, picked up**: where (floor, station, ...), from which side, through which mechanism.
- **Every piece, scored**: which target marker, from where (stand position), how (shot, placed, dropped).
- **Each piece, hard or soft**: picks the roller (hard: compliant wheels on hex; soft: firm smooth roller). Squeeze
  and durometer are numbers to prototype, never a check.
- **Positions**: start, each pickup, each scoring place (the names the drawing will use).
- **Frame and drive**: perimeter, modules (from the settings unless the pitch says otherwise).
- **Motors**: which and where; only those the settings allow.
- **Build style**: COTS (tube and kits) or custom (plates and printed parts).
- **Limits that bite**: start height, extension, pieces held (the pack's rules).

## Open questions

Numbered; each says the default it would take and why. Ask about anything the pitch leaves out, where two
readings would give different robots, or where the default goes against a team rule.

1. <question>. Default: <answer> (<why>).

## Decisions

One row for each choice that would give a different robot. How to decide: `docs/choosing.md`. Two or three options each, from the
game and the students, at least one unlike the others. **No other team's robot in here** unless the user asked for one after the
ideas were drawn. A new idea counts the same as a familiar one.

| Decision | Our options | Riskiest part of each | Picked | Why | What would change it |
|---|---|---|---|---|---|
| <how the piece gets over the bumper> | <...; ...> | <...; ...> | <...> | <...> | <...> |

## Goals

What the concept must do: each goal is a position in the drawing, and the report says whether it is met. Targets and
pickups by the names `brief --game <id>` lists (e.g. `reef_l4`, `hub`, `speaker`). Set them from the pitch and the game:
its rules, what each score is worth, how far apart things are, how many pieces it lets you hold. Geometry only: where it scores and picks up, what it holds, how tall it gets; times and weights need
measured pieces and real mechanisms, so kickoff doesn't guess them. A drawing where nothing collides can still miss
every goal: check each one.

- score: <targets, comma separated>
- pickup: <pickups, comma separated (elevator or arm concepts)>
- holds: <pieces held at once (a hopper)>
- height_in: <the lowest roof the robot drives under in a match (a trench), in; leave it out if the game has none: the start height is the rules' and the search already keeps the stow under it>
- exit_speed_ft_s: <a shooter's fastest planned exit speed, ft/s (left out: the high end of the pack's exit_speed_max)>

## Answers

<the user's answers, numbered to match; "defaults" when the user takes them all>
