"""Writes the low arm's 3D files. Model axes: x = robot left, y = -forward, z = up. Inches."""
import math, sys, re
from pathlib import Path
OUT = Path(sys.argv[1]); F = {}
def n(v):
    s = f"{round(v,4):.4f}".rstrip("0").rstrip("."); s = "0" if s in ("-0","") else s
    return "0" if s == "0" else s + " inch"
def pt(*p): return "[" + ", ".join(n(v) for v in p) + "]"
def pts(l): return "[" + ", ".join(pt(*p) for p in l) + "]"
def fw(l): return [(-u, w) for u, w in l]            # (forward, up) -> (y, z)
ALU, STEEL, POLY = '6061-T6', '1018 steel', 'Polycarbonate" (density: 1200 kg/m3)'
def part(name, title, body, mat=ALU, color="#c9ccd1", made="made by laser", extra=""):
    m = f'material "{mat}"' if "density" not in mat else f'material "{mat}'
    F[name+".part"] = f'partdown 3\npart "{title}" {{\n  {m}\n  color "{color}"\n  {made}\n{extra}\n' + "\n".join("  "+l for l in body.strip("\n").split("\n")) + "\n}\n"
BASE = "frame base = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])"
STAND = "// rough: a stand-in at the real part's outside size, to be replaced by the maker's own file. "
TEAL, PURPLE, GOLD, GREEN, BLACK, BLUE, METAL = "#2cb5a5", "#8a80e6", "#e9b23c", "#35b35f", "#26282c", "#1f5fd6", "#c9ccd1"

# ---------- shared numbers
F["layout.part"] = '''partdown 3
// The numbers that more than one group of parts shares. It has no solid. x is the robot's left, -y its front, z is up.
part "Layout, shared sizes" {
  param frame_long = 26 inch in 24..32 inch "Frame, front to back"
  param frame_wide = 32 inch in 31..34 inch "Frame, side to side"
  param hinge_back = 8 inch in 7..9 inch "Hinge behind the robot's middle"
  param hinge_up = 3.135 inch in 3..4 inch "Hinge above the carpet"
}
'''
# ---------- stock and small bought parts
part("tube_2x1", "Box tube, 2 x 1 x 1/8", f'''
param length = 12 inch in 2..40 inch "Length"
// The tube lies along x with its 2 in side upright
sketch section on yz {{
  outline = rect(1 inch, 2 inch, corner: 0.06 inch) - rect(0.75 inch, 1.75 inch)
}}
tube = extrude(section, length, both: true)
// A row of #10 holes, 1 in apart, like the tube the team buys
let n_holes = floor((length - 1.5 inch) / 1 inch) + 1
sketch hole_plan on xz {{
  holes = repeat(circle(d: 0.196 inch), at: row(from: [-(n_holes - 1) * 0.5 inch, 0], to: [(n_holes - 1) * 0.5 inch, 0], count: n_holes))
}}
grid_holes = cut(hole_plan)
{BASE}''', made="made by saw then drill")
part("tube_side", "Side rail, 2 x 1 x 1/8", f'''
param length = 17.38 inch in 2..40 inch "Length"
// The tube lies along x with its 2 in side upright
sketch section on yz {{
  outline = rect(1 inch, 2 inch, corner: 0.06 inch) - rect(0.75 inch, 1.75 inch)
}}
tube = extrude(section, length, both: true)
// A row of #10 holes, 1 in apart, like the tube the team buys
let n_holes = floor((length - 1.5 inch) / 1 inch) + 1
sketch hole_plan on xz {{
  holes = repeat(circle(d: 0.196 inch), at: row(from: [-(n_holes - 1) * 0.5 inch, 0], to: [(n_holes - 1) * 0.5 inch, 0], count: n_holes))
}}
grid_holes = cut(hole_plan)
// The swerve module's clamp bolts go up through the tube
sketch clamp_plan on xy {{ holes = circle(d: 0.201 inch, center: [-8.5 inch, 0]) + circle(d: 0.201 inch, center: [-7 inch, 0]) + circle(d: 0.201 inch, center: [7 inch, 0]) + circle(d: 0.201 inch, center: [8.5 inch, 0]) }}
clamp_holes = cut(clamp_plan)
{BASE}''', made="made by saw then drill")
part("tube_front", "Front rail, 2 x 1 x 1/8", f'''
param length = 23.38 inch in 2..40 inch "Length"
// The tube lies along x with its 2 in side upright
sketch section on yz {{
  outline = rect(1 inch, 2 inch, corner: 0.06 inch) - rect(0.75 inch, 1.75 inch)
}}
tube = extrude(section, length, both: true)
// A row of #10 holes, 1 in apart, like the tube the team buys
let n_holes = floor((length - 1.5 inch) / 1 inch) + 1
sketch hole_plan on xz {{
  holes = repeat(circle(d: 0.196 inch), at: row(from: [-(n_holes - 1) * 0.5 inch, 0], to: [(n_holes - 1) * 0.5 inch, 0], count: n_holes))
}}
grid_holes = cut(hole_plan)
// The swerve module's clamp bolts go up through the tube
sketch clamp_plan on xy {{ holes = circle(d: 0.201 inch, center: [-11.5 inch, 0]) + circle(d: 0.201 inch, center: [-10 inch, 0]) + circle(d: 0.201 inch, center: [10 inch, 0]) + circle(d: 0.201 inch, center: [11.5 inch, 0]) }}
clamp_holes = cut(clamp_plan)
{BASE}''', made="made by saw then drill")
part("tube_corner", "Corner rail, 2 x 1 x 1/8", f'''
param length = 3.44 inch in 2..40 inch "Length"
// The tube lies along x with its 2 in side upright
sketch section on yz {{
  outline = rect(1 inch, 2 inch, corner: 0.06 inch) - rect(0.75 inch, 1.75 inch)
}}
tube = extrude(section, length, both: true)
// A row of #10 holes, 1 in apart, like the tube the team buys
let n_holes = floor((length - 1.5 inch) / 1 inch) + 1
sketch hole_plan on xz {{
  holes = repeat(circle(d: 0.196 inch), at: row(from: [-(n_holes - 1) * 0.5 inch, 0], to: [(n_holes - 1) * 0.5 inch, 0], count: n_holes))
}}
grid_holes = cut(hole_plan)
// The swerve module's clamp bolts go up through the tube
sketch clamp_plan on xy {{ holes = circle(d: 0.201 inch, center: [0.03 inch, 0]) + circle(d: 0.201 inch, center: [1.53 inch, 0]) }}
clamp_holes = cut(clamp_plan)
{BASE}''', made="made by saw then drill")
part("brace_tube", "Arm brace tube, 1 x 1 x 1/16", f'''
sketch section on yz {{ outline = rect(1 inch, 1 inch, corner: 0.04 inch) - rect(0.875 inch, 0.875 inch) }}
tube = extrude(section, 14.5 inch, both: true)
{BASE}''', made="made by saw")
part("brace_plug", "Brace tube plug, tapped 1/4-20", f'''
// Held in the tube's end by four #10 screws through the tube's sides, not drawn
sketch plan on xy {{ outline = rect(0.873 inch, 0.873 inch, corner: 0.03 inch) - circle(d: 0.201 inch) }}
plug = extrude(plan, 0.75 inch, down: true)
{BASE}''', color="#7d8188", made="made by saw then drill")
part("tube_plug", "Tube plug, 2 x 1 (stand-in)", f'''
{STAND}
sketch plan on xy {{ outline = rect(0.74 inch, 1.74 inch, corner: 0.05 inch) }}
plug = extrude(plan, 0.75 inch, down: true)
screw_holes = hole(plug.top, at: [[0, -0.5 inch], [0, 0], [0, 0.5 inch]], d: 0.194 inch)
{BASE}''', color="#7d8188", made='bought\n  designation "WCP-2067"')
part("screw", "Button head screw, #10-32", f'''
param length = 0.75 inch in 0.375..2 inch "Length under the head"
sketch shank_plan on xy {{ shank = circle(d: 0.186 inch) }}
shank = extrude(shank_plan, length, down: true)
sketch head_plan on xy {{ head = circle(d: 0.361 inch) }}
head = extrude(head_plan, 0.1 inch)
sketch socket_plan on head.top {{ socket = ngon(6, across: 0.125 inch) }}
socket = cut(socket_plan, depth: 0.06 inch)
rim = fillet(edges(head.top, head.sides), 0.05 inch)
frame seat = place(origin: [0, 0, 0], z: [0, 0, -1], x: [1, 0, 0])
{BASE}''', mat=STEEL, color="#3a3d42", made='bought\n  designation "#10-32 button head x {length:inch}"')
part("flat_screw", "Flat head screw, #10-32", f"""
param length = 0.625 inch in 0.375..2 inch "Length, head included"
sketch half on xz {{ half = polygon([[0, 0], [0.18 inch, 0], [0.078 inch, -0.1 inch], [0.078 inch, -length], [0, -length]]) }}
screw = revolve(half, axis: y)
sketch socket_plan on xy {{ socket = ngon(6, across: 0.125 inch) }}
socket = cut(socket_plan, depth: 0.06 inch)
frame seat = place(origin: [0, 0, 0], z: [0, 0, -1], x: [1, 0, 0])
{BASE}""", mat=STEEL, color="#3a3d42", made='bought\n  designation "#10-32 flat head x {length:inch}"')
part("hex_shaft", "Hex shaft, 1/2 in", f'''
param length = 16 inch in 1..18 inch "Length"
sketch section on yz {{ outline = ngon(6, across: 0.498 inch) - circle(d: 0.159 inch) }}
shaft = extrude(section, length, both: true)
{BASE}''', mat='7075-T6', color="#b9bdc4", made='made by saw')
part("spacer", "Hinge spacer", f'''
param length = 0.5 inch in 0.05..2 inch "Length"
param outer = 0.75 inch in 0.6..1.2 inch "Outside diameter"
sketch plan on yz {{ outline = circle(d: outer) - circle(d: 0.6 inch) }}
spacer = extrude(plan, length, both: true)
{BASE}''', mat='PA12', color=BLACK, made='made by print')
part("roller", "Roller", f'''
param across = 1.5 inch in 1..4 inch "Diameter"
param length = 14.4 inch in 6..16 inch "Length"
// A tube with a rubber sleeve and a hex hub at each end
sketch sleeve_plan on yz {{ sleeve = circle(d: across) - circle(d: across - 0.5 inch) }}
sleeve = extrude(sleeve_plan, length, both: true)
sketch hub_plan on yz(length / 2 - 0.5 inch) {{ hub = circle(d: across - 0.4 inch) - ngon(6, across: 0.504 inch) }}
hub = extrude(hub_plan, 0.45 inch)
far_hub = mirror(hub, across: yz)
{BASE}''', mat='Rubber on tube" (density: 1100 kg/m3)', color=GREEN, made='made by lathe' .replace("lathe","turn"))
part("pulley", "Belt pulley (stand-in)", f'''
{STAND}The teeth are left out.
param across = 1.1 inch in 0.7..2 inch "Diameter under the belt"
param width = 0.36 inch in 0.25..0.6 inch "Width"
param bore = 0.504 inch in 0.3..0.6 inch "Hex hole"
sketch rim_plan on yz {{ rim = circle(d: across) - ngon(6, across: bore) }}
rim = extrude(rim_plan, width, both: true)
sketch side_plan on yz(width / 2 - 0.03 inch) {{ side = circle(d: across + 0.14 inch) - ngon(6, across: bore) }}
side = extrude(side_plan, 0.03 inch)
far_side = mirror(side, across: yz)
{BASE}''', color=BLACK, made='bought\n  designation ""')
LOOP = '''let a = acos((r1 - r2) / centers)
let loop = formula(e, is: path([(r1 + e) * cos(a), (r1 + e) * sin(a)], line([centers + (r2 + e) * cos(a), (r2 + e) * sin(a)]), arc([centers + (r2 + e) * cos(a), -(r2 + e) * sin(a)], through: [centers + r2 + e, 0]), line([(r1 + e) * cos(a), -(r1 + e) * sin(a)]), arc([(r1 + e) * cos(a), (r1 + e) * sin(a)], through: [-r1 - e, 0])))'''
part("belt", "Timing belt", f'''
// rough: drawn as a smooth band, with no teeth. The distances are not yet matched to belts that are sold.
param centers = 2.6 inch in 1..12 inch "Between the pulleys"
param r1 = 0.55 inch in 0.3..2 inch "First pulley's radius"
param r2 = 0.55 inch in 0.3..2 inch "Second pulley's radius"
{LOOP}
sketch band_plan on yz {{ band = loop(0.09 inch) - loop(0.01 inch) }}
band = extrude(band_plan, 0.27 inch, both: true)
{BASE}''', mat='Rubber" (density: 1200 kg/m3)', color="#1b1c1f", made='bought\n  designation ""')
# motors
part("gearbox", "Planetary gearbox, 5:1 x 5:1 (stand-in)", f'''
{STAND}The output face lies on z = 0.
sketch body_plan on xy {{ body = rect(2.5 inch, 2.5 inch, corner: 0.2 inch) }}
body = extrude(body_plan, 2.9975 inch, down: true)
// Grooves between the stages
sketch groove_plan on xy(-1 inch) {{ groove = rect(2.7 inch, 2.7 inch) - rect(2.36 inch, 2.36 inch, corner: 0.2 inch) }}
groove = cut(groove_plan, depth: 0.06 inch)
second_groove = repeat(groove, count: 2, by: [0, 0, -1 inch])
motor_bore = hole(body.bottom, at: [0, 0], d: 0.8 inch, depth: 1.7 inch)
output = hole(body.top, at: [0, 0], d: 0.62 inch, depth: 0.9 inch)
screw_holes = hole(body.top, at: ring(center: [0, 0], d: 2 inch, count: 8), d: 0.194 inch, depth: 0.68 inch)
{BASE}''', color="#8d9299", made='bought\n  designation "WCP-1476 with 2 x WCP-1475"', extra="  mass 1.6 lb")

