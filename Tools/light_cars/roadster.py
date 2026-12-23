"""Makes the light gold roadster from the heavy Sketchfab model.

Usage: python -I Tools/light_cars/roadster.py SCENE.gltf OUT_DIR
Needs: pip install bpy numpy meshoptimizer scipy fast-simplification

TEST VERSION ONLY. The source is CC-BY-NC-4.0, so it may not be in a store release or in any version that
earns money until written permission is on file. See Art/Kits/car_roadster/README.md for how to take it out.

Same steps as white_gold.py. Badges, model names and the number plate text of the source are left out.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa

SOURCE, OUT = sys.argv[1:3]
NAME = "car_roadster"
# y, height and radius of the wheel, x of its middle, half its width
FRONT, REAR = (-1.345, .325, .325, .865, .125), (1.355, .345, .345, .857, .155)
RIM_Y, RIM_Z, RIM_X, RIM_R = 1.355, .345, .857, .297                    # the rear left rim, used for all four wheels
#         body half, rim, tyre sides, corners sharper than this stay sharp, cabin half
# and how deep the dark parts under the panels are pushed
LEVELS = [(3680, 880, 26, 40, 480, .006), (2550, 380, 18, 50, 200, .015), (1560, 170, 12, 80, 0, .03)]

GOLD, BLACK, RED, LAMP = (.80, .50, .13), (.012, .013, .016), (.50, .01, .01), (.80, .84, .90)
PAINTED = ("68_21", "Boot 6.003", "103_43", "106_507", "Roof 6_361", "102_41", "side_intake003", "intaker001")
PARTS = {
    **{k: (METAL, GOLD) for k in PAINTED},
    "120_49": (GLASS, BLACK),
    **{k: (PAINT, BLACK) for k in ("Roof 6.013", "Roof 6.003", "Glass 6.001", "Boot 6.001", "12331243.002", "Roof 6.004",
                                   "Glass 6.009", "Roof 6.009", "Glass 6.005")},
    **{k: (RUBBER, DARK) for k in ("101_39", "70_25", "89_37", "73_29", "73.002", "73.004", "172_105", "22_11", "18_7",
                                   "129_59", "31124_120", "fq41dsa_278")},
    "321_113": (PAINT, RED), "167_101": (PAINT, RED), "127_57": (PAINT, LAMP), "1_1": (PAINT, LAMP),
    "mirror_l_315": (PAINT, (.35, .37, .4)), "mirror_r_319": (PAINT, (.35, .37, .4)),
}
UNDER = ("70_25", "73_29", "73.002", "101_39")                     # dark parts right behind the painted panels
CLEAR = ("xzjkkfg", "25_15", "69_23", "123412", "12331243_124", "obj004", "124_53", "r_turn", "zx123asd", "79_35", "23_13")   # clear covers, left out
FAR_SKIPS = ("73_29", "73.004", "18_7", "129_59", "1_1", "fq41dsa", "Roof 6.009", "Glass 6.005")
WIPERS = ("161_266", "162_264", "163_272", "164_274", "165_270")
TAN, GREY = (.24, .11, .04), (.035, .034, .036)
CABIN = {"54.004": TAN, "zxadea": TAN, "54_142": GREY, "52_138": GREY, "54.002": GREY, "54.006": GREY, "obj001_323": GREY,
         "Interior 5.007": GREY, "53_140": GREY}


def match(name, table):
    return next((k for k in table if name.startswith(k)), None)


def underside(sides, cabin):
    s = box((-.56, -2.05, .12), (.56, 1.95, .46)).join(box((-.90, -.88, .10), (.90, .90, .40)), box((-.68, .62, .46), (.68, 1.90, .74)))
    s.join(box((-.5, .52, .46), (.5, .64, .95)))
    if not cabin:
        s.join(box((-.5, -.3, .4), (.5, .55, .95)))
    axles = [(y, z, r, .55, x + .125) for y, z, r, x, _ in (FRONT, REAR)]
    return s.join(arches(axles, sides))


def main():
    source = [p for p in load(SOURCE) if not match(p[0], CLEAR)]
    inside = underside(8, True).p
    shell = tree_of(*inside, *[p for name, m, p, _ in source if (match(name, PARTS) or match(name, CABIN) or match(name, WIPERS)
                                                                or "tyre" in name) and PARTS.get(match(name, PARTS), "?")[0] != GLASS])
    look = rays(70, -.15)
    body, far, under, wipers, rim, cabin, steering, spokes = (Soup() for _ in range(8))
    for name, material, p, n in source:
        if match(name, PARTS):
            shown = seen(*half(p, n), shell, look)
            if name.startswith("31124"):               # the plate lies in the paint, so lift it out
                shown = shown[0] + [0, .012, 0], shown[1]
            if name.startswith(UNDER):
                under.add(*shown, *PARTS[match(name, PARTS)])
                continue
            body.add(*shown, *PARTS[match(name, PARTS)])
            if not name.startswith(FAR_SKIPS):
                far.add(*shown, *PARTS[match(name, PARTS)])
        elif match(name, CABIN):
            p, n = half(p, n)
            fewer = simplify(Soup().add(p, n, RUBBER, CABIN[match(name, CABIN)]), 6000)    # some seats have 50,000 triangles
            cabin.add(*seen(np.concatenate(fewer.p), np.concatenate(fewer.n), shell, look), RUBBER, CABIN[match(name, CABIN)])
        elif name.startswith("51_235"):
            steering.add((p * [-1, 1, 1])[:, ::-1], (n * [-1, 1, 1])[:, ::-1], RUBBER, (.05, .05, .052))    # to the right, as in India
        elif name.startswith(("199_", "198_", "203_")):
            spokes.add((p * [-1, 1, 1])[:, ::-1], (n * [-1, 1, 1])[:, ::-1], RUBBER, (.10, .10, .11))
        elif match(name, WIPERS):
            wipers.add(*seen(p, n, shell, look), RUBBER, DARK)
        elif name.startswith("Meshpart14.002"):
            wp = p - [RIM_X, RIM_Y, RIM_Z]
            fewer = simplify(Soup().add(wp, n, PAINT, (.55, .56, .58)), 14000, .25)
            outside = rays(160, -2)
            outside = outside[outside[:, 0] > .2]
            wp, wn = np.concatenate(fewer.p), np.concatenate(fewer.n)
            back = np.concatenate(ring([(-.03, .34), (-.03, 0)], 24, RUBBER, DARK).p)
            rim.add(*seen(wp, wn, tree_of(wp, back), outside), METAL, (.56, .57, .59))
    print("visible source: half body", body.count(), "rim", rim.count(), "wipers", wipers.count(), "cabin", cabin.count())
    shift = np.array([0, -(FRONT[0] + REAR[0]) / 2, 0])
    for lod, (body_target, rim_target, sides, sharp, cabin_target, deep) in enumerate(LEVELS):
        shell = Soup().join(far if lod else body, pushed(under, deep))
        whole = both(simplify(smooth(shell, sharp), body_target))
        whole.join(underside(max(5, sides // 3), cabin_target > 0))
        if lod < 2:
            whole.join(rough(wipers, 120 if lod == 0 else 60, .008 if lod == 0 else .015))
        if cabin_target:
            whole.join(both(rough(cabin, cabin_target, .026 if lod == 0 else .04)))
        else:
            for k in whole.m:
                k[k == MATERIALS.index(GLASS)] = MATERIALS.index(PAINT)
        light = simplify(smooth(welded(rim), 180) if lod == 2 else smooth(rim, sharp), rim_target, .25)
        wheels = []
        for end, (y, z, r, x, w) in (("front", FRONT), ("rear", REAR)):
            one = light.moved(np.eye(3), 0)
            grow = (r - .048) / RIM_R
            one.p = [q * [w / .155, grow, grow] for q in one.p]
            tyre = [(.72, -.060), (.90, -.045), (.96, -.022), (.80, -.004), (.60, 0), (-.60, 0), (-.85, -.008), (-.98, -.040), (-.85, -.070)]
            if sides < 16:
                tyre = [(.8, -.060), (.95, -.03), (.72, 0), (-.72, 0), (-.92, -.05)]
            made = wheel(one, 10 ** 6, sides, [(a * w, r + b) for a, b in tyre], (.10, .10, .11), r - .055)
            wheels += [(f"Wheel_{end}_{hand}", made, s, (s * x, y, z)) for hand, s in (("left", 1), ("right", -1))]
        turning = None
        if cabin_target:
            turning = simplify(smooth(steering, 80), cabin_target // 4).join(rough(spokes, cabin_target // 6, .012 if lod == 0 else .025)), middle(steering)
        save(OUT, NAME, lod, whole, wheels, turning, shift, 1)


main()
