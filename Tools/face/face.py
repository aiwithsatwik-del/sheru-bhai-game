"""Give a rigged character a face that can talk.

Usage:  python Tools/face/face.py Art/Rig/sheru_face.json
        python Tools/face/face.py Art/Rig/sheru_face.json OUT_DIR      (try it without touching Art)

Run it after Tools/rig_biped.py. It reads NAME_rigged.blend and writes the .blend, .fbx and .glb again, and paints
small mouth colours into an empty corner of the texture. The skeleton does not change: the face is made
of blend shapes, so every body clip still fits.

It cuts the lips open along the painted mouth line and adds the inside of the mouth, teeth and tongue. Shapes:
  jaw_open mouth_wide mouth_round mouth_bite smile sad blink_left blink_right brow_up brow_down

Places are in Blender metres (front is -Y, Z up). The mouth line is [angle, height]: the angle goes round the
upright axis at "axis", 0 is straight ahead and plus is the character's left. Tools/face/unwrap.py draws the
face that way, so the line can be read from the picture. Eyes are [x, height] as seen from the front.
Needs: pip install bpy numpy scipy pillow
"""
import json
import os
import sys
import tempfile

import bpy                 # first: it brings bmesh and mathutils
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import spsolve

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SHAPES = ["jaw_open", "mouth_wide", "mouth_round", "mouth_bite", "smile", "sad", "blink_left", "blink_right", "brow_up", "brow_down"]
ease = lambda t: (lambda c: c * c * (3 - 2 * c))(np.clip(t, 0, 1))


class Face:
    def __init__(self, d):
        self.d, self.axis = d, np.array(d["axis"])
        self.line = np.array(d["mouth"], float)
        self.corner = (self.line[0, 0], self.line[-1, 0])
        self.size = d.get("size", 1)

    def polar(self, p):
        q = p[:, :2] - self.axis
        return np.degrees(np.arctan2(q[:, 0], -q[:, 1])), np.hypot(q[:, 0], q[:, 1]), p[:, 2]

    def place(self, a, r, z):
        a = np.radians(a)
        return np.stack([self.axis[0] + np.sin(a) * r, self.axis[1] - np.cos(a) * r, z], -1)

    def mouth(self, a):
        return np.interp(a, self.line[:, 0], self.line[:, 1])

    def share(self, a):
        """0 in the middle of the mouth, 1 at its corners."""
        return np.where(a < 0, a / self.corner[0], a / self.corner[1])

    def surface(self, tree):
        """Radius of the face for each angle and height, looking in from outside."""
        A, Z = np.linspace(-130, 130, 131), np.linspace(self.line[:, 1].min() - .07, self.line[:, 1].max() + .07, 71)
        R = np.full((len(A), len(Z)), np.nan)
        for i, a in enumerate(A):
            out = Vector(self.place(a, 1, 0) - self.place(a, 0, 0))
            for j, z in enumerate(Z):
                hit = tree.ray_cast(Vector((*self.axis, z)) + out * .4, -out, .4)[0]
                if hit:
                    R[i, j] = (hit - Vector((*self.axis, z))).length
        R = np.where(np.isnan(R), np.nanmedian(R), R)
        self.A, self.Z, self.R = A, Z, gaussian_filter(R, 1.2)

    def radius(self, a, z):
        x, y = np.interp(a, self.A, np.arange(len(self.A))), np.interp(z, self.Z, np.arange(len(self.Z)))
        i, j = np.minimum(x.astype(int), len(self.A) - 2), np.minimum(y.astype(int), len(self.Z) - 2)
        x, y, R = x - i, y - j, self.R
        return (R[i, j] * (1 - x) + R[i + 1, j] * x) * (1 - y) + (R[i, j + 1] * (1 - x) + R[i + 1, j + 1] * x) * y


def tree_of(me):
    return BVHTree.FromPolygons([v.co for v in me.vertices], [p.vertices[:] for p in me.polygons])


def co_of(me):
    p = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", p)
    return p.reshape(-1, 3)


def lighten(ob, face, target):
    """Takes triangles from the back of the hair and clothes, where nobody looks, to pay for the mouth."""
    me = ob.data
    now = sum(len(p.vertices) - 2 for p in me.polygons)
    if target >= now:
        return
    p = co_of(me)
    g = ob.vertex_groups.new(name="_less")
    back = np.nonzero((p[:, 1] > face.d.get("lighten_behind", .06)) & (p[:, 2] > face.d.get("lighten_above", 0)))[0]
    g.add(back.tolist(), 1, "REPLACE")
    m = ob.modifiers.new("less", "DECIMATE")
    m.ratio, m.vertex_group, m.use_collapse_triangulate = target / now, g.name, True
    bpy.context.view_layer.objects.active = ob
    while ob.modifiers[0] != m:
        bpy.ops.object.modifier_move_up(modifier=m.name)
    bpy.ops.object.modifier_apply(modifier=m.name)
    ob.vertex_groups.remove(ob.vertex_groups["_less"])
    bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
    print(ob.name, "lightened", now, "to", sum(len(q.vertices) - 2 for q in ob.data.polygons))