def maker(f, title, by, step, origin, z=(0,0,1), x=(1,0,0), density=None, extra=""):
    v=lambda a:"["+", ".join(str(c) for c in a)+"]"
    mat=f', material: ["{title}", {density}]' if density else ""
    F[f]=f'partdown 3\nassembly "{title}" {{\n  // {by}\'s own CAD file, with its shapes and sizes unchanged\n  use cad = assembly("{step}"{mat})\n  // Where it is mounted\n  frame base = place(origin: [{", ".join("0" if c==0 else f"{c} mm" for c in origin)}], z: {v(z)}, x: {v(x)})\n{extra}}}\n'
import json as _j, os
RHO=_j.load(open("rho.json")) if os.path.exists("rho.json") else {}
D=lambda k: RHO.get(k)
WCP,AXIS="West Coast Products",dict(z=(0,1,0),x=(0,0,1))
maker("kraken_x44.asm","Kraken X44",WCP,"wcp_0941.step",(0,0,0),density=D("x44"))
maker("kraken_x60.asm","Kraken X60",WCP,"wcp_0940.step",(0,0,31.242),density=D("x60"))
maker("bearing.asm","Flanged bearing, 1/2 hex","AndyMark","wcp_0783.step",(0,0,6.35),density=D("bearing"))
maker("collar.asm","Shaft collar, 1/2 hex",WCP,"wcp_0799.step",(0,0,0),**AXIS,density=D("collar"))
maker("sprocket_16.asm","Sprocket, #25, 16 teeth",WCP,"wcp_0558.step",(0,0,-1.5),z=(.5,.8660254,0),x=(0,0,1),density=D("s16"))
maker("battery.asm","Battery, 12 V",WCP,"wcp_1492.step",(0,10.54,-37.97),density=D("battery"))
maker("systemcore.asm","Systemcore","Limelight","systemcore.step",(0,0,0),density=D("systemcore"))
maker("radio.asm","Radio, VH-109",WCP,"vh_109_v1_5.step",(1.1,0,0),density=D("radio"))
maker("breaker.asm","Main breaker, 120 A","AndyMark","am_0282.step",(0,-4.83,0),z=(0,1,0),density=D("breaker"))
maker("pigeon.asm","Pigeon 2.0","CTRE","ctre_pigeon_2_0.step",(0,0,-5.98),density=D("pigeon"))
for hand,s in (("a",1),("b",-1)):
    x=("[0, 0, 1]","[0.342, 0, 0.9397]","[0.3907, 0, 0.9205]") if hand=="a" else ("[1, 0, 0]","[-0.342, 0, 0.9397]","[-0.3907, 0, 0.9205]")
    mat=f', material: ["SDS MK5n", {D("module")}]' if D("module") else ""
    F[f"swerve_{hand}.asm"]=f'''partdown 3
assembly "SDS MK5n swerve module, {hand.upper()}" {{
  // Swerve Drive Specialties' own CAD file, with its shapes and sizes unchanged, and its two motors
  use cad = assembly("sds_mk5n_{hand}.step"{mat})
  use drive = assembly("kraken_x60.asm")
  use steer = assembly("kraken_x44.asm")
  // The corner bolt, on top of the frame tube
  frame mount = place(origin: [-12.7 mm, 95.25 mm, {12.7*s} mm], z: [0, -1, 0], x: {x[0]})
  frame drive_seat = place(origin: [-160.452 mm, 116.682 mm, {55.448*s} mm], z: [0, 1, 0], x: {x[1]})
  frame steer_seat = place(origin: [-144.526 mm, 116.682 mm, {105*s} mm], z: [0, 1, 0], x: {x[2]})
  joint drive_joint = fixed(drive_seat, drive.base, same_way: true)
  joint steer_joint = fixed(steer_seat, steer.base, same_way: true)
}}
'''

