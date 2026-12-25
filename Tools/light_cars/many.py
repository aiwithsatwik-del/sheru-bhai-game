"""Light cars from the detailed models with textures that the owner sent: one script, one entry in CARS for each car.

Usage: python -I Tools/light_cars/many.py KEY SCENE.gltf OUT_DIR [quick]
Needs: pip install bpy numpy meshoptimizer scipy fast-simplification scikit-image pillow xatlas

1. Every source triangle is sorted: seen from outside, seen from the seats or an open door, wheel, or nothing (engine, badges, hidden).
2. The outside is cut in half, simplified with its shading and colours, and mirrored. Doors are cut out along the real gaps.
3. The inside, the lamps and grilles, and one wheel are simplified too. Their looks are baked into two pictures: `inside` and `detail`.
4. Everything has UVs. The paint has its own unwrapped map without overlaps ("Car gloss", "Car gold", "Car rubber"), for scratches and paint jobs.
5. Medium and far versions come from the close one, with the same UVs, so the same pictures fit.
Models made with this script are for test versions only and stay out of the public repository (Art/Private), see `licence` below.
"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa
import inside as ins  # noqa: E402

DETAIL = "Car detail"
LIMIT = 26800                                           # triangles close up, everything included (the owner asked for less than 27,000)
KINDS = MATERIALS + [DETAIL, ins.INSIDE]

# length: real length in metres. door: outline (y, z) of the driver's side door, front is -Y. wall: the door lies outside this |x|.
# ring: middle and size of the steering wheel (x is counted from the middle of the car).
# cabin: lowest and highest corner of the room for people. seats: eye points. hinge: (|x|, y, z).
CARS = {
    "ferrari": dict(name="car_bijli", length=4.85, door=[(.59, .73), (.565, .60), (.50, .42), (.36, .235), (-.72, .195), (-.725, .40), (-.765, .60), (-.755, .72), (-.715, .775),
                    (-.55, .87), (-.40, .98), (-.20, 1.075), (.05, 1.10), (.30, 1.09), (.46, 1.05), (.47, .93)],
                    wall=.56, cabin=((-.80, -1.20, .15), (.80, .72, 1.17)), hinge=(.90, -.70, .62), ring=((.344, -.388, .725), (.356, .166, .248))),
    "tourbillon": dict(name="car_samrat", length=4.67, door=[(.54, 1.045), (.28, .62), (.0, .14), (-.86, .14), (-.90, .36), (-.95, .60), (-1.08, .665), (-.92, .82), (-.78, .90), (-.55, 1.0),
                       (-.30, 1.07), (.0, 1.10), (.30, 1.10)],
                       wall=.54, cabin=((-.80, -1.25, .15), (.80, .65, 1.17)), hinge=(.90, -.98, .62), hub=.065, ring=((.365, -.477, .75), (.369, .239, .32))),
    "bolide": dict(name="car_cheetah", length=4.756, door=[(.36, 1.0), (.36, .60), (.12, .46), (-.28, .42), (-.45, .60), (-.45, .72), (-.36, .93), (-.30, .99), (.0, 1.01)],
                   wall=.42, cabin=((-.72, -1.10, .13), (.72, .50, 1.05)), hinge=(.70, -.42, .62), ring=((.424, -.332, .603), (.314, .067, .206)), sill=.78, wide=.85, wheel_shading=.03, cover=.80,
                   budget=dict(wheel=1300), repaint=[((-1, .35, .84), (.06, 2.6, 1.3), (.01, .01, .012)), ((-1, 1.75, .80), (1.2, 2.6, 1.3), (.03, .26, .75))],
                   eyes=[(.36, .05, .88), (.36, -.25, .80), (.30, .25, .90)]),
    "mc765": dict(name="car_angaar", length=4.60, door=[(.40, 1.05), (.42, .80), (.35, .50), (.15, .18), (-.80, .18), (-.80, .35), (-.86, .55), (-.92, .60), (-1.0, .78), (-.85, .79), (-.62, .88),
                  (-.30, 1.06), (.0, 1.10), (.30, 1.08)],
                  wall=.54, cabin=((-.78, -1.15, .13), (.78, .60, 1.17)), hinge=(.88, -.90, .66), ring=((.32, -.453, .709), (.363, .176, .338))),
    "bmw": dict(name="car_badshah", length=4.794, door=[(.47, .93), (.53, .70), (.48, .50), (.35, .28), (.20, .26), (-.83, .23), (-.85, .40), (-.85, .80), (-.78, .88), (-.55, 1.04), (-.35, 1.15), (-.15, 1.24),
                (.10, 1.275), (.50, 1.265), (.50, .95)],
                wall=.60, cabin=((-.82, -1.15, .22), (.82, 1.20, 1.33)), hinge=(.90, -.82, .62), ring=((.369, -.344, .849), (.367, .172, .344)), sill=.95,
                eyes=[(.36, .20, 1.08), (.36, -.15, 1.0), (.30, .45, 1.10)], sort={"rim_B": "wheel", "material": "wheel"}),
    "jeep": dict(name="car_pahadi", length=5.539, door=[(-.15, 1.785), (-.15, .85), (-.28, .65), (-1.05, .64), (-1.10, .70), (-1.10, 1.35), (-1.06, 1.42), (-.83, 1.76), (-.80, 1.77)],
                 wall=.58, cabin=((-.80, -1.25, .60), (.80, .95, 1.86)), hinge=(.80, -1.09, .98), ring=((.384, -.769, 1.317), (.384, .18, .364)), sill=1.4, rim=.66, wide=.70, dull=["Coloured"], budget=dict(body=4300, lamps=800),
                 eyes=[(.38, -.25, 1.58), (.38, -.50, 1.50), (.38, .55, 1.58), (.38, .30, 1.5)]),
    "maybach": dict(name="car_nawab", length=5.469, door=[(.14, 1.46), (.02, 1.0), (-.02, .70), (.0, .50), (.02, .31), (-1.08, .29), (-1.15, .50), (-1.15, .80), (-1.10, 1.02), (-.90, 1.07), (-.60, 1.25),
                    (-.35, 1.36), (-.10, 1.43)],
                    wall=.62, cabin=((-.86, -1.35, .28), (.86, 1.35, 1.50)), hinge=(.92, -1.10, .68), ring=((.389, -.617, .956), (.38, .196, .358)), sill=1.05,
                    eyes=[(.38, -.10, 1.15), (.38, -.40, 1.05), (.38, .85, 1.15), (.38, .50, 1.05)], hub_colour=(.42, .33, .22)),
}


def linear(c):
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


class Finish:
    """What a source material looks like: colour for a point of its picture, metal and roughness."""

    def __init__(self, m):
        self.m, b = m, ins.shader(m)
        self.name = m.name
        self.colour, self.picture = np.array(b.inputs["Base Color"].default_value[:3]), None
        self.metal, self.rough = b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value
        if b.inputs["Base Color"].is_linked:
            todo, image = [b.inputs["Base Color"].links[0].from_node], None
            while todo and image is None:
                n = todo.pop()
                if n.type == "TEX_IMAGE":
                    image = n.image
                for i in n.inputs:
                    if i.is_linked:
                        todo.append(i.links[0].from_node)
                    elif i.type == "RGBA" and n.type == "MIX":
                        self.colour = np.array(i.default_value[:3])
            if image is not None:
                w, h = image.size
                a = np.array(image.pixels[:], np.float32).reshape(h, w, -1)[..., :3]
                self.picture = linear(a)
                if not np.any(self.colour):
                    self.colour = np.ones(3)

    def at(self, uv):
        """Colour in the middle of each triangle."""
        if self.picture is None:
            return np.tile(self.colour, (len(uv), 1))
        h, w = self.picture.shape[:2]
        q = uv.mean(1) % 1
        return self.picture[np.minimum((q[:, 1] * h).astype(int), h - 1), np.minimum((q[:, 0] * w).astype(int), w - 1)] * (self.colour if self.colour.any() else 1)


def plain(parts, kept, name, colour, metal, rough, normal=None):
    """Gives triangles a plain material: maker's signs on tyres, wheel caps and the steering wheel must not show. `kept` picks them."""
    if name not in bpy.data.materials:
        ins.flat(name, colour, metal, rough)
    out = []
    for q in parts:
        k = kept(q)
        if k.any():
            out.append(Part(q.name, name, q.p[k], np.repeat(np.cross(q.p[k][:, 1] - q.p[k][:, 0], q.p[k][:, 2] - q.p[k][:, 0])[:, None], 3, 1), q.uv[k]))
            if normal is not None:                      # flat, or raised letters would still show in the light
                out[-1].n[:] = normal
            out[-1].n /= np.maximum(np.linalg.norm(out[-1].n, axis=2, keepdims=True), 1e-12)
        if not k.all():
            out.append(q.only(~k))
    return out


