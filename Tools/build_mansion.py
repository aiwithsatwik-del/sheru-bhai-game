"""Builds the Sheru Bhai mansion after the owner's picture, with rounded edges, real mouldings and deep windows.

Usage: python build_mansion.py LION.npz OUT_DIR LOD        (LOD 0 close, 1 medium, 2 far)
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
        tile, climb = TILE.get(mat, 1), 0
        around = max(1, round(2 * math.pi * max(r for r, _ in profile) / tile))       # whole repeats, so the picture closes behind
        for (r0, h0), (r1, h1) in zip(profile, profile[1:]):
            a, b = ring(r0, h0), ring(r1, h1)
            v0, v1 = climb / tile, (climb + math.hypot(r1 - r0, h1 - h0)) / tile
            climb = v1 * tile
            for i in range(sides):
                j = (i + 1) % sides
                u0, u1 = around * i / sides, around * (i + 1) / sides
                if r0 < 1e-6:
                    self.poly([a[i], b[j], b[i]], mat, [((u0 + u1) / 2, v0), (u1, v1), (u0, v1)])
                elif r1 < 1e-6:
                    self.poly([a[i], a[j], b[i]], mat, [(u0, v0), (u1, v0), ((u0 + u1) / 2, v1)])
                else:
                    self.poly([a[i], a[j], b[j], b[i]], mat, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])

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

    def panel(self, u0, z0, u1, z1, mat, wide, high):
        """Raised frame with clean corners."""
        steps = [(0, 0), (.25, 1), (.7, .75), (1, 0)] if LOD == 0 else [(0, .5), (1, .5)]
        for (i0, h0), (i1, h1) in zip(steps, steps[1:]):
            ring = lambda i, h: [(u0 + i * wide, -h * high, z0 + i * wide), (u1 - i * wide, -h * high, z0 + i * wide), (u1 - i * wide, -h * high, z1 - i * wide), (u0 + i * wide, -h * high, z1 - i * wide)]
            a, b = ring(i0, h0), ring(i1, h1)
            for i in range(4):
                self.poly([a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]], mat)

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


# ------------------------------------------------------------------ sizes, measured from the owner's picture
WING, SHOULDER, TOWER = 9.9, 11.3, 14.9                    # heights
X0, X1, Y1 = -26, 24, 16                                   # whole house, front walls at y = 0
TX, TY = 6.1, -2.1                                         # half width and front of the black marble tower
SX, SY = 9.7, -.75                                         # shoulders beside the tower
AX, AY = 18, -1.0                                          # block with the big round window
FLOOR, UP = .45, 5.0                                       # door step, upper floor
walls, trims, windows, golds, doors, porch, plants, tower = (Part(n) for n in ("walls", "trims", "windows", "gold", "door", "porch", "plants", "tower"))
moving = {}                                                # doors that open: name to (part, hinge)


def moving_door(name, x, y, z):
    moving[name] = Part(name), (x, y, z)
    return moving[name][0]


def window(at, u0, z0, u1, z1, panes=2, rows=1, sill=True, surround=False, frame="black", door=False):
    """Deep window: glass set back in a frame, with bars, a stone sill and a thin stone edge."""
    w = windows
    w.at = trims.at = at
    deep = 0 if LOD == 2 else .26
    w.quad(u0, z0, u1, z1, deep - (.02 if LOD == 2 else 0), "glass")
    if LOD == 2:
        return
    thick = .13 if door else .07
    w.frame(u0, z0, u1, z1, thick, .12, .27, frame, .012)
    for i in range(1, panes):
        u = u0 + (u1 - u0) * i / panes
        w.box(u - thick * .45, .15, z0 + thick, u + thick * .45, .27, z1 - thick, frame, .01, "ktb")
    for i in range(1, rows):
        z = z0 + (z1 - z0) * i / rows
        w.box(u0 + thick, .17, z - .03, u1 - thick, .27, z + .03, frame, 0, "klr")
    if door and LOD == 0:                                  # wooden panel at the bottom and a gold handle
        for i in range(panes):
            a, b = u0 + (u1 - u0) * i / panes + thick, u0 + (u1 - u0) * (i + 1) / panes - thick
            w.box(a, .2, z0 + .1, b, .27, z0 + .75, frame, .015, "k")
        c = (u0 + u1) / 2
        for s in (-1, 1):
            w.box(c + s * .1 - .015, .07, z0 + 1., c + s * .1 + .015, .1, z0 + 1.45, "gold", .006)
    if sill:
        trims.box(u0 - .14, -.13, z0 - .15, u1 + .14, .12, z0, "trim", .025, "k")
        if LOD == 0:
            for u in (u0 + .05, u1 - .23):
                trims.box(u, -.09, z0 - .32, u + .18, 0, z0 - .15, "trim", .02, "kt")
    if surround:
        trims.frame(u0 - .22, z0 - (0 if door else .0), u1 + .22, z1 + .22, .22, -.05, .0, "trim", .015, False)


def emblem(part, size, u, d, z, thick=.09, points=None):
    """The flat gold lion head from the owner's picture, standing a little off the wall."""
    loops = json.load(open(os.path.join(HERE, "data", "lion_emblem.json")))
    step = (1 if size > 2 else 2 if size > 1 else 3) * (1, 3, 5)[LOD]
    curve = bpy.data.curves.new("lion", "CURVE")
    curve.dimensions, curve.fill_mode = "2D", "BOTH" if LOD == 0 else "FRONT"
    curve.extrude = thick / 2 if LOD < 2 else 0
    curve.bevel_depth = 0                                  # rounded edges cross each other at the thin hair tips
    for loop in loops:
        if LOD and len(loop) < 24 or size < 1 and len(loop) < 24:
            continue
        pts = loop[::step] if len(loop) > 24 else loop
        s = curve.splines.new("POLY")
        s.points.add(len(pts) - 1)
        for p, (x, y) in zip(s.points, pts):
            p.co = (x * size, y * size, 0, 1)
        s.use_cyclic_u = True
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


