"""Builds the Royal Auction House: one grand hall with a stage, a turning table, a balcony and carved gold chairs.

Usage: python build_auction.py OUT_DIR
Writes auction.blend, auction.json and lamps_blender.json. The antiques and moving stage parts are in build_auction_props.py.
Needs: pip install bpy numpy
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from town_kit import *  # noqa: E402,F403
import building  # noqa: E402
from building import back, emblem, left, right  # noqa: E402
from mansion_room import house  # noqa: E402
from auction_parts import *  # noqa: E402,F403

OUT = os.path.abspath(sys.argv[-1])
os.makedirs(OUT, exist_ok=True)
W, D, F, C, ROOF = 11.2, 24.2, .2, 8.2, 8.9                # half width, depth, floor, ceiling, roof
X, Y0, Y1 = 10.8, .4, 23.8                                 # the hall inside the walls
STAGE, FRONT, OPEN, ARCH = 1.05, 15.6, 7.1, 6.9            # stage floor, its edge, half the opening, top of the opening
DOORW, DOORH = 1.35, 3.35
BALC, BALY = 4.5, 4.4                                      # balcony floor and how far it reaches into the hall
CARPET_ = 1.3
inside, outside, loose = [], [], []

# ================================================================== the hall
r = Room("auctionhall", rect(-X, Y0, X, Y1), F, C, DEEP, [(3, -DOORW, DOORW, F, F + DOORH, "frame", .4)])
inside.append(r)
west, north, east, south = [r.side(i)[0] for i in range(4)]
long = Y1 - Y0
S = lambda x: X - x                                        # along the south wall

# floor: black and cream marble with gold lines, carpet up the middle
slabs(r, -X + .5, Y0 + .5, X - .5, FRONT, F, 1.18, (.5, .41, .3), .004, 77, .09)
nx, ny = round((2 * X - 1) / 1.18), round((FRONT - Y0 - .5) / 1.18)
r.at = lambda u, d, v: (u, v, F + .002 - d)
for i in range(1, nx):                                     # black diamonds where four slabs meet
    for k in range(1, ny):
        x, y = -X + .5 + (2 * X - 1) * i / nx, Y0 + .5 + (FRONT - Y0 - .5) * k / ny
        if abs(x) > CARPET_ or y > 9.7:
            r.poly([(x - .2, 0, y), (x, 0, y - .2), (x + .2, 0, y), (x, 0, y + .2)], "marble")
for a, b, c, d in ((-X, Y0, X, Y0 + .5), (-X, Y0 + .5, -X + .5, FRONT), (X - .5, Y0 + .5, X, FRONT)):
    floor(r, a, b, c, d, F, "marble")
for a, b, c, d in ((-X + .5, Y0 + .5, X - .5, Y0 + .53), (-X + .5, Y0 + .5, -X + .53, FRONT), (X - .53, Y0 + .5, X - .5, FRONT)):
    floor(r, a, b, c, d, F + .002, "gold")
CARPET = 1.25
box(r, front(), -CARPET, Y0, F, CARPET, 9.6, F + .018, "cloth", CRIMSON, 0, "bf")
for s in (-1, 1):
    a, b = sorted((s * (CARPET - .2), s * (CARPET - .12)))
    floor(r, a, Y0, b, 9.6, F + .02, "cloth", GOLDCLOTH)
    a, b = sorted((s * (CARPET - .09), s * (CARPET - .07)))
    floor(r, a, Y0, b, 9.6, F + .02, "cloth", GOLDCLOTH)
for i in range(16):                                        # woven diamonds along the middle
    y = Y0 + .55 + .57 * i
    for q, t in ((.2, GOLDCLOTH), (.165, CRIMSON), (.07, GOLDCLOTH)):
        r.at, r.tint = (lambda u, d, v: (u, v, F + .0205 + (.2 - q) * .004 - d)), t
        r.poly([(-q, 0, y), (0, 0, y - q), (q, 0, y), (0, 0, y + q)], "cloth")
r.tint = WHITE

# walls: walnut below, deep green above with gold frames, black fluted columns between
for at, length, holes in ((west, long, []), (east, long, []), (south, 2 * X, [(S(DOORW) - .0, S(-DOORW), F, F + DOORH)])):
    r.at, r.tint = at, DEEP
    r.wall(0, F, length, C, [(a, lo, b, hi, 0) for a, b, lo, hi in holes], "plaster")
    r.tint = WHITE
at = north
r.at, r.tint = at, (.012, .012, .014)
r.wall(0, STAGE, 2 * X, C, [], "plaster")
r.at, r.tint = south, WHITE
frame3(r, south, S(DOORW) - .28, F, S(-DOORW) + .28, F + DOORH + .28, .26, "wood", GILT)
for a, b in ((0, S(DOORW) - .3), (S(-DOORW) + .3, 2 * X)):
    wainscot(r, south, a, b, F, 1.45, 3)

COLS = [.9, 4.9, 8.3, 11.7, 15.1]                          # y of the columns on the long walls
for at, sx in ((west, -1), (east, 1)):
    k = lambda y: (y - Y0) if sx < 0 else (Y1 - y)
    for a, b in zip(COLS, COLS[1:]):
        p, q = sorted((k(a + .38), k(b - .38)))
        wainscot(r, at, p, q, F, 1.45, 2)
        m = (p + q) / 2
        if a > 4:                                          # niche with a stand for the things Sheru has won
            niche(r, at, m, 1.0, F + 1.62, 3.9, .02)
        elif a < 4:
            r.at = at
        # upper wall: a tall gold frame with a damask of raised gold leaves
        frame3(r, at, p + .22, 5.35, q - .22, 7.35, .1, "gold", WHITE)
        damask(r, at, p + .34, 5.47, q - .34, 7.23, .005)
    for y in COLS:
        fluted(r, sx * (X - .16), y, F, C - .62, .3)
        block(place(sx * (X - .16), y, 0), -.42, -.42, F, .42, .42, C)
        r.at = at
        sconce2(r, at, k(y), 3.0, -.52)
    # stands for his things: two metres apart from the columns, each with a light from above
stands = []
for sx in (-1, 1):
    for a, b in zip(COLS[1:], COLS[2:]):
        y = (a + b) / 2
        plinth(r, place(sx * (X - .62), y, F, -90 * sx), .46)
        block(place(sx * (X - .62), y, F), -.47, -.47, 0, .47, .47, .62)
        spot(f"auction_stand_{len(stands)}", "stand", sx * (X - .62), y, F + .62, -90 * sx)
        lamp(sx * (X - 1.0), y, F + 3.6, 34, .12)
        stands.append(y)

# skirting beam and cornice around the hall
for z, big in ((4.62, .55), (C - .62, 1.)):
    for p in ([(-X, FRONT), (-X, BALY if z < 5 else Y0), *([] if z < 5 else [(X, Y0)])],):
        pass
cornice3(r, [(-X, FRONT), (-X, Y0), (X, Y0), (X, FRONT)][::-1], C - .62, 1.)

# ceiling: coffers of walnut and gold with hidden light, a round dome in the middle
coffers(r, -X, Y0, X, FRONT, C, 6, 4)

# chandeliers
for x, y, s in ((0, 9.4, 1.35), (-6.1, 6.1, .8), (6.1, 6.1, .8), (-6.1, 12.3, .8), (6.1, 12.3, .8)):
    chandelier3(r, x, y, C - .1, 1.75 if s > 1 else 1.45, s)
    lamp(x, y, C - (1.9 if s > 1 else 1.7), 420 if s > 1 else 170, .7 * s)

# balcony over the way in
box(r, front(), -X, Y0, BALC - .35, X, BALY, BALC, "plaster", IVORY, 0, "kfb"), ceiling(r, -X, Y0, X, BALY, BALC - .35, "plaster", IVORY)
for i in range(7):
    x = -X + 2 * X * (i + .5) / 7
    ring3(r, front(x, 2.4), BALC - .36, .34, .035, "gold"), turned(r, front(x, 2.4), [(0, -.01), (.3, -.01), (.3, 0)], "light", 0, 0, BALC - .352, 16)
    lamp(x, 2.4, BALC - .7, 26, .25)
at = front(0, BALY)
r.mould([(0, BALC - .5), (.12, BALC - .46), (.14, BALC - .36), (.06, BALC - .3), (.08, BALC + .0), (.2, BALC + .1), (.2, BALC + .17), (0, BALC + .17)], [(X, BALY), (-X, BALY)][::-1], "wood")
for i in range(9):                                         # gold swags on the front of the balcony
    swag(r, at, -X + 2 * X * (i + .5) / 9, BALC - .12, 1.0, .2, -.1)
baluster_rail(r, (-X, BALY - .06, BALC + .17), (X, BALY - .06, BALC + .17), .19)
for sx in (-1, 1):
    for x in (3.6, 7.4):
        fluted(r, sx * x, BALY - .25, F, BALC - .45, .17, 12)
        block(place(sx * x, BALY - .25, 0), -.24, -.24, F, .24, .24, BALC - .4)

# ================================================================== stage
steps = [(-X, FRONT), (-6.6, FRONT), (-6.2, FRONT - .55), (6.2, FRONT - .55), (6.6, FRONT), (X, FRONT)]
outline = [*steps, (X, Y1), (-X, Y1)]
planks(r, -X, FRONT - .55, X, Y1, STAGE, (.17, .075, .035), .16, 2.4, "x", 9)
r.at = front()
r.mould([(0, F), (.02, F), (.02, F + .1), (-.02, F + .14), (-.02, STAGE - .2), (.03, STAGE - .15), (.05, STAGE - .04), (.05, STAGE), (0, STAGE)], steps, "wood")
r.mould([(.022, F + .1), (.03, F + .1), (.03, F + .13), (.0, F + .13)], steps, "gold")
r.mould([(.05, STAGE - .05), (.062, STAGE - .05), (.062, STAGE + .006), (.0, STAGE + .006)], steps, "gold")
for i in range(9):                                         # carved panels on the stage front
    x = -5.6 + 1.4 * i
    frame3(r, front(0, FRONT - .55), x - .58, F + .2, x + .58, STAGE - .24, .04, "gold", WHITE)
    if i % 2 == 0 and i != 4:
        rosette(r, front(0, FRONT - .55), x, (F + STAGE) / 2 - .02, .12)
emblem(r_at(r, front(0, FRONT - .55)), .3, 0, .012, (F + STAGE) / 2 - .03, .03)
for i in range(19):                                        # footlights in gold shells
    x = -5.7 + 11.4 * i / 18
    shell3(r, front(x, FRONT - .4), 0, 0, STAGE, .1)
    if i % 3 == 0:
        lamp(x, FRONT - .15, STAGE + .22, 26, .1)
block(house, -6.4, FRONT - .55, 0, 6.4, FRONT, STAGE), block(house, -X, FRONT, 0, X, Y1, STAGE)
# two small stairs up to the stage
for sx in (-1, 1):
    for i in range(3):
        a, b = sorted((sx * 7.4, sx * 9.0))
        box(r, front(), a, FRONT - .32 * (3 - i), F, b, FRONT - .32 * (2 - i), F + .2125 * (i + 1), "wood", WHITE, .008, "bk")
        box(r, front(), a + .2, FRONT - .32 * (3 - i) - .004, F + .2125 * i, b - .2, FRONT - .32 * (2 - i), F + .2125 * (i + 1) + .006, "cloth", CRIMSON, 0, "bk")
    ramps.append({"from": unity(sx * 8.2, FRONT - 1.0, F), "to": unity(sx * 8.2, FRONT, STAGE), "width": 1.6})

# proscenium: a carved gold frame around the opening
r.at, r.tint = front(0, FRONT + .25), WALNUT_
top = lambda t: ARCH - .75 * (2 * t - 1) ** 2 * (1 if abs(2 * t - 1) < 1 else 1)
n = 24
arc = [(-OPEN + 2 * OPEN * i / n, ARCH - .9 * abs(2 * i / n - 1) ** 2.6) for i in range(n + 1)]
r.tint = DEEP
r.quad(-X, STAGE, -OPEN, C, 0, "plaster"), r.quad(OPEN, STAGE, X, C, 0, "plaster")
for (a, b), (c, d) in zip(arc, arc[1:]):
    r.poly([(a, 0, b), (c, 0, d), (c, 0, C), (a, 0, C)], "plaster")
r.tint = WHITE
path = [(-OPEN, STAGE), *arc, (OPEN, STAGE)]
border3(r, front(0, FRONT + .25), path, .62)
for sx in (-1, 1):                                         # big columns beside the stage
    fluted(r, sx * (OPEN + 1.35), FRONT + .05, STAGE, C - .62, .36, 20)
    fluted(r, sx * (X - .45), FRONT + .05, STAGE, C - .62, .3, 16)
cornice3(r, [(-X, FRONT + .2), (X, FRONT + .2)], C - .62, 1.)
r.at = front(0, FRONT - .02)                              # the crown of the arch
emblem(r, .95, 0, 0, ARCH + .34, .12)
for sx in (-1, 1):
    laurel(r, front(0, FRONT + .02), sx * .95, ARCH + .12, sx, 1.5)

# behind the curtain: a black wall, a gold sun with the lion in the middle, velvet wings at the sides
at = front(0, Y1 - .12)
for i in range(48):
    a, b = tau * i / 48 + .02, tau * (i + 1) / 48 - .02
    m, q = (a + b) / 2, (2.95 if i % 2 else 2.45)
    p = lambda ang, rad, d: (rad * math.sin(ang), d, STAGE + 3.55 + rad * math.cos(ang))
    for e in (((a, 1.42), (m, q)), ((m, q), (b, 1.42))):
        (a0, r0), (a1, r1) = e
        f = [p(a0, r0, .1 if r0 < 2 else .06), p(a1, r1, .06 if r1 > 2 else .1), p(m, 1.42, -.02)]
        flat(r, at, f[::-1], "gold")
turned(r, at, [(0, 0), (1.34, 0), (1.38, .03), (1.44, .02), (1.5, .08)][::-1], "marble", 0, .0, STAGE + 3.55, 48, WHITE, "d")
turned(r, at, [(1.36, .02), (1.4, -.03), (1.46, -.03), (1.5, .02)], "gold", 0, 0, STAGE + 3.55, 48, WHITE, "d")
r.at = at
emblem(r, 1.9, 0, -.02, STAGE + 3.5, .1)
for i in range(3):
    lamp(-2.4 + 2.4 * i, Y1 - 1.5, STAGE + .5, 60, .3)
for sx in (-1, 1):
    for k, (x, y, w) in enumerate(((6.7, FRONT + 2.2, 2.4), (6.2, FRONT + 4.6, 2.2), (5.7, FRONT + 7.2, 2.2))):
        drape(r, place(sx * x, y, 0, 0), -w / 2, w / 2, STAGE, ARCH + .9, .13, 9, CRIMSON if k % 2 == 0 else (.2, .008, .018))
drape(r, front(0, Y1 - .2), -X, -3.3, STAGE, ARCH + 1., .09, 22, (.2, .008, .018)), drape(r, front(0, Y1 - .2), 3.3, X, STAGE, ARCH + 1., .09, 22, (.2, .008, .018))
valance(r, front(0, FRONT + .55), -OPEN, OPEN, ARCH + .5, 1.15, 7)
for x in (-4, 0, 4):                                       # row of stage lamps
    turned(r, front(x, FRONT + 1.2), [(.05, .3), (.11, .22), (.14, 0)], "black", 0, 0, C - .75, 12), turned(r, front(x, FRONT + 1.2), [(0, 0), (.13, 0)], "light", 0, 0, C - .74, 12)
    lamp(x, FRONT + 1.7, C - 1.1, 230, .25)
ceiling(r, -X, FRONT, X, Y1, C, "plaster", (.02, .02, .025))
# the ring around the turning table
turned(r, front(0, 19.5), [(2.92, .0), (2.92, .035), (3.06, .035), (3.1, .0)], "gold", 0, 0, STAGE, 64)

# ================================================================== seats
for sx in (-1, 1):                                         # rows for the guests
    for row, y in enumerate((8.95, 7.55, 6.15)):
        for i in range(5):
            x = sx * (2.15 + .92 * i)
            lean = sx * (6 + 2.6 * i)
            y_ = y + .07 * i * i * .5
            gilt_chair(r, place(x, y_, F, 180 + lean), CRIMSON if (row + i) % 2 == 0 else CRIMSON)
            spot(f"auction_guest_{'lr'[sx > 0]}{row}{i}", "guest", x, y_, F, 180 + lean)
        block(house, *sorted((sx * 1.8, sx * (2.5 + .92 * 4)))[:1], y - .25, F, sorted((sx * 1.8, sx * (2.5 + .92 * 4)))[1], y + .45, F + .9)
for name, x, y, lean in (("tiger", 3.35, 12.3, 12), ("panther", 5.75, 11.65, 20), ("kaal", -3.35, 12.3, -12), ("vip", -5.75, 11.65, -20)):
    wing_chair(r, place(x, y, F, 180 + lean), {"tiger": EMERALD_, "panther": (.02, .035, .09), "kaal": (.16, .008, .014), "vip": (.3, .19, .07)}[name])
    block(place(x, y, F, 180 + lean), -.45, -.45, 0, .45, .48, 1.2)
    spot("auction_" + name, "rival", x, y, F, 180 + lean)
    s = 1 if x > 0 else -1
    side_table3(r, place(x - s * .78, y + .12, F))
r.at = front()                                            # Sheru's place: a round step of black marble with a gold lion chair
turned(r, front(0, 11.7), [(1.42, 0), (1.42, .1), (1.38, .14), (0, .14)], "marble", 0, 0, F, 56)
ring3(r, front(0, 11.7), F + .143, 1.3, .012, "gold", 56), ring3(r, front(0, 11.7), F + .02, 1.425, .014, "gold", 56)
lion_chair(r, place(0, 11.75, F + .14, 180))
spot("auction_sheru", "sheru", 0, 11.75, F + .14, 180)
block(place(0, 11.75, F, 180), -.56, -.52, 0, .56, .56, 1.6)
rope_line(r, [(-1.75, 1.6, F), (-1.75, 3.0, F), (-1.75, 4.2, F)]), rope_line(r, [(1.75, 1.6, F), (1.75, 3.0, F), (1.75, 4.2, F)])
door("outside", "auctionhall", -DOORW, 0, DOORW, Y0, F, F + DOORH)

# ================================================================== walls for the player
walls("x", 0, Y0, -W, W, [(-DOORW, DOORW, F, F + DOORH)], 0, ROOF)
walls("x", Y1, D, -W, W, [], 0, ROOF), walls("y", -W, -X, 0, D, [], 0, ROOF), walls("y", X, W, 0, D, [], 0, ROOF)
block(house, -W, -3.4, -.5, W, D, F), block(house, -W, 0, C, W, D, ROOF)
for i in range(1):
    block(house, -5.2, -3.8, -.3, 5.2, -3.4, .1)

# ================================================================== doors
for s, name in ((-1, "left"), (1, "right")):
    a, b = (-DOORW + .02, -.005) if s < 0 else (.005, DOORW - .02)
    p = Part(f"door_{name}")
    at = front(0, .2)
    box(p, at, a, -.045, F + .015, b, .045, F + DOORH - .02, "wood", WHITE, .012, "")
    for turn_, g in ((1, at), (-1, lambda u, d, z: at(u, -d, z))):
        for z0, z1 in ((F + .18, F + 1.0), (F + 1.2, F + 2.95)):
            p.at, p.tint = g, WHITE
            n0 = len(p.f)
            p.panel(a + .14, z0, b - .14, z1, "gold", .05, .03, -.046)
            if turn_ < 0:
                p.f[n0:] = [f[::-1] for f in p.f[n0:]]
        h = (b - .16) if s < 0 else (a + .16)
        bar(p, g, [(h, -.05, F + 1.02), (h, -.13, F + 1.06), (h, -.13, F + 1.5), (h, -.05, F + 1.54)], .02, "gold", WHITE, 8)
    q = Part("tmp")
    emblem_mid = ((a + b) / 2, F + 2.05)
    p.at, p.tint = at, WHITE
    emblem(p, .42, emblem_mid[0], -.05, emblem_mid[1], .02)
    loose.append((p, (a if s < 0 else b, .2, F)))

# ================================================================== outside
for level in (0, 1, 2):
    building.LOD = level
    p = Part("out")
    f = front()
    soft = 0
    WALL = (.86, .78, .64)
    # walls with tall flat pillars
    holes = [(-DOORW, F - .3, DOORW, F + DOORH, .2)]
    p.at, p.tint = f, WHITE
    p.wall(-W, 0, W, ROOF, holes, "stone")
    for q_, u0, u1 in ((left(-W), -D, 0), (right(W), 0, D), (back(D), -W, W)):
        p.at = q_
        p.quad(u0, 0, u1, ROOF, 0, "stone")
        n = max(2, round((u1 - u0) / 3.4))
        for i in range(n + 1):
            u = u0 + (u1 - u0) * i / n
            a, b = max(u0, u - .35), min(u1, u + .35)
            box(p, q_, a, -.16, 0, b, 0, ROOF - .75, "stone", WHITE, 0, "kbt")
            if level < 2:
                box(p, q_, a + .05, -.2, ROOF - 1.05, b - .05, 0, ROOF - .75, "gold", WHITE, 0, "k")
        if level < 2:
            for i in range(n):
                a, b = u0 + (u1 - u0) * i / n + .75, u0 + (u1 - u0) * (i + 1) / n - .75
                box(p, q_, a, -.03, 1.3, b, 0, 6.6, "marble", WHITE, 0, "k")
                p.at = q_
                p.panel(a - .06, 1.24, b + .06, 6.66, "gold", .07, .04, 0)
                for k in range(1, 4):
                    box(p, q_, a + (b - a) * k / 4 - .02, -.05, 1.3, a + (b - a) * k / 4 + .02, 0, 6.6, "gold", WHITE, 0, "ktb")
                if level == 0:
                    rosette(p, q_, (a + b) / 2, 7.25, .26)
    for s in (-1, 1):                                      # the front beside the portico: flat pillars, and black marble in gold frames
        for x in (6.35, 8.65, 10.85):
            box(p, f, s * x - .33, -.16, 0, s * x + .33, 0, ROOF - .75, "stone", WHITE, 0, "kbt")
            if level < 2:
                box(p, f, s * x - .28, -.2, ROOF - 1.05, s * x + .28, 0, ROOF - .75, "gold", WHITE, 0, "k")
        if level < 2:
            for x in (7.5, 9.75):
                a, b = s * x - .62, s * x + .62
                box(p, f, a, -.03, 1.3, b, 0, 6.6, "marble", WHITE, 0, "k")
                p.at = f
                p.panel(a - .06, 1.24, b + .06, 6.66, "gold", .07, .04, 0)
                emblem(p, .62, s * x, -.03, 4.6, .05)
                for z in (2.2, 2.6, 3.0):
                    box(p, f, a + .1, -.05, z, b - .1, 0, z + .04, "gold", WHITE, 0, "k")
                rosette(p, f, s * x, 7.25, .26)
    if level < 2:                                          # light behind the name and under the lion
        box(p, f, -4.2, -.5, 5.6, 4.2, -.4, 5.66, "glow", (1, .78, .45), 0, "b"), box(p, f, -4.2, -2.2, 5.6, 4.2, -2.12, 5.66, "glow", (1, .78, .45), 0, "b")
    # stepped crown of the house
    for k, (inset, z0, z1) in enumerate(((-.28, ROOF - .1, ROOF + .3), (.0, ROOF + .3, ROOF + .62), (.35, ROOF + .62, ROOF + .85))):
        box(p, f, -W + inset, inset, z0, W - inset, D - inset, z1, "trim", WHITE, 0, "b")
        if level < 2:
            box(p, f, -W + inset - .02, inset - .02, z0 + .05, W - inset + .02, D - inset + .02, z0 + .11, "gold", WHITE, 0, "tb")
    # portico: four fluted gold columns, a stepped canopy with bulbs, the name above
    for x in (-5.0, -2.35, 2.35, 5.0):
        if level < 2:
            fluted(p, x, -2.75, F, 4.7, .3, (20, 8, 6)[level], "gold")
        else:
            turned(p, f, [(.32, 0), (.32, 4.5)], "gold", x, -2.75, F, 6)
        if level == 0:
            block(place(x, -2.75, 0), -.36, -.36, 0, .36, .36, 4.7)
    box(p, f, -5.8, -3.35, 4.7, 5.8, 0, 5.25, "marble", WHITE, soft, "k"), box(p, f, -5.86, -3.41, 4.78, 5.86, 0, 4.86, "gold", WHITE, 0, "k"), box(p, f, -5.86, -3.41, 5.1, 5.86, 0, 5.18, "gold", WHITE, 0, "k")
    ceiling(p, -5.6, -3.2, 5.6, -.02, 4.69, "trim", WHITE)
    box(p, f, -4.4, -2.7, 5.25, 4.4, 0, 5.6, "marble", WHITE, soft, "k"), box(p, f, -4.46, -2.76, 5.5, 4.46, 0, 5.56, "gold", WHITE, 0, "k")
    if level < 2:
        n = 29 if level == 0 else 11
        for i in range(n):
            x = -5.6 + 11.2 * i / (n - 1)
            turned(p, front(x, -3.42), [(0, -.055), (.04, -.035), (.05, 0), (.035, .04), (0, .05)], "glow", 0, 0, 4.98, 6 if level == 0 else 4, (1, .76, .42), "d")
        for i in range(5):
            lamp(-4.4 + 2.2 * i, -1.7, 4.3, 40, .25) if level == 0 else None
            turned(p, front(-4.4 + 2.2 * i, -1.7), [(0, -.02), (.2, -.02), (.24, 0)], "glow", 0, 0, 4.68, 12, (1, .82, .55))
    words(p, f, "ROYAL AUCTION", 1.25 if level < 2 else 1.25, 0, -2.4, 5.78, "gold", WHITE, .16 if level < 2 else 0)
    for x in (-3.6, 3.6):
        box(p, f, x - .05, -2.42, 5.6, x + .05, -2.3, 5.8, "black", WHITE, 0, "b")
    if level < 2:
        p.at, p.tint = front(0, 0), WHITE
        for i in range(24):
            a, b = math.pi * i / 24 - math.pi / 2, math.pi * (i + 1) / 24 - math.pi / 2
            q_, z = (1.75 if i % 2 else 1.45), 7.55
            flat(p, f, [(.9 * math.sin(a), -.06, z + .9 * math.cos(a)), (.9 * math.sin(b), -.06, z + .9 * math.cos(b)), (q_ * math.sin((a + b) / 2), -.03, z + q_ * math.cos((a + b) / 2))][::-1], "gold")
        p.at = f
        emblem(p, 1.1, 0, -.03, 7.65, .12)
    # terrace, steps, red carpet with gold posts and ropes
    if level < 2:
        slabs(p, -W, -3.4, W, 0, F, 1.1 if level == 0 else 2.6, (.62, .55, .44), .006, 21, .07)
    else:
        floor(p, -W, -3.4, W, 0, F, "stone")
    for q_, u0, u1 in ((front(0, -3.4), -W, W), (left(-W), 0, 3.4), (right(W), -3.4, 0)):
        flat(p, q_, [(u0, 0, -.3), (u1, 0, -.3), (u1, 0, F), (u0, 0, F)], "stone")
    box(p, f, -5.2, -3.8, -.1, 5.2, -3.4, .1, "stone", WHITE, 0, "bk")
    floor(p, -1.25, -3.4, 1.25, .4, F + .012, "cloth", CRIMSON), box(p, f, -1.25, -3.81, -.05, 1.25, -3.4, .112, "cloth", CRIMSON, 0, "bk"), floor(p, -1.25, -6.2, 1.25, -3.8, .025, "cloth", CRIMSON)
    if level < 2:
        for s in (-1, 1):
            a, b = sorted((s * 1.13, s * 1.05))
            floor(p, a, -3.4, b, .2, F + .014, "cloth", GOLDCLOTH), floor(p, a, -6.2, b, -3.8, .027, "cloth", GOLDCLOTH)
            rope_line(p, [(s * 1.6, -6., 0), (s * 1.6, -4.6, 0)]), rope_line(p, [(s * 1.6, -3.1, F), (s * 1.6, -1.5, F)])
            for x, y in ((s * 7.2, -1.2), (s * 9.9, -1.2)):
                planter(p, x, y, F, 1.1, 1.1, .6, "marble", 1.3 if level == 0 else 1.6, WHITE, level == 0, 5 + int(abs(x)))
    # the place for his cars, on the side towards the villa
    floor(p, W + .1, .5, W + 5.9, 19.5, .02, "stone") if level == 2 else slabs(p, W + .1, .5, W + 5.9, 19.5, .02, 1.45 if level == 0 else 3.8, (.3, .28, .26), .008, 33, .06)
    floor(p, W + .1, -3.4, W + 5.9, .5, .018, "stone")
    for k in range(5):
        y = 1.2 + 4.4 * k
        floor(p, W + .4, y - .05, W + 5.7, y + .05, .024, "paint", (.9, .62, .18))
    outside.append((level, p))
building.LOD = 0
for k in range(4):
    spot(f"auction_park_{k}", "bay", W + 3.1, 3.4 + 4.4 * k, .06, 0)
p = Part("shade_windows")                                  # the doors have no glass, so this is only a dark sheet behind the marble
flat(p, front(), [(-.01, .3, 7.), (.01, .3, 7.), (.01, .3, 7.02), (-.01, .3, 7.02)], "shade")
loose.append((p, (0, .3, 0)))
save_town(inside, outside, loose, OUT, "auction")