def tub(car, axle):
    """Half of a dark tray under the room, so no gap between floor, sill and dashboard shows the road."""
    (_, y0, z0), (_, y1, _) = car["cabin"]
    low = min(z for _, z in car["door"])
    wide, thin, y0, y1 = car.get("wide", car["hinge"][0] - .10), car.get("feet", .60), y0 + .02, y1 - .02
    arch = axle[True][0] + axle[True][2] + .05
    z0 = car.get("floor", z0 - .02)
    side, front, back = max(low - .01, z0 + .03), car.get("sill", .85) - .17, z0 + .5
    quads = [((0, y0, z0), (thin, y0, z0), (thin, arch, z0), (0, arch, z0)), ((0, arch, z0), (wide, arch, z0), (wide, y1, z0), (0, y1, z0)),
             ((wide, arch, z0), (wide, arch, side), (wide, y1, side), (wide, y1, z0)), ((thin, y0, z0), (thin, y0, front), (thin, arch, front), (thin, arch, z0)),
             ((0, y0, z0), (0, y0, front), (thin, y0, front), (thin, y0, z0)), ((thin, arch, z0), (thin, arch, front), (wide - .05, arch, front), (wide, arch, z0)),
             ((0, y1, z0), (wide, y1, z0), (wide - .05, y1, back), (0, y1, back))]
    p = np.array([t for a, b, c, d in quads for t in ((a, b, c), (a, c, d))], float)
    n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    turn = np.einsum("ij,ij->i", n, np.array([0, (y0 + y1) / 2, z0 + .5]) - p.mean(1)) < 0
    p[turn] = p[turn][:, ::-1]
    n[turn] *= -1
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    return Soup().add(p, np.repeat(n[:, None], 3, 1), RUBBER, (.012, .012, .013))


def lining(shell, car, wall):
    """The roof and its pillars get a dark back, a little further in, so no light falls through the edge of the ceiling."""
    p, n, m, _ = shell.all()
    (_, y0, _), (x1, y1, _) = car["cabin"]
    k = (m != KINDS.index(GLASS)) & (p[..., 2].min(1) > car.get("sill", .85) + .02) & (p[..., 1].min(1) > y0) & (p[..., 1].max(1) < y1 + .1) & (p[..., 0].max(1) < min(x1, wall + .28))
    return Soup().add((p[k] - n[k] * .012)[:, ::-1], -n[k][:, ::-1], RUBBER, (.012, .012, .013))


def along(soup, outline):
    """Only the edges at the door gap: mirrors and window frames have open edges too."""
    p, n, m, c = soup.all()
    a = np.array(outline)
    b = np.roll(a, -1, 0) - a
    q = p.mean(1)[:, None, 1:] - a[None]
    t = np.clip((q * b).sum(2) / (b * b).sum(1), 0, 1)
    k = np.linalg.norm(q - t[..., None] * b, axis=2).min(1) < .035
    s = Soup()
    s.p, s.n, s.m, s.c = [p[k]], [n[k]], [m[k]], [c[k]]
    return s


def back_of(door, wall, low):
    """Dark back for the metal of the door, so no light shows between the panel inside and the skin outside."""
    p, n, m, _ = door.all()
    k = (m != KINDS.index(GLASS)) & (p[..., 0].mean(1) > wall) & (np.abs(n[..., 0]).mean(1) > .3)
    s = simplify(smooth(welded(Soup().add(p[k], n[k], RUBBER, (.012, .012, .013))), 180), 130, .05, .03)
    p, n, _, _ = s.all()
    p = p - [.03, 0, 0]
    skin, stays = tree_of(low.all()[0]), np.ones(len(p), bool)
    for share in ((1, 1, 1), (8, 1, 1), (1, 8, 1), (1, 1, 8), (4, 4, 1), (1, 4, 4), (4, 1, 4)):       # it must stay behind the skin everywhere
        for i, a in enumerate(np.einsum("ijk,j->ik", p, np.array(share) / sum(share))):
            hit = skin.ray_cast(Vector(a + [.6, 0, 0]), Vector((-1, 0, 0)))[0]
            stays[i] &= hit is not None and hit[0] > a[0] + .004
    p, n = p[stays], n[stays]
    return Soup().add(p[:, ::-1], -n[:, ::-1], RUBBER, (.012, .012, .013))


class Part:
    def __init__(self, name, material, p, n, uv):
        self.name, self.material, self.p, self.n, self.uv = name, material, p, n, uv

    def only(self, keep, flip=None):
        p, n, uv = self.p[keep].copy(), self.n[keep].copy(), self.uv[keep].copy()
        if flip is not None:
            f = flip[keep]
            p[f], n[f], uv[f] = p[f][:, ::-1], -n[f][:, ::-1], uv[f][:, ::-1]
        return Part(self.name, self.material, p, n, uv)

    def mirrored(self):
        return Part(self.name, self.material, (self.p * [-1, 1, 1])[:, ::-1], (self.n * [-1, 1, 1])[:, ::-1], self.uv[:, ::-1])


