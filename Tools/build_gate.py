"""Builds the lion gate and the garden wall in the same style as the mansion.

Usage: python build_gate.py LION.npz OUT_DIR LOD        (LOD 0 close, 1 medium, 2 far)
Metres, front faces -Y, Z up. The middle of the front door is x = 0.
Needs: pip install bpy numpy scipy. The lion emblem comes from Tools/data/lion_emblem.json (Tools/make_emblem.py).
"""
import json
import math
import os
import sys

import bpy
import bmesh  # only exists after bpy
import numpy as np
from mathutils import Matrix

LION, OUT, LOD = sys.argv[-3], sys.argv[-2], int(sys.argv[-1])
HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
rng = np.random.default_rng(8)

COLOURS = {  # base colour, metallic, roughness: only for previews, the game has its own materials
    "stone": ((.74, .60, .46), 0, .7), "trim": ((.78, .67, .54), 0, .55), "marble": ((.012, .011, .013), 0, .12),
    "gold": ((.92, .62, .22), 1, .27), "glass": ((.03, .05, .075), .3, .05), "wood": ((.16, .055, .02), 0, .4),
    "black": ((.018, .018, .02), .3, .4), "hedge": ((.07, .17, .025), 0, .8), "leaf": ((.06, .2, .03), 0, .5),
    "light": ((1, .82, .55), 0, .5),
}
TILE = {"stone": 3, "marble": 6, "trim": 2}               # metres in one texture repeat
MATS = {}
for name, (colour, metal, rough) in COLOURS.items():
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*colour, 1)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    if name == "light":
        p.inputs["Emission Color"].default_value = (*colour, 1)
        p.inputs["Emission Strength"].default_value = 3
    MATS[name] = m


def front(x0=0, y0=0):
    return lambda u, d, z: (x0 + u, y0 + d, z)


def right(x):
    return lambda u, d, z: (x - d, u, z)


def left(x):
    return lambda u, d, z: (x + d, -u, z)


def back(y):
    return lambda u, d, z: (-u, y - d, z)