# ------------------------------------------------------------------ walls and windows
WIN = dict(z0=.55, z1=3.75)
low, high = (.75, 3.7), (UP + .95, UP + 3.4)
left_bays = [(-24.4, -22.6, 2, 0), (-21.4, -19.6, 2, 0), (-18.3, -16.7, 2, 1), (-15.9, -14.9, 1, 0)]
right_bays = [(10.35, 11.55, 1, 0), (12.75, 14.35, 2, 1), (15.55, 17.35, 2, 0)]


def facade(at, u0, u1, top, bays, base=0):
    holes = []
    for a, b, panes, is_door in bays:
        for floor, (z0, z1) in enumerate((low, high)):
            if is_door:
                z0 = UP + .12 if floor else .12
                z1 = z0 + (3.05 if floor else 3.35)
            holes.append((a, z0, b, z1, .3))
            window(at, a, z0, b, z1, panes, 1 if is_door else 1, not is_door, bool(is_door), "wood" if is_door else "black", bool(is_door))
    walls.at = at
    if LOD == 2:
        holes = []
    walls.wall(u0, base, u1, top, holes)


F = front(0, 0)
facade(F, X0, -SX, WING, left_bays)
facade(F, SX, AX, WING, right_bays)

# shoulders with one slim window on each floor
for s in (-1, 1):
    at = front(0, SY)
    a, b = sorted((s * 8.45, s * 7.35))
    holes = [(a, .75, b, 3.9, .3), (a, UP + .7, b, UP + 4.2, .3)]
    for h in holes:
        window(at, *h[:4], 1, 1)
    walls.at = at
    u0, u1 = sorted((s * TX, s * SX))
    walls.wall(u0, 0, u1, SHOULDER, [] if LOD == 2 else holes)
    walls.at = right(SX) if s > 0 else left(-SX)
    walls.wall(*((SY, 0, 4, SHOULDER) if s > 0 else (-4, 0, -SY, SHOULDER)), [])

