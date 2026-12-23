"""Consolidate materials on existing LOD0 meshes. Never regenerate geometry."""
import bpy,os,json,traceback,sys,struct
from mathutils import Vector as V
from pathlib import Path
root=Path(__file__).resolve().parents[3]
out=root/'Art/Models';renders=out/'renders'
log=Path(os.environ['TEMP'])/'surface.log'
log.write_text('')
def note(*s):
 with log.open('a') as f:print(*s,file=f)
code=Path(__file__).with_name('build.py').read_text(encoding='utf-8-sig')
exec('def render(obs):'+code.split('def render(obs):')[1].split('\ntry:\n exec(')[0])
try:
 for name,length,height,cap in [('car_gold_sport',4.55,1.3,20000),('fountain',4.4,3.68,8000),('palm',8.1,8.15,2500)]:
  if '--' in sys.argv and name not in sys.argv[sys.argv.index('--')+1:continue
  note(name)
  path=str(out/(name+'.blend'));bpy.ops.wm.open_mainfile(filepath=path,load_ui=False)
  scene=bpy.context.scene;bpy.context.preferences.filepaths.save_version=0
  obs={o.name:o for o in scene.objects if o.type=='MESH'}
  bpy.ops.object.select_all(action='DESELECT')
  spec=json.loads((out/(name+'.json')).read_text())
  assert sum(len(o.data.loop_triangles) for o in obs.values())==spec['triangles']
  for ob in obs.values():
   me=ob.data;ob.select_set(True)
   if len(me.materials)<3:
    if name=='palm' and ob.name=='Curved_trunk':
     im=next(n for n in me.materials[0].node_tree.nodes if n.type=='TEX_IMAGE').image
     im.pixels[-2048:]=[.548,.63,.123,1.]*512
     im.pack()
    continue
   if name=='palm':
    if ob.name=='Coconuts':
     # Bark uses vertex modulation. Sample a pale neutral strip beneath the fruit.
     layer=me.uv_layers.new(name='Bark_rings')
     for li in layer.data:li.uv=(.5,.998)
    if ob.name=='Curved_trunk':
     tex=next(n for n in me.materials[0].node_tree.nodes if n.type=='TEX_IMAGE')
     im=tex.image;im.scale(256,512);im.pixels[-2048:]=[.548,.63,.123,1.]*512;im.pack()
     for li in me.uv_layers['Bark_rings'].data:li.uv.y=.004+.985*li.uv.y
    if ob.name=='Fronds':
     im=next(n for n in me.materials[2].node_tree.nodes if n.type=='TEX_IMAGE').image
     im.scale(256,512);im.pack()
    for face in me.polygons:
     if face.material_index==1:face.material_index=0
    me.materials.pop(index=1)
   else:
    for face in me.polygons:
     if face.material_index==2:face.material_index=0
    me.materials.pop(index=2)
  bpy.context.view_layer.update()
  note('export')
  exec('bpy.ops.export_scene.gltf('+code.split('bpy.ops.export_scene.gltf(')[1].split('\n stats=dict')[0].replace('\n ','\n'))
  assert len(g['materials'])<=2
  spec.update(materials=[m['name'] for m in g['materials']],limit=cap)
  (out/(name+'.json')).write_text(json.dumps(spec,indent=2))
  bpy.ops.object.select_all(action='DESELECT')
  bpy.ops.wm.save_as_mainfile(filepath=path,compress=True)
  render(obs)
except BaseException:note(traceback.format_exc())

