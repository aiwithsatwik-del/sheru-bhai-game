"""Builds the Coast Cafe: a sweet shop and tea house on the beach road, with a kitchen and a roof terrace.

Usage: python build_cafe.py OUT_DIR
Writes cafe.blend, cafe.json and lamps_blender.json. Needs: pip install bpy numpy
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from town_kit import *  # noqa: E402,F403
import building  # noqa: E402
from building import back, left, right  # noqa: E402

OUT = os.path.abspath(sys.argv[-1])
os.makedirs(OUT, exist_ok=True)
W, D, F, C, T = 8.5, 11., .3, 4.1, 4.5                      # half width, depth, floor, ceiling, terrace floor
X0, XM, XE, X1, Y0, YB = -8.15, 3.2, 3.5, 8.15, .35, 10.65
TEAL, CORAL, CREAM_, SAND_ = (.015, .19, .2), (.86, .2, .1), (.9, .84, .72), (.72, .55, .36)
OAK, WHITE_ = (.5, .32, .17), (.92, .9, .85)
DOOR = (-2.5, 1.05, F, 2.45)                               # arch: middle, radius, bottom, spring line
WINS = [(-7., .72, .95, 2.45), (-4.9, .72, .95, 2.45), (-.1, .72, .95, 2.45), (1.95, .72, .95, 2.45)]
KWIN = (5.8, .72, 1.25, 2.45)
KDOOR, PASS = (8.6, 9.6), (4.2, 6.6)                       # to the kitchen, along y: door and serving hatch
inside, outside, loose = [], [], []
g_ = np.random.default_rng(8)

# ================================================================== tea room
r = Room("tearoom", rect(X0, Y0, XM, YB), F, C, CREAM_, [(2, *KDOOR, F, F + 2.3, "frame", .3), (2, *PASS, F + 1.05, F + 2.1, "frame", .3)])
inside.append(r)
shell(r, TEAL, CREAM_, 1.15, None, TEAL, leave=(3,))
west, north, east, south = [r.side(i)[0] for i in range(4)]          # u: west y-Y0, north x-X0, east YB-y, south XM-x
U = lambda x: XM - x
holes = [(U(c), q, lo, sp) for c, q, lo, sp in [DOOR, *WINS]]
arched(r, south, 0, F, XM - X0, C, holes, CREAM_, .2)
for c, q, lo, sp in holes:
    arch_frame(r, south, c, q, lo, sp, .11, .035, "paint", TEAL)
cuts = sorted((c - q - .11, c + q + .11) for c, q, lo, sp in holes if lo < F + .2)
for a, b in free(cuts, XM - X0):
    box(r, south, a, -.02, F, b, 0, .85, "plaster", TEAL, 0, "kb"), box(r, south, a, -.045, .83, b, 0, .9, "wood", WHITE, 0, "k")
for at, long, doors in ((west, YB - Y0, []), (north, XM - X0, []), (east, YB - Y0, [(YB - KDOOR[1] - .09, YB - KDOOR[0] + .09), (YB - PASS[1] - .09, YB - PASS[0] + .09)])):
    for a, b in free(doors, long):
        box(r, at, a, -.045, F + 1.12, b, 0, F + 1.19, "wood", WHITE, .008, "k")
    n = round(long / .22)                                  # boards on the lower wall
    for i in range(n):
        u = long * i / n
        if not any(a - .02 < u < b for a, b in doors[:1]):
            box(r, at, u + .008, -.018, F + .14, u + long / n - .008, 0, F + 1.12, "paint", tuple(v * (1 + .12 * ((i * 7) % 3 - 1)) for v in TEAL), .006, "ktb")
star_tiles(r, X0, Y0, XM, YB, F, .56, TEAL, (.8, .62, .3), CORAL, CREAM_)
ceiling(r, X0, Y0, XM, YB, C, "plaster", (.88, .84, .76))
for i in range(6):                                         # wooden beams
    x = X0 + (XM - X0) * (i + .5) / 6
    box(r, front(), x - .09, Y0, C - .22, x + .09, YB, C, "wood", WHITE, .012, "tfk")
for x, y in ((-5.3, 3.), (-5.3, 7.6), (.4, 3.2)):
    fan(r, x, y, C - .0, .75)
for i, (x, y) in enumerate(((-7.2, 2.6), (-7.2, 5.), (-7.2, 7.4), (-3.4, 4.6), (-1.2, 5.), (.9, 6.9), (.9, 8.9))):      # basket lamps
    f = front(x, y)
    z = 2.55 if i < 3 else 2.8
    bar(r, f, [(0, 0, C), (0, 0, z + .3)], .007, "black", WHITE, 4)
    prof = [(.05, .3), (.17, .24), (.25, .12), (.27, 0), (.23, -.07)]
    for q, h in prof:
        r.at, r.tint = f, SAND_
        r.hoop(0, 0, z + h, q, .008, "paint", 16, 3)
    for k in range(16):
        a = tau * k / 16
        for (q0, h0), (q1, h1) in zip(prof, prof[1:]):
            b = a + .1
            flat(r, f, [(q0 * math.cos(a - .05), q0 * math.sin(a - .05), z + h0), (q0 * math.cos(a + .05), q0 * math.sin(a + .05), z + h0), (q1 * math.cos(a + .05), q1 * math.sin(a + .05), z + h1), (q1 * math.cos(a - .05), q1 * math.sin(a - .05), z + h1)], "cloth", SAND_)
    turned(r, f, [(0, -.05), (.05, -.02), (.055, .04), (.03, .1), (0, .12)], "glow", 0, 0, z + .05, 10, (1, .72, .38))
    lamp(x, y, z - .1, 34, .16)
for x in (-6.2, -2.5, 1.2):
    lamp(x, 1.6, C - .5, 16, .5), lamp(x, 9.6, C - .6, 16, .5)

# booths along the west wall
SEAT = (.02, .24, .24)
for k in range(3):
    y = 2.6 + 2.4 * k
    f = place(X0 + 1.02, y, F, 90)                         # u goes along the wall, d towards it
    for s in (-1, 1):
        g = place(X0 + 1.02, y + s * .86, F, 0 if s > 0 else 180)
        r.at = g
        box(r, g, -.98, -.16, 0, .98, .3, .32, "wood", WHITE, .01, "b")
        r.at, r.tint = g, SEAT
        for a in (-.96, -.31, .34):
            r.puff(a, -.2, .32, a + .63, .2, .47, "cloth", .05, .02)
            r.puff(a, .16, .5, a + .63, .32, 1.12, "cloth", .05, .025)
        r.tint = WHITE
        box(r, g, -1., .16, 1.12, 1., .335, 1.17, "wood", WHITE, .01, ""), bar(r, g, [(-1., .25, 1.24), (1., .25, 1.24)], .018, "gold", WHITE, 8)
        for a in (-.9, 0, .9):
            bar(r, g, [(a, .25, 1.16), (a, .25, 1.24)], .01, "gold", WHITE, 6)
        block(g, -1., -.2, 0, 1., .335, 1.17)
        spot(f"cafe_booth_{k}_{'ab'[s > 0]}", "sit", X0 + .9, y + s * .8, F + .47, 0 if s > 0 else 180)
    box(r, f, -.36, -.95, .72, .36, .98, .765, "wood", WHITE, .012, ""), box(r, f, -.365, -.955, .73, .365, .98, .752, "gold", WHITE, 0, "tbk")
    turned(r, f, [(.24, 0), (.24, .03), (.04, .07), (.04, .72)], "black", 0, -.1, 0, 16)
    block(f, -.36, -.95, 0, .36, .98, .765)
    cup(r, f, -.18, -.2, .765, 1.1, IVORY), cup(r, f, .2, .1, .765, 1.1, CORAL)
    turned(r, f, [(.04, 0), (.04, .1), (.035, .11), (.02, .14), (0, .145)], "steel", .02, .72, .765, 12, SILVER), box(r, f, -.2, .66, .765, -.08, .78, .86, "wood", WHITE, .006, "b"), box(r, f, -.185, .67, .8, -.095, .77, .89, "paint", IVORY, 0, "b")
    turned(r, f, [(.03, 0), (.045, .05), (.02, .12), (.026, .15)], "paint", .18, .72, .765, 10, TEAL), bush(r, *f(.18, .72, 0)[:2], F + .9, .16, 30 + k)
    if k % 2:                                              # a plate of samosas
        turned(r, f, [(.05, 0), (.12, .012), (.115, .018), (0, .01)], "paint", 0, -.55, .765, 18, IVORY)
        for j in range(3):
            a = tau * j / 3
            q = [(.055 * math.cos(a + t) * 1. + .045 * math.cos(a), -.55 + .055 * math.sin(a + t) + .045 * math.sin(a)) for t in (0, tau / 3, 2 * tau / 3)]
            top = (.045 * math.cos(a), -.55 + .045 * math.sin(a), .765 + .075)
            for m in range(3):
                flat(r, f, [(*q[m], .775), (*q[(m + 1) % 3], .775), top], "paint", (.72, .42, .12))
# pictures and plates over the booths
for i, (slot, u, w) in enumerate((("coast", 2.2, 1.55), ("family", 4.65, 1.5), ("bike", 6.7, .9))):
    r.picture(west, u, 2.55, w, slot, 0, "pictures", "wood", .06)
    lamp(X0 + .4, Y0 + u, 3.4, 5, .2)
for i in range(5):                                         # painted plates
    u, z, q = 8.0 + .62 * (i % 3) + (.31 if i > 2 else 0), 2.9 - .55 * (i // 3), .24 - .03 * (i % 2)
    turned(r, west, [(0, -.02), (q * .55, -.022), (q * .6, -.03), (q, -.055), (q, -.045), (0, 0)], "paint", u, -.0, z, 20, (IVORY, CORAL, TEAL, (.9, .62, .12), IVORY)[i], "d")
    turned(r, west, [(0, -.026), (q * .3, -.026), (q * .34, -.02)], "paint", u, 0, z, 12, (TEAL, IVORY, (.9, .62, .12), CORAL, CORAL)[i], "d")

# round tables with chairs in the middle
for k, (x, y, turn_) in enumerate(((-3.6, 3.1, 20), (-3.4, 6.2, 65), (-.6, 2.9, -15))):
    f = place(x, y, F, turn_)
    turned(r, f, [(.27, 0), (.27, .025), (.05, .06), (.035, .12), (.035, .66), (.1, .7), (.1, .72)], "black", 0, 0, 0, 18), turned(r, f, [(0, .72), (.42, .72), (.43, .735), (.42, .75), (0, .75)], "marble", 0, 0, 0, 26), turned(r, f, [(.425, .722), (.437, .735), (.425, .748)], "gold", 0, 0, 0, 26)
    block(f, -.33, -.33, 0, .33, .33, .75)
    cup(r, f, .16, .12, .75, 1.1, TEAL), cup(r, f, -.18, -.08, .75, 1.1, IVORY)
    turned(r, f, [(.03, 0), (.04, .03), (.03, .09), (.035, .1)], "gold", 0, .02, .75, 10)
    for j in range(5):
        a = 2.4 * j
        bar(r, f, [(0, .02, .82), (.05 * math.cos(a), .02 + .05 * math.sin(a), .95)], .003, "leaf", WHITE, 3), turned(r, f, [(0, -.015), (.024, 0), (0, .022)], "cloth", .05 * math.cos(a), .02 + .05 * math.sin(a), .96, 6, CORAL)
    for s in (0, 1, 2) if k == 1 else (0, 2):              # bent wood chairs
        a = turn_ + 120 * s + (0 if k == 1 else 30 * s)
        q = math.radians(a)
        cx, cy = x + .78 * math.sin(q), y - .78 * math.cos(q)
        h = place(cx, cy, F, a + 180)
        turned(r, h, [(0, .44), (.2, .44), (.21, .455), (.2, .475), (0, .47)], "wood", 0, 0, 0, 18)
        for u, d in ((-.14, -.14), (.14, -.14), (-.14, .14), (.14, .14)):
            bar(r, h, [(u * 1.25, d * 1.25, 0), (u, d, .45)], .014, "wood", WHITE, 6)
        r.at = h
        r.hoop(0, 0, .2, .165, .008, "wood", 14, 4)
        arc = [(-.19, .1, .46), (-.2, .19, .7), (-.15, .22, .88), (0, .235, .93), (.15, .22, .88), (.2, .19, .7), (.19, .1, .46)]
        bar(r, h, arc, .014, "wood", WHITE, 6), bar(r, h, [(-.1, .17, .47), (-.1, .215, .72), (0, .225, .8), (.1, .215, .72), (.1, .17, .47)], .01, "wood", WHITE, 5)
        block(h, -.21, -.21, 0, .21, .24, .9), spot(f"cafe_chair_{k}_{s}", "sit", cx, cy, F + .475, a + 180)

# the sweet counter: marble, brass and glass, three shelves of sweets
bx, y0, y1 = 1.15, 2.6, 7.9                                # its front, along y
E_ = lambda u, d, z: (bx + d, y1 - u, F + z)               # u from the back to the front of the shop, d behind the counter
E_.info = (bx, y1, F, -90)
L = y1 - y0
box(r, E_, 0, .02, .1, L, .62, .5, "wood", WHITE, .01, "bt"), box(r, E_, 0, .08, 0, L, .6, .1, "black", WHITE, 0, "b")
n = 24
for i in range(n):
    box(r, E_, L * i / n + .02, -.012, .12, L * (i + 1) / n - .02, .02, .47, "paint", TEAL if i % 2 else (.02, .23, .24), .01, "k")
box(r, E_, -.03, -.03, .49, L + .03, .65, .53, "gold", WHITE, .006, ""), box(r, E_, -.05, -.02, 1.28, L + .05, .68, 1.32, "marble", WHITE, .01, ""), box(r, E_, -.05, -.03, 1.265, L + .05, .68, 1.28, "gold", WHITE, 0, "t")
for u in (0, L / 3, 2 * L / 3, L):
    box(r, E_, u - .02, .0, .53, u + .02, .03, 1.27, "gold", WHITE, 0, "tb"), box(r, E_, u - .02, .58, .53, u + .02, .61, 1.27, "gold", WHITE, 0, "tb")
flat(r, E_, [(.02, .012, .53), (L - .02, .012, .53), (L - .02, .012, 1.27), (.02, .012, 1.27)], "clear")
for u, flip in ((0, 1), (L, -1)):
    flat(r, E_, [(u, .6, .53), (u, .02, .53), (u, .02, 1.27), (u, .6, 1.27)][::flip], "clear")
strip(r, E_, .05, .05, 1.245, L - .05, .08, 1.262, (1, .85, .62), 0, 0, "t")
for k in range(4):
    lamp(bx + .3, y0 + L * (k + .5) / 4, F + 1.2, 5, .3)
strip(r, E_, .03, .0, .475, L - .03, .012, .487, (1, .7, .4), 0, 0, "tk")
box(r, E_, .02, .2, .88, L - .02, .6, .895, "clear", WHITE, 0, "")
SWEETS = [("LADDU", (.95, .5, .05)), ("BARFI", (.92, .88, .78)), ("JALEBI", (.95, .38, .02)), ("PISTA", (.42, .55, .2)), ("GULAB JAMUN", (.28, .09, .03)), ("MYSORE PAK", (.86, .58, .14)), ("KAJU KATLI", (.86, .82, .74)), ("PEDA", (.8, .6, .36)), ("MOTICHOOR", (.93, .33, .03)), ("CHUM CHUM", (.93, .5, .5))]
for i, (name, t) in enumerate(SWEETS):
    level, col = i % 2, i // 2
    u, d, z = .1 + (L - .2) / 5 * (col + .5), .3 if level == 0 else .4, .53 if level == 0 else .895
    wide, deep = .86, .4 if level == 0 else .32
    box(r, E_, u - wide / 2, d - deep / 2, z, u + wide / 2, d + deep / 2, z + .025, "gold", WHITE, .005, "b")
    kind = name.split()[0]
    a_, b_ = (7, 3) if kind in ("LADDU", "MOTICHOOR", "GULAB", "PEDA") else (6, 3)
    for p in range(a_):
        for q in range(b_):
            px, py = u - wide / 2 + wide * (p + .5) / a_, d - deep / 2 + deep * (q + .5) / b_
            s = g_.uniform(.9, 1.1)
            c = tuple(min(1, v * s) for v in t)
            if kind in ("LADDU", "MOTICHOOR", "GULAB"):
                ball = [(0, 0), (.036, .012), (.046, .042), (.034, .072), (0, .084)]
                turned(r, E_, ball, "paint", px, py, z + .025, 8, c)
                if (p + q) % 2 == 0 and p < a_ - 1 and q < b_ - 1:
                    turned(r, E_, ball, "paint", px + wide / a_ / 2, py + deep / b_ / 2, z + .085, 8, c)
            elif kind == "PEDA":
                turned(r, E_, [(.044, 0), (.05, .015), (.042, .032), (0, .026)], "paint", px, py, z + .025, 10, c), turned(r, E_, [(.01, .0), (0, .008)], "paint", px, py, z + .052, 5, (.35, .5, .12))
            elif kind == "JALEBI":
                rr = [(q_ * math.cos(b), q_ * math.sin(b)) for b, q_ in ((tau * m / 9, .014 + .034 * m / 14) for m in range(15))]
                bar(r, E_, [(px + v, py + w, z + .04) for v, w in rr], .009, "paint", c, 4)
            elif kind == "KAJU":
                h = lambda v, w, k_, px=px, py=py: E_(px + v + w * .45, py + w, z + .025 + k_)
                box(r, h, -.04, -.035, 0, .04, .035, .018, "paint", c, .003, "b"), box(r, h, -.036, -.031, .018, .036, .031, .02, "steel", SILVER, 0, "b")
            else:
                box(r, E_, px - .05, py - .042, z + .025, px + .05, py + .042, z + .075, "paint", c, .008, "b")
                if kind != "MYSORE":
                    turned(r, E_, [(.012, 0), (0, .008)], "paint", px, py, z + .075, 5, (.35, .5, .12) if kind != "PISTA" else IVORY)
    box(r, E_, u - .15, d - deep / 2 - .02, z + .03, u + .15, d - deep / 2 - .012, z + .1, "paint", IVORY, 0, ""), words(r, E_, name, .062, u, d - deep / 2 - .02, z + .048, "paint", TEAL, .001, "CENTER", 1)
block(E_, -.05, -.03, 0, L + .05, .68, 1.32)
# on the counter: till, bell, jars, a tower of laddus
f = place(bx + .36, 7.35, F, -90)
box(r, f, -.2, -.14, 1.32, .2, .17, 1.4, "gold", WHITE, .02, "b"), box(r, f, -.17, -.02, 1.4, .17, .15, 1.62, "gold", WHITE, .03, "b"), flat(r, f, [(-.12, -.021, 1.5), (.12, -.021, 1.5), (.12, -.021, 1.58), (-.12, -.021, 1.58)], "paint", IVORY)
for i in range(4):
    for j in range(2):
        turned(r, f, [(.017, 0), (.017, .02), (0, .024)], "paint", -.1 + .066 * i, -.1 + .05 * j, 1.4, 8, IVORY)
turned(r, E_, [(.07, 0), (.07, .012), (.06, .02), (.045, .05), (.012, .062), (.012, .078), (0, .08)], "gold", 1.35, .22, 1.32, 14)
for i, t in enumerate(((.95, .38, .02), (.42, .55, .2), (.8, .1, .15), (.92, .7, .2))):       # glass jars, full
    u = 1.85 + .3 * i
    turned(r, E_, [(.09, 0), (.1, .03), (.1, .17), (0, .18)], "paint", u, .4, 1.325, 12, t), turned(r, E_, [(.108, 0), (.112, .03), (.112, .21), (.08, .25)], "clear", u, .4, 1.32, 12), turned(r, E_, [(.085, .25), (.09, .27), (.03, .3), (.02, .33), (0, .335)], "gold", u, .4, 1.32, 12)
f = lambda u, d, z: E_(4.55 + u, .32 + d, 1.32 + z)
turned(r, f, [(.1, 0), (.1, .02), (.03, .05), (.03, .1), (.24, .14), (.25, .155), (0, .15)], "gold", 0, 0, 0, 22)
z = .15
for ring, cnt in ((.18, 12), (.14, 9), (.095, 6), (.045, 3), (0, 1)):
    for i in range(cnt):
        a = tau * i / max(cnt, 1) + ring * 9
        turned(r, f, [(0, 0), (.036, .012), (.046, .042), (.034, .072), (0, .084)], "paint", ring * math.cos(a), ring * math.sin(a), z, 8, tuple(v * g_.uniform(.9, 1.08) for v in (.95, .5, .05)))
    z += .066
spot("cafe_counter", "stand", bx - .8, 5.2, F, -90), spot("cafe_seller", "stand", bx + 1.2, 5.6, F, 90)

# behind the counter on the kitchen wall: menu boards and shelves
for i, (head, lines) in enumerate((("CHAI & COFFEE", (("Masala chai", "20"), ("Ginger chai", "20"), ("Filter coffee", "30"), ("Cold coffee", "60"))), ("SNACKS", (("Samosa", "15"), ("Masala dosa", "50"), ("Vada", "20"), ("Pakora", "40"))), ("SWEETS", (("Laddu", "15"), ("Jalebi", "20"), ("Kaju katli", "40"), ("Mysore pak", "25"))))):
    u = YB - 7.55 + 1.62 * i + .75
    box(r, east, u - .74, -.05, 2.62, u + .74, 0, 3.72, "wood", WHITE, .012, "k"), box(r, east, u - .68, -.056, 2.68, u + .68, -.05, 3.66, "rubber", (.025, .03, .03), 0, "k")
    words(r, east, head, .19, u, -.056, 3.45, "paint", (1, .78, .35), .004, "CENTER", 1), box(r, east, u - .5, -.06, 3.4, u + .5, -.056, 3.408, "paint", CORAL, 0, "k")
    for j, (a, b) in enumerate(lines):
        words(r, east, a, .145, u - .6, -.056, 3.2 - .16 * j, "paint", IVORY, .003, "LEFT", 1), words(r, east, b, .145, u + .6, -.056, 3.2 - .16 * j, "paint", (1, .78, .35), .003, "RIGHT", 1)
box(r, east, YB - 7.6, -.62, F + .06, YB - 6.8, 0, F + .92, "wood", WHITE, .01, "kb"), box(r, east, YB - PASS[0] + .1, -.62, F + .06, YB - 1.6, 0, F + .92, "wood", WHITE, .01, "kb"), box(r, east, YB - PASS[0] + .08, -.65, F + .92, YB - 1.58, 0, F + .96, "marble", WHITE, .01, "k"), box(r, east, YB - 7.62, -.65, F + .92, YB - 6.78, 0, F + .96, "marble", WHITE, .01, "k")
block(house, XM - .65, 1.6, F, XM, PASS[0] - .1, F + .96), block(house, XM - .65, 6.8, F, XM, 7.6, F + .96)
u0 = YB - PASS[0] + .1
for i in range(4):
    box(r, east, u0 + .05 + .62 * i, -.64, F + .14, u0 + .62 * i + .6, -.62, F + .86, "paint", TEAL, .008, "k"), box(r, east, u0 + .2 + .62 * i, -.67, F + .76, u0 + .62 * i + .45, -.64, F + .78, "gold", WHITE, 0, "k")
f = lambda u, d, z: east(u0 + .55 + u, -.32 + d, F + .96 + z)          # samovar and tea things
turned(r, f, [(.15, 0), (.15, .03), (.08, .06), (.08, .1), (.17, .2), (.2, .34), (.17, .46), (.1, .52), (.1, .55), (.13, .57), (.05, .62), (.04, .68), (0, .69)], "gold", 0, 0, 0, 22)
bar(r, f, [(0, -.17, .22), (0, -.27, .22), (0, -.28, .17)], .014, "gold", WHITE, 6)
for s in (-1, 1):
    bar(r, f, [(s * .19, 0, .4), (s * .27, 0, .4), (s * .27, 0, .28), (s * .2, 0, .26)], .012, "gold", WHITE, 6)
for i in range(3):                                         # kettles
    f = lambda u, d, z, i=i: east(u0 + 1.1 + .36 * i + u, -.3 + d, F + .96 + z)
    t = (SILVER, TEAL, CORAL)[i]
    turned(r, f, [(.09, 0), (.11, .03), (.1, .12), (.05, .17), (.03, .18), (.02, .2), (0, .205)], "steel", 0, 0, 0, 16, t), bar(r, f, [(0, -.09, .06), (0, -.16, .12), (0, -.18, .17)], .014, "steel", t, 6), bar(r, f, [(0, .08, .12), (0, .06, .25), (0, -.06, .25), (0, -.06, .15)], .008, "black", WHITE, 5)
for h in (1.62, 2.02):                                     # shelves with cups
    box(r, east, u0 + .05, -.26, F + h - .035, u0 + 2.45, 0, F + h, "wood", WHITE, .006, "k"), strip(r, east, u0 + .1, -.24, F + h - .042, u0 + 2.4, -.2, F + h - .035, (1, .75, .45), 0, 0, "t")
    for i in range(11):
        cup(r, east, u0 + .18 + .21 * i, -.13, F + h, 1.25, (IVORY, CORAL, TEAL, IVORY, (.9, .62, .12))[(i + int(h * 5)) % 5], (.05, .04, .03), False)
lamp(XM - .4, 2.9, F + 1.5, 7, .5)
# back wall: arched niches with plants, brass and books, long bench below
for i, c in enumerate((1.5, 3.7, 5.9)):
    arch_frame(r, north, c, .62, 1.75, 2.75, .1, .06, "wood", WHITE, 0, 12, True)
    n_ = 12
    pts = [(c - .62, 1.75), (c + .62, 1.75), *[(c + .62 * math.cos(math.pi * k / n_), 2.75 + .62 * math.sin(math.pi * k / n_)) for k in range(n_ + 1)]]
    flat(r, north, [(a, -.012, b) for a, b in pts], "mirror" if i == 1 else "paint", WHITE if i == 1 else TEAL)
    if i == 1:
        continue
    for h in (1.95, 2.45, 2.95):
        w = .56 if h < 2.8 else .5
        box(r, north, c - w, -.2, h - .03, c + w, -.01, h, "wood", WHITE, .005, "k")
        for j in range(3):
            u = c - .34 + .34 * j
            k = (i + j + int(h * 4)) % 4
            if k == 0:
                turned(r, north, [(.05, 0), (.08, .05), (.09, .12), (.04, .2), (.05, .23)], "gold", u, -.1, h, 14)
            elif k == 1:
                turned(r, north, [(.06, 0), (.08, .1), (.075, .1), (0, .085)], "paint", u, -.1, h, 12, CORAL), bush(r, *north(u, -.1, 0)[:2], h + .08, .24, 40 + j)
            elif k == 2:
                r.books(north, u - .13, u + .13, -.21, h, j)
            else:
                turned(r, north, [(.045, 0), (.07, .06), (.05, .16), (.025, .19), (.03, .24)], "paint", u, -.1, h, 12, IVORY)
    lamp(X0 + c, YB - .4, 3.2, 6, .2)
f = place(X0 + 3.7, YB - .32, F)
box(r, f, -3.3, -.24, 0, 3.3, .3, .36, "wood", WHITE, .01, "bk")
r.at, r.tint = f, CORAL
for i in range(6):
    r.puff(-3.28 + 1.095 * i, -.26, .36, -3.28 + 1.095 * (i + 1) - .02, .28, .5, "cloth", .05, .02)
for i in range(7):
    r.tint = (TEAL, IVORY, (.9, .62, .12))[i % 3]
    r.at = place(*f(-2.9 + .95 * i, .12, 0)[:2], F, (-8, 9, 4)[i % 3])
    r.puff(-.21, -.05, .5, .21, .11, .9, "cloth", .06, .04)
r.tint = WHITE
block(f, -3.3, -.26, 0, 3.3, .3, .5)
for k in range(3):                                         # tables for the bench
    x = X0 + 1.5 + 2.2 * k
    f = place(x, YB - 1.15, F)
    box(r, f, -.42, -.3, .71, .42, .3, .75, "wood", WHITE, .012, ""), turned(r, f, [(.2, 0), (.2, .025), (.03, .05), (.03, .71)], "black", 0, 0, 0, 14), cup(r, f, .2, .1, .75, 1.1, (CORAL, TEAL, IVORY)[k]), cup(r, f, -.15, -.12, .75, 1.1, IVORY)
    block(f, -.42, -.3, 0, .42, .3, .75), spot(f"cafe_bench_{k}", "sit", x, YB - .42, F + .5, 0)
planter(r, X0 + .45, .95, F, .5, .5, .5, "gold", 1.35, WHITE, True, 3), planter(r, XM - .4, .85, F, .5, .5, .5, "gold", 1.2, WHITE, True, 8), planter(r, X0 + 8.2, YB - .45, F, .5, .5, .5, "gold", 1.3, WHITE, True, 6)
for x0, x1 in ((-7.9, -4.05),):                            # window seats: narrow bar with stools
    box(r, front(), x0 + .7, Y0, F + 1.02, x1, Y0 + .42, F + 1.07, "wood", WHITE, .012, "f")
    for x in (x0 + .9, x1 - .2):
        bar(r, front(), [(x, Y0 + .36, F), (x, Y0 + .36, F + 1.02)], .02, "gold", WHITE, 8)
    block(house, x0 + .7, Y0, F, x1, Y0 + .42, F + 1.07)
    for k in range(3):
        x = x0 + 1.2 + 1.05 * k
        f = front(x, Y0 + .82)
        turned(r, f, [(.19, 0), (.19, .02), (.025, .045), (.025, .68), (.17, .7), (.18, .74), (0, .75)], "black", 0, 0, F, 16), turned(r, f, [(.18, .7), (.19, .74), (.17, .78), (0, .785)], "cloth", 0, 0, F, 16, CORAL)
        block(place(x, Y0 + .82, F), -.17, -.17, 0, .17, .17, .78), spot(f"cafe_stool_{k}", "sit", x, Y0 + .82, F + .78, 0)
strip(r, south, .3, -.03, 3.72, XM - X0 - .3, 0, 3.75, (1, .7, .4), 0, 0, "k")
door("outside", "tearoom", DOOR[0] - DOOR[1], 0, DOOR[0] + DOOR[1], Y0, F, DOOR[3] + DOOR[1])
for c, q, lo, sp in WINS:
    door("outside", "tearoom", c - q, 0, c + q, Y0, lo, sp + q)
door("tearoom", "cafe_kitchen", XM, KDOOR[0], XE, KDOOR[1], F, F + 2.3), door("tearoom", "cafe_kitchen", XM, PASS[0], XE, PASS[1], F + 1.05, F + 2.1)

# ================================================================== kitchen
r = Room("cafe_kitchen", rect(XE, Y0, X1, YB), F, C, IVORY, [(0, *KDOOR, F, F + 2.3, "frame", 0), (0, *PASS, F + 1.05, F + 2.1, "frame", 0)])
inside.append(r)
shell(r, WHITE_, (.86, .84, .78), 1.7, TEAL, TEAL, leave=(3,))
west, north, east, south = [r.side(i)[0] for i in range(4)]          # u: west y-Y0, north x-XE, east YB-y, south X1-x
c, q, lo, sp = KWIN
arched(r, south, 0, F, X1 - XE, C, [(X1 - c, q, lo, sp)], (.86, .84, .78), .2), arch_frame(r, south, X1 - c, q, lo, sp, .1, .03, "paint", TEAL)
slabs(r, XE, Y0, X1, YB, F, .4, (.55, .27, .17), .006, 5, .14)          # terracotta
ceiling(r, XE, Y0, X1, YB, C, "plaster", IVORY)
for at, long in ((east, YB - Y0), (north, X1 - XE)):       # white wall tiles with a shine
    a0, z0 = 0, F + .96
    n, m = round(long / .24), 7
    for i in range(n):
        for k in range(m):
            o = .5 * (k % 2)
            a, b = max(0, long * (i + o) / n), min(long, long * (i + 1 + o) / n)
            s = 1 + g_.uniform(-.05, .03)
            if b - a > .02:
                flat(r, at, [(a + .003, -.008, z0 + .11 * k + .003), (b - .003, -.008, z0 + .11 * k + .003), (b - .003, -.008, z0 + .11 * (k + 1) - .003), (a + .003, -.008, z0 + .11 * (k + 1) - .003)], "paint", tuple(min(1, v * s) for v in ((.93, .92, .88) if (k != 5) else TEAL)))
    flat(r, at, [(0, -.004, z0), (long, -.004, z0), (long, -.004, z0 + .77), (0, -.004, z0 + .77)], "rubber", (.5, .48, .44))
for x in (4.7, 7.):
    box(r, front(), x - .1, 1.6, C - .12, x + .1, 9.4, C - .04, "steel", SILVER, .01, ""), strip(r, front(), x - .07, 1.65, C - .126, x + .07, 9.35, C - .12, (1, .95, .86), 0, 0, "tlrfk")
    for y in (2.6, 5.4, 8.4):
        lamp(x, y, C - .3, 24, .5)


def steel_table(at, u0, u1, deep, top=.9):
    box(r, at, u0, -deep, F + top - .04, u1, 0, F + top, "steel", SILVER, .008, "k"), box(r, at, u0 + .05, -deep + .04, F + .22, u1 - .05, -.04, F + .245, "steel", SILVER, 0, "")
    n = max(1, round((u1 - u0) / 1.4))
    for i in range(n + 1):
        for d in (-deep + .06, -.08):
            u = u0 + .06 + (u1 - u0 - .12) * i / n
            bar(r, at, [(u, d, F), (u, d, F + top - .04)], .02, "steel", SILVER, 6)
    block(at, u0, -deep, F, u1, 0, F + top)


steel_table(east, .75, 3.1, .7), steel_table(east, 5.6, 9.4, .7)
# cooking range on the east wall
a, b = 3.15, 5.55
box(r, east, a, -.8, F + .1, b, 0, F + .88, "steel", SILVER, .012, "k"), box(r, east, a + .05, -.76, F, b - .05, 0, F + .1, "black", WHITE, 0, "kb"), box(r, east, a, -.8, F + .88, b, 0, F + .91, "black", WHITE, .005, "k")
block(east, a, -.8, F, b, 0, F + .91)
for i in range(3):
    u = a + .4 + .8 * i
    box(r, east, u - .35, -.815, F + .2, u + .35, -.8, F + .66, "steel", (.55, .56, .58), .008, "k"), bar(r, east, [(u - .28, -.86, F + .62), (u + .28, -.86, F + .62)], .012, "steel", SILVER, 6), flat(r, east, [(u - .22, -.816, F + .28), (u + .22, -.816, F + .28), (u + .22, -.816, F + .52), (u - .22, -.816, F + .52)], "black")
    for s in (-.16, .16):
        turned(r, east, [(0, -.04), (.028, -.04), (.03, 0)], "paint", u + s, -.8, F + .78, 10, CHAR, "d")
    if i < 2:                                              # burners with flames
        for d in (-.4,):
            turned(r, east, [(.2, 0), (.2, .02), (.14, .02), (.14, .0)], "black", u, d, F + .91, 16)
            for k in range(8):
                w = tau * k / 8
                turned(r, east, [(.012, 0), (.014, .02), (0, .05)], "glow", u + .11 * math.cos(w), d + .11 * math.sin(w), F + .915, 5, (.15, .4, 1))
u = a + .4                                                 # big iron pan with oil and pakoras
turned(r, east, [(0, .05), (.18, .07), (.3, .15), (.34, .24), (.35, .24), (.31, .13), (.19, .04), (0, .03)][::-1], "black", u, -.4, F + .93, 24), turned(r, east, [(.31, .17), (0, .171)], "paint", u, -.4, F + .93, 20, (.62, .32, .04))
for i in range(9):
    w, q = 2.4 * i, .07 * math.sqrt(i)
    turned(r, east, [(.0, 0), (.034, .012), (.03, .04), (0, .05)], "paint", u + q * math.cos(w), -.4 + q * math.sin(w), F + 1.09, 6, (.8, .42 + .1 * (i % 2), .08))
for s in (-1, 1):
    bar(r, east, [(u + s * .34, -.45, F + 1.15), (u + s * .42, -.45, F + 1.2), (u + s * .42, -.35, F + 1.2), (u + s * .34, -.35, F + 1.15)], .01, "black", WHITE, 5)
u = a + 1.2                                                # milk pan for chai
turned(r, east, [(.17, .02), (.18, .04), (.18, .24), (.19, .25), (.17, .25), (.165, .2)], "steel", u, -.4, F + .92, 20, SILVER), turned(r, east, [(.168, .2), (0, .201)], "paint", u, -.4, F + .92, 18, (.6, .34, .16)), bar(r, east, [(u + .18, -.4, F + 1.12), (u + .45, -.42, F + 1.17)], .014, "black", WHITE, 6)
u = a + 2.                                                 # dosa plate
box(r, east, u - .36, -.74, F + .91, u + .36, -.08, F + .95, "black", WHITE, .01, "b"), turned(r, east, [(.24, 0), (.24, .006), (0, .007)], "paint", u, -.42, F + .95, 22, (.86, .6, .24)), turned(r, east, [(.17, .007), (.16, .009), (0, .009)], "paint", u, -.42, F + .95, 18, (.7, .4, .12))
bar(r, east, [(u - .05, -.55, F + .965), (u + .25, -.78, F + 1.02)], .01, "wood", WHITE, 5)
lo_, hi_ = [(a - .1, 0), (a - .1, -.9), (b + .1, -.9), (b + .1, 0)], [(a + .7, 0), (a + .7, -.45), (b - .7, -.45), (b - .7, 0)]
box(r, east, a - .1, -.9, F + 1.95, b + .1, 0, F + 2.1, "steel", SILVER, .008, "kt")
for i in range(3):                                         # hood
    flat(r, east, [(*lo_[i], F + 2.1), (*lo_[i + 1], F + 2.1), (*hi_[i + 1], F + 2.7), (*hi_[i], F + 2.7)], "steel", SILVER)
box(r, east, a + .7, -.45, F + 2.7, b - .7, 0, C, "steel", SILVER, .008, "kbt"), lamp(X1 - .5, YB - (a + b) / 2, F + 1.85, 12, .5), box(r, east, a, -.6, F + 1.955, b, -.5, F + 1.965, "glow", (1, .9, .75), 0, "t")
bar(r, east, [(a + .05, -.05, F + 1.75), (b - .05, -.05, F + 1.75)], .01, "steel", SILVER, 6)
for i in range(9):                                         # ladles
    u = a + .25 + .24 * i
    bar(r, east, [(u, -.06, F + 1.76), (u, -.06, F + 1.42)], .006, "steel", SILVER, 5)
    if i % 3 == 0:
        turned(r, east, [(0, -.05), (.035, -.03), (.045, 0)], "steel", u, -.08, F + 1.42, 10, SILVER)
    elif i % 3 == 1:
        turned(r, east, [(0, -.005), (.055, -.005), (.055, .005), (0, .005)], "steel", u, -.06, F + 1.37, 12, SILVER, "d")
    else:
        box(r, east, u - .035, -.064, F + 1.28, u + .035, -.056, F + 1.42, "steel", SILVER, .004, "")
# on the steel tables
f = east
u = 1.3                                                    # sink
box(r, f, u - .34, -.58, F + .9, u + .34, -.14, F + .905, "black", WHITE, 0, "b"), bar(r, f, [(u, -.08, F + .9), (u, -.08, F + 1.25), (u, -.2, F + 1.32), (u, -.32, F + 1.28), (u, -.33, F + 1.2)], .016, "steel", SILVER, 8)
for i in range(6):                                         # clean plates in a rack
    turned(r, f, [(0, -.004), (.11, -.012), (.115, -.008), (0, .002)], "paint", 2.05 + .05 * i, -.35, F + 1.03, 16, IVORY, "u")
box(r, f, 1.98, -.48, F + .9, 2.4, -.22, F + .92, "steel", SILVER, 0, "b")
turned(r, f, [(.12, 0), (.14, .1), (.145, .11), (.03, .14), (.02, .17), (0, .18)], "steel", 2.68, -.35, F + .9, 18, SILVER)
u = 6.3                                                    # chopping board with vegetables
box(r, f, u - .3, -.55, F + .9, u + .3, -.2, F + .925, "wood", WHITE, .008, "b"), box(r, f, u + .12, -.5, F + .926, u + .15, -.26, F + .93, "steel", SILVER, 0, "b")
for i in range(5):
    turned(r, f, [(0, 0), (.03, .008), (.04, .035), (.028, .062), (0, .07)], "paint", u - .22 + .075 * (i % 3), -.46 + .1 * (i // 3), F + .925, 8, ((.75, .06, .03), (.75, .06, .03), (.55, .12, .2), (.12, .35, .05), (.12, .35, .05))[i])
for i in range(3):                                         # bowls of dough and batter
    turned(r, f, [(.09, 0), (.19, .13), (.195, .14), (.18, .14), (.17, .11)], "steel", 7.1 + .46 * i, -.36, F + .9, 18, SILVER), turned(r, f, [(.17, .1), (.1, .13), (0, .14)], "paint", 7.1 + .46 * i, -.36, F + .9, 16, ((.9, .82, .62), (.95, .5, .05), (.9, .86, .76))[i])
box(r, f, 8.45, -.5, F + .9, 8.95, -.15, F + .94, "gold", WHITE, .006, "b")                 # a tray of laddus for Golden delivery
for i in range(15):
    turned(r, f, [(0, 0), (.036, .012), (.046, .042), (.034, .072), (0, .084)], "paint", 8.5 + .1 * (i % 5), -.42 + .1 * (i // 5), F + .94, 8, (.95, .5, .05))
for h in (1.95, 2.35):                                     # spices and pots over the preparing table
    for u0_, u1_ in ((5.75, 9.4), (.75, 2.95)):
        box(r, f, u0_, -.32, F + h - .03, u1_, 0, F + h, "steel", SILVER, .005, "k")
        for i in range(int((u1_ - u0_) / .2)):
            u = u0_ + .12 + .2 * i
            if h < 2:
                turned(r, f, [(.06, 0), (.065, .02), (.065, .13), (.06, .14)], "paint", u, -.16, F + h, 10, ((.72, .12, .02), (.9, .6, .05), (.35, .2, .06), (.5, .35, .12), (.2, .3, .06))[(i * 3) % 5]), turned(r, f, [(.066, .14), (.066, .17), (0, .172)], "steel", u, -.16, F + h, 10, SILVER)
            elif i % 2 == 0:
                turned(r, f, [(.1, 0), (.12, .03), (.12, .17), (.125, .18), (.04, .2), (.02, .22), (0, .225)], "steel" if i % 4 else "gold", u + .08, -.16, F + h, 14, SILVER if i % 4 else WHITE)
# west side: fridge, sacks, gas bottles; back wall: tandoor
f = place(XE + .4, 2.1, F, 90)
box(r, f, -.95, -.38, .08, .95, .38, 2.1, "steel", SILVER, .015, "b"), box(r, f, -.9, -.36, 0, .9, .38, .08, "black", WHITE, 0, "b")
for s in (-1, 1):
    a, b = sorted((s * .93, s * .015))
    box(r, f, a, -.41, .14, b, -.38, 2.05, "steel", (.82, .83, .85), .012, "k"), bar(r, f, [(s * .09, -.45, .9), (s * .09, -.45, 1.5)], .014, "steel", IRON, 6)
block(f, -.95, -.41, 0, .95, .38, 2.1)
for i, (x, y) in enumerate(((3.85, 3.55), (4.3, 3.45))):   # red gas bottles
    turned(r, front(x, y), [(.15, 0), (.15, .04), (.16, .06), (.185, .12), (.19, .4), (.17, .5), (.09, .56), (.09, .6), (.03, .6), (.03, .66), (0, .67)], "steel", 0, 0, F, 18, (.75, .04, .02)), bar(r, front(x, y), [(-.09, 0, F + .56), (-.09, 0, F + .7), (.09, 0, F + .7), (.09, 0, F + .56)], .012, "steel", (.75, .04, .02), 5)
    block(place(x, y, F), -.19, -.19, 0, .19, .19, .68)
for i, (x, y, t) in enumerate(((3.95, 7.1, (.78, .7, .54)), (4.0, 7.75, (.7, .6, .42)))):      # sacks, open, with rice and lentils
    turned(r, front(x, y), [(.24, 0), (.29, .08), (.28, .35), (.25, .5), (.29, .56), (.3, .52)], "cloth", 0, 0, F, 14, t), turned(r, front(x, y), [(.25, .47), (.12, .54), (0, .56)], "rubber", 0, 0, F, 12, ((.95, .92, .84), (.85, .42, .1))[i])
    block(place(x, y, F), -.27, -.27, 0, .27, .27, .55)
f = place(5.1, YB - .62, F)                                # tandoor: a clay oven in a tiled block
box(r, f, -.6, -.55, 0, .6, .6, .82, "paint", TEAL, .02, "b"), turned(r, f, [(.42, .82), (.36, .9), (.26, .94), (.24, .92), (.24, .6), (0, .6)], "rubber", 0, 0, 0, 22, (.5, .24, .13)), turned(r, f, [(.23, .66), (0, .67)], "glow", 0, 0, 0, 16, (1, .25, .03))
for i in range(7):
    box(r, f, -.56 + .16 * i, -.562, .1, -.44 + .16 * i, -.55, .74, "paint", CORAL if i % 2 else IVORY, .004, "k")
lamp(5.1, YB - .62, F + 1.15, 9, .2), block(f, -.6, -.55, 0, .6, .6, .9)
f = north
for i in range(3):                                         # copper pans on the back wall
    q = .2 - .03 * i
    turned(r, f, [(0, -.07), (q * .85, -.07), (q, -.0), (0, -.005)], "gold", 2.75 + .5 * i, -.01, F + 2.1, 20, WHITE, "d"), bar(r, f, [(2.75 + .5 * i, -.02, F + 2.1 + q), (2.75 + .5 * i, -.02, F + 2.1 + q + .25)], .012, "black", WHITE, 5)
f = place(5.6, 5.6, F, 90)                                 # working table in the middle
box(r, f, -1.1, -.4, .86, 1.1, .4, .9, "steel", SILVER, .01, ""), box(r, f, -1.05, -.36, .25, 1.05, .36, .275, "steel", SILVER, 0, "")
for u in (-1.03, 1.03):
    for d in (-.33, .33):
        bar(r, f, [(u, d, 0), (u, d, .86)], .022, "steel", SILVER, 6)
block(f, -1.1, -.4, 0, 1.1, .4, .9)
turned(r, f, [(.2, 0), (.2, .02), (0, .02)], "wood", -.5, 0, .9, 20), turned(r, f, [(.13, 0), (.13, .006), (0, .008)], "paint", -.5, 0, .92, 18, (.9, .78, .55)), turned(r, f, [(.008, -.2), (.012, -.13), (.026, -.12), (.03, 0), (.026, .12), (.012, .13), (.008, .2)], "wood", -.5, .22, .93, 10, WHITE, "u")
for i in range(4):
    turned(r, f, [(.03, 0), (.045, .02), (.03, .05), (0, .056)], "paint", -.05 + .11 * i, -.18, .9, 8, (.9, .8, .6))
for i in range(3):                                         # sweet boxes ready to go
    box(r, f, .42 + .02 * i, -.18, .9 + .09 * i, .8 + .02 * i, .12, .985 + .09 * i, "paint", (CORAL, IVORY, TEAL)[i], .005, "b"), box(r, f, .59 + .02 * i, -.182, .9 + .09 * i, .63 + .02 * i, .122, .988 + .09 * i, "gold", WHITE, 0, "b")
door("outside", "cafe_kitchen", KWIN[0] - KWIN[1], 0, KWIN[0] + KWIN[1], Y0, KWIN[2], KWIN[3] + KWIN[1])

# ================================================================== walls, terrace and steps for the player
top = T
walls("x", 0, Y0, -W, W, [(DOOR[0] - DOOR[1], DOOR[0] + DOOR[1], F, 3.3)], 0, T)
walls("x", YB, D, -W, W, [], 0, T), walls("y", -W, X0, 0, D, [], 0, T), walls("y", X1, W, 0, D, [], 0, T)
walls("y", XM, XE, Y0, YB, [(*KDOOR, F, F + 2.3), (*PASS, F + 1.05, F + 2.1)], 0, T)
block(house, -W, -3.3, -.5, W, D, F), block(house, -W, 0, C, W, D, T)                         # floor with the veranda, roof
for i in range(2):                                         # two broad steps
    block(house, -4.4, -3.3 - .35 * (2 - i), -.3, -.6, -3.3, .1 * (i + 1))
SX0, SX1, SY0, SY1, N = W + .1, W + 1.4, 1.2, 8.7, 25       # stairs to the terrace along the east side
ramps.append({"from": unity((SX0 + SX1) / 2, SY0 - .3, 0), "to": unity((SX0 + SX1) / 2, SY1, T), "width": 1.25})
block(house, SX0 - .1, SY1, T - .2, SX1, SY1 + 1.5, T)
for i in range(6):
    a, b = SY0 + (SY1 - SY0) * i / 6, SY0 + (SY1 - SY0) * (i + 1) / 6
    block(house, SX1, a, 0, SX1 + .08, b, T * (i + 1) / 6 + 1.)
block(house, SX1, SY1, T, SX1 + .08, SY1 + 1.5, T + 1.), block(house, SX0, SY1 + 1.5, T, SX1, SY1 + 1.58, T + 1.)
P = .95                                                    # wall around the terrace
walls("x", 0, .25, -W, W, [], T, T + P), walls("x", D - .25, D, -W, W, [], T, T + P), walls("y", -W, -W + .25, 0, D, [], T, T + P), walls("y", W - .25, W, 0, D, [(SY1 + .1, SY1 + 1.4, T, T + P)], T, T + P)

# ================================================================== front doors
for s, name in ((-1, "left"), (1, "right")):
    c, q, lo, sp = DOOR
    a, b = (c - q + .02, c - .004) if s < 0 else (c + .004, c + q - .02)
    p = Part(f"door_{name}")
    at = front(0, .12)
    for d0, d1 in ((-.03, .03),):
        box(p, at, a, d0, F + .02, a + .11, d1, sp - .03, "paint", TEAL, .006, ""), box(p, at, b - .11, d0, F + .02, b, d1, sp - .03, "paint", TEAL, .006, "")
        for z0, z1 in ((F + .02, F + .2), (F + .95, F + 1.05), (sp - .15, sp - .03)):
            box(p, at, a + .11, d0, z0, b - .11, d1, z1, "paint", TEAL, .004, "lr")
        box(p, at, a + .11, -.015, F + .2, b - .11, .015, F + .95, "paint", (.02, .24, .25), 0, "lrtb")
    for f_, sgn in ((at, 1),):
        p.at = at
        p.panel(a + .16, F + .25, b - .16, F + .9, "paint", .05, .02, -.015)
    flat(p, at, [(a + .11, 0, F + 1.05), (b - .11, 0, F + 1.05), (b - .11, 0, sp - .15), (a + .11, 0, sp - .15)], "clear")
    h = (b - .055) if s < 0 else (a + .055)
    for d in (-.08, .08):
        bar(p, at, [(h, d * .4, F + .85), (h, d, F + .9), (h, d, F + 1.3), (h, d * .4, F + 1.35)], .013, "gold", WHITE, 6)
    loose.append((p, (a if s < 0 else b, .12, F)))

# ================================================================== outside
for level in (0, 1, 2):
    building.LOD = level
    p = Part("out")
    f = front()
    soft = 0
    WALL = (.93, .8, .6)
    hs = sorted([DOOR, *WINS, KWIN])
    arched(p, f, -W, F - .3, W, T, hs, WALL, .14)
    for c, q, lo, sp in hs:
        if level < 2:
            arch_frame(p, f, c, q, lo, sp, .16, .06, "paint", IVORY, 0, 10, lo > F + .1)
            arch_glass(p, f, c, q, lo, sp, .1, "clear", WHITE, "wood", lo > F + .1) if lo > F + .1 else None
            if lo > F + .1:                                # shutters beside the windows
                for s in {-7.: (-1,), -4.9: (), -.1: (), 1.95: (1,)}.get(c, (-1, 1)):
                    a, b = sorted((c + s * (q + .2), c + s * (q + .52)))
                    box(p, f, a, -.05, lo, b, 0, sp + .1, "paint", TEAL, soft, "k")
                    if level == 0:
                        for i in range(int((sp - lo - .02) / .22)):
                            z = lo + .06 + .22 * i
                            flat(p, f, [(a + .04, -.052, z), (b - .04, -.052, z), (b - .04, -.075, z + .1), (a + .04, -.075, z + .1)], "paint", (.02, .26, .27))
                box(p, f, c - q - .1, -.3, lo - .32, c + q + .1, -.06, lo - .1, "paint", CORAL, soft, "k")
                for i in range(3 if level == 0 else 1):
                    bush(p, c - .5 + .5 * i, -.18, lo - .12, .5 if level == 0 else .9, 60 + i)
            else:                                          # fanlight over the door
                n = 10
                arc = [(c - q * math.cos(math.pi * i / n), sp + q * math.sin(math.pi * i / n)) for i in range(n + 1)]
                flat(p, front(0, .1), [(c - q, 0, sp + .05), (c + q, 0, sp + .05), *[(a, 0, b) for a, b in arc[::-1]][1:-1]], "clear")
                box(p, f, c - q, .06, sp - .03, c + q, .18, sp + .05, "paint", TEAL, 0, "lr")
                for i in range(1, 6):
                    a = math.pi * i / 6
                    bar(p, front(0, .1), [(c - .25 * math.cos(a), 0, sp + .25 * math.sin(a)), (c - q * math.cos(a), 0, sp + q * math.sin(a))], .014, "paint", TEAL, 4)
    for q_, u0, u1 in ((left(-W), -D, 0), (right(W), 0, D), (back(D), -W, W)):
        flat(p, q_, [(u0, 0, 0), (u1, 0, 0), (u1, 0, T), (u0, 0, T)], "plaster", WALL)
        box(p, q_, u0, -.05, 0, u1, 0, 1., "stone", WHITE, soft, "kb")
        if level < 2:
            for k in range(3):                             # blind arches so the sides are not empty
                c = u0 + (u1 - u0) * (k + .5) / 3
                arch_frame(p, q_, c, .75, 1.2, 2.5, .14, .05, "paint", IVORY, 0, 10, True)
                pts = [(c - .75, 1.2), (c + .75, 1.2), *[(c + .75 * math.cos(math.pi * i / 10), 2.5 + .75 * math.sin(math.pi * i / 10)) for i in range(11)]]
                flat(p, q_, [(a, -.01, b) for a, b in pts], "paint", TEAL)
    box(p, f, -W, -.05, 0, W, 0, F + .0, "stone", WHITE, 0, "kb")
    for z0, z1, o, t in ((T - .28, T - .12, .1, IVORY), (T - .12, T + .02, .18, CORAL)):         # bands under the terrace
        for i, (q_, u0, u1) in enumerate(((f, -W - o, W + o), (left(-W), -D - o, o), (right(W), -o, D + o), (back(D), -W - o, W + o))):
            e = .003 * (i % 2)                             # corners overlap, but never in the same plane
            box(p, q_, u0 + e, -o + e, z0 + e, u1 - e, 0, z1 - e, "paint", t, 0, "k")
    # terrace: wall, floor, pergola, tables
    for q_, u0, u1, cut in ((f, -W, W, None), (left(-W), -D, 0, None), (right(W), 0, D, (SY1 + .05, SY1 + 1.45)), (back(D), -W, W, None)):
        for a, b in free([cut], u1) if cut else [(u0, u1)]:
            e = 0 if u0 == -W else .003
            box(p, q_, a + e, e, T, b - e, .22, T + P - .08, "plaster", WALL, 0, "bt"), box(p, q_, a - (0 if cut else .05) + e, -.05 + e, T + P - .08 + e, b + (0 if cut else .05) - e, .27, T + P - e, "paint", IVORY, soft, "")
    if level < 2:
        slabs(p, -W + .2, .2, W - .2, D - .2, T + .012, .85 if level == 0 else 2.2, (.62, .33, .2), .008, 9, .1, "paint")
    else:
        floor(p, -W + .2, .2, W - .2, D - .2, T + .01, "paint", (.62, .33, .2))
    px0, px1, py0, py1, ph = -7.6, .2, 4.2, 10.2, 2.5
    for x in (px0, (px0 + px1) / 2, px1):
        for y in (py0, py1):
            box(p, f, x - .08, y - .08, T, x + .08, y + .08, T + ph, "wood", WHITE, soft, "b")
    for y in (py0, py1):
        box(p, f, px0 - .4, y - .06, T + ph, px1 + .4, y + .06, T + ph + .18, "wood", WHITE, soft, "")
    for i in range((20, 10, 5)[level]):
        x = px0 - .3 + (px1 - px0 + .6) * (i + .5) / (20, 10, 5)[level]
        box(p, f, x - .035 * (1 + level), py0 - .4, T + ph + .18, x + .035 * (1 + level), py1 + .4, T + ph + .28, "wood", WHITE, 0, "b")
    creeper(p, lambda u, d, z: (u, py0 - .3 + d, z), [(px0 - .3, T + ph + .2), (-3.9, T + ph + .28), (-1.5, T + ph + .15)], .32, (.85, .05, .32), 4, 26)
    creeper(p, lambda u, d, z: (u, py0 - .05 + d, z), [(px0, T + .8), (px0, T + ph)], .22, (.85, .05, .32), 6, 26)
    if level < 2:
        for y in (5.4, 7.2, 9.):
            lights_on_wire(p, (px0, y, T + ph - .02), (px1, y, T + ph - .02), .28, 9 if level == 0 else 5)
        for k, (x, y) in enumerate(((-6., 5.8), (-3.6, 8.2), (-1.3, 5.8))):
            q_ = front(x, y)
            turned(p, q_, [(.24, 0), (.03, .04), (.03, .7), (.42, .72), (.42, .75), (0, .75)], "wood", 0, 0, T, 16)
            for s in range(3 if level == 0 else 0):
                a = tau * s / 3 + k
                h = place(x + .85 * math.cos(a), y + .85 * math.sin(a), T, math.degrees(a) - 90)
                for u, d in ((-.19, -.19), (.15, -.19), (-.19, .15), (.15, .15)):
                    box(p, h, u, d, 0, u + .04, d + .04, .45, "wood", WHITE, 0, "tb")
                box(p, h, -.21, -.21, .42, .21, .21, .47, "cloth", (TEAL, CORAL, (.9, .62, .12))[(s + k) % 3], .01, ""), box(p, h, -.2, .15, .55, .2, .19, .92, "wood", WHITE, .008, "")
                block(h, -.21, -.21, 0, .21, .21, .9), spot(f"cafe_terrace_{k}_{s}", "sit", *h(0, 0, 0)[:2], T + .47, math.degrees(a) - 90)
            if level == 0:
                block(place(x, y, T), -.32, -.32, 0, .32, .32, .75), cup(p, q_, .15, .1, T + .75, 1.2, CORAL), cup(p, q_, -.15, -.1, T + .75, 1.2, IVORY)
        umbrella(p, 4.6, 3.2, T, 1.5, CORAL, IVORY), umbrella(p, 4.9, 7.4, T, 1.5, TEAL, IVORY)
        for x, y in ((4.6, 3.2), (4.9, 7.4)):              # low lounge chairs under them, facing the sea
            for s in (-1, 1):
                h = place(x + s * .75, y - .1, T, s * -8)
                box(p, h, -.33, -.7, .18, .33, .2, .26, "wood", WHITE, soft, ""), flat(p, h, [(-.3, .15, .26), (.3, .15, .26), (.3, .62, .85), (-.3, .62, .85)], "cloth", CORAL if y < 5 else TEAL), flat(p, h, [(-.3, -.68, .275), (.3, -.68, .275), (.3, .17, .275), (-.3, .17, .275)], "cloth", CORAL if y < 5 else TEAL)
                for u in (-.31, .27):
                    box(p, h, u, -.65, 0, u + .04, -.61, .18, "wood", WHITE, 0, "tb"), box(p, h, u, .1, 0, u + .04, .14, .18, "wood", WHITE, 0, "tb")
                if level == 0:
                    block(h, -.33, -.7, 0, .33, .6, .8), spot(f"cafe_sun_{int(y)}_{'ab'[s > 0]}", "sit", *h(0, 0, 0)[:2], T + .28, s * -8)
        for x, y in ((-W + .7, .75), (W - .75, .75), (-W + .7, D - .75), (1.6, D - .75)):
            planter(p, x, y, T, .55, .55, .5, "paint", 1.2 if level == 0 else 1.4, CORAL, level == 0, 70 + int(x))
    # stairs to the terrace
    if level < 2:
        n = N if level == 0 else 12
        for i in range(n):
            y, h = SY0 + (SY1 - SY0) * i / n, T * (i + 1) / n
            box(p, f, SX0 - .1, y, 0 if i < 3 else h - .5, SX1, y + (SY1 - SY0) / n + .001, h - .04, "plaster", WALL, 0, "lkt"), box(p, f, SX0 - .1, y - .02, h - .04, SX1 + .02, y + (SY1 - SY0) / n, h, "paint", (.62, .33, .2), 0, "lk")
        box(p, f, SX0 - .1, SY1, T - .3, SX1, SY1 + 1.5, T, "plaster", WALL, 0, "l"), box(p, f, SX1 - .2, SY1 + 1.3, 0, SX1, SY1 + 1.5, T - .3, "plaster", WALL, 0, "bt")
        pts = [(SX1 - .04, SY0, 1.05), (SX1 - .04, SY1, T + 1.), (SX1 - .04, SY1 + 1.45, T + 1.), (SX0, SY1 + 1.45, T + 1.)]
        bar(p, f, pts, .028, "wood", WHITE, 6)
        for i in range(17 if level == 0 else 8):
            t = i / (16 if level == 0 else 7)
            y = SY0 + (SY1 - SY0) * t
            bar(p, f, [(SX1 - .04, y, T * t + .02), (SX1 - .04, y, 1.05 + (T - .05) * t)], .012, "black", WHITE, 4)
    # veranda with tables under a striped awning
    slabs(p, -W, -3.3, W, 0, F, .8 if level == 0 else 1.7, (.62, .33, .2), .008, 11, .1) if level < 2 else floor(p, -W, -3.3, W, 0, F, "paint", (.62, .33, .2))
    for q_, u0, u1 in ((front(0, -3.3), -W, W), (left(-W), 0, 3.3), (right(W), -3.3, 0)):
        flat(p, q_, [(u0, 0, -.3), (u1, 0, -.3), (u1, 0, F), (u0, 0, F)], "stone")
    for i in range(2):
        box(p, f, -4.4, -3.3 - .35 * (2 - i), -.1, -.6, -3.3, .1 * (i + 1), "stone", WHITE, 0, "bk")
    awning(p, f, -7.95, -3.85, 3.62, 1.7, .55, CORAL, IVORY, .34 if level == 0 else .68), awning(p, f, -1.15, 7.2, 3.62, 1.7, .55, TEAL, IVORY, .35 if level == 0 else .7)
    if level < 2:
        for k, x in enumerate((-6.7, 1., 3.6, 6.2)):
            y = -1.7
            q_ = front(x, y)
            turned(p, q_, [(.24, 0), (.03, .04), (.03, .7), (.38, .72), (.38, .75), (0, .75)], "wood", 0, 0, F, 14)
            if level == 0:
                block(place(x, y, F), -.3, -.3, 0, .3, .3, .75), cup(p, q_, .12, .05, F + .75, 1.2, (CORAL, TEAL)[k % 2])
                for s in (-1, 1):
                    h = place(x + s * .78, y, F, s * 90)
                    for u, d in ((-.19, -.19), (.15, -.19), (-.19, .15), (.15, .15)):
                        box(p, h, u, d, 0, u + .04, d + .04, .45, "wood", WHITE, 0, "tb")
                    box(p, h, -.21, -.21, .42, .21, .21, .47, "cloth", (TEAL, CORAL)[(k + (s > 0)) % 2], 0, ""), box(p, h, -.2, .15, .55, .2, .19, .92, "wood", WHITE, 0, "")
                    block(h, -.21, -.21, 0, .21, .21, .9), spot(f"cafe_veranda_{k}_{'ab'[s > 0]}", "sit", x + s * .78, y, F + .47, s * 90)
        for k, x in enumerate((-W + .5, -4.75, -.25, W - .5)):
            planter(p, x, -2.95, F, .55, .45, .45, "paint", 1.1, TEAL, level == 0, 80 + k)
        for s in (-1, 1):                                  # wall lamps by the door
            u = DOOR[0] + s * 1.34
            box(p, f, u - .05, -.16, 2.35, u + .05, 0, 2.42, "black"), turned(p, f, [(.05, 0), (.08, .22), (.0, .3)], "glow", u, -.13, 2.08, 8, (1, .72, .4))
    # name: big letters on a teal board along the terrace wall, with a cup
    c = DOOR[0]
    box(p, f, -7.4, -.16, T + .12, 6.1, -.05, T + 1.42, "paint", TEAL, soft, "k")
    p.at = f
    p.panel(-7.45, T + .07, 6.15, T + 1.47, "gold", .09, .03, -.16)
    words(p, f, "COAST CAFE", 1.45, -1.5, -.16, T + .3, "gold", WHITE, .1 if level < 2 else 0), words(p, f, "SWEETS & CHAI", .5, 4.3, -.16, T + .82, "paint", IVORY, .04 if level == 0 else 0, "CENTER", 1), words(p, f, "OPEN TILL LATE", .28, 4.3, -.16, T + .42, "paint", (1, .62, .3), .03 if level == 0 else 0, "CENTER", 1)
    q_ = lambda u, d, z: (-6.3 + u, -.45 + d, T + .28 + z)
    turned(p, q_, [(.2, 0), (.24, .05), (.42, .3), (.5, .78), (.46, .78), (.4, .66)], "paint", 0, 0, 0, 20, CORAL), turned(p, q_, [(.43, .68), (0, .69)], "paint", 0, 0, 0, 18, (.5, .24, .08))
    bar(p, q_, [(.45, 0, .62), (.68, 0, .6), (.68, 0, .3), (.38, 0, .24)], .045, "paint", CORAL, 6)
    for s in (-1, 0, 1):                                   # steam
        bar(p, q_, [(s * .18 + .06 * math.sin(k * 1.5 + s), 0, .8 + .13 * k) for k in range(5)], .022, "paint", IVORY, 5 if level < 2 else 3)
    creeper(p, f, [(W - .3, .4), (W - .15, 2.2), (W - .6, 3.6), (5.6, T - .2)], .34, (.85, .05, .32), 9, 46)
    creeper(p, right(W), [(.15, .5), (.3, 2.6), (.5, T), (.4, T + 1.)], .3, (.85, .05, .32), 12, 40)
    creeper(p, left(-W), [(-.3, .5), (-.4, 2.), (-1.4, T - .4), (-2.6, T + .7)], .34, (.95, .35, .05), 14, 40)
    # path to the road
    floor(p, -4.4, -7.2, -.6, -3.9, .015, "stone", WHITE), floor(p, -W - 1., -7.2, W + 1.8, -3.3, .008, "rubber", (.62, .53, .4))
    outside.append((level, p))
building.LOD = 0
p = Part("shade_windows")
for c, q, lo, sp in [DOOR, *WINS, KWIN]:
    pts = [(c - q, lo), (c + q, lo), *[(c + q * math.cos(math.pi * i / 6), sp + q * math.sin(math.pi * i / 6)) for i in range(7)]]
    flat(p, front(0, .22), [(a, 0, b) for a, b in pts], "shade")
loose.append((p, (0, .22, 0)))
save_town(inside, outside, loose, OUT, "cafe")
