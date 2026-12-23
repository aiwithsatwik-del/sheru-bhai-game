"""Draws a character's face rolled flat, with a ruler, so the mouth line can be read off for NAME_face.json.

Usage: python Tools/face/unwrap.py MODEL.blend BODY_OBJECT BASECOLOR.png AXIS_X AXIS_Y LOW HIGH OUT.png
The axis is an upright line in the middle of the muzzle, about 8 to 10 cm behind the lips. LOW and HIGH are heights in metres.
Across: the angle in degrees, 0 is straight ahead. Up: the height in metres.
Needs: pip install bpy numpy pillow
"""
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.interpolate import poly_3d_calc
from PIL import Image, ImageDraw

blend, body, picture, cx, cy, low, high, out = sys.argv[1:]
cx, cy, low, high = map(float, (cx, cy, low, high))
bpy.ops.wm.open_mainfile(filepath=blend)
me = bpy.data.objects[body].data
colour = np.asarray(Image.open(picture).convert("RGB"))
H, W = colour.shape[:2]
tree = BVHTree.FromPolygons([v.co for v in me.vertices], [p.vertices[:] for p in me.polygons])
uv = me.uv_layers[0].data
w, h = 1200, int(1200 * (high - low) / .22)
im = np.zeros((h, w, 3), np.uint8)
for j in range(h):
    z = high - (high - low) * j / h
    for i in range(w):
        a = np.radians(-120 + 240 * i / w)
        d = Vector((np.sin(a), -np.cos(a), 0))
        hit, _, k, _ = tree.ray_cast(Vector((cx, cy, z)) + d * .4, -d, .4)
        if k is None:
            continue
        p = me.polygons[k]
        share = poly_3d_calc([me.vertices[v].co for v in p.vertices], hit)
        u = sum((uv[l].uv * c for l, c in zip(p.loop_indices, share)), Vector((0, 0)))
        im[j, i] = colour[min(H - 1, int((1 - u.y) * H)), min(W - 1, int(u.x * W))]
im = Image.fromarray(im)
draw = ImageDraw.Draw(im)
for a in range(-120, 121, 10):
    x = (a + 120) / 240 * w
    draw.line((x, h - 14, x, h), fill=(255, 0, 0))
    draw.text((x + 2, h - 14), str(a), fill=(255, 0, 0))
for k in range(int((high - low) * 100) + 1):
    y = h * k * .01 / (high - low)
    draw.line((0, y, 14, y), fill=(255, 0, 0))
    draw.text((16, y - 5), f"{high - k * .01:.2f}", fill=(255, 0, 0))
im.save(out)
