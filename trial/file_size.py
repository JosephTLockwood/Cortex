"""Does a maker's file open, and how big is it (inches)? python -I trial/file_size.py FILE"""
import sys
from OCP.STEPControl import STEPControl_Reader
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
r = STEPControl_Reader(); ok = int(r.ReadFile(sys.argv[1])) == 1
r.TransferRoots(); b = Bnd_Box(); b.SetGap(0)
(getattr(BRepBndLib, "Add_s", None) or BRepBndLib.Add)(r.OneShape(), b, False)
lo, hi = b.CornerMin(), b.CornerMax()
print("%-24s opens %s  %s in" % (sys.argv[1].split("/")[-1], ok, " x ".join("%.2f" % ((getattr(hi, k)() - getattr(lo, k)()) / 25.4) for k in "XYZ")))
