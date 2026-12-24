"""Finds the joints of a finished light character and writes Art/Rig/NAME_joints.json for Tools/rig_biped.py.

Usage: python Tools/joints_from_shape.py NAME            reads Art/Kits/NAME/NAME_lod0.glb and NAME_marks.json

The marks are read from the front guide (Blender metres, his left side):
  {"middle": 0, "shoulder": [x, height], "elbow": height, "wrist": height, "hips": h, "leg": h, "knee": h, "ankle": h,
   "neck": h, "head": h, "tail": [[x, y, height], ... 5 points], "skirt": {...}, "hair": {...}, "stiff": {...}}      the last three as in Tools/rig_biped.py
Depth and the exact middle of each limb are measured. Fingers are found by themselves: each tip is a place on the hand
far from the wrist, followed back to where it meets its neighbours. It stops if a hand does not have five of them.
Needs: pip install bpy numpy scipy
"""
import json
import os
import sys

import bpy
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def mesh(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    o = next(o for o in bpy.data.objects if o.type == "MESH")
    V = np.array([o.matrix_world @ v.co for v in o.data.vertices])
    P, w = np.unique(V.round(5), axis=0, return_inverse=True)
    F = w.reshape(-1)[np.array([p.vertices[:] for p in o.data.polygons])]
    return P, F


def ring(P, F, z, near, reach=.2):
    """Middle of the piece of the body that is cut at this height, closest to near (x)."""
    q = []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        u, v = P[F[:, a]], P[F[:, b]]
        k = (u[:, 2] - z) * (v[:, 2] - z) < 0
        t = ((z - u[k, 2]) / (v[k, 2] - u[k, 2]))[:, None]
        q.append(np.c_[u[k] + (v[k] - u[k]) * t, np.nonzero(k)[0]])
    q = np.concatenate(q)
    _, f = np.unique(q[:, 3], return_inverse=True)      # each cut face joins two cut edges
    key = np.unique(q[:, :3].round(5), axis=0, return_inverse=True)[1].reshape(-1)
    n, m = key.max() + 1, f.max() + 1
    l = connected_components(coo_matrix((np.ones(len(q)), (key, n + f)), shape=(n + m,) * 2), directed=False)[1][key]
    best = None
    for i in np.unique(l):
        s = q[l == i, :3]
        lo, hi = s.min(0), s.max(0)
        c = (lo + hi) / 2
        if np.prod((hi - lo)[:2]) > .0015 and abs(c[0] - near) < reach and (best is None or abs(c[0] - near) < abs(best[0] - near)):
            best = c
    if best is None:
        sys.exit(f"nothing found at height {z}, x {near}")
    return best


def fingers(P, F, wrist, elbow, side):
    axis = (wrist - elbow) / np.linalg.norm(wrist - elbow)
    along = (P - wrist) @ axis
    hand = (along > 0) & (P[:, 0] * side > abs(wrist[0]) - .14) & (np.linalg.norm(P - wrist, axis=1) < .32)
    e = np.unique(np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1), axis=0)
    e = e[hand[e].all(1)]
    g = coo_matrix((np.linalg.norm(P[e[:, 0]] - P[e[:, 1]], axis=1), (e[:, 0], e[:, 1])), shape=(len(P),) * 2).tocsr()
    start = np.nonzero(hand & (along < .02))[0]
    D = dijkstra(g, directed=False, indices=start, min_only=True)
    near = {i: [] for i in np.nonzero(np.isfinite(D))[0]}
    for a, b in e:
        if a in near and b in near:
            near[a].append(b); near[b].append(a)
    top, parent, made = {}, {}, []                     # water sinks: every tip is an island until it meets another
    def root(i):
        while parent[i] != i:
            i = parent[i]
        return i
    for i in sorted(near, key=lambda i: -D[i]):
        roots = sorted({root(j) for j in near[i] if j in parent}, key=lambda r: -D[r])
        parent[i] = roots[0] if roots else i
        for r in roots[1:]:
            made.append((D[r] - D[i], r, D[i]))
            parent[r] = roots[0]
        if not roots:
            top[i] = True
    first = max(near, key=lambda i: D[i])
    made.sort(reverse=True)
    print("  finger lengths, cm:", [round(m[0] * 100, 1) for m in made[:7]])
    tips = [(first, max(m[2] for m in made[:4]))] + [(r, low) for _, r, low in made[:4]]
    if len(made) < 4 or made[3][0] < .012:
        sys.exit("fewer than five fingers found")
    out = []
    for tip, low in tips:
        keep, todo = {tip}, [tip]
        while todo:
            for j in near[todo.pop()]:
                if j not in keep and D[j] > low:
                    keep.add(j); todo.append(j)
        q, d = P[list(keep)], D[list(keep)]
        long = D[tip] - low
        def at(s):
            k = np.abs(d - (low + long * s)) < max(.006, long * .14)
            return (q[k].min(0) + q[k].max(0)) / 2
        out.append((at(.12), at(.42), at(.72), q[d.argmax()], D[tip], low, at))
    out.sort(key=lambda f: abs(f[0][0]))
    a, b, c, tip = out[0][:4]
    done = [[a - (b - a) / np.linalg.norm(b - a) * .012, b, c, tip]]
    allp = np.array(list(near))
    for a, b, c, tip, far, low, at in sorted(out[1:], key=lambda f: f[0][1]):
        def level(t):                                  # the finger goes on inside the paw, below the place where it splits off
            if t > low + .1 * (far - low):
                return at((t - low) / (far - low))
            k = allp[(np.abs(D[allp] - t) < .008) & (np.abs(P[allp, 1] - a[1]) < .011)]
            return (P[k].min(0) + P[k].max(0)) / 2 if len(k) > 3 else a
        done.append([level(far * .56), level(far * .74), level(far * .88), tip])
    return done


