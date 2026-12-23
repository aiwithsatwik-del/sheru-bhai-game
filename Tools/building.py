"""Building blocks for models made by code: walls with holes, mouldings, round shapes, soft shapes and the lion emblem.

Used by build_mansion_inside.py. Metres, Z up. Needs: pip install bpy numpy
"""
import json
import math
import os

import bpy
import bmesh  # only exists after bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LOD = 0
WHITE = (1, 1, 1)
COLOURS, TILE, MATS = {}, {}, {}


def materials(colours, tile):
    """colours: name to (base colour, metallic, roughness, glow). tile: metres in one texture repeat."""
    COLOURS.update(colours)
    TILE.update(tile)
    for name, (colour, metal, rough, glow) in colours.items():
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        p = m.node_tree.nodes["Principled BSDF"]
        p.inputs["Base Color"].default_value = (*colour, 1)
        p.inputs["Metallic"].default_value = metal
        p.inputs["Roughness"].default_value = rough
        if glow:
            p.inputs["Emission Color"].default_value = (*colour, 1)
            p.inputs["Emission Strength"].default_value = glow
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
        self.name, self.v, self.f, self.m, self.uv, self.tints, self.tint, self.at = name, [], [], [], [], [], WHITE, front()

    def poly(self, points, mat, uv=None):
        i = len(self.v)
        self.v += [self.at(*p) for p in points]
        self.f.append(tuple(range(i, i + len(points))))
        self.m.append(mat)
        self.uv.append(uv)
        self.tints.append(self.tint)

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
            if not deep:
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


    def puff(self, u0, d0, z0, u1, d1, z1, mat, r=.06, bulge=0., fine=True):
        """Soft block with round edges: cushions, mattresses, car bodies. bulge pushes the middle of each side out."""
        half = np.array([u1 - u0, d1 - d0, z1 - z0]) / 2
        mid = np.array([u1 + u0, d1 + d0, z1 + z0]) / 2
        r = min(r, *(half * .98))
        inner = half - r
        for axis in range(3):
            a, b = [i for i in range(3) if i != axis]
            rows = [[-half[i], -inner[i], *([0] if fine else []), inner[i], half[i]] for i in (a, b)]
            for side in (-1, 1):
                def point(p, q):
                    v = np.zeros(3)
                    v[axis], v[a], v[b] = side * half[axis], p, q
                    core = np.clip(v, -inner, inner)
                    out = v - core
                    v = core + out / np.linalg.norm(out) * r
                    v[axis] += side * bulge * (1 - (p / half[a]) ** 2) * (1 - (q / half[b]) ** 2)
                    return tuple(mid + v)
                flip = (side > 0) == (axis == 1)
                for p, P in zip(rows[0], rows[0][1:]):
                    for q, Q in zip(rows[1], rows[1][1:]):
                        f = [point(p, q), point(P, q), point(P, Q), point(p, Q)]
                        self.poly(f[::-1] if flip else f, mat)

    def panel(self, u0, z0, u1, z1, mat, wide=.05, high=.025, d=0.):
        """Raised frame on a wall with clean corners."""
        steps = [(0, 0), (.25, 1), (.7, .75), (1, 0)]
        for (i0, h0), (i1, h1) in zip(steps, steps[1:]):
            def ring(i, h):
                w = i * wide
                return [(u0 + w, d - h * high, z0 + w), (u1 - w, d - h * high, z0 + w), (u1 - w, d - h * high, z1 - w), (u0 + w, d - h * high, z1 - w)]
            a, b = ring(i0, h0), ring(i1, h1)
            for i in range(4):
                j = (i + 1) % 4
                self.poly([a[i], a[j], b[j], b[i]], mat)

    def tube(self, points, r, mat, sides=6):
        """Round bar along a line of points."""
        points = [np.array(p, float) for p in points]
        rings = []
        for i, p in enumerate(points):
            t = points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]
            t /= np.linalg.norm(t)
            side = np.cross(t, (0, 0, 1) if abs(t[2]) < .9 else (0, 1, 0))
            side /= np.linalg.norm(side)
            up = np.cross(side, t)
            rings.append([tuple(p + r * (math.cos(2 * math.pi * k / sides) * side + math.sin(2 * math.pi * k / sides) * up)) for k in range(sides)])
        for a, b in zip(rings, rings[1:]):
            for k in range(sides):
                j = (k + 1) % sides
                self.poly([a[j], a[k], b[k], b[j]], mat)
        self.poly(rings[0], mat), self.poly(rings[-1][::-1], mat)

    def hoop(self, u, d, z, big, small, mat, sides=24, round_=6):
        """Flat ring lying level, for chandeliers."""
        for i in range(sides):
            for k in range(round_):
                def p(i, k):
                    a, b = 2 * math.pi * i / sides, 2 * math.pi * k / round_
                    return (u + (big + small * math.cos(b)) * math.cos(a), d + (big + small * math.cos(b)) * math.sin(a), z + small * math.sin(b))
                self.poly([p(i, k), p(i + 1, k), p(i + 1, k + 1), p(i, k + 1)], mat)

    def solid(self, outline, z0, z1, mat, top=None):
        """Upright block from an outline of (u, d) points, counter-clockwise from above."""
        n = len(outline)
        for i in range(n):
            (a, b), (c, e) = outline[i], outline[(i + 1) % n]
            self.poly([(a, b, z0), (c, e, z0), (c, e, z1), (a, b, z1)], mat)
        self.poly([(u, d, z1) for u, d in outline], top or mat)
        self.poly([(u, d, z0) for u, d in outline[::-1]], mat)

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
        shade = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER").data
        for poly, tint in zip(me.polygons, self.tints):
            for li in poly.loop_indices:
                shade[li].color = (*tint, 1)
        b = bmesh.new()
        b.from_mesh(me)
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=2e-4)
        bmesh.ops.dissolve_degenerate(b, edges=b.edges, dist=1e-4)
        b.to_mesh(me)
        b.free()
        o = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(o)
        return o


def emblem(part, size, u, d, z, thick=.09):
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