def outer(face, tree, p, slack=.004):
    """Which points lie on the outside of the face, not inside a nostril or behind hair."""
    a, r, z = face.polar(p)
    ok = np.zeros(len(p), bool)
    for i in np.nonzero(np.abs(a) < 125)[0]:
        out = Vector(face.place(a[i], 1, 0) - face.place(a[i], 0, 0))
        hit = tree.ray_cast(Vector((*face.axis, z[i])) + out * .4, -out, .4)[0]
        ok[i] = hit is not None and (hit - Vector(p[i])).length < slack
    return ok


def finer(bm, inside, longest):
    """Splits long edges where the skin has to stretch."""
    for _ in range(3):
        e = [e for e in bm.edges if e.calc_length() > longest and (inside(e.verts[0]) or inside(e.verts[1]))]
        if not e:
            return
        bmesh.ops.subdivide_edges(bm, edges=e, cuts=1)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])


def pieces(bm):
    """The loose pieces of a mesh."""
    seen, out = set(), []
    for v in bm.verts:
        if v in seen:
            continue
        piece, todo = [], [v]
        seen.add(v)
        while todo:
            w = todo.pop()
            piece.append(w)
            for e in w.link_edges:
                o = e.other_vert(w)
                if o not in seen:
                    seen.add(o)
                    todo.append(o)
        out.append(piece)
    return out


def swap_head(ob, close, top):
    """Gives a lighter version the head of the close one. A coarse face cannot be cut cleanly."""
    def head(bm):
        return max((p for p in pieces(bm) if max(v.co.z for v in p) > top), key=len)
    for o, keep in ((ob, False), (close, True)):
        bm = bmesh.new()
        bm.from_mesh(o.data)
        h = set(head(bm))
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if (v in h) != keep], context="VERTS")
        bm.to_mesh(o.data)
        bm.free()
    bpy.ops.object.select_all(action="DESELECT")
    close.select_set(True)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.join()


def level(bm, inside, times):
    """Evens out the depth of a place. Only front to back, so the picture on the skin stays where it is."""
    todo = [v for v in bm.verts if inside(v)]
    for _ in range(times):
        new = [sum(e.other_vert(v).co.y for e in v.link_edges) / len(v.link_edges) for v in todo]
        for v, y in zip(todo, new):
            v.co.y += (y - v.co.y) * .5


def heal(bm, face, deep):
    """Closes a mouth that was modelled as a groove, so that every mouth can be cut the same way."""
    lo, hi = face.corner
    a, r, z = face.polar(np.array([v.co for v in bm.verts]))
    line, reach = face.mouth(a), .016 * face.size
    under, over = face.radius(a, line - reach), face.radius(a, line + reach)
    lips = under + (over - under) * np.clip((z - line) / reach / 2 + .5, 0, 1)
    near = (np.abs(z - line) < reach) & (a > lo - 27) & (a < hi + 27) & (r > lips - .10 * face.size)
    low = near & (lips - r > deep)
    bm.verts.ensure_lookup_table()
    pit = {bm.verts[i] for i in np.nonzero(low)[0]}
    gone = [f for f in bm.faces if any(v in pit for v in f.verts)]
    rim = {v for f in gone for v in f.verts}
    uv = bm.loops.layers.uv.active
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in rim if v.is_valid and not v.link_faces], context="VERTS")
    edges = {e for e in bm.edges if e.is_boundary and e.verts[0] in rim and e.verts[1] in rim}
    rings, left = [], set(edges)
    while left:                                        # follow the open edges round each hole
        e = left.pop()
        ring = [e.verts[0], e.verts[1]]
        while ring[-1] is not ring[0]:
            step = [k for k in ring[-1].link_edges if k in left]
            if not step:
                break
            left.discard(step[0])
            ring.append(step[0].other_vert(ring[-1]))
        if ring[-1] is ring[0]:
            rings.append(ring[:-1])
    rings.sort(key=len, reverse=True)
    ang = lambda v: face.polar(np.array([v.co]))[0][0]
    made = []
    for ring in rings:
        i = min(range(len(ring)), key=lambda i: ang(ring[i]))
        ring = ring[i:] + ring[:i]
        j = max(range(len(ring)), key=lambda i: ang(ring[i]))
        one, two = ring[:j + 1], [ring[0]] + ring[:j - 1:-1]
        i = k = 0
        while i < len(one) - 1 or k < len(two) - 1:    # zip the upper and the lower edge together
            first = k == len(two) - 1 or (i < len(one) - 1 and ang(one[i + 1]) <= ang(two[k + 1]))
            t = (one[i], one[i + 1], two[k]) if first else (one[i], two[k + 1], two[k])
            i, k = (i + 1, k) if first else (i, k + 1)
            if len(set(t)) == 3 and not bm.faces.get(t):
                made.append(bm.faces.new(t))
    for f in made:
        f.smooth = True
        f.normal_update()
        m = f.calc_center_median()
        if f.normal.dot(Vector((m.x - face.axis[0], m.y - face.axis[1], 0))) < 0:
            f.normal_flip()
        for l in f.loops:
            other = [k for k in l.vert.link_loops if k.face not in made]
            if other:
                l[uv].uv = other[0][uv].uv
    print("  groove closed: faces out", len(gone), "in", len(made), "rings", [len(r) for r in rings])


