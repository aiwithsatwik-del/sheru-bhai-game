"""Blender blocking for the press arrival. Coordinates are local to the temporary road."""
from pathlib import Path
import sys, bpy, json, math, tempfile
import numpy as np
from math import pi, sin, cos, tau, radians, atan2
from mathutils import Euler,Vector
root=Path.cwd()
folder=root/'Art/Models/news';docs=root/'Docs/Art/cafe_news/van'
meta=json.loads((folder/'news_van.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(folder/'news_van.blend'))
bpy.context.preferences.filepaths.save_version=0
sc=bpy.context.scene
sc.render.engine='BLENDER_WORKBENCH'
sc.display.shading.color_type='TEXTURE';sc.display.shading.light='STUDIO'
sc.display.shading.show_shadows=True;sc.display.shading.show_cavity=True;sc.display.shading.cavity_type='WORLD'
sc.world=bpy.data.worlds.new('Bay');sc.world.color=(.071,.111,.145)
sc.render.resolution_x=960;sc.render.resolution_y=540;sc.render.resolution_percentage=100
sc.render.fps=30;sc.frame_start=1;sc.frame_end=174;sc.display.render_aa='8'
sc.view_settings.exposure=1.04
sc.render.image_settings.file_format='PNG'
models=sorted([o for o in sc.objects if o.name.endswith('_LOD0')],key=lambda o:o.name)
for o in list(sc.objects):o.hide_render=True;o.hide_set(True)
base=models[0].data.materials[0]
mask=bpy.data.images.load(str(folder/'news_van_dye.png'))
mask.colorspace_settings.name='Non-Color'
amount=np.array(mask.pixels[:],dtype=np.float32).reshape(-1,4)[:,0:1]
variants=[]
for code in meta['dyeSwatches']:
 mat=base.copy();mat.name='Sunrise '+code
 tex=next(n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE' and 'basecolor' in n.image.name)
 pixels=np.array(tex.image.pixels[:],dtype='f').reshape(-1,4)
 colour=(np.array(list(bytes.fromhex(code[1:])),dtype='f')/255)**2.2
 pixels[:,:3]=pixels[:,:3]*(1-amount)+colour*amount
 im=bpy.data.images.new('Review '+code,1024,1024,alpha=False)
 im.pixels.foreach_set(pixels.ravel());im.pack()
 tex.image=im;mat.node_tree.nodes.active=tex;variants.append(mat)
def slab(loc,sz,c):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
 o=bpy.context.object;o.scale=sz
 m=bpy.data.materials.new('Road study');m.diffuse_color=(*c,1)
 o.data.materials.append(m);return o
slab((0,12,-.071),(165,78,.136),(.102,.128,.152))
slab((0,-3,.076),(114,6,.153),(.31,.273,.239))
for x in range(-48,49,6):
 slab((x,21,.001),(3,.14,.005),(.85,.814,.675))
for y in [1.5,27]:slab((0,y,.001),(121,.11,.005),(.948,.626,.26))
for x in range(-54,55,2):
 slab((x,-.26,.165),(1.98,.417,.139),(.881,.811,.64) if x%4 else (.054,.09,.114))
slab((0,-2,.25),(7.1,2.8,.228),(.462,.341,.227))
slab((0,-2.6,.451),(6.9,2.8,.18),(.52,.415,.292))
slab((0,-3.2,.63),(6.72,2.8,.18),(.622,.517,.393))
slab((0,-5.9,1.91),(16.3,4,3.8),(.67,.612,.459))
slab((0,-5.6,4.05),(17.1,6,.43),(.037,.191,.17))
for x in range(-8,8):slab((x+.5,-3.111,3.16),(.991,2.18,.141),(.86,.261,.106) if x%2 else (.88,.81,.682))
def ease(v):
 t=min(1,max(0,v));return t*t*(3-2*t)
def empty(name):
 o=bpy.data.objects.new(name,None);o.empty_display_type='PLAIN_AXES';sc.collection.objects.link(o);return o
def key(o,f):
 o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
# Negative Y is vehicle forward. Lanes approach from both sides.
def evaluate(i,f):
 s=-1 if i<5 else 1
 j=i if s<0 else 9-i
 theta=radians((i-4.5)*17.2)
 dest=Vector((21.5*sin(theta),21.5*cos(theta),0))
 stop=76+5*(4-j)+(1 if s<0 else 3)
 t=max(0,min(1,(f-1)/(stop-1)))
 remaining=(1-t)**1.68
 d=(25.8+1.2*(4-j))*remaining
 p=dest+Vector((s*d,-2.2*remaining+1.04*sin(remaining*pi),0))
 initial=-s*1.571
 drift=ease((t-.305)/.534)
 angle=radians(53+2.7*j+(i%2)*3)
 yaw=initial-s*(angle*drift+.074*sin(t*pi))
 settle=max(0,(f-stop)/30)
 roll=s*(.089*sin(pi*drift)-.043*sin(17.3*settle)*math.exp(-4.3*settle))
 steer=s*(-.342*sin(drift*pi)+.047*drift)
 pitch=.031*sin(pi*drift)-.029*sin(17.4*settle)*math.exp(-4*settle)
 return p,yaw,roll,pitch,steer,d,stop
centres=[]
for i in range(10):
 baseobj=empty('Van_%02d'%(i+1))
 shell=empty('Suspension_%02d'%i);shell.parent=baseobj
 objs=[]
 for src in models:
  o=src.copy();sc.collection.objects.link(o)
  o.hide_render=False;o.hide_set(False)
  o.material_slots[0].link='OBJECT';o.material_slots[0].material=variants[i%5]
  o.parent=baseobj if o.name.startswith('Wheel') else shell
  objs.append((o,o.location.copy()))
 track=[]
 for f in range(1,sc.frame_end+1):
  p,yaw,roll,pitch,steer,d,stop=evaluate(i,f)
  baseobj.location=p;baseobj.rotation_euler.z=yaw;key(baseobj,f)
  shell.rotation_euler=(pitch,roll,0)
  pivot=Vector((0,0,.693))
  shell.location=pivot-shell.rotation_euler.to_matrix()@pivot;key(shell,f)
  opening=ease((f-stop-7)/17)
  for o,rest in objs:
   if o.name.startswith('Wheel'):
    o.rotation_euler=((d-25.8-1.2*abs(abs(i-4.5)-.5))/.38,0,steer if 'Front' in o.name else 0)
   elif o.name.startswith('Sliding'):
    o.location=rest+Vector((.168*ease((f-stop-3)/5),1.585*opening,0))
   elif o.name.startswith('Dish'):
    o.rotation_euler.z=.088*sin(.152*f+i)+.42*opening
   else:continue
   key(o,f)
  track.append((p.x,p.y,yaw,opening))
 centres.append(track)
# Rear contact traces in the blocking scene only. Keep them at ground height.
 if i==0:
  rubber=bpy.data.materials.new('Brake trail')
  rubber.diffuse_color=(.041,.054,.067,1)
 for mx in [-.938,.938]:
  verts=[];faces=[]
  start=int(stop*.40)
  for j in range(start,stop+1):
   x,y,h,_=track[j-1]
   for w in [-.087,.087]:
    verts.append((x+(mx+w)*cos(h)-1.727*sin(h),y+(mx+w)*sin(h)+1.727*cos(h),.009))
   k=len(verts)-4
   if k>=0:faces.append((k,k+1,k+3,k+2))
  me=bpy.data.meshes.new('Tread');me.from_pydata(verts,[],faces)
  tr=bpy.data.objects.new('Track',me);sc.collection.objects.link(tr)
  tr.data.materials.append(rubber)
  draw=tr.modifiers.new('Travel','BUILD');draw.frame_start=start;draw.frame_duration=stop-start
 for k in range(2):
  h=stop+2+k*3
  sc.timeline_markers.new('Door' if k else 'Brake',frame=h)
# SAT on conservative oriented rectangles including the open door and both mirrors.
smallest=(100,None)
for f,frame in enumerate(zip(*centres)):
 bounds=[]
 for i,(x,y,h,op) in enumerate(frame):
  b=np.array([[cos(h),sin(h)],[-sin(h),cos(h)]])
  ctr=np.array([x,y])+.283*op*b[1]
  extent=np.array([1.36,2.735+.283*op])
  for j,(c,k,e) in enumerate(bounds):
   axes=np.vstack([k,b])
   sep=abs(axes@(ctr-c))-abs(axes@k.T)@e-abs(axes@b.T)@extent
   smallest=min(smallest,(float(sep.max()),(f+1,i+1,j+1)))
  bounds.append((ctr,b,extent))
print('TEST clearance',smallest,flush=True)
assert smallest[0]>.025
bpy.ops.object.camera_add()
cam=sc.camera=bpy.context.object;cam.data.type='ORTHO'
for f in range(1,sc.frame_end+1):
 t=(f-1)/173
 angle=-.249+.425*t
 zoom=ease((f-1)/78)
 h=48-9*zoom
 cam.location=(44*sin(angle),12+44*cos(angle),h)
 cam.rotation_euler=(Vector((0,11.45,1.02))-cam.location).to_track_quat('-Z','Y').to_euler()
 cam.data.ortho_scale=68-18*zoom
 key(cam,f);cam.data.keyframe_insert('ortho_scale',frame=f)
# The first camera remains available for the wide layout review.
sc.frame_set(130)
sc.render.filepath=str(docs/'lineup.png')
bpy.ops.render.render(write_still=True)
sc.timeline_markers.new("Wide",frame=1).camera=cam
bpy.ops.object.camera_add()
insert=bpy.context.object
insert.data.lens=31;insert.data.clip_start=.05
sc.timeline_markers.new("Crew door",frame=96).camera=insert
for f in [96,110,130,150,174]:
 p,h,*_=evaluate(9,f)
 t=(f-96)/78
 q=Euler((0,0,h)).to_matrix()
 insert.location=p+q@Vector((6.82-t*1.39,-4.61+4.82*t,1.18+.95*t))
 insert.rotation_euler=(p+q@Vector((.18,-.43+.86*t,1.648))-insert.location).to_track_quat('-Z','Y').to_euler()
 key(insert,f)
sc.frame_set(1);sc.camera=cam
sc.render.filepath='//frames/'
bpy.ops.wm.save_as_mainfile(filepath=str(docs/'arrival.blend'),compress=True)
if 'movie' in sys.argv:
 sc.render.filepath=tempfile.gettempdir()+'/van_blocking/'
 bpy.ops.render.render(animation=True)
