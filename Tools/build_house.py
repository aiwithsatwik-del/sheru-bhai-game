"""Builds the neighbour's house: a coast family home with a tiled roof, a veranda and five rooms on two floors.

Usage: python build_house.py OUT_DIR
Writes house.blend, house.json and lamps_blender.json. Needs: pip install bpy numpy
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from town_kit import *  # noqa: E402,F403
import building  # noqa: E402
from building import back, left, right  # noqa: E402

OUT = os.path.abspath(sys.argv[-1])
os.makedirs(OUT, exist_ok=True)
W, D, F, C, U, C2, TOPZ = 7., 10., .45, 3.45, 3.75, 6.55, 6.8  # half width, depth, floor, ceiling, upper floor, its ceiling, wall top
Y0, YB, H, R = .3, 9.7, 1.5, 6.7                           # inner front and back, half width of the hall, inner side walls
BLUE, OCHRE, OXIDE, CLAY = (.025, .13, .36), (.93, .66, .24), (.4, .06, .035), (.62, .2, .08)
MARIGOLD, LIME, ROSE_, TEAK = (.98, .5, .02), (.5, .62, .2), (.8, .3, .32), (.4, .2, .09)
inside, outside, loose = [], [], []
g_ = np.random.default_rng(11)
house = place(0, 0, 0)
LO, HI = F + .75, F + 2.35                                 # window heights downstairs, upstairs below
LU, HU = U + .75, U + 2.35
DDOOR, UDOOR = (.95, 2.05), (8.35, 9.3)                    # doors from the hall, along y: downstairs and upstairs
ENTRY = (-.7, .7)
FRONT = [(-5.3, -3.1, LO, HI), (3.1, 5.3, LO, HI), (-5.1, -3.3, LU, HU), (3.3, 5.1, LU, HU), (-.8, .8, LU, HU)]
WEST = [(1.1, 2.5, LO, HI), (6.9, 8.5, LO, HI), (1.6, 3., LU, HU)]
EAST = [(1.6, 3., LO, HI), (6.5, 7.9, LO + .3, HI), (1.6, 3., LU, HU), (6.2, 7.6, LU, HU)]
BACK = (-.7, .7, LU, HU)


def window_in(r, at, u0, u1, lo, hi, curtain=None):
    """Painted wooden window seen from the room, with a deep sill."""
    for a, b, c, e in ((u0 - .1, lo - .08, u0, hi + .1), (u1, lo - .08, u1 + .1, hi + .1), (u0, hi, u1, hi + .1), (u0 - .16, lo - .08, u1 + .16, lo)):
        box(r, at, a, -.035 if b < hi and c - a < 1 else -.1 if b < lo else -.035, b, c, 0, e, "paint", IVORY, .006, "k")
    if curtain:
        bar(r, at, [(u0 - .4, -.13, hi + .24), (u1 + .4, -.13, hi + .24)], .016, "gold", WHITE, 6)
        r.at = at
        r.curtain(u0 + .02, -1, .36, lo - .35, hi + .23, curtain, -.12), r.curtain(u1 - .02, 1, .36, lo - .35, hi + .23, curtain, -.12)


def door_in(r, at, u0, u1, lo, hi):
    for a, b, c, e in ((u0 - .11, lo, u0, hi + .11), (u1, lo, u1 + .11, hi + .11), (u0, hi, u1, hi + .11)):
        box(r, at, a, -.04, b, c, 0, e, "wood", WHITE, .008, "k")
    box(r, at, u0 - .15, -.06, hi + .11, u1 + .15, 0, hi + .16, "wood", WHITE, .008, "k")


def garland(r, at, u0, u1, z, sag=.16, n=22, leaves=True, q=.04):
    """Marigolds with mango leaves over a door."""
    for i in range(n + 1):
        t = i / n
        u, h = u0 + (u1 - u0) * t, z - sag * 4 * t * (1 - t)
        turned(r, at, [(0, -q), (q, -q * .3), (q, q * .3), (0, q)], "cloth", u, 0, h, 6, MARIGOLD if i % 3 else (.95, .75, .05))
        if leaves and i % 2:
            flat(r, at, [(u - .03, -.03, h - .03), (u, -.035, h - .24), (u + .03, -.03, h - .03)], "leaf")


def muggu(r, x, y, z, s, tint=IVORY, n=8, wide=.022):
    """The pattern drawn in front of Telugu homes, as thin ribbons on the floor."""
    f = lambda u, d, v: (x + u, y + d, z + v)
    for amp, base, turn_ in ((.3, .62, 0), (.3, .62, math.pi / n), (.13, .27, 0)):
        m = 72 if building.LOD == 0 else 32
        p = [(s * (base + amp * math.cos(n / 2 * a + turn_ * n / 2)) * math.cos(a), s * (base + amp * math.cos(n / 2 * a + turn_ * n / 2)) * math.sin(a)) for a in (tau * i / m for i in range(m + 1))]
        for (a, b), (c, e) in zip(p, p[1:]):
            l = math.hypot(c - a, e - b) or 1
            q, w = (e - b) / l * wide / 2, (c - a) / l * wide / 2
            flat(r, f, [(a + q, b - w, 0), (c + q, e - w, 0), (c - q, e + w, 0), (a - q, b + w, 0)], "paint", tint)
    for i in range(n):
        for q, k in ((.62, .5), (.99, 0)):
            a = tau * (i + k) / n
            c, e = s * q * math.cos(a), s * q * math.sin(a)
            flat(r, f, [(c + .035 * s * math.cos(b), e + .035 * s * math.sin(b), .001) for b in (tau * j / 6 for j in range(6))], "paint", MARIGOLD if k else tint)


def brass_lamp(r, x, y, z, high=.7, lit=True):
    """Standing oil lamp with five flames."""
    f = front(x, y)
    turned(r, f, [(.13, 0), (.13, .02), (.06, .05), (.03, .1), (.045, .16), (.022, .2), (.022, high * .55), (.045, high * .6), (.022, high * .65), (.022, high - .06), (.12, high - .01), (.13, high + .015), (.1, high + .005), (.0, high)], "gold", 0, 0, z, 14)
    turned(r, f, [(.018, 0), (.03, .05), (.012, .1), (.02, .13), (0, .17)], "gold", 0, 0, z + high, 8)
    for i in range(5 if lit else 0):
        a = tau * i / 5
        turned(r, f, [(0, 0), (.014, .018), (0, .06)], "glow", .115 * math.cos(a), .115 * math.sin(a), z + high + .012, 5, (1, .55, .12))


def pot(r, at, u, d, z, s=1., tint=SILVER, mat="steel"):
    turned(r, at, [(.05 * s, 0), (.12 * s, .04 * s), (.15 * s, .11 * s), (.12 * s, .19 * s), (.07 * s, .22 * s), (.07 * s, .25 * s), (.1 * s, .27 * s), (0, .25 * s)], mat, u, d, z, 14, tint)


def pillow(r, at, u0, d0, z0, u1, d1, z1, tint, soft=.06):
    r.at, r.tint = at, tint
    r.puff(u0, d0, z0, u1, d1, z1, "cloth", soft, .03)
    r.tint = WHITE


def wood_chair(r, x, y, z, yaw, tint, name=None):
    f = place(x, y, z, yaw)
    for u in (-.19, .15):
        for d in (-.2, .16):
            box(r, f, u, d, 0, u + .04, d + .04, .44 if d < 0 else .98, "wood", WHITE, 0, "b")
    box(r, f, -.21, -.22, .42, .21, .21, .45, "wood", WHITE, .008, ""), pillow(r, f, -.2, -.21, .45, .2, .16, .5, tint, .02)
    for h in (.6, .74, .88):
        box(r, f, -.15, .165, h, .15, .195, h + .07, "wood", WHITE, .006, "lr")
    block(f, -.21, -.22, 0, .21, .22, .98)
    if name:
        spot(name, "sit", x, y, z + .5, yaw)


# ================================================================== hall with the stairs
r = Room("house_hall", rect(-H, Y0, H, YB), F, C2, IVORY, [
    (0, *DDOOR, F, F + 2.1, "bare", .3), (0, *UDOOR, U, U + 2.1, "bare", .3), (2, *DDOOR, F, F + 2.1, "bare", .3), (2, *UDOOR, U, U + 2.1, "bare", .3),
    (3, *ENTRY, F, F + 2.3, "bare", .3), (3, *FRONT[4], "bare", .3), (1, *BACK, "bare", .3)])
inside.append(r)
shell(r, LIME, (.93, .88, .74), 1.05, IVORY, OXIDE)
west, north, east, south = [r.side(i)[0] for i in range(4)]   # u: west y-Y0, north x+H, east YB-y, south H-x
for at, a, b in ((west, DDOOR[0] - Y0, DDOOR[1] - Y0), (east, YB - DDOOR[1], YB - DDOOR[0])):
    door_in(r, at, a, b, F, F + 2.1)
for at, a, b in ((west, UDOOR[0] - Y0, UDOOR[1] - Y0), (east, YB - UDOOR[1], YB - UDOOR[0])):
    door_in(r, at, a, b, U, U + 2.1)
door_in(r, south, H - ENTRY[1], H - ENTRY[0], F, F + 2.3), garland(r, lambda u, d, z: south(u, d - .09, z), H - .8, H + .8, F + 2.4, .14, 20)
window_in(r, south, H - .8, H + .8, LU, HU), window_in(r, north, H - .7, H + .7, LU, HU, MARIGOLD)
slabs(r, -H, Y0, H, YB, F, .5, OXIDE, .004, 3, .12), muggu(r, -.35, 1.75, F + .006, .78)
for a, b, c, e in ((-H + .1, Y0 + .1, H - .1, Y0 + .16), (-H + .1, Y0 + .16, -H + .16, YB - .1), (-H + .16, YB - .16, H - .1, YB - .1)):
    floor(r, a, b, c, e, F + .005, "paint", IVORY)
ceiling(r, -H, Y0, H, YB, C2, "plaster", IVORY)
for i in range(9):
    y = Y0 + (YB - Y0) * (i + .5) / 9
    box(r, front(), -H, y - .06, C2 - .16, H, y + .06, C2, "wood", WHITE, .01, "tlr")
# stairs: teak steps with painted risers
SX, N, TREAD = .36, 18, .27
RISE, SY0 = (U - F) / N, 7.9 - 18 * TREAD
RISERS = [BLUE, MARIGOLD, IVORY, (.02, .3, .28), (.75, .12, .08)]
for i in range(N):
    y, z = SY0 + TREAD * i, F + RISE * i
    box(r, front(), SX, y, z, H, y + .02, z + RISE - .035, "paint", IVORY, 0, "tbklr")
    for j in range(5):                                     # painted tiles
        a = SX + .06 + .212 * j
        t = RISERS[(i + j) % 5]
        flat(r, front(), [(a, y - .003, z + .03), (a + .19, y - .003, z + .03), (a + .19, y - .003, z + RISE - .055), (a, y - .003, z + RISE - .055)], "paint", t)
        c, h = a + .095, z + .015 + (RISE - .035) / 2
        flat(r, front(), [(c - .05, y - .005, h), (c, y - .005, h - .045), (c + .05, y - .005, h), (c, y - .005, h + .045)], "paint", IVORY if t != IVORY else MARIGOLD)
    box(r, front(), SX - .03, y - .03, z + RISE - .035, H, y + TREAD + .01, z + RISE, "wood", WHITE, .008, "r")
    flat(r, left(SX), [(-(y + TREAD), 0, max(F, z - .5 if y > 5.2 else F)), (-y, 0, max(F, z - .5 if y > 5.2 else F)), (-y, 0, z + RISE - .03), (-(y + TREAD), 0, z + RISE - .03)], "plaster", (.93, .88, .74))
z = lambda y: F + RISE * (y - SY0) / TREAD                 # under the steps: a sloped panel and a little store
flat(r, front(), [(SX, 7.9, z(7.9) - .5), (H, 7.9, z(7.9) - .5), (H, 5.2, z(5.2) - .5), (SX, 5.2, z(5.2) - .5)], "plaster", (.93, .88, .74))
flat(r, back(5.2), [(-H, 0, F), (-SX, 0, F), (-SX, 0, z(5.2) - .5), (-H, 0, z(5.2) - .5)], "plaster", (.93, .88, .74))
box(r, left(SX), -4.95, -.02, F + .12, -4.15, 0, F + 1.02, "wood", WHITE, .01, "k"), turned(r, left(SX), [(.02, 0), (.03, -.03), (0, -.05)][::-1], "gold", -4.27, -.02, F + .6, 8, WHITE, "d")
ramps.append({"from": unity((SX + H) / 2, SY0 - TREAD, F), "to": unity((SX + H) / 2, 7.9, U), "width": round(H - SX, 3)})
for y in (4.2, 5., 5.8, 6.8):
    block(house, SX, y, F, H, 7.9, z(y) - .15)
box(r, front(), -H, 7.9, C - .02, H, YB, U - .02, "plaster", IVORY, 0, "tklr"), box(r, front(), -H, 7.86, U - .16, SX, 7.9, U, "wood", WHITE, .005, "k")
planks(r, -H, 7.86, H, YB, U, TEAK, .16, 1.8, "x")
block(house, -H, 7.9, C, H, YB, U)


def wood_rail(p, q, n):
    """Turned wooden posts under a round hand rail."""
    p, q = np.array(p, float), np.array(q, float)
    f = front()
    for i in range(n + 1):
        a = p + (q - p) * i / n
        if i in (0, n):
            box(r, f, a[0] - .05, a[1] - .05, a[2], a[0] + .05, a[1] + .05, a[2] + 1.05, "wood", WHITE, .01, "b"), turned(r, f, [(.05, 0), (.06, .04), (.04, .09), (0, .11)], "gold", a[0], a[1], a[2] + 1.05, 10)
        else:
            turned(r, f, [(.024, 0), (.024, .16), (.036, .24), (.018, .34), (.03, .52), (.016, .7), (.026, .78), (.02, .92)], "wood", a[0], a[1], a[2], 7)
    bar(r, f, [tuple(p + (0, 0, .95)), tuple(q + (0, 0, .95))], .036, "wood", WHITE, 8)


wood_rail((SX + .03, SY0 + .1, F + RISE), (SX + .03, 7.86, U), 22), wood_rail((-H + .06, 7.93, U), (SX - .03, 7.93, U), 9)
block(house, -H, 7.88, U, SX, 7.96, U + 1.05)
for i in range(5):
    a, b = SY0 + 4.86 * i / 5, SY0 + 4.86 * (i + 1) / 5
    block(house, SX - .02, a, z(a), SX + .05, b, z(b) + 1.)
# a big brass lantern in the stairwell
f = front(-.35, 3.6)
bar(r, f, [(0, 0, C2 - .1), (0, 0, 4.95)], .012, "gold", WHITE, 6), turned(r, f, [(.05, .86), (.09, .8), (.26, .62), (.27, .58), (.05, .6)][::-1], "gold", 0, 0, 4.1, 8), turned(r, f, [(0, 0), (.2, .02), (.24, .07), (.2, .1)], "gold", 0, 0, 4.1, 8), turned(r, f, [(.2, .1), (.25, .58)], "clear", 0, 0, 4.1, 8)
for i in range(8):
    a = tau * i / 8
    bar(r, f, [(.21 * math.cos(a), .21 * math.sin(a), 4.2), (.258 * math.cos(a), .258 * math.sin(a), 4.68)], .009, "gold", WHITE, 4)
turned(r, f, [(0, 0), (.06, .03), (.08, .12), (.03, .22), (0, .24)], "glow", 0, 0, 4.28, 10, (1, .72, .38))
lamp(-.35, 3.6, 4.5, 60, .25), lamp(-.3, 8.9, C2 - .5, 22, .3), lamp(-.3, 8.8, C - .4, 14, .3)
# shoes, keys, a brass bowl with floating flowers, family pictures along the stairs
f = place(-H + .22, 3.3, F, 90)
box(r, f, -.6, -.2, .05, .6, .2, .8, "wood", WHITE, .012, "f"), box(r, f, -.64, -.24, .8, .64, .2, .84, "wood", WHITE, .01, ""), box(r, f, -.56, .1, .08, .56, .11, .78, "black")
for h in (.1, .33, .56):
    box(r, f, -.57, -.2, h - .02, .57, .15, h, "wood", WHITE, 0, "klr")
    for i in range(4):
        t = ((.35, .16, .07), (.75, .12, .08), BLUE, (.08, .08, .09), MARIGOLD)[(i + int(h * 10)) % 5]
        for s in (-.05, .05):
            pillow(r, f, -.44 + .28 * i + s - .04, -.17, h, -.44 + .28 * i + s + .04, .07, h + .07, t, .02)
block(f, -.64, -.24, 0, .64, .2, .84)
turned(r, f, [(.06, 0), (.08, .015), (.05, .04), (.18, .1), (.24, .16), (.235, .165), (.17, .11)], "gold", .15, 0, .84, 20), turned(r, f, [(.21, .135), (0, .136)], "mirror", .15, 0, .84, 18)
for i in range(7):
    a, q = 2.4 * i, .05 * math.sqrt(i) + .02
    turned(r, f, [(.0, 0), (.035, .01), (.03, .03), (0, .035)], "cloth", .15 + q * math.cos(a), q * math.sin(a), .975, 7, (MARIGOLD, ROSE_, IVORY)[i % 3])
r.picture(west, 3.0, F + 1.75, .8, "family", 0, "pictures", "wood", .05)
box(r, west, 4.2, -.03, F + 1.5, 4.9, 0, F + 1.62, "wood", WHITE, .008, "k")
for i in range(5):
    bar(r, west, [(4.27 + .14 * i, -.03, F + 1.55), (4.27 + .14 * i, -.07, F + 1.53), (4.27 + .14 * i, -.08, F + 1.56)], .007, "gold", WHITE, 5)
    if i % 2 == 0:
        bar(r, west, [(4.27 + .14 * i, -.075, F + 1.54), (4.27 + .14 * i, -.07, F + 1.4)], .01, "steel", SILVER, 5)
for i, (slot, w) in enumerate((("sherini", .5), ("coast", .75), ("chhota_sheru", .5), ("bike", .6), ("sheru", .5))):
    y = 3.6 + .92 * i
    r.picture(east, YB - y, z(y) + 1.75, w, slot, 0, "pictures", "wood" if i % 2 else "gold", .04)
r.palm(-1.1, 7.35, F, .8, 1.3)
for i, x in enumerate((-.95, .0, .95)):                    # lamps in the quiet corner under the landing
    if i != 1:
        brass_lamp(r, x * .9, YB - .4, F, .8)
f = front(0, YB - .28)
box(r, f, -.5, -.24, F, .5, .28, F + .55, "wood", WHITE, .015, "bk"), box(r, f, -.55, -.28, F + .55, .55, .28, F + .6, "marble", WHITE, .008, "k"), pot(r, f, 0, 0, F + .6, 1.3, WHITE, "gold"), bush(r, 0, YB - .28, F + .9, .4, 5)
garland(r, lambda u, d, h: (u, YB - .03 + d, h), -.9, .9, F + 2.5, .25, 22, False)
r.wall_art(north, H, F + 1.75, .8), block(house, -1.1, YB - .6, F, 1.1, YB, F + .9)
door("outside", "house_hall", ENTRY[0], 0, ENTRY[1], Y0, F, F + 2.3), door("outside", "house_hall", FRONT[4][0], 0, FRONT[4][1], Y0, *FRONT[4][2:]), door("outside", "house_hall", BACK[0], YB, BACK[1], D, *BACK[2:])
spot("house_door", "stand", 0, -1., F, 0), spot("house_welcome", "stand", -.4, 1.6, F, 0)

# ================================================================== living room
r = Room("house_living", rect(-R, Y0, -H - .3, YB), F, C, IVORY, [(2, *DDOOR, F, F + 2.1, "bare", 0), (3, *FRONT[0], "bare", .3), *[(0, *w, "bare", .3) for w in WEST[:2]]])
inside.append(r)
shell(r, (.02, .2, .19), (.93, .85, .7), 1.05, IVORY, (.12, .05, .03))
west, north, east, south = [r.side(i)[0] for i in range(4)]   # u: west y-Y0, north x+R, east YB-y, south -1.8-x
XL = -H - .3
door_in(r, east, YB - DDOOR[1], YB - DDOOR[0], F, F + 2.1), window_in(r, south, XL + 3.1, XL + 5.3, LO, HI, OCHRE)
for a, b, lo, hi in WEST[:2]:
    window_in(r, west, a - Y0, b - Y0, lo, hi, OCHRE)
slabs(r, -R, Y0, XL, YB, F, .5, (.5, .13, .07), .004, 6, .1)
ceiling(r, -R, Y0, XL, YB, C, "plaster", IVORY)
for i in range(10):
    y = Y0 + (YB - Y0) * (i + .5) / 10
    box(r, front(), -R, y - .06, C - .15, XL, y + .06, C, "wood", WHITE, .01, "tlr")
fan(r, -4.25, 3.6, C - .02, .5)
r.rug(-5.75, 2.5, -3.05, 5.2, F, [OCHRE, (.14, (.45, .05, .04)), (.05, OCHRE), (.3, (.02, .2, .19)), (.05, OCHRE), (1, (.45, .05, .04))])
f = place(-R + .27, 3.95, F, 90)                          # television on a low teak cabinet
box(r, f, -1.05, -.22, .12, 1.05, .27, .55, "wood", WHITE, .012, ""), box(r, f, -1.1, -.25, .55, 1.1, .27, .59, "wood", WHITE, .01, "")
for i in range(4):
    box(r, f, -1.02 + .515 * i, -.235, .15, -.54 + .515 * i, -.22, .52, "wood", WHITE, .008, "k"), turned(r, f, [(0, -.05), (.02, -.04), (.012, 0)], "gold", -.78 + .515 * i, -.235, .4, 8, WHITE, "d")
for a in (-.95, .9):
    for d in (-.17, .18):
        box(r, f, a, d, 0, a + .05, d + .05, .12, "wood", WHITE, 0, "tb")
block(f, -1.1, -.25, 0, 1.1, .27, .59), screen_on(r, west, 3.95 - Y0, F + 1.3, 1.55, "tv", -.02), lamp(-R + .6, 3.95, F + 1.3, 5, .5)
turned(r, f, [(.05, 0), (.07, .05), (.09, .14), (.05, .24), (.06, .28)], "paint", -.9, 0, .59, 14, BLUE), bush(r, -R + .27, 3.05, F + .85, .34, 21)
for i in range(3):                                         # elephants in brass, small to large
    e = lambda u, d, h, i=i, f=f: f(.55 + .19 * i + u * (.7 + .2 * i), d, .59 + h * (.7 + .2 * i))
    box(r, e, -.06, -.03, .05, .05, .03, .13, "gold", WHITE, .025, ""), box(r, e, .035, -.025, .09, .09, .025, .15, "gold", WHITE, .02, ""), bar(r, e, [(.085, 0, .11), (.105, 0, .07), (.1, 0, .03)], .009, "gold", WHITE, 5)
    for a in (-.045, .025):
        for d in (-.018, .018):
            turned(r, e, [(.012, 0), (.012, .06)], "gold", a, d, 0, 6)
r.sofa(-2.42, 3.95, -90, 2.3, 3, (.72, .5, .26), F, (BLUE, (.75, .12, .08)), .95)
spot("house_sofa_a", "sit", -2.55, 3.4, F + .45, -90), spot("house_sofa_b", "sit", -2.55, 4.5, F + .45, -90)
at = r.table(-4.15, 3.95, 90, 1.1, .6, .4, F, "wood"), r.tray(place(-4.15, 3.95, F, 90), .4, .6, .34)
cup(r, front(-4.0, 3.4), 0, 0, F + .4, 1.1, IVORY)
r.side_table(-2.3, 2.62, F, .5, .2, "wood"), r.table_lamp(place(-2.3, 2.62, F), .5, .8, 9)
r.palm(-6.3, .75, F, .95, 1.5), r.palm(-2.2, 9.3, F, .85, 1.4)
# the swing: a carved teak seat on brass chains
SWX, SWY = -4.25, 7.3
f = front(SWX, SWY)
box(r, f, -1., -.36, F + .46, 1., .36, F + .53, "wood", WHITE, .02, ""), pillow(r, f, -.96, -.33, F + .53, .96, .3, F + .62, (.75, .12, .08), .035)
box(r, f, -.98, .3, F + .53, -.92, .36, F + 1.08, "wood", WHITE, .01, "b"), box(r, f, .92, .3, F + .53, .98, .36, F + 1.08, "wood", WHITE, .01, "b"), box(r, f, -1., .3, F + 1.02, 1., .36, F + 1.12, "wood", WHITE, .02, "")
for i in range(9):
    turned(r, f, [(.014, 0), (.024, .1), (.012, .2), (.024, .3), (.014, .42)], "gold" if i % 2 else "wood", -.8 + .2 * i, .33, F + .6, 7)
for i, t in enumerate((OCHRE, (.02, .3, .28), OCHRE)):
    r.at = place(SWX - .6 + .6 * i, SWY + .16, F, (6, -4, 8)[i])
    pillow(r, r.at, -.19, -.06, .62, .19, .08, .98, t, .06)
for s in (-1, 1):
    for d in (-.32, .32):
        u = s * .97
        for k in range(20):                                # chain links, every other one turned
            h0 = F + .5 + (C - .15 - F - .5) * k / 20
            q = .03
            pts = [(0, 0), (q, .035), (q, .1), (0, .135), (-q, .1), (-q, .035), (0, 0)]
            bar(r, f, [(u + (a if k % 2 else 0), d + (0 if k % 2 else a), h0 + b) for a, b in pts], .008, "gold", WHITE, 4)
        turned(r, f, [(.05, 0), (.05, -.03), (.02, -.06)][::-1], "gold", u, d, C - .15, 10)
block(f, -1., -.36, F + .3, 1., .36, F + 1.1), spot("house_swing_a", "sit", SWX - .45, SWY - .05, F + .62, 0), spot("house_swing_b", "sit", SWX + .45, SWY - .05, F + .62, 0)
muggu(r, SWX, SWY, F + .006, 1.15, (.95, .78, .5)), lamp(SWX, SWY, C - .5, 36, .4), lamp(-4.25, 3.6, C - .6, 48, .4)
# back wall: brass lamps in arched niches around the family picture
for c in (.85, 4.05):
    arch_frame(r, north, c, .38, F + .95, F + 1.95, .07, .05, "wood", WHITE, 0, 10, True)
    pts = [(c - .38, F + .95), (c + .38, F + .95), *[(c + .38 * math.cos(math.pi * i / 10), F + 1.95 + .38 * math.sin(math.pi * i / 10)) for i in range(11)]]
    flat(r, north, [(a, -.01, b) for a, b in pts], "paint", (.55, .08, .05)), box(r, north, c - .45, -.24, F + .9, c + .45, 0, F + .95, "wood", WHITE, .01, "k")
    brass_lamp(r, -R + c, YB - .14, F + .95, .62), lamp(-R + c, YB - .5, F + 1.9, 5, .1)
r.picture(north, 2.45, F + 1.85, 1.6, "family", 0, "pictures", "gold", .07), garland(r, lambda u, d, h: north(u, d - .09, h), 1.6, 3.3, F + 2.5, .2, 22, False)
f = place(-4.25, YB - .3, F)                               # long chest with drums and pots
box(r, f, -.85, -.24, .1, .85, .26, .6, "wood", WHITE, .015, ""), box(r, f, -.9, -.28, .6, .9, .26, .65, "wood", WHITE, .012, "")
for i in range(3):
    r.at = f
    r.panel(-.8 + .55 * i, .15, -.3 + .55 * i, .55, "gold", .025, .012, -.24)
block(f, -.9, -.28, 0, .9, .26, .65)
for s, q in ((-.45, .13), (-.12, .1)):                     # a pair of tabla
    turned(r, f, [(q * .8, 0), (q * 1.15, q * .6), (q * 1.1, q * 1.6), (q, q * 2)], "gold" if q > .11 else "wood", s, 0, .65, 16), turned(r, f, [(q, 0), (0, .004)], "paint", s, 0, .65 + q * 2, 16, IVORY), turned(r, f, [(q * .42, .006), (0, .008)], "black", s, 0, .65 + q * 2, 12)
pot(r, f, .3, 0, .65, 1.1, WHITE, "gold"), pot(r, f, .65, .0, .65, .8, (.62, .2, .08), "paint")
u0 = .35                                                   # book shelf by the back corner of the east wall
for a in (u0, u0 + 1.96):
    box(r, east, a, -.32, F, a + .04, 0, F + 2.05, "wood", WHITE, .006, "kb")
for k in range(5):
    h = F + .08 + .48 * k
    box(r, east, u0 + .04, -.31, h - .035, u0 + 1.96, 0, h, "wood", WHITE, 0, "klr")
    if k < 4:
        r.books(east, u0 + .08, u0 + (1.1 if k % 2 else 1.85), -.27, h, 60 + k)
        if k % 2:
            pot(r, east, u0 + 1.5, -.15, h, .8, ((.02, .3, .28), MARIGOLD)[k // 2], "paint")
flat(r, east, [(u0, -.01, F), (u0 + 2, -.01, F), (u0 + 2, -.01, F + 2.05), (u0, -.01, F + 2.05)], "wood"), block(house, XL - .32, YB - 2.35, F, XL, YB - .35, F + 2.05)
door("outside", "house_living", FRONT[0][0], 0, FRONT[0][1], Y0, LO, HI)
for a, b, lo, hi in WEST[:2]:
    door("outside", "house_living", -W, a, -R, b, lo, hi)
door("house_hall", "house_living", XL, DDOOR[0], -H, DDOOR[1], F, F + 2.1)

# ================================================================== kitchen with the dining table
XK = H + .3
r = Room("house_kitchen", rect(XK, Y0, R, YB), F, C, IVORY, [(0, *DDOOR, F, F + 2.1, "bare", 0), (3, *FRONT[1], "bare", .3), *[(2, *w, "bare", .3) for w in EAST[:2]]])
inside.append(r)
shell(r, (.9, .55, .16), (.95, .9, .78), 1.05, IVORY, OXIDE)
west, north, east, south = [r.side(i)[0] for i in range(4)]   # u: west y-Y0, north x-XK, east YB-y, south R-x
door_in(r, west, DDOOR[0] - Y0, DDOOR[1] - Y0, F, F + 2.1), window_in(r, south, R - 5.3, R - 3.1, LO, HI, (.75, .12, .08)), window_in(r, east, YB - 3., YB - 1.6, LO, HI, (.75, .12, .08)), window_in(r, east, YB - 7.9, YB - 6.5, LO + .3, HI)
star_tiles(r, XK, Y0, R, YB, F, .49, (.75, .2, .08), (.93, .66, .2), (.03, .17, .32), (.9, .85, .74))
ceiling(r, XK, Y0, R, YB, C, "plaster", IVORY)
for i in range(10):
    y = Y0 + (YB - Y0) * (i + .5) / 10
    box(r, front(), XK, y - .06, C - .15, R, y + .06, C, "wood", WHITE, .01, "tlr")
TX, TY = 4.35, 2.75                                        # dining table with a meal on banana leaves
f = place(TX, TY, F, 90)
box(r, f, -1.05, -.5, .71, 1.05, .5, .76, "wood", WHITE, .015, "")
for u in (-.95, .87):
    for d in (-.42, .34):
        turned(r, f, [(.03, 0), (.045, .1), (.03, .2), (.05, .5), (.04, .71)], "wood", u + .04, d + .04, 0, 10)
box(r, f, -1.04, -.13, .761, 1.04, .13, .765, "cloth", (.75, .12, .08), 0, "b"), box(r, f, -1.04, -.1, .765, 1.04, .1, .768, "cloth", MARIGOLD, 0, "b"), block(f, -1.05, -.5, 0, 1.05, .5, .76)
for i, u in enumerate((-.66, 0, .66)):
    for s in (-1, 1):
        d = s * .32
        lf = [(u - .24, d - .06), (u - .2, d - .115), (u + .16, d - .12), (u + .27, d), (u + .16, d + .12), (u - .2, d + .115), (u - .24, d + .06)]
        flat(r, f, [(a, b, .768) for a, b in lf], "paint", (.12, .36, .06)), box(r, f, u - .24, d - .006, .768, u + .26, d + .006, .773, "paint", (.4, .6, .2), 0, "b")
        turned(r, f, [(.075, 0), (.05, .035), (0, .05)], "paint", u, d - s * .02, .77, 10, IVORY), turned(r, f, [(.035, 0), (.02, .014), (0, .016)], "paint", u, d - s * .02, .81, 8, (.85, .5, .05))
        for k, t in enumerate(((.55, .1, .03), (.2, .36, .08), (.9, .6, .1))):
            turned(r, f, [(.03, 0), (.02, .015), (0, .018)], "paint", u - .15 + .085 * k, d + s * .075, .77, 7, t)
        turned(r, f, [(.05, 0), (.045, .012), (0, .008)], "paint", u + .13, d - s * .02, .775, 9, (.93, .72, .35))
        turned(r, f, [(.028, 0), (.035, .09), (.03, .09), (.026, .02)], "steel", u + .29, d + s * .06, .766, 10, SILVER)
        h = f(u, s * .85, 0)
        wood_chair(r, h[0], h[1], F, 90 + (180 if s < 0 else 0), ((.75, .12, .08), BLUE)[(i + (s > 0)) % 2], f"house_dining_{i}_{'ab'[s > 0]}")
for u, t, m in ((-.32, (.85, .42, .06), "gold"), (.33, (.35, .5, .12), "steel")):
    turned(r, f, [(.06, 0), (.11, .04), (.12, .1), (.115, .1), (.1, .06)], m, u, 0, .768, 14, SILVER if m == "steel" else WHITE), turned(r, f, [(.112, .085), (0, .095)], "paint", u, 0, .768, 12, t)
for i, x in enumerate((-.55, .55)):                        # lamps over the table
    h = front(TX, TY + x)
    bar(r, h, [(0, 0, C - .15), (0, 0, F + 2.05)], .006, "black", WHITE, 4), turned(r, h, [(.22, 0), (.2, .1), (.08, .2), (.03, .25), (0, .26)], "paint", 0, 0, F + 1.8, 18, (.02, .3, .28)), turned(r, h, [(.03, .24), (.08, .19), (.19, .1), (.21, .0)], "paint", 0, 0, F + 1.8, 18, IVORY), turned(r, h, [(0, -.0), (.05, .03), (.03, .1), (0, .11)], "glow", 0, 0, F + 1.84, 10, (1, .75, .42)), lamp(TX, TY + x, F + 1.75, 14, .12)
r.picture(west, 3.2, F + 1.8, 1.0, "coast", 0, "pictures", "wood", .05)
f = place(XK + .24, 4.55, F, 90)                           # glass cupboard with steel plates
box(r, f, -.75, -.2, .08, .75, .24, .85, "wood", WHITE, .012, ""), box(r, f, -.78, -.23, .85, .78, .24, .89, "wood", WHITE, .008, "")
for a in (-.75, .71):
    box(r, f, a, -.1, .89, a + .04, .24, 1.95, "wood", WHITE, 0, "tb")
box(r, f, -.78, -.14, 1.95, .78, .24, 2.03, "wood", WHITE, .012, ""), box(r, f, -.71, .22, .89, .71, .24, 1.95, "wood", WHITE, 0, "klrtb")
for h in (1.24, 1.6):
    box(r, f, -.71, -.08, h - .025, .71, .22, h, "wood", WHITE, 0, "klr")
for h in (.89, 1.24, 1.6):
    for i in range(6):
        if (i + int(h * 7)) % 3:
            turned(r, f, [(0, 0), (.09, -.01), (.105, -.022), (.107, -.016), (0, .006)], "steel", -.58 + .23 * i, .15, h + .12, 14, SILVER, "d")
        else:
            pot(r, f, -.58 + .23 * i, .06, h, .8, SILVER if i % 2 else WHITE, "steel" if i % 2 else "gold")
for i in range(2):
    r.at = f
    r.panel(-.7 + .72 * i, .14, -.02 + .72 * i, .8, "gold", .03, .012, -.2)
block(f, -.78, -.23, 0, .78, .24, 2.03)
# counters round the back corner: black stone tops on blue doors
def low(at, u0, u1, n):
    box(r, at, u0, -.58, F + .08, u1, 0, F + .84, "wood", WHITE, 0, "kbt"), box(r, at, u0, -.52, F, u1, 0, F + .08, "black", WHITE, 0, "kbt"), box(r, at, u0, -.62, F + .84, u1, 0, F + .89, "marble", WHITE, .008, "k")
    for i in range(n):
        a, b = u0 + (u1 - u0) * i / n + .015, u0 + (u1 - u0) * (i + 1) / n - .015
        box(r, at, a, -.6, F + .11, b, -.58, F + .81, "paint", BLUE, .006, "k")
        r.at = at
        r.panel(a + .06, F + .17, b - .06, F + .75, "paint", .03, .012, -.6), bar(r, at, [(b - .05, -.61, F + .6), (b - .05, -.635, F + .62), (b - .05, -.635, F + .72), (b - .05, -.61, F + .74)], .008, "gold", WHITE, 5)
    block(at, u0, -.62, F, u1, 0, F + .89)


low(east, 0, 3.9, 7), low(north, .95, R - XK - .62, 6)
for at, u0, u1, holes in ((east, 0, 3.9, [(YB - 7.95, YB - 6.45)]), (north, 0, R - XK, [])):       # hand painted wall tiles
    n = round((u1 - u0) / .155)
    for i in range(n):
        for k in range(4):
            a, h = u0 + (u1 - u0) * i / n, F + .9 + .155 * k
            c = a + .0775
            if any(p < c < q for p, q in holes) and h > LO + .1:
                continue
            flat(r, at, [(a + .003, -.008, h + .003), (a + .15, -.008, h + .003), (a + .15, -.008, h + .15), (a + .003, -.008, h + .15)], "paint", IVORY if (i + k) % 2 else (BLUE, (.75, .2, .08), (.02, .3, .28))[(i + 2 * k) % 3])
            if (i + k) % 2 and k in (1, 2):
                flat(r, at, [(c - .05, -.01, h + .0775), (c, -.01, h + .03), (c + .05, -.01, h + .0775), (c, -.01, h + .125)], "paint", BLUE)
box(r, north, .1, -.68, F + .03, .88, 0, F + 1.85, "steel", (.5, .06, .05), .03, "k"), box(r, north, .1, -.69, F + 1.22, .88, -.68, F + 1.235, "black"), bar(r, north, [(.8, -.69, F + 1.3), (.8, -.73, F + 1.32), (.8, -.73, F + 1.55), (.8, -.69, F + 1.57)], .012, "steel", SILVER, 6), bar(r, north, [(.8, -.69, F + .8), (.8, -.73, F + .82), (.8, -.73, F + 1.1), (.8, -.69, F + 1.12)], .012, "steel", SILVER, 6), block(north, .1, -.68, F, .88, 0, F + 1.85)
for i in range(4):
    box(r, north, .2 + .13 * i, -.697, F + 1.5 - .1 * (i % 2), .27 + .13 * i, -.69, F + 1.58 - .1 * (i % 2), "paint", (MARIGOLD, IVORY, LIME, BLUE)[i], .003, "k")
c = 2.65                                                   # gas stove with a pressure cooker, hood above
box(r, north, c - .4, -.5, F + .89, c + .4, -.1, F + .96, "steel", SILVER, .01, "b")
for s in (-.2, .2):
    turned(r, north, [(.09, 0), (.09, .015), (.05, .015)], "black", c + s, -.3, F + .96, 12)
    for k in range(4):
        a = tau * (k + .5) / 4
        box(r, north, c + s + .1 * math.cos(a) - .012, -.3 + .1 * math.sin(a) - .012, F + .96, c + s + .1 * math.cos(a) + .012, -.3 + .1 * math.sin(a) + .012, F + .99, "black")
    for k in range(7):
        a = tau * k / 7
        turned(r, north, [(.01, 0), (.012, .015), (0, .035)], "glow", c + s + .06 * math.cos(a), -.3 + .06 * math.sin(a), F + .965, 5, (.15, .4, 1))
    turned(r, north, [(0, -.03), (.022, -.03), (.024, 0)], "black", c + s, -.5, F + .925, 8, WHITE, "d")
turned(r, north, [(.12, 0), (.13, .02), (.13, .17), (.14, .18), (.13, .2), (.04, .225), (.015, .23), (.015, .26), (0, .265)], "steel", c - .2, -.3, F + .99, 18, SILVER), box(r, north, c - .22, -.62, F + 1.15, c - .18, -.42, F + 1.18, "black", WHITE, .008, "")
turned(r, north, [(.08, 0), (.15, .06), (.16, .1), (.155, .1), (.13, .05)], "black", c + .2, -.3, F + .99, 18), turned(r, north, [(.15, .075), (0, .08)], "paint", c + .2, -.3, F + .99, 14, (.75, .28, .04))
flat(r, north, [(c - .45, -.5, F + 1.75), (c + .45, -.5, F + 1.75), (c + .2, -.28, F + 2.1), (c - .2, -.28, F + 2.1)], "steel", SILVER)
for s in (-1, 1):
    p = [(c + s * .45, 0, F + 1.75), (c + s * .45, -.5, F + 1.75), (c + s * .2, -.28, F + 2.1), (c + s * .2, 0, F + 2.1)]
    flat(r, north, p if s < 0 else p[::-1], "steel", SILVER)
box(r, north, c - .45, -.5, F + 1.7, c + .45, 0, F + 1.75, "steel", SILVER, 0, "k"), box(r, north, c - .2, -.28, F + 2.1, c + .2, 0, C, "steel", SILVER, 0, "kbt"), lamp(XK + c, YB - .4, F + 1.6, 5, .2)
for a, b in ((.95, 2.15), (3.15, R - XK)):                 # upper cupboards
    box(r, north, a, -.32, F + 1.6, b, 0, F + 2.35, "wood", WHITE, .006, "k")
    n = max(1, round((b - a) / .55))
    for i in range(n):
        p, q = a + (b - a) * i / n + .015, a + (b - a) * (i + 1) / n - .015
        box(r, north, p, -.34, F + 1.63, q, -.32, F + 2.32, "paint", BLUE, .006, "k")
        r.at = north
        r.panel(p + .05, F + 1.69, q - .05, F + 2.26, "paint", .03, .012, -.34)
    strip(r, north, a + .05, -.3, F + 1.592, b - .05, -.26, F + 1.6, (1, .82, .55), 0, 0, "t"), lamp(XK + (a + b) / 2, YB - .3, F + 1.5, 5, .3)
u = YB - 7.2                                               # sink under the window
box(r, east, u - .33, -.5, F + .885, u + .33, -.12, F + .893, "steel", IRON, 0, "b"), bar(r, east, [(u, -.07, F + .89), (u, -.07, F + 1.15), (u, -.17, F + 1.22), (u, -.27, F + 1.18), (u, -.27, F + 1.12)], .014, "steel", SILVER, 8)
for i, t in enumerate(((.72, .2, .04), (.6, .1, .03), (.45, .5, .08))):       # pickle jars, mixer, water pot, vegetables, sweets
    turned(r, east, [(.07, 0), (.09, .03), (.09, .15), (.06, .19), (.06, .2)], "paint", .3 + .21 * i, -.2, F + .89, 14, t), turned(r, east, [(.065, .2), (.065, .235), (0, .24)], "paint", .3 + .21 * i, -.2, F + .89, 12, IVORY)
turned(r, east, [(.1, 0), (.11, .1), (.07, .16), (.07, .18)], "paint", 1.12, -.25, F + .89, 16, (.75, .12, .08)), turned(r, east, [(.06, .18), (.085, .36), (.08, .38), (0, .4)], "steel", 1.12, -.25, F + .89, 14, SILVER)
turned(r, east, [(.12, 0), (.2, .1), (.21, .22), (.12, .33), (.08, .36), (.12, .4)], "paint", 3.35, -.28, F + .89, 20, CLAY), turned(r, east, [(.1, .4), (.03, .43), (0, .46)], "gold", 3.35, -.28, F + .89, 14)
turned(r, north, [(.1, 0), (.19, .07), (.2, .1), (.19, .1), (.09, .02)], "wood", 1.6, -.3, F + .89, 16)
for i in range(8):
    a, q = 2.4 * i, .05 * math.sqrt(i)
    turned(r, north, [(0, 0), (.032, .01), (.042, .035), (.03, .065), (0, .075)], "paint", 1.6 + q * math.cos(a), -.3 + q * math.sin(a), F + .93 + .02 * (i < 3), 8, ((.8, .08, .03), (.95, .6, .05), (.25, .45, .08))[i % 3])
box(r, north, 3.5, -.42, F + .89, 3.9, -.12, F + .98, "paint", (.86, .2, .1), .006, "b"), box(r, north, 3.68, -.422, F + .89, 3.72, -.118, F + .983, "gold", WHITE, 0, "b"), box(r, north, 3.52, -.4, F + .98, 3.88, -.14, F + 1.06, "paint", (.015, .19, .2), .006, "b")
lamp(4.25, 7.2, C - .4, 48, .4), fan(r, 4.25, 5.9, C - .02, .45), spot("house_cook", "stand", 4.45, 8.65, F, 180)
f = front(2.15, 7.5)                                       # rice pot stand and a broom corner
turned(r, f, [(.18, 0), (.24, .12), (.25, .4), (.2, .55), (.21, .58)], "steel", 0, 0, F, 18, SILVER), turned(r, f, [(.21, .58), (.05, .63), (.03, .67), (0, .68)], "steel", 0, 0, F, 18, SILVER), block(place(2.15, 7.5, F), -.24, -.24, 0, .24, .24, .68)
door("outside", "house_kitchen", FRONT[1][0], 0, FRONT[1][1], Y0, LO, HI)
for a, b, lo, hi in EAST[:2]:
    door("outside", "house_kitchen", R, a, W, b, lo, hi)
door("house_hall", "house_kitchen", H, DDOOR[0], XK, DDOOR[1], F, F + 2.1)

# ================================================================== bedroom upstairs
r = Room("house_bedroom", rect(-R, Y0, XL, YB), U, C2, IVORY, [(2, *UDOOR, U, U + 2.1, "bare", 0), (3, *FRONT[2], "bare", .3), (0, *WEST[2], "bare", .3)])
inside.append(r)
shell(r, (.5, .16, .13), (.95, .87, .76), .95, IVORY, (.12, .05, .03))
west, north, east, south = [r.side(i)[0] for i in range(4)]
door_in(r, east, YB - UDOOR[1], YB - UDOOR[0], U, U + 2.1), window_in(r, south, XL + 3.3, XL + 5.1, LU, HU, (.02, .3, .28)), window_in(r, west, WEST[2][0] - Y0, WEST[2][1] - Y0, LU, HU, (.02, .3, .28))
planks(r, -R, Y0, XL, YB, U, TEAK, .16, 1.9, "y"), ceiling(r, -R, Y0, XL, YB, C2, "plaster", IVORY)
for i in range(8):
    y = Y0 + (YB - Y0) * (i + .5) / 8
    box(r, front(), -R, y - .06, C2 - .14, XL, y + .06, C2, "wood", WHITE, .01, "tlr")
fan(r, -4.3, 5.4, C2 - .02, .42)
r.rug(-5.2, 3.6, -2.5, 7.4, U, [(.93, .8, .6), (.16, (.02, .3, .28)), (.05, MARIGOLD), (.35, (.5, .1, .08)), (.05, MARIGOLD), (1, (.93, .8, .6))])
f = place(-R + 1.12, 5.5, U, 90)                           # bed against the west wall, head to the wall
box(r, f, -.98, -1.08, .12, .98, 1.08, .34, "wood", WHITE, .02, "")
for u in (-.98, .88):
    for d in (-1.08, .98):
        turned(r, f, [(.035, 0), (.055, .06), (.04, .12)], "wood", u + .05, d + .05, 0, 10)
    turned(r, f, [(.05, 0), (.05, .15), (.035, .2), (.055, .28), (.03, .33), (0, .36)], "wood", u + .05, -1.03, .34, 10)
n = 12                                                     # curved, carved head board
top = [(-1. + 2. * i / n, 1.12 + .3 * math.sin(math.pi * i / n)) for i in range(n + 1)]
flat(r, f, [(-1., 1.02, .2), (1., 1.02, .2), *[(a, 1.02, b) for a, b in top[::-1]]], "wood")
for (a, b), (c, e) in zip(top, top[1:]):
    flat(r, f, [(a, 1.02, b), (c, 1.02, e), (c, 1.09, e), (a, 1.09, b)], "wood"), bar(r, f, [(a, 1.0, b - .03), (c, 1.0, e - .03)], .018, "gold", WHITE, 5)
for k in range(9):                                         # a peacock tail in brass
    a = math.pi * (k + .5) / 9
    bar(r, f, [(.1 * math.cos(a), 1.005, .92 + .1 * math.sin(a)), (.5 * math.cos(a), 1.005, .92 + .3 * math.sin(a))], .008, "gold", WHITE, 4), turned(r, f, [(0, -.015), (.035, -.01), (.04, 0)], "gold", .52 * math.cos(a), 1.012, .92 + .32 * math.sin(a), 8, WHITE, "d")
pillow(r, f, -.93, -1.02, .34, .93, 1., .56, IVORY, .07), pillow(r, f, -.97, -1.06, .4, .97, .42, .6, (.02, .3, .28), .08)
for i in range(5):                                         # printed bands on the cover
    d = -.92 + .27 * i
    box(r, f, -.975, d, .42, .975, d + .06, .606, "cloth", MARIGOLD, .03, "b")
    for k in range(9):
        c = -.8 + .2 * k
        flat(r, f, [(c - .05, d + .165, .607), (c, d + .115, .607), (c + .05, d + .165, .607), (c, d + .215, .607)], "cloth", IVORY if k % 2 else (.75, .12, .08))
pillow(r, f, -.97, .3, .5, .97, .52, .625, IVORY, .05)
for s in (-.47, .47):
    pillow(r, f, s - .38, .58, .56, s + .38, .96, .74, IVORY, .08), pillow(r, f, s - .3, .5, .6, s + .3, .68, .95, (.75, .12, .08) if s < 0 else MARIGOLD, .07)
block(f, -.98, -1.08, 0, .98, 1.08, .6), spot("house_bed", "sit", -R + 2.05, 5.5, U + .6, 90)
for y, s in ((4.15, 1), (6.85, -1)):
    h = place(-R + .27, y, U, 90)
    box(r, h, -.24, -.22, .1, .24, .24, .52, "wood", WHITE, .012, ""), box(r, h, -.26, -.24, .52, .26, .24, .55, "wood", WHITE, .008, ""), box(r, h, -.2, -.235, .3, .2, -.22, .49, "wood", WHITE, .006, "k"), turned(r, h, [(0, -.04), (.018, -.03), (.01, 0)], "gold", 0, -.235, .4, 8, WHITE, "d")
    r.table_lamp(h, .55, .75, 9), block(h, -.26, -.24, 0, .26, .24, .55)
r.picture(west, 5.5 - Y0, U + 1.95, 1.0, "family", 0, "pictures", "gold", .06)
f = place(-5.55, YB - .28, U)                              # the green steel cupboard every Indian home has, with a mirror
box(r, f, -.6, -.26, .08, .6, .27, 2., "steel", (.18, .36, .27), .015, ""), box(r, f, -.55, -.22, 0, .55, .25, .08, "black", WHITE, 0, "tb"), box(r, f, -.004, -.263, .12, .004, -.26, 1.96, "black")
flat(r, f, [(.08, -.265, .5), (.52, -.265, .5), (.52, -.265, 1.85), (.08, -.265, 1.85)], "mirror"), bar(r, f, [(-.06, -.265, 1.), (-.06, -.3, 1.02), (-.06, -.3, 1.2), (-.06, -.265, 1.22)], .012, "steel", SILVER, 6), block(f, -.6, -.26, 0, .6, .27, 2.)
for i in range(3):                                         # suitcases on top
    box(r, f, -.5, -.18, 2. + .17 * i, .42 - .1 * i, .2, 2.16 + .17 * i, "paint", ((.35, .16, .07), BLUE, (.55, .1, .06))[i], .02, "b")
f = place(-3.35, YB - .24, U)                              # dressing table
box(r, f, -.6, -.22, .62, .6, .23, .76, "wood", WHITE, .01, "")
for u in (-.55, .5):
    for d in (-.18, .15):
        box(r, f, u, d, 0, u + .05, d + .05, .62, "wood", WHITE, 0, "tb")
turned(r, north, [(0, -.03), (.42, -.03), (.42, 0)], "mirror", R - 3.35, -.02, U + 1.4, 28, WHITE, "d")
r.at = lambda u, d, h: north(R - 3.35 + u, -.03 - h, U + 1.4 + d)
r.hoop(0, 0, 0, .44, .03, "gold", 28, 5)
for i, t in enumerate((ROSE_, MARIGOLD, (.02, .3, .28))):
    bottle(r, f, -.42 + .13 * i, .05, .76, .45, t)
for i in range(6):                                         # bangles on a stand
    r.at, r.tint = (lambda u, d, h, i=i, f=f: f(.35 + h, .02 + u, .87 + d)), (MARIGOLD, (.75, .12, .08), LIME)[i % 3]
    r.hoop(0, 0, -.08 + .032 * i, .045, .008, "steel", 12, 4)
r.tint = WHITE
bar(r, f, [(.24, .02, .87), (.46, .02, .87)], .012, "wood", WHITE, 6), box(r, f, .33, 0, .76, .37, .04, .87, "wood"), block(f, -.6, -.22, 0, .6, .23, .76), lamp(-3.35, YB - .6, U + 2.1, 8, .3)
r.chair(-2.45, 1.2, 150, OCHRE, U, 1.), r.side_table(-3.35, .75, U, .5, .2, "wood"), r.vase(place(-3.35, .75, U), .5, .55, IVORY, ROSE_)
spot("house_reading", "sit", -2.45, 1.2, U + .45, 150)
f = place(XL - .22, 5.4, U, -90)                           # chest of drawers with folded saris
box(r, f, -.7, -.2, .08, .7, .22, .9, "wood", WHITE, .012, ""), box(r, f, -.73, -.23, .9, .73, .22, .94, "wood", WHITE, .008, "")
for i in range(3):
    for s in (-1, 1):
        a, b = sorted((s * .02, s * .67))
        box(r, f, a, -.215, .12 + .26 * i, b, -.2, .35 + .26 * i, "wood", WHITE, .008, "k"), turned(r, f, [(0, -.045), (.02, -.035), (.012, 0)], "gold", (a + b) / 2, -.215, .235 + .26 * i, 8, WHITE, "d")
for i, t in enumerate(((.75, .12, .08), MARIGOLD, (.35, .05, .3), (.02, .3, .28), ROSE_)):
    box(r, f, -.55, -.12, .94 + .05 * i, -.1, .15, .985 + .05 * i, "cloth", t, .015, "b"), box(r, f, -.55, -.125, .95 + .05 * i, -.1, -.12, .965 + .05 * i, "gold")
pot(r, f, .35, 0, .94, 1., BLUE, "paint"), bush(r, *f(.35, 0, 0)[:2], U + 1.18, .32, 17), block(f, -.73, -.23, 0, .73, .22, .94), r.picture(east, YB - 5.4, U + 1.75, .6, "sherini", 0, "pictures", "wood", .04), r.picture(east, YB - 4.4, U + 1.75, .6, "sheru", 0, "pictures", "wood", .04)
r.palm(-6.3, .75, U, .85, 1.4), lamp(-4.3, 5.4, C2 - .75, 54, .35), lamp(-4.2, 1.6, C2 - .5, 16, .3), lamp(-4.2, 8.4, C2 - .5, 18, .3)
door("outside", "house_bedroom", FRONT[2][0], 0, FRONT[2][1], Y0, LU, HU), door("outside", "house_bedroom", -W, WEST[2][0], -R, WEST[2][1], LU, HU), door("house_hall", "house_bedroom", XL, UDOOR[0], -H, UDOOR[1], U, U + 2.1)

# ================================================================== the children's room
r = Room("house_kids", rect(XK, Y0, R, YB), U, C2, IVORY, [(0, *UDOOR, U, U + 2.1, "bare", 0), (3, *FRONT[3], "bare", .3), *[(2, *w, "bare", .3) for w in EAST[2:]]])
inside.append(r)
SKY_ = (.32, .62, .85)
shell(r, SKY_, (.95, .91, .8), 1., MARIGOLD, BLUE)
west, north, east, south = [r.side(i)[0] for i in range(4)]
door_in(r, west, UDOOR[0] - Y0, UDOOR[1] - Y0, U, U + 2.1), window_in(r, south, R - 5.1, R - 3.3, LU, HU, MARIGOLD)
for a, b, lo, hi in EAST[2:]:
    window_in(r, east, YB - b, YB - a, lo, hi, MARIGOLD)
planks(r, XK, Y0, R, YB, U, (.58, .38, .2), .16, 1.9, "y", 7), ceiling(r, XK, Y0, R, YB, C2, "plaster", IVORY)
for i in range(8):
    y = Y0 + (YB - Y0) * (i + .5) / 8
    box(r, front(), XK, y - .06, C2 - .14, R, y + .06, C2, "wood", WHITE, .01, "tlr")
r.rug(2.6, 3.2, 5.4, 6.0, U, [BLUE, (.14, MARIGOLD), (.4, SKY_), (.12, IVORY), (1, (.8, .2, .1))])
f = place(4.0, 4.6, U, 20)                                 # carrom board on the rug
box(r, f, -.4, -.4, .1, .4, .4, .14, "wood", (.9, .75, .5), .0, ""), box(r, f, -.36, -.36, .14, .36, .36, .145, "paint", (.82, .6, .32), 0, "b")
for s in (-1, 1):
    box(r, f, s * .38 - .025, -.405, .1, s * .38 + .025, .405, .175, "wood", WHITE, .006, "b"), box(r, f, -.405, s * .38 - .025, .1, .405, s * .38 + .025, .175, "wood", WHITE, .006, "b"), box(r, f, s * .34 - .03, -.34, 0, s * .34 + .03, .34, .1, "wood", WHITE, 0, "tb")
    for q in (-1, 1):
        turned(r, f, [(.035, 0), (0, .001)], "black", s * .32, q * .32, .1455, 12)
    for a, b, c, e in ((-.24, s * .25 - .004, .24, s * .25 + .004), (-.24, s * .29 - .004, .24, s * .29 + .004), (s * .25 - .004, -.24, s * .25 + .004, .24), (s * .29 - .004, -.24, s * .29 + .004, .24)):
        box(r, f, a, b, .145, c, e, .1462, "paint", (.4, .05, .03), 0, "b")
for i in range(17):
    a, q = 2.4 * i, .036 * math.sqrt(i) * (1 if i < 11 else 1.7)
    turned(r, f, [(.016, 0), (.016, .008), (0, .009)], "paint", q * math.cos(a), q * math.sin(a), .1455, 10, (.8, .05, .05) if i == 0 else (.03, .03, .03) if i % 2 else (.9, .78, .55))
turned(r, f, [(.021, 0), (.021, .009), (0, .01)], "paint", .05, -.27, .1455, 12, SKY_)
for i, a in enumerate((0, 90, 180)):
    h = place(4. + .85 * math.sin(math.radians(a + 20)), 4.6 - .85 * math.cos(math.radians(a + 20)), U, a + 200)
    r.tint, r.at = ((.8, .2, .1), MARIGOLD, BLUE)[i], h
    r.lathe([(.0, 0), (.24, .0), (.29, .05), (.25, .12), (0, .13)], 18, "cloth")
    r.tint = WHITE
    spot(f"house_carrom_{i}", "floor", *h(0, 0, 0)[:2], U + .13, a + 200)
block(f, -.4, -.4, 0, .4, .4, .18)
f = place(R - .52, 8.6, U, 0)                              # bed in the back corner, rocket cover
box(r, f, -.47, -1.02, .12, .47, 1.04, .32, "wood", WHITE, .02, ""), box(r, f, -.5, 1.0, 0, .5, 1.08, 1.0, "paint", BLUE, .03, "b"), box(r, f, -.5, -1.08, 0, .5, -1.0, .62, "paint", BLUE, .03, "b"), pillow(r, f, -.45, -1., .32, .45, 1., .5, IVORY, .06), pillow(r, f, -.48, -1., .38, .48, .45, .54, SKY_, .07), pillow(r, f, -.33, .5, .5, .33, .9, .66, MARIGOLD, .07)
for i in range(14):
    a, b = g_.uniform(-.38, .38), g_.uniform(-.92, .36)
    star = [(a + (.055 if k % 2 == 0 else .024) * math.cos(tau * k / 10 + i), b + (.055 if k % 2 == 0 else .024) * math.sin(tau * k / 10 + i), .543) for k in range(10)]
    for k in range(10):
        flat(r, f, [(a, b, .544), star[k], star[(k + 1) % 10]], "cloth", MARIGOLD if i % 3 else IVORY)
block(f, -.5, -1.08, 0, .5, 1.08, .55), spot("house_kid_bed", "sit", R - 1.05, 8.4, U + .52, -90)
f = place(R - .34, 5., U, -90)                              # desk between the windows
box(r, f, -.75, -.32, .7, .75, .33, .74, "wood", WHITE, .01, ""), box(r, f, .3, -.28, .06, .73, .3, .7, "paint", BLUE, .01, ""), box(r, f, -.73, -.28, 0, -.68, .3, .7, "wood", WHITE, 0, "tb")
for i in range(3):
    box(r, f, .33, -.295, .1 + .2 * i, .7, -.28, .27 + .2 * i, "paint", SKY_, .006, "k"), turned(r, f, [(0, -.04), (.018, -.03), (.01, 0)], "gold", .515, -.295, .19 + .2 * i, 8, WHITE, "d")
block(f, -.75, -.32, 0, .75, .33, .74), r.books(place(R - .34, 5., U, -90), .28, .7, .02, .74, 77), wood_chair(r, R - 1.05, 5.1, U, 90, (.8, .2, .1), "house_desk")
turned(r, f, [(.08, 0), (.08, .015), (.015, .03), (.015, .09)], "wood", -.45, .05, .74, 14), turned(r, f, [(0, -.12), (.07, -.1), (.115, -.04), (.115, .04), (.07, .1), (0, .12)], "paint", -.45, .05, .95, 18, (.05, .3, .6))
for i in range(5):                                         # land on the globe
    a, h = tau * i / 5 + .4, .05 * math.sin(3 * i)
    c = math.sqrt(max(.0, .117 ** 2 - h * h))
    p = [(-.45 + c * math.cos(a + u), .05 + c * math.sin(a + u), .95 + h + v) for u, v in ((-.35, -.02), (.1, -.05), (.35, .01), (.1, .05), (-.25, .04))]
    flat(r, f, p, "paint", (.25, .5, .12))
r.at = lambda u, d, h: f(-.45 + u, .05 + h, .95 + d)
r.hoop(0, 0, 0, .135, .006, "gold", 22, 4)
bar(r, f, [(.05, .2, .74), (.05, .2, 1.05), (-.04, .02, 1.2)], .01, "black", WHITE, 6), turned(r, f, [(.07, 0), (.04, .07), (0, .08)], "paint", -.05, 0, 1.13, 12, MARIGOLD), lamp(R - .4, 5.05, U + 1.1, 5, .06), box(r, f, -.2, -.2, .741, .12, .02, .75, "paint", IVORY, 0, "b")
# shelf with toys, cricket things and kites
for k in range(3):
    box(r, west, 2.8, -.32, U + .02 + .42 * k, 5.2, 0, U + .05 + .42 * k, "wood", WHITE, 0, "k")
box(r, west, 2.76, -.34, U + 1.26, 5.24, 0, U + 1.3, "wood", WHITE, .008, "k")
for a in (2.76, 3.57, 4.38, 5.2):
    box(r, west, a, -.33, U, a + .04, 0, U + 1.26, "wood", WHITE, 0, "kbt")
for k in range(3):
    for i in range(3):
        a, h = 2.8 + .81 * i, U + .05 + .42 * k
        w = (k + i) % 4
        if w == 0:
            r.books(west, a + .05, a + .7, -.26, h, 90 + i + k)
        elif w == 1:
            box(r, west, a + .1, -.28, h, a + .68, -.03, h + .28, "paint", (MARIGOLD, SKY_, (.8, .2, .1))[(i + k) % 3], .02, "b"), box(r, west, a + .3, -.285, h + .17, a + .48, -.28, h + .21, "black")
        elif w == 2:                                       # a wooden lorry in truck-art colours
            t = lambda u, d, v, a=a, h=h: west(a + .12 + u, -.17 + d, h + v)
            box(r, t, .0, -.08, .05, .38, .08, .22, "paint", (.8, .2, .1), .008, ""), box(r, t, .4, -.08, .05, .55, .08, .25, "paint", MARIGOLD, .015, ""), box(r, t, .45, -.085, .14, .53, -.08, .21, "paint", SKY_), box(r, t, .0, -.084, .11, .38, -.08, .15, "paint", LIME, 0, "k")
            for u in (.08, .28, .47):
                turned(r, t, [(0, -.1), (.045, -.1), (.045, -.07), (0, -.07)], "rubber", u, 0, .045, 12, TYRE, "d")
        else:
            for j in range(3):
                q = (.09, .075, .06)[j]
                turned(r, west, [(0, 0), (q * .7, q * .3), (q, q), (q * .7, q * 1.7), (0, q * 2)], "paint", a + .14 + .22 * j, -.16, h, 12, ((.8, .2, .1), LIME, MARIGOLD)[j])
block(west, 2.76, -.34, U, 5.24, 0, U + 1.3)
turned(r, west, [(.02, 0), (.1, .04), (.13, .1), (.06, .16), (0, .17)], "wood", 3.1, -.17, U + 1.3, 14)
f = lambda u, d, h: west(4.1 + u, -.17 + d, U + 1.3 + h)  # toy fishing boat
flat(r, f, [(-.3, -.07, .14), (.25, -.07, .14), (.2, -.03, .02), (-.22, -.03, .02)], "paint", BLUE), flat(r, f, [(-.22, .03, .02), (.2, .03, .02), (.25, .07, .14), (-.3, .07, .14)], "paint", BLUE), flat(r, f, [(.25, -.07, .14), (.42, 0, .2), (.2, 0, .02), (.2, -.03, .02)], "paint", BLUE), flat(r, f, [(-.3, -.07, .13), (.25, -.07, .13), (.4, 0, .15), (.25, .07, .13), (-.3, .07, .13)], "wood")
bar(r, f, [(0, 0, .1), (0, 0, .62)], .008, "wood", WHITE, 5), flat(r, f, [(.02, -.005, .2), (.32, -.005, .2), (.02, -.005, .6)], "cloth", MARIGOLD), flat(r, f, [(-.02, -.005, .2), (-.02, -.005, .52), (-.24, -.005, .2)], "cloth", IVORY)
f = place(XK + .3, 6.1, U, 90)                              # bat, ball and stumps leaning on the wall
for i in range(3):
    turned(r, f, [(.016, 0), (.016, .7), (0, .72)], "wood", -.1 + .1 * i, -.05, .03, 8)
box(r, f, -.15, -.12, 0, .15, .02, .03, "wood", WHITE, .008, "b"), box(r, f, -.09, -.06, .74, .09, -.04, .755, "wood")
q = lambda u, d, h: f(.42 + u, .22 - .24 * (1 - h / .9) + d - .02, h)
box(r, q, -.055, -.02, .02, .055, .025, .58, "wood", WHITE, .012, ""), bar(r, q, [(0, 0, .57), (0, 0, .88)], .017, "rubber", (.75, .1, .08), 8), turned(r, f, [(0, 0), (.026, .01), (.037, .037), (.026, .063), (0, .074)], "paint", .3, -.2, 0, 10, (.6, .04, .03))
for i, (u, h, s, a, t, b) in enumerate(((6.35, 1.95, .34, .2, (.8, .2, .1), MARIGOLD), (6.95, 1.5, .26, -.25, SKY_, IVORY), (2.2, 1.9, .3, .1, LIME, (.35, .05, .3)))):       # paper kites
    raw = lambda x, y: (u + x * math.cos(a) - y * math.sin(a), -.04, U + h + x * math.sin(a) + y * math.cos(a))
    flat(r, west, [raw(-s, 0), raw(0, -s), raw(0, s)], "cloth", t), flat(r, west, [raw(0, -s), raw(s, 0), raw(0, s)], "cloth", b), bar(r, west, [raw(-s, 0), raw(0, .1 * s), raw(s, 0)], .006, "wood", WHITE, 4), bar(r, west, [raw(0, -s), raw(0, s)], .006, "wood", WHITE, 4)
    bar(r, west, [raw(.03 * math.sin(j * 1.8), -s - .07 * j) for j in range(6)], .005, "cloth", t, 4)
r.picture(north, 1.35, U + 1.75, .85, "bike", 0, "pictures", "wood", .04), r.picture(north, 2.55, U + 1.75, .85, "car", 0, "pictures", "wood", .04), r.picture(west, 4., U + 2.15, .55, "chhota_sheru", 0, "pictures", "wood", .04)
for i in range(12):                                        # bunting along the ceiling
    for y, k in ((3., 0), (6.6, 1)):
        x = XK + (R - XK) * (i + .5) / 12
        h = C2 - .22 - .28 * 4 * ((i + .5) / 12) * (1 - (i + .5) / 12)
        for s in ((x - .13, x + .13), (x + .13, x - .13)):
            flat(r, front(), [(s[0], y, h), (x, y, h - .24), (s[1], y, h)], "cloth", (MARIGOLD, (.8, .2, .1), SKY_, LIME)[(i + k) % 4])
for y in (3., 6.6):
    bar(r, front(), [(XK + (R - XK) * i / 12, y, C2 - .215 - .28 * 4 * (i / 12) * (1 - i / 12)) for i in range(13)], .005, "black", WHITE, 3)
f = front(5.6, 1.2)                                        # beanbag by the front window
turned(r, f, [(.3, 0), (.46, .1), (.46, .28), (.3, .45), (.12, .56), (0, .58)], "cloth", 0, 0, U, 18, (.8, .2, .1)), block(place(5.6, 1.2, U), -.35, -.35, 0, .35, .35, .45), r.palm(2.25, .75, U, .8, 1.2)
f = front(4.25, 4.6)                                       # paper lantern in the middle
bar(r, f, [(0, 0, C2 - .14), (0, 0, C2 - .6)], .005, "black", WHITE, 4), turned(r, f, [(0, 0), (.14, .05), (.22, .16), (.22, .26), (.14, .37), (0, .42)], "light", 0, 0, C2 - 1.02, 16, (1, .8, .5))
lamp(4.25, 4.6, C2 - 1.1, 46, .3), lamp(4.25, 1.6, C2 - .5, 14, .3), lamp(4.1, 8.4, C2 - .5, 20, .3)
door("outside", "house_kids", FRONT[3][0], 0, FRONT[3][1], Y0, LU, HU)
for a, b, lo, hi in EAST[2:]:
    door("outside", "house_kids", R, a, W, b, lo, hi)
door("house_hall", "house_kids", H, UDOOR[0], XK, UDOOR[1], U, U + 2.1)

# ================================================================== walls for the player
walls("x", 0, Y0, -W, W, [(*ENTRY, F, F + 2.3)], 0, TOPZ), walls("x", YB, D, -W, W, [], 0, TOPZ), walls("y", -W, -R, 0, D, [], 0, TOPZ), walls("y", R, W, 0, D, [], 0, TOPZ)
for a, b in ((XL, -H), (H, XK)):
    walls("y", a, b, Y0, YB, [(*DDOOR, F, F + 2.1), (*UDOOR, U, U + 2.1)], 0, TOPZ)
VD = 2.9                                                   # veranda
block(house, -W, -VD, -.5, W, D, F), block(house, -W, 0, C, -H, D, U), block(house, H, 0, C, W, D, U), block(house, -W, 0, C2, W, D, TOPZ)
for i in range(2):
    block(house, -1.4, -VD - .34 * (2 - i), -.3, 1.4, -VD, .15 * (i + 1))
PILLARS = [-6.7, -4.2, -1.55, 1.55, 4.2, 6.7]
for x in PILLARS:
    block(place(x, -VD + .22, F), -.14, -.14, 0, .14, .14, 2.6)
GX, GY = 9.2, -7.                                          # garden wall
for a, b in ((-GX, -1.7), (1.7, GX)):
    block(house, a, GY - .12, 0, b, GY + .12, 1.05)
for x in (-GX, GX):
    block(house, x - .12, GY, 0, x + .12, D + .6, 1.05)

# ================================================================== front door
for s, name in ((-1, "left"), (1, "right")):
    a, b = (ENTRY[0] + .02, -.004) if s < 0 else (.004, ENTRY[1] - .02)
    p, at = Part(f"door_{name}"), front(0, .12)
    box(p, at, a, -.03, F + .02, b, .03, F + 2.28, "paint", BLUE, .006, "")
    for f, sgn in ((at, 1), (back(.12), -1)):
        c, e = (a, b) if sgn > 0 else (-b, -a)
        p.at = f
        for z0, z1 in ((F + .16, F + .7), (F + .82, F + 1.36), (F + 1.48, F + 2.1)):
            p.at = f
            p.panel(c + .1, z0, e - .1, z1, "paint", .05, .02, -.03)
            for u in (c + .2, (c + e) / 2, e - .2):        # brass studs
                turned(p, f, [(0, -.03), (.022, -.018), (.028, 0)], "gold", u, -.03, (z0 + z1) / 2, 8, WHITE, "d")
        h = (b - .06) * sgn if s < 0 else (a + .06) * sgn
        turned(p, f, [(0, -.045), (.02, -.04), (.035, 0)], "gold", h, -.03, F + 1.42, 10, WHITE, "d")
        p.at = lambda u, d, z, f=f, h=h: f(h + u, -.055 - z, F + 1.36 + d)
        p.hoop(0, 0, 0, .06, .01, "gold", 14, 5)
    loose.append((p, (a if s < 0 else b, .12, F)))


# ================================================================== outside
def tiles(p, x0, x1, low, high, pitch, course):
    """Clay roof tiles from the eaves (y, z) up to the ridge (y, z). Every tile has its own shade."""
    (ya, za), (yb, zb) = low, high
    long = math.hypot(yb - ya, zb - za)
    n, m = max(1, round((x1 - x0) / pitch)), max(1, round(long / course))
    s = 1 if yb > ya else -1
    ny, nz = -s * (zb - za) / long, abs(yb - ya) / long    # out of the roof
    f = front()
    prof = ((0, 0), (.3, .06), (.65, .06), (1, 0)) if building.LOD == 0 else ((0, 0), (.4, .06), (.8, 0), (1, 0)) if building.LOD == 1 else ((0, 0), (1, 0))
    for k in range(m):
        t0, t1 = k / m, min(1, (k + 1) / m + .02)
        for i in range(n):
            v = g_.uniform(.72, 1.2)
            tint = tuple(min(1, c * v * w) for c, w in zip(CLAY, (1, g_.uniform(.85, 1.15), g_.uniform(.8, 1.2))))
            for (a, h0), (b, h1) in zip(prof, prof[1:]):
                q = lambda t, a, h: (x0 + (x1 - x0) * (i + a) / n, ya + (yb - ya) * t + ny * h, za + (zb - za) * t + nz * h)
                lift = .045 if building.LOD < 2 else 0
                face = [q(t0, a, h0 + lift), q(t0, b, h1 + lift), q(t1, b, h1), q(t1, a, h0)]
                flat(p, f, face if s > 0 else face[::-1], "paint", tint)
                if building.LOD == 0 and k == 0:           # open ends at the eaves
                    e = [q(0, a, -.02), q(0, b, -.02), q(0, b, h1 + lift), q(0, a, h0 + lift)]
                    flat(p, f, e if s > 0 else e[::-1], "paint", tuple(c * .6 for c in tint))


def soffit(p, x0, x1, low, high, drop=.03):
    (ya, za), (yb, zb) = low, high
    face = [(x0, yb, zb - drop), (x1, yb, zb - drop), (x1, ya, za - drop), (x0, ya, za - drop)]
    flat(p, front(), face if yb > ya else face[::-1], "wood")


def ridge(p, x0, x1, y, z, along="x"):
    n = max(1, round((x1 - x0) / (.42 if building.LOD == 0 else 2)))
    for i in range(n):
        a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n + .03
        v = g_.uniform(.75, 1.15)
        ring = [(math.cos(w) * .15, math.sin(w) * .13) for w in (math.pi * k / 4 for k in range(5))]
        for (c, e), (g, h) in zip(ring, ring[1:]):
            face = [(a, y + c, z + e), (a, y + g, z + h), (b, y + g, z + h), (b, y + c, z + e)] if along == "x" else [(y + g, a, z + h), (y + c, a, z + e), (y + c, b, z + e), (y + g, b, z + h)]
            flat(p, front(), face, "paint", tuple(q * v for q in CLAY))


RY, RZ, EY, EZ = 5., 9.6, .75, 6.5                         # ridge, eaves: how far out and how high
for level in (0, 1, 2):
    building.LOD = level
    g_ = np.random.default_rng(12)
    p, f = Part("out"), front()
    soft = 0
    # walls with their windows
    fh = [(a, lo, b, hi, 0) for a, b, lo, hi in FRONT] + [(ENTRY[0], F, ENTRY[1], F + 2.3, 0)]
    sides = [(f, -W, W, fh), (left(-W), -D, 0, [(-b, lo, -a, hi, 0) for a, b, lo, hi in WEST]), (right(W), 0, D, [(a, lo, b, hi, 0) for a, b, lo, hi in EAST]), (back(D), -W, W, [(-BACK[1], BACK[2], -BACK[0], BACK[3], 0)])]
    for side, (q, u0, u1, holes) in enumerate(sides):
        p.at, p.tint = q, OCHRE
        p.wall(u0, 0, u1, TOPZ, holes, "plaster")
        p.tint = WHITE
        for z0, z1, o, t in ((0, F, .06, OXIDE), (C + .02, C + .2, .05, IVORY), (TOPZ - .4, TOPZ - .2, .06, IVORY)):
            e = .003 * (side % 2)                          # corners overlap, but never in the same plane
            box(p, q, u0 - o + e, -o + e, z0, u1 + o - e, 0, z1 - e, "paint", t, soft, "kb")
        if level == 0:                                     # red and white stripes on the base, as on village homes
            n = round((u1 - u0) / .7)
            for i in range(n):
                a = u0 + (u1 - u0) * (i + .25) / n
                box(p, q, a, -.065, .02, a + .33, -.06, F - .03, "paint", IVORY, 0, "k")
        for a, lo, b, hi, _ in holes:
            if lo == F:
                continue
            for s in (0, 1):                               # sides of the hole
                u = (a, b)[s]
                e = [(u, 0, lo), (u, .3, lo), (u, .3, hi), (u, 0, hi)]
                flat(p, q, e if s == 0 else e[::-1], "plaster", OCHRE)
            box(p, q, a - .12, -.1, lo - .1, b + .12, .3, lo, "paint", IVORY, soft, "k")
            for c, e, g, h in ((a - .1, lo, a, hi + .1), (b, lo, b + .1, hi + .1), (a, hi, b, hi + .1)):
                box(p, q, c, -.04, e, g, 0, h, "paint", IVORY, soft, "k")
            if level < 2:
                mullions(p, q, a, lo, b, hi, 2 if b - a < 1.7 else 3, (lo + (hi - lo) * .68,), .1, .06, .07, "wood")
                for s in (-1, 1):                          # open wooden shutters
                    u = b + .13 if s > 0 else a - .13
                    w = .5 if b - a > 1.5 else .42
                    c, e = sorted((u, u + s * w))
                    box(p, q, c, -.05, lo, e, -.01, hi, "paint", BLUE, soft, "k")
                    if level == 0:
                        for i in range(8):
                            h = lo + .1 + (hi - lo - .22) * i / 8
                            flat(p, q, [(c + .05, -.052, h), (e - .05, -.052, h), (e - .05, -.075, h + .11), (c + .05, -.075, h + .11)], "paint", (.035, .18, .46))
                if lo > U:                                 # small tiled hoods upstairs
                    for i in range(round((b - a + .5) / .25) if level == 0 else 1):
                        n = round((b - a + .5) / .25) if level == 0 else 1
                        c, e = a - .25 + (b - a + .5) * i / n, a - .25 + (b - a + .5) * (i + 1) / n
                        v = g_.uniform(.75, 1.15)
                        flat(p, q, [(c, -.5, hi + .14), (e - .02, -.5, hi + .14), (e - .02, 0, hi + .42), (c, 0, hi + .42)], "paint", tuple(k * v for k in CLAY))
                    flat(p, q, [(a - .25, 0, hi + .38), (b + .25, 0, hi + .38), (b + .25, -.5, hi + .12), (a - .25, -.5, hi + .12)], "wood")
    c = ENTRY
    for s in (0, 1):
        u = c[s]
        e = [(u, 0, F), (u, .3, F), (u, .3, F + 2.3), (u, 0, F + 2.3)]
        flat(p, f, e if s == 0 else e[::-1], "wood")
    flat(p, f, [(c[0], .3, F + 2.3), (c[1], .3, F + 2.3), (c[1], 0, F + 2.3), (c[0], 0, F + 2.3)], "wood"), floor(p, c[0], 0, c[1], Y0, F + .002, "paint", MARIGOLD)
    for a, b, e, h in ((c[0] - .18, F, c[0], F + 2.48), (c[1], F, c[1] + .18, F + 2.48), (c[0], F + 2.3, c[1], F + 2.48)):
        box(p, f, a, -.07, b, e, 0, h, "wood", WHITE, soft, "k")
    # roof
    pit, course = ((.37, 1.), (.62, 1.5), (4, 4))[level]
    tiles(p, -W - .7, W + .7, (-EY, EZ), (RY, RZ), pit, course), tiles(p, -W - .7, W + .7, (D + EY, EZ), (RY, RZ), pit * (1 if level else 1.5), course), ridge(p, -W - .75, W + .72, RY, RZ)
    soffit(p, -W - .7, W + .7, (-EY, EZ), (RY, RZ)), soffit(p, -W - .7, W + .7, (D + EY, EZ), (RY, RZ))
    for q, u0, u1 in ((left(-W), -D, 0), (right(W), 0, D)):   # gable ends
        z1 = EZ + (RZ - EZ) * EY / (RY + EY)
        flat(p, q, [(u0, 0, TOPZ), (u1, 0, TOPZ), (u1, 0, z1 - .03), ((u0 + u1) / 2, 0, RZ - .05), (u0, 0, z1 - .03)], "plaster", OCHRE)
        if level < 2:
            m = (u0 + u1) / 2
            turned(p, q, [(0, -.03), (.42, -.03), (.42, 0)], "paint", m, 0, 7.9, 20, BLUE, "d")
            for i in range(8):
                a = tau * i / 8
                box(p, q, m + .27 * math.cos(a) - .05, -.045, 7.9 + .27 * math.sin(a) - .05, m + .27 * math.cos(a) + .05, -.03, 7.9 + .27 * math.sin(a) + .05, "paint", MARIGOLD, 0, "k")
            turned(p, q, [(.42, 0), (.42, -.05), (.52, -.05), (.52, 0)][::-1], "paint", m, 0, 7.9, 20, IVORY, "d")
    for x, s in ((-W - .7, -1), (W + .7, 1)):              # boards along the gables
        for (ya, za), (yb, zb) in (((-EY, EZ), (RY, RZ)), ((D + EY, EZ), (RY, RZ))):
            e = [(x, ya, za - .16), (x, yb, zb - .16), (x, yb, zb + .05), (x, ya, za + .05)]
            flat(p, f, e if (s > 0) == (yb > ya) else e[::-1], "wood"), flat(p, f, [(a - s * .05, b, h) for a, b, h in (e[::-1] if (s > 0) == (yb > ya) else e)], "wood")
    # small gable over the middle of the front
    GW, GZ = 1.75, 8.35
    m = (GZ - 6.5) / GW
    for s in (-1, 1):
        n, k_ = ((7, 1), (4, 1), (1, 1))[level]
        for i in range(n):
            a, b = i / n, (i + 1) / n
            v = g_.uniform(.8, 1.15)
            u0, u1 = s * GW * (1 - a) * 1.15, s * GW * (1 - b) * 1.15
            z0, z1 = GZ - abs(u0) * m, GZ - abs(u1) * m
            e = [(u0, -1.05, z0 + .05), (u0, 3.6, z0 + .05), (u1, 3.6, z1 + .02), (u1, -1.05, z1 + .02)]
            flat(p, f, e if s > 0 else e[::-1], "paint", tuple(c * v for c in CLAY))
        e = [(0, -1.05, GZ - .03), (0, 2., GZ - .03), (s * GW * 1.15, 2., GZ - GW * 1.15 * m - .03), (s * GW * 1.15, -1.05, GZ - GW * 1.15 * m - .03)]
        flat(p, f, e if s > 0 else e[::-1], "wood")
        e = [(0, -1.06, GZ - .18), (0, -1.06, GZ + .05), (s * GW * 1.15, -1.06, GZ - GW * 1.15 * m + .05), (s * GW * 1.15, -1.06, GZ - GW * 1.15 * m - .18)]
        flat(p, f, e if s < 0 else e[::-1], "wood")
    ridge(p, -1.08, 3., 0, GZ, "y"), flat(p, f, [(-GW, -.02, 6.5), (GW, -.02, 6.5), (0, -.02, GZ - .04)], "plaster", IVORY)
    if level < 2:                                          # a brass sun in the gable
        turned(p, f, [(0, -.05), (.17, -.04), (.2, 0)], "gold", 0, -.02, 7.2, 18, WHITE, "d")
        for i in range(12):
            a = tau * i / 12
            flat(p, f, [(.23 * math.cos(a - .12), -.04, 7.2 + .23 * math.sin(a - .12)), (.23 * math.cos(a + .12), -.04, 7.2 + .23 * math.sin(a + .12)), (.42 * math.cos(a), -.04, 7.2 + .42 * math.sin(a))], "gold")
    # veranda
    if level < 2:
        slabs(p, -W, -VD, W, 0, F + .001, .5 if level == 0 else 1.6, OXIDE, .005, 13, .1), muggu(p, 0, -1.45, F + .006, 1.05, IVORY, 8, .03)
    else:
        floor(p, -W, -VD, W, 0, F, "paint", OXIDE)
    for q, u0, u1 in ((front(0, -VD), -W, W), (left(-W), 0, VD), (right(W), -VD, 0)):
        flat(p, q, [(u0, 0, -.2), (u1, 0, -.2), (u1, 0, F), (u0, 0, F)], "paint", OXIDE), box(p, q, u0 - .04, -.04, F - .07, u1 + .04, 0, F, "stone", WHITE, 0, "k")
    for i in range(2):
        box(p, f, -1.4, -VD - .34 * (2 - i), 0, 1.4, -VD, .15 * (i + 1), "paint", OXIDE, soft, "bk")
    VE, VL, VH = -VD - .55, 2.92, 3.62                     # veranda roof: outer edge, its height, height at the wall
    tiles(p, -W - .45, W + .45, (VE, VL), (0, VH), pit, course), soffit(p, -W - .45, W + .45, (VE, VL), (0, VH))
    for s in (-1, 1):
        q = right(W + .44) if s > 0 else left(-W - .44)
        e = [(VE, 0, VL - .13), (0, 0, VH - .13), (0, 0, VH + .05), (VE, 0, VL + .05)] if s > 0 else [(0, 0, VH - .13), (-VE, 0, VL - .13), (-VE, 0, VL + .05), (0, 0, VH + .05)]
        flat(p, q, e, "wood")
    box(p, f, -W - .1, -VD + .13, 2.98, W + .1, -VD + .31, 3.02, "wood", WHITE, 0, ""), box(p, f, -W - .1, -VD + .12, 2.78, W + .1, -VD + .32, 2.98, "wood", WHITE, soft, "")
    if level == 0:
        for i in range(24):                                # rafters
            x = -W + 2 * W * (i + .5) / 24
            e = lambda u, d, z: (x + u, d, VL + (VH - VL) * (d - VE) / -VE + z)
            box(p, e, -.03, VE + .05, -.13, .03, 0, -.03, "wood", WHITE, 0, "tk")
    for x in PILLARS:                                      # turned teak pillars on stone feet
        q = front(x, -VD + .22)
        box(p, q, -.16, -.16, F, .16, .16, F + .28, "stone", WHITE, soft, "b")
        if level < 2:
            turned(p, q, [(.13, 0), (.13, .05), (.09, .1), (.12, .2), (.1, .3), (.085, 1.5), (.11, 1.58), (.085, 1.66), (.14, 1.82), (.14, 1.88)], "wood", 0, 0, F + .28, 10 if level == 0 else 7), box(p, q, -.17, -.1, F + 2.16, .17, .1, F + 2.35, "wood", WHITE, soft, "")
            if level == 0:
                turned(p, q, [(.1, 0), (.125, .03), (.1, .06)], "gold", 0, 0, F + .58, 14)
                for s in (-1, 1):
                    bar(p, q, [(s * .08, 0, F + 1.85), (s * .22, 0, F + 1.98), (s * .42, 0, F + 2.3)], .035, "wood", WHITE, 5)
        else:
            box(p, q, -.1, -.1, F + .28, .1, .1, F + 2.35, "wood")
    for x0, x1 in ((-6.55, -1.7), (1.7, 6.55)):            # low seat between the pillars
        box(p, f, x0, -VD + .05, F, x1, -VD + .4, F + .38, "paint", OCHRE, soft, "b"), box(p, f, x0 - .03, -VD + .02, F + .38, x1 + .03, -VD + .43, F + .43, "paint", OXIDE, soft, "")
        if level == 0:
            block(house, x0, -VD + .05, F, x1, -VD + .4, F + .43)
    if level == 0:
        garland(p, front(0, -.1), -.95, .95, F + 2.42, .2, 24, True, .045), garland(p, front(0, -VD + .1), -1.5, 1.5, 2.8, .3, 34, True, .05)
        for x, yaw, nm in ((-3.1, 25, "a"), (-5.4, -20, "b"), (3.4, -20, "c")):       # planter chairs and a little table
            h = place(x, -1.0, F, yaw)
            for u in (-.32, .27):
                box(p, h, u, -.5, 0, u + .05, -.45, .6, "wood", WHITE, 0, "b"), box(p, h, u, .3, 0, u + .05, .35, .5, "wood", WHITE, 0, "b"), box(p, h, u - .02, -.62, .58, u + .07, .35, .62, "wood", WHITE, .008, "")
            for a, b in zip(((-.45, .4), (.2, .3), (.62, .98)), ((.2, .3), (.62, .98))):
                flat(p, h, [(-.27, a[0], a[1]), (.27, a[0], a[1]), (.27, b[0], b[1]), (-.27, b[0], b[1])], "cloth", (.86, .72, .48)), flat(p, h, [(-.27, b[0], b[1] - .012), (.27, b[0], b[1] - .012), (.27, a[0], a[1] - .012), (-.27, a[0], a[1] - .012)], "cloth", (.6, .48, .3))
            for u in (-.31, .27):
                bar(p, h, [(u + .02, -.47, .4), (u + .02, .2, .3), (u + .02, .63, .99)], .022, "wood", WHITE, 5)
            block(h, -.34, -.5, 0, .34, .5, .7), spot(f"house_veranda_{nm}", "sit", *h(0, 0, 0)[:2], F + .36, yaw)
        q = front(-4.25, -.95)
        turned(p, q, [(.2, 0), (.03, .03), (.03, .45), (.26, .48), (.26, .51), (0, .51)], "wood", 0, 0, F, 14), cup(p, q, .06, 0, F + .51, 1.1, IVORY), box(p, q, -.2, -.1, F + .51, .02, .12, F + .53, "paint", IVORY, 0, "b"), block(place(-4.25, -.95, F), -.2, -.2, 0, .2, .2, .51)
        for x, t in ((-1.25, CLAY), (1.25, CLAY), (6.3, BLUE), (-6.35, BLUE)):
            q = front(x, -.45)
            turned(p, q, [(.16, 0), (.2, .1), (.24, .34), (.27, .36), (.27, .42), (.22, .42), (.21, .36), (0, .36)], "paint", 0, 0, F, 16, t), bush(p, x, -.45, F + .36, .85, int(x * 7) + 80), block(place(x, -.45, F), -.22, -.22, 0, .22, .22, .8)
        for s in (-1, 1):                                  # lanterns by the door
            box(p, f, s * 1.15 - .03, -.2, F + 2.02, s * 1.15 + .03, 0, F + 2.06, "black"), turned(p, f, [(.05, 0), (.075, .18), (0, .26)], "glow", s * 1.15, -.18, F + 1.76, 8, (1, .72, .4)), turned(p, f, [(.1, .18), (.02, .27), (0, .28)], "black", s * 1.15, -.18, F + 1.76, 8)
    # garden: wall, gate, path, holy basil stand, washing line
    for q, runs in ((front(0, GY), [(-GX, -1.7), (1.7, GX)]), (left(-GX), [(-D - .6, -GY - .17)]), (right(GX), [(GY + .17, D + .6)])):
        for a, b in runs:
            box(p, q, a, -.12, 0, b, .12, .95, "plaster", OCHRE, 0, "b"), box(p, q, a - .05, -.17, .95, b + .05, .17, 1.05, "paint", OXIDE, soft, "")
            if level == 0:
                n = round((b - a) / 1.3)
                for i in range(n):
                    c = a + (b - a) * (i + .5) / n
                    for d, flip in ((-.125, 1), (.125, -1)):
                        flat(p, q, [(c - .32, d, .5), (c, d, .2), (c + .32, d, .5), (c, d, .8)][::flip], "paint", IVORY), flat(p, q, [(c - .18, d * 1.03, .5), (c, d * 1.03, .33), (c + .18, d * 1.03, .5), (c, d * 1.03, .67)][::flip], "paint", BLUE)
    for x in (-1.7, 1.7):
        box(p, f, x - .24, GY - .24, 0, x + .24, GY + .24, 1.5, "plaster", OCHRE, soft, "b"), box(p, f, x - .3, GY - .3, 1.5, x + .3, GY + .3, 1.6, "paint", OXIDE, soft, ""), turned(p, front(x, GY), [(.08, 0), (.18, .08), (.18, .2), (.06, .3), (0, .4)], "gold" if level < 2 else "paint", 0, 0, 1.6, 14 if level == 0 else 6)
        if level == 0:
            block(house, x - .24, GY - .24, 0, x + .24, GY + .24, 1.6)
    if level < 2:
        box(p, f, -1.22, GY + .3, .0, 1.22, -VD - .68, .02, "stone", WHITE, 0, "b")
        words(p, front(1.7, GY - .24), "NO. 7", .24, 0, 0, 1.12, "gold", WHITE, .02 if level == 0 else 0, "CENTER", 1)
        for i in range(8 if level == 0 else 3):            # garden beds along the front wall
            for s in (-1, 1):
                x = s * (2.6 + 5.8 * i / (8 if level == 0 else 3))
                bush(p, x, GY + .75 + .15 * (i % 2), 0, .8 if level == 0 else 1.3, 100 + i + (s > 0) * 20)
                if level == 0:
                    for j in range(3):
                        turned(p, front(x + .22 * (j - 1), GY + .7), [(0, 0), (.06, .02), (.05, .07), (0, .09)], "cloth", 0, 0, .42 + .1 * (j % 2), 6, (MARIGOLD, ROSE_, (.8, .1, .08))[(i + j) % 3])
        q = front(-4.6, -4.7)                              # basil stand
        box(p, q, -.45, -.45, 0, .45, .45, .18, "paint", OXIDE, soft, "b"), box(p, q, -.32, -.32, .18, .32, .32, .85, "paint", IVORY, soft, "b"), box(p, q, -.38, -.38, .85, .38, .38, .98, "paint", OXIDE, soft, ""), bush(p, -4.6, -4.7, .96, .75, 55)
        if level == 0:
            flat(p, front(-4.6, -5.025), [(-.2, 0, .5), (0, 0, .28), (.2, 0, .5), (0, 0, .72)], "paint", (.8, .1, .08))
            block(place(-4.6, -4.7, 0), -.45, -.45, 0, .45, .45, 1.)
        x = 8.2                                            # washing line at the side
        for y in (1.2, 7.8):
            bar(p, f, [(x, y, 0), (x, y, 2.1)], .03, "wood", WHITE, 6)
        bar(p, f, [(x, 1.2 + 6.6 * i / 8, 2.05 - .12 * 4 * (i / 8) * (1 - i / 8)) for i in range(9)], .008, "black", WHITE, 3)
        for i, (y, w, h, t) in enumerate(((1.7, .9, 1.35, (.75, .12, .08)), (2.8, .5, .7, IVORY), (3.5, 1., 1.4, MARIGOLD), (4.75, .5, .75, SKY_), (5.45, 1., 1.3, (.02, .3, .28)), (6.7, .6, .8, IVORY))):
            n = 5 if level == 0 else 1
            for k in range(n):
                a, b = y + w * k / n, y + w * (k + 1) / n
                d0, d1 = .035 * (-1) ** k * (level == 0), .035 * (-1) ** (k + 1) * (level == 0)
                e = [(x + d0, a, 1.98 - h), (x + d1, b, 1.98 - h), (x, b, 1.98), (x, a, 1.98)]
                flat(p, f, e, "cloth", t), flat(p, f, e[::-1], "cloth", t)
                if h > 1 and level == 0:
                    e = [(x + d0 + .004, a, 2.02 - h), (x + d1 + .004, b, 2.02 - h), (x + d1 + .004, b, 2.12 - h), (x + d0 + .004, a, 2.12 - h)]
                    flat(p, f, e, "cloth", (.95, .75, .2))
        creeper(p, f, [(-6.95, .3), (-6.75, 1.8), (-6.9, 2.75), (-5.6, 3.05)], .3, (.95, .93, .9), 5, 34)
    outside.append((level, p))
building.LOD = 0
p = Part("shade_windows")
for q, holes in ((front(), [(a, lo, b, hi) for a, b, lo, hi in FRONT]), (left(-W), [(-b, lo, -a, hi) for a, b, lo, hi in WEST]), (right(W), [(a, lo, b, hi) for a, b, lo, hi in EAST]), (back(D), [(-BACK[1], BACK[2], -BACK[0], BACK[3])])):
    for a, lo, b, hi in holes:
        flat(p, q, [(a, .2, lo), (b, .2, lo), (b, .2, hi), (a, .2, hi)], "shade")
loose.append((p, (0, .2, 0)))
save_town(inside, outside, loose, OUT, "house")
