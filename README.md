# Cortex

How FRC 5712 designs robots with Claude. You say what a robot should do in a sentence. Claude asks what that leaves open, then draws a 2D
sketch you can drag through its moves. Once you like it, Claude builds the whole robot in 3D from the makers' own parts, on a page where
you can move it and take it apart.

You don't need to be a CAD person, and there is no CAD program to install.

## How designing goes

| Step | You do | You see |
|---|---|---|
| 1. Game | `/cortex:kickoff` with the game; approve any download | Rules, pieces and scoring on one screen, each number with its page in the manual |
| 2. Ideas | Students write them down; paste them in; fix Claude's groups | Numbered ideas in groups, with what good robots of past games did |
| 3. Sketch | `/cortex:sketch` with one sentence; answer its questions, or "take the defaults" | A 2D robot at real size in every position. Drag it, type a size, or draw on it |
| 4. Prototype | Build what touches the game piece, laser-cut wood is fine; tell Claude what you measured | The sketch with real numbers |
| 5. Build | Say yes to a sketch, then `/cortex:build` | The robot in 3D: move it, look inside, click a part |
| 6. Check | `/cortex:check` | What passes, what fails, what nobody checked |
| 7. Rounds | Say what looks wrong | It fixed, everywhere it occurs |
| 8. Release | A mentor signs off, then `/cortex:release` | Cut files, print files, a parts list and build steps |

The team decides after step 3 and before step 8. Claude never decides that something may be cut.

## Set it up (mentors, about 15 minutes, once)

1. A **Claude account** (18 and over; students direct, prototype and design beside a mentor) and the **Claude desktop app**, Windows or Mac.
2. Make a **work folder**, for example `Documents\Cortex work`, and open it in the app's **Code** tab. Your robots live there.
3. Add the plugin. In a session type
   ```
   /plugin marketplace add JosephTLockwood/Cortex
   ```
   then
   ```
   /plugin install cortex@cortex
   ```
   Then start a new session.
4. Start designing. The first command you use checks for three free programs (Git, uv and Node), asks before it installs any, and gets the
   folder ready. To do that ahead of time, type `/cortex:setup`.
5. Turn on auto-update for the `cortex` marketplace (`/plugin`, Marketplaces).

By hand instead: [SETUP.md](SETUP.md).

**Try it**: `/cortex:sketch crescendo_2024 "picks a ring off the floor and shoots it into the speaker"`. Then tell us where you got stuck or
had to guess. That is what we are looking for.

## Good to know

- The pages Claude makes are private to you until you share them.
- Use the strongest Claude model for sketching and building. A full robot takes a while and uses a good part of your allowance; a sketch
  takes little.
- Numbers that matter carry one word: measured, datasheet, rule, calculated or guess.
- Nothing here has been cut and driven yet. A mentor looks at every design before it is made.

## Thanks

The sketch tool, the parts catalog, the wiring and the belly pan tools are by Reis Simpson
([claude-frc-design-tools](https://github.com/Reissimpson/claude-frc-design-tools), MIT), in [reis/](docs/reis.md). The belt, chain and
motor sums are ported from [ReCalc](https://github.com/tervay/recalc) by Justin Tervay (MIT). Licences: `licenses/` and `reis/LICENSE`.

What is next: [docs/plan.md](docs/plan.md).