class Part:
    """Collects faces and becomes one object. Coordinates are u (right), d (into the wall) and z, seen from outside."""

    def __init__(self, name):
        self.name, self.v, self.f, self.m, self.uv, self.flat, self.at = name, [], [], [], [], [], front()

    def poly(self, points, mat, uv=None, flat=False):
        i = len(self.v)
        self.v += [self.at(*p) for p in points]
        self.f.append(tuple(range(i, i + len(points))))
        self.m.append(mat)
        self.uv.append(uv)
        self.flat.append(flat)

    def quad(self, u0, z0, u1, z1, d, mat):
        self.poly([(u0, d, z0), (u1, d, z0), (u1, d, z1), (u0, d, z1)], mat)

    def box(self, u0, d0, z0, u1, d1, z1, mat, soft=.02, skip=""):
        """Box with small rounded edges close up. skip: f front, k back, l, r, t, b."""
        lo, hi = (u0, d0, z0), (u1, d1, z1)
        faces = {"f": (1, 0), "k": (1, 1), "l": (0, 0), "r": (0, 1), "b": (2, 0), "t": (2, 1)}
        if LOD or soft == 0:
            soft = 0
        soft = min(soft, (u1 - u0) * .3, (d1 - d0) * .3, (z1 - z0) * .3)

        def corner(axis, side, a, b):
            """Corner of a face, pulled in by the rounding on the two other axes unless that neighbour is left out."""
            p = [0, 0, 0]
            p[axis] = (lo, hi)[side][axis]
            for other, s in ((x, y) for x, y in zip([i for i in range(3) if i != axis], (a, b))):
                near = next(k for k, v in faces.items() if v == (other, s))
                p[other] = (lo, hi)[s][other] + (0 if near in skip else soft * (1 if s == 0 else -1))
            return tuple(p)

        order = {0: [(0, 0), (1, 0), (1, 1), (0, 1)], 1: [(0, 0), (1, 0), (1, 1), (0, 1)], 2: [(0, 0), (1, 0), (1, 1), (0, 1)]}
        outward = {("f"): False, ("k"): True, ("r"): False, ("l"): True, ("t"): False, ("b"): True}
        for k, (axis, side) in faces.items():
            if k in skip:
                continue
            pts = [corner(axis, side, a, b) for a, b in order[axis]]
            self.poly(pts[::-1] if outward[k] else pts, mat)
        if not soft:
            return
        for (ka, (xa, sa)), (kb, (xb, sb)) in ((a, b) for i, a in enumerate(faces.items()) for b in list(faces.items())[i + 1:]):
            if xa == xb or ka in skip or kb in skip:
                continue
            along = 3 - xa - xb

            def at(axis, side, other, os, s):
                rest = [i for i in range(3) if i != axis]
                pick = {other: os, along: s}
                return corner(axis, side, pick[rest[0]], pick[rest[1]])
            q = [at(xa, sa, xb, sb, 0), at(xa, sa, xb, sb, 1), at(xb, sb, xa, sa, 1), at(xb, sb, xa, sa, 0)]
            n = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0]))
            want = np.zeros(3)
            want[xa], want[xb] = (1 if sa else -1), (1 if sb else -1)
            self.poly(q if n @ want > 0 else q[::-1], mat)
        for su in (0, 1):
            for sd in (0, 1):
                for sz in (0, 1):
                    ks = ("lr"[su], "fk"[sd], "bt"[sz])
                    if any(k in skip for k in ks):
                        continue
                    q = [corner(0, su, sd, sz), corner(1, sd, su, sz), corner(2, sz, su, sd)]
                    n = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0]))
                    self.poly(q if n @ np.array([su * 2 - 1, sd * 2 - 1, sz * 2 - 1]) > 0 else q[::-1], mat)

    def lathe(self, profile, sides, mat, u=0, d=0, z=0, turn=0):
        """Round shape. profile is (radius, height) from bottom to top."""
        sides = max(4, (sides, sides // 2, sides // 3)[LOD])
        ring = lambda r, h: [(u + r * math.sin(turn + 2 * math.pi * i / sides), d - r * math.cos(turn + 2 * math.pi * i / sides), z + h) for i in range(sides)]
        for (r0, h0), (r1, h1) in zip(profile, profile[1:]):
            a, b = ring(r0, h0), ring(r1, h1)
            for i in range(sides):
                j = (i + 1) % sides
                if r0 < 1e-6:
                    self.poly([a[i], b[j], b[i]], mat)
                elif r1 < 1e-6:
                    self.poly([a[i], a[j], b[i]], mat)
                else:
                    self.poly([a[i], a[j], b[j], b[i]], mat)

    def mould(self, profile, path, mat, closed=False):
        """Runs a moulding along a line of (u, d) points with clean corners. profile is (out, z), bottom to top.
        Out is to the right of the walking direction seen from above, so walk with the wall on the left."""
        n = len(path)
        offsets = []
        for i in range(n):
            dirs = []
            for a, b in ((i - 1, i), (i, i + 1)):
                if closed or (a >= 0 and b < n):
                    p, q = np.array(path[a % n], float), np.array(path[b % n], float)
                    t = (q - p) / np.linalg.norm(q - p)
                    dirs.append(np.array([t[1], -t[0]]))
            m = sum(dirs)
            offsets.append(m / (m @ dirs[0]))
        run = [0]
        for i in range(n):
            run.append(run[-1] + math.dist(path[i], path[(i + 1) % n]))
        climb = [0]
        for a, b in zip(profile, profile[1:]):
            climb.append(climb[-1] + math.dist(a, b))
        at = lambda i, k: (path[i % n][0] + offsets[i % n][0] * profile[k][0], path[i % n][1] + offsets[i % n][1] * profile[k][0], profile[k][1])
        t = TILE.get(mat, 1)
        for i in range(n if closed else n - 1):
            for k in range(len(profile) - 1):
                self.poly([at(i, k), at(i + 1, k), at(i + 1, k + 1), at(i, k + 1)], mat,
                          [(run[i] / t, climb[k] / t), (run[i + 1] / t, climb[k] / t), (run[i + 1] / t, climb[k + 1] / t), (run[i] / t, climb[k + 1] / t)])
        if not closed:
            self.poly([at(0, k) for k in range(len(profile))], mat)
            self.poly([at(n - 1, k) for k in reversed(range(len(profile)))], mat)

    def wall(self, u0, z0, u1, z1, holes, mat="stone", d=0):
        """Flat wall with rectangular holes (u0, z0, u1, z1, depth)."""
        us = sorted({u0, u1, *(h[0] for h in holes), *(h[2] for h in holes)})
        zs = sorted({z0, z1, *(h[1] for h in holes), *(h[3] for h in holes)})
        for a, b in zip(us, us[1:]):
            start = None
            for c, e in [*zip(zs, zs[1:]), (None, None)]:
                solid = c is not None and not any(h[0] <= a and b <= h[2] and h[1] <= c and e <= h[3] for h in holes)
                if solid and start is None:
                    start = c
                if not solid and start is not None:
                    self.quad(a, start, b, last, d, mat)
                    start = None
                last = e
        for a, c, b, e, deep in holes:
            if LOD == 2:
                continue
            k = d + deep
            self.poly([(a, d, c), (a, k, c), (a, k, e), (a, d, e)], "trim")
            self.poly([(b, k, c), (b, d, c), (b, d, e), (b, k, e)], "trim")
            self.poly([(a, k, e), (b, k, e), (b, d, e), (a, d, e)], "trim")
            self.poly([(a, d, c), (b, d, c), (b, k, c), (a, k, c)], "trim")

    def frame(self, u0, z0, u1, z1, wide, d0, d1, mat, soft=.015, bottom=True):
        self.box(u0, d0, z0, u0 + wide, d1, z1, mat, soft, "k")
        self.box(u1 - wide, d0, z0, u1, d1, z1, mat, soft, "k")
        self.box(u0 + wide, d0, z1 - wide, u1 - wide, d1, z1, mat, soft, "klr")
        if bottom:
            self.box(u0 + wide, d0, z0, u1 - wide, d1, z0 + wide, mat, soft, "klr")

    def finish(self):
        if not self.f:
            return None
        me = bpy.data.meshes.new(self.name)
        me.from_pydata(self.v, [], self.f)
        used = [m for m in COLOURS if m in set(self.m)]
        for u in used:
            me.materials.append(MATS[u])
        layer = me.uv_layers.new(name="UVMap").data
        for poly, mat, uv in zip(me.polygons, self.m, self.uv):
            poly.material_index = used.index(mat)
            axis = max(range(3), key=lambda i: abs(poly.normal[i]))
            t = TILE.get(mat, 1)
            for k, li in enumerate(poly.loop_indices):
                c = me.vertices[me.loops[li].vertex_index].co
                layer[li].uv = uv[k] if uv else [q / t for q in ((c.y, c.z) if axis == 0 else (c.x, c.z) if axis == 1 else (c.x, c.y))]
        b = bmesh.new()
        b.from_mesh(me)
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=2e-4)
        bmesh.ops.dissolve_degenerate(b, edges=b.edges, dist=1e-4)
        b.to_mesh(me)
        b.free()
        o = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(o)
        return o


def emblem(part, size, u, d, z, thick=.09, points=None, stride=None):
    """The flat gold lion head from the owner's picture, standing a little off the wall."""
    loops = json.load(open(os.path.join(HERE, "data", "lion_emblem.json")))
    step = stride or (1 if size > 2 else 2) * (1, 3, 5)[LOD]
    curve = bpy.data.curves.new("lion", "CURVE")
    curve.dimensions, curve.fill_mode = "2D", "BOTH" if LOD == 0 else "FRONT"
    curve.extrude = thick / 2 if LOD < 2 else 0
    curve.bevel_depth = 0                                  # rounded edges cross each other at the thin hair tips
    if stride:
        # The low relief is a filled outline. Never simplify the face on the close version.
        curve.fill_mode, curve.extrude = "FRONT", 0
    for loop in loops:
        if not stride and LOD and len(loop) < 24:
            continue
        pts = loop[::step] if len(loop) > 24 else loop
        if stride and LOD:
            # Preserve narrow gaps between the mane and the muzzle.
            pts = simplify_outline(pts)
        s = curve.splines.new("POLY")
        s.points.add(len(pts) - 1)
        for p, (x, y) in zip(s.points, pts):
            p.co = (x * size, y * size, 0, 1)
        s.use_cyclic_u = True
    if stride:
        o = bpy.data.objects.new("relief", curve)
        bpy.context.scene.collection.objects.link(o)
        bpy.context.view_layer.update()
        me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        me.calc_loop_triangles()
        for face in me.loop_triangles:
            coords = [me.vertices[i].co for i in face.vertices]
            part.poly([(u + v.x, d - .011, z + v.y) for v in coords[::1 if face.normal.z > 0 else -1]], "gold")
        bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.meshes.remove(me)
        return
    add_curve(part, curve, u, d - thick / 2, z, inside=[[(x * size, y * size) for x, y in l] for l in loops])


def within(loops, x, y):
    """True inside the gold of the emblem, false in its holes and outside."""
    odd = False
    for loop in loops:
        for (x0, y0), (x1, y1) in zip(loop, loop[1:] + loop[:1]):
            if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
                odd = not odd
    return odd


def add_curve(part, curve, u, d, z, mat="gold", inside=None):
    o = bpy.data.objects.new("c", curve)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    b = bmesh.new()
    b.from_mesh(me)
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=.002 if LOD == 0 else .02)
    if LOD:
        bmesh.ops.dissolve_limit(b, angle_limit=.12 if LOD == 1 else .3, verts=b.verts, edges=b.edges)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    if curve.bevel_depth and inside:
        bmesh.ops.triangulate(b, faces=b.faces)
    b.normal_update()
    if curve.bevel_depth and inside:                       # Blender leaves some of these rounded edges facing inwards
        for f in list(b.faces):
            m, n = f.calc_center_median(), f.normal
            if abs(n.z) > .1:
                if m.z < -curve.extrude + 1e-5:
                    b.faces.remove(f)                      # faces the wall
                elif n.z < 0:
                    f.normal_flip()
            elif within(inside, m.x + n.x * .012, m.y + n.y * .012):
                f.normal_flip()
    b.normal_update()
    lowest = min(v.co.z for v in b.verts)
    for f in b.faces:                                      # the side against the wall is never seen
        if f.normal.z < -.9 and all(abs(v.co.z - lowest) < 1e-4 for v in f.verts) and curve.extrude:
            continue
        part.poly([(u + v.co.x, d - v.co.z, z + v.co.y) for v in f.verts], mat)
    b.free()


