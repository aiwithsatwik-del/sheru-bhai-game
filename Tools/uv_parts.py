"""Cuts a light character into a few large, named UV parts, the way a tailor would, so that a person or an image
generator can paint straight on the sheet: face, back of the head, jacket front, left sleeve front and so on.
Used by Tools/bring_character.py when NAME_regions.json and NAME_marks.json exist. Every part stands upright on the sheet.
"""
import bpy
import bmesh
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from paint_kit import sort_out

SIZE = {"face": 1.75, "eyes": 1.75, "head back": 1.0, "mane front": 1.15, "mane back": .8, "chain": 1.3, "hand": 1.15, "sole": .6, "tail": .8}   # room on the sheet


def names_of(regions, marks, P, N):
    """A part name for each triangle, from its middle and its direction."""
    mats, k = sort_out(regions, P, N)
    mat = np.array(mats)[k]
    mid = marks.get("middle", 0)
    x, side = P[:, 0] - mid, np.where(P[:, 0] > mid, "left", "right")
    s = np.where(P[:, 0] > mid, 1, -1)
    front = np.where(N[:, 1] < 0, "front", "back")
    sx, sz = marks["shoulder"]
    a, b = np.array([sx, sz]), np.array([sx + .28, marks["wrist"]])
    q = np.stack([np.abs(x), P[:, 2]], 1) - a
    t = np.clip(q @ (b - a) / ((b - a) @ (b - a)), 0, 1.2)
    arm = (np.linalg.norm(q - t[:, None] * (b - a), axis=1) < .15) & (np.abs(x) > sx - .01)
    head = P[:, 2] > marks["neck"] - .25
    skull = P[(P[:, 2] > marks["head"]) & np.isin(mat, ["fur", "mane", "face"])]
    c = (skull.min(0) + skull.max(0)) / 2
    turn = np.degrees(np.arctan2(np.abs(x), -(P[:, 1] - c[1])))
    out = []
    for i in range(len(P)):
        m = mat[i]
        if m in ("fur", "nose", "face"):
            n = "head back" if m == "fur" and turn[i] > 112 else "face"
        elif m == "mane":
            n = "tail tip" if not head[i] else "mane back" if turn[i] > 95 else "mane front"
        elif m in ("jacket", "coat"):
            n = f"{side[i]} sleeve {front[i]}" if arm[i] else f"{m} {front[i]}"
        elif m == "hands":
            n = f"{side[i]} hand {'back' if N[i, 0] * s[i] > 0 else 'palm'}"
        elif m == "trousers":
            n = f"{side[i]} leg {front[i]}"
        elif m in ("shoes", "boots"):
            n = f"{side[i]} sole" if N[i, 2] < -.75 and P[i, 2] < .05 else f"{side[i]} {m[:-1]} {'outside' if N[i, 0] * s[i] > 0 else 'inside'}"
        elif m in ("tail", "chain"):
            n = f"{m} {front[i]}"
        else:
            n = m
        out.append(n)
    return np.array(out)


def settle(label, pairs, length, area):
    """Straightens the borders and gives small scraps to their neighbours."""
    n = len(label)
    names, l = np.unique(label, return_inverse=True)
    def votes(l, own):
        V = np.zeros((n, len(names)))
        np.add.at(V, (pairs[:, 0], l[pairs[:, 1]]), length)
        np.add.at(V, (pairs[:, 1], l[pairs[:, 0]]), length)
        V[np.arange(n), l] += own * V.sum(1)
        return V
    for _ in range(12):
        l = votes(l, .15).argmax(1)
    for limit in (.0006, .002, .004):
        for _ in range(6):
            same = l[pairs[:, 0]] == l[pairs[:, 1]]
            c = connected_components(coo_matrix((np.ones(same.sum()), pairs[same].T), shape=(n, n)), directed=False)[1]
            size = np.bincount(c, area)
            small = size[c] < limit
            if not small.any():
                break
            W = np.zeros((c.max() + 1, len(names)))
            for a, b in ((0, 1), (1, 0)):
                k = ~same
                np.add.at(W, (c[pairs[k, a]], l[pairs[k, b]]), length[k])
            to = np.where(W.sum(1) > 0, W.argmax(1), -1)
            move = small & (to[c] >= 0)
            new = np.where(move, to[c], l)
            if (new == l).all():
                break
            l = new
    return names[l]


def strain(q, p):
    """How badly each triangle is pulled out of shape: 1 is perfect, and turned over counts as terrible."""
    a, b = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]
    x = np.linalg.norm(a, axis=1)
    bx = (a * b).sum(1) / np.maximum(x, 1e-9)
    by = np.sqrt(np.maximum((b * b).sum(1) - bx ** 2, 1e-14))
    u, v = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]
    area = x * by / 2
    flat = (u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]) / 2
    k = np.sqrt(max(np.abs(flat).sum() / max(area.sum(), 1e-12), 1e-12))
    s, t = u / np.maximum(x, 1e-9)[:, None], (v - u * (bx / np.maximum(x, 1e-9))[:, None]) / by[:, None]
    det = np.abs(s[:, 0] * t[:, 1] - s[:, 1] * t[:, 0]) / k ** 2
    e = ((s ** 2).sum(1) + (t ** 2).sum(1)) / k ** 2
    e = (e + e / np.maximum(det, 1e-3) ** 2) / 4
    e = np.nan_to_num(e, nan=30)
    return (np.minimum(np.where(np.sign(flat) == np.sign(flat.sum()), e, 30), 30) * area).sum() / max(area.sum(), 1e-12)


