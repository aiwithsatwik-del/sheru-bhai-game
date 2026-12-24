"""Blender 5 export to Unity. Run from the repo root with blender -b -P Tools/cafe/press.py."""
import bpy, struct, csv, shutil, sys, math
from pathlib import Path
from mathutils import Matrix
root = Path.cwd()
sys.path.insert(0, str(root/'Tools'))
import check_overlap
out = root/'Game/Assets/Resources/Cafe'
out.mkdir(exist_ok=True,parents=True)
def integer(v): f.write(struct.pack('<i',v))
def name(v):
 data=v.encode()
 assert len(data)<128
 f.write(bytes([len(data)])+data)
def xyz(v): return v.x,v.z,-v.y
def transform(m):
 q=m.to_quaternion().normalized()
 f.write(struct.pack('<7f',*xyz(m.translation),q.x,q.z,-q.y,q.w))
def mesh(ob,bones=()):
 m=ob.data;m.calc_loop_triangles()
 M=ob.matrix_world.copy()
 if not bones:M.translation=(0,0,0)
 N=M.inverted().transposed().to_3x3()
 uv=m.uv_layers.active.data
 verts=[];unique={};ids=[]
 for tri in m.loop_triangles:
  for loop in reversed(tri.loops):
   l=m.loops[loop];idx=l.vertex_index
   key=(idx,tuple(uv[loop].uv),tuple(round(t,5) for t in l.normal))
   if key not in unique:
    unique[key]=len(verts)
    verts.append((idx,loop))
   ids.append(unique[key])
 integer(len(verts))
 for idx,j in verts:
  v=m.vertices[idx]
  f.write(struct.pack('<8f',*xyz(M@v.co),*xyz((N@m.loops[j].normal).normalized()),*uv[j].uv))
  if bones:
   w=[(bones.index(ob.vertex_groups[g.group].name),g.weight) for g in v.groups if ob.vertex_groups[g.group].name in bones and g.weight>0]
   assert 1<=len(w)<=4 and abs(sum(g[1] for g in w)-1)<.005
   for k,val in w+[(0,0.)]*(4-len(w)):f.write(struct.pack('<Bf',k,val))
 integer(len(ids));f.write(struct.pack('<%di'%len(ids),*ids))
 shapes=list(m.shape_keys.key_blocks)[1:] if m.shape_keys and bones else []
 integer(len(shapes))
 for s in shapes:
  name(s.name)
  edits=[]
  for i,(idx,j) in enumerate(verts):
   change=M.to_3x3()@(s.data[idx].co-m.vertices[idx].co)
   if change.length>.000001:edits.append((i,*xyz(change)))
  integer(len(edits))
  for e in edits:f.write(struct.pack('<i3f',*e))
def actor(who,clips):
 bpy.ops.wm.open_mainfile(filepath=str(root/'Art/Rig'/(who+'_rigged.blend')))
 rig=bpy.data.objects[who].parent
 for b in rig.pose.bones:
  for c in list(b.constraints): b.constraints.remove(c)
 bones=[b.name for b in rig.data.bones if b.use_deform]
 integer(len(bones))
 for key in bones:
  name(key)
  bone=rig.data.bones[key]
  transform(rig.matrix_world@bone.matrix_local)
 for suf in ['', '_LOD1','_LOD2']:mesh(bpy.data.objects[who+suf],bones)
 integer(len(clips))
 for clip,path in clips:
  name(clip)
  size=f.tell();integer(0);count=0
  for _ in check_overlap.play(rig,str(path)):
   for key in bones:transform(rig.matrix_world@rig.pose.bones[key].matrix)
   count+=1
  end=f.tell();f.seek(size);integer(count);f.seek(end)
  print('CAFE3',who,clip,count,flush=True)
 shutil.copyfile(root/f'Art/Textures/{who}/{who}_basecolor.png',out/(who+'_albedo.png'))
 shutil.copyfile(root/f'Art/Textures/{who}/{who}_normal.png',out/(who+'_normal.png'))
def moving(kind,path,names):
 bpy.ops.wm.open_mainfile(filepath=str(path))
 integer(len(names))
 for key in names:
  o=bpy.data.objects[key]
  name(key);mesh(o)
  pos=o.location if kind=='van' else (0.,0.,0.)
  f.write(struct.pack('<3f',*(xyz(pos) if kind=='van' else pos)))
news=root/'Art/Animations/news'
cafe=root/'Art/Animations/cafe/tripo'
allclips={}
for row in csv.DictReader((news/'clips.csv').open()):
 clip,who=row['clip'],row['rig']
 allclips.setdefault(who,[]).append((clip.split('_')[1],news/(clip+'.fbx')))
for row in csv.DictReader((cafe/'clips.csv').open()):
 clip=row['clip']
 who='cafe_chef_tripo' if clip in ('cook_pan','no_way') else 'cafe_host_tripo'
 allclips.setdefault(who,[]).append((clip,cafe/('cafe_'+clip+'.fbx')))
for who,clips in allclips.items():
 with (out/(who+'.bytes')).open('wb') as f:actor(who,clips)
kit=root/'Art/Models/news'
for lod in range(3):
 with (out/f'van{lod}.bytes').open('wb') as f:
  moving('van',kit/'news_van.blend',[p+'_LOD'+str(lod) for p in ['Coachwork','SlidingDoor','Wheel_Front_L','Wheel_Front_R','Wheel_Rear_L','Wheel_Rear_R','Dish']])
with (out/'equipment.bytes').open('wb') as f:
 moving('gear',kit/'field_kit.blend',['shoulder_camera','interview_mic','sound_pole','cable_reel','panel_light','tripod'])
for key in ['field_basecolor','news_van_dye','news_van_basecolor']:
 shutil.copyfile(kit/(key+'.png'),out/(key+'.png'))
print('CAFE3 cast exported',flush=True)
