"""Makes a heavy Meshy or Tripo character light: clean, 18,000 triangles or less, new UVs, baked pictures.

Usage:
  python Tools/bring_character.py HEAVY.glb NAME HEIGHT_IN_METRES [--tris 16400] [--size 2048] [--whiskers LOW HIGH]
  python Tools/bring_character.py COLOURED.glb NAME HEIGHT_IN_METRES --colour-only

Writes Art/Kits/NAME/NAME_lod0.glb and NAME_basecolor/normal/orm.png. The second form keeps the light model and its UVs
and only takes the colours again, from a textured download of the same model. Whiskers become loose needles in a light
model, so --whiskers flattens them between two heights. The mouth of Tools/face/face.py needs an empty square in the
pictures: its place is printed as "patch" and kept in NAME_patch.json.
Run it once to see him, run Tools/paint_kit.py for the guides, write NAME_regions.json and NAME_marks.json from them, and
run both again: then the UVs are a few large named parts (Tools/uv_parts.py) instead of many small ones.
Next: Tools/lods.mjs, Tools/joints_from_shape.py, Tools/rig_biped.py, Tools/face/face.py, Tools/to_unity.py.
Needs: pip install bpy numpy pillow scipy xatlas
"""
import argparse
import json
import os

import bpy                 # first: it brings bmesh and mathutils
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
from scipy.ndimage import distance_transform_edt
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import spsolve

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAGE = .012                                            # metres the rays start outside the light model
PATCH = .085                                           # side of the empty square for the mouth, as a share of the picture


def activate(ob, extra=()):
    bpy.ops.object.select_all(action="DESELECT")
    for o in (*extra, ob):
        o.select_set(True)
    bpy.context.view_layer.objects.active = ob


def points(me):
    p = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", p)
    return p.reshape(-1, 3)


