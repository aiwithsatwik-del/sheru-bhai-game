import json,struct,bpy,sys,tempfile
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
root=Path.cwd()
for i,limit in enumerate([6000,1500,300]):
 path=root/f'Art/Models/news/news_van_LOD{i}.glb'
 with path.open('rb') as f:
  f.seek(12);s,k=struct.unpack('<II',f.read(8));d=json.loads(f.read(s))
  tri=sum(d['accessors'][p['indices']]['count']//3 for m in d['meshes'] for p in m['primitives'])
  assert tri<=limit and len(d['materials'])==1 and len(d['meshes'])==7
  print("TEST glb",i,tri,flush=True)
bpy.ops.wm.open_mainfile(filepath=str(root/'Art/Models/news/news_van.blend'))
for i in range(3):
 wheels=[o for o in bpy.context.scene.objects if o.name.startswith('Wheel') and o.name.endswith(str(i))]
 assert len(wheels)==4
 for o in wheels:
  assert abs(o.location.z-.38)<.001 and abs(min(v.co.z for v in o.data.vertices)+.38)<.002
 def tree(o,loc):
  return BVHTree.FromPolygons([v.co+loc for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])
 track=json.loads((root/'Art/Models/news/news_van.json').read_text())['slideLocal']
 door=bpy.data.objects['SlidingDoor_LOD'+str(i)]
 assert track[1]>1.5
 bodies=[tree(w,w.location) for w in wheels]
 for f in range(61):
  pos=door.location+Vector((min(f/12,1)*track[0],max(0,(f-12)/48)*track[1],0))
  doorTree=tree(door,pos)
  assert not any(doorTree.overlap(b) for b in bodies)
 print('TEST door and hubs',i)
bpy.ops.wm.open_mainfile(filepath=str(root/'Docs/Art/cafe_news/van/arrival.blend'))
sc=bpy.context.scene
cars=[o for o in sc.objects if o.name.startswith('Van_')]
assert len(cars)==10
for f in [1,47,96,140,174]:
 sc.frame_set(f)
 print('TEST frame',f,sc.camera.name,[tuple(round(x,1) for x in o.location[:2]) for o in cars[:2]],flush=True)
assert len({o.material_slots[0].material.name for o in sc.objects if o.name.startswith('Coachwork') and not o.hide_render})==5
print('PASS three levels, hubs, slide, ten vans, five colours')