def finish_all(parts):
    out = [o for o in (p.finish() for p in parts) if o]
    for o in out:
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(50))
        m = o.modifiers.new("round", "WEIGHTED_NORMAL")
        m.keep_sharp, m.weight = True, 80
        bpy.ops.object.convert(target="MESH")
    return out


def export(name, objects):
    bpy.ops.object.select_all(action="DESELECT")
    total = 0
    for o in objects:
        o.select_set(True)
        o.data.calc_loop_triangles()
        total += len(o.data.loop_triangles)
    print(json.dumps({name: total}))
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(f"{OUT}/{name}_lod{LOD}.glb"), use_selection=True)


def square(r):
    return [(-r, r), (-r, -r), (r, -r), (r, r)]


# ------------------------------------------------------------------ gate posts, 9.9 m apart
posts = Part("gate_pillar")
for x in (-4.95, 4.95):
    p = posts
    p.at = front(x)
    p.box(-.82, -.82, 0, .82, .82, .34, "trim", .035, "bt")
    p.mould([[(.12, .34), (.12, .4), (.05, .5), (.05, .56), (0, .6)], [(.12, .34), (0, .6)], [(.12, .34), (0, .6)]][LOD], square(.7), "trim", True)
    p.box(-.7, -.7, .6, .7, .7, 3.5, "stone", .03, "tb")
    p.mould([[(0, 3.5), (.04, 3.52), (.04, 3.6), (0, 3.62), (0, 3.74), (.06, 3.8), (.06, 3.88), (.17, 3.98), (.21, 4.0), (.21, 4.14), (.16, 4.17), (-.1, 4.32), (-.16, 4.32)],
             [(0, 3.5), (0, 3.74), (.21, 4.0), (.21, 4.14), (-.16, 4.32)], [(0, 3.5), (.21, 4.0), (-.16, 4.32)]][LOD], square(.7), "trim", True)
    p.box(-.54, -.54, 4.32, .54, .54, 4.4, "trim", .02, "b")
    # big lamp on top
    if LOD < 2:
        q = math.pi / 4
        p.lathe([(.3, 4.4), (.3, 4.46), (.16, 4.52), (.2, 4.58)], 4, "gold", turn=q)
        p.lathe([(.2, 4.58), (.3, 5.12)], 4, "light", turn=q)
        p.lathe([(.4, 5.12), (.38, 5.17), (.16, 5.36), (.05, 5.42), (.07, 5.48), (0, 5.56)], 4, "gold", turn=q)
        for i in range(4 if LOD == 0 else 0):
            a = q + i * math.pi / 2
            c, s = math.sin(a), -math.cos(a)
            p.poly([(c * .215 - .02, s * .215, 4.58), (c * .215 + .02, s * .215, 4.58), (c * .32 + .02, s * .32, 5.12), (c * .32 - .02, s * .32, 5.12)][::1 if s < 0 else -1], "gold")
    else:
        p.lathe([(.25, 4.4), (.3, 5.15), (0, 5.5)], 4, "light", turn=math.pi / 4)
    # black marble plate with the lion, on the road side
    p.box(-.5, -.76, 1.55, .5, -.7, 2.95, "marble", .015, "k")
    p.frame(-.55, 1.5, .55, 3., .07, -.8, -.7, "gold", .02)
    if LOD < 2:
        emblem(p, .82, 0, -.76, 2.25, .08)
    if LOD == 0:
        for s in (-1, 1):                              # sunk panel lines on the sides
            p.at = (lambda s: lambda u, d, z: (x + s * (.7 - d), s * u, z))(s)
            p.frame(-.5, .9, .5, 3.2, .05, -.025, 0, "trim", .012)

