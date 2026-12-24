"""Building blocks for the rooms inside the mansion: walls, floors, lamps, furniture, and boxes the player cannot walk through.

Used by build_mansion_inside.py and build_mansion_wing.py. Importing it empties the Blender scene.
Metres, front of the house faces -Y, Z up. Needs: pip install bpy numpy
"""
import copy
import json
import math
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from building import HERE, Part, add_curve, back, emblem, front, left, materials, right  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
rng = np.random.default_rng(5)

# base colour, metallic, roughness, glow: only for previews. Cloth, paint and plaster are near white and get their colour from the mesh.
materials({
    "plaster": ((.86, .82, .75), 0, .6, 0), "trim": ((.82, .74, .63), 0, .45, 0), "marble": ((.012, .011, .013), 0, .1, 0),
    "floor": ((.8, .73, .63), 0, .12, 0), "parquet": ((.3, .15, .07), 0, .3, 0), "gold": ((.92, .62, .22), 1, .25, 0),
    "wood": ((.16, .06, .025), 0, .35, 0), "black": ((.018, .018, .02), .3, .4, 0), "cloth": ((.9, .9, .9), 0, .85, 0),
    "paint": ((.9, .9, .9), 0, .3, 0), "leaf": ((.06, .2, .03), 0, .5, 0), "light": ((1, .82, .55), 0, .5, 4),
    "crystal": ((.85, .9, .95), .6, .05, 0), "mirror": ((.9, .92, .93), 1, .02, 0), "pictures": ((.35, .25, .15), 0, .4, 0),
    "screen": ((.05, .2, .4), 0, .2, 1),
}, {"plaster": 2, "trim": 2, "marble": 6, "floor": 2, "parquet": 2, "cloth": .5, "paint": 1})

CREAM, IVORY, RED, EMERALD = (.93, .87, .76), (1, .97, .9), (.42, .015, .03), (.02, .2, .12)
NAVY, SKY, PURPLE, ORANGE = (.03, .06, .2), (.4, .68, .9), (.13, .05, .25), (.95, .4, .06)
YELLOW, STEEL, CHAR, LEATHER = (.95, .7, .1), (.5, .52, .55), (.05, .05, .06), (.35, .16, .07)
WHITE, SAND = (1, 1, 1), (.62, .47, .25)
G, C1, U, C2 = .45, 4.85, 5.3, 9.5                         # ground floor, its ceiling, upper floor, its ceiling
SLOTS = {                                                  # left, top, width, height in the 2048 picture
    "sheru": (0, 0, 720, 960), "sherini": (720, 0, 540, 720), "chhota_sheru": (1260, 0, 540, 720), "banner": (1800, 0, 248, 720),
    "family": (0, 960, 1024, 640), "coast": (1024, 960, 1024, 576), "bike": (1024, 1536, 512, 512), "car": (1536, 1536, 512, 512),
    "tv": (0, 1600, 796, 448), "arcade": (796, 1600, 228, 448),
}
blocks, ramps, lamps, places, rooms, doorways, windows, pools = [], [], [], [], [], [], [], []
unity = lambda x, y, z: [round(-x, 3), round(z, 3), round(-y, 3)]


def place(x, y, z=0., yaw=0.):
    """Puts an object on the floor. Its front looks to -Y at yaw 0 and to +X at yaw 90."""
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    f = lambda u, d, h: (x + u * c - d * s, y + u * s + d * c, z + h)
    f.info = (x, y, z, yaw)
    return f


def block(at, u0, d0, z0, u1, d1, z1):
    """A box the player cannot walk through."""
    x, y, z = at((u0 + u1) / 2, (d0 + d1) / 2, (z0 + z1) / 2)
    yaw = at.info[3]
    blocks.append({"centre": unity(x, y, z), "size": [round(u1 - u0, 3), round(z1 - z0, 3), round(d1 - d0, 3)], "yaw": round(-yaw % 180, 2)})


def lamp(x, y, z, power, size=.3, colour="warm"):
    lamps.append({"at": [x, y, z], "power": power, "size": size, "colour": colour})


def spot(name, kind, x, y, z, yaw):
    """A place where the game can put a character. yaw is the way he looks, as in place()."""
    places.append({"name": name, "kind": kind, "at": unity(x, y, z), "yaw": round(-yaw % 360, 1)})


