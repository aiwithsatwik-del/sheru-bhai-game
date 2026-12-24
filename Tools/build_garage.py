"""Builds Tiger Bhai's garage: outside in three versions, and four rooms Sheru can walk into.

Usage: python build_garage.py OUT_DIR
Workshop (two storeys high, two bays, a car lift), reception, parts store and the lounge upstairs.
Writes garage.blend, garage.json and lamps_blender.json. Needs: pip install bpy numpy
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from town_kit import *  # noqa: E402,F403
import building  # noqa: E402
from building import back, left, right  # noqa: E402

OUT = os.path.abspath(sys.argv[-1])
os.makedirs(OUT, exist_ok=True)
W, D, TOPZ = 10., 13.6, 7.                                 # half width, depth, roof
F, C1_, F2, C2_ = .04, 3.2, 3.55, 6.35                     # floor, low ceiling, upper floor, high ceiling
X0, XM, X1, Y0, YB = -9.65, 3., 9.65, .35, 13.25           # inside of the walls. XM: wall between workshop and the rooms
XE, YM = 3.3, 7.4                                          # other side of that wall, wall between reception and store
BAYS, BAYH = [(-8.95, -4.35), (-3.15, 1.45)], 4.2
RDOOR, SDOOR, LDOOR = (2.2, 3.4), (11.2, 12.4), (11., 12.2)     # reception, store and lounge doors in the wall XM, along y
ENTRY, SHOP = (5.55, 7.45), [(3.75, 5.3), (7.7, 9.25)]
VIEW, LWIN = (1., 9.6), (3.75, 9.25)
DH = 2.35
inside, outside, loose = [], [], []


# ================================================================== workshop
hall = r = Room("workshop", [(X0, Y0), (X0, YB), (XM, YB), (XM, Y0)], F, C2_, BONE,
                [(3, a, b, F, BAYH, "bare", .35) for a, b in BAYS] +
                [(2, *RDOOR, F, F + DH, "frame", .3), (2, *SDOOR, F, F + DH, "frame", .3), (2, *LDOOR, F2, F2 + DH, "frame", .3), (2, *VIEW, F2 + .02, C2_ - .35, "bare", .3)] +
                [(0, a, a + 2.2, 4.2, 5.7, "win", .2) for a in (1.6, 5.1, 8.6)])
inside.append(r)
shell(r, GRAPHITE, (.62, .61, .58), 1.5)
west, north, east, south = [r.side(i)[0] for i in range(4)]          # u: west y-Y0, north x-X0, east YB-y, south XM-x
for a in (1.6, 5.1, 8.6):
    mullions(r, west, a - Y0, 4.2, a + 2.2 - Y0, 5.7, 3, (), .08, .06, .05)
EPOXY = (.33, .34, .36)
floor(r, X0, Y0, XM, YB, F, "paint", EPOXY)
z = F + .004
for a, b in BAYS:                                          # each bay is a dark, shiny field with a yellow edge
    floor(r, a - .2, Y0 + .02, b + .2, 9.2, z, "paint", (.1, .105, .115))
    for x in (a - .2, b + .1):
        floor(r, x, Y0 + .02, x + .1, 9.2, z + .003, "paint", HAZARD)
    floor(r, a - .1, 9.1, b + .1, 9.2, z + .003, "paint", HAZARD)
    r.on_floor(0)
    stripes(r, lambda u, d, v: (u, v, F + .008), a - .1, Y0 + .02, b + .1, Y0 + .4, 0, .3, .8)
    for i in range(12):                                    # drain
        floor(r, a + .3 + i * .335, 8.62, a + .3 + i * .335 + .27, 8.8, z + .004, "steel", IRON)
    c = (a + b) / 2
    words(r, lambda u, d, v: (u, v, F + .012 - d), "1" if a < -5 else "2", 1.1, c, 0, 1., "paint", (.95, .93, .88), .004)
# walkway to the stairs
floor(r, 1.95, Y0 + .02, 2.98, 5.3, z, "paint", (.42, .2, .04))
for x in (1.86, ):
    floor(r, x, Y0 + .02, x + .07, 5.3, z + .002, "paint", IVORY)

# roof: beams, deck, duct, lamps
ceiling(r, X0, Y0, XM, YB, C2_, "plaster", (.16, .165, .18))
for y in (1.9, 4.4, 6.9, 9.4, 11.9):
    r.at = front()
    for z0, z1, w in ((C2_ - .08, C2_, .11), (C2_ - .42, C2_ - .08, .02), (C2_ - .46, C2_ - .42, .11)):
        box(r, front(), X0, y - w, z0, XM, y + w, z1, "steel", (.09, .09, .1), 0, "lr" + ("tb" if w < .05 else ""))
for x in (-7.6, -3.75, .1):
    box(r, front(), x - .05, Y0, C2_ - .16, x + .05, YB, C2_, "steel", (.09, .09, .1), 0, "fkt")
duct = [(-3.75, y, C2_ - .78) for y in (Y0, YB)]
turned(r, front(), [(.29, Y0), *[(.29 + (.025 if i % 2 else 0), Y0 + (YB - Y0) * i / 26) for i in range(1, 26)], (.29, YB)], "steel", -3.75, 0, C2_ - .78, 14, SILVER, "d")
for y in (3.1, 8.1):
    for s in (-1, 1):
        box(r, front(), -3.75 + s * .2, y - .35, C2_ - .98, -3.75 + s * .33, y + .35, C2_ - .84, "black", WHITE, .01, "")
for bx in [(a + b) / 2 for a, b in BAYS]:                  # honeycomb of light over each bay
    s = .82
    for (i, k) in [(i, k) for i in (-1, 0, 1) for k in range(5 if i else 4)]:
        cx, cy = bx + i * s * 1.5, 1.7 + k * s * 1.732 + (0 if i else s * .866) + .2
        p = [(cx + s * math.cos(tau * j / 6), cy + s * math.sin(tau * j / 6)) for j in range(6)]
        q = [(cx + (s - .055) * math.cos(tau * j / 6), cy + (s - .055) * math.sin(tau * j / 6)) for j in range(6)]
        h = C2_ - .5
        for j in range(6):
            n = (j + 1) % 6
            flat(r, front(), [(*p[n], h), (*p[j], h), (*q[j], h), (*q[n], h)], "glow", (.92, .96, 1))
            flat(r, front(), [(*p[j], h), (*p[n], h), (*p[n], h + .05), (*p[j], h + .05)], "black")
        if i == 0 or k in (1, 3):
            lamp(cx, cy, h - .1, 46, .7)
for x in (-7.8, -5., -1.6):                               # lamps over the bench
    box(r, front(), x - .9, 12.2, 3.35, x + .9, 12.36, 3.42, "black", WHITE, .01, "")
    strip(r, front(), x - .86, 12.22, 3.34, x + .86, 12.34, 3.35, (1, .9, .75), 34, .5, "kflrt")
    for s in (-.8, .8):
        bar(r, front(), [(x + s, 12.28, 3.42), (x + s, 12.28, C2_ - .4)], .006, "black", WHITE, 4)

# the big sign over the bench, lit from below
box(r, north, 2.2, -.09, 3.62, 9.9, -.02, 5.62, "marble", WHITE, .012, "k"), r.panel(2.16, 3.58, 9.94, 5.66, "gold", .06, .03, -.09)
claws(r, north, 3.35, -.09, 4.62, 1.5, "paint", TIGER, .06)
words(r, north, "TIGER BHAI'S", 1.05, 7.05, -.09, 4.66, "gold", WHITE, .06), words(r, north, "G A R A G E", .72, 7.05, -.09, 3.88, "paint", TIGER, .05)
strip(r, north, 2.2, -.13, 3.5, 9.9, -.06, 3.54, (1, .6, .25), 0, .3, "k")
for u in (3.4, 6., 8.7):
    lamp(X0 + u, YB - .55, 3.7, 22, .4)
# west wall: rims on hooks, posters and a line of light
strip(r, west, 2.9, -.05, 3.72, YB - Y0 - .1, -.01, 3.76, (1, .45, .12), 0, .3, "k")
box(r, west, 3., -.05, 1.75, 7.4, -.01, 3.35, "black", WHITE, .01, "k")
for k, (u, h) in enumerate(((3.6, 2.9), (4.4, 2.9), (5.2, 2.9), (6., 2.9), (6.8, 2.9), (3.6, 2.13), (4.4, 2.13), (5.2, 2.13), (6., 2.13), (6.8, 2.13))):
    tyre(r, west, u, -.15, h, .34, .19, "d", (SILVER, (.92, .62, .22), (.07, .07, .08), (.75, .2, .03))[(k * 3 + k // 5) % 4], 20)
r.picture(west, 8.55, 2.55, 1.15, "car", 0, "pictures", "black", .05), r.picture(west, 10.05, 2.55, 1.15, "bike", 0, "pictures", "black", .05)
for y in (3.6, 6.6, 9.6):
    lamp(-9., Y0 + y, 3.5, 16, .5)

# back wall: long bench with drawers, tools on a board
bx0, bx1 = .55, 9.6                                        # u on the north wall
N = lambda u: X0 + u
box(r, north, bx0, -.78, F + .9, bx1, 0, F + .97, "wood", WHITE, .012, "k")
box(r, north, bx0, -.785, F + .86, bx1, -.76, F + .9, "steel", TIGER, 0, "k")
units, w = 9, (bx1 - bx0) / 9
for i in range(units):
    a = bx0 + w * i
    if i in (3, 7):                                        # open for the knees, with a stool
        turned(r, north, [(.17, 0), (.17, .02), (.025, .04), (.025, .55), (.19, .57), (.2, .6), (.18, .63), (0, .64)], "steel", a + w / 2, -.62, F, 14, SILVER)
        continue
    box(r, north, a + .02, -.72, F + .08, a + w - .02, -.02, F + .87, "paint", (.13, .135, .15), .012, "kbt")
    n = (4, 3, 5)[i % 3]
    for k in range(n):
        lo, hi = F + .11 + .75 * k / n, F + .1 + .75 * (k + 1) / n
        box(r, north, a + .05, -.735, lo, a + w - .05, -.715, hi, "paint", TIGER if i in (1, 5) else (.2, .205, .22), .006, "k")
        box(r, north, a + .16, -.76, hi - .045, a + w - .16, -.735, hi - .025, "steel", SILVER, 0, "k")
block(north, bx0, -.78, 0, bx1, 0, .97)
box(r, north, bx0, -.045, 1.12, bx1, -.02, 2.55, "steel", (.12, .125, .14), .006, "k")        # tool board
for u in np.arange(bx0 + .12, bx1, .24):
    for h in np.arange(1.22, 2.5, .24):
        flat(r, north, [(u - .012, -.0465, h - .012), (u + .012, -.0465, h - .012), (u + .012, -.0465, h + .012), (u - .012, -.0465, h + .012)], "black")
strip(r, north, bx0, -.09, 2.55, bx1, -.03, 2.58, (1, .5, .15), 0, .3, "k")


def spanner(u, z, long, tint=SILVER):
    box(r, north, u - .013, -.066, z - long, u + .013, -.052, z, "steel", tint, 0, "k")
    for h, s in ((z, 1), (z - long, -1)):
        q = [(.036 * math.cos(a), .036 * math.sin(a)) for a in np.radians([60, 120, 180, 230, 250, 290, 310, 360])]
        q = [(x, y * s) for x, y in q]
        out = [(u + x, -.069, h + y) for x, y in (q if s > 0 else q[::-1])]
        flat(r, north, out, "steel", tint)


for i in range(12):
    spanner(bx0 + .3 + i * .105, 2.38, .56 - .032 * i)
for i in range(8):                                         # screwdrivers
    u = bx0 + 1.85 + .1 * i
    turned(r, north, [(0, 0), (.006, .02), (.006, .17)], "steel", u, -.07, 1.95, 6, SILVER)
    turned(r, north, [(.016, .17), (.02, .2), (.018, .28), (0, .3)], "paint", u, -.07, 1.95, 8, (TIGER, HAZARD, RED, NAVY)[i % 4])
for i, (h, t) in enumerate(((.42, .1), (.38, .085), (.34, .07))):       # hammers
    u = bx0 + 2.95 + .27 * i
    box(r, north, u - .014, -.075, 1.85, u + .014, -.05, 1.85 + h, "wood", WHITE, .004, "k")
    box(r, north, u - t, -.085, 1.83 + h, u + t, -.045, 1.89 + h, "steel", IRON, .008, "k")
for i in range(3):                                         # pliers and cutters
    u = bx0 + 4. + .24 * i
    for s in (-1, 1):
        bar(r, north, [(u + s * .01, -.06, 2.36), (u - s * .012, -.06, 2.24), (u + s * .04, -.06, 2.15), (u + s * .035, -.06, 1.98)], .012, "paint" if i else "steel", (TIGER, RED, NAVY)[i], 5)
r.at = north                                               # sockets in a row, a saw, a square
for i in range(14):
    turned(r, north, [(.016 + .0016 * i, 0), (.016 + .0016 * i, .05), (.008, .05), (.008, .01)], "steel", bx0 + .35 + .085 * i, -.1, 1.33, 8, SILVER)
box(r, north, bx0 + .28, -.13, 1.3, bx0 + 1.55, -.05, 1.33, "black", WHITE, 0, "k")
u = bx0 + 5.1
flat(r, north, [(u, -.06, 2.), (u + .62, -.06, 2.1), (u + .62, -.06, 2.14), (u, -.06, 2.2)], "steel", SILVER)
box(r, north, u - .14, -.075, 1.98, u + .02, -.05, 2.22, "wood", WHITE, .008, "k")
for i in range(4):                                         # drills and grinders on hooks
    u = bx0 + 6.2 + .42 * i
    t = (HAZARD, TIGER, (.05, .3, .32), HAZARD)[i]
    box(r, north, u - .13, -.14, 2.1, u + .09, -.06, 2.2, "paint", t, .02, "")
    box(r, north, u - .04, -.13, 1.93, u + .02, -.07, 2.11, "rubber", GRAPHITE, .012, "t")
    box(r, north, u - .07, -.135, 1.88, u + .05, -.065, 1.94, "paint", t, .01, "")
    turned(r, north, [(.028, 0), (.018, .05), (.006, .055), (.006, .14), (0, .15)], "steel", u + .09, -.1, 2.15, 8, SILVER, "u")
for i in range(3):                                         # belts and cables
    turned(r, north, [(.13, -.012), (.15, 0), (.13, .012), (.115, 0), (.13, -.012)], "rubber", bx0 + 8.05 + .33 * i, -.06, 2.2, 20, (TYRE, TIGER, TYRE)[i], "d")
# on the bench: vice, laptop, parts, lamp, radio
u = bx0 + .75
box(r, north, u - .09, -.62, F + .97, u + .09, -.3, F + 1.03, "steel", (.05, .16, .3), .012, "b"), box(r, north, u - .07, -.5, F + 1.03, u + .07, -.36, F + 1.12, "steel", (.05, .16, .3), .015, "")
for d in (-.62, -.52):
    box(r, north, u - .12, d, F + 1.08, u + .12, d + .05, F + 1.2, "steel", (.05, .16, .3), .012, "")
bar(r, north, [(u, -.75, F + 1.09), (u, -.62, F + 1.09)], .014, "steel", SILVER), bar(r, north, [(u - .11, -.75, F + 1.09), (u + .11, -.75, F + 1.09)], .008, "steel", SILVER)
u = bx0 + 2.9
box(r, north, u - .19, -.6, F + .97, u + .19, -.33, F + .99, "steel", IRON, .005, "b")
r.at = lambda a, d, h: north(a, d, h)
for q in (("black", 0), ("screen", .003)):
    e = .012 if q[0] == "screen" else 0
    uv = [(0, 1 - 1), (796 / 2048, 0), (796 / 2048, 448 / 2048), (0, 448 / 2048)] if q[0] == "screen" else None
    flat(r, north, [(u - .19 + e, -.33 - q[1], F + .99 + e), (u + .19 - e, -.33 - q[1], F + .99 + e), (u + .19 - e, -.26 - q[1], F + 1.23 - e), (u - .19 + e, -.26 - q[1], F + 1.23 - e)], q[0], WHITE, uv)
for i in range(5):
    bottle(r, north, bx0 + 4.75 + .15 * i, -.2, F + .97, 1. + .15 * (i % 2), (TIGER, NAVY, HAZARD, EMERALD, RED)[i])
for i in range(3):                                         # pistons
    turned(r, north, [(.05, 0), (.05, .07), (.046, .072), (.046, .078), (.05, .08), (.05, .1), (0, .105)], "steel", bx0 + 6.7 + .14 * i, -.45, F + .97, 14, SILVER)
turned(r, north, [(.15, 0), (.15, .035), (.06, .035), (.06, .07), (.04, .07), (.04, 0)], "steel", bx0 + 7.5, -.42, F + .97, 22, IRON)      # brake disc
box(r, north, bx0 + 8.45, -.4, F + .97, bx0 + 8.95, -.16, F + 1.22, "paint", GRAPHITE, .02, "b")
for s in (-1, 1):
    turned(r, north, [(0, -.004), (.085, -.004), (.09, .01)], "steel", bx0 + 8.7 + s * .14, -.405, F + 1.1, 16, SILVER, "d")
spot("garage_bench", "stand", N(4.2), YB - 1.25, F, 180)

# Tiger Bhai's red-orange tool trolley and an engine on a stand
f = place(-.1, 11.55, F, -18)
for a, b, h0, h1 in ((-.42, .42, .16, .95),):
    box(r, f, a, -.26, h0, b, .26, h1, "paint", TIGER, .018, "")
    for k, (lo, hi) in enumerate(((.2, .42), (.44, .6), (.62, .74), (.76, .88))):
        box(r, f, a + .04, -.285, lo, b - .04, -.255, hi, "paint", (.85, .2, .01), .008, "k"), box(r, f, a + .1, -.305, hi - .04, b - .1, -.285, hi - .02, "steel", SILVER, 0, "k")
    box(r, f, a - .015, -.275, h1, b + .015, .275, h1 + .035, "rubber", GRAPHITE, .01, "")
for a in (-.33, .33):
    for d in (-.19, .19):
        turned(r, f, [(0, -.02), (.06, -.02), (.065, 0), (.06, .02), (0, .02)], "rubber", a, d, .065, 12, TYRE, "u"), box(r, f, a - .03, d - .02, .06, a + .03, d + .02, .16, "steel", IRON, 0, "tb")
bar(r, f, [(.44, -.2, .82), (.52, -.2, .86), (.52, .2, .86), (.44, .2, .82)], .014, "steel", SILVER)
block(f, -.45, -.3, 0, .52, .3, 1.)


def engine(at, z):
    box(r, at, -.24, -.3, z, .24, .3, z + .3, "steel", IRON, .02, ""), box(r, at, -.18, -.26, z - .14, .18, .26, z, "steel", GRAPHITE, .02, "t")
    for s in (-1, 1):                                      # V of two rows
        g = lambda u, d, h, s=s: at(s * .08 + u * .82 + s * h * .5, d, z + .27 + h * .82 - s * u * .5)
        box(r, g, -.12, -.28, 0, .12, .28, .2, "steel", SILVER, .012, "b"), box(r, g, -.1, -.27, .2, .1, .27, .28, "paint", TIGER, .025, "b")
        for k in range(4):
            y = -.2 + .133 * k
            bar(r, g, [(s * .11, y, .06), (s * .2, y, .02), (s * .24, y + .03, -.12), (s * .22, y + .05, -.24)], .025, "gold", WHITE, 7)
    for k in range(4):
        turned(r, at, [(.03, 0), (.035, .1), (.05, .15), (.04, .15), (.03, .1)], "gold", 0, -.2 + .133 * k, z + .48, 10)
    for u, h, q in ((0, .1, .1), (-.15, .24, .06), (.15, .24, .06), (0, .34, .05)):
        turned(r, at, [(0, -.03), (q, -.03), (q * .9, -.015), (q, 0), (q * .4, 0)], "steel", u, -.33, z + h, 14, SILVER, "d")
    bar(r, at, [(-.15 - .06, -.345, z + .24), (-.09, -.345, z + .06), (.09, -.345, z + .06), (.21, -.345, z + .24), (0, -.345, z + .4), (-.21, -.345, z + .24)], .008, "rubber", TYRE, 4)


f = place(-7.9, 10.6, F, 28)
engine(f, .72)
for s in (-1, 1):
    bar(r, f, [(s * .4, -.45, .07), (s * .1, .5, .07)], .035, "steel", TIGER, 6)
bar(r, f, [(0, .5, .05), (0, .5, .85), (0, .32, .85)], .045, "steel", TIGER, 8)
for a, b in ((-.4, -.45), (.4, -.45), (0, .55)):
    turned(r, f, [(0, -.02), (.055, -.02), (.055, .02), (0, .02)], "rubber", a, b, .055, 10, TYRE, "u")
block(f, -.42, -.5, 0, .42, .55, 1.4)

# two-post lift in bay 1
cx, cy, lift = sum(BAYS[0]) / 2, 4.9, 1.78
for s in (-1, 1):
    f = place(cx + s * 1.62, cy, F, 90 if s > 0 else -90)  # front of the post looks at the car
    box(r, f, -.26, -.05, 0, .26, .4, .03, "steel", IRON, .006, "b")
    for a, b, d0, d1 in ((-.17, -.13, 0, .3), (.13, .17, 0, .3), (-.17, .17, .26, .3)):
        box(r, f, a, d0, .03, b, d1, 4.1, "paint", TIGER, 0, "b")
    g = lambda u, d, h, f=f: f(-u, .302 - d, h)
    stripes(r, g, -.17, .05, .17, .95, 0, .13, .7)
    box(r, f, -.02, .08, .03, .02, .12, 4.05, "steel", SILVER, 0, "tb")                          # screw
    box(r, f, -.125, .0, lift - .5, .125, .2, lift + .1, "steel", GRAPHITE, .012, "")
    for k in (-1, 1):                                      # arms that hold the car
        a, b = np.array([k * .1, -.02]), np.array([k * .95, -.92])
        n = (b - a) / np.linalg.norm(b - a)
        m = np.array([-n[1], n[0]])
        h = lambda u, d, q, a=a, n=n, m=m, f=f: f(a[0] + n[0] * u + m[0] * d, a[1] + n[1] * u + m[1] * d, q)
        box(r, h, 0, -.055, lift - .14, .75, .055, lift - .05, "steel", TIGER, .008, ""), box(r, h, .6, -.04, lift - .13, 1.24, .04, lift - .06, "steel", SILVER, .006, "")
        turned(r, h, [(.075, 0), (.075, .05), (.05, .06), (0, .06)], "rubber", 1.18, 0, lift - .06, 12, TYRE)
    block(f, -.26, -.05, 0, .26, .4, 4.1)
box(r, front(), cx - 1.95, cy - .17, F + 4.1, cx + 1.95, cy + .17, F + 4.26, "paint", TIGER, .012, "")
f = place(cx + 1.62, cy, F, 90)
box(r, f, .19, .03, 1.25, .3, .26, 1.75, "paint", GRAPHITE, .015, ""), turned(r, f, [(0, -.03), (.025, -.028), (.025, 0)], "paint", .245, .03, 1.62, 10, (.05, .5, .1), "d"), turned(r, f, [(0, -.03), (.025, -.028), (.025, 0)], "paint", .245, .03, 1.5, 10, RED, "d")
places.append({"name": "garage_lift_car", "kind": "car", "at": unity(cx, cy, F + lift), "yaw": 0.0})
places.append({"name": "garage_bay_2", "kind": "park", "at": unity(sum(BAYS[1]) / 2, 4.9, F), "yaw": 0.0})
block(place(cx, cy, F), -.95, -2.2, lift, .95, 2.2, lift + 1.2)
f = place(cx - .35, cy + 1.2, F, 15)                       # creeper, oil drain
box(r, f, -.24, -.55, .07, .24, .55, .1, "rubber", RED, .01, ""), box(r, f, -.2, .38, .1, .2, .54, .15, "rubber", GRAPHITE, .02, "b")
for a in (-.2, .2):
    for d in (-.48, 0, .48):
        turned(r, f, [(0, -.012), (.035, -.012), (.035, .012), (0, .012)], "rubber", a, d, .035, 8, TYRE, "u")
turned(r, front(cx + .2, cy - 1.1), [(.22, 0), (.23, .05), (.05, .1), (.03, .12), (.03, .9), (.2, 1.02), (.26, 1.1), (.24, 1.1), (0, .98)], "steel", 0, 0, F, 18, (.05, .16, .3))

# bay 2: hydraulic jack, compressor, tyres at the wall between the doors
f = place(-3.75, 7.6, F, 0)
box(r, f, -.16, -.45, .04, .16, .35, .14, "paint", RED, .02, ""), bar(r, f, [(0, .3, .12), (0, .62, .95)], .016, "steel", SILVER), turned(r, f, [(.04, 0), (.055, .1), (.055, .13), (0, .13)], "steel", 0, -.34, .14, 12, SILVER)
for a in (-.17, .17):
    for d in (-.36, .28):
        turned(r, f, [(0, -.02), (.05, -.02), (.05, .02), (0, .02)], "rubber", a, d, .05, 10, TYRE, "u")
block(f, -.18, -.45, 0, .18, .4, .3)
for k in range(4):                                         # tyres between the two shutters
    tyre(r, front(-3.75, 1.15), .02 * (-1) ** k, .02 * (k % 3), F + .12 + .235 * k, .33, .23, "z")
block(place(-3.75, 1.15, F), -.34, -.34, 0, .34, .34, 1.)
cone(r, front(), -3.75, 2.05, F), cone(r, front(), 1.6, 10.4, F), cone(r, front(), -9.25, 1.1, F)
for i, (y, t) in enumerate(((10.9, TIGER), (11.55, (.05, .16, .3)), (12.2, TIGER))):        # drums on the west wall
    drum(r, front(), X0 + .36, y - 1.75, F, .29, .88, t)
    block(place(X0 + .36, y - 1.75, F), -.29, -.29, 0, .29, .29, .9)
# fire point and first aid
turned(r, west, [(.075, 0), (.08, .02), (.08, .4), (.05, .47), (.025, .49), (.025, .53), (0, .53)], "paint", 1., -.11, .75, 14, RED)
bar(r, west, [(1., -.11, 1.29), (1.08, -.13, 1.27), (1.1, -.13, 1.)], .012, "rubber", TYRE, 5), box(r, west, .97, -.13, 1.27, 1.1, -.09, 1.3, "black")
box(r, west, .8, -.012, 1.55, 1.2, -.002, 1.95, "paint", RED, 0, "k"), words(r, west, "FIRE", .2, 1., -.012, 1.68, "paint", IVORY, .004)
box(r, west, 11.6, -.14, 1.3, 12.1, 0, 1.75, "paint", IVORY, .015, "k")
for a, b in ((.03, .12), (.12, .03)):                      # red cross
    box(r, west, 11.85 - a, -.145, 1.525 - b, 11.85 + a, -.14, 1.525 + b, "paint", RED, 0, "k")
# hose reels under the roof
for x in (-3.75, ):
    turned(r, front(), [(0, -.12), (.26, -.12), (.26, -.1), (.17, -.09), (.17, .09), (.26, .1), (.26, .12), (0, .12)], "paint", x, 5.2, 4.6, 18, TIGER, "u")
    turned(r, front(), [(.17, -.085), (.22, -.06), (.22, .06), (.17, .085)], "rubber", x, 5.2, 4.6, 18, TYRE, "u")
    bar(r, front(), [(x, 5.2, 4.85), (x, 5.2, C2_ - .1)], .03, "steel", IRON, 6), bar(r, front(), [(x, 5.0, 4.6), (x + .02, 4.98, 3.), (x, 5.0, 2.2)], .014, "rubber", TYRE, 6)
    turned(r, front(), [(.025, 0), (.03, .1), (.02, .16), (.02, .2), (0, .2)], "steel", x, 5.0, 2.02, 10, SILVER)

# stairs: steel sides, wooden steps, glass and gold rail. They climb along the east wall towards the back.
sx0, sx1, sy0, sy1, n = 1.92, 2.95, 5.7, 10.6, 18
rise, tread = (F2 - F) / n, (sy1 - sy0) / (n - 1)
for i in range(n - 1):
    y, h = sy0 + tread * i, F + rise * (i + 1)
    box(r, front(), sx0 + .05, y - .02, h - .05, sx1 - .02, y + tread + .02, h, "wood", WHITE, .008, "")
    strip(r, front(), sx0 + .06, y - .023, h - .046, sx1 - .03, y - .019, h - .034, (1, .55, .2), 0, 0, "ktblr")
for x in (sx0, sx1 - .02):
    s_ = [(sy0 - .12, F), (sy0 + .28, F), (sy1 + .1, F2 - .32), (sy1 + .1, F2 - .0), (sy1 - .1, F2 - .02), (sy0 - .12, F + .26)]
    for d, flip in ((x, -1), (x + .045, 1)):
        flat(r, front(), [(d, y, h) for y, h in s_][::flip], "steel", GRAPHITE)
    for (a, b), (c, e) in zip(s_, s_[1:] + s_[:1]):
        flat(r, front(), [(x + .045, a, b), (x, a, b), (x, c, e), (x + .045, c, e)], "steel", GRAPHITE)
box(r, front(), sx0, sy1, F2 - .16, XM, YB, F2 - .02, "steel", GRAPHITE, .01, "rk"), box(r, front(), sx0 + .02, sy1, F2 - .02, XM, YB, F2, "wood", WHITE, 0, "rkb")
box(r, front(), sx0 + .02, sy1 + .1, F, sx0 + .12, sy1 + .2, F2 - .16, "steel", GRAPHITE, .008, "tb")


def rail_(p, q, glass=True):
    p, q = np.array(p, float), np.array(q, float)
    bar(r, front(), [tuple(p + (0, 0, 1.)), tuple(q + (0, 0, 1.))], .028, "gold", WHITE, 8)
    long = np.linalg.norm(q - p)
    k = max(1, round(long / 1.25))
    for i in range(k + 1):
        a = p + (q - p) * i / k
        bar(r, front(), [tuple(a + (0, 0, .0)), tuple(a + (0, 0, 1.))], .016, "steel", GRAPHITE, 6)
    for h in (.2, .36, .52, .68, .84):
        bar(r, front(), [tuple(p + (0, 0, h)), tuple(q + (0, 0, h))], .007, "steel", SILVER, 4)


up = (sy1 - sy0)
rail_((sx0 + .02, sy0 - .05, F + rise), (sx0 + .02, sy1, F2)), rail_((sx0 + .02, sy1, F2), (sx0 + .02, YB - .03, F2))
ramps.append({"from": unity((sx0 + sx1) / 2, sy0 - tread, F), "to": unity((sx0 + sx1) / 2, sy1, F2), "width": round(sx1 - sx0, 3)})
block(house, sx0, sy1, F2 - .16, XM, YB, F2)
block(house, sx0, sy1, F2, sx0 + .05, YB, F2 + 1.1)
for i in range(5):                                         # side of the stairs
    a, b = sy0 + (sy1 - sy0) * i / 5, sy0 + (sy1 - sy0) * (i + 1) / 5
    block(house, sx0 - .02, a, F if i > 0 else F, sx0 + .04, b, F2 * (i + 1) / 5 + 1.05)
for k, y in enumerate((8.1, 8.85, 9.6)):                    # wheels on show under the stairs
    tyre(r, front(), 2.45, y, F + .36, .35, .24, "u", (SILVER, (.9, .62, .22), (.12, .12, .13))[k])
block(house, sx0, 7.6, F, XM, sy1 - .5, F + 1.4)
f = east                                                   # neon line and posters on the wall under the lounge window
strip(r, east, YB - 5.3, -.03, 3.36, YB - Y0 - .1, 0, 3.4, (1, .45, .12), 0, .3, "k")
r.picture(east, YB - 4.55, 2.25, .95, "bike", 0, "pictures", "black", .05)
words(r, east, "RECEPTION", .17, YB - 2.8, 0, F + DH + .16, "steel", IVORY, .02), words(r, east, "PARTS", .17, YB - 11.8, 0, F + DH + .16, "steel", IVORY, .02), words(r, east, "LOUNGE", .17, YB - 11.6, 0, F2 + DH + .14, "steel", IVORY, .02)

# shutter boxes, tracks for the sliding panels
for a, b in BAYS:
    for x in (a - .06, b + .02):
        box(r, front(), x, Y0 + .02, F, x + .04, Y0 + .09, BAYH + .2, "steel", SILVER, 0, "b"), box(r, front(), x, Y0 + .3, BAYH + .28, x + .04, Y0 + 4.5, BAYH + .34, "steel", SILVER, 0, "")
        bar(r, front(), [(x + .02, Y0 + .055, BAYH + .16), (x + .02, Y0 + .1, BAYH + .25), (x + .02, Y0 + .32, BAYH + .31)], .024, "steel", SILVER, 5)
        for y in (2.4, 4.6):
            box(r, front(), x + .01, y, BAYH + .34, x + .03, y + .03, C2_ - .4, "steel", IRON, 0, "tb")
    bar(r, front(), [(a, Y0 + .16, BAYH + .5), (b, Y0 + .16, BAYH + .5)], .035, "steel", IRON, 8)
    for k in range(5):
        turned(r, front(), [(.06, -.16), (.065, 0), (.06, .16)], "steel", (a + b) / 2 - 1.6 + .8 * k, Y0 + .16, BAYH + .5, 10, GRAPHITE, "u")
lamp(2.4, 8.4, F + 2., 9, .4)
f = place(X0 + .36, 7.3, F, 90)                              # air compressor by the west wall
turned(r, f, [(0, -.62), (.12, -.6), (.2, -.52), (.2, .52), (.12, .6), (0, .62)], "paint", 0, .0, .34, 16, TIGER, "u")
box(r, f, -.3, -.13, .54, .05, .13, .6, "steel", IRON, .008, ""), box(r, f, -.28, -.11, .6, -.02, .11, .84, "steel", GRAPHITE, .025, "b"), turned(r, f, [(0, -.13), (.15, -.13), (.15, -.09), (0, -.09)], "steel", -.15, -.06, .74, 16, SILVER, "d")
turned(r, f, [(.1, 0), (.1, .26), (.06, .28), (0, .28)], "paint", .22, 0, .56, 12, GRAPHITE)
for a in (-.4, .4):
    box(r, f, a - .03, -.15, 0, a + .03, .15, .18, "steel", IRON, 0, "b")
block(f, -.62, -.22, 0, .62, .22, .9)
r.picture(south, 5.35, 2.2, .72, "banner", 0, "pictures", "black", .05)          # between the shutters
door("outside", "workshop", BAYS[0][0], .0, BAYS[0][1], Y0, F, BAYH), door("outside", "workshop", BAYS[1][0], 0, BAYS[1][1], Y0, F, BAYH)
doorways[-2]["doors"], doorways[-1]["doors"] = "shutter_1", "shutter_2"

# ================================================================== reception
rec = r = Room("reception", rect(XE, Y0, X1, YM), F, C1_, BONE,
               [(0, *RDOOR, F, F + DH, "frame", 0), (3, *ENTRY, F, 2.75, "bare", .2)] + [(3, a, b, F + .25, 2.75, "bare", .2) for a, b in SHOP])
inside.append(r)
shell(r, (.1, .105, .115), (.72, .69, .63), .9, None)
west, north, east, south = [r.side(i)[0] for i in range(4)]          # u: west y-Y0, north x-XE, east YM-y, south X1-x
slabs(r, XE, Y0, X1, YM, F, .92, (.7, .67, .61))
r.ceiling(XE, Y0, X1, YM, C1_, [(XE + .9, Y0 + .9, X1 - .9, YM - .9)], .22)
r.downlights([(x, y) for x in (3.8, 6.5, 9.2) for y in (.8, 6.95)], C1_, 9)
for x in (4.6, 8.4):
    lamp(x, 3.9, C1_ + .05, 30, .6)
# slatted wood wall behind the desk with the sign
box(r, north, .3, -.05, F, 6.05, 0, C1_ - .02, "black", WHITE, 0, "k")
for i in range(44):
    u = .34 + i * .13
    box(r, north, u, -.1, F, u + .085, -.05, C1_ - .02, "wood", WHITE, .008, "kbt")
box(r, north, 1.35, -.15, 1.72, 5., -.1, 2.72, "marble", WHITE, .01, "k"), r.panel(1.33, 1.7, 5.02, 2.74, "gold", .04, .02, -.15)
claws(r, north, 1.95, -.15, 2.22, .72, "paint", TIGER, .03)
words(r, north, "TIGER BHAI'S", .36, 3.65, -.15, 2.26, "gold", WHITE, .035), words(r, north, "G A R A G E", .24, 3.65, -.15, 1.92, "paint", IVORY, .025)
lamp(6.5, YM - .5, 1.65, 9, .4), lamp(6.5, YM - .55, 2.85, 16, .5)
strip(r, north, 1.4, -.13, 1.66, 4.95, -.1, 1.69, (1, .6, .25), 0, 0, "k")
f = place(6.5, 5.35, F)                                    # desk with a rounded front in slats and marble
arc = [(1.5 * math.sin(a), -.42 * math.cos(a) + .0) for a in np.linspace(-1.35, 1.35, 23)]
for (a, b), (c, e) in zip(arc, arc[1:]):
    n_ = math.hypot(c - a, e - b)
    dx, dy = (c - a) / n_, (e - b) / n_
    g = lambda u, d, h, a=a, b=b, dx=dx, dy=dy: f(a + dx * u - dy * d, b + dy * u + dx * d, h)
    box(r, g, .012, 0, .1, n_ - .012, .05, 1.0, "wood", WHITE, .008, "kbt")
    flat(r, g, [(0, .05, .02), (n_, .05, .02), (n_, .05, 1.02), (0, .05, 1.02)], "black")
    flat(r, g, [(0, .02, .02), (n_, .02, .02), (n_, .02, .06), (0, .02, .06)], "glow", (1, .6, .25))
rim = [(a * 1.05, b * 1.12 - .02) for a, b in arc]
r.at = f
r.solid([*rim, (rim[-1][0], .5), (rim[0][0], .5)], 1.02, 1.07, "marble"), r.solid([(a * .985, b * .985) for a, b in rim] + [(rim[-1][0] * .985, .47), (rim[0][0] * .985, .47)], 1.0, 1.02, "gold")
for a in (-1.46, 1.46):
    box(r, f, a - .03, -.1, 0, a + .03, .48, 1.0, "wood", WHITE, .006, "bt")
block(f, -1.55, -.5, 0, 1.55, .5, 1.07)
lamp(6.5, 4.7, .35, 5, .6)
box(r, f, -.95, .02, 1.07, -.75, .16, 1.085, "black", WHITE, .004, "b"), bar(r, f, [(-.85, .09, 1.08), (-.85, .12, 1.3)], .015, "steel", IRON, 6)
g = lambda u, d, h: f(-u, .1 - d, h)
screen_on(r, g, .85, 1.4, .56, "tv"), box(r, f, -1.13, .101, 1.24, -.57, .115, 1.56, "black", WHITE, .006, "")
box(r, f, .55, -.1, 1.07, .95, .15, 1.09, "paint", (.9, .88, .82), .003, "b"), turned(r, f, [(.05, 0), (.045, .02), (.012, .04), (.012, .05), (0, .055)], "gold", .2, -.15, 1.07, 14)
r.vase(place(7.55, 5.25, F), 1.07, .5, None, TIGER)
r.chair(6.5, 6.45, 180, CHAR, F, 1.1), spot("garage_desk", "stand", 7.2, 6.35, F, 0)
# waiting corner
r.rug(6.9, 1.35, 9.4, 4.1, F, [GRAPHITE, (.07, TIGER), (.1, GRAPHITE), (1, (.3, .29, .28))])
r.sofa(9.05, 2.75, -90, 2.3, 3, (.13, .1, .085), F, (TIGER, (.7, .62, .5)))
f = place(7.65, 2.75, F)
turned(r, f, [(.33, 0), (.34, .02), (.06, .06), (.06, .34), (.2, .38)], "gold", 0, 0, 0, 20), turned(r, f, [(.2, .38), (.46, .38), (.475, .395), (.475, .415), (.46, .43), (0, .43)], "marble", 0, 0, 0, 28)
for i in range(3):
    g = place(7.6 + .03 * i, 2.7, F, 14 * i)
    box(r, g, -.12, -.16, .43 + .012 * i, .12, .16, .44 + .012 * i, "paint", (TIGER, IVORY, NAVY)[i], 0, "b")
block(f, -.42, -.42, 0, .42, .42, .43)
planter(r, 9.2, .85, F, .55, .55, .5, "marble", 1.15, WHITE, True, 5), planter(r, 9.2, 4.75, F, .55, .55, .5, "marble", 1.05, WHITE, True, 9)
r.picture(east, YM - 2.75, 1.95, 1.7, "car", 0, "pictures", "gold", .07)
for k, u in enumerate((3.75, 4.6, 5.45)):                  # wheels for sale on the wall
    turned(r, west, [(0, -.012), (.41, -.012), (.42, 0)], "marble", u, -.01, 1.85, 28, WHITE, "d")
    tyre(r, west, u, -.1, 1.85, .34, .17, "d", (SILVER, (.92, .62, .22), (.08, .08, .09))[k])
    lamp(XE + .5, Y0 + u, 2.7, 6, .15)
f = place(XE + .25, 5.45, F, 90)                           # low shelf with oil below the wheels
r.cabinet(f, -1.35, -.2, 0, 1.35, .22, .8, 4, "wood", "marble")
for i in range(9):
    bottle(r, f, -1.1 + .16 * i, .05, .8, 1.05 + .12 * (i % 3 == 0), (TIGER, TIGER, NAVY, HAZARD, HAZARD, EMERALD, RED, RED, IVORY)[i])
for i in range(2):                                         # two race cups
    turned(r, f, [(.08, 0), (.08, .05), (.02, .07), (.02, .14), (.08, .2), (.11, .34), (.1, .34), (0, .22)], "gold", .65 + .32 * i, 0, .8, 16)
door("workshop", "reception", XM, RDOOR[0], XE, RDOOR[1], F, F + DH), door("outside", "reception", ENTRY[0], 0, ENTRY[1], Y0, F, 2.75)
for a, b in SHOP:
    door("outside", "reception", a, 0, b, Y0, F + .25, 2.75)

# ================================================================== parts store
store = r = Room("store", rect(XE, YM + .3, X1, YB), F, C1_, SMOKE, [(0, *SDOOR, F, F + DH, "frame", 0)])
inside.append(r)
y0 = YM + .3
shell(r, GRAPHITE, (.55, .54, .51), 1.2, HAZARD)
west, north, east, south = [r.side(i)[0] for i in range(4)]          # u: west y-y0, north x-XE, east YB-y, south X1-x
floor(r, XE, y0, X1, YB, F, "paint", (.27, .28, .3)), ceiling(r, XE, y0, X1, YB, C1_, "plaster", (.5, .5, .5))
for x in (5., 8.):
    box(r, front(), x - .1, 8.6, C1_ - .1, x + .1, 12.6, C1_ - .03, "black", WHITE, .01, "")
    strip(r, front(), x - .07, 8.65, C1_ - .106, x + .07, 12.55, C1_ - .1, (.95, .97, 1), 0, 0, "tlrfk")
    for y in (9.4, 11.7):
        lamp(x, y, C1_ - .25, 28, .6)
g_ = np.random.default_rng(4)
levels = (.18, .85, 1.5, 2.15)
for u0, u1 in ((.35, 3.0), (3.1, 5.85)):                   # back shelves with boxes
    rack(r, north, u0, u1, .55, levels, TIGER, True, 2.75)
    for h in levels:
        u = u0 + .12
        while u < u1 - .45:
            w_, k = g_.uniform(.28, .52), g_.integers(6)
            if k < 4:
                carton(r, north, u + w_ / 2, -.28, h, w_, .42, g_.uniform(.22, .42), int(k))
            elif k == 4:
                for j in range(3):
                    bottle(r, north, u + .07 + .13 * j, -.2, h, 1.2, (TIGER, HAZARD, NAVY)[j])
                w_ = .42
            else:
                turned(r, north, [(.15, 0), (.15, .04), (.07, .04), (.07, .07), (0, .07)], "steel", u + .17, -.28, h, 18, IRON), turned(r, north, [(.15, .08), (.15, .12), (.07, .12), (.07, .15), (0, .15)], "steel", u + .17, -.28, h, 18, SILVER)
                w_ = .36
            u += w_ + .05
for h, k in ((.42, 0), (1.22, 1), (2.02, 0)):              # tyre rack on the east side
    for d in (-.12, -.46):
        bar(r, east, [(.75, d, h - .3), (4.95, d, h - .3)], .02, "steel", TIGER, 6)
    for i in range(15):
        tyre(r, east, .95 + .272 * i, -.29, h + F, .33, .24, "u", SILVER if (i * 7 + k * 5) % 11 == 0 else None, 18)
for u in (.72, 2.85, 4.95):
    for d in (-.5, -.1):
        box(r, east, u, d, F, u + .05, d + .05, 2.5, "steel", TIGER, 0, "b")
block(east, .7, -.55, 0, 5.02, 0, 2.5)
for i, (x, y, t) in enumerate(((3.72, 8.2, (.05, .16, .3)), (4.36, 8.12, TIGER), (3.8, 8.85, EMERALD))):
    drum(r, front(), x, y, F, .29, .88, t), block(place(x, y, F), -.29, -.29, 0, .29, .29, .9)
for i in range(4):                                         # exhausts on the wall
    u = 2.2 + .3 * i
    bar(r, south, [(u, -.1, 2.75), (u, -.1, 1.55)], .03, "steel", SILVER, 8), turned(r, south, [(.03, 0), (.075, .05), (.075, .45), (.03, .5)], "steel", u, -.1, 1.05, 12, IRON), turned(r, south, [(.05, -.12), (.04, 0)], "gold", u, -.1, 1.05, 10)
f = place(5.9, 10., F, 8)                                  # stack on a wooden pallet in the middle
for k in range(5):
    box(r, f, -.6, -.5 + .22 * k, .1, .6, -.38 + .22 * k, .125, "wood")
for u in (-.55, 0, .55):
    box(r, f, u - .05, -.5, 0, u + .05, .5, .1, "wood", WHITE, 0, "b")
carton(r, f, -.28, -.02, .125, .56, .8, .5, 1), carton(r, f, .3, .0, .125, .52, .75, .42, 2), carton(r, f, -.2, .05, .625, .42, .5, .34, 0)
block(f, -.6, -.5, 0, .6, .5, .95)
door("workshop", "store", XM, SDOOR[0], XE, SDOOR[1], F, F + DH)

# ================================================================== lounge upstairs
loft = r = Room("lounge", rect(XE, Y0, X1, YB), F2, C2_, BONE,
                [(0, *LDOOR, F2, F2 + DH, "frame", 0), (0, *VIEW, F2 + .02, C2_ - .35, "bare", 0), (3, *LWIN, F2 + .35, C2_ - .3, "bare", .2)])
inside.append(r)
shell(r, (.16, .13, .11), (.74, .7, .63), 1.0, None)
west, north, east, south = [r.side(i)[0] for i in range(4)]          # u: west y-Y0, north x-XE, east YB-y, south X1-x
planks(r, XE, Y0, X1, YB, F2, (.46, .29, .16))
ceiling(r, XE, Y0, X1, YB, C2_, "plaster", (.82, .8, .76))
for x0, y0_, x1, y1 in ((3.9, 1., 9.05, 5.6), (3.9, 7.1, 9.05, 12.6)):      # hanging frames of light
    for a, b, c, e in ((x0, y0_, x1, y0_ + .1), (x0, y1 - .1, x1, y1), (x0, y0_ + .1, x0 + .1, y1 - .1), (x1 - .1, y0_ + .1, x1, y1 - .1)):
        box(r, front(), a, b, C2_ - .3, c, e, C2_ - .22, "black", WHITE, 0, ""), strip(r, front(), a + .02, b + .02, C2_ - .305, c - .02, e - .02, C2_ - .3, (1, .86, .66), 0, 0, "tfklr")
    for q in ((x0 + .8, y0_ + 1), (x1 - .8, y0_ + 1), (x0 + .8, y1 - 1), (x1 - .8, y1 - 1)):
        lamp(*q, C2_ - .45, 17, .6)
# glass wall over the workshop
n = 7
for i in range(n + 1):
    y = VIEW[0] + (VIEW[1] - VIEW[0]) * i / n
    box(r, front(), XM + .1, y - .025, F2, XM + .2, y + .025, C2_ - .35, "black", WHITE, 0, "tb")
for h in (F2 + .03, F2 + 1.05, C2_ - .4):
    box(r, front(), XM + .1, VIEW[0], h - .03, XM + .2, VIEW[1], h + .03, "black", WHITE, 0, "fk")
flat(r, front(), [(XM + .15, VIEW[1], F2 + .06), (XM + .15, VIEW[0], F2 + .06), (XM + .15, VIEW[0], C2_ - .43), (XM + .15, VIEW[1], C2_ - .43)], "clear")
block(house, XM, VIEW[0], F2, XE, VIEW[1], C2_)
# television corner
r.rug(4.4, 1.5, 8.6, 5.3, F2, [(.5, .45, .38), (.1, GRAPHITE), (.14, (.5, .45, .38)), (.05, TIGER), (1, (.36, .33, .3))])
r.sofa(5.75, 4.95, 0, 2.9, 3, (.22, .09, .03), F2, (TIGER, IVORY))
r.sofa(4.35, 2.95, 90, 1.7, 2, (.22, .09, .03), F2, (GRAPHITE, TIGER))
r.table(6.05, 3.2, 0, 1.3, .7, .4, F2, "marble", "gold")
turned(r, place(6.3, 3.2, F2), [(.05, .4), (.12, .43), (.15, .47), (.14, .47), (0, .43)], "gold", 0, 0, 0, 16)
box(r, place(5.75, 3.15, F2, 20), -.09, -.05, .4, .09, .05, .43, "paint", CHAR, .015, "b")
f = place(6.5, .62, F2, 180)
r.cabinet(f, -1.7, -.22, 0, 1.7, .22, .45, 4, "wood", "marble")
tv = place(6.5, .75, F2, 180)
box(r, tv, -.3, -.1, .45, .3, .1, .47, "black", WHITE, .005, "b"), box(r, tv, -.05, -.02, .47, .05, .02, .65, "black", WHITE, 0, "tb")
screen_on(r, tv, 0, 1.1, 1.75, "tv", -.02)
lamp(6.5, 1.2, F2 + 1.1, 8, .5)
for s in (-1, 1):
    box(r, f, s * 1.35 - .11, -.12, .45, s * 1.35 + .11, .12, 1.15, "black", WHITE, .015, "b")
    for q, h in ((.08, .68), (.045, .95)):
        turned(r, f, [(0, -.004), (q * .8, -.004), (q, -.015), (q, 0)], "steel", s * 1.35, -.12, h, 16, TIGER, "d")
# bar along the east wall
f = lambda u, d, h: east(u, d, h + F2)
f.info = (*east(0, 0, 0)[:2], F2, -90)
q0, q1 = 2.3, 5.1
box(r, east, q0, -2.35 + .5, F2, q1, -1.45, F2 + 1.04, "wood", WHITE, .01, "b")
for i in range(12):
    u = q0 + .06 + i * .23
    box(r, east, u, -1.89, F2 + .12, u + .17, -1.85, F2 + .98, "black", WHITE, .008, "k")
box(r, east, q0 - .08, -2.05, F2 + 1.04, q1 + .08, -1.38, F2 + 1.1, "marble", WHITE, .012), box(r, east, q0 - .06, -2.03, F2 + 1.015, q1 + .06, -1.4, F2 + 1.04, "gold", WHITE, 0, "t")
strip(r, east, q0 + .02, -1.875, F2 + .05, q1 - .02, -1.855, F2 + .08, (1, .55, .2), 0, 0, "k")
block(house, X1 - 2.05, YB - q1 - .08, F2, X1 - 1.38, YB - q0 + .08, F2 + 1.1)
for i in range(3):
    x, y = X1 - 2.5, YB - q0 - .5 - .9 * i
    g = place(x, y, F2, 90)
    turned(r, g, [(.21, 0), (.21, .02), (.03, .05), (.03, .68)], "gold", 0, 0, 0, 16), r.hoop(0, 0, .26, .17, .012, "gold", 16, 4)
    r.at, r.tint = g, (.22, .09, .03)
    r.puff(-.2, -.2, .67, .2, .2, .78, "cloth", .05, .015, False), r.puff(-.19, -.21, .8, .19, -.15, 1.02, "cloth", .03, 0, False)
    r.tint = WHITE
    block(g, -.2, -.2, 0, .2, .2, .9), spot(f"garage_stool_{i}", "sit", x, y, F2 + .78, 90)
r.cabinet(east, q0 - .3, -.45, F2, q1 + .3, 0, F2 + .92, 6, "wood", "marble")
for h in (1.5, 1.95, 2.4):                                 # lit shelves with drinks
    box(r, east, q0, -.26, F2 + h - .03, q1, 0, F2 + h, "wood", WHITE, .005, "k"), strip(r, east, q0 + .03, -.03, F2 + h, q1 - .03, -.01, F2 + h + .02, (1, .72, .4), 0, 0, "kb")
    for i in range(17):
        u = q0 + .16 + i * .155
        k = int(g_.integers(5))
        c = [(.02, .2, .1), (.5, .2, .02), (.8, .75, .6), TIGER, (.35, .02, .03)][k]
        turned(r, east, [(.036, 0), (.038, .02), (.038, .15), (.014, .2), (.014, .26), (0, .262)] if k % 2 else [(.034, 0), (.036, .13), (.03, .15), (0, .152)], "paint", u, -.13, F2 + h, 9, c)
lamp(X1 - .5, YB - 3.7, F2 + 1.4, 9, .6), lamp(X1 - .5, YB - 3.7, F2 + 2.3, 9, .6)
for i in range(3):                                         # lamps over the bar
    x, y = X1 - 1.7, YB - q0 - .5 - .9 * i
    bar(r, front(), [(x, y, C2_), (x, y, F2 + 2.16)], .006, "black", WHITE, 4), turned(r, front(x, y), [(.13, 0), (.11, .1), (.03, .17), (0, .18)], "gold", 0, 0, F2 + 2., 16), turned(r, front(x, y), [(0, 0), (.115, .001)], "light", 0, 0, F2 + 2.005, 16, (1, .75, .45))
    lamp(x, y, F2 + 1.93, 12, .1)
box(r, east, q0 - .05, -.012, F2 + 1.28, q1 + .05, 0, C2_ - .3, "black", WHITE, 0, "k")
for i in range(int(2.8 / .13)):                            # wood behind the shelves
    box(r, east, q0 + .13 * i, -.03, F2 + 1.3, q0 + .13 * i + .085, 0, C2_ - .32, "wood", WHITE, 0, "kbt")
box(r, east, 8.1, -.06, F2 + .95, 11.3, -.01, F2 + 2.35, "marble", WHITE, .01, "k"), r.panel(8.07, F2 + .92, 11.33, F2 + 2.38, "gold", .05, .025, -.06)
claws(r, east, 9.7, -.06, F2 + 1.66, 1.15, "glow", (1, .42, .1), .03), lamp(X1 - .5, YB - 9.7, F2 + 1.65, 10, .5)
# Tiger Bhai's desk at the back, looking over the room
f = place(6.3, 11.35, F2)
box(r, f, -.95, -.4, .7, .95, .4, .76, "wood", WHITE, .012), box(r, f, -.93, -.38, .67, .93, .38, .7, "gold", WHITE, 0, "t")
for s in (-1, 1):
    a, b = sorted((s * .9, s * .5))
    box(r, f, a, -.34, 0, b, .36, .67, "black", WHITE, .01, "bt")
box(r, f, -.5, -.33, .15, .5, -.3, .67, "wood", WHITE, .008, ""), claws(r, f, 0, -.33, .42, .34, "gold", WHITE, .015)
block(f, -.95, -.4, 0, .95, .4, .76)
r.table_lamp(place(5.6, 11.4, F2), .76, .75, 9), box(r, f, .2, -.18, .76, .6, .1, .775, "paint", IVORY, .003, "b")
turned(r, f, [(.05, 0), (.045, .02), (.05, .08), (.045, .08), (.04, .015), (0, .015)], "paint", .75, .1, .76, 14, TIGER)
r.chair(6.3, 12.15, 0, (.22, .09, .03), F2, 1.3), spot("garage_boss", "sit", 6.3, 12.15, F2 + .54, 0)
r.picture(north, 3., F2 + 1.75, 1.9, "coast", 0, "pictures", "gold", .07)
for u in (.95, 5.25):                                      # cup shelves beside it
    for h in (1.25, 1.75, 2.2):
        box(r, north, u - .45, -.26, F2 + h - .035, u + .45, 0, F2 + h, "wood", WHITE, .006, "k")
        for j in range(3):
            s = (.9, 1.25, 1.)[(j + int(h * 4)) % 3]
            turned(r, north, [(.055 * s, 0), (.055 * s, .03), (.015 * s, .05), (.015 * s, .1), (.055 * s, .14), (.075 * s, .24), (.068 * s, .24), (0, .16)], "gold", u - .3 + .3 * j, -.13, F2 + h, 14)
    lamp(XE + u, YB - .5, F2 + 2.4, 5, .2)
f = place(9.1, 7.05, F2, -90)                              # arcade machine
side_ = [(-.36, 0), (-.36, .78), (-.46, .95), (-.42, 1.02), (-.18, 1.12), (-.1, 1.62), (-.3, 1.72), (-.3, 1.95), (.34, 1.95), (.34, 0)]
for u, flip in ((-.34, 1), (.34, -1)):
    flat(r, f, [(u, d, h) for d, h in side_][::flip], "paint", TIGER)
for (a, b), (c, e) in zip(side_, side_[1:]):
    flat(r, f, [(-.34, a, b), (.34, a, b), (.34, c, e), (-.34, c, e)], "paint", GRAPHITE)
l_, t_, w_, h_ = SLOTS["arcade"]
flat(r, f, [(-.29, -.187, 1.14), (.29, -.187, 1.14), (.29, -.11, 1.6), (-.29, -.11, 1.6)], "screen", WHITE, [(l_ / 2048, 1 - (t_ + h_) / 2048), ((l_ + w_) / 2048, 1 - (t_ + h_) / 2048), ((l_ + w_) / 2048, 1 - t_ / 2048), (l_ / 2048, 1 - t_ / 2048)])
flat(r, f, [(-.31, -.303, 1.735), (.31, -.303, 1.735), (.31, -.303, 1.935), (-.31, -.303, 1.935)], "glow", (1, .6, .2))
words(r, f, "TIGER RACE", .14, 0, -.304, 1.785, "paint", GRAPHITE, .004)
for u in (-.16, .1):
    turned(r, f, [(.012, 0), (.012, .07), (.03, .08), (.03, .11), (0, .13)], "paint", u, -.33, 1.03, 10, RED)
for i in range(4):
    turned(r, f, [(.018, 0), (.018, .012), (0, .014)], "paint", .19 + .05 * (i % 2), -.36 + .07 * (i // 2), 1.05, 8, (HAZARD, RED)[i % 2])
block(f, -.36, -.45, 0, .36, .36, 1.95), spot("garage_arcade", "stand", 8.2, 7.05, F2, 90), lamp(8.5, 7.05, F2 + 1.5, 4, .3)
planter(r, 9.2, .85, F2, .55, .55, .5, "marble", 1.2, WHITE, True, 2), planter(r, 3.75, 12.75, F2, .5, .5, .5, "marble", 1.1, WHITE, True, 7), planter(r, 9.2, 12.75, F2, .55, .55, .5, "marble", 1.2, WHITE, True, 12)
door("workshop", "lounge", XM, LDOOR[0], XE, LDOOR[1], F2, F2 + DH), door("workshop", "lounge", XM, VIEW[0], XE, VIEW[1], F2, C2_ - .35), door("outside", "lounge", LWIN[0], 0, LWIN[1], Y0, F2 + .35, C2_ - .3)

# ================================================================== walls the player cannot walk through
walls("x", 0, Y0, -W, W, [(*b, F, BAYH) for b in BAYS] + [(*ENTRY, F, 2.75)], 0, TOPZ)
walls("x", YB, D, -W, W, [], 0, TOPZ)
walls("y", -W, X0, 0, D, [], 0, TOPZ), walls("y", X1, W, 0, D, [], 0, TOPZ)
walls("y", XM, XE, Y0, YB, [(*RDOOR, F, F + DH), (*SDOOR, F, F + DH), (*LDOOR, F2, F2 + DH), (*VIEW, F2, C2_)], 0, TOPZ)
walls("x", YM, YM + .3, XE, X1, [], 0, C1_ + .3)
block(house, -W, 0, -.5, W, D, F), block(house, XM, Y0, C1_, W, D, F2), block(house, -W, 0, C2_, W, D, TOPZ)

# ================================================================== moving parts
for i, (a, b) in enumerate(BAYS):
    high = BAYH / 5
    for k in range(5):
        p = Part(f"shutter_{i + 1}_{k + 1}")
        z0 = F + high * k
        c = (a + b) / 2
        w, h = (b - a) / 2 + .015, high - .012
        at = lambda u, d, q, c=c, z0=z0: (c + u, Y0 + .055 + d, z0 + q)
        if k == 3:                                         # a row of windows
            for j in range(6):
                u0, u1 = -w + 2 * w * j / 6, -w + 2 * w * (j + 1) / 6
                p.at = at
                p.frame(u0, 0, u1, h, .1, -.022, .022, "black", .008)
                for s in (-1, 1):
                    flat(p, at, [(u0 + .1, s * .004, .1), (u1 - .1, s * .004, .1), (u1 - .1, s * .004, h - .1), (u0 + .1, s * .004, h - .1)][::-s], "shade")
            box(p, at, -w, .021, 0, w, .023, .1, "black"), box(p, at, -w, .021, h - .1, w, .023, h, "black")
        else:
            box(p, at, -w, -.022, 0, w, .022, h, "steel", GRAPHITE, .008)
            for q in (.14, .31, .48, .65):
                box(p, at, -w + .06, -.03, q, w - .06, -.02, q + .05, "steel", (.09, .095, .105), .008, "k")
        if k == 0:
            stripes(p, at, -w, .0, w, .1, -.0315, .16, 1.), box(p, at, -w, -.025, -.03, w, .025, 0, "rubber", TYRE, 0, "")
            for s in (-1, 1):
                box(p, at, s * .35 - .09, -.05, .2, s * .35 + .09, -.03, .235, "steel", SILVER, .006, "")
        loose.append((p, (c, Y0 + .055, z0 + h / 2)))
for s, name in ((-1, "left"), (1, "right")):               # glass doors of the reception
    a, b = (ENTRY[0], 6.5) if s < 0 else (6.5, ENTRY[1])
    p = Part(f"door_{name}")
    a, b = a + (.03 if s < 0 else .006), b - (.03 if s > 0 else .006)
    p.at = front(0, .1)
    p.frame(a, F + .02, b, 2.42, .07, -.025, .025, "black", .006)
    for d, flip in ((-.004, 1), (.004, -1)):
        flat(p, front(0, .1), [(a + .07, d, F + .09), (b - .07, d, F + .09), (b - .07, d, 2.35), (a + .07, d, 2.35)][::flip], "clear")
    for u0, u1, h0, h1 in ((a, a + .07, F + .02, 2.42), (b - .07, b, F + .02, 2.42), (a + .07, b - .07, F + .02, F + .09), (a + .07, b - .07, 2.35, 2.42)):
        flat(p, front(0, .1), [(u1, .025, h0), (u0, .025, h0), (u0, .025, h1), (u1, .025, h1)], "black")
    h = 6.5 + s * .11
    for d in (-.07, .07):
        bar(p, front(0, .1), [(h, d, .75), (h, d, 1.6)], .016, "gold", WHITE, 8)
        for q in (.85, 1.5):
            bar(p, front(0, .1), [(h, 0, q), (h, d, q)], .01, "gold", WHITE, 6)
    loose.append((p, (a if s < 0 else b, .1, F)))

# ================================================================== outside
CLAD, PALE = (.055, .057, .065), (.86, .82, .74)


for level in (0, 1, 2):
    building.LOD = level
    p = Part("out")
    f = front()
    soft = .015 if level == 0 else 0
    # main walls
    holes = [(a, 0, b, BAYH, .36) for a, b in BAYS] + [(ENTRY[0], 0, ENTRY[1], 2.75, .12)] + [(a, F + .25, b, 2.75, .12) for a, b in SHOP] + [(*(LWIN[0], F2 + .35), LWIN[1], C2_ - .3, .12)]
    p.at, p.tint = f, CLAD
    p.wall(-W, 0, W, TOPZ, [(a, c, b, e, 0) for a, c, b, e, _ in holes], "plaster")
    for a, c, b, e, deep in holes:
        for q in ([(a, 0, c), (a, deep, c), (a, deep, e), (a, 0, e)], [(b, deep, c), (b, 0, c), (b, 0, e), (b, deep, e)], [(a, deep, e), (b, deep, e), (b, 0, e), (a, 0, e)]) + (([(a, 0, c), (b, 0, c), (b, deep, c), (a, deep, c)],) if c > .1 else ()):
            p.poly(q, "plaster")
    p.tint = WHITE
    for q, long, wins in ((left(-W), D, [(a, 4.2, a + 2.2, 5.7) for a in (1.6, 5.1, 8.6)]), (right(W), D, []), (back(D), 2 * W, [])):
        if True:
            u0 = -D if long == D and wins else (0 if long == D else -W)
            p.at = q
            hs = [(-b, c, -a, e, 0) for a, c, b, e in wins]
            p.tint = PALE
            p.wall(u0, 0, u0 + long, TOPZ, hs, "stone")
            p.tint = WHITE
            for a, c, b, e, _ in hs:
                if level < 2:
                    mullions(p, q, a, c, b, e, 3, (), .02, .1, .06, "black", "shade")
                else:
                    p.at = q
                    p.quad(a, c, b, e, 0, "shade")
            if long == D:                                  # dark band and a claw mark as big as a car, seen from the road
                p.at, p.tint = q, CLAD
                p.quad(u0 + .02, .5, u0 + long - .02, 3.9, -.012, "plaster")
                p.tint = WHITE
                box(p, q, u0 + .02, -.05, 3.9, u0 + long - .02, 0, 3.98, "paint", TIGER, 0, "k")
                claws(p, q, u0 + 2.3, -.012, 2.2, 2.6, "paint", TIGER, .05)
                words(p, q, "TIGER BHAI'S", 1.5, u0 + 8.2, -.012, 2.35, "paint", IVORY, .05 if level == 0 else 0, "CENTER", 1), words(p, q, "GARAGE", 1.5, u0 + 8.2, -.012, 1.05, "paint", TIGER, .05 if level == 0 else 0, "CENTER", 1)
            if level < 2:
                for k in range(6) if long != D else ():                         # upright bands and a plinth
                    u = u0 + long * k / 5
                    a, b = max(u0, u - .18), min(u0 + long, u + .18)
                    if not any(a < h[2] and b > h[0] for h in hs):
                        box(p, q, a, -.07, .5, b, 0, TOPZ - .1, "trim", WHITE, soft, "kbt")
                box(p, q, u0, -.1, 0, u0 + long, 0, .5, "marble", WHITE, soft, "kb")
    # fins over the workshop doors, warm wood under the canopy
    if level < 2:
        gap = .2 if level == 0 else .4
        for i in range(int((3.3 + W) / gap)):
            u = -W + .1 + gap * i
            box(p, f, u, -.09, BAYH + .52, u + gap * .4, 0, TOPZ - .32, "black", WHITE, 0, "ktb")
        for i in range(int(5.9 / (.16 if level == 0 else .32))):          # wood between shop window and lounge window
            q = .16 if level == 0 else .32
            u = 3.6 + q * i
            box(p, f, u, -.05, 2.95, u + q * .68, 0, F2 + .22, "wood", WHITE, 0, "ktb")
    # the pale frame that wraps the lounge, and the canopy
    for a, b, c, e, m in ((3.3, F2 + .2 - .0, 9.98, F2 + .34, "stone"), (3.3, C2_ - .28, 9.98, C2_ - .1, "stone")):
        box(p, f, a, -1.05, b, c, 0, e, m, PALE, soft, "k")
    for a in (3.3, 9.8):
        box(p, f, a, -1.05, F2 + .34, a + .18, 0, C2_ - .28, "stone", PALE, soft, "ktb")
    box(p, f, 3.27, -1.08, F2 + .25, 10., -1.05, F2 + .29, "gold", WHITE, 0, "k")
    box(p, f, -W - .05, -1.5, BAYH + .22, 3.1, 0, BAYH + .5, "black", WHITE, soft, "k"), box(p, f, -W - .07, -1.53, BAYH + .33, 3.12, -1.5, BAYH + .37, "gold", WHITE, 0, "k")
    strip(p, f, -W + .2, -1.4, BAYH + .205, 2.9, -1.3, BAYH + .22, (1, .5, .18), 0, 0, "tk"), strip(p, f, 3.55, -.95, F2 + .185, 9.75, -.87, F2 + .2, (1, .8, .55), 0, 0, "tk")
    # piers of black marble between the doors
    for a, b in ((-W, -9.05), (-4.25, -3.25), (1.55, 3.3)):
        box(p, f, a, -.16, 0, b, 0, BAYH + .22, "marble", WHITE, soft, "kbt")
        if level < 2:
            for u in (a + .05, b - .09):
                box(p, f, u, -.18, .3, u + .04, -.16, BAYH + .1, "gold", WHITE, 0, "k")
    if level < 2:
        stripes(p, f, -4.25, 0, -3.25, .55, -.165, .2, .7), stripes(p, f, 1.55, 0, 3.3, .55, -.165, .2, .7), stripes(p, f, -W, 0, -9.05, .55, -.165, .2, .7)
        claws(p, f, 2.42, -.16, 2.5, 1.15, "paint", TIGER, .05)
        for u in (-3.75,):                                 # wall lamps
            box(p, f, u - .06, -.3, 2.4, u + .06, -.16, 3., "black", WHITE, soft, "k"), strip(p, f, u - .04, -.305, 2.45, u + .04, -.3, 2.95, (1, .75, .45), 0, 0, "k")
    # name on the front
    words(p, f, "TIGER BHAI'S", 1.75, -6.0, -.22, BAYH + .98, "gold", WHITE, .16 if level < 2 else 0), words(p, f, "GARAGE", 1.75, -.55, -.22, BAYH + .98, "paint", TIGER, .16 if level < 2 else 0)
    box(p, f, -8.9, -.1, BAYH + .78, 1.1, -.05, BAYH + .84, "steel", GRAPHITE, 0, "k")
    strip(p, f, -8.95, -.13, BAYH + .8, 1.15, -.1, BAYH + .83, (1, .45, .12), 0, 0, "k")
    # windows of reception and lounge
    if level < 2:
        for a, b in SHOP:
            mullions(p, front(0, .06), a, F + .25, b, 2.75, 1, (2.42,), 0, .08, .06)
        mullions(p, front(0, .06), ENTRY[0], 2.42, ENTRY[1], 2.75, 1, (), 0, .08, .05), mullions(p, front(0, .06), *(LWIN[0], F2 + .35), LWIN[1], C2_ - .3, 5, (), 0, .08, .06)
    # roof
    box(p, f, -W, 0, TOPZ, W, .3, TOPZ + .45, "stone", PALE, soft, "b"), box(p, f, -W, D - .3, TOPZ, W, D, TOPZ + .45, "stone", PALE, soft, "b")
    for a in (-W, W - .3):
        box(p, f, a, .3, TOPZ, a + .3, D - .3, TOPZ + .45, "stone", PALE, soft, "bfk")
    box(p, f, -W - .06, -.06, TOPZ + .45, W + .06, .36, TOPZ + .52, "black", WHITE, 0, ""), box(p, f, -W - .06, D - .36, TOPZ + .45, W + .06, D + .06, TOPZ + .52, "black", WHITE, 0, "")
    for a in (-W - .06, W - .36):
        box(p, f, a, .36, TOPZ + .45, a + .42, D - .36, TOPZ + .52, "black", WHITE, 0, "fk")
    floor(p, -W, 0, W, D, TOPZ + .05, "rubber", (.4, .39, .37))
    if level < 2:
        for x, y in ((-6.5, 9.), (-3.9, 9.), (6.2, 8.5)):   # air conditioners
            g = front(x, y)
            box(p, g, -.6, -.45, TOPZ + .15, .6, .45, TOPZ + 1.05, "steel", (.62, .63, .64), soft, "b")
            turned(p, g, [(.36, 0), (.36, .05), (.32, .05), (.32, .01), (0, .01)], "black", 0, 0, TOPZ + 1.05, 18)
        for x in (7.8, 8.95):                              # the two black water tanks every roof here has
            turned(p, front(x, 11.6), [(.52, 0), (.52, .3), (.55, .33), (.52, .36), (.52, .7), (.55, .73), (.52, .76), (.52, 1.05), (.3, 1.25), (.2, 1.27), (.2, 1.33), (0, 1.33)], "rubber", 0, 0, TOPZ + .3, 20, (.03, .03, .035))
        turned(p, front(1.2, 11.5), [(.2, 0), (.2, .55), (.34, .6), (.34, .68), (0, .85)], "steel", 0, 0, TOPZ + .05, 14, SILVER)
    # forecourt
    ap = .02
    floor(p, -W - 2.2, -7.2, W + 1.6, .36, ap, "rubber", (.3, .3, .31))
    for q in ([(-W - 2.2, -7.2, -.3), (W + 1.6, -7.2, -.3), (W + 1.6, -7.2, ap), (-W - 2.2, -7.2, ap)],):
        flat(p, f, q, "rubber", (.3, .3, .31))
    if level < 2:
        for a, b in BAYS:
            for x in (a, b - .1):
                floor(p, x, -5.6, x + .1, -.2, ap + .006, "paint", IVORY)
            c = (a + b) / 2                                # arrow into the bay
            p.at = lambda u, d, h: (u, h, ap + .008)
            p.tint = IVORY
            p.poly([(c - .14, 0, -4.6), (c + .14, 0, -4.6), (c + .14, 0, -3.1), (c - .14, 0, -3.1)], "paint"), p.poly([(c - .42, 0, -3.1), (c + .42, 0, -3.1), (c, 0, -2.3)], "paint")
            p.tint = WHITE
        for i in range(12):                                # paved path to the shop door
            floor(p, 5.3, -.25 - .57 * (i + 1) + .05, 7.7, -.25 - .57 * i, ap + .012, "stone", (.95, .9, .82))
        for k, (x, y) in enumerate(((4.35, -.75), (8.65, -.75))):
            planter(p, x, y, ap, 1.5, .6, .55, "marble", .85, WHITE, level == 0, 20 + k)
        g = front(-W - 1.2, -.9)                           # tyres painted in stripes and drums as at every good garage
        for k, t in enumerate(((TIGER), (IVORY), (TIGER), (IVORY))):
            q = .33
            turned(p, g, [(q * .55, 0), (q * .8, 0), (q, .04), (q, .19), (q * .8, .23), (q * .55, .23), (q * .5, .12), (q * .55, 0)], "rubber", 0, 0, ap + .235 * k, 18, t)
        block(place(-W - 1.2, -.9, 0), -.34, -.34, 0, .34, .34, .95) if level == 0 else None
    # sign at the road
    g = front(W + .55, -5.6)
    box(p, g, -.75, -.16, 0, .75, .16, .3, "marble", WHITE, soft, "b"), box(p, g, -.6, -.1, .3, .6, .1, 4.6, "black", WHITE, soft, "b")
    for s, h in ((1, front(W + .55, -5.7)), (-1, lambda u, d, z: (W + .55 - u, -5.5 - d, z))):
        claws(p, h, 0, 0, 3.85, .95, "paint", TIGER, .04)
        for t, z, c in (("REPAIR", 2.55, IVORY), ("TYRES", 2.05, IVORY), ("OPEN 24 H", 1.05, HAZARD)):
            words(p, h, t, .42 if len(t) < 8 else .32, 0, 0, z, "paint", c, .03 if level == 0 else 0)
        strip(p, h, -.62, -.015, .5, -.57, .0, 4.5, (1, .45, .12), 0, 0, "k"), strip(p, h, .57, -.015, .5, .62, .0, 4.5, (1, .45, .12), 0, 0, "k")
    if level == 0:
        block(place(W + .55, -5.6, 0), -.75, -.16, 0, .75, .16, 4.6)
    outside.append((level, p))
building.LOD = 0

# dark glass behind the windows, for when the rooms are switched off far away
p = Part("shade_windows")
for a, c, b, e in [(x, F + .25, y, 2.75) for x, y in SHOP] + [(*ENTRY[:1], F, ENTRY[1], 2.75), (LWIN[0], F2 + .35, LWIN[1], C2_ - .3)]:
    p.at = front(0, .3)
    p.quad(a, c, b, e, 0, "shade")
loose.append((p, (6.5, .3, 0)))

save_town(inside, outside, loose, OUT, "garage")
