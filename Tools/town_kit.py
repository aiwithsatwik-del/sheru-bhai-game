"""Building blocks for the town: garage, café, houses. Adds signs, wheels, shelves, shutters and plants to mansion_room.py.

Metres, front of the building faces -Y, the road side. Needs: pip install bpy numpy
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import building  # noqa: E402
from mansion_room import *  # noqa: E402,F403
from mansion_room import blocks, doorways, lamps, places, ramps, rooms  # noqa: E402

FONT = os.path.join(HERE, "..", "Game", "Assets", "UI", "Fonts", "BarlowCondensed-SemiBold.ttf")
materials({
    "steel": ((.7, .71, .73), 1, .32, 0), "rubber": ((.9, .9, .9), 0, .75, 0), "stone": ((.8, .72, .6), 0, .6, 0),
    "glow": ((1, 1, 1), 0, .5, 4), "clear": ((.5, .6, .65), 0, .03, 0), "shade": ((.03, .04, .05), .6, .08, 0), "hedge": ((.08, .2, .04), 0, .7, 0),
}, {"stone": 2, "steel": 1, "rubber": 1, "hedge": 1})
TINTED = ("cloth", "paint", "plaster", "light", "glow", "steel", "rubber")
tau = 2 * math.pi
GRAPHITE, SMOKE, BONE, TIGER, HAZARD = (.045, .047, .055), (.2, .205, .22), (.8, .77, .7), (.95, .28, .02), (.95, .6, .02)
SILVER, IRON, TYRE = (.75, .76, .78), (.25, .26, .28), (.02, .02, .022)


def front(x0=0, y0=0):
    """Like front() in building.py, and block() can use it too."""
    f = building.front(x0, y0)
    f.info = (x0, y0, 0, 0)
    return f


def box(r, at, u0, d0, z0, u1, d1, z1, mat, tint=WHITE, soft=.0, skip=""):
    r.at, r.tint = at, tint
    r.box(min(u0, u1), min(d0, d1), min(z0, z1), max(u0, u1), max(d0, d1), max(z0, z1), mat, soft, skip)
    r.tint = WHITE


def turned(r, at, profile, mat, u=0, d=0, z=0, sides=14, tint=WHITE, axis="z"):
    """Round shape. axis is the way it points: u, d or z."""
    r.at = {"z": lambda a, b, h: at(u + a, d + b, z + h), "u": lambda a, b, h: at(u + h, d + a, z + b), "d": lambda a, b, h: at(u + b, d + h, z + a)}[axis]
    r.tint = tint
    r.lathe(profile, sides, mat)
    r.tint = WHITE


def bar(r, at, points, radius, mat="steel", tint=WHITE, sides=6):
    r.at, r.tint = at, tint
    r.tube(points, radius, mat, sides)
    r.tint = WHITE


def flat(r, at, points, mat, tint=WHITE, uv=None):
    r.at, r.tint = at, tint
    r.poly(points, mat, uv)
    r.tint = WHITE


def words(r, at, text, size, u, d, z, mat="gold", tint=WHITE, thick=.03, align="CENTER", smooth=2):
    """Letters standing on a wall. z is their foot, size the height of a line."""
    curve = bpy.data.curves.new("words", "FONT")
    curve.body, curve.size, curve.extrude, curve.align_x, curve.resolution_u = text, size, thick / 2, align, 1 if building.LOD else smooth
    curve.font = bpy.data.fonts.load(FONT, check_existing=True)
    r.at, r.tint = at, tint
    building.add_curve(r, curve, u, d - thick / 2, z, mat)
    r.tint = WHITE


def tyre(r, at, u, d, z, radius=.33, wide=.22, axis="u", rim=None, sides=22):
    """A tyre around its middle. rim is a tint for spokes, or None for a bare tyre."""
    w, R = wide / 2, radius
    turned(r, at, [(R * .62, -w * .8), (R * .74, -w), (R * .93, -w * .95), (R, -w * .72), (R, -w * .1), (R * .975, -w * .08), (R * .975, w * .08), (R, w * .1), (R, w * .72), (R * .93, w * .95), (R * .74, w), (R * .62, w * .8), (R * .6, 0), (R * .62, -w * .8)],
           "rubber", u, d, z, sides, TYRE, axis)
    if rim is None:
        return
    turned(r, at, [(R * .52, -w * .7), (R * .64, -w * .82), (R * .64, w * .82), (R * .55, w * .7), (R * .53, 0), (R * .52, -w * .7)], "steel", u, d, z, sides, rim, axis)
    for s in (-1, 1):
        f = {"u": lambda a, h, e: at(u + s * h, d + a, z + e), "d": lambda a, h, e: at(u + a, d + s * h, z + e), "z": lambda a, h, e: at(u + a, d + e, z + s * h)}[axis]
        for i in range(5):
            t = tau * i / 5
            c, q = math.cos(t), math.sin(t)
            p = lambda along, side, h: f(c * along - q * side, h, q * along + c * side)
            a = [p(.03, -R * .11, w * .72), p(.03, R * .11, w * .72), p(R * .57, R * .07, w * .62), p(R * .57, -R * .07, w * .62)]
            b = [p(.03, -R * .11, w * .4), p(.03, R * .11, w * .4), p(R * .57, R * .07, w * .4), p(R * .57, -R * .07, w * .4)]
            r.at, r.tint = (lambda *v: v), rim
            mid = np.cross(np.subtract(a[1], a[0]), np.subtract(a[2], a[0])) @ (np.array(f(0, 1, 0)) - np.array(f(0, 0, 0)))
            for q4 in (a, [a[0], b[0], b[1], a[1]], [a[1], b[1], b[2], a[2]], [a[3], a[2], b[2], b[3]][::1], [a[0], a[3], b[3], b[0]]):
                r.poly(q4 if mid > 0 else q4[::-1], "steel")
        r.tint = WHITE
        turned(r, at, [(R * .15, s * w * .5), (R * .13, s * w * .8), (0, s * w * .82)] if s > 0 else [(0, -w * .82), (R * .13, -w * .8), (R * .15, -w * .5)], "gold", u, d, z, 10, WHITE, axis)


def stripes(r, at, u0, z0, u1, z1, d, step=.16, slant=.5, one=HAZARD, two=GRAPHITE, mat="paint"):
    """Slanting two-colour stripes that stay inside a rectangle."""
    from itertools import count
    high = z1 - z0
    r.at = at
    for i in count():
        a = u0 - high * slant + i * step
        if a >= u1:
            break
        p = [(a, z0), (a + step, z0), (a + step + high * slant, z1), (a + high * slant, z1)]
        for side, edge in ((1, u0), (-1, u1)):             # cut at both ends
            out = []
            for (x, y), (x2, y2) in zip(p, p[1:] + p[:1]):
                if side * (x - edge) >= 0:
                    out.append((x, y))
                if (side * (x - edge) >= 0) != (side * (x2 - edge) >= 0):
                    k = (edge - x) / (x2 - x)
                    out.append((edge, y + (y2 - y) * k))
            p = out
            if len(p) < 3:
                break
        if len(p) >= 3:
            r.tint = one if i % 2 else two
            r.poly([(x, d, y) for x, y in p], mat)
    r.tint = WHITE


def claws(r, at, u, d, z, size, mat="paint", tint=TIGER, thick=.04):
    """Four claw marks, the garage's own sign."""
    r.at, r.tint = at, tint
    for i, (long, lift) in enumerate(((.78, .0), (1., .06), (.96, .03), (.7, -.06))):
        x, n = (i - 1.5) * .3, 9
        left, right_ = [], []
        for k in range(n):
            t = k / (n - 1)
            y = (t - .5) * long + lift
            bend = -.32 * (t - .5) + .1 * math.sin(t * math.pi)
            w = .085 * math.sin(math.pi * min(1, t * .92 + .04)) ** .7 * (1.25 - .5 * t)
            w *= 1 + (.22 if k % 2 else -.05)              # torn edge
            left.append((u + size * (x - bend - w), z + size * y)), right_.append((u + size * (x - bend + w), z + size * y))
        for k in range(n - 1):
            a, b, c, e = left[k], right_[k], right_[k + 1], left[k + 1]
            r.poly([(p[0], d - thick, p[1]) for p in (a, b, c, e)], mat)
            r.poly([(a[0], d, a[1]), (a[0], d - thick, a[1]), (e[0], d - thick, e[1]), (e[0], d, e[1])], mat)
            r.poly([(b[0], d - thick, b[1]), (b[0], d, b[1]), (c[0], d, c[1]), (c[0], d - thick, c[1])], mat)
    r.tint = WHITE


