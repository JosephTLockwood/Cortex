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

## Answers

<the user's answers, numbered to match; "defaults" when the user takes them all>
