"""Shared steps for the light cars: load, drop hidden faces, simplify, mirror, make wheels and save.

Used by the other files in this folder. Needs: pip install bpy numpy meshoptimizer scipy fast-simplification
"""
import ctypes
import math
import os

import bpy
import meshoptimizer
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import Delaunay

# This version of the package does not tell Python the number types, so decimals would be refused
P, SIZE = ctypes.c_void_p, ctypes.c_size_t
call = meshoptimizer.simplifier.lib.meshopt_simplifyWithAttributes
call.argtypes = [P, P, SIZE, P, SIZE, SIZE, P, SIZE, P, SIZE, P, SIZE, ctypes.c_float, ctypes.c_uint, P]
call.restype = SIZE

PAINT, METAL, RUBBER, GLASS, GLOW = MATERIALS = ["Car gloss", "Car gold", "Car rubber", "Car glass", "Car glow"]
DARK, NIGHT = (.02, .02, .022), (.008, .008, .009)


def load(source):
    """Every source mesh as world positions, triangles and one normal for each triangle corner."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=source)
    bpy.context.view_layer.update()
    found = []
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        me, m = o.data, np.array(o.matrix_world)
        p = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", p)
        p = p.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
        t = np.empty(len(me.loops), int)
        me.loops.foreach_get("vertex_index", t)
        n = np.empty(len(me.loops) * 3)
        me.corner_normals.foreach_get("vector", n)
        n = n.reshape(-1, 3) @ np.linalg.inv(m[:3, :3])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        t = t.reshape(-1, 3)
        assert len(t) == len(me.polygons), "the source must be triangles"
        found.append((o.parent.parent.name, me.materials[0].name, p[t], n.reshape(-1, 3, 3)))
    return found


def rays(count, least_z):
    k = np.arange(count) + .5
    z = 1 - 2 * k / count
    r, a = np.sqrt(1 - z * z), k * 2.39996
    d = np.stack([r * np.cos(a), r * np.sin(a), z], 1)
    return d[d[:, 2] > least_z]


def tree_of(*triangles):
    q = np.concatenate(triangles).reshape(-1, 3)
    return BVHTree.FromPolygons(q.tolist(), np.arange(len(q)).reshape(-1, 3).tolist())


def seen(p, n, tree, directions, sides=(1, -1)):
    """Drops faces no ray from outside can reach. Turns faces around when only their back can be seen."""
    if not len(p):
        return p, n
    face = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    face /= np.maximum(np.linalg.norm(face, axis=1, keepdims=True), 1e-12)
    state = np.zeros(len(p), int)
    for i, (c, f) in enumerate(zip(p.mean(1), face)):
        dots = directions @ f
        for side in sides:
            start = Vector(c + f * side * 2e-4)
            if any(tree.ray_cast(start, Vector(d))[0] is None for d in directions[dots * side > .06]):
                state[i] = side
                break
    _, ids = np.unique(np.round(p.reshape(-1, 3), 5), axis=0, return_inverse=True)
    ids = ids.reshape(-1, 3)
    touched = np.zeros(ids.max() + 1, bool)             # keep one more ring, so rays that missed leave no holes
    touched[ids[state != 0]] = True
    back = np.zeros(ids.max() + 1, bool)
    back[ids[state == -1]] = True
    keep = (state != 0) | touched[ids].any(1)
    turn = (state == -1) | ((state == 0) & back[ids].any(1))
    p, n = p.copy(), n.copy()
    p[turn], n[turn] = p[turn][:, ::-1], -n[turn][:, ::-1]
    return p[keep], n[keep]


def half(p, n):
    """The part with x >= 0, cut cleanly in the middle."""
    out_p, out_n = [], []
    for a, b in zip(p, n):
        if (a[:, 0] >= -1e-5).all():
            out_p.append(a), out_n.append(b)
            continue
        if (a[:, 0] <= 1e-5).all():
            continue
        q, m = [], []
        for i in range(3):
            j = (i + 1) % 3
            if a[i, 0] >= 0:
                q.append(a[i]), m.append(b[i])
            if (a[i, 0] >= 0) != (a[j, 0] >= 0):
                t = a[i, 0] / (a[i, 0] - a[j, 0])
                q.append(a[i] + (a[j] - a[i]) * t), m.append(b[i] + (b[j] - b[i]) * t)
        for i in range(1, len(q) - 1):
            out_p.append(np.array([q[0], q[i], q[i + 1]])), out_n.append(np.array([m[0], m[i], m[i + 1]]))
    p, n = np.array(out_p).reshape(-1, 3, 3), np.array(out_n).reshape(-1, 3, 3)
    middle = p[..., 0] < 1e-4
    p[middle, 0] = 0
    n[middle, 0] = 0
    return p, n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)


def split(p, n, normal, offset):
    """Cuts along a plane. Returns the part where `normal` times the point is less than `offset`, then the rest."""
    done = []
    away = p @ np.array(normal, float) - offset
    for sign in (1, -1):
        d = away * sign
        whole = (d <= 1e-6).all(1)
        out_p, out_n = [p[whole]], [n[whole]]
        for a, b, e in zip(*(v[~whole & (d < -1e-6).any(1)] for v in (p, n, d))):
            q, m = [], []
            for i in range(3):
                j = (i + 1) % 3
                if e[i] <= 0:
                    q.append(a[i]), m.append(b[i])
                if (e[i] <= 0) != (e[j] <= 0):
                    t = e[i] / (e[i] - e[j])
                    q.append(a[i] + (a[j] - a[i]) * t), m.append(b[i] + (b[j] - b[i]) * t)
            for i in range(1, len(q) - 1):
                out_p.append(np.array([[q[0], q[i], q[i + 1]]])), out_n.append(np.array([[m[0], m[i], m[i + 1]]]))
        m = np.concatenate(out_n)
        done.append((np.concatenate(out_p), m / np.maximum(np.linalg.norm(m, axis=-1, keepdims=True), 1e-12)))
    return done


def panel(p, axis):
    """A flat sheet with the outline of a grille full of holes."""
    q = np.unique(np.round(p.reshape(-1, 3), 3), axis=0)
    flat = np.delete(q, axis, 1)
    cell = .025
    _, pick = np.unique(np.round(flat / cell), axis=0, return_index=True)
    q, flat = q[pick], flat[pick]
    t = Delaunay(flat).simplices
    longest = np.max([np.linalg.norm(flat[t[:, i]] - flat[t[:, i - 1]], axis=1) for i in range(3)], 0)
    p = q[t[longest < cell * 4]]
    f = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    want = {1: 1, 2: 1}[axis]                          # up, or to the back of the car
    wrong = f[:, axis] * want < 0
    p[wrong] = p[wrong][:, ::-1]
    f[wrong] *= -1
    f = f.sum(0) / np.linalg.norm(f.sum(0))
    p = p - f * .004                                   # just under the frame around it
    return p, np.broadcast_to(f, p.shape).copy()


class Soup:
    """Triangles with a normal, material and colour for each corner."""

    def __init__(self):
        self.p, self.n, self.m, self.c = [], [], [], []

    def add(self, p, n, material, colour):
        p = np.asarray(p, float).reshape(-1, 3, 3)
        self.p.append(p)
        self.n.append(np.asarray(n, float).reshape(-1, 3, 3))
        self.m.append(np.full(len(p), MATERIALS.index(material)))
        self.c.append(np.broadcast_to(np.array(colour, float), p.shape).copy())
        return self

    def all(self):
        return [np.concatenate(a) for a in (self.p, self.n, self.m, self.c)]

    def join(self, *others):
        for o in others:
            self.p += o.p; self.n += o.n; self.m += o.m; self.c += o.c
        return self

    def count(self):
        return sum(map(len, self.p))

    def moved(self, turn, shift):
        s = Soup()
        s.p, s.n = [p @ turn.T + shift for p in self.p], [n @ turn.T for n in self.n]
        s.m, s.c = list(self.m), list(self.c)
        if np.linalg.det(turn) < 0:
            s.p, s.n = [p[:, ::-1] for p in s.p], [n[:, ::-1] for n in s.n]
        return s


def smooth(soup, angle):
    """Corners that meet at less than this angle share one normal, so edges can be simplified away."""
    p, n, m, c = soup.all()
    key = np.round(np.concatenate([p, np.repeat(m[:, None, None], 3, 1), c], 2).reshape(-1, 7), 4)
    ids = np.unique(key, axis=0, return_inverse=True)[1].reshape(-1)
    size = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1).repeat(3) + 1e-12
    flat, out, least = n.reshape(-1, 3), n.reshape(-1, 3).copy(), math.cos(math.radians(angle))
    order = np.argsort(ids, kind="stable")
    for group in np.split(order, np.flatnonzero(np.diff(ids[order])) + 1):
        left = group[np.argsort(-size[group])]
        while len(left):
            near = flat[left] @ flat[left[0]] >= least
            near[0] = True                             # a face without a direction would never leave the list
            total = (flat[left[near]] * size[left[near], None]).sum(0)
            out[left[near]] = total / max(np.linalg.norm(total), 1e-12)
            left = left[~near]
    s = Soup()
    s.p, s.n, s.m, s.c = [p], [out.reshape(-1, 3, 3)], [m], [c]
    return s


def simplify(soup, target, shading=.35, crumbs=.003):
    """First drops loose pieces smaller than `crumbs` of the whole, then goes down to the target."""
    return reduce(reduce(soup, target, shading, crumbs, meshoptimizer.SIMPLIFY_PRUNE), target, shading, 1, 0)


def reduce(soup, target, shading, error, options):
    if soup.count() <= target:
        return soup
    p, n, m, c = soup.all()
    corner = np.concatenate([p, n, np.repeat(m[:, None, None], 3, 1), c], 2).reshape(-1, 10)
    _, first, ids = np.unique(np.round(corner, 4), axis=0, return_index=True, return_inverse=True)
    v = corner[first]
    index = ids.reshape(-1).astype(np.uint32)
    t = index.reshape(-1, 3)
    index = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])].reshape(-1).copy()
    out = np.zeros_like(index)
    pos = np.ascontiguousarray(np.round(v[:, :3], 4), np.float32)
    nor = np.ascontiguousarray(v[:, 3:6], np.float32)
    count = meshoptimizer.simplify_with_attributes(out, index, pos, nor, np.full(3, shading, np.float32),
                                                   target_index_count=target * 3, target_error=error, options=options)
    t = out[:count].reshape(-1, 3)
    s = Soup()
    mat = v[t[:, 0], 6].astype(int)
    s.p, s.n, s.m, s.c = [v[t][..., :3]], [v[t][..., 3:6]], [mat], [v[t][..., 7:]]
    return s


def ring(profile, sides, material, colour, centre=(0, 0, 0), arc=(0, 2 * math.pi), inward=False):
    """Turns a list of (x, radius) around the wheel axis. Shading is smooth along the ring and across it."""
    a = np.linspace(*arc, sides + 1)
    pr = np.array(profile, float)
    d = np.gradient(pr, axis=0)
    nx, nr = -d[:, 1], d[:, 0]
    size = np.maximum(np.hypot(nx, nr), 1e-9)
    nx, nr = nx / size, nr / size
    def at(i, k):
        return np.array([pr[i, 0], pr[i, 1] * math.cos(a[k]), pr[i, 1] * math.sin(a[k])]) + centre
    def normal(i, k):
        return np.array([nx[i], nr[i] * math.cos(a[k]), nr[i] * math.sin(a[k])])
    p, n = [], []
    for i in range(len(pr) - 1):
        for k in range(sides):
            for corners in (((i, k), (i + 1, k), (i + 1, k + 1)), ((i, k), (i + 1, k + 1), (i, k + 1))):
                q = np.array([at(*c) for c in corners])
                if np.linalg.norm(np.cross(q[1] - q[0], q[2] - q[0])) < 1e-9:
                    continue
                m = np.array([normal(*c) for c in corners])
                if np.dot(np.cross(q[1] - q[0], q[2] - q[0]), m.sum(0)) < 0:
                    q, m = q[::-1], m[::-1]
                if inward:
                    q, m = q[::-1], -m[::-1]
                p.append(q), n.append(m)
    return Soup().add(p, n, material, colour)


def box(low, high):
    p, n = [], []
    for axis in range(3):
        for end in (0, 1):
            u, v = [i for i in range(3) if i != axis]
            c = []
            for du, dv in ((0, 0), (1, 0), (1, 1), (0, 1)):
                q = np.zeros(3)
                q[axis], q[u], q[v] = (low, high)[end][axis], (low, high)[du][u], (low, high)[dv][v]
                c.append(q)
            f = np.zeros(3)
            f[axis] = end * 2 - 1
            for t in ((0, 1, 2), (0, 2, 3)):
                q = np.array([c[i] for i in t])
                p.append(q if np.dot(np.cross(q[1] - q[0], q[2] - q[0]), f) > 0 else q[::-1])
                n.append(np.tile(f, (3, 1)))
    return Soup().add(p, n, RUBBER, DARK)


def build(name, soup, shift, scale, origin=(0, 0, 0)):
    """Blender object in game size: wheels on the ground, axles the same distance from the middle."""
    p, n, m, c = soup.all()
    origin = (np.array(origin) + shift) * scale
    p = p.copy()
    p = (p + shift) * scale - origin
    size = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)
    p, n, m, c = [a[size > 1e-10] for a in (p, n, m, c)]
    key = np.round(np.concatenate([p, np.repeat(m[:, None, None], 3, 1), c], 2).reshape(-1, 7), 5)
    _, first, ids = np.unique(key, axis=0, return_index=True, return_inverse=True)
    t = ids.reshape(-1, 3)
    ok = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
    _, once = np.unique(np.sort(t, 1), axis=0, return_index=True)
    single = np.zeros(len(t), bool)
    single[once] = True
    ok &= single
    t, n, m, c = t[ok], n[ok], m[ok], c[ok]
    me = bpy.data.meshes.new(name)
    me.from_pydata(p.reshape(-1, 3)[first].tolist(), [], t.tolist())
    for x in MATERIALS:
        if x != GLOW or MATERIALS.index(GLOW) in m:
            me.materials.append(bpy.data.materials[x])
    me.polygons.foreach_set("material_index", m)
    me.polygons.foreach_set("use_smooth", np.ones(len(m), bool))
    colours = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
    colours.data.foreach_set("color", np.concatenate([c.reshape(-1, 3), np.ones((len(c) * 3, 1))], 1).ravel())
    me.color_attributes.render_color_index = me.color_attributes.active_color_index = 0
    n = n.reshape(-1, 3)
    me.normals_split_custom_set((n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)).tolist())
    o = bpy.data.objects.new(name, me)
    o.location = origin
    bpy.context.collection.objects.link(o)
    return o, len(t)


def finishes():
    for name, metal, rough in ((PAINT, 0, .1), (METAL, 1, .24), (RUBBER, 0, .7), (GLASS, 0, .05), (GLOW, 0, .4)):
        m = bpy.data.materials.new(name)
        m["own"] = True
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = metal, rough
        a = m.node_tree.nodes.new("ShaderNodeVertexColor")
        a.layer_name = "Color"
        m.node_tree.links.new(a.outputs["Color"], b.inputs["Base Color"])
        if name == GLOW:                                # light strips
            b.inputs["Emission Color"].default_value = (.004, .09, .95, 1)
            b.inputs["Emission Strength"].default_value = 1
        if name == GLASS:
            b.inputs["Alpha"].default_value = .4
            m.surface_render_method = "BLENDED"


def wheel(rim, rim_target, sides, tyre, disc=(.33, .19, .05), radius=.315):
    """Centre at 0, outer side at +x. `tyre` is a list of (x, radius) from the outer side to the inner side."""
    s = Soup().join(simplify(rim, rim_target, .25))
    s.join(ring(tyre[::-1], sides, RUBBER, DARK))
    s.join(ring([(.0, radius * .75), (.0, .07)], max(8, sides - 8), METAL, disc))                  # brake disc
    s.join(ring([(-.03, radius), (-.03, .0)], sides, RUBBER, NIGHT))                               # dark behind the spokes
    s.join(ring([(tyre[-1][0], .0), (tyre[-1][0], radius)], sides, RUBBER, NIGHT))                 # inner side
    return s


def arches(axles, sides):
    """Dark insides for the wheel arches. `axles` is a list of (y, height, radius, inner x, outer x)."""
    s = Soup()
    for y, z, r, inner, outer in axles:
        arch = [(inner, r + .065), (outer - .125, r + .06), (outer, r + .004)]
        one = ring(arch, sides, RUBBER, DARK, (0, y, z), (-.35, math.pi + .35), True)
        s.join(one, one.moved(np.diag([-1., 1, 1]), 0))
    return s


def both(soup):
    return Soup().join(soup, soup.moved(np.diag([-1., 1, 1]), 0))


def welded(soup, digits=3):
    """Corners closer than about a millimetre become one, so loose sheets can be simplified together."""
    s = soup.moved(np.eye(3), 0)
    s.p = [np.round(p, digits) for p in s.p]
    return s


def rough(soup, target, weld=.001):
    """For small things and those behind tinted glass: joins corners closer than `weld`, so it gets low on any mesh. New shading."""
    import fast_simplification
    p, _, m, c = soup.all()
    size = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)
    keys, group = np.unique(np.round(np.concatenate([m[:, None], c[:, 0]], 1), 4), axis=0, return_inverse=True)
    out = Soup()
    for g, key in enumerate(keys):
        q, area = p[group == g], size[group == g].sum() / size.sum()
        _, first, t = np.unique(np.round(q.reshape(-1, 3) / weld), axis=0, return_index=True, return_inverse=True)
        points, t = q.reshape(-1, 3)[first], t.reshape(-1, 3)
        t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
        t = t[np.unique(np.sort(t, 1), axis=0, return_index=True)[1]]
        points, t = fast_simplification.simplify(points.astype(np.float32), t.astype(np.int32), target_count=int(target * area), agg=7)[:2]
        q = points[t].astype(float)
        n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        out.add(q, np.repeat(n[:, None], 3, 1), MATERIALS[int(key[0])], key[1:])
    return smooth(out, 45)


def pushed(soup, distance):
    """The same surface a little deeper, so it cannot show through the panel in front of it."""
    s = smooth(soup, 180)
    s.p[0] = s.p[0] - s.n[0] * distance
    s.p[0][..., 0] = np.maximum(s.p[0][..., 0], 0)
    s.n = soup.moved(np.eye(3), 0).all()[1:2]
    return s


def pieces(p):
    """The loose pieces of a part: one (triangle numbers, lowest corner, highest corner) for each."""
    _, ids = np.unique(np.round(p.reshape(-1, 3), 4), axis=0, return_inverse=True)
    t = ids.reshape(-1, 3)
    size = t.max() + 1
    pairs = np.concatenate([t[:, :2], t[:, 1:]])
    label = connected_components(coo_matrix((np.ones(len(pairs)), pairs.T), (size, size)), False)[1][t[:, 0]]
    order = np.argsort(label, kind="stable")
    return [(g, p[g].min((0, 1)), p[g].max((0, 1))) for g in np.split(order, np.flatnonzero(np.diff(label[order])) + 1)]


def edging(skin, deep, grow=1., outward=True):
    """A dark strip along the open border of a door skin, going `deep` towards the middle of the car.
    Around the door it faces outward. For the hole in the body it is a little larger and faces the hole."""
    p = np.concatenate(skin.p)
    points, ids = np.unique(np.round(p.reshape(-1, 3), 4), axis=0, return_inverse=True)
    t = ids.reshape(-1, 3)
    edges = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    _, back, count = np.unique(np.sort(edges, 1), axis=0, return_inverse=True, return_counts=True)
    centre = (points.min(0) + points.max(0)) / 2 * [0, 1, 1]
    q, n = [], []
    for a, b in edges[count[back.reshape(-1)] == 1]:
        a, b = ((points[i] - centre) * [1, grow, grow] + centre for i in (a, b))
        c, d = b - [deep, 0, 0], a - [deep, 0, 0]
        f = np.cross(b - a, c - a)
        if np.linalg.norm(f) < 1e-9:
            continue
        f /= np.linalg.norm(f)
        if (np.dot(f, ((a + b) / 2 - centre) * [0, 1, 1]) > 0) != outward:
            a, b, c, d, f = b, a, d, c, -f
        if not outward and f[2] < -.6:                  # nothing above the opening, only the window is there
            continue
        q += [(a, b, c), (a, c, d)]
        n += [np.tile(f, (3, 1))] * 2
    q, n = np.array(q), np.array(n)
    if not outward:                                     # not around small holes, such as the one for the handle
        stays = np.concatenate([g for g, lo, hi in pieces(q) if np.linalg.norm(hi[1:] - lo[1:]) > .3])
        q, n = q[stays], n[stays]
    return Soup().add(q, n, RUBBER, DARK)


def middle(soup):
    q = np.concatenate(soup.p).reshape(-1, 3)
    return (q.min(0) + q.max(0)) / 2


def save(folder, name, lod, body, wheels, steering, shift, scale, door=None):
    """`wheels` is a list of (name, soup, side, position), `steering` is (soup, middle of the rim) or None,
    `door` is (soup of the left door, its hinge) or None. The right door is its mirror image."""
    os.makedirs(folder, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    finishes()
    total = build("Body", body, shift, scale)[1]
    for part, made, side, at in wheels:
        total += build(part, made.moved(np.diag([side, side, 1.]), np.array(at)), shift, scale, at)[1]
    if door:
        soup, at = door
        for part, side in (("Door_left", 1), ("Door_right", -1)):
            total += build(part, soup.moved(np.diag([side, 1., 1.]), 0), shift, scale, np.array(at) * [side, 1, 1])[1]
    if steering:
        soup, at = steering
        total += build("Steering_wheel", soup.moved(np.eye(3), 0), shift, scale, at)[1]
    bpy.ops.export_scene.gltf(filepath=os.path.join(folder, f"{name}_lod{lod}.glb"), export_format="GLB", export_yup=True,
                              export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_tangents=False, export_animations=False)
    print(f"lod{lod}", total, {o.name: len(o.data.polygons) for o in bpy.data.objects})