def strip(r, at, u0, d0, z0, u1, d1, z1, tint=(1, .93, .82), power=0, size=.4, skip=""):
    """A glowing bar, with a baked lamp just in front when power is set."""
    box(r, at, u0, d0, z0, u1, d1, z1, "glow", tint, 0, skip)
    if power:
        lamp(*at((u0 + u1) / 2, (d0 + d1) / 2, (z0 + z1) / 2 - .12), power, size)


def drum(r, at, u, d, z, radius=.29, high=.88, tint=TIGER, sides=20):
    k = radius
    turned(r, at, [(0, .02), (k * .95, .02), (k, 0), (k, high * .32), (k * 1.03, high * .335), (k, high * .35), (k, high * .65), (k * 1.03, high * .665), (k, high * .68), (k, high), (k * .95, high), (k * .95, high - .02), (0, high - .02)], "steel", u, d, z, sides, tint)
    turned(r, at, [(.035, 0), (.035, .02), (0, .02)], "steel", u + k * .55, d, z + high - .02, 8, SILVER)


def carton(r, at, u, d, z, w, l, h, seed=0):
    t = (.62 + .1 * (seed % 3), .43 + .06 * (seed % 3), .25 + .04 * (seed % 2))
    box(r, at, u - w / 2, d - l / 2, z, u + w / 2, d + l / 2, z + h, "rubber", t, .006, "b")
    box(r, at, u - .03, d - l / 2 - .002, z + h * .55, u + .03, d + l / 2 + .002, z + h + .002, "paint", (.75, .62, .4), 0, "b")


