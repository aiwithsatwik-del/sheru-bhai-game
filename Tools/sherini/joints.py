"""Measures Sherini's joints from her separate shells and writes Art/Rig/sherini_joints.json.
Usage: python Tools/sherini/joints.py Art/Models/sherini.glb Art/Rig/sherini_joints.json
Run it again if her shape changes. Needs: pip install bpy numpy scipy"""
import json
import os
import sys

import bpy
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(sys.argv[1]))
o = bpy.data.objects["Sherini"]
V = np.array([o.matrix_world @ v.co for v in o.data.vertices])[:, [0, 2, 1]] * (1, 1, -1)      # Y up, facing +Z
P, w = np.unique(V.round(5), axis=0, return_inverse=True)
F = w.reshape(-1)[np.array([p.vertices[:] for p in o.data.polygons])]
label = connected_components(coo_matrix((np.ones(2 * len(F)), (F[:, [0, 1]].ravel(), F[:, [1, 2]].ravel())), shape=(len(P),) * 2), directed=False)[1]
shells = [P[label == i] for i in range(label.max() + 1)]
left = [s for s in shells if s[:, 0].min() > 0]
size = lambda s: np.ptp(s, axis=0)
arm = next(s for s in left if len(s) > 200 and s[:, 1].min() > .8)
leg = next(s for s in left if len(s) > 200 and s[:, 1].min() < .5)
shoe = next(s for s in left if s[:, 1].min() < .05)
hand = [s for s in left if s[:, 1].max() < 1.2 and s[:, 1].min() > .7 and s is not arm]
palm = max(hand, key=lambda s: size(s)[0])
fingers = sorted((s for s in hand if s is not palm), key=lambda s: s[:, 0].mean())
tail = next(s for s in shells if s[:, 2].min() < -.3)


def ring(s, y, thick=.03):
    """Middle of the limb at height y."""
    k = s[np.abs(s[:, 1] - y) < thick]
    return (k.min(0) + k.max(0)) / 2 * (1, 0, 1) + (0, y, 0)


J = {"Hips": [0, .93, 0], "Spine": [0, 1.04, 0], "Chest": [0, 1.17, 0], "UpperChest": [0, 1.32, -.01], "Neck": [0, 1.53, -.02],
     "Head": [0, 1.63, -.005], "HeadEnd": [0, 1.886, 0]}
side = {"Shoulder": [.045, 1.475, -.02], "UpperArm": ring(arm, 1.475), "LowerArm": ring(arm, 1.265), "Hand": ring(arm, 1.065),
        "UpperLeg": ring(leg, .91), "LowerLeg": ring(leg, .52), "Foot": ring(leg, .11)}
side["UpperArm"][0] += .012
f = side["Foot"]
f[2] -= .01
side["Toes"] = np.array([f[0], .03, shoe[:, 2].max() - .10])
side["ToesEnd"] = np.array([f[0], .03, shoe[:, 2].max()])


def finger(s):
    axis = np.linalg.svd(s - s.mean(0))[2][0]
    t = (s - s.mean(0)) @ axis
    a, b = s[t < t.min() + .004].mean(0), s[t > t.max() - .004].mean(0)
    if np.linalg.norm(a - side["Hand"]) > np.linalg.norm(b - side["Hand"]):
        a, b = b, a
    return [(a + (b - a) * k).round(4).tolist() for k in (0, .45, .75, 1)]


names = ["Thumb"] + ["Index", "Middle", "Ring", "Little"]
d = {"name": "sherini", "note": "Measured by Tools/sherini/joints.py. Metres, Y up, facing +Z, her left is +X.", "joints": {k: list(v) for k, v in J.items()}, "fingers": {}}
order = sorted(fingers, key=lambda s: -s[:, 1].max())
thumb = order[0]
rest = sorted((s for s in fingers if s is not thumb), key=lambda s: s[:, 0].mean())
for n, s in zip(names, [thumb] + rest):
    d["fingers"]["Left" + n] = finger(s)
    d["fingers"]["Right" + n] = [[-p[0], p[1], p[2]] for p in d["fingers"]["Left" + n]]
for k, v in side.items():
    v = [round(float(x), 4) for x in v]
    d["joints"]["Left" + k], d["joints"]["Right" + k] = v, [-v[0], v[1], v[2]]
path = tail[np.argsort(tail[:, 2])[::-1]]                                      # root first: it runs backwards
root = path[:12].mean(0)
end = tail[np.argsort(tail[:, 1])[:3]].mean(0)
cuts = [root] + [tail[np.abs(tail[:, 1] - y) < .06].mean(0) for y in np.linspace(root[1], end[1], 5)[1:4]] + [end]
d["extra_bones"] = {f"Tail{i + 1}": {"parent": "Hips" if i == 0 else f"Tail{i}", "head": cuts[i].round(4).tolist(), "tail": cuts[i + 1].round(4).tolist()} for i in range(4)}
d["attach"] = {"Earring": "Head", "Lotus_clasp": "Spine"}
d["skirt"] = {"top": .98, "bottom": .74, "blend": .10, "floor": .35}          # what reaches lower is trousers
json.dump(d, open(sys.argv[2], "w"), indent=1)
print(json.dumps({k: d[k] for k in ("joints", "fingers", "extra_bones")}))
