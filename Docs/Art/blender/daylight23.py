"""G23. Inspect game-surface maps on the unchanged source geometry in Blender."""
import bpy,os,sys,traceback
from pathlib import Path
from mathutils import Vector as V
root=Path(__file__).resolve().parents[3]
args=sys.argv[sys.argv.index('--')+1:];name=args[0];views=args[1:]
folder=root/'Art/Textures'/name
models=root/'Art/Models';renders=models/'renders'
log=(Path(os.environ['TEMP'])/(name+'_look23.log')).open('w')
def note(*s):print(*s,file=log,flush=True)
def apply(m):
 tree=m.node_tree;nodes=tree.nodes
 def node(k,x,y):
  t=nodes.new('ShaderNode'+k);t.location=(x,y);return t
 def link(a,b):tree.links.new(a,b)
 bs=next(t for t in nodes if t.type=='BSDF_PRINCIPLED')
 bs.location=(590,250)
 def image(key,uv,y,srgb=False):
  t=node('TexImage',-810,y);t.image=bpy.data.images.load(str(folder/(key+'.png')),check_existing=True)
  t.image.colorspace_settings.name='sRGB' if srgb else 'Non-Color'
  vec=node('UVMap',-1070,y);vec.uv_map=uv;link(vec.outputs[0],t.inputs[0])
  return t
 def bump(img,uv,strength):
  normal=node('NormalMap',-184,-352);normal.uv_map=uv;normal.inputs[0].default_value=strength
  link(img.outputs[0],normal.inputs['Color']);link(normal.outputs[0],bs.inputs['Normal'])
 if name=='palm':
  uv='Feather_leaf' if m.name=='Palm fronds' else 'Bark_rings'
  t=image(uv,uv,600,True)
  if uv=='Feather_leaf':
   link(t.outputs[0],bs.inputs['Base Color']);link(t.outputs[1],bs.inputs['Alpha'])
  else:
   bump(image('Bark_rings_normal',uv,-300),uv,.86)
   attr=node('VertexColor',-468,310);attr.layer_name='Finish'
   mix=node('MixRGB',240,310);mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1
   link(t.outputs[0],mix.inputs[1]);link(attr.outputs[0],mix.inputs[2]);link(mix.outputs[0],bs.inputs['Base Color'])
  return
 original=bs.inputs['Base Color'].links[0].from_socket
 mix=node('MixRGB',90,360);mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1
 link(original,mix.inputs[1]);link(image(name+'_basecolor','UVMap',860,True).outputs[0],mix.inputs[2])
 split=node('SeparateColor',-284,31);link(image(name+'_orm','UVMap',0).outputs[0],split.inputs[0])
 ao=node('MixRGB',352,347);ao.blend_type='MULTIPLY';ao.inputs[0].default_value=.57
 link(mix.outputs[0],ao.inputs[1]);link(split.outputs[0],ao.inputs[2]);link(ao.outputs[0],bs.inputs['Base Color'])
 link(split.outputs[1],bs.inputs['Roughness']);link(split.outputs[2],bs.inputs['Metallic'])
 bump(image(name+'_normal','UVMap',-385),'UVMap',1)
def render(obs):
 scene.render.engine='CYCLES';scene.cycles.samples=5;scene.cycles.use_denoising=True;scene.cycles.max_bounces=3;scene.render.use_persistent_data=True
 try:
  prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
  for d in prefs.devices:d.use=d.type=='OPTIX'
  if any(d.use for d in prefs.devices):scene.cycles.device='GPU'
 except Exception as e:note(e)
 scene.world=bpy.data.worlds.new('Studio');scene.world.use_nodes=True;tree=scene.world.node_tree
 env=tree.nodes.new('ShaderNodeTexEnvironment')
 env.image=bpy.data.images.load(str(Path(bpy.utils.system_resource('DATAFILES'))/'studiolights/world/courtyard.exr'))
 bg=tree.nodes['Background'];tree.links.new(env.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=1.05
 bpy.ops.object.light_add(type='SUN',location=(-3,-4,7))
 sun=bpy.context.object;sun.data.energy=3.1;sun.data.angle=.13;sun.data.color=(1,.94,.83)
 sun.rotation_euler=(-sun.location).to_track_quat('-Z','Y').to_euler()
 scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
 scene.render.resolution_x=1080;scene.render.resolution_y=810;scene.render.resolution_percentage=100
 scene.render.image_settings.file_format='PNG'
 center=V((0,0,height/2))
 def aim(ob):ob.rotation_euler=(center-ob.location).to_track_quat('-Z','Y').to_euler()
 for x,y,z,w,en in [(1,-1,1.8,1,42),(-1,1,1.2,.8,60),(-1,-1,.6,1.1,20),(.6,1,.55,.48,25)]:
  bpy.ops.object.light_add(type='AREA',location=V((x,y,z))*length)
  ob=bpy.context.object;ob.data.energy=en*length**2*.125;ob.data.shape='RECTANGLE';ob.data.size=length*w;ob.data.size_y=length*.34;aim(ob)
 bpy.ops.mesh.primitive_plane_add(size=length*330,location=(0,0,-.003))
 floor=bpy.data.materials.new('Studio only');floor.diffuse_color=(.18,.202,.247,1);bpy.context.object.data.materials.append(floor)
 bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam;cam.data.type='ORTHO';cam.data.clip_end=length*300
 pts=[o.matrix_world@v.co for o in obs.values() for v in o.data.vertices]
 for view,xyz in [('three_quarter',(1,-.73,.31)),('side',(1,0,.088)),('front',(0,-1,.035)),('back',(0,1,.035))]:
  if name in ['palm','fountain'] and view=='three_quarter':xyz=(.5,-1,.29)
  if view!='three_quarter':continue
  cam.location=center+V(xyz)*length*3;aim(cam);bpy.context.view_layer.update()
  mat=cam.matrix_world.inverted()
  bounds=[(min(a),max(a)) for a in zip(*(mat@p for p in pts))]
  cam.data.ortho_scale=max((bounds[0][1]-bounds[0][0]),(bounds[1][1]-bounds[1][0])*4/3)*1.14
  cam.location+=cam.rotation_euler.to_matrix()@V((sum(bounds[0])/2,sum(bounds[1])/2,0))
  scene.render.filepath=str(renders/(name+'_daylight.png'));bpy.ops.render.render(write_still=True);note(view)
 note('COMPLETE')
try:
 length,height={'bike_sport':(2.14,1.22),'car_gold_sport':(4.55,1.3),'fountain':(4.4,3.68),'palm':(8.1,8.15)}[name]
 bpy.ops.wm.open_mainfile(filepath=str(models/(name+'.blend')),load_ui=False)
 scene=bpy.context.scene;obs={o.name:o for o in scene.objects if o.type=='MESH'}
 active={m for ob in obs.values() for m in ob.data.materials if m}
 assert len(active)==2
 for m in active:apply(m)
 note(name,'shaders attached')
 render(obs)
except BaseException:note(traceback.format_exc());raise