def bottle(r, at, u, d, z, s=1., tint=TIGER, cap=GRAPHITE):
    """Oil can."""
    box(r, at, u - .055 * s, d - .035 * s, z, u + .055 * s, d + .035 * s, z + .2 * s, "paint", tint, .012, "b")
    box(r, at, u - .04 * s, d - .037 * s, z + .05 * s, u + .04 * s, d - .034 * s, z + .15 * s, "paint", IVORY, 0, "kb")
    turned(r, at, [(.02 * s, 0), (.02 * s, .035 * s), (0, .035 * s)], "paint", u - .025 * s, d, z + .2 * s, 8, cap)


def cone(r, at, u, d, z=0):
    box(r, at, u - .18, d - .18, z, u + .18, d + .18, z + .03, "rubber", GRAPHITE, .008, "b")
    turned(r, at, [(.135, .03), (.1, .2)], "paint", u, d, z, 14, TIGER), turned(r, at, [(.1, .2), (.072, .34)], "paint", u, d, z, 14, IVORY)
    turned(r, at, [(.072, .34), (.03, .54), (0, .545)], "paint", u, d, z, 14, TIGER)


def rack(r, at, u0, u1, deep, levels, tint=GRAPHITE, solid=True, high=None):
    """Open steel shelves. levels are the heights of the boards."""
    high = high or levels[-1] + .5
    for u in (u0, u1 - .05):
        for d in (-deep, -.05):
            box(r, at, u, d, 0, u + .05, d + .05, high, "steel", tint, 0, "b")
        for z in (levels[0] + .3, high - .2):
            box(r, at, u + .015, -deep + .05, z, u + .035, -.05, z + .03, "steel", tint, 0, "fk")
    for z in levels:
        box(r, at, u0 + .01, -deep + .01, z - .04, u1 - .01, -.01, z, "steel", SMOKE, .006, "k")
    if solid:
        block(at, u0, -deep, 0, u1, 0, high)


def bush(r, x, y, z, s=1., seed=3):
    """Broad-leafed plant."""
    g = np.random.default_rng(seed)
    r.at = front(x, y)
    for i in range(int(16 + 10 * s)):
        a, lean, long, w = 2.4 * i, g.uniform(.25, 1.1), s * g.uniform(.5, .85), .085 * s
        c, q = math.cos(a), math.sin(a)
        rows = [(long * t * math.sin(lean) + .02, z + long * t * math.cos(lean) - .35 * long * t * t * lean, w * k) for t, k in ((0, .15), (.4, .9), (.72, 1), (1, 0))]
        for (r0, h0, w0), (r1, h1, w1) in zip(rows, rows[1:]):
            f = [(c * r0 - q * w0, q * r0 + c * w0, h0), (c * r0 + q * w0, q * r0 - c * w0, h0), (c * r1 + q * w1, q * r1 - c * w1, h1), (c * r1 - q * w1, q * r1 + c * w1, h1)]
            r.poly(f if w1 else f[:3], "leaf")


