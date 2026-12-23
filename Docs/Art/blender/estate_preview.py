"""Attach live repeated materials and G32 masks. Blender preview staging is never saved into the kit."""
from pathlib import Path
import bpy,math,sys,os,traceback,runpy,contextlib
from mathutils import Vector as V
root=Path(__file__).resolve().parents[3];tmp=Path(os.environ['TEMP'])
args=sys.argv[sys.argv.index('--')+1:];name=args[0]
scene_model=root/'Art/Models'/name;tiles=root/'Art/Textures'
log=(tmp/(name+'_surface.log')).open('w')
def note(*s):print(*s,file=log,flush=True)
def attach(m):
 k=m.name;label='gold' if k.startswith('gold') else 'black_metal' if k=='black' else k
 if k=='light':
  bs=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
  if bs:bs.inputs['Roughness'].default_value=.16
  return
 nt=m.node_tree;nt.nodes.clear()
 def node(kind,x,y):
  a=nt.nodes.new('ShaderNode'+kind);a.location=(x,y);return a
 def link(source,socket):nt.links.new(source,socket)
 def calc(src,operation,value,x,y):
  o=node('Math',x,y);o.operation=operation;link(src,o.inputs[0])
  if isinstance(value,(float,int)):o.inputs[1].default_value=value
  else:link(value,o.inputs[1])
  return o.outputs[0]
 uv=node('UVMap',-1700,560);uv.uv_map='UVMap'
 bake=node('UVMap',-1700,-700);bake.uv_map='UV_bake'
 def sampler(path,y,coord=uv,srgb=False):
  a=node('TexImage',-1450,y);im=bpy.data.images.load(str(path),check_existing=True)
  im.colorspace_settings.name='sRGB' if srgb else 'Non-Color'
  a.image=im;link(coord.outputs[0],a.inputs['Vector'])
  if coord==bake:a.extension='EXTEND'
  return a.outputs[0]
 def tex(i,y):return sampler(tiles/('tex_'+label+'_'+i+'.png'),y,srgb=i=='basecolor')
 color=tex('basecolor',830);rough=tex('roughness',500);metal=tex('metallic',165)
 nmap=sampler(root/'Art/Kits/mansion'/('lion_'+k.split('_')[-1]+'_normal.png'),-170) if k.startswith('gold_lion') else tex('normal',-170)
 normal=node('NormalMap',-745,-150);normal.uv_map='UVMap'
 normal.inputs[0].default_value=1 if 'lion' in k else .62 if k=='stone' else .8
 link(nmap,normal.inputs['Color'])
 mask=sampler(tiles/name/(name+'_bake.png'),-605,bake)
 split=node('SeparateColor',-1070,-625);link(mask,split.inputs[0])
 fac=calc(split.outputs[0],'MULTIPLY_ADD',.74,-800,-575);fac.node.inputs[2].default_value=.26
 dust=calc(split.outputs[2],'MULTIPLY',-.32,-800,-805)
 f=calc(fac,'ADD',dust,-585,-585)
 wear=calc(split.outputs[1],'MULTIPLY',.31 if k=='stone' else .25,-580,-780)
 g=calc(f,'ADD',wear,-370,-550)
 blend=node('MixRGB',-132,652);blend.blend_type='MULTIPLY';blend.inputs[0].default_value=1
 link(color,blend.inputs[1]);link(g,blend.inputs[2])
 r=calc(rough,'ADD',calc(wear,'MULTIPLY',.52,-370,-755),-132,225)
 bs=node('BsdfPrincipled',140,650)
 for key,val in [('Base Color',blend.outputs[0]),('Roughness',r),('Metallic',metal),('Normal',normal.outputs[0])]:link(val,bs.inputs[key])
 if k=='glass':
  bs.inputs['IOR'].default_value=1.74;bs.inputs['Coat Weight'].default_value=.69;bs.inputs['Coat Roughness'].default_value=.12
 out=node('OutputMaterial',535,650);link(bs.outputs[0],out.inputs[0])
