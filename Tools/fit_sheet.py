"""Lays a whole painted UV sheet onto a character: moves every part to its exact place, repairs wrong parts, and makes the
shine and fine relief that belong to the paint.

Usage:  python Tools/fit_sheet.py NAME PAINTED.png            writes Art/Textures/NAME/NAME_basecolor.png, _normal.png, _orm.png
Then:   python Tools/face/maps.py NAME, python Tools/to_unity.py NAME

An image tool returns the sheet a little moved and often smaller. Each part is fitted by its outline (move, turn, scale,
stretch), then its colour is carried past the edge, so no white shows at the seams. Art/Kits/NAME/NAME_repairs.json lists
parts that were painted as the wrong thing; places are pixels in the 2048 uv_labels picture:
  {"at": [x, y], "do": "recolour", "like": [x, y]}      keeps the painted folds, takes the colours of another part
  {"at": [x, y], "do": "cover", "with": [x0, y0, x1, y1]}    fresh material from a clean painted patch, shaded by the kit's relief;
        "of" takes the patch from another finished character, "tint" gives it a colour
  {"at": [x, y], "do": "erase", "boxes": [[x0, y0, x1, y1], ...]}         removes something painted there, such as buttons
  {"do": "move", "box": [...], "pairs": [[from x, from y, to x, to y], ...]}      pulls painted details such as eyes onto the shape
"box" in the first two keeps to a part of the part. NAME_shine.json: {"spots": [[x0, y0, x1, y1, roughness, metal]], "gold_in": [materials]}.
Needs: pip install numpy scipy pillow opencv-python-headless
"""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import binary_erosion, distance_transform_edt, gaussian_filter, label
from scipy.interpolate import RBFInterpolator
from scipy.spatial import cKDTree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = 2048
# roughness, how far it varies with the paint, metal, strength of the fine relief taken from the paint
FEEL = {"fur": (.78, .10, 0, 1.0), "mane": (.70, .14, 0, 1.2), "face": (.76, .10, 0, .8), "hands": (.76, .12, 0, 1.0), "tail": (.78, .10, 0, 1.0),
        "nose": (.38, .08, 0, .5), "shoes": (.36, .14, 0, .7), "boots": (.42, .16, 0, .8), "chain": (.28, .14, 1, .8),
        "shirt": (.80, .06, 0, .5), "trousers": (.84, .06, 0, .4), "jacket": (.74, .12, 0, .35), "coat": (.80, .10, 0, .45)}


def painted_edge(paint):
    away = 255 - paint.min(2).astype(float)
    return cv2.GaussianBlur(away, (0, 0), 1) > 11


def fit(island, fg):
    """The affine move that lays the painted outline on the island's outline."""
    y, x = np.nonzero(island & ~binary_erosion(island))
    want = np.stack([x, y], 1).astype(float)
    x0, y0, x1, y1 = x.min() - 24, y.min() - 24, x.max() + 24, y.max() + 24
    ey, ex = np.nonzero(fg & ~binary_erosion(fg, iterations=1))
    k = (ex > x0) & (ex < x1) & (ey > y0) & (ey < y1)
    have = np.stack([ex[k], ey[k]], 1).astype(float)
    A = np.array([[1, 0], [0, 1], [0, 0]], float)
    if len(have) < 40 or len(want) < 150:
        return A, None
    tree = cKDTree(have)
    for step in range(25):
        q = np.c_[want, np.ones(len(want))] @ A
        d, i = tree.query(q)
        ok = d <= max(np.quantile(d, .8), 1.5)
        A = np.linalg.lstsq(np.c_[want[ok], np.ones(ok.sum())], have[i[ok]], rcond=None)[0]
    q = np.c_[want, np.ones(len(want))] @ A
    d = tree.query(q)[0]
    moved = np.linalg.norm(q - want, axis=1).max()
    if moved > 26 or abs(np.linalg.det(A[:2]) - 1) > .12:             # small ragged pieces can lead it astray
        return np.array([[1, 0], [0, 1], [0, 0]], float), None
    return A, (np.median(d), np.quantile(d, .95), moved)


def sample(picture, q, how):
    """The picture at a list of places. In pieces, because OpenCV takes at most 32,767 in a row."""
    return np.concatenate([cv2.remap(picture, q[j:j + 30000, 0][:, None], q[j:j + 30000, 1][:, None], how)[:, 0] for j in range(0, len(q), 30000)])