# ---------- arm, drawn level, its hinge at the origin
ARMP = [(-1.3,-1.25),(1.3,-1.25),(6,-3.7),(10.8,-4.8),(12.2,-4.95),(16.6,-5.45),(17.6,-4.6),(17.6,.4),(17,1),(15.9,1),(5,1.25),(-1.3,1.25)]
FU, FL, SU, SL, FM, SM = (11.5,-.5),(11.5,-4.1),(16.5,0),(16.5,-4.6),(8.9,0),(14,0)
PIN_H=(1.45*math.cos(math.radians(35)),1.45*math.sin(math.radians(35)))
PIN_A=[(1.45*math.cos(math.radians(35-a_)),1.45*math.sin(math.radians(35-a_))) for a_ in (11,60)]
BRACE=[(12.55,.6),(13.9,-4.3)]
def ring3(c): return [(c[0]+.6875,c[1]),(c[0]-.6875,c[1]),(c[0],c[1]-.6875)]
part("arm_plate", "Arm plate, 1/4 in", f'''
param thick = 0.25 inch in 0.1875..0.375 inch "Thickness"
// why: whole from the hinge to the cross tube, where it bends hardest (the lead's choice)
sketch plan on yz {{
  outline = polygon({pts(fw(ARMP))}, corner: 0.35 inch)
}}
plate = extrude(plan, thick)
// Bearings of the hinge and of the four rollers
sketch bearing_plan on plate.right {{
  bores = repeat(circle(d: 1.125 inch), at: {pts(fw([(0,0),FU,FL,SU,SL]))})
}}
bearing_bores = cut(bearing_plan)
// The sprocket's plate bolts on here
ring_holes = hole(plate.right, at: ring(center: [0, 0], d: 2 inch, count: 4, start: 45 deg), d: 0.196 inch)
tube_holes = hole(plate.right, at: {pts(fw([(6.1,0),(6.6,0),(7.1,0)]))}, d: 0.196 inch)
// One 1/4-20 bolt for each brace tube, above and below the note
brace_holes = hole(plate.right, at: {pts(fw(BRACE))}, d: 0.257 inch)
// The arm pin holds the arm here, down at 11 degrees and raised at 60
pin_holes = hole(plate.right, at: {pts(fw(PIN_A))}, d: 0.406 inch)
// Three screws for each motor, two of them opposite each other
feed_motor_holes = hole(plate.right, at: {pts(fw(ring3(FM)))}, d: 0.196 inch, countersink_d: 0.375 inch)
shooter_motor_holes = hole(plate.right, at: {pts(fw(ring3(SM)))}, d: 0.196 inch, countersink_d: 0.375 inch)
sketch pilot_plan on plate.right {{ pilots = repeat(circle(d: 0.75 inch), at: {pts(fw([FM,SM]))}) }}
motor_pilots = cut(pilot_plan)
// Round holes that save weight between the rollers
sketch light_plan on plate.right {{
  a = circle(d: 2 inch, center: {pt(-8.5,-2.4)})
  b = circle(d: 1.5 inch, center: {pt(-11.4,-2.3)})
  c = circle(d: 2 inch, center: {pt(-14,-2.4)})
  d = circle(d: 1.6 inch, center: {pt(-16.35,-2.25)})
}}
light_holes = cut(light_plan)
frame tube_out = axis(tube_holes, at: plate.right)
frame tube_in = axis(tube_holes, at: plate.left)
frame brace_out = axis(brace_holes, at: plate.right)
frame ring_out = axis(ring_holes, at: plate.right)
frame feed_out = axis(feed_motor_holes, at: plate.right)
frame shooter_out = axis(shooter_motor_holes, at: plate.right)
{BASE}''', color=TEAL, extra='  or made by waterjet, material "6061-T6"')
part("ring_plate", "Sprocket spacer plate, 1/4 in", f'''
sketch plan on yz {{ outline = circle(d: 2.5 inch) - circle(d: 1.25 inch) }}
plate = extrude(plan, 0.25 inch)
holes = hole(plate.right, at: ring(center: [0, 0], d: 2 inch, count: 4, start: 45 deg), d: 0.196 inch)
{BASE}''', color=TEAL)
def sprocket(name, title, teeth, code, pr, extra_, bore):
    part(name, title, f'''
{STAND}
let pitch_r = {pr:.4f} inch
sketch plan on yz {{
  disc = circle(r: pitch_r + 0.06 inch)
  gaps = spin(circle(d: 0.14 inch, center: [pitch_r, 0]), count: {teeth})
  outline = disc - gaps - {bore}
}}
sprocket = extrude(plan, 0.118 inch)
{extra_}
{BASE}''', color="#9ba0a7" , mat=ALU if teeth>20 else STEEL, made=f'bought\n  designation "{code}"')
pr = lambda t: .125/math.sin(math.pi/t)
sprocket("sprocket_54", "Sprocket, #25, 54 teeth (stand-in)", 54, "WCP-1995", pr(54), 'holes = hole(sprocket.right, at: ring(center: [0, 0], d: 2 inch, count: 4, start: 45 deg), d: 0.196 inch)\nframe ring_out = axis(holes, at: sprocket.right)\nsketch light_plan on sprocket.right { lights = spin(circle(d: 0.6 inch, center: [1.55 inch, 0]), count: 8) }\nlight_holes = cut(light_plan)', "circle(d: 1.25 inch)")

A = []   # assembly text builder
class Asm:
    def __init__(s, title): s.t=[f'partdown 3',f'assembly "{title}" {{']; s.uses=[]; s.k=0
    def use(s, id, f, **kw):
        a="".join(f", {k}: {v}" for k,v in kw.items()); kind="assembly" if f.endswith("asm") else "part"
        s.t.append(f'  use {id} = {kind}("{f}"{a})')
    def put(s, id, o, z=(0,0,1), x=(1,0,0), base="base"):
        d=lambda v:"["+", ".join(str(round(c,6)).rstrip("0").rstrip(".") if c%1 else str(int(c)) for c in v)+"]"
        s.t.append(f'  frame {id}_at = place(origin: {pt(*o)}, z: {d(z)}, x: {d(x)})')
        s.t.append(f'  joint {id}_seat = fixed({id}_at, {id}.{base}, same_way: true)')
    def add(s, id, f, o, z=(0,0,1), x=(1,0,0), **kw): s.use(id,f,**kw); s.put(id,o,z,x)
    def screws(s, id, at, length, count):
        s.use(id,"screw.part",length=n(length),copies=count); s.t.append(f'  joint {id}_seat = fixed({at}, {id}.seat)')
    def flats(s, id, at, length, count):
        s.use(id,"flat_screw.part",length=n(length),copies=count); s.t.append(f'  joint {id}_seat = fixed({at}, {id}.seat)')
    def c(s, t): s.t.append("\n  // "+t)
    def line(s,t): s.t.append("  "+t)
    def done(s, f): F[f]="\n".join(s.t)+"\n}\n"