def studio(scene,objects):
 scene.render.engine='CYCLES';scene.cycles.samples=5;scene.cycles.use_denoising=True;scene.cycles.max_bounces=4;scene.render.use_persistent_data=True
 try:
  prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
  for d in prefs.devices:d.use=d.type=='OPTIX'
  if any(d.use for d in prefs.devices):scene.cycles.device='GPU'
 except Exception as e:note(e)
 scene.world=bpy.data.worlds.new('Coast daylight');scene.world.use_nodes=True;nt=scene.world.node_tree
 def nd(n):return nt.nodes.new('ShaderNode'+n)
 def connect(a,b):nt.links.new(a,b)
 tc=nd('TexCoord');sep=nd('SeparateXYZ');connect(tc.outputs['Normal'],sep.inputs[0])
 h=nd('Math');h.operation='ABSOLUTE';connect(sep.outputs[2],h.inputs[0])
 ramp=nd('ValToRGB');ramp.color_ramp.elements[0].color=(.55,.75,1,1);ramp.color_ramp.elements[1].position=.36;ramp.color_ramp.elements[1].color=(.057,.245,.64,1)
 connect(h.outputs[0],ramp.inputs[0])
 bg=nt.nodes['Background'];bg.inputs[1].default_value=.78
 envs=Path(bpy.utils.system_resource('DATAFILES'))/'studiolights/world'
 env=next((envs/f for f in ['courtyard.exr','forest.exr','studio.exr'] if (envs/f).exists()),None)
 if env:
  e=nd('TexEnvironment');e.image=bpy.data.images.load(str(env));m=nd('MixRGB');light=nd('LightPath')
  connect(light.outputs['Is Glossy Ray'],m.inputs[0]);connect(ramp.outputs[0],m.inputs[1]);fill=nd('MixRGB');fill.blend_type='ADD';fill.inputs[0].default_value=.41;fill.inputs[2].default_value=(.32,.54,.84,1);connect(e.outputs[0],fill.inputs[1]);connect(fill.outputs[0],m.inputs[2]);connect(m.outputs[0],bg.inputs[0])
 else:connect(ramp.outputs[0],bg.inputs[0])
 bpy.ops.object.light_add(type='SUN',location=(-16,-22,31));sun=bpy.context.object
 sun.data.energy=3.8;sun.data.angle=.12;sun.data.color=(1,.865,.7)
 sun.rotation_euler=(-sun.location).to_track_quat('-Z','Y').to_euler()
 scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
 scene.view_settings.exposure=.56
 bpy.ops.mesh.primitive_plane_add(size=320,location=(0,0,-.012))
 floor=bpy.context.object;fm=bpy.data.materials.new('Render stage only');fm.use_nodes=True;floor.data.materials.append(fm)
 ft=fm.node_tree;bs=ft.nodes['Principled BSDF'];bs.inputs['Roughness'].default_value=.62
 tile=ft.nodes.new('ShaderNodeTexBrick');tile.offset=.0
 tile.inputs['Scale'].default_value=115;tile.inputs['Color1'].default_value=(.34,.28,.239,1);tile.inputs['Color2'].default_value=(.22,.215,.2,1);tile.inputs['Mortar'].default_value=(.08,.06,.045,1);tile.inputs['Mortar Size'].default_value=.0019;tile.inputs['Brick Width'].default_value=.75;tile.inputs['Row Height'].default_value=.53
 ft.links.new(tile.outputs[0],bs.inputs[0])
 bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam
 cam.data.clip_end=400;cam.data.sensor_fit='HORIZONTAL';cam.data.sensor_width=36
 scene.render.image_settings.file_format='JPEG';scene.render.image_settings.quality=94;scene.render.resolution_percentage=100
 views={'mansion':[('front',(-3,-63,5.1),(-4.5,0,7.15),29,1500,734),('entrance',(-4,-27,3.25),(0,-2.8,7.1),37,1040,960),('side',(53,6.5,7.1),(0,3,6.6),37,1100,660),('back',(0,74,6.4),(-1.5,15,6.4),36,1300,620)],
 'gate_lion':[('front',(0,-15,1.86),(0,0,2),39,1520,760),('entrance',(-4.1,-6.8,2.05),(-3.2,0,2.15),44,1200,940),('side',(12,-3,3),(0,0,1.85),29,1100,780),('back',(0,15.5,2.36),(0,0,2),39,1520,760)],
 'wall_piece':[('front',(2,-8,1.6),(2,0,1.5),44,1360,810),('entrance',(5.5,-8,2.5),(4.6,0,1.52),30,1440,760),('side',(-6,-2,2.6),(2,0,1.5),37,968,780),('back',(2,8,1.8),(2,0,1.5),44,1360,810)]}
 for label,xyz,aim,lens,w,h in views[name]:
  if len(args)>1 and label not in args[1:]:continue
  extra=[]
  if name=='wall_piece' and label=='entrance':
   for ob in objects:
    for offset in [-5,5,10]:
     other=ob.copy();scene.collection.objects.link(other);other.location.x+=offset;extra.append(other)
  cam.location=xyz;cam.rotation_euler=(V(aim)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=lens
  scene.render.resolution_x=w;scene.render.resolution_y=h
  scene.render.filepath=str(scene_model/(name+'_'+label+'.jpg'))
  bpy.ops.render.render(write_still=True);note(label)
  for other in extra:other.hide_render=True
try:
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.ops.import_scene.gltf(filepath=str(scene_model/(name+'_lod0.glb')))
 scene=bpy.context.scene;objects=[ob for ob in scene.objects if ob.type=='MESH']
 for ob in objects:
  me=ob.data
  assert me.users==1 and len(me.uv_layers)==2
  me.uv_layers[1].name='UV_bake';me.uv_layers[0].active_render=True;me.uv_layers.active_index=0
 for m in list(bpy.data.materials):
  if m.users:attach(m)
 note(len(objects),'objects',sum(len(o.data.loop_triangles) for o in objects))
 for a in bpy.context.screen.areas:
  if a.type=='VIEW_3D':
   a.spaces.active.region_3d.view_distance={'mansion':45,'gate_lion':11,'wall_piece':5}[name]
   a.spaces.active.region_3d.view_location={'mansion':(0,2,6),'gate_lion':(0,0,2),'wall_piece':(2,0,1.5)}[name]
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(scene_model/(name+'_textured.blend')),compress=True,relative_remap=False)
 bpy.ops.file.make_paths_relative()
 bpy.ops.wm.save_as_mainfile(filepath=str(scene_model/(name+'_textured.blend')),compress=True)
 note('Saved')
 studio(scene,objects);note('DONE')
except BaseException:note(traceback.format_exc())