def spread(colour, good, where):
    """Fills the places without good colour from the nearest good ones."""
    i = distance_transform_edt(~good, return_distances=False, return_indices=True)
    out = colour.copy()
    fill = where & ~good
    out[fill] = colour[i[0][fill], i[1][fill]]
    return out


def lab(c):
    return cv2.cvtColor(c.astype(np.float32) / 255, cv2.COLOR_RGB2LAB)


def rgb(c):
    return np.clip(cv2.cvtColor(c.astype(np.float32), cv2.COLOR_LAB2RGB), 0, 1) * 255


def recolour(c, here, like):
    """Same light and dark folds, spread like the other part, and its colour for each brightness."""
    L = lab(c)
    a, b = L[here], L[like]
    rank = np.argsort(np.argsort(a[:, 0])) / max(len(a) - 1, 1)
    order = np.sort(b[:, 0])
    light = np.interp(rank, np.linspace(0, 1, len(order)), order)
    light = np.clip(light, np.quantile(order, .02), np.quantile(order, .98))
    bins = np.linspace(order[0], order[-1] + 1e-3, 25)
    k = np.digitize(b[:, 0], bins)
    mid = [(b[k == i, 0].mean(), *b[k == i, 1:].mean(0)) for i in range(1, 25) if (k == i).sum() > 30]
    mid = np.array(mid)
    L[here] = np.stack([light, np.interp(light, mid[:, 0], mid[:, 1]), np.interp(light, mid[:, 0], mid[:, 2])], 1)
    out = c.copy()
    out[here] = rgb(L)[here]
    return out


def material(patch, seed=4):
    """A big sheet of the same material from a small patch: overlapping pieces, softly blended, without the patch's own big shadows."""
    p = lab(patch)
    p -= cv2.GaussianBlur(p, (0, 0), max(patch.shape[:2]) / 5) - p.mean((0, 1))
    h, w = p.shape[:2]
    n = min(h, w) * 2 // 3
    step, r = n // 2, np.random.default_rng(seed)
    out, weight = np.zeros((S + n, S + n, 3), np.float32), np.zeros((S + n, S + n, 1), np.float32)
    ramp = np.clip(np.minimum(np.arange(n), np.arange(n)[::-1]) / (n * .22), 0, 1)
    win = (np.outer(ramp, ramp)[..., None] ** 2 + 1e-4).astype(np.float32)
    for y in range(0, S, step):
        for x in range(0, S, step):
            j, i = r.integers(0, h - n + 1), r.integers(0, w - n + 1)
            out[y:y + n, x:x + n] += p[j:j + n, i:i + n] * win
            weight[y:y + n, x:x + n] += win
    return out[:S, :S] / weight[:S, :S]


