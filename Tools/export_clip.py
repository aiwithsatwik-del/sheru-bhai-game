"""Bake the animation in an open rig and save it as one game clip, then check it.

In a script:   import export_clip; export_clip.save(rig, "Art/Animations/sheru_idle.fbx", start, end, loop=True)
Command line:  blender -b my_scene.blend -P Tools/export_clip.py -- Art/Animations/sheru_idle.fbx 0 60 loop

Leg IK, planted feet and every other constraint are baked into the 55 game bones,
so the clip plays the same in Unity. The open scene is not saved.
"""
import os
import sys
import bpy


def world(rig):
    return {b.name: rig.matrix_world @ b.matrix for b in rig.pose.bones if b.bone.use_deform}


def gap(a, b):
    """Largest movement of any bone's head or tip-side axes, in metres (bones counted as 10 cm long)."""
    worst = (0, "")
    for n in a:
        d = max((a[n].translation - b[n].translation).length,
                *((a[n].col[i].to_3d().normalized() - b[n].col[i].to_3d().normalized()).length * .1 for i in range(3)))
        worst = max(worst, (d, n))
    return worst


def save(rig, path, start, end, loop=False):
    scene = bpy.context.scene
    scene.render.fps, scene.render.fps_base = 30, 1
    scene.frame_start, scene.frame_end = start, end
    for o in bpy.context.view_layer.objects:
        o.select_set(o == rig)
    bpy.context.view_layer.objects.active = rig
    frames = {}
    for f in range(start, end + 1):
        scene.frame_set(f)
        frames[f] = world(rig)
    if loop:
        d, n = gap(frames[start], frames[end])
        print("loop gap %.2f mm at %s" % (d * 1000, n))
        if d > .001:
            raise SystemExit("The first and last frame do not match. Fix the loop first.")
    low = min((m[n].translation.z, f, n) for f, m in frames.items() for n in ("LeftToes", "RightToes"))
    print("lowest toe bone: %.3f m at frame %d (standing is about %.3f m)" % (low[0], low[1], rig.data.bones["LeftToes"].head_local.z))
    bpy.ops.object.mode_set(mode="POSE")
    bpy.ops.pose.select_all(action="SELECT")
    bpy.ops.nla.bake(frame_start=start, frame_end=end, only_selected=False, visual_keying=True,
                     clear_constraints=True, use_current_action=False, bake_types={"POSE"})
    bpy.ops.object.mode_set(mode="OBJECT")
    worst = (0, "")
    for f in range(start, end + 1):
        scene.frame_set(f)
        worst = max(worst, gap(frames[f], world(rig)))
    print("bake error %.2f mm" % (worst[0] * 1000))
    rig.animation_data.action.name = os.path.splitext(os.path.basename(path))[0]
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    bpy.ops.export_scene.fbx(filepath=os.path.abspath(path), use_selection=True, object_types={"ARMATURE"},
                             apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y", add_leaf_bones=False,
                             use_armature_deform_only=True, bake_anim=True, bake_anim_use_all_bones=True,
                             bake_anim_use_nla_strips=False, bake_anim_use_all_actions=False,
                             bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0)
    print("saved", path, "frames", start, "to", end)
    return frames


if __name__ == "__main__" and "--" in sys.argv:
    a = sys.argv[sys.argv.index("--") + 1:]
    save(next(o for o in bpy.data.objects if o.type == "ARMATURE"), a[0], int(a[1]), int(a[2]), "loop" in a[3:])