def main():
    name = sys.argv[1]
    kit = os.path.join(ROOT, "Art/Kits", name, name)
    m = json.load(open(kit + "_marks.json"))
    P, F = mesh(kit + "_lod0.glb")
    up = lambda p: [round(float(p[0]), 4), round(float(p[2]), 4), round(float(-p[1]), 4)]     # Y up, facing +Z
    x = m.get("middle", 0)
    J, G = {}, {}
    top = P[:, 2].max()
    body = lambda z: ring(P, F, z, x)[1]
    waist = body(m["hips"] + .12) * .4
    for n, z, y in (("Hips", m["hips"], waist), ("Spine", m["hips"] + .1, waist), ("Chest", m["hips"] + .22, waist),
                    ("UpperChest", m["hips"] + .22 + (m["neck"] - m["hips"] - .22) * .42, waist + .01),
                    ("Neck", m["neck"], m.get("neck_y", waist + .03)), ("Head", m["head"], m.get("head_y", waist)), ("HeadEnd", top, m.get("head_y", waist))):
        J[n] = up((x, y, z))
    for s, side in (("Left", 1), ("Right", -1)):
        print(s)
        e, w = (ring(P, F, m[k], x + side * g) for k, g in (("elbow", m["shoulder"][0] + .14), ("wrist", m["shoulder"][0] + .28)))
        a = np.array([x + side * m["shoulder"][0], e[1] + m.get("shoulder_y", 0), m["shoulder"][1]])
        J[s + "Shoulder"] = up((x + side * .045, a[1] + .01, a[2] + .02))
        J[s + "UpperArm"], J[s + "LowerArm"], J[s + "Hand"] = up(a), up(e), up(w)
        for f, p in zip(("Thumb", "Index", "Middle", "Ring", "Little"), fingers(P, F, w, e, side)):
            G[s + f] = [up(q) for q in p]
        k, f = ring(P, F, m["knee"], x + side * .15), ring(P, F, m["ankle"], x + side * .18)
        J[s + "UpperLeg"] = up((x + side * m.get("leg_x", .11), k[1] * .5, m["leg"]))
        J[s + "LowerLeg"] = up(k)
        J[s + "Foot"] = up(f)
        shoe = P[(P[:, 2] < .06) & (P[:, 0] * side > x * side) & (np.abs(P[:, 0]) < .4)]
        toe = shoe[shoe[:, 1] < np.percentile(shoe[:, 1], 5)]
        J[s + "Toes"] = up(((f[0] + toe[:, 0].mean()) / 2, toe[:, 1].min() + .10, .03))
        J[s + "ToesEnd"] = up((toe[:, 0].mean(), toe[:, 1].min(), .03))
    d = {"name": name, "note": "Measured by Tools/joints_from_shape.py. Metres, Y up, facing +Z, the left side is +X.", "joints": J, "fingers": G}
    t = m.get("tail")
    if t:
        d["extra_bones"] = {f"Tail{i + 1}": {"parent": f"Tail{i}" if i else "Hips", "head": up(t[i]), "tail": up(t[i + 1])} for i in range(4)}
    d.update({k: m[k] for k in ("skirt", "hair", "stiff") if k in m})
    json.dump(d, open(os.path.join(ROOT, "Art/Rig", name + "_joints.json"), "w"), indent=1)
    print({k: v for k, v in J.items() if "Right" not in k})
    print({k: v for k, v in G.items() if "Left" in k})


if __name__ == "__main__":
    main()