def read(source, length):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=source)
    bpy.context.view_layer.update()
    parts = []
    for o in bpy.data.objects:
        me = o.data
        if o.type != "MESH" or o.name.startswith("Icosphere") or not me.materials or me.materials[0] is None:
            continue
        m = np.array(o.matrix_world)
        v = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", v)
        v = v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
        t = np.empty(len(me.loops), int)
        me.loops.foreach_get("vertex_index", t)
        n = np.empty(len(me.loops) * 3)
        me.corner_normals.foreach_get("vector", n)
        n = n.reshape(-1, 3) @ np.linalg.inv(m[:3, :3])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        uv = np.zeros(len(me.loops) * 2)
        if me.uv_layers:
            me.uv_layers[0].data.foreach_get("uv", uv)
        t = t.reshape(-1, 3)
        p, n, uv = v[t], n.reshape(-1, 3, 3), uv.reshape(-1, 3, 2)
        if np.linalg.det(m[:3, :3]) < 0:
            p, n, uv = p[:, ::-1], n[:, ::-1], uv[:, ::-1]
        parts.append(Part(o.name + "|" + (o.parent.name if o.parent else "") + "|" + (o.parent.parent.name if o.parent and o.parent.parent else ""), me.materials[0].name, p, n, uv))
    low, high = np.min([q.p.min((0, 1)) for q in parts], 0), np.max([q.p.max((0, 1)) for q in parts], 0)
    s = length / (high - low)[1]
    middle = np.array([(low[0] + high[0]) / 2, (low[1] + high[1]) / 2, low[2]])
    for q in parts:
        q.p = (q.p - middle) * s
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    return parts


WHEEL = ("wheel", "tire", "rim", "brakedisc", "21256", "phong21sg", "phong22sg")
NEVER = ("engine", "lightemissive", "badge", "textured", "plate", "seatbeltlogo", "phong15sg", "phong1sg")
LAMP = ("light", "grille", "phong11sg", "phong17sg", "phong19sg")


def sort_of(material):
    m = material.lower()
    if "caliper" in m or "calliper" in m:
        return "caliper"
    if any(k in m for k in NEVER) or "windowinside" in m:
        return "never"
    if any(k in m for k in WHEEL):
        return "wheel"
    if "window" in m or "glass" in m or "phong2sg" in m or "phong13sg" in m or "phong3sg" in m:
        return "glass"
    if any(k in m for k in LAMP):
        return "lamp"
    if "paint" in m or "phong4sg" in m or "phong6sg" in m:
        return "paint"
    if "interior" in m or "phong14sg" in m or "phong18sg" in m:
        return "room"
    return "other"


def visible(p, tree, eyes=None, look=None, near=2e-4):
    """1 when the front of a face can be seen, -1 when only its back can, else 0. From points, or from far away in the directions `look`."""
    face = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    face /= np.maximum(np.linalg.norm(face, axis=1, keepdims=True), 1e-12)
    state = np.zeros(len(p), int)
    for i, (c, f) in enumerate(zip(p.mean(1), face)):
        if eyes is not None:
            way = eyes - c
            far = np.linalg.norm(way, axis=1)
            way = way / far[:, None]
        else:
            way, far = look, None
        dots = way @ f
        for side in (1, -1):
            start = Vector(c + f * side * near)
            ok = np.flatnonzero(dots * side > .04)
            if far is None:
                hit = any(tree.ray_cast(start, Vector(way[k]))[0] is None for k in ok)
            else:
                hit = any(tree.ray_cast(start, Vector(way[k]), far[k])[0] is None for k in ok)
            if hit:
                state[i] = side
                break
    return state


def widen(p, state):
    """Keeps one more ring, so rays that missed leave no holes."""
    _, ids = np.unique(np.round(p.reshape(-1, 3), 4), axis=0, return_inverse=True)
    ids = ids.reshape(-1, 3)
    touched, back = np.zeros(ids.max() + 1, bool), np.zeros(ids.max() + 1, bool)
    touched[ids[state != 0]] = True
    back[ids[state == -1]] = True
    more = (state == 0) & (touched[ids].sum(1) >= 2)
    return np.where(more, np.where(back[ids].any(1), -1, 1), state)


def in_outline(q, outline):
    y, z = q[:, 0], q[:, 1]
    inner = np.zeros(len(q), bool)
    for (y0, z0), (y1, z1) in zip(outline, outline[1:] + outline[:1]):
        inner ^= ((z0 > z) != (z1 > z)) & (y < (y1 - y0) * (z - z0) / (z1 - z0 + 1e-12) + y0)
    return inner


def cut_soup(soup, outline, wall):
    """The part of a soup inside a door outline and outside |x| = wall, cut cleanly, and the rest."""
    door, rest = Soup(), Soup()
    ends = np.array(outline)
    for p, n, m, c in zip(soup.p, soup.n, soup.m, soup.c):
        for key in np.unique(np.column_stack([m, np.round(c[:, 0], 4)]), axis=0):
            g = (m == key[0]) & np.all(np.round(c[:, 0], 4) == key[1:], 1)
            q, k = p[g], n[g]
            near = (q[..., 0].max(1) > wall) & (q[..., 1].max(1) > ends[:, 0].min()) & (q[..., 1].min(1) < ends[:, 0].max()) \
                & (q[..., 2].max(1) > ends[:, 1].min()) & (q[..., 2].min(1) < ends[:, 1].max())
            rest.add(q[~near], k[~near], KINDS[int(key[0])], key[1:]) if (~near).any() else None
            q, k = q[near], k[near]
            for (y0, z0), (y1, z1) in zip(outline, outline[1:] + outline[:1]):
                if not len(q):
                    break
                across = np.array([0, z1 - z0, y0 - y1])
                across = across / np.linalg.norm(across)
                along = np.array([0, y1 - y0, z1 - z0])
                size = np.linalg.norm(along)
                s = (q - [0, y0, z0]) @ (along / size)
                touch = (s.max(1) > -.002) & (s.min(1) < size + .002)
                a, b = split(q[touch], k[touch], across, across @ np.array([0, y0, z0])) if touch.any() else ((q[:0], k[:0]),) * 2
                q, k = np.concatenate([q[~touch], a[0], b[0]]), np.concatenate([k[~touch], a[1], b[1]])
            if not len(q):
                continue
            w = in_outline(q.mean(1)[:, 1:], outline) & (q[..., 0].mean(1) > wall)
            for to, s in ((door, w), (rest, ~w)):
                if s.any():
                    to.add(q[s], k[s], KINDS[int(key[0])], key[1:])
    return door, rest


def tidy(soup, target, sharp=38, shading=.35, crumbs=.004):
    if not soup.count():
        return soup
    s = simplify(smooth(soup, sharp), target, shading, crumbs)
    if s.count() > target * 1.12:
        s = simplify(smooth(welded(soup), 180), target, .1, .02)
        s = smooth(s, sharp)
    for crumb in (.03, .05, .08, .12):                  # many small loose pieces: the smallest only stay in the pictures
        if s.count() <= target * 1.12:
            break
        p, n, m, c = soup.all()
        stays = np.zeros(len(p), bool)
        for g, lo, hi in pieces(p):
            stays[g] = np.linalg.norm(hi - lo) > crumb
        less = Soup()
        less.p, less.n, less.m, less.c = [p[stays]], [n[stays]], [m[stays]], [c[stays]]
        t = smooth(simplify(smooth(welded(less), 180), target, .05, .03), sharp) if stays.any() else s
        s = t if t.count() < s.count() else s
    print("   tidy", soup.count(), "->", s.count(), "of", target, flush=True)
    return s


