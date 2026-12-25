"""Put the shared Sheru Bhai skeleton into a character and attach the mesh.

Usage:
  python rig_biped.py JOINTS.json OUT_DIR LOD0.glb [LOD1.glb LOD2.glb]

Every character gets the same bone names (Unity Humanoid), so one animation
works on all of them. Only JOINTS.json changes: joint positions in metres, Y up,
facing +Z, the character's left is +X. See sheru_joints.json.
Writes NAME_rigged.blend, .fbx and .glb. Needs: pip install bpy numpy
"""
import json, os, sys
import bpy, bmesh
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree

UP = lambda p: Vector((p[0], -p[2], p[1]))          # Y up to Blender's Z up
SPINE = ["Hips", "Spine", "Chest", "UpperChest", "Neck", "Head", "HeadEnd"]
FINGER = ["Proximal", "Intermediate", "Distal"]


def activate(ob, extra=()):
    bpy.ops.object.select_all(action="DESELECT")
    for o in extra:
        o.select_set(True)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob


def build_skeleton(d):
    J = {k: UP(v) for k, v in d["joints"].items()}
    arm = bpy.data.armatures.new("Skeleton")
    rig = bpy.data.objects.new(d["name"] + "_rig", arm)
    bpy.context.collection.objects.link(rig)
    activate(rig)
    bpy.ops.object.mode_set(mode="EDIT")
    front, back_up = Vector((0, -1, 0)), Vector((0, 0, 1))

    def bone(name, head, tail, parent, z, joined=False, deform=True):
        b = arm.edit_bones.new(name)
        b.head, b.tail = head, tail
        b.align_roll(z)                               # +X turns the bone towards z: the natural bend
        if parent:
            b.parent = arm.edit_bones[parent]
            b.use_connect = joined
        b.use_deform = deform
        return b

    for i, n in enumerate(SPINE[:-1]):
        bone(n, J[n], J[SPINE[i + 1]], SPINE[i - 1] if i else None, front, bool(i))
    for s in ("Left", "Right"):
        bone(s + "Shoulder", J[s + "Shoulder"], J[s + "UpperArm"], "UpperChest", front)
        bone(s + "UpperArm", J[s + "UpperArm"], J[s + "LowerArm"], s + "Shoulder", front, True)
        bone(s + "LowerArm", J[s + "LowerArm"], J[s + "Hand"], s + "UpperArm", front, True)
        F = {f: [UP(p) for p in d["fingers"][s + f]] for f in ("Thumb", "Index", "Middle", "Ring", "Little")}
        knuckle = F["Middle"][0]
        across = F["Index"][0] - F["Little"][0]
        outward = across.cross(knuckle - J[s + "Hand"]).normalized() * (1 if s == "Left" else -1)
        if outward.x * (1 if s == "Left" else -1) < 0:
            outward = -outward                        # back of the hand
        bone(s + "Hand", J[s + "Hand"], J[s + "Hand"].lerp(knuckle, .9), s + "LowerArm", -outward, True)
        for f, p in F.items():
            for i, part in enumerate(FINGER):
                z = -outward if f != "Thumb" else across * -1 + outward * -.4
                bone(f"{s}{f}{part}", p[i], p[i + 1], s + "Hand" if i == 0 else f"{s}{f}{FINGER[i-1]}", z, i > 0)
        bone(s + "UpperLeg", J[s + "UpperLeg"], J[s + "LowerLeg"], "Hips", front)
        bone(s + "LowerLeg", J[s + "LowerLeg"], J[s + "Foot"], s + "UpperLeg", -front, True)
        bone(s + "Foot", J[s + "Foot"], J[s + "Toes"], s + "LowerLeg", back_up, True)
        bone(s + "Toes", J[s + "Toes"], J[s + "ToesEnd"], s + "Foot", back_up, True)
    for n, e in d.get("extra_bones", {}).items():
        bone(n, UP(e["head"]), UP(e["tail"]), e["parent"], front)
    # helpers for posing in Blender only; they are not exported
    for s in ("Left", "Right"):
        a = J[s + "Foot"]
        bone("CTRL_" + s + "Foot", a, J[s + "Toes"], None, back_up, deform=False)
        k = J[s + "LowerLeg"] + Vector((0, -2, 0))     # far away, so the knees do not swing sideways
        bone("CTRL_" + s + "Knee", k, k + Vector((0, -.08, 0)), None, back_up, deform=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    for s in ("Left", "Right"):
        ik = rig.pose.bones[s + "LowerLeg"].constraints.new("IK")
        ik.name = "Leg IK"
        ik.target, ik.subtarget = rig, "CTRL_" + s + "Foot"
        ik.pole_target, ik.pole_subtarget = rig, "CTRL_" + s + "Knee"
        ik.chain_count, ik.influence = 2, 0           # set influence to 1 to plant the feet
        best = None
        for deg in range(-180, 180, 5):               # pole angle that leaves the rest pose alone
            ik.pole_angle, ik.influence = np.radians(deg), 1
            bpy.context.view_layer.update()
            e = (rig.pose.bones[s + "LowerLeg"].head - rig.data.bones[s + "LowerLeg"].head_local).length
            if best is None or e < best[0]:
                best = (e, deg)
        ik.pole_angle, ik.influence = np.radians(best[1]), 0
        flat = rig.pose.bones[s + "Foot"].constraints.new("COPY_ROTATION")
        flat.name, flat.target, flat.subtarget, flat.influence = "Foot flat", rig, "CTRL_" + s + "Foot", 0
        print(s, "leg IK pole angle", best[1], "rest error mm", round(best[0] * 1000, 2))
    return rig


def merge_split_verts(ob):
    """GLB splits vertices at texture borders; join them so the skin has no cracks."""
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(ob.data); bm.free()
    if ob.data.has_custom_normals:
        activate(ob); bpy.ops.mesh.customdata_custom_splitnormals_clear()
    ob.data.shade_smooth()


def weights(ob):
    W = np.zeros((len(ob.data.vertices), len(ob.vertex_groups)), np.float32)
    for v in ob.data.vertices:
        for g in v.groups:
            W[v.index, g.group] = g.weight
    return W, [g.name for g in ob.vertex_groups]


def set_weights(ob, W, names, most=4):
    keep = np.argsort(-W, 1)[:, most:]
    np.put_along_axis(W, keep, 0, 1)
    W[W < .01] = 0
    W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
    ob.vertex_groups.clear()
    for i, n in enumerate(names):
        g = ob.vertex_groups.new(name=n)
        idx = np.nonzero(W[:, i])[0]
        for v in np.unique(np.round(W[idx, i], 3)):
            g.add(idx[np.round(W[idx, i], 3) == v].tolist(), float(v), "REPLACE")


def neighbours(ob):
    e = np.empty(len(ob.data.edges) * 2, np.int32); ob.data.edges.foreach_get("vertices", e)
    return e.reshape(-1, 2)


def smooth(W, e, n, mask=None):
    for _ in range(n):
        S = np.zeros_like(W); c = np.zeros(len(W))
        np.add.at(S, e[:, 0], W[e[:, 1]]); np.add.at(S, e[:, 1], W[e[:, 0]])
        np.add.at(c, e.ravel(), 1)
        new = .5 * W + .5 * S / np.maximum(c, 1)[:, None]
        W = new if mask is None else np.where(mask[:, None], new, W)
    return W


def hair_vertices(ob, d, root, what="hair"):
    """Points of the materials named by colour in the id map: {"id_map": FILE, "color": "#..." or a list, "above": height}."""
    import bpy
    h = d.get(what)
    if not h or "color" not in h:
        return np.zeros(len(ob.data.vertices), bool)
    im = bpy.data.images.load(os.path.join(root, h["id_map"])); w, hh = im.size
    px = np.empty(w * hh * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(hh, w, 4)[..., :3]
    colours = [h["color"]] if isinstance(h["color"], str) else h["color"]
    c = np.array([[int(k[i:i + 2], 16) / 255 for i in (1, 3, 5)] for k in colours])
    uv = ob.data.uv_layers.active.data
    hit, tot = np.zeros(len(ob.data.vertices)), np.zeros(len(ob.data.vertices))
    for p in ob.data.polygons:
        m = sum((uv[i].uv for i in p.loop_indices), Vector((0, 0))) / len(p.loop_indices)
        ok = np.abs(px[min(int(m.y * hh), hh - 1), min(int(m.x * w), w - 1)] - c).max(1).min() < .06
        for v in p.vertices:
            hit[v] += ok; tot[v] += 1
    bpy.data.images.remove(im)
    return (hit / np.maximum(tot, 1) > .5) & (np.array([v.co.z for v in ob.data.vertices]) > h.get("above", -9))


def sample(points, v, f, W):
    """Weights at the closest place on another skinned mesh."""
    from mathutils.bvhtree import BVHTree
    from mathutils.interpolate import poly_3d_calc
    v = [Vector(p) for p in v.tolist()]; t = BVHTree.FromPolygons(v, f.tolist())
    out = np.zeros((len(points), W.shape[1]), np.float32)
    for n, p in enumerate(points):
        q, _, i, _ = t.find_nearest(p); vs = f[i]
        for j, w in zip(vs, poly_3d_calc([v[j] for j in vs], q)):
            out[n] += W[j] * w
    return out


def shells(n, e):
    """Vertices joined by edges get the same number."""
    par = np.arange(n)
    while True:
        m = np.minimum(par[e[:, 0]], par[e[:, 1]]); new = par.copy()
        np.minimum.at(new, e[:, 0], m); np.minimum.at(new, e[:, 1], m); new = new[new]
        if (new == par).all():
            return par
        par = new


def skirt_weights(W, P, e, ix, d, cloth):
    """A long coat or dress: each side goes with its own thigh, so the legs do not come through."""
    top, bottom, blend = d["skirt"]["top"], d["skirt"]["bottom"], d["skirt"]["blend"]
    par = np.where(cloth, 0, -1) if cloth.any() else shells(len(P), e)      # a coat that is one piece with the body is found by its colour
    for s in np.unique(par[par >= 0]):
        k = par == s; q = P[k]
        if not cloth.any() and (np.ptp(q[:, 0]) < .3 or q[:, 2].min() > bottom or q[:, 2].max() < top + .1 or q[:, 2].min() < d["skirt"].get("floor", 0)):
            continue
        ease = lambda t: t * t * (3 - 2 * t)
        down = ease(np.clip((top - q[:, 2]) / (top - bottom), 0, 1)); left = ease(np.clip(q[:, 0] / blend / 2 + .5, 0, 1))
        N = W[k]; legs = [i for n, i in ix.items() if "Leg" in n or "Foot" in n or "Toes" in n or "Tail" in n]
        N[:, ix["Hips"]] += N[:, legs].sum(1); N[:, legs] = 0; N *= 1 - down[:, None]
        N[:, ix["LeftUpperLeg"]] += down * left; N[:, ix["RightUpperLeg"]] += down * (1 - left)
        W[k] = N
        print("skirt vertices:", int((down > 0).sum()))
    return W


def skin_from(ob, rig, d, root):
    """For bodies made from Sheru's: copy his weights. A separate head shell follows Neck and Head."""
    s = np.load(os.path.join(root, d["weights_from"])); names = [str(n) for n in s["names"]]
    P = np.array([v.co for v in ob.data.vertices]); e = neighbours(ob)
    W = sample([v.co for v in ob.data.vertices], s["v"], s["f"], s["w"])
    par = shells(len(P), e)
    low = np.full(len(P), 9.); np.minimum.at(low, par, P[:, 2])
    head = low[par] > d.get("head_shell_above", 9)
    W = smooth(W, e, 3, ~head)
    ix = {n: i for i, n in enumerate(names)}; neck, top = d["joints"]["Neck"][1], d["joints"]["Head"][1]
    up = np.clip((P[head, 2] - neck) / (top - .03 - neck), 0, 1)
    W[head] = 0; W[head, ix["Head"]] = .5 + .5 * up; W[head, ix["Neck"]] = .5 - .5 * up
    keep = [n for n in names if n in rig.data.bones]; W = W[:, [ix[n] for n in keep]]
    print(ob.name, "weights copied, head vertices:", int(head.sum()))
    ob.parent = rig; ob.modifiers.new("Armature", "ARMATURE").object = rig
    set_weights(ob, W, keep)


def skin_body(ob, rig, d, root):
    if d.get("weights_from"):
        return skin_from(ob, rig, d, root)
    activate(rig, (ob,))
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    W, names = weights(ob)
    empty = W.sum(1) < .01
    print(ob.name, "vertices without automatic weight:", int(empty.sum()))
    if empty.any():
        kd = KDTree(int((~empty).sum()))
        for i in np.nonzero(~empty)[0]:
            kd.insert(ob.data.vertices[i].co, int(i))
        kd.balance()
        for i in np.nonzero(empty)[0]:
            W[i] = W[kd.find(ob.data.vertices[i].co)[1]]
    P = np.array([v.co for v in ob.data.vertices]); ix = {n: i for i, n in enumerate(names)}
    e = neighbours(ob)
    # accessories have their own bones and must not pull on the body
    for n in d.get("extra_bones", {}):
        if n == "Pendant" and n in ix:
            W[:, ix["UpperChest"]] += W[:, ix[n]]; W[:, ix[n]] = 0
    # the jacket skirt follows the hips more than the thighs
    J = d["joints"]; hip = J["Hips"][1]; leg = J["LeftUpperLeg"][1]
    k = np.clip((P[:, 2] - (leg - .02)) / .10, 0, 1) * .55
    for s in ("Left", "Right"):
        i = ix[s + "UpperLeg"]; W[:, ix["Hips"]] += W[:, i] * k; W[:, i] *= 1 - k
    if d.get("skirt") or "Tail1" in ix:                # a wide coat hangs close to the hands, but must not follow them
        for s, side in (("Left", 1), ("Right", -1)):
            for n, i in ix.items():
                if n == s + "LowerArm" or n.startswith(s + "Hand") or any(f in n for f in FINGER) and n.startswith(s):
                    joint = J[s + "LowerArm"] if n == s + "LowerArm" else J[s + "Hand"]
                    W[P[:, 0] * side < joint[0] * side - .08, i] = 0
        lost = W.sum(1) < .01
        W[lost, ix["Hips"]] = 1
        W /= W.sum(1, keepdims=True)
    W = smooth(W, e, 2)
    if d.get("skirt"):
        W = skirt_weights(W, P, e, ix, d, hair_vertices(ob, d, root, "skirt"))
    hair = hair_vertices(ob, d, root)
    if hair.any():
        neck, head = J["Neck"][1], J["Head"][1]
        x, depth, y = P[:, 0], -P[:, 1], P[:, 2]
        H = np.zeros_like(W)
        up = np.clip((y - neck) / (head - .03 - neck), 0, 1)      # beard and throat: neck to head
        H[:, ix["Head"]] = up; H[:, ix["Neck"]] = 1 - up
        if "ManeBack1" in ix:
            b = d["extra_bones"]; y1, y2 = b["ManeBack1"]["head"][1], b["ManeBack2"]["head"][1]
            behind = np.clip((-depth - .06) / .06, 0, 1)
            t2 = np.clip((y1 - y) / (y1 - y2), 0, 1); t3 = np.clip((y2 + .03 - y) / .10, 0, 1)
            B = np.zeros_like(W); B[:, ix["Head"]] = 1 - t2; B[:, ix["ManeBack1"]] = t2 * (1 - t3); B[:, ix["ManeBack2"]] = t2 * t3
            H = H * (1 - behind[:, None]) + B * behind[:, None]
        W = np.where(hair[:, None], H, W)
        for n in ("ManeBack1", "ManeBack2"):
            if n in ix:
                move = ~hair; W[move, ix["UpperChest"]] += W[move, ix[n]]; W[move, ix[n]] = 0
        W = smooth(W, e, 4)
        print("hair vertices:", int(hair.sum()))
    stiff = hair_vertices(ob, d, root, "stiff")         # a chain that is one piece with the body must not bend
    if stiff.any():
        W[stiff] = 0; W[stiff, ix[d["stiff"]["bone"]]] = 1
    set_weights(ob, W, names)
    return names


def main():
    jf, out, *glbs = sys.argv[1:]
    d = json.load(open(jf)); root = os.environ.get("REPO", os.getcwd())
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rig = build_skeleton(d)
    bodies = []
    for g in glbs:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.abspath(g))
        new = [o for o in bpy.data.objects if o not in before]
        parts = [o for o in new if o.type == "MESH"]
        for o in parts:
            activate(o); bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
            merge_split_verts(o)
        for o in new:
            if o.type != "MESH":
                bpy.data.objects.remove(o)
        for o in parts:
            part = next((v for k, v in d.get("attach", {}).items() if k in o.name), None)
            if part:                                                  # rigid accessory
                o.parent = rig
                o.modifiers.new("Armature", "ARMATURE").object = rig
                pend = d.get("extra_bones", {}).get("Pendant") if "Chain" in o.name else None
                a = o.vertex_groups.new(name=part); b = o.vertex_groups.new(name="Pendant") if pend else None
                for v in o.data.vertices:
                    low = bool(pend) and v.co.z < pend["head"][1] - .012
                    (b if low else a).add([v.index], 1, "REPLACE")
            elif not bodies:
                skin_body(o, rig, d, root); bodies.append(o)
            else:                                                     # lighter body: copy from the first
                src = bodies[0]; W, names = weights(src)
                bv = src.data.polygons; from mathutils.bvhtree import BVHTree
                from mathutils.interpolate import poly_3d_calc
                t = BVHTree.FromPolygons([v.co for v in src.data.vertices], [p.vertices[:] for p in bv])
                N = np.zeros((len(o.data.vertices), len(names)), np.float32)
                for v in o.data.vertices:
                    q, _, f, _ = t.find_nearest(v.co); vs = bv[f].vertices[:]
                    for i, w in zip(vs, poly_3d_calc([src.data.vertices[i].co for i in vs], q)):
                        N[v.index] += W[i] * w
                set_weights(o, N, names); o.parent = rig
                o.modifiers.new("Armature", "ARMATURE").object = rig
                bodies.append(o)
    # one material, shared by every part
    mats = [m for m in bpy.data.materials if m.users]
    for o in bpy.data.objects:
        if o.type == "MESH" and mats:
            o.data.materials.clear(); o.data.materials.append(mats[0])
    for m in list(bpy.data.materials):
        if m is not mats[0]:
            bpy.data.materials.remove(m)
    for _ in range(3):
        bpy.data.orphans_purge(do_recursive=True)
    for o in bpy.data.objects:
        if o.type == "MESH":
            bad = [v.index for v in o.data.vertices if not .98 < sum(g.weight for g in v.groups) < 1.02]
            print(o.name, len(o.data.polygons), "triangles, badly weighted vertices:", len(bad),
                  "most bones per vertex:", max(len(v.groups) for v in o.data.vertices))
    n = os.path.join(os.path.abspath(out), d["name"] + "_rigged")
    activate(rig, [o for o in bpy.data.objects if o.type == "MESH"])
    bpy.ops.export_scene.fbx(filepath=n + ".fbx", use_selection=True, object_types={"MESH", "ARMATURE"},
                             apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y", add_leaf_bones=False,
                             use_armature_deform_only=True, bake_anim=False, use_tspace=True, mesh_smooth_type="FACE", path_mode="STRIP")
    bpy.ops.export_scene.gltf(filepath=n + ".glb", export_format="GLB", use_selection=True, export_def_bones=True, export_animations=False)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=n + ".blend", compress=True)
    print("bones exported:", sum(b.use_deform for b in rig.data.bones))


if __name__ == "__main__":
    main()
