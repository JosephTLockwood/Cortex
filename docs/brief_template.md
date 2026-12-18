# Brief: <concept letter and name>

Copy to `games/<id>/briefs/<concept>.md` before writing any concept or detail file. Fill it from the pitch, the
game pack (`brief --game <id>`) and the team pack (`teams/<number>/`: standards, inventory, examples, mode), then
ask the open questions in chat.
**Nothing is built until the user has answered or said "take the defaults".** A question that comes up during the
build goes back here as a new numbered question and is asked; it is never a silent guess.

## Pitch

<the user's words, unchanged>

## What I understood

- **Robot type**: shooter / elevator / arm / elevator + arm / other; blocks used (`cxConceptBuild`,
  `cxRigConceptBuild`, a rough custom block).
- **Every piece, picked up**: where (floor, station, ...), from which side, through which mechanism.
- **Every piece, scored**: which target marker, from where (stand position), how (shot, placed, dropped).
- **Each piece, hard or soft**: picks the roller (hard: compliant wheels on hex; soft: firm smooth roller). Squeeze
  and durometer are numbers to prototype, never a check.
- **Poses**: stow, each pickup, each place (names the concept will use).
- **Frame and drive**: perimeter, modules (from the settings unless the pitch says otherwise).
- **Motors**: which and where; only those the settings allow.
- **Build style**: COTS (tube and kits) or custom (plates and printed parts).
- **Limits that bite**: start height, extension, pieces held (the pack's rules).

## Open questions

Check each default against the library before asking (`cxRigDefaults()`, `cxConceptDefaults()`, the key table in
`docs/kickoff.md`: its words, like what `stages` counts, and its ranges). Pose names matter: `capability` reads them.

Numbered; each says the default it would take and why. Ask about anything the pitch leaves out, where two
readings would give different robots, or where the default goes against a team rule.

1. <question>. Default: <answer> (<why>).

## Goals

What the concept must do, checked by `verdict` once it is built (`./cx python -m cortex.concept verdict --game <id>
--brief <this file>`): one line a goal, a line left out is not checked. Targets and pickups are the capability
table's column labels (`brief --game <id>`; e.g. `reef_l4`, `hub`, `speaker`). Set them from the pitch and the game,
and from the best robots of a past game like it where they say more (how many pieces strong teams held, how tall
they stayed). Geometry only: where it scores and picks up, what it holds, how tall it gets; times and weights need
measured pieces and real mechanisms, so kickoff doesn't guess them. A build with no warnings can still miss every
goal: the verdict is where that shows.

- score: <targets, comma separated>
- pickup: <pickups, comma separated (elevator or arm concepts)>
- holds: <pieces held at once (a hopper)>
- height_in: <the lowest roof the robot drives under in a match (a trench), in; leave it out if the game has none: the start height is the rules' and the search already keeps the stow under it>
- exit_speed_ft_s: <a shooter's fastest planned exit speed, ft/s (left out: the high end of the pack's exit_speed_max)>

## Answers

<the user's answers, numbered to match; "defaults" when the user takes them all>