def shape_only(soup, target, crumb=.035, angle=42):
    """Fewer triangles by the shape alone, without the pieces that are smaller than `crumb`. For parts with one material, whose pictures carry the rest."""
    import fast_simplification
    p, _, m, _ = soup.all()
    big = np.zeros(len(p), bool)
    for g, lo, hi in pieces(p):
        big[g] = np.linalg.norm(hi - lo) > crumb
    if not big.any():
        return soup
    points, t = np.unique(np.round(p[big].reshape(-1, 3), 4), axis=0, return_inverse=True)
    t = t.reshape(-1, 3)
    if len(t) > target:
        points, t = fast_simplification.simplify(points.astype(np.float32), t.astype(np.int32), target_count=target, agg=4)[:2]
    q = points[t].astype(float)
    n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
    ok = np.linalg.norm(n, axis=1) > 1e-10
    q, n = q[ok], n[ok] / np.linalg.norm(n[ok], axis=1, keepdims=True)
    return smooth(Soup().add(q, np.repeat(n[:, None], 3, 1), MATERIALS[m[0]], (1, 1, 1)), angle)


def closest(soup, target, sharp, shading, crumbs):
    """Tries both ways to get fewer triangles and keeps the one that stays closer to the detailed shape."""
    p = soup.all()[0]
    if not len(p):
        return soup
    size = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)
    test = p.mean(1)[np.random.default_rng(0).choice(len(p), 4000, p=size / size.sum())]
    found = []
    for s in (tidy(soup, target, sharp, shading, crumbs), shape_only(soup, target, angle=sharp), shape_only(soup, target, .06, sharp)):
        tree = tree_of(s.all()[0])
        found.append((np.mean([tree.find_nearest(Vector(v))[3] for v in test]) * (1 + max(0, s.count() / target - 1.02)), s))
    print("   away from the detailed shape, in mm:", [round(f[0] * 1000, 2) for f in found], flush=True)
    return min(found, key=lambda f: f[0])[1]


def low_mesh(name, soup, extra=None):
    """Blender object with its own material slots, colours and shading."""
    p, n, m, c = soup.all()
    size = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)
    p, n, m, c = [a[size > 1e-9] for a in (p, n, m, c)]
    key = np.round(np.concatenate([p, np.repeat(m[:, None, None], 3, 1)], 2).reshape(-1, 4), 5)
    _, first, ids = np.unique(key, axis=0, return_index=True, return_inverse=True)
    t = ids.reshape(-1, 3)
    ok = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
    once = np.zeros(len(t), bool)
    once[np.unique(np.sort(t, 1), axis=0, return_index=True)[1]] = True
    ok &= once
    t, n, m, c = t[ok], n[ok], m[ok], c[ok]
    me = bpy.data.meshes.new(name)
    me.from_pydata(p.reshape(-1, 3)[first].tolist(), [], t.tolist())
    used = sorted(set(m.tolist()))
    for k in used:
        me.materials.append(bpy.data.materials[KINDS[k]])
    me.polygons.foreach_set("material_index", [used.index(k) for k in m])
    me.polygons.foreach_set("use_smooth", np.ones(len(m), bool))
    me.uv_layers.new(name="UVMap")
    a = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
    a.data.foreach_set("color", np.concatenate([c.reshape(-1, 3), np.ones((len(c) * 3, 1))], 1).ravel())
    me.color_attributes.render_color_index = me.color_attributes.active_color_index = 0
    n = n.reshape(-1, 3)
    me.normals_split_custom_set((n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)).tolist())
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return o


def unwrap(objects, important, size, padding=6):
    """Lays the objects out on one picture without overlaps. `important(name, points)` says how much bigger than normal a face should be there.
    Blender's own way made a piece out of nearly every triangle of these shapes and filled 11% of the picture, this one fills about 75%."""
    import xatlas
    atlas, faces = xatlas.Atlas(), []
    for o in objects:
        t = np.array([f.vertices[:] for f in o.data.polygons])
        v = np.array([x.co[:] for x in o.data.vertices])
        points, ids = np.unique(np.round(v, 5), axis=0, return_inverse=True)
        t = ids.reshape(-1)[t]
        weight = np.array([important(o.name, q[None]) for q in points[t].mean(1)])
        for w in np.unique(weight):
            k = np.flatnonzero(weight == w)
            used, few = np.unique(t[k], return_inverse=True)
            atlas.add_mesh((points[used] * w).astype(np.float32), few.reshape(-1, 3).astype(np.uint32))
            faces.append((o, k))
    charts, pack = xatlas.ChartOptions(), xatlas.PackOptions()
    charts.max_cost, charts.normal_seam_weight, charts.max_iterations = 4, 1, 2
    pack.resolution, pack.padding, pack.bilinear = size, padding, True
    atlas.generate(charts, pack)
    uvs = {o.name: np.zeros((len(o.data.loops), 2)) for o in objects}
    for i, (o, k) in enumerate(faces):
        _, t, uv = atlas[i]
        uvs[o.name][(k[:, None] * 3 + np.arange(3)).ravel()] = uv[t].reshape(-1, 2)
    for o in objects:
        o.data.uv_layers.active.data.foreach_set("uv", uvs[o.name].astype(np.float32).ravel())
    print(f"   unwrapped {len(objects)} parts into {atlas.chart_count} pieces, {np.max(atlas.utilization) * 100:.0f}% of the picture used", flush=True)


def high_mesh(parts):
    """One detailed object for each source material, with its own UVs, for the pictures."""
    out = []
    for name in sorted({q.material for q in parts}):
        some = [q for q in parts if q.material == name and len(q.p)]
        if not some:
            continue
        p, n, uv = (np.concatenate([getattr(q, k) for q in some]) for k in ("p", "n", "uv"))
        me = bpy.data.meshes.new("high " + name)
        me.from_pydata(p.reshape(-1, 3).tolist(), [], np.arange(len(p) * 3).reshape(-1, 3).tolist())
        me.materials.append(bpy.data.materials[name])
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.ravel())
        me.polygons.foreach_set("use_smooth", np.ones(len(p), bool))
        me.normals_split_custom_set(n.reshape(-1, 3).tolist())
        o = bpy.data.objects.new("high " + name, me)
        bpy.context.collection.objects.link(o)
        out.append(o)
    return out


def solid_grilles(parts):
    """Holes of a grille become black, so the flat sheet looks deep in the pictures."""
    for name in {q.material for q in parts}:
        m = bpy.data.materials[name]
        b, tree = ins.shader(m), m.node_tree
        if not b.inputs["Alpha"].is_linked:
            b.inputs["Alpha"].default_value = 1
            continue
        alpha = b.inputs["Alpha"].links[0].from_socket
        mix = tree.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        a, c = [i for i in mix.inputs if i.type == "RGBA"]
        a.default_value = (.004, .004, .005, 1)
        if b.inputs["Base Color"].is_linked:
            tree.links.new(b.inputs["Base Color"].links[0].from_socket, c)
        else:
            c.default_value = b.inputs["Base Color"].default_value
        tree.links.new(alpha, mix.inputs[0])
        tree.links.new(next(o for o in mix.outputs if o.type == "RGBA"), b.inputs["Base Color"])
        tree.links.remove(b.inputs["Alpha"].links[0])
        b.inputs["Alpha"].default_value = 1


