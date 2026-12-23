# Buy, print or make, per mechanism

The open question in `docs/plan_onshape.md`: for each part of each mechanism, do strong teams **buy a system**, **print a part
on bought stock**, run **hex or spline shaft through bearings** with bought wheels and pulleys, or make **their own
clever part**? And is there a **new product** (2025-26) that changes the answer? Researched 2026-12-14 from public
CAD (read in Chrome as part names and part numbers, view only), technical binders, Chief Delphi / Open Alliance
threads and vendor pages, 2024 to 2026. Every claim has its source; "seen" means read off a picture or a CAD look,
not stated. What could not be confirmed is listed at the end.

Short names used below: **CD** = chiefdelphi.com; **254 B24 / B25 / B26** = 254's technical binders
([2024](https://media.team254.com/2024/10/8f2607a0-2024-Tech-Binder.pdf),
[2025](https://media.team254.com/2025/09/985607eb-2025-Tech-Binder-254.pdf), [2026](https://binder.team254.com/2026/));
**1678 C25 / C26** = 1678's CAD releases ([2025 robot](https://1678.onshape.com/documents/0d5fb3dc444f66866c3df100/w/3aa4dce6ea2c22f3ef57d096/e/0f84fb27f2a02ead9cf842de),
[2025 coral intake](https://1678.onshape.com/documents/d215c211b1d9a52a9ded2eea/w/f43e86b13bd9c9507f75dcef/e/34d7db3c431882c4da6cbbb8),
[2026 robot](https://1678.onshape.com/documents/acdaaf42764a293a9452326d/w/f887ef4c6a254c09c73344c3/e/a9684fa7665096e977b19c44));
**2910 C26** = [2910 "12 - 2026 ReBlitz Top Level Assembly"](https://2910.onshape.com/documents/dfb391aac173a4555d00a5b5/w/3dc64f602735252892b0e47b/e/6c654da4eb6b1710fb0900bd);
**1690 C26** = [1690 "FRC 1690 2026 TopLevel CAD"](https://orbit1690.onshape.com/documents/d09a47dbfc1b125f63a78ac7/w/d71d2275472653904f9b717a/e/03166dd8363262636c9f6b66).

## The pattern across all of it

1. **Bought wheels on hex through flanged bearings is the default everywhere a roller can be a row of wheels.**
   1678's 2025 and 2026 robots are almost entirely this: AndyMark compliant wheels (am-3949, am-3950, am-3945),
   2 in flex wheels in rows of dozens, VEXpro and WCP flanged hex bearings, 20DP gears, HTD 9 mm pulleys (1678 C25,
   C26). 1690 2026 (2 in Stealth and 2.25 in compliant wheels on 1/2 hex, 1690 C26), 2910 2026 (2.25 in compliant
   wheels, 2910 C26) and every 2024 flywheel we found (9 of 9, below) are the same.
2. **Where a roller must be one smooth full-width surface, strong teams make it**: thin-wall aluminium or polycarbonate
   tube with silicone, on a dead axle, with **printed or machined hubs** (254 B24, B25, B26; 6328 2024; 2910's "Thin
   Aluminum Roller" and "Single Sprocket Hub Roller Assembly", 2910 C26). Teams that copy WCP's stub-roller idea
   **print their own hubs in strong material** rather than run the kit as sold (4414, 1678, 6328 in 2026, below).
3. **Structure, hoppers, shooters, hoods, arms and climbers are the team's own design** built from bought stock and
   bought drive parts. No strong team was found using a vendor hopper, spindexer, flywheel, hood or climber kit.
4. **Strong teams copy each other by name.** 1678's 2025 sub-assemblies are called "Orbit Intake", "Orbit Indexer"
   (1690), "End Effector Rembrandts Style" (4481) and "Poof Climber" (254) (1678 C25); 6328's 2025 elevator added
   "1323 inspired hardstops" ([CD 477314, p5](https://www.chiefdelphi.com/t/frc-6328-mechanical-advantage-2025-build-thread/477314?page=5),
   search summary only). 1678 also carries its own proven parts across seasons: its 2026 intake reuses 2025 part
   numbers 1678-25-P-0215 to -0217 and -0226 (1678 C26).
5. **Vendor systems arrive a season before strong teams adopt them, if they do.** WCP stub rollers (late 2025) and WCP
   in-tube elevator blocks (late Nov 2025) had one season by the time of this research; no in-season use by a top
   team was found for either as sold.

## New since the 2026 season (checked 2026-12-14)

Vendors released these after the 2026 season. None has been on a strong robot in a season yet, so the inventory marks
them `status: new`: worth prototyping in the off-season and before a kickoff, not the default until a strong team runs
one or 5712 tests one. Check again before each kickoff (vendor release threads on CD: WCP, TTB, REV, SDS, AndyMark).

| Product | What it changes | Source |
|---|---|---|
| **WCP HXL** (Nov 2026): a 1-1/8 in hex **tube** (7005-T5; 1/32, 1/16, 1/8 in walls) with rounded corners that runs straight in a 1.25 in ID bearing. HXL-bore gears (20DP), #25 / #35 plate sprockets, HTD pulleys, MotionX hubs, and an **HXL Roller System** (roller hubs, roller sleeves, stub roller hubs, stub shafts). Coming: the 1.25 in ID x 47 mm flanged bearing, SmoothGrip wheels | A roller that is itself a big, light hollow shaft: the tube carries the torque (WCP's test: 175 ft-lb at 1/16 in wall, 45 at 1/32) and gears, pulleys and roller sleeves slide on it, instead of a 1/2 in hex shaft with wheels and spacers. Open questions on CD: backlash on unclamped parts, the bearing not yet shipping, some parts on backorder. WCP does not say it replaces 1/2 in hex | [CD 523601 post 223](https://www.chiefdelphi.com/t/wcp-2026-27-product-release-updates/523601/223), [WCP HXL](https://wcproducts.com/pages/introducing-hxl) |
| WCP 3/8 in round stub roller, polycarb roller tube 0.875 to 1.5 in OD, crowned pulleys for hex and round tube | More smooth-roller stock off the shelf | [CD 523601/101](https://www.chiefdelphi.com/t/wcp-2026-27-product-release-updates/523601/101), posts 21, 116 |
| WCP flex wheels (27 new), star flex 6T x 3 in (30A / 45A / 60A), stretch-core wheels | More wheel choices on 1/2 hex | CD 523601 posts 21, 133 |
| **WCP PlanetaryX** (PX, out Oct 2026): stackable 3:1 / 4:1 / 5:1 stages (WCP-1473..1475), all over 300 Nm. PXS (1.75 in), cycloidal stage and brake due in 2 to 6 months | A geared pivot or winch from one bought gearbox | [CD 523601/42](https://www.chiefdelphi.com/t/wcp-2026-27-product-release-updates/523601/42), post 109 |
| WCP-2072 elevator corner bearing block (restocking Nov 2026) | Another bought elevator block; the in-tube block WCP-2113 is not mentioned in the 2026-27 thread | CD 523601 posts 183, 206 |
| TTB molded 2 in vectored intake wheel ($8.75, 70A or 40A rollers, Nov 2026) | A centring intake wheel; a sponsored team broke a roller arm in about 1 of 3 drop tests | [CD 524510](https://www.chiefdelphi.com/t/the-thrifty-bot-2026-2027-product-releases-updates/524510) |

Not found: any new vendor intake, hopper, shooter or climber **system**; REV's blog has nothing after its December
2025 post; AndyMark's new-products page did not load.

**What HXL means for 5712.** It is the first product that answers "is hex shaft all the way through a waste?" with a
bought part. The research above says wheels on 1/2 hex is still what 1678, 1690 and 2910 won with in 2026, so it is
not a waste, but it is heavy for wide rollers. HXL is the light, wide-roller option to try: build one HXL roller in the
off-season (intake width, 1/16 wall, roller sleeves), check backlash and weight against the 1/2 hex version, and
promote it to `status: proven` if it holds.

## Rollers and intakes

### Rollers

| Choice | Who (year) | Source |
|---|---|---|
| Bought compliant / flex / Stealth wheels on 1/2 or 3/8 hex, flanged bearings | 1678 (2025 coral intake: am-3949 2.25 in on 1/2 hex, 217-4006 ThunderHex bearings; "Orbit Intake": am-3950 2.25 in on 3/8 hex with am-3948 hex spacers) | 1678 C25 |
| same | 1690 (2026: 2 in Stealth 35A, 2.25 in compliant 35A, 1/2 hex) | 1690 C26 |
| same | 2910 (2026: 4 in compliant wheels as the only high-compression part; 2.25 in compliant rows in the feeder) | [CD 516325](https://www.chiefdelphi.com/t/2910-robot-reveal-2026-blitz/516325), 2910 C26 |
| same | 2910 (2025: 4 in flex wheels), 1690 (2025: am-3945 3 in), 4481 (2025: 2 in AndyMark compliant), 6377, 1540, 4639, 118 (2024: 2 in flex wheels and a 1.25 in silicone roller) | `intakes.md` IN3; [CD 472303 p12](https://www.chiefdelphi.com/t/frc-4481-team-rembrandts-2025-build-thread-open-alliance/472303?page=12); [6377 doc](https://howdybots.org/wp-content/uploads/2025/03/2025-Howdy-Bots-Tech-Doc-FINAL.pdf); [1540 2025](https://www.team1540.org/2025); [118 B24](https://chiefdelphi.com/uploads/short-url/aVsFIVu1ADppQnPcNQmNPPR5y8r.pdf) |
| Own smooth roller: thin-wall alu or polycarb tube + silicone, dead axle | 254 (2024: 1.125 in 1/32 wall alu + silicone, 3 in polycarb; 2025: silicone over foam on polycarb tube; 2026: 3 in thin-wall alu with 45A silicone on 1/2 hex cross-shafts) | 254 B24 Intake, B25 p13, B26 |
| same | 1690 (2026: plain aluminium roller, Onyx-printed shaft collars instead of WCP collars) | [CD 520673/5](https://www.chiefdelphi.com/t/frc-orbit-1690-2026-robot-cad-release/520673) |
| same | 2910 (2026: "Thin Aluminum Roller", "Single Sprocket Hub Roller Assembly", "1 in Roller Deadaxle") | 2910 C26 |
| Printed hubs or plugs in bought tube (dead axle) | 6328 (2024: polycarb tubes with hubs, heat-set inserts, two outside bolts; dead axle "for weight, packaging, maintenance") | [CD 442736 p16, posts 323-325](https://www.chiefdelphi.com/t/frc-6328-mechanical-advantage-2024-build-thread/442736?page=16) |
| same | 5940 (2025: printed hubs epoxied in polycarb tube after **WCP aluminium plugs cracked** at the screw holes) | [CD 501347/15](https://www.chiefdelphi.com/t/team-5940-bread-2025-cad-release/501347?page=2) |
| Stub roller, hubs **printed** by the team | 4414 (2026, Einstein-winning alliance: WCP stub hubs printed in Onyx, steel shear pins) | [CD post 3900524](https://www.chiefdelphi.com/posts/3900524.json) |
| same | 1678 (2026: own printed stubs; PA6-CF sheared, Onyx with 6 to 8 walls and a smaller stub ID fixed it) | [CD 521535/59](https://www.chiefdelphi.com/t/1678-citrus-circuits-2026-cad-and-robot-code-release/521535) |
| same | 6328 (2026: in-house stub rollers "for a few years", like WCP's) | [CD 509595/655](https://www.chiefdelphi.com/t/frc-6328-mechanical-advantage-2026-build-thread/509595) |
| WCP Stub Roller System as sold | 1540, 4795 (bolts fell out, one roller sheared), 4322 (V1 fell apart, "likely assembly error"), 111 (removed its 1 in stub roller) in 2026 | [CD 3851995](https://www.chiefdelphi.com/posts/3851995.json), [3870376](https://www.chiefdelphi.com/posts/3870376.json), [3854525](https://www.chiefdelphi.com/posts/3854525.json), [3848410](https://www.chiefdelphi.com/posts/3848410.json) |
| Other vendor roller system | 6800 (2024: 2 in VersaRollers); 3175 (2026: TTB dead-axle stub hubs, then a 1/2 hex shaft for faster swaps) | [6800 2024](https://sites.google.com/view/valor6800/robot/2024-robot), [CD 3948897](https://www.chiefdelphi.com/posts/3948897.json) |

**How common.** Bought wheels on hex is the majority, at roughly 2 in every 3 intake rollers read, and is how 1678,
1690, 2910 and 4481 build. Smooth tube rollers are made by 254, 2910, 1690 and 6328 for the surfaces that touch the
piece first. Stub rollers are new for 2026. The strong teams using them (4414, 1678, 6328) print or make their own
hubs; only mid-tier teams ran WCP's kit as sold, and several reported failures.

**Reasons given.** Compliant wheels: compliance where the piece varies, and "a lot better" at pulling balls in than
1 in polycarb rollers ([1360, CD 507908](https://www.chiefdelphi.com/t/frc-1360-2026-build-thread/507908)). Smooth
tube: "smooth, light, continuous intaking surfaces" (254 B25 p13), low compression to "protect flow" (254 B26). Dead
axle: weight, packaging, maintenance (6328). Stubs: a hub is cheaper than loose bearings, and a roller swaps without
pulling a shaft ([CD 3802936](https://www.chiefdelphi.com/posts/3802936.json), 3175). Printed hubs: aluminium plugs
cracked (5940); printed stubs must be thick (Onyx, 6 to 8 walls) or hard TPU (72D TPU "acts more like nylon", 3847,
[CD 3845263](https://www.chiefdelphi.com/posts/3845263.json)).

**Which roller for which piece: one side of the contact has to give.** Strong teams pick the roller by how hard the
game piece is. A hard piece gets soft wheels; a soft piece gets a firm, smooth roller and the piece does the squeezing.

| Piece | Roller | Who (year) |
|---|---|---|
| Hard (2025 coral, PVC pipe) | Compliant 35A and Stealth wheels on hex | 1678, 1690, 2910, 4481 (2025) |
| Soft (2024 note, foam ring) | Smooth aluminium or polycarb tube with silicone | 254 (2024) |
| Soft (2026 foam ball) | Smooth thin-wall tube with silicone, low compression | 254, 1768, 1690 (2026) |
| Soft, but wheels anyway | Wheels where the job is grip, centring or one high-squeeze contact, not the main roller | 2910 (2026: 4 in compliant wheels), 1678 (2026: flex-wheel roller floor) |

It is a tendency, not a law (the last row). The numbers to choose are the **squeeze** (piece size minus roller gap) and
the **durometer**; both are prototype items, never a check that blocks a design (`docs/decisions.md`). Squeeze was not
measured for any robot here.

**Vendor examples checked.** WCP's [roller examples](https://docs.wcproducts.com/welcome/system-and-structure/wcp-stub-rollers/applications/roller-examples)
page shows two generic rollers (a round roller, hub WCP-1748, and a SplineXL roller, hub WCP-1747, both on stub shaft
WCP-1742) and names no robot; no strong robot was found running either as sold. WCP's 2026 Competitive Concept intake
uses the stub system ([WCP CC 2026 intake](https://docs.wcproducts.com/welcome/competitive-concepts/wcp-cc-2026/assembly-instructions/intake)).

### Deploying intakes (four-bar, pivot, slide-out)

| Choice | Who (year) | Source |
|---|---|---|
| Own four-bar or pivot of plate (polycarb, SRPP or alu) with bought bearings, gears, chain | 254 (2025: X44 geared to a four-bar, 1.25 in 0.03 wall tube jackshaft, 1/4 in polycarb plates with spacers and fender washers "so polycarb plates do not crack") | 254 B25 p13 |
| same | 1768 (2026: SRPP four-bar, MAXSpline deploy shaft); 2056 (2025: 1/4 in polycarb with clamping plates, `intakes.md` IN6); 1678 (2025: #25 32T bearing-bore sprockets am-0233; 2026: 20DP 18/62/68t + #35 chain, 1/2 in nut strips) | [CD 519386](https://www.chiefdelphi.com/t/team-1768-nashoba-robotics-2026-robot-reveal-nightshift/519386), 1678 C25, C26 |
| Own linear slide (rack and pinion) | 254 (2026: full-width rack intake, 1/4 in SRPP racks with 1/8 in titanium at the high-load teeth, X44 deploy) | 254 B26 |
| same | 2056 (2026: rack and pinion; current limits low so it collapses instead of loading the teeth) | [CD 525183/16-17](https://www.chiefdelphi.com/t/team-2056-op-robotics-2026-technical-binder-release/525183) |
| Vendor reference design | REV 2026 Starter Bot: fixed intake in the build guide; an optional "Slap Down Intake" upgrade (NEO Vortex, #25 chain, 0.2 in MAXComposite plates; not described as a four-bar; `four_bar.md`) | [REV build guide](https://docs.revrobotics.com/frc-kickoff-concepts/2026/build-guide), [upgrades](https://docs.revrobotics.com/frc-kickoff-concepts/2026/upgrades) |

No strong team was found buying a deploy mechanism. 2079 moved to a four-bar after its motors could deploy a pivot but
not lift it ([CD 509762](https://www.chiefdelphi.com/t/frc-2079-alarm-robotics-2026-rebuilt-build-thread/509762)).

### What this suggests for 5712

- Keep `intake_otb.fs`'s **hex shaft through flanged bearings with bought wheels** as the default roller: it is what
  1678, 1690, 2910 and 4481 do. Pick the wheel from a short list (2 in flex, 2.25 / 3 / 4 in compliant, 2 / 3 in
  Stealth) instead of modelling a roller.
- Add one **smooth roller** option: thin-wall tube with silicone on a dead axle, hubs printed in a strong material
  (stub-roller geometry, WCP's hub as the reference shape). Don't plan on WCP's stub kit as sold; if you buy it, buy
  the stub shafts and treat the hubs as a part you may reprint.
- Deploy mechanisms stay ours: four-bar or pivot of polycarb/SRPP plate, or a rack slide. The plan's four-bar and
  slide-out blocks are the right blocks to add.

## Hoppers and indexers

| Choice | Who (year) | Source |
|---|---|---|
| Own pivoting belted floor; printed 20T pulleys with integrated collars on carbon-fibre tube, stub-shaft dead axles | 254 (2026; V1 metal pulleys on hex walked the belts off; slitted belts cut current 20%+) | 254 B26 |
| Own roller floor of bought 2 in flex wheels (30A, 1/2 hex) in long rows on 1/2 rounded hex, flanged bearings, one X60 | 1678 (2026 "Roller Floor") | 1678 C26 |
| Roller floor on WCP dead-axle stubs + own plugs, 1/32 alu + silicone tubing | 1768 (2026) | [CD 519386](https://www.chiefdelphi.com/t/team-1768-nashoba-robotics-2026-robot-reveal-nightshift/519386) |
| Own spindexer / multi-layer indexer | 1690, 2910 (2026: 23 to 25 balls/s) | [CD 515277](https://www.chiefdelphi.com/t/orbit-1690-2026-robot-reveal-kepler/515277), [CD 516325](https://www.chiefdelphi.com/t/2910-robot-reveal-2026-blitz/516325) |
| Own feeder of short alu rollers with silicone | 254 (2026: three 1.25 in rollers, 45A silicone) | 254 B26 |
| Indexer of bought wheels on hex | 1678 (2025 "Orbit Indexer": am-3945 3 in compliant), 254 (2024 feeder: 2 in Stealth, two motors to switch direction), 254 (2025: 4 in flex and star wheels on **printed pulley-hub dead axles**, rims cut to stop jams) | 1678 C25, 254 B24 Feeder, B25 p14 |

**How common.** Every strong hopper and indexer read is the team's own design (6 of 6). Their rollers and floors are
either bought wheels on hex (1678) or tube and belts on printed hubs and dead axles (254, 1768). No vendor hopper,
belted-floor or spindexer kit exists ([vendor search, 2026-12](https://www.revrobotics.com/blog/new-rev-ion-2026/):
REV's 2026 conveyor brush and round belt are the closest parts).

**For 5712.** Hoppers are described per game at kickoff (`docs/decisions.md`), and the research says to keep making
them. The useful step is the part list for their rollers: the same wheels on hex as the intake, plus a belt-floor
option (HTD belts on printed pulleys over tube, dead axles).

## Flywheels and hoods

| Choice | Who (year) | Source |
|---|---|---|
| Bought wheels on hex shafts (Stealth, urethane, compliant, Fairlane, Colson) | 254, 118, 4639, 6328, 340, 1540, 4322, 4522, 5940 (2024; 9 of 9 found) | 254 B24 Shooter, [118 B24](https://chiefdelphi.com/uploads/short-url/aVsFIVu1ADppQnPcNQmNPPR5y8r.pdf), [6328 CD 442736 p5](https://www.chiefdelphi.com/t/frc-6328-mechanical-advantage-2024-build-thread/442736?page=5), [4522](https://www.onshape.com/en/blog/first-robotics-competition-team-scream) |
| Printed wheels or feed rollers on bought shaft | 254 (2024: printed 2.8 in feed rollers with nitrile tread; some 2.5 in printed wheels with cat-tongue tape) | 254 B24 Shooter |
| Own full-width drum + own flywheel | 254 (2026: 3 in main + 2 in hood rollers, silicone, 5.125 in steel flywheel, four X60), 2910 (2026: "Brass Flywheel with 10T Pulley", "Hood Roller Assembly"), 1768 (2026: 1/16 in alu tube drum with cat-tongue tape), 1690 (2026: custom wheel) | 254 B26, 2910 C26, [CD 519386](https://www.chiefdelphi.com/t/team-1768-nashoba-robotics-2026-robot-reveal-nightshift/519386) |
| Own shooter on hex through flanged bearings, own flywheel parts, silicone on the hood | 1678 (2026 "Shooter+Ball Tunnel": 1/2 rounded hex in 1.125 in bearings, HTD 9 mm pulleys, "Hood silicone") | 1678 C26 |
| Vendor shooter kit | WCP GreyT Shooter 4-6 in (WCP-0604, about $150) and GreyT Shooter & Turret in WCP's 2026 Competitive Concept; REV Starter Bot launcher | [WCP docs](https://docs.wcproducts.com/welcome/greyt/greyt-shooter-4-6/general-info/complete-kits), [CTR store](https://store.ctr-electronics.com/products/4-6-greyt-shooter), [REV](https://docs.revrobotics.com/frc-kickoff-concepts/2026/build-guide) |

| Hood drive | Who (year) | Source |
|---|---|---|
| Own machined sector gear, shimmed | 254 (2024: 10:160T; 2026: X44 driving two sector gears 141:1, CANcoder) | 254 B24 Hood, B26 |
| Leadscrew | 118 (2024: 3/8-12 leadscrew, low backlash, non-backdrivable) | 118 B24 |
| Chain on a pivoting shooter | 6328 (2024: #35 chain, "pretty accurate"), 4639, 5940 (gas springs to balance) | [CD 442736 p22](https://www.chiefdelphi.com/t/frc-6328-mechanical-advantage-2024-build-thread/442736?page=22) |
| Printed rack | 340 (2024: PAHT-CF rack, 375:1), 4481 (2026: V1 printed hood flexed; V3 herringbone rack and pinion), 2910 and 4020 (older years, Onyx and PETG) | [CD 443107 p2](https://www.chiefdelphi.com/t/frc-team-340-greater-rochester-robotics-2024-build-thread-open-alliance/443107?page=2), [CD 507296/407](https://www.chiefdelphi.com/t/frc-4481-team-rembrandts-2026-build-thread-open-alliance/507296/407), [CD 409353](https://www.chiefdelphi.com/t/gears-in-adjustable-hood-shooters/409353) |
| Printed hood guide, replaced often | 1690 (2026: PLA hood guide, hit the trench) | [CD 520673/5](https://www.chiefdelphi.com/t/frc-orbit-1690-2026-robot-cad-release/520673) |
| Linear servos (WCP's design) | WCP GreyT; one 2026 team swapped to rack and pinion | [CD 509595 p7](https://www.chiefdelphi.com/t/frc-6328-mechanical-advantage-2026-build-thread/509595?page=7) |

**How common.** Flywheel wheels: bought wheels on hex for a two-wheel or top/bottom shooter (9 of 9 in 2024); own
drums and flywheels for a full-width shooter (4 of 4 in 2026). Hoods: always the team's own; drives split between
sector gear, leadscrew, chain and printed rack. No strong team was found using a vendor flywheel or hood kit.

**For 5712.** `shooter_detail.fs` should model the hood, side plates and drum as ours, but **insert bought wheels by
part number** for a wheel shooter rather than drawing them. A full-width drum is a made part (tube + hubs +
flywheel). The hood drive should offer a sector gear (laser-cut fits "laser and print first") and a printed rack,
with a rigid hood (4481's printed hood flexed).

## Elevators

| Choice | Who (year) | Source |
|---|---|---|
| 2x1x1/16 (moving) and 2x2 or 2x1 (fixed) tube, tube plugs | 254, 6328, 6995, 2056 (2025), 1678 (2025: WCP 2x1 0.06 wall plugs WCP-0374/0379) | `elevators.md` EL1, 254 B25 p16, 1678 C25 |
| Bought bearing blocks | 254 (SDS "or customized billet version"), 6328 (SDS), 6995 (TTB), 2056 (SDS) in 2025; 254's off-season clone (WCP in-tube blocks) | `elevators.md` EL2, 254 B25 p16, [CD 518798](https://www.chiefdelphi.com/t/example-elevator-using-wcp-in-tube-blocks/518798) |
| Own machined or printed blocks | 1690 (2025: own cartridge blocks); printed blocks only at smaller teams (5449 printed, then ordered aluminium "just to be safe"; 10350 nylon-CF needed bushings) | `elevators.md` EL2, [CD 481140/7](https://www.chiefdelphi.com/t/frc-5449-prototype-2025-build-thread/481140), [CD 482407](https://www.chiefdelphi.com/t/10350-canberra-cipher-build-blog-2025/482407) |
| Bought inline clamping bearing blocks for shafts in tube | 1678 (2025 "Elevator and Pivot": WCP-0897 x10) | 1678 C25 |
| Continuous belt inside the tubes | 254 (2025: 9 mm HTD 5 mm, 36T pulleys as drums, about 52 in in 0.3 s), 2056 (2025: WCP 18 mm belt); rope on 6328 and 6995 | 254 B25 p16, `elevators.md` EL3 |
| WCP in-tube (belt-in-tube) blocks, new | WCP-2113, first sold about late Nov 2025; only 254's off-season "combo clone" found ("Tube plugs worked great!"); one buyer's December order still pending months later | [CD 504530 p11](https://www.chiefdelphi.com/t/wcp-2025-26-product-release-updates/504530?page=11), [CD 518798](https://www.chiefdelphi.com/t/example-elevator-using-wcp-in-tube-blocks/518798) |

**How common.** Bought tube plus bought bearing blocks is 5 of 6 strong elevators (1690 made its own). Rigging is
the team's own: belt or rope, continuous. No strong team ran a whole vendor elevator kit in season; the WCP in-tube
blocks are the first "system" close to that, with one season out.

**For 5712.** The plan to buy the WCP in-tube elevator fits what strong teams do (bought tube and blocks, own
rigging and carriage). Two cautions: no top team has run it in season yet (254's use was off-season, on early prototype blocks), and supply was slow in its first winter. Keep the SDS/TTB block elevator
(`elevator_detail.fs`) as the fallback, and order early.

## Arms and wrists

| Choice | Who (year) | Source |
|---|---|---|
| Own plates and arm, bought gears, sprockets and bearings on hex | 2910 (2025: 2.5 in dead axle in four thin-section bearings 6656K12, 20DP steel stages, #35 plate sprocket), 6995, 1540 (custom machined gears, Loctite 680, shim tape) | `arms.md` AR1, AR2; [1540 2025](https://www.team1540.org/2025) |
| Own sector-gear wrist, welded tube live axle | 254 (2025: 10:40T 10DP sector, 2 in OD tube with welded end plugs, shimmed for no backlash) | 254 B25 p18 |
| Printed gears or bevels with bearings pressed in | 2056 (2025 gripper arm: printed combined gears/pulleys on 1/4 in dead axles); a 2025 differential wrist with printed bevel gears | `arms.md` (2056 B25 p13; "2025 Tech Binder v2") |
| Formed sheet-metal arm | 2056 (2025: riveted 1/16 in sheet, was 2x2x1/8 tube) | `arms.md` AR6 |
| End-effector rollers: bought wheels on hex | 1678 (2025 "End Effector Rembrandts Style": am-4716 3 in Stealth 40A, REV-21-2031 2 in compliant 60A), 254 (4 in 60A flex, 3 in Stealth), 6377 | 1678 C25, 254 B25 p18-19 |
| Bought gearbox at the pivot | Thrifty Cycloidal Gearbox (tested on 118's 2025 arm and intake); REV MAXPlanetary brake cartridge (Dec 2025) | [TTB](https://www.thethriftybot.com/products/thrifty-cycloidal-gearbox), [REV blog](https://www.revrobotics.com/blog/new-rev-ion-2026/) |

**How common.** Arms are always made (6 of 6). What's bought is the drive: gears, sprockets, chain, bearings,
sometimes a planetary. The wrist's rollers follow the intake pattern (bought wheels on hex).

**For 5712.** `arm_detail.fs` is already the right split: our plates and towers, bought pulleys and belts. Add the
thin-section bearing on a big dead axle for long arms (AR1) and a sector gear option; printed gears only on light
joints (2056's gripper).

## Climbers

| Choice | Who (year) | Source |
|---|---|---|
| Own hooks / claw / latch | 254 (2024 hooks of 1x1 tube and 3/16 plate; 2025 deep-cage roller claw of 4 in flex wheels), 118, 4639, 6328, 340, 6377 (cams), 2910 (2025: compliant wheels pull the cage into one-way latches), 5940, 5449 | 254 B24, B25 p17; [118 B24](https://chiefdelphi.com/uploads/short-url/aVsFIVu1ADppQnPcNQmNPPR5y8r.pdf); [2910 blog](https://www.onshape.com/en/blog/spectre-2025-first-world-championship-robot-built-in-cloud-native-cad); [6377 doc p28](https://howdybots.org/wp-content/uploads/2025/03/2025-Howdy-Bots-Tech-Doc-FINAL.pdf); [6328 CD 442736 p11](https://www.chiefdelphi.com/t/frc-6328-mechanical-advantage-2024-build-thread/442736?page=11) |
| Winch: Dyneema on 1/2 hex, bought gears | 254 (2024: brake mode, no ratchet; 2025: X60 1:224, ratchet and pawl), 4322 (printed spools) | 254 B24, B25 p17 |
| Own gearbox from bought 20DP gears and #25 chain | 1678 (2026 "Climber": 8t SplineXS, 14/46/84t, 22t #25 sprockets, 130L chain) | 1678 C26 |
| Bought planetary | 1678 (2025 "Poof Climber", after 254: REV MAX Planetary), 1540 (2025: MAXPlanetary 100:1 + printed ratchet) | 1678 C25, [1540 2025](https://www.team1540.org/2025) |
| Bought telescoping slides | 6800 (2024: WCP telescoping slides, Dyneema); 4639 (2024: customised GreyT telescope) | [6800](https://sites.google.com/view/valor6800/robot/2024-robot), [4639 B24](https://www.chiefdelphi.com/uploads/short-url/gMptIzbjvgatalHDp7xdWb20YLK.pdf) |
| No climber | 2910 (2026: removed it to add mass to the drum), 254 (2026: none shown) | [CD 516325/13](https://www.chiefdelphi.com/t/2910-robot-reveal-2026-blitz/516325) |

**How common.** Hooks and latches are always made (10+ teams). The winch is bought drive parts on hex with Dyneema.
The brake is a ratchet and pawl, motor brake mode or a printed ratchet; WCP sells a ratchet and pawl and a friction
brake. No vendor climber kit was found on a strong robot.

**For 5712.** Climbers stay a made mechanism per game; the reusable part is the winch (hex spool, Dyneema, a
reduction from inventory gears or a MAXPlanetary, a ratchet).

## Recommendation: should the team pack keep an inventory?

**Yes, but as the list of bought parts we design with, by role, not as a "COTS mode".** The research shows strong
teams make almost every mechanism and buy almost every part that turns: wheels, bearings, hex, gears, pulleys, belts,
chain, tube, bearing blocks, swerve. That boundary is stable across 1678, 1690, 2910 and 254 and three seasons, so
it belongs in the pack.

What `inventory.yaml` would hold (adding to what is there):
- **Roller wheels** by size and durometer: 2 in flex 30A (WCP-1296, have), 2.25 / 3 / 4 in compliant 35A, 2 / 3 in
  Stealth, star wheels; silicone tubing sizes.
- **Roller stock** for smooth rollers: thin-wall alu and polycarb tube sizes, dead-axle stub shafts (WCP-1742),
  WCP stub hub as the shape to print, heat-set inserts.
- **Shafts**: 1/2 and 3/8 hex and rounded hex, with their flanged bearings (WCP-0783, 0.875 in OD 3/8 bearings);
  MAXSpline only if a block uses it.
- **Drive**: 20DP gears and SplineXS pinions, HTD 9 / 15 mm pulleys and belts, #25 and #35 sprockets and chain,
  thin-section bearings for big pivots.
- **Systems we buy whole**: SDS MK5n, WCP in-tube elevator blocks (with SDS/TTB blocks as the fallback), tube plugs.
- A `print:` list of parts we print rather than buy (stub hubs, pulleys with integrated collars, hood racks), each
  with its material (Onyx / PA-CF / 72D TPU) and a note when a strong team saw it fail.

How the **concept blocks** should use it: blocks stay envelopes; a roller row in a block names its pattern (wheels on
hex, or smooth tube on dead axle) and its wheel from the inventory, so mass and the detail's starting parts come
from the list. Blocks should not grow modelled rollers, hoppers or flywheels.

How **`/cortex:detail`** should use it: for each roller, shaft, pulley and bearing, pick from the inventory by role
and insert the vendor's part (Onshape's vendor libraries) by part number; model only what is made: plates, hubs to
print, hooks, hoods, drums. When a mechanism needs a part outside the list, or a choice between patterns (smooth
roller vs wheels; stub vs shaft-through), it asks, with a default it states: picked from the game piece ("Which
roller for which piece": hard piece, wheels on hex; soft piece, a smooth tube roller). The detail examples'
hex-through-everything fits hard pieces; they need the dead-axle tube roller for soft ones.

## What could not be confirmed

- **WCP stub roller release date**: one source says released 2025-10-30
  ([CD 504530](https://www.chiefdelphi.com/t/wcp-2025-26-product-release-updates/504530)), another dates the CTR
  listing and prices to January 2026 ([CD 3817452](https://www.chiefdelphi.com/posts/3817452.json)).
- **WCP in-tube elevator price**, and whether any team ran it in season 2026.
- **Whether 4414, 1678 and 6328 chose stub rollers for a stated reason** beyond durability; their binders (PDF) were
  not read.
- **1678's parts without names**: the black stacked discs on the 2025 coral intake (own part numbers, material not
  filled in: printed or bought unknown); REV-21-2101 on the 2025 climber (about 27 of them; not identified);
  WCP-1392 and WCP-1420 on the 2026 intake and roller floor (not identified); the 2026 flywheels (own part numbers).
- **1323, 971, 148, 1114, 3476, 4481 (2025-26), 6995 (2026), 2767, 9128**: no mechanism details read. Public CAD
  exists for several (README); only 1678, 1690 (2026) and 2910 (2026) were opened, and those by part name only.
- **6328 2025 elevator and climber** come from a search summary of their thread, not a full read.
- **Vendor kits on strong robots**: "none found" for flywheel, hood, hopper and climber kits is absence of evidence,
  not proof.
- AndyMark, SDS, Redux, Swyft and CTRE 2026 product lists were not read.