def planter(r, x, y, z, w, l, h, mat="marble", s=.8, tint=WHITE, solid=True, seed=1):
    f = front(x, y)
    box(r, f, -w / 2, -l / 2, z, w / 2, l / 2, z + h, mat, tint, .015, "b")
    box(r, f, -w / 2 - .015, -l / 2 - .015, z + h - .05, w / 2 + .015, l / 2 + .015, z + h - .03, "gold", WHITE, 0, "")
    box(r, f, -w / 2 + .05, -l / 2 + .05, z + h, w / 2 - .05, l / 2 - .05, z + h + .012, "rubber", (.1, .06, .03), 0, "b")
    n = max(1, round(max(w, l) / .55))
    for i in range(n):
        k = (i + .5) / n - .5
        bush(r, x + (w * k if w >= l else 0), y + (l * k if l > w else 0), z + h, s, seed + i)
    if solid:
        block(place(x, y, 0), -w / 2, -l / 2, z, w / 2, l / 2, z + h + .5 * s)


def screen_on(r, at, u, z, wide, slot="tv", d=0., tall=None):
    """Flat screen with a thin black edge."""
    l, t, w, h = SLOTS[slot]
    tall = tall or wide * h / w
    box(r, at, u - wide / 2 - .025, d - .045, z - tall / 2 - .025, u + wide / 2 + .025, d, z + tall / 2 + .025, "black", WHITE, .008, "")
    q = [(l / 2048, 1 - (t + h) / 2048), ((l + w) / 2048, 1 - (t + h) / 2048), ((l + w) / 2048, 1 - t / 2048), (l / 2048, 1 - t / 2048)]
    flat(r, at, [(u - wide / 2, d - .047, z - tall / 2), (u + wide / 2, d - .047, z - tall / 2), (u + wide / 2, d - .047, z + tall / 2), (u - wide / 2, d - .047, z + tall / 2)], "screen", WHITE, q)


def mullions(r, at, u0, z0, u1, z1, across, up, d=0., deep=.08, wide=.06, mat="black", glass="clear"):
    """Window: a frame, bars and one sheet of glass for each side."""
    r.at = at
    for a, b, c, e in ((u0, z0, u0 + wide, z1), (u1 - wide, z0, u1, z1), (u0, z0, u1, z0 + wide), (u0, z1 - wide, u1, z1)):
        box(r, at, a, d, b, c, d + deep, e, mat)
    for i in range(1, across):
        u = u0 + (u1 - u0) * i / across
        box(r, at, u - wide * .35, d + .005, z0 + wide, u + wide * .35, d + deep - .005, z1 - wide, mat, WHITE, 0, "tb")
    for z in up:
        box(r, at, u0 + wide, d + .005, z - wide * .35, u1 - wide, d + deep - .005, z + wide * .35, mat, WHITE, 0, "lr")
    if glass:
        r.at = at
        r.quad(u0 + wide, z0 + wide, u1 - wide, z1 - wide, d + deep / 2, glass)


def shell(r, low=GRAPHITE, high=BONE, split=1.25, line=TIGER, skirt=GRAPHITE, leave=()):
    """Plain modern walls in two colours with a coloured line between them, black skirting, and framed openings."""
    for i in range(len(r.outline)):
        if i in leave:                                     # made by hand, for example with arches
            continue
        at, long, p, t = r.side(i)
        holes = []
        for k, a, b, lo, hi, kind, deep in r.openings:
            if k != i:
                continue
            c = 0 if abs(t[0]) > .5 else 1
            u0, u1 = sorted(((a - p[c]) * t[c], (b - p[c]) * t[c]))
            holes.append((u0, lo, u1, hi, deep))
            if kind != "bare":
                r.at = at
                r.frame(u0 - .09, lo, u1 + .09, hi + .09, .09, -.03, 0, "black", 0, lo > r.z0 + .1)
        for z0, z1, tint in ((r.z0, r.z0 + split, low), (r.z0 + split, r.z1, high)):
            part = [(a, max(c, z0), b, min(e, z1), deep) for a, c, b, e, deep in holes if c < z1 - .01 and e > z0 + .01]
            r.at, r.tint = at, tint
            wall_clean(r, 0, z0, long, z1, part, [h for h in holes])
        cuts = [(a - .09, b + .09) for a, c, b, e, _ in holes if c < r.z0 + split and e > r.z0 + split]
        for a, b in free([(max(0, x), min(long, y)) for x, y in cuts], long):
            if line and b - a > .05:
                box(r, at, a, -.02, r.z0 + split - .035, b, 0, r.z0 + split + .035, "paint", line, 0, "k")
        cuts = [(a - .09, b + .09) for a, c, b, e, _ in holes if c < r.z0 + .1]
        for a, b in free([(max(0, x), min(long, y)) for x, y in cuts], long):
            if b - a > .05:
                box(r, at, a, -.025, r.z0, b, 0, r.z0 + .14, "paint", skirt, 0, "kb")
    r.at, r.tint = front(), WHITE