def soup_of(o):
    """Back from a Blender object, with UVs."""
    me = o.data
    me.calc_loop_triangles()
    t = np.array([x.loops[:] for x in me.loop_triangles])
    v = np.array([me.vertices[l.vertex_index].co[:] for l in me.loops])
    n = np.array([x.vector[:] for x in me.corner_normals])
    uv = np.array([x.uv[:] for x in me.uv_layers[0].data])
    c = np.empty(len(me.loops) * 4)
    me.color_attributes[0].data.foreach_get("color", c)
    names = [s.name.split(".")[0] for s in me.materials]
    m = np.array([KINDS.index(names[x.material_index]) for x in me.loop_triangles])
    return v[t], n[t], uv[t], c.reshape(-1, 4)[t][..., :3], m


def lighter(o, target, name, flat_glass=False):
    """The same part with fewer triangles and the same UVs."""
    p, n, uv, c, m = soup_of(o)
    if flat_glass:
        g = m == KINDS.index(GLASS)
        m = np.where(g, KINDS.index(PAINT), m)
        c = np.where(g[:, None, None], .012, c)
    best = None
    for weight in (2., .6, .1):
        corner = np.concatenate([p, n, uv, np.repeat(m[:, None, None], 3, 1), c], 2).reshape(-1, 12)
        _, first, ids = np.unique(np.round(corner, 4), axis=0, return_index=True, return_inverse=True)
        v = corner[first]
        t = ids.reshape(-1, 3)
        index = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])].astype(np.uint32).reshape(-1).copy()
        for options, error in ((meshoptimizer.SIMPLIFY_PRUNE, .01), (meshoptimizer.SIMPLIFY_PERMISSIVE if hasattr(meshoptimizer, "SIMPLIFY_PERMISSIVE") else 0, 1)):
            out = np.zeros_like(index)
            count = meshoptimizer.simplify_with_attributes(out, index, np.ascontiguousarray(v[:, :3], np.float32), np.ascontiguousarray(v[:, 3:8], np.float32),
                                                           np.array([.3, .3, .3, weight, weight], np.float32), target_index_count=target * 3, target_error=error, options=options)
            index = out[:count].copy()
        t = index.reshape(-1, 3)
        if best is None or len(t) < len(best[1]):
            best = v, t
        if len(t) <= target * 1.15:
            break
    v, t = best
    if len(t) > target * 1.3:                             # seams hold it back: Blender's own way moves over them
        q = o.copy()
        q.data = o.data.copy()
        q.name = q.data.name = name
        bpy.context.collection.objects.link(q)
        if flat_glass:
            for i, s in enumerate(q.data.materials):
                if s.name.split(".")[0] == GLASS:
                    q.data.materials[i] = bpy.data.materials[PAINT]
        ins.only([q])
        d = q.modifiers.new("fewer", "DECIMATE")
        d.ratio = target / len(p)
        bpy.ops.object.modifier_apply(modifier=d.name)
        return q
    s = Soup()
    s.p, s.n, s.m, s.c = [v[t][..., :3]], [v[t][..., 3:6]], [v[t[:, 0], 8].astype(int)], [v[t][..., 9:]]
    made = low_mesh_uv(name, s, v[t][..., 6:8])
    made.location = o.location
    return made


def low_mesh_uv(name, soup, uv):
    p, n, m, c = soup.all()
    points, ids = np.unique(np.round(p.reshape(-1, 3), 5), axis=0, return_inverse=True)
    t = ids.reshape(-1, 3)
    ok = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
    once = np.zeros(len(t), bool)
    once[np.unique(np.sort(t, 1), axis=0, return_index=True)[1]] = True
    ok &= once
    t, n, m, c, uv = t[ok], n[ok], m[ok], c[ok], uv[ok]
    me = bpy.data.meshes.new(name)
    me.from_pydata(points.tolist(), [], t.tolist())
    used = sorted(set(m.tolist()))
    for k in used:
        me.materials.append(bpy.data.materials[KINDS[k]])
    me.polygons.foreach_set("material_index", [used.index(k) for k in m])
    me.polygons.foreach_set("use_smooth", np.ones(len(m), bool))
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.ravel())
    a = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
    a.data.foreach_set("color", np.concatenate([c.reshape(-1, 3), np.ones((len(c) * 3, 1))], 1).ravel())
    me.color_attributes.render_color_index = me.color_attributes.active_color_index = 0
    me.normals_split_custom_set(n.reshape(-1, 3).tolist())
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return o


def joined(objects, name, origin=(0, 0, 0)):
    objects = [o for o in objects if o is not None]
    ins.only(objects, objects[0])
    if len(objects) > 1:
        bpy.ops.object.join()
    o = objects[0]
    o.name = o.data.name = name
    o.data.transform(Matrix.Translation(-Vector(origin)))
    o.location = origin
    return o


def copy(o, matrix, name):
    q = o.copy()
    q.data = o.data.copy()
    bpy.context.collection.objects.link(q)
    n = np.array([x.vector[:] for x in q.data.corner_normals])
    r = np.array(matrix)[:3, :3]
    q.data.transform(matrix)
    n = n @ np.linalg.inv(r)
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    if np.linalg.det(r) < 0:
        q.data.flip_normals()                           # turns the order of the corners around, the first one stays
        k = np.arange(len(n)).reshape(-1, 3)
        n = n[k[:, [0, 2, 1]].ravel()]
    q.data.normals_split_custom_set(n.tolist())
    q.name = q.data.name = name
    return q


def count(o):
    o.data.calc_loop_triangles()
    return len(o.data.loop_triangles)