L, R = (1,0,0), (-1,0,0)
def turn_x(ang):      # a yz-drawn part turned so that its +y runs at `ang` in the (y, z) plane
    return dict(z=(0,-math.sin(ang),math.cos(ang)), x=(1,0,0))
def belt(a, id, x, p, q, r1=.55, r2=.55):
    dy, dz = -(q[0]-p[0]), q[1]-p[1]; c=math.hypot(dy,dz)
    a.add(id,"belt.part",(x,-p[0],p[1]),**turn_x(math.atan2(dz,dy)),centers=n(c),r1=n(r1),r2=n(r2))

a = Asm("Arm")
a.c("Two side plates, with the tube between them")
a.add("plate_left","arm_plate.part",(7.25,0,0)); a.add("plate_right","arm_plate.part",(-7.25,0,0),x=R,mirror="yz")
a.add("cross_tube","tube_2x1.part",(0,-6.6,0),z=(0,1,0),x=(1,0,0),length=n(14.5))
a.add("plug_left","tube_plug.part",(7.25,-6.6,0),z=L,x=(0,0,1)); a.add("plug_right","tube_plug.part",(-7.25,-6.6,0),z=R,x=(0,0,1))
a.screws("tube_screws_left","plate_left.tube_out",.75,3); a.screws("tube_screws_right","plate_right.tube_out",.75,3)
a.c("Two light tubes near the rollers, so a hit from the side cannot fold the plates")
for k,p in zip(("top","bottom"),BRACE):
    a.add(f"brace_{k}","brace_tube.part",(0,-p[0],p[1]))
    a.add(f"brace_plug_{k}_left","brace_plug.part",(7.25,-p[0],p[1]),z=L,x=(0,1,0)); a.add(f"brace_plug_{k}_right","brace_plug.part",(-7.25,-p[0],p[1]),z=R,x=(0,1,0))
for s in ("left","right"):
    a.use(f"brace_bolts_{s}","cap_screw.part",copies=2); a.line(f"joint brace_bolts_{s}_seat = fixed(plate_{s}.brace_out, brace_bolts_{s}.under_head)")
a.c("The sprocket that turns the arm")
a.add("sprocket_plate","ring_plate.part",(7.5,0,0)); a.add("sprocket","sprocket_54.part",(7.75,0,0))
a.screws("sprocket_screws","sprocket.ring_out",.75,4)
def rolls(a,id,at,od,drive):
    a.add(id,"roller.part",(0,-at[0],at[1]),across=n(od))
    a.add(id+"_shaft","hex_shaft.part",(0,-at[0],at[1]),length=n(15.9))
    a.add(id+"_bearing_left","bearing.asm",(7.5,-at[0],at[1]),z=L,x=(0,1,0)); a.add(id+"_bearing_right","bearing.asm",(-7.5,-at[0],at[1]),z=R,x=(0,1,0))
    for s,name in ((1,"left"),(-1,"right")):
        if drive==s: a.add(f"{id}_pulley","pulley.part",(s*7.76,-at[0],at[1]))
        else: a.add(f"{id}_collar_{name}","collar.asm",(s*7.7,-at[0],at[1]))
a.c("Feed rollers. The upper one is driven, the lower one turns freely")
rolls(a,"feed_upper",FU,1.5,1); rolls(a,"feed_lower",FL,1.5,0)
a.c("Shooter rollers, each with its own motor")
rolls(a,"shooter_upper",SU,2.5,1); rolls(a,"shooter_lower",SL,2.5,-1)
def motor(a,id,x,at,s): 
    a.add(id,"kraken_x44.asm",(x,-at[0],at[1]),z=(s,0,0),x=(0,-s,0))
    a.add(id+"_pulley","pulley.part",(x+s*.51,-at[0],at[1]),bore=n(.375))
motor(a,"feed_motor",7.25,FM,1); motor(a,"shooter_motor_upper",7.25,SM,1); motor(a,"shooter_motor_lower",-7.25,SM,-1)
belt(a,"feed_belt",7.76,FM,FU); belt(a,"shooter_belt_upper",7.76,SM,SU); belt(a,"shooter_belt_lower",-7.76,SM,SL)
a.flats("feed_motor_screws","plate_left.feed_out",.4375,3); a.flats("shooter_screws_upper","plate_left.shooter_out",.4375,3); a.flats("shooter_screws_lower","plate_right.shooter_out",.4375,3)
a.line("frame pivot = place(origin: [0, 0, 0], z: [-1, 0, 0], x: [0, 1, 0])")
a.done("arm.asm")

# ---------- hinge and arm drive, the hinge at the origin
HX, HZ = -8, 3.135; H=lambda x,z:(x-HX,z-HZ)
c=4.0959; g=(c*math.cos(math.radians(29.5)),c*math.sin(math.radians(29.5)))
HP=[H(-13,1.75),H(-13,6.8),H(-10.9,6.8),(1.2,3.45),(4.95,3.45),(4.95,1.3),(7.55,.6),(7.55,-1.35),(4.3,-1.35),(4.3,-2.45),(-1.4,-2.45),(-2.2,-1.385)]
STAND_AT=[H(-11.72,6.5),H(-11.72,4.985),H(-11.72,2.6)]; IR=H(-10.9,3.1); IM=H(-10.9,5.55)
def rot(p,a): a=math.radians(a); return (p[0]*math.cos(a)-p[1]*math.sin(a), p[0]*math.sin(a)+p[1]*math.cos(a))
sl=(-3.7+1.25)/4.7; nn=math.hypot(1,sl)
LOW=rot((2.1+.1875*sl/nn,-1.25+sl*.8-.1875/nn),11); HIGH=rot((2.9,1.25+.1875),114)
ang=29.5+math.degrees(math.acos((pr(54)-pr(16))/c)); nv=(math.cos(math.radians(ang)),math.sin(math.radians(ang))); tv=(nv[1],-nv[0])
IDL=tuple(pr(54)*nv[i]+2.42*tv[i]+(.115+.255)*nv[i] for i in (0,1))
col=lambda x,z0:[H(x,z0+d) for d in (-.5,0,.5)]
# hard stops: a block whose top face the arm plate lands on. s = distance along the arm where it lands
def block_at(face, s0, s1, a, deep=1.1):          # face(s) -> arm point; returns the block's frame origin, its down direction and along direction
    p0,p1=rot(face(s0),a),rot(face(s1),a); L_=math.hypot(p1[0]-p0[0],p1[1]-p0[1]); al=((p1[0]-p0[0])/L_,(p1[1]-p0[1])/L_)
    return p0,al,L_
lo=block_at(lambda s:(s,-1.25+sl*(s-1.3)),2.9,3.7,11); hi=block_at(lambda s:(s,1.25),2.15,2.95,114)
def in_block(b,side,u,v): # u along the face, v into the block
    p,al,_=b; dn=(al[1]*side,-al[0]*side); return (p[0]+al[0]*u+dn[0]*v, p[1]+al[1]*u+dn[1]*v)
BOLTS=[(.4,.35),(.4,1.15)]
HIGHB=[in_block(hi,-1,*q_) for q_ in BOLTS]
# the chain cover: a taut outline round the big sprocket, the small one with its screws, and the tightener
def hull_of(circles):
    P=sorted({(round(x+r_*math.cos(math.radians(a_)),4),round(y+r_*math.sin(math.radians(a_)),4)) for x,y,r_ in circles for a_ in range(0,360,8)})
    cr=lambda o,a_,b_:(a_[0]-o[0])*(b_[1]-o[1])-(a_[1]-o[1])*(b_[0]-o[0]); out=[]
    for S in (P,P[::-1]):
        h_=[]
        for p in S:
            while len(h_)>1 and cr(h_[-2],h_[-1],p)<=0: h_.pop()
            h_.append(p)
        out+=h_[:-1]
    return out
