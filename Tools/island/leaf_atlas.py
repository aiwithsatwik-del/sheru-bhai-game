"""Paints Resources/City/island_leaves.png: 4 x 4 cards of 256 px for the plants of the island (IslandNature.cs).
Row 0: broad leaves, fine leaves, palm frond (two wide). Row 1: grass, reeds, dry twigs, paddy.
Row 2: far pictures of broad tree, tall tree, palm, bush. Row 3: bark, stone, palm bark, dense leaves.
Colours are near white-green on purpose: the mesh and the place tint them."""
from pathlib import Path
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

S = 256
K = 3                                   # painted larger, then made smaller
rng = np.random.default_rng(1225)
ROOT = Path(__file__).resolve().parents[2]


def canvas(w=S, h=S):
    im = Image.new('RGBA', (w * K, h * K), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def tone(base, spread=16):
    d = rng.normal(0, spread)
    return tuple(int(min(255, max(0, c + d * k))) for c, k in zip(base, (.8, 1, .5))) + (255,)


def leaf(pen, x, y, a, long, wide, col):
    c, s = math.cos(a), math.sin(a)
    edge = []
    for sign in (1, -1):
        for t in (np.linspace(0, 1, 6) if sign == 1 else np.linspace(1, 0, 6)):
            o = sign * wide * math.sin(math.pi * t ** .8)
            edge.append((x + c * long * t - s * o, y + s * long * t + c * o))
    pen.polygon(edge, fill=col)
    dark = tuple(int(v * .74) for v in col[:3]) + (255,)
    pen.line((x, y, x + c * long * .9, y + s * long * .9), fill=dark, width=max(1, K - 1))


def cluster(n, long, wide, base):
    im, pen = canvas()
    m = S * K / 2
    for i in range(n):                  # dark ones behind, light ones in front
        r = m * .72 * math.sqrt(rng.random()) * (1 - .25 * i / n)
        a = rng.random() * 2 * math.pi
        light = .62 + .5 * i / n
        x, y = m + r * math.cos(a), m + r * math.sin(a)
        leaf(pen, x, y, a + rng.normal(0, .7), long * K, wide * K, tone([c * light for c in base]))
    return im


def frond():
    im, pen = canvas(2 * S)
    h = S * K / 2
    w = 2 * S * K
    for i in range(74):
        t = i / 73
        x = w * (.05 + .88 * t)
        size = h * .93 * math.sin(math.pi * (.13 + .8 * t)) ** .7
        for side in (1, -1):
            a = side * (1.15 - .62 * t) + rng.normal(0, .05)
            leaf(pen, x, h, a, size, 5.2 * K, tone([v * (.78 + .3 * rng.random()) for v in (150, 184, 88)]))
    pen.line((0, h, w * .97, h), fill=(196, 186, 116, 255), width=4 * K)
    return im


def blades(n, tall, wide, base, lean, heads=None):
    im, pen = canvas()
    w = S * K
    for i in range(n):
        x = w * (.2 + .6 * rng.random())
        a = rng.normal(0, lean)
        high = w * tall * (.6 + .4 * rng.random())
        light = .6 + .5 * i / n
        col = tone([c * light for c in base])
        pts = [(x + a * high * t * t, w - high * t) for t in np.linspace(0, 1, 7)]
        l = [(p[0] - wide * K * (1 - t), p[1]) for p, t in zip(pts, np.linspace(0, 1, 7))]
        r = [(p[0] + wide * K * (1 - t), p[1]) for p, t in zip(pts, np.linspace(0, 1, 7))]
        pen.polygon(l + r[::-1], fill=col)
        if heads and rng.random() < .6:
            p = pts[-1]
            pen.ellipse((p[0] - 4 * K, p[1] - 4 * K, p[0] + 4 * K, p[1] + 22 * K), fill=tone(heads))
    return im


def twigs():
    im, pen = canvas()
    w = S * K

    def grow(x, y, a, long, thick, left):
        u, v = x + long * math.cos(a), y - long * math.sin(a)
        pen.line((x, y, u, v), fill=tone((146, 118, 84), 9), width=max(2, int(thick)))
        if left == 0:
            for _ in range(5):
                leaf(pen, u, v, rng.random() * 6.3, 17 * K, 4.5 * K, tone((178, 164, 98)))
            return
        for _ in range(3):
            grow(u, v, a + rng.normal(0, .5), long * .72, thick * .66, left - 1)
    for a in (.8, 1.25, 1.7, 2.2):
        grow(w / 2, w - 2, a, w * .27, 5 * K, 3)
    return im


def far_tree(blobs, trunk, base, tall):
    im, pen = canvas()
    w = S * K
    pen.polygon([(w * .47, w), (w * .53, w), (w * .515, w * trunk), (w * .485, w * trunk)], fill=(112, 88, 62, 255))
    for i in range(2300):
        bx, by, br = blobs[int(rng.integers(len(blobs)))]
        r = br * math.sqrt(rng.random())
        a = rng.random() * 6.283
        x, y = bx + r * math.cos(a), by + r * math.sin(a) * tall
        light = .42 + .5 * (1 - (y - .05) / .85) + .16 * i / 2300 + .1 * (.5 - x)
        leaf(pen, x * w, y * w, rng.random() * 6.3, 9 * K, 3.2 * K, tone([c * light for c in base], 10))
    return im


def far_palm():
    im, pen = canvas()
    w = S * K
    pts = [(w * (.5 + .05 * math.sin(t * 2.4)), w * (1 - .68 * t)) for t in np.linspace(0, 1, 12)]
    pen.line(pts, fill=(140, 116, 88, 255), width=8 * K, joint='curve')
    top = pts[-1]
    for a in np.linspace(-.5, 3.64, 15):
        last = top
        for t in np.linspace(.08, 1, 15):
            x = top[0] + math.cos(a) * t * w * .37
            y = top[1] - math.sin(a) * t * w * .25 + t * t * w * .2
            for side in (1, -1):
                leaf(pen, x, y, math.pi / 2 + side * .5, w * .085 * (1.15 - t), 3 * K, tone((120, 158, 66), 14))
            pen.line((*last, x, y), fill=(150, 160, 84, 255), width=3 * K)
            last = (x, y)
    return im


def solid(kind):
    n = S
    y, x = np.mgrid[0:n, 0:n] / n
    noise = np.zeros((n, n))
    for f, a in ((4, 1), (8, .6), (16, .4), (32, .25), (64, .15)):
        g = rng.normal(0, 1, (f, f))
        g = np.pad(g, ((0, 1), (0, 1)), mode='wrap')
        small = Image.fromarray(g.astype('f4')).resize((n + n // f, n + n // f), Image.BICUBIC)
        noise += a * np.array(small)[:n, :n]
    if kind == 'bark':
        v = 118 + 15 * noise + 22 * np.sin(x * 60 + noise * 2.2)
        rgb = np.dstack([v, v * .84, v * .66])
    elif kind == 'palm':
        v = 150 + 9 * noise + 26 * (np.mod(y * 9 + .02 * noise, 1) - .5)
        rgb = np.dstack([v, v * .88, v * .72])
    else:
        v = 168 + 19 * noise - 40 * (np.abs(noise) < .09)
        rgb = np.dstack([v, v * .97, v * .92])
    rgb = np.clip(rgb, 0, 255).astype('u1')
    return Image.fromarray(np.dstack([rgb, np.full((n, n), 255, 'u1')]), 'RGBA')


def main():
    atlas = Image.new('RGBA', (4 * S, 4 * S), (0, 0, 0, 0))

    def put(im, cx, cy):
        im = im.resize((im.width // (K if im.width > 2 * S or im.height > S else 1), S), Image.LANCZOS)
        px = np.array(im).astype('f4')
        # colour goes on under the empty part, or a dark line lies around every leaf
        a = px[..., 3:] / 255
        rgb = px[..., :3] * a
        for r in (3, 9, 30, 90):
            soft = np.dstack([np.array(Image.fromarray(np.clip(rgb[..., c], 0, 255).astype('u1')).filter(ImageFilter.GaussianBlur(r))) for c in range(3)]).astype('f4')
            mass = np.array(Image.fromarray((a[..., 0] * 255).astype('u1')).filter(ImageFilter.GaussianBlur(r))).astype('f4')[..., None] / 255
            fill = soft / np.maximum(mass, .02)
            take = (a < .5) & (mass > .03)
            if r == 3:
                out = np.where(a >= .5, px[..., :3], 0)
                done = a >= .5
            out = np.where(take & ~done, fill, out)
            done = done | take
        mean = rgb.sum((0, 1)) / max(1, a.sum())
        out = np.where(done, out, mean)
        a = a.copy()
        if a.min() < 1:                 # nothing touches the next card, except the foot of what stands on the ground
            a[:3] = 0
            a[:, :3] = 0
            a[:, -3:] = 0
        atlas.paste(Image.fromarray(np.dstack([np.clip(out, 0, 255), a * 255]).astype('u1'), 'RGBA'), (cx * S, cy * S))

    put(cluster(150, 40, 11, (118, 158, 66)), 0, 0)
    put(cluster(330, 24, 6, (106, 146, 70)), 1, 0)
    put(frond(), 2, 0)
    put(blades(60, .85, 4, (136, 164, 76), .32), 0, 1)
    put(blades(34, .97, 5, (140, 156, 84), .13, (128, 90, 54)), 1, 1)
    put(twigs(), 2, 1)
    put(blades(80, .8, 3.4, (150, 186, 70), .22), 3, 1)
    put(far_tree([(.5, .34, .27), (.3, .42, .19), (.71, .42, .19), (.42, .2, .16), (.62, .23, .15)], .4, (104, 142, 58), .86), 0, 2)
    put(far_tree([(.5, .2, .15), (.46, .38, .2), (.56, .52, .2), (.4, .56, .14)], .5, (92, 132, 62), 1.05), 1, 2)
    put(far_palm(), 2, 2)
    put(far_tree([(.5, .68, .28), (.27, .76, .19), (.74, .76, .19), (.4, .52, .15)], .8, (112, 146, 64), .82), 3, 2)
    for i, kind in enumerate(('bark', 'stone', 'palm')):
        put(solid(kind), i, 3)
    dense = cluster(420, 34, 9, (98, 134, 54)).resize((S, S), Image.LANCZOS)
    back = Image.new('RGBA', (S, S), (58, 82, 34, 255))
    back.alpha_composite(dense)
    put(back, 3, 3)
    atlas.save(ROOT / 'Game/Assets/Resources/City/island_leaves.png', optimize=True)
    print('PASS', (ROOT / 'Game/Assets/Resources/City/island_leaves.png').stat().st_size)


if __name__ == '__main__':
    main()
