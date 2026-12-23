"""Low sun test. A five metre high, 0.8 m diameter column, camera distances in metres."""
from pathlib import Path
import bpy,math,os,traceback
from mathutils import Vector
root=Path(__file__).resolve().parents[3];base=root/'Art/Textures'
out=root/'Art/Models/mansion'
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=8;s.cycles.use_denoising=True;s.cycles.max_bounces=3
s.world=bpy.data.worlds.new('Overcast');s.world.use_nodes=True
bg=s.world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.52,.65,.8,1);bg.inputs[1].default_value=.8
bpy.ops.mesh.primitive_cylinder_add(vertices=96,radius=.4,depth=5,location=(0,0,2.5))
obj=bpy.context.object;me=obj.data;uv=me.uv_layers.active.data
for face in me.polygons:
 if len(face.vertices)!=4:continue
 face.use_smooth=True
 u0=None
 for j in face.loop_indices:
  x,y,z=me.vertices[me.loops[j].vertex_index].co
  u=.5+math.atan2(x,-y)/math.tau
  if u0 is None:u0=u
  u+=round(u0-u)
  uv[j].uv=(u,(z+2.5)/2)
mat=bpy.data.materials.new('limestone');obj.data.materials.append(mat);mat.use_nodes=True
tree=mat.node_tree;p=tree.nodes['Principled BSDF']
def tex(k):
 node=tree.nodes.new('ShaderNodeTexImage');node.image=bpy.data.images.load(str(base/('tex_trim_'+k+'.png')))
 if k!='basecolor':node.image.colorspace_settings.name='Non-Color'
 return node.outputs[0]
normal=tree.nodes.new('ShaderNodeNormalMap');tree.links.new(tex('normal'),normal.inputs[1])
mul=tree.nodes.new('ShaderNodeMixRGB');mul.blend_type='MULTIPLY';mul.inputs[0].default_value=.72
tree.links.new(tex('basecolor'),mul.inputs[1]);tree.links.new(tex('ao'),mul.inputs[2])
for src,key in [(mul.outputs[0],'Base Color'),(normal.outputs[0],'Normal'),(tex('roughness'),'Roughness'),(tex('metallic'),'Metallic')]:tree.links.new(src,p.inputs[key])
bpy.ops.mesh.primitive_plane_add(size=200)
bpy.ops.object.light_add(type='SUN');sun=bpy.context.object;sun.rotation_euler=Vector((-.96,.34,-.24)).to_track_quat('-Z','Y').to_euler();sun.data.energy=4.4;sun.data.angle=.04
bpy.ops.object.camera_add();cam=s.camera=bpy.context.object;cam.rotation_euler=Vector((0,1,0)).to_track_quat('-Z','Y').to_euler()
s.render.resolution_x=736;s.render.resolution_y=1080;s.render.resolution_percentage=100
s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=97
for distance in [2,10]:
 cam.location=(0,-distance,2.5);cam.data.lens=48 if distance==2 else 63
 s.render.filepath=str(out/f'pillar_{distance}m.jpg');bpy.ops.render.render(write_still=True)

