"""Builds the back wing of the mansion: a courtyard, two long galleries and eight more rooms, for every outside style.

Usage: python build_mansion_wing.py OUT_DIR
Same coordinates as build_mansion_inside.py. The wing stands behind the house (y 16 to 36) and joins the hall through two
doorways on each floor, in the hall's back wall at x = -9.1 to -7.1 and 7.1 to 9.1. Those doorways are cut when the new outside is built.
Ground floor: gallery, pool, gym, cinema, car showroom. Upper floor: gallery, library, Sherini's room, music studio, trophy hall.
Writes mansion_wing.blend, mansion_wing.json and lamps_blender.json. Needs: pip install bpy numpy
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mansion_room import *  # noqa: E402,F403

OUT = os.path.abspath(sys.argv[-1])
os.makedirs(OUT, exist_ok=True)
materials({"water": ((.03, .42, .5), 0, .03, .15)}, {"water": 2})
XL, XR, YS, YN, R0, R1 = -25.65, 23.65, 22.35, 25.15, 25.45, 35.65       # gallery from YS to YN, rooms from R0 to R1
A0, A1 = 6.9, 9.3                                          # the two arms that lead to the hall
LINK = (7.1, 9.1)
DT = DOORTOP
ROSE, PINK, GREY = (.5, .06, .2), (.95, .62, .7), (.3, .31, .34)
made = []
tau = 2 * math.pi


def box(r, at, u0, d0, z0, u1, d1, z1, mat, tint=WHITE, soft=.02, skip=""):
    r.at, r.tint = at, tint
    r.box(u0, d0, z0, u1, d1, z1, mat, soft, skip)
    r.tint = WHITE


def turned(r, at, profile, mat, u=0, d=0, z=0, sides=14, tint=WHITE):
    r.at, r.tint = at, tint
    r.lathe(profile, sides, mat, u, d, z)
    r.tint = WHITE


def drum(r, at, u, d, z, radius, high, mat="paint", tint=WHITE, sides=18):
    """Upright cylinder with a gold ring at both ends."""
    turned(r, at, [(0, 0), (radius, 0), (radius, high), (0, high)], mat, u, d, z, sides, tint)
    for h in (0, high - .02):
        turned(r, at, [(radius, h), (radius + .012, h), (radius + .012, h + .02), (radius, h + .02)], "gold", u, d, z, sides)


def wheel(r, at, u, d, z, radius, thick, mat="paint", tint=CHAR, sides=16, axis="u"):
    """Round disc standing up. axis is the way its axle points."""
    r.at = (lambda a, b, h: at(u + h, d + a, z + b)) if axis == "u" else (lambda a, b, h: at(u + b, d + h, z + a))
    r.tint = tint
    r.lathe([(0, 0), (radius * .92, 0), (radius, thick * .15), (radius, thick * .85), (radius * .92, thick), (0, thick)], sides, mat)
    r.tint = WHITE


def gallery(name, z, top, doors):
    outline = [(XL, YS), (XL, YN), (XR, YN), (XR, YS), (A1, YS), (A1, 16), (A0, 16), (A0, YS), (-A0, YS), (-A0, 16), (-A1, 16), (-A1, YS)]
    lo, hi = z + .1, z + 3.75
    span = lambda a, b, n: [(a + (b - a) * i / n + .18, a + (b - a) * (i + 1) / n - .18) for i in range(n)]
    o = [(1, a, b, z, z + DT, "door", .15) for a, b in doors]
    o += [(3, a, b, lo, hi, "window", .08) for a, b in span(A1 + .5, XR - .3, 4)] + [(11, a, b, lo, hi, "window", .08) for a, b in span(XL + .3, -A1 - .5, 5)]
    o += [(7, a, b, lo, hi, "window", .08) for a, b in span(-A0 + .3, A0 - .3, 5)[::1] if z == U or abs(a + b) > .1]
    o += [(k, a, b, lo, hi, "window", .08) for k in (4, 6, 8, 10) for a, b in span(16.3, YS - .1, 2)]
    o += [(5, *LINK, z, z + DT, "frame", 0), (9, -LINK[1], -LINK[0], z, z + DT, "frame", 0)]
    if z == G:
        o += [(7, -.9, .9, z, z + 3.2, "glassdoor", .3)]
    r = Room(name, outline, z, top, CREAM, o)
    made.append(r)
    r.shell(curtains=None)
    carpet = RED if z == G else EMERALD
    r.tiles(XL, YS, XR, YN, z, [(.2, "marble"), (.05, "gold")], "floor")
    r.ceiling(XL, YS, XR, YN, top, [(x - 3.4, YS + .7, x + 3.4, YN - .7) for x in (-20.6, -12.4, 0, 12.4, 19.6)], .2)
    for s in (-1, 1):
        a, b = sorted((s * A0, s * A1))
        r.tiles(a, 16, b, YS, z, [(.2, "marble"), (.05, "gold")], "floor")
        r.ceiling(a, 16, b, YS, top)
        r.rug(s * 8.1 - .7, 16.3, s * 8.1 + .7, YS - .2, z, [YELLOW, (.12, carpet), (.05, YELLOW), (1, carpet)])
        r.downlights([(s * 8.1, y) for y in (17.2, 19.2, 21.2)], top, 14)
    r.rug(XL + .9, YS + .7, XR - .9, YN - .7, z, [YELLOW, (.12, carpet), (.05, YELLOW), (1, carpet)])
    r.cornice(top)
    for x in (-20.6, -12.4, 0, 12.4, 19.6):
        r.chandelier(x, (YS + YN) / 2, top + .2, 1.0, .5, 70, 1)
    r.downlights([(x, (YS + YN) / 2) for x in (-24.6, -16.5, -7.6, -4, 4, 7.6, 16, 22.8)], top, 14)
    north = r.side(1)[0]
    ends = sorted([(XL, XL), *doors, (XR, XR)])
    slots, k = ["family", "bike", "sheru", "car", "coast", "sherini", "chhota_sheru"], 0 if z == G else 3
    for (_, a), (b, _) in zip(ends, ends[1:]):             # portraits and lamps between the doors
        n = max(1, round((b - a - .8) / 3.4))
        for i in range(n):
            x = a + (b - a) * (i + .5) / n
            slot = slots[k % len(slots)]
            k += 1
            r.picture(north, x - XL, z + 2.35, {"family": 1.9, "coast": 1.9}.get(slot, 1.3 if slot in ("bike", "car") else 1.05), slot)
            if i:
                r.sconce(north, a + (b - a) * i / n - XL, z + 2.2, 6)
            if b - a > 2.6:
                at = r.table(x, YN - .25, 0, 1.2, .38, .85, z)
                r.vase(place(x, YN - .25, z), .85, .8, None, carpet) if i % 2 else turned(r, place(x, YN - .25, z), [(.09, 0), (.09, .05), (.03, .1), (.03, .2), (.11, .3), (.14, .48), (.12, .48), (0, .3)], "gold", 0, 0, .85)
    for x, yaw in ((XL + .75, 90), (XR - .75, -90)):
        r.statue(x, (YS + YN) / 2, z, yaw, 1.05)
    for x in (-A0 - .0 + .5, A0 - .5):
        r.palm(x, YS + .45, z, .9, 1.4) if z == U else None
    return r


# ================================================================== the two galleries
P, Q = [(-18.8, -16.4), (-6.2, -3.8), (3.4, 5.8), (15.4, 17.8)], [(-20.6, -18.2), (-9.2, -6.8), (1.4, 3.8), (14.8, 17.2)]
gallery("gallery_low", G, C1, P), gallery("gallery_high", U, C2, Q)
for s in (-1, 1):
    a, b = sorted((s * LINK[0], s * LINK[1]))
    door("hall", "gallery_low", a, 15.6, b, 16, G, G + DT), door("hall", "gallery_high", a, 15.6, b, 16, U, U + DT)
door("outside", "gallery_low", -.9, YS - .3, .9, YS, G, G + 3.2)
big = lambda *x: [(1, a - 1.2, a + 1.2, G + .1, 4.3, "window", .08) for a in x]
up = lambda *x: [(1, a - 1.2, a + 1.2, U + .1, 9., "window", .08) for a in x]


def room(name, x0, x1, way, z, wall, windows=(), curtains=RED, floor="floor", tray=1., hole=None, **more):
    top = C1 if z == G else C2
    r = Room(name, rect(x0, R0, x1, R1), z, top, wall, [*windows, (3, *way, z, z + DT, "door", .15)])
    made.append(r)
    r.shell(curtains=curtains, **more)
    r.tiles(x0, R0, x1, R1, z, [(.22, "marble"), (.04, "gold")], None if hole else floor)
    if hole:
        r.on_floor(z)
        r.wall(x0 + .26, R0 + .26, x1 - .26, R1 - .26, [(*hole, 0)], floor)
        r.at = front()
    if tray:
        r.ceiling(x0, R0, x1, R1, top, [(x0 + 1.4 * tray, R0 + 1.5 * tray, x1 - 1.4 * tray, R1 - 1.5 * tray)])
    r.cornice(top)
    door("gallery_low" if z == G else "gallery_high", name, way[0], YN, way[1], R0, z, z + DT)
    return r


# ================================================================== indoor pool
x0, x1 = XL, -10
r = room("pool", x0, x1, P[0], G, (.62, .8, .8), big(-23.4, -20.4, -15.2, -12.2) + win(0, [(27, 29), (32, 34)], (G + .1, 4.3)), None, "floor", 1., (-23.4, 28.6, -14.4, 33.6))
a, b, c, e, h = -23.4, 28.6, -14.4, 33.6, .5                # raised pool with a wide marble edge
r.at = front()
for q in ((a - .5, b - .5, c + .5, b), (a - .5, e, c + .5, e + .5), (a - .5, b, a, e), (c, b, c + .5, e)):
    r.box(q[0], q[1], G, q[2], q[3], G + h, "trim", .02, "b")
r.panel(a - .48, G + .05, c + .48, G + h - .06, "gold", .06, .03, b - .5)
r.basin("pool_inside", a, b, c, e, G + h - .1, G + h, .5, G, ("f", -20.2, -17.6), "paint", (.5, .8, .84))
r.at = front()
r.mould([(0, G + h), (.05, G + h + .02), (.05, G + h + .05), (0, G + h + .07), (-.1, G + h + .07), (-.1, G + h)], [(a, b), (a, e), (c, e), (c, b)], "gold", True)
for i in range(2):                                         # steps to the edge
    r.box(-20.2, b - .5 - .35 * (2 - i), G, -17.6, b - .5, G + h / 3 * (i + 1), "marble", .02, "bk")
    block(place(0, 0, 0), -20.2, b - .5 - .35 * (2 - i), G, -17.6, b - .5, G + h / 3 * (i + 1))
for x in (-20.3, -17.5):
    r.tube([(x, b - .75, G + .1), (x, b - .75, G + 1.3), (x, b - .1, G + 1.45), (x, b + .15, G + 1.2), (x, b + .15, G + .3)], .025, "gold", 8)
r.slats(r.side(1)[0], -17.8 - x0 - 1.42 - .85, -17.8 - x0 - 1.42, G + .115, C1 - .26), r.slats(r.side(1)[0], -17.8 - x0 + 1.42, -17.8 - x0 + 2.27, G + .115, C1 - .26)
r.lion_wall(r.side(1)[0], -17.8 - x0, G + 2.2, 2.6, 3., 1.9)
r.slats(r.side(2)[0], 1.2, 9., G + .115, C1 - .26), r.wall_art(r.side(2)[0], 5.1, G + 2.3, 1.5, -.06)
for s in (-1, 1):                                          # two streams from the wall
    r.at = front(-17.8 + s * 1.75, R1)
    r.lathe([(.05, 0), (.09, .06), (.09, .16), (.05, .2)], 10, "gold", 0, -.12, G + 1.7)
    r.tube([(0, -.15, G + 1.75), (0, -.7, G + 1.7), (0, -1.3, G + 1.3), (0, -1.75, G + h - .1)], .05, "water", 8)
u, v = -12.2, 30.8                                         # round hot tub
f = r.at = front(u, v)
r.lathe([(1.5, 0), (1.5, .62), (1.55, .66), (1.55, .74), (1.2, .74), (1.2, .5)], 28, "marble", 0, 0, G)
r.lathe([(1.56, .6), (1.6, .62), (1.6, .68), (1.56, .7)], 28, "gold", 0, 0, G)
r.disc(u, v, G + .62, 0, 1.22, "water", 28)
for i in range(18):
    k = rng.uniform(0, tau), rng.uniform(.1, 1.) ** .5
    turned(r, f, [(.05, 0), (.04, .035), (0, .05)], "paint", 1.05 * k[1] * math.cos(k[0]), 1.05 * k[1] * math.sin(k[0]), G + .62, 6)
block(place(u, v, G), -1.35, -1.35, 0, 1.35, 1.35, .75)
for i, x in enumerate((-24.4, -22.7, -14.4, -12.7)):       # loungers with towels
    f = r.at = place(x, 26.4, G, 180)
    r.box(-.36, -.95, .24, .36, .3, .3, "gold", .02), r.legs(-.36, -.95, .36, .8, .24, .05)
    r.tint = IVORY
    r.puff(-.34, -.93, .3, .34, .3, .42, "cloth", .05, .01, False)
    r.at = lambda q, d, z, f=f: f(q, .3 + d * .75, .3 + d * .62 + z)
    r.puff(-.34, 0, 0, .34, .95, .12, "cloth", .05, .01, False)
    r.at, r.tint = f, (EMERALD, ORANGE, SKY, RED)[i]
    r.box(-.3, -.8, .42, .3, -.35, .45, "cloth", .01, "b")
    r.tint = WHITE
    block(f, -.36, -.95, 0, .36, .95, .7)
    spot(f"pool_lounger_{i}", "sit", *f(0, -.1, .45), 180)
for x, y in ((-25, 35), (-10.7, 35), (-10.7, 28.4)):
    r.palm(x, y, G, 1.1, 1.7)
for x in (-21, -14.6):
    r.column(x, 34.85, G, C1, .2)
r.downlights([(x, y) for x in (-24.6, -20, -16, -11) for y in (26.4, 34.6)], C1, 12)
r.chandelier(-18.9, 31, C1 + .24, 1.1, .8, 120, 1)

# ================================================================== gym with a training ring
x0, x1 = -9.7, -.2
r = room("gym", x0, x1, P[1], G, (.2, .2, .22), big(-7.6, -2.3), None, "parquet", 1., panels=False)
cx, cy, w = -4.95, 32.4, 2.1
f = r.at = place(cx, cy, G)                                # ring
box(r, f, -w - .3, -w - .3, 0, w + .3, w + .3, .5, "paint", CHAR, .03, "b")
box(r, f, -w - .3, -w - .3, .5, w + .3, w + .3, .54, "cloth", IVORY, .01, "b")
r.panel(-w - .2, .06, w + .2, .46, "gold", .05, .02, -w - .3)
emblem(r, .36, 0, -w - .3, .26, .03)
for i in range(4):
    s, t = ((-1, -1), (1, -1), (1, 1), (-1, 1))[i]
    s2, t2 = ((1, -1), (1, 1), (-1, 1), (-1, -1))[i]
    turned(r, f, [(.06, .5), (.06, 1.95), (.08, 1.98), (0, 2.05)], "gold", s * w, t * w, 0, 10)
    box(r, f, *sorted((s * w, s * (w - .16)))[:1], *sorted((t * w, t * (w - .16)))[:1], .9, sorted((s * w, s * (w - .16)))[1], sorted((t * w, t * (w - .16)))[1], 1.8, "cloth", RED if i % 2 else YELLOW, .04)
    for k in range(3):
        r.at, r.tint = f, (RED, IVORY, YELLOW)[k]
        r.tube([(s * w, t * w, .95 + .38 * k), (s2 * w, t2 * w, .95 + .38 * k)], .022, "paint", 6)
        r.tint = WHITE
block(f, -w - .3, -w - .3, 0, w + .3, w + .3, .5)
for q in ((-w, -w, -.6, -w + .05), (.6, -w, w, -w + .05), (-w, w - .05, w, w), (-w, -w, -w + .05, w), (w - .05, -w, w, w)):
    block(f, q[0], q[1], .5, q[2], q[3], 1.8)
for i in range(2):
    box(r, f, -.6, -w - .3 - .3 * (2 - i), 0, .6, -w - .3, .18 * (i + 1), "marble", WHITE, .02, "bk")
    block(f, -.6, -w - .3 - .3 * (2 - i), 0, .6, -w - .3, .18 * (i + 1))
spot("ring_a", "stand", cx - 1, cy, G + .54, -90), spot("ring_b", "stand", cx + 1, cy, G + .54, 90)
east, west = r.side(2)[0], r.side(0)[0]
r.at = east                                                # mirror wall with dumbbells below
r.box(1.6, -.04, G + .9, 8.6, 0, G + 3.3, "mirror", 0, "k"), r.panel(1.5, G + .8, 8.7, G + 3.4, "gold", .1, .07)
for k in range(2):
    box(r, east, 2.2, -.62 + .18 * k, G + .35 + .32 * k, 6.2, -.3 + .18 * k, G + .4 + .32 * k, "black")
    for i in range(9):
        m, big_ = 2.5 + .43 * i, .055 + .008 * i
        for s in (-.13, .09):
            wheel(r, east, m + s, -.46 + .18 * k, G + .4 + .32 * k + big_, big_, .05 + .004 * i, "paint", CHAR if k else (.18, .02, .03), 8)
        box(r, east, m - .09, -.475 + .18 * k, G + .385 + .32 * k + big_, m + .1, -.445 + .18 * k, G + .415 + .32 * k + big_, "gold", WHITE, 0)
for m in (2.2, 6.1):
    box(r, east, m, -.62, G, m + .1, -.1, G + .75, "black")
block(place(x1, R1, G, -90), 2.2, -.62, 0, 6.2, 0, .9)
for i in range(3):                                         # treadmills
    f = r.at = place(-8.5, 26.6 + 1.25 * i, G, 90)
    box(r, f, -.4, -.9, .08, .4, .8, .2, "paint", CHAR, .03), box(r, f, -.29, -.85, .2, .29, .7, .21, "black", WHITE, 0, "b")
    for s in (-1, 1):
        box(r, f, s * .36 - .03, .6, .2, s * .36 + .03, .7, 1.25, "gold", WHITE, .01), box(r, f, s * .36 - .025, .05, .95, s * .36 + .025, .7, 1., "black")
    box(r, f, -.4, .56, 1.2, .4, .68, 1.45, "paint", CHAR, .03)
    r.quad(-.3, 1.24, .3, 1.42, .555, "screen")
    block(f, -.4, -.9, 0, .4, .8, 1.4)
for x, y in ((-1.4, 27.2),):                               # bench with a bar
    f = place(x, y, G, 0)
    r.at, r.tint = f, RED
    r.puff(-.17, -.8, .38, .17, .5, .5, "cloth", .04, .01, False)
    r.tint = WHITE
    box(r, f, -.05, -.7, 0, .05, .4, .38, "black"), box(r, f, -.3, -.7, 0, .3, -.6, .06, "black")
    for s in (-1, 1):
        box(r, f, s * .55 - .04, .3, 0, s * .55 + .04, .38, 1.15, "gold")
        for k in range(3):
            wheel(r, f, s * (.72 + .07 * k) - .03, .27, 1.13, .23 - .035 * k, .06, "paint", (RED, YELLOW, NAVY)[k], 16)
    r.at = f
    r.tube([(-1.02, .27, 1.13), (1.02, .27, 1.13)], .016, "mirror", 8)
    block(f, -1., -.8, 0, 1., .5, 1.2)
for x, y in ((-8.9, 30.6), (-8.9, 33.6)):                  # heavy bags
    r.at = front(x, y)
    r.tube([(0, 0, C1 + .0), (0, 0, G + 2.1)], .02, "gold", 5)
    drum(r, front(x, y), 0, 0, G + .8, .19, 1.15, "cloth", LEATHER, 16)
    turned(r, front(x, y), [(.19, 1.95), (.02, 2.1)], "black", 0, 0, G)
    block(place(x, y, G), -.2, -.2, .7, .2, .2, 2.)
    spot(f"punch_bag_{int(y > 32)}", "stand", x + .75, y, G, -90)
for i, t in enumerate((RED, YELLOW, NAVY)):                # exercise balls and mats
    turned(r, front(-.9, 34.9 - .75 * i), [(.3 * math.sin(k * math.pi / 8), .3 - .3 * math.cos(k * math.pi / 8)) for k in range(9)], "paint", 0, 0, G, 14, t)
r.slats(west, .4, 4.4, G + .115, C1 - .26)
r.picture(west, 2.4, G + 2.5, 1.1, "sheru", -.06)
r.downlights([(x, y) for x in (-9, -5, -1) for y in (26.3, 29, 34.9)], C1, 14)
r.at = front()
for s in (-1, 1):
    r.box(cx - 1.8, cy + s * 1.2 - .06, C1 - .0, cx + 1.8, cy + s * 1.2 + .06, C1 + .1, "light", 0, "t")
lamp(cx, cy, C1 - .3, 90, .8)

# ================================================================== cinema
x0, x1 = .1, 9.1
r = room("cinema", x0, x1, P[2], G, (.23, .02, .035), (), RED, "parquet", 0)
r.on_ceiling(C1)
r.tint = (.03, .03, .07)
r.quad(x0, -R1, x1, -R0, 0, "plaster")
r.tint = WHITE
for i in range(70):                                        # stars on the dark ceiling
    q, v, k = rng.uniform(x0 + .5, x1 - .5), -rng.uniform(R0 + .5, R1 - .5), rng.uniform(.012, .035)
    r.poly([(q - k, -.004, v), (q, -.004, v - k), (q + k, -.004, v), (q, -.004, v + k)], "light")
mid = (x0 + x1) / 2
north = r.side(1)[0]
r.picture(north, mid - x0, G + 2.15, 5.6, "tv", -.12, "screen", "black", .1)
r.at = north
r.frame(mid - x0 - 3.05, G + .35, mid - x0 + 3.05, G + 3.95, .12, -.2, 0, "gold", .02)
for s in (-1, 1):
    for k in range(3):
        r.at = north
        r.curtain(mid - x0 + s * (3.05 + .32 * k), s, .5, G + .05, C1 - .5, RED, -.2 + .03 * k)
r.tint = RED
r.at = north
r.box(.3, -.36, C1 - .75, x1 - x0 - .3, -.06, C1 - .36, "cloth", .03, "k")
r.tint = WHITE
r.box(.3, -.37, C1 - .78, x1 - x0 - .3, -.06, C1 - .74, "gold", 0, "k")
box(r, front(), x0 + .3, R1 - 1.1, G, x1 - .3, R1, G + .25, "wood", WHITE, .02, "bk")
block(place(0, 0, 0), x0 + .3, R1 - 1.1, G, x1 - .3, R1, G + .25)
lamp(mid, R1 - .9, G + 2.2, 60, 2.4, "screen")
for row, y in enumerate((31.6, 29.6, 27.6)):               # three rows, each one step higher
    z = G + .2 * row
    if row:
        box(r, front(), x0 + 1.3, y - 1., G, x1 - 1.3, y + 1., z, "cloth", (.16, .015, .03), .01, "b")
        r.box(x0 + 1.29, y + .985, z - .03, x1 - 1.29, y + 1.01, z, "gold", 0, "k")
        r.box(x0 + 1.6, y + 1.0, z - .1, x1 - 1.6, y + 1.012, z - .07, "light", 0, "k")
        block(place(0, 0, 0), x0 + 1.3, y - 1., G, x1 - 1.3, y + 1., z)
    for i in range(4):
        f = r.at = place(mid - 2.25 + 1.5 * i, y - .1, z, 180)
        r.tint = (.45, .02, .04)
        r.puff(-.33, -.42, .16, .33, .3, .48, "cloth", .08, .02), r.puff(-.33, .16, .4, .33, .44, 1.16, "cloth", .09, .02)
        for s in (-1, 1):
            m, n = sorted((s * .34, s * .52))
            r.puff(m, -.42, .1, n, .36, .66, "cloth", .06, 0, False)
        r.puff(-.31, -.72, .22, .31, -.44, .4, "cloth", .06, .01, False)
        r.tint = WHITE
        r.box(-.52, -.38, .04, .52, .4, .12, "gold", .01, "b")
        turned(r, f, [(.045, .66), (.05, .7), (.035, .7)], "gold", .43, -.2, 0, 10)
        block(f, -.52, -.42, 0, .52, .44, 1.1)
        spot(f"cinema_seat_{row}_{i}", "sit", *f(0, -.08, .48), 180)
for s, wall in ((-1, r.side(0)[0]), (1, r.side(2)[0])):    # soft wall panels with lamps
    for k in range(4):
        q = 1.3 + 2.2 * k
        r.at, r.tint = wall, (.3, .02, .045)
        r.puff(q, -.09, G + .5, q + 1.6, .03, C1 - .9, "cloth", .05, .02, False)
        r.tint = WHITE
        r.panel(q - .06, G + .44, q + 1.66, C1 - .84, "gold", .06, .05)
        if k < 3:
            r.sconce(wall, q + 1.9, G + 2.2, 9)
f = place(1.1, 26.3, G, 90)                                # popcorn cart
box(r, f, -.4, -.3, .3, .4, .3, .95, "paint", RED), box(r, f, -.36, -.26, .95, .36, .26, 1.6, "crystal", WHITE, 0)
turned(r, f, [(.24, .0), (.3, .12), (.2, .26), (0, .32)], "cloth", 0, 0, .97, 10, (1, .85, .5))
box(r, f, -.44, -.34, 1.6, .44, .34, 1.72, "gold"), emblem(r, .4, 0, -.3, .63, .02)
for s in (-1, 1):
    wheel(r, f, s * .42 - .02, .1, .28, .28, .04, "gold", WHITE, 14)
block(f, -.45, -.35, 0, .45, .35, 1.7)
r.downlights([(x, y) for x in (1., 8.2) for y in (26.2, 29, 32)], C1, 10)

# ================================================================== car showroom
x0, x1 = 9.4, XR
r = room("showroom", x0, x1, P[3], G, (.12, .12, .13), (), None, "marble", 0, panels=False)
r.on_ceiling(C1)
r.tint = CHAR
r.quad(x0, -R1, x1, -R0, 0, "plaster")
r.tint = WHITE
for i in range(6):                                         # honeycomb of light bars
    for k in range(4):
        q, v, s = x0 + 1.6 + 2.2 * i, -(R0 + 1.6 + 2.35 * k + 1.17 * (i % 2)), .98
        if v < -R1 + .9:
            continue
        for j in range(6):
            m, n = [(q + s * math.cos(tau * (j + t) / 6), v + s * math.sin(tau * (j + t) / 6)) for t in (.03, .97)]
            o_, p_ = [(q + (s - .09) * math.cos(tau * (j + t) / 6), v + (s - .09) * math.sin(tau * (j + t) / 6)) for t in (.03, .97)]
            r.poly([(o_[0], -.03, o_[1]), (p_[0], -.03, p_[1]), (n[0], -.03, n[1]), (m[0], -.03, m[1])][::-1], "light")
        lamp(q, -v, C1 - .15, 16, .8)
for i, (x, y, yaw) in enumerate(((12.7, 32.2, 25), (20.3, 32.2, -25), (20.6, 27.9, -70))):
    f = r.at = front(x, y)                                 # turntables. The game parks cars and bikes here
    big_ = 2.35 if i < 2 else 1.6
    r.lathe([(big_ + .1, 0), (big_ + .1, .1), (big_, .16), (0, .16)], 40, "black", 0, 0, G)
    r.lathe([(big_ + .02, .155), (big_ - .02, .175), (big_ - .1, .175), (big_ - .14, .161)], 40, "gold", 0, 0, G)
    r.lathe([(big_ + .11, .03), (big_ + .13, .03), (big_ + .13, .07), (big_ + .11, .07)], 40, "light", 0, 0, G)
    block(place(x, y, G, 0), -big_ * .8, -big_ * .8, 0, big_ * .8, big_ * .8, .16)
    spot(("show_car_1", "show_car_2", "show_bike")[i], "vehicle", x, y, G + .165, yaw)
north, east, west = r.side(1)[0], r.side(2)[0], r.side(0)[0]
r.lion_wall(north, 7.1, G + 2.3, 3.4, 3.6, 2.5)
for s in (-1, 1):
    r.picture(north, 7.1 + s * 4.4, G + 2.4, 2., "car" if s < 0 else "bike")
r.at = east                                                # big garage door to the drive
for k in range(7):
    r.box(1.0, -.05, G + .02 + .5 * k, 6.4, 0, G + .5 + .5 * k, "paint", .02, "k"), r.box(1.4, -.065, G + .22 + .5 * k, 6., -.05, G + .26 + .5 * k, "gold", 0, "k")
r.frame(.8, G, 6.6, G + 3.72, .2, -.1, 0, "trim", .02, False)
r.cabinet(west, 1.2, -.6, G, 5.6, 0, G + .95, 6, "paint", "black", RED)       # tool bench
r.at = west
r.box(1.2, -.04, G + 1.15, 5.6, 0, G + 2.6, "black", 0, "k"), r.panel(1.15, G + 1.1, 5.65, G + 2.65, "gold", .05, .05)
for i in range(10):                                        # spanners, small to big, and hammers
    q, long = 1.55 + .3 * i, .28 + .05 * i
    box(r, west, q - .02, -.07, G + 2.45 - long, q + .02, -.045, G + 2.45, "mirror", WHITE, 0, "k")
    wheel(r, west, q, -.075, G + 2.45, .05, .03, "mirror", WHITE, 8, "d"), wheel(r, west, q, -.075, G + 2.45 - long, .045, .03, "mirror", WHITE, 8, "d")
for i in range(3):
    box(r, west, 4.75 + .28 * i - .02, -.08, G + 1.5, 4.75 + .28 * i + .02, -.045, G + 2.1, "wood"), box(r, west, 4.75 + .28 * i - .09, -.1, G + 2.1, 4.75 + .28 * i + .09, -.03, G + 2.2, "mirror", WHITE, .01)
box(r, west, 1.7, -.45, G + .95, 2.3, -.15, G + 1.2, "paint", YELLOW), box(r, west, 1.9, -.32, G + 1.2, 2.1, -.28, G + 1.27, "black")
for k in range(3):                                         # tyres on a rack
    for i in range(3):
        f = lambda a, b, h, k=k, i=i: west(6.6 + .36 * i + h, -.42 + a, G + .45 + .78 * k + b)
        r.at, r.tint = f, (.02, .02, .022)
        r.lathe([(.2, .03), (.33, 0), (.36, .05), (.36, .2), (.33, .25), (.2, .22)], 18, "paint")
        r.tint = WHITE
        r.lathe([(0, .08), (.2, .05), (.2, .22), (0, .2)], 10, "gold")
    box(r, west, 6.45, -.75, G + .05 + .78 * k, 7.8, -.05, G + .09 + .78 * k, "gold")
block(place(x0, R0, G, 90), 6.4, -.8, 0, 7.85, 0, 2.5)
r.side_table(14.1, 26.5, G, .5, .22), r.rings(place(14.1, 26.5, G, 180), .5, .8)
r.sofa(12.6, 26.6, 180, 2.2, 2, (.1, .1, .11), G, (YELLOW, RED))
r.palm(10.1, 35, G, 1.1, 1.7), r.palm(23., 35, G, 1.1, 1.7)
for x in (11.5, 15.8, 22.6):
    r.at = front()
    r.box(x - .06, R1 - .05, G + .3, x + .06, R1, C1 - .5, "light", 0, "k")

# ================================================================== library and office
x0, x1 = XL, -13.2
r = room("library", x0, x1, Q[0], U, (.05, .13, .09), up(-23.6, -19.4, -15.2) + win(0, [(27.2, 29.2)], (U + .1, 9.)), EMERALD, "parquet", 1.)
west, north, east, south = [r.side(i)[0] for i in range(4)]
r.rug(-22.6, 28.6, -16.2, 33.4, U, [YELLOW, (.18, RED), (.06, YELLOW), (.4, NAVY), (.05, YELLOW), (1, RED)])


def shelves(r, wall, a, b, z, high, seed):
    """Tall bookcase with a cupboard below, a gold line on top and a glowing strip under each shelf."""
    r.cabinet(wall, a, -.42, z, b, 0, z + .85, max(2, round((b - a) / .6)), "wood", None)
    r.at = wall
    r.quad(a, z + .85, b, z + high, -.02, "wood")
    n = max(1, round((b - a) / 1.3))
    for i in range(n + 1):
        q = a + (b - a - .06) * i / n
        r.box(q, -.36, z + .85, q + .06, 0, z + high, "wood", .008, "k")
    r.box(a - .06, -.42, z + high, b + .06, 0, z + high + .14, "wood", .02, "k"), r.box(a - .07, -.43, z + high + .05, b + .07, -.42, z + high + .09, "gold", 0, "k")
    m = int((high - .85) / .43)
    for k in range(m):
        h_ = z + .87 + .43 * k
        r.at = wall
        r.box(a + .06, -.33, h_ - .03, b - .0, 0, h_, "wood", 0, "klr")
        for i in range(n):
            p, q = a + (b - a) * i / n + .08, a + (b - a) * (i + 1) / n - .04
            if (i * 3 + k * 5 + seed) % 7 == 0:
                turned(r, wall, [(.07, 0), (.07, .03), (.02, .06), (.03, .12), (.1, .2), (.08, .32), (0, .34)], "gold", (p + q) / 2, -.17, h_, 10)
            else:
                r.books(wall, p, q, -.28, h_, seed * 31 + i * 7 + k)
    block(place(*wall(0, 0, 0)[:2], 0, wall.info[3]), a, -.42, z, b, 0, z + high)


shelves(r, east, .5, 9.7, U, 3.2, 1), shelves(r, south, .5, 4.4, U, 3.2, 2), shelves(r, south, 8., 12., U, 3.2, 3), shelves(r, west, 4.6, 9.6, U, 3.2, 4)
r.at = lambda q, d, z: east(q, d - .5 - (3.1 - z) * .16, U + z)          # ladder on a gold rail
for s in (0, .46):
    r.box(6.2 + s, -.03, .02, 6.25 + s, .03, 3.1, "wood", .008)
for k in range(8):
    r.box(6.24, -.02, .35 + .35 * k, 6.67, .02, .39 + .35 * k, "wood", .006, "lr")
r.at = east
r.tube([(.6, -.5, U + 3.05), (9.6, -.5, U + 3.05)], .02, "gold", 6)
f = r.table(-19.4, 32.3, 0, 2.5, 1.1, .8, U, "wood")       # the boss's desk, facing the door
for s in (-1, 1):
    q = sorted((s * 1.2, s * .7))
    r.cabinet(f, q[0], -.45, .02, q[1], .45, .72, 1, "wood", None, WHITE, 3, False)
box(r, f, -.5, -.3, .8, .5, .3, .81, "paint", (.15, .02, .03), 0), r.table_lamp(place(-20.3, 32.4, U), .8, .8, 10)
box(r, f, -.22, .0, .81, .22, .02, 1.1, "black"), box(r, f, -.22, -.3, .81, .22, 0, .825, "black")
r.at = lambda q, d, z: f(-q, -d, z)
r.quad(-.2, .83, .2, 1.08, -.024, "screen")
turned(r, f, [(.03, 0), (.035, .1), (0, .1)], "gold", .75, -.2, .8), box(r, f, .55, .1, .8, .95, .4, .84, "paint", NAVY, 0), box(r, f, .58, .12, .84, .92, .38, .875, "paint", RED, 0)
at = r.at = place(-19.4, 33.5, U, 0)                       # high leather chair
r.tint = LEATHER
r.puff(-.36, -.36, .42, .36, .3, .58, "cloth", .07, .02), r.puff(-.36, .2, .5, .36, .4, 1.55, "cloth", .09, .03)
for s in (-1, 1):
    r.puff(*((s * .42 - .07), -.3), .6, s * .42 + .07, .3, .74, "cloth", .05, 0, False)
r.tint = WHITE
turned(r, at, [(.34, 0), (.3, .05), (.05, .1), (.05, .42)], "gold"), emblem(r, .3, 0, .19, 1.3, .02)
block(at, -.45, -.36, 0, .45, .42, 1.5), spot("library_boss_chair", "sit", *at(0, -.08, .58), 0)
for s in (-1, 1):
    r.chair(-19.4 + s * .75, 30.9, 180, EMERALD, U)
f = front(-23.9, 26.6)                                     # globe
turned(r, f, [(.3, 0), (.28, .05), (.05, .1), (.05, .5), (.3, .62), (.34, .7), (.36, .7)], "gold", 0, 0, U)
turned(r, f, [(.3 * math.sin(k * math.pi / 10), -.3 * math.cos(k * math.pi / 10)) for k in range(11)], "paint", 0, 0, U + .88, 20, (.05, .2, .45))
for k in range(9):
    q, v = rng.uniform(0, tau), rng.uniform(-.6, .8)
    turned(r, f, [(.1, 0), (.07, .02), (0, .03)], "paint", .24 * math.cos(q) * math.cos(v), .24 * math.sin(q) * math.cos(v), U + .88 + .27 * math.sin(v), 7, (.55, .45, .15))
block(place(-23.9, 26.6, U), -.4, -.4, 0, .4, .4, 1.2)
r.floor_lamp(-14.6, 28.7, U, -60, .9, 2.1), r.side_table(-16.0, 28.75, U, .5, .22), r.candles(place(-16., 28.75, U), .5, .9)
r.sofa(-15.9, 27.4, -90, 1.9, 2, LEATHER, U, (YELLOW,)), r.palm(-24.9, 35, U, 1.05, 1.6)
r.chandelier(-19.4, 30.6, C2 + .24, 1.2, .8, 130)
r.downlights([(x, y) for x in (-24.6, -21.6, -17.2, -14.3) for y in (26.4, 34.8)], C2, 10)

# ================================================================== Sherini's room
x0, x1 = -12.9, -3.3
r = room("sherini_room", x0, x1, Q[1], U, (.93, .74, .76), up(-10.9, -5.3), ROSE, "parquet", 1.)
west, north, east, south = [r.side(i)[0] for i in range(4)]
bx, by = -8.1, 33.4
r.rug(bx - 2.6, 29.6, bx + 2.6, 33.6, U, [YELLOW, (.14, ROSE), (.05, YELLOW), (.35, IVORY), (1, PINK)])
f = front(bx, by)                                          # round bed under a crown
turned(r, f, [(1.5, .06), (1.55, .1), (1.55, .32), (1.5, .36)], "gold", 0, 0, U, 32)
turned(r, f, [(1.42, .34), (1.5, .42), (1.5, .58), (1.4, .68), (0, .7)], "cloth", 0, 0, U, 32, IVORY)
r.at, r.tint = f, ROSE
n = 20
arc = [(1.53 * math.cos(math.pi + math.pi * i / n), 1.53 * math.sin(math.pi + math.pi * i / n)) for i in range(n + 1)]
drape = [(1.02, .3), (1.025, .6), (.99, .69), (.92, .725), (0, .735)]        # blanket falling over the round edge
for (a, b), (c, e) in zip(arc, arc[1:]):
    for (k0, h0), (k1, h1) in zip(drape, drape[1:]):
        p = [(a * k0, b * k0, U + h0), (c * k0, e * k0, U + h0), (c * k1, e * k1, U + h1), (a * k1, b * k1, U + h1)]
        r.poly(p if k1 else p[:3], "cloth")
r.tint = WHITE
f = place(bx, by, U)
r.at, r.tint = f, SAND
r.box(-1.5, -.06, .7, 1.5, .02, .75, "cloth", .015, "b")
for row, (d, tilt, size, high, t) in enumerate(((.86, .16, .46, .5, IVORY), (.62, .3, .4, .42, PINK), (.42, .42, .25, .32, ROSE))):
    for s in (-1, 1):
        r.at, r.tint = (lambda u, k, z, d=d, tilt=tilt: f(u, d + k + (z - .7) * tilt, z)), t
        r.puff(s * (size + .03) - size, -.09, .69, s * (size + .03) + size, .09, .69 + high, "cloth", .09, .045)
r.tint = WHITE
for i in range(9):                                         # tall shell headboard
    a0_, a1_ = math.pi * i / 9, math.pi * (i + 1) / 9
    r.at, r.tint = f, ROSE if i % 2 else PINK
    p = [(0, .5), (1.75 * math.cos(a0_), .5 + 1.6 * math.sin(a0_)), (1.8 * math.cos((a0_ + a1_) / 2), .5 + 1.68 * math.sin((a0_ + a1_) / 2)), (1.75 * math.cos(a1_), .5 + 1.6 * math.sin(a1_))]
    r.poly([(q, 1.62, z) for q, z in p], "cloth")
    r.tint = WHITE
    r.tube([(0, 1.6, .5), (1.75 * math.cos(a1_), 1.6, .5 + 1.6 * math.sin(a1_))], .022, "gold", 5)
r.tint = WHITE
r.at = f
r.tube([(1.8 * math.cos(math.pi * i / 18), 1.6, .5 + 1.68 * math.sin(math.pi * i / 18)) for i in range(19)], .045, "gold", 6)
block(f, -1.45, -1.3, 0, 1.45, 1.7, .72), spot("sherini_bed", "sleep", bx, by - .1, U + .72, 0)
for s in (-1, 1):
    n_ = place(bx + s * 1.755, R1 - .35, U)
    r.cabinet(n_, -.32, -.25, 0, .32, .3, .6, 1, "paint", "marble", IVORY, 2), r.table_lamp(n_, .6, 1.05, 12)
r.tint = PINK                                              # soft channelled wall behind the dressing table
r.slats(east, 2.9, 6.3, U + .115, C2 - .26, "cloth", .17)
r.tint = WHITE
q = 4.6                                                    # dressing table with a mirror and round bulbs
r.cabinet(east, q - 1., -.5, U, q + 1., 0, U + .78, 3, "paint", "marble", PINK, 3)
r.at = east
r.box(q - .8, -.05, U + .95, q + .8, 0, U + 2.35, "mirror", 0, "k"), r.panel(q - .92, U + .83, q + .92, U + 2.47, "gold", .13, .1)
for i in range(7):
    for s in (-1, 1):
        turned(r, east, [(0, -.04), (.04, 0), (0, .04)], "light", q + s * .86, -.13, U + 1. + .22 * i, 8)
lamp(*east(q, -.7, U + 1.8), 24, .5)
for i in range(7):                                         # bottles and lipsticks
    turned(r, east, [(.03, 0), (.035, .06 + .01 * (i % 3)), (.012, .09), (.012, .13), (0, .135)], "crystal" if i % 2 else "gold", q - .75 + .23 * i, -.17 - .08 * (i % 2), U + .78, 8)
f = r.at = place(x1 - 1.1, R1 - q, U, -90)
turned(r, f, [(.2, 0), (.05, .06), (.05, .36), (.24, .4)], "gold")
turned(r, f, [(.27, .4), (.29, .46), (.26, .53), (0, .55)], "cloth", 0, 0, 0, 18, ROSE)
block(f, -.27, -.27, 0, .27, .27, .55), spot("sherini_mirror", "sit", *f(0, 0, .55), -90)
r.cabinet(west, 1.4, -.65, U, 6.6, 0, U + 2.75, 6, "paint", "trim", IVORY)
r.at = west
for i in range(6):                                         # gold lines and two mirrors on the wardrobe
    q = 1.4 + 5.2 / 6 * i
    r.panel(q + .1, U + .18, q + .77, U + 2.58, "gold", .035, .02, -.67)
    if i in (2, 3):
        r.quad(q + .14, U + .22, q + .73, U + 2.54, -.672, "mirror")
r.sofa(-5., 27.2, 180, 1.9, 2, PINK, U, (ROSE, YELLOW)), r.vase(r.table(-11.6, 34.8, 0, .7, .7, .7, U), .7, 1.1, IVORY, PINK)
r.picture(east, 8.2, U + 2.3, 1.1, "sherini"), r.picture(east, 1.6, U + 2.3, 1.2, "chhota_sheru")
r.palm(-4., 34.9, U, .95, 1.5)
r.chandelier(bx, 30.4, C2 + .24, 1.15, .75, 120)
r.downlights([(x, y) for x in (-12, -8.1, -4.2) for y in (26.4,)] + [(-12, 34.7), (-4.2, 32.5)], C2, 10)

# ================================================================== music and dance studio
x0, x1 = -3., 8.2
r = room("music_studio", x0, x1, Q[2], U, (.12, .05, .22), up(-.6, 5.8), PURPLE, "parquet", 0)
r.on_ceiling(C2)
r.tint = (.05, .04, .1)
r.quad(x0, -R1, x1, -R0, 0, "plaster")
r.tint = WHITE
west, north, east, south = [r.side(i)[0] for i in range(4)]
s0, s1, sy, top = x0 + .3, x1 - .3, 32.2, U + .4             # stage
box(r, front(), s0, sy, U, s1, R1, top, "wood", WHITE, .02, "bk")
r.at = front()
r.box(s0, sy - .02, top - .06, s1, sy, top, "gold", 0, "k"), r.box(s0 + .1, sy - .012, U + .12, s1 - .1, sy, U + .18, "light", 0, "k")
block(place(0, 0, 0), s0, sy, U, s1, R1, top)
for i in range(2):
    box(r, front(), .9, sy - .32 * (2 - i), U, 4.3, sy, U + .133 * (i + 1), "marble", WHITE, .02, "bk")
    block(place(0, 0, 0), .9, sy - .32 * (2 - i), U, 4.3, sy, U + .133 * (i + 1))
COLOURS_ = [(.5, .02, .07), (.02, .1, .5), (.5, .24, .01), (.02, .4, .12), (.27, .02, .5)]
for i in range(8):                                         # dance floor that glows in colours
    for k in range(6):
        a, b = -1.2 + .95 * i, 25.95 + .95 * k
        r.on_floor(U + .03)
        r.tint = COLOURS_[(i * 2 + k * 3 + (i * k) % 3) % 5]
        r.quad(a + .03, b + .03, a + .92, b + .92, 0, "light")
r.tint = WHITE
box(r, front(), -1.25, 25.9, U, -1.2 + .95 * 8 + .05, 25.95 + .95 * 6 + .05, U + .022, "black", WHITE, 0, "b")
for i, t in enumerate(COLOURS_[:4]):
    lamp(0 + 1.75 * i, 28.8, U + .5, 7, .8)
f = front(2.6, 28.8)                                       # mirror ball
turned(r, f, [(.42 * math.sin(k * math.pi / 12), -.42 * math.cos(k * math.pi / 12)) for k in range(13)], "mirror", 0, 0, C2 - .75, 24)
r.at = f
r.tube([(0, 0, C2 - .33), (0, 0, C2)], .015, "gold", 5)
f = place(2.6, 34.4, top)                                  # drums
wheel(r, f, 0, -.55, .3, .3, .4, "paint", RED, 24, "d")
r.at = f
emblem(r, .34, 0, -.555, .3, .015)
for q, d, z, big_, h_ in ((-.24, -.35, .66, .16, .2), (.24, -.35, .66, .17, .22), (.62, .1, .2, .22, .38), (-.62, .05, .52, .18, .14)):
    drum(r, f, q, d, z, big_, h_, "paint", RED), turned(r, f, [(big_ * .98, h_ + .004), (0, h_ + .006)], "paint", q, d, z, 18, IVORY)
    for i in range(3):
        a = tau * i / 3
        r.at = f
        r.tube([(q + .8 * big_ * math.cos(a), d + .8 * big_ * math.sin(a), z), (q + 1.15 * big_ * math.cos(a), d + 1.15 * big_ * math.sin(a), 0)], .01, "gold", 4)
for q, d, z in ((-.95, -.15, 1.05), (.9, -.3, 1.2), (.45, -.65, 1.25)):
    turned(r, f, [(.26, 0), (.06, .03), (0, .05)], "gold", q, d, z, 18), turned(r, f, [(.0, -.01), (.26, -.002)], "gold", q, d, z, 18)
    r.at = f
    r.tube([(q, d, 0), (q, d, z)], .012, "gold", 5)
turned(r, f, [(.15, 0), (.04, .05), (.04, .42), (.18, .45), (.18, .52), (0, .54)], "black", 0, .45)
block(f, -1.1, -.7, 0, 1.1, .7, 1.2), spot("music_drums", "sit", *f(0, .45, .54), 0)
f = place(.2, 33.4, top, 15)                               # keyboard
box(r, f, -.7, -.17, .82, .7, .17, .94, "paint", CHAR), box(r, f, -.64, -.16, .94, .64, .02, .955, "paint", IVORY, 0, "b")
for i in range(25):
    if i % 7 not in (2, 6):
        box(r, f, -.62 + .05 * i, -.08, .955, -.595 + .05 * i, .02, .968, "black", WHITE, 0, "b")
for s in (-1, 1):
    r.at = f
    r.tube([(s * .55, -.15, 0), (-s * .45, .1, .82)], .02, "gold", 6)
block(f, -.7, -.2, 0, .7, .2, .95), spot("music_keys", "stand", *f(0, .55, 0), 15)
f = place(2.6, 32.8, top)                                  # microphone
turned(r, f, [(.16, 0), (.15, .03), (.015, .05), (.013, 1.35)], "gold")
r.at = f
r.tube([(0, 0, 1.33), (0, .1, 1.45)], .014, "gold", 6)
turned(r, f, [(.02, 1.4), (.045, 1.47), (.04, 1.52), (0, 1.55)], "black", 0, .1), spot("music_singer", "stand", 2.6, 33.2, top, 0)
for i, (x, yaw, t) in enumerate(((4.7, -8, YELLOW), (5.5, -8, RED))):       # guitars on stands
    f = place(x, 34., top, yaw)
    r.at, r.tint = lambda q, d, z, f=f: f(q, d + z * .2, z), t
    out = [(.17 * (1 if abs(math.sin(a)) > .35 else .72) * math.cos(a) * (1.15 if math.sin(a) < 0 else .95), .36 + .24 * math.sin(a)) for a in (tau * k / 20 for k in range(20))]
    for d, flip in ((-.04, 1), (.04, -1)):
        r.poly([(q, d, z) for q, z in out][::flip], "paint")
    for (a, b), (c, e) in zip(out, out[1:] + out[:1]):
        r.poly([(a, -.04, b), (a, .04, b), (c, .04, e), (c, -.04, e)], "gold")
    r.tint = WHITE
    r.box(-.025, -.06, .5, .025, -.035, 1.15, "wood", .005), r.box(-.045, -.055, 1.13, .045, -.03, 1.3, "black", .01), r.box(-.05, -.055, .3, .05, -.04, .33, "gold", 0)
    block(f, -.2, -.1, 0, .2, .3, 1.2)
for x, yaw in ((x0 + .9, 25), (x1 - .9, -25)):             # speaker towers
    f = place(x, 33., top, yaw)
    for k, (h_, big_) in enumerate(((1.0, .3), (.8, .24))):
        z = 1.02 * k
        box(r, f, -.4, -.3, z, .4, .3, z + h_, "paint", CHAR, .03)
        r.panel(-.38, z + .02, .38, z + h_ - .02, "gold", .025, .015, -.3)
        for m, d in ((big_, z + h_ * .42), (big_ * .4, z + h_ * .84)):
            wheel(r, f, 0, -.33, d, m, .05, "gold", WHITE, 20, "d"), wheel(r, f, 0, -.345, d, m * .86, .05, "black", WHITE, 20, "d"), wheel(r, f, 0, -.36, d, m * .3, .05, "gold", WHITE, 12, "d")
    block(f, -.4, -.3, 0, .4, .3, 1.9)
f = r.table(7.35, 28.6, -90, 1.9, .7, .95, U, "black")     # DJ desk
for s in (-1, 1):
    turned(r, f, [(.26, 0), (.26, .03), (0, .035)], "paint", s * .55, -.02, .95, 24, CHAR), turned(r, f, [(.09, .036), (0, .038)], "light", s * .55, -.02, .95, 16)
box(r, f, -.24, -.25, .95, .24, .25, 1.02, "paint", CHAR)
for i in range(4):
    for k in range(3):
        turned(r, f, [(.02, 0), (.018, .03), (0, .03)], "gold", -.17 + .11 * i, -.15 + .11 * k, 1.02, 6)
emblem(r, .4, 0, -.36, .5, .02)
spot("music_dj", "stand", 7.95, 28.6, U, -90)
r.sofa(-2.3, 28.8, 90, 2.6, 3, (.2, .08, .35), U, (YELLOW, ROSE))
r.slats(west, .4, 5.9, U + .115, C2 - .1), r.slats(east, 4.2, 9.8, U + .115, C2 - .1)
for i, x in enumerate((-1.6, .5, 2.6, 4.7, 6.8)):          # stage lamps
    f = front(x, 31.8)
    turned(r, f, [(.13, 0), (.13, .02), (.09, .28), (0, .3)], "black", 0, 0, C2 - .55, 12)
    r.tint = COLOURS_[i]
    turned(r, f, [(0, .0), (.12, .001)], "light", 0, 0, C2 - .555, 12, COLOURS_[i])
    lamp(x, 31.9, C2 - .75, 24, .2)
r.at = front()
r.box(x0 + .3, 31.76, C2 - .24, x1 - .3, 31.84, C2 - .16, "gold", .01)
r.downlights([(x, y) for x in (-2, 2.6, 7.2) for y in (26.2,)], C2, 12)
r.picture(east, 8.6, U + 2.3, 1.1, "sheru", -.06), r.picture(west, 1.4, U + 2.3, 1.1, "banner", -.06)

# ================================================================== trophy hall
x0, x1 = 8.5, XR
r = room("trophy_hall", x0, x1, Q[3], U, (.1, .11, .2), up(10.6, 21.5) + win(2, [(27, 29), (32, 34)], (U + .1, 9.)), NAVY, "floor", 1.)
west, north, east, south = [r.side(i)[0] for i in range(4)]
cx, cy = 16.05, 30.8
for a, b, mat, z in ((0, 2.9, "gold", .003), (0, 2.8, "marble", .006), (2.45, 2.52, "gold", .009)):
    r.disc(cx, cy, U + z, a, b, mat, 48)
f = front(cx, cy)                                          # the big golden lion in the middle
turned(r, f, [(1.3, 0), (1.3, .18), (1.12, .22), (1.12, .4), (.95, .44), (.9, 1.05), (1., 1.12), (1., 1.2), (0, 1.2)], "marble", 0, 0, U, 8)
turned(r, f, [(1.31, .16), (1.33, .18), (1.31, .2)], "gold", 0, 0, U, 8), turned(r, f, [(1.01, 1.1), (1.04, 1.14), (1.04, 1.18), (1.01, 1.2)], "gold", 0, 0, U, 8)
r.at = f
big_ = np.load(os.path.join(HERE, "data", "lion.npz"))
for t in big_["f1200"].tolist():
    r.poly([(big_["v1200"][i][0] * 1.75, big_["v1200"][i][1] * 1.6, big_["v1200"][i][2] * 1.75 + U + 2.12) for i in t], "gold")
for t in big_["f1200"].tolist():                           # the same face to the other side
    r.poly([(-big_["v1200"][i][0] * 1.75, -big_["v1200"][i][1] * 1.6, big_["v1200"][i][2] * 1.75 + U + 2.12) for i in t], "gold")
block(place(cx, cy, U), -1.2, -1.2, 0, 1.2, 1.2, 3.4)
for i in range(12):                                        # red rope around it
    a, b = tau * i / 12, tau * (i + 1) / 12
    turned(r, f, [(.13, 0), (.12, .03), (.022, .05), (.022, .85), (.05, .9), (0, .96)], "gold", 2.2 * math.cos(a), 2.2 * math.sin(a), U, 10)
    if i in (8, 9):
        continue
    r.at, r.tint = f, RED
    r.tube([(2.2 * (math.cos(a) * (1 - t) + math.cos(b) * t), 2.2 * (math.sin(a) * (1 - t) + math.sin(b) * t), U + .82 - .18 * math.sin(math.pi * t)) for t in (0, .25, .5, .75, 1)], .025, "cloth", 6)
    r.tint = WHITE


def cup(r, at, u, d, z, s):
    turned(r, at, [(.1 * s, 0), (.1 * s, .08 * s), (.07 * s, .09 * s)], "marble", u, d, z, 12)
    turned(r, at, [(.07 * s, .09 * s), (.02 * s, .15 * s), (.025 * s, .24 * s), (.1 * s, .33 * s), (.14 * s, .52 * s), (.15 * s, .56 * s), (.13 * s, .56 * s), (.0, .36 * s)], "gold", u, d, z, 14)
    for k in (-1, 1):
        r.at = at
        r.tube([(u + k * .13 * s, d, z + .5 * s), (u + k * .22 * s, d, z + .5 * s), (u + k * .21 * s, d, z + .38 * s), (u + k * .09 * s, d, z + .32 * s)], .012 * s, "gold", 5)


for i, (x, y) in enumerate(((10.5, 28.2), (10.5, 31.), (10.5, 33.6), (21.6, 28.2), (21.6, 31.), (21.6, 33.6))):   # glass cases for quest prizes
    f = place(x, y, U)
    box(r, f, -.36, -.36, 0, .36, .36, 1., "marble", WHITE, .02, "b"), box(r, f, -.4, -.4, 1., .4, .4, 1.06, "gold", WHITE, .015)
    for s in (-1, 1):
        for t in (-1, 1):
            box(r, f, s * .34 - .012, t * .34 - .012, 1.06, s * .34 + .012, t * .34 + .012, 1.85, "gold", WHITE, 0, "tb")
    box(r, f, -.37, -.37, 1.85, .37, .37, 1.9, "gold", WHITE, .01), box(r, f, -.2, -.2, 1.06, .2, .2, 1.1, "cloth", RED, .01, "b")
    r.at = f
    emblem(r, .42, 0, -.36, .55, .02)
    block(f, -.38, -.38, 0, .38, .38, 1.9), spot(f"prize_{i}", "prize", x, y, U + 1.1, 0)
    lamp(x, y, U + 1.75, 3, .1)
for wall, a, b in ((south, .5, 5.9), (south, 9.4, 14.6), (west, 1., 9.2)):      # lit shelves full of cups
    n = round((b - a) / 1.1)
    r.cabinet(wall, a, -.45, U, b, 0, U + .8, n, "wood", "marble")
    r.at = wall
    r.box(a, -.03, U + .8, b, 0, U + 3.1, "marble", 0, "k"), r.panel(a - .05, U + .78, b + .05, U + 3.15, "gold", .08, .08)
    for k in range(3):
        z = U + .8 + .72 * k
        r.at = wall
        if k:
            r.box(a + .05, -.34, z - .03, b - .05, 0, z, "crystal", 0, "k"), r.box(a + .05, -.345, z - .03, b - .05, -.34, z, "gold", 0, "k")
        for i in range(n):
            c = a + (b - a) * (i + .5) / n
            if (i + k) % 3 == 1:
                box(r, wall, c - .16, -.22, z, c + .16, -.1, z + .05, "wood"), turned(r, wall, [(.02, .05), (.13, .2), (.13, .22), (.02, .37), (0, .37)], "gold", c, -.16, z, 5)
            else:
                cup(r, wall, c, -.18, z, .75 + .13 * ((i * 2 + k) % 3))
r.picture(north, 7.55, U + 2.3, 2.6, "family")
for s in (-1, 1):
    r.picture(north, 7.55 + s * 2.3, U + 2.2, .55, "banner"), r.sconce(north, 7.55 + s * 1.65, U + 2.2, 8)
r.palm(22.9, 26.2, U, 1.05, 1.6), r.palm(9.2, 34.9, U, 1.05, 1.6)
r.chandelier(cx, cy, C2 + .24, .55, 1.1, 170, 1)
r.downlights([(x, y) for x in (9.6, 12.8, 19.3, 22.6) for y in (26.4, 34.6)], C2, 12)

# ================================================================== walls for the player
W0, W1 = 9.9, 36
ends = lambda *q: [(a, b, z, z + DT) for z, k in ((G, P), (U, Q)) for a, b in k]
walls("x", YS - .35, YS, -26, -A1, []), walls("x", YS - .35, YS, A1, 24, []), walls("x", YS - .35, YS, -A0, A0, [(-.9, .9, G, G + 3.2)])
walls("x", YN, R0, -26, 24, ends()), walls("x", R1, W1, -26, 24, []), walls("y", -26, XL, YS - .35, W1, []), walls("y", XR, 24, YS - .35, W1, [])
for s in (-1, 1):
    for a, b in ((A0 - .35, A0), (A1, A1 + .35)):
        walls("y", *sorted((s * a, s * b)), 16, YS, [])
for a, b in ((-10, -9.7), (-.2, .1), (9.1, 9.4)):
    walls("y", a, b, R0, R1, [], 0, U)
for a, b in ((-13.2, -12.9), (-3.3, -3.), (8.2, 8.5)):
    walls("y", a, b, R0, R1, [], C1, TOP)
for q in ((-26, YS - .35, 24, 28.6), (-26, 33.6, 24, W1), (-26, 28.6, -23.4, 33.6), (-14.4, 28.6, 24, 33.6)):     # ground floor around the pool
    block(house, q[0], q[1], 0, q[2], q[3], G)
for z0, z1 in ((0, G), (C1, U), (C2, TOP)):
    if z0:
        block(house, -26, YS - .35, z0, 24, W1, z1)
    for s in (-1, 1):
        a, b = sorted((s * (A0 - .35), s * (A1 + .35)))
        block(house, a, 15.6, z0, b, YS, z1)

save(made, OUT, "mansion_wing")
