"""Makes the light white and gold supercar from the heavy Sketchfab model.

Usage: python -I Tools/car_white_gold/build.py SCENE.gltf OUT_DIR
Needs: pip install bpy numpy meshoptimizer scipy

Source and licence: Art/Kits/car_white_gold/license.txt. The author must stay credited, see CREDITS.md.

What it does:
1. Leaves out the engine, seats, dashboard, brakes and every other part nobody can see from outside.
2. Drops the hidden faces of the parts that stay, and fills the open grilles with flat dark panels.
3. Simplifies one half of the body and mirrors it. Corners keep their original position and shading.
4. Keeps only what the see-through windows show of the cabin: seats, dash, lining and steering wheel, all very simple.
5. Makes one wheel, used four times, each with its turning point in the middle.
6. Closes the car underneath and inside the wheel arches with a few dark faces.
"""
import ctypes
import math
import os
import sys

import bpy
import meshoptimizer
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial import Delaunay

# This version of the package does not tell Python the number types, so decimals would be refused
P, SIZE = ctypes.c_void_p, ctypes.c_size_t
call = meshoptimizer.simplifier.lib.meshopt_simplifyWithAttributes
call.argtypes = [P, P, SIZE, P, SIZE, SIZE, P, SIZE, P, SIZE, P, SIZE, ctypes.c_float, ctypes.c_uint, P]
call.restype = SIZE

SOURCE, OUT = sys.argv[1:3]
NAME = "car_white_gold"
SCALE = .91                                         # the source is 5 m long, a real car of this kind 4.55 m
FRONT_Y, REAR_Y, AXLE_X, AXLE_Z = -1.311, 1.635, .8855, .4135
GROUND = AXLE_Z - .385
#         body half, rim, tyre sides, wipers, corners sharper than this stay sharp, cabin half
# The far version has dark solid windows and no cabin, because nobody can see in from there
LEVELS = [(3880, 900, 28, 110, 40, 400), (2000, 380, 18, 60, 60, 150), (1560, 90, 12, 0, 80, 0)]

WHITE, GOLD, BLACK, DARK = (.86, .86, .84), (.83, .50, .12), (.012, .013, .016), (.02, .02, .022)
AMBER, RED = (.55, .12, .01), (.45, .012, .012)
PAINT, METAL, RUBBER, GLASS = "Car gloss", "Car gold", "Car rubber", "Car glass"
PARTS = {  # source part: material, colour
    "side-doors-out_21": {"Material.022": (PAINT, WHITE), "Material.004": (METAL, GOLD)},
    "front_19": {"Material.023": (PAINT, WHITE), "Material.004": (METAL, GOLD)},
    "roof_20": (PAINT, WHITE), "side-rear-bumper_24": (PAINT, WHITE), "rearview-mirror-base_42": (PAINT, WHITE),
    "side-door-frame-front_32": (PAINT, BLACK), "side-doors-top_23": (PAINT, BLACK),
    "headlights-lens_67": (PAINT, BLACK), "rear-tailight_37": (PAINT, BLACK),
    "windows-rear_34": {"glass.006": (GLASS, BLACK), "McLaren.black.006": (PAINT, BLACK)},
    "windows-side-glass_31": (GLASS, BLACK), "windshield_35": (GLASS, BLACK),
    "indicator-light-side-front_28": (PAINT, AMBER), "side-rear-indicator-light_29": (PAINT, RED), "rear-reflector_40": (PAINT, RED),
    "hood-cover-wiper_33": (METAL, GOLD), "radiator_61": (METAL, GOLD), "rear-diffusor_41": (METAL, GOLD),
    "rear-exhaust_60": (METAL, GOLD), "rear-frame_36": (METAL, GOLD), "side-doors-intake-top_49": (METAL, GOLD),
    "side-doors-intake_27": (METAL, GOLD), "side-skirts_26": (METAL, GOLD), "splitter-02_22": (METAL, GOLD),
    "top-engine-cover_25": (METAL, GOLD), "windows-arch_30": (METAL, GOLD),
    "rearview-mirror_43": {"Material.004": (METAL, GOLD), "mirrors.006": (PAINT, (.35, .37, .4))},
}
GRILLES = {"top-grill-lg_44": (2, METAL, (.25, .14, .035)), "top-grill-small_45": (2, METAL, (.25, .14, .035)),
           "rear-grill_39": (1, RUBBER, DARK), "rear-tailight-grill_38": (1, PAINT, RED)}      # flat along this axis
