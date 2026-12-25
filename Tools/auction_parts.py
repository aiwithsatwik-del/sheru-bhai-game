"""Carved gold, velvet, crystal and chairs for the auction house. Used by build_auction.py and build_auction_props.py.

Metres, front toward -Y. at is a place as in town_kit.py: u to the right, d into the wall, z up.
"""
import math

import numpy as np

import building
from building import emblem
from town_kit import WHITE, bar, box, flat, front, turned

tau = 2 * math.pi
DEEP, CRIMSON, GOLDCLOTH = (.012, .085, .07), (.36, .008, .02), (.78, .5, .13)
GILT, WALNUT_, EMERALD_ = WHITE, (.3, .17, .1), (.01, .15, .09)
r_at = lambda r, at: (setattr(r, "at", at), r)[1]


def fewer(n, least=3):
    return max(least, n // (1, 2, 4)[building.LOD])


def sheet(r, at, fn, nu, nv, mat, tint=WHITE, flip=False, close=False, uv=1.):
    """A curved surface. fn(s, t) gives (u, d, z) for s and t from 0 to 1. It looks towards ds x dt."""
    r.at, r.tint = at, tint
    p = [[fn(i / nu, k / nv) for k in range(nv + 1)] for i in range(nu + 1)]
    if close:
        p[-1] = p[0]
    a = np.array(p, float)
    run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(a[:, nv // 2], axis=0), axis=1))]
    climb = np.r_[0, np.cumsum(np.linalg.norm(np.diff(a[nu // 2], axis=0), axis=1))]
    t = building.TILE.get(mat, 1) / uv
    for i in range(nu):
        for k in range(nv):
            f, w = [p[i][k], p[i + 1][k], p[i + 1][k + 1], p[i][k + 1]], [(run[i], climb[k]), (run[i + 1], climb[k]), (run[i + 1], climb[k + 1]), (run[i], climb[k + 1])]
            keep = [j for j in range(4) if math.dist(f[j], f[j - 1]) > 1e-6]
            if len(keep) < 3:
                continue
            f, w = [f[j] for j in keep], [(w[j][0] / t, w[j][1] / t) for j in keep]
            r.poly(f[::-1] if flip else f, mat, w[::-1] if flip else w)
    r.tint = WHITE


def pipe(r, at, points, radius, mat="gold", tint=WHITE, sides=8, caps=True):
    """A bar whose thickness may change along the way. radius is a number or one for each point. The frame never twists."""
    v = np.array(points, float)
    n = len(v)
    rad = np.full(n, radius, float) if np.isscalar(radius) else np.array(radius, float)
    sides = max(3, sides if building.LOD == 0 else sides // 2)
    axis, rings = None, []
    for j in range(n):
        t = v[min(n - 1, j + 1)] - v[max(0, j - 1)]
        t /= np.linalg.norm(t) + 1e-9
        if axis is None:
            axis = np.eye(3)[np.argmin(abs(t))]
        axis = axis - t * (axis @ t)
        axis /= np.linalg.norm(axis)
        perp = np.cross(t, axis)
        rings.append([tuple(v[j] + rad[j] * (axis * math.cos(a) + perp * math.sin(a))) for a in np.arange(sides) * tau / sides])
    r.at, r.tint = at, tint
    for a, b in zip(rings, rings[1:]):
        for k in range(sides):
            r.poly([a[k - 1], a[k], b[k], b[k - 1]], mat)
    if caps:
        r.poly(rings[0][::-1], mat), r.poly(rings[-1], mat)
    r.tint = WHITE


def curve(points, n=5):
    """More points on a smooth line through the given ones."""
    p = np.array(points, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(p) - 2):
        for k in range(n):
            t = k / n
            a, b, c, d = p[i - 1:i + 3]
            out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return [*out, tuple(p[-2])]


def spiral(x, z, size, turns=1.15, side=1, start=0., n=18):
    """Points of a scroll that rolls inwards, in the plane of a wall."""
    out = []
    for i in range(n + 1):
        t = i / n
        a, q = start + side * tau * turns * t, size * (1 - t) ** .8 + size * .12
        out.append((x + q * math.cos(a), z + q * math.sin(a)))
    return out


def ball(r, at, u, d, z, q, mat="gold", tint=WHITE, sides=10, flat_=1.):
    n = max(3, sides // 2)
    turned(r, at, [(q * math.sin(math.pi * i / n) if 0 < i < n else 0, -q * flat_ * math.cos(math.pi * i / n)) for i in range(n + 1)], mat, u, d, z, sides, tint)


def leaf3(r, at, base, tip, wide, lift=.35, mat="gold", tint=WHITE, bend=(0, 0)):
    """A carved leaf between two points of a wall (u, z). It rises out of the wall in the middle."""
    b, t = np.array(base, float), np.array(tip, float)
    way = t - b
    long = np.linalg.norm(way)
    way /= long
    side = np.array([-way[1], way[0]])
    n = 3 if building.LOD == 0 else 2
    rows = []
    for i in range(n + 1):
        k = i / n
        w = wide * math.sin(math.pi * min(1, k * .85 + .12)) ** .8 * (0 if i == n else 1)
        m = b + way * long * k + side * (bend[0] * math.sin(math.pi * k)) 
        out = -lift * wide * (.4 + math.sin(math.pi * k)) 
        rows.append((m - side * w, m, m + side * w, out))
    r.at, r.tint = at, tint
    for (a, m, c, o), (a2, m2, c2, o2) in zip(rows, rows[1:]):
        P = lambda q, d: (q[0], d, q[1])
        for f in ([P(a, 0), P(m, o), P(m2, o2), P(a2, 0)], [P(m, o), P(c, 0), P(c2, 0), P(m2, o2)]):
            f = [q for j, q in enumerate(f) if math.dist(q, f[j - 1]) > 1e-6]
            if len(f) > 2:
                nn = np.cross(np.subtract(f[1], f[0]), np.subtract(f[2], f[0]))
                r.poly(f if nn[1] < 0 else f[::-1], mat)
    r.tint = WHITE


def rosette(r, at, u, z, size, mat="gold", petals=8):
    for k, (q, n) in enumerate(((size, petals), (size * .62, petals))):
        for i in range(fewer(n, 4)):
            a = tau * (i + .5 * k) / fewer(n, 4)
            leaf3(r, (lambda u_, d, z_, k=k: at(u_, d - .012 * k * size * 6, z_)), (u + q * .12 * math.cos(a), z + q * .12 * math.sin(a)), (u + q * math.cos(a), z + q * math.sin(a)), q * .3, .5, mat)
    ball(r, at, u, -size * .12, z, size * .16, mat, WHITE, 8)


def ring3(r, at, z, big, small, mat="gold", sides=32, round_=6):
    r.at, r.tint = at, WHITE
    r.hoop(0, 0, z, big, small, mat, fewer(sides, 8), 4 if building.LOD == 0 else 3)


def frame3(r, at, u0, z0, u1, z1, wide, mat="gold", tint=WHITE):
    """A carved picture frame: a rounded band, a hollow, and a string of beads would cost too much, so a thin second line."""
    steps = [(0, 0), (.08, .28), (.3, .42), (.5, .34), (.62, .16), (.78, .2), (.9, .14), (1, 0)] if building.LOD == 0 else [(0, 0), (.3, .4), (1, 0)]
    r.at, r.tint = at, tint
    sheets = [[(u0 + i * wide, -h * wide, z0 + i * wide), (u1 - i * wide, -h * wide, z0 + i * wide), (u1 - i * wide, -h * wide, z1 - i * wide), (u0 + i * wide, -h * wide, z1 - i * wide)] for i, h in steps]
    for a, b in zip(sheets, sheets[1:]):
        for i in range(4):
            j = (i + 1) % 4
            r.poly([a[i], a[j], b[j], b[i]], mat)
    r.tint = WHITE


def wainscot(r, at, u0, u1, z, high, n):
    """Walnut panelling with raised fields, a gold bead and a rail on top."""
    if u1 - u0 < .3:
        return
    box(r, at, u0, -.04, z, u1, 0, z + high, "wood", WHITE, 0, "kb")
    box(r, at, u0, -.075, z, u1, -.04, z + .2, "wood", WHITE, .01, "kb")
    r.at = at
    prof = [(0, -.04), (0, -.07), (.03, -.1), (.055, -.1), (.075, -.07), (.09, -.04)]
    for (h0, d0), (h1, d1) in zip(prof, prof[1:]):
        r.poly([(u0, d0, z + high - .02 + h0), (u1, d0, z + high - .02 + h0), (u1, d1, z + high - .02 + h1), (u0, d1, z + high - .02 + h1)], "wood")
    box(r, at, u0, -.083, z + high - .055, u1, -.04, z + high - .035, "gold", WHITE, 0, "k")
    w = (u1 - u0) / n
    for i in range(n):
        a, b = u0 + w * i + .1, u0 + w * (i + 1) - .1
        frame3(r, lambda u, d, h: at(u, d - .044, h), a, z + .32, b, z + high - .16, .035, "gold")
        r.at = lambda u, d, h: at(u, d - .04, h)
        r.panel(a + .08, z + .4, b - .08, z + high - .24, "wood", .06, .03)
        r.quad(a + .14, z + .46, b - .14, z + high - .3, -.012, "wood")


def fluted(r, x, y, z0, z1, q, flutes=16, mat="marble", cap="gold"):
    """A round column with hollows, a gold foot and a leafy gold capital."""
    at = front(x, y)
    n = flutes * (3 if building.LOD == 0 else 1)
    lo, hi = z0 + q * 1.0, z1 - q * 1.7
    def side(s, t):
        a = tau * s
        k = (s * flutes) % 1
        dip = q * .085 * math.sin(math.pi * k) if building.LOD == 0 else 0
        rad = q * (1 - .1 * t) - dip
        return rad * math.cos(a), rad * math.sin(a), lo + (hi - lo) * t
    sheet(r, at, side, n, 1, mat, close=True)
    foot = [(1.42, 0), (1.42, .28), (1.36, .33), (1.34, .5), (1.2, .56), (1.12, .72), (1.2, .8), (1.16, .92), (1.0, 1.0), (.98, 1.04)]
    turned(r, at, [(q * a, z0 + q * b) for a, b in foot], cap if mat != "gold" else "gold", 0, 0, 0, fewer(20, 8))
    head = [(.9, 0), (.99, .06), (.99, .12), (.9, .16), (.88, .3), (.94, .8), (1.12, 1.2), (1.38, 1.42)]
    turned(r, at, [(q * a, hi + q * b) for a, b in head], cap, 0, 0, 0, fewer(20, 8))
    box(r, at, -q * 1.34, -q * 1.34, hi + q * 1.42, q * 1.34, q * 1.34, z1, cap, WHITE, .01, "")
    if building.LOD == 0:
        for row, (rad, low, tall, m) in enumerate(((.93, .2, .62, 8), (1.0, .52, .66, 8))):       # leaves of the capital
            for i in range(m):
                a = tau * (i + .5 * row) / m
                f = lambda u, d, h, a=a: at(math.cos(a) * -d - math.sin(a) * u, math.sin(a) * -d + math.cos(a) * u, h)
                rows = [(-(rad + e) * q, hi + (low + tall * k) * q, w * q) for k, e, w in ((0, .0, .2), (.5, .04, .3), (1., .3, .14), (.92, .42, 0))]
                r.at, r.tint = f, WHITE
                for (d0, h0, w0), (d1, h1, w1) in zip(rows, rows[1:]):
                    r.poly([(-w0, d0 + .0, h0), (0, d0 - .05 * q, h0), (0, d1 - .05 * q, h1), *([(-w1, d1, h1)] if w1 else [])], cap)
                    r.poly([(0, d0 - .05 * q, h0), (w0, d0, h0), *([(w1, d1, h1)] if w1 else []), (0, d1 - .05 * q, h1)], cap)


def niche(r, at, u, half, z0, z1, d):
    """An arched hollow with a shell at the top, light round its edge, and a gold frame."""
    n = 14
    spring, rad = z1 - half * .0 - .0, half
    base = z0
    spring = z1 - .1
    arc = [(u - rad * math.cos(math.pi * i / n), spring + rad * math.sin(math.pi * i / n) * .62) for i in range(n + 1)]
    path = [(u - rad, base), *arc, (u + rad, base)]
    r.at, r.tint = at, (.03, .2, .165)
    r.poly([(a, -.012, b) for a, b in path], "plaster")
    r.tint = WHITE
    border3(r, at, path, .16, small=True)
    for i in range(9):                                     # rays of the shell
        a = math.pi * (i + .5) / 9
        leaf3(r, lambda p, q, h: at(p, q - .014, h), (u + .16 * math.cos(a), spring + .1 * math.sin(a)), (u + rad * .84 * math.cos(a), spring + rad * .52 * math.sin(a)), .085, .5)
    ball(r, at, u, -.05, spring, .11)
    box(r, at, u - rad - .14, -.1, base - .1, u + rad + .14, 0, base, "wood", WHITE, .012, "k"), box(r, at, u - rad - .16, -.12, base - .025, u + rad + .16, 0, base, "gold", WHITE, .004, "k")


def border3(r, at, path, wide, small=False):
    """A rich gold frame along a line of (u, z) points, walked clockwise as seen from the front, with the opening on the right hand."""
    P = np.array(path, float)
    n = len(P)
    off = []
    for i in range(n):
        t0, t1 = P[i] - P[max(0, i - 1)], P[min(n - 1, i + 1)] - P[i]
        t0 = t0 / (np.linalg.norm(t0) or 1) if i else t1 / np.linalg.norm(t1)
        t1 = t1 / (np.linalg.norm(t1) or 1) if i < n - 1 else t0
        a, b = np.array([-t0[1], t0[0]]), np.array([-t1[1], t1[0]])
        m = a + b
        off.append(m / max(.4, m @ a))
    prof = [(0, .1), (0, -.3), (.1, -.42), (.2, -.3), (.26, -.14), (.55, -.1), (.66, -.2), (.74, -.42), (.86, -.42), (.94, -.26), (1, -.2), (1, 0)] if not small else [(0, .05), (0, -.35), (.3, -.5), (.55, -.3), (.8, -.35), (1, 0)]
    mats = (["gold"] * 3 + ["wood"] * 2 + ["gold"] * 6) if not small else ["gold"] * 5
    run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    r.at, r.tint = at, WHITE
    for (o0, d0), (o1, d1), mat in zip(prof, prof[1:], mats):
        t = building.TILE.get(mat, 1)
        for i in range(n - 1):
            a, b = P[i] + off[i] * o0 * wide, P[i + 1] + off[i + 1] * o0 * wide
            c, e = P[i + 1] + off[i + 1] * o1 * wide, P[i] + off[i] * o1 * wide
            r.poly([(a[0], d0 * wide, a[1]), (e[0], d1 * wide, e[1]), (c[0], d1 * wide, c[1]), (b[0], d0 * wide, b[1])][::-1], mat)
    if small:
        return
    step = .34                                             # carved leaves in the walnut hollow
    m = int(run[-1] / step)
    for k in range(m):
        s = (k + .5) * run[-1] / m
        i = min(n - 2, int(np.searchsorted(run, s) - 1))
        q = P[i] + (P[i + 1] - P[i]) * (s - run[i]) / (run[i + 1] - run[i])
        t = (P[i + 1] - P[i]) / np.linalg.norm(P[i + 1] - P[i])
        o = off[i] / np.linalg.norm(off[i])
        way = 1 if s < run[-1] / 2 else -1
        c = q + o * wide * .4
        f = lambda u, d, h: at(u, d - .12 * wide, h)
        for side in (-1, 1):
            leaf3(r, f, c - t * way * .1, c + t * way * .16 + o * side * .085, .045, .6)
        ball(r, f, c[0] - t[0] * way * .13, -.02, c[1] - t[1] * way * .13, .026, sides=6)


def damask(r, at, u0, z0, u1, z1, d):
    """Gold leaves in a quiet pattern on a painted wall."""
    if building.LOD:
        return
    w, h = .62, .86
    nx, nz = max(1, round((u1 - u0) / w)), max(1, round((z1 - z0) / h))
    f = lambda u, dd, z: at(u, dd * .35 - d, z)
    for i in range(nx):
        for k in range(nz):
            u, z = u0 + (u1 - u0) * (i + .5) / nx, z0 + (z1 - z0) * (k + .5) / nz
            for s in (-1, 1):
                leaf3(r, f, (u, z - .3), (u + s * .2, z - .02), .045, .3)
                leaf3(r, f, (u, z - .08), (u + s * .13, z + .17), .035, .3)
            leaf3(r, f, (u, z - .02), (u, z + .34), .05, .3)


def sconce2(r, at, u, z, d):
    """Wall lamp with two arms and glass flames."""
    f = lambda a, b, h: at(u + a, d + b, z + h)
    turned(r, f, [(.0, -.2), (.05, -.17), (.075, -.05), (.05, .1), (.07, .16), (0, .27)], "gold", 0, .05, 0, 8)
    for s in (-1, 1):
        pipe(r, f, curve([(0, 0, -.06), (s * .1, -.09, -.15), (s * .2, -.13, -.08), (s * .22, -.13, .02)], 3), .012, sides=5, caps=False)
        turned(r, f, [(.012, 0), (.055, .025), (.06, .04), (.028, .045), (.026, .13), (0, .13)], "gold", s * .22, -.13, .02, 10)
        turned(r, f, [(.0, .13), (.03, .17), (.034, .21), (.018, .28), (0, .33)], "glow", s * .22, -.13, .02, 8, (1, .78, .45))
    from town_kit import lamp
    lamp(*at(u, d - .32, z + .3), 20, .1)


def chandelier3(r, x, y, top, drop, s):
    """Gold stem, two rings of curved arms with candles, and strings of crystal."""
    at = front(x, y)
    z = top - drop
    turned(r, at, [(0, -.16), (.1, -.14), (.22, -.04), (.26, 0)], "gold", 0, 0, top, 18)
    pipe(r, at, [(0, 0, top - .1), (0, 0, z + .5 * s)], .016, sides=6)
    turned(r, at, [(0, -.42), (.03, -.4), (.05, -.33), (.03, -.27), (.12, -.2), (.16, -.1), (.1, .0), (.05, .06), (.07, .2), (.12, .28), (.05, .38), (.03, .5), (.06, .56), (0, .62)], "gold", 0, 0, z, 16) if s <= 1 else \
        turned(r, at, [(0, -.5), (.04, -.47), (.07, -.38), (.04, -.31), (.18, -.22), (.24, -.1), (.15, .02), (.06, .1), (.09, .3), (.18, .4), (.07, .55), (.04, .7), (.09, .8), (0, .88)], "gold", 0, 0, z, 20)
    from math import cos, sin
    for ring, (n, rad, up) in enumerate(((8 if s <= 1 else 12, .82 * s, 0), (6 if s <= 1 else 8, .48 * s, .42 * s))):
        tips = []
        for i in range(n):
            a = tau * (i + .5 * ring) / n
            c, q = cos(a), sin(a)
            g = lambda u, d, h, c=c, q=q: at(c * u - q * d, q * u + c * d, z + up + h)
            pipe(r, g, curve([(.08 * s, 0, -.02), (.3 * rad / .82, 0, -.2 * s), (.72 * rad, 0, -.16 * s), (rad, 0, .06)], 3), .017 * s, sides=5, caps=False)
            turned(r, g, [(0, .04), (.05, .05), (.085 * s, .085), (.03, .09), (.024, .2), (0, .2)], "gold", rad, 0, 0, 7)
            turned(r, g, [(0, .2), (.022, .235), (.026, .265), (0, .36)], "glow", rad, 0, 0, 5, (1, .8, .5))
            crystal(r, g, rad, 0, -.03, .05 * s), crystal(r, g, rad * .72, 0, -.16 * s - .04, .06 * s)
            tips.append((rad * c, rad * q))
        for (a, b), (c, d) in zip(tips, tips[1:] + tips[:1]):       # beads hanging from arm to arm
            m = 6
            for i in range(1, m):
                t = i / m
                turned(r, at, [(0, -.03 * s ** .5), (.018 * s ** .5, 0), (0, .03 * s ** .5)], "crystal", a + (c - a) * t, b + (d - b) * t, z + up + .05 - .6 * s * t * (1 - t), 4)
    crystal(r, at, 0, 0, z - (.44 if s <= 1 else .54), .11 * s)


def crystal(r, at, u, d, z, q):
    """A cut drop, hanging from z."""
    turned(r, at, [(0, -q * 2.3), (q * .42, -q * 1.4), (q * .3, -q * .7), (0, 0)], "crystal", u, d, z, 6)


def coffers(r, x0, y0, x1, y1, z, nx, ny):
    """Deep square hollows in the ceiling with gold lines, a rosette and hidden light."""
    w, h, b = (x1 - x0) / nx, (y1 - y0) / ny, .34
    r.on_ceiling(z)
    r.tint = (.95, .89, .78)
    r.wall(x0, -y1, x1, -y0, [(x0 + w * i + b, -y1 + h * k + b, x0 + w * (i + 1) - b, -y1 + h * (k + 1) - b, 0) for i in range(nx) for k in range(ny)], "plaster")
    for i in range(nx):
        for k in range(ny):
            a, c, e, f = x0 + w * i + b, -y1 + h * k + b, x0 + w * (i + 1) - b, -y1 + h * (k + 1) - b
            r.on_ceiling(z)
            at = r.at
            r.tint = WHITE
            steps = [(-.06, 0, "gold"), (-.05, -.03, "gold"), (0, -.03, "gold"), (.02, 0, "gold"), (.06, .12, "wood"), (.14, .13, "wood"), (.16, .22, "wood"), (.2, .22, "gold"), (.22, .25, "gold"), (.27, .32, "light"), (.3, .32, "light")]
            rings = [[(a + q, d, c + q), (e - q, d, c + q), (e - q, d, f - q), (a + q, d, f - q)] for q, d, _ in steps]
            for (p, s, st) in zip(rings, rings[1:], steps):
                for j in range(4):
                    m = (j + 1) % 4
                    r.poly([p[j], p[m], s[m], s[j]], st[2])
            r.tint = (.05, .16, .13)
            r.poly(rings[-1], "plaster")
            r.tint = WHITE
            rosette(r, lambda u, d, v: at(u, d + .32, v), (a + e) / 2, (c + f) / 2, .5)
    r.at = front()


def cornice3(r, path, z, big=1.):
    """Deep cornice with teeth, a gold bead and hidden light. The room is on the right hand when walking along path."""
    prof = [(0, 0), (.05, .02), (.07, .1), (.05, .14), (.14, .2), (.24, .26), (.26, .34), (.24, .36), (.34, .42), (.36, .5), (.36, .62)]
    r.at = front()
    q = [(a * big, z + b * big) for a, b in prof]
    r.tint = (.95, .89, .78)
    for i, mat in ((slice(0, 3), "gold"), (slice(2, 7), "plaster"), (slice(6, 8), "gold"), (slice(7, 10), "plaster"), (slice(9, 11), "gold")):
        r.tint = WHITE if mat == "gold" else (.95, .89, .78)
        r.mould(q[i], path, mat)
    r.tint = WHITE
    if building.LOD:
        return
    for a, b in zip(path, path[1:]):                       # teeth
        a, b = np.array(a, float), np.array(b, float)
        long = np.linalg.norm(b - a)
        t = (b - a) / long
        o = np.array([t[1], -t[0]])
        n = int(long / .3)
        for i in range(n):
            c = a + t * (i + .5) * long / n
            f = lambda u, d, h: (c[0] + t[0] * u - o[0] * d, c[1] + t[1] * u - o[1] * d, h)
            box(r, f, -.075, -.27 * big, z + .15 * big, .075, -.05, z + .27 * big, "plaster", (.95, .89, .78), 0, "kt")


def swag(r, at, u, z, wide, drop, d=0.):
    """A hanging garland of leaves between two bows."""
    n = 7
    p = [(u + wide * (i / n - .5), z - drop * 4 * (i / n) * (1 - i / n)) for i in range(n + 1)]
    f = lambda a, b, h: at(a, b + d, h)
    for (a, b), (c, e) in zip(p, p[1:]):
        k = 1 - abs((a + c) / 2 - u) / wide * 1.1
        w = np.array([c - a, e - b])
        t = np.array([-w[1], w[0]]) / np.linalg.norm(w)
        for s in (-1, 1):
            leaf3(r, f, ((a + c) / 2, (b + e) / 2), (c + t[0] * s * .055 * k + w[0] * .3, e + t[1] * s * .055 * k + w[1] * .3), .035 * (.5 + k), .7)
    for a, b in (p[0], p[-1]):
        rosette(r, f, a, b, .075, petals=6)


def laurel(r, at, u, z, side, size):
    """A branch of leaves that climbs away from the middle."""
    pts = [(u + side * size * t, z + size * (.16 * math.sin(t * 2.6) - .22 * t * t)) for t in np.linspace(0, 1, 11)]
    for i, ((a, b), (c, e)) in enumerate(zip(pts, pts[1:])):
        w = np.array([c - a, e - b])
        t = np.array([-w[1], w[0]]) / np.linalg.norm(w)
        for s in (-1, 1):
            leaf3(r, at, (a, b), (c + t[0] * s * .13 * size * .7 + w[0], e + t[1] * s * .13 * size * .7 + w[1]), .05 * size * .7, .7)
    ball(r, at, pts[-1][0], -.02, pts[-1][1], .035)


def baluster_rail(r, p, q, gap):
    p, q = np.array(p, float), np.array(q, float)
    long = np.linalg.norm(q - p)
    t = (q - p) / long
    at = lambda u, d, z: tuple(p + t * u + np.array([0, d, z]))
    box(r, at, 0, -.07, .0, long, .07, .06, "wood", WHITE, 0, "b"), box(r, at, 0, -.08, .82, long, .08, .92, "wood", WHITE, .02, "")
    n = round(long / gap)
    for i in range(n):
        turned(r, at, [(.03, .06), (.045, .1), (.025, .16), (.052, .32), (.02, .58), (.03, .66), (.04, .82)], "gold", long * (i + .5) / n, 0, 0, 5)


def shell3(r, at, u, d, z, s):
    """Little gold shade behind a footlight, open to the stage (+d)."""
    f = lambda a, b, h: at(u + a, d + b, z + h)
    sheet(r, f, lambda p, q: (s * math.cos(math.pi * p) * (.5 + .5 * q), -s * math.sin(math.pi * p) * (.5 + .5 * q) * .8, s * 1.4 * q), 8, 2, "gold")
    sheet(r, f, lambda p, q: (.94 * s * math.cos(math.pi * p) * (.5 + .5 * q), -.94 * s * math.sin(math.pi * p) * (.5 + .5 * q) * .8, s * 1.4 * q), 8, 2, "light", flip=True)


def drape(r, at, u0, u1, z0, z1, deep, folds, tint, spread=.0):
    """Heavy velvet in round folds that get deeper towards the floor. Seen from the front and from behind."""
    n, m = folds * (6 if building.LOD == 0 else 3), 3
    def fn(s, t):
        k = 1.18 - .5 * t
        w = math.sin(s * folds * tau) + .28 * math.sin(s * folds * tau * 2 + 1.3) + .2 * math.sin(s * folds * 2.1 + 3)
        return u0 + (u1 - u0) * s + .1 * deep * math.cos(s * folds * tau), -deep * k * w * .6, z0 + (z1 - z0) * t
    sheet(r, at, fn, n, m, "cloth", tint)
    if building.LOD == 0:                                  # gold hem
        sheet(r, lambda u, d, z: at(u, d - .006, z), lambda s, t: (*fn(s, 0)[:2], z0 + .1 + .16 * t), n, 1, "cloth", GOLDCLOTH)


def valance(r, at, u0, u1, z, high, n):
    """Swags of velvet along the top of the stage, with gold fringe and tassels."""
    w = (u1 - u0) / n
    for i in range(n):
        a = u0 + w * i
        def fn(s, t, a=a):
            sag = 4 * s * (1 - s)
            fold = .05 * math.sin(t * 5 * math.pi) * (.3 + sag)
            return a + w * s, -.1 - .16 * sag * math.sin(math.pi * min(1, t + .15)) - fold, z - high * t * (.5 + .5 * sag)
        sheet(r, at, fn, 10, 9, "cloth", CRIMSON, flip=True)
        sheet(r, lambda u, d, h: at(u, d - .012, h), lambda s, t, fn=fn: (*fn(s, 1)[:2], fn(s, 1)[2] - .13 * t + .03), 14, 1, "cloth", GOLDCLOTH, flip=True)
        pipe(r, at, [tuple(np.add(fn(s, 1), (0, -.02, .03))) for s in np.linspace(0, 1, 13)], .018, "gold", sides=5)
    for i in range(n + 1):                                 # tails and tassels
        a = u0 + w * i
        f = lambda u, d, h, a=a: at(a + u, d - .16, h)
        turned(r, f, [(.0, -high * .98), (.12, -high * .95), (.1, -high * .5), (.05, 0)], "cloth", 0, 0, z, 10, CRIMSON)
        turned(r, f, [(0, -.3), (.055, -.3), (.05, -.12), (.03, -.08), (.05, -.04), (.02, 0)], "gold", 0, 0, z - high * .95, 8)


def tufted(r, at, u0, u1, z0, z1, d, puff, nu, nz, tint, shape=None, curve_=None, mat="cloth", fine=6):
    """Velvet pulled in at buttons, on a back that may be round. shape(s, t) may move a point (u, z)."""
    k = fine if building.LOD == 0 else 2
    def fn(s, t):
        a, b = s * nu, t * nz
        x, y = (a + b), (a - b)
        h = abs(math.sin(math.pi * x / 2) * math.sin(math.pi * y / 2)) ** .5
        edge = min(1, 9 * min(s, 1 - s)) * min(1, 9 * min(t, 1 - t))
        u, z = u0 + (u1 - u0) * s, z0 + (z1 - z0) * t
        if shape:
            u, z = shape(s, t)
        return u, d - (.25 + .75 * h) * puff * edge ** .5 - (curve_(s, t) if curve_ else 0), z
    sheet(r, at, fn, nu * k, nz * k, mat, tint)
    if building.LOD:
        return
    for i in range(nu + 1):
        for j in range(nz + 1):
            if (i + j) % 2 == 0 and 0 < i < nu and 0 < j < nz:
                u, dd, z = fn(i / nu, j / nz)
                turned(r, at, [(0, -.012), (.011, -.006), (.012, .004)][::1], "gold", u, dd, z, 6, WHITE, "d")


def gilt_chair(r, at, tint):
    """Light gold chair of the hall: a round back with velvet, turned legs, a full seat."""
    for s in (-1, 1):
        pipe(r, at, [(s * .19, -.19, .43), (s * .195, -.2, .3), (s * .2, -.205, .06), (s * .2, -.205, 0)], [.022, .025, .014, .02], sides=5, caps=False)
        pipe(r, at, curve([(s * .18, .235, 0), (s * .175, .19, .25), (s * .175, .19, .45), (s * .19, .215, .7), (s * .165, .25, .9)], 1), .016, sides=5, caps=False)
    r.at, r.tint = at, WHITE
    box(r, at, -.215, -.215, .395, .215, .205, .44, "gold", WHITE, .012, "")
    r.at, r.tint = at, tint
    r.puff(-.2, -.205, .435, .2, .19, .505, "cloth", .03, .02, False)
    r.tint = WHITE
    # oval back
    n = 12
    oval = lambda a, k=1.: (k * .2 * math.cos(a), .213 + .045 * (k * math.sin(a)), .74 + k * .2 * math.sin(a))
    pipe(r, at, [oval(tau * i / n) for i in range(n + 1)], .019, sides=5, caps=False)
    for side in (-1, 1):
        c = (0, .213 + side * .022, .74)
        for i in range(n):
            a, b = oval(tau * i / n, .92), oval(tau * (i + 1) / n, .92)
            a2, b2 = oval(tau * i / n, .55), oval(tau * (i + 1) / n, .55)
            push = lambda p, k: (p[0], p[1] + side * k, p[2])
            f = [push(a, .006), push(b, .006), push(b2, .024), push(a2, .024)]
            flat(r, at, f if side < 0 else f[::-1], "cloth", tint)
            g = [push(a2, .024), push(b2, .024), (0, .213 + side * .03, .74)]
            flat(r, at, g if side < 0 else g[::-1], "cloth", tint)
    leaf3(r, lambda u, d, z: at(u, d + .235, z), (0, .92), (0, 1.0), .05, .4), leaf3(r, lambda u, d, z: at(-u, .28 - d, z), (0, .92), (0, 1.0), .05, .4)


def cabriole(r, at, x, y, sx, sy, high, s=1.):
    """Curved leg that ends in a lion's paw."""
    g = lambda u, d, z: at(x + sx * u, y + sy * d, z)
    pipe(r, g, curve([(0, 0, high), (.045 * s, .045 * s, high * .72), (.0, .0, high * .34), (.02 * s, .02 * s, .06)], 3), [.05 * s, .054 * s, .053 * s, .045 * s, .038 * s, .031 * s, .026 * s, .024 * s, .026 * s, .03 * s], sides=8, caps=False)
    ball(r, g, .03 * s, .03 * s, .035 * s, .048 * s, "gold", WHITE, 10, .8)
    for k in (-.022, 0, .022):
        ball(r, g, (.055 + (0 if k else .01)) * s + k * s * -.7 * sx * 0, (.055 + (0 if k else .01)) * s + k * s, .02 * s, .02 * s, "gold", WHITE, 7)


def wing_chair(r, at, tint):
    """Deep velvet chair with a tufted back, wings, rolled arms and gold paws: for the rivals."""
    for sx in (-1, 1):
        cabriole(r, at, sx * .3, -.13, sx, -1, .3, .8)
        pipe(r, at, [(sx * .28, .33, .3), (sx * .29, .38, 0)], [.03, .02], sides=7)
    r.at, r.tint = at, WHITE
    box(r, at, -.37, -.19, .26, .37, .36, .315, "gold", WHITE, .018, "")
    r.tint = tint
    r.puff(-.36, -.195, .3, .36, .33, .37, "cloth", .03, .0, False), r.puff(-.275, -.215, .35, .275, .24, .475, "cloth", .055, .035)
    lean = lambda u, d, z: at(u, d + (z - .4) * .2, z)
    half = lambda t: .3 + .07 * t
    shape = lambda s, t: ((s - .5) * 2 * half(t), .42 + .8 * t + .09 * math.sin(math.pi * s) * t)
    tufted(r, lean, 0, 0, 0, 0, .27, .075, 6, 8, tint, shape, fine=4)
    sheet(r, lean, lambda s, t: (shape(s, t)[0] * 1.02, .4 + .03 * math.sin(math.pi * s), shape(s, t)[1]), 8, 4, "cloth", tint, flip=True)
    rim = [shape(0, t) for t in np.linspace(0, 1, 6)] + [shape(s, 1) for s in np.linspace(0, 1, 13)][1:] + [shape(1, t) for t in np.linspace(1, 0, 6)][1:]
    sheet(r, lean, lambda s, t: (lambda q: (q[0] * (1 + .02 * t), .25 + .15 * t, q[1] + .025 * math.sin(math.pi * t) * (1 if q[1] > 1 else 0)))(rim[round(s * (len(rim) - 1))]), len(rim) - 1, 3, "cloth", tint, flip=False)
    pipe(r, lean, [(a * 1.01, .245, b + .006) for a, b in rim], .012, sides=6)
    for sx in (-1, 1):
        g = lambda u, d, z, sx=sx: at(sx * u, d, z)
        # rolled arm
        n = 12
        def arm(s, t, sx=sx):
            a = tau * s
            q = .068 * (1 + .1 * math.sin(math.pi * t))
            return sx * (.37 + q * math.cos(a)), -.25 + .5 * t, .6 + q * math.sin(a) + .02 * t
        sheet(r, at, arm, n, 5, "cloth", tint, close=True, flip=True)
        r.at, r.tint = at, tint
        a, b = sorted((sx * .31, sx * .41))
        r.puff(a, -.2, .33, b, .3, .62, "cloth", .03, .0, False)
        turned(r, at, [(.07, 0), (.062, -.012), (.05, -.012), (.045, -.02), (.02, -.02), (0, -.03)][::-1], "gold", sx * .37, -.25, .6, 14, WHITE, "d")
        # wing
        w = [(.315, .28, .62), (.345, .1, .68), (.355, .02, .85), (.36, .05, 1.05), (.365, .28, 1.2)]
        for side in (1, -1):
            f = [(sx * (x + .022 * side), y, z) for x, y, z in w] + [(sx * (.36 + .022 * side), .46, 1.2), (sx * (.31 + .022 * side), .34, .62)]
            flat(r, at, f if side * sx < 0 else f[::-1], "cloth", tint)
        pipe(r, at, [(sx * x, y, z) for x, y, z in curve(w, 3)], .024, "cloth", tint, 7)
    r.at, r.tint = at, WHITE


def side_table3(r, at):
    turned(r, at, [(.0, .0), (.17, .0), (.17, .02), (.05, .05), (.028, .1), (.045, .2), (.022, .32), (.03, .46), (.1, .52), (.22, .53), (.235, .545), (.225, .56), (0, .56)], "gold", 0, 0, 0, 18)
    turned(r, at, [(.21, .561), (0, .561)][::1], "marble", 0, 0, 0, 18)
    turned(r, at, [(.0, .565), (.035, .566), (.005, .572), (.005, .63), (.03, .66), (.038, .7), (.03, .75)], "crystal", .07, .05, 0, 10)


def lion_chair(r, at, IV=(.93, .88, .78)):
    """Sheru's chair: carved gold, white velvet, a lion on the crown of the back and lion heads on the arms."""
    from mansion_room import SMALL
    for sx in (-1, 1):
        cabriole(r, at, sx * .4, -.17, sx, -1, .32, 1.15)
        cabriole(r, at, sx * .38, .38, sx, 1, .32, 1.)
    # The seat ends behind his knees (.47 deep), or his shins go through it. In the clips: feet at -.38, calves at -.28
    box(r, at, -.47, -.235, .28, .47, .46, .37, "gold", WHITE, .025, "")
    for i in range(7):                                     # carved front rail
        u = -.36 + .12 * i
        leaf3(r, lambda a, d, z: at(a, d - .235, z), (u, .285), (u, .365), .045, .5)
    r.at, r.tint = at, IV
    r.puff(-.37, -.265, .35, .37, .3, .5, "cloth", .06, .04)
    r.tint = WHITE
    lean = lambda u, d, z: at(u, d + (z - .45) * .17, z)
    half = lambda t: .36 + .05 * math.sin(math.pi * t * .9)
    crown = lambda s: .2 * math.sin(math.pi * s) ** 1.4
    shape = lambda s, t: ((s - .5) * 2 * half(t), .47 + (.95 + crown(s)) * t)
    tufted(r, lean, 0, 0, 0, 0, .3, .085, 6, 8, IV, shape, fine=6)
    sheet(r, lean, lambda s, t: (shape(s, t)[0] * 1.04, .41, shape(s, t)[1]), 10, 5, "wood", flip=True)
    rim = [shape(0, t) for t in np.linspace(0, 1, 9)] + [shape(s, 1) for s in np.linspace(0, 1, 21)][1:] + [shape(1, t) for t in np.linspace(1, 0, 9)][1:]
    line = [(a * 1.07, .33, b + (.03 if b > 1.2 else 0)) for a, b in rim]
    pipe(r, lean, line, [.042 + .012 * math.sin(k * 1.9) ** 2 for k in range(len(line))], sides=10)
    pipe(r, lean, [(a * .98, .285, b - .005) for a, b in rim], .012, sides=6)
    for k in range(2, len(line) - 2):                      # leaves around the frame
        (a, _, b), (c, _, e) = line[k], line[k + 1]
        m = np.array([a, b])
        o = m - np.array([0, .95])
        o /= np.linalg.norm(o)
        t = np.array([c - a, e - b])
        w = 1 if k < len(line) / 2 else -1
        for f in (lambda u, d, z: lean(u, d + .3, z),):
            leaf3(r, f, m, m + o * .085 + t * w * .4, .032, .9)
    v, f = SMALL                                           # gold lion heads: big on top, small on the arms
    def lion(x, y, z, s, turn=0.):
        c, q = math.cos(turn), math.sin(turn)
        g = lambda u, d, h: lean(x + s * (c * u - q * d), y + s * (q * u + c * d), z + s * h) if s > .2 else at(x + s * (c * u - q * d), y + s * (q * u + c * d), z + s * h)
        r.at, r.tint = g, WHITE
        for tri in f:
            r.poly([tuple(v[i]) for i in tri], "gold")
    lion(0, .3, 1.78, .3)
    for sx in (-1, 1):
        arm = curve([(sx * .44, .33, .86), (sx * .47, .05, .8), (sx * .47, -.2, .76), (sx * .47, -.36, .745)], 4)
        pipe(r, at, arm, [.04] * len(arm), sides=10)
        r.at, r.tint = at, IV
        a, b = sorted((sx * .425, sx * .51))
        r.puff(a, -.24, .785, b, .2, .85, "cloth", .028, .012, False)
        r.tint = WHITE
        lion(sx * .47, -.39, .76, .125)
        pipe(r, at, curve([(sx * .47, -.33, .73), (sx * .445, -.36, .6), (sx * .455, -.24, .48), (sx * .44, -.18, .35)], 4), [.035] * 13, sides=8)
        for y in (-.18, .02, .2):                          # little turned posts under the arm
            turned(r, at, [(.02, 0), (.032, .06), (.018, .14), (.036, .24), (.018, .32), (.026, .4)], "gold", sx * .455, y, .37, 9)
    laurel(r, lambda u, d, z: lean(u, d + .29, z), .16, 1.58, 1, .3), laurel(r, lambda u, d, z: lean(u, d + .29, z), -.16, 1.58, -1, .3)


def plinth(r, at, half):
    """Marble stand with gold corners for a precious thing. Its top is at .62."""
    q = half
    box(r, at, -q, -q, 0, q, q, .09, "marble", WHITE, .015, "b"), box(r, at, -q + .05, -q + .05, .09, q - .05, q - .05, .56, "marble", WHITE, 0, "tb")
    box(r, at, -q - .012, -q - .012, .56, q + .012, q + .012, .585, "gold", WHITE, .004, ""), box(r, at, -q, -q, .585, q, q, .62, "marble", WHITE, .01, "b")
    box(r, at, -q + .035, -q + .035, .09, q - .035, q - .035, .115, "gold", WHITE, .004, "")
    frame3(r, lambda u, d, z: at(u, d - q + .05, z), -q + .12, .17, q - .12, .5, .03, "gold")


def rope_line(r, points):
    """Gold posts with a sagging velvet rope."""
    if building.LOD == 0:
        for p in points:
            turned(r, front(p[0], p[1]), [(0, 0), (.16, 0), (.16, .02), (.13, .04), (.03, .06), (.022, .1), (.022, .9), (.04, .92), (.04, .96), (.02, .98), (.045, 1.03), (.03, 1.08), (0, 1.09)], "gold", 0, 0, p[2], 14)
    for a, b in zip(points, points[1:]):
        a, b = np.array(a, float), np.array(b, float)
        n = 10 if building.LOD == 0 else 3
        pipe(r, front(), [tuple(a + (b - a) * i / n + np.array([0, 0, .93 - .26 * 4 * (i / n) * (1 - i / n)])) for i in range(n + 1)], .024, "cloth", CRIMSON, 7)