RIM=lambda d_:hull_of([(0,0,2.32+d_),(*g,1.22+d_),(*IDL,.42+d_)])
BOSS=[(-2.40,-.87),(-1.46,2.09),(1.1,3.0),(2.79,-.81)]
print("blocks",lo,hi,"pin",PIN_H,PIN_A)
PINB=[(PIN_H[0]-math.sin(math.radians(35))*q_,PIN_H[1]+math.cos(math.radians(35))*q_) for q_ in (-.45,.45)]
part("hinge_plate", "Hinge plate, 1/4 in", f'''
param thick = 0.25 inch in 0.1875..0.375 inch "Thickness"
// Its tail also carries the raised back rail and the intake roller. The tail is new: the 2D sketch had nothing holding those
sketch plan on yz {{ outline = polygon({pts(fw(HP))}, corner: 0.3 inch) }}
plate = extrude(plan, thick)
// The hinge shaft does not turn, so its hole is a hexagon
sketch shaft_plan on plate.right {{ hex = ngon(6, across: 0.504 inch) }}
shaft_hole = cut(shaft_plan)
sketch bore_plan on plate.right {{ bores = repeat(circle(d: 1.125 inch), at: {pts(fw([g,IR]))}) }}
bearing_bores = cut(bore_plan)
gearbox_holes = hole(plate.right, at: {pts(fw([(g[0]+math.cos(math.radians(t)),g[1]+math.sin(math.radians(t))) for t in (45,90,225,315)]))}, d: 0.196 inch)
tube1_holes = hole(plate.right, at: [[-3.6 inch, 0.115 inch]], d: 0.196 inch)
low_stop_holes = hole(plate.right, at: [[-3.6 inch, -0.385 inch], [-3.6 inch, -0.885 inch]], d: 0.196 inch)
tube2_holes = hole(plate.right, at: {pts(fw(col(-.9,2.75)))}, d: 0.196 inch)
back_rail_holes = hole(plate.right, at: {pts(fw(col(-12.5,5)))}, d: 0.196 inch)
corner_rail_holes = hole(plate.right, at: {pts(fw(col(-12.5,2.75)))}, d: 0.196 inch)
floor_holes = hole(plate.right, at: {pts(fw([H(-3.4,2.2),H(-3.4,2.9)]))}, d: 0.196 inch)
// Tapped 1/4-20, for the high stop block
stop_holes = hole(plate.right, at: {pts(fw(HIGHB))}, d: 0.201 inch)
// Tapped #10-32, for the chain cover
cover_holes = hole(plate.right, at: {pts(fw(BOSS))}, d: 0.159 inch)
// The arm pin goes through here
pin_hole = hole(plate.right, at: {pt(-PIN_H[0],PIN_H[1])}, d: 0.39 inch)
// Tapped #10-32, for the block that backs up the pin on the right side
pin_block_holes = hole(plate.right, at: {pts(fw(PINB))}, d: 0.159 inch)
motor_plate_holes = hole(plate.right, at: {pts(fw(STAND_AT))}, d: 0.196 inch)
sketch shaft_end_plan on plate.right {{ end = circle(d: 0.5 inch, center: {pt(-IM[0],IM[1])}) }}
// Room for the end of the intake motor's shaft
shaft_end_hole = cut(shaft_end_plan)
// The chain tightener's bolt slides in this slot
sketch slot_plan on plate.right {{ slot = slot(from: {pt(-(IDL[0]-.15*nv[0]),IDL[1]-.15*nv[1])}, to: {pt(-(IDL[0]+.15*nv[0]),IDL[1]+.15*nv[1])}, width: 0.196 inch) }}
tightener_slot = cut(slot_plan)
''' + "\n".join(f"frame {k}_{s} = axis({k}_holes, at: plate.{f})" for k in ("gearbox","tube1","tube2","back_rail","corner_rail","floor","stop","motor_plate") for s,f in (("pos","right"),("neg","left"))) + f"\n{BASE}", color=PURPLE, extra='  or made by waterjet, material "6061-T6"')
part("gearbox_shim", "Gearbox shim, 1/16 in", f'''
// Room for the bearing's flange behind the gearbox
sketch plan on yz {{ outline = rect(2.5 inch, 2.5 inch, corner: 0.2 inch) - circle(d: 1.25 inch) - repeat(circle(d: 0.196 inch), at: ring(center: [0, 0], d: 2 inch, count: 8)) }}
shim = extrude(plan, 0.0625 inch)
{BASE}''')
part("stop_low", "Low stop, backed by a frame tube", f'''
// The arm plate lands on the lip. The body beside it bolts through the hinge plate into the end of the frame tube
sketch body_plan on yz(0.33 inch) {{ outline = polygon({pts(fw([(3.15,-.3),(3.35,-.1),(4.1,-.1),(4.1,-2.4),(3.15,-2.4)]))}) }}
body = extrude(body_plan, 0.45 inch)
sketch lip_plan on yz {{ lip = polygon({pts(fw([lo[0],in_block(lo,1,.8,0),(4.1,-2.4),(3.15,-2.4),(3.15,lo[0][1]+.0295)]))}) }}
lip = extrude(lip_plan, 0.4 inch)
screw_holes = hole(body.left, at: [[0, -3.6 inch, -0.385 inch], [0, -3.6 inch, -0.885 inch]], d: 0.196 inch, countersink_d: 0.38 inch)
frame screw_in = axis(screw_holes, at: body.left)
{BASE}''', color="#50545b", made="made by mill")
part("stop_high", "High stop, backed by the back rail", f'''
// The arm plate lands on the front end. The back end stands against the raised back rail, and two bolts hold it in place
sketch side_view on yz {{ outline = polygon({pts(fw([hi[0],in_block(hi,-1,.8,0),(-4.0,in_block(hi,-1,.8,0)[1]-(4.0+in_block(hi,-1,.8,0)[0])*.4452),(-4.0,hi[0][1]-(4.0+hi[0][0])*.4452)]))}) }}
block = extrude(side_view, 0.75 inch)
bolt_holes = hole(block.left, at: {pts([(0,-u,w) for u,w in HIGHB])}, d: 0.257 inch, counterbore_d: 0.385 inch, counterbore_depth: 0.26 inch)
frame bolt_seat = axis(bolt_holes, at: block.left)
{BASE}''', color="#50545b", made="made by saw then drill")
part("cap_screw", "Socket head screw, 1/4-20 x 3/4", f'''
// Drawn at the size of the tapped hole
sketch shank_plan on xy(-0.25 inch) {{ shank = circle(d: 0.2 inch) }}
shank = extrude(shank_plan, 0.74 inch, down: true)
sketch head_plan on xy {{ head = circle(d: 0.375 inch) }}
head = extrude(head_plan, 0.25 inch, down: true)
sketch socket_plan on xy {{ socket = ngon(6, across: 0.1875 inch) }}
socket = cut(socket_plan, depth: 0.12 inch)
frame seat = place(origin: [0, 0, 0], z: [0, 0, -1], x: [1, 0, 0])
{BASE}''', mat=STEEL, color="#3a3d42", made='bought\n  designation "1/4-20 x 3/4 socket head"')
F["cap_screw.part"]=F["cap_screw.part"].replace("  frame seat =","  frame under_head = place(origin: [0, 0, -0.25 inch], z: [0, 0, -1], x: [1, 0, 0])\n  frame seat =")
part("chain_cover", "Chain cover", f'''
// A thin wall toward the arm and a rim all round, printed in one piece. It fills the slot between the plates
sketch wall_plan on yz {{ wall = polygon({pts(fw(RIM(.09)))}) + repeat(circle(d: 0.42 inch), at: {pts(fw(BOSS))}) }}
body = extrude(wall_plan, 0.445 inch)
sketch room_plan on yz(0.445 inch) {{ room = polygon({pts(fw(RIM(0)))}) - repeat(circle(d: 0.42 inch), at: {pts(fw(BOSS))}) }}
room = cut(room_plan, depth: 0.395 inch)
// Shallow pockets for a tube screw's head and the intake bearing's flange
sketch pocket_plan on yz(0.445 inch) {{ pockets = circle(d: 0.44 inch, center: [-3.6 inch, 0.115 inch]) + circle(d: 1.29 inch, center: [2.9 inch, -0.035 inch]) }}
pockets = cut(pocket_plan, depth: 0.12 inch)
// The arm's sprocket plate and the small sprocket's hub turn in these
sketch hub_plan on yz {{ hubs = circle(d: 2.66 inch) + circle(d: 0.9 inch, center: {pt(-g[0],g[1])}) }}
hub_holes = cut(hub_plan, both: true)
screw_holes = hole(body.left, at: {pts([(0,-u,w) for u,w in BOSS])}, d: 0.2 inch, countersink_d: 0.38 inch)
frame screw_in = axis(screw_holes, at: body.left)
{BASE}''', mat="PETG", color="#e8c53a", made="made by print(walls: 4, infill: 40)")
part("pin_block", "Arm pin block", f'''
// Fills the gap between the plates, so that the pin is cut across and not bent
sketch plan on yz {{ outline = polygon({pts(fw([(PIN_H[0]+a_*math.cos(math.radians(35))-b_*math.sin(math.radians(35)),PIN_H[1]+a_*math.sin(math.radians(35))+b_*math.cos(math.radians(35))) for a_,b_ in ((.4,-.7),(.4,.7),(-.4,.7),(-.4,-.7))]))}, corner: 0.1 inch) }}
block = extrude(plan, 0.46 inch)
pin_hole = hole(block.left, at: {pt(0,-PIN_H[0],PIN_H[1])}, d: 0.39 inch)
screw_holes = hole(block.left, at: {pts([(0,-u,w) for u,w in PINB])}, d: 0.196 inch, countersink_d: 0.38 inch)
frame screw_in = axis(screw_holes, at: block.left)
{BASE}''', color=PURPLE, made="made by saw then drill")
part("arm_pin", "Arm pin, 3/8 quick release", f'''
// rough: a stand-in for a bought ball-lock pin with a 1 in grip
sketch shank_plan on xy {{ shank = circle(d: 0.375 inch) }}
shank = extrude(shank_plan, 1.25 inch, down: true)
sketch head_plan on xy {{ head = circle(d: 0.7 inch) }}
head = extrude(head_plan, 0.55 inch)
rim = fillet(edges(head.top, head.sides), 0.1 inch)
{BASE}''', mat=STEEL, color="#e23b2e", made='bought\n  designation "3/8 in ball-lock pin, 1 in grip"')
part("stop_pin", "Arm stop", f'''
param length = 0.75 inch in 0.25..2 inch "Length"
sketch plan on yz {{ outline = circle(d: 0.375 inch) - circle(d: 0.194 inch) }}
pin = extrude(plan, length, both: true)
{BASE}''', mat=STEEL, color="#50545b", made='bought\n  designation "3/8 in spacer, #10-32"')
part("idler_bearing", "Tightener bearing, 3/16 x 1/2 (stand-in)", f'''
{STAND}
sketch plan on yz {{ outline = circle(d: 0.5 inch) - circle(d: 0.19 inch) }}
ring = extrude(plan, 0.196 inch, both: true)
{BASE}''', mat=STEEL, color="#aeb3ba", made='bought\n  designation "R3-2RS"')
part("chain", "Roller chain, #25, 70 links", f'''
// rough: the side plates are drawn as two smooth bands, and only the straight stretches have rollers
param centers = {c} inch in 3..6 inch "Between the sprockets"
let r1 = {pr(54):.4f} inch
let r2 = {pr(16):.4f} inch
{LOOP}
sketch near_plan on yz(0.075 inch) {{ band = loop(0.11 inch) - loop(-0.11 inch) }}
near_side = extrude(near_plan, 0.045 inch)
far_side = mirror(near_side, across: yz)
let run = sqrt(centers * centers - (r1 - r2) * (r1 - r2))
let along = [sin(a), -cos(a)]
sketch roller_plan on yz {{
  upper = repeat(circle(d: 0.13 inch), at: plot(t, from: 0.25, to: 0.85, count: 10, at: [r1 * cos(a) + run * t * sin(a), r1 * sin(a) - run * t * cos(a)]))
  lower = mirror(upper, across: x)
}}
rollers = extrude(roller_plan, 0.2 inch, both: true)
{BASE}''', mat=STEEL, color="#6f747b", made='bought\n  designation "#25 chain, 70 links"')

