import bpy,sys,math,runpy
from mathutils import Matrix,Vector
n=sys.argv[1];bpy.ops.wm.open_mainfile(filepath=f"out/{n}/bike_{n}_lod0.blend");O={o.name[:-5]:o for o in bpy.data.objects}
r=math.radians(24.5);f=O["Fork_and_bars"];f.rotation_mode="QUATERNION";f.rotation_quaternion=Matrix.Rotation(math.radians(24),4,Vector((0,math.sin(r),math.cos(r)))).to_quaternion()
for w in("Wheel_front","Wheel_rear"):O[w].rotation_euler=(math.radians(100),0,0)
bpy.context.view_layer.update();bpy.ops.wm.save_as_mainfile(filepath=f"/tmp/t_{n}.blend",copy=True);sys.argv=["look.py",f"/tmp/t_{n}.blend",f"out/turn_{n}.jpg","side,f34","700"];runpy.run_path(__import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)),"look.py"))
