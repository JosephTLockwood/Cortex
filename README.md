# Cortex

FRC 5712's robot design flow. You say what a robot should do in a sentence; Claude asks what that leaves open, then
draws it in **SolidCraft** (a free 3D design program) and checks where it reaches and whether it hits itself. Once the
team picks a robot, its mechanisms are drawn for real: plates, shafts, motors, bolts, laser files and a parts list.

You don't need to be a CAD person to use it.

## How designing goes

Many quick rough robots first, then one built carefully, a mechanism at a time. The team decides at steps 6 and 8.

| Step | You do | You see |
|---|---|---|
| 1. Set up, once (about 20 min) | Install the Claude app and SolidCraft 0.77.0, add the plugin, `/cortex:setup` | A practice robot opens in SolidCraft |
| 2. Kickoff, day 1 | `/cortex:kickoff` with the game; approve any download | One screen of rules, pieces and scoring, every target and pickup marked on the field |
| 3. Ideas, days 1 to 3 | Students fill the survey; paste the ideas in; fix Claude's groups | Numbered groups, one rough robot each, plus one unlike the others |
| 4. Rough robots, about 10 min each | `/cortex:concept` with a one-line pitch; answer its questions or "take the defaults" | A robot in SolidCraft in every pickup and scoring position, checked for collisions |
| 5. Dial it in, 10 min or more each | Ask Claude to dial it in; choose what to change | One page: which goals it meets, what holds each size back, better sizes, a weight guess, what to test first |
| 6. Compare | `/cortex:compare`; choose what to prototype first | One page: pictures, animations, facts, what each one needs prototyped |
| 7. Prototype, week 1 on | Build what touches the game piece; tell Claude the measured numbers | The robot drawn again with real numbers |
| 8. Pick, about day 7 | The team picks after prototypes | The choice and its sizes, written down |
| 9. Real design, weeks 2 to 4 | `/cortex:detail`, one mechanism per session | Real parts, a parts list and laser files |

A rough robot compares ideas. It is not for building from. The robots kept here are practice ones from past games, to
copy the drawing method from. The plan for making the tools better is [docs/plan.md](docs/plan.md).

Claude accounts are 18 and over: mentors run the sessions, students direct, prototype and design by hand. Cortex needs
the Code tab of the Claude desktop app (Windows or Mac; not Chromebooks).

## Try it (mentors, about 20 minutes the first time)

Cortex is a Claude plugin: the tools, game packs and docs come with it and update with it. Your own work (settings,
briefs, robots) goes in a folder of yours, the **work folder**. You don't need to copy this repository.

### Once

1. **Account**: a Claude account (18 and over).
2. **Install** the **Claude desktop app** and **SolidCraft 0.77.0**, that version exactly, from
   [its release page](https://github.com/tangency-labs/solidcraft/releases/tag/v0.77.0) (Windows: `windows-x64.msi`;
   Mac: `macos-universal.dmg`, where our tools are untried). Say no when it offers an update.
3. **Make a work folder**, for example `Documents\Cortex work`, and open it in the desktop app's **Code** tab.
4. **Add the plugin** (once the team's Claude organization adds it for everyone, skip this). In a session type
   ```
   /plugin marketplace add JosephTLockwood/Cortex
   ```
   then
   ```
   /plugin install cortex@cortex
   ```
   (or the + button by the prompt box, Plugins). Turn on auto-update for the `cortex` marketplace (`/plugin`,
   Marketplaces) so fixes reach you. Start a new session so the skills load.
5. **`/cortex:setup`**: Claude installs Git and uv if they're missing (it asks first), makes the folder a work folder
   with team 5712's settings, gets the tools ready and checks SolidCraft. Change any setting later in
   `cortex.local.toml`.

Without Claude doing it: [SETUP.md](SETUP.md).

### Each session

Open your work folder in the Code tab. A short line at the start says where your work folder is. Then, for example:

| You type | What happens |
|---|---|
| `/cortex:kickoff <game>` | the game's rules, pieces, scoring and field markers on one screen; ideas grouped |
| `/cortex:brief <game> "<pitch>"` | Claude writes what it understood and asks its open questions; answer, or "take the defaults" |
| `/cortex:concept <game> "<pitch>"` | the rough robot in SolidCraft and what it can and can't do (asks the brief first if there is none) |
| `/cortex:compare <game>` | the robots side by side on one page |
| `/cortex:detail <mechanism>` | one mechanism with real parts, laser files and a parts list |
| `/cortex:checklist <mechanism>` | the once-per-mechanism check |

`/cortex:review` (check a student's design) is planned. You can also ask Claude in plain words; the skills just load
the right pages. A rough robot takes about 10 to 15 minutes.

**Which model** (pick it in the Code tab; a long build uses up your allowance fast):

| Job | Model |
|---|---|
| The real robot design: mechanisms and real parts | Opus 5.6 |
| Building a rough robot from a pitch, finding why a check fails | Opus 5.6 |
| Routine work with no design choices: tidying, pages | Sonnet |
| Questions that change nothing ("what can this robot score?") | Haiku |

### A first trial (about an hour)

1. `/cortex:setup`, and open the practice robot it draws.
2. `/cortex:concept reefscape_2025 "<your own one-line robot>"`. Answer its questions.
3. "Dial it in", then read the page it names from the top.

**Tell us**: how long each part took, every place you were stuck or had to guess, and whether the robot matched your pitch. A
stumble is what we are looking for, so don't work round it silently.

## For developing Cortex

Clone the repository and open it in the Code tab; with a `cortex.local.toml` in it, the copy is its own work folder
and `./cx` runs its own code, not the installed plugin's. Mentors get the `release` branch, not `main`. Commands, the
file map and releasing: [docs/commands.md](docs/commands.md).

Licences of the code we ported or call are in `licenses/`.