h = Asm("Hinge and arm drive")
h.c("Two plates that carry the hinge, the back rail and the intake roller")
h.add("plate_left","hinge_plate.part",(8,0,0)); h.add("plate_right","hinge_plate.part",(-8.25,0,0))
h.c("The hinge shaft stands still. Collars inside the arm plates keep the arm from sliding")
h.add("shaft","hex_shaft.part",(0,0,0),length=n(16.5))
h.add("collar_left","collar.asm",(7.05,0,0)); h.add("collar_right","collar.asm",(-7.05,0,0))
h.add("spacer_left","spacer.part",(7.75,0,0),length=n(.49)); h.add("spacer_right","spacer.part",(-7.75,0,0),length=n(.49))
h.add("hinge_bearing_left","bearing.asm",(7.25,0,0),z=R,x=(0,1,0)); h.add("hinge_bearing_right","bearing.asm",(-7.25,0,0),z=L,x=(0,1,0))
h.c("Motor, gearbox and chain")
G=(-g[0],g[1])
h.add("shim","gearbox_shim.part",(8.25,*G)); h.add("gearbox","gearbox.part",(8.3125,*G),z=R,x=(0,1,0)); h.add("motor","kraken_x60.asm",(11.31,*G),z=R,x=(0,1,0))
h.add("drive_bearing","bearing.asm",(8.25,*G),z=L,x=(0,1,0)); h.add("drive_shaft","hex_shaft.part",(8.09,*G),length=n(1.1))
h.add("drive_sprocket","sprocket_16.asm",(7.75,*G))
h.add("chain","chain.part",(7.809,0,0),**turn_x(math.pi-math.radians(29.5)))
h.add("tightener","idler_bearing.part",(7.809,-IDL[0],IDL[1]))
h.add("tightener_spacer","spacer.part",(7.955,-IDL[0],IDL[1]),length=n(.09)) if False else None
h.screws("gearbox_screws","plate_left.gearbox_neg",.875,4)
h.c("Solid stop blocks at 11 and 114 degrees, on both sides")
for s,x in (("left",1),("right",-1)):
    kw=dict(x=L) if x>0 else dict(x=R,mirror="yz")
    h.add(f"stop_low_{s}","stop_low.part",(x*7.22,0,0),**kw); h.add(f"stop_high_{s}","stop_high.part",(x*7.25,0,0),**kw)
    h.flats(f"stop_low_screws_{s}",f"stop_low_{s}.screw_in",1.25,2)
    h.use(f"stop_bolts_high_{s}","cap_screw.part",copies=2); h.line(f"joint stop_bolts_high_{s}_seat = fixed(stop_high_{s}.bolt_seat, stop_bolts_high_{s}.seat)")
h.c("A block that backs up the arm pin, on the right side only")
h.add("pin_block","pin_block.part",(-7.54,0,0),x=R,mirror="yz")
h.flats("pin_block_screws","pin_block.screw_in",.625,2)
h.c("A cover keeps fingers out of the chain and both sprockets")
h.add("chain_cover","chain_cover.part",(7.55,0,0))
h.flats("cover_screws","chain_cover.screw_in",.625,4)
h.c("Frame tubes from the hinge plates to the side rails")
for s,x in (("left",1),("right",-1)):
    for i,fx in ((1,-4.4),(2,-.9)):
        o=(x*11.625,-fx-8,2.75-HZ); h.add(f"tube{i}_{s}","tube_2x1.part",o,length=n(6.75))
        h.add(f"plug{i}_{s}","tube_plug.part",(x*8.25,o[1],o[2]),z=(-x,0,0),x=(0,1,0))
        h.add(f"plug{i}_{s}_rail","tube_plug.part",(x*15,o[1],o[2]),z=(x,0,0),x=(0,1,0))
        h.screws(f"tube{i}_screws_{s}",f"plate_{s}.tube{i}_{'neg' if x>0 else 'pos'}",.75,1 if i==1 else 3)