def engrave(bm, G, A, inside):
    """Puts points and edges exactly on the line where G is zero. Returns the points on it."""
    for e in bm.edges:                                 # a cut very close to a point goes through that point
        v, w = e.verts
        if v in G and w in G and G[v] * G[w] < 0:
            t = G[v] / (G[v] - G[w])
            if min(t, 1 - t) * e.calc_length() < .0006:
                G[v if t < .5 else w] = 0.
    on = {v for v in G if G[v] == 0 and inside(A[v])}
    for e in list(bm.edges):
        v, w = e.verts
        if v not in G or w not in G or G[v] * G[w] >= 0:
            continue
        t = G[v] / (G[v] - G[w])
        if not inside(A[v] + (A[w] - A[v]) * t):
            continue
        n = bmesh.utils.edge_split(e, v, t)[1]
        on.add(n)
    for f in list({f for v in on for f in v.link_faces}):
        k = [v for v in f.verts if v in on]
        if len(k) == 2 and not any(e.other_vert(k[0]) is k[1] for e in k[0].link_edges):
            bmesh.utils.face_split(f, *k)
    bmesh.ops.remove_doubles(bm, verts=list(on), dist=.0007)
    on = {v for v in on if v.is_valid}
    return on


def cut(bm, face, tree, lod):
    """Opens the skin along the mouth line. Returns pairs (upper, lower) from corner to corner."""
    lo, hi = face.corner
    bm.verts.index_update()
    p = np.array([v.co for v in bm.verts])
    a, _, z = face.polar(p)
    g = z - face.mouth(a)
    near = np.nonzero((np.abs(g) < .035 * face.size) & (a > lo - 25) & (a < hi + 25))[0]
    near = near[outer(face, tree, p[near], .009)]
    bm.verts.ensure_lookup_table()
    G = {bm.verts[i]: (0. if abs(g[i]) < .0005 else g[i]) for i in near}
    A = {bm.verts[i]: a[i] for i in near}
    inside = lambda t: lo <= t <= hi
    on = engrave(bm, G, A, inside)
    path = [e for e in bm.edges if e.verts[0] in on and e.verts[1] in on]
    link = {}
    for e in path:
        for v in e.verts:
            link.setdefault(v, []).append(e)
    angle = lambda v: face.polar(np.array([v.co]))[0][0]
    # shortest way from the right corner to the left one, inside the biggest connected piece
    groups, seen = [], set()
    for v in link:
        if v not in seen:
            group, todo = [], [v]
            seen.add(v)
            while todo:
                w = todo.pop()
                group.append(w)
                for e in link[w]:
                    o = e.other_vert(w)
                    if o not in seen:
                        seen.add(o)
                        todo.append(o)
            groups.append(group)
    groups.sort(key=len, reverse=True)
    start, goal = min(groups[0], key=angle), max(groups[0], key=angle)
    far, came, todo = {start: 0.}, {}, {start}
    while todo:
        v = min(todo, key=far.get)
        todo.remove(v)
        for e in link[v]:
            o, t = e.other_vert(v), far[v] + e.calc_length()
            if t < far.get(o, 9e9):
                far[o], came[o] = t, v
                todo.add(o)
    chain = [goal]
    while chain[-1] is not start:
        chain.append(came[chain[-1]])
    chain.reverse()
    print("  mouth cut: points", len(chain), "angles", round(angle(start)), round(angle(goal)),
          "other pieces", [(len(g), round(angle(g[0])), [round(c, 3) for c in g[0].co]) for g in groups[1:]], "branches", sum(len(x) > 2 for x in link.values()))
    if max(angle(start) - lo, hi - angle(goal)) > 6:
        print("  WARNING: the cut stops before the corner of the mouth")
    keys = [tuple(v.co) for v in chain]
    edges = [e for u, w in zip(chain, chain[1:]) for e in u.link_edges if e.other_vert(u) is w]
    bmesh.ops.split_edges(bm, edges=edges)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    at = {}
    for v in bm.verts:
        at.setdefault(tuple(v.co), []).append(v)
    pairs = []
    for i, k in enumerate(keys):
        same = [v for v in at[k] if v.link_faces]
        if i in (0, len(keys) - 1):
            pairs.append((same[0], same[0]))
            continue
        assert len(same) == 2, (i, k, len(same), [len(v.link_faces) for v in same])
        same.sort(key=lambda v: -np.mean([f.calc_center_median().z for f in v.link_faces]))
        pairs.append(tuple(same))
    return pairs


def lid_lines(bm, d, tree):
    """Real edges along both eyelids, so a closed eye has a clean border."""
    for eye in d["eyes"].values():
        for line in (np.array(eye["upper"]), np.array(eye["lower"])):
            G, A = {}, {}
            for v in bm.verts:
                x, y, z = v.co
                if y > d["face_front_of"] or not line[0, 0] - .02 < x < line[-1, 0] + .02 or abs(z - line[:, 1].mean()) > .035:
                    continue
                hit = tree.ray_cast(Vector((x, y - .15, z)), Vector((0, 1, 0)), .3)[0]
                if hit is None or hit.y < y - .006:
                    continue
                g = z - np.interp(x, line[:, 0], line[:, 1])
                G[v], A[v] = (0. if abs(g) < .0003 else g), x
            engrave(bm, G, A, lambda t: line[0, 0] <= t <= line[-1, 0])
            bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])