def main(key, source, out, quick=False):
    car = CARS[key]
    name = car["name"]
    os.makedirs(out, exist_ok=True)
    parts = [q.mirrored() for q in read(source, car["length"])]      # mirrored: the driver sits on the right, as in India
    for m in list(bpy.data.materials):
        m.use_nodes = True
    looks = {q.material: Finish(bpy.data.materials[q.material]) for q in parts}
    kinds = {q.material: car.get("sort", {}).get(q.material, sort_of(q.material)) for q in parts}
    if quick:
        print({k: v for k, v in sorted(kinds.items())})
    # wheels first: their middle gives the axles
    wheel = {}
    for q in parts:
        if kinds[q.material] == "wheel":
            for g, lo, hi in pieces(q.p) :
                at = (lo + hi) / 2
                if abs(at[0]) < .5 or (hi - lo)[0] > .6:  # parts of the axles between the wheels
                    continue
                wheel.setdefault((at[0] > 0, at[1] < 0), []).append(q.only(np.arange(len(q.p))[g]))
    size = {}
    for k, l in wheel.items():
        a = np.concatenate([q.p for q in l]).reshape(-1, 3)
        size[k] = a.min(0), a.max(0)
    axle = {end: tuple(np.mean([[(size[s, end][0][i] + size[s, end][1][i]) / 2 for i in (1, 2)] + [(size[s, end][1][2] - size[s, end][0][2]) / 2,
            abs(size[s, end][0][0] + size[s, end][1][0]) / 2, size[s, end][1][0] - size[s, end][0][0]] for s in (True, False)], 0)) for end in (True, False)}
    shift = -(axle[True][0] + axle[False][0]) / 2
    print("axles y, z, radius, x, width", {("front" if k else "rear"): np.round(v, 3).tolist() for k, v in axle.items()}, "shift", round(shift, 3))

    if "cover" in car:                                  # the covers on the wheels are part of the body in the file
        for q in [q for q in parts if kinds[q.material] in ("paint", "other")]:
            stays = np.ones(len(q.p), bool)
            for g, lo, hi in pieces(q.p):
                at = (lo + hi) / 2
                for end in (True, False):
                    if abs(at[0]) > .5 and np.hypot(at[1] - axle[end][0], at[2] - axle[end][1]) < .04 and (hi - lo)[1] < axle[end][2] * 1.9:
                        wheel[at[0] > 0, end].append(q.only(np.arange(len(q.p))[g]))
                        stays[g] = False
            q.p, q.n, q.uv = q.p[stays], q.n[stays], q.uv[stays]
        parts = [q for q in parts if len(q.p)]

    low, high = (np.array(v, float) for v in car["cabin"])
    in_room = lambda p: np.all((p.mean(1) > low) & (p.mean(1) < high), 1)
    body = [q for q in parts if kinds[q.material] in ("paint", "other", "lamp", "room")]
    glass = [q for q in parts if kinds[q.material] == "glass"]
    window = []                                         # only real windows of the room count as glass
    lamp_glass = []
    for q in glass:
        for g, lo, hi in pieces(q.p):
            at = (lo + hi) / 2
            one = q.only(g)
            (window if low[1] - .1 < at[1] < high[1] + .15 and hi[2] > car.get("sill", .85) and np.linalg.norm(hi - lo) > .2 else lamp_glass).append(one)
    wheels_all = [q.p for l in wheel.values() for q in l]
    look = rays(car.get("rays", 90), -.12)
    closed = tree_of(*[q.p for q in body], *[q.p for q in window], *wheels_all)
    open_ = tree_of(*[q.p for q in body])
    outline = [tuple(v) for v in car["door"]]
    wall = car["wall"]

    skin, lamps, room, hinted = Soup(), [], [], 0
    quant = lambda c: np.round(np.clip(c, 0, 1) ** .4545 * 16) / 16
    mid = (low + high) / 2
    eyes = [(s * x, y, z) for s in (-1, 1) for x, y, z in car.get("eyes", [(.36, .05, .95), (.36, -.25, .85), (.30, .30, 1.0)])] + [(0, 0, .98)]
    beside = np.array([(s * 1.5, y, z) for s in (-1, 1) for y in (-.5, 0, .5) for z in (.7, 1.5)] + [(0, -2.4, 1.5), (0, .3, .75)])
    no_door = tree_of(*[q.p[~((np.abs(q.p.mean(1)[:, 0]) > wall) & in_outline(q.p.mean(1)[:, 1:], outline))] for q in body])
    eyes = np.array(eyes)
    for q in body:
        kind, f = kinds[q.material], looks[q.material]
        seen_out = widen(q.p, visible(q.p, closed, look=look))
        within = in_room(q.p)
        if kind == "room":
            seen_out[within] = 0
        left = seen_out == 0
        inner = np.zeros(len(q.p), int)
        test = np.flatnonzero(within & (left | (np.abs(q.p.mean(1)[:, 0]) < wall + .2) if kind != "paint" else within & left))
        if len(test):
            one = visible(q.p[test], open_, eyes=eyes)
            two = visible(q.p[test], no_door, eyes=beside)
            inner[test] = np.where(one != 0, one, two)
            inner = np.where(within, widen(q.p, inner), 0)
        inner[~left] = 0
        if (inner != 0).any():
            room.append(q.only(inner != 0, inner == -1))
        use = (seen_out != 0)
        if not use.any():
            continue
        part = q.only(use, seen_out == -1)
        if kind == "lamp":
            lamps.append(part)
            continue
        hp, hn, hc = [], [], quant(f.at(part.uv))
        for lo, hi, colour in car.get("repaint", []):  # letters painted on the body, which must go
            at = part.p.mean(1) * [1, 1, 1]
            at[:, 0] = np.abs(at[:, 0])
            hc[np.all((at > lo) & (at < hi), 1)] = quant(np.array(colour))
        dull = any(k in q.material for k in car.get("dull", ()))
        dark = hc.max(1) < .24                          # one black: every extra colour border keeps triangles alive
        hc[dark] = .135
        for tone in np.unique(hc, axis=0):
            g = np.all(hc == tone, 1)
            a, b = half(part.p[g], part.n[g])
            # the numbers for metal in these files are the same for a whole material, so only bright grey parts count as chrome
            chrome = f.metal > .55 and f.rough < .6 and kind != "paint" and tone.min() > .55 and np.ptp(tone) < .15
            shine = RUBBER if dull else METAL if chrome else PAINT if f.rough < .42 or kind == "paint" else RUBBER
            if len(a):
                skin.add(a, b, shine, tone ** 2.2)
    for q in lamp_glass:                                # covers of the lamps stay glass, everything else becomes dark and shiny
        f = looks[q.material]
        a, b = half(q.p, q.n)
        if len(a):
            k = visible(a, tree_of(*[x.p for x in body], *[x.p for x in glass]), look=look)
            a, b = a[k == 1], b[k == 1]
        if len(a):
            red = "red" in q.material.lower() or "phong3sg" in q.material.lower()
            front = a[..., 1].mean() < -1
            skin.add(a, b, GLASS if front else PAINT, (.30, .006, .006) if red else (.012, .012, .012))
    panes = Soup()
    for q in window:
        a, b = half(q.p, q.n)
        if len(a):
            k = visible(a, tree_of(*[x.p for x in body], *[x.p for x in glass]), look=look)
            if (k == 1).any():
                panes.add(a[k == 1], b[k == 1], GLASS, (.02, .02, .022))
    print("half outside", skin.count(), "windows", panes.count(), "lamps and grilles", sum(len(q.p) for q in lamps), "room", sum(len(q.p) for q in room), flush=True)

    if os.environ.get("CAR_CACHE"):
        import pickle
        pickle.dump((skin, panes, lamps, room), open(os.environ["CAR_CACHE"], "wb"))
    finishes()
    for extra in (DETAIL, ins.INSIDE):
        m = ins.flat(extra, (1, 1, 1))
        m["own"] = True
    B = car.get("budget", {})
    door_skin, shell = cut_soup(skin, outline, wall)
    door_pane, shell_pane = cut_soup(panes, outline, wall - .1)
    shell = tidy(shell, B.get("body", 3900)).join(tidy(shell_pane, 170, 60))
    door_low = tidy(door_skin, B.get("door", 640)).join(tidy(door_pane, 60, 60))
    print("outside half", shell.count(), "door", door_low.count(), flush=True)

    # lamps and grilles: one side, the other is its mirror image
    lamp_soup = Soup()
    for q in lamps:
        a, b = half(q.p, q.n)
        if len(a):
            lamp_soup.add(a, b, DETAIL, (1, 1, 1))
    lamp_low = tidy(lamp_soup, B.get("lamps", 420), 50)
    lamp_door, lamp_low = cut_soup(lamp_low, outline, wall)

    # one wheel for all four, taken from the front left before the mirror
    k = (True, True)
    wy, wz, wr, wx, ww = axle[True]
    source_wheel = [q.only(np.ones(len(q.p), bool)) for q in wheel[k]]
    for q in source_wheel:
        q.p = q.p - np.array([(size[k][0][0] + size[k][1][0]) / 2, wy, wz])
    ws = Soup()
    spin = np.array([(math.cos(a) * math.cos(b), math.sin(b) , math.cos(b) * math.sin(a)) for a, b in [(0, 0)] + [(e, t) for e in (.35, -.35, .7, -.7) for t in (0, .5, -.5)]] +
                    [(0, math.cos(t), math.sin(t)) for t in np.linspace(0, 6.28, 14)] + [(-.3, math.cos(t), math.sin(t)) for t in np.linspace(0, 6.28, 9)])
    spin /= np.linalg.norm(spin, axis=1, keepdims=True)
    wt = tree_of(*[q.p for q in source_wheel])
    kept = []
    rim = car.get("rim", .82)
    away = lambda q: np.linalg.norm(q.p.mean(1)[:, 1:], axis=1) / wr
    face = lambda q: np.abs(np.cross(q.p[:, 1] - q.p[:, 0], q.p[:, 2] - q.p[:, 0]) @ [1, 0, 0]) / np.maximum(np.linalg.norm(np.cross(q.p[:, 1] - q.p[:, 0], q.p[:, 2] - q.p[:, 0]), axis=1), 1e-12)
    source_wheel = plain(source_wheel, lambda q: (away(q) > rim) & (face(q) > .35), "plain tyre", (.016, .016, .017), 0, .75)
    source_wheel = plain(source_wheel, lambda q: (away(q) < car.get("cap", .12)) & (q.p[..., 0].mean(1) > 0), "plain cap", (.05, .05, .055), .8, .35, (1, 0, 0))
    for q in source_wheel:
        s = widen(q.p, visible(q.p, wt, look=spin))
        if (s != 0).any():
            q = q.only(s != 0, s == -1)
            kept.append(q)
            ws.add(q.p, q.n, DETAIL, (1, 1, 1))
    cover = Soup()
    if "cover" in car:                                  # a flat cover over the rim: a clean round one, or its edge gets corners
        p, n, m, c = ws.all()
        turn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        turn /= np.maximum(np.linalg.norm(turn, axis=1, keepdims=True), 1e-12)
        far, x = np.linalg.norm(p[..., 1:], axis=2).max(1) / wr, p[..., 0].mean(1)
        lid = (turn[:, 0] > .8) & (far < car["cover"] + .02)
        deep = np.quantile(x[lid], .5)
        lid &= x > deep - .03
        ws = Soup()
        ws.p, ws.n, ws.m, ws.c = [p[~lid]], [n[~lid]], [m[~lid]], [c[~lid]]
        a = np.linspace(0, 2 * math.pi, 41)
        rim_, hub = (np.stack([np.full(41, deep + d), np.cos(a) * wr * k, np.sin(a) * wr * k], 1) for d, k in ((0, car["cover"]), (.004, .3)))
        mid_ = np.tile([deep + .004, 0, 0], (40, 1))
        q = np.concatenate([np.stack([rim_[:-1], rim_[1:], hub[1:]], 1), np.stack([rim_[:-1], hub[1:], hub[:-1]], 1), np.stack([hub[:-1], hub[1:], mid_], 1)])
        cover.add(q, np.tile([1., 0, 0], (len(q), 3, 1)), DETAIL, (1, 1, 1))
    wheel_low = closest(ws, B.get("wheel", 1150) - cover.count(), 45, car.get("wheel_shading", .2), .01).join(cover)
    print("wheel", ws.count(), "->", wheel_low.count(), "lamps", lamp_low.count(), flush=True)

    # the room: its door panels go to the doors
    if "ring" in car:
        at, big = np.array(car["ring"][0]) * [-1, 1, 1], np.array(car["ring"][1])
        car["steering"] = at - big / 2 - .025, at + big / 2 + .025
        room = plain(room, lambda q: (np.linalg.norm((q.p.mean(1) - at)[:, [0, 2]], axis=1) < car.get("hub", .045)) & (np.abs(q.p.mean(1)[:, 1] - at[1]) < big[1] / 2 + .05),
                     "plain hub", car.get("hub_colour", (.02, .02, .022)), 0, .5, (0, .87, .5))
    whole = Soup()
    for q in room:
        whole.add(q.p, q.n, ins.INSIDE, (1, 1, 1))
    steer_box = car.get("steering")
    steering_low = None
    if steer_box:
        lo, hi = np.array(steer_box[0]), np.array(steer_box[1])
        a, b = whole.all()[:2]
        inner = np.zeros(len(a), bool)
        for g, l, h in pieces(a):
            c = (l + h) / 2
            if np.all(l > lo) and np.all(h < hi):
                inner[g] = True
        steering = Soup().add(a[inner], b[inner], ins.INSIDE, (1, 1, 1))
        whole = Soup().add(a[~inner], b[~inner], ins.INSIDE, (1, 1, 1))
        away = np.linalg.norm(a[inner].reshape(-1, 3) - at, axis=1) / big[0]
        rim = a[inner].reshape(-1, 3)[(away > .43) & (away < .54)]
        axis = np.linalg.svd(rim - rim.mean(0), full_matrices=False)[2][2] * [0, 1, 1]
        axis *= np.sign(axis[1]) / np.linalg.norm(axis)
        steering_low = closest(steering, B.get("steering", 520), 60, .15, .01)
    wall_in = car.get("wall_in", wall + .02)
    right, rest = cut_soup(whole, outline, wall_in)
    flip = np.diag([-1., 1, 1])
    left, rest = cut_soup(rest.moved(flip, 0), outline, wall_in)
    rest = rest.moved(flip, 0)
    card = closest(right, B.get("card", 460), 50, .2, .01)
    edge_door = along(edging(door_paint_outline(door_low), .07), outline)
    edge_hole = along(edging(door_paint_outline(door_low), .11, 1.004, False), outline)
    door_low = door_low.join(edge_door).join(back_of(door_skin, wall, door_low))
    under, lined = tub(car, axle), lining(shell, car, wall)
    spent = 2 * sum(k.count() for k in (shell, edge_hole, under, lined, lamp_low, door_low, lamp_door, card)) + 4 * wheel_low.count() + (steering_low.count() if steering_low else 0)
    inside_low = closest(rest, min(B.get("inside", 8800), int((LIMIT - spent) / 1.01)), 45, .2, .006)
    print("inside", whole.count(), "->", inside_low.count(), "card", card.count(), "steering", steering_low.count() if steering_low else 0, flush=True)

    # objects of the close version
    mirror = Matrix.Diagonal((-1, 1, 1, 1))
    o_body = low_mesh("body", both(shell).join(both(edge_hole)).join(both(under)).join(both(lined)))
    o_door = low_mesh("door", door_low)
    o_lamp = low_mesh("lamp", lamp_low)
    o_lampd = low_mesh("lampdoor", lamp_door) if lamp_door.count() else None
    o_wheel = low_mesh("wheel", wheel_low)
    o_in = low_mesh("inside", inside_low)
    o_card = low_mesh("card", card)
    o_steer = low_mesh("steer", steering_low) if steering_low else None

    for m in [ins.INSIDE, DETAIL]:
        bpy.data.materials[m].use_nodes = True
    unwrap([o_body, o_door], lambda n, p: 1., 2048, 4)
    det = [o for o in (o_lamp, o_lampd, o_wheel) if o]
    unwrap(det, lambda n, p: 1.6 if n.startswith("lamp") else 1., 1024, 4)
    rooms = [o for o in (o_in, o_card, o_steer) if o]
    unwrap(rooms, lambda n, p: 1.6 if n == "steer" else (1.5 if p[:, 1].mean() < -.35 and p[:, 2].mean() > .5 else .8 if p[:, 2].mean() < .3 else 1.), 2048)

    # pictures
    solid_grilles(lamps)
    side = lambda l: [q.only(q.p[..., 0].max(1) > -.02) for q in l]
    size_in, size_det = (512, 512) if quick else (2048, 1024)
    for q in kept:                                      # beside the car, so lamps and wheel share one bake
        q.p = q.p + np.array([0, 0, 3.])
    o_wheel.data.transform(Matrix.Translation((0, 0, 3.)))
    hi = high_mesh(side(lamps) + kept)
    d = ins.bake(det, hi, bpy.data.materials[DETAIL], size_det, .02, quick)
    lampy = car.get("glow_lamps", True)
    save_pictures(d, out, name, "detail")
    o_wheel.data.transform(Matrix.Translation((0, 0, -3.)))
    for o in list(bpy.data.objects):
        if o.name.startswith("high "):
            bpy.data.objects.remove(o)
    for m in {q.material for q in room}:                # leather and plastic that the file calls metal
        b = ins.shader(bpy.data.materials[m])
        if not b.inputs["Metallic"].is_linked:
            b.inputs["Metallic"].default_value = 0
            if not b.inputs["Roughness"].is_linked:
                b.inputs["Roughness"].default_value = max(b.inputs["Roughness"].default_value, .5)
    hi = high_mesh(room)
    d = ins.bake(rooms, hi, bpy.data.materials[ins.INSIDE], size_in, .02, quick)
    save_pictures(d, out, name, "inside")
    for o in list(bpy.data.objects):
        if o.name.startswith("high "):
            bpy.data.objects.remove(o)
        else:
            o.hide_render = False

    # the car as it goes into the game
    move = Matrix.Translation((0, shift, 0))
    hx, hy, hz = car["hinge"]
    final = {}
    final["Body"] = joined([copy(o_body, move, "b"), copy(o_lamp, move, "l"), copy(o_lamp, move @ mirror, "m")], "Body")
    for hand, s in (("left", 1), ("right", -1)):
        turn = move @ (mirror if s < 0 else Matrix())
        final["Door_" + hand] = joined([copy(o, turn, "d") for o in (o_door, o_card, o_lampd) if o], "Door_" + hand, (s * hx, hy + shift, hz))
        for front in (True, False):
            y, z, r, x, w = axle[front]
            m = Matrix.Diagonal((w / ww, r / wr, r / wr, 1))
            if s < 0:
                m = Matrix.Rotation(math.pi, 4, "Z") @ m
            n = f"Wheel_{'front' if front else 'rear'}_{hand}"
            q = copy(o_wheel, m, n)
            q.location = (s * x, y + shift, z)
            final[n] = q
    final["Inside"] = joined([copy(o_in, move, "i")], "Inside")
    if o_steer:
        p = np.array([v.co[:] for v in o_steer.data.vertices]) + [0, shift, 0]
        ring = np.array(car["ring"]) * [[-1, 1, 1], [1, 1, 1]]
        at = ring[0] + [0, shift, 0]
        final["Steering_wheel"] = joined([copy(o_steer, move, "s")], "Steering_wheel", at)
        print("steering wheel middle", at.round(3).tolist(), "axis towards the driver", axis.round(3).tolist(), "radius", round(float(np.linalg.norm(p - at, axis=1).max()), 3))
    for o in (o_body, o_door, o_lamp, o_lampd, o_wheel, o_in, o_card, o_steer):
        if o:
            bpy.data.objects.remove(o)
    counts = [write(final, out, name, 0)]
    for lod, share in ((1, {"Body": 4300, "Door": 480, "Wheel": 480, "Inside": 1700, "Steering": 150}), (2, {"Body": 1900, "Door": 230, "Wheel": 230})):
        made = {}
        for n, o in final.items():
            goal = next((v for k, v in share.items() if n.startswith(k)), None)
            if goal:
                made[n] = lighter(o, goal, n + "_x", lod == 2)
                made[n].location = o.location
        counts.append(write(made, out, name, lod))
        for o in made.values():
            bpy.data.objects.remove(o)
    hub = {} if not o_steer else dict(steering=[round(float(v), 4) for v in (-at[0], at[2], -at[1])], steering_axis=[round(float(v), 4) for v in (-axis[0], axis[2], -axis[1])], steering_radius=round(float(ring[1][0] / 2), 4))
    json.dump(dict(hub, name=name, hinge_right=[hx, hz, round(-(hy + shift), 4)], triangles=counts,
                   wheels={("front" if k else "rear"): dict(side=round(float(v[3]), 4), up=round(float(v[1]), 4), forward=round(float(-(v[0] + shift)), 4), radius=round(float(v[2]), 4), width=round(float(v[4]), 4)) for k, v in axle.items()}),
              open(os.path.join(out, name + ".json"), "w"), indent=1)      # places as the game counts them: x right, y up, z forward, metres
    print("DONE", name, counts)