h.c("The raised back rail, and the short rails that hold the back swerve modules")
h.add("back_rail","tube_2x1.part",(0,4.5,5-HZ),length=n(16))
for s,x in (("left",1),("right",-1)):
    h.add(f"corner_rail_{s}","tube_corner.part",(x*9.97,4.5,2.75-HZ),x=(x,0,0))
    h.add(f"back_plug_{s}","tube_plug.part",(x*8,4.5,5-HZ),z=(x,0,0),x=(0,1,0)); h.add(f"corner_plug_{s}","tube_plug.part",(x*8.25,4.5,2.75-HZ),z=(-x,0,0),x=(0,1,0))
    out,inn=("pos","neg") if x>0 else ("neg","pos")
    h.screws(f"back_screws_{s}",f"plate_{s}.back_rail_{out}",.75,3); h.screws(f"corner_screws_{s}",f"plate_{s}.corner_rail_{inn}",.75,3)
h.done("hinge.asm")

# ---------- floor and intake, same origin as the robot
fz=lambda x:.436+(x+4)*1.15/5.914                 # middle of the floor plate
part("floor_plate", "Floor plate, 1/8 in", f'''
param wide = 14 inch in 12..14.25 inch "Width"
// The note slides up this at 11 degrees
sketch side_view on yz {{ sheet = polygon({pts([(4,fz(-4)-.0637),(4,fz(-4)+.0637),(-1.914,1.586+.0637),(-1.914,1.586-.0637)])}) }}
sheet = extrude(side_view, wide, both: true)
// Edges folded down, so that the thin sheet does not sag
sketch edge_view on yz(wide / 2 - 0.125 inch) {{ fold = polygon({pts([(2.6,fz(-2.6)),(2.3,fz(-2.3)-.4),(-1.7,fz(1.7)-.4),(-1.9,fz(1.9))])}) }}
fold = extrude(edge_view, 0.125 inch)
far_fold = mirror(fold, across: yz)
{BASE}''', made="made by laser then bend", extra='  or made by laser then bend, material "Polycarbonate" (density: 1200 kg/m3)')
part("floor_carrier", "Floor carrier, 1/8 in", f'''
// One bent strip under the floor, screwed to both hinge plates
sketch strip_plan on xy(0.25 inch) {{ strip = rect(16.75 inch, 1 inch, center: [0, 3.4 inch]) }}
strip = extrude(strip_plan, 0.12 inch)
sketch side_plan on yz(8.255 inch) {{ side = polygon([[2.9 inch, 0.25 inch], [3.9 inch, 0.25 inch], [3.8 inch, 3.25 inch], [3 inch, 3.25 inch]], corner: [0, 0, 0.2 inch, 0.2 inch]) }}
side = extrude(side_plan, 0.12 inch)
far_side = mirror(side, across: yz)
sketch hole_plan on yz {{ holes = repeat(circle(d: 0.196 inch), at: [[3.4 inch, 2.2 inch], [3.4 inch, 2.9 inch]]) }}
side_holes = cut(hole_plan)
{BASE}''', color=GOLD, made="made by laser then bend")
MP=[(-11.95,2.3),(-10.1,2.3),(-9.95,3.6),(-9.95,6.3),(-10.5,6.75),(-11.95,6.75)]
part("intake_motor_plate", "Intake motor plate, 1/4 in", f'''
sketch plan on yz {{ outline = polygon({pts(fw(MP))}, corner: 0.25 inch) }}
plate = extrude(plan, 0.25 inch)
sketch bore_plan on plate.right {{ bore = circle(d: 1.125 inch, center: {pt(10.9,3.1)}) + circle(d: 0.75 inch, center: {pt(10.9,5.55)}) }}
bores = cut(bore_plan)
motor_holes = hole(plate.right, at: {pts(fw([(-10.9+.6875*x,5.55+.6875*z) for x,z in ((1,0),(-1,0),(0,-1))]))}, d: 0.196 inch, countersink_d: 0.375 inch)
post_holes = hole(plate.left, at: {pts([(0,-(x+HX),z+HZ) for x,z in STAND_AT])}, d: 0.196 inch, countersink_d: 0.38 inch)
frame motor_out = axis(motor_holes, at: plate.right)
frame post_in = axis(post_holes, at: plate.left)
{BASE}''', color=GOLD)
q = Asm("Floor and intake")
q.c("The floor, and the strip that holds it")
q.add("floor","floor_plate.part",(0,0,0)); q.add("carrier","floor_carrier.part",(0,0,0))
q.c("One roller pulls the note in")
q.add("roller","roller.part",(-.125,10.9,3.1),length=n(13.25)); q.add("roller_shaft","hex_shaft.part",(0,10.9,3.1),length=n(16.48))
q.add("bearing_left","bearing.asm",(8,10.9,3.1),z=R,x=(0,1,0)); q.add("bearing_right","bearing.asm",(-8,10.9,3.1),z=L,x=(0,1,0))
q.add("bearing_plate","bearing.asm",(6.6,10.9,3.1),z=R,x=(0,1,0))
q.add("motor_plate","intake_motor_plate.part",(6.6,0,0)); q.add("motor","kraken_x44.asm",(6.6,10.9,5.55),z=L,x=(0,-1,0))
q.add("motor_pulley","pulley.part",(7.045,10.9,5.55),bore=n(.375),across=n(1),width=n(.34)); q.add("roller_pulley","pulley.part",(7.045,10.9,3.1),across=n(1),width=n(.34))
belt(q,"belt",7.045,(-10.9,3.1),(-10.9,5.55),.5,.5)
q.flats("motor_screws","motor_plate.motor_out",.4375,3)
for i,p in enumerate(STAND_AT,1): q.add(f"post{i}","stop_pin.part",(7.425,-(p[0]+HX),p[1]+HZ),length=n(1.145))
q.flats("post_screws","motor_plate.post_in",.625,3)
q.add("collar_right","collar.asm",(-7.77,10.9,3.1))
q.done("intake.asm")

# ---------- drivebase
FOOT=[(0,0),(6.25,0),(6.25,1),(5.75,1.5),(5.1,5.1),(3.5,7.6),(1,7.6),(1,6.25),(0,6.25)]
b=3.3858
part("bumper", "Bumper", f'''
param deep = {b} inch in 3..4 inch "Depth"
param gap = 0.12 inch in 0..0.25 inch "Room round the frame"
let w = 32 inch + 2 * gap
let l = 26 inch + 2 * gap
// The top is at 7.5 in, as high as the 2024 rules allow, so that a note fits under the back
sketch plan on xy(2.5 inch) {{ outline = rect(w + 2 * (deep - gap), l + 2 * (deep - gap), corner: 2.6 inch) - rect(w + 1.5 inch, l + 1.5 inch) }}
cover = extrude(plan, 5 inch)
soft_edges = fillet(edges(cover.top + cover.bottom, cover.side(outline)), 0.7 inch)
sketch front_number on cover.front {{ words = text("5712", height: 3 inch, font: bold, at: [0, 3.5 inch], align: center) }}
front_number = extrude(front_number, 0.02 inch)
sketch left_number on cover.right {{ words = text("5712", height: 3 inch, font: bold, at: [0, 3.5 inch], align: center) }}
left_number = extrude(left_number, 0.02 inch)
sketch right_number on cover.left {{ words = text("5712", height: 3 inch, font: bold, at: [0, 3.5 inch], align: center) }}
right_number = extrude(right_number, 0.02 inch)
color front_number.end + left_number.end + right_number.end "#ffffff"
{BASE}'''.replace("sketch front_number","sketch front_words").replace("extrude(front_number","extrude(front_words").replace("sketch left_number","sketch left_words").replace("extrude(left_number","extrude(left_words").replace("sketch right_number","sketch right_words").replace("extrude(right_number","extrude(right_words"), mat='Foam and cloth" (density: 60 kg/m3)', color=BLUE, made='made by cut then sew')
part("bumper_wood", "Bumper backing, 3/4 plywood", f'''
sketch plan on xy(2.5 inch) {{ outline = rect(33.74 inch, 27.74 inch) - rect(32.24 inch, 26.24 inch) }}
wood = extrude(plan, 5 inch)
{BASE}''', mat='Plywood" (density: 600 kg/m3)', color="#c79a62", made='made by saw')
d = Asm("Drivebase")
d.c("Rails between the swerve modules")
d.add("side_rail_left","tube_side.part",(15.5,0,2.75),x=(0,1,0)); d.add("side_rail_right","tube_side.part",(-15.5,0,2.75),x=(0,1,0))
d.add("front_rail","tube_front.part",(0,-12.5,2.75))
d.c("Four swerve modules")
for k,hand,cx,cy,x in (("front_right","a",-1,-1,(0,1,0)),("back_left","a",1,1,(0,-1,0)),("front_left","b",1,-1,(1,0,0)),("back_right","b",-1,1,(-1,0,0))):
    d.use("swerve_"+k,f"swerve_{hand}.asm"); d.line(f"frame corner_{k} = place(origin: {pt(cx*15.5,cy*12.5,3.75)}, z: [0, 0, 1], x: [{x[0]}, {x[1]}, 0])"); d.line(f"joint swerve_{k}_seat = fixed(corner_{k}, swerve_{k}.mount)")
