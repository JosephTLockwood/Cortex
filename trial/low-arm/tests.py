import json,math,re,sys
src=open('gen.py',encoding='utf-8').read(); P="cad-aecc/project/"
i=lambda v:f"{v:.4f} in"; lb=lambda v:f"{v:.1f} lbf"
def F(name,faces,force=None,**k):
    d=dict(name=name,faces=[[i(c) for c in p] for p in faces]); 
    if force: d["force"]=[lb(c) for c in force]
    d.update(k); return d
def T(file,title,target,down,clamps,forces,inputs,body,**k):
    json.dump(dict(title=title,format="5.0",body=body,target=target,down=down,clamps=clamps,forces=forces,inputs=inputs,**k),open(P+file+".test.txt","w"),indent=1)
R=[(-16.5,0),(-16.5,-4.6)]
rad=.5625
ring=[[.125,math.cos(math.radians(a)),math.sin(math.radians(a))] for a in (45,135,225,315)]
low=dict(name="Low stop",faces=[[i(.125),i(-3.3),i(-2.2926)]],between=dict(y=["-3.7 in","-2.9 in"]))
high=dict(name="High stop",faces=[[i(.125),i(-2.5),i(1.25)]],between=dict(y=["-2.95 in","-2.15 in"]))
sh=[[.125,y,z] for y,z in R]
inp=["arm_plate.thick","arm.mass"]
# 1 full motor torque, arm on its low stop
T("stop_motor","Stop, full motor",1.5,[0,0,-1],[low],[
  dict(name="Motor torque",faces=[[i(c) for c in p] for p in ring],torque=["3400 lbf in","0 lbf in","0 lbf in"],supports=False),
  F("Hinge",[[.125,0,0]],(0,394,-756),supports=True)],inp,"arm.plate_left")
# 2 arm swung hard into the high stop, one side only
T("stop_swing","Swung into stop",1.2,[0,0,0],[high],[
  F("Arm's momentum",sh,(0,0,330),supports=False),F("Hinge",[[.125,0,0]],(0,0,1805),supports=True)],inp,"arm.plate_left")
T("stop_swing_low","Swung into low stop",1.2,[0,0,0],[low],[
  F("Arm's momentum",sh,(0,0,-330),supports=False),F("Hinge",[[.125,0,0]],(0,631,-881),supports=True)],inp,"arm.plate_left")
# 3 hit from the side, half on each plate, held by the cross tube
T("side_hit","Side hit, raised",1.2,[0,0,0],[dict(name="Cross tube",faces=[[i(0),i(-7.9),i(-.9)]],between=dict(y=["-7.6 in","-5.6 in"],z=["-0.5 in","0.5 in"]))],
  [F("Other robot",sh,(-150,0,0),supports=False),F("Hinge",[[.125,0,0]],(150,0,0),supports=False),
   dict(name="Top brace",spot=[i(0),i(-12.55),i(.6)],torque=["0 lbf in","0 lbf in","495 lbf in"],supports=False),
   dict(name="Bottom brace",spot=[i(0),i(-13.9),i(-4.3)],torque=["0 lbf in","0 lbf in","495 lbf in"],supports=False)],inp,"arm.plate_left")
# 4,5 floor
fz=lambda x:.436+(x+4)*1.15/5.914
bot=lambda y:fz(-y)-.066
strip=dict(name="Carrier strip",faces=[[i(0),i(3.4),i(bot(3.4))]],between=dict(y=["2.9 in","3.9 in"]))
tip=[0,-1.914,1.586]
T("floor_note","Floor, note pressed",2,[0,0,-1],[strip],[F("Arm on the note",[tip],(0,0,-30),supports=False)],["arm.mass","floor_plate.wide"],"intake.floor",maxDeflection="0.15 in")
T("floor_snag","Floor, snagged lip",1.2,[0,0,-1],[strip],[F("Cable ramp",[tip],(0,42,42),supports=False)],["floor_plate.wide"],"intake.floor")

# someone leans on the arm while the pin holds it at 60 degrees
T("pin_lean","Pinned, leaned on",2,[0,0,0],[dict(name="Arm pin",faces=[[i(.125),i(-1.3141),i(-0.6128)]])],
  [F("Person leaning",sh,(0,0,-100),supports=False),F("Hinge",[[.125,0,0]],(0,481,-931),supports=True)],inp,"arm.plate_left")
ns={}
import subprocess
g=open('gen.py',encoding='utf-8').read(); import io,contextlib
sys.argv=["gen.py","cad-aecc/scratch_out"]; import os; os.makedirs("cad-aecc/scratch_out",exist_ok=True)
with contextlib.redirect_stdout(io.StringIO()): exec(compile(g,"gen.py","exec"),ns)
rails=[dict(name=n_,faces=[[i(.125),i(y),i(z+.0)] for z in (-.885,-.385,.115)]) for n_,y in (("Front tube",-7.1),("Side tube",-3.6),("Corner rail",4.5))]+[dict(name="Back rail",faces=[[i(.125),i(4.5),i(z)] for z in (1.365,1.865,2.365)])]
T("plate_blow","Hinge plate, blow",1.2,[0,0,0],rails,[F("Hinge shaft, arm on low stop",[[.125,.02,.252],[.125,-.2182,.126]],(0,-388,1311-330),supports=False)],["hinge_plate.thick","arm.mass"],"hinge.plate_left")
T("plate_blow_high","Hinge plate, high blow",1.2,[0,0,0],rails,[F("Hinge shaft, arm on high stop",[[.125,-.2182,.126]],(0,-1951+301,869-134),supports=False)],["hinge_plate.thick","arm.mass"],"hinge.plate_left")
T("low_stop","Low stop, blow",1.2,[0,0,0],[dict(name=n_,faces=[[i(.55),i(-3.6),i(z)]]) for n_,z in (("Upper screw",-.385),("Lower screw",-.885))]+[dict(name="Frame tube",faces=[[i(.78),i(-3.3),i(-1.2)]],rests=True,between=dict(z=["-1.385 in","-0.1 in"]))],
  [F("Arm plate",[[.15,-3.68,-1.6215]],(0,388,-1310),supports=False)],["stop_low.zsize","arm.mass"],"hinge.stop_low_left")
