"""pose.py OUT ax ay az deg view.. : the McLaren with doors open, wheels turned"""
import bpy,sys,math,runpy
from mathutils import Vector,Matrix
out=sys.argv[1];a=Vector([float(x) for x in sys.argv[2:5]]).normalized();deg=float(sys.argv[5]);views=sys.argv[6];res=sys.argv[7];steer=float(sys.argv[8]) if len(sys.argv)>8 else 0
import numpy as np
bpy.ops.wm.open_mainfile(filepath="out/p1/car_p1_lod0.blend");O={o.name[:-5]:o for o in bpy.data.objects}
def turn(o,ax,d):o.rotation_mode="QUATERNION";o.rotation_quaternion=Matrix.Rotation(math.radians(d),4,ax).to_quaternion()@o.rotation_quaternion
turn(O["Door_right"],a,deg);turn(O["Door_left"],Vector((a.x,-a.y,-a.z)),deg)
if steer:
    s=np.load("cache/p1_seg.npz")['steer'];turn(O["Steering_wheel"],Vector(s[3:]),-steer*3)
    for n in O:
        if n.startswith("Wheel"):turn(O[n],Vector((1,0,0)),50)
    for n in("Wheel_front_left","Wheel_front_right","Caliper_front_left","Caliper_front_right"):turn(O[n],Vector((0,0,1)),steer)
bpy.context.view_layer.update();bpy.ops.wm.save_as_mainfile(filepath="/tmp/pose_%s.blend"%out,copy=True)
sys.argv=["look.py","/tmp/pose_%s.blend"%out,"out/pose_%s.jpg"%out,views,res];runpy.run_path(__import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)),"look.py"))