def main():
    name, f = sys.argv[1:3]
    kit = os.path.join(ROOT, "Art/Kits", name, name)
    pic = lambda k, mode="L": np.asarray(Image.open(f"{kit}_{k}.png").convert(mode).resize((S, S), Image.NEAREST if k in ("uv_mask", "id") else Image.LANCZOS))
    mask = pic("uv_mask") > 127
    islands, count = label(mask, np.ones((3, 3)))
    paint = np.asarray(Image.open(f).convert("RGB").resize((S, S), Image.LANCZOS)).astype(np.float32)
    fg = painted_edge(paint)
    colour, good = np.zeros_like(paint), np.zeros((S, S), bool)
    near = distance_transform_edt(~mask, return_distances=True, return_indices=True)
    owner = np.where(near[0] < 14, islands[near[1][0], near[1][1]], 0)
    deep = distance_transform_edt(mask)
    least, rim = paint.min(2), distance_transform_edt(fg) < 14
    limit = np.full((S, S), 246, np.float32)
    for i in range(1, count + 1):                                     # white gaps between dark hairs belong to the background
        limit[owner == i] = np.clip(np.quantile(least[islands == i], .85) + 45, 130, 246)
    gaps = label(~fg | (rim & (cv2.GaussianBlur(least, (0, 0), 1) > limit)))[0]
    outside = np.isin(gaps, np.unique(gaps[~fg]))
    solid = binary_erosion(fg & ~outside, iterations=4).astype(np.float32)       # the rim is mixed with the white behind it
    for i in range(1, count + 1):
        A, how = fit(islands == i, fg)
        y, x = np.nonzero(owner == i)
        if (islands == i).sum() > 3000:
            print(f"  part at {int(x.mean())},{int(y.mean())}:", "outline off by %.1f px, worst 5%% over %.1f, moved %.1f" % how if how else "kept in place")
        q = (np.c_[x, y, np.ones(len(x))] @ A).astype(np.float32)
        colour[y, x] = sample(paint, q, cv2.INTER_CUBIC)
        good[y, x] = sample(solid, q, cv2.INTER_LINEAR) > .98
        top = limit[y, x][0]
        if top < 200:                                                 # nothing on the edge of a dark part is white
            good[y, x] &= (colour[y, x].min(1) < top + 25) | (deep[y, x] > 16)
    colour = np.clip(colour, 0, 255)
    for i in range(1, count + 1):                                     # every part only takes colour from itself
        mine = owner == i
        y, x = np.nonzero(mine)
        cut = np.s_[y.min():y.max() + 1, x.min():x.max() + 1]
        ok = (good & mine)[cut]
        if ok.sum() > 50:
            colour[cut] = spread(colour[cut], ok, mine[cut])
    ids = pic("id", "RGB").astype(int)
    for i in range(1, count + 1):                                     # shreds too small to fit take the plain colour of their material
        mine = owner == i
        if (good & mine).sum() <= 50 and mine.any():
            c = ids[islands == i]
            c = np.array(np.unique(c, axis=0, return_counts=True)[0][np.argmax(np.unique(c, axis=0, return_counts=True)[1])])
            same = good & (np.abs(ids - c).max(2) < 12)
            colour[mine] = np.median(colour[same if same.sum() > 50 else good], axis=0)
    relief = pic("uv_relief").astype(np.float32)
    ao = pic("ao").astype(np.float32) / 255
    part = lambda p: islands == islands[int(p[1]), int(p[0])]
    path = kit + "_repairs.json"
    source = colour.copy()
    for job in json.load(open(path)) if os.path.exists(path) else []:
        if "at" in job and not islands[int(job["at"][1]), int(job["at"][0])]:
            sys.exit(f"No part at {job['at']}")
        if job["do"] == "recolour":
            here = owner == islands[int(job["at"][1]), int(job["at"][0])]
            if "box" in job:
                x0, y0, x1, y1 = job["box"]
                box = np.zeros_like(here); box[y0:y1, x0:x1] = True; here &= box
            if "greyer" in job:                                       # only what has less colour than this
                sat = colour.max(2) - colour.min(2)
                here &= cv2.GaussianBlur(sat, (0, 0), 6) < job["greyer"]
            like = binary_erosion(part(job["like"]), iterations=6)
            if "like_box" in job:
                x0, y0, x1, y1 = job["like_box"]
                box = np.zeros_like(like); box[y0:y1, x0:x1] = True; like = box
            colour = recolour(colour, here, like)
        elif job["do"] == "cover":
            here = owner == islands[int(job["at"][1]), int(job["at"][0])]
            if "box" in job:
                x0, y0, x1, y1 = job["box"]
                box = np.zeros_like(here); box[y0:y1, x0:x1] = True; here &= box
            x0, y0, x1, y1 = job["with"]
            other = os.path.join(ROOT, "Art/Textures", job.get("of", name), job.get("of", name) + "_basecolor.png")
            fresh = material((np.asarray(Image.open(other)).astype(np.float32) if "of" in job else source)[y0:y1, x0:x1])
            if "tint" in job:
                fresh += lab(np.array([[job["tint"]]]))[0, 0] - fresh.mean((0, 1))
            # height of the modelled shape, without its big light and dark, so seams and folds stay visible
            r = relief - cv2.GaussianBlur(relief, (0, 0), 40)
            fresh[..., 0] += np.clip(r, -60, 60) * .16 - (1 - ao) * 14
            colour[here] = rgb(fresh)[here]
        elif job["do"] == "erase":
            hole = np.zeros((S, S), np.uint8)
            for x0, y0, x1, y1 in job["boxes"]:
                cv2.ellipse(hole, ((x0 + x1) // 2, (y0 + y1) // 2), ((x1 - x0) // 2, (y1 - y0) // 2), 0, 0, 360, 255, -1)
            for x0, y0, x1, y1 in job["boxes"]:                       # cloth from beside it, joined without a visible edge
                dx = job.get("beside", x1 - x0 + 12)
                pad = 6
                piece = colour[y0 - pad:y1 + pad, x0 - pad + dx:x1 + pad + dx].astype(np.uint8)
                m = hole[y0 - pad:y1 + pad, x0 - pad:x1 + pad]
                colour = cv2.seamlessClone(piece, np.clip(colour, 0, 255).astype(np.uint8), m, ((x0 + x1) // 2, (y0 + y1) // 2), cv2.NORMAL_CLONE).astype(np.float32)
        elif job["do"] == "move":
            x0, y0, x1, y1 = job["box"]                               # nothing moves on its border
            rim = [(x, y) for x in np.linspace(x0, x1, 9) for y in (y0, y1)] + [(x, y) for y in np.linspace(y0, y1, 9)[1:-1] for x in (x0, x1)]
            pairs = np.array(job["pairs"], float)
            to = np.r_[pairs[:, 2:], rim]
            off = np.r_[pairs[:, :2] - pairs[:, 2:], np.zeros((len(rim), 2))]
            gx, gy = np.meshgrid(np.arange(x0, x1, dtype=np.float32), np.arange(y0, y1, dtype=np.float32))
            d = RBFInterpolator(to, off, kernel="thin_plate_spline")(np.c_[gx.ravel(), gy.ravel()]).astype(np.float32).reshape(*gx.shape, 2)
            colour[y0:y1, x0:x1] = cv2.remap(colour, gx + d[..., 0], gy + d[..., 1], cv2.INTER_CUBIC)
    colour = np.clip(spread(colour, owner > 0, np.ones_like(mask)), 0, 255)       # a calm background, for small versions of the picture
    # the sheet came smaller than 2048: bring the fine strokes back
    colour = np.clip(colour + .55 * (colour - cv2.GaussianBlur(colour, (0, 0), 1.6)), 0, 255)

    light = lab(colour)[..., 0]
    fine = light - cv2.GaussianBlur(light, (0, 0), 10)
    rough, metal, bump = np.full((S, S), .75, np.float32), np.zeros((S, S), np.float32), np.full((S, S), .6, np.float32)
    names = json.load(open(kit + "_regions.json"))["materials"]
    for m, c in names.items():
        here = np.abs(ids - [int(c[i:i + 2], 16) for i in (1, 3, 5)]).max(2) < 12
        r, vary, met, b = FEEL[m]
        rough[here] = np.clip(r - vary * np.clip(fine[here] / 12, -1, 1), .1, 1)
        metal[here], bump[here] = met, b
    shine = json.load(open(kit + "_shine.json")) if os.path.exists(kit + "_shine.json") else {}
    L = lab(cv2.GaussianBlur(colour, (0, 0), 1.2))
    for m in shine.get("gold_in", []):                                # buttons and buckles, found by their colour
        here = np.abs(ids - [int(names[m][i:i + 2], 16) for i in (1, 3, 5)]).max(2) < 12
        gold = here & (L[..., 2] > 14) & (L[..., 1] < L[..., 2] * .75) & (L[..., 0] > 18)
        rough[gold], metal[gold] = .32, 1
    for x0, y0, x1, y1, r, met in shine.get("spots", []):             # round spots such as eyes
        yy, xx = np.ogrid[-1:1:complex(y1 - y0), -1:1:complex(x1 - x0)]
        spot = xx ** 2 + yy ** 2 < 1
        rough[y0:y1, x0:x1][spot], metal[y0:y1, x0:x1][spot] = r, met
    shade = np.clip(ao, 0, 1)
    orm = np.dstack([shade * 255, cv2.GaussianBlur(rough, (0, 0), .8) * 255, cv2.GaussianBlur(metal, (0, 0), .8) * 255])
    h = cv2.GaussianBlur(fine, (0, 0), .7) * bump * .045
    gx, gy = cv2.Sobel(h, cv2.CV_32F, 1, 0) / 2, cv2.Sobel(h, cv2.CV_32F, 0, 1) / 2
    near_edge = distance_transform_edt(mask) < 4                      # no false step at a seam
    gx[near_edge] = gy[near_edge] = 0
    base = pic("normal", "RGB").astype(np.float32) / 127.5 - 1
    base[..., 0] -= gx; base[..., 1] += gy
    base /= np.linalg.norm(base, axis=2, keepdims=True)
    to = os.path.join(ROOT, "Art/Textures", name)
    os.makedirs(to, exist_ok=True)
    for kind, a in (("basecolor", colour), ("normal", (base + 1) * 127.5), ("orm", orm)):
        Image.fromarray(np.clip(a + .5, 0, 255).astype(np.uint8)).save(f"{to}/{name}_{kind}.png")
    print(name, "done")


if __name__ == "__main__":
    main()