class Room(Part):
    def __init__(self, name, outline, z0, z1, wall=CREAM, openings=(), floor="floor"):
        super().__init__(name)
        self.outline, self.z0, self.z1, self.wall_tint, self.openings = outline, z0, z1, wall, openings
        xs, ys = [p[0] for p in outline], [p[1] for p in outline]
        self.x0, self.x1, self.y0, self.y1 = min(xs), max(xs), min(ys), max(ys)
        area = abs(sum(a * d - c * b for (a, b), (c, d) in zip(outline, outline[1:] + outline[:1]))) / 2
        rooms.append({"name": name, "area": round(area, 1), "min": unity(self.x1, self.y1, z0), "max": unity(self.x0, self.y0, z1)})

    def details(self):
        """A second object, detail_NAME, for the small things in this room. The game draws it only close by. Use it like the room."""
        d = copy.copy(self)
        d.name = "detail_" + self.name
        d.v, d.f, d.m, d.uv, d.tints = [], [], [], [], []
        return d

    def side(self, i):
        """Wall i seen from inside: u runs along it, d goes into it. Walk the outline with the wall on the left."""
        p, q = np.array(self.outline[i], float), np.array(self.outline[(i + 1) % len(self.outline)], float)
        long = float(np.linalg.norm(q - p))
        t = (q - p) / long
        f = lambda u, d, z: (p[0] + t[0] * u - t[1] * d, p[1] + t[1] * u + t[0] * d, z)
        f.info = (0, 0, 0, math.degrees(math.atan2(t[1], t[0])))
        return f, long, p, t

    def shell(self, panels=True, split=None, curtains=RED):
        """Walls with their openings, a flat skirting, curtains and thin gold lines. split is the height of a floor in between."""
        for i in range(len(self.outline)):
            at, long, p, t = self.side(i)
            self.at = at
            holes = []
            for k, a, b, lo, hi, kind, deep in self.openings:
                if k == i:
                    along = 0 if abs(t[0]) > .5 else 1
                    u0, u1 = sorted(((a - p[along]) * t[along], (b - p[along]) * t[along]))
                    holes.append((u0, lo, u1, hi, deep, kind))
            busy = []
            for u0, lo, u1, hi, deep, kind in holes:
                self.opening(at, u0, lo, u1, hi, kind)
                space = {-1: .12, 1: .12}
                if kind in ("window", "glassdoor"):
                    a, b = at(u0, 0, 0), at(u1, 0, 0)
                    windows.append({"room": self.name, "from": [round(q, 3) for q in a[:2]], "to": [round(q, 3) for q in b[:2]], "low": lo, "high": hi, "kind": kind,
                                    "min": unity(max(a[0], b[0]), max(a[1], b[1]), lo), "max": unity(min(a[0], b[0]), min(a[1], b[1]), hi)})
                    if curtains:
                        base = self.z0 if split is None or lo < split[0] else split[1]
                        for s, edge in ((-1, u0), (1, u1)):    # a curtain only where the wall beside the window has room for it
                            end = edge + s * .55
                            taken = any(h[1] < hi and h[3] > lo and h[0] - .3 < max(edge + s * .05, end) and h[2] + .3 > min(edge + s * .05, end) for h in holes if h[0] != u0)
                            if .02 < end < long - .02 and not taken:
                                self.curtain(edge - s * .1, s, .6, base + .02, hi + .16, curtains)
                                a, b = sorted((edge - s * .35, edge + s * .55))
                                self.box(a, -.2, hi + .16, b, -.06, hi + .2, "gold", 0, "")
                                space[s] = .62
                busy.append((u0 - space[-1], u1 + space[1], lo, hi))
            self.at, self.tint = at, self.wall_tint
            self.wall(0, self.z0, long, self.z1, [h[:5] for h in holes], "plaster")
            self.tint = WHITE
            for base, top in [(self.z0, self.z1)] if split is None else [(self.z0, split[0]), (split[1], self.z1)]:
                doors = sorted((h[0] - .08, h[2] + .08) for h in holes if h[1] <= base + .15 and h[3] > base + 1)
                for a, b in free(doors, long):
                    if b - a > .1:
                        self.box(a, -.02, base, b, 0, base + .1, "black", 0, "kb"), self.box(a, -.024, base + .1, b, 0, base + .115, "gold", 0, "kb")
                cuts = sorted((max(0, a), min(long, b)) for a, b, lo, hi in busy if lo < top and hi > base)
                for a, b in free(cuts, long):
                    if panels and b - a > .75:                 # large plain panels with thin gold lines between them
                        n = max(1, round((b - a) / 1.6))
                        for k in range(0 if a > .1 else 1, n + (1 if b < long - .1 else 0)):
                            u = min(max(a + (b - a) * k / n, a + .02), b - .02)
                            self.box(u - .009, -.01, base + .115, u + .009, 0, top - .2, "gold", 0, "ktb")
        self.at = front()

    @staticmethod
    def uv2(p, t, u):
        return (p[0] + t[0] * u, p[1] + t[1] * u)

    def mould(self, profile, path, mat, closed=False):
        keep, self.at = self.at, front()
        super().mould(profile, path, mat, closed)
        self.at = keep

    def cornice(self, z, path=None, closed=True, big=1.):
        """Flat band under the ceiling with a gold line, and a strip of hidden light above it."""
        path = path or self.outline
        self.mould([(0, z - .24), (.15, z - .24), (.15, z - .1), (0, z - .1)], path, "trim", closed)
        self.mould([(.15, z - .2), (.157, z - .2), (.157, z - .182), (.15, z - .182)], path, "gold", closed)
        self.mould([(0, z - .1), (.012, z - .1), (.012, z - .02)], path, "light", closed)

    def opening(self, at, u0, lo, u1, hi, kind):
        """Thin black metal frames with a gold edge."""
        self.at = at
        if kind in ("door", "view", "frame"):
            self.frame(u0 - .07, lo, u1 + .07, hi + .07, .07, -.035, 0, "black", 0, False)
            self.frame(u0 - .09, lo, u1 + .09, hi + .09, .02, -.045, 0, "gold", 0, False)
            return
        self.frame(u0, lo, u1, hi, .05, -.01, .08, "black", 0, kind != "glassdoor")
        n = max(1, round((u1 - u0) / 1.4))
        for i in range(1, n):
            c = u0 + (u1 - u0) * i / n
            self.box(c - .025, 0, lo + .05, c + .025, .08, hi - .05, "black", 0, "ktb")

    def curtain(self, u, s, wide, z0, z1, tint, d=-.13):
        """Straight pleated cloth from ceiling to floor. s is the side it hangs on."""
        self.tint = tint
        n = 12
        # both ends lie back against the wall, so nobody sees the open back of a fold
        p = [(u + s * wide * i / n, d + (.045 if i % 2 or i == n or not i else -.045)) for i in range(n + 1)]
        for (a, b), (c, e) in zip(p, p[1:]):
            f = [(a, b, z0), (c, e, z0), (c, e, z1), (a, b, z1)]
            self.poly(f if s > 0 else f[::-1], "cloth")
        self.tint = WHITE

    # floors and ceilings
    def on_floor(self, z):
        self.at = lambda u, d, v: (u, v, z - d)

    def on_ceiling(self, z):
        self.at = lambda u, d, v: (u, -v, z + d)

    def tiles(self, x0, y0, x1, y1, z, rings, middle):
        """Floor with frames in other materials around it. rings is a list of (width, material)."""
        self.on_floor(z)
        for w, mat in rings:
            a = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
            x0, y0, x1, y1 = x0 + w, y0 + w, x1 - w, y1 - w
            b = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
            for i in range(4):
                j = (i + 1) % 4
                self.poly([(a[i][0], 0, a[i][1]), (a[j][0], 0, a[j][1]), (b[j][0], 0, b[j][1]), (b[i][0], 0, b[i][1])], mat)
        if middle:
            self.quad(x0, y0, x1, y1, 0, middle)
        self.at = front()

    def ceiling(self, x0, y0, x1, y1, z, trays=(), deep=.24, inner="wood"):
        """Ceiling with raised trays, lit from a hidden edge. The middle of a tray is warm wood with thin battens, or plaster."""
        self.on_ceiling(z)
        self.tint = IVORY
        self.wall(x0, -y1, x1, -y0, [(a, -e, c, -b, deep) for a, b, c, e in trays], "plaster")
        for a, b, c, e in trays:
            self.tint = IVORY
            self.quad(a, -e, c, -b, deep, "plaster")
            self.tint = WHITE
            self.panel(a - .03, -e - .03, c + .03, -b + .03, "gold", .03, .012)
            self.panel(a + .04, -e + .04, c - .04, -b - .04, "light", .08, .02, deep)
            if inner == "wood":
                m = .55 if min(c - a, e - b) > 2.5 else .3
                p, q, v, w = a + m, -e + m, c - m, -b - m
                self.box(p, deep - .05, q, v, deep, w, "wood", 0, "k")
                self.frame(p - .025, q - .025, v + .025, w + .025, .025, deep - .06, deep, "gold", 0)
                n = round((w - q) / .32)
                for i in range(1, n):                      # shadow gaps between the boards
                    h = q + (w - q) * i / n
                    self.quad(p, h - .014, v, h + .014, deep - .054, "black")
            self.tint = IVORY
        self.tint = WHITE
        self.at = front()

    def slats(self, at, u0, u1, z0, z1, mat="wood", step=.105, light=True):
        """Wall of round upright strips on black, with hidden light and gold at both ends."""
        self.at = at
        self.box(u0, -.012, z0, u1, 0, z1, "black", 0, "kb")
        e = .1 if light else 0
        n = max(1, round((u1 - u0 - 2 * e) / step))
        w = (u1 - u0 - 2 * e) / n
        for i in range(n):
            c, r = u0 + e + w * (i + .5), w * .4
            p = [(c - r, -.012), (c - r * .75, -.042), (c, -.056), (c + r * .75, -.042), (c + r, -.012)]
            for (a, b), (f, g) in zip(p, p[1:]):
                self.poly([(a, b, z0), (f, g, z0), (f, g, z1), (a, b, z1)], mat)
        if light:
            for a, b in ((u0, u0 + .012), (u1 - .012, u1)):
                self.box(a, -.07, z0, b, 0, z1, "gold", 0, "kb")
            self.quad(u0 + .03, z0, u0 + .07, z1, -.016, "light"), self.quad(u1 - .07, z0, u1 - .03, z1, -.016, "light")
        self.box(u0, -.07, z1, u1, 0, z1 + .015, "gold", 0, "k")

    def slabs(self, at, u0, u1, z0, z1, n=3, d=.05, mat="marble"):
        """Wall of big polished stone slabs with gold joints and light along the edge."""
        self.at = at
        self.box(u0, -d, z0, u1, 0, z1, mat, 0, "kb")
        for i in range(n + 1):
            u = u0 + (u1 - u0) * i / n
            self.box(u - .008, -d - .006, z0, u + .008, -d, z1, "gold", 0, "kb")
        for a, b in ((u0 - .05, u0 - .015), (u1 + .015, u1 + .05)):
            self.box(a, -.02, z0, b, 0, z1, "light", 0, "kb")
        self.box(u0 - .008, -d - .006, z1, u1 + .008, 0, z1 + .012, "gold", 0, "k")

    def downlights(self, points, z, power=9):
        self.on_ceiling(z)
        for x, y in points:
            for r0, r1, mat, h in ((.085, .125, "gold", .012), (0, .085, "light", .006)):
                ring = lambda r: [(x + r * math.cos(i * math.pi / 4), -h, -y + r * math.sin(i * math.pi / 4)) for i in range(8)]
                a, b = ring(r0), ring(r1)
                if r0:
                    for i in range(8):
                        self.poly([a[i], b[i], b[(i + 1) % 8], a[(i + 1) % 8]], mat)
                else:
                    self.poly(b, mat)
            lamp(x, y, z - .05, power, .12)
        self.at = front()

    def rug(self, x0, y0, x1, y1, z, colours, weave=True):
        """Thick woven rug: quiet frames of colour with a carved line pattern, and a fringe on the short ends."""
        self.at = front()
        soft = lambda c: SAND if c == YELLOW else c
        self.tint = soft(colours[0])
        self.box(x0, y0, z, x1, y1, z + .022, "cloth", .01, "b")
        rest = colours[1:]
        self.on_floor(z + .025)
        inset = .06
        for i, (w, c) in enumerate(rest):
            self.tint = soft(c)
            a = [(x0 + inset, y0 + inset), (x1 - inset, y0 + inset), (x1 - inset, y1 - inset), (x0 + inset, y1 - inset)]
            inset += w
            b = [(x0 + inset, y0 + inset), (x1 - inset, y0 + inset), (x1 - inset, y1 - inset), (x0 + inset, y1 - inset)]
            if i == len(rest) - 1:
                self.poly([(p, 0, q) for p, q in a], "cloth")
                if weave:
                    self.weave(a[0][0], a[0][1], a[2][0], a[2][1], soft(c))
                break
            for k in range(4):
                j = (k + 1) % 4
                self.poly([(a[k][0], 0, a[k][1]), (a[j][0], 0, a[j][1]), (b[j][0], 0, b[j][1]), (b[k][0], 0, b[k][1])], "cloth")
        self.tint, self.at = WHITE, front()

    def weave(self, x0, y0, x1, y1, tint):
        """Fine diamonds in a slightly different tone, cut off neatly at the edge."""
        bright = sum(tint) / 3
        self.tint = tuple(c * .8 for c in tint) if bright > .35 else tuple(min(1, c * 1.25 + .05) for c in tint)
        w, h = x1 - x0, y1 - y0
        step = max(.62, min(w, h) / 3.2)
        t = .011
        n = math.ceil((w + h) / step)
        for i in range(1, n):
            c = i * step
            for flip in (0, 1):
                a, b = (max(0, c - h), min(c, h)), (min(c, w), max(0, c - w))
                if b[0] - a[0] < .05:
                    continue
                q = [(a[0], a[1] - t), (a[0] + t, a[1]), (b[0], b[1] + t), (b[0] - t, b[1])]
                if flip:
                    self.poly([(x1 - p, -.0015, y0 + min(max(v, 0), h)) for p, v in q], "cloth")
                else:
                    self.poly([(x0 + p, -.0015, y0 + min(max(v, 0), h)) for p, v in q][::-1], "cloth")

    def basin(self, name, x0, y0, x1, y1, top, rim, edge, foot, steps, mat="trim", tint=WHITE, light=True):
        """Swimming pool, 1.9 m deep, open at the top: the game draws the water itself. The rim around it is `edge` wide, stands on `foot` and is made elsewhere.
        steps is (side, from, to): the side they start from (l, r, f or k) and the part of that side."""
        low = top - 1.9
        walls_ = (front(0, y1), [(x0, x1)]), (back(y0), [(-x1, -x0)]), (right(x0), [(y0, y1)]), (left(x1), [(-y1, -y0)])
        for at, [(a, b)] in walls_:                        # they look into the pool
            self.at, self.tint = at, tint
            self.quad(a, low, b, foot, 0, mat)
            self.tint = WHITE
            if light:
                self.box(a, -.02, top - .16, b, 0, top - .12, "gold", 0, "klr"), self.box(a + .3, -.015, top - .5, b - .3, 0, top - .45, "light", 0, "klr")
        self.on_floor(low)
        self.tint = tint
        self.quad(x0, y0, x1, y1, 0, mat)
        self.tint = WHITE
        if light:                                          # dark lines on the bottom, like lanes
            self.on_floor(low + .006)
            for i in (1, 2):
                y = y0 + (y1 - y0) * i / 3
                self.quad(x0 + .8, y - .06, x1 - .8, y + .06, 0, "marble")
        self.at = front()
        side, p, q = steps
        n = 6
        high = (rim - low) / (n + 1)
        for i in range(n):                                 # the first one lies deepest and reaches out farthest
            far, z = .34 * (n - i), low + high * (i + 1)
            box = {"l": (x0, p, x0 + far, q), "r": (x1 - far, p, x1, q), "f": (p, y0, q, y0 + far), "k": (p, y1 - far, q, y1)}[side]
            self.tint = tint
            self.box(box[0], box[1], z - high, box[2], box[3], z, mat, 0, "b")
            self.tint = WHITE
            block(place(0, 0, 0), box[0], box[1], low, box[2], box[3], z)
        for a, b, c, e in ((x0 - edge, y0 - edge, x1 + edge, y0), (x0 - edge, y1, x1 + edge, y1 + edge), (x0 - edge, y0, x0, y1), (x1, y0, x1 + edge, y1)):
            block(place(0, 0, 0), a, b, low, c, e, rim)
        block(place(0, 0, 0), x0 - edge, y0 - edge, low - .2, x1 + edge, y1 + edge, low)
        pools.append({"name": name, "min": unity(x1, y1, low), "max": unity(x0, y0, top), "rim": round(rim, 3)})

    def disc(self, x, y, z, r0, r1, mat, sides=40, squash=1.):
        self.on_floor(z)
        p = lambda r, i: (x + r * math.cos(2 * math.pi * i / sides), 0, y + r * squash * math.sin(2 * math.pi * i / sides))
        if r0 == 0:
            self.poly([p(r1, i) for i in range(sides)], mat)
        else:
            for i in range(sides):
                self.poly([p(r0, i), p(r1, i), p(r1, i + 1), p(r0, i + 1)], mat)
        self.at = front()

    # things on walls
    def picture(self, at, u, z, wide, slot, d=0., mat="pictures", frame="gold", border=.035):
        l, t, w, h = SLOTS[slot]
        tall = wide * h / w
        self.at = at
        uv = [(l / 2048, 1 - (t + h) / 2048), ((l + w) / 2048, 1 - (t + h) / 2048), ((l + w) / 2048, 1 - t / 2048), (l / 2048, 1 - t / 2048)]
        a, b, c, e = u - wide / 2, z - tall / 2, u + wide / 2, z + tall / 2
        self.poly([(a, d - .03, b), (c, d - .03, b), (c, d - .03, e), (a, d - .03, e)], mat, uv)
        if frame:
            self.box(a - border * .5, d - .028, b - border * .5, c + border * .5, d, e + border * .5, "black", 0, "kf")
            self.panel(a - border, b - border, c + border, e + border, frame, border, .05, d)

    def sconce(self, at, u, z, power=7):
        """Upright bar of light in a gold holder."""
        self.at = at
        self.box(u - .035, -.03, z - .34, u + .035, 0, z + .34, "gold", 0, "k")
        self.box(u - .02, -.075, z - .3, u + .02, -.03, z + .3, "light", 0, "k")
        for h in (-.32, .3):
            self.box(u - .027, -.085, z + h, u + .027, -.03, z + h + .02, "gold", 0, "k")
        lamp(*at(u, -.3, z + .1), power, .1)

    def lion_wall(self, at, u, z, wide, tall, size):
        """Black marble panel with a gold frame and the lion."""
        self.at = at
        self.box(u - wide / 2, -.06, z - tall / 2, u + wide / 2, 0, z + tall / 2, "marble", 0, "k")
        self.panel(u - wide / 2 - .06, z - tall / 2 - .06, u + wide / 2 + .06, z + tall / 2 + .06, "gold", .12, .11)
        self.panel(u - wide / 2 + .2, z - tall / 2 + .2, u + wide / 2 - .2, z + tall / 2 - .2, "gold", .03, .015, -.06)
        emblem(self, size, u, -.06, z, .09)

    # lamps
    def chandelier(self, x, y, top, drop, r, power, tiers=2):
        """Floating gold rings with light inside, each a little lower and smaller, on thin wires."""
        self.at = front()
        z = top - drop
        self.lathe([(0, -.05), (.05 + .16 * r, -.05), (.05 + .16 * r, 0)], 20, "gold", x, y, top)
        turn = .7
        for t in range(tiers + 1):
            big, h = r * (1 - .27 * t), z + (tiers - t) * .34 * r
            cx, cy = x + .16 * r * t * math.cos(turn + 2.1 * t), y + .16 * r * t * math.sin(turn + 2.1 * t)
            wide, high = .035 + .02 * r, .05 + .035 * r
            n = 36 if big > .6 else 24
            self.lathe([(big, 0), (big + .012, 0), (big + .012, high), (big - wide, high), (big - wide, high - .012)], n, "gold", cx, cy, h)
            self.lathe([(big - wide, high - .012), (big - wide, .008), (big, .0)], n, "light", cx, cy, h)
            for i in range(3):
                a = turn + 2 * math.pi * i / 3 + t
                self.tube([(cx + big * math.cos(a) * .98, cy + big * math.sin(a) * .98, h + high), (x + .1 * r * math.cos(a), y + .1 * r * math.sin(a), top - .04)], .004, "gold", 3)
        lamp(x, y, z - .1, power, r * .8)

    def table_lamp(self, at, z, s=1., power=10):
        self.at = at
        self.lathe([(.1 * s, 0), (.1 * s, .02), (.03 * s, .04), (.06 * s, .12 * s), (.07 * s, .18 * s), (.03 * s, .27 * s), (.02 * s, .34 * s)], 10, "gold", 0, 0, z)
        self.tint = (1, .9, .7)
        self.lathe([(.19 * s, .32 * s), (.12 * s, .58 * s)], 12, "light", 0, 0, z)
        self.tint = WHITE
        self.lathe([(.12 * s, .58 * s), (0, .585 * s)], 12, "gold", 0, 0, z)
        lamp(*at(0, 0, z + .65 * s), power, .12)

    # furniture
    def legs(self, u0, d0, u1, d1, h, w=.05, mat="gold", inset=.03):
        for u in (u0 + inset, u1 - inset - w):
            for d in (d0 + inset, d1 - inset - w):
                self.box(u, d, 0, u + w, d + w, h, mat, 0, "tb")

    def sofa(self, x, y, yaw, wide, seats, tint, z, cushions=(RED, YELLOW), deep=1.02, throw=True):
        """Deep low sofa: slim black base with a gold line, soft cushions with stitched edges, pillows and a blanket."""
        at = self.at = place(x, y, z, yaw)
        w = wide / 2
        dark = tuple(c * .72 for c in tint) if sum(tint) > .6 else tuple(c * 1.5 + .04 for c in tint)
        self.box(-w + .1, -deep / 2 + .1, 0, w - .1, deep / 2 - .06, .1, "black", 0, "tb")
        self.box(-w + .03, -deep / 2 + .03, .1, w - .03, deep / 2 - .02, .125, "gold", 0, "")
        self.tint = tint
        self.puff(-w + .02, -deep / 2 + .02, .125, w - .02, deep / 2 - .01, .31, "cloth", .035, 0, False)
        for s in (-1, 1):
            a, b = sorted((s * w, s * (w - .2)))
            self.puff(a, -deep / 2, .13, b, deep / 2, .62, "cloth", .06, .012)
        self.puff(-w + .12, deep / 2 - .22, .2, w - .12, deep / 2, .8, "cloth", .07, .01)
        inner = wide - .42
        for i in range(seats):
            a = -inner / 2 + inner * i / seats
            b = a + inner / seats
            self.tint = tint
            self.puff(a + .006, -deep / 2 - .01, .3, b - .006, deep / 2 - .22, .49, "cloth", .055, .022)
            f, tilt = at, .22
            self.at = lambda u, d, h: f(u, d + (h - .47) * tilt, h)
            self.puff(a + .012, deep / 2 - .45, .47, b - .012, deep / 2 - .24, .91, "cloth", .075, .035)
            self.at, self.tint = at, dark                  # stitching
            m = .03
            self.tube([(a + m, deep / 2 - .4, .478), (a + m, -deep / 2 + .02, .478), (b - m, -deep / 2 + .02, .478), (b - m, deep / 2 - .4, .478)], .0055, "cloth", 3)
        for i, c in enumerate(cushions):
            s = -1 if i % 2 == 0 else 1
            for k, (size, off) in enumerate(((.23, 0), (.18, .27))):
                f = place(*at(s * (w - .46 - off), deep / 2 - .5 - .07 * k, 0)[:2], z, yaw + s * -14)
                self.at = lambda u, d, h, f=f: f(u, d + (h - .5) * .3, h)
                self.tint = (SAND if c == YELLOW else c) if k == 0 else tint if sum(tint) < 1.5 else (.72, .62, .48)
                self.puff(-size, -.065, .485, size, .065, .485 + 2 * size, "cloth", .06, .05)
        if throw and wide > 1.8:                           # blanket over one arm
            self.at, self.tint = at, SAND if sum(tint) > 1.5 else (.7, .64, .54)
            a, b = w - .215, w + .016
            self.box(a, -.3, .615, b, .12, .64, "cloth", .01, "b"), self.box(b - .018, -.3, .24, b, .12, .63, "cloth", .006, ""), self.box(a, -.3, .5, a + .014, .12, .63, "cloth", 0, "")
            for i in range(9):
                d = -.285 + i * .0475
                self.box(b - .012, d, .18, b - .004, d + .02, .24, "cloth", 0, "t")
        self.tint = WHITE
        block(at, -w, -deep / 2, 0, w, deep / 2, .9)
        for i in range(seats):
            u = -inner / 2 + inner * (i + .5) / seats
            spot(f"{self.name}_seat_{len(places)}", "sit", *at(u, -.1, .5), yaw)

    def chair(self, x, y, yaw, tint, z, high=1.12, solid=True):
        """Round armchair with a channelled back that falls into the arms, on slim gold legs."""
        at = self.at = place(x, y, z, yaw)
        low = min(.68, high - .2)
        self.tint = tint
        self.lathe([(.05, .4), (.262, .4), (.285, .43), (.285, .49), (.255, .535), (.13, .55), (0, .552)], 18, "cloth")
        n = 11
        rows = []
        for i in range(2 * n + 1):
            a = math.radians(-112 + 224 * i / (2 * n))
            lift = max(0, math.cos(a * .8)) ** 1.6
            top = low + (high - low) * lift
            dip = .016 if i % 2 == 0 else 0
            lean = .05 * lift
            c, q = math.sin(a), math.cos(a)
            ring = [(.262 + dip * .4, .44), (.246 + dip + lean * .4, (top + .44) / 2), (.25 + dip + lean, top - .03), (.274 + lean, top), (.302 - dip + lean, top - .03), (.306 - dip * .8, .44), (.285, .4)]
            rows.append([(r * c, r * q, h) for r, h in ring])
        for a, b in zip(rows, rows[1:]):
            for k in range(6):
                self.poly([a[k], b[k], b[k + 1], a[k + 1]], "cloth")
        self.poly(rows[0][::-1], "cloth"), self.poly(rows[-1], "cloth")
        self.tint = WHITE
        self.lathe([(.05, .385), (.29, .385), (.29, .4), (.05, .4)], 18, "gold")
        for s in (-1, 1):
            for d in (-1, 1):
                self.tube([(s * .19, d * .19, .39), (s * .235, d * .235, 0)], .013, "gold", 5)
        if solid:
            block(at, -.3, -.3, 0, .3, .32, high)
        spot(f"{self.name}_chair_{len(places)}", "sit", *at(0, 0, .55), yaw)

    def side_table(self, x, y, z, high=.5, r=.24, top="marble"):
        self.at = front(x, y)
        self.lathe([(r * .75, 0), (r * .75, .02), (.03, .035), (.022, .1), (.022, high - .06), (r * .5, high - .035)], 18, "gold", 0, 0, z)
        self.lathe([(r * .5, high - .035), (r - .01, high - .03), (r, high - .02), (r, high - .008), (r - .01, high), (0, high)], 24, top, 0, 0, z)
        block(place(x, y, z), -r, -r, 0, r, r, high)

    def floor_lamp(self, x, y, z, yaw, reach=1.25, high=2.15, power=30):
        """Gold arc with a dome, reaching over a seat. The dome hangs to the front."""
        at = self.at = place(x, y, z, yaw)
        self.lathe([(.2, 0), (.2, .07), (.19, .08), (0, .08)], 20, "marble")
        self.lathe([(.03, .08), (.03, .14), (.013, .16)], 8, "gold")
        path = [(0, 0, .1), (0, 0, high * .62)] + [(0, -reach * (1 - math.cos(a)) / 1.0, high * .62 + high * .38 * math.sin(a)) for a in [1.57 * i / 10 for i in range(1, 11)]] + [(0, -reach * 1.12, high - .1)]
        self.tube(path, .014, "gold", 8)
        d, h = -reach * 1.12, high - .34
        self.lathe([(.215, 0), (.225, 0), (.21, .08), (.15, .18), (.05, .25), (.02, .26)], 20, "gold", 0, d, h)
        self.lathe([(0, .11), (.1, .1), (.2, .07), (.215, .004)], 14, "light", 0, d, h)
        block(at, -.2, -.2, 0, .2, .2, high * .6)
        lamp(*at(0, d, h - .1), power, .2)

    def rings(self, at, z, s=1.):
        """Small gold sculpture of standing rings."""
        self.at = at
        self.box(-.11 * s, -.05 * s, z, .11 * s, .05 * s, z + .04 * s, "marble", .006, "b")
        for u, r, d in ((-.03, .13, -.014), (.045, .095, .016)):
            n = 18
            p = [(u * s + r * s * math.cos(2 * math.pi * i / n), d * s, z + .04 * s + r * s + r * s * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]
            self.tube(p, .011 * s, "gold", 5)

    def candles(self, at, z, s=1.):
        for u, d, h in ((-.08, 0, .16), (.03, .05, .23), (.07, -.06, .11)):
            self.at, self.tint = at, IVORY
            self.lathe([(.032 * s, 0), (.032 * s, h * s), (0, (h - .004) * s)], 10, "paint", u * s, d * s, z + .012)
            self.tint = (1, .75, .35)
            self.lathe([(0, 0), (.007 * s, .012 * s), (0, .04 * s)], 5, "light", u * s, d * s, z + .012 + h * s)
            self.tint = WHITE
            self.lathe([(.045 * s, 0), (.048 * s, .012), (.032 * s, .012)], 12, "gold", u * s, d * s, z)

    def tray(self, at, z, wide=.62, deep=.36, books=True):
        """Gold tray with books, candles and a ring sculpture for a coffee table."""
        self.at = at
        a, b = wide / 2, deep / 2
        self.box(-a, -b, z, a, b, z + .012, "gold", 0, "b")
        self.frame_flat(-a, -b, a, b, z + .012, .03)
        f = at
        self.candles(lambda u, d, h: f(u - a * .5, d, h), z + .012, .8)
        if books:
            self.at = f
            for i, (c, w) in enumerate(((CHAR, .13), ((.72, .62, .48), .12), (IVORY, .105))):
                self.tint = c
                self.box(a * .42 - w, -.09, z + .014 + i * .033, a * .42 + w, .09, z + .044 + i * .033, "paint", .003, "b")
            self.tint = WHITE
            self.lathe([(0, 0), (.03, .012), (.042, .042), (.03, .072), (0, .084)], 10, "gold", a * .42, 0, z + .113)

    def frame_flat(self, u0, d0, u1, d1, z, high, t=.012, mat="gold"):
        """Low rim around a tray."""
        for q in ((u0, d0, u1, d0 + t), (u0, d1 - t, u1, d1), (u0, d0 + t, u0 + t, d1 - t), (u1 - t, d0 + t, u1, d1 - t)):
            self.box(q[0], q[1], z, q[2], q[3], z + high, mat, 0, "b")

    def wall_art(self, at, u, z, s=1., d=0.):
        """Relief of overlapping discs and rings in gold and black marble."""
        self.at = at
        n = 28
        def ring(cu, cz, r0, r1, dd, mat):
            c = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]
            for (a, b), (e, f) in zip(c, c[1:] + c[:1]):
                P = lambda x, y, r, k: (u + s * (cu + x * r), d - k, z + s * (cz + y * r))
                self.poly([P(a, b, r1, dd), P(a, b, r1, 0), P(e, f, r1, 0), P(e, f, r1, dd)], mat)
                if r0:
                    self.poly([P(a, b, r0, dd), P(a, b, r1, dd), P(e, f, r1, dd), P(e, f, r0, dd)], mat), self.poly([P(a, b, r0, 0), P(a, b, r0, dd), P(e, f, r0, dd), P(e, f, r0, 0)], mat)
            if not r0:
                self.poly([(u + s * (cu + a * r1), d - dd, z + s * (cz + b * r1)) for a, b in c], mat)
        ring(-.35, .05, 0, .42, .025, "marble"), ring(.3, -.12, 0, .3, .05, "gold"), ring(-.12, .0, .56, .585, .07, "gold")
        ring(.42, .3, 0, .16, .035, "wood"), ring(-.62, -.3, .17, .19, .055, "gold"), ring(.1, .42, .2, .215, .045, "gold")

    def table(self, x, y, yaw, wide, deep, high, z, top="marble", leg="gold", solid=True):
        at = self.at = place(x, y, z, yaw)
        self.box(-wide / 2, -deep / 2, high - .06, wide / 2, deep / 2, high, top, .015)
        self.box(-wide / 2 + .04, -deep / 2 + .04, high - .1, wide / 2 - .04, deep / 2 - .04, high - .06, "gold", 0, "t")
        self.legs(-wide / 2, -deep / 2, wide / 2, deep / 2, high - .1, .06, leg, .06)
        if solid:
            block(at, -wide / 2, -deep / 2, 0, wide / 2, deep / 2, high)
        return at

    def cabinet(self, at, u0, d0, z0, u1, d1, z1, doors, mat="wood", top="marble", tint=WHITE, drawers=0, solid=True):
        """Cupboard with panelled doors and gold handles. Its front is at d0."""
        self.at, self.tint = at, tint
        self.box(u0, d0, z0 + .06, u1, d1, z1 - (.04 if top else 0), mat, .01, "kb" if solid else "")
        self.box(u0 + .03, d0 + .04, z0, u1 - .03, d1, z0 + .06, "black", 0, "kbt")
        w = (u1 - u0) / doors
        for i in range(doors):
            a = u0 + w * i
            if drawers:
                h = (z1 - z0 - .12) / drawers
                for k in range(drawers):
                    self.panel(a + .03, z0 + .08 + h * k, a + w - .03, z0 + .06 + h * (k + 1), mat, .05, .02, d0)
                    self.box(a + w / 2 - .08, d0 - .035, z0 + .06 + h * (k + .5), a + w / 2 + .08, d0 - .015, z0 + .08 + h * (k + .5), "gold", 0, "")
            else:
                self.panel(a + .02, z0 + .09, a + w - .02, z1 - .07, mat, .06, .02, d0)
                h = a + (w - .06 if i % 2 == 0 else .06)
                m = min((z0 + z1) / 2, z0 + 1.1)
                self.box(h - .012, d0 - .04, m - .1, h + .012, d0 - .02, m + .1, "gold", 0, "")
        self.tint = WHITE
        if top:
            self.box(u0 - .02, d0 - .03, z1 - .04, u1 + .02, d1, z1, top, .01, "k")
        if solid:
            block(at, u0, d0, z0, u1, d1, z1)

    def palm(self, x, y, z, s=1., tall=1.5):
        """Big-leaved plant in a black marble pot with a gold ring."""
        self.at = front(x, y)
        self.lathe([(.24 * s, 0), (.25 * s, .02 * s), (.29 * s, .5 * s), (.28 * s, .52 * s), (.25 * s, .52 * s), (.245 * s, .47 * s)], 20, "marble", 0, 0, z)
        self.lathe([(.257 * s, .08 * s), (.265 * s, .08 * s), (.267 * s, .11 * s), (.259 * s, .11 * s)], 20, "gold", 0, 0, z)
        self.lathe([(.245 * s, .47 * s), (.12 * s, .49 * s), (0, .495 * s)], 12, "wood", 0, 0, z)
        n = 15
        for i in range(n):
            a = 2.399 * i + .4 * math.sin(i * 5)
            k = i / (n - 1)                                # the first leaves stand up in the middle, the last ones hang out
            up, reach = tall * s * (1.02 - .62 * k), s * (.1 + .5 * k ** .8)
            c, q = math.cos(a), math.sin(a)
            long, wide = s * (.62 - .16 * k), s * (.125 - .02 * k)
            foot, neck = (.05 * s * c, .05 * s * q, z + .48 * s), (reach * c, reach * q, z + .5 * s + up * .62)
            bend = (reach * .35 * c, reach * .35 * q, z + .5 * s + up * .34)
            self.tube([foot, bend, neck], .011 * s, "leaf", 4)
            pitch = math.radians(78 - 62 * k)              # the blade starts steep and bows down
            r, h, rows = reach, neck[2], []
            m = 6
            for j in range(m + 1):
                w = wide * (.28, .82, 1, .95, .74, .4, .0)[j]
                fold = .3 * w
                rows.append([(r * c - q * w * e, r * q + c * w * e, h + fold * abs(e)) for e in (-1, 0, 1)])
                step = long / m
                r, h = r + step * math.cos(pitch), h + step * math.sin(pitch)
                pitch -= math.radians(11 + 9 * k)
            for g, f in zip(rows, rows[1:]):
                for e in (0, 1):
                    face = [g[e], g[e + 1], f[e + 1], f[e]]
                    self.poly(face if f is not rows[-1] else [g[e], g[e + 1], f[1]], "leaf")      # one-sided: the leaf material shows both sides
        block(place(x, y, z), -.3 * s, -.3 * s, 0, .3 * s, .3 * s, .7 * s)

    def vase(self, at, z, s=1., tint=None, flowers=RED):
        """Vase with a full bunch of roses, or empty."""
        self.at = at
        if tint:
            self.tint = tint
        self.lathe([(.06 * s, 0), (.085 * s, .012 * s), (.135 * s, .1 * s), (.15 * s, .19 * s), (.125 * s, .29 * s), (.07 * s, .37 * s), (.06 * s, .4 * s), (.078 * s, .44 * s), (.066 * s, .44 * s)], 18, "paint" if tint else "gold", 0, 0, z)
        self.tint = WHITE
        n = 13 if flowers else 0
        for i in range(n):
            a, r = 2.4 * i, .035 + .17 * s * math.sqrt(i / n)
            u, d, h = r * math.cos(a), r * math.sin(a), z + (.74 - .24 * i / n) * s
            self.tube([(0, 0, z + .4 * s), (u, d, h)], .005 * s, "leaf", 3)
            self.tint = tuple(min(1, c * (.85 + .3 * ((i * 5) % 4) / 3)) for c in (SAND if flowers == YELLOW else flowers))
            self.lathe([(0, -.045 * s), (.045 * s, -.025 * s), (.066 * s, .02 * s), (.058 * s, .045 * s), (.046 * s, .012 * s)], 8, "cloth", u, d, h)
            self.lathe([(.044 * s, -.005 * s), (.04 * s, .045 * s), (.026 * s, .062 * s), (.014 * s, .03 * s), (0, .05 * s)], 7, "cloth", u, d, h, .4)
            self.tint = WHITE
            if i % 3 == 0:
                k = .13 * s
                e, f = math.cos(a + .5), math.sin(a + .5)
                b = [(u * .7, d * .7, h - .12 * s), (u * .7 + e * k * .6 - f * .035 * s, d * .7 + f * k * .6 + e * .035 * s, h - .05 * s), (u * .7 + e * k * 1.4, d * .7 + f * k * 1.4, h - .07 * s), (u * .7 + e * k * .6 + f * .035 * s, d * .7 + f * k * .6 - e * .035 * s, h - .05 * s)]
                self.poly(b[::-1], "leaf")

    def books(self, at, u0, u1, d, z, seed=0):
        """A row of books on a shelf."""
        r = np.random.default_rng(seed + int(z * 100))
        self.at, u = at, u0
        while u < u1 - .06:
            w, h = r.uniform(.03, .065), r.uniform(.2, .3)
            self.tint = [RED, NAVY, EMERALD, LEATHER, IVORY, YELLOW][r.integers(6)]
            if r.random() < .85:
                self.box(u, d + r.uniform(0, .03), z, u + w - .004, d + .2, z + h, "paint", 0, "kb")
            u += w
        self.tint = WHITE

    def column(self, x, y, z0, z1, r=.27, solid=True):
        """Square pillar of black marble with gold corners."""
        self.at = front(x, y)
        self.box(-r, -r, z0, r, r, z1, "marble", 0, "tb")
        g = .022
        for a in (-1, 1):
            for b in (-1, 1):
                self.box(a * r - g, b * r - g, z0, a * r + g, b * r + g, z1, "gold", 0, "tb")
        self.box(-r - .035, -r - .035, z0, r + .035, r + .035, z0 + .08, "gold", 0, "b")
        self.box(-r - .035, -r - .035, z1 - .28, r + .035, r + .035, z1 - .24, "gold", 0, "")
        if solid:
            block(place(x, y, 0), -r - .03, -r - .03, z0, r + .03, r + .03, z1)

    def rail(self, p, q, gap=.16, posts=1.3):
        """Gold railing from p to q, also on a slope. p and q are floor points (x, y, z)."""
        p, q = np.array(p, float), np.array(q, float)
        long = float(np.linalg.norm((q - p)[:2]))
        w, slope = (q - p)[:2] / long, (q[2] - p[2]) / long
        self.at = lambda u, d, h: (p[0] + w[0] * u - w[1] * d, p[1] + w[1] * u + w[0] * d, p[2] + slope * u + h)
        self.box(0, -.045, .96, long, .045, 1.04, "gold", .02, "lr")
        for z in (.1, .82):
            self.box(0, -.018, z, long, .018, z + .035, "gold", 0, "lr")
        n = max(2, round(long / gap))
        for i in range(n):
            u = long * (i + .5) / n
            self.box(u - .012, -.012, .13, u + .012, .012, .82, "gold", 0, "tb")
        n = max(1, round(long / posts))
        for i in range(n + 1):
            u = long * i / n
            self.box(u - .035, -.035, 0, u + .035, .035, 1.07, "gold", 0, "b")
        yaw = math.degrees(math.atan2(w[1], w[0]))
        if abs(slope) < .01:
            block(place(p[0], p[1], p[2], yaw), 0, -.05, 0, long, .05, 1.1)
        else:                                              # a wall high enough for the whole slope would block the view, so in steps
            k = 4
            for i in range(k):
                a, b = long * i / k, long * (i + 1) / k
                lo, hi = sorted((slope * a, slope * b))
                block(place(p[0], p[1], p[2], yaw), a, -.05, lo, b, .05, hi + 1.1)

    def stairs(self, at, wide, n, rise, tread, below, red):
        """Marble stairs with a carpet and gold rods. u across, d is the way up. below is the height under the first step."""
        self.at = at
        w, r = wide / 2, red / 2
        for i in range(n):
            z, d = rise * i, tread * i
            end = d + tread if i < n - 1 else d + .06
            self.quad(-w, z, w, z + rise - .04, d, "marble")
            self.box(-w, d - .03, z + rise - .04, w, end, z + rise, "trim", .012, "kb")
            self.tint = RED
            self.quad(-r, z, r, z + rise, d - .036, "cloth")
            self.poly([(-r, d - .036, z + rise + .006), (r, d - .036, z + rise + .006), (r, end + .0, z + rise + .006), (-r, end + .0, z + rise + .006)], "cloth")
            self.tint = YELLOW
            for s in (-1, 1):
                a, b = sorted((s * r, s * (r - .07)))
                self.quad(a, z, b, z + rise, d - .038, "cloth")
                self.poly([(a, d - .038, z + rise + .008), (b, d - .038, z + rise + .008), (b, end, z + rise + .008), (a, end, z + rise + .008)], "cloth")
            self.tint = WHITE
            self.box(-r - .05, d - .055, z + .015, r + .05, d - .035, z + .035, "gold", 0, "kb")
            for s in (-1, 1):
                f = [(s * w, d, -below), (s * w, end, -below), (s * w, end, z + rise - .02), (s * w, d, z + rise - .02)]
                self.poly(f if s > 0 else f[::-1], "trim")
        d = tread * n - tread + .06                        # the back, seen from under the gallery
        self.poly([(w, d, -below), (-w, d, -below), (-w, d, rise * n - .02), (w, d, rise * n - .02)], "trim")

    def statue(self, x, y, z, yaw, high=1.):
        """Gold lion head on a black marble stand."""
        at = self.at = place(x, y, z, yaw)
        self.box(-.42, -.36, 0, .42, .36, .1, "marble", .02, "b")
        self.box(-.34, -.28, .1, .34, .28, high, "marble", .02, "bt")
        self.panel(-.26, .2, .26, high - .12, "gold", .025, .012, -.28)
        self.box(-.38, -.32, high, .38, .32, high + .07, "gold", .02)
        v, f = LION
        for t in f:
            self.poly([(v[i][0] * .95, v[i][1] * .8 + .1, v[i][2] * .95 + high + .55) for i in t], "gold")
        self.box(-.22, .0, high + .07, .22, .2, high + .5, "gold", .02, "bt")
        block(at, -.42, -.36, 0, .42, .36, high + 1.1)


