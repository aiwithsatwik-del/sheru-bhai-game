"""The loose things of the auction house: antiques, the auctioneer's desk and hammer, the turning table, the stage curtain, bidding boards.

Usage: python build_auction_props.py OUT_DIR
Writes auction_props.glb, one object for each thing with its foot at 0,0,0 and its front toward -Y (the guests), and auction_props.blend.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from town_kit import *  # noqa: E402,F403
from building import Part, emblem  # noqa: E402
from auction_parts import *  # noqa: E402,F403
from mansion_room import SMALL  # noqa: E402

OUT = os.path.abspath(sys.argv[-1])
os.makedirs(OUT, exist_ok=True)
things = []
f = front()
VELVET, COBALT, PORCELAIN = (.3, .006, .02), (.012, .045, .3), (.9, .92, .95)


def thing(name):
    things.append(Part(name))
    return things[-1]


def lion(p, x, y, z, s, yaw=0.):
    c, q = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    v, faces = SMALL
    p.at, p.tint = (lambda u, d, h: (x + s * (c * u - q * d), y + s * (q * u + c * d), z + s * h)), WHITE
    for t in faces:
        p.poly([tuple(v[i]) for i in t], "gold")


# ------------------------------------------------------------------ gramophone
p = thing("gramophone")
eight = lambda q, turn=.125: [(q * math.cos(tau * (i / 8 + turn / 2)), q * math.sin(tau * (i / 8 + turn / 2))) for i in range(8)]
levels = [(.36, 0), (.36, .03), (.34, .045), (.31, .055), (.3, .075), (.3, .21), (.315, .225), (.335, .235), (.345, .25), (.345, .27), (.33, .28)]
turned(p, f, [(q, z) for q, z in levels], "wood", sides=8), turned(p, f, [(.33, .28), (0, .28)], "wood", sides=8)
for i in range(8):                                         # a carved panel on every side
    a = tau * (i + .5) / 8
    g = lambda u, d, z, a=a: (math.sin(a) * (.3 * math.cos(tau / 16) - d) + math.cos(a) * u, -math.cos(a) * (.3 * math.cos(tau / 16) - d) + math.sin(a) * u, z)
    frame3(p, g, -.095, .085, .095, .2, .014)
    rosette(p, g, 0, .1425, .04, petals=6)
for z, q in ((.052, .325), (.23, .33)):
    ring3(p, f, z, q, .007, sides=24, round_=5)
turned(p, f, [(.27, .281), (.27, .3), (.262, .304), (.1, .304), (.1, .306), (.02, .306), (.02, .325), (.006, .33), (0, .33)], "black", 0, -.02, 0, 40)
for k in range(5):                                         # grooves catch the light
    turned(p, f, [(.25 - .028 * k, .3045), (.244 - .028 * k, .3058), (.238 - .028 * k, .3045)], "marble", 0, -.02, 0, 40)
turned(p, f, [(.1, .3062), (0, .3062)], "paint", 0, -.02, 0, 28, VELVET), turned(p, f, [(.092, .3066), (.086, .3066)], "gold", 0, -.02, 0, 28)
pipe(p, f, curve([(.3, 0, .15), (.37, 0, .15), (.41, 0, .13), (.41, -.0, .06)], 4), .011), turned(p, f, [(.0, 0), (.019, .006), (.024, .05), (.016, .085), (0, .09)], "wood", .425, 0, .025, 10)
# neck and tone arm
neck = curve([(0, .3, .28), (0, .33, .42), (0, .33, .56), (0, .27, .68), (0, .19, .745)], 5)
pipe(p, f, neck, [.03 + .002 * i for i in range(len(neck))], sides=14)
turned(p, f, [(.06, 0), (.06, .02), (.04, .04), (.045, .07), (.036, .08)], "gold", 0, .3, .28, 18)
pipe(p, f, curve([(0, .3, .37), (.05, .2, .385), (.1, .06, .37), (.11, -.02, .345)], 4), .013), turned(p, f, [(0, -.014), (.034, -.014), (.038, 0), (.034, .014), (0, .014)], "gold", .11, -.045, .345, 18, WHITE, "d")
pipe(p, f, [(.11, -.045, .335), (.113, -.052, .306)], .003, "steel", sides=4)
# the horn: ten petals that curl over at the edge, gold inside and deep red outside
axis, side_, up = np.array([0, -.8, .6]), np.array([1., 0, 0]), np.array([0, .6, .8])
root = np.array(neck[-1])
N = 10
prof = [(0, .045), (.1, .055), (.2, .078), (.3, .118), (.38, .175), (.44, .245), (.475, .315), (.485, .372), (.468, .408)]


def horn(s, t, out=0.):
    k = t * (len(prof) - 1)
    i = min(int(k), len(prof) - 2)
    l, q = np.array(prof[i]) + (np.array(prof[i + 1]) - np.array(prof[i])) * (k - i)
    petal = abs(math.sin(math.pi * N * s)) ** .55
    q = (q + out) * (1 - .17 * t ** 1.5 * (1 - petal))
    l = l + .035 * t ** 3 * petal
    a = tau * s
    return tuple(root + axis * l + side_ * q * math.cos(a) + up * q * math.sin(a))


sheet(p, f, lambda s, t: horn(s, t), N * 8, 14, "gold", close=True, flip=True)
sheet(p, f, lambda s, t: horn(s, t, .006), N * 8, 14, "paint", (.32, .008, .018), close=True)
for i in range(N):                                         # ribs in the seams, on the outside
    pipe(p, f, [horn(i / N, t, .008) for t in np.linspace(.02, 1, 9)], .0045, sides=5)
pipe(p, f, [horn(s, 1, .003) for s in np.linspace(0, 1, N * 8 + 1)], .0055, sides=5, caps=False)

# ------------------------------------------------------------------ vase: cobalt and white porcelain in gold mounts
p = thing("vase")
foot = [(.0, 0), (.2, 0), (.205, .02), (.18, .035), (.17, .06), (.13, .08), (.115, .11), (.13, .13)]
turned(p, f, foot, "gold", sides=40)
body = curve([(.12, .13), (.17, .19), (.24, .3), (.275, .42), (.262, .54), (.2, .66), (.125, .74), (.1, .8)], 4)
turned(p, f, body, "paint", sides=56, tint=COBALT)
turned(p, f, curve([(.1, .8), (.092, .88), (.11, .96), (.165, 1.02)], 4), "paint", sides=48, tint=COBALT), turned(p, f, curve([(.155, 1.02), (.1, .955), (.084, .88), (.08, .8)], 3), "gold", sides=40)
for q, z, t in ((.17, 1.02, .011), (.103, .8, .012), (.127, .735, .009), (.277, .42, .006), (.13, .135, .012)):
    ring3(p, f, z, q, t, sides=48)


def onto(z):
    """Radius of the vase at a height."""
    return float(np.interp(z, [b for _, b in body], [a for a, _ in body]))


def wrapped(angle):
    """A wall that is bent round the vase: u along the belly, z up."""
    return lambda u, d, z: ((onto(z) - d) * math.sin(angle + u / .27), -(onto(z) - d) * math.cos(angle + u / .27), z)


for i in range(4):
    g = wrapped(tau * i / 4)
    oval = [(.135 * math.cos(a), .43 + .15 * math.sin(a)) for a in np.linspace(0, tau, 25)]
    for k in range(4):                                     # white field, bent with the belly
        for (a, b), (c, e) in zip(oval, oval[1:]):
            m = lambda x, z, w: (x * w, -.003, .43 + (z - .43) * w)
            w0, w1 = k / 4, (k + 1) / 4
            q = [m(a, b, w1), m(c, e, w1), m(c, e, w0), m(a, b, w0)]
            flat(p, g, q[::-1] if k else q[:2][::-1] + q[2:3], "paint", PORCELAIN)
    pipe(p, g, [(x, -.004, z) for x, z in oval], .0055, sides=5, caps=False)
    if i % 2 == 0:                                         # a lotus, and a lion on the other two sides
        for a in (-64, -40, -18, 0, 18, 40, 64):
            t = math.radians(a)
            leaf3(p, lambda u, d, z: g(u, d - .004, z), (.02 * math.sin(t), .37), (.095 * math.sin(t), .37 + .13 * math.cos(t)), .021, .5, "paint", (.75, .06, .2) if abs(a) % 40 else (.9, .35, .42))
        for s in (-1, 1):
            leaf3(p, lambda u, d, z: g(u, d - .004, z), (0, .365), (s * .1, .34), .017, .4, "paint", (.02, .25, .12)), pipe(p, g, [(0, -.005, .37), (0, -.005, .3)], .003, "paint", (.02, .25, .12), 4)
    else:
        p.at, p.tint = g, WHITE
        emblem(p, .2, 0, -.004, .43, .006)
    g = wrapped(tau * (i + .5) / 4)                        # gold leaves between the fields
    for z0, z1, w in ((.2, .33, .02), (.62, .5, .02)):
        for s in (-1, 0, 1):
            leaf3(p, lambda u, d, z: g(u, d - .002, z), (0, z0), (s * .05, z1 - .02 * abs(s)), w, .5)
    rosette(p, lambda u, d, z: g(u, d - .003, z), 0, .42, .035, petals=6)
for s in (-1, 1):                                          # handles with rams' curls
    pipe(p, f, curve([(s * .1, 0, .9), (s * .2, 0, .95), (s * .3, 0, .86), (s * .305, 0, .72), (s * .25, 0, .62), (s * .235, 0, .57)], 5), [.012 + .008 * math.sin(math.pi * i / 25) for i in range(26)], sides=9)
    for x, z in ((s * .1, .9), (s * .236, .575)):
        ball(p, f, x, 0, z, .026)
    pipe(p, f, [(x, 0, z) for x, z in spiral(s * .25, .89, .045, 1.1, s)], .008, sides=6)

# ------------------------------------------------------------------ long case clock
p = thing("clock")
box(p, f, -.33, -.24, 0, .33, .22, .09, "wood", WHITE, .015, "b"), box(p, f, -.3, -.21, .09, .3, .2, .5, "wood", WHITE, .012, "b"), box(p, f, -.33, -.235, .5, .33, .21, .55, "wood", WHITE, .018, "")
frame3(p, front(0, -.21), -.24, .14, .24, .45, .03), rosette(p, front(0, -.21), 0, .295, .1)
for s in (-1, 1):                                          # the case is open behind the glass, so the pendulum is seen
    a, b = sorted((s * .235, s * .17))
    box(p, f, a, -.16, .55, b, .16, 1.62, "wood", WHITE, .008, "tb")
    turned(p, f, [(.022, 0), (.03, .03), (.018, .06), (.018, .9), (.03, .95), (.022, 1.)], "gold", s * .215, -.18, .58, 10)
box(p, f, -.235, .13, .55, .235, .17, 1.62, "wood", WHITE, 0, "tb"), box(p, f, -.17, .12, .55, .17, .13, 1.62, "marble", WHITE, 0, "tbk")
box(p, f, -.17, -.16, .55, .17, -.13, .62, "wood", WHITE, 0, "b"), box(p, f, -.17, -.16, 1.55, .17, -.13, 1.62, "wood", WHITE, 0, "")
frame3(p, front(0, -.16), -.172, .6, .172, 1.57, .022), flat(p, front(0, -.15), [(-.16, 0, .61), (.16, 0, .61), (.16, 0, 1.56), (-.16, 0, 1.56)], "clear")
for s in (-1, 1):                                          # weights on chains
    turned(p, f, [(0, 0), (.028, .008), (.028, .17), (.01, .18), (0, .185)], "gold", s * .085, .03, .85 + .12 * s, 12), pipe(p, f, [(s * .085, .03, 1.03 + .12 * s), (s * .085, .03, 1.6)], .004, sides=4)
box(p, f, -.31, -.225, 1.62, .31, .2, 1.68, "wood", WHITE, .016, ""), box(p, f, -.27, -.19, 1.68, .27, .19, 2.2, "wood", WHITE, .008, "")
box(p, f, -.31, -.225, 2.2, .31, .2, 2.25, "wood", WHITE, .016, "")
for s in (-1, 1):
    turned(p, f, [(.03, 0), (.036, .03), (.022, .05), (.02, .25), (.022, .44), (.036, .47), (.03, .52)], "wood", s * .27, -.205, 1.68, 12)
    for z in (1.7, 2.17):
        ring3(p, front(s * .27, -.205), z, .031, .006, sides=12)
    pipe(p, front(0, -.2), [(x, 0, z) for x, z in curve([(s * .31, 2.26), (s * .24, 2.34), (s * .13, 2.37)], 4)] + [(x, 0, z) for x, z in spiral(s * .1, 2.42, .05, 1., -s, math.pi * (.5 - .5 * s) + s * .9)], .02, "wood", sides=8)
    rosette(p, front(0, -.21), s * .1, 2.42, .035, petals=6)
flat(p, front(0, -.17), [(-.3, 0, 2.25), (.3, 0, 2.25), (.2, 0, 2.33), (.06, 0, 2.36), (-.06, 0, 2.36), (-.2, 0, 2.33)], "wood")
turned(p, f, [(.03, 0), (.045, .02), (.02, .05), (.05, .1), (.035, .15), (.012, .19), (.004, .27), (0, .28)], "gold", 0, -.17, 2.3, 14)
at = front(0, -.19)                                       # dial
box(p, at, -.23, -.012, 1.715, .23, 0, 2.17, "gold", WHITE, .004, "k")
turned(p, at, [(.2, -.03), (.2, -.013)], "gold", 0, 0, 1.942, 44, WHITE, "d"), turned(p, at, [(0, -.02), (.196, -.02)], "paint", 0, 0, 1.942, 44, (.93, .9, .82), "d"); turned(p, at, [(.196, -.02), (.2, -.034), (.212, -.034), (.216, -.012)], "gold", 0, 0, 1.942, 44, WHITE, "d")
for i, n in enumerate(("XII", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI")):
    a = tau * i / 12
    words(p, at, n, .052, .16 * math.sin(a), -.0225, 1.942 + .16 * math.cos(a) - .017, "black", WHITE, .001, "CENTER", 1)
for i in range(60):
    a = tau * i / 60
    c, q = math.sin(a), math.cos(a)
    w = .0022 if i % 5 else .004
    flat(p, at, [(.187 * c - w * q, -.0205, 1.942 + .187 * q + w * c), (.187 * c + w * q, -.0205, 1.942 + .187 * q - w * c), (.194 * c + w * q, -.0205, 1.942 + .194 * q - w * c), (.194 * c - w * q, -.0205, 1.942 + .194 * q + w * c)][::1], "black")
for a, l, w in ((-55, .09, .009), (60, .14, .006)):
    t = math.radians(a)
    leaf3(p, lambda u, d, z: at(u, d - .024, z), (-.02 * math.sin(t), 1.942 - .02 * math.cos(t)), (l * math.sin(t), 1.942 + l * math.cos(t)), w, .3, "black")
ball(p, at, 0, -.028, 1.942, .012)
for x, z in ((-.2, 1.745), (.2, 1.745), (-.2, 2.14), (.2, 2.14)):
    rosette(p, lambda u, d, h: at(u, d - .012, h), x, z, .03, petals=6)
p = thing("clock_pendulum")                                # swings around 0,0,0, which is 1.55 up in the case
pipe(p, f, [(0, 0, 0), (0, 0, -.62)], .006), turned(p, f, [(0, -.016), (.05, -.014), (.078, -.006), (.084, 0), (.078, .006), (0, .012)], "gold", 0, 0, -.66, 30, WHITE, "d"), rosette(p, front(0, -.012), 0, -.66, .05)

# ------------------------------------------------------------------ throne: like Sheru's chair, in crimson, with a sun behind the lion
p = thing("throne")
box(p, f, -.72, -.66, 0, .72, .6, .06, "marble", WHITE, .015, "b"), box(p, f, -.735, -.675, .06, .735, .615, .085, "gold", WHITE, .008, ""), box(p, f, -.66, -.6, .085, .66, .56, .14, "marble", WHITE, .012, "b")
g0 = lambda u, d, z: (u, d, z + .14)
lion_chair(p, g0, (.34, .006, .02))
sun = lambda u, d, z: (u, d + .56, z + .14)
for i in range(21):
    a = math.radians(-100 + 200 * i / 20)
    q = .62 if i % 2 == 0 else .46
    leaf3(p, sun, (.33 * math.sin(a), 1.62 + .33 * math.cos(a)), (q * math.sin(a), 1.62 + q * math.cos(a)), .045, .6)
    leaf3(p, lambda u, d, z: (-u, .57 - d, z + .14), (.33 * math.sin(a), 1.62 + .33 * math.cos(a)), (q * math.sin(a), 1.62 + q * math.cos(a)), .045, .6)
for s in (-1, 1):                                          # jewels on the crown
    for a, q, t in ((.2, .034, (.6, .0, .03)), (.33, .026, (.0, .35, .12))):
        turned(p, lambda u, d, z: (u, d + .5, z + .14), [(0, -.05), (q * .7, -.045), (q, -.02), (q, 0)], "paint", s * a, 0, 1.6 - a * .55, 8, t, "d")

# ------------------------------------------------------------------ telescope on a walnut tripod
p = thing("telescope")
for i in range(3):
    a = tau * i / 3 + math.pi / 6
    c, q = math.cos(a), math.sin(a)
    for s in (-1, 1):
        pipe(p, f, [(.03 * c - s * .03 * q, .03 * q + s * .03 * c, .66), (.2 * c - s * .016 * q, .2 * q + s * .016 * c, .33), (.33 * c, .33 * q, .05)], [.013, .012, .011], "wood", sides=6)
    pipe(p, f, [(.27 * c, .27 * q, .18), (.35 * c, .35 * q, .0)], [.016, .008], sides=8), box(p, lambda u, d, z: (c * u - q * d, q * u + c * d, z), .17, -.03, .31, .21, .03, .35, "gold", WHITE, .004, "")
    pipe(p, f, [(0, 0, .3), (.19 * c, .19 * q, .33)], .006, sides=5)
turned(p, f, [(.0, .24), (.02, .25), (.03, .3), (.02, .35), (0, .36)], "gold", sides=12)
turned(p, f, [(.055, .63), (.07, .65), (.07, .69), (.04, .71), (.03, .76), (.045, .78), (.045, .8)], "gold", sides=22)
box(p, f, -.05, -.04, .78, -.035, .04, .92, "gold", WHITE, .004, ""), box(p, f, .035, -.04, .78, .05, .04, .92, "gold", WHITE, .004, "")
for s in (-1, 1):
    turned(p, f, [(.0, -.0), (.022, .0), (.026, .008), (.022, .02), (0, .022)][::1], "gold", s * .05 if s > 0 else -.072, 0, .9, 14, WHITE, "u")
tilt = math.radians(24)
tube = lambda u, d, z: (u, d * math.cos(tilt) + z * math.sin(tilt) * 1., .9 - d * math.sin(tilt) + z * math.cos(tilt))
turned(p, tube, [(0, -.62), (.066, -.62), (.066, -.6), (.072, -.6), (.072, -.55), (.06, -.545), (.058, -.2), (.063, -.19), (.063, -.16), (.056, -.155), (.056, .1), (.06, .11), (.06, .14), (.043, .15), (.042, .36), (.047, .37), (.047, .4), (.03, .41), (.029, .52), (.036, .53), (.036, .57), (.02, .59), (0, .59)], "gold", 0, 0, 0, 28, WHITE, "d")
turned(p, tube, [(.0591, -.5), (.0591, -.24)], "wood", 0, 0, 0, 28, WHITE, "d"), turned(p, tube, [(0, -.612), (.058, -.622)], "crystal", 0, 0, 0, 24, WHITE, "d")
turned(p, tube, [(0, -.16), (.014, -.16), (.014, .1), (.018, .1), (.018, .14), (0, .14)], "gold", .03, .1, .075, 12, WHITE, "d")
for d in (-.02, .1):
    box(p, tube, .02, d, .04, .04, d + .015, .07, "gold", WHITE, 0, "")
turned(p, tube, [(0, 0), (.03, 0), (.034, .006), (.03, .014), (0, .014)], "gold", .058, .27, 0, 16, WHITE, "u")
pipe(p, tube, [(.02 * math.cos(a), .2, 0) for a in (0, 1)], .001, sides=3)

# ------------------------------------------------------------------ diamond: a true brilliant cut, held by four gold lions' claws
p = thing("diamond")
turned(p, f, [(0, 0), (.33, 0), (.34, .02), (.31, .045), (.3, .07)], "gold", sides=40)
tufted_top = lambda s, t: ((.3 * (1 - t) + .0) * math.cos(tau * s), (.3 * (1 - t)) * math.sin(tau * s), .07 + .075 * math.sin(math.pi / 2 * min(1, t * 1.25)) + .012 * abs(math.sin(8 * math.pi * s)) * math.sin(math.pi * t) - .03 * max(0, t - .6))
sheet(p, f, tufted_top, 32, 8, "cloth", VELVET, close=True)
R_, girdle, table_, crown_, pav = .21, .335, .115, .075, .19
P = lambda i, q, z: (q * math.cos(tau * i / 16), q * math.sin(tau * i / 16), z)
top_, mid, low = girdle + crown_, girdle + crown_ * .55, girdle - pav
g1, g0_ = girdle + .006, girdle - .006
for i in range(0, 16, 2):
    a, b, c = P(i, table_, top_), P(i + 2, table_, top_), P(i + 1, R_ * .78, mid)
    star = [a, c, b]
    kite = [P(i, table_, top_), P(i - 1, R_ * .78, mid), P(i, R_, g1), P(i + 1, R_ * .78, mid)]
    faces = [star, kite, [c, P(i, R_, g1), P(i + 1, R_, g1)], [c, P(i + 1, R_, g1), P(i + 2, R_, g1)], [(0, 0, top_), a, b]]
    k = P(i + 1, R_ * .3, girdle - pav * .74)
    k_ = P(i - 1, R_ * .3, girdle - pav * .74)
    faces += [[P(i, R_, g0_), P(i + 1, R_, g0_), k][::-1], [P(i + 1, R_, g0_), P(i + 2, R_, g0_), k][::-1], [P(i, R_, g0_), k, (0, 0, low), k_][::-1]]
    faces += [[P(j, R_, g0_), P(j + 1, R_, g0_), P(j + 1, R_, g1), P(j, R_, g1)] for j in (i, i + 1)]
    for q in faces:
        n = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0]))
        m = np.mean(q, axis=0) - np.array([0, 0, girdle])
        flat(p, f, q if n @ m > 0 else q[::-1], "crystal")
for i in range(4):
    a = tau * (i + .5) / 4
    c, q = math.cos(a), math.sin(a)
    g = lambda u, d, z, c=c, q=q: (c * u - q * d, q * u + c * d, z)
    pipe(p, g, curve([(.2, 0, .1), (.15, 0, .16), (.17, 0, .25), (.225, 0, .325), (.195, 0, .365)], 4), [.018, .018, .017, .016, .015, .014, .013, .013, .012, .012, .012, .012, .012, .011, .01, .008, .005], sides=8)
    ball(p, g, .2, 0, .1, .026)

# ------------------------------------------------------------------ the auctioneer's desk, hammer and block
p = thing("desk")
wide = [(-.62, .3), (-.62, -.12), (-.42, -.34), (.42, -.34), (.62, -.12), (.62, .3)]
grow = lambda k: [(u * (1 + k), d * (1 + k) - k * .1) for u, d in wide]
for k, z0, z1, m in ((.1, 0, .1, "wood"), (.05, .1, .14, "gold"), (0, .14, 1.0, "wood"), (.05, 1.0, 1.03, "gold"), (.12, 1.03, 1.1, "wood")):
    p.at, p.tint = f, WHITE
    p.solid(grow(k)[::1], z0, z1, m)
frame3(p, front(0, -.34), -.36, .22, .36, .94, .045); emblem(r_at(p, front(0, -.34)), .56, 0, -.0, .585, .05)
for s in (-1, 1):
    g = place(s * .52, -.23, 0, s * 47.7)
    frame3(p, g, -.11, .22, .11, .94, .03)
    for z in (.4, .58, .76):
        rosette(p, g, 0, z, .06, petals=6)
    turned(p, f, [(.035, 0), (.05, .04), (.03, .08), (.03, .74), (.05, .8), (.04, .86)], "gold", s * .62, -.12, .14, 12), turned(p, f, [(.035, 0), (.05, .04), (.03, .08), (.03, .74), (.05, .8), (.04, .86)], "gold", s * .42, -.34, .14, 12)
slope = lambda u, d, z: (u, d, 1.12 + z + (.0 - d) * .28 * -1 + .03)
box(p, lambda u, d, z: (u, d, 1.1 + z), -.3, -.22, 0, .3, .2, .05, "wood", WHITE, .01, "b")
flat(p, f, [(-.28, .18, 1.153), (-.28, -.2, 1.153), (.28, -.2, 1.153), (.28, .18, 1.153)], "cloth", (.012, .09, .06))
flat(p, f, [(-.14, .14, 1.156), (-.14, -.12, 1.156), (.12, -.12, 1.156), (.12, .14, 1.156)], "paint", (.92, .88, .78))
turned(p, f, [(.0, 1.1), (.085, 1.1), (.085, 1.125), (.075, 1.135), (0, 1.135)], "wood", -.45, -.08, 0, 22), ring3(p, front(-.45, -.08), 1.113, .086, .006, sides=22)
pipe(p, f, curve([(.42, -.12, 1.1), (.42, -.14, 1.24), (.38, -.1, 1.36), (.32, -.02, 1.42)], 4), .008, "black", sides=6), turned(p, lambda u, d, z: (.32 + u, -.02 + d, 1.42 + z), [(0, -.03), (.022, -.02), (.026, .01), (.018, .03), (0, .036)], "black", 0, 0, 0, 12)
turned(p, f, [(.07, 1.1), (.07, 1.11), (.02, 1.12), (.012, 1.16), (.045, 1.2), (.05, 1.3), (.046, 1.3)], "crystal", .5, .12, 0, 12)
p = thing("hammer")                                        # held at 0,0,0; the handle runs to +Z and the head lies along Y
turned(p, f, [(0, -.07), (.013, -.065), (.016, -.03), (.011, .02), (.009, .13), (.012, .17), (.012, .2)], "wood", sides=10)
turned(p, f, [(0, -.075), (.03, -.075), (.034, -.068), (.034, -.045), (.027, -.04), (.025, -.02), (.025, .02), (.027, .04), (.034, .045), (.034, .068), (.03, .075), (0, .075)], "wood", 0, 0, .215, 18, WHITE, "d")
for d in (-.043, .043):
    turned(p, f, [(.028, d - .005), (.0355, d - .004), (.0355, d + .004), (.028, d + .005)], "gold", 0, 0, .215, 18, WHITE, "d")

# ------------------------------------------------------------------ turning table and the two halves of the stage curtain
p = thing("table")
turned(p, f, [(2.9, -.05), (2.9, .04), (2.86, .055), (2.8, .055)], "gold", sides=72), turned(p, f, [(2.8, .055), (2.62, .055)], "marble", sides=72), turned(p, f, [(2.62, .055), (2.62, .06), (2.56, .06), (2.56, .055)], "gold", sides=72)
turned(p, f, [(2.56, .055), (0, .055)], "marble", sides=72)
for i in range(24):                                        # a gold sun in the black marble
    a, w = tau * i / 24, (.09 if i % 2 else .14)
    l = 1.9 if i % 2 else 2.4
    q = lambda b, d: (d * math.cos(b), d * math.sin(b), .0575)
    flat(p, f, [q(a - w, .8), q(a, l), q(a + w, .8)][::-1] if False else [q(a - w, .8), q(a, l), q(a + w, .8)][::1], "gold")
turned(p, f, [(.82, .055), (.82, .062), (.74, .062), (.74, .055)], "gold", sides=48)
for s, name in ((-1, "curtain_left"), (1, "curtain_right")):       # its outer edge is at 0,0,0, so making it narrower draws it aside
    p = thing(name)
    a, b = (0, 7.25) if s < 0 else (-7.25, 0)
    drape(p, f, a, b, .02, 6.6, .16, 21, CRIMSON)
    n = len(p.f)
    for x in range(3):
        emblem(r_at(p, front(0, -.3)), 1.05, a + (b - a) * (x + .5) / 3, 0, 2.4, .012)
p = thing("pedestal")                                      # what a small thing stands on. Its top is at .92
turned(p, f, [(0, 0), (.4, 0), (.4, .05), (.37, .07), (.33, .1)], "marble", sides=32)
turned(p, f, [(.335, .1), (.35, .115), (.335, .13), (.3, .135)], "gold", sides=32)
turned(p, f, [(.275, .135), (.262, .2), (.255, .45), (.262, .72), (.275, .78)], "black", sides=32)
for i in range(12):
    a = tau * i / 12
    pipe(p, f, [(.268 * math.cos(a), .268 * math.sin(a), .15), (.257 * math.cos(a), .257 * math.sin(a), .45), (.268 * math.cos(a), .268 * math.sin(a), .77)], .011, sides=5, caps=False)
turned(p, f, [(.3, .775), (.335, .79), (.35, .805), (.335, .82)], "gold", sides=32)
turned(p, f, [(.33, .82), (.38, .85), (.395, .87), (.395, .905), (.385, .92), (0, .92)], "marble", sides=32)
p = thing("board")                                         # the number a guest holds up. The hand is at 0,0,0
turned(p, f, [(0, -.06), (.012, -.055), (.011, .12), (0, .12)], "wood", sides=8)
for s, d in ((1, -.008), (-1, .008)):
    disc = [(.125 * math.cos(a), d, .235 + .125 * math.sin(a)) for a in np.linspace(0, tau, 29)[:-1]]
    flat(p, f, disc[::s], "paint", (.93, .9, .82))
    words(p, f if s > 0 else (lambda u, dd, z: (-u, -dd, z)), "7", .16, 0, -.0085, .18, "gold", WHITE, .002, "CENTER", 2)
turned(p, f, [(.125, -.009), (.133, -.011), (.133, .011), (.125, .009)], "gold", 0, 0, .235, 28, WHITE, "d")

report = {}
for p in things:
    o = p.finish()
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(12 if p.name == "diamond" else 38))
    o.modifiers.new("faces", "TRIANGULATE")
    bpy.ops.object.convert(target="MESH")
    o.name = o.data.name = "prop_" + p.name
    report[p.name] = len(o.data.polygons)
print(report)
bpy.ops.wm.save_as_mainfile(filepath=f"{OUT}/auction_props.blend")
for m in bpy.data.materials:                               # keep the colours in the mesh for the materials that need them
    if m.name in TINTED:
        a = m.node_tree.nodes.new("ShaderNodeVertexColor")
        a.layer_name = "Col"
        m.node_tree.links.new(a.outputs[0], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    m.use_backface_culling = m.name not in ("leaf", "cloth")
bpy.ops.export_scene.gltf(filepath=f"{OUT}/auction_props.glb", export_vertex_color="ACTIVE", export_all_vertex_colors=False)