def unwrap(ob, regions, marks, patch_side):
    me = ob.data
    n = len(me.polygons)
    P, N, A = np.empty(n * 3), np.empty(n * 3), np.empty(n)
    me.polygons.foreach_get("center", P); me.polygons.foreach_get("normal", N); me.polygons.foreach_get("area", A)
    P, N = P.reshape(-1, 3), N.reshape(-1, 3)
    bm = bmesh.new(); bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    E = [(e.link_faces[0].index, e.link_faces[1].index, e.calc_length()) for e in bm.edges if len(e.link_faces) == 2]
    pairs, length = np.array([e[:2] for e in E]), np.array([e[2] for e in E])
    soft = N * A[:, None]                              # direction of the neighbourhood, so a fold does not make a border
    for _ in range(4):
        q = soft.copy()
        np.add.at(q, pairs[:, 0], soft[pairs[:, 1]]); np.add.at(q, pairs[:, 1], soft[pairs[:, 0]])
        soft = q / 4
    soft /= np.maximum(np.linalg.norm(soft, axis=1), 1e-12)[:, None]
    label = settle(names_of(regions, marks, P, soft), pairs, length, A)
    for e in bm.edges:
        e.seam = len(e.link_faces) != 2 or label[e.link_faces[0].index] != label[e.link_faces[1].index]
    # the empty square for the inside of the mouth is packed like a part
    v = [bm.verts.new((5 + a, 0, b)) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
    bm.faces.new(v)
    bm.to_mesh(me); bm.free()
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    tries = []
    for way in ({"method": "MINIMUM_STRETCH", "fill_holes": True, "no_flip": True, "iterations": 60}, {"method": "ANGLE_BASED", "fill_holes": True},
                {"method": "MINIMUM_STRETCH", "fill_holes": False, "no_flip": True, "iterations": 60}):
        bpy.ops.uv.unwrap(margin=0, **way)
        bpy.ops.object.mode_set(mode="OBJECT")
        uv = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get("uv", uv)
        tries.append(uv.reshape(-1, 2))
        bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.object.mode_set(mode="OBJECT")

    same = label[pairs[:, 0]] == label[pairs[:, 1]]
    c = connected_components(coo_matrix((np.ones(same.sum()), pairs[same].T), shape=(n, n)), directed=False)[1]
    loops = np.concatenate([[p.loop_start + i for i in range(p.loop_total)] for p in me.polygons]).astype(int)
    uv = tries[0].copy()
    li = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", li)
    V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
    of = np.repeat(np.arange(n + 1), [p.loop_total for p in me.polygons])
    part = np.r_[c, c.max() + 1][of]
    total = 0
    parts = []
    for i in range(c.max() + 1):
        k = np.nonzero(part == i)[0]
        f = np.nonzero(c == i)[0]
        name = label[f[0]]
        p = V[li[k]]
        score = [strain(w[k].reshape(-1, 3, 2), p.reshape(-1, 3, 3)) for w in tries]
        q = tries[int(np.argmin(score))][k]
        if name.startswith("chain"):                   # links are rings, so they are drawn as seen
            q = p[:, [0, 2]] * ([1, 1] if "front" in name else [-1, 1])
        elif min(score) > 4:
            print("  badly pulled:", name, round(min(score), 1), [round(x, 1) for x in score])
        q = q - q.mean(0)
        up = np.linalg.lstsq(np.c_[q, np.ones(len(q))], p[:, 2] if "sole" not in name else -p[:, 1], rcond=None)[0][:2]
        t = np.arctan2(up[0], up[1])                   # turn it until up on him is up on the sheet
        q = q @ np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]])
        tri = q.reshape(-1, 3, 2)
        a, b = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
        flat = np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum() / 2
        grow = next((g for w, g in SIZE.items() if w in name), 1)
        if A[f].sum() < .004:
            grow = .6
        uv[k] = q * np.sqrt(A[f].sum() / max(flat, 1e-12)) * grow
        total += A[f].sum() * grow ** 2
        parts.append((name, i))
    square = np.nonzero(part == c.max() + 1)[0]
    uv[square] = np.array([[0, 0], [1, 0], [1, 1], [0, 1]]) * patch_side * np.sqrt(total / .60)
    me.uv_layers[0].data.foreach_set("uv", uv.ravel())
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.context.scene.tool_settings.use_uv_select_sync = True
    bpy.ops.uv.pack_islands(rotate=False, scale=True, margin_method="FRACTION", margin=.004, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")
    me.uv_layers[0].data.foreach_get("uv", ((u := np.empty(len(me.loops) * 2))))
    u = u.reshape(-1, 2)
    lo, hi = u[square].min(0), u[square].max(0)
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=list(bm.faces[n].verts), context="VERTS")
    for e in bm.edges:
        e.seam = False
    bm.to_mesh(me); bm.free()
    where = []
    for name, i in parts:
        q = u[part == i]
        area = A[c == i].sum()
        m = (q.min(0) + q.max(0)) / 2
        where.append({"part": name, "box": [round(float(x), 4) for x in (q[:, 0].min(), 1 - q[:, 1].max(), q[:, 0].max(), 1 - q[:, 1].min())], "area": round(float(area), 4)})
    where.sort(key=lambda w: -w["area"])
    seen = set()                                       # the largest piece has the name, the others are hems and linings
    for w in where:
        w["part"], new = w["part"] + (" lining" if w["part"] in seen else ""), w["part"]
        seen.add(new)
    print("parts", len(where), "larger than 40 square cm:", sum(w["area"] > .004 for w in where))
    m, half = (lo + hi) / 2, (hi - lo).min() / 2
    return [round(float(m[0]) * 1024), round(float(1 - m[1]) * 1024), int(half * 1024) - 1], where