d.c("Bumpers"); d.add("bumpers","bumper.part",(0,0,0)); d.add("bumper_backing","bumper_wood.part",(0,0,0))
d.done("drivebase.asm")

# ---------- electronics
def shelf(name,title,x0,x1,s,more=""):
    y0,y1=-x1,-x0; xs=sorted((s*8.4,s*15.95))
    part(name,title,f'''
sketch plan on xy(3.76 inch) {{ outline = rect({n(xs[1]-xs[0])}, {n(y1-y0)}, center: {pt(sum(xs)/2,(y0+y1)/2)}, corner: 0.25 inch) - repeat(circle(d: 0.75 inch), at: spread(rect({n(1.2)}, {n(y1-y0)}, center: {pt(s*15.0,(y0+y1)/2)}), step: 1.5 inch, margin: 0.5 inch)){more} }}
shelf = extrude(plan, 0.12 inch)
// The inner edge is folded down, because nothing is under it in front of the last tube
sketch fold_plan on xy(3.88 inch) {{ fold = rect(0.12 inch, {n(6.0)}, center: {pt(s*8.46,-3.0)}) }}
fold = extrude(fold_plan, 0.75 inch, down: true)
{BASE}''', made="made by laser then bend")
shelf("shelf_left","Left shelf, 1/8 in",-2.9,6.2,1," - circle(d: 0.4 inch, center: [14 inch, -1.6 inch])"); shelf("shelf_right","Right shelf, 1/8 in",-6.65,6.55,-1," - rect(1 inch, 0.6 inch, center: [-8.8 inch, 6.55 inch])")
def boxpart(name,title,w,l,hh,color,code,more="",mass=None):
    part(name,title,f'''
{STAND}
sketch plan on xy {{ outline = rect({n(w)}, {n(l)}, corner: 0.12 inch) }}
body = extrude(plan, {n(hh)})
{more}
{BASE}''', mat='Electronics" (density: 1200 kg/m3)', color=color, made=f'bought\n  designation "{code}"', extra=f"  mass {mass}" if mass else "")
boxpart("power_hub","REV Power Distribution Hub (stand-in)",4.44,8.94,1.2,"#33373d","REV-11-1850","sketch slot_plan on body.top { a = repeat(rect(0.8 inch, 0.6 inch, corner: 0.05 inch), at: grid(center: [0, 0], count: [2, 10], step: [3 inch, 0.8 inch])) }\nplugs = extrude(slot_plan, 0.36 inch)\ncolor plugs.end \"#d8872b\"","1.14 lb")
part("battery_strap","Battery strap",f'''
sketch plan on xz {{ band = rect(6.76 inch, 3.07 inch, center: [0, 1.535 inch]) - rect(6.62 inch, 3 inch, center: [0, 1.5 inch]) }}
band = extrude(plan, 1.5 inch, both: true)
{BASE}''', mat='Webbing" (density: 900 kg/m3)', color="#d24a35", made='bought\n  designation ""')
part("battery_stop","Battery end stop",f'''
// Keeps the battery from sliding forward or back in a crash
sketch side_view on yz {{ angle = polygon([[0, 0], [0.4 inch, 0], [0.4 inch, 0.125 inch], [0.125 inch, 0.125 inch], [0.125 inch, 1 inch], [0, 1 inch]]) }}
angle = extrude(side_view, 3 inch, both: true)
{BASE}''')
e = Asm("Electronics")
e.add("shelf_left","shelf_left.part",(0,0,0)); e.add("shelf_right","shelf_right.part",(0,0,0))
Z=3.885
e.c("Battery at the front of the right shelf, lying down, with a strap and two end stops")
e.add("battery","battery.asm",(-12.3,-2.5,Z),x=(0,1,0)); e.add("strap","battery_strap.part",(-12.3,-2.5,Z))
e.add("battery_stop_front","battery_stop.part",(-12.3,-6.09,Z),x=R); e.add("battery_stop_back","battery_stop.part",(-12.3,1.09,Z))
e.add("systemcore","systemcore.asm",(-12.3,2.92,Z)); e.add("radio","radio.asm",(-13.2,5.5,Z))
e.c("The red arm pin, stowed")
e.add("arm_pin","arm_pin.part",(14,-1.6,3.88))
e.c("Power hub and main breaker on the left")
e.add("power_hub","power_hub.part",(11.08,-1.65,Z)); e.add("breaker","breaker.asm",(14.3,-4.6,Z),x=(0,1,0)); e.add("pigeon","pigeon.asm",(14.3,1.4,Z))
e.done("electronics.asm")

part("note","Note, the 2024 game piece",f'''
param across = 14 inch in 13.5..14.5 inch "Outside diameter"
param thick = 2 inch in 1.8..2.2 inch "Thickness"
sketch half on xz {{ ring = circle(d: thick, center: [across / 2 - thick / 2, 0]) }}
ring = revolve(half, axis: y)
{BASE}''', mat='Foam" (density: 70 kg/m3)', color="#f47b20", made='bought\n  designation "Note"')
m = Asm("Low arm 2024")
m.line('use layout = part("layout.part")')
m.line("frame hinge_place = place(origin: [0, layout.hinge_back, layout.hinge_up], z: [0, 0, 1], x: [1, 0, 0])")
for f in ("drivebase","electronics","intake"):
    m.use(f,f+".asm"); m.line(f"joint {f}_seat = fixed(world, {f}.world, same_way: true)")
m.use("hinge","hinge.asm"); m.line("joint hinge_seat = fixed(hinge_place, hinge.world, same_way: true)")
m.c("The arm swings from flat on the floor to past straight up. 0 is level")
m.use("arm","arm.asm"); m.line("frame hinge_axis = place(origin: [0, layout.hinge_back, layout.hinge_up], z: [-1, 0, 0], x: [0, 1, 0])")
m.line("joint swing = revolute(hinge_axis, arm.pivot, same_way: true, limit: 11..114 deg, at: 11 deg)")
m.c("The note, held between the feed rollers. It is lighter than it looks and only shows the room it needs")
m.use("note","note.part"); m.line(f"frame note_place = place(origin: {pt(0,-7.3,-2.3)}, z: [0, 0, 1], x: [1, 0, 0])" if False else f"joint note_seat = fixed(arm.world, note.base, same_way: true, offset_a: place(origin: {pt(0,-7.3,-2.3)}, z: [0, 0, 1], x: [1, 0, 0]))")
m.line("pose pick_up = [swing: 11 deg]"); m.line("pose drive = [swing: 11 deg]"); m.line("pose speaker_from_podium = [swing: 38.08 deg]"); m.line("pose speaker_from_base = [swing: 59.43 deg]"); m.line("pose amp = [swing: 112.02 deg]")
m.done("main.asm")
OUT.mkdir(exist_ok=True)
for f in OUT.glob("*.txt"):
    if f.name.endswith((".part.txt",".asm.txt")): f.unlink()
for f,t in F.items(): (OUT/(f+".txt")).write_text(re.sub(r"\n\s*\n(\s*\n)+","\n\n",t),encoding="utf-8",newline="\n")
print(len(F),"files", "gear",g,"idler",IDL,"stops",LOW,HIGH)