# ------------------------------------------------------------------ gate halves, hinge at x = 0
W = 4.2
top = lambda u: 3.05 + .75 * math.sin(math.pi / 2 * min(1, max(0, u / W)))      # the gate rises to the middle


def leaf(p):
    p.box(0, -.055, .08, .12, .055, 3.2, "black", .012, "")
    p.box(W - .11, -.055, .08, W, .055, 3.78, "black", .012, "")
    if LOD == 0:
        p.lathe([(.07, 3.2), (.08, 3.24), (.09, 3.32), (.05, 3.4), (0, 3.44)], 8, "gold", .06)
        for z in (.55, 2.6):
            p.lathe([(.075, z), (.075, z + .16)], 8, "gold", 0)
    for z, h in ((.1, .1), (.72, .07), (2.75, .07))[:3 if LOD < 2 else 2]:
        p.box(.12, -.04, z, W - .11, .04, z + h, "black", .01 if LOD == 0 else 0, "lr")
    k = (18, 9, 4)[LOD]                                # curved top rail
    for i in range(k):
        a, b = .06 + (W - .1) * i / k, .06 + (W - .1) * (i + 1) / k
        za, zb = top(a) + .02, top(b) + .02
        for d in (-.05, .05):
            v = [(a, d, za - .1), (b, d, zb - .1), (b, d, zb), (a, d, za)]
            p.poly(v if d < 0 else v[::-1], "black")
        p.poly([(a, -.05, za), (b, -.05, zb), (b, .05, zb), (a, .05, za)], "gold" if LOD < 2 else "black")
        p.poly([(a, .05, za - .1), (b, .05, zb - .1), (b, -.05, zb - .1), (a, -.05, za - .1)], "black")
    n = (22, 18, 10)[LOD]
    middle, high, r = W / 2, 1.72, .72
    for i in range(1, n):
        u = .05 + (W - .1) * i / n
        t = top(u) - .06
        gap = r * r - (u - middle) ** 2
        runs = [(.18, t)] if gap <= .02 else [(.18, high - math.sqrt(gap)), (high + math.sqrt(gap), t)]
        for a, b in runs:
            if LOD == 0:
                p.box(u - .018, -.018, a, u + .018, .018, b, "black", 0, "tb")
            else:
                w = (.018, .024, .036)[LOD]
                p.poly([(u - w, -.01, a), (u + w, -.01, a), (u + w, -.01, b), (u - w, -.01, b)], "black")
                p.poly([(u + w, .01, a), (u - w, .01, a), (u - w, .01, b), (u + w, .01, b)], "black")
        if LOD == 0:
            z = top(u) + .02
            p.lathe([(.018, 0), (.02, .06), (.045, .11), (.03, .2), (0, .32)], 5, "gold", u, 0, z)
            if i % 2:                                  # gold rings on every second bar
                for h in (.45, 2.68 if gap < 0 else .45):
                    p.lathe([(.02, h - .05), (.042, h - .02), (.042, h + .02), (.02, h + .05)], 6, "gold", u)
        elif LOD == 1:
            z = top(u)
            for s in (1, -1):
                p.poly([(u - s * .04, -s * .01, z), (u + s * .04, -s * .01, z), (u, -s * .01, z + .3)], "gold")
    if LOD == 0:                                       # rings between the two low rails
        m = 13
        for i in range(m):
            u = .12 + (W - .23) * (i + .5) / m
            ring(p, u, .46, .11, .145, .022, 10, "gold")
    # round shield with the lion
    k = (32, 16, 8)[LOD]
    disc = lambda q, d: [(middle + q * math.sin(2 * math.pi * i / k), d, high + q * math.cos(2 * math.pi * i / k)) for i in range(k)]
    p.poly(disc(.66, -.07)[::-1], "marble")
    p.poly(disc(.66, .07), "marble")
    ring(p, middle, high, .62, r + .02, .1, k, "gold")
    if LOD < 2:
        emblem(p, .98, middle, -.07, high, .07)
    # tall handle beside the middle
    if LOD == 0:
        p.lathe([(0, 1.1), (.025, 1.12), (.032, 1.2), (.022, 1.26), (.022, 1.9), (.032, 1.96), (.025, 2.04), (0, 2.06)], 8, "gold", W - .055, -.14)
        for z in (1.28, 1.86):
            p.box(W - .07, -.14, z, W - .04, -.05, z + .03, "gold", 0, "k")


