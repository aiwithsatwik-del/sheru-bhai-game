"""Makes the painting kit of a character: guide pictures, material map and UV layout for ChatGPT.

Usage: python Tools/paint_kit.py NAME            after Tools/bring_character.py

Reads Art/Kits/NAME (NAME_lod0.glb, normal, ao) and NAME_regions.json, which says what is cloth, fur or leather:
  {"materials": {"jacket": "#E05050"}, "regions": [["jacket", "all"], ["hands", "front", [[x, height], ...]]]}
Later regions win. A shape is drawn on the front, back, left or right view in metres and takes what that view sees;
"both" takes everything behind the shape too. Without the file only the grey guides are made.
Writes guides_clay, guides_id, NAME_uv_layout.png, NAME_id.png, views.json and texels.npz (for Tools/project_views.py).
Needs: pip install bpy numpy pillow
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIDES = {"front": (0, -1), "back": (0, 1), "left": (1, 0), "right": (-1, 0)}


def inside(poly, x, y):
    hit = np.zeros(len(x), bool)
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if y0 != y1:
            hit ^= ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (y1 - y0) + x0)
    return hit


def texels(ob, size):
    """Position and direction of every pixel of the texture."""
    me = ob.data
    n = len(me.polygons)
    f = np.empty(n * 3, int); me.polygons.foreach_get("vertices", f)
    uv = np.empty(n * 6); me.uv_layers[0].data.foreach_get("uv", uv)
    p = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", p)
    nor = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("normal", nor)
    f, uv = f.reshape(-1, 3), uv.reshape(-1, 3, 2) * [size, -size] + [0, size]
    p, nor = p.reshape(-1, 3), nor.reshape(-1, 3)
    X, Y, P, N = [], [], [], []
    for t, c in zip(f, uv):
        lo, hi = np.floor(c.min(0)).astype(int), np.ceil(c.max(0)).astype(int)
        x, y = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1))
        x, y = x.ravel(), y.ravel()
        a, b = c[1] - c[0], c[2] - c[0]
        d = a[0] * b[1] - a[1] * b[0]
        if abs(d) < 1e-9:
            continue
        qx, qy = x + .5 - c[0, 0], y + .5 - c[0, 1]
        u, v = (qx * b[1] - qy * b[0]) / d, (a[0] * qy - a[1] * qx) / d
        ok = (u > -.01) & (v > -.01) & (u + v < 1.01) & (x >= 0) & (y >= 0) & (x < size) & (y < size)
        w = np.stack([1 - u[ok] - v[ok], u[ok], v[ok]], 1)
        X.append(x[ok]); Y.append(y[ok]); P.append(w @ p[t]); N.append(w @ nor[t])
    X, Y, P, N = map(np.concatenate, (X, Y, P, N))
    _, i = np.unique(Y * size + X, return_index=True)
    return X[i], Y[i], P[i], N[i] / np.linalg.norm(N[i], axis=1, keepdims=True)


def sort_out(d, P, N):
    """Number of the material for each point."""
    names = list(d["materials"])
    out = np.zeros(len(P), int)
    for what, view, *more in d["regions"]:
        if view == "all":
            out[:] = names.index(what)
            continue
        view, _, through = view.partition(" ")
        side = np.array([*SIDES[view], 0.])
        right = np.array([-side[1], side[0], 0])
        k = inside(more[0], P @ right, P[:, 2])
        if through != "both":
            k &= N @ side > -.15
        if len(more) > 1:                              # only what lies nearer to that side than this, in metres from the middle
            k &= P @ side > more[1]
        out[k] = names.index(what)
    return names, out


def main():
    name = sys.argv[1]
    kit = os.path.join(ROOT, "Art/Kits", name)
    path = lambda s: os.path.join(kit, s)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path(f"{name}_lod0.glb"))
    ob = next(o for o in bpy.data.objects if o.type == "MESH")
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
    ob.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    size = 2048
    x, y, P, N = texels(ob, size)
    h = P[:, 2].max()
    views = {}
    for v, (a, b) in {**SIDES, "face": (0, -1)}.items():
        span, z = (.34 * h, .885 * h) if v == "face" else (1.04 * h, .5 * h)
        views[v] = {"center": [0, 0, z], "right": [-b, a, 0], "up": [0, 0, 1], "toward_camera": [a, b, 0], "span": span,
                    **({"priority": 3} if v == "face" else {})}
    json.dump(views, open(path("views.json"), "w"), indent=1)
    np.savez_compressed(path("texels.npz"), size=size, x=x.astype(np.uint16), y=y.astype(np.uint16), pos=P.astype(np.float16),
                        nrm=(N * 127).round().astype(np.int8), part=np.zeros(len(x), np.uint8))

    S = bpy.context.scene
    S.render.engine, S.cycles.device = "CYCLES", "CPU"
    S.render.resolution_x = S.render.resolution_y = size
    S.view_settings.view_transform = "Standard"
    S.world = bpy.data.worlds.new("w")
    S.world.use_nodes = True
    S.world.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    ob.data.materials.clear(); ob.data.materials.append(m)
    b = t.nodes["Principled BSDF"]
    def picture(f, raw):
        n = t.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(f)
        if raw:
            n.image.colorspace_settings.name = "Non-Color"
        return n
    flat = t.nodes.new("ShaderNodeEmission")
    # grey guide: shape and folds lit evenly from the camera, drawn without shadows
    geo, bump, dot = t.nodes.new("ShaderNodeNewGeometry"), t.nodes.new("ShaderNodeNormalMap"), t.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    ramp, dark = t.nodes.new("ShaderNodeMapRange"), t.nodes.new("ShaderNodeMath")
    dark.operation = "MULTIPLY"
    ramp.inputs[3].default_value, ramp.inputs[4].default_value = .06, .75
    t.links.new(picture(path(f"{name}_normal.png"), True).outputs[0], bump.inputs[1])
    t.links.new(bump.outputs[0], dot.inputs[0]); t.links.new(geo.outputs["Incoming"], dot.inputs[1])
    t.links.new(dot.outputs["Value"], ramp.inputs[0]); t.links.new(ramp.outputs[0], dark.inputs[0])
    t.links.new(picture(path(f"{name}_ao.png"), True).outputs[0], dark.inputs[1])
    t.links.new(dark.outputs[0], flat.inputs[0])
    t.links.new(flat.outputs[0], next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL").inputs[0])

    def shoot(folder, samples):
        os.makedirs(path(folder), exist_ok=True)
        S.cycles.samples = samples
        for v, d in views.items():
            c = bpy.data.cameras.new(v)
            c.type, c.ortho_scale = "ORTHO", d["span"]
            o = bpy.data.objects.new(v, c)
            S.collection.objects.link(o)
            o.location = Vector(d["center"]) + Vector(d["toward_camera"]) * 5
            o.rotation_euler = (-Vector(d["toward_camera"])).to_track_quat("-Z", "Y").to_euler()
            S.camera = o
            S.render.image_settings.color_mode = "RGB"
            S.render.filepath = os.path.join(path(folder), v + ".png")
            bpy.ops.render.render(write_still=True)
    shoot("guides_clay", 4)

    im = Image.new("RGB", (size, size), "white")
    d = ImageDraw.Draw(im)
    uv = np.empty(len(ob.data.polygons) * 6); ob.data.uv_layers[0].data.foreach_get("uv", uv)
    for c in uv.reshape(-1, 3, 2) * [size, -size] + [0, size]:
        d.polygon([tuple(q) for q in c], outline=(90, 90, 90))
    cx, cy, half = (k * size / 1024 for k in json.load(open(path(f"{name}_patch.json"))))
    d.rectangle((cx - half, cy - half, cx + half, cy + half), fill=(255, 0, 200))
    im.save(path(f"{name}_uv_layout.png"))

    if os.path.exists(path(f"{name}_regions.json")):
        r = json.load(open(path(f"{name}_regions.json")))
        names, k = sort_out(r, P, N)
        colour = np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in r["materials"].values()], np.uint8)
        a = np.zeros((size, size, 3), np.uint8)
        full = np.zeros((size, size), bool)
        a[y, x], full[y, x] = colour[k], True
        for _ in range(6):                             # past the seams
            for ax, sh in ((0, 1), (0, -1), (1, 1), (1, -1)):
                take = np.roll(full, sh, ax) & ~full
                a[take] = np.roll(a, sh, ax)[take]; full |= take
        Image.fromarray(a).save(path(f"{name}_id.png"))
        i = picture(path(f"{name}_id.png"), False)
        i.interpolation = "Closest"
        t.links.new(i.outputs[0], flat.inputs[0])
        shoot("guides_id", 1)
        print({n: f"{(k == j).mean():.1%}" for j, n in enumerate(names)})


if __name__ == "__main__":
    main()
