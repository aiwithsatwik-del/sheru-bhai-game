"""Makes the light white and gold supercar from the heavy Sketchfab model.

Usage: python -I Tools/light_cars/white_gold.py SCENE.gltf OUT_DIR
Needs: pip install bpy numpy meshoptimizer scipy

Source and licence: Art/Kits/car_white_gold/license.txt. The author must stay credited, see CREDITS.md.

What it does:
1. Leaves out the engine, seats, dashboard, brakes and every other part nobody can see from outside.
2. Drops the hidden faces of the parts that stay, and fills the open grilles with flat dark panels.
3. Simplifies one half of the body and mirrors it. Corners keep their original position and shading.
4. Keeps only what the see-through windows show of the cabin: seats, dash, lining and steering wheel, all very simple.
5. Makes one wheel, used four times, each with its turning point in the middle.
6. Closes the car underneath and inside the wheel arches with a few dark faces.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa

SOURCE, OUT = sys.argv[1:3]
NAME = "car_white_gold"
SCALE = .91                                         # the source is 5 m long, a real car of this kind 4.55 m
FRONT_Y, REAR_Y, AXLE_X, AXLE_Z = -1.311, 1.635, .8855, .4135
GROUND = AXLE_Z - .385
#         body half, rim, tyre sides, wipers, corners sharper than this stay sharp, cabin half
# The far version has dark solid windows and no cabin, because nobody can see in from there
LEVELS = [(3850, 900, 28, 110, 40, 400), (2000, 380, 18, 60, 60, 150), (1560, 90, 12, 0, 80, 0)]

WHITE, GOLD, BLACK = (.86, .86, .84), (.83, .50, .12), (.012, .013, .016)
AMBER, RED = (.55, .12, .01), (.45, .012, .012)
PARTS = {  # source part: material, colour
    "side-doors-out_21": {"Material.022": (PAINT, WHITE), "Material.004": (METAL, GOLD)},
    "front_19": {"Material.023": (PAINT, WHITE), "Material.004": (METAL, GOLD)},
    "roof_20": (PAINT, WHITE), "side-rear-bumper_24": (PAINT, WHITE), "rearview-mirror-base_42": (PAINT, WHITE),
    "side-door-frame-front_32": (PAINT, BLACK), "side-doors-top_23": (PAINT, BLACK),
    "headlights-lens_67": (PAINT, BLACK), "rear-tailight_37": (PAINT, BLACK),
    "windows-rear_34": {"glass.006": (GLASS, BLACK), "McLaren.black.006": (PAINT, BLACK)},
    "windows-side-glass_31": (GLASS, BLACK), "windshield_35": (GLASS, BLACK),
    "indicator-light-side-front_28": (PAINT, AMBER), "side-rear-indicator-light_29": (PAINT, RED), "rear-reflector_40": (PAINT, RED),
    "hood-cover-wiper_33": (METAL, GOLD), "radiator_61": (METAL, GOLD), "rear-diffusor_41": (METAL, GOLD),
    "rear-exhaust_60": (METAL, GOLD), "rear-frame_36": (METAL, GOLD), "side-doors-intake-top_49": (METAL, GOLD),
    "side-doors-intake_27": (METAL, GOLD), "side-skirts_26": (METAL, GOLD), "splitter-02_22": (METAL, GOLD),
    "top-engine-cover_25": (METAL, GOLD), "windows-arch_30": (METAL, GOLD),
    "rearview-mirror_43": {"Material.004": (METAL, GOLD), "mirrors.006": (PAINT, (.35, .37, .4))},
}
GRILLES = {"top-grill-lg_44": (2, METAL, (.25, .14, .035)), "top-grill-small_45": (2, METAL, (.25, .14, .035)),
           "rear-grill_39": (1, RUBBER, DARK), "rear-tailight-grill_38": (1, PAINT, RED)}      # flat along this axis
FAR_SKIPS = ("side-rear-indicator", "indicator-light", "rear-reflector", "side-doors-intake-top",
             "side-door-frame", "side-doors-top", "windows-arch", "rear-exhaust")                  # too small to see far away
WIPERS = ("wiper-base-right_77", "wiper-base_75", "wiper-left_76", "wiper-right_78")
CABIN = {"interior_5": (.035, .034, .036), "seats-front_6": (.20, .12, .06), "dashboard_4": (.035, .034, .036),
         "windows-side-frame_46": (.02, .02, .022)}


def is_glass(name, material):
    want = PARTS.get(match(name, PARTS) or "", ())
    return (want[material] if isinstance(want, dict) else want or ("",))[0] == GLASS


def match(name, table):
    return next((k for k in table if name.startswith(k + "_")), None)


def underside(sides, cabin):
    s = box((-.60, -2.0, .19), (.60, 1.95, .60)).join(box((-.93, -.82, .19), (.93, 1.12, .56)), box((-.45, .85, .6), (.45, 2.0, .86)))
    if not cabin:                                      # closed windows: something dark behind every small gap
        s.join(box((-.5, -.3, .56), (.5, .78, 1.15)))
    return s.join(arches([(FRONT_Y, AXLE_Z, .392, .58, .985), (REAR_Y, AXLE_Z, .405, .58, .985)], sides))


def main():
    source = load(SOURCE)
    everything = tree_of(*[p for *_, p, _ in source])
    look = rays(110, -.15)
    body, far, wipers, rim, cabin, steering, spokes, lining = (Soup() for _ in range(8))
    lid = tree_of(*underside(8, True).p, *[p for name, m, p, _ in source if not is_glass(name, m)])
    for name, material, p, n in source:
        k = match(name, PARTS)
        g = match(name, GRILLES)
        if k:
            want = PARTS[k] if isinstance(PARTS[k], tuple) else PARTS[k][material]
            hp, hn = half(p, n)
            shown = seen(hp, hn, everything, look)
            body.add(*shown, *want)
            if want[0] != GLASS:                       # the inner side of doors, pillars and roof
                near = (hp[..., 2].max(1) > .75) & (hp[..., 1].mean(1) > -1.2) & (hp[..., 1].mean(1) < .7)
                if near.any():
                    lining.add(*seen(hp[near], hn[near], lid, look, (-1,)), RUBBER, (.035, .034, .036))
            if not name.startswith(FAR_SKIPS):
                far.add(*shown, *want)
        elif g:
            hp, _ = half(p, n)
            axis, *want = GRILLES[g]
            body.add(*panel(hp, axis), *want)
            far.add(*panel(hp, axis), *want)
        elif match(name, CABIN):
            hp, hn = half(p, n)
            cabin.add(*seen(hp, hn, lid, look), RUBBER, CABIN[match(name, CABIN)])
        elif name.startswith("steering-wheel-rim_3"):
            steering.add((p * [-1, 1, 1])[:, ::-1], (n * [-1, 1, 1])[:, ::-1], RUBBER, (.05, .05, .052))    # to the right, as in India
        elif name.startswith("steering-wheel-cube_2"):
            spokes.add((p * [-1, 1, 1])[:, ::-1], (n * [-1, 1, 1])[:, ::-1], RUBBER, (.16, .10, .03))
        elif match(name, WIPERS):
            wipers.add(*seen(p, n, everything, look), METAL, GOLD)
        elif name.startswith("wheel-base.001"):
            right = p[:, :, 0].mean(1) > 0
            wp, wn = p[right] - [AXLE_X, REAR_Y, AXLE_Z], n[right]
            outside = rays(160, -2)
            outside = outside[outside[:, 0] > .2]
            back = ring([(-.03, .34), (-.03, 0)], 24, RUBBER, DARK).all()[0]
            rim.add(*seen(wp, wn, tree_of(wp, back), outside), METAL, GOLD)
    lining = smooth(lining, 180)                       # away from the paint, so it can never show through
    lining.p[0] = lining.p[0] + lining.n[0] * .045
    lining.p[0][..., 0] = np.maximum(lining.p[0][..., 0], 0)
    cabin.join(lining)
    print("visible source: half body", body.count(), "rim", rim.count(), "wipers", wipers.count(), "cabin", cabin.count())

    for lod, (body_target, rim_target, sides, wiper_target, sharp, cabin_target) in enumerate(LEVELS):
        one = simplify(smooth(far if lod == 2 else body, sharp), body_target)
        whole = both(one).join(simplify(smooth(wipers, sharp), wiper_target), underside(max(5, sides // 3), cabin_target > 0))
        if cabin_target:
            whole.join(both(simplify(smooth(cabin, 50), cabin_target)))
        else:
            for k in whole.m:
                k[k == MATERIALS.index(GLASS)] = MATERIALS.index(PAINT)
        tyre = [(.118, .305), (.137, .325), (.144, .350), (.128, .378), (.10, .385), (-.10, .385), (-.132, .375), (-.145, .345), (-.13, .30)]
        if sides < 16:
            tyre = [(.125, .305), (.143, .348), (.11, .385), (-.11, .385), (-.14, .33)]
        made = wheel(smooth(rim, sharp), rim_target, sides, tyre)
        wheels = [(f"Wheel_{end}_{hand}", made, x, (x * AXLE_X, y, AXLE_Z))
                  for end, y in (("front", FRONT_Y), ("rear", REAR_Y)) for hand, x in (("left", 1), ("right", -1))]
        turning = None
        if cabin_target:
            turning = simplify(smooth(steering, 80), cabin_target // 4).join(simplify(smooth(spokes, 80), cabin_target // 6)), middle(steering)
        save(OUT, NAME, lod, whole, wheels, turning, np.array([0, -(FRONT_Y + REAR_Y) / 2, -GROUND]), SCALE)


main()
