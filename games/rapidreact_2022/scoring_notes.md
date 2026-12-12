# RAPID REACT 2022 scoring notes: what the cycle model does not credit

From Table 6-1 (p.44) and 6.4 (p.43). `scoring.yaml` holds the per-robot MATCH points the cycle model can
earn; these are left out:

- **CARGO BONUS** (Ranking Point): 20 or more ALLIANCE CARGO in the HUB, 18 after a QUINTET (5 in AUTO).
  Alliance-level.
- **HANGAR BONUS** (Ranking Point): at least 16 HANGAR points for the ALLIANCE.
- **Win / tie** Ranking Points.
- **HUMAN PLAYER CARGO**: HUMAN PLAYERS may score CARGO in the HUB from the TERMINAL (6.2, p.43).
- **Two CARGO per trip**: G403 allows control of 2 CARGO; the cycle model carries one.
- **Assessment grace**: CARGO counts up to 5 s after AUTO and 10 s after TELEOP (6.4 A, B).
- **Fouls** (Table 6-2): 4 / 8 points to the opponent; G207 LAUNCH PAD and G208 HANGAR protection.
- **Opponent CARGO**: only ALLIANCE colored CARGO scores; scoring the opponent's CARGO is not modelled.
- **HANGAR**: Explore has no climber archetype, so no HANGAR points are earned by generated robots.

## Not in scoring.yaml

- Every scoring.yaml action has its own target kind (LOWER HUB, UPPER HUB, each RUNG).
- Not credited by a simple cycle model: the CARGO BONUS and HANGAR BONUS Ranking Points and the
  QUINTET, CARGO the HUMAN PLAYER scores, a second CARGO carried per trip (2 allowed, G403), CARGO
  picked up around the HUB, fouls.
