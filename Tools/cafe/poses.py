"""Check the finished skin using Sheru's actual locomotion and G55 poses.
blender -b -P Tools/cafe/poses.py -- cafe_host
"""
import bpy, sys, tempfile
from pathlib import Path
from math import radians, pi
from mathutils import Quaternion, Vector, Matrix
root = Path.cwd()
sys.path.insert(0,str(root/'Tools'))
from retarget_bvh import aim, set_rotations
from export_clip import save, gap, world
name = sys.argv[-1]
# Transform source pose relative to the real rest skeleton, not FBX frame zero.
bpy.ops.wm.open_mainfile(filepath=str(root/'Art/Rig/sheru_rigged.blend'))
source = next(o for o in bpy.data.objects if o.type=='ARMATURE')
rest = {b.name:b.matrix_local.to_quaternion().inverted() for b in source.data.bones}
motion = []
for clip in ['walk','run']:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = 30
    bpy.ops.import_scene.fbx(filepath=str(root/f'Art/Animations/sheru_{clip}.fbx'), anim_offset=0)
    src = next(o for o in bpy.data.objects if o.type=='ARMATURE')
    end = src.animation_data.action.frame_range[1]
    for step in range(4):
        bpy.context.scene.frame_set(round(step*end/4))
        motion.append({b.name:(src.matrix_world@b.matrix).to_quaternion()@rest[b.name]
                        for b in src.pose.bones if b.name in rest})
bpy.ops.wm.open_mainfile(filepath=str(root/'Art/Rig'/(name+'_rigged.blend')))
model = bpy.data.objects[name]
rig = model.parent
scene = bpy.context.scene
bones = rig.data.bones
for o in scene.objects:
    if o.type=='MESH': o.hide_render=True
for level,suffix in enumerate(['','.001','.002']):
    ob = bpy.data.objects[name+suffix]
    budget = ([7000,2500,600] if name.startswith('town') else [9000,3000,700])[level]
    assert len(ob.data.polygons)<=budget, (name,level,len(ob.data.polygons),budget)
    assert all(abs(sum(g.weight for g in v.groups)-1)<.02 for v in ob.data.vertices)
    if level<2: assert len(ob.data.shape_keys.key_blocks)==11
    print('PASS',name,level,len(ob.data.polygons),'triangles')
rot = lambda axis,angle: Quaternion(Vector(axis),radians(angle))
poses = ['walk']*4+['run']*4+['fist','reach','elbow','crouch','high step','turn','tail','sit']
for frame,pose in enumerate(poses):
    q = {b.name:Quaternion() for b in bones if b.use_deform}
    if frame<8:
        q.update({n:v for n,v in motion[frame].items() if n in q})
    if pose=='reach':
        for key in ['LeftUpperArm','LeftLowerArm','LeftHand']:
            q[key]=aim(bones,key,Vector((.2,-.15,1)))
        q['LeftShoulder']=rot((0,1,0),-27)
    if pose in ['elbow','fist']:
        q['LeftLowerArm']=aim(bones,'LeftLowerArm',Vector((.07,-.97,.24)))
        q['LeftHand']=q['LeftLowerArm']
    if pose in ['high step','crouch','sit']:
        for side in ['Left','Right']:
            if pose=='high step' and side=='Right':continue
            q[side+'UpperLeg']=rot((1,0,0),-85 if pose=='high step' else -81 if pose=='crouch' else -86)
            q[side+'LowerLeg']=rot((1,0,0),29 if pose=='crouch' else -4)
        if pose=='crouch':
            for key in ['Spine','Chest','UpperChest','Neck']:
                q[key]=rot((1,0,0),20)
        if pose=='sit':
            for i in range(4): q['Tail'+str(i+1)]=rot((1,0,0),58)
    if pose=='tail':
        for i,angle in enumerate([40,-15,-55,25]): q['Tail'+str(i+1)] = rot((0,1,0),angle)
    if pose=='turn': q['Head']=rot((0,0,1),30)
    set_rotations(rig,q)
    for b in rig.pose.bones:
        if b.name.endswith(('Proximal','Intermediate','Distal')):
            b.rotation_quaternion=rot((1,0,0), (31 if 'Thumb' in b.name else 65) if pose=='fist' else 8)
        if b.bone.use_deform: b.keyframe_insert('rotation_quaternion',frame=frame)
    scene.frame_set(frame)
    if pose=='turn':
        model.data.shape_keys.key_blocks['jaw_open'].value=.68
        model.data.shape_keys.key_blocks['smile'].value=.65
    bpy.context.view_layer.update()
    obj = model.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = bpy.data.meshes.new_from_object(obj)
    for angle in [0,90,180]:
        o=bpy.data.objects.new(pose,mesh)
        scene.collection.objects.link(o)
        o.rotation_euler.z=radians(angle)
        row,col = divmod(frame,4)
        o.location=(1.12*(3*col+angle//90-5.5),0,(1.5-row)*2.15-.84)
    for key in ['jaw_open','smile']:model.data.shape_keys.key_blocks[key].value=0
scene.render.engine='CYCLES'
scene.cycles.samples=2
scene.cycles.use_denoising=True
scene.render.resolution_percentage=100
scene.render.resolution_x=2520
scene.render.resolution_y=1620
scene.world=bpy.data.worlds.new('Check')
scene.world.color=(.78,.78,.78)
bpy.ops.object.light_add(type='SUN',rotation=(.6,-.6,0))
bpy.context.object.data.energy=2
bpy.ops.object.camera_add(location=(0,-12,.06),rotation=(pi/2,0,0))
scene.camera=bpy.context.object
scene.camera.data.type='ORTHO'
scene.camera.data.ortho_scale=13.5
scene.render.filepath=str(root/'Art/Rig'/(name+'_pose_test.png'))
bpy.ops.render.render(write_still=True)
with tempfile.TemporaryDirectory() as tmp:
    before={}
    for f in range(16):
        scene.frame_set(f)
        before[f]=world(rig)
    save(rig,str(Path(tmp)/'skin_test.fbx'),0,15)
    errors=[]
    for f in range(16):
        scene.frame_set(f)
        errors.append(gap(before[f],world(rig))[0])
    assert max(errors)<.0001
    print('PASS',name,'bake error mm',max(errors)*1000)