def inside_mouth(bm, face, pairs, spot, lod):
    """Lips, the dark bag behind them, teeth and tongue. Every new point remembers how it follows the lips and jaw."""
    uv, deform = bm.loops.layers.uv.active, bm.verts.layers.deform.active
    head = {k: v for k, v in pairs[len(pairs) // 2][0][deform].items()}
    s, n = face.size, len(pairs)
    follow = {}                                        # new point: (lip point it follows, how much, jaw weight or None)
    x0, y0, half = spot                                # middle and half size of the colour patch, 0 to 1
    at = lambda u, v: (x0 + (u - .5) * 2 * half, y0 + (v - .5) * 2 * half)

    def point(p, src, much, jaw):
        v = bm.verts.new(p)
        for k, w in head.items():
            v[deform][k] = w
        follow[v] = (src, much, jaw)
        return v

    def quad(vs, uvs, toward):
        if len(set(vs)) < 3:
            return
        keep = [i for i, v in enumerate(vs) if v not in vs[:i]]
        f = bm.faces.new([vs[i] for i in keep])
        f.normal_update()
        if f.normal.dot(toward) < 0:
            f.normal_flip()
        f.smooth = True
        look = {vs[i]: uvs[i] for i in keep}
        for l in f.loops:
            l[uv].uv = at(*look[l.vert])

    P = np.array([(u.co + w.co) / 2 for u, w in pairs])
    a, r, z = face.polar(P)
    k = 1 - np.abs(face.share(a)).clip(0, 1) ** 3      # 1 in the middle, 0 at the corners
    rows = []
    for i, (u, w) in enumerate(pairs):
        if i in (0, n - 1):
            rows.append([u] * 7)
            continue
        def q(deep, up, aa=1.):                        # behind the skin at its own height too, for a chin that slopes back
            h = z[i] + up * s * k[i]
            return Vector(face.place(a[i] * aa, max(min(r[i], float(face.radius(a[i], h))) - deep * s, .012 * s), h))
        rows.append([u, point(q(.0035, .0006), u, 1, None), point(q(.012, .012), u, .6, None),
                     point(q(.055, -.009, .7), u, .1, .45),
                     point(q(.012, -.012), w, .6, None), point(q(.0035, -.0006), w, 1, None), w])
    depth = [.0, .22, .6, 1, .6, .22, .0]
    for i in range(n - 1):
        for j in range(6):
            q = [rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]]
            m = sum((v.co for v in q), Vector()) / 4
            mid = Vector(face.place(a[i], r[i] - .008 * s, z[i]))
            toward = (mid - m) if j not in (0, 5) else Vector((0, 0, -1 if j == 0 else 1))
            quad(q, [(.03 + .44 * i / n, .04 + .92 * depth[j]), (.03 + .44 * i / n, .04 + .92 * depth[j + 1]),
                     (.03 + .44 * (i + 1) / n, .04 + .92 * depth[j + 1]), (.03 + .44 * (i + 1) / n, .04 + .92 * depth[j])], toward)
    # teeth stand on a smooth curve behind the lips
    fit = np.polyfit(a, z, 2)
    curve = lambda t: np.polyval(fit, t)
    rad = lambda t, h=0.: min(np.interp(t, a, r), float(face.radius(t, curve(t) + h)))
    width = face.corner[1] - face.corner[0]
    mid = (face.corner[0] + face.corner[1]) / 2
    lip = lambda t: pairs[int(np.abs(a - t).argmin())]
    teeth = face.d.get("teeth", {})
    fang, small = teeth.get("fang", .013) * s, teeth.get("small", .004) * s
    for side, jaw in ((1, 0.), (-1, 1.)):              # 1: upper, -1: lower
        deep = teeth.get("behind", .013 if side > 0 else .0145) * s
        reach, steps = width * (.42 if side > 0 else .38), (24 if lod == 0 else 10)
        ring = []
        for i in range(steps + 1):
            t = mid + reach * (i / steps * 2 - 1)
            edge = small * (1 if i % 2 else .45) * (1.15 if abs(i / steps - .5) < .2 else .9)
            ring.append([point(Vector(face.place(t, rad(t, h) - deep, curve(t) + h)), lip(t)[0 if side > 0 else 1], .25, jaw)
                         for h in (side * .008 * s if side > 0 else -.011 * s, -edge if side > 0 else edge - .003 * s)])
        for i in range(steps):
            t = mid + reach * ((i + .5) / steps * 2 - 1)
            out = Vector(face.place(t, 1, 0) - face.place(t, 0, 0))
            c = [(.56 + .4 * i / steps, .95), (.56 + .4 * i / steps, .62), (.56 + .4 * (i + 1) / steps, .62), (.56 + .4 * (i + 1) / steps, .95)]
            quad([ring[i][0], ring[i][1], ring[i + 1][1], ring[i + 1][0]], c, out)
        for t in ((-1, 1) if fang else ()):
            t = mid + t * width * (.235 if side > 0 else .185)
            h = (.008 if side > 0 else -.011) * s
            c = Vector(face.place(t, rad(t, h) - deep + .0005 * s, curve(t) + h))
            tip = Vector(face.place(t, rad(t) - deep - .001 * s, curve(t) - side * (fang * (1 if side > 0 else .8) - .003 * s)))
            m = 6 if lod == 0 else 4
            base = [point(c + Vector((np.cos(b) * .0036 * s, np.sin(b) * .0036 * s, 0)), lip(t)[0 if side > 0 else 1], .25, jaw) for b in np.arange(m) / m * 2 * np.pi]
            end = point(tip, lip(t)[0 if side > 0 else 1], .25, jaw)
            for i in range(m):
                q = [base[i], base[(i + 1) % m], end]
                quad(q, [(.6, .95), (.7, .95), (.65, .58)], (q[0].co + q[1].co) / 2 - c)
    # tongue
    front = rad(mid, -.0045 * s)
    nx, ny = (6, 5) if lod == 0 else (4, 3)
    grid = []
    for j in range(ny + 1):
        f = j / ny
        wide = .021 * s * face.d.get("tongue", 1) * (np.sqrt(max(0, 1 - (1 - f * 1.6) ** 2)) if f < .62 else 1) + .002 * s
        grid.append([point(Vector((face.axis[0] + (i / nx * 2 - 1) * wide, face.axis[1] - front + .017 * s + f * .036 * s,
                                   float(curve(mid)) + s * (-.0035 + .007 * np.sin(f * 2.2) - .003 * abs(i / nx * 2 - 1) ** 2 - .0015 * (i == nx // 2)))),
                           lip(mid)[1], .1, 1 - .35 * f) for i in range(nx + 1)])
    for j in range(ny):
        for i in range(nx):
            quad([grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]],
                 [(.56 + .4 * (i + di) / nx, .05 + .4 * (1 - (j + dj) / ny)) for di, dj in ((0, 0), (1, 0), (1, 1), (0, 1))], Vector((0, 0, 1)))
    return follow


def jaw_weights(face, p, edges, chin, upper, lower, skip):
    """1 on the lower lip and chin, 0 on the upper face, smooth in between. The cut keeps the lips apart."""
    a, r, z = face.polar(p)
    lo, hi = face.corner
    g, s, share = z - face.mouth(a), face.size, face.share(a)
    top = np.interp(a, [lo, hi], [face.line[0, 1], face.line[-1, 1]])
    is_up, is_low = np.zeros(len(p), bool), np.zeros(len(p), bool)
    is_up[upper], is_low[lower] = True, True
    d = face.d
    still = ((g > .0002) & (np.abs(share) < 1)) | (z > top + .012 * s) | (np.abs(a) > d.get("jaw_back", 112)) \
        | (z < chin - d.get("throat", .07) * s) | (p[:, 1] > d["hinge"][0]) | is_up
    moves = (((g < 0) & (np.abs(share) < .72) & (z > chin)) | (is_low & (np.abs(share) < .8))) & ~is_up & (np.abs(a) < 100)
    still &= ~moves
    w = np.where(moves, 1., 0.)
    free = np.nonzero(~still & ~moves & ~skip)[0]
    e = edges[~skip[edges].any(1)]
    L = 1 / np.maximum(np.linalg.norm(p[e[:, 0]] - p[e[:, 1]], axis=1), 1e-4)
    W = coo_matrix((np.r_[L, L], (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(len(p),) * 2).tocsr()
    M = (diags(np.asarray(W.sum(1)).ravel() + 1e-9) - W).tocsr()
    x = spsolve(M[free][:, free].tocsc(), -M[free] @ w)
    w[free] = ease(x)
    return w


def rotate_jaw(face, p, w, degrees):
    y, z = face.d["hinge"]
    t = np.radians(degrees) * w                         # opening turns the chin down and back
    dy, dz = p[:, 1] - y, p[:, 2] - z
    q = p.copy()
    q[:, 1] = y + dy * np.cos(t) - dz * np.sin(t)
    q[:, 2] = z + dy * np.sin(t) + dz * np.cos(t)
    return q - p


def blink(face, p, tree, eye, skin):
    """The upper lid slides down over the eye. The eye itself folds away under it."""
    up, low = np.array(eye["upper"]), np.array(eye["lower"])
    brow, bag = eye.get("above", .017), eye.get("below", .006)
    x, z = p[:, 0], p[:, 2]
    inside = (x > up[0, 0]) & (x < up[-1, 0]) & skin
    u, l = np.interp(x, up[:, 0], up[:, 1]), np.interp(x, low[:, 0], low[:, 1])
    meet = l + (u - l) * eye.get("meet", .12)
    t, b = u + brow, l - bag
    new = z.copy()
    k = inside & (z >= u) & (z < t)
    new[k] = (t - (t - z) * (t - meet) / (t - u))[k]
    k = inside & (z < u) & (z > l)
    new[k] = (meet - .0004 * (u - z) / np.maximum(u - l, 1e-5))[k]
    k = inside & (z <= l) & (z > b)
    new[k] = (b + (z - b) * (meet - .0004 - b) / (l - b))[k]
    d = np.zeros_like(p)
    for i in np.nonzero(np.abs(new - z) > 1e-5)[0]:
        here = tree.ray_cast(Vector((x[i], p[i, 1] - .02, z[i])), Vector((0, 1, 0)), .06)[0]
        there = tree.ray_cast(Vector((x[i], p[i, 1] - .02, new[i])), Vector((0, 1, 0)), .06)[0]
        y = p[i, 1] if here is None or there is None else p[i, 1] + np.clip(there.y - here.y, -eye.get("deep", .012), eye.get("deep", .012))
        bulge = eye.get("bulge", .0018) * (1 if z[i] >= u[i] - 1e-6 else .15) * ease((t[i] - z[i]) / brow * 1.6)
        d[i] = (0, y - bulge - p[i, 1], new[i] - z[i])
    return d


def shapes(ob, face, tree, follow, pairs, lod):
    me, d, s = ob.data, face.d, face.size
    p = co_of(me)
    n = len(p)
    new = np.zeros(n, bool)
    new[list(follow)] = True
    edges = np.empty(len(me.edges) * 2, np.int64)
    me.edges.foreach_get("vertices", edges)
    edges = edges.reshape(-1, 2)
    a, r, z = face.polar(p)
    chin = d["chin"]
    w = jaw_weights(face, p, edges, chin, [u for u, l in pairs[1:-1]], [l for u, l in pairs[1:-1]], new)
    for i, (src, much, jaw) in follow.items():
        w[i] = w[src] * (1 if jaw is None else 0) + (jaw or 0)
    out = {"jaw_open": rotate_jaw(face, p, w, d.get("jaw_degrees", 16))}

    share, g = face.share(a), z - face.mouth(a)
    front = np.zeros(n, bool)
    cand = np.nonzero((np.abs(a) < 125) & (np.abs(g) < .09 * s) & ~new)[0]
    front[cand[outer(face, tree, p[cand], .006)]] = True
    for u, l in pairs:
        front[u] = front[l] = True
    link = edges[~new[edges].any(1)]
    front = front.astype(float)                         # soft border, so the skin does not tear beside hair
    count = np.maximum(np.bincount(link.ravel(), minlength=n), 1)
    for _ in range(3):
        mean = (np.bincount(link[:, 0], front[link[:, 1]], n) + np.bincount(link[:, 1], front[link[:, 0]], n)) / count
        front = np.where(np.abs(g) + np.maximum(np.abs(share) - 1, 0) * .06 < .012 * s, front, mean)
    past = np.maximum(np.abs(share) - 1, 0) * abs(face.corner[1] - face.corner[0]) / 2 * np.pi / 180 * r
    dist = np.hypot(np.where(g > 0, g * d.get("upper_reach", 1.25), g), past)
    lip = np.exp(-(dist / (.017 * s)) ** 2) * front     # 1 at the lips
    broad = np.exp(-(dist / (.030 * s)) ** 2) * front
    corner = np.exp(-((np.hypot(g, (np.abs(share) - 1) * abs(face.corner[1]) * np.pi / 180 * r)) / (.021 * s)) ** 2) * front
    upper = (g > 0) & (front > 0)
    upper[[u for u, l in pairs]] = True
    upper[[l for u, l in pairs[1:-1]]] = False

    def slide(turn, out_by, up_by):
        """Moves points round the muzzle and keeps them on it."""
        calm = ease((d.get("cheek", 100) - np.abs(a)) / 25)     # the hair beside the face stays still
        turn, out_by, up_by = turn * calm, out_by * calm, up_by * calm
        a2, z2 = a + turn, z + up_by
        r2 = r + face.radius(a2, z2) - face.radius(a, z) + out_by
        return face.place(a2, r2, z2) - p

    zero = np.zeros(n)
    sign = np.where(upper, 1., -1.)
    mid = 1 - np.minimum(np.abs(share), 1) ** 2
    out["mouth_wide"] = slide(np.sign(a) * 9 * corner + a * .06 * lip, -.0015 * s * lip, (.003 * corner + .0015 * sign * lip * mid) * s)
    out["mouth_round"] = slide(-a * (.42 if lod == 0 else .3) * broad, .010 * s * lip * (.3 + .7 * mid), (-sign * .0015 * lip * mid) * s)
    out["mouth_bite"] = slide(zero, np.where(upper, .001, -.0045) * s * lip * mid, np.where(upper, .0035, .0025) * s * lip * mid)
    out["smile"] = slide(np.sign(a) * 8 * corner, .001 * s * corner, .014 * s * corner)
    out["sad"] = slide(-np.sign(a) * 2 * corner, zero, -.012 * s * corner)

    look = np.nonzero(~new & (p[:, 1] < d["face_front_of"]) & (z > min(face.line[:, 1])))[0]
    skin = np.zeros(n, bool)
    for i in look:
        hit = tree.ray_cast(Vector((p[i, 0], p[i, 1] - .15, z[i])), Vector((0, 1, 0)), .3)[0]
        skin[i] = hit is not None and hit.y > p[i, 1] - .006
    brow = np.zeros(n)
    for name in ("left", "right"):
        eye = d["eyes"][name]
        out["blink_" + name] = blink(face, p, tree, eye, skin)
        up = np.array(eye["upper"])
        c, half = up[:, 0].mean(), np.ptp(up[:, 0]) / 2
        h = np.interp(p[:, 0], up[:, 0], up[:, 1])
        v = z - h - d.get("brow_from", 0)
        k = np.exp(-((p[:, 0] - c) / (half * 1.25)) ** 2) * np.where(v < 0, 0, ease(v / (.008 * s))) * np.exp(-(np.maximum(v - .012 * s, 0) / (.012 * s)) ** 2)
        brow = np.maximum(brow, k * skin)
        inner = np.exp(-(np.abs(p[:, 0] - face.axis[0]) / (.030 * s)) ** 2) * np.exp(-((z - h.max() - .008 * s) / (.013 * s)) ** 2) * skin
        out["sad"] += np.stack([zero, zero, .0035 * s * inner], -1)
        out["smile"] += out["blink_" + name] * .18 * (z < np.interp(p[:, 0], up[:, 0], up[:, 1]) - .001)[:, None]
    out["brow_up"] = np.stack([zero, -.001 * s * brow, .0075 * s * brow], -1)
    pinch = np.exp(-((p[:, 0] - face.axis[0]) / (.045 * s)) ** 2)
    out["brow_down"] = np.stack([-np.sign(p[:, 0] - face.axis[0]) * .002 * s * brow, -.0025 * s * brow, -.0055 * s * brow * (.5 + .7 * pinch)], -1)

    for name in ("brow_up", "brow_down"):              # the brows slide over the forehead instead of leaving it
        move = out[name]
        for i in np.nonzero(brow > .01)[0]:
            y = [tree.ray_cast(Vector((p[i, 0] + m[0], p[i, 1] - .02, z[i] + m[2])), Vector((0, 1, 0)), .06)[0] for m in (zero, move[i])]
            if None not in y:
                move[i, 1] += np.clip(y[1].y - y[0].y, -.008, .008)
    for name, move in out.items():
        if name != "jaw_open" and not name.startswith("b"):
            for i, (src, much, jaw) in follow.items():
                move[i] = move[src] * much
    ob.shape_key_add(name="Basis", from_mix=False)
    for name in SHAPES:
        move = out[name] * (np.linalg.norm(out[name], axis=1) > 5e-5)[:, None]
        k = ob.shape_key_add(name=name, from_mix=False)
        k.value = 0
        k.data.foreach_set("co", (p + move).ravel())
        print(f"  {name:12s} points {int((np.abs(move).max(1) > 0).sum()):5d}  furthest {np.linalg.norm(move, axis=1).max() * 1000:.1f} mm")
    ob.active_shape_key_index = 0


def paint(face, out):
    """Puts plain mouth colours in an empty corner of each map."""
    d = face.d
    cx, cy, half = d["patch"]                           # pixels of a 1024 map, y down
    for kind, f in d["maps"].items():
        src = os.path.join(ROOT, f)
        im = Image.open(src).convert("RGB")
        k = im.width / 1024
        box = [int(round(v * k)) for v in (cx - half, cy - half, cx + half, cy + half)]
        n = box[2] - box[0]
        v, u = np.mgrid[0:n, 0:n] / n
        v = 1 - v
        px = np.zeros((n, n, 3), np.float32)
        bag, tooth, tongue = u < .5, (u >= .5) & (v > .5), (u >= .5) & (v <= .5)
        if kind == "basecolor":
            lip, deep = np.array(d["colours"]["lip"], float), np.array(d["colours"].get("throat", [38, 10, 12]), float)
            gum = np.array(d["colours"].get("mouth", [122, 48, 50]), float)
            t = np.clip((v - .04) / .92, 0, 1)[..., None]
            c = np.where(t < .3, lip + (gum - lip) * ease(t / .3), gum + (deep - gum) * ease((t - .3) / .6))
            px = np.where(bag[..., None], c, px)
            c = np.array([236, 226, 204]) + (np.array([196, 150, 128]) - np.array([236, 226, 204])) * ease((v - .8) / .15)[..., None]
            px = np.where(tooth[..., None], c, px)
            c = np.array([186, 88, 92]) * (.8 + .2 * ease(np.abs(u - .76) / .05))[..., None] * (.6 + .4 * ease(v / .35))[..., None]
            px = np.where(tongue[..., None], c, px)
        elif kind == "normal":
            px[:] = (128, 128, 255)
        else:                                           # orm: shadow, roughness, metal
            px[..., 0] = np.where(bag, 255 * (1 - .7 * ease(v)), np.where(tooth, 225, 190))
            px[..., 1] = np.where(tooth, 80, 110)
        a = np.asarray(im).copy()
        a[box[1]:box[3], box[0]:box[2]] = np.clip(px, 0, 255).astype(np.uint8)
        if kind == "orm":                               # eyes that shine so much that the light hides them
            for x0, y0, x1, y1, least in d.get("calm", []):
                spot = a[int(y0 * k):int(y1 * k), int(x0 * k):int(x1 * k), 1]
                np.maximum(spot, least, out=spot)
        to = out or (os.path.join(ROOT, d["maps_to"]) if "maps_to" in d else os.path.dirname(src))     # "maps_to" keeps the painter's own files as they are
        os.makedirs(to, exist_ok=True)
        dst = os.path.join(to, os.path.basename(f))
        Image.fromarray(a).save(dst)
        for i in bpy.data.images:                       # the .blend and .glb carry their own copy
            if i.size[0] and d["image_names"].get(kind) and d["image_names"][kind] in i.name:
                space, small = i.colorspace_settings.name, os.path.join(tempfile.mkdtemp(), os.path.basename(f))
                Image.fromarray(a).resize(i.size[:], Image.LANCZOS).save(small)
                i.filepath = small
                i.source = "FILE"
                if i.packed_file:
                    i.unpack(method="REMOVE")
                i.reload()
                i.colorspace_settings.name = space
                print("  picture", i.name, i.size[:])


def main():
    d = json.load(open(sys.argv[1]))
    out = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else None
    if out:
        os.makedirs(out, exist_ok=True)
    start = os.path.join(ROOT, d["rigged"])
    bpy.ops.wm.open_mainfile(filepath=start + ".blend")
    if any(o.type == "MESH" and o.data.shape_keys for o in bpy.data.objects):
        sys.exit("This file already has a face. Run Tools/rig_biped.py first, or take the .blend from before.")
    face = Face(d)
    cx, cy, half = d["patch"]
    pad = half - d.get("patch_margin", 3)
    spot = (cx / 1024, 1 - cy / 1024, pad / 1024)
    spare = []
    if "close_head_above" in d:
        for name in d["bodies"][1:]:
            o = bpy.data.objects[d["bodies"][0]].copy()
            o.data = o.data.copy()
            bpy.context.scene.collection.objects.link(o)
            spare.append(o)
    for lod, name in enumerate(d["bodies"]):
        ob = bpy.data.objects[name]
        print(name)
        if lod and spare:
            swap_head(ob, spare[lod - 1], d["close_head_above"])
        lighten(ob, face, d.get("lighten_to", [9e9] * 3)[lod])
        tree = tree_of(ob.data)
        face.surface(tree)
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        def lids(v):
            if v.co.y > d["face_front_of"]:
                return False
            for e in d["eyes"].values():
                up, low = np.array(e["upper"]), np.array(e["lower"])
                if up[0, 0] - .002 < v.co.x < up[-1, 0] + .002 and np.interp(v.co.x, low[:, 0], low[:, 1]) - .006 < v.co.z < np.interp(v.co.x, up[:, 0], up[:, 1]) + d.get("lid_above", .010):
                    return True
            return False

        def lips(v):
            q = np.array([v.co])
            a, r, z = face.polar(q)
            return abs(z[0] - face.mouth(a)[0]) < .009 * face.size and face.corner[0] - 4 < a[0] < face.corner[1] + 4 and r[0] > face.radius(a, z)[0] - .006
        if d.get("groove"):
            if d.get("groove_edge") and lod == 0:                    # in a coarse face the triangles at the groove reach far down the chin
                finer(bm, lips, d["groove_edge"])
            heal(bm, face, d["groove"])
            if d.get("lip_smooth"):                     # the upper lip hung over the lower one: take the step out of the closed skin
                level(bm, lambda v: abs(face.polar(np.array([v.co]))[2][0] - face.mouth(face.polar(np.array([v.co]))[0])[0]) < .009 * face.size
                      and face.corner[0] - 4 < face.polar(np.array([v.co]))[0][0] < face.corner[1] + 4 and v.co.y < d["face_front_of"], d["lip_smooth"])
            bm.to_mesh(ob.data)
            tree = tree_of(ob.data)
            face.surface(tree)
        finer(bm, lids, d.get("lid_edge", .006) * (1 if lod == 0 else 1.7))
        if lod == 0 or "lip_edge_medium" in d:
            finer(bm, lips, d.get("lip_edge", .008) if lod == 0 else d["lip_edge_medium"])
        if d.get("lid_smooth"):                         # an eye that was modelled as a sharp fold becomes a round one
            level(bm, lids, d["lid_smooth"])
            bm.to_mesh(ob.data)
            tree = tree_of(ob.data)
        lid_lines(bm, d, tree)
        pairs = cut(bm, face, tree, lod)
        follow = inside_mouth(bm, face, pairs, spot, lod)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
        bm.verts.index_update()
        follow = {v.index: (s.index, m, j) for v, (s, m, j) in follow.items()}
        pairs = [(u.index, l.index) for u, l in pairs]
        bm.to_mesh(ob.data)
        bm.free()
        ob.data.validate()                              # drops the few double faces the cut can leave
        ob.data.shade_smooth()
        shapes(ob, face, tree, follow, pairs, lod)
        print("  triangles now", len(ob.data.polygons), "of the whole model",
              sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH" and o.name in d["whole"][lod]))
    paint(face, out)
    rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    n = os.path.join(out or os.path.dirname(start), os.path.basename(start))
    bpy.ops.object.select_all(action="DESELECT")
    for o in bpy.data.objects:
        o.select_set(o.type in ("MESH", "ARMATURE"))
    bpy.context.view_layer.objects.active = rig
    bpy.ops.export_scene.fbx(filepath=n + ".fbx", use_selection=True, object_types={"MESH", "ARMATURE"},
                             apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y", add_leaf_bones=False,
                             use_armature_deform_only=True, bake_anim=False, use_tspace=True, mesh_smooth_type="FACE", path_mode="STRIP")
    bpy.ops.export_scene.gltf(filepath=n + ".glb", export_format="GLB", use_selection=True, export_def_bones=True,
                              export_animations=False, export_morph_normal=False)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=n + ".blend", compress=True)
    print("bones", sum(b.use_deform for b in rig.data.bones))


if __name__ == "__main__":
    main()
