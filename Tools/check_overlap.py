"""Finds hands, arms and legs that go through the body in a clip, frame by frame, on the real model.
Usage: python Tools/check_overlap.py Art/Animations/sheru_walk.fbx [more clips ...]
       python Tools/check_overlap.py --rig Art/Rig/sherini_rigged.blend Art/Animations/sherini/sherini_walk.fbx
Needs: pip install bpy numpy. "deep" is how far the worst point is inside, in centimetres.
Deeper than 1 cm is FIX. "triangles" counts how many cross: it also catches a hand under an open coat.
Phones, keys and vehicles are not in the test. A hand that rests on the body on purpose may touch it, not enter it."""
import os
import sys

import bpy
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FINGERS = ("Thumb", "Index", "Middle", "Ring", "Little")
LIMIT = 1.0         # cm


def parts(ob):
    """Every point belongs to the bone that moves it most. Returns points and triangles of each body part."""
    names = {g.index: g.name for g in ob.vertex_groups}
    bone = [names[max(v.groups, key=lambda g: g.weight).group] for v in ob.data.vertices]
    ob.data.calc_loop_triangles()
    tris = [tuple(t.vertices) for t in ob.data.loop_triangles]

    def part(bones):
        pts = {i for i, b in enumerate(bone) if b in bones}
        return pts, [t for t in tris if all(i in pts for i in t)]
    out = {"body": part({"Hips", "Spine", "Chest", "UpperChest", "LeftUpperLeg", "RightUpperLeg"}),
           "head": part({"Head", "Neck"})}
    for s in ("Left", "Right"):
        low = s.lower()
        out[low + " leg"] = part({s + b for b in ("UpperLeg", "LowerLeg", "Foot", "Toes")})
        out[low + " shin"] = part({s + b for b in ("LowerLeg", "Foot", "Toes")})
        out[low + " forearm"] = part({s + "LowerArm"})
        out[low + " hand"] = part({s + "Hand"} | {b for b in set(bone) if b.startswith(s) and any(f in b for f in FINGERS)})
    return out


PAIRS = [("left leg", "right leg"), ("left hand", "body"), ("right hand", "body"), ("left forearm", "body"),
         ("right forearm", "body"), ("left hand", "head"), ("right hand", "head"), ("left hand", "right hand")]


def tree(points, tris):
    return BVHTree.FromPolygons(points, tris)


def inside(points, a, b, surface):
    worst = count = 0
    for i in a[0]:
        near, normal, _, d = surface.find_nearest(points[i], .15)
        if near is not None and d > .002 and (points[i] - near).dot(normal) < -.7 * d:
            count += 1
            worst = max(worst, d * 100)
    return worst if count > 4 else 0        # a few points beside an open edge are no overlap


def play(rig, path):
    """The clip on this rig, as local turns, so it also shows how it looks on another character."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.abspath(path), anim_offset=0)
    new = [o for o in bpy.data.objects if o not in before]
    src = next(o for o in new if o.type == "ARMATURE")
    first, last = (int(round(v)) for v in src.animation_data.action.frame_range)
    frames = []
    for f in range(first, last + 1):
        bpy.context.scene.frame_set(f)
        frames.append({b.name: src.matrix_world @ b.matrix for b in src.pose.bones})
    for o in new:
        bpy.data.objects.remove(o)
    local = {b.name: (b.parent.matrix_local.inverted() if b.parent else Matrix()) @ b.matrix_local for b in rig.data.bones}
    for d in frames:
        for p in rig.pose.bones:
            if p.name not in d:
                continue
            up = p.parent.name if p.parent else None
            m = local[p.name].inverted() @ (d[up].inverted() @ d[p.name] if up in d else d[p.name])
            p.rotation_mode, p.rotation_quaternion = "QUATERNION", m.to_quaternion()
            if p.name == "Hips":
                p.location = m.translation
        bpy.context.view_layer.update()
        yield


def main(rig_file, clips):
    bad = 0
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(rig_file))
    rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    for p in rig.pose.bones:
        for c in list(p.constraints):
            p.constraints.remove(c)
    body = max((o for o in bpy.data.objects if o.type == "MESH"), key=lambda o: len(o.data.vertices))
    part = parts(body)
    for path in clips:
        found = {}
        shins = (999, 0)
        for f, _ in enumerate(play(rig, path)):
            ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
            mesh = ev.to_mesh()
            pts = [body.matrix_world @ v.co for v in mesh.vertices]
            ev.to_mesh_clear()
            trees = {n: tree(pts, part[n][1]) for n in {n for p in PAIRS for n in p} | {"right shin"}}
            for a, b in PAIRS:
                deep = inside(pts, part[a], part[b], trees[b])
                cross = len(trees[a].overlap(trees[b])) 
                if cross < 8:
                    deep = 0            # a part that goes in must cross the surface
                if deep > .3 or cross > 20:
                    found.setdefault((a, b), []).append((deep, cross, f))
            shins = min(shins, (min(trees["right shin"].find_nearest(pts[i])[3] for i in part["left shin"][0]) * 100, f))
        fix = [k for k, v in found.items() if max(x[0] for x in v) > LIMIT]
        bad += bool(fix)
        print(f"{os.path.basename(path)}: {'FIX' if fix else 'ok'}   closest the lower legs come: {shins[0]:.1f} cm at frame {shins[1]}")
        for (a, b), v in found.items():
            deep, _, f = max(v)
            print(f"  {'FIX' if (a, b) in fix else 'ok '} {a} in {b}: {deep:.1f} cm deep at frame {f}, up to {max(x[1] for x in v)} triangles, frames {', '.join(str(x[2]) for x in v)}")
    print("PASS" if not bad else f"{bad} clips to fix")
    return bad


if __name__ == "__main__":
    args, rig_path = sys.argv[1:], os.path.join(ROOT, "Art/Rig/sheru_rigged.blend")
    if args[:1] == ["--rig"]:
        rig_path, args = args[1], args[2:]
    if not args:
        sys.exit(__doc__)
    sys.exit(bool(main(rig_path, args)))
