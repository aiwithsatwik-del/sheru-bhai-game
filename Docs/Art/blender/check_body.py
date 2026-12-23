"""Inspect the primary channel in a disposable Blender scene, never save source meshes."""
from pathlib import Path
import sys,os,traceback,bpy,runpy,contextlib
from mathutils import Vector as V
root=Path(__file__).resolve().parents[3]
tmp=Path(os.environ['TEMP'])
sys.path.append(os.environ['PIL_SITE'])
def check(name,file,size,num):
 sys.argv=['check_uv.py',str(file),'--tex',str(size),'--max-islands',str(num),'--picture',str(tmp/(name+'_uv.png'))]
 if name.startswith('gorilla'):sys.argv.extend(['--character','--object','gorilla_bodyguard'])
 runpy.run_path(str(root/'Tools/check_uv.py'),run_name='__main__')
 scene=bpy.context.scene
 m=bpy.data.materials.new('Test grid');m.use_nodes=True
 nt=m.node_tree
 coord=nt.nodes.new('ShaderNodeUVMap');check=nt.nodes.new('ShaderNodeTexChecker');check.inputs['Scale'].default_value=size/24
 check.inputs[1].default_value=(.04,.17,.22,1);check.inputs[2].default_value=(.86,.78,.5,1)
 nt.links.new(coord.outputs[0],check.inputs[0]);nt.links.new(check.outputs[0],nt.nodes['Principled BSDF'].inputs['Base Color'])
 points=[]
 for ob in scene.objects:
  if ob.type!='MESH':continue
  ob.data.materials.clear();ob.data.materials.append(m)
  points.extend(ob.matrix_world@v.co for v in ob.data.vertices)
 center=V([(min(a)+max(a))*.5 for a in zip(*points)])
 radius=max((v-center).length for v in points)
 bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=radius*2.45
 cam.location=center+V((.55 if name.startswith('gorilla') else 1,-1.3,.43))*radius*4
 cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
 scene.world=bpy.data.worlds.new('Checker studio');scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.55,.58,.62,1)
 scene.render.engine='CYCLES';scene.cycles.samples=2;scene.cycles.max_bounces=0;scene.cycles.use_denoising=True
 scene.render.resolution_percentage=100;scene.render.resolution_x=720;scene.render.resolution_y=720
 scene.render.image_settings.file_format='PNG';scene.render.filepath=str(tmp/(name+'_checker.png'))
 bpy.ops.render.render(write_still=True)
with (tmp/'sherubody.log').open('w') as log,contextlib.redirect_stdout(log):
 try:
  for name,n,k in [('gorilla_bodyguard',1024,40),('bike_sport',1024,80),('car_gold_sport',1024,80),('palm',512,12),('fountain',1024,30)]:
   if k!=40:continue
   print(name,flush=True)
   file=root/'Art/Models'/(name+'.glb') if k!=40 else root/'Art/Kits'/name/(name+'_lod0.glb')
   check(name,file,n,k);log.flush()
 except BaseException:traceback.print_exc(file=log)
