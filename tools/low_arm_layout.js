// The 2024 low arm (roadmap S6, a practice robot) for tools/onshape_layout.js: games/crescendo_2024/low_arm_dimensions.md
// as Onshape variables, and its side and top layout sketches. For another robot, copy this file and change the lists.
// Names marked * have no name in the list; they were made up here.
(() => {
  const G = 'GAME: ', M = 'MEASURED: ', Q = 'GUESS: ', C = 'TEAM OR CHOICE: ', W = 'WORKED OUT, do not type over: ';
  const V = [
    // frame and bumpers
    ['frame_length', 'L', '26 in', C + "frame, front to back; the team's 26 in frame"],
    ['frame_width', 'L', '30 in', C + "frame, side to side; the narrowest that clears is 29.6 in, the team's usual is 26"],
    ['frame_bottom', 'L', '1.75 in', M + 'bottom of the rails above the floor (SDS MK5n)'],
    ['rail_short', 'L', '8.5 in', M + 'each rail is shorter than its side by this, half at each end (SDS MK5n guide)'],
    ['rail_high', 'L', '2 in', C + 'height of the rails, 2 x 1 in tube on edge *'],
    ['rail_wide', 'L', '1 in', C + 'width of the rails, 2 x 1 in tube on edge *'],
    ['module_in', 'L', '6.7 in', M + 'swerve module reaches in from each frame edge (MK5n)'],
    ['module_low', 'L', '1.5 in', Q + "OPEN, measure ours: module's lowest point above the floor; the motors may hang lower"],
    ['module_top', 'L', '6.17 in', Q + "OPEN, measure ours: module's highest point above the floor; community spreadsheet, not SDS"],
    ['wheel_in', 'L', '2.625 in', M + 'middle of a wheel, in from each frame edge (MK5n)'],
    ['back_rail_low', 'L', '4 in', Q + 'OPEN, its joint to the frame is not designed: bottom of the raised back rail above the floor *'],
    ['bumper', 'L', '3.386 in', Q + 'bumper thickness (game pack estimate A-030)'],
    ['bumper_height', 'L', '5 in', G + 'two 2.5 in noodles, R408'],
    ['bumper_bottom', 'L', '2.5 in', G + 'bottom of the bumpers above the floor; as high as R402 allows with a 5 in bumper'],
    // ring
    ['note_od', 'L', '14 in', G + 'ring, outside diameter (manual p. 34)'],
    ['note_thick', 'L', '2 in', G + 'ring, thickness (manual p. 34)'],
    ['ride', 'L', '0.05 in', Q + 'room drawn between the ring and what it slides on; the real ring squeezes'],
    // floor and intake
    ['lip_x', 'L', '-4 in', Q + 'front edge of the floor plate, forward (+) or back (-) of the middle'],
    ['lip_z', 'L', '0.5 in', Q + 'top of that edge above the floor; leaves 3/8 in under a 1/8 in plate'],
    ['ramp', 'A', '11 deg', Q + 'slope of the floor plate; the arm lies at this angle when it is down'],
    ['plate_wide', 'L', '14 in', Q + "width of the floor plate, the ring's own width *"],
    ['intake_x', 'L', '-10.9 in', Q + 'middle of the intake roller, behind the raised back rail'],
    ['intake_z', 'L', '3.1 in', Q + 'middle of the intake roller above the floor; prototype'],
    ['small_od', 'L', '1.5 in', Q + 'intake and feed rollers, diameter'],
    // arm
    ['hinge_x', 'L', '-8 in', Q + "hinge, forward (+) or back (-) of the middle; at the intake side, the lead's choice"],
    ['ring_off', 'L', '-2.3 in', Q + "ring's line from the hinge, square to the arm; minus is under the hinge; KEEP IT NEGATIVE, the sketch can't put the ring over the hinge"],
    ['held_r', 'L', '7.3 in', Q + 'hinge to the middle of the held ring, along the arm'],
    ['feed_r', 'L', '11.5 in', Q + 'hinge to the feed rollers, along the arm'],
    ['shooter_r', 'L', '16.5 in', Q + 'hinge to the shooter rollers, along the arm'],
    ['arm_length', 'L', '18 in', Q + "hinge to the arm's tip, along the arm; 1.5 in past the shooter rollers, change both together *"],
    ['wheel_od', 'L', '2.5 in', Q + 'shooter rollers, diameter'],
    ['plates_inside', 'L', '14.5 in', Q + "between the arm's side plates: the 14 in ring and 1/4 in each side *"],
    ['plates_over', 'L', '15 in', Q + "over the arm's side plates, 1/4 in plates *"],
    ['posts_over', 'L', '16.2 in', Q + "over the hinge posts; this sets the frame's width *"],
    ['post_thick', 'L', '0.5 in', Q + 'hinge post, thickness; from the rough drawing, not in the list *'],
    ['post_long', 'L', '1.5 in', Q + 'hinge post, front to back; from the rough drawing, not in the list *'],
    ['hinge_tube', 'L', '1 in', Q + 'hinge tube, diameter *'],
    ['exit_speed', 'N', '449', Q + "ring's speed when it leaves, inches per second (a plain number); game pack estimate A-074, prototype"],
    // targets
    ['opening_low', 'L', '78 in', G + 'speaker opening, low edge above the floor (manual p. 31)'],
    ['opening_high', 'L', '82.875 in', G + 'speaker opening, high edge above the floor (manual p. 31)'],
    ['opening_in', 'L', '18 in', G + 'speaker opening, how far it stands out from the wall (manual p. 31)'],
    ['base_deep', 'L', '36.125 in', G + "speaker's base, out from the wall (manual p. 32)"],
    ['podium_away', 'L', '126.7 in', G + "podium's face, out from the speaker's wall (field CAD)"],
    ['podium_side', 'L', '56.8 in', G + "podium, to the side of the speaker's middle (field CAD)"],
    ['amp_low', 'L', '26 in', G + 'amp pocket, bottom above the floor (manual p. 26)'],
    ['amp_high', 'L', '18 in', G + 'amp pocket, height (manual p. 25)'],
    ['amp_deep', 'L', '3.875 in', G + 'amp pocket, depth (manual p. 25)'],
    ['amp_z', 'L', '30 in', Q + 'where the ring goes into the amp, above the floor'],
    ['gravity', 'N', '386.09', 'FACT: inches per second, per second (a plain number) *'],
    // worked out
    ['front', 'L', '#frame_length / 2', W + "middle of the robot to the frame's front *"],
    ['face', 'L', '#front + #bumper', W + "middle of the robot to the bumpers' face *"],
    ['chord', 'L', '(#note_od - #note_thick) / 2', W + "ring's middle to the middle of its foam"],
    ['hinge_z', 'L', '#lip_z + (#hinge_x - #lip_x) * tan(#ramp) + (#note_thick / 2 + #ride - #ring_off) / cos(#ramp)', W + 'hinge above the floor, so that the arm, down, lies on the ring'],
    ['plate_end', 'L', '#hinge_x + (#feed_r - 1.4 in) * cos(#ramp)', W + 'front end of the floor plate, just short of the feed rollers *'],
    ['target_z', 'L', '(#opening_low + #opening_high) / 2', W + "middle of the speaker's opening above the floor *"],
    ['base_x', 'L', '#face + #base_deep - #opening_in / 2', W + "robot's middle to the speaker's opening, bumpers against its base *"],
    ['podium_x', 'L', 'sqrt((#podium_away - #face - #opening_in / 2) * (#podium_away - #face - #opening_in / 2) + #podium_side * #podium_side)', W + "robot's middle to the speaker's opening, from the podium, turned to face it *"],
    ['hold_angle', 'A', '#ramp', W + "arm down, driving and picking up: the floor's slope"],
  ];
  const far = (x, z) => `sqrt(${x} * ${x} + ${z} * ${z})`;
  // the ring's line, ring_off from the hinge, that ends at the target raised by the drop
  const aim = (s, x, z) => [`${s}_angle`, 'A', `acos(${x} / ${far(x, z)}) - asin(#ring_off / ${far(x, z)})`];
  for (const s of ['podium', 'base']) {
    const x = `(#${s}_x - #hinge_x)`;
    let z = '(#target_z - #hinge_z)';
    for (let i = 1; i <= 5; i++) {
      const way = `(sqrt(${x} * ${x} + ${z} * ${z} - #ring_off * #ring_off) - #shooter_r - #chord)`;
      V.push([`${s}_drop${i}`, 'L', `#gravity * ${way} * ${way} / (2 * #exit_speed * #exit_speed * 1 in)`, W + `how far gravity drops the ring on the way, round ${i} of 5 *`]);
      z = `(#target_z + #${s}_drop${i} - #hinge_z)`;
    }
    V.push([...aim(s, x, z), W + `arm for the speaker from ${s === 'base' ? 'its base' : 'the podium'}, above level; changes with exit_speed`]);
  }
  V.push([...aim('amp', '(-#face - #hinge_x)', '(#amp_z - #hinge_z)'), W + 'arm for the amp, over the intake side; past straight up']);

  const SPOTS = ['hold', 'podium', 'base', 'amp'];
  function side(L) {
    const s = L.sketch('Side layout', 'Front');
    const rect = s.rect;
    // floor and robot
    s.line('floor', ['-#face - #amp_deep', '0 in'], ['#podium_x', '0 in']);
    s.con('HORIZONTAL', 'floor'); s.con('COINCIDENT', 'floor', 'origin');
    s.x('floor.start', '-#face - #amp_deep'); s.x('floor.end', '#podium_x');
    rect('rail_side', '-(#frame_length - #rail_short) / 2', '#frame_bottom', '#frame_length - #rail_short', '#rail_high');
    rect('rail_front', '#front - #rail_wide', '#frame_bottom', '#rail_wide', '#rail_high');
    rect('rail_back_OPEN', '-#front', '#back_rail_low', '#rail_wide', '#rail_high');
    s.back = ['rail_back_OPEN.bottom.start', 'front'];
    rect('module_front', '#front - #module_in', '#module_low', '#module_in', '#module_top - #module_low', { dashed: true });
    rect('module_back', '-#front', '#module_low', '#module_in', '#module_top - #module_low', { like: 'module_front', dashed: true });
    rect('bumper_front', '#front', '#bumper_bottom', '#bumper', '#bumper_height');
    rect('bumper_back', '-#face', '#bumper_bottom', '#bumper', '#bumper_height', { like: 'bumper_front' });
    s.line('floor_plate', ['#lip_x', '#lip_z'], ['#plate_end', '#lip_z + (#plate_end - #lip_x) * tan(#ramp)']);
    s.fromBack('floor_plate.start', '#lip_x'); s.y('floor_plate.start', '#lip_z'); s.angle('floor', 'floor_plate', '#ramp'); s.x('floor_plate.end', '#plate_end - #lip_x', 'floor_plate.start');
    s.circle('intake_roller', ['#intake_x', '#intake_z'], '#small_od');
    s.fromBack('intake_roller.center', '#intake_x'); s.y('intake_roller.center', '#intake_z'); s.diameter('intake_roller', '#small_od');
    // hinge, and a level line the arm's angles are measured from
    s.circle('hinge', ['#hinge_x', '#hinge_z'], '#hinge_tube');
    s.fromBack('hinge.center', '#hinge_x'); s.y('hinge.center', '#hinge_z'); s.diameter('hinge', '#hinge_tube');
    s.line('level', 'hinge.center', ['#hinge_x + #arm_length', '#hinge_z'], true);
    s.con('HORIZONTAL', 'level'); s.length('level', '#arm_length');
    // the arm and ring at each position
    for (const p of SPOTS) {
      const on = (r, o) => [`#hinge_x + (${r}) * cos(#${p}_angle) - (${o}) * sin(#${p}_angle)`, `#hinge_z + (${r}) * sin(#${p}_angle) + (${o}) * cos(#${p}_angle)`];
      const first = p === 'hold';
      const same = (id, x) => (first ? s.length(`${id}_${p}`, x) : s.con('EQUAL', `${id}_${p}`, `${id}_hold`));
      s.line(`arm_${p}`, 'hinge.center', on('#arm_length', '0 in'));
      s.angle('level', `arm_${p}`, `#${p}_angle`); s.con('EQUAL', `arm_${p}`, 'level');
      s.line(`off_${p}`, 'hinge.center', on('0 in', '#ring_off'), true);
      s.con('PERPENDICULAR', `off_${p}`, `arm_${p}`); same('off', '-#ring_off');
      s.line(`along_${p}`, `off_${p}.end`, on('#held_r', '#ring_off'), true);
      s.con('PARALLEL', `along_${p}`, `arm_${p}`); same('along', '#held_r');
      s.line(`ring_${p}`, on('#held_r - #chord', '#ring_off'), on('#held_r + #chord', '#ring_off'));
      s.con('PARALLEL', `ring_${p}`, `arm_${p}`); same('ring', '#note_od - #note_thick');
      s.midpoint(`along_${p}.end`, `ring_${p}`);
      s.circle(`foam_in_${p}`, `ring_${p}.start`, '#note_thick'); s.circle(`foam_out_${p}`, `ring_${p}.end`, '#note_thick');
      if (first) s.diameter('foam_in_hold', '#note_thick'); else s.con('EQUAL', `foam_in_${p}`, 'foam_in_hold');
      s.con('EQUAL', `foam_out_${p}`, `foam_in_${p}`);
    }
    // the rollers, on the arm while it is down
    for (const [n, r, dia] of [['feed', '#feed_r', '#small_od'], ['shooter', '#shooter_r', '#wheel_od']]) {
      const half = `(#note_thick + ${dia}) / 2 + #ride`;
      const on = (a, o) => [`#hinge_x + (${a}) * cos(#ramp) - (${o}) * sin(#ramp)`, `#hinge_z + (${a}) * sin(#ramp) + (${o}) * cos(#ramp)`];
      s.line(`${n}_along`, 'off_hold.end', on(r, '#ring_off'), true);
      s.con('PARALLEL', `${n}_along`, 'arm_hold'); s.length(`${n}_along`, r);
      s.line(`${n}_pair`, on(r, `#ring_off - (${half})`), on(r, `#ring_off + ${half}`), true);
      s.con('PERPENDICULAR', `${n}_pair`, 'arm_hold'); s.midpoint(`${n}_along.end`, `${n}_pair`);
      s.length(`${n}_pair`, `#note_thick + ${dia} + 2 * #ride`);
      s.circle(`${n}_low`, `${n}_pair.start`, dia); s.circle(`${n}_high`, `${n}_pair.end`, dia);
      s.diameter(`${n}_low`, dia); s.con('EQUAL', `${n}_high`, `${n}_low`);
    }
    // targets, and where the ring's line points (above the opening's middle by the ring's drop)
    for (const p of ['base', 'podium']) {
      s.line(`opening_${p}`, [`#${p}_x`, '#opening_low'], [`#${p}_x`, '#opening_high']);
      s.con('VERTICAL', `opening_${p}`);
    }
    s.at('opening_base.start', '#base_x', '#opening_low'); s.length('opening_base', '#opening_high - #opening_low');
    s.x('opening_podium.start', '#podium_x'); s.con('HORIZONTAL', 'opening_podium.start', 'opening_base.start'); s.con('EQUAL', 'opening_podium', 'opening_base');
    rect('amp', '-#face - #amp_deep', '#amp_low', '#amp_deep', '#amp_high');
    s.point('amp_target', '-#face', '#amp_z');
    s.con('COINCIDENT', 'amp_target', 'amp.right'); s.y('amp_target', '#amp_z');
    for (const [p, x, z, to] of [['base', '#base_x', '#target_z + #base_drop5', 'opening_base.start'], ['podium', '#podium_x', '#target_z + #podium_drop5', 'opening_podium.start'], ['amp', '-#face', '#amp_z', 'amp.right.start']]) {
      s.line(`aim_${p}`, `along_${p}.end`, [x, z], true);
      s.con('PARALLEL', `aim_${p}`, `arm_${p}`); s.con('VERTICAL', `aim_${p}.end`, to);
    }
    return s;
  }
  function top(L) {
    const s = L.sketch('Top layout', 'Top');
    const half = '#frame_width / 2';
    s.rect('frame', '-#front', `-${half}`, '#frame_length', '#frame_width');
    s.back = ['frame.bottom.start', 'front'];
    s.rect('bumpers', '-#face', `-${half} - #bumper`, '2 * #face', '#frame_width + 2 * #bumper');
    s.rect('rail_back_OPEN', '-#front', `-${half} + #module_in`, '#rail_wide', '#frame_width - 2 * #module_in');
    const lowY = `-${half}`, highY = `${half} - #module_in`;
    s.rect('module_back_right', '-#front', lowY, '#module_in', '#module_in', { dashed: true });
    s.rect('module_front_right', '#front - #module_in', lowY, '#module_in', '#module_in', { like: 'module_back_right', dashed: true });
    s.rect('module_back_left', '-#front', highY, '#module_in', '#module_in', { beside: 'module_back_right', dashed: true });
    s.rect('module_front_left', '#front - #module_in', highY, '#module_in', '#module_in', { like: 'module_back_left', dashed: true });
    for (const [n, x, y] of [['back_right', -1, -1], ['front_right', 1, -1], ['back_left', -1, 1], ['front_left', 1, 1]]) {
      const [a, b] = [`${x < 0 ? '-' : ''}(#front - #wheel_in)`, `${y < 0 ? '-' : ''}(#frame_width / 2 - #wheel_in)`];
      s.point(`wheel_${n}`, a, b); s.at(`wheel_${n}`, a, b);
    }
    s.circle('ring', ['#hinge_x + #held_r * cos(#ramp) - #ring_off * sin(#ramp)', '0 in'], '#note_od');
    s.con('HORIZONTAL', 'ring.center', 'origin'); s.fromBack('ring.center', '#hinge_x + #held_r * cos(#ramp) - #ring_off * sin(#ramp)'); s.diameter('ring', '#note_od');
    s.circle('ring_hole', 'ring.center', '#note_od - 2 * #note_thick'); s.diameter('ring_hole', '#note_od - 2 * #note_thick');
    s.rect('floor_plate', '#lip_x', '-#plate_wide / 2', '#plate_end - #lip_x', '#plate_wide', { crosses: true });
    const wide = '(#plates_over - #plates_inside) / 2', long = '#arm_length * cos(#ramp)';
    s.rect('arm_plate_right', '#hinge_x', '-#plates_over / 2', long, wide, { crosses: true });
    s.rect('arm_plate_left', '#hinge_x', '#plates_inside / 2', long, wide, { beside: 'arm_plate_right' });
    s.rect('post_right', '#hinge_x - #post_long / 2', '-#posts_over / 2', '#post_long', '#post_thick', { crosses: true });
    s.rect('post_left', '#hinge_x - #post_long / 2', '#posts_over / 2 - #post_thick', '#post_long', '#post_thick', { beside: 'post_right' });
    return s;
  }
  // what isn't settled, in words under the side view: no sizes are made up for these
  function notes(L) {
    const s = L.sketch('OPEN - not settled', 'Front');
    ['NOT SETTLED (sizes marked GUESS in the variable list are not final either)',
      '1. Raised back rail (rail_back_OPEN): how it joins the back modules is not designed. Its height is a guess.',
      '2. Swerve module height (dashed boxes): measure ours. How low the motors hang is not known.',
      '3. Motors, gears, bearings, chain, wiring: none is drawn and no room is kept for them.',
    ].forEach((t, i) => s.text(`note${i}`, -20, -5 - 3 * i, 1.4, t));
    return s;
  }
  window.lowArm = { V, side, top, notes, SPOTS };
})();