def ring(p, u, z, r0, r1, half, k, mat):
    """Flat ring seen from the front, half is half its thickness."""
    at = lambda q, i, d: (u + q * math.sin(2 * math.pi * i / k), d, z + q * math.cos(2 * math.pi * i / k))
    for i in range(k):
        j = i + 1
        p.poly([at(r0, i, -half), at(r0, j, -half), at(r1, j, -half), at(r1, i, -half)], mat)
        p.poly([at(r0, j, half), at(r0, i, half), at(r1, i, half), at(r1, j, half)], mat)
        p.poly([at(r1, j, -half), at(r1, j, half), at(r1, i, half), at(r1, i, -half)], mat)
        if LOD == 0:
            p.poly([at(r0, j, half), at(r0, j, -half), at(r0, i, -half), at(r0, i, half)], mat)


left_leaf, right_leaf = Part("gate_leaf"), Part("gate_leaf_right")
left_leaf.at = front()
leaf(left_leaf)
right_leaf.at = front()
leaf(right_leaf)

def simplify_outline(pts):
    # Keep sharp turns even on the furthest tips. Work from the close contour.
    points = [np.array(p) for p in pts]
    while len(points) > 7:
        errors = []
        for i, b in enumerate(points):
            a, c = points[i-1], points[(i+1) % len(points)]
            line = c-a
            t = (b-a) @ line / max(1e-12, line @ line)
            errors.append(np.linalg.norm(b - a - line * max(0, min(1, t))))
        if min(errors) > .0055:
            break
        del points[errors.index(min(errors))]
    return points


