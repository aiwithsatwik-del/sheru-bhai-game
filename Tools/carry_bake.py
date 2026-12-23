"""Keeps ChatGPT's baked shadows after a small change to a building.

Usage: python Tools/carry_bake.py NEW.glb BAKED.glb BAKE.png OUT.glb
Triangles that are the same in both models get their place in the baked picture back (second UV map, UV_bake).
New triangles get a clean spot, without shadow, wear or dirt. Bake again when a lot is new.
"""
import sys

import bpy
import numpy as np
from PIL import Image

NEW, OLD, PICTURE, OUT = sys.argv[-4:]


def load(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.data.objects if o not in before and o.type == "MESH"]


def triangles(o):
    """Each triangle's corners in the world, rounded to 2 mm and in a fixed order, with its corner numbers."""
    where = [o.matrix_world @ v.co for v in o.data.vertices]
    for p in o.data.polygons:
        yield tuple(sorted((*(round(q * 500) for q in where[o.data.loops[i].vertex_index]), i) for i in p.loop_indices))


bpy.ops.wm.read_factory_settings(use_empty=True)
known = {}
for o in load(OLD):
    uv = o.data.uv_layers[1].data
    for t in triangles(o):
        known[tuple(c[:3] for c in t)] = [tuple(uv[c[3]].uv) for c in t]
old = set(bpy.data.objects)
a = np.asarray(Image.open(PICTURE).convert("RGB")).astype(int)
n = 16
h, w = a.shape[0] // n, a.shape[1] // n
y, x = divmod(int((255 - a[..., 0] + a[..., 1] + a[..., 2])[:h * n, :w * n].reshape(h, n, w, n).max((1, 3)).argmin()), w)
clean = ((x + .5) / w, 1 - (y + .5) / h)
same = new = 0
for o in load(NEW):
    layer = o.data.uv_layers.new(name="UV_bake")
    for t in triangles(o):
        spots = known.get(tuple(c[:3] for c in t))
        same, new = same + bool(spots), new + (not spots)
        for k, c in enumerate(t):
            layer.data[c[3]].uv = spots[k] if spots else clean
for o in old:
    bpy.data.objects.remove(o)
for o in bpy.data.objects:                                 # Blender adds .001 when a name was taken
    o.name = o.data.name = o.name.split(".")[0]
for m in bpy.data.materials:
    if m.name[-4:-3] == ".":
        plain = bpy.data.materials.get(m.name[:-4])
        if plain and not any(s.material == plain for o in bpy.data.objects for s in o.material_slots):
            bpy.data.materials.remove(plain)
            m.name = m.name[:-4]
print("kept", same, "new", new)
bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.gltf(filepath=OUT, use_selection=True)