# block with the big round window
c, r, zs, z0 = (AX + X1) / 2, 2.05, 5.7, .8
n = (20, 12, 8)[LOD]
arc = [(c - r * math.cos(math.pi * i / n), zs + r * math.sin(math.pi * i / n)) for i in range(n + 1)]
walls.at = A = front(0, AY)
walls.quad(AX, 0, X1, z0, 0, "stone")
walls.quad(AX, z0, c - r, zs, 0, "stone")
walls.quad(c + r, z0, X1, zs, 0, "stone")
top = WING
for side in (0, 1):
    pts = arc[:n // 2 + 1] if side == 0 else arc[n // 2:]
    edge = AX if side == 0 else X1
    for (a, b), (e, f) in zip(pts, pts[1:]):               # strips up to the roof line keep the surface tidy
        walls.poly([(a, 0, b), (e, 0, f), (e, 0, top), (a, 0, top)], "stone")
    walls.quad(*((edge, zs, c - r, top) if side == 0 else (c + r, zs, edge, top)), 0, "stone")
line = [(c - r, z0), *arc, (c + r, z0)]
windows.at = trims.at = A
windows.poly([(u, .4 if LOD < 2 else -.02, z) for u, z in [(c - r, z0), (c + r, z0), *arc[::-1]]], "glass")
if LOD < 2:
    for (a, b), (e, f) in zip(line, line[1:]):
        walls.poly([(a, 0, b), (a, .42, b), (e, .42, f), (e, 0, f)], "trim")
    for u in (c - .7, c + .7):
        windows.box(u - .04, .26, z0, u + .04, .41, zs, "black", .01, "ktb")
    for z in (z0, 2.4, 4.05, zs):
        windows.box(c - r, .27, z - .04 if z > z0 else z, c + r, .41, z + .04, "black", .01, "klr")
    inner = .72
    fan = [(c - inner * math.cos(math.pi * i / 8), zs + inner * math.sin(math.pi * i / 8)) for i in range(9)]
    for ring, wide in ((fan, .035), ([(c + (u - c) * .97, zs + (z - zs) * .97) for u, z in arc], .05)):
        for (a, b), (e, f) in zip(ring, ring[1:]):
            g = lambda u, z, k: (c + (u - c) * k, zs + (z - zs) * k)
            k = 1 - wide * 2 / math.dist((c, zs), ring[0])
            (p, q), (s, t) = g(a, b, k), g(e, f, k)
            windows.poly([(a, .28, b), (p, .28, q), (s, .28, t), (e, .28, f)], "black")
    for i in range(1, 6):                                  # bars like sun rays
        w = math.pi * i / 6
        dx, dz = -math.cos(w), math.sin(w)
        p, q = (c + dx * inner, zs + dz * inner), (c + dx * r * .98, zs + dz * r * .98)
        nx, nz = dz * .035, -dx * .035
        windows.poly([(p[0] - nx, .27, p[1] - nz), (p[0] + nx, .27, p[1] + nz), (q[0] + nx, .27, q[1] + nz), (q[0] - nx, .27, q[1] - nz)], "black")
    for (a, b), (e, f) in zip(line[1:-1], line[2:-1]):     # stepped stone rim
        for k0, k1, out in ((1, 1.1, -.1), (1.1, 1.2, -.05)):
            g = lambda u, z, k: (c + (u - c) * k, zs + (z - zs) * k)
            (p, q), (s, t), (P, Q), (S, T) = g(a, b, k0), g(e, f, k0), g(a, b, k1), g(e, f, k1)
            trims.poly([(p, out, q), (s, out, t), (S, out, T), (P, out, Q)], "trim")
            trims.poly([(P, out, Q), (S, out, T), (S, 0, T), (P, 0, Q)], "trim")
            if k0 == 1:
                trims.poly([(s, out, t), (p, out, q), (p, 0, q), (s, 0, t)], "trim")
    for s in (-1, 1):                                      # flat columns under the arch
        a, b = sorted((c + s * r, c + s * r * 1.2))
        trims.box(a, -.08, z0 - .1, b, 0, zs - .12, "trim", .02, "k")
        trims.box(a - .05, -.14, zs - .12, b + .05, 0, zs + .04, "trim", .02, "k")
        trims.box(a - .05, -.14, z0 - .1, b + .05, 0, z0 + .16, "trim", .02, "k")
    trims.box(c - r - .3, -.18, z0 - .22, c + r + .3, .3, z0 - .02, "trim", .03, "k")
    trims.poly([(c - .2, -.2, zs + r - .06), (c + .2, -.2, zs + r - .06), (c + .32, -.2, zs + r + .62), (c - .32, -.2, zs + r + .62)], "trim")   # keystone
    for a, b in (((-.2, -.06), (-.32, .62)), ((.32, .62), (.2, -.06)), ((-.32, .62), (.32, .62)), ((.2, -.06), (-.2, -.06))):
        trims.poly([(c + a[0], -.2, zs + r + a[1]), (c + b[0], -.2, zs + r + b[1]), (c + b[0], 0, zs + r + b[1]), (c + a[0], 0, zs + r + a[1])], "trim")

# sides and back
walls.at = right(X1)
walls.wall(AY, 0, 0, WING, [])
side_bays = [(2.2, 4.2, 2, 0), (7, 9, 2, 0), (11.8, 13.8, 2, 0)]
facade(right(X1), 0, Y1, WING, side_bays)
facade(left(X0), -Y1, 0, WING, [(-b, -a, p, q) for a, b, p, q in side_bays])
walls.at = left(AX)
walls.wall(0, 0, -AY, WING, [])
facade(back(Y1), -X1, -X0, WING, [(u, u + 2, 2, 0) for u in range(-22, 24, 5)])
for z, a, b, y in ((WING + .1, X0, X1, 0), (SHOULDER + .1, -SX, SX, SY)):
    walls.at = front()
    walls.poly([(a, y, z), (b, y, z), (b, Y1 if z < 10.5 else 4, z), (a, Y1 if z < 10.5 else 4, z)], "trim")
walls.poly([(AX, AY, WING + .1), (X1, AY, WING + .1), (X1, 0, WING + .1), (AX, 0, WING + .1)], "trim")
walls.at = back(4)
walls.wall(-SX, WING, SX, SHOULDER, [])

# ------------------------------------------------------------------ mouldings
CROWN = [[(0, -.62), (.07, -.6), (.07, -.5), (.13, -.44), (.13, -.32), (.2, -.26), (.31, -.17), (.38, -.08), (.38, .02), (.47, .05), (.47, .2), (.41, .25), (0, .25)],
         [(0, -.62), (.1, -.5), (.13, -.32), (.38, -.08), (.47, .05), (.47, .22), (0, .25)], [(0, -.5), (.47, .02), (.47, .22), (0, .25)]][LOD]
LINE = [[(0, -.12), (.05, -.1), (.05, -.02), (.09, .02), (.09, .1), (0, .13)], [(0, -.12), (.09, 0), (.09, .1), (0, .13)], None][LOD]
FLOORLINE = [[(0, -.2), (.06, -.17), (.06, -.06), (.12, 0), (.12, .12), (.09, .16), (0, .18)], [(0, -.2), (.12, 0), (.12, .14), (0, .18)], None][LOD]
FOOT = [[(.14, 0), (.14, .36), (.12, .42), (.07, .46), (.06, .54), (0, .58)], [(.14, 0), (.14, .4), (0, .58)], None][LOD]
raise_by = lambda p, z: [(o, h + z) for o, h in p]
trims.at = front()
wing_left = [(-SX, 0), (X0, 0), (X0, Y1), (X1, Y1), (X1, AY), (AX, AY), (AX, 0), (SX, 0)][::-1]
wing_left = wing_left[::-1]                                # walk with the wall on the left
around = [(SX, 0), (AX, 0), (AX, AY), (X1, AY), (X1, Y1), (X0, Y1), (X0, 0), (-SX, 0)]
trims.mould(raise_by(CROWN, WING), around, "trim")
shoulder_right, shoulder_left = [(TX, SY), (SX, SY), (SX, 4)], [(-SX, 4), (-SX, SY), (-TX, SY)]
for p in (shoulder_right, shoulder_left):
    trims.mould(raise_by(CROWN, SHOULDER), p, "trim")
if LOD < 2:
    trims.mould(raise_by(LINE, WING - 1.35), around, "trim")
    trims.mould(raise_by(FOOT, 0), [(SX, 0), (12.2, 0)], "trim")
    for a, b in ((14.9, None), ):
        trims.mould(raise_by(FOOT, 0), [(a, 0), (AX, 0), (AX, AY), (X1, AY), (X1, Y1), (X0, Y1), (X0, 0), (-18.8, 0)], "trim")
    trims.mould(raise_by(FOOT, 0), [(-16.2, 0), (-SX, 0)], "trim")
    for p in (shoulder_right, shoulder_left):
        trims.mould(raise_by(LINE, SHOULDER - 1.35), p, "trim")
        trims.mould(raise_by(FOOT, 0), p[:2] if p is shoulder_right else p[1:], "trim")
    trims.mould(raise_by(FLOORLINE, UP - .3), [(SX, 0), (AX, 0), (AX, AY), (AX + .55, AY)], "trim")
    trims.mould(raise_by(FLOORLINE, UP - .3), [(X1 - .55, AY), (X1, AY), (X1, Y1), (X0, Y1), (X0, 0), (-14.6, 0)], "trim")
if LOD == 0:                                               # small blocks under the roof edge, seen as a dotted shadow line
    def blocks(u0, u1, z, at):
        trims.at = at
        k = int((u1 - u0) / .55)
        for i in range(k):
            u = u0 + (u1 - u0) * (i + .5) / k
            trims.box(u - .1, -.27, z - .4, u + .1, -.1, z - .24, "trim", 0, "kt")
    blocks(X0, -SX, WING, F), blocks(SX, AX, WING, F), blocks(AX, X1, WING, A)
    blocks(-SX, -TX, SHOULDER, front(0, SY)), blocks(TX, SX, SHOULDER, front(0, SY))
    trims.at = front()

# ------------------------------------------------------------------ black marble tower
t = tower
t.at = front(0, TY)
door_w, door_h = 2.55, 4.05                                # opening for the entrance
entry = (-door_w, FLOOR, door_w, FLOOR + door_h, .5)
walls.at = t.at
walls.wall(-TX, 0, TX, UP, [] if LOD == 2 else [entry])
top_door = (-.95, UP + .32, .95, UP + 3.75, .55)           # level with the balcony floor
t.wall(-TX, UP, TX, TOWER, [] if LOD == 2 else [top_door], "marble")
if LOD == 2:
    for s, name in ((1, "door_balcony_left"), (-1, "door_balcony_right")):
        leaf = moving_door(name, s * .8, TY + .27, UP + .32)
        leaf.at = t.at
        a, b = sorted((s * .005, s * .95))
        leaf.box(a, -.02, UP + .32, b, .3, UP + 3.75, "glass", 0)
else:                                                      # two glass doors to the balcony
    windows.at = t.at
    windows.frame(*top_door[:4], .07, .1, .5, "wood", .012, False)
    for s, name in ((1, "door_balcony_left"), (-1, "door_balcony_right")):        # left and right as seen from outside in Unity
        leaf = moving_door(name, s * .8, TY + .27, UP + .32)
        leaf.at = t.at
        a, b = sorted((s * .005, s * .87))
        z0, z1 = UP + .35, UP + 3.68
        leaf.box(a, .22, z0, a + .11, .32, z1, "wood", .01), leaf.box(b - .11, .22, z0, b, .32, z1, "wood", .01)
        leaf.box(a + .11, .22, z1 - .11, b - .11, .32, z1, "wood", .01, "lr"), leaf.box(a + .11, .22, z0, b - .11, .32, z0 + .75, "wood", .01, "lr")
        leaf.quad(a + .11, z0 + .75, b - .11, z1 - .11, .27, "glass")
        h = s * .06
        for d0, d1 in ((.17, .2), (.34, .37)):
            leaf.box(h - .015, d0, z0 + 1., h + .015, d1, z0 + 1.45, "gold", .006 if LOD == 0 else 0)
if LOD < 2:
    golds.at = t.at
    windows.at = t.at
    windows.frame(top_door[0] - .2, top_door[1], top_door[2] + .2, top_door[3] + .2, .2, -.1, .02, "wood", .025, False)
t.at = right(TX)
t.wall(TY, 0, SY, TOWER, [], "marble"), t.wall(SY, SHOULDER, 5, TOWER, [], "marble")     # below the roof the rooms begin
t.at = left(-TX)
t.wall(-SY, 0, -TY, TOWER, [], "marble"), t.wall(-5, SHOULDER, -SY, TOWER, [], "marble")
t.at = back(5)
t.wall(-TX, WING, TX, TOWER, [], "marble")
t.at = front()
t.poly([(-TX, TY, TOWER), (TX, TY, TOWER), (TX, 5, TOWER), (-TX, 5, TOWER)], "marble")
golds.at = front(0, TY)
golds.frame(-TX - .05, UP + .2, TX + .05, TOWER + .06, .17, -.09, .03, "gold", .03, False)
if LOD < 2:
    golds.frame(-TX + .3, UP + .2, TX - .3, TOWER - .28, .035, -.025, .01, "gold", 0, False)
    golds.at = front()
    golds.mould([(0, TOWER - .1), (.08, TOWER - .1), (.08, TOWER + .06), (0, TOWER + .06)], [(TX, TY), (TX, 5), (-TX, 5), (-TX, TY)], "gold")

# name, crown and lion
sign = bpy.data.curves.new("sign", "FONT")
sign.body, sign.size, sign.align_x = "SHERU BHAI", 2.02, "CENTER"
sign.space_character, sign.space_word = 1.1, .85
sign.extrude, sign.bevel_depth = (.085, .06, 0)[LOD], (.022, 0, 0)[LOD]
sign.resolution_u, sign.bevel_resolution = (4, 2, 1)[LOD], 0
sign.offset = -.004
for f in ("/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"):
    if os.path.exists(f):
        sign.font = bpy.data.fonts.load(f)
        break
golds.at = front(0, TY)
add_curve(golds, sign, 0, -.14, 11.75)
emblem(golds, 2.55, 0, -.06, 10.12, .12)


def crown(u, d, z, s):
    g = golds
    k = (9, 5, 5)[LOD]
    tips = [(-1, .62), (-.52, .8), (0, 1.05), (.52, .8), (1, .62)]
    dips = [(-.72, .3), (-.27, .34), (.27, .34), (.72, .3)]
    pts = [(-.8, 0), (.8, 0)]
    for i in reversed(range(5)):
        pts.append(tips[i])
        if i:
            pts.append(dips[i - 1])
    f = [(u + x * s, d - .16 * s, z + y * s) for x, y in pts]
    b = [(x, d, y) for x, _, y in f]
    base = [(-.8, 0), (-.72, .3), (-.27, .34), (.27, .34), (.72, .3), (.8, 0)]
    P = lambda x, y: (u + x * s, d - .16 * s, z + y * s)
    for tri in ([(-.8, 0), dips[0], tips[0]], [dips[0], dips[1], tips[1]], [dips[1], dips[2], tips[2]], [dips[2], dips[3], tips[3]], [(.8, 0), tips[4], dips[3]],
                [(-.8, 0), (.8, 0), dips[3], dips[2], dips[1], dips[0]]):
        q = [P(*p) for p in tri]
        area = sum(q[i][0] * q[(i + 1) % len(q)][2] - q[(i + 1) % len(q)][0] * q[i][2] for i in range(len(q)))
        g.poly(q if area > 0 else q[::-1], "gold")
    if LOD < 2:
        for i in range(len(f)):
            j = (i + 1) % len(f)
            g.poly([f[j], f[i], b[i], b[j]], "gold")
        g.box(u - .86 * s, d - .22 * s, z - .2 * s, u + .86 * s, d, z - .02, "gold", .02, "k")
        for x, y in tips:
            g.lathe([(0, -.1 * s), (.075 * s, -.06 * s), (.1 * s, 0), (.075 * s, .06 * s), (0, .1 * s)], 8, "gold", u + x * s, d - .1 * s, z + (y + .07) * s)
        if LOD == 0:
            for x in (-.5, 0, .5):
                g.lathe([(0, -.05 * s), (.06 * s, 0), (0, .05 * s)], 6, "gold", u + x * s, d - .22 * s, z - .11 * s)


crown(0, -.02, 13.68, .78)

# ------------------------------------------------------------------ tall marble panel with the big lion
u0, u1, z0, z1 = -13.9, -10.1, 1., 8.7
t.at = golds.at = front()
t.box(u0, -.16, z0, u1, 0, z1, "marble", 0, "k")
golds.frame(u0 - .1, z0 - .1, u1 + .1, z1 + .1, .13, -.25, 0, "gold", .03)
emblem(golds, 3.25, (u0 + u1) / 2, -.2, 5.25, .14)

# ------------------------------------------------------------------ entrance
d = doors
d.at = front(0, TY)
if LOD == 2:
    for s, name in ((1, "door_front_left"), (-1, "door_front_right")):
        d = moving_door(name, s * 1.42, TY + .36, FLOOR)
        d.at = front(0, TY)
        a, b = sorted((s * .005, s * 1.51))
        d.box(a, -.02, FLOOR + .03, b, .42, FLOOR + 3.44, "wood", 0)
else:
    y = .3
    for s in (-1, 1):                                      # glass beside the doors, in wooden frames with gold lines
        a, b = sorted((s * 1.72, s * (door_w - .06)))
        d.quad(a + .1, FLOOR + .9, b - .1, FLOOR + 3.3, .42, "glass")
        d.frame(a, FLOOR, b, FLOOR + 3.45, .11, y, .5, "wood", .02)
        d.box(a + .11, .34, FLOOR + .1, b - .11, .5, FLOOR + .85, "wood", .03, "k")
        for u0, u1, h0, h1 in ((a, a + .11, 0, 3.45), (b - .11, b, 0, 3.45), (a + .11, b - .11, 0, .9), (a + .11, b - .11, 3.3, 3.45)):    # the side to the hall
            d.poly([(u1, .5, FLOOR + h0), (u0, .5, FLOOR + h0), (u0, .5, FLOOR + h1), (u1, .5, FLOOR + h1)], "wood")
        golds.at = d.at
        if LOD == 0:
            golds.frame(a + .11, FLOOR + .9, b - .11, FLOOR + 3.32, .025, .36, .43, "gold", 0)
            for k in (1.7, 2.5):
                golds.box(a + .12, .39, FLOOR + k - .012, b - .12, .43, FLOOR + k + .012, "gold", 0, "klr")
        d.box(*sorted((s * 1.52, s * 1.72))[:1], .14, FLOOR, sorted((s * 1.52, s * 1.72))[1], .5, FLOOR + 3.5, "wood", .03)
    d.box(-door_w, .14, FLOOR + 3.45, door_w, .5, FLOOR + door_h, "wood", .03)
    golds.mould([(0, FLOOR + 3.98), (.08, FLOOR + 4.), (.08, FLOOR + 4.06), (.17, FLOOR + 4.14), (.17, FLOOR + 4.22), (0, FLOOR + 4.24)], [(-door_w - .2, -.02), (door_w + .2, -.02)], "gold")
    golds.frame(-door_w - .06, FLOOR, door_w + .06, FLOOR + 4., .09, -.05, .03, "gold", .02, False)
    emblem(golds, .42, 0, .13, FLOOR + 3.74, .05)
    house_gold = golds
    for s, name in ((1, "door_front_left"), (-1, "door_front_right")):            # two heavy doors that open. Left and right as in Unity, seen from outside
        d = golds = moving_door(name, s * 1.42, TY + y + .06, FLOOR)
        d.at = front(0, TY)
        a, b = sorted((s * .005, s * 1.51))
        d.box(a, y - .06, FLOOR + .03, b, y + .12, FLOOR + 3.44, "wood", .025)
        for q0, q1 in ((.2, 1.3), (1.48, 3.24)):           # raised panels inside gold lines
            golds.frame(a + .16, FLOOR + q0, b - .16, FLOOR + q1, .045, y - .1, y - .05, "gold", .012 if LOD == 0 else 0)
            golds.at = back(TY + y + .12)                  # the same frame on the side to the hall
            golds.panel(-b + .16, FLOOR + q0, -a - .16, FLOOR + q1, "gold", .05, .03)
            golds.at = d.at = front(0, TY)
            if LOD == 0:
                d.box(a + .27, y - .1, FLOOR + q0 + .11, b - .27, y - .05, FLOOR + q1 - .11, "wood", .04, "k")
        shield = [(-.3, .34), (0, .42), (.3, .34), (.3, -.05), (.17, -.3), (0, -.44), (-.17, -.3), (-.3, -.05)]
        m, z = (a + b) / 2, FLOOR + 2.42
        for k, mat, out in ((1.13, "gold", .125), (1, "black", .135)):
            pts = [(m + x * k, y - out, z + h * k) for x, h in shield][::-1]
            d.poly(pts, mat)
            for i in range(8):
                p, q = pts[i], pts[(i + 1) % 8]
                d.poly([q, p, (p[0], y - .08, p[2]), (q[0], y - .08, q[2])], mat)
        emblem(golds, .56, m, y - .135, z, .04)
        h = s * .13
        golds.lathe([(0, 0), (.022, .02), (.03, .1), (.02, .16), (.02, .95), (.03, 1.01), (.022, 1.09), (0, 1.11)], 8, "gold", h, y - .17, FLOOR + 1.15)
        for k in (1.3, 2.08):
            golds.box(h - .014, y - .16, FLOOR + k, h + .014, y - .05, FLOOR + k + .035, "gold", 0, "k")
            golds.box(h - .014, y + .12, FLOOR + k, h + .014, y + .2, FLOOR + k + .035, "gold", 0, "f")
        golds.box(h - .02, y + .19, FLOOR + 1.15, h + .02, y + .23, FLOOR + 2.26, "gold", .01)
    golds = house_gold

# steps
trims.at = front()
for i in range(3):
    o = .38 * (2 - i)
    trims.box(-6.75 - o, -6.45 - o, .15 * i, 6.75 + o, TY, .15 * (i + 1), "trim", .035, "kb")

# columns and balcony
CAP = 4.05
column = [[(.40, .5), (.44, .53), (.45, .58), (.43, .63), (.38, .66), (.39, .71), (.36, .76), (.345, 1.4), (.335, 2.2), (.32, 3.), (.30, CAP - .42), (.33, CAP - .4), (.335, CAP - .36), (.305, CAP - .33), (.31, CAP - .24), (.36, CAP - .16), (.43, CAP - .1)],
          [(.42, .5), (.44, .6), (.36, .76), (.335, 2.2), (.30, CAP - .4), (.31, CAP - .24), (.43, CAP - .1)], [(.36, .5), (.3, CAP - .1)]][LOD]
for x in (-5.55, -2.95, 2.95, 5.55):
    b = trims
    t.at = front(x, -5.6)
    t.box(-.52, -.52, FLOOR, .52, .52, FLOOR + .46, "marble", .03, "b")
    golds.at = t.at
    if LOD < 2:
        golds.box(-.5, -.5, FLOOR + .455, .5, .5, FLOOR + .52, "gold", .02, "b")
    b.at = t.at
    b.lathe([(r, h + FLOOR) for r, h in column], 28, "trim")
    b.box(-.47, -.47, FLOOR + CAP - .1, .47, .47, FLOOR + CAP + .04, "trim", .025, "t")
trims.at = front()
B0 = FLOOR + CAP + .04
slab = [(-6.45, TY), (-6.45, -6.2), (6.45, -6.2), (6.45, TY)]
trims.mould([[(-.2, B0), (-.2, B0 + .0001), (0, B0), (0, B0 + .3), (.05, B0 + .34), (.05, B0 + .44), (.12, B0 + .52), (.16, B0 + .56), (.16, B0 + .74), (.12, B0 + .78), (-.3, B0 + .78)],
             [(0, B0), (0, B0 + .34), (.16, B0 + .56), (.16, B0 + .78), (-.3, B0 + .78)], [(0, B0), (.1, B0 + .78), (-.3, B0 + .78)]][LOD], slab, "trim")
trims.poly([(-6.45, TY, B0), (6.45, TY, B0), (6.45, -6.2, B0), (-6.45, -6.2, B0)], "trim")
DECK = B0 + .78
trims.poly([(-6.2, -5.95, DECK), (6.2, -5.95, DECK), (6.2, TY, DECK), (-6.2, TY, DECK)], "trim")


def spots(points, z):
    """Small lamps in the ceiling with gold rings."""
    if LOD:
        return
    for x, y in points:
        golds.at = front()
        for r0, r1, mat, h in ((.1, .15, "gold", .012), (0, .1, "light", .006)):
            k = 10
            ring = lambda r: [(x + r * math.sin(2 * math.pi * i / k), y + r * math.cos(2 * math.pi * i / k), z - h) for i in range(k)]
            a, b = ring(r0), ring(r1)
            for i in range(k):
                j = (i + 1) % k
                if r0:
                    golds.poly([a[i], b[i], b[j], a[j]], mat)
                else:
                    golds.poly([(x, y, z - h), b[i], b[j]], mat)


spots([(x, y) for x in (-4.25, -1.4, 1.4, 4.25) for y in (-3.4, -5.)], B0)


def railing(path, z, gap=.135):
    """Gold railing: posts at the corners, slim square bars, round top rail."""
    g = golds
    for p, q in zip(path, path[1:]):
        p, q = np.array(p, float), np.array(q, float)
        long = np.linalg.norm(q - p)
        way = (q - p) / long
        g.at = lambda u, d, h, p=p, w=way: (p[0] + w[0] * u - w[1] * d, p[1] + w[1] * u + w[0] * d, h)
        g.box(0, -.055, z + 1.0, long, .055, z + 1.09, "gold", .025, "lr")
        g.box(0, -.03, z + .1, long, .03, z + .15, "gold", .01, "lr")
        if LOD == 0:
            g.box(0, -.025, z + .84, long, .025, z + .88, "gold", 0, "lr")
        k = max(2, int(long / (gap * (1, 2, 4)[LOD])))
        wide = (.018, .024, .04)[LOD]
        for i in range(1, k):
            u = long * i / k
            if LOD:
                g.quad(u - wide, z + .15, u + wide, z + 1., 0, "gold")
                g.poly([(u + wide, .004, z + .15), (u - wide, .004, z + .15), (u - wide, .004, z + 1.), (u + wide, .004, z + 1.)], "gold")
            else:
                g.box(u - wide, -wide, z + .15, u + wide, wide, z + 1., "gold", 0, "tb")
        for i in range(int(long / 2.4) + 1):
            u = long * i / max(1, int(long / 2.4))
            g.box(u - .05, -.05, z, u + .05, .05, z + 1.12, "gold", .015, "b")
            if LOD == 0:
                g.lathe([(.05, 0), (.07, .03), (.07, .07), (.035, .12), (0, .14)], 8, "gold", u, 0, z + 1.12)


railing([(-6.3, TY), (-6.3, -6.05), (6.3, -6.05), (6.3, TY)], DECK)

# balcony on the right with stone supports
trims.at = front()
R0, R1, RD, RZ = 9.95, 17.6, -1.45, UP - .28
trims.mould([[(0, RZ), (0, RZ + .12), (.05, RZ + .17), (.05, RZ + .3), (.09, RZ + .33), (.09, RZ + .4), (-.2, RZ + .4)], [(0, RZ), (.09, RZ + .3), (.09, RZ + .4), (-.2, RZ + .4)], [(0, RZ), (0, RZ + .4), (-.2, RZ + .4)]][LOD],
            [(R0, 0), (R0, RD), (R1, RD), (R1, 0)], "trim")
trims.poly([(R0, 0, RZ), (R1, 0, RZ), (R1, RD, RZ), (R0, RD, RZ)], "trim")
trims.poly([(R0, RD, RZ + .4), (R1, RD, RZ + .4), (R1, 0, RZ + .4), (R0, 0, RZ + .4)], "trim")
if LOD < 2:
    for x in (R0 + .25, 12.1, 15., R1 - .25):              # curved supports
        side = [(0, 0), (-1., 0), (-1., -.12), (-.86, -.16), (-.72, -.3), (-.42, -.4), (-.26, -.6), (-.2, -.8), (0, -.86)]
        a, b = x - .13, x + .13
        trims.poly([(b, y, RZ + z) for y, z in side], "trim")
        trims.poly([(a, y, RZ + z) for y, z in reversed(side)], "trim")
        for (y0, h0), (y1, h1) in zip(side[1:], side[2:]):
            trims.poly([(b, y0, RZ + h0), (a, y0, RZ + h0), (a, y1, RZ + h1), (b, y1, RZ + h1)], "trim")
railing([(R0 + .12, 0), (R0 + .12, RD + .12), (R1 - .12, RD + .12), (R1 - .12, 0)], RZ + .4)
spots([(x, -.75) for x in (11., 13.55, 16.4)], RZ)

# ------------------------------------------------------------------ car porch
P0, P1, PY, PZ = -31., -15.6, -10.5, 4.35             # ends left of the marble panel, so its lion is never hidden
edge = [(P0, 0), (P0, PY), (P1 - 2.6, PY), (P1, PY + 3.4), (P1, 0)]
porch.at = front()
porch.mould([[(-.25, PZ), (-.25, PZ + .001), (0, PZ), (0, PZ + .5), (.05, PZ + .54), (.05, PZ + .64), (.13, PZ + .74), (.17, PZ + .77), (.17, PZ + .95), (.13, PZ + .99), (-.9, PZ + .99)],
             [(0, PZ), (0, PZ + .55), (.17, PZ + .77), (.17, PZ + .99), (-.9, PZ + .99)], [(0, PZ), (.12, PZ + .99), (-.9, PZ + .99)]][LOD], edge, "trim")
porch.poly([(x, y, PZ) for x, y in edge][::-1], "trim")
porch.poly([(P0 + .9, 0, PZ + .72), (P0 + .9, PY + .9, PZ + .72), (P1 - 3, PY + .9, PZ + .72), (P1 - .9, PY + 3.7, PZ + .72), (P1 - .9, 0, PZ + .72)], "trim")


def pillar(x, y):
    p = porch
    p.at = front(x, y)
    p.box(-.56, -.56, 0, .56, .56, .32, "trim", .035, "bt")
    square = [(-.47, .47), (-.47, -.47), (.47, -.47), (.47, .47)]
    if LOD < 2:
        p.mould([(.09, .32), (.09, .4), (.03, .47), (0, .5)], square, "trim", True)
        p.mould([(0, PZ - .5), (.03, PZ - .48), (.03, PZ - .4), (0, PZ - .38), (0, PZ - .26), (.05, PZ - .2), (.11, PZ - .12), (.11, PZ)] if LOD == 0 else [(0, PZ - .3), (.11, PZ - .12), (.11, PZ)], square, "trim", True)
    p.box(-.47, -.47, .32 if LOD == 2 else .5, .47, .47, PZ - (.5 if LOD == 0 else .3 if LOD == 1 else 0), "stone", .03, "tb")


for x in (-30.2, -25.2, -20.0):
    pillar(x, PY + .8)
pillar(-16.7, PY + 4.1), pillar(-30.2, PY + 5.9), pillar(-30.2, -1.1)
spots([(x, y) for x in (-28, -23.5, -19) for y in (-7.8, -3.4)], PZ)


# ------------------------------------------------------------------ plants
def hedge(path, z, wide=.75, high=.62, spill=0):
    """Clipped hedge: a rounded strip pushed in and out so it looks leafy, with loose leaves on top."""
    p = plants
    cell = (.3, .8, 3)[LOD]
    shape = [(0, -spill), (-.06, .1), (.0, high * .75), (.16, high), (wide - .16, high), (wide, high * .75), (wide + .04, 0)] if LOD < 2 else [(0, -spill), (0, high), (wide, high), (wide, 0)]
    line, side = [], []
    for a, b in zip(path, path[1:]):
        a, b = np.array(a, float), np.array(b, float)
        k = max(1, int(np.linalg.norm(b - a) / cell))
        w = (b - a) / np.linalg.norm(b - a)
        for i in range(k + (b is path[-1] or tuple(b) == tuple(path[-1]))):
            line.append(a + (b - a) * i / k)
            side.append(np.array([-w[1], w[0]]))
    rows = []
    for c, s in zip(line, side):
        bump = rng.normal(0, .035 if LOD == 0 else 0, (len(shape), 3))
        rows.append([(c[0] + s[0] * o + e[0], c[1] + s[1] * o + e[1], z + h + e[2] - (rng.random() * spill * .6 if k == 0 else 0)) for k, ((o, h), e) in enumerate(zip(shape, bump))])
    p.at = front()
    for a, b in zip(rows, rows[1:]):
        for k in range(len(shape) - 1):
            p.poly([a[k], b[k], b[k + 1], a[k + 1]], "hedge")
    p.poly(rows[0][::1], "hedge"), p.poly(rows[-1][::-1], "hedge")
    if LOD == 0:
        for r in rows:
            for _ in range(3):
                c = np.array(r[rng.integers(1, len(shape) - 1)]) + rng.normal(0, .05, 3)
                w, h = rng.normal(0, 1, 3), rng.normal(0, 1, 3)
                w, h = w / np.linalg.norm(w) * .09, h / np.linalg.norm(h) * .09
                p.poly([tuple(c), tuple(c + w + (0, 0, .05)), tuple(c + h + (0, 0, .09))], "leaf")
                p.poly([tuple(c), tuple(c + h + (0, 0, .09)), tuple(c + w + (0, 0, .05))], "leaf")


hedge([(P0 + .02, -.2), (P0 + .02, PY + .02), (P1 - 2.6, PY + .02), (P1 - .02, PY + 3.4), (P1 - .02, -.2)], PZ + .95, .72, .5, .16)


def pot(x, y, z=0, s=1., tall=1.5):
    """Gold pot with a small palm."""
    p = plants
    p.at = front(x, y)
    p.lathe([(.2 * s, 0), (.24 * s, .03), (.22 * s, .08), (.27 * s, .3 * s), (.33 * s, .52 * s), (.38 * s, .6 * s), (.38 * s, .66 * s), (.32 * s, .66 * s), (.3 * s, .58 * s), (0, .58 * s)], 16, "gold", 0, 0, z)
    n = (13, 8, 5)[LOD]
    for i in range(n):
        a = 2.4 * i
        reach, up, w = s * (.55 + .35 * ((i * 7) % 5) / 4), tall * s * (1 - .35 * ((i * 3) % 4) / 3), .075 * s * (1, 1.6, 2.4)[LOD]
        c, q = math.cos(a), math.sin(a)
        k = (5, 3, 2)[LOD]
        mid = [(reach * (j / k) ** 1.4, z + .56 * s + up * math.sin(min(1, j / k * 1.15) * math.pi * .56) - (.25 * s if j == k else 0)) for j in range(k + 1)]
        for j in range(k):
            (r0, h0), (r1, h1) = mid[j], mid[j + 1]
            w0, w1 = w * math.sin(math.pi * (.25 + .75 * j / k)), w * math.sin(math.pi * (.25 + .75 * (j + 1) / k))
            v = [(c * r0 - q * w0, q * r0 + c * w0, h0), (c * r0 + q * w0, q * r0 - c * w0, h0), (c * r1 + q * w1, q * r1 - c * w1, h1), (c * r1 - q * w1, q * r1 + c * w1, h1)]
            p.poly(v, "leaf"), p.poly(v[::-1], "leaf")


for x in (-4.25, 4.25):
    pot(x, -3.0, FLOOR, 1.15, 1.6)
for x, y in ((-6.9, -1.4), (6.9, -1.4), (9.2, -1.3), (17.4, -.65), (-15.4, -.7), (-19.1, -.7)):
    pot(x, y, 0, 1.05, 1.5)
hedge([(AX + .3, AY - 1.0), (X1 - .3, AY - 1.0)], 0, .8, .7)
hedge([(-13.7, -.95), (-10.2, -.95)], 0, .7, .6)

# lion head on a marble stand, right of the entrance
data = np.load(LION)
key = ("8000", "1200", "100")[LOD]
t.at = front(11.0, -2.6)
t.box(-.75, -.6, 0, .75, .6, .16, "marble", .03, "b")
t.box(-.6, -.45, .16, .6, .45, 1.0, "marble", .025, "bt")
golds.at = t.at
golds.box(-.68, -.53, 1.0, .68, .53, 1.12, "gold", .03)
V, F3 = data[f"v{key}"], data[f"f{key}"]
if LOD == 0:                                           # about 3,500 triangles are plenty at this size
    me = bpy.data.meshes.new("statue")
    me.from_pydata(V.tolist(), [], F3.tolist())
    o = bpy.data.objects.new("statue", me)
    bpy.context.scene.collection.objects.link(o)
    o.modifiers.new("fewer", "DECIMATE").ratio = .44
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    V, F3 = [tuple(v.co) for v in me.vertices], np.array([p.vertices for p in me.polygons])
    bpy.data.objects.remove(o)
for f in F3.tolist():
    golds.poly([(V[i][0] * 1.75, V[i][1] * 1.3 + .2, V[i][2] * 1.75 + 2.0) for i in f], "gold")
golds.box(-.42, -.02, 1.12, .42, .3, 1.95, "gold", .03, "bt")


def lantern(at, u, z, s=1.):
    if LOD == 2:
        return
    g = golds
    g.at = at
    if LOD == 0:
        g.box(u - .06 * s, -.03, z + .1 * s, u + .06 * s, 0, z + .5 * s, "gold", .012, "k")
        g.box(u - .015, -.2 * s, z + .52 * s, u + .015, 0, z + .55 * s, "gold", 0, "k")
    q = math.pi / 4
    g.lathe([(.07 * s, 0), (.1 * s, .04 * s)], 4, "gold", u, -.2 * s, z, q)
    g.lathe([(.09 * s, .04 * s), (.12 * s, .4 * s)], 4, "light", u, -.2 * s, z, q)
    g.lathe([(.16 * s, .4 * s), (.15 * s, .44 * s), (.05 * s, .54 * s), (.02 * s, .6 * s), (0, .64 * s)], 4, "gold", u, -.2 * s, z, q)
    if LOD == 0:
        for i in range(4):
            a = q + i * math.pi / 2
            x, y = math.sin(a), -math.cos(a)
            g.poly([(u + x * .095 * s - .012, -.2 * s + y * .095 * s - .004, z + .04 * s), (u + x * .095 * s + .012, -.2 * s + y * .095 * s - .004, z + .04 * s), (u + x * .125 * s + .012, -.2 * s + y * .125 * s - .004, z + .4 * s), (u + x * .125 * s - .012, -.2 * s + y * .125 * s - .004, z + .4 * s)], "gold")


for u in (-3.35, 3.35):
    lantern(front(0, TY), u, FLOOR + 2.1, 1.25)
for u in (-6.75, 6.75):
    lantern(front(0, SY), u * 1.36, 2.3, 1.1)
for x in (-30.2, -25.2, -20.0):
    lantern(front(x, PY + .8 - .47), 0, 2.4, 1.1)
lantern(F, 12.25, 2.3), lantern(F, 14.85, 2.3), lantern(F, -18.8, 2.3), lantern(F, -16.2, 2.3)

# wooden beams on the roof, right
w = windows
w.at = front()
if LOD < 2:
    for i in range((15, 8)[LOD]):
        x = 10.4 + i * (.5, .94)[LOD]
        w.box(x, .5, WING + .78, x + .13, 4.6, WING + .98, "wood", .015)
for y in (.95, 4.1):
    w.box(10.1, y, WING + .58, 17.7, y + .16, WING + .78, "wood", .015)
    for x in (10.5, 13.9, 17.2):
        w.box(x, y, WING, x + .16, y + .16, WING + .58, "wood", 0, "tb")

# ------------------------------------------------------------------ finish
objects = [o for o in (p.finish() for p in (walls, trims, windows, golds, doors, porch, plants, tower, *(p for p, _ in moving.values()))) if o]
for o in objects:                                          # doors turn around their hinge
    if o.name in moving:
        hinge = moving[o.name][1]
        o.data.transform(Matrix.Translation([-q for q in hinge]))
        o.location = hinge
for o in objects:
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(50))
    if o.name == "plants":
        continue
    m = o.modifiers.new("round", "WEIGHTED_NORMAL")
    m.keep_sharp, m.weight = True, 80
    bpy.ops.object.convert(target="MESH")
report = {}
for o in objects:
    o.data.calc_loop_triangles()
    report[o.name] = len(o.data.loop_triangles)
report["all"] = sum(report.values())
print(json.dumps(report))
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(f"{OUT}/mansion_lod{LOD}.blend"))
bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.gltf(filepath=os.path.abspath(f"{OUT}/mansion_lod{LOD}.glb"), use_selection=True)