def load(path, height):
    """Feet on the floor, in the middle, looking to -Y."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(path))
    new = [o for o in bpy.data.objects if o not in before]
    parts = [o for o in new if o.type == "MESH"]
    activate(parts[0], parts)
    if len(parts) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    p = points(ob.data)
    k = height / np.ptp(p[:, 2])
    p = (p - [(p[:, 0].min() + p[:, 0].max()) / 2, 0, p[:, 2].min()]) * k
    ob.data.vertices.foreach_set("co", p.ravel())
    ob.data.update()
    return ob


def shave(ob, low, high):
    """Pulls everything thinner than a whisker on the front of the head flat, like a skin stretched over its root."""
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    left, small = set(bm.verts), []                    # whiskers that hang loose
    while left:
        todo = [left.pop()]
        piece = list(todo)
        while todo:
            for e in todo.pop().link_edges:
                for w in e.verts:
                    if w in left:
                        left.discard(w); todo.append(w); piece.append(w)
        if len(piece) < 3000:
            small += piece
    bmesh.ops.delete(bm, geom=small, context="VERTS")
    tree = BVHTree.FromBMesh(bm)
    front = np.percentile([v.co.y for v in bm.verts], 1)
    thin = set()
    for v in bm.verts:
        if low < v.co.z < high and v.co.y < front * .35 and tree.ray_cast(v.co - v.normal * 2e-5, -v.normal, .0048)[0] is not None:
            thin.add(v)
    for _ in range(4):
        thin |= {e.other_vert(v) for v in thin for e in v.link_edges}
    thin = list(thin)
    at = {v: i for i, v in enumerate(thin)}
    row, col, fixed = [], [], np.zeros((len(thin), 3))
    for v, i in at.items():
        for e in v.link_edges:
            w = e.other_vert(v)
            if w in at:
                row.append(i); col.append(at[w])
            else:
                fixed[i] += w.co
    n = len(thin)
    M = diags([float(len(v.link_edges)) for v in thin]) - coo_matrix((np.ones(len(row)), (row, col)), shape=(n, n))
    new = spsolve(M.tocsc(), fixed)
    for v, q in zip(thin, new):
        v.co = q
    # what was a whisker is now a heap of crushed triangles, and they would eat the whole triangle budget
    bmesh.ops.remove_doubles(bm, verts=thin, dist=.0016)
    bmesh.ops.dissolve_degenerate(bm, edges=list({e for v in thin if v.is_valid for e in v.link_edges}), dist=.0004)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(me)
    bm.free()
    print("whisker points flattened", n, "loose", len(small))


def lighten(ob, target, height, keep, tail_top, collar):
    """Most of the triangles stay in the face and the hands."""
    def step(to, group=None):
        m = ob.modifiers.new("less", "DECIMATE")
        m.ratio, m.use_collapse_triangulate = to / len(ob.data.polygons), True
        if group:
            m.vertex_group, m.vertex_group_factor = group, 3
        activate(ob)
        bpy.ops.object.modifier_apply(modifier=m.name)
    step(90000)
    p = points(ob.data) / height
    face = np.clip((p[:, 2] - .83) / .02, 0, 1) * np.clip((.02 - p[:, 1]) / .03, 0, 1)
    hands = np.clip((np.abs(p[:, 0]) - .265) / .02, 0, 1)
    tail = .3 * ((p[:, 1] > .10) & (p[:, 2] < tail_top))
    w = 1 - np.max([face * .8, hands * .6, tail], 0)
    if keep:                                           # a chain or another fine thing on the chest
        z = p[:, 2] * height
        w[(z > keep[0]) & (z < keep[1]) & (np.abs(p[:, 0]) < .09) & (p[:, 1] < -.03)] = .1
    if collar:
        z = p[:, 2] * height
        w[(z > collar[0]) & (z < collar[1]) & (np.abs(p[:, 0]) < .08)] = .15
    g = ob.vertex_groups.new(name="less")
    for v in np.unique(w.round(2)):
        g.add(np.nonzero(w.round(2) == v)[0].tolist(), float(v), "REPLACE")
    step(target, "less")
    ob.vertex_groups.clear()
    a = np.empty(len(ob.data.polygons)); ob.data.polygons.foreach_get("area", a)
    print("triangles", len(a), "smaller than 1 square mm:", int((a < 1e-6).sum()))


def unwrap(ob, height):
    """New UVs with more room for the head, and an empty square for the mouth."""
    import xatlas
    p = points(ob.data)
    f = np.empty(len(ob.data.polygons) * 3, np.int32)
    ob.data.polygons.foreach_get("vertices", f)
    f = f.reshape(-1, 3)
    k = 1 + .7 * np.clip((p[:, 2] / height - .82) / .04, 0, 1) * (np.abs(p[:, 0]) < .2 * height)
    q = p.copy()
    q[:, 2] -= .82 * height
    q *= k[:, None]
    e = q[f]
    area = np.linalg.norm(np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0]), axis=1).sum() / 2
    s = PATCH * np.sqrt(area / .62)                    # an extra square beside him, packed like everything else
    n = len(q)
    q = np.r_[q, np.array([[5, 0, 0], [5 + s, 0, 0], [5 + s, 0, s], [5, 0, s]], np.float32)]
    f = np.r_[f, [[n, n + 1, n + 2], [n, n + 2, n + 3]]]
    a = xatlas.Atlas()
    a.add_mesh(q.astype(np.float32), f.astype(np.uint32))
    c, o = xatlas.ChartOptions(), xatlas.PackOptions()
    c.max_iterations, c.normal_deviation_weight, c.max_cost = 3, 1.2, 6
    o.padding, o.resolution, o.bruteForce = 6, 2048, False
    a.generate(c, o)
    _, idx, uv = a[0]
    uv = uv[idx].reshape(-1, 3, 2)
    size = max(a.width, a.height)
    uv = uv * [a.width / size, a.height / size]
    sq = uv[-2:].reshape(-1, 2)
    lo, hi = sq.min(0), sq.max(0)
    mid, half = (lo + hi) / 2, (hi - lo).min() / 2
    layer = ob.data.uv_layers.new(name="UVMap") if not ob.data.uv_layers else ob.data.uv_layers[0]
    layer.data.foreach_set("uv", uv[:-2].astype(np.float32).ravel())
    patch = [round(float(mid[0]) * 1024), round(float(1 - mid[1]) * 1024), int(half * 1024) - 1]
    print("charts", a.chart_count, "used", round(a.utilization, 2), "patch", patch)
    return patch


def pixels(im):
    a = np.empty(im.size[0] * im.size[1] * 4, np.float32)
    im.pixels.foreach_get(a)
    return a.reshape(im.size[1], im.size[0], 4)[::-1]


def bake(kind, high, low, size, samples=1, **kw):
    im = bpy.data.images.new("bake_" + kind, size, size, float_buffer=False, alpha=True)
    im.colorspace_settings.name = "sRGB" if kind in ("DIFFUSE", "EMIT") and kw.pop("colour", True) else "Non-Color"
    im.generated_color = (0, 0, 0, 0)
    m = low.data.materials[0].node_tree.nodes
    m.active = m["bake"]
    m["bake"].image = im
    bpy.context.scene.cycles.samples = samples
    activate(low, (high,))
    bpy.ops.object.bake(type=kind, use_selected_to_active=True, cage_extrusion=CAGE, max_ray_distance=CAGE + .018, margin=0, **kw)
    return pixels(im)


def spread(a, mask):
    """Carries the edge colours outwards, so no seams show."""
    i = distance_transform_edt(~mask, return_distances=False, return_indices=True)
    return a[i[0], i[1]]


def save(a, mask, path):
    Image.fromarray((np.clip(spread(a[..., :3], mask), 0, 1) * 255 + .5).astype(np.uint8)).save(path)


def feed(mat, socket):
    """Lets the bake read one input of the heavy model's material, whatever drives it."""
    t = mat.node_tree
    b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
    out = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL")
    e = t.nodes.get("feed") or t.nodes.new("ShaderNodeEmission")
    e.name = "feed"
    for l in list(e.inputs[0].links):
        t.links.remove(l)
    s = b.inputs[socket]
    if s.is_linked:
        t.links.new(s.links[0].from_socket, e.inputs[0])
    else:
        v = s.default_value
        e.inputs[0].default_value = tuple(v) if hasattr(v, "__len__") else (v, v, v, 1)
    t.links.new(e.outputs[0], out.inputs[0])