def door_paint_outline(door):
    s = Soup()
    for p, n, m, c in zip(door.p, door.n, door.m, door.c):
        k = (m != KINDS.index(GLASS)) & (p[..., 2].min(1) < 2)
        s.p.append(p[k]), s.n.append(n[k]), s.m.append(m[k]), s.c.append(c[k])
    return s


def save_pictures(found, out, name, kind):
    from PIL import Image
    folder = os.path.join(out, "_")
    os.makedirs(folder, exist_ok=True)
    ins.pictures(found, folder, name, (lambda c: np.clip(c, 0, 1) ** .64) if kind == "inside" else (lambda c: np.clip(c, 0, 1) ** .9))      # dark leather would be one black hole on a phone
    for f in os.listdir(folder):
        os.replace(os.path.join(folder, f), os.path.join(out, f.replace("_inside_", f"_{kind}_")))
    os.rmdir(folder)


def write(parts, out, name, lod):
    for n, o in parts.items():
        o.name = o.data.name = n
        for a in o.data.color_attributes:
            a.name = "Color"
        o.data.validate(verbose=lod == 0)
    ins.only(list(parts.values()))
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, f"{name}_lod{lod}.glb"), export_format="GLB", use_selection=True, export_yup=True, export_image_format="NONE",
                              export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_tangents=False, export_animations=False)
    total = {n: count(o) for n, o in parts.items()}
    print(f"lod{lod}", sum(total.values()), total, flush=True)
    for n, o in parts.items():
        o.name = o.data.name = n + "_kept"
    return sum(total.values())


if __name__ == "__main__":
    MATERIALS += [DETAIL, ins.INSIDE]                   # Soup, reduce and rough find materials by their place in this list
    main(sys.argv[1], sys.argv[2], sys.argv[3], len(sys.argv) > 4)
