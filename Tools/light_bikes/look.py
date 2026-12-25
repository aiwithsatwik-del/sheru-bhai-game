"""look.py SOURCE OUT.png [views] : render contact sheet of a glb/gltf/blend with cycles"""
import bpy,sys,math,os
from mathutils import Vector
src,out=sys.argv[1:3]; views=(sys.argv[3] if len(sys.argv)>3 else "side,front34,back34,other").split(",")
zoom=1.0
res=int(sys.argv[4]) if len(sys.argv)>4 else 900
report=len(sys.argv)>5
if src.endswith(".blend"): bpy.ops.wm.open_mainfile(filepath=src)
else:
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src)
for o in list(bpy.data.objects):
    if o.type in("CAMERA","LIGHT") or o.name.startswith("Icosphere"): bpy.data.objects.remove(o)
bpy.context.view_layer.update()
ms=[o for o in bpy.data.objects if o.type=="MESH" and o.name in bpy.context.view_layer.objects and not o.hide_render]
if report:
    for o in ms:
        c=[o.matrix_world@Vector(v) for v in o.bound_box]
        lo=[min(v[i] for v in c) for i in range(3)];hi=[max(v[i] for v in c) for i in range(3)]
        print("OBJ|%s|%s|%s|%d|%s|%s"%(o.name,o.parent.name if o.parent else "",o.data.materials[0].name if o.data.materials and o.data.materials[0] else "",len(o.data.polygons),[round(x,2) for x in lo],[round(x,2) for x in hi]))
pts=[o.matrix_world@Vector(v) for o in ms for v in o.bound_box]
lo=Vector([min(p[i] for p in pts) for i in range(3)]);hi=Vector([max(p[i] for p in pts) for i in range(3)])
c=(lo+hi)/2;s=(hi-lo).length
print("BOUNDS",lo,hi)
sc=bpy.context.scene;sc.render.engine="CYCLES";sc.cycles.samples=20;sc.cycles.use_denoising=True;sc.cycles.max_bounces=5;sc.cycles.transparent_max_bounces=12
sc.render.resolution_x=res;sc.render.resolution_y=int(res*.68);sc.view_settings.view_transform="AgX"
sc.render.image_settings.file_format="JPEG";sc.render.image_settings.quality=90
sc.render.use_persistent_data=True
w=bpy.data.worlds.new("w");sc.world=w;w.use_nodes=True
bg=w.node_tree.nodes.get("Background") or w.node_tree.nodes.new("ShaderNodeBackground")
bg.inputs[0].default_value=(.75,.8,.9,1);bg.inputs[1].default_value=.6
for rot,e,sz in(((.7,0,.6),4,.3),((1.1,0,-2.2),2,.6)):
    l=bpy.data.lights.new("l","SUN");l.energy=e;l.angle=sz;o=bpy.data.objects.new("l",l);o.rotation_euler=rot;sc.collection.objects.link(o)
gm=bpy.data.meshes.new("g");z=lo.z-.001*s;k=s*4
gm.from_pydata([(c.x-k,c.y-k,z),(c.x+k,c.y-k,z),(c.x+k,c.y+k,z),(c.x-k,c.y+k,z)],[],[(0,1,2,3)]);g=bpy.data.objects.new("g",gm);sc.collection.objects.link(g)
cam=bpy.data.cameras.new("c");cam.lens=70;cam.clip_end=s*100;cam.clip_start=s*.001;co=bpy.data.objects.new("c",cam);sc.collection.objects.link(co);sc.camera=co
D={"side":(1,0,.12),"other":(-1,0,.12),"front34":(.75,-1,.35),"back34":(-.75,1,.4),"front":(0,-1,.1),"back":(0,1,.15),"top":(.01,-.2,1.3),"b34":(.75,1,.4),"in":(-.9,.25,.55),"f34":(-.75,-1,.35)}
from PIL import Image
ims=[]
for v in views:
    d=Vector(D[v]).normalized();co.location=c+d*s*1.6;co.rotation_euler=(-d).to_track_quat("-Z","Y").to_euler()
    sc.render.filepath=out+"_"+v+".jpg";bpy.ops.render.render(write_still=True);ims.append(Image.open(sc.render.filepath).convert("RGB"))
W,H=ims[0].size;n=2 if len(ims)>1 else 1
sh=Image.new("RGB",(W*n,H*((len(ims)+n-1)//n)))
for i,m in enumerate(ims): sh.paste(m,(i%n*W,i//n*H))
sh.save(out)
