"""Three styles for the new mansion, as shape studies: palace, modern, chateau. Same place and size as the rooms inside.

Usage: python Tools/mansion_styles.py STYLE OUT.jpg [width] [samples]
Front faces -Y, door in the middle at x = 0, floor at 0.45 m. Needs: pip install bpy numpy
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from building import MATS, Part, add_curve, back, emblem, front, left, materials, right  # noqa: E402

STYLE, OUT = sys.argv[1], sys.argv[2]
WIDTH, SAMPLES = int((sys.argv + ["", ""])[3] or 1600), int((sys.argv + ["", "", ""])[4] or 32)
ART = os.path.join(os.path.dirname(HERE), "Art")
bpy.ops.wm.read_factory_settings(use_empty=True)
materials({
    "stone": ((.74, .62, .47), 0, .65, 0), "trim": ((.85, .76, .63), 0, .5, 0), "white": ((.86, .8, .7), 0, .45, 0), "marble": ((.012, .011, .013), 0, .1, 0),
    "gold": ((.95, .62, .2), 1, .22, 0), "glass": ((.05, .08, .11), .5, .04, 0), "wood": ((.16, .055, .02), 0, .35, 0), "black": ((.02, .02, .022), .2, .35, 0),
    "roof": ((.022, .022, .026), 0, .4, 0), "light": ((1, .75, .42), 0, .5, 5), "paving": ((.42, .36, .3), 0, .5, 0), "lawn": ((.09, .2, .035), 0, .9, 0),
    "hedge": ((.04, .11, .015), 0, .8, 0), "water": ((.02, .25, .32), 0, .04, 0),
}, {"stone": 3, "trim": 2, "marble": 6})
lion = np.load(os.path.join(HERE, "data", "lion.npz"))
F = .45                                                    # floor
b = Part("house")


def curve(kind, r, n=24):
    """Upper edge of an opening, from left to right, starting at height 0."""
    t = [math.pi * i / n for i in range(n + 1)]
    if kind == "round":
        return [(-r * math.cos(a), r * math.sin(a)) for a in t]
    if kind == "pointed":
        return [(-r * math.cos(a), r * (1.12 * math.sin(a) + .28 * (1 - abs(math.cos(a))) ** 2)) for a in t]
    if kind == "cusp":                                     # Indian arch: small round bites along a pointed arch
        out = []
        for a in t:
            k = 1 - .10 * abs(math.sin(4.5 * a))
            out.append((-r * math.cos(a) * k, r * (1.1 * math.sin(a) + .3 * (1 - abs(math.cos(a))) ** 3) * k))
        out[0] = (-r, 0)
        out[-1] = (r, 0)
        return out
    return [(-r, 0), (r, 0)]


def arch_wall(at, u0, z0, u1, z1, holes, mat="stone", deep=.5, fill="glass", rim="trim", gold=False, d=0):
    """Wall with arched openings. holes: (middle, half width, bottom, where the arch starts, kind)."""
    b.at = at
    last = u0
    for c, r, lo, spring, kind in sorted(holes):
        b.quad(last, z0, c - r, z1, d, mat)
        line = [(c + x, spring + y) for x, y in curve(kind, r)]
        if lo > z0:
            b.quad(c - r, z0, c + r, lo, d, mat)
        for (x, y), (p, q) in zip(line, line[1:]):
            if p - x > 1e-4:
                b.poly([(x, d, y), (p, d, q), (p, d, z1), (x, d, z1)], mat)
        ring = [(c - r, lo), *line, (c + r, lo)]
        for (x, y), (p, q) in zip(ring, ring[1:]):
            b.poly([(x, d, y), (x, d + deep, y), (p, d + deep, q), (p, d, q)], rim)
        g = lambda x, y, k: (c + (x - c) * k, lo + (y - lo) * (1 + (k - 1) * r / max(r, (max(line, key=lambda s: s[1])[1] - lo))))
        for k0, k1, out, m in ((1, 1.12, .07, rim), *(((1.12, 1.17, .1, "gold"),) if gold else ())):
            for (x, y), (p, q) in zip(ring, ring[1:]):
                i0, i1, o0, o1 = g(x, y, k0), g(p, q, k0), g(x, y, k1), g(p, q, k1)
                b.poly([(i0[0], d - out, i0[1]), (i1[0], d - out, i1[1]), (o1[0], d - out, o1[1]), (o0[0], d - out, o0[1])][::-1], m)
                b.poly([(o0[0], d - out, o0[1]), (o1[0], d - out, o1[1]), (o1[0], d, o1[1]), (o0[0], d, o0[1])], m)
        if fill:
            b.poly([(x, d + deep - .03, y) for x, y in [(c - r, lo), (c + r, lo), *line[::-1]]], fill)
            if fill == "glass":
                for x in ((0,) if r < 1.2 else (-r / 3, r / 3)):
                    b.box(c + x - .04, d + deep - .13, lo, c + x + .04, d + deep - .03, spring + r * .85, "gold" if gold else "black", 0, "k")
                b.box(c - r, d + deep - .13, spring - .05, c + r, d + deep - .03, spring + .05, "gold" if gold else "black", 0, "k")
        last = c + r
    b.quad(last, z0, u1, z1, d, mat)


def lion_head(x, y, z, s, flat=1.):
    """The big golden lion head."""
    v, f = lion["v8000"], lion["f8000"].tolist()
    b.at = front(x, y)
    for t in f:
        b.poly([(v[i][0] * s, v[i][1] * s * flat, v[i][2] * s + z) for i in t], "gold")


def dome(x, y, z, r, mat="gold", kind="onion", ribs=0, tip=True, sides=40):
    onion = [(.92, 0), (1.0, .12), (1.06, .34), (1.05, .56), (.95, .8), (.77, 1.02), (.54, 1.2), (.32, 1.34), (.16, 1.46), (.07, 1.58), (.03, 1.68)]
    half = [(math.cos(a), math.sin(a)) for a in np.linspace(0, math.pi / 2 - .06, 12)]
    p = onion if kind == "onion" else half
    b.at = front(x, y)
    b.lathe([(r * 1.1, z - .12 * r), (r * 1.14, z - .06 * r), (r * 1.1, z), (r * p[0][0], z)], sides, "trim")
    b.lathe([(r * a, z + r * h) for a, h in p], sides, mat)
    if ribs:
        for i in range(ribs):
            a = 2 * math.pi * i / ribs
            b.tube([(r * 1.012 * q * math.sin(a), -r * 1.012 * q * math.cos(a), z + r * h) for q, h in p], r * .018, "gold", 5)
    top = z + r * p[-1][1]
    if tip:
        b.lathe([(0, top - .05 * r), (.1 * r, top), (.04 * r, top + .08 * r), (.12 * r, top + .2 * r), (.12 * r, top + .27 * r), (.03 * r, top + .38 * r), (.06 * r, top + .46 * r), (.015 * r, top + .56 * r), (0, top + .85 * r)], 14, "gold")


def pillar(x, y, z0, z1, r, mat="trim", sides=20):
    b.at = front(x, y)
    h = z1 - z0
    b.box(-r * 1.4, -r * 1.4, z0, r * 1.4, r * 1.4, z0 + r * .8, "marble", .02, "b")
    b.lathe([(r * 1.3, z0 + r * .8), (r * 1.3, z0 + r * 1.1), (r * 1.02, z0 + r * 1.4)], sides, "gold")
    b.lathe([(r * 1.02, z0 + r * 1.4), (r, z0 + h * .4), (r * .86, z1 - r * 2)], sides, mat)
    b.lathe([(r * .86, z1 - r * 2), (r * 1.05, z1 - r * 1.9), (r * .95, z1 - r * 1.6), (r * 1.2, z1 - r * .9), (r * 1.5, z1 - r * .4)], sides, "gold")
    b.box(-r * 1.5, -r * 1.5, z1 - r * .4, r * 1.5, r * 1.5, z1, "trim", .02, "")


def rail(x0, y0, x1, y1, z, gap=.35, mat="trim", high=1.):
    p, q = np.array([x0, y0]), np.array([x1, y1])
    long = float(np.linalg.norm(q - p))
    w = (q - p) / long
    b.at = lambda u, d, h: (p[0] + w[0] * u - w[1] * d, p[1] + w[1] * u + w[0] * d, z + h)
    b.box(0, -.11, high - .12, long, .11, high, mat, .02)
    b.box(0, -.09, 0, long, .09, .12, mat, 0)
    n = max(1, int(long / gap))
    for i in range(n):
        u = long * (i + .5) / n
        if mat == "gold":
            b.box(u - .02, -.02, .12, u + .02, .02, high - .12, mat, 0, "tb")
        else:
            b.lathe([(.05, .12), (.09, .3), (.045, .55), (.08, high - .12)], 8, mat, u, 0, 0)
    for i in range(int(long / 3.2) + 1):
        u = long * i / max(1, int(long / 3.2))
        b.box(u - .16, -.16, 0, u + .16, .16, high + .12, mat, .02)


def body(x0, y0, x1, y1, z0, z1, mat="stone", skip=""):
    b.at = front()
    b.box(x0, y0, z0, x1, y1, z1, mat, .0, skip)


def ledge(x0, y0, x1, y1, z, out=.4, high=.6, mat="trim"):
    """Moulding around a block."""
    b.at = front()
    o, h = out, high
    b.mould([(0, z - h), (o * .3, z - h * .9), (o * .3, z - h * .6), (o * .7, z - h * .3), (o, z - h * .1), (o, z), (0, z)], [(x0, y1), (x0, y0), (x1, y0), (x1, y1)], mat)


def steps(half, y, n=3, deep=.45):
    b.at = front()
    for i in range(n):
        o = deep * (n - 1 - i)
        b.box(-half - o, y - o, F / n * i, half + o, y + 8, F / n * (i + 1), "trim", .03, "b")


def door(y, half, high, kind="round"):
    """Carved double door, standing a little open."""
    for s in (-1, 1):
        a = math.radians(38)
        b.at = lambda u, d, z, s=s: (s * (half - u * math.cos(a)) , y + u * math.sin(a) + d, z)
        def quad(u0, z0, u1, z1, d, mat):
            f = [(u0, d, z0), (u1, d, z0), (u1, d, z1), (u0, d, z1)]
            b.poly(f if s < 0 else f[::-1], mat)
        quad(0, F, half, F + high, 0, "wood")
        for z0, z1 in ((.25, high * .36), (high * .42, high - .3)):
            for k, mat in ((0, "gold"), (.07, "wood")):
                quad(.22 + k, F + z0 + k, half - .22 - k, F + z1 - k, -.03 - k * .3, mat)
        b.lathe([(.04, 0), (.05, .1), (.05, .9), (.04, 1.)], 8, "gold", half - .14, -.12, F + 1.)
    b.at = front()                                         # warm hall behind it, with the red carpet
    b.quad(-half - .5, F, half + .5, F + high + 2, y + 7, "trim")
    b.quad(-half * .8, F + 1, half * .8, F + high * .95, y + 6.9, "marble")
    emblem(b, half * 1.35, 0, y + 6.85, F + high * .55, .08)
    for x in (-half * 1.05, half * 1.05):
        b.lathe([(.12, 0), (.2, .5), (.1, .7)], 10, "light", x, y + 5, F + 2.4)


def text(size, z, y):
    c = bpy.data.curves.new("sign", "FONT")
    c.body, c.size, c.align_x, c.extrude, c.bevel_depth, c.space_character = "SHERU BHAI", size, "CENTER", .06, .015, 1.1
    f = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
    if os.path.exists(f):
        c.font = bpy.data.fonts.load(f)
    b.at = front(0, y)
    add_curve(b, c, 0, -.08, z)


def pavilion(x, y, z, s, sides=6, mat="gold"):
    """Small open pavilion with a dome, as on Indian palaces."""
    b.at = front(x, y)
    b.lathe([(1.25 * s, z), (1.32 * s, z + .1 * s), (1.32 * s, z + .25 * s), (1.15 * s, z + .3 * s), (0, z + .3 * s)], sides, "trim")
    for i in range(sides):
        a = 2 * math.pi * (i + .0) / sides
        b.lathe([(.1 * s, z + .3 * s), (.07 * s, z + .5 * s), (.07 * s, z + 1.5 * s), (.13 * s, z + 1.75 * s)], 8, "trim", 1.02 * s * math.sin(a), -1.02 * s * math.cos(a))
    b.lathe([(1.0 * s, z + 1.7 * s), (1.12 * s, z + 1.7 * s), (1.12 * s, z + 1.95 * s), (1.55 * s, z + 1.9 * s), (1.55 * s, z + 1.97 * s), (1.0 * s, z + 2.15 * s)], sides, "trim")
    dome(x, y, z + 2.15 * s, .92 * s, mat, "onion", 0, True, 24)


# ------------------------------------------------------------------------------------------------ the three styles
def palace():
    X, H = 26, 10.6
    body(-X, .0, X, 16, 0, H, "stone", "bf")
    n, step = 5, 3.75
    for s in (-1, 1):                                      # arcade below, balcony and arched windows above
        c = [s * (9.3 + step * i) for i in range(4)]
        lo, hi = sorted((s * 7, s * 22.6))
        arch_wall(front(0, -3.4), lo, 0, hi, 5.6, [(q, 1.45, F, 2.9, "cusp") for q in c], "stone", .45, None, "trim", True)
        b.at = front()
        b.poly([(lo, 0, 5.55), (hi, 0, 5.55), (hi, -3.4, 5.55), (lo, -3.4, 5.55)], "trim"), b.poly([(lo, -3.4, 5.6), (hi, -3.4, 5.6), (hi, 0, 5.6), (lo, 0, 5.6)], "trim")
        b.box(lo, -3.3, 0, hi, 0, F, "trim", 0, "b")
        arch_wall(front(0, 0), lo, 0, hi, 5.6, [(q, 1., F, 2.6, "pointed") for q in c], "trim", .3, "glass", "trim")
        arch_wall(front(0, 0), lo, 5.6, hi, H, [(q, 1.05, 6.0, 7.9, "cusp") for q in c], "stone", .4, "glass", "trim", True)
        b.at = front()
        b.mould([(0, 5.2), (.2, 5.3), (.5, 5.5), (.5, 5.65), (0, 5.75)], [(lo, -3.4), (hi, -3.4)], "trim")
        b.mould([(.0, 5.02), (.06, 5.04), (.06, 5.14), (0, 5.16)], [(lo, -3.4), (hi, -3.4)], "gold")
        rail(lo, -3.2, hi, -3.2, 5.72, .36)
        for q in c[:-1]:
            m = q + s * step / 2
            b.at = front(m, -3.4)
            b.lathe([(.2, F), (.22, F + .3), (.14, F + .5), (.13, 2.5), (.2, 2.8), (.26, 2.95)], 14, "trim", 0, -.12), b.lathe([(.21, 2.62), (.24, 2.7), (.21, 2.78)], 14, "gold", 0, -.12)
            b.at = front(m, 0)
            b.box(-.12, -.1, 5.7, .12, 0, H - .6, "trim", .02, "k")
        for q in c:                                        # stone canopy above each window
            b.at = front(q, 0)
            b.mould([(0, 9.75), (.7, 9.5), (.72, 9.56), (0, 9.95)], [(-1.4, 0), (1.4, 0)], "trim")
        x = s * 25                                         # eight-sided corner towers
        b.at = front(x, .4)
        b.lathe([(3.5, 0), (3.5, .7), (3.2, .9), (3.2, 5.3), (3.45, 5.45), (3.45, 5.75), (3.2, 5.9), (3.2, 12.2)], 8, "stone", 0, 0, 0, math.pi / 8)
        b.lathe([(3.22, 11.2), (3.35, 11.4), (3.7, 11.9), (3.7, 12.2), (0, 12.2)], 8, "trim", 0, 0, 0, math.pi / 8)
        b.lathe([(3.24, 10.9), (3.3, 10.95), (3.24, 11.05)], 8, "gold", 0, 0, 0, math.pi / 8)
        for k in (0, -s):
            a = k * math.pi / 4
            for z, h in ((F + .6, 2.6), (6.5, 2.6)):
                f = lambda u, d, q, a=a, x=x: (x + u * math.cos(a) + (2.96 - d) * math.sin(a), .4 + u * math.sin(a) - (2.96 - d) * math.cos(a), q)
                b.at = f
                line = [(-.75, z), *((p, z + h * .62 + q) for p, q in curve("cusp", .75)), (.75, z)]
                b.poly([(p, -.03, q) for p, q in line][::-1], "glass")
                for (p, q), (u, v) in zip(line, line[1:]):
                    b.tube([(p, -.05, q), (u, -.05, v)], .05, "gold", 4)
        rr = 2.75
        for i in range(8):
            a = 2 * math.pi * (i + .5) / 8
            b.at = front(x, .4)
            b.lathe([(.24, 12.2), (.17, 12.5), (.16, 14.2), (.28, 14.6)], 10, "trim", rr * math.sin(a), -rr * math.cos(a))
        b.lathe([(2.6, 14.5), (3.0, 14.5), (3.0, 14.9), (3.9, 14.8), (3.9, 14.95), (2.8, 15.3)], 24, "trim")
        dome(x, .4, 15.35, 2.6, "gold", "onion", 16)
        for q in (9.6, 18.4):
            pavilion(s * q, 1.8, H + .3, 1.15)
        dome(s * 14, 7, H + 1.4, 3.1, "white", "onion", 12)
        b.at = front(s * 14, 7)
        b.lathe([(3.5, H), (3.5, H + 1.1), (3.7, H + 1.2)], 24, "stone")
    ledge(-X, 0, X, 16, H + .3, .55, .8)
    for i in range(70):                                    # lotus-petal crest along the roof
        x = -22 + 44 * i / 69
        if abs(x) > 7.6:
            b.at = front(x, -.2)
            b.poly([(-.26, 0, H + .3), (.26, 0, H + .3), (.24, 0, H + .75), (0, 0, H + 1.1), (-.24, 0, H + .75)], "trim")
    # the great gate: black marble with the lion above a tall arch
    G, Y, W = 19.2, -5.4, 7
    arch_wall(front(0, Y), -4.6, 0, 4.6, 9.4, [(0, 3.1, F, 4.6, "cusp")], "marble", 2.4, None, "trim", True)
    b.at = front(0, Y)
    b.quad(-4.6, 9.4, 4.6, G - 1.2, 0, "marble")
    for s in (-1, 1):
        lo, hi = sorted((s * 4.6, s * W))
        arch_wall(front(0, Y - .25), lo, 0, hi, G - 1.2, [(s * 5.8, .62, z, z + 1.7, "cusp") for z in (1.6,)], "trim", .3, "marble", "gold")
        b.at = front(0, Y - .25)
        for z in (5.9, 10.1, 14.):
            b.panel(s * 5.8 - .8, z, s * 5.8 + .8, z + 3.3, "gold", .09, .05)
            emblem(b, 1.0, s * 5.8, -.02, z + 1.65, .05)
        b.at = right(s * W) if s > 0 else left(s * W)
        b.quad(*((Y - .25, 0, 6, G - 1.2) if s > 0 else (-6, 0, -Y + .25, G - 1.2)), 0, "stone")
        b.at = front(s * 4.6, Y)
        b.box(-.09, -.32, 0, .09, 0, G - 1.2, "gold", .02, "k")
        b.at = front(s * W, Y - .1)                        # slim minarets
        b.lathe([(.62, 0), (.62, .6), (.46, .8), (.42, G - .6), (.7, G), (.7, G + .25), (0, G + .25)], 12, "trim")
        for z in (5, 9.8, 14.6):
            b.lathe([(.44, z), (.56, z + .12), (.56, z + .22), (.44, z + .34)], 12, "gold")
        pavilion(s * W, Y - .1, G + .2, .72)
    b.at = front(0, Y)
    b.panel(-4.35, 9.2, 4.35, G - 1.5, "gold", .16, .1)
    lion_head(0, Y - .05, 14.3, 5.9, .75)
    text(1.05, 9.75, Y)
    ledge(-W, Y - .25, W, 6, G - .4, .5, .9), ledge(-W, Y - .25, W, 6, G - 1.15, .12, .14, "gold")
    b.at = front()
    b.poly([(-W, Y, G - .4), (W, Y, G - .4), (W, 6, G - .4), (-W, 6, G - .4)], "trim")
    for i in range(19):
        x = -6.3 + 12.6 * i / 18
        b.at = front(x, Y - .3)
        b.poly([(-.3, 0, G - .4), (.3, 0, G - .4), (.28, 0, G + .15), (0, 0, G + .55), (-.28, 0, G + .15)], "gold" if i % 2 else "trim")
    door(Y + 2.4, 2.5, 5.6)
    b.at = front(0, 8)                                     # great golden dome
    b.lathe([(7.2, H), (7.2, 19.4), (7.5, 19.6), (7.9, 20.1), (7.9, 20.4), (6.9, 20.7)], 32, "trim")
    for i in range(16):
        a = 2 * math.pi * i / 16
        f = lambda u, d, q, a=a: (u * math.cos(a) + (7.22 - d) * math.sin(a), 8 + u * math.sin(a) - (7.22 - d) * math.cos(a), q)
        b.at = f
        b.poly([(p, 0, q) for p, q in [(-.7, 15.6), *((p, 17.4 + q) for p, q in curve("cusp", .7)), (.7, 15.6)]][::-1], "glass")
    dome(0, 8, 20.8, 6.9, "gold", "onion", 24, True, 48)
    steps(8.4, -9.2, 3)


def modern():
    b.at = front()
    b.box(-28, -5, 0, 26, 16, F, "trim", .03, "b")
    # ground floor: glass behind marble fins
    for x0, x1, y in ((-25, -4.6, 0), (4.6, 23, 0)):
        b.at = front(0, y)
        b.quad(x0, F, x1, 4.9, 0, "glass")
        n = round((x1 - x0) / 2.1)
        for i in range(n + 1):
            x = x0 + (x1 - x0) * i / n
            b.box(x - .035, -.12, F, x + .035, 0, 4.9, "black", 0, "k")
        b.box(x0, -.1, 3.5, x1, 0, 3.57, "black", 0, "k")
        for i in range(7 if x0 < 0 else 6):                # warm rooms behind the glass
            x = x0 + 1.6 + i * 2.9
            b.box(x, -.02, 4.35, x + 1.5, -.01, 4.42, "light", 0)
    body(-25, 0, 23, 16, F, 4.9, "stone", "f")

    def slab(x0, y0, x1, y1, z, thick=.75):
        """Floating roof slab with a gold line and hidden light below."""
        b.at = front()
        b.box(x0, y0, z, x1, y1, z + thick, "white", .04)
        b.box(x0 - .02, y0 - .02, z + thick * .42, x1 + .02, y1, z + thick * .42 + .1, "gold", 0, "k")
        b.box(x0 + .35, y0 + .35, z - .03, x1 - .35, y0 + .47, z, "light", 0, "t")

    slab(-29.5, -7, -4.6, 16, 4.9), slab(4.6, -4.5, 25, 16, 4.9)
    # upper floor: two boxes pushed forward by different lengths
    for x0, x1, y0, z0, z1 in ((-27, -8.2, -4.6, 5.65, 9.7), (8.6, 24.4, -2.4, 5.65, 9.9)):
        body(x0, y0, x1, 16, z0, z1, "stone", "f")
        b.at = front(0, y0)
        w = .55
        b.quad(x0 + w, z0 + .1, x1 - w, z1 - .1, 1.1, "glass")
        for u0, v0, u1, v1 in ((x0, z0, x0 + w, z1), (x1 - w, z0, x1, z1)):
            b.box(u0, 0, v0, u1, 1.2, v1, "white", .03, "k")
        n = round((x1 - x0 - 2 * w) / 2.4)
        for i in range(1, n):
            x = x0 + w + (x1 - x0 - 2 * w) * i / n
            b.box(x - .035, 1., z0, x + .035, 1.1, z1, "black", 0, "k")
        rail(x0 + w, y0 + .12, x1 - w, y0 + .12, z0, .13, "gold", 1.05)
    b.at = front(0, -4.6)                                  # golden upright slats
    for i in range(16):
        b.box(-15.2 + i * .42, -.12, 5.65, -15.04 + i * .42, .12, 9.7, "gold", .015, "tb")
    b.at = front(0, -2.4)
    for i in range(12):
        b.box(19.6 + i * .42, -.12, 5.65, 19.76 + i * .42, .12, 9.9, "gold", .015, "tb")
    slab(-29, -6.6, -7., 16, 9.7, .7), slab(7.4, -4.6, 26.4, 16, 9.9, .7)
    # roof terrace house and pergola
    body(10.5, 3, 21, 14, 10.6, 13.6, "stone", "f")
    b.at = front(0, 3)
    b.quad(10.5, 10.7, 21, 13.6, 0, "glass")
    slab(9.4, 1.2, 22.4, 15, 13.6, .55)
    b.at = front()
    for i in range(16):
        b.box(-25 + i * .85, -3, 13., -24.8 + i * .85, 5, 13.25, "gold", .015)
    for x, y in ((-24.6, -2.6), (-24.6, 4.6), (-12.4, -2.6), (-12.4, 4.6)):
        b.box(x - .12, y - .12, 10.4, x + .12, y + .12, 13., "white", .02)
    rail(-28.6, -6.2, -8, -6.2, 10.4, .13, "gold", 1.05)
    # black marble tower with the lion and a tall glass entrance hall beside and below it
    Y, W, T = -6.4, 5.2, 18.6
    body(-W, Y, W, 9, 6.6, T, "marble")
    b.at = front(0, Y)
    b.panel(-W + .35, 7., W - .35, T - .4, "gold", .1, .06)
    b.box(-W - .02, -.03, 6.42, W + .02, 15, 6.6, "gold", .02, "k")
    b.box(-W - .05, -.05, T, W + .05, 15.4, T + .18, "gold", .02)
    lion_head(0, Y - .05, 13.5, 6.4, .75)
    text(1.35, 7.75, Y)
    for s in (-1, 1):
        x0, x1 = sorted((s * W, s * (W - 1.1)))
        b.at = front(0, Y)
        b.box(x0, 0, F, x1, 9, 6.42, "marble", .03, "bt")
        b.box(s * (W - 1.1) - .05, -.04, F, s * (W - 1.1) + .05, .1, 6.42, "gold", 0, "k")
        x0, x1 = sorted((s * 7.7, s * W))
        b.at = front(0, -.5)
        b.quad(x0, F, x1, 13.2, 0, "glass")
        for z in (5.2, 9.2):
            b.box(x0, -.1, z, x1, 0, z + .1, "black", 0, "k")
        body(x0, -1.2, x1, 9, 13.2, 13.7, "white")
        x0, x1 = sorted((s * 2.1, s * (W - 1.1)))
        b.at = front(0, Y + 1.8)
        b.quad(x0, F, x1, 6.42, 0, "glass")
        b.box(s * 2.1 - .07, -.1, F, s * 2.1 + .07, .1, 6.42, "gold", 0, "k")
    b.at = front(0, Y + 1.8)
    b.box(-2.1, -.1, 5., 2.1, .1, 5.12, "gold", 0)
    b.quad(-2.1, 5.1, 2.1, 6.42, 0, "glass")
    door(Y + 1.9, 2.05, 4.5)
    b.at = front()
    b.quad(-W, 6.4, W, 6.42, 0, "marble")
    steps(9, -10.5, 3, .6)
    for s in (-1, 1):                                      # long pools with small fountains
        x0, x1 = sorted((s * 11, s * 24))
        b.at = front()
        b.box(x0, -13.5, 0, x1, -9, .4, "marble", .03, "b")
        b.poly([(x0 + .3, -13.2, .42), (x1 - .3, -13.2, .42), (x1 - .3, -9.3, .42), (x0 + .3, -9.3, .42)], "water")


def chateau():
    X, H = 21.5, 10.6
    body(-X, 0, X, 16, 0, H, "stone", "bf")
    for s in (-1, 1):
        c = [s * (8.7 + 3.3 * i) for i in range(4)]
        lo, hi = sorted((s * 6.5, s * X))
        arch_wall(front(), lo, 0, hi, 5.5, [(q, .95, F + .25, 3.3, "round") for q in c], "stone", .4, "glass", "trim", True)
        arch_wall(front(), lo, 5.5, hi, H, [(q, .85, 6.1, 9.2, "flat") for q in c], "stone", .4, "glass", "trim", True)
        for q in c:                                        # balconies and dormer windows
            b.at = front()
            b.box(q - 1.3, -.75, 5.75, q + 1.3, 0, 5.95, "trim", .03, "k")
            rail(q - 1.2, -.65, q + 1.2, -.65, 5.95, .13, "gold", .85)
            b.at = front(q, .9)
            b.box(-.85, -.3, H + .5, .85, 2, H + 2.4, "trim", .02, "bk")
            b.quad(-.5, H + .75, .5, H + 2.15, -.32, "glass")
            b.poly([(-1.05, -.4, H + 2.4), (1.05, -.4, H + 2.4), (0, -.4, H + 3.35)], "trim")
            b.poly([(0, -.4, H + 3.35), (1.05, -.4, H + 2.4), (1.05, 2.6, H + 2.4), (0, 2.6, H + 3.35)], "roof"), b.poly([(-1.05, -.4, H + 2.4), (0, -.4, H + 3.35), (0, 2.6, H + 3.35), (-1.05, 2.6, H + 2.4)], "roof")
            b.lathe([(.1, H + 3.3), (.14, H + 3.45), (0, H + 3.9)], 8, "gold", 0, -.3)
        for i in range(5):
            q = s * (7.05 + 3.3 * i)
            b.at = front(q, 0)
            b.box(-.28, -.22, .5, .28, 0, H - .7, "trim", .03, "k"), b.box(-.36, -.3, H - 1.3, .36, 0, H - .7, "gold", .03, "k"), b.box(-.38, -.32, 0, .38, 0, .6, "marble", .03, "k")
        # steep black roof with golden ridge
        b.at = front()
        a, e = sorted((s * 5.5, s * (X + .3)))
        t0, t1 = sorted((s * 5.5, s * (X - 2.2)))
        R = H + 5.2
        b.poly([(a, -.35, H + .3), (e, -.35, H + .3), (t1, 3.0, R), (t0, 3.0, R)], "roof")
        b.poly([(e, 16.3, H + .3), (a, 16.3, H + .3), (t0, 12.5, R), (t1, 12.5, R)], "roof")
        side = [(s * (X + .3), -.35, H + .3), (s * (X + .3), 16.3, H + .3), (s * (X - 2.2), 12.5, R), (s * (X - 2.2), 3.0, R)]
        b.poly(side if s > 0 else side[::-1], "roof"), b.poly([(t0, 3, R), (t1, 3, R), (t1, 12.5, R), (t0, 12.5, R)], "roof")
        b.box(t0, 2.85, R - .05, t1, 3.1, R + .22, "gold", .03)
        for i in range(24):
            x = t0 + (t1 - t0) * (i + .5) / 24
            b.lathe([(.05, R + .2), (.09, R + .4), (0, R + .75)], 6, "gold", x, 3)
        for q in (12., 18.):
            b.box(s * q - .6, 7, R - .5, s * q + .6, 8.4, R + 2.3, "stone", .03), b.box(s * q - .75, 6.85, R + 2.1, s * q + .75, 8.55, R + 2.4, "trim", .03)
        # round corner tower
        x, r = s * 23.3, 3.4
        b.at = front(x, 1.6)
        b.lathe([(r + .3, 0), (r + .3, .6), (r, .9), (r, 5.3), (r + .22, 5.45), (r + .22, 5.75), (r, 5.9), (r, 12.4), (r + .15, 12.6), (r + .55, 13.2), (r + .55, 13.6)], 40, "stone")
        b.lathe([(r + .02, 12.2), (r + .1, 12.25), (r + .1, 12.4), (r + .02, 12.45)], 40, "gold")
        b.lathe([(r + .75, 13.5), (r * .72, 16.8), (r * .42, 19.6), (.12, 23.4)], 40, "roof"), b.lathe([(r + .8, 13.4), (r + .86, 13.5), (r + .74, 13.65)], 40, "gold")
        b.lathe([(.1, 23.2), (.26, 23.5), (.1, 23.75), (.2, 24), (.05, 24.3), (0, 25.6)], 12, "gold")
        for k in (-1, 0, 1):
            a = k * .85
            f = lambda u, d, q, a=a, x=x: (x + (r - d) * math.sin(a + u / r), 1.6 - (r - d) * math.cos(a + u / r), q)
            b.at = f
            for z, h, kind in ((1.1, 2.4, "round"), (6.4, 2.6, "round"), (10.3, 1., "round")):
                line = [(-.6, z), *((p, z + h - .3 + q) for p, q in curve(kind, .6, 10)), (.6, z)]
                b.poly([(p, -.04, q) for p, q in line][::-1], "glass")
                for (p, q), (u, v) in zip(line, line[1:]):
                    b.tube([(p, -.06, q), (u, -.06, v)], .055, "gold", 4)
    ledge(-X, 0, X, 16, H + .35, .55, .9)
    b.at = front()
    b.mould([(0, 5.2), (.12, 5.3), (.12, 5.45), (.25, 5.55), (.25, 5.7), (0, 5.8)], [(-X, 0), (X, 0)], "trim")
    # middle house: high gable in black marble with the lion, over a round-arched gate with double columns
    W, Y, G = 6.5, -3.6, 15.4
    arch_wall(front(0, Y), -W, 0, W, 8.3, [(0, 2.6, F, 4.2, "round")], "stone", 1.6, None, "trim", True)
    b.at = right(W)
    b.quad(Y, 0, 6, G, 0, "stone")
    b.at = left(-W)
    b.quad(-6, 0, -Y, G, 0, "stone")
    b.at = front(0, Y)
    b.quad(-W, 8.3, W, G, 0, "marble")
    b.box(-W, -.12, 8.1, W, 0, 8.4, "gold", .03, "k")
    peak = G + 6.4
    b.poly([(-W, 0, G), (W, 0, G), (0, 0, peak)], "marble")
    for s in (-1, 1):
        b.at = front(0, Y)
        f = [(s * (W + .5), -.7, G - .35), (0, -.7, peak + .15), (0, 11, peak + .15), (s * (W + .5), 11, G - .35)]
        b.poly(f if s < 0 else f[::-1], "roof")
        f = [(s * (W + .5), -.72, G - .65), (0, -.72, peak - .2), (0, -.72, peak + .2), (s * (W + .5), -.72, G - .3)]
        b.poly(f if s < 0 else f[::-1], "gold")
        f = [(s * (W + .5), -.7, G - .65), (0, -.7, peak - .2), (0, 0, peak - .2), (s * (W + .5), 0, G - .65)]
        b.poly(f if s > 0 else f[::-1], "trim")
        for x in (3.75, 5.5):
            pillar(s * x, Y - 1.5, F, 7.5, .42)
        b.at = front(s * W, Y)
        b.box(-.35, -.3, 0, .35, .4, G, "trim", .04, "b")
        b.lathe([(.5, G), (.55, G + .2), (.2, G + .4), (.3, G + .8), (.12, G + 1.2), (0, G + 2.4)], 12, "gold")
    b.at = front()
    b.box(-W - .3, Y - 2.2, 7.5, W + .3, Y, 8.1, "trim", .05, "k"), b.box(-W - .34, Y - 2.24, 7.72, W + .34, Y, 7.82, "gold", 0, "k")
    rail(-W, Y - 2., W, Y - 2., 8.1, .13, "gold", 1.0)
    b.at = front(0, Y)
    lion_head(0, Y - .05, 15., 6.6, .75)
    text(1.3, 9.95, Y)
    b.at = front(0, Y - .4)
    b.lathe([(.1, peak), (.3, peak + .4), (.1, peak + .7), (0, peak + 2.2)], 12, "gold")
    door(Y + 1.6, 2.3, 5.2)
    steps(7.6, -7.6, 3)


{"palace": palace, "modern": modern, "chateau": chateau}[STYLE]()
house = b.finish()
bpy.context.view_layer.objects.active = house
house.select_set(True)
bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40))
print(STYLE, "triangles", sum(len(p.vertices) - 2 for p in house.data.polygons))

# ------------------------------------------------------------------------------------------------ garden, the same for all three
g = Part("garden")
g.at = front()
flat = lambda pts, z, mat: g.poly([(x, y, z) for x, y in pts], mat)
flat([(-200, -200), (200, -200), (200, 200), (-200, 200)], -.03, "lawn")
flat([(-9, -70), (9, -70), (9, -9), (-9, -9)], 0, "paving"), flat([(-28, -19), (-9, -19), (-9, -9), (-28, -9)] if STYLE != "modern" else [(-28, -21), (-9, -21), (-9, -14), (-28, -14)], .0, "paving"), flat([(9, -19), (28, -19), (28, -9), (9, -9)] if STYLE != "modern" else [(9, -21), (28, -21), (28, -14), (9, -14)], .0, "paving")
ring = [(15 * math.cos(2 * math.pi * i / 64), -29 + 11 * math.sin(2 * math.pi * i / 64)) for i in range(64)]
flat(ring, .01, "paving")
rng = np.random.default_rng(3)
for s in (-1, 1):
    lo, hi = sorted((s * 9.3, s * 10.4))
    for y0, y1 in ((-60, -41),):
        g.puff(lo, y0, -.2, hi, y1, .9, "hedge", .15, .03)
    for x0, x1 in ((16, 34),):
        lo2, hi2 = sorted((s * x0, s * x1))
        g.puff(lo2, -20.8, -.2, hi2, -19.8, .85, "hedge", .15, .03)
g.finish()


def bring(path, spots, size=1.):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    tops = [o for o in new if o.parent is None]
    for k, (x, y, turn, s) in enumerate(spots):
        holder = bpy.data.objects.new("spot", None)
        bpy.context.scene.collection.objects.link(holder)
        group = tops
        if k:
            copies = {o: o.copy() for o in new}
            for o, c in copies.items():
                bpy.context.scene.collection.objects.link(c)
                if o.parent in copies:
                    c.parent = copies[o.parent]
                    c.matrix_parent_inverse = o.matrix_parent_inverse
            group = [copies[o] for o in tops]
            for c in group:
                c.parent = None
        for o in group:
            o.parent = holder
        holder.location, holder.rotation_euler, holder.scale = (x, y, 0), (0, 0, math.radians(turn)), (s * size,) * 3


palms = [(s * x, y, a, k) for s in (-1, 1) for x, y, a, k in ((13.5, -47, 20, 1.1), (30, -24, 80, 1.25), (31.5, -9, 200, 1.2), (24, -34, 140, 1.1), (36, 5, 10, 1.3))]
bring(os.path.join(ART, "Models", "palm.glb"), palms)
bring(os.path.join(ART, "Models", "fountain.glb"), [(0, -29, 0, 1.25)])
bring(os.path.join(ART, "Models", "car_gold_sport.glb"), [(-13.5, -16.8, 60, 1), (17.5, -16.8, -60, 1)])
glow = MATS["glass"].node_tree.nodes["Principled BSDF"]     # warm rooms behind the glass
glow.inputs["Emission Color"].default_value, glow.inputs["Emission Strength"].default_value = (1, .62, .28, 1), .1
pictures = {"stone": "tex_stone", "trim": "tex_trim", "white": None, "marble": "tex_marble", "wood": "tex_wood"}
for name, file in pictures.items():
    if not file:
        continue
    t = MATS[name].node_tree
    n = t.nodes.new("ShaderNodeTexImage")
    n.image = bpy.data.images.load(os.path.join(ART, "Textures", file + "_basecolor.png"))
    t.links.new(n.outputs[0], t.nodes["Principled BSDF"].inputs["Base Color"])
    k = t.nodes.new("ShaderNodeTexImage")
    k.image = bpy.data.images.load(os.path.join(ART, "Textures", file + "_normal.png"))
    k.image.colorspace_settings.name = "Non-Color"
    q = t.nodes.new("ShaderNodeNormalMap")
    q.inputs["Strength"].default_value = .6 if name != "marble" else 0
    t.links.new(k.outputs[0], q.inputs["Color"]), t.links.new(q.outputs[0], t.nodes["Principled BSDF"].inputs["Normal"])
for name in ("lawn", "hedge", "paving"):                   # a little variety
    t = MATS[name].node_tree
    p = t.nodes["Principled BSDF"]
    c = p.inputs["Base Color"].default_value[:]
    if name == "paving":
        n = t.nodes.new("ShaderNodeTexBrick")
        n.offset, n.inputs["Scale"].default_value = .5, 1
        n.inputs["Brick Width"].default_value, n.inputs["Row Height"].default_value, n.inputs["Mortar Size"].default_value = 1.6, 1.6, .015
        n.inputs["Color1"].default_value, n.inputs["Color2"].default_value, n.inputs["Mortar"].default_value = (.44, .38, .31, 1), (.36, .31, .26, 1), (.2, .17, .14, 1)
        o = n.outputs[0]
    else:
        n = t.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = 6 if name == "lawn" else 14
        r = t.nodes.new("ShaderNodeMix")
        r.data_type = "RGBA"
        r.inputs[6].default_value, r.inputs[7].default_value = tuple(v * .55 for v in c[:3]) + (1,), tuple(v * 1.5 for v in c[:3]) + (1,)
        t.links.new(n.outputs[0], r.inputs[0])
        o = r.outputs[2]
    u = t.nodes.new("ShaderNodeTexCoord")
    t.links.new(u.outputs["Object"], n.inputs["Vector"])
    t.links.new(o, p.inputs["Base Color"])

sc = bpy.context.scene
w = bpy.data.worlds.new("sky")
sc.world = w
w.use_nodes = True
t = w.node_tree
sky = t.nodes.new("ShaderNodeTexGradient")
co, sep, ramp = t.nodes.new("ShaderNodeTexCoord"), t.nodes.new("ShaderNodeSeparateXYZ"), t.nodes.new("ShaderNodeValToRGB")
e = ramp.color_ramp.elements
e[0].position, e[0].color, e[1].position, e[1].color = 0, (.5, .74, 1, 1), .5, (.05, .22, .72, 1)
cloud, mix, cr = t.nodes.new("ShaderNodeTexNoise"), t.nodes.new("ShaderNodeMix"), t.nodes.new("ShaderNodeValToRGB")
cloud.inputs["Scale"].default_value, cloud.inputs["Detail"].default_value = 2.2, 9
stretch = t.nodes.new("ShaderNodeMapping")
stretch.inputs["Scale"].default_value = (1, 1, 3.4)
cr.color_ramp.elements[0].position, cr.color_ramp.elements[1].position = .53, .72
mix.data_type = "RGBA"
mix.inputs[7].default_value = (1, 1, 1, 1)
t.links.new(co.outputs["Generated"], sep.inputs[0]), t.links.new(sep.outputs[2], ramp.inputs[0]), t.links.new(co.outputs["Generated"], stretch.inputs[0]), t.links.new(stretch.outputs[0], cloud.inputs["Vector"])
t.links.new(cloud.outputs[0], cr.inputs[0]), t.links.new(cr.outputs[0], mix.inputs[0]), t.links.new(ramp.outputs[0], mix.inputs[6]), t.links.new(mix.outputs[2], t.nodes["Background"].inputs[0])
t.nodes["Background"].inputs[1].default_value = 1.15
d = bpy.data.lights.new("sun", "SUN")
d.energy, d.angle, d.color = 5.5, .012, (1, .91, .76)
sun = bpy.data.objects.new("sun", d)
sun.rotation_euler = Vector((.5, .75, -.62)).to_track_quat("-Z", "Y").to_euler()
sc.collection.objects.link(sun)
cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
sc.collection.objects.link(cam)
sc.camera = cam
cam.location, cam.data.lens = (5.5, -52, 2.9), 27
cam.rotation_euler = (Vector((0, 0, 11.2)) - cam.location).to_track_quat("-Z", "Y").to_euler()
c = sc.cycles
sc.render.engine, c.samples, c.use_denoising, c.max_bounces, c.sample_clamp_indirect = "CYCLES", SAMPLES, True, 4, 4
sc.render.threads_mode, sc.render.threads = "FIXED", int(os.environ.get("THREADS", 4))
sc.render.resolution_x, sc.render.resolution_y = WIDTH, WIDTH * 9 // 16
sc.view_settings.view_transform, sc.view_settings.look = "AgX", "AgX - Punchy"
sc.view_settings.exposure = .4
sc.render.image_settings.file_format, sc.render.image_settings.quality, sc.render.filepath = "JPEG", 92, os.path.abspath(OUT)
bpy.ops.render.render(write_still=True)
