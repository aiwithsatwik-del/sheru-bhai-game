from pathlib import Path
import bpy,traceback,os
from mathutils import Vector as V
root=Path(__file__).resolve().parents[3]
key='gorilla_bodyguard';out=root/'Art/Textures'/key
log=Path(os.environ['TEMP'])/'guardtest.txt'
def note(*a):
 with log.open('a') as fp:print(*a,file=fp)
try:
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.ops.import_scene.gltf(filepath=str(root/'Art/Kits'/key/(key+'_lod0.glb')))
 scene=bpy.context.scene
 obs={o.name:o for o in scene.objects if o.type=='MESH'}
 m=bpy.data.materials.new('Guard');m.use_nodes=True
 nt=m.node_tree;p=nt.nodes.get('Principled BSDF')
 def node(n):return nt.nodes.new('ShaderNode'+n)
 def tex(channel):
  t=node('TexImage');t.image=bpy.data.images.load(str(out/(key+'_'+channel+'.png')))
  if channel!='basecolor':t.image.colorspace_settings.name='Non-Color'
  return t.outputs[0]
 n=node('NormalMap')
 nt.links.new(tex('normal'),n.inputs['Color']);nt.links.new(n.outputs[0],p.inputs['Normal'])
 for suffix,socket in [('roughness','Roughness'),('metallic','Metallic'),('basecolor','Base Color')]:nt.links.new(tex(suffix),p.inputs[socket])
 for ob in obs.values():
  ob.data.materials.clear();ob.data.materials.append(m)
 length=2.28;height=2.12;name='gorilla_bodyguard';renders=out/'review';renders.mkdir(exist_ok=True)
 code=Path(__file__).with_name('build.py').read_text(encoding='utf-8-sig')
 exec('def render(obs):'+code.split('def render(obs):')[1].split('\ntry:\n exec(')[0])
 render(obs)
except BaseException:note(traceback.format_exc())
