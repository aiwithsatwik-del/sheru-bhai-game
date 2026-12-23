"""Building blocks for the rooms inside the mansion: walls, floors, lamps, furniture, and boxes the player cannot walk through.

Used by build_mansion_inside.py and build_mansion_wing.py. Importing it empties the Blender scene.
Metres, front of the house faces -Y, Z up. Needs: pip install bpy numpy
"""
import json
import math
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from building import HERE, Part, add_curve, emblem, front, materials  # noqa: E402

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
WHITE = (1, 1, 1)
G, C1, U, C2 = .45, 4.85, 5.3, 9.5                         # ground floor, its ceiling, upper floor, its ceiling
SLOTS = {                                                  # left, top, width, height in the 2048 picture
    "sheru": (0, 0, 720, 960), "sherini": (720, 0, 540, 720), "chhota_sheru": (1260, 0, 540, 720), "banner": (1800, 0, 248, 720),
    "family": (0, 960, 1024, 640), "coast": (1024, 960, 1024, 576), "bike": (1024, 1536, 512, 512), "car": (1536, 1536, 512, 512),
    "tv": (0, 1600, 796, 448), "arcade": (796, 1600, 228, 448),
}
blocks, ramps, lamps, places, rooms, doorways = [], [], [], [], [], []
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

    def side(self, i):
        """Wall i seen from inside: u runs along it, d goes into it. Walk the outline with the wall on the left."""
        p, q = np.array(self.outline[i], float), np.array(self.outline[(i + 1) % len(self.outline)], float)
        long = float(np.linalg.norm(q - p))
        t = (q - p) / long
        f = lambda u, d, z: (p[0] + t[0] * u - t[1] * d, p[1] + t[1] * u + t[0] * d, z)
        f.info = (0, 0, 0, math.degrees(math.atan2(t[1], t[0])))
        return f, long, p, t

    def shell(self, panels=True, rail=True, split=None, curtains=RED, high=None):
        """Walls with their openings, skirting, mouldings, curtains and gold panels. split is the height of a floor in between."""
        for i in range(len(self.outline)):
            at, long, p, t = self.side(i)
            self.at = at
            holes, busy = [], []
            for k, a, b, lo, hi, kind, deep in self.openings:
                if k != i:
                    continue
                u0, u1 = sorted(((a - p[0]) * t[0] if abs(t[0]) > .5 else (a - p[1]) * t[1], (b - p[0]) * t[0] if abs(t[0]) > .5 else (b - p[1]) * t[1]))
                holes.append((u0, lo, u1, hi, deep))
                busy.append((u0 - (.62 if kind != "bare" and kind not in ("door", "view", "frame") and curtains else .24), u1 + (.62 if kind != "bare" and kind not in ("door", "view", "frame") and curtains else .24), lo, hi))
                self.opening(at, u0, lo, u1, hi, kind, curtains)
            self.tint = self.wall_tint
            self.wall(0, self.z0, long, self.z1, holes, "plaster")
            self.tint = WHITE
            levels = [(self.z0, self.z1)] if split is None else [(self.z0, split[0]), (split[1], self.z1)]
            for base, top in levels:
                cuts = sorted((max(0, a), min(long, b)) for a, b, lo, hi in busy if lo < top and hi > base)
                doors = sorted((u0 - .2, u1 + .2) for u0, lo, u1, hi, deep in holes if lo <= base + .05 and hi > base + 1)
                for a, b in free(doors, long):
                    self.mould([(.05, base), (.05, base + .2), (.03, base + .24), (.03, base + .27), (0, base + .29)], [self.uv2(p, t, a), self.uv2(p, t, b)], "trim") if b - a > .1 else None
                for a, b in free(cuts, long):
                    if rail and b - a > .1:
                        self.at = front()
                        self.mould([(0, base + .93), (.035, base + .96), (.045, base + 1.), (.03, base + 1.03), (0, base + 1.04)], [self.uv2(p, t, a), self.uv2(p, t, b)], "gold")
                        self.at = at
                    if panels and b - a > .75:
                        n = max(1, round((b - a) / 1.9))
                        w = (b - a) / n
                        for k in range(n):
                            l, r = a + w * k + .13, a + w * (k + 1) - .13
                            self.at = at
                            self.panel(l, base + 1.2, r, top - .62, "gold", .05, .025)
                            self.panel(l, base + .38, r, base + .84, "trim", .05, .025)
                self.at = front()
            self.at = at
        self.at = front()

    @staticmethod
    def uv2(p, t, u):
        return (p[0] + t[0] * u, p[1] + t[1] * u)

    def mould(self, profile, path, mat, closed=False):
        keep, self.at = self.at, front()
        super().mould(profile, path, mat, closed)
        self.at = keep

    def cornice(self, z, path=None, closed=True, big=1.):
        s = big
        self.mould([(0, z - .36 * s), (.05, z - .33 * s), (.05, z - .25 * s), (.13, z - .16 * s), (.2, z - .1 * s), (.24, z - .03 * s), (.24, z)], path or self.outline, "trim", closed)
        self.mould([(.0, z - .43 * s), (.03, z - .42 * s), (.03, z - .385 * s), (0, z - .375 * s)], path or self.outline, "gold", closed)

    def opening(self, at, u0, lo, u1, hi, kind, curtains):
        self.at = at
        if kind in ("door", "view"):
            self.frame(u0 - .2, lo, u1 + .2, hi + .2, .2, -.06, 0, "trim", .015, False)
            self.frame(u0 - .06, lo, u1 + .06, hi + .06, .035, -.085, -.06, "gold", 0, False)
            c = (u0 + u1) / 2
            self.box(u0 - .28, -.12, hi + .2, u1 + .28, 0, hi + .3, "trim", .02, "k")
            if kind == "door":
                emblem(self, .5, c, -.06, hi + .48, .04)
            return
        if kind == "arch":
            return
        if kind == "frame":
            self.frame(u0 - .2, lo, u1 + .2, hi + .2, .2, -.05, 0, "trim", .015, False)
            self.frame(u0 - .05, lo, u1 + .05, hi + .05, .03, -.07, -.05, "gold", 0, False)
            return
        self.frame(u0, lo, u1, hi, .07, .0, .1, "wood" if kind == "glassdoor" else "black", 0)
        if u1 - u0 > 1.25:
            c = (u0 + u1) / 2
            self.box(c - .04, 0, lo + .07, c + .04, .1, hi - .07, "wood" if kind == "glassdoor" else "black", 0, "ktb")
        self.frame(u0 - .1, lo - .02, u1 + .1, hi + .1, .1, -.035, 0, "trim", 0, kind != "glassdoor")
        if curtains and kind != "bare":
            base = self.z0 if lo < C1 else U
            for s, edge_ in ((-1, u0 + .1), (1, u1 - .1)):
                self.curtain(edge_, s, .5, base + .03, hi + .2, curtains)
            self.tint = curtains
            self.box(u0 - .5, -.24, hi + .1, u1 + .5, 0, hi + .42, "cloth", .02, "k")
            self.tint = WHITE
            for z in (hi + .1, hi + .39):
                self.box(u0 - .51, -.25, z, u1 + .51, 0, z + .035, "gold", 0, "k")

    def curtain(self, u, s, wide, z0, z1, tint, d=-.13):
        """Gathered cloth, tied back at hand height. s is the side it hangs on."""
        self.tint = tint
        n, levels = 9, [(z1, 1), (z0 + 1.9, .92), (z0 + 1.25, .5), (z0 + 1.1, .5), (z0 + .5, .72), (z0, .78)]
        rows = []
        for z, k in levels:
            rows.append([(u + s * (wide - wide * k * (1 - i / n)), d + (.05 if i % 2 else -.05) * (.5 + .5 * k), z) for i in range(n + 1)])
        for a, b in zip(rows, rows[1:]):
            for i in range(n):
                f = [b[i], b[i + 1], a[i + 1], a[i]]
                self.poly(f if s > 0 else f[::-1], "cloth")
        self.tint = WHITE
        lo, hi = sorted((u + s * (wide - wide * .52), u + s * (wide + .02)))
        self.box(lo, d - .06, z0 + 1.13, hi, d + .06, z0 + 1.2, "gold", 0, "k")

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
        self.quad(x0, y0, x1, y1, 0, middle)
        self.at = front()

    def ceiling(self, x0, y0, x1, y1, z, trays=(), deep=.24):
        self.on_ceiling(z)
        self.tint = IVORY
        self.wall(x0, -y1, x1, -y0, [(a, -e, c, -b, deep) for a, b, c, e in trays], "plaster")
        for a, b, c, e in trays:
            self.quad(a, -e, c, -b, deep, "plaster")
            self.tint = WHITE
            self.panel(a - .12, -e - .12, c + .12, -b + .12, "gold", .1, .03)
            self.panel(a + .05, -e + .05, c - .05, -b - .05, "light", .07, .02, deep)
            self.panel(a + .35, -e + .35, c - .35, -b - .35, "gold", .06, .025, deep)
            self.tint = IVORY
        self.tint = WHITE
        self.at = front()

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

    def rug(self, x0, y0, x1, y1, z, colours):
        """Woven rug: frames of colour, a little above the floor."""
        self.at = front()
        self.tint = colours[0]
        self.box(x0, y0, z, x1, y1, z + .022, "cloth", .01, "b")
        rest = colours[1:]
        self.on_floor(z + .025)
        inset = .1
        for i, (w, c) in enumerate(rest):
            self.tint = c
            a = [(x0 + inset, y0 + inset), (x1 - inset, y0 + inset), (x1 - inset, y1 - inset), (x0 + inset, y1 - inset)]
            inset += w
            b = [(x0 + inset, y0 + inset), (x1 - inset, y0 + inset), (x1 - inset, y1 - inset), (x0 + inset, y1 - inset)]
            if i == len(rest) - 1:
                self.poly([(p, 0, q) for p, q in a], "cloth")
                break
            for k in range(4):
                j = (k + 1) % 4
                self.poly([(a[k][0], 0, a[k][1]), (a[j][0], 0, a[j][1]), (b[j][0], 0, b[j][1]), (b[k][0], 0, b[k][1])], "cloth")
        self.tint, self.at = WHITE, front()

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
    def picture(self, at, u, z, wide, slot, d=0., mat="pictures", frame="gold", border=.12):
        l, t, w, h = SLOTS[slot]
        tall = wide * h / w
        self.at = at
        uv = [(l / 2048, 1 - (t + h) / 2048), ((l + w) / 2048, 1 - (t + h) / 2048), ((l + w) / 2048, 1 - t / 2048), (l / 2048, 1 - t / 2048)]
        a, b, c, e = u - wide / 2, z - tall / 2, u + wide / 2, z + tall / 2
        self.poly([(a, d - .03, b), (c, d - .03, b), (c, d - .03, e), (a, d - .03, e)], mat, uv)
        if frame:
            self.box(a - border * .5, d - .028, b - border * .5, c + border * .5, d, e + border * .5, "black", 0, "kf")
            self.panel(a - border, b - border, c + border, e + border, frame, border, .07, d)

    def sconce(self, at, u, z, power=7):
        self.at = at
        self.box(u - .05, -.03, z - .16, u + .05, 0, z + .16, "gold", .01, "k")
        self.box(u - .012, -.14, z - .06, u + .012, -.02, z - .035, "gold", 0, "k")
        self.lathe([(.02, -.1), (.05, -.05)], 8, "gold", u, -.15, z)
        self.lathe([(.05, -.05), (.085, .2)], 8, "light", u, -.15, z)
        self.lathe([(.09, .2), (.09, .215), (0, .215)], 8, "gold", u, -.15, z)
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
        self.at = front()
        z = top - drop
        self.lathe([(0, -.08), (.16, -.06), (.2, 0)], 12, "gold", x, y, top)
        self.tube([(x, y, top), (x, y, z - .1)], .02, "gold", 5)
        self.lathe([(0, -.5 * r), (.05, -.45 * r), (.09, -.3 * r), (.05, -.12 * r), (.1, .05 * r), (.05, .3 * r), (.03, .7 * r), (0, .8 * r)], 10, "gold", x, y, z)
        for t in range(tiers):
            big = r * (1 - t * .42)
            h = z + t * .52 * r
            n = max(6, int(big * 11))
            self.hoop(x, y, h, big, .022 + .008 * r, "gold", 24, 5)
            self.hoop(x, y, h - .1 * r - .05, big * .93, .014, "gold", 24, 4)
            for i in range(n):
                a = 2 * math.pi * i / n
                c, s = math.cos(a), math.sin(a)
                if i % 2 == 0:
                    self.tube([(x + c * .04, y + s * .04, h + .1 * r), (x + c * big * .5, y + s * big * .5, h - .12 * r), (x + c * big, y + s * big, h)], .012, "gold", 4)
                self.lathe([(.035, .0), (.04, .05), (.012, .06)], 6, "gold", x + c * big, y + s * big, h + .02)
                self.lathe([(.022, .07), (.028, .12), (0, .2)], 6, "light", x + c * big, y + s * big, h + .02)
            for i in range(n * 2):
                a = 2 * math.pi * (i + .5) / (n * 2)
                q = big * (.93 if i % 2 else 1)
                long = (.17 if i % 2 else .11) * (.7 + .3 * r)
                self.lathe([(0, -long), (.028, -long * .4), (0, 0)], 4, "crystal", x + q * math.cos(a), y + q * math.sin(a), h - .06 - (.1 * r if i % 2 else 0))
        for i in range(12):
            a = 2 * math.pi * i / 12
            self.lathe([(0, -.2 * r), (.03, -.08 * r), (0, 0)], 4, "crystal", x + .14 * r * math.cos(a), y + .14 * r * math.sin(a), z - .28 * r)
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

    def sofa(self, x, y, yaw, wide, seats, tint, z, cushions=(RED, YELLOW), deep=.98):
        at = self.at = place(x, y, z, yaw)
        w = wide / 2
        self.box(-w + .02, -deep / 2 + .04, .1, w - .02, deep / 2 - .02, .2, "gold", .02, "")
        self.legs(-w, -deep / 2, w, deep / 2, .1, .07)
        self.tint = tint
        self.puff(-w + .05, -deep / 2 + .05, .19, w - .05, deep / 2 - .05, .34, "cloth", .05, 0, False)
        for s in (-1, 1):
            a, b = sorted((s * w, s * (w - .24)))
            self.puff(a, -deep / 2, .18, b, deep / 2 - .05, .66, "cloth", .1, 0, False)
        self.puff(-w + .1, deep / 2 - .28, .2, w - .1, deep / 2, .95, "cloth", .12, 0, False)
        inner = wide - .5
        for i in range(seats):
            a = -inner / 2 + inner * i / seats
            b = a + inner / seats
            self.puff(a + .01, -deep / 2 + .0, .33, b - .01, deep / 2 - .26, .51, "cloth", .06, .025)
            self.puff(a + .02, deep / 2 - .4, .47, b - .02, deep / 2 - .2, .88, "cloth", .08, .03)
        self.tint = WHITE
        for s in (-1, 1):
            a, b = sorted((s * (w - .245), s * (w + .005)))
            self.box(a, -deep / 2 - .012, .24, b, -deep / 2 + .02, .27, "gold", 0, "k")
        for i, c in enumerate(cushions):
            s = -1 if i % 2 == 0 else 1
            f = place(*at(s * (w - .45), deep / 2 - .5, 0)[:2], z, yaw + s * -14)
            self.at, self.tint = f, c
            self.puff(-.21, -.07, .5, .21, .07, .9, "cloth", .07, .04)
        self.tint = WHITE
        block(at, -w, -deep / 2, 0, w, deep / 2, .95)
        for i in range(seats):
            u = -inner / 2 + inner * (i + .5) / seats
            spot(f"{self.name}_seat_{len(places)}", "sit", *at(u, -.1, .5), yaw)

    def chair(self, x, y, yaw, tint, z, high=1.12, solid=True):
        at = self.at = place(x, y, z, yaw)
        self.legs(-.25, -.25, .25, .25, .42, .045)
        self.box(-.25, -.25, .4, .25, .25, .45, "gold", 0, "t")
        self.tint = tint
        self.puff(-.25, -.26, .43, .25, .22, .54, "cloth", .05, .015, False)
        self.puff(-.23, .18, .56, .23, .27, high, "cloth", .045, .012, False)
        self.tint = WHITE
        for u in (-.25, .21):
            self.box(u, .19, .42, u + .04, .26, high + .03, "gold", 0, "b")
        self.box(-.25, .18, high, .25, .27, high + .05, "gold", .015, "")
        if solid:
            block(at, -.27, -.27, 0, .27, .28, high)
        spot(f"{self.name}_chair_{len(places)}", "sit", *at(0, 0, .54), yaw)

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
        self.box(u0, d0, z0 + .06, u1, d1, z1 - (.04 if top else 0), mat, .01, "kb" if solid else "k")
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
        self.at = front(x, y)
        self.lathe([(.2 * s, 0), (.24 * s, .03), (.22 * s, .08), (.27 * s, .3 * s), (.33 * s, .52 * s), (.38 * s, .6 * s), (.38 * s, .66 * s), (.32 * s, .66 * s), (.3 * s, .58 * s), (0, .58 * s)], 14, "gold", 0, 0, z)
        for i in range(17):
            a = 2.4 * i
            reach, up, w = s * (.45 + .5 * ((i * 7) % 5) / 4), tall * s * (1 - .5 * ((i * 3) % 7) / 6), .055 * s
            c, q = math.cos(a), math.sin(a)
            mid = [(reach * (j / 4) ** 1.5, z + .56 * s + up * math.sin(min(1, j / 4 * 1.15) * math.pi * .56) - (.22 * s if j == 4 else 0)) for j in range(5)]
            wide = [w * k for k in (.45, .95, 1, .7, .0)]
            for j in range(4):
                (r0, h0), (r1, h1), w0, w1 = mid[j], mid[j + 1], wide[j], wide[j + 1]
                f = [(c * r0 - q * w0, q * r0 + c * w0, h0), (c * r0 + q * w0, q * r0 - c * w0, h0), (c * r1 + q * w1, q * r1 - c * w1, h1), (c * r1 - q * w1, q * r1 + c * w1, h1)]
                self.poly(f if w1 else f[:3], "leaf")          # one-sided: the leaf material shows both sides
        block(place(x, y, z), -.36 * s, -.36 * s, 0, .36 * s, .36 * s, .7 * s)

    def vase(self, at, z, s=1., tint=None, flowers=RED):
        self.at = at
        if tint:
            self.tint = tint
        self.lathe([(.07 * s, 0), (.1 * s, .02 * s), (.15 * s, .16 * s), (.13 * s, .28 * s), (.06 * s, .38 * s), (.09 * s, .44 * s)], 12, "paint" if tint else "gold", 0, 0, z)
        self.tint = WHITE
        for i in range(9 if flowers else 0):
            a, r = 2.4 * i, .05 + .16 * s * math.sqrt(i / 9)
            h = z + (.72 - .22 * i / 9) * s
            self.at = at
            self.tube([(0, 0, z + .4 * s), (r * math.cos(a), r * math.sin(a), h)], .006, "leaf", 3)
            self.tint = flowers
            self.lathe([(0, -.05 * s), (.065 * s, .01 * s), (.045 * s, .06 * s), (0, .05 * s)], 6, "cloth", r * math.cos(a), r * math.sin(a), h)
            self.tint = WHITE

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
        self.at = front(x, y)
        self.box(-r * 1.5, -r * 1.5, z0, r * 1.5, r * 1.5, z0 + .28, "marble", .02, "b")
        h = z1 - z0
        self.lathe([(r * 1.3, .28), (r * 1.35, .33), (r * 1.15, .4)], 18, "gold", 0, 0, z0)
        self.lathe([(r * 1.15, .4), (r * 1.02, .46), (r, h * .35), (r * .86, h - .62)], 18, "trim", 0, 0, z0)
        self.lathe([(r * .86, h - .62), (r * 1.02, h - .6), (r * 1.02, h - .55), (r * .9, h - .53), (r * .95, h - .4), (r * 1.15, h - .24), (r * 1.4, h - .14)], 18, "gold", 0, 0, z0)
        self.box(-r * 1.45, -r * 1.45, z1 - .14, r * 1.45, r * 1.45, z1, "trim", .02, "t")
        if solid:
            block(place(x, y, 0), -r * 1.4, -r * 1.4, z0, r * 1.4, r * 1.4, z1)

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
            self.lathe([(.03, 1.07), (.055, 1.12), (0, 1.18)], 6, "gold", u, 0, 0)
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
        if o.name != "golden_crown":
            o.name = o.data.name = "room_" + o.name
    report["all"] = sum(report.values())
    print(json.dumps(report))
    json.dump({"about": "Mansion rooms in Unity coordinates, metres. Boxes: centre, size, yaw in degrees around Y. The mansion stands at 0,0,0.",
               "rooms": rooms, "doorways": doorways, "boxes": blocks, "ramps": ramps, "places": places,
               "lamps": [{**l, "at": unity(*l["at"])} for l in lamps], "triangles": report}, open(f"{out}/{name}.json", "w"), indent=1)
    json.dump(lamps, open(f"{out}/lamps_blender.json", "w"))
    bpy.ops.wm.save_as_mainfile(filepath=f"{out}/{name}.blend")