def free(cuts, long):
    """The parts of a wall that are not in cuts."""
    out, last = [], 0
    for a, b in sorted(cuts):
        if a > last:
            out.append((last, a))
        last = max(last, b)
    if last < long:
        out.append((last, long))
    return out


data = np.load(os.path.join(HERE, "data", "lion.npz"))
LION = (data["v1200"], data["f1200"].tolist())
SMALL = (data["v350"], data["f350"].tolist())

win = lambda edge, spans, h: [(edge, a, b, *h, "window", .08) for a, b in spans]
rect = lambda x0, y0, x1, y1: [(x0, y0), (x0, y1), (x1, y1), (x1, y0)]
DOORTOP = 3.15


def door(a, b, x0, y0, x1, y1, z0, z1):
    doorways.append({"rooms": [a, b], "min": unity(max(x0, x1), max(y0, y1), z0), "max": unity(min(x0, x1), min(y0, y1), z1)})


house = place(0, 0, 0)
TOP = 9.9


def walls(axis, at0, at1, a, b, holes, z0=0., z1=TOP):
    """A long wall with doorways, as boxes. axis is the way it runs. holes are (from, to, bottom, top)."""
    def add(p, q, lo, hi):
        if q - p > .02 and hi - lo > .02:
            block(house, *((p, at0, lo, q, at1, hi) if axis == "x" else (at0, p, lo, at1, q, hi)))
    cuts = sorted({a, b, *(h[0] for h in holes), *(h[1] for h in holes)})
    for p, q in zip(cuts, cuts[1:]):
        z = z0
        for lo, hi in sorted((h[2], h[3]) for h in holes if h[0] <= p and q <= h[1]):
            add(p, q, z, lo)
            z = hi
        add(p, q, z, z1)


def save(parts, out, name):
    """Makes the objects and writes NAME.blend, NAME.json and lamps_blender.json."""
    objects = [p.finish() for p in parts]
    report = {}
    for o in objects:
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(50))
        o.modifiers.new("faces", "TRIANGULATE")
        bpy.ops.object.convert(target="MESH")
        report[o.name] = len(o.data.polygons)
        if o.name != "golden_crown" and not o.name.startswith("detail_"):
            o.name = o.data.name = "room_" + o.name
    report["all"] = sum(report.values())
    print(json.dumps(report))
    json.dump({"about": "Mansion rooms in Unity coordinates, metres. Boxes: centre, size, yaw in degrees around Y. The mansion stands at 0,0,0.",
               "rooms": rooms, "doorways": doorways, "boxes": blocks, "ramps": ramps, "places": places,
               "windows": windows, "pools": pools, "lamps": [{**l, "at": unity(*l["at"])} for l in lamps], "triangles": report}, open(f"{out}/{name}.json", "w"), indent=1)
    json.dump(lamps, open(f"{out}/lamps_blender.json", "w"))
    bpy.ops.wm.save_as_mainfile(filepath=f"{out}/{name}.blend")
