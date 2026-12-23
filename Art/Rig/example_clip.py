"""Example of the whole method: a 2 second breathing loop with both feet planted.

It only shows how to key, plant feet and export. It is not a finished animation.
Run:  blender -b Art/Rig/sheru_rigged.blend -P Art/Rig/example_clip.py
"""
import math
import os
import sys
import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "Tools"))
import export_clip

if not bpy.data.filepath:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "Art/Rig/sheru_rigged.blend"))
rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
pose = rig.pose.bones
for b in pose:
    b.rotation_mode = "XYZ"


def turn(bone, frame, x=0, y=0, z=0):
    pose[bone].rotation_euler = [math.radians(v) for v in (x, y, z)]
    pose[bone].keyframe_insert("rotation_euler", frame=frame)


# plant both feet: they now follow CTRL_LeftFoot and CTRL_RightFoot
for side in ("Left", "Right"):
    pose[side + "LowerLeg"].constraints["Leg IK"].influence = 1
    pose[side + "Foot"].constraints["Foot flat"].influence = 1

for frame, breath in ((0, 0), (30, 1), (60, 0)):
    pose["Hips"].location = (0, -.012 - .012 * breath, 0)      # local Y is up
    pose["Hips"].keyframe_insert("location", frame=frame)
    turn("Chest", frame, x=-2 * breath)
    turn("Head", frame, x=2 * breath)
    turn("ManeBack1", frame, x=2 * breath)
    for side, s in (("Left", 1), ("Right", -1)):
        turn(side + "UpperArm", frame, z=s * 3 * breath)
        turn(side + "LowerArm", frame, x=15 + 4 * breath)
        for finger in ("Index", "Middle", "Ring", "Little"):
            turn(side + finger + "Proximal", frame, x=20)
            turn(side + finger + "Intermediate", frame, x=25)

export_clip.save(rig, os.path.join(ROOT, "Art/Rig/example_clip.fbx"), 0, 60, loop=True)
