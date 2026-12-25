"""Four-side orthographic model check from the delivered rig."""
import sys,os,bpy
from pathlib import Path
from mathutils import Vector
from math import pi
name = sys.argv[-1]
root = Path.cwd()
bpy.ops.wm.open_mainfile(filepath=str(root/'Art/Rig'/(name+'_rigged.blend')))
scene = bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=3
scene.cycles.use_denoising=True
scene.render.resolution_percentage = 100
scene.render.resolution_x = 1520
scene.render.resolution_y = 680
scene.view_settings.view_transform='AgX'
scene.world = bpy.data.worlds.new('Softbox')
scene.world.color = (.65,.63,.60)
def lamp(p,energy,size):
    bpy.ops.object.light_add(type='AREA',location=p)
    o=bpy.context.object
    o.data.energy=energy
    o.data.shape='DISK'
    o.data.size=size
    o.rotation_euler=(Vector((0,0,.96))-o.location).to_track_quat('-Z','Y').to_euler()
lamp((-3,-4,4),360,4)
lamp((3,1,4),440,3)
bpy.ops.object.camera_add(location=(0,-6,.84),rotation=(pi/2,0,0))
cam=bpy.context.object
cam.data.type='ORTHO'
cam.data.ortho_scale=4.62 if name in ('cafe_chef','town_uncle') else 4.15
scene.camera=cam
model=bpy.data.objects[name]
for o in list(scene.objects):
    if o.type=='MESH' and o!=model:o.hide_render=True
for i,angle in enumerate([0,90,180,270]):
    o=model.copy()
    scene.collection.objects.link(o)
    o.rotation_mode='XYZ'
    o.rotation_euler.z=angle*pi/180
    o.location.x=(i-1.5)*cam.data.ortho_scale/4
model.hide_render=True
folder = root/'Docs/Art/cafe_life/people'
folder.mkdir(parents=True,exist_ok=True)
scene.render.filepath=str(folder/(name+'.png'))
bpy.ops.render.render(write_still=True)