def main():
    q = argparse.ArgumentParser()
    q.add_argument("heavy"); q.add_argument("name"); q.add_argument("height", type=float)
    q.add_argument("--tris", type=int, default=16400)
    q.add_argument("--size", type=int, default=2048)
    q.add_argument("--whiskers", type=float, nargs=2)
    q.add_argument("--keep", type=float, nargs=2, help="heights of a chain on the chest that needs its triangles")
    q.add_argument("--collar", type=float, nargs=2, help="heights of a thin collar that the neck comes through")
    q.add_argument("--tail-top", type=float, default=.45, help="share of the height below which the back keeps more triangles, for tail and hem")
    q.add_argument("--cage", type=float, default=CAGE, help="more, such as .018, when a flat cloth shows a dark stain")
    q.add_argument("--colour-only", action="store_true")
    a = q.parse_args()
    globals()["CAGE"] = a.cage
    folder = os.path.join(ROOT, "Art/Kits", a.name)
    os.makedirs(folder, exist_ok=True)
    out = lambda s: os.path.join(folder, f"{a.name}_{s}")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.world = bpy.data.worlds.new("w")
    high = load(a.heavy, a.height)
    high.name = "high"
    if a.colour_only:
        bpy.ops.import_scene.gltf(filepath=out("lod0.glb"))
        low = next(o for o in bpy.data.objects if o.type == "MESH" and o is not high)
    else:
        if a.whiskers:
            shave(high, *a.whiskers)
        low = high.copy()
        low.data = high.data.copy()
        s.collection.objects.link(low)
        lighten(low, a.tris, a.height, a.keep, a.tail_top, a.collar)
        while low.data.uv_layers:
            low.data.uv_layers.remove(low.data.uv_layers[0])
        if os.path.exists(out("regions.json")) and os.path.exists(out("marks.json")):
            from uv_parts import unwrap as by_parts
            patch, parts = by_parts(low, json.load(open(out("regions.json"))), json.load(open(out("marks.json"))), PATCH)
            json.dump(parts, open(out("parts.json"), "w"), indent=0)
        else:
            patch = unwrap(low, a.height)
        json.dump(patch, open(out("patch.json"), "w"))
        low.name = low.data.name = a.name
    for o in (high, low):
        o.data.shade_smooth()
    m = bpy.data.materials.new(a.name)
    m.use_nodes = True
    m.node_tree.nodes.new("ShaderNodeTexImage").name = "bake"
    low.data.materials.clear()
    low.data.materials.append(m)

    if os.environ.get("UV_ONLY"):                       # quick look at the sheet
        activate(low)
        bpy.ops.wm.save_as_mainfile(filepath=os.environ["UV_ONLY"])
        return
    if not a.colour_only:
        n = bake("NORMAL", high, low, a.size)
        mask = n[..., 3] > .5
        n[n[..., 2] < .6, :3] = (.5, .5, 1)             # the ray met the far side of a thin tip
        save(n, mask, out("normal.png"))
        shadow = bake("AO", high, low, a.size // 2, 24)
        small = shadow[..., 3] > .5
        Image.fromarray((spread(shadow[..., :3], small) * 255).astype(np.uint8)).resize((a.size,) * 2, Image.BILINEAR).save(out("ao.png"))
    painted = any(b.inputs["Base Color"].is_linked for t in high.data.materials for b in t.node_tree.nodes if b.type == "BSDF_PRINCIPLED")
    if painted:
        maps = {}
        for socket in ("Base Color", "Roughness", "Metallic"):
            for t in high.data.materials:
                feed(t, socket)
            maps[socket] = bake("EMIT", high, low, a.size, colour=socket == "Base Color")
        mask = maps["Base Color"][..., 3] > .5
        save(maps["Base Color"], mask, out("basecolor.png"))
        ao = np.asarray(Image.open(out("ao.png")).convert("L")) / 255
        save(np.dstack([ao, maps["Roughness"][..., 0], maps["Metallic"][..., 0]]), mask, out("orm.png"))
    else:
        print("The heavy model has no colours. Send a textured one and run --colour-only.")
    if not a.colour_only:
        m.node_tree.nodes.remove(m.node_tree.nodes["bake"])
        activate(low)
        bpy.ops.export_scene.gltf(filepath=out("lod0.glb"), export_format="GLB", use_selection=True)
    print("done", a.name, "coloured" if painted else "without colours")


if __name__ == "__main__":
    main()