FAR_SKIPS = ("side-rear-indicator", "indicator-light", "rear-reflector", "side-doors-intake-top",
             "side-door-frame", "side-doors-top", "windows-arch", "rear-exhaust")                  # too small to see far away
WIPERS = ("wiper-base-right_77", "wiper-base_75", "wiper-left_76", "wiper-right_78")
CABIN = {"interior_5": (.035, .034, .036), "seats-front_6": (.20, .12, .06), "dashboard_4": (.035, .034, .036),
         "windows-side-frame_46": (.02, .02, .022)}
MATERIALS = [PAINT, METAL, RUBBER, GLASS]


def load():
    """Every source mesh as world positions, triangles and one normal for each triangle corner."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=SOURCE)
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


def is_glass(name, material):
    want = PARTS.get(match(name, PARTS) or "", ())
    return (want[material] if isinstance(want, dict) else want or ("",))[0] == GLASS


def match(name, table):
    return next((k for k in table if name.startswith(k + "_")), None)


def rays(count, least_z):
    k = np.arange(count) + .5
    z = 1 - 2 * k / count
    r, a = np.sqrt(1 - z * z), k * 2.39996
    d = np.stack([r * np.cos(a), r * np.sin(a), z], 1)
    return d[d[:, 2] > least_z]


def seen(p, n, blockers, directions, sides=(1, -1)):
    """Drops faces no ray from outside can reach. Turns faces around when only their back can be seen."""
    q = blockers.reshape(-1, 3)
    tree = BVHTree.FromPolygons(q.tolist(), np.arange(len(q)).reshape(-1, 3).tolist())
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
    p, n = np.array(out_p), np.array(out_n)
    middle = p[..., 0] < 1e-4
    p[middle, 0] = 0
    n[middle, 0] = 0
    return p, n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)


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


def wheel(rim, rim_target, sides):
    """Centre at 0, outer side at +x."""
    s = Soup().join(simplify(rim, rim_target, .25))
    tyre = [(.118, .305), (.137, .325), (.144, .350), (.128, .378), (.10, .385), (-.10, .385), (-.132, .375), (-.145, .345), (-.13, .30)]
    if sides < 16:
        tyre = [(.125, .305), (.143, .348), (.11, .385), (-.11, .385), (-.14, .33)]
    s.join(ring(tyre[::-1], sides, RUBBER, DARK))
    s.join(ring([(.0, .235), (.0, .07)], max(8, sides - 8), METAL, (.33, .19, .05)))                 # brake disc
    s.join(ring([(-.03, .315), (-.03, .0)], sides, RUBBER, (.008, .008, .009)))                    # dark behind the spokes
    s.join(ring([(-.13, .0), (-.13, .305)], sides, RUBBER, (.008, .008, .009)))                    # inner side
    return s


def underside(sides, cabin):
    s = box((-.60, -2.0, .19), (.60, 1.95, .60)).join(box((-.93, -.82, .19), (.93, 1.12, .56)), box((-.45, .85, .6), (.45, 2.0, .86)))
    if not cabin:                                      # closed windows: something dark behind every small gap
        s.join(box((-.5, -.3, .56), (.5, .78, 1.15)))
    for y, r in ((FRONT_Y, .392), (REAR_Y, .405)):
        arch = [(.58, .46), (.86, .455), (.985, r + .004)]
        one = ring(arch, sides, RUBBER, DARK, (0, y, AXLE_Z), (-.35, math.pi + .35), True)
        s.join(one, one.moved(np.diag([-1., 1, 1]), 0))
    return s


def build(name, soup, origin=(0, 0, 0)):
    """Blender object in game size: wheels on the ground, axles the same distance from the middle."""
    p, n, m, c = soup.all()
    shift = np.array([0, -(FRONT_Y + REAR_Y) / 2, -GROUND])
    origin = (np.array(origin) + shift) * SCALE
    p = p.copy()
    p = (p + shift) * SCALE - origin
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
    for name, metal, rough in ((PAINT, 0, .1), (METAL, 1, .24), (RUBBER, 0, .7), (GLASS, 0, .05)):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = metal, rough
        a = m.node_tree.nodes.new("ShaderNodeVertexColor")
        a.layer_name = "Color"
        m.node_tree.links.new(a.outputs["Color"], b.inputs["Base Color"])
        if name == GLASS:
            b.inputs["Alpha"].default_value = .4
            m.surface_render_method = "BLENDED"


def main():
    source = load()
    everything = np.concatenate([p for *_, p, _ in source])
    look = rays(110, -.15)
    body, far, wipers, rim, cabin, steering, lining = (Soup() for _ in range(7))
    lid = np.concatenate(underside(8, True).p + [p for name, m, p, _ in source if not is_glass(name, m)])
    for name, material, p, n in source:
        k = match(name, PARTS)
        g = match(name, GRILLES)
        if k:
            want = PARTS[k] if isinstance(PARTS[k], tuple) else PARTS[k][material]
            hp, hn = half(p, n)
            shown = seen(hp, hn, everything, look)
            body.add(*shown, *want)
            if want[0] != GLASS:                       # the inner side of doors, pillars and roof
                near = (hp[..., 2].max(1) > .75) & (hp[..., 1].mean(1) > -1.2) & (hp[..., 1].mean(1) < .7)
                if near.any():
                    lining.add(*seen(hp[near], hn[near], lid, look, (-1,)), RUBBER, (.035, .034, .036))
            if not name.startswith(FAR_SKIPS):
                far.add(*shown, *want)
        elif g:
            hp, _ = half(p, n)
            axis, *want = GRILLES[g]
            body.add(*panel(hp, axis), *want)
            far.add(*panel(hp, axis), *want)
        elif match(name, CABIN):
            hp, hn = half(p, n)
            cabin.add(*seen(hp, hn, lid, look), RUBBER, CABIN[match(name, CABIN)])
        elif name.startswith("steering-wheel-rim_3"):
            steering.add(p * [-1, 1, 1], n * [-1, 1, 1], RUBBER, (.05, .05, .052))         # to the right side, as in India
            steering.p[0], steering.n[0] = steering.p[0][:, ::-1], steering.n[0][:, ::-1]
        elif match(name, WIPERS):
            wipers.add(*seen(p, n, everything, look), METAL, GOLD)
        elif name.startswith("wheel-base.001"):
            right = p[:, :, 0].mean(1) > 0
            wp, wn = p[right] - [AXLE_X, REAR_Y, AXLE_Z], n[right]
            outside = rays(160, -2)
            outside = outside[outside[:, 0] > .2]
            back = ring([(-.03, .34), (-.03, 0)], 24, RUBBER, DARK).all()[0]
            rim.add(*seen(wp, wn, np.concatenate([wp, back]), outside), METAL, GOLD)
    lining = smooth(lining, 180)                       # away from the paint, so it can never show through
    lining.p[0] = lining.p[0] + lining.n[0] * .045
    lining.p[0][..., 0] = np.maximum(lining.p[0][..., 0], 0)
    cabin.join(lining)
    print("visible source: half body", body.count(), "rim", rim.count(), "wipers", wipers.count(), "cabin", cabin.count())

    os.makedirs(OUT, exist_ok=True)
    for lod, (body_target, rim_target, sides, wiper_target, sharp, cabin_target) in enumerate(LEVELS):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        finishes()
        one = simplify(smooth(far if lod == 2 else body, sharp), body_target)
        whole = Soup().join(one, one.moved(np.diag([-1., 1, 1]), 0), simplify(smooth(wipers, sharp), wiper_target), underside(max(5, sides // 3), cabin_target > 0))
        if cabin_target:
            inside = simplify(smooth(cabin, 50), cabin_target)
            whole.join(inside, inside.moved(np.diag([-1., 1, 1]), 0), simplify(smooth(steering, 80), cabin_target // 4))
        else:
            for k in whole.m:
                k[k == MATERIALS.index(GLASS)] = MATERIALS.index(PAINT)
        total = build("Body", whole)[1]
        made = wheel(smooth(rim, sharp), rim_target, sides)
        for part, x, y in (("Wheel_front_left", 1, FRONT_Y), ("Wheel_front_right", -1, FRONT_Y), ("Wheel_rear_left", 1, REAR_Y), ("Wheel_rear_right", -1, REAR_Y)):
            at = np.array([x * AXLE_X, y, AXLE_Z])
            total += build(part, made.moved(np.diag([x, x, 1.]), at), at)[1]
        path = os.path.join(OUT, f"{NAME}_lod{lod}")
        bpy.ops.export_scene.gltf(filepath=path + ".glb", export_format="GLB", export_yup=True, export_vertex_color="ACTIVE",
                                  export_all_vertex_colors=False, export_tangents=False, export_animations=False)
        print("  half body", one.count())
        print(f"lod{lod}", total, {o.name: len(o.data.polygons) for o in bpy.data.objects})


main()
