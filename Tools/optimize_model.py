"""Turn a heavy Tripo model into phone-ready versions.

Usage:
  python optimize_model.py INPUT.glb OUTPUT_DIR --name sheru --tris 12000 --tex 1024

Makes NAME_lod0/1/2.glb, plus normal, ao and edge maps baked from the heavy
model, and report.json with the numbers. Needs: pip install bpy numpy
"""
import argparse, json, os, sys, time
import bpy, bmesh
import numpy as np


def tris(ob):
    ob.data.calc_loop_triangles()
    return len(ob.data.loop_triangles)


def activate(ob, extra=()):
    bpy.ops.object.select_all(action="DESELECT")
    for o in extra:
        o.select_set(True)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob


def copy(ob, name):
    new = ob.copy()
    new.data = ob.data.copy()
    new.name = name
    bpy.context.collection.objects.link(new)
    return new


def reduce_to(ob, target):
    """Collapse in steps: a single huge step damages thin parts."""
    activate(ob)
    for _ in range(12):
        now = tris(ob)
        if now <= target * 1.01:
            break
        mod = ob.modifiers.new("reduce", "DECIMATE")
        mod.ratio = max(target / now, 0.2)
        mod.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return tris(ob)


def clean(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=max(ob.dimensions) * 1e-6)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=max(ob.dimensions) * 1e-7)
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context="VERTS")
    bm.to_mesh(ob.data)
    bm.free()


def new_image(name, size, color=False):
    img = bpy.data.images.new(name, size, size)
    img.colorspace_settings.name = "sRGB" if color else "Non-Color"
    return img


def bake(kind, high, low, img, size, **kw):
    mat = low.data.materials[0]
    node = mat.node_tree.nodes["bake_target"]
    node.image = img
    mat.node_tree.nodes.active = node
    activate(low, (high,))
    d = max(low.dimensions)
    bpy.ops.object.bake(type=kind, use_selected_to_active=True, cage_extrusion=d * 0.02,
                        max_ray_distance=d * 0.05, margin=max(4, size // 128), **kw)


def edge_map(normal_path, size, out):
    """Edge-wear mask: where the baked normal bends outward sharply."""
    img = bpy.data.images.load(normal_path)
    a = np.empty(size * size * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    n = a.reshape(size, size, 4)[..., :3] * 2 - 1
    c = np.gradient(n[..., 0], axis=1) + np.gradient(n[..., 1], axis=0)
    c = np.clip(c, 0, None)
    hi = np.percentile(c, 99) or 1.0
    c = np.clip(c / max(hi, 1e-6), 0, 1)
    o = new_image("edge", size)
    px = np.ones((size, size, 4), dtype=np.float32)
    px[..., :3] = c[..., None]
    o.pixels.foreach_set(px.ravel())
    save(o, out)


def save(img, path):
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()


def export(ob, path):
    activate(ob)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_tangents=False)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("input")
    p.add_argument("outdir")
    p.add_argument("--name", required=True)
    p.add_argument("--tris", type=int, required=True, help="triangles for the closest version")
    p.add_argument("--tex", type=int, default=1024)
    a = p.parse_args()
    os.makedirs(a.outdir, exist_ok=True)
    out = lambda s: os.path.abspath(os.path.join(a.outdir, f"{a.name}_{s}"))
    t0 = time.time()

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(a.input))
    parts = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not parts:
        sys.exit("No mesh in the file")
    activate(parts[0], parts)
    if len(parts) > 1:
        bpy.ops.object.join()
    high = bpy.context.view_layer.objects.active
    bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    high.name = "high"
    start = tris(high)

    low = copy(high, a.name + "_lod0")
    clean(low)
    n0 = reduce_to(low, a.tris)
    low.data.materials.clear()
    mat = bpy.data.materials.new(a.name)
    mat.use_nodes = True
    mat.node_tree.nodes.new("ShaderNodeTexImage").name = "bake_target"
    low.data.materials.append(mat)
    for uv in list(low.data.uv_layers):
        low.data.uv_layers.remove(uv)
    low.data.uv_layers.new(name="UVMap")
    activate(low)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.004)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.shade_smooth()

    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    if sc.world is None:
        sc.world = bpy.data.worlds.new("w")
    files = {}
    sc.cycles.samples = 1
    img = new_image("normal", a.tex)
    bake("NORMAL", high, low, img, a.tex)
    files["normal"] = out("normal.png"); save(img, files["normal"])
    sc.cycles.samples = 16
    img = new_image("ao", a.tex)
    bake("AO", high, low, img, a.tex)
    files["ao"] = out("ao.png"); save(img, files["ao"])
    has_color = any(m and m.use_nodes for m in high.data.materials)
    if has_color:
        sc.cycles.samples = 1
        img = new_image("basecolor", a.tex, color=True)
        bake("DIFFUSE", high, low, img, a.tex, pass_filter={"COLOR"})
        files["basecolor"] = out("basecolor.png"); save(img, files["basecolor"])
    files["edge"] = out("edge.png"); edge_map(files["normal"], a.tex, files["edge"])

    lods = [low]
    counts = [n0]
    for i, share in ((1, 0.4), (2, 0.12)):
        o = copy(low, f"{a.name}_lod{i}")
        counts.append(reduce_to(o, int(a.tris * share)))
        lods.append(o)
    mat.node_tree.nodes.remove(mat.node_tree.nodes["bake_target"])
    for i, o in enumerate(lods):
        export(o, out(f"lod{i}.glb"))

    rep = {"input_triangles": start, "lod_triangles": counts, "texture": a.tex,
           "maps": [os.path.basename(f) for f in files.values()],
           "input_mb": round(os.path.getsize(a.input) / 1e6, 1),
           "lod_mb": [round(os.path.getsize(out(f"lod{i}.glb")) / 1e6, 2) for i in range(3)],
           "seconds": round(time.time() - t0)}
    with open(out("report.json"), "w") as f:
        json.dump(rep, f, indent=1)
    print(json.dumps(rep))


if __name__ == "__main__":
    main()
