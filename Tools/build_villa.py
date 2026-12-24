"""Builds the outside of Sheru Bhai's mansion: the modern luxury villa, in three distances.

Usage: python Tools/build_villa.py LOD OUT_DIR [INSIDE_DIR WING_DIR]
LOD is 0 (close), 1 (medium) or 2 (far). Metres, front faces -Y, Z up, front door in the middle at x = 0, floor at 0.45 m.
The windows and glass doors come from mansion_inside.json and mansion_wing.json, so build the rooms first (with --wing).
Writes mansion_lodN.blend and .glb, and with LOD 0 also mansion.json: collision boxes, doors and places for cars, in Unity coordinates.
Doors are their own objects with the hinge at the origin. Needs: pip install bpy numpy
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import building  # noqa: E402
import mansion_room as mr  # noqa: E402
from building import MATS, Part, add_curve, back, front, left, materials, right  # noqa: E402

LOD, OUT = int(sys.argv[1]), os.path.abspath(sys.argv[2])
KITS = os.path.join(os.path.dirname(mr.HERE), "Art", "Kits")
DIRS = sys.argv[3:5] if len(sys.argv) > 4 else [os.path.join(KITS, "mansion_inside"), os.path.join(KITS, "mansion_wing")]
building.LOD = LOD
os.makedirs(OUT, exist_ok=True)
materials({"stone": ((.74, .62, .47), 0, .65, 0), "glass": ((.05, .08, .11), .5, .04, 0), "hedge": ((.04, .11, .015), 0, .8, 0), "water": ((.02, .25, .32), 0, .04, 0)}, {"stone": 3, "hedge": 1, "water": 2})
WINDOWS = [w for d, f in zip(DIRS, ("mansion_inside", "mansion_wing")) for w in json.load(open(os.path.join(d, f + ".json")))["windows"]]
G, C1, U, C2 = mr.G, mr.C1, mr.U, mr.C2                    # ground floor, its ceiling, upper floor, its ceiling
S0, S1, R0, R1 = 4.72, U, 9.55, 10.2                       # floor slab and roof slab
W, TY, T0, T1 = 6.1, -6.4, 6.42, 18.6                      # black tower: half width, front, bottom, top
EDGE = 9.7                                                 # where the wings begin


class House(mr.Room):
    """The room tools (rails, plants, statues) for the outside."""

    def __init__(self, name):
        Part.__init__(self, name)


b = House("house")
made, hinges, doors = [b], {}, []


def solid(x0, y0, z0, x1, y1, z1):
    if LOD == 0:
        mr.block(mr.house, x0, y0, z0, x1, y1, z1)


def look(side, inner):
    """The windows in one inside wall, as (from, to, bottom, top, kind) along that wall."""
    out = []
    for w in WINDOWS:
        (x0, y0), (x1, y1) = w["from"], w["to"]
        if side in ("front", "back") and abs(y0 - inner) + abs(y1 - inner) < .02:
            q = [x0, x1] if side == "front" else [-x0, -x1]
        elif side in ("left", "right") and abs(x0 - inner) + abs(x1 - inner) < .02:
            q = [y0, y1] if side == "right" else [-y0, -y1]
        else:
            continue
        out.append((min(q), max(q), w["low"], w["high"], w["kind"]))
    return sorted(set(out))


def reveal(a, c, e, f, d0, d1, mat="trim"):
    """The four sides of a hole in a wall."""
    b.poly([(a, d0, e), (a, d1, e), (a, d1, f), (a, d0, f)], mat), b.poly([(c, d1, e), (c, d0, e), (c, d0, f), (c, d1, f)], mat)
    b.poly([(a, d1, f), (c, d1, f), (c, d0, f), (a, d0, f)], mat), b.poly([(a, d0, e), (c, d0, e), (c, d1, e), (a, d1, e)], mat)


def bars(a, c):
    n = max(1, round((c - a) / 1.4))
    return [a + (c - a) * i / n for i in range(n + 1)]


def glazing(at, u0, u1, z0, z1, ws, deep=.35, holes=(), rail=None):
    """Wall of glass in thin black frames. Real windows get their depth, so the view from the rooms is right too."""
    b.at = at
    ws = [w for w in ws if u0 - .01 <= w[0] and w[1] <= u1 + .01 and z0 - .01 <= w[2] and w[3] <= z1 + .01]
    b.wall(u0, z0, u1, z1, [(*h, 0) for h in holes], "glass")
    if LOD == 0:
        for a, c, e, f, _ in ws:
            if not any(h[0] - .01 <= a and c <= h[2] + .01 and h[1] - .01 <= e < h[3] for h in holes):
                reveal(a, c, e, f, .0, deep)
    for h in holes:
        reveal(*h[:1], h[2], h[1], h[3], 0, deep, "black")
    if LOD == 2:
        return
    posts = {round(q, 3) for w in ws for q in bars(w[0], w[1])} | {q for h in holes for q in (h[0], h[2])}
    marks = sorted({u0, u1, *posts})
    for p, q in zip(marks, marks[1:]):
        if q - p > 1.9:
            posts |= set(bars(p, q)[1:-1])
    last = -99
    for u in sorted(posts):
        if u - last < .3 or any(h[0] + .01 < u < h[2] - .01 for h in holes) or (LOD == 1 and u - last < 1.8):
            continue
        last = u
        top = [h[3] for h in holes if h[0] - .02 < u < h[2] + .02]
        b.box(u - .03, -.1, z0, u + .03, .03 if LOD == 0 else 0, z1, "black", 0, "tb" if LOD == 0 else "tbk")
    for z in (z0, z1 - .08, *([rail] if rail and LOD == 0 else [])):
        cuts = [(u0, u1)]
        for h in holes:
            if h[1] - .02 <= z < h[3] - .02:
                cuts = [(p, q) for a, c in cuts for p, q in ((a, min(c, h[0])), (max(a, h[2]), c)) if q - p > .05]
        for a, c in cuts:
            b.box(a, -.08, z, c, 0, z + (.08 if z != rail else .04), "black", 0, "klr")


def stone(at, u0, u1, z0, z1, ws, mat="stone", deep=.35):
    """Stone wall with set back windows."""
    b.at = at
    ws = [w for w in ws if u0 - .01 <= w[0] and w[1] <= u1 + .01 and z0 - .01 <= w[2] and w[3] <= z1 + .01]
    b.wall(u0, z0, u1, z1, [(*w[:1], w[2], w[1], w[3], deep if LOD == 0 else .12 if LOD == 1 else 0) for w in ws], mat)
    for a, c, e, f, _ in ws:
        b.quad(a, e, c, f, .11 if LOD < 2 else 0, "glass")
        if LOD == 0:
            b.frame(a, e, c, f, .06, .05, .13, "black", 0)
            for u in bars(a, c)[1:-1]:
                b.box(u - .03, .05, e + .06, u + .03, .13, f - .06, "black", 0, "tb")
            b.frame(a - .05, e - .05, c + .05, f + .05, .05, -.03, 0, "gold", 0)


def slab(x0, y0, x1, y1, z0, z1, sides="flr", light=True, wood=None):
    """Floating slab: cream stone, a gold line in its edge, hidden light and warm wood underneath."""
    b.at = front()
    b.box(x0, y0, z0, x1, y1, z1, "trim", .03)
    m, o = z0 + (z1 - z0) * .4, .015
    if LOD < 2:
        ends = {"f": (x0 - o, y0 - o, x1 + o, y0), "k": (x0 - o, y1, x1 + o, y1 + o), "l": (x0 - o, y0, x0, y1), "r": (x1, y0, x1 + o, y1)}
        for k in sides:
            q = ends[k]
            b.box(q[0], q[1], m, q[2], q[3], m + .09, "gold", 0, {"f": "k", "k": "f", "l": "r", "r": "l"}[k] + ("tb" if LOD else ""))
    if wood and LOD < 2:
        p = wood
        b.poly([(p[0], p[3], z0 - .006), (p[2], p[3], z0 - .006), (p[2], p[1], z0 - .006), (p[0], p[1], z0 - .006)], "wood")
        if light:
            b.box(p[0], p[1] - .12, z0 - .03, p[2], p[1], z0, "light", 0, "tlr")
        if LOD == 0:
            n = max(1, round((p[2] - p[0]) / 2.4))
            for i in range(n):
                x, y = p[0] + (p[2] - p[0]) * (i + .5) / n, (p[1] + p[3]) / 2
                for r, mat, h in ((.11, "gold", .012), (.08, "light", .02)):
                    b.poly([(x + r * math.cos(-a * math.pi / 5), y + r * math.sin(-a * math.pi / 5), z0 - .006 - h) for a in range(10)], mat)


def rail(p, q):
    if LOD < 2:
        b.rail(p, q, (.22, .8)[LOD], (1.5, 3)[LOD])
    else:
        b.at = front()
        x0, x1 = sorted((p[0], q[0]))
        b.box(x0, p[1] - .03, p[2] + .92, x1, p[1] + .03, p[2] + 1.04, "gold", 0, "k") if x1 - x0 > .1 else None


# ================================================================== ground: terrace, steps, pools, planting
b.at = front()
D0, D1, DY = -28.6, 26.6, -7.
b.box(D0, DY, 0, D1, 16.4, G, "trim", 0, "btk"), b.box(-26.4, 16.4, 0, 24.4, 36.4, G, "trim", 0, "btf")
b.on_floor(G)                                              # its top leaves the house out, because the rooms have their own floors
for q in ((D0, DY, D1, -2.1), (D0, -2.1, -W, -.75), (W, -2.1, D1, -.75), (D0, -.75, -EDGE, 0), (EDGE, -.75, D1, 0), (D0, 0, -26, 16.4), (24, 0, D1, 16.4),
          (-26, 16, -9.65, 22), (-6.55, 16, 6.55, 22), (9.65, 16, 24, 22), (-26.4, 16.4, -26, 36.4), (24, 16.4, 24.4, 36.4), (-26, 36, 24, 36.4)):
    b.quad(*q, 0, "trim")
b.at = front()
if LOD < 2:
    b.box(D0 - .012, DY - .012, G - .13, D1 + .012, 0, G - .09, "gold", 0, "kbt")
solid(D0, DY, 0, D1, 0, G)
for i in range(2):
    o = .5 * (2 - i)
    b.box(-8.6 - o * .6, DY - o, 0, 8.6 + o * .6, DY, G / 3 * (i + 1), "marble" if i == 0 else "trim", .02, "bk")
    solid(-8.6 - o * .6, DY - o, 0, 8.6 + o * .6, DY, G / 3 * (i + 1))
    if LOD == 0:
        b.box(-8.6 - o * .6, DY - o - .006, G / 3 * (i + 1) - .05, 8.6 + o * .6, DY - o, G / 3 * (i + 1) - .03, "light" if i else "gold", 0, "ktb")
if LOD < 2:                                                # dark band in the terrace floor, leading to the door
    b.on_floor(G + .004)
    for x in (-5.45, 5.2):
        b.quad(x, DY + .1, x + .25, -2.2, 0, "marble")
    b.at = front()
for s in (-1, 1):
    x0, x1 = sorted((s * 11.6, s * 24.6))                  # long pools
    y0, y1 = -12.4, -8.6
    for q in ((x0, y0, x1, y0 + .35), (x0, y1 - .35, x1, y1), (x0, y0 + .35, x0 + .35, y1 - .35), (x1 - .35, y0 + .35, x1, y1 - .35)):
        b.box(*q[:2], 0, *q[2:], .42, "marble", .02, "b")
    b.basin("pool_left" if s < 0 else "pool_right", x0 + .35, y0 + .35, x1 - .35, y1 - .35, .34, .42, .35, 0, ("l" if s > 0 else "r", y0 + .35, y1 - .35), light=LOD == 0)
    if LOD < 2:
        b.at = front()
        b.box(x0 + .3, y0 + .3, .42, x1 - .3, y0 + .34, .435, "gold", 0, "b"), b.box(x0 + .02, y0 - .012, .06, x1 - .02, y0, .1, "light", 0, "ktb")
    if LOD == 0:                                           # row of small jets on the rim by the terrace, falling into the pool
        for i in range(5):
            x = x0 + 13 * (i + .5) / 5
            b.at = front(x, y1 - .17)
            b.lathe([(.1, .42), (.1, .45), (.045, .47), (.045, .56), (0, .56)], 12, "gold")
            b.tube([(0, -.02, .54), (0, -.2, .82), (0, -.42, .95), (0, -.66, .88), (0, -.86, .66), (0, -1., .33)], .028, "water", 7)
        for d in (y0 + 1.1, y1 - 1.1):                     # hand rails over the steps
            e = 1 if s > 0 else -1
            h = s * 11.6 + e * .15
            b.at = front()
            b.tube([(h, d, .4), (h, d, 1.2), (h + e * .5, d, 1.25), (h + e * 1.25, d, .75), (h + e * 1.25, d, -.5)], .022, "gold", 8)
        b.at = front()
    a, c = sorted((s * 9.6, s * (26.4 if s > 0 else 28.4)))      # low planter with a hedge along the terrace
    b.box(a, DY - .02, 0, c, DY + .75, G + .32, "marble", .02, "b"), b.puff(a + .08, DY + .06, G + .25, c - .08, DY + .67, G + .85, "hedge", .1, 0, LOD == 0) if LOD < 2 else b.box(a, DY + .06, G + .3, c, DY + .67, G + .85, "hedge", 0, "b")
    solid(a, DY, 0, c, DY + .75, G + .9)

# ================================================================== front: wings of glass
ws = look("front", .35)
BED = (-18.3, U, -16.7, 8.17)                              # doors from the bedroom to its terrace
glazing(front(), -26, -EDGE, G, S0, ws, rail=3.47), glazing(front(), EDGE, 24, G, S0, ws, rail=3.47)
glazing(front(), -26, -EDGE, S1, R0, ws, holes=[BED], rail=8.17), glazing(front(), EDGE, 24, S1, R0, ws, rail=8.17)
b.at = front()
for x0, x1 in ((-26.02, -25.5), (23.5, 24.02)):            # stone ends
    b.box(x0, -.35, G, x1, .3, S0, "stone", .02, "tbk")
for x in ((-22.05, -13.3) if LOD < 2 else ()):             # marble fins between the ground floor windows
    b.box(x - .13, -.6, G, x + .13, 0, S0, "marble", .015, "tbk"), b.box(x - .14, -.61, G, x + .14, -.6, S0, "gold", 0, "tbk") if LOD == 0 else None
for x in ((13.6, 20.4) if LOD < 2 else ()):
    b.box(x - .13, -.6, G, x + .13, 0, S0, "marble", .015, "tbk"), b.box(x - .14, -.61, G, x + .14, -.6, S0, "gold", 0, "tbk") if LOD == 0 else None
# floor slabs, roofs
slab(D0, DY, -W, -.75, S0, S1, "fl", wood=(D0 + .5, DY + .5, -W - .2, -.75)), slab(W, -4.8, D1, -.75, S0, S1, "fr", wood=(W + .2, -4.3, D1 - .5, -.75))
slab(D0, -.75, -EDGE, 0, S0, S1, "l", wood=(D0 + .5, -.75, -EDGE, -.1)), slab(EDGE, -.75, D1, 0, S0, S1, "r", wood=(EDGE, -.75, D1 - .5, -.1))
slab(D0, -6.6, -7.7, 16.8, R0, R1, "flk", wood=(D0 + .5, -6.1, -8.9, -.1)), slab(7.7, -4.8, D1, 16.8, R0, R1, "frk", wood=(8.9, -4.3, D1 - .5, -.1))
b.box(-7.7, 9, R0, 7.7, 16.8, R1, "trim", 0, "lr")
solid(D0, DY, S0, -W, 0, S1), solid(W, -4.8, S0, D1, 0, S1)
# frames that push the upper floor forward
for x0, x1, y, end in ((-26.9, -26.35, -4.6, .2), (-8.95, -8.4, -4.6, -.7), (8.4, 8.95, -2.6, -.7), (24.05, 24.6, -2.6, .2)):
    b.box(x0, y, S1, x1, end, R0, "trim", .03, "tbk")
    if LOD < 2:
        b.box(x0 + .22, y - .012, S1, x1 - .22, y, R0, "gold", 0, "ktb")
    solid(x0, y, S1, x1, end, R0)
rail((-26.35, -4.5, S1), (-8.95, -4.5, S1)), rail((8.95, -2.5, S1), (24.05, -2.5, S1))
b.at = front()
for x0, n, y in ((-14.6, 14, -4.62), (17.8, 15, -2.62)):   # golden upright slats
    step = .4 * (1, 2, 4)[LOD]
    for i in range(math.ceil(n / (1, 2, 4)[LOD])):
        x = x0 + i * step
        b.box(x, y - .02, S1, x + .15 * (1, 1.3, 2)[LOD], y + .2, R0, "gold", .012, "tb")
    solid(x0, y, S1, x0 + .4 * n, y + .2, R0)

# ================================================================== middle: glass hall behind the black tower
for s in (-1, 1):
    a, c = sorted((s * W, s * EDGE))
    glazing(front(0, -.75), a, c, G, S0, look("front", -.4), rail=3.47), glazing(front(0, -.75), a, c, S1, R0, look("front", -.4))
    b.at = front(0, -.75)
    b.quad(a, R1, c, 13.2, 0, "marble")
    for i in range((5, 3, 0)[LOD]):                        # thin gold lines instead of windows: there is no room behind
        x = a + (c - a) * (i + .5) / (5, 3, 1)[LOD]
        b.box(x - .03, -.04, R1, x + .03, 0, 13.2, "gold", 0, "ktb")
    b.at = right(EDGE) if s > 0 else left(-EDGE)
    q = (-.75, 0) if s > 0 else (0, .75)
    b.quad(q[0], G, q[1], R0, 0, "marble"), b.quad(*((-.75, R1, 9, 13.2) if s > 0 else (-9, R1, .75, 13.2)), 0, "stone")
    b.at = front()
    b.box(a, -.9, S0, c, -.7, S1, "trim", .02, "kb") if s else None
    b.box(a, -.9, R0, c, -.7, R1, "trim", .02, "k")
b.at = back(9)
b.quad(-EDGE, R1, EDGE, 13.2, 0, "stone")
slab(-10.3, -1.5, 10.3, 9.6, 13.2, 13.75, "flrk", False)
# the tower
b.at = front()
b.box(-W, TY, R1, W, 6, T1, "marble", 0, "bf"), b.box(-W, TY, T0, W, -.75, R1, "marble", 0, "btkf"), b.quad(-W, T0, W, T1, TY, "marble")      # below the roof it stops at the glass, because the hall is behind it
b.box(-W - .06, TY - .06, T1, W + .06, 6.06, T1 + .16, "gold", .02, "b")
b.poly([(-W, -2.1, T0), (W, -2.1, T0), (W, TY, T0), (-W, TY, T0)], "wood")
b.box(-W - .02, TY - .03, T0 - .02, W + .02, TY + .1, T0 + .16, "gold", .015, "k")
b.at = front(0, TY)
if LOD < 2:
    b.panel(-W + .4, T0 + .55, W - .4, T1 - .4, "gold", .1, .06)
if LOD == 0:
    b.panel(-W + .62, T0 + .77, W - .62, T1 - .62, "light", .035, .02)
key = ("8000", "1200", "350")[LOD]
lion = np.load(os.path.join(mr.HERE, "data", "lion.npz"))
V = lion["v" + key]
for t in lion["f" + key].tolist():
    b.poly([(V[i][0] * 6.7, V[i][1] * 6.7 * .75 - .05, V[i][2] * 6.7 + 13.3) for i in t], "gold")
c = bpy.data.curves.new("sign", "FONT")
c.body, c.size, c.align_x, c.space_character, c.resolution_u = "SHERU BHAI", 1.5, "CENTER", 1.12, (4, 1, 1)[LOD]
c.extrude = .07 if LOD < 2 else 0
c.font = bpy.data.fonts.load("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf")
add_curve(b, c, 0, -.1, 7.75)
# entrance
for s in (-1, 1):
    a, c = sorted((s * 5.5, s * W))
    b.at = front()
    b.box(a, TY, G, c, -.75, T0, "marble", .02, "btk")
    solid(a, TY, G, c, -.75, T0)
    if LOD < 2:
        b.box(s * 5.5 - .03, TY - .03, G, s * 5.5 + .03, TY + .03, T0, "gold", 0, "tb"), b.box(a - .02, TY - .02, G, c + .02, -.74, G + .12, "gold", 0, "bk")
    if LOD == 0:                                           # upright lamps on the pillars
        b.at = front((a + c) / 2, TY)
        b.box(-.05, -.06, G + 1.5, .05, 0, G + 3.9, "gold", .01, "k"), b.box(-.028, -.09, G + 1.56, .028, -.06, G + 3.84, "light", 0, "k")
    if LOD < 2:
        b.palm(s * 4.85, -3.1, G, 1.25, 1.9) if LOD == 0 else None
b.at = front()
DOOR = (-1.62, G, 1.62, G + 3.5)
glazing(front(0, -2.1), -5.5, 5.5, G, T0, look("front", -1.55), .55, [DOOR], G + 3.5)
b.at = front(0, -2.1)
if LOD < 2:                                                # deep golden door frame
    b.frame(-1.84, G, 1.84, G + 3.72, .22, -.24, .02, "gold", .02, False)
if LOD == 0:
    for s in (-1, 1):
        b.statue(s * 7.25, DY + 1.05, G, 0, 1.0)

# ================================================================== sides, back, the two links, the wing
WB = S0, S1
back_ = look("back", 15.65)
for z0, z1 in ((G, S0), (S1, R0)):
    stone(left(-26), -16, 0, z0, z1, look("left", -25.65)), stone(right(24), 0, 16, z0, z1, look("right", 23.65))
    for x0, x1 in ((-26, -9.65), (-6.55, 6.55), (9.65, 24)):
        stone(back(16), -x1, -x0, z0, z1, back_)
        glazing(front(0, 22), x0, x1, z0, z1, look("front", 22.35), holes=[(-.9, G, .9, G + 3.2)] if z0 == G and x0 == -6.55 else [])
    for s in (-1, 1):                                      # links: outer and inner glass
        outer, inner = (right, left) if s > 0 else (left, right)
        for face, x, i in ((outer, s * 9.65, s * 9.3), (inner, s * 6.55, s * 6.9)):
            side = "right" if face is right else "left"
            glazing(face(x), *((16, 22) if side == "right" else (-22, -16)), z0, z1, look(side, i))
    stone(left(-26), -36, -22, z0, z1, look("left", -25.65)), stone(right(24), 22, 36, z0, z1, look("right", 23.65))
    stone(back(36), -24, 26, z0, z1, look("back", 35.65))
b.at = front()
for q, k in (((-26.35, 0, -26, 16.35), "r"), ((24, 0, 24.35, 16.35), "l"), ((-26, 16, -9.65, 16.35), "f"), ((-6.55, 16, -2.65, 16.35), "f"), ((2.65, 16, 6.55, 16.35), "f"), ((9.65, 16, 24, 16.35), "f"),
             ((-26.35, 21.65, -26, 36.35), "r"), ((24, 21.65, 24.35, 36.35), "l"), ((-26, 36, 24, 36.35), "f"), ((-26, 21.65, -9.65, 22), "k"), ((-6.55, 21.65, 6.55, 22), "k"), ((9.65, 21.65, 24, 22), "k"),
             ((-10, 16.35, -9.65, 21.65), "r"), ((-6.55, 16.35, -6.2, 21.65), "l"), ((6.2, 16.35, 6.55, 21.65), "r"), ((9.65, 16.35, 10, 21.65), "l")):
    b.box(q[0], q[1], S0, q[2], q[3], S1, "trim", .02, k)  # floor band all around
slab(-26.8, 21.2, 24.8, 36.8, R0, R1, "flrk", False), slab(-10.45, 16.8, -5.75, 21.2, R0, R1 - .02, "lr", False), slab(5.75, 16.8, 10.45, 21.2, R0, R1 - .02, "lr", False)
if LOD < 2:                                                # black marble upright bands on the plain sides
    for at, us in ((left(-26), (-5.7, -9.85)), (right(24), (5.5, 9.85)), (left(-26), (-24.4, -30.5)), (right(24), (24.4, 30.5)), (back(36), (-14, -2, 6.2, 16.8))):
        b.at = at
        for u in us:
            b.box(u - .45, -.09, G, u + .45, 0, R0, "marble", .015, "ktb")
            if LOD == 0:
                b.box(u - .02, -.105, G, u + .02, -.09, R0, "gold", 0, "ktb"), b.box(u - .47, -.05, G, u - .45, 0, R0, "gold", 0, "ktb"), b.box(u + .45, -.05, G, u + .47, 0, R0, "gold", 0, "ktb")
# courtyard: water, hedges and plants
b.at = front()
if LOD < 2:
    for q in ((-1.9, 18, 1.9, 18.25), (-1.9, 19.75, 1.9, 20), (-1.9, 18.25, -1.65, 19.75), (1.65, 18.25, 1.9, 19.75)):
        b.box(*q[:2], G, *q[2:], G + .4, "marble", .02, "b")
    b.poly([(-1.65, 18.25, G + .32), (1.65, 18.25, G + .32), (1.65, 19.75, G + .32), (-1.65, 19.75, G + .32)], "water")
    for s in (-1, 1):
        x0, x1 = sorted((s * 3.3, s * 5.9))
        b.box(x0, 16.5, G, x1, 17.2, G + .4, "marble", .02, "b"), b.puff(x0 + .06, 16.56, G + .35, x1 - .06, 17.14, G + .95, "hedge", .1, 0, False)
        solid(x0, 16.5, G, x1, 17.2, G + 1)
        if LOD == 0:
            b.palm(s * 5.6, 21.2, G, 1.3, 2.)
solid(-6.9, 16, 0, 6.9, 22, G), solid(-1.9, 18, G, 1.9, 20, G + .4)
if LOD == 0:                                               # courtyard wall: the lion on black marble, wood on both sides, benches
    b.at = back(16)
    b.box(-2.3, -.12, G, 2.3, 0, C2 - .3, "marble", .02, "kb"), b.panel(-2.1, G + .35, 2.1, C2 - .5, "gold", .05, .15)
    for t in lion["f1200"].tolist():
        q = lion["v1200"]
        b.poly([(q[i][0] * 2.6, q[i][1] * 2.6 * .75 - .14, q[i][2] * 2.6 + 5.6) for i in t], "gold")
    for u in (-2.6, 2.6):
        b.box(u - .05, -.1, G + .5, u + .05, -.02, C2 - .5, "light", 0, "k"), b.box(u - .09, -.04, G + .4, u + .09, 0, C2 - .4, "gold", 0, "kb")
    for s in (-1, 1):
        for i in range(16):                                # upright wooden strips
            u = s * (3.05 + i * .2)
            b.box(u - .06, -.07, G, u + .06, 0, S0 - .02, "wood", 0, "ktb")
        b.at = front(s * 4.75, 18.9)                       # benches facing the water
        b.box(-.35, -1.1, G, .35, 1.1, G + .36, "marble", .02, "b"), b.puff(-.33, -1.08, G + .36, .33, 1.08, G + .48, "trim", .05, .01, False)
        b.box(-.36, -1.11, G + .03, .36, 1.11, G + .06, "light", 0, "tb")
        solid(s * 4.75 - .35, 17.8, G, s * 4.75 + .35, 20, G + .5)
        mr.spot(f"court_bench_{'left' if s < 0 else 'right'}", "sit", s * 4.75, 18.9, G + .48, 90 * s)
        b.at = back(16)
    b.at = front()
    for x in (-1.2, 0, 1.2):                               # small fountains
        b.at = front(x, 19)
        b.lathe([(.03, G + .3), (.015, G + .95), (.05, G + 1.1), (0, G + 1.2)], 7, "water"), b.lathe([(.3, G + .325), (.24, G + .34), (.16, G + .325)], 10, "water")
    b.at = front()

# ================================================================== roof: lounge with a pergola
b.at = front()
rail((D0 + .4, -6.2, R1), (-10.4, -6.2, R1)), rail((10.7, -4.4, R1), (D1 - .4, -4.4, R1))
b.at = front()
for i in range((15, 8, 0)[LOD]):
    x = -25.4 + i * (.9, 1.8)[min(LOD, 1)]
    b.box(x, -3.4, 13.05, x + .16, 4.6, 13.27, "gold", .012)
for y in (-3., 4.):
    b.box(-25.8, y, 12.8, -12.2, y + .18, 13.05, "trim", .015)
    for x in (-25.5, -12.7):
        b.box(x, y, R1, x + .2, y + .18, 12.8, "trim", .015, "tb")
for x in ((-23, -19, -15) if LOD == 0 else ()):            # planters behind the railing
    b.box(x - .9, -5.7, R1, x + .9, -5.2, R1 + .5, "marble", .02, "b"), b.puff(x - .85, -5.65, R1 + .4, x + .85, -5.25, R1 + 1.15, "hedge", .1, 0, False)

# ================================================================== the bedroom terrace
if LOD == 0:
    for x in (-24.6, -22.9):                               # loungers
        f = b.at = mr.place(x, -2.6, U, 0)
        b.box(-.36, -.95, .24, .36, .3, .3, "gold", .015), b.legs(-.36, -.95, .36, .8, .24, .05)
        b.puff(-.34, -.93, .3, .34, .3, .42, "trim", .05, .01, False)
        b.at = lambda q, d, z, f=f: f(q, .3 + d * .75, .3 + d * .62 + z)
        b.puff(-.34, 0, 0, .34, .95, .12, "trim", .05, .01, False)
        mr.block(f, -.36, -.95, 0, .36, .95, .7)
        mr.spot(f"terrace_lounger_{'left' if x < -24 else 'right'}", "sit", x, -2.7, U + .45, 0)
    b.palm(-25.8, -4., U, 1.1, 1.6), b.palm(-10.4, -1.3, U, 1.1, 1.6), b.palm(-15.4, -.7, U, 1., 1.4)

# ================================================================== doors that open


def leaf(name, hinge, s, wide, low, high, y, glass):
    """One half of a double door. s is -1 for the left half."""
    d = House(name)
    d.at = (lambda u, k, z: (hinge + u, y + k, z)) if s < 0 else (lambda u, k, z: (hinge + wide - u - wide * 0 - wide, y + k, z))
    # the right half is a mirror picture, so its faces turn around
    plain = d.poly
    if s > 0:
        d.poly = lambda pts, mat, uv=None: plain(pts[::-1], mat, uv[::-1] if uv else None)
    g = .012
    if glass:
        for q in ((g, low + g, .09, high - g), (wide - .09, low + g, wide - g, high - g), (.09, low + g, wide - .09, low + .14), (.09, high - .1, wide - .09, high - g)):
            d.box(q[0], -.03, q[1], q[2], .03, q[3], "black", 0)
        d.quad(.09, low + .14, wide - .09, high - .1, 0, "glass")
    else:
        d.box(g, -.045, low + g, wide - g, .045, high - g, "wood", .01 if LOD == 0 else 0)
        for k, sign in ((-.045, 1), (.045, -1)) if LOD < 2 else ():
            for u in (.3, .42, .54):                       # three thin gold lines on both faces
                a, c = sorted((k, k - sign * .008))
                d.box(u, a, low + .05, u + .025, c, high - .05, "gold", 0, ("k" if sign > 0 else "f") + "tb")
    if LOD < 2:
        for k in (-1, 1):                                  # long gold bar as a handle
            a, c = sorted((k * .09, k * .13))
            h0, h1 = (low + .7, low + 2.7) if not glass else (low + .75, low + 1.75)
            d.box(wide - .2, a, h0, wide - .155, c, h1, "gold", .008 if LOD == 0 else 0)
            for z in (h0 + .12, h1 - .16):
                a, c = sorted((k * .03, k * .1))
                d.box(wide - .195, a, z, wide - .16, c, z + .04, "gold", 0)
    made.append(d)
    hinges[name] = (hinge, y, low)
    if LOD == 0:
        doors.append({"name": name, "hinge": mr.unity(hinge, y, low), "wide": wide, "high": round(high - low, 3), "glass": glass})


for name, c, wide, low, high, y, glass in (("front", 0, 1.62, G, G + 3.5, -1.95, False), ("balcony", -17.5, .8, U, 8.17, .12, True), ("court", 0, .9, G, G + 3.2, 22.12, True)):
    leaf(f"door_{name}_left", c - wide, -1, wide, low, high, y, glass), leaf(f"door_{name}_right", c + wide, 1, wide, low, high, y, glass)

# ------------------------------------------------------------------ finish
objects = [p.finish() for p in made]
for o in objects:
    if o.name in hinges:
        o.data.transform(Matrix.Translation([-q for q in hinges[o.name]]))
        o.location = hinges[o.name]
report = {}
for o in objects:
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(45))
    m = o.modifiers.new("round", "WEIGHTED_NORMAL")
    m.keep_sharp, m.weight = True, 80
    o.modifiers.new("faces", "TRIANGULATE")
    bpy.ops.object.convert(target="MESH")
    report[o.name] = len(o.data.polygons)
report["all"] = sum(report.values())
print("LOD", LOD, json.dumps(report))
if LOD == 0:
    json.dump({"about": "Outside of the mansion in Unity coordinates, metres. Boxes: centre, size, yaw in degrees around Y. The walls are in mansion_inside.json and mansion_wing.json.",
               "boxes": mr.blocks, "doors": doors, "pools": mr.pools, "places": mr.places + [{"name": "car_" + n, "kind": "vehicle", "at": mr.unity(x, y, 0), "yaw": a} for n, x, y, a in (("left", -13, -16.5, 60), ("right", 13, -16.5, -60))],
               "size": {"min": mr.unity(28.6, 36.8, 0), "max": mr.unity(-28.6, -12.4, 18.8)}, "triangles": report}, open(f"{OUT}/mansion.json", "w"), indent=1)
bpy.ops.wm.save_as_mainfile(filepath=f"{OUT}/mansion_lod{LOD}.blend")
for o in objects:                                          # the outside has no colours in the mesh
    while o.data.color_attributes:
        o.data.color_attributes.remove(o.data.color_attributes[0])
bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.gltf(filepath=f"{OUT}/mansion_lod{LOD}.glb", use_selection=True)
