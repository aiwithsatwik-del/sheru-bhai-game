"""Lets one side of a character wear the paint of the other side, when a mirrored piece got too little room on the sheet.

Usage:  python Tools/mirror_uv.py NAME PIECE_X PIECE_Y  TOO_SMALL_BOX  GOOD_BOX       pixels of the 2048 sheet, y down; a box is x0,y0,x1,y1
Kaal Bhai's right coat front:  python Tools/mirror_uv.py kaal_bhai 900 1527 1222,1000,1400,1335 0,980,592,1540
Changes Art/Kits/NAME/NAME_lod0.glb. Afterwards: Tools/lods.mjs, Tools/rig_biped.py, Tools/face/face.py, Tools/to_unity.py.
"""
import os
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform
from PIL import Image
from scipy.ndimage import label

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAR = .012            # metres: a corner with nothing opposite it keeps its old place


def main():
    name, px, py = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    small, good = ([float(v) for v in a.split(",")] for a in sys.argv[4:6])
    kit = os.path.join(ROOT, "Art/Kits", name, name)
    sheet = np.asarray(Image.open(kit + "_uv_mask.png").convert("L").resize((2048, 2048), Image.NEAREST)) > 127
    islands, _ = label(sheet, np.ones((3, 3)))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=kit + "_lod0.glb")
    ob = next(o for o in bpy.data.objects if o.type == "MESH")
    me, uv = ob.data, ob.data.uv_layers.active.data
    P = [ob.matrix_world @ v.co for v in me.vertices]
    to, src = [], []
    for p in me.polygons:
        u = np.mean([uv[i].uv[:] for i in p.loop_indices], 0)
        x, y = u[0] * 2048, (1 - u[1]) * 2048
        if islands[min(int(y), 2047), min(int(x), 2047)] != islands[py, px]:
            continue
        for box, faces in ((small, to), (good, src)):
            if box[0] < x < box[2] and box[1] < y < box[3]:
                faces.append(p)
    tree = BVHTree.FromPolygons(P, [p.vertices[:] for p in src])
    old = [tuple(d.uv) for d in uv]
    kept = 0
    for p in to:
        new = []
        for v in p.vertices:
            hit, _, i, far = tree.find_nearest(Vector((-P[v].x, P[v].y, P[v].z)))
            q = src[i]
            if far < FAR:
                new.append(barycentric_transform(hit, *(P[k] for k in q.vertices), *(Vector((*old[l], 0)) for l in q.loop_indices)))
        if len(new) < 3:
            kept += 1
            continue
        for l, w in zip(p.loop_indices, new):
            uv[l].uv = w[:2]
    print(name, "mirrored", len(to) - kept, "of", len(to), "triangles")
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=kit + "_lod0.glb", export_format="GLB", use_selection=True, export_animations=False)


if __name__ == "__main__":
    main()
