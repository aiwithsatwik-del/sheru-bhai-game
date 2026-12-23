"""Builds the rooms inside the Sheru Bhai mansion. They stand at their real place, behind the windows of build_mansion.py.

Usage: python build_mansion_inside.py OUT_DIR
Metres, front of the house faces -Y, Z up. One mesh for each room, so the game can switch rooms off.
Writes mansion_inside.blend and mansion_inside.json (collision boxes, rooms, doorways, lamps and places, in Unity coordinates).
Tools/bake_inside_light.py then adds the light and writes the GLB. Needs: pip install bpy numpy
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

OUT = os.path.abspath(sys.argv[-1])
os.makedirs(OUT, exist_ok=True)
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
        rooms.append({"name": name, "min": unity(self.x1, self.y1, z0), "max": unity(self.x0, self.y0, z1)})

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

# ------------------------------------------------------------------ windows of the house, as (from, to, bottom, top)
LOW, HIGH = (.75, 3.7), (5.95, 8.4)
LEFT = [(-24.4, -22.6), (-21.4, -19.6), (-15.9, -14.9)]
RIGHT = [(10.35, 11.55), (15.55, 17.35)]
SIDE = [(2.2, 4.2), (7, 9), (11.8, 13.8)]
win = lambda edge, spans, h: [(edge, a, b, *h, "window", .08) for a, b in spans]
DOORTOP = 3.15
A_DOOR, B_DOOR = (4.4, 6.8), (11.2, 13.6)                  # doorways on both sides of the hall
made = []


def door(a, b, x0, y0, x1, y1, z0, z1):
    doorways.append({"rooms": [a, b], "min": unity(max(x0, x1), max(y0, y1), z0), "max": unity(min(x0, x1), min(y0, y1), z1)})


# ================================================================== grand hall and gallery
H = 9.4
outline = [(-H, -.4), (-H, 15.6), (H, 15.6), (H, -.4), (5.75, -.4), (5.75, -1.55), (-5.75, -1.55), (-5.75, -.4)]
sides = []
for edge in (0, 2):
    sides += [(edge, *A_DOOR, G, G + DOORTOP, "door", .3), (edge, *B_DOOR, G, G + DOORTOP, "door", .3)]
    sides += [(edge, *B_DOOR, U, U + DOORTOP, "door", .3)]
sides += [(0, *A_DOOR, U, U + DOORTOP, "door", .3), (2, *A_DOOR, U, U + DOORTOP, "view", .3)]
sides += [(3, 7.35, 8.45, .75, 3.9, "window", .08), (3, 7.35, 8.45, 5.7, 9.2, "window", .08), (7, -8.45, -7.35, .75, 3.9, "window", .08), (7, -8.45, -7.35, 5.7, 9.2, "window", .08)]
sides += [(5, -2.55, 2.55, G, G + 4.05, "frame", .05), (5, -.95, .95, U, 8.75, "frame", .05)]
h = Room("hall", outline, G, C2, CREAM, sides)
made.append(h)
h.shell(split=(C1, U))
HX, HY = 6.6, 1.9                                          # edge of the opening in the upper floor
STEP, RUN = (U - G) / 30, .32
MID = G + 15 * STEP                                        # landing
S0, S1 = 6.9, 6.9 + 14 * RUN                               # first step and landing
h.tiles(-H, -.4, H, 15.6, G, [(.35, "marble"), (.05, "gold"), (.5, "floor"), (.16, "marble")], "floor")
h.tiles(-5.75, -1.55, 5.75, -.4, G, [(.12, "marble")], "floor")
for r0, r1, mat, z in ((0, 2.02, "gold", .003), (0, 1.94, "marble", .006), (1.72, 1.77, "gold", .009)):
    h.disc(0, 4.2, G + z, r0, r1, mat, 48)
h.on_floor(G + .0)
emblem(h, 2.5, 0, -.012, 4.2, .008)
# upper floor with the big opening
hole = (-HX, HY, HX, 15.65)
h.on_floor(U)
h.wall(-H, -.4, H, 15.65, [(*hole, .45)], "floor")
h.wall(-5.75, -1.55, 5.75, -.4, [], "floor")
h.on_floor(U + .004)
for a, b in (((-H + .3, 0), (-H + .42, 15.2)), ((-HX - .5, HY - .5), (-HX - .38, 12.8)), ((H - .42, 0), (H - .3, 15.2)), ((HX + .38, HY - .5), (HX + .5, 12.8)), ((-HX - .38, HY - .5), (HX + .38, HY - .38))):
    h.quad(*a, *b, 0, "marble")
h.on_ceiling(C1)
h.tint = IVORY
h.wall(-H, -15.6, H, .4, [(-HX, -15.6, HX, -HY, 0)], "plaster")
h.wall(-5.75, .4, 5.75, 1.55, [], "plaster")
h.tint = WHITE
for a, b, c, e in ((-H + .45, .2, -HX - .4, 15.1), (HX + .4, .2, H - .45, 15.1), (-5.3, -1.1, 5.3, 1.5)):
    h.panel(a, -e, c, -b, "gold", .07, .03)
h.at = front()
h.cornice(C1, [(HX, 15.6), *outline[2:], *outline[:2], (-HX, 15.6)], False)
h.mould([(0, C1 - .01), (.07, C1 + .06), (.07, C1 + .16), (.1, C1 + .2), (.1, U - .08), (.14, U - .04), (.14, U + .02), (-.12, U + .02)], [(HX, 13), (HX, HY), (-HX, HY), (-HX, 13)], "trim")
h.mould([(.1, C1 + .24), (.115, C1 + .245), (.115, C1 + .3), (.1, C1 + .305)], [(HX, 13), (HX, HY), (-HX, HY), (-HX, 13)], "gold")
h.ceiling(-H, -.4, H, 15.6, C2, [(-5.4, 2.4, 5.4, 11.4)], .3)
h.ceiling(-5.75, -1.55, 5.75, -.4, C2)
h.cornice(C2, big=1.35)
# stairs
h.stairs(lambda u, d, z: (u, S0 + d, G + z), 4.2, 15, STEP, RUN, 0, 2.6)
h.at = front()
h.box(-2.1, S1 + .03, G, 2.1, 15.6, MID, "trim", 0, "bkf")
h.quad(-2.1, G, 2.1, MID - .05, S1 + .05, "trim")
h.tint = RED
h.on_floor(MID + .006)
h.quad(-1.3, S1, 1.3, 13., 0, "cloth"), h.quad(-2.1, 13., 2.1, 15.6, 0, "cloth")
h.tint = WHITE
for s in (-1, 1):
    f = (lambda u, d, z: (2.1 + d, 14.3 - u, MID + z)) if s > 0 else (lambda u, d, z: (-2.1 - d, 14.3 + u, MID + z))
    h.stairs(f, 2.6, 15, STEP, RUN, MID - G, 1.7)
    h.rail((s * 2., S0 + .06, G + STEP), (s * 2., S1, MID))
    h.rail((s * 2., S1, MID), (s * 2., 13.1, MID))
    h.rail((s * 2., 13.1, MID), (s * (HX - .02), 13.1, U))
    h.rail((s * (HX + .06), 13.1, U), (s * (HX + .06), HY - .06, U))
    h.at = front(s * 2.0, S0 - .12)                         # heavy posts at the foot of the stairs, each with a lamp
    h.box(-.2, -.2, G, .2, .2, G + 1.15, "marble", .02, "bt")
    h.box(-.24, -.24, G + 1.15, .24, .24, G + 1.22, "gold", .02)
    block(place(s * 2.0, S0 - .12, G), -.2, -.2, 0, .2, .2, 1.8)
    h.lathe([(.07, 0), (.05, .06), (.03, .2), (.05, .3)], 10, "gold", 0, 0, G + 1.22)
    h.lathe([(.05, 0), (.15, .1), (.17, .2), (.13, .32), (0, .38)], 12, "light", 0, 0, G + 1.52)
    lamp(s * 2.0, S0 - .4, G + 2.1, 14, .2)
    ramps.append({"from": unity(s * 2.1, 14.3, MID), "to": unity(s * (2.1 + 14 * RUN), 14.3, U), "width": 2.6})
h.rail((-HX - .06, HY - .06, U), (HX + .06, HY - .06, U))
ramps.append({"from": unity(0, S0 - .02, G), "to": unity(0, S1, MID), "width": 4.2})
block(place(0, 0, 0), -2.1, S1, G, 2.1, 15.6, MID)
# the lion over the landing
north = h.side(1)[0]
h.lion_wall(north, H, 6.35, 4.0, 5.2, 3.3)
for s in (-1, 1):
    h.sconce(north, H + s * 2.75, 5.5, 12)
    h.picture(north, H + s * 4.6, 7.9, 1.5, "sherini" if s < 0 else "chhota_sheru")
# columns below and above the gallery
for s in (-1, 1):
    for y in (HY - .1, 6.9, 11.7):
        h.column(s * (HX + .42), y, G, C1 - .0, .25)
    h.statue(s * 3.6, 7.6, G, -s * 12, 1.05)
    h.palm(s * 5.2, -.9, G, 1.15, 1.7)
    h.palm(s * 4.4, 12.2, G, 1.1, 1.7)
    h.palm(s * 8.7, 14.9, G, 1.1, 1.6)
    h.palm(s * 8.8, 15., U, 1., 1.5)
    # console with flowers and a portrait between the two doorways
    side = h.side(0 if s < 0 else 2)[0]
    u = 9.4 if s < 0 else 15.6 - 9.0
    x = s * (H - .28)
    at = h.table(x, 9., -90 if s > 0 else 90, 1.7, .45, .9, G)
    h.vase(place(x, 9., G), .9, 1.15)
    h.picture(side, u, 3.0, 1.25, "sheru" if s > 0 else "family") if s > 0 else h.picture(side, u, 2.9, 1.9, "family")
    h.picture(side, 9.4 if s < 0 else 6.6, U + 2.1, 1.7, "bike" if s < 0 else "car")
    h.sconce(side, 7.6 if s < 0 else 8.2, 2.5), h.sconce(side, 11. if s < 0 else 5.0, 2.5)
    h.sconce(side, 2.6 if s < 0 else 13.4, 2.5), h.sconce(side, 2.6 if s < 0 else 13.4, U + 1.9)
    h.sofa(s * 7.95, .75 + .35, 180, 1.9, 2, CREAM, U, (RED,))
h.rug(-1.5, -.05, 1.5, 1.95, G, [YELLOW, (.12, CHAR), (.05, YELLOW), (1, RED)])
h.chandelier(0, 4.4, C2 + .3, 3.1, 1.5, 330, 3)
for s in (-1, 1):
    h.downlights([(s * 8, y) for y in (1.6, 5.6, 9.4, 13.2)], C1, 12)
    h.downlights([(s * 8, y) for y in (1.6, 5.6, 9.4, 13.2)], C2, 16)
h.downlights([(x, -.2) for x in (-4, -1.4, 1.4, 4)], C1, 12)
h.downlights([(-2.8, 13.6), (2.8, 13.6)], C2, 20)
spot("hall_enter", "stand", 0, .6, G, 180), spot("hall_stairs_view", "stand", 0, 13.8, MID, 0)
door("outside", "hall", -2.55, -2.1, 2.55, -1.55, G, G + 4.05)
door("outside", "hall", -.95, -2.1, .95, -1.55, U, 8.75)

# ================================================================== living room
L0, L1, Y0, YM, YN, Y9 = -25.65, -10., .35, 9.05, 9.35, 15.65
rect = lambda x0, y0, x1, y1: [(x0, y0), (x0, y1), (x1, y1), (x1, y0)]
D2 = (-13.4, -11.2)                                        # doorway from living to dining
living = Room("living", rect(L0, Y0, L1, YM), G, C1, (.95, .9, .8),
              win(3, LEFT, LOW) + [(3, -18.3, -16.7, G, 3.47, "glassdoor", .08), (2, *A_DOOR, G, G + DOORTOP, "door", .3), (1, *D2, G, G + DOORTOP, "door", .15)] + win(0, [(2.2, 4.2), (7, 8.95)], LOW))
made.append(living)
r = living
r.shell(curtains=EMERALD)
r.tiles(L0, Y0, L1, YM, G, [(.3, "marble"), (.04, "gold")], "floor")
r.ceiling(L0, Y0, L1, YM, C1, [(-23.6, 2.2, -12., 7.4)])
r.cornice(C1)
door("hall", "living", -10, *[A_DOOR[0]], -9.4, A_DOOR[1], G, G + DOORTOP)
cx = -18.6
r.rug(cx - 2.9, 2.75, cx + 2.9, 7.05, G, [YELLOW, (.18, EMERALD), (.06, YELLOW), (.5, CREAM), (.05, YELLOW), (1, EMERALD)])
r.sofa(cx, 2.75, 180, 3.5, 3, IVORY, G, (EMERALD, YELLOW))
r.sofa(cx - 2.75, 4.95, 90, 2.4, 2, IVORY, G, (YELLOW,))
r.sofa(cx + 2.75, 4.95, -90, 2.4, 2, IVORY, G, (EMERALD,))
at = r.table(cx, 4.9, 0, 1.7, 1., .42, G)
r.vase(place(cx - .45, 4.9, G), .42, .6, None, IVORY)
r.at = place(cx + .3, 4.8, G)
for i, c in enumerate((RED, NAVY, IVORY)):
    r.tint = c
    r.box(-.18 + .02 * i, -.12, .42 + .035 * i, .16 + .02 * i, .13, .455 + .035 * i, "paint", 0, "b")
r.tint = WHITE
wall = r.side(1)[0]                                        # television on black marble
u = cx - L0
r.at = wall
r.box(u - 2.3, -.1, G, u + 2.3, 0, C1 - .5, "marble", 0, "kb")
r.panel(u - 2.36, G, u + 2.36, C1 - .44, "gold", .09, .13)
r.picture(wall, u, 2.72, 2.9, "tv", -.12, "screen", "black", .06)
r.cabinet(wall, u - 2., -.55, G + .0, u + 2., -.1, G + .5, 4)
for s in (-1, 1):
    r.at = place(cx + s * 1.75, YM - .33, G)
    r.lathe([(.05, 0), (.09, .1), (.1, .2), (.05, .34), (.04, .4)], 10, "gold", 0, 0, .5)
    r.palm(cx + s * 2.85, 8.45, G, 1., 1.5)
west = r.side(0)[0]                                        # bookshelf between the west windows
r.cabinet(west, 4.45 - Y0, -.42, G, 6.75 - Y0, 0, G + .9, 2, "wood", None)
r.at = west
r.frame(4.4 - Y0, G + .9, 6.8 - Y0, C1 - .55, .07, -.38, 0, "wood", .01)
r.quad(4.4 - Y0, G + .9, 6.8 - Y0, C1 - .55, -.02, "wood")
for k in range(5):
    z = G + .97 + k * .47
    r.at = west
    if k:
        r.box(4.47 - Y0, -.34, z - .03, 6.73 - Y0, 0, z, "wood", 0, "klr")
    r.books(west, 4.5 - Y0, 6.7 - Y0, -.3, z, k) if k != 2 else r.vase(place(L0 + .2, 5.6, 0), z, .55, None, None)
block(place(L0, 0, 0, 90), 4.4, -.42, G, 6.8, 0, C1)
# grand piano, white with gold
at = r.at = place(-23.2, 2.6, G, 38)
shape = [(-.75, -.75), (.75, -.75), (.75, .1), (.62, .5), (.3, .75), (.05, 1.0), (-.25, 1.15), (-.6, 1.1), (-.75, .85)]
r.tint = IVORY
r.solid(shape, .68, .98, "paint")
r.box(-.75, -1.0, .66, .75, -.7, .78, "paint", .015)
lid = [(x * .97 - .02, y * .97 + .02) for x, y in shape]
r.at = lambda u, d, z: at(u + (z - 1.0) * -.0, d, z)
top = [(x, y, 1.02 + (x + .75) * .62) for x, y in lid if y > -.6 or True]
r.poly(top, "paint"), r.poly([(x, y, z - .03) for x, y, z in top[::-1]], "paint")
for i in range(len(top)):
    (a, b, c), (e, f, g) = top[i], top[(i + 1) % len(top)]
    r.poly([(a, b, c - .03), (e, f, g - .03), (e, f, g), (a, b, c)], "gold")
r.box(-.68, -.97, .78, .68, -.76, .8, "paint", 0, "b")
r.tint = (.02, .02, .02)
for i in range(14):
    if i % 7 not in (2, 6):
        r.box(-.6 + i * .09, -.9, .8, -.56 + i * .09, -.77, .815, "paint", 0, "b")
r.tint = WHITE
r.box(-.4, -.68, .98, .4, -.65, 1.2, "gold", .01)
r.tube([(.55, .2, .98), (.45, .2, 1.72)], .012, "gold", 4)
for u, d in ((-.6, -.6), (.6, -.6), (-.35, .85)):
    r.lathe([(.04, 0), (.05, .05), (.035, .12), (.06, .55), (.07, .68)], 8, "gold", u, d, 0)
block(at, -.75, -1., 0, .75, 1.1, 1.3)
r.at = place(*at(0, -1.45, 0)[:2], G, 38)
r.legs(-.4, -.18, .4, .18, .42, .05)
r.tint = EMERALD
r.puff(-.42, -.2, .4, .42, .2, .52, "cloth", .05, .01, False)
r.tint = WHITE
r.picture(r.side(2)[0], .35 + .85, 2.9, 1.0, "sherini")
r.chandelier(cx, 4.9, C1 + .24, 1.35, .85, 120)
r.chandelier(-13.2, 4.9, C1 + .24, 1.1, .55, 60, 1)
r.downlights([(x, y) for x in (-24.6, -21.5, -18.5, -15.5, -11.) for y in (1.3, 8.2)], C1, 8)
r.at = front()
at = r.table(-13.2, 2.2, 0, .9, .9, .75, G)
r.vase(place(-13.2, 2.2, G), .75, 1.1, IVORY, YELLOW)
r.chair(-14.2, 2.2, 90, EMERALD, G), r.chair(-12.2, 2.2, -90, EMERALD, G)

# ================================================================== dining room
dining = Room("dining", rect(L0, YN, L1, Y9), G, C1, (.9, .84, .72),
              win(1, [(-15, -13), (-20, -18), (-25, -23)], LOW) + win(0, [(11.8, 13.8)], LOW) + [(2, *B_DOOR, G, G + DOORTOP, "door", .3), (3, *D2, G, G + DOORTOP, "door", .15)])
made.append(dining)
r = dining
r.shell(curtains=NAVY)
r.tiles(L0, YN, L1, Y9, G, [(.25, "wood"), (.04, "gold")], "parquet")
r.ceiling(L0, YN, L1, Y9, C1, [(-23.2, 10.7, -13.2, 14.3)])
r.cornice(C1)
door("hall", "dining", -10, B_DOOR[0], -9.4, B_DOOR[1], G, G + DOORTOP)
door("living", "dining", D2[0], YM, D2[1], YN, G, G + DOORTOP)
cx, cy = -18.4, 12.5
r.rug(cx - 3.7, cy - 1.75, cx + 3.7, cy + 1.75, G, [YELLOW, (.16, NAVY), (.05, YELLOW), (1, (.75, .68, .55))])
at = r.at = place(cx, cy, G)
r.box(-2.7, -.62, .72, 2.7, .62, .78, "marble", .02)
r.box(-2.66, -.58, .66, 2.66, .58, .72, "gold", 0, "t")
for u in (-1.7, 1.7):
    r.lathe([(.36, 0), (.38, .04), (.3, .08), (.12, .16), (.1, .3), (.17, .45), (.12, .55), (.3, .66)], 14, "gold", u, 0, 0)
block(at, -2.7, -.62, 0, 2.7, .62, .8)
r.tint = RED
r.at = at
r.box(-2.2, -.2, .78, 2.2, .2, .786, "cloth", 0, "b")
r.tint = WHITE
for i in range(5):
    x = cx - 2. + i
    r.chair(x, cy - .85, 180, NAVY, G, 1.12, False), r.chair(x, cy + .85, 0, NAVY, G, 1.12, False)
    for s in (-1, 1):
        r.at = place(x, cy + s * .42, G)
        r.lathe([(.1, .784), (.145, .8)], 12, "gold", 0, 0, 0)
        r.tint = IVORY
        r.lathe([(.145, .8), (.105, .796), (0, .795)], 12, "paint", 0, 0, 0)
        r.tint = WHITE
        r.lathe([(.03, .78), (.008, .79), (.008, .86), (.035, .9), (.03, .97)], 6, "crystal", .2, s * -.05, 0)
r.chair(cx - 3.1, cy, 90, NAVY, G, 1.4, False), r.chair(cx + 3.1, cy, -90, NAVY, G, 1.4, False)
block(at, -3.4, -1.1, 0, 3.4, 1.1, .9)
r.vase(place(cx, cy, G), .78, .85)
for u in (-1.35, 1.35):                                    # covered dishes and a hill of laddus
    r.at = at
    r.lathe([(.2, .786), (.22, .8), (.2, .82), (.17, .9), (.08, .96), (.02, .97), (.03, 1.0), (0, 1.02)], 14, "gold", u, 0, 0)
for u in (-.7, .7):
    r.at = at
    r.lathe([(.1, .786), (.04, .8), (.04, .86), (.19, .89)], 12, "gold", u, 0, 0)
    r.lathe([(.19, .89), (0, .89)], 12, "gold", u, 0, 0)
    r.tint = ORANGE
    for k, (n, q) in enumerate(((7, .12), (4, .06), (1, 0))):
        for i in range(n):
            a = 2 * math.pi * i / n
            r.lathe([(0, 0), (.04, .02), (.045, .05), (.025, .085), (0, .09)], 6, "cloth", u + q * math.cos(a), q * math.sin(a), .89 + .065 * k)
    r.tint = WHITE
south = r.side(3)[0]                                       # sideboard under the coast picture. u runs from east to west here
u = L1 - (-18.4)
r.cabinet(south, u - 1.6, -.5, G, u + 1.6, 0, G + .95, 4)
r.picture(south, u, 3.0, 2.7, "coast")
for s in (-1, 1):
    r.table_lamp(place(-18.4 + s * 1.2, YN + .25, G), .95, 1.1)
    r.sconce(south, u + s * 2.3, 2.6)
r.at = place(-18.4, YN + .25, G)
r.lathe([(.18, .95), (.2, .97), (.06, 1.), (.05, 1.1), (.16, 1.2), (.2, 1.36), (.17, 1.38), (0, 1.3)], 14, "gold", 0, 0, 0)
r.statue(-24.6, 10.4, G, 135, 1.0)
r.palm(-10.7, 15., G, 1.1, 1.6), r.palm(-24.9, 15., G, 1.05, 1.5), r.palm(-10.7, 10., G, 1., 1.4)
r.chandelier(cx - 1.5, cy, C1 + .24, 1.45, .62, 80), r.chandelier(cx + 1.5, cy, C1 + .24, 1.45, .62, 80)
r.downlights([(x, y) for x in (-24.4, -21, -15.4, -12) for y in (10., 15.)], C1, 7)

# ================================================================== throne room, two floors high
T0, T1, AY = 10., 23.65, -.6
outline = [(T0, Y0), (T0, YM), (T1, YM), (T1, AY), (18.35, AY), (18.35, Y0)]
throne = Room("throne", outline, G, C2, (.93, .87, .75),
              win(5, RIGHT, LOW) + win(5, RIGHT, HIGH) + [(5, 12.75, 14.35, G, 3.47, "glassdoor", .08), (5, 12.75, 14.35, U, 8.17, "glassdoor", .08)]
              + [(2, a, b, *h_, "bare", .08) for a, b in ((2.2, 4.2), (7, 8.95)) for h_ in (LOW, HIGH)]
              + [(0, *A_DOOR, G, G + DOORTOP, "door", .3), (0, *A_DOOR, U, U + DOORTOP, "view", .3), (3, 18.4, 23.6, G + .02, 8.3, "arch", 0)])
made.append(throne)
r = throne
r.shell(split=(C1, U), curtains=RED)
# wall around the round-topped window
r.at = at = r.side(3)[0]
c, q, zs, z0 = T1 - 21., 2.05, 5.7, .8
arc = [(c - q * math.cos(math.pi * i / 20), zs + q * math.sin(math.pi * i / 20)) for i in range(21)]
lo, hi, top = T1 - 23.6, T1 - 18.4, 8.3
r.tint = r.wall_tint
r.quad(lo, G + .02, hi, z0, 0, "plaster"), r.quad(lo, z0, c - q, zs, 0, "plaster"), r.quad(c + q, z0, hi, zs, 0, "plaster")
r.quad(lo, zs, c - q, top, 0, "plaster"), r.quad(c + q, zs, hi, top, 0, "plaster")
for (a, b), (e, f) in zip(arc, arc[1:]):
    r.poly([(a, 0, b), (e, 0, f), (e, 0, top), (a, 0, top)], "plaster")
r.tint = WHITE
line = [(c - q, z0), *arc, (c + q, z0)]
for (a, b), (e, f) in zip(line, line[1:]):
    r.poly([(a, 0, b), (a, .12, b), (e, .12, f), (e, 0, f)], "trim")
    g = lambda u, z, k: (c + (u - c) * k, zs + (z - zs) * k if z > zs else z)
    for k0, k1, d0, d1, mat in ((1, 1.08, -.08, -.08, "trim"), (1.08, 1.11, -.1, -.1, "gold")):
        (p0, q0), (s0, t0), (p1, q1), (s1, t1) = g(a, b, k0), g(e, f, k0), g(a, b, k1), g(e, f, k1)
        r.poly([(p0, d0, q0), (s0, d0, t0), (s1, d1, t1), (p1, d1, q1)], mat)
        r.poly([(p1, d1, q1), (s1, d1, t1), (s1, 0, t1), (p1, 0, q1)], mat)
        r.poly([(s0, d0, t0), (p0, d0, q0), (p0, 0, q0), (s0, 0, t0)], mat)
r.box(c - q - .2, -.2, z0 - .1, c + q + .2, .12, z0, "marble", .015, "k")
for u in (c - .7, c + .7):
    r.box(u - .035, .0, z0, u + .035, .1, zs, "black", 0, "ktb")
for z in (2.4, 4.05, zs):
    r.box(c - q, .01, z - .035, c + q, .1, z + .035, "black", 0, "klr")
for i in range(1, 6):
    w = math.pi * i / 6
    dx, dz = -math.cos(w), math.sin(w)
    nx, nz = dz * .03, -dx * .03
    p, s = (c + dx * .72, zs + dz * .72), (c + dx * q, zs + dz * q)
    r.poly([(p[0] - nx, .02, p[1] - nz), (p[0] + nx, .02, p[1] + nz), (s[0] + nx, .02, s[1] + nz), (s[0] - nx, .02, s[1] - nz)], "black")
fan = [(c - .72 * math.cos(math.pi * i / 10), zs + .72 * math.sin(math.pi * i / 10)) for i in range(11)]
for (a, b), (e, f) in zip(fan, fan[1:]):
    k = .9
    r.poly([(a, .015, b), (c + (a - c) * k, .015, zs + (b - zs) * k), (c + (e - c) * k, .015, zs + (f - zs) * k), (e, .015, f)], "black")
r.tiles(T0, Y0, T1, YM, G, [(.3, "marble"), (.05, "gold")], "floor")
r.tiles(18.35, AY, T1, Y0, G, [(.1, "marble")], "floor")
r.ceiling(T0, Y0, T1, YM, C2, [(12., 2., 21.8, 7.6)], .3)
r.ceiling(18.35, AY, T1, Y0, C2)
r.cornice(C2, big=1.35)
r.mould([(0, C1 - .02), (.06, C1 + .02), (.06, C1 + .12), (.12, C1 + .2), (.12, C1 + .32), (.06, C1 + .36), (0, C1 + .4)], [(18.35, AY), (18.35, Y0), (T0, Y0), (T0, YM), (T1, YM), (T1, AY)], "trim")
door("hall", "throne", 9.4, A_DOOR[0], 10, A_DOOR[1], G, G + DOORTOP)
door("hall", "throne", 9.4, A_DOOR[0], 10, A_DOOR[1], U, U + DOORTOP)
r.rail((T0 + .06, A_DOOR[0] - .2, U), (T0 + .06, A_DOOR[1] + .2, U), .14, 1.4)
yc = 5.6
r.rug(T0 + .1, yc - 1.0, 20.2, yc + 1.0, G, [YELLOW, (.07, RED), (.05, YELLOW), (1, RED)])
for i in range(3):                                         # platform
    o = .42 * (2 - i)
    r.at = front()
    r.box(20.9 - o, yc - 1.75 - o, G + .16 * i, T1, yc + 1.75 + o, G + .16 * (i + 1), "marble" if i % 2 == 0 else "trim", .02, "br")
    r.box(20.9 - o - .008, yc - 1.75 - o - .008, G + .16 * i + .125, T1, yc + 1.75 + o + .008, G + .16 * i + .145, "gold", 0, "br")
    block(place(0, 0, 0), 20.9 - o, yc - 1.75 - o, G + .16 * i, T1, yc + 1.75 + o, G + .16 * (i + 1))
P = G + .48
r.tint = RED
r.at = front()
for i in range(3):
    o = .42 * (2 - i)
    r.at = front()
    r.poly([(20.89 - o - .02, yc - .8, G + .16 * i), (20.89 - o - .02, yc - .8, G + .16 * (i + 1) + .006), (20.89 - o - .02, yc + .8, G + .16 * (i + 1) + .006), (20.89 - o - .02, yc + .8, G + .16 * i)], "cloth")
    r.on_floor(G + .16 * (i + 1) + .006)
    r.quad(20.87 - o, yc - .8, 20.9 - o + (.42 if i < 2 else 1.6), yc + .8, 0, "cloth")
r.tint = WHITE
east = r.side(2)[0]
u = YM - yc
r.at = east                                                # marble wall behind the throne
r.lion_wall(east, u, 6.35, 2.5, 5.2, 2.1)
r.at = east
r.box(u - 1.31, -.05, P, u + 1.31, 0, 3.7, "marble", 0, "kb")
for s in (-1, 1):                                          # tall red drapes on both sides
    r.curtain(u + s * .95, s, .5, P, 9.0, RED, -.24)
r.tube([(u - 1.6, -.24, 9.03), (u + 1.6, -.24, 9.03)], .035, "gold", 6)
at = r.at = place(22.5, yc, P, -90)                        # the throne, looking west to the door
r.box(-.68, -.55, .0, .68, .55, .12, "gold", .03, "b")
for s in (-1, 1):
    for d in (-.45, .4):
        r.lathe([(.09, .12), (.12, .17), (.06, .24), (.08, .38)], 8, "gold", s * .55, d, 0)
r.box(-.64, -.5, .36, .64, .5, .5, "gold", .03)
r.tint = RED
r.puff(-.5, -.52, .48, .5, .36, .66, "cloth", .08, .04)
r.puff(-.46, .3, .66, .46, .44, 1.75, "cloth", .07, .04)
r.tint = WHITE
r.box(-.62, .38, .4, .62, .52, 1.9, "gold", .03)
for s in (-1, 1):
    a, b = sorted((s * .5, s * .68))
    r.box(a, -.48, .82, b, .42, .92, "gold", .03)
    r.box(a + .03, -.4, .5, b - .03, -.28, .82, "gold", .02, "tb"), r.box(a + .03, .2, .5, b - .03, .32, .82, "gold", .02, "tb")
    r.tint = RED
    r.puff(a + .015, -.3, .9, b - .015, .3, .97, "cloth", .03, 0, False)
    r.tint = WHITE
    v, f = SMALL
    for t in f:
        r.poly([(v[i][0] * .3 + s * .59, v[i][1] * .3 - .42, v[i][2] * .3 + .97) for i in t], "gold")
    r.lathe([(.07, .4), (.08, .5), (.05, .6), (.05, 1.8), (.08, 1.86), (.06, 1.93), (.09, 2.0), (0, 2.12)], 10, "gold", s * .62, .45, 0)
top = [(-.62, 1.9), (-.5, 2.1), (-.25, 2.18), (0, 2.42), (.25, 2.18), (.5, 2.1), (.62, 1.9)]
r.poly([(x, .38, z) for x, z in top][::-1], "gold"), r.poly([(x, .52, z) for x, z in top], "gold")
for (a, b), (e, f) in zip(top, top[1:]):
    r.poly([(a, .38, b), (e, .38, f), (e, .52, f), (a, .52, b)], "gold")
emblem(r, .55, 0, .38, 2.08, .05)
block(at, -.68, -.1, 0, .68, .55, 2.4)
block(at, -.7, -.5, 0, -.48, .5, .95), block(at, .48, -.5, 0, .7, .5, .95)
spot("throne", "throne", *at(0, -.12, .66), -90)
for s in (-1, 1):
    r.statue(21.6, yc + s * 1.55, P, -90, .8)
    for x in (12.7, 16.6):
        r.column(x, yc + s * 2.65, G, C2, .32)
        lamp(x, yc + s * 2.0, 3.2, 8, .2)
        r.lathe([(.05, 0), (.1, .22)], 8, "light", 0, s * -.42, 3.0), r.lathe([(.02, -.1), (.05, 0)], 8, "gold", 0, s * -.42, 3.0)
north = r.side(1)[0]
for x in (14.65, 19.):                                     # long banners and the big portrait
    r.at = north
    r.lion_wall(north, x - T0, 2.75, 1.5, 3.2, 1.2)
r.picture(north, 6.7, 7.3, 2.2, "sheru")
r.picture(north, 2.6, 7.3, 1.7, "sherini"), r.picture(north, 10.9, 7.3, 1.7, "chhota_sheru")
for x in (11.7, 17., 21.6):
    r.sconce(north, x - T0, 2.8)
# stand for the Golden Crown, in front of the round window
at = r.at = place(21., .75, G)
r.lathe([(.5, 0), (.52, .05), (.46, .1)], 20, "gold", 0, 0, 0)
r.lathe([(.44, .1), (.34, .2), (.3, .85), (.38, .95)], 20, "marble", 0, 0, 0)
r.lathe([(.38, .95), (.42, .98), (.42, 1.03), (0, 1.03)], 20, "gold", 0, 0, 0)
r.tint = RED
r.puff(-.24, -.24, 1.02, .24, .24, 1.14, "cloth", .06, .03)
r.tint = WHITE
block(at, -.45, -.45, 0, .45, .45, 1.2)
spot("golden_crown", "item", 21., .75, G + 1.15, 0)
r.palm(18.95, 0., G, 1.1, 1.8), r.palm(23.05, 0., G, 1.1, 1.8), r.palm(10.7, 8.4, G, 1.1, 1.7), r.palm(10.7, 1., G, 1.1, 1.7)
r.chandelier(15.4, yc, C2 + .3, 3.4, 1.15, 260, 3)
r.downlights([(x, y) for x in (11., 14.6, 18.6, 22.6) for y in (1.4, 8.3)], C2, 26)

crown = Part("golden_crown")                               # its own object, so quests can hide it or build it up
crown.at = place(21., .75, G + 1.15)
n = 40
crown.lathe([(.15, 0), (.17, .01), (.17, .06), (.155, .07)], 20, "gold")
ring = [(.155 + .03 * (.05 + .1 * abs(math.cos(math.pi * i * 8 / n))), .1 + .11 * abs(math.cos(math.pi * i * 8 / n)) ** 1.4) for i in range(n)]
for i in range(n):
    j = (i + 1) % n
    a, b = 2 * math.pi * i / n, 2 * math.pi * j / n
    p = [(.155 * math.sin(a), -.155 * math.cos(a), .07), (.155 * math.sin(b), -.155 * math.cos(b), .07), (ring[j][0] * 1.12 * math.sin(b), -ring[j][0] * 1.12 * math.cos(b), ring[j][1]), (ring[i][0] * 1.12 * math.sin(a), -ring[i][0] * 1.12 * math.cos(a), ring[i][1])]
    crown.poly(p, "gold"), crown.poly(p[::-1], "gold")
for i in range(8):
    a = 2 * math.pi * i / 8
    crown.lathe([(0, -.018), (.018, 0), (0, .018)], 6, "crystal", .178 * math.sin(a), -.178 * math.cos(a), .225)
    crown.tint = RED if i % 2 else EMERALD
    crown.lathe([(0, -.016), (.014, 0), (0, .016)], 6, "paint", .172 * math.sin(a), -.172 * math.cos(a), .035)
    crown.tint = WHITE

# ================================================================== kitchen
K0 = 10.
kitchen = Room("kitchen", rect(K0, YN, T1, Y9), G, C1, (.97, .94, .88),
               win(1, [(10.3, 12), (15, 17), (20, 22)], LOW) + win(2, [(11.8, 13.8)], LOW) + [(0, *B_DOOR, G, G + DOORTOP, "door", .3)])
made.append(kitchen)
r = kitchen
r.shell(curtains=None)
r.tiles(K0, YN, T1, Y9, G, [(.2, "marble")], "floor")
r.ceiling(K0, YN, T1, Y9, C1, [(12.6, 10.9, 20.4, 14.1)])
r.cornice(C1)
door("hall", "kitchen", 9.4, B_DOOR[0], 10, B_DOOR[1], G, G + DOORTOP)
south = r.side(3)[0]                                       # u = T1 - x
X = lambda x: T1 - x
W = (.95, .92, .85)
r.cabinet(south, X(23.6), -.66, G, X(21.4), 0, G + 2.5, 4, "paint", None, W)
r.cabinet(south, X(13.4), -.66, G, X(11.2), 0, G + 2.5, 4, "paint", None, W)
r.at, r.tint = south, STEEL                                # big fridge
r.box(X(21.3), -.72, G + .05, X(19.9), 0, G + 2.5, "paint", .02, "kb")
r.tint = CHAR
r.box(X(20.62), -.73, G + .08, X(20.58), -.71, G + 2.47, "paint", 0, "k")
r.tint = WHITE
for x in (20.72, 20.48):
    r.box(X(x) - .015, -.79, G + .9, X(x) + .015, -.76, G + 1.9, "gold", .005)
block(place(0, YN, 0, 180), -21.3, -.72, G, -19.9, 0, G + 2.5)
r.cabinet(south, X(19.8), -.62, G, X(17.5), 0, G + .92, 4, "paint", "marble", W)
r.cabinet(south, X(16.2), -.62, G, X(13.5), 0, G + .92, 4, "paint", "marble", W, 3)
r.at, r.tint = south, CHAR                                 # cooker with gold trim
r.box(X(17.45), -.66, G + .06, X(16.25), 0, G + .93, "paint", .015, "kb")
r.tint = WHITE
r.panel(X(17.35), G + .2, X(16.35), G + .68, "gold", .03, .015, -.66)
r.quad(X(17.25), G + .3, X(16.45), G + .58, -.665, "crystal")
r.box(X(17.3), -.72, G + .72, X(16.4), -.7, G + .745, "gold", 0)
for i in range(5):
    r.box(X(17.25) + i * .2 - .02, -.69, G + .81, X(17.25) + i * .2 + .02, -.66, G + .85, "gold", 0, "k")
for u in (X(17.15), X(16.55)):
    for d in (-.47, -.18):
        r.lathe([(.11, .93), (.11, .955), (.07, .955)], 10, "black", u, d, G)
block(place(0, YN, 0, 180), -19.8, -.66, G, -13.5, 0, G + .95)
r.at = place(17.15, YN + .47, G)                           # pots
r.lathe([(.12, .955), (.13, .97), (.13, 1.12), (.14, 1.13), (.03, 1.17), (.02, 1.2), (0, 1.21)], 12, "gold", 0, 0, 0)
r.at = place(16.55, YN + .2, G)
r.lathe([(.1, .955), (.15, 1.03), (.12, 1.1), (.13, 1.12), (.02, 1.15), (0, 1.17)], 12, "gold", 0, 0, 0)
r.at = south                                               # hood
r.tint = W
c = X(16.85)
for a, b, wd, dd in ((G + 1.9, G + 2.05, .65, .62), (G + 2.7, C1 - .1, .3, .36)):
    r.box(c - wd, -dd, a, c + wd, 0, b, "paint", .01, "k")
lo, hi = [(c - .65, 0), (c - .65, -.62), (c + .65, -.62), (c + .65, 0)], [(c - .3, 0), (c - .3, -.36), (c + .3, -.36), (c + .3, 0)]
for i in range(3):
    r.poly([(*lo[i], G + 2.05), (*lo[i + 1], G + 2.05), (*hi[i + 1], G + 2.7), (*hi[i], G + 2.7)], "paint")
r.tint = WHITE
r.box(c - .67, -.64, G + 2.03, c + .67, 0, G + 2.07, "gold", 0, "k")
emblem(r, .42, c, -.5, G + 2.36, .03)
r.box(X(19.8), -.015, G + .92, X(13.5), 0, G + 1.75, "marble", 0, "kb")
for a, b in ((19.8, 17.6), (16.1, 13.5)):                  # upper cupboards
    r.cabinet(south, X(a), -.36, G + 1.75, X(b), 0, G + 2.75, 4, "paint", None, W, 0, False)
    r.at = south
    r.box(X(a) + .05, -.3, G + 1.735, X(b) - .05, -.25, G + 1.75, "light", 0, "kt")
    lamp((a + b) / 2, YN + .3, G + 1.68, 9, .8)
r.at = place(18.6, YN + .33, G)                            # sink
r.box(-.4, -.22, .925, .4, .2, .935, "black", 0, "b")
r.tube([(0, .24, .92), (0, .24, 1.25), (0, .16, 1.33), (0, .04, 1.3), (0, .02, 1.2)], .016, "gold", 6)
ix, iy = 16.4, 12.7                                        # island
at = place(ix, iy, G)
r.cabinet(at, -1.9, -.55, 0, 1.9, .3, .95, 6, "paint", None, W)
r.at = at
r.tint = W
r.box(-1.9, .28, .06, 1.9, .32, .95, "paint", 0, "b")
r.tint = WHITE
r.box(-2.05, -.62, .93, 2.05, .75, 1.0, "marble", .02)
r.box(-2.02, -.59, .9, 2.02, .72, .93, "gold", 0, "t")
block(at, -2.05, -.62, 0, 2.05, .75, 1.)
for i in range(4):
    x = ix - 1.35 + .9 * i
    r.at = f = place(x, iy + 1.1, G)
    r.lathe([(.2, 0), (.2, .02), (.03, .05), (.03, .66)], 10, "gold", 0, 0, 0)
    r.hoop(0, 0, .25, .15, .012, "gold", 10, 4)
    r.tint = RED
    r.puff(-.19, -.19, .65, .19, .19, .75, "cloth", .05, .015, False), r.puff(-.18, .13, .78, .18, .19, 1.0, "cloth", .03, 0, False)
    r.tint = WHITE
    r.box(-.02, .15, .7, .02, .17, .85, "gold", 0)
    block(f, -.2, -.2, 0, .2, .2, .9)
    spot(f"kitchen_stool_{i}", "sit", x, iy + 1.1, G + .75, 0)
for i in range(3):
    x = ix - 1.3 + 1.3 * i
    r.at = front()
    r.tube([(x, iy, C1 + .24), (x, iy, G + 2.35)], .01, "gold", 4)
    r.at = front(x, iy)
    r.lathe([(.2, 0), (.17, .14), (.06, .24), (.03, .3), (0, .31)], 14, "gold", 0, 0, G + 2.1)
    r.poly([(.19 * math.cos(-a * math.pi / 6), .19 * math.sin(-a * math.pi / 6), G + 2.12) for a in range(12)], "light")
    lamp(x, iy, G + 2.05, 26, .18)
r.at = place(ix - .3, iy + .1, G)                          # fruit
r.lathe([(.1, 1.), (.06, 1.02), (.17, 1.08), (.24, 1.14), (.22, 1.14), (.05, 1.05)], 14, "gold", 0, 0, 0)
for i, c in enumerate((ORANGE, YELLOW, RED, ORANGE, (.3, .5, .05), YELLOW)):
    a = i * 1.1
    r.tint = c
    r.lathe([(0, 0), (.05, .02), (.062, .06), (.045, .1), (0, .115)], 7, "paint", .11 * math.cos(a) * (i > 0), .11 * math.sin(a) * (i > 0), 1.09 + (.06 if i == 0 else 0))
r.tint = (.75, .55, .3)
r.at = place(ix + 1.2, iy - .1, G)
r.box(-.28, -.18, 1., .28, .18, 1.03, "paint", .008)
r.tint = WHITE
tx, ty = 21.8, 13.                                         # breakfast table by the window
r.at = at = place(tx, ty, G)
r.lathe([(.34, 0), (.35, .03), (.08, .1), (.07, .55), (.25, .7)], 14, "gold", 0, 0, 0)
r.lathe([(.25, .7), (.72, .7), (.75, .72), (.75, .75), (0, .75)], 24, "marble", 0, 0, 0)
block(at, -.6, -.6, 0, .6, .6, .75)
r.vase(place(tx, ty, G), .75, .6, IVORY, YELLOW)
for a in range(4):
    w = math.radians(a * 90 + 45)
    r.chair(tx + math.sin(w), ty - math.cos(w), a * 90 + 45 + 180, IVORY, G, 1.05)
r.palm(23.05, 10.6, G, 1., 1.6), r.palm(13.4, 15.1, G, 1., 1.5), r.palm(18.5, 15.1, G, 1., 1.5)
r.downlights([(x, y) for x in (11.2, 14.4, 18.6, 22.4) for y in (10.4, 15.)], C1, 10)

# ================================================================== bedroom
D3 = (-22.7, -20.5)                                        # doorway from bedroom to dressing room
bed = Room("bedroom", rect(L0, Y0, L1, YM), U, C2, (.9, .85, .82),
           win(3, LEFT, HIGH) + [(3, -18.3, -16.7, U, 8.17, "glassdoor", .08), (2, *A_DOOR, U, U + DOORTOP, "door", .3), (1, *D3, U, U + DOORTOP, "door", .15)] + win(0, [(2.2, 4.2), (7, 8.95)], HIGH))
made.append(bed)
r = bed
r.shell(curtains=(.36, .03, .1))
r.tiles(L0, Y0, L1, YM, U, [(.25, "wood"), (.04, "gold")], "parquet")
r.ceiling(L0, Y0, L1, YM, C2, [(-23.4, 2.2, -12.2, 7.4)])
r.cornice(C2)
door("hall", "bedroom", -10, A_DOOR[0], -9.4, A_DOOR[1], U, U + DOORTOP)
bx = -15.2
ROSE = (.36, .03, .1)
r.rug(bx - 2.5, 4.3, bx + 2.5, 8.3, U, [YELLOW, (.16, ROSE), (.05, YELLOW), (1, CREAM)])
at = r.at = place(bx, YM - 1.3, U)                         # huge bed with posts
r.box(-1.25, -1.2, .12, 1.25, 1.2, .36, "gold", .03, "")
r.legs(-1.25, -1.2, 1.25, 1.2, .12, .1)
r.tint = IVORY
r.puff(-1.2, -1.17, .34, 1.2, 1.12, .66, "cloth", .1, .02)
r.tint = ROSE
r.puff(-1.27, -1.22, .3, 1.27, .15, .7, "cloth", .1, .015)
r.tint = YELLOW
r.box(-1.275, -.62, .4, 1.275, -.5, .715, "cloth", .02, "b")
r.tint = IVORY
for u in (-.62, .62):
    r.puff(u - .5, .5, .64, u + .5, .95, .86, "cloth", .1, .04), r.puff(u - .42, .8, .68, u + .42, 1.08, 1.1, "cloth", .1, .04)
for u, c in ((-.3, ROSE), (.3, ROSE)):
    r.tint = c
    r.puff(u - .24, .4, .68, u + .24, .58, 1.02, "cloth", .08, .04)
r.tint = ROSE
for i in range(6):                                         # buttoned headboard
    for k in range(3):
        r.puff(-1.26 + .42 * i, 1.13, .62 + .4 * k, -.84 + .42 * i, 1.23, 1.02 + .4 * k, "cloth", .05, .035, False)
r.tint = WHITE
r.panel(-1.36, .5, 1.36, 1.92, "gold", .1, .12, 1.24)
r.box(-1.36, 1.2, .1, 1.36, 1.29, 1.92, "gold", .02, "f")
emblem(r, .62, 0, 1.2, 2.2, .05)
for s in (-1, 1):
    r.at = at
    for d in (-1.17, 1.17):
        r.lathe([(.06, 0), (.07, .3), (.045, .5), (.035, 1.4), (.03, 2.5), (.05, 2.55), (.03, 2.6)], 8, "gold", s * 1.32, d, 0)
    r.box(s * 1.32 - .035, -1.205, 2.58, s * 1.32 + .035, 1.205, 2.67, "gold", .01)
    f = place(*at(s * 1.32, 1.05, 0)[:2], U, 0)
    r.at = f
    r.curtain(0 if s < 0 else 0, s, .3, .05, 2.6, IVORY, -.05)
    r.at = at
    r.box(-1.3, s * 1.17 - .035, 2.58, 1.3, s * 1.17 + .035, 2.665, "gold", .01, "lr")
    n = place(bx + s * 1.85, YM - .3, U)
    r.cabinet(n, -.36, -.24, 0, .36, .28, .62, 1, "wood", "marble", WHITE, 2)
    r.table_lamp(n, .62, 1.15, 14)
r.at, r.tint = at, IVORY
r.poly([(-1.3, -1.17, 2.66), (1.3, -1.17, 2.66), (1.3, 1.17, 2.66), (-1.3, 1.17, 2.66)], "cloth"), r.poly([(-1.3, 1.17, 2.62), (1.3, 1.17, 2.62), (1.3, -1.17, 2.62), (-1.3, -1.17, 2.62)], "cloth")
r.tint = WHITE
block(at, -1.35, -1.2, 0, 1.35, 1.3, .75), block(at, -1.35, 1.1, 0, 1.35, 1.3, 2.7)
spot("bed_left", "sleep", bx - .6, YM - 1.3, U + .7, 0), spot("bed_right", "sleep", bx + .6, YM - 1.3, U + .7, 0)
r.at = f = place(bx, YM - 2.95, U)
r.legs(-.85, -.24, .85, .24, .36, .06)
r.tint = ROSE
r.puff(-.88, -.26, .34, .88, .26, .52, "cloth", .07, .02)
r.tint = WHITE
block(f, -.88, -.26, 0, .88, .26, .52)
west = r.side(0)[0]                                        # fireplace between the west windows
u = 5.6 - Y0
r.at = west
r.box(u - 1., -.32, U, u - .55, 0, U + 1.15, "marble", .015, "kb"), r.box(u + .55, -.32, U, u + 1., 0, U + 1.15, "marble", .015, "kb")
r.box(u - .55, -.32, U + .85, u + .55, 0, U + 1.15, "marble", 0, "klrt")
r.box(u - 1.12, -.4, U + 1.15, u + 1.12, 0, U + 1.25, "trim", .02, "k")
r.panel(u - .58, U, u + .58, U + .88, "gold", .05, .03, -.32)
r.quad(u - .55, U + .03, u + .55, U + .85, -.02, "black")
r.box(u - 1.1, -.75, U, u + 1.1, 0, U + .04, "marble", .01, "kb")
for i, (a, hgt) in enumerate(((-.28, .26), (-.12, .42), (.06, .5), (.2, .36), (.33, .22))):
    r.tint = (1, .55 + .1 * (i % 2), .25)
    r.lathe([(.05, .1), (.085, .18), (.05, .1 + hgt * .6), (0, .1 + hgt)], 5, "light", u + a, -.14, U)
r.tint = WHITE
for a in (-.2, .12):
    r.tube([(u + a - .22, -.2, U + .1), (u + a + .24, -.12, U + .14)], .05, "wood", 6)
lamp(*west(u, -.6, U + .5), 26, .4, "fire")
block(place(L0, 5.6, U, 90), -1.1, -.45, 0, 1.1, 0, 1.3)
r.picture(west, u, U + 2.35, 1.95, "family")
r.rug(-24.7, 4.1, -21.4, 7.1, U, [YELLOW, (.12, CREAM), (.04, YELLOW), (1, ROSE)])
r.sofa(-22.4, 5.6, -90, 2.2, 2, IVORY, U, (YELLOW, ROSE))
sth = r.side(3)[0]                                         # dressing table
u = L1 - (-12.6)
r.cabinet(sth, u - .8, -.5, U, u + .8, 0, U + .78, 3, "wood", "marble", WHITE, 3)
r.at = sth
k = 24
pts = [(u + .48 * math.cos(2 * math.pi * i / k), U + 1.75 + .72 * math.sin(2 * math.pi * i / k)) for i in range(k)]
out = [(u + .58 * math.cos(2 * math.pi * i / k), U + 1.75 + .82 * math.sin(2 * math.pi * i / k)) for i in range(k)]
r.poly([(a, -.05, b) for a, b in pts], "mirror")
for i in range(k):
    j = (i + 1) % k
    r.poly([(*pts[i][:1], -.05, pts[i][1]), (out[i][0], -.08, out[i][1]), (out[j][0], -.08, out[j][1]), (pts[j][0], -.05, pts[j][1])], "gold")
    r.poly([(out[i][0], -.08, out[i][1]), (out[i][0], 0, out[i][1]), (out[j][0], 0, out[j][1]), (out[j][0], -.08, out[j][1])], "gold")
r.sconce(sth, u - .85, U + 1.7), r.sconce(sth, u + .85, U + 1.7)
r.chair(-12.6, 1.35, 0, ROSE, U, .95)
r.vase(place(-12.1, Y0 + .25, U), .78, .55)
r.picture(r.side(2)[0], YM - 2.4, U + 2.1, 1.1, "sherini")
r.picture(r.side(1)[0], -11.35 - L0, U + 2.1, 1.0, "chhota_sheru")
r.palm(-10.7, 8.3, U, 1., 1.5), r.palm(-18.9, 8.4, U, 1.05, 1.6), r.palm(-24.9, .95, U, 1., 1.4)
r.chandelier(-17.8, 4.8, C2 + .24, 1.2, .75, 110)
r.downlights([(x, y) for x in (-24.6, -21.5, -18.3, -11.) for y in (1.3, 8.2)], C2, 7)

# ================================================================== Chhota Sheru's room
Q = -17.2
kid = Room("chhota_room", rect(Q, YN, L1, Y9), U, C2, (.5, .72, .9), win(1, [(-15, -13)], HIGH) + [(2, *B_DOOR, U, U + DOORTOP, "door", .3)])
made.append(kid)
r = kid
r.shell(curtains=YELLOW, panels=False)
r.tiles(Q, YN, L1, Y9, U, [(.15, "wood")], "parquet")
r.ceiling(Q, YN, L1, Y9, C2)
r.cornice(C2)
door("hall", "chhota_room", -10, B_DOOR[0], -9.4, B_DOOR[1], U, U + DOORTOP)
r.on_ceiling(C2)                                           # stars and a moon on the ceiling
for i in range(16):
    x, y, s = rng.uniform(Q + .6, L1 - .6), rng.uniform(YN + .6, Y9 - .6), rng.uniform(.08, .2)
    pts = [(x + (s if k % 2 == 0 else s * .42) * math.sin(k * math.pi / 5), -.01, -y + (s if k % 2 == 0 else s * .42) * math.cos(k * math.pi / 5)) for k in range(10)]
    r.poly(pts[::-1], "gold")
r.at = front()
r.disc(-12.9, 12.4, U + .012, 0, 1.75, "cloth", 32)        # round play mat with a road
r.tint = (.15, .5, .2)
r.disc(-12.9, 12.4, U + .016, 0, 1.68, "cloth", 32)
r.tint = (.2, .2, .22)
r.disc(-12.9, 12.4, U + .02, .85, 1.35, "cloth", 32)
r.tint = SKY
r.disc(-12.9, 12.4, U + .02, 0, .45, "cloth", 24)
r.tint = WHITE
for i in range(16):
    a, b = 2 * math.pi * i / 16, 2 * math.pi * (i + .5) / 16
    r.on_floor(U + .024)
    r.poly([(-12.9 + q * math.cos(w), 0, 12.4 + q * math.sin(w)) for q, w in ((1.08, a), (1.12, a), (1.12, b), (1.08, b))], "cloth")


def toy_car(r, at, s, tint, bed=False):
    """Round little racing car. The big one is a bed."""
    r.at = lambda u, d, z: at(u * s, d * s, z * s)
    r.tint = tint
    r.puff(-.55, -1.25, .14, .55, 1.1, .5, "paint", .16, .02)
    r.puff(-.5, -1.3, .16, .5, -.45, .6, "paint", .14, .03)
    if bed:
        r.puff(-.62, .85, .2, .62, 1.12, 1.1, "paint", .12, .02)
        for u in (-.62, .5):
            r.puff(u, -.6, .3, u + .12, 1., .72, "paint", .06, .01, False)
    else:
        r.tint = (.08, .1, .14)
        r.puff(-.4, -.4, .45, .4, .6, .82, "paint", .16, .02)
        r.tint = tint
        r.box(-.5, .95, .72, .5, 1.12, .76, "paint", .01), r.box(-.4, 1., .48, -.34, 1.06, .72, "paint", 0), r.box(.34, 1., .48, .4, 1.06, .72, "paint", 0)
    r.tint = IVORY
    r.box(-.12, -1.1, .585, .12, -.5, .635, "paint", .01, "b")
    for u in (-.58, .58):
        for d in (-.8, .72):
            f = r.at
            r.at = lambda a, b, c, u=u, d=d, f=f: f(u + c, d + a, .24 + b)
            r.tint = (.03, .03, .035)
            r.lathe([(0, -.1), (.2, -.1), (.24, -.06), (.24, .06), (.2, .1), (0, .1)], 12, "paint")
            r.tint = WHITE
            r.lathe([(.1, .1), (.12, .115), (0, .12)], 8, "gold"), r.lathe([(0, -.12), (.12, -.115), (.1, -.1)], 8, "gold")
            r.at = f
    r.tint = WHITE
    for u in (-.3, .3):
        r.puff(u - .1, -1.33, .36, u + .1, -1.25, .5, "light", .035, 0, False)


toy_car(r, place(-15.35, 14.45, U, 90), 1.0, RED, True)
r.at = place(-15.35, 14.45, U, 90)
r.tint = IVORY
r.puff(-.5, -.5, .42, .5, .95, .62, "cloth", .08, .02)
r.tint = SKY
r.puff(-.51, -.52, .45, .51, .35, .66, "cloth", .08, .02)
r.tint = YELLOW
r.puff(-.34, .5, .6, .34, .82, .76, "cloth", .07, .03)
r.tint = WHITE
block(r.at, -.65, -1.3, 0, .65, 1.12, .75)
spot("chhota_bed", "sleep", -15.45, 14.45, U + .66, 90)
toy_car(r, place(-12.0, 12.95, U + .02, 40), .28, YELLOW), toy_car(r, place(-13.4, 11.4, U + .02, -120), .28, (.05, .25, .7)), toy_car(r, place(-14., 12.6, U + .02, 175), .28, EMERALD)
for at in (r.side(0)[0],):                                 # toy shelves
    for k in range(3):
        r.at, r.tint = at, IVORY
        r.box(.5, -.36, U + .02 + .5 * k, 2.9, 0, U + .06 + .5 * k, "paint", .01, "k")
    for u in (.5, 1.28, 2.08, 2.86):
        r.box(u, -.36, U, u + .04, 0, U + 1.52, "paint", 0, "kb")
    r.box(.48, -.38, U + 1.52, 2.92, 0, U + 1.57, "paint", .01, "k")
    for k, (u, z, c) in enumerate(((.9, .06, RED), (1.7, .06, SKY), (2.45, .06, YELLOW), (.9, .56, EMERALD), (2.45, .56, ORANGE), (1.7, 1.06, PURPLE))):
        r.tint = c
        if k % 3 == 2:
            r.lathe([(0, 0), (.1, .03), (.15, .12), (.15, .18), (.1, .27), (0, .3)], 10, "paint", u, -.18, U + z)
        else:
            r.box(u - .26, -.33, U + z, u + .26, -.04, U + z + .26, "paint", .015, "b")
    r.books(at, 1.36, 2.02, -.3, U + .56, 3), r.books(at, .6, 1.2, -.3, U + 1.06, 4)
    r.tint = WHITE
    block(place(Q, YN, U, 90), .48, -.38, 0, 2.92, 0, 1.6)
    r.picture(at, 1.7, U + 2.45, 1.35, "chhota_sheru")


def teddy(r, x, y, z, yaw, s, tint, mane):
    """Soft toy lion."""
    f = place(x, y, z, yaw)
    r.at = lambda u, d, h: f(u * s, d * s, h * s)
    ball = lambda u, d, h, q, c, sides=10: (setattr(r, "tint", c), r.lathe([(0, -q), (q * .7, -q * .7), (q, 0), (q * .7, q * .7), (0, q)], sides, "cloth", u, d, h))
    ball(0, 0, .28, .28, tint), ball(0, .06, .72, .32, mane, 12), ball(0, -.1, .7, .23, tint), ball(0, -.3, .64, .1, IVORY, 8), ball(0, -.39, .68, .03, CHAR, 6)
    for u in (-1, 1):
        ball(u * .2, .0, .98, .08, tint, 6), ball(u * .09, -.3, .76, .028, CHAR, 6), ball(u * .24, -.12, .36, .1, tint, 8), ball(u * .17, -.27, .1, .11, tint, 8)
    r.tint = WHITE


teddy(r, -10.75, 14.9, U, -40, 1.25, (.85, .6, .25), (.45, .2, .05))
teddy(r, -14.6, 14.75, U + .62, 60, .42, IVORY, (.8, .65, .4))
for x, y, c in ((-10.9, 10.2, ORANGE), (-11.9, 9.95, (.1, .35, .8))):     # bean bags
    r.at, r.tint = place(x, y, U), c
    r.lathe([(.36, 0), (.46, .1), (.45, .28), (.3, .48), (.12, .62), (0, .64)], 14, "cloth")
    block(r.at, -.4, -.4, 0, .4, .4, .5)
r.tint = WHITE
for i in range(9):                                         # building blocks
    x, y = -15.6 + .24 * (i % 4) + rng.uniform(-.03, .03), 11.6 + .02 * i
    r.at, r.tint = place(x, y, U + .2 * (i // 4), rng.uniform(-14, 14)), [RED, YELLOW, SKY, EMERALD, ORANGE][i % 5]
    r.box(-.1, -.1, 0, .1, .1, .2, "paint", .015)
r.at, r.tint = place(-11.2, 11.6, U + .02), IVORY          # football
r.lathe([(0, 0), (.08, .02), (.13, .08), (.13, .16), (.08, .22), (0, .24)], 10, "paint")
r.tint = WHITE
r.picture(r.side(3)[0], 3.9, U + 2.1, 1.3, "car"), r.picture(r.side(3)[0], 5.6, U + 2.1, 1.3, "bike")
at = r.table(-13.2, YN + .38, 180, 1.5, .6, .72, U, "wood")
r.table_lamp(place(-12.7, YN + .3, U), .72, .75, 8)
r.books(place(-13.6, YN + .3, U, 180), -.25, .2, -.08, .72, 9)
r.chair(-13.2, YN + 1.05, 0, YELLOW, U, .95)
r.at = front(-13.6, 12.4)                                  # lamp like a hot-air balloon
for i in range(8):
    r.tint = RED if i % 2 else IVORY
    ring = [(0, .6), (.2, .55), (.3, .35), (.26, .15), (.1, 0)]
    for (a, b), (e, f) in zip(ring, ring[1:]):
        w0, w1 = 2 * math.pi * i / 8, 2 * math.pi * (i + 1) / 8
        p = [(e * 1.4 * math.cos(w0), e * 1.4 * math.sin(w0), C2 - 1.35 + f * 1.4), (e * 1.4 * math.cos(w1), e * 1.4 * math.sin(w1), C2 - 1.35 + f * 1.4), (a * 1.4 * math.cos(w1), a * 1.4 * math.sin(w1), C2 - 1.35 + b * 1.4), (a * 1.4 * math.cos(w0), a * 1.4 * math.sin(w0), C2 - 1.35 + b * 1.4)]
        r.poly(p if a else p[:3], "cloth")
r.tint = (.5, .3, .12)
r.box(-.12, -.12, C2 - 1.75, .12, .12, C2 - 1.57, "paint", .02)
r.tint = WHITE
r.tube([(0, 0, C2), (0, 0, C2 - .52)], .008, "gold", 4)
for s in (-1, 1):
    for q in (-1, 1):
        r.tube([(s * .11, q * .11, C2 - 1.58), (s * .1, q * .1, C2 - 1.34)], .005, "gold", 3)
lamp(-13.6, 12.4, C2 - 1.9, 70, .4)
r.downlights([(x, y) for x in (-16.2, -13.6, -11.) for y in (10.3, 14.8)], C2, 12)

# ================================================================== dressing room
dress = Room("dressing", rect(L0, YN, -17.5, Y9), U, C2, (.9, .86, .78), win(1, [(-20, -18), (-25, -23)], HIGH) + win(0, [(11.8, 13.8)], HIGH) + [(3, *D3, U, U + DOORTOP, "door", .15)])
made.append(dress)
r = dress
r.shell(curtains=None, panels=False, rail=False)
r.tiles(L0, YN, -17.5, Y9, U, [(.2, "marble"), (.04, "gold")], "floor")
r.ceiling(L0, YN, -17.5, Y9, C2, [(-24., 10.9, -19.1, 14.2)])
r.cornice(C2)
door("bedroom", "dressing", D3[0], YM, D3[1], YN, U, U + DOORTOP)


def suit(r, at, u, z, tint, lapel):
    """A suit on a hanger."""
    r.at, r.tint = at, tint
    f = [(-.47, -.1), (-.51, -.14), (-.49, -.72), (-.1, -.72), (-.08, -.14), (-.12, -.1), (-.25, -.05), (-.34, -.05)]
    for q in (-1, 1):                                      # jacket with sloping shoulders
        side = [(u + q * .048, d, z + h) for d, h in f]
        r.poly(side[::-1] if q < 0 else side, "cloth")
    for (d0, h0), (d1, h1) in zip(f, f[1:] + f[:1]):
        r.poly([(u - .048, d0, z + h0), (u + .048, d0, z + h0), (u + .048, d1, z + h1), (u - .048, d1, z + h1)][::-1], "cloth")
    r.box(u - .04, -.45, z - 1.2, u + .04, -.14, z - .72, "cloth", 0, "tbk")
    r.tint = lapel
    r.box(u - .014, -.516, z - .6, u + .014, -.49, z - .16, "cloth", 0, "ktb")
    r.tint = WHITE
    r.tube([(u, -.29, z - .07), (u, -.29, z + .02)], .006, "gold", 3)


SUITS = [(IVORY, YELLOW), (CREAM, YELLOW), (CHAR, YELLOW), (IVORY, CHAR), (RED, YELLOW), (NAVY, YELLOW), (IVORY, YELLOW), (EMERALD, YELLOW), (CHAR, IVORY), (CREAM, RED)]


def wardrobe(r, at, u0, u1, seed):
    """Open cupboard with lights: suits above, shoes below."""
    n = max(1, round((u1 - u0) / 1.45))
    w = (u1 - u0) / n
    r.at = at
    r.quad(u0, U + .05, u1, U + 2.75, -.02, "wood")
    r.box(u0, -.62, U, u1, 0, U + .1, "wood", .01, "kb"), r.box(u0 - .03, -.66, U + 2.7, u1 + .03, 0, U + 2.86, "wood", .02, "k")
    r.box(u0 - .035, -.67, U + 2.74, u1 + .035, 0, U + 2.77, "gold", 0, "k")
    for i in range(n + 1):
        u = u0 + w * i
        r.box(u - .03, -.6, U + .1, u + .03, 0, U + 2.7, "wood", 0, "ktb")
        r.box(u - .012, -.612, U + .1, u + .012, -.6, U + 2.7, "gold", 0, "ktb")
    for i in range(n):
        a, b = u0 + w * i + .03, u0 + w * (i + 1) - .03
        r.at = at
        r.box(a, -.58, U + .62, b, 0, U + .65, "wood", 0, "klr"), r.box(a, -.58, U + 2.2, b, 0, U + 2.23, "wood", 0, "klr")
        r.box(a, -.56, U + 2.185, b, -.52, U + 2.2, "light", 0, "kt")
        r.tube([(a, -.3, U + 2.03), (b, -.3, U + 2.03)], .014, "gold", 5)
        lamp(*at((a + b) / 2, -.45, U + 2.1), 5, .5)
        k = int((b - a) / .17)
        for j in range(k):
            suit(r, at, a + (b - a) * (j + .5) / k, U + 2.0, *SUITS[(j + i * 3 + seed) % len(SUITS)])
        for j in range(4):                                 # shoes and hat boxes
            c = a + (b - a) * (j + .5) / 4
            r.at, r.tint = at, [IVORY, CHAR, LEATHER, IVORY][(j + i) % 4]
            for q in (-.06, .06):
                r.box(c + q - .045, -.5, U + .1, c + q + .045, -.2, U + .18, "paint", .03, "b"), r.box(c + q - .04, -.31, U + .17, c + q + .04, -.2, U + .26, "paint", 0, "b")
        for j, c in enumerate((IVORY, RED, CHAR)):
            r.at, r.tint = at, c
            r.box(a + .08 + j * .43, -.45, U + 2.23, a + .44 + j * .43, -.1, U + 2.45 + .06 * (j % 2), "paint", .015, "b")
        r.tint = WHITE


east = r.side(2)[0]
wardrobe(r, east, .15, 6.1, 0)
block(place(-17.5, 0, U, -90), -Y9, -.66, 0, -YN, 0, 2.86)
sth = r.side(3)[0]                                         # u = -17.5 - x
wardrobe(r, sth, .75, 2.7, 4)
block(place(0, YN, U, 180), 17.5, -.66, 0, 20.2, 0, 2.86)
north = r.side(1)[0]                                       # big mirror between the back windows. u = x - L0
u = -21.5 - L0
r.at = north
r.quad(u - .85, U + .15, u + .85, U + 2.75, -.06, "mirror")
r.panel(u - .97, U + .03, u + .97, U + 2.87, "gold", .14, .1)
emblem(r, .5, u, -.02, U + 3.12, .05)
r.sconce(north, u - 1.2, U + 1.9, 9), r.sconce(north, u + 1.2, U + 1.9, 9)
spot("mirror", "stand", -21.5, 14.2, U, 180)
ix, iy = -21.5, 12.3                                       # island with watches, glasses and chains
at = place(ix, iy, U)
r.cabinet(at, -1.2, -.5, 0, 1.2, .5, .9, 4, "wood", "marble", WHITE, 3)
r.at = at
r.box(-1.2, .48, .06, 1.2, .52, .86, "wood", 0, "b")
r.at, r.tint = at, RED
r.box(-1.05, -.36, .9, 1.05, .36, .925, "cloth", .01, "b")
r.tint = WHITE
for i in range(5):
    r.hoop(-.85 + .2 * i, -.15, .96, .045, .012, "gold", 10, 4)
    r.lathe([(.03, .955), (.03, .985), (0, .985)], 8, "gold", -.85 + .2 * i, -.2, 0)
    r.tint = CHAR
    for q in (-.035, .035):
        r.puff(-.85 + .2 * i + q - .03, .12, .93, -.85 + .2 * i + q + .03, .15, .975, "paint", .015, 0, False)
    r.tint = WHITE
for i in range(3):
    r.hoop(.35 + .28 * i, .02, .94, .1, .011, "gold", 14, 4), r.lathe([(0, .93), (.03, .94), (0, .97)], 6, "gold", .35 + .28 * i, -.1, 0)
r.at = at_ = place(-24.3, 14.7, U, 0)
r.tint = RED
r.lathe([(.5, .08), (.55, .14), (.55, .36), (.48, .44), (0, .46)], 20, "cloth")
r.tint = WHITE
r.lathe([(.48, 0), (.5, .08)], 20, "gold")
block(at_, -.5, -.5, 0, .5, .5, .45)
r.picture(r.side(0)[0], 1.15, U + 2.1, 1.1, "sheru")
r.palm(-24.95, 10., U, 1., 1.5)
r.chandelier(ix, iy, C2 + .24, 1.15, .62, 90)
r.downlights([(x, y) for x in (-24.8, -21.5, -18.6) for y in (10.4, 14.9)], C2, 9)

# ================================================================== game room
game = Room("game_room", rect(K0, YN, T1, Y9), U, C2, (.2, .13, .32), win(1, [(10.3, 12), (15, 17)], HIGH) + [(0, *B_DOOR, U, U + DOORTOP, "door", .3)])
made.append(game)
r = game
r.shell(curtains=PURPLE)
r.tiles(K0, YN, T1, Y9, U, [(.2, "marble"), (.04, "gold")], "parquet")
r.ceiling(K0, YN, T1, Y9, C2, [(11.6, 10.8, 16.4, 14.2), (17.6, 10.8, 22.4, 14.2)])
r.cornice(C2)
door("hall", "game_room", 9.4, B_DOOR[0], 10, B_DOOR[1], U, U + DOORTOP)
east = r.side(2)[0]                                        # cinema screen
u = Y9 - 12.5
r.at = east
r.box(u - 2.6, -.14, U + .02, u + 2.6, 0, C2 - .5, "marble", 0, "kb")
r.panel(u - 2.66, U, u + 2.66, C2 - .44, "gold", .09, .17)
r.picture(east, u, U + 1.95, 3.9, "tv", -.16, "screen", "black", .07)
r.cabinet(east, u - 1.7, -.6, U, u + 1.7, -.14, U + .42, 4)
for s in (-1, 1):
    r.at, r.tint = east, CHAR
    r.box(u + s * 2.25 - .2, -.62, U, u + s * 2.25 + .2, -.2, U + 1.25, "paint", .02, "b")
    r.tint = WHITE
    for z, q in ((.35, .15), (.75, .13), (1.05, .06)):
        ring = lambda q, d: [(u + s * 2.25 + q * math.cos(2 * math.pi * i / 12), d, U + z + q * math.sin(2 * math.pi * i / 12)) for i in range(12)]
        a, b = ring(q, -.625), ring(q * .75, -.64)
        for i in range(12):
            r.poly([b[i], a[i], a[(i + 1) % 12], b[(i + 1) % 12]][::-1], "gold")
        r.poly(b, "black")
    block(place(T1, 12.5, U, -90), s * 2.25 - .2, -.62, 0, s * 2.25 + .2, 0, 1.25)
lamp(T1 - .5, 12.5, U + 2., 30, 1.6, "screen")
r.rug(18.2, 10.6, 22.6, 14.4, U, [YELLOW, (.14, CHAR), (.05, YELLOW), (1, PURPLE)])
r.sofa(18.5, 12.5, 90, 3.7, 4, (.16, .13, .15), U, (YELLOW, YELLOW), 1.05)
r.sofa(20.3, 10.15, 180, 1.5, 1, (.16, .13, .15), U, ()), r.sofa(20.3, 14.85, 0, 1.5, 1, (.16, .13, .15), U, ())
at = r.table(20.35, 12.5, 90, 1.1, .65, .4, U)
r.at, r.tint = at, CHAR                                    # controllers and popcorn
for q in (-.3, .05):
    r.puff(q - .09, -.05, .4, q + .09, .07, .45, "paint", .025, 0, False)
r.tint = RED
r.lathe([(.07, .4), (.1, .6)], 10, "paint", .35, .1, 0)
r.tint = (1, .9, .6)
r.lathe([(.1, .6), (.07, .66), (0, .68)], 8, "cloth", .35, .1, 0)
r.tint = WHITE
px, py = 13.4, 12.3                                        # pool table
at = r.at = place(px, py, U, 90)
r.box(-1.25, -.7, .55, 1.25, .7, .78, "wood", .03)
for s in (-1, 1):
    r.box(-1.3, s * .68 - .08, .74, 1.3, s * .68 + .08, .86, "wood", .025), r.box(s * 1.24 - .08, -.62, .74, s * 1.24 + .08, .62, .86, "wood", .025)
    for u in (-1, 1):
        r.lathe([(.07, 0), (.1, .06), (.06, .14), (.11, .4), (.13, .55)], 10, "gold", u * 1.05, s * .52, 0)
        r.box(u * 1.24 - .09, s * .68 - .09, .855, u * 1.24 + .09, s * .68 + .09, .872, "gold", .008, "b")
r.tint = (.02, .32, .2)
r.box(-1.17, -.6, .77, 1.17, .6, .81, "cloth", 0, "blrfk")
r.tint = WHITE
for i, (a, b) in enumerate([(.5 + .055 * k, (j - k / 2) * .062) for k in range(5) for j in range(k + 1)] + [(-.6, .05)]):
    r.tint = [YELLOW, (.05, .15, .6), RED, PURPLE, ORANGE, EMERALD, LEATHER, CHAR][i % 8] if i < 15 else IVORY
    r.lathe([(0, 0), (.021, .008), (.03, .03), (.021, .052), (0, .06)], 7, "paint", a, b, .81)
r.tint = WHITE
r.tube([(-1.0, -.35, .87), (.2, -.12, .86)], .012, "wood", 5)
block(at, -1.32, -.76, 0, 1.32, .76, .88)
for s in (-.6, .6):                                        # lamps over the pool table
    r.at = front(px, py + s)
    r.tube([(0, 0, C2 + .24), (0, 0, U + 2.35)], .01, "gold", 4)
    r.tint = EMERALD
    r.lathe([(.24, 0), (.12, .16), (.05, .22), (0, .23)], 14, "paint", 0, 0, U + 2.13)
    r.tint = WHITE
    r.poly([(.22 * math.cos(-a * math.pi / 6), .22 * math.sin(-a * math.pi / 6), U + 2.15) for a in range(12)], "light")
    lamp(px, py + s, U + 2.1, 30, .2)
sth = r.side(3)[0]                                         # arcade machines along the south wall. u = T1 - x
for i, c in enumerate((RED, YELLOW, (.05, .3, .8), EMERALD)):
    x = 11.3 + .95 * i
    at = r.at = place(x, YN + .45, U, 180)
    r.tint = c
    side = [(-.42, 0), (.4, 0), (.4, 1.95), (-.3, 1.95), (-.36, 1.7), (-.12, 1.55), (-.02, 1.08), (-.42, .92)]
    for s in (-1, 1):
        a, b = sorted((s * .36, s * .33))
        f = [(d, z) for d, z in side]
        r.poly([(b, d, z) for d, z in f], "paint"), r.poly([(a, d, z) for d, z in f[::-1]], "paint")
        for (d0, z0), (d1, z1) in zip(f, f[1:] + f[:1]):
            r.poly([(a, d0, z0), (a, d1, z1), (b, d1, z1), (b, d0, z0)], "gold")
    r.tint = CHAR
    r.quad(-.33, .02, .33, .9, -.36, "paint")
    r.poly([(-.33, -.4, .9), (.33, -.4, .9), (.33, -.03, 1.06), (-.33, -.03, 1.06)], "paint")
    r.tint = WHITE
    l, t, w, hh = SLOTS["arcade"]
    r.poly([(-.33, .0, 1.08), (.33, .0, 1.08), (.33, -.1, 1.54), (-.33, -.1, 1.54)], "screen", [(l / 2048, 1 - (t + 300) / 2048), ((l + w) / 2048, 1 - (t + 300) / 2048), ((l + w) / 2048, 1 - (t + 100) / 2048), (l / 2048, 1 - (t + 100) / 2048)])
    r.poly([(-.33, -.34, 1.7), (.33, -.34, 1.7), (.33, -.29, 1.93), (-.33, -.29, 1.93)], "light")
    r.poly([(-.33, -.34, 1.7), (.33, -.34, 1.7), (.33, -.1, 1.54), (-.33, -.1, 1.54)], "black")
    r.tint = RED
    r.lathe([(0, 0), (.03, .02), (.03, .04), (0, .06)], 6, "paint", -.18, -.24, 1.06)
    r.tint = WHITE
    r.tube([(-.18, -.24, .96), (-.18, -.24, 1.07)], .008, "gold", 4)
    for q in range(3):
        r.tint = [YELLOW, SKY, ORANGE][q]
        r.lathe([(.025, 0), (.025, .02), (0, .025)], 6, "paint", .02 + .09 * q, -.24, .97)
    r.tint = WHITE
    block(at, -.36, -.42, 0, .36, .4, 1.95)
    spot(f"arcade_{i}", "stand", x, YN + 1.3, U, 0)
    lamp(x, YN + 1.05, U + 1.4, 3, .3, "screen")
u = T1 - 17.                                               # trophy shelves
r.at = sth
for k in range(3):
    z = U + .95 + .62 * k
    r.box(u - 1.1, -.3, z, u + 1.1, 0, z + .04, "wood", .01, "k"), r.box(u - 1.1, -.305, z + .01, u + 1.1, -.3, z + .03, "gold", 0, "k")
    for j in range(5 - k % 2):
        c, s = u - .85 + (.425 if k % 2 == 0 else .55) * j, .8 + .25 * ((j + k) % 3)
        r.lathe([(.06 * s, 0), (.06 * s, .04 * s), (.02 * s, .07 * s), (.02 * s, .13 * s), (.07 * s, .2 * s), (.09 * s, .32 * s), (.075 * s, .32 * s), (.0, .2 * s)], 10, "gold", c, -.15, z + .04)
r.cabinet(sth, u - 1.1, -.4, U, u + 1.1, 0, U + .8, 4)
r.picture(r.side(1)[0], 13.5 - K0, U + 2.1, 1.3, "bike"), r.picture(r.side(1)[0], 19. - K0, U + 2.1, 1.3, "car")
r.palm(10.7, 15., U, 1., 1.5)
r.downlights([(x, y) for x in (10.9, 14, 17, 19.6, 22.6) for y in (10.1, 15.)], C2, 9)

# ------------------------------------------------------------------ walls for the player: the house shell and the walls between rooms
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


walls("x", 0, .35, -26, -9.4, []), walls("x", 0, .35, 9.4, 18.35, []), walls("x", -1., -.6, 18, 24, []), walls("y", 18, 18.35, -1, .35, [])
walls("y", -26, -25.65, 0, 16, []), walls("y", 23.65, 24, -1, 16, []), walls("x", 15.6, 16, -26, 24, [])
walls("x", -.75, -.4, -9.7, -5.75, [], 0, 11.3), walls("x", -.75, -.4, 5.75, 9.7, [], 0, 11.3), walls("y", -6.1, -5.75, -2.1, -.4, [], 0, 14.9), walls("y", 5.75, 6.1, -2.1, -.4, [], 0, 14.9)
walls("x", -2.1, -1.55, -6.1, 6.1, [(-1.62, 1.62, G, G + 3.5), (-1., 1., U + .02, 8.75)], 0, 14.9)
DT = DOORTOP
walls("y", -10, -9.4, 0, 16, [(*A_DOOR, G, G + DT), (*A_DOOR, U, U + DT), (*B_DOOR, G, G + DT), (*B_DOOR, U, U + DT)])
walls("y", 9.4, 10, 0, 16, [(*A_DOOR, G, G + DT), (*A_DOOR, U + 1.1, U + DT), (*B_DOOR, G, G + DT), (*B_DOOR, U, U + DT)])
walls("x", YM, YN, -26, -10, [(*D2, G, G + DT), (*D3, U, U + DT)]), walls("x", YM, YN, 10, 24, [])
walls("y", -17.5, -17.2, YN, 16, [], U, TOP)
for a, b, c, e, z0, z1 in ((-26, 0, 24, 16, 0, G), (-6.1, -2.1, 6.1, 0, 0, G), (18, -1, 24, 0, 0, G), (-26, 0, -9.4, 16, C1, U), (9.4, YM, 24, 16, C1, U),
                           (-9.4, -.4, -HX, 15.6, C1, U), (HX, -.4, 9.4, 15.6, C1, U), (-HX, -2.1, HX, HY, C1, U), (-26, 0, 24, 16, C2, TOP), (-6.1, -2.1, 6.1, 0, C2, TOP)):
    block(house, a, b, z0, c, e, z1)

# ------------------------------------------------------------------ finish
objects = [p.finish() for p in (*made, crown)]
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
           "lamps": [{**l, "at": unity(*l["at"])} for l in lamps], "triangles": report}, open(f"{OUT}/mansion_inside.json", "w"), indent=1)
json.dump(lamps, open(f"{OUT}/lamps_blender.json", "w"))
bpy.ops.wm.save_as_mainfile(filepath=f"{OUT}/mansion_inside.blend")