# ----------------------------------------------------------- independent wall modules
# Each end is buried in the pier by 30 mm. The visible opening is always length.
def pier(corner):
    p = Part("wall_corner" if corner else "wall_post")
    p.at = front()
    r, top = (.60, 3.35) if corner else (.50, 3.12)
    if LOD == 2:
        p.box(-r, -r, 0, r, r, top, "stone", 0, "b")
        if corner:
            p.lathe([(.18, top), (.23, top + .52), (0, top + .74)], 4, "light", turn=math.pi / 4)
        else:
            p.lathe([(0, top), (.176, 3.36), (0, 3.53)], 4, "gold")
        return p
    a = r + .08
    p.box(-a, -a, 0, a, a, .3, "trim", .023, "bt")
    p.mould([(.08, .3), (.08, .36), (0, .44)] if not LOD else [(.08, .3), (0, .44)], square(r), "trim", True)
    p.box(-r, -r, .44, r, r, top - .5, "stone", .025, "tb")
    lip = [(0, -.5), (.03, -.48), (.03, -.42), (.12, -.32), (.15, -.30), (.15, -.18), (.1, -.15)]
    if LOD:
        lip = [lip[0], lip[5]] if corner else [lip[0], lip[4], lip[5]]
    neck = .154 if corner else .089
    p.mould([(q, top + h) for q, h in lip] + [(neck - r, top)], square(r), "trim", True)
    p.poly([(x, y, top) for x, y in square(neck)], "trim")
    if corner:
        # Four glass facets under the gold roof, echoing the two large gate lights.
        turn = math.pi / 4
        p.lathe([(.215, top),(.16, top+.16)] if LOD else [(.215, top), (.215, top+.052), (.126, top+.112), (.16, top+.16)], 4, "gold", turn=turn)
        p.lathe([(.16, top+.16), (.232, top+.536)], 4, "light", turn=turn)
        p.lathe([(.31, top+.536),(.128, top+.718),(0, top+.811)] if LOD else [(.232, top+.536), (.31, top+.536), (.31, top+.57),
                 (.128, top+.718), (.054, top+.746), (0, top+.811)], 4, "gold", turn=turn)
        if not LOD:
            for i in range(4):
                s, c = math.sin(turn + i*math.pi/2), -math.cos(turn + i*math.pi/2)
                p.poly([(s*q+c*b, c*q-s*b, top+h) for q,b,h in
                        ((.163,.016,.16),(.163,-.016,.16),(.236,-.016,.536),(.236,.016,.536))], "gold")
    else:
        foot = [(.094, 3.12), (.07, 3.18), (.075, 3.20), (.145, 3.26), (.17, 3.36),
                (.139, 3.456), (.069, 3.516), (0, 3.53)]
        p.lathe(foot if not LOD else [foot[0], foot[4], foot[-1]], 11, "gold")
    return p


