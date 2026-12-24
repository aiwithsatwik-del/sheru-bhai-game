"""Makes the light black car with blue light strips from the Sketchfab model.

Usage: python -I Tools/light_cars/black_blue.py SCENE.gltf OUT_DIR
Needs: pip install bpy numpy meshoptimizer scipy fast-simplification scikit-image pillow

Same steps as white_gold.py. The source looks to +Y, so it is turned around first. Badges and letters are left out.
The source has its own seats and dashboard; inside() paints them and adds what is missing.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa

SOURCE, OUT = sys.argv[1:3]
ONLY = sys.argv[3] if len(sys.argv) > 3 else ""                              # "outside" or "inside" to make one half
NAME = "car_black_blue"
# y, height and radius of the wheel, x of its middle, half its width
FRONT, REAR = (-1.300, .335, .325, .820, .130), (1.317, .345, .345, .785, .165)
RIM = (.86, 1.317, .345, .275)                                               # middle and radius of the rear left rim, used for all four
SHIFT = np.array([0, -(FRONT[0] + REAR[0]) / 2, 0])
#         body half, rim, light strips on it, tyre sides, corners sharper than this stay sharp, cabin half, door skin, door window and mirror
LEVELS = [(3150, 560, 130, 26, 40, 0, 330, 230), (1900, 300, 70, 18, 50, 420, 170, 130), (1250, 110, 0, 12, 80, 0, 70, 50)]

BLACK, SATIN, CARBON, BLUE = (.010, .010, .012), (.030, .031, .034), (.018, .019, .021), (.004, .09, .95)
LAMP, RED = (.80, .84, .90), (.50, .01, .01)
OUTSIDE = {"carpaint": (PAINT, BLACK), "carpaint02": (GLOW, BLUE), "carpaint_custom01": (PAINT, SATIN), "tiled_carbon": (PAINT, CARBON),
           "details": (RUBBER, DARK), "details_02": (RUBBER, DARK), "details_normal": (RUBBER, DARK), "details_normal_02": (RUBBER, DARK),
           "tiled_grid": (RUBBER, DARK), "underside": (RUBBER, DARK), "emissive_ID_rear": (PAINT, RED), "emissive_ID_thirdlight": (PAINT, RED),
           "glass": (GLASS, BLACK)}
# Badges and letters, as (material, lowest corner, highest corner) of a box around them
BADGES = [("carpaint_custom01", (.85, -.90, .55), (.88, -.82, .64)), ("carpaint", (-.05, 2.0, .84), (.05, 2.06, .87)),
          ("carpaint02", (.86, 1.99, 1.0), (.89, 2.08, 1.09)), ("carpaint02", (-.05, 2.0, .65), (.05, 2.04, .76)),
          ("carpaint02", (-.04, -2.27, .56), (.04, -2.19, .60)), ("details", (.32, .35, .96), (.40, .39, 1.04)),
          ("details_normal", (.30, -.37, .77), (.36, -.34, .83))]
HINGE = (.90, -.74, .62)


def turned():
    """All parts with the front to -Y."""
    return [(name, m, p * [-1, -1, 1], n * [-1, -1, 1]) for name, m, p, n in load(SOURCE)]


def is_badge(m, lo, hi):
    side = -1 if hi[0] < 0 else 1
    a, b = np.sort([lo[0] * side, hi[0] * side])
    return any(m == k and np.all(np.array([a, lo[1], lo[2]]) >= low) and np.all(np.array([b, hi[1], hi[2]]) <= high) for k, low, high in BADGES)


def is_wiper(m, lo, hi):
    return m == "details" and lo[2] > .81 and hi[1] < -.86 and lo[1] > -1.35 and max(-lo[0], hi[0]) < .60 and min(-lo[0], hi[0]) < .02


def of_cabin(m, lo, hi):
    """Seats, dashboard, floor and lining."""
    return m.startswith("details") and hi[1] < .66 and lo[2] > .25 and max(-lo[0], hi[0]) < .86 and not is_wiper(m, lo, hi) and (
        lo[1] > -.93 or (hi[1] > -.45 and lo[2] > .7))


def arch_boxes(sides, cabin):
    s = box((-.58, -1.95, .20), (.58, -.95, .62)).join(box((-.55, .72, .20), (.55, 1.75, .66)), box((-.84, -.86, .16), (.84, .86, .24)))
    if not cabin:                                       # closed windows: something dark behind every small gap
        s.join(box((-.62, -.86, .2), (.62, .60, .56)))
    return s.join(arches([(y, z, r, .55, x + .125) for y, z, r, x, _ in (FRONT, REAR)], sides))


def outside():
    source = turned()
    everything = tree_of(*[p for *_, p, _ in source], *arch_boxes(12, True).p)
    solid = tree_of(*[p for _, m, p, _ in source if not m.startswith("glass")], *arch_boxes(12, True).p)
    look = rays(110, -.15)
    body, skin, trim, wipers, rim, neon, cabin, steering, lining = (Soup() for _ in range(9))
    for name, m, p, n in source:
        if name.startswith("wheel"):
            if name.startswith("wheelBL") and m in ("rims", "wheel_neon"):
                to = neon if m == "wheel_neon" else rim
                if m == "wheel_neon":                    # without the badge in the middle
                    stays = np.linalg.norm((p.mean(1) - RIM[:3])[:, 1:], axis=1) > .08
                    p, n = p[stays], n[stays]
                to.add(p - RIM[:3], n, *((GLOW, BLUE) if m == "wheel_neon" else (METAL, (.045, .046, .050))))
        elif name.startswith("steering"):
            if m == "details":
                steering.add((p * [-1, 1, 1])[:, ::-1], (n * [-1, 1, 1])[:, ::-1], RUBBER, (.05, .05, .052))         # to the right, as in India
        elif m in OUTSIDE:
            hp, hn = half(p, n)
            door = "door" in name
            for g, lo, hi in pieces(p):
                if is_badge(m, lo, hi) or not (hi[0] > 0):
                    continue
                want = OUTSIDE[m]
                if is_wiper(m, lo, hi):
                    wipers.add(*seen(p[g], n[g], everything, look), *want)
                    continue
                q, k = half(p[g], n[g])
                if not len(q):
                    continue
                if not door and of_cabin(m, lo, hi):
                    cabin.add(*seen(q, k, solid, look), RUBBER, (.05, .05, .053) if m == "details" else (.03, .03, .032))
                    continue
                if m == "details" and hi[1] < -1.6 and lo[2] > .58:
                    want = PAINT, LAMP                   # what is inside the headlights
                q, k = seen(q, k, everything, look)
                if len(q):
                    side = door or (name.startswith("glass_detachable"))
                    (body if not side else skin if m in ("carpaint", "carpaint02") and lo[1] < -.6 and hi[2] < .90 or m == "carpaint02" and hi[2] < .9 else trim).add(q, k, *want)
                if m in ("carpaint", "carpaint_custom01") and not door:                  # the inner side of roof and pillars
                    near = (q[..., 2].max(1) > .85) & (q[..., 1].mean(1) > -.95) & (q[..., 1].mean(1) < .6) & (q[..., 0].max(1) < .80) if len(q) else np.zeros(0, bool)
                    if near.any():
                        lining.add(q[near][:, ::-1] - k[near][:, ::-1] * .03, -k[near][:, ::-1], RUBBER, DARK)
    print("visible source: half body", body.count(), "door", skin.count(), trim.count(), "rim", rim.count(), "wipers", wipers.count(), "cabin", cabin.count())
    out = rays(160, -2)
    out = out[out[:, 0] > .2]
    back = np.concatenate(ring([(-.06, .34), (-.06, 0)], 24, RUBBER, DARK).p)
    rp, rn = np.concatenate(rim.p), np.concatenate(rim.n)
    rim = Soup().add(*seen(rp, rn, tree_of(rp, back), out), METAL, (.045, .046, .050))
    for lod, (body_target, rim_target, neon_target, sides, sharp, cabin_target, skin_target, trim_target) in enumerate(LEVELS):
        whole = both(simplify(smooth(body, sharp), body_target)).join(arch_boxes(max(5, sides // 3), cabin_target > 0 or lod == 0))
        if lod < 2:
            whole.join(wipers if lod == 0 else rough(wipers, 40, .015))
        flat = simplify(smooth(skin, sharp), skin_target)
        outline = Soup()
        for p, n, m, c in zip(flat.p, flat.n, flat.m, flat.c):
            k = m != MATERIALS.index(GLOW)
            outline.p.append(p[k]), outline.n.append(n[k]), outline.m.append(m[k]), outline.c.append(c[k])
        door = Soup().join(flat, simplify(smooth(trim, sharp), trim_target), edging(outline, .06))
        shut = simplify(outline, 40)                    # closes the door behind its panel
        door.add(np.concatenate(shut.p)[:, ::-1] - [.045, 0, 0], -np.concatenate(shut.n)[:, ::-1], RUBBER, DARK)
        whole.join(both(edging(outline, .12, 1.006, False)))
        if lod == 0:
            whole.join(both(rough(lining, 110, .003)))
        if lod == 1:
            whole.join(both(rough(cabin, cabin_target, .02)))
        if lod == 2:
            for k in whole.m + door.m:
                k[k == MATERIALS.index(GLASS)] = MATERIALS.index(PAINT)
        light = simplify(smooth(rim, sharp), rim_target, .25)
        if neon_target:
            light.join(simplify(smooth(neon, sharp), neon_target, .25))
        wheels = []
        for end, (y, z, r, x, w) in (("front", FRONT), ("rear", REAR)):
            one = light.moved(np.eye(3), 0)
            grow = (r - .066) / RIM[3]
            one.p = [q * [w / .165, grow, grow] + [.055 * w / .165, 0, 0] for q in one.p]
            tyre = [(.86, -.072), (.97, -.050), (1.0, -.026), (.84, -.005), (.62, 0), (-.62, 0), (-.85, -.008), (-.98, -.040), (-.85, -.070)]
            if sides < 16:
                tyre = [(.86, -.070), (.98, -.03), (.74, 0), (-.74, 0), (-.92, -.05)]
            made = wheel(one, 10 ** 6, sides, [(a * w, r + b) for a, b in tyre], (.10, .10, .11), r - .067)
            wheels += [(f"Wheel_{end}_{hand}", made, s, (s * x, y, z)) for hand, s in (("left", 1), ("right", -1))]
        turning = None
        if lod == 1:
            turning = simplify(smooth(steering, 80), 110), middle(steering)
        save(OUT, NAME, lod, whole, wheels, turning, SHIFT, 1, (door, HINGE))


GRAPHITE, CHARCOAL, GLOSS = ((.15, .155, .17), 0, .5), ((.038, .039, .043), 0, .62), ((.007, .007, .009), 0, .12)
NAVY, SUEDE, CARPET = ((.012, .085, .46), 0, .45), ((.040, .041, .045), 0, .9), ((.018, .018, .021), 0, .95)
STEEL, STRIP = ((.42, .43, .46), 1, .28), ((.004, .11, 1.0), 0, .4, 1.0)


def details(add):
    """What the source does not have. The driver sits at -X, and -Y is the front. `add(..., flat=True)` only shows in the pictures."""
    from inside import block, bar, disc
    for x in (-.60, -.20, .20, .60):                                              # air vents
        y = -.497 if abs(x) > .5 else -.468
        add(block((x, y, .722), (.13, .05, .046), .008), STEEL)
        add(block((x, y + .018, .722), (.120, .02, .037), .004), GLOSS)
        for i in range(4):
            add(block((x, y + .028, .709 + i * .0088), (.114, .010, .003), .001), CHARCOAL, flat=True)
    add(block((.40, -.480, .660), (.40, .05, .062), .02), NAVY, "door quilt")     # soft band in front of the passenger
    for s in (-1, 1):                                                            # light strips: dashboard, console, doors
        add(bar([(s * .13, -.440, .632), (s * .20, -.440, .626), (s * .34, -.466, .626), (s * .45, -.486, .626), (s * .60, -.527, .626)], .004), STRIP, flat=True)
        add(bar([(s * .741, -.60, .845), (s * .690, -.30, .835), (s * .668, 0, .828), (s * .655, .28, .822)], .005), STRIP, flat=True)
        add(bar([(s * .640, -.40, .795), (s * .615, -.385, .80), (s * .615, -.27, .80), (s * .640, -.255, .795)], .008), STEEL)
        add(disc((s * .655, .10, .43), .062, .014, 0, math.pi / 2), STEEL)          # speaker
        add(disc((s * .652, .10, .43), .056, .014, 0, math.pi / 2), CHARCOAL, "holes")
        add(block((s * .34, -.60, .288), (.36, .36, .012), .005), STRIP[:3] + (.25,), flat=True)     # mat with a blue edge
        add(block((s * .34, -.60, .292), (.345, .345, .012), .004), CARPET)
        add(block((s * .33, -.40, 1.075), (.27, .12, .014), .006, .20), SUEDE)     # sun visor
    slope = math.atan2(.565 - .691, .30)
    for i in range(5):                                                           # buttons on the console
        for y in (-.385, -.355):
            add(block((-.052 + i * .026, y, .691 + (y + .40) * math.tan(slope) + .003), (.021, .021, .007), .002, slope), GLOSS)
    add(disc((.052, -.318, .660), .017, .014, slope), STEEL)                       # start button
    add(disc((.052, -.317, .663), .012, .014, slope), STRIP)
    add(block((0, -.4600, .775), (.262, .020, .158), .009, 0, .20), STEEL)          # frame of the map screen
    add(block((0, -.4515, .775), (.252, .010, .148), .005, 0, .20), GLOSS)
    for x, wide in ((-.265, .05), (-.395, .085)):                                # gas and brake
        add(block((x, -.80, .395), (wide, .014, .115), .005, 0, -.45), STEEL)
        for i in range(4):
            add(block((x, -.791, .360 + i * .022), (wide - .014, .010, .007), .002, 0, -.45), CHARCOAL, flat=True)
    add(block((0, -.470, 1.040), (.205, .030, .058), .013, 0, -.15), CHARCOAL)     # mirror
    add(block((0, -.454, 1.039), (.188, .004, .044), .002, 0, -.15), ((.75, .78, .82), 1, .04), flat=True)
    add(bar([(0, -.475, 1.055), (0, -.49, 1.095)], .008), CHARCOAL)


def inside(size=2048, quick=False):
    from inside import INSIDE, attach, bake, mesh, own_part, pictures, screen, screen_pictures, simple, unwrap
    source = [(name, m, (p * [-1, 1, 1])[:, ::-1] + SHIFT, (n * [-1, 1, 1])[:, ::-1]) for name, m, p, n in turned()]       # driver on the right
    bpy.ops.wm.read_factory_settings(use_empty=True)
    groups = {"Inside": [], "Card_left": [], "Card_right": [], "Steering_wheel": []}
    closed, high, rim = [], [], None

    def put(p, n, look, pattern=None, key="Inside", flat=False):
        high.append(own_part(p, n, look, pattern))
        if flat:
            return
        if key == "Inside" and abs(p[..., 0]).min() > .585 and p[..., 1].max() < .45 and p[..., 2].max() < .86:         # what the doors carry
            key = "Card_left" if p[..., 0].mean() > 0 else "Card_right"
        groups[key].append((p, n))
        if key == "Inside":
            closed.append(p)

    for name, m, p, n in source:
        if name.startswith("wheel") or m.startswith("glass"):
            continue
        for g, lo, hi in pieces(p):
            lo, hi = lo - SHIFT, hi - SHIFT
            if is_badge(m, lo, hi) or is_wiper(m, lo, hi):
                continue
            if name.startswith("steering"):
                put(p[g], n[g], CHARCOAL, None, "Steering_wheel")
                rim = (lo + hi) / 2 + SHIFT if len(g) > 200 else rim
            elif "door" in name:
                near = min(abs(lo[0]), abs(hi[0]))
                if m.startswith("details") and near < .70:
                    look = (NAVY, "door quilt") if m == "details_normal_02" else (GRAPHITE, None) if near > .59 and near < .62 else (CHARCOAL, None)
                    put(p[g], n[g], *look, "Card_left" if lo[0] > 0 else "Card_right")
            elif of_cabin(m, lo, hi):
                x = min(abs(lo[0]), abs(hi[0])) if lo[0] * hi[0] > 0 else 0
                seat = lo[1] > -.35 and max(abs(lo[0]), abs(hi[0])) < .64 and x > .08
                if m == "details_02":
                    look = SUEDE, None
                elif seat and lo[2] > .28 and len(g) < 90:
                    edge = x < .15 or x > .475
                    look = (NAVY, None) if edge else (GRAPHITE, "quilt")
                elif max(-lo[0], hi[0]) < .08:
                    look = STEEL, None                   # gear lever and handbrake
                else:
                    look = CHARCOAL, None
                put(p[g], n[g], *look)
            else:
                closed.append(p[g])
                if m in ("carpaint", "carpaint_custom01") and hi[2] > .9:                 # soft lining under roof and pillars
                    q, k = p[g], n[g]
                    c = q.mean(1) - SHIFT
                    near = (c[:, 2] > .86) & (c[:, 1] > -.95) & (c[:, 1] < .36) & (abs(c[:, 0]) < .78) & (k.mean(1)[:, 2] > .15)
                    if near.any():
                        put(q[near][:, ::-1] - k[near][:, ::-1] * .042, -k[near][:, ::-1], SUEDE)
    details(lambda made, look, pattern=None, flat=False: put(made[0] + SHIFT, made[1], look, pattern, flat=flat))
    look, away, alone = rays(240, -.12), rays(200, -2), rays(60, -2)
    soups = {"Inside": simple(groups["Inside"], 4500, tree_of(*closed), look),
             "Steering_wheel": simple(groups["Steering_wheel"], 440, None, alone, .004, .03),
             "Card_left": simple(groups["Card_left"], 400, None, away[away[:, 0] < -.1]),
             "Card_right": simple(groups["Card_right"], 400, None, away[away[:, 0] > .1])}
    glass = Soup()
    for path, at, (wide, tall), lean in zip(screen_pictures(OUT), ((-.34, -.548, .862), (0, -.4455, .775)), ((.27, .098), (.240, .136)), (.30, .20)):
        up, back = np.array([0, -math.sin(lean), math.cos(lean)]), np.array([0, math.cos(lean), math.sin(lean)])
        a, b, c, d = (np.array(at) + SHIFT + [i * wide / 2, 0, 0] + up * j * tall / 2 for i, j in ((1, -1), (-1, -1), (-1, 1), (1, 1)))
        p, n = np.array([(a, b, c), (a, c, d)]), np.tile(back, (2, 3, 1))
        if np.dot(np.cross(b - a, c - a), back) < 0:
            p = p[:, ::-1]
        glass.add(p + back * .002, n, RUBBER, DARK)
        o = own_part(p, n, GLOSS)
        screen(o, path)
        high.append(o)
    soups["Screens"] = glass
    material = bpy.data.materials.new(INSIDE)
    material.use_nodes = True
    low = {k: mesh(k, s, material) for k, s in soups.items()}
    unwrap(list(low.values()), lambda name, c: 3 if name == "Screens" else 1.6 if name == "Steering_wheel" else 1.5 if c[:, 1].mean() < -.25 and c[:, 2].mean() > .55 and c[:, 2].mean() < .95
           else .5 if c[:, 2].mean() < .30 or c[:, 2].mean() > 1.05 else 1)
    pictures(bake(list(low.values()), high, material, size, quick=quick), OUT, NAME)
    for o in [o for o in bpy.data.objects if o not in low.values()]:
        bpy.data.objects.remove(o)
    attach(os.path.join(OUT, NAME + "_lod0.glb"), low, rim.tolist())


if ONLY in ("", "outside"):
    outside()
if ONLY != "outside":
    inside(*((1024, True) if ONLY == "quick" else ()))