def wall_clean(r, u0, z0, u1, z1, part, whole):
    """A wall with holes. The sides of a hole are only made once, by its real edges."""
    tint = r.tint
    r.wall(u0, z0, u1, z1, [(a, c, b, e, 0) for a, c, b, e, _ in part], "plaster")
    for (a, c, b, e, deep), in zip(part):
        real = next(h for h in whole if h[0] == a and h[2] == b and h[1] <= c + 1e-6 and h[3] >= e - 1e-6)
        if not deep:
            continue
        r.poly([(a, 0, c), (a, deep, c), (a, deep, e), (a, 0, e)], "plaster"), r.poly([(b, deep, c), (b, 0, c), (b, 0, e), (b, deep, e)], "plaster")
        if abs(real[3] - e) < 1e-6:
            r.poly([(a, deep, e), (b, deep, e), (b, 0, e), (a, 0, e)], "plaster")
        if abs(real[1] - c) < 1e-6:
            r.poly([(a, 0, c), (b, 0, c), (b, deep, c), (a, deep, c)], "plaster")
    r.tint = tint


def arched(r, at, u0, z0, u1, z1, holes, tint, deep=0., mat="plaster", d=0., n=10):
    """Wall with round-topped openings (middle, radius, bottom, spring line), left to right. deep makes their sides."""
    n = (n, max(4, n // 2), 3)[building.LOD]
    r.at, r.tint = at, tint
    last = u0
    for c, rad, lo, spring in sorted(holes):
        r.quad(last, z0, c - rad, z1, d, mat)
        if lo > z0 + .001:
            r.quad(c - rad, z0, c + rad, lo, d, mat)
        arc = [(c - rad * math.cos(math.pi * i / n), spring + rad * math.sin(math.pi * i / n)) for i in range(n + 1)]
        for (a, b), (e, f) in zip(arc, arc[1:]):
            r.poly([(a, d, b), (e, d, f), (e, d, z1), (a, d, z1)], mat)
        if deep:
            ring = [(c - rad, lo), *arc, (c + rad, lo)]
            for (a, b), (e, f) in zip(ring, ring[1:]):
                r.poly([(a, d, b), (a, d + deep, b), (e, d + deep, f), (e, d, f)], mat)
            if lo > z0 + .001:
                r.poly([(c - rad, d, lo), (c + rad, d, lo), (c + rad, d + deep, lo), (c - rad, d + deep, lo)], mat)
        last = c + rad
    r.quad(last, z0, u1, z1, d, mat)
    r.at, r.tint = front(), WHITE


def arch_frame(r, at, c, rad, lo, spring, wide=.12, out=.04, mat="paint", tint=WHITE, d=0., n=10, base=False):
    """A raised band around a round-topped opening."""
    n = (n, max(4, n // 2), 3)[building.LOD]
    line = lambda q: [(c - q, lo), *[(c - q * math.cos(math.pi * i / n), spring + q * math.sin(math.pi * i / n)) for i in range(n + 1)], (c + q, lo)]
    a, b = line(rad), line(rad + wide)
    r.at, r.tint = at, tint
    for (p, q), (P, Q) in zip(zip(a, a[1:]), zip(b, b[1:])):
        r.poly([(p[0], d - out, p[1]), (q[0], d - out, q[1]), (Q[0], d - out, Q[1]), (P[0], d - out, P[1])][::-1], mat)
        r.poly([(P[0], d - out, P[1]), (Q[0], d - out, Q[1]), (Q[0], d, Q[1]), (P[0], d, P[1])], mat)
        r.poly([(q[0], d - out, q[1]), (p[0], d - out, p[1]), (p[0], d, p[1]), (q[0], d, q[1])], mat)
    if base:
        r.box(c - rad - wide - .04, d - out - .05, lo - .08, c + rad + wide + .04, d, lo, mat, 0, "k")
    r.at, r.tint = front(), WHITE


def arch_glass(r, at, c, rad, lo, spring, d, mat="clear", tint=WHITE, bars="black", split=True, n=10, both=True):
    """Window in a round-topped opening: a sheet of glass, a bar at the spring line and one up the middle."""
    n = (n, max(4, n // 2), 3)[building.LOD]
    arc = [(c - rad * math.cos(math.pi * i / n), spring + rad * math.sin(math.pi * i / n)) for i in range(n + 1)]
    flat(r, at, [(c - rad, d, lo), (c + rad, d, lo), *[(a, d, b) for a, b in arc[::-1]]], mat, tint)
    if not bars:
        return
    for a, b in ((c - rad, c - rad + .05), (c + rad - .05, c + rad)):
        box(r, at, a, d - .03, lo, b, d + .03, spring, bars, tint, 0, "tb")
    box(r, at, c - rad, d - .03, spring - .025, c + rad, d + .03, spring + .025, bars, tint, 0, "lr")
    if lo > .3:
        box(r, at, c - rad, d - .03, lo, c + rad, d + .03, lo + .05, bars, tint, 0, "blr")
    if split:
        box(r, at, c - .025, d - .025, lo, c + .025, d + .025, spring + rad, bars, tint, 0, "tb")
    arch_frame(r, at, c, rad - .05, spring, spring, .05, .03, bars, tint, d, n)
    for (a, b), (e, f) in zip(arc, arc[1:]) if both else ():
        k = lambda x, z: (c + (x - c) * (1 - .05 / rad), spring + (z - spring) * (1 - .05 / rad))
        flat(r, at, [(*k(a, b)[:1], d + .03, k(a, b)[1]), (k(e, f)[0], d + .03, k(e, f)[1]), (e, d + .03, f), (a, d + .03, b)], bars, tint)


def star_tiles(r, x0, y0, x1, y1, z, size, one, two, three, ground):
    """Patterned cement tiles: a star of two colours in every tile, one colour in the corners."""
    n, m = round((x1 - x0) / size), round((y1 - y0) / size)
    r.at = lambda u, d, v: (u, v, z - d)
    a, b = (x1 - x0) / n, (y1 - y0) / m
    for i in range(n):
        for k in range(m):
            cx, cy = x0 + a * (i + .5), y0 + b * (k + .5)
            p = lambda u, v: (cx + u * a / 2, 0, cy + v * b / 2)
            r.tint = one if (i + k) % 2 else three
            for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                f = [p(s, t), p(0, t), p(s, 0)]
                r.poly(f if s * t > 0 else f[::-1], "paint")
            r.tint = ground
            for u, v, w, q in ((0, -1, .32, 0), (1, 0, 0, .32), (0, 1, -.32, 0), (-1, 0, 0, -.32)):
                e = (-v * .32, u * .32)
                r.poly([p(u, v), p(u * .32 + e[0], v * .32 + e[1]), p(u * .32 - e[0], v * .32 - e[1])], "paint")
            r.tint = two
            for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1)):                    # between the points of the star
                u, v = (0, t), (s, 0)
                f = [p(*u), p(*v), p(s * .32, t * .32)]
                n_ = (v[0] - u[0]) * (t * .32 - u[1]) - (v[1] - u[1]) * (s * .32 - u[0])
                r.poly(f if n_ > 0 else f[::-1], "paint")
            r.tint = three if (i + k) % 2 else one
            r.poly([p(-.32, -.32), p(.32, -.32), p(.32, .32), p(-.32, .32)], "paint")
    r.at, r.tint = front(), WHITE


def fan(r, x, y, top, drop=.55, tint=(.3, .18, .1), blades=4, long=.68):
    """Ceiling fan."""
    f = front(x, y)
    z = top - drop
    turned(r, f, [(0, -.06), (.07, -.05), (.08, 0)], "gold", 0, 0, top, 12), bar(r, f, [(0, 0, top), (0, 0, z)], .014, "gold", WHITE, 6)
    turned(r, f, [(0, -.1), (.07, -.09), (.12, -.04), (.12, .02), (.05, .05), (0, .05)], "gold", 0, 0, z, 14)
    for i in range(blades):
        a = tau * i / blades + .4
        c, q = math.cos(a), math.sin(a)
        g = lambda u, d, h, c=c, q=q: (x + c * u - q * d, y + q * u + c * d, z + h - d * .16)
        box(r, g, .1, -.02, -.035, .24, .02, -.02, "gold"), box(r, g, .2, -.07, -.03, .2 + long, .07, -.018, "paint", tint, .004, "")


def cup(r, at, u, d, z, s=1., tint=IVORY, drink=(.45, .2, .06), saucer=True):
    if saucer:
        turned(r, at, [(.03 * s, 0), (.07 * s, .012 * s), (0, .008 * s)], "paint", u, d, z, 12, tint)
    turned(r, at, [(.022 * s, .008 * s), (.036 * s, .03 * s), (.042 * s, .075 * s), (.038 * s, .075 * s), (.034 * s, .062 * s)], "paint", u, d, z, 10, tint)
    turned(r, at, [(.036 * s, .062 * s), (0, .063 * s)], "paint", u, d, z, 10, drink)


def umbrella(r, x, y, z, radius, one, two, high=2.35, sides=8):
    f = front(x, y)
    bar(r, f, [(0, 0, z), (0, 0, z + high + .12)], .025, "wood", WHITE, 8), turned(r, f, [(.28, 0), (.28, .05), (.06, .09), (0, .09)], "black", 0, 0, z, 16)
    for i in range(sides):
        a, b = tau * i / sides, tau * (i + 1) / sides
        t = one if i % 2 else two
        p = lambda a, q, h: (q * math.cos(a), q * math.sin(a), z + h)
        flat(r, f, [p(a, radius, high - .42), p(b, radius, high - .42), p(b, radius * .5, high - .14), p(a, radius * .5, high - .14)], "cloth", t), flat(r, f, [p(a, radius * .5, high - .14), p(b, radius * .5, high - .14), p(a, 0, high + .08)], "cloth", t)
        flat(r, f, [p(a, radius, high - .56), p(b, radius, high - .56), p(b, radius, high - .42), p(a, radius, high - .42)], "cloth", t)


def awning(r, at, u0, u1, z, out, drop, one, two, step=.3):
    """Striped cloth roof over a shop window."""
    n = max(1, round((u1 - u0) / step))
    for i in range(n):
        a, b, t = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n, one if i % 2 else two
        flat(r, at, [(a, -out, z - drop), (b, -out, z - drop), (b, 0, z), (a, 0, z)], "cloth", t)
        m = (a + b) / 2
        flat(r, at, [(a, -out, z - drop), (a, -out, z - drop - .13), (m, -out, z - drop - .2), (b, -out, z - drop - .13), (b, -out, z - drop)], "cloth", t)
    for u, flip in ((u0, 1), (u1, -1)):
        flat(r, at, [(u, 0, z), (u, 0, z - drop), (u, -out, z - drop)][::flip], "cloth", one)
        bar(r, at, [(u, 0, z - drop - .25), (u, -out, z - drop)], .012, "black", WHITE, 5)


def creeper(r, at, line, wide, tint=(.85, .05, .32), seed=4, thick=60):
    """Bougainvillea: leaves and bright flowers along a line of (u, z) points on a wall."""
    g = np.random.default_rng(seed)
    n = max(4, int(thick * (1, .35, .12)[building.LOD]))
    line = np.array(line, float)
    seg = np.linalg.norm(np.diff(line, axis=0), axis=1)
    big = (1, 1.7, 2.8)[building.LOD]
    for i in range(int(seg.sum() * n)):
        t = g.uniform(0, seg.sum())
        k = int(np.searchsorted(np.cumsum(seg), t))
        p = line[k] + (line[k + 1] - line[k]) * ((t - np.r_[0, np.cumsum(seg)][k]) / seg[k]) + g.normal(0, wide / 2.4, 2)
        a, d = g.uniform(0, tau), -g.uniform(.01, .16)
        flower = g.random() < .55
        s = big * (g.uniform(.05, .085) if flower else g.uniform(.07, .12))
        c, q = math.cos(a), math.sin(a)
        f = [(p[0] + s * (c * x - q * y), d - g.uniform(0, .05), p[1] + s * (q * x + c * y)) for x, y in ((-1, 0), (0, -.55), (1, 0), (0, .55))]
        k_ = g.uniform(.75, 1.25)
        flat(r, at, f, "cloth" if flower else "leaf", tuple(min(1, v * k_) for v in tint) if flower else WHITE)


def lights_on_wire(r, p, q, sag=.3, n=9, power=0):
    """A string of small warm lamps."""
    p, q = np.array(p, float), np.array(q, float)
    at = [p + (q - p) * i / n - np.array([0, 0, sag * 4 * (i / n) * (1 - i / n)]) for i in range(n + 1)]
    if building.LOD < 2:
        bar(r, front(), [tuple(a) for a in at], .006, "black", WHITE, 3)
    for a in at[1:-1]:
        turned(r, front(*a[:2]), [(0, -.11), (.035, -.08), (.03, -.03), (0, -.01)], "glow", 0, 0, a[2], 5, (1, .72, .38))


def floor(r, x0, y0, x1, y1, z, mat="paint", tint=WHITE):
    r.at = lambda u, d, v: (u, v, z - d)
    r.tint = tint
    r.quad(x0, y0, x1, y1, 0, mat)
    r.at, r.tint = front(), WHITE


def planks(r, x0, y0, x1, y1, z, tint=(.42, .25, .13), wide=.19, long=2.1, along="y", seed=2):
    """Wooden floor. Every board has its own shade."""
    g = np.random.default_rng(seed)
    r.at = (lambda u, d, v: (v, u, z - d)) if along == "y" else (lambda u, d, v: (u, v, z - d))
    a0, a1, b0, b1 = (y0, y1, x0, x1) if along == "y" else (x0, x1, y0, y1)
    n = round((b1 - b0) / wide)
    for i in range(n):
        u, lo, hi = a0 - g.uniform(0, long), b0 + (b1 - b0) * i / n, b0 + (b1 - b0) * (i + 1) / n
        while u < a1:
            p, q = max(u, a0), min(u + long, a1)
            u += long
            if q - p < .02:
                continue
            k = g.uniform(.72, 1.22)
            r.tint = tuple(min(1, c * k * j) for c, j in zip(tint, (1, g.uniform(.95, 1.05), g.uniform(.85, 1.1))))
            f = [(p, 0, lo + .002), (q - .003, 0, lo + .002), (q - .003, 0, hi - .002), (p, 0, hi - .002)]
            r.poly(f[::-1] if along == "y" else f, "paint")
    r.tint = (.03, .02, .012)
    f = [(a0, .004, b0), (a1, .004, b0), (a1, .004, b1), (a0, .004, b1)]
    r.poly(f[::-1] if along == "y" else f, "rubber")
    r.at, r.tint = front(), WHITE


def slabs(r, x0, y0, x1, y1, z, size=.9, tint=(.74, .71, .65), joint=.006, seed=5, vary=.05, mat="paint"):
    """Large polished tiles with thin dark joints."""
    g = np.random.default_rng(seed)
    r.at = lambda u, d, v: (u, v, z - d)
    n, m = max(1, round((x1 - x0) / size)), max(1, round((y1 - y0) / size))
    for i in range(n):
        for k in range(m):
            s = 1 + g.uniform(-vary, vary)
            r.tint = tuple(min(1, c * s) for c in tint)
            r.quad(x0 + (x1 - x0) * i / n + joint, y0 + (y1 - y0) * k / m + joint, x0 + (x1 - x0) * (i + 1) / n - joint, y0 + (y1 - y0) * (k + 1) / m - joint, 0, mat)
    r.tint = tuple(c * .35 for c in tint)
    r.quad(x0, y0, x1, y1, .004, "rubber")
    r.at, r.tint = front(), WHITE


def ceiling(r, x0, y0, x1, y1, z, mat="plaster", tint=IVORY):
    r.at = lambda u, d, v: (u, -v, z + d)
    r.tint = tint
    r.quad(x0, -y1, x1, -y0, 0, mat)
    r.at, r.tint = front(), WHITE


def save_town(inside, outside, loose, out, name):
    """inside: Room parts. outside: list of (LOD, Part). loose: moving parts with their own origin, (Part, (x, y, z))."""
    report = {}

    def ready(part, called, origin=(0, 0, 0)):
        o = part.finish()
        o.data.transform(__import__("mathutils").Matrix.Translation([-q for q in origin]))
        o.location = origin
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40))
        o.modifiers.new("faces", "TRIANGULATE")
        bpy.ops.object.convert(target="MESH")
        o.name = o.data.name = called
        report[called] = len(o.data.polygons)
        return o

    for p in inside:
        ready(p, "room_" + p.name)
    for level, p in outside:
        ready(p, f"{name}_LOD{level}")
    for p, origin in loose:
        ready(p, p.name, origin)
    print(json.dumps(report), "inside", sum(v for k, v in report.items() if k.startswith("room_")))
    json.dump({"about": f"{name} in Unity coordinates, metres, standing at 0,0,0 and looking to +Z. Boxes: centre, size, yaw in degrees around Y.",
               "rooms": rooms, "doorways": doorways, "boxes": blocks, "ramps": ramps, "places": places,
               "lamps": [{**l, "at": unity(*l["at"])} for l in lamps], "triangles": report}, open(f"{out}/{name}.json", "w"), indent=1)
    json.dump(lamps, open(f"{out}/lamps_blender.json", "w"))
    bpy.ops.wm.save_as_mainfile(filepath=f"{out}/{name}.blend")