def panel(name, length):
    p = Part("wall_" + name)
    a, b = -.03, length + .03
    p.at = front()
    if LOD == 2:
        p.box(a, -.24, 0, b, .24, 2.70, "stone", 0)
        p.quad(.55, .82, length - .55, 2, -.25, "marble")
        return p
    foot = [(.1, 0), (.1, .34), (.06, .4), (0, .46)] if not LOD else [(.1, 0), (.1, .34), (0, .46)]
    cap = [(0, 2.34), (.03, 2.36), (.03, 2.42), (.12, 2.5), (.12, 2.6), (.08, 2.63), (-.24, 2.7)]
    if LOD:
        cap = [cap[i] for i in (0, 3, 4, 6)]
    # Shared profile for both elevations and both end returns. Triangulated end
    # strips stay valid even where the ledge changes direction.
    shape = foot + [(0, 2.34)] + cap[1:]
    for (lo, z), (hi, h) in zip(shape, shape[1:]):
        q, t = lo + .24, hi + .24
        for x, sign in ((a, -1), (b, 1)):
            pts = [(x,-q,z), (x,q,z), (x,t,h)]
            if t > 0:
                pts.append((x,-t,h))
            p.poly(pts[::sign], "stone")
    p.poly([(a,.34,0),(b,.34,0),(b,-.34,0),(a,-.34,0)], "trim")
    for outside in (True, False):
        p.at = front() if outside else lambda u, d, z: (length - u, -d, z)
        for profile in (foot, cap):
            p.mould(profile, [(a, -.24), (b, -.24)], "trim")
        p.quad(a, .46, b, 2.34, -.24, "stone")
        if LOD:
            for x in (.45, length-.55):
                p.quad(x, .72, x+.1, 2.1, -.263, "trim")
            for z in (.72, 2.):
                p.quad(.55, z, length-.55, z+.1, -.263, "trim")
        else:
            p.frame(.45, .72, length-.45, 2.1, .10, -.30, -.24, "trim", .015)
        if outside:
            p.quad(.55, .82, length-.55, 2., -.25, "marble")
            if not LOD:
                p.frame(.62, .89, length-.62, 1.93, .025, -.27, -.25, "gold", 0)
            emblem(p, .78, length/2, -.25, 1.42, .05, stride=2)
    return p


walls = [pier(False), pier(True), panel("front", 3.775), panel("side", 3.9455), panel("back", 4.0381)]

# ------------------------------------------------------------------ finish
gate = finish_all((posts, left_leaf, right_leaf))
wall = finish_all(walls)
for o in gate:
    if o.name == "gate_leaf":
        o.location.x = -4.22
    if o.name == "gate_leaf_right":
        o.location.x = 4.22
        o.scale.x = -1
        o.name = "gate_leaf.001"
bpy.context.view_layer.update()
export("gate_lion", gate)
for obj in wall:
    export(obj.name, [obj])
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(f"{OUT}/gate_lod{LOD}.blend"))
