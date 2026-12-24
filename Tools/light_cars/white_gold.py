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
ONLY = sys.argv[3] if len(sys.argv) > 3 else ""                              # "outside" or "inside" to make one half
NAME = "car_white_gold"
SCALE = .91                                         # the source is 5 m long, a real car of this kind 4.55 m
FRONT_Y, REAR_Y, AXLE_X, AXLE_Z = -1.311, 1.635, .8855, .4135
GROUND = AXLE_Z - .385
SHIFT = np.array([0, -(FRONT_Y + REAR_Y) / 2, -GROUND])
#         body half, rim, tyre sides, wipers, corners sharper than this stay sharp, cabin half, door skin, door window and mirror
# The cabin numbers are for the medium version. The close one gets the full inside from inside.py
# The far version has dark solid windows and no cabin, because nobody can see in from there
LEVELS = [(2950, 820, 26, 110, 40, 400, 480, 240), (1650, 380, 18, 60, 60, 150, 200, 120), (1330, 90, 12, 0, 80, 0, 100, 60)]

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


# The source has the door and the side of the car in one piece, so the door is cut out along two slanted lines
FRONT_CUT, REAR_CUT = ((0, -1, -.18), .80 - .23 * .18), ((0, 1, -.25), .28 - .23 * .25)
HINGE = (.96, -.80, .74)                                            # the doors open up and outwards around their front end
SKIN = ("side-doors-out_21", "side-doors-intake_27")
DOOR = SKIN + ("side-doors-top_23", "side-door-frame-front_32", "windows-side-glass_31", "rearview-mirror-base_42", "rearview-mirror_43")


def door_and_rest(name, p, n):
    """Cuts a part into what swings with the door and what stays."""
    if not match(name, DOOR):
        return (p[:0], n[:0]), (p, n)
    near, rest = split(p, n, *REAR_CUT)
    if not match(name, SKIN):
        return near, rest
    near, front = split(*near, *FRONT_CUT)
    return near, tuple(np.concatenate(a) for a in zip(rest, front))


def underside(sides, cabin):
    s = box((-.60, -2.0, .19), (.60, -1.42, .60)).join(box((-.60, .95, .19), (.60, 1.95, .60)), box((-.93, -.82, .17), (.93, 1.12, .215)),
                                                       box((-.45, .95, .6), (.45, 2.0, .86)))
    if not cabin:                                      # closed windows: something dark behind every small gap
        s.join(box((-.84, -.82, .2), (.84, 1.0, .56)), box((-.5, -.3, .56), (.5, .78, 1.15)))
    return s.join(arches([(FRONT_Y, AXLE_Z, .392, .58, .985), (REAR_Y, AXLE_Z, .405, .58, .985)], sides))


def outside():
    source = load(SOURCE)
    everything = tree_of(*[p for *_, p, _ in source])
    look = rays(110, -.15)
    body, far, skin, trim, wipers, rim, cabin, steering, spokes, lining = (Soup() for _ in range(10))
    lid = tree_of(*underside(8, True).p, *[p for name, m, p, _ in source if not is_glass(name, m)])
    for name, material, p, n in source:
        k = match(name, PARTS)
        g = match(name, GRILLES)
        if k:
            want = PARTS[k] if isinstance(PARTS[k], tuple) else PARTS[k][material]
            hp, hn = half(p, n)
            door, rest = door_and_rest(name, hp, hn)
            if len(door[0]):
                (skin if match(name, SKIN) else trim).add(*seen(*door, everything, look), *want)
            shown = seen(*rest, everything, look)
            if len(shown[0]):
                body.add(*shown, *want)
            if want[0] != GLASS:                       # the inner side of pillars and roof
                q, k = rest
                near = (q[..., 2].max(1) > .75) & (q[..., 1].mean(1) > -1.2) & (q[..., 1].mean(1) < .7) if len(q) else np.zeros(0, bool)
                if near.any():
                    lining.add(*seen(q[near], k[near], lid, look, (-1,)), RUBBER, (.035, .034, .036))
            if len(shown[0]) and not name.startswith(FAR_SKIPS):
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

    for lod, (body_target, rim_target, sides, wiper_target, sharp, cabin_target, skin_target, trim_target) in enumerate(LEVELS):
        one = simplify(smooth(far if lod == 2 else body, sharp), body_target)
        whole = both(one).join(simplify(smooth(wipers, sharp), wiper_target), underside(max(5, sides // 3), cabin_target > 0))
        flat = simplify(smooth(skin, sharp), skin_target)
        door = Soup().join(flat, simplify(smooth(trim, sharp), trim_target), edging(flat, .08))
        back = simplify(flat, 40)                       # closes the door behind its panel
        door.add(np.concatenate(back.p)[:, ::-1] - [.05, 0, 0], -np.concatenate(back.n)[:, ::-1], RUBBER, DARK)
        hole = edging(flat, .12, 1.006, False)          # only around the outside, not between the panels of the door
        for i, p in enumerate(hole.p):
            at = p.mean(1)
            stays = (at[:, 2] < .30) | np.any([np.abs(at @ np.array(normal) - offset) < .04 for normal, offset in (FRONT_CUT, REAR_CUT)], axis=0)
            hole.p[i], hole.n[i], hole.m[i], hole.c[i] = p[stays], hole.n[i][stays], hole.m[i][stays], hole.c[i][stays]
        whole.join(both(hole))
        if lod == 0:
            whole.join(both(simplify(lining, 120)))
        if lod == 1:
            whole.join(both(simplify(smooth(cabin, 50), cabin_target)))
        if lod == 2:
            for k in whole.m + door.m:
                k[k == MATERIALS.index(GLASS)] = MATERIALS.index(PAINT)
        tyre = [(.118, .305), (.137, .325), (.144, .350), (.128, .378), (.10, .385), (-.10, .385), (-.132, .375), (-.145, .345), (-.13, .30)]
        if sides < 16:
            tyre = [(.125, .305), (.143, .348), (.11, .385), (-.11, .385), (-.14, .33)]
        made = wheel(smooth(rim, sharp), rim_target, sides, tyre)
        wheels = [(f"Wheel_{end}_{hand}", made, x, (x * AXLE_X, y, AXLE_Z))
                  for end, y in (("front", FRONT_Y), ("rear", REAR_Y)) for hand, x in (("left", 1), ("right", -1))]
        turning = None
        if lod == 1:
            turning = simplify(smooth(steering, 80), cabin_target // 4).join(simplify(smooth(spokes, 80), cabin_target // 6)), middle(steering)
        save(OUT, NAME, lod, whole, wheels, turning, SHIFT, SCALE, (door, HINGE))



CREAM, CHARCOAL, GLOSS = ((.56, .50, .41), 0, .5), ((.032, .032, .035), 0, .6), ((.008, .008, .010), 0, .12)
BRASS, CARPET, SUEDE = ((.72, .45, .13), 1, .26), ((.024, .024, .027), 0, .95), ((.075, .071, .066), 0, .9)
SOURCE_PARTS = {"interior_5": CHARCOAL, "seats-front_6": CHARCOAL, "dashboard_4": CHARCOAL, "windows-side-frame_46": SUEDE}
STEERING = {"steering-wheel-rim_3": CHARCOAL, "steering-wheel-cube_2": GLOSS, "steering-wheel-axis_0": BRASS, "steering-wheel-base-axis_1": BRASS}


def details(add):
    """What the source does not have. Game metres: right-hand drive, so the driver sits at -X, and -Y is the front."""
    from inside import block, bar, disc, wedge
    # Dashboard: a soft cream band with gold lines above and below, and four air vents
    for x, wide in ((.44, .62), (-.44, .62)):
        add(block((x, -.752, .605), (wide, .05, .085), .02), CREAM)
        add(block((x, -.752, .656), (wide, .06, .007), .002), BRASS)
        add(block((x, -.757, .553), (wide, .05, .006), .002), BRASS)
    for x in (-.68, -.185, .185, .68):
        add(block((x, -.772, .693), (.13, .05, .052), .008), BRASS)
        add(block((x, -.752, .693), (.118, .02, .042), .004), GLOSS)
        for i in range(4):
            add(block((x, -.741, .678 + i * .010), (.112, .012, .0035), .001), CHARCOAL)
        add(block((x, -.737, .693), (.006, .012, .038), .001), BRASS)
    # Middle console, from the dashboard down between the seats
    add(wedge([(-.76, .655), (-.70, .655), (-.60, .585), (-.44, .445), (-.30, .405), (-.12, .405), (-.12, .24), (-.76, .24)], .108, .014), CHARCOAL)
    add(wedge([(-.705, .662), (-.69, .662), (-.595, .592), (-.44, .455), (-.30, .413), (-.13, .413), (-.13, .395), (-.30, .395), (-.44, .435), (-.60, .57), (-.705, .64)], .088, .004), GLOSS)
    for x in (-.107, .107):
        add(bar([(x, -.70, .655), (x, -.60, .588), (x, -.44, .448), (x, -.30, .408), (x, -.12, .408)], .004), BRASS)
    add(block((0, .03, .385), (.20, .30, .075), .03), CREAM)                     # armrest
    add(block((0, .03, .345), (.205, .305, .008), .003), BRASS)
    slope = math.atan2(.445 - .585, -.44 + .60)
    for i in range(5):                                                           # buttons on the slope
        for y in (-.575, -.545):
            add(block((-.056 + i * .028, y, .589 + (y + .60) * math.tan(slope) + .004), (.022, .020, .006), .002, slope), CHARCOAL)
    for x in (-.05, .05):                                                        # two round knobs
        add(disc((x, -.495, .505), .021, .018, slope), BRASS)
        add(disc((x, -.494, .507), .016, .020, slope), GLOSS)
    add(disc((0, -.495, .503), .017, .012, slope), BRASS)
    add(disc((0, -.495, .505), .013, .013, slope), ((.60, .02, .015), 0, .3))    # start button
    add(block((0, -.375, .425), (.075, .085, .012), .005, -.25), BRASS)          # gear lever
    add(block((0, -.375, .455), (.034, .040, .075), .013, -.25), CHARCOAL)
    add(block((0, -.383, .492), (.036, .044, .010), .004, -.25), BRASS)
    for y in (-.255, -.175):                                                     # cup holders
        add(disc((0, y, .412), .038, .006, 0), BRASS)
        add(disc((0, y, .4135), .033, .006, 0), CARPET)
    # Screens stand in thin gold frames
    add(block((0, -.735, .735), (.262, .020, .162), .009, 0, .20), BRASS)
    add(block((0, -.7265, .735), (.252, .010, .152), .005, 0, .20), GLOSS)
    # Door panels: quilted cream middle, armrest, gold handle, speaker, trim line
    for s in (-1, 1):
        x = s * .783
        add(block((x, -.21, .60), (.022, .74, .135), .010), CREAM, "door quilt")
        add(block((x, -.21, .677), (.030, .78, .007), .002), BRASS)
        add(block((x - s * .028, -.23, .495), (.075, .56, .052), .020), CREAM)
        add(block((x - s * .028, -.23, .463), (.078, .57, .007), .002), BRASS)
        add(bar([(x - s * .012, -.50, .575), (x - s * .045, -.48, .582), (x - s * .045, -.37, .590), (x - s * .012, -.35, .592)], .008), BRASS)
        add(block((x - s * .05, -.41, .523), (.045, .11, .008), .003), GLOSS)    # window switches
        for i in range(3):
            add(block((x - s * .05, -.44 + i * .03, .528), (.026, .018, .006), .002), CHARCOAL)
        for at, r in (((x - s * .002, -.60, .36), .082),):
            add(disc(at, r, .016, 0, math.pi / 2), BRASS)
            add(disc((at[0] - s * .003, *at[1:]), r - .007, .016, 0, math.pi / 2), CHARCOAL, "holes")
        add(block((x - s * .012, -.14, .335), (.035, .52, .09), .012), CHARCOAL)  # pocket
        add(block((x - s * .012, -.14, .382), (.038, .525, .005), .002), BRASS)
        # Floor mat with a gold edge, sill plate, seat belt
        add(block((s * .43, -.60, .214), (.50, .40, .012), .005), BRASS)
        add(block((s * .43, -.60, .217), (.485, .385, .012), .004), CARPET)
        add(block((s * .735, .285, .60), (.030, .05, .75), .012), SUEDE)
        add(bar([(s * .712, .25, .94), (s * .708, .24, .70), (s * .700, .21, .45), (s * .690, .16, .26)], .021, .15), ((.42, .27, .08), 0, .7))
        add(block((s * .712, .245, .945), (.028, .05, .05), .008), BRASS)
        add(block((s * .345, -.385, 1.045), (.30, .13, .014), .006, .16), SUEDE)  # sun visor
    for x, wide in ((-.245, .05), (-.375, .085)):                                # gas and brake
        add(block((x, -.835, .335), (wide, .014, .115), .005, 0, -.45), ((.55, .55, .57), 1, .3))
        for i in range(4):
            add(block((x, -.826, .300 + i * .022), (wide - .014, .010, .007), .002, 0, -.45), CHARCOAL)
        add(bar([(x, -.845, .36), (x, -.875, .47)], .007), CHARCOAL)
    add(block((0, -.515, 1.045), (.205, .030, .058), .013, 0, -.15), CHARCOAL)   # mirror
    add(block((0, -.499, 1.044), (.188, .004, .044), .002, 0, -.15), ((.75, .78, .82), 1, .04))
    add(bar([(0, -.52, 1.06), (0, -.55, 1.105)], .008), CHARCOAL)


def inside(size=2048, quick=False):
    from inside import (INSIDE, attach, bake, flat, mesh, own_part, pictures, screen, screen_pictures, simple, unwrap)
    source = [(name, (((p * [-1, 1, 1])[:, ::-1]) + SHIFT) * SCALE, (n * [-1, 1, 1])[:, ::-1]) for name, _, p, n in load(SOURCE)]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    groups = {"Inside": [], "Card_left": [], "Card_right": [], "Steering_wheel": []}
    closed, high = [], []
    front, rear = [(np.array(normal, float), (offset + np.dot(normal, SHIFT)) * SCALE) for normal, offset in (FRONT_CUT, REAR_CUT)]

    def put(p, n, look, pattern=None, key=None):
        """Sorts by door side, and keeps a detailed copy for the pictures."""
        high.append(own_part(p, n, look, pattern))
        todo = [(p, n)]
        if key is None:
            todo = []
            for side, k in ((1, "Card_left"), (-1, "Card_right")):
                on, off = split(p, n, (-side, 0, 0), -.62)                       # the walls beside the seats, between the door lines
                for normal, offset in (front, rear, (np.array((0, 0, -1.)), -.29), (np.array((0, 0, 1.)), .86)):
                    on, more = split(*on, normal, offset)
                    off = [np.concatenate(a) for a in zip(off, more)]
                if len(on[0]):
                    groups[k].append(on)
                p, n = off
            key = "Inside"
            todo = [(p, n)]
        for p, n in todo:
            if len(p):
                groups[key].append((p, n))
                if key == "Inside":
                    closed.append(p)

    for name, p, n in source:
        if match(name, STEERING):
            put(p, n, STEERING[match(name, STEERING)], None, "Steering_wheel")
        elif match(name, SOURCE_PARTS):
            look = SOURCE_PARTS[match(name, SOURCE_PARTS)]
            if name.startswith("seats"):                                         # cream middle, dark sides
                for side in (-1, 1):
                    soft, rest = split(p, n, (0, 0, 1), .80)
                    outer = [rest]
                    for normal, offset in (((side, 0, 0), .541), ((-side, 0, 0), -.241)):
                        soft, more = split(*soft, normal, offset)
                        outer.append(more)
                    put(*soft, CREAM, "quilt", "Inside")
                    p, n = (np.concatenate(a) for a in zip(*outer))
                put(p, n, look, None, "Inside")
            else:
                put(p, n, look, None, None if name.startswith("interior") else "Inside")
        elif match(name, PARTS) and not name.startswith(("windows-side-glass", "windows-rear", "windshield")):
            door, rest = door_and_rest(name, p, n) if match(name, DOOR) else ((), (p, n))
            closed.append(rest[0])
            if name.startswith("roof"):                                          # soft lining under the roof
                low = rest[0] - rest[1] * .016
                keep = low[..., 1].max(1) < .75
                put(low[keep][:, ::-1], -rest[1][keep][:, ::-1], SUEDE, None, "Inside")
    details(lambda made, look, pattern=None: put(*made, look, pattern))
    rim = Soup().add(*next((p, n) for name, p, n in source if name.startswith("steering-wheel-rim_3")), RUBBER, DARK)
    look, away, alone = rays(240, -.12), rays(200, -2), rays(60, -2)
    soups = {"Inside": simple(groups["Inside"], 4500, tree_of(*closed), look),
             "Steering_wheel": simple(groups["Steering_wheel"], 480, None, alone, .004, .03),
             "Card_left": simple(groups["Card_left"], 400, None, away[away[:, 0] < -.1]),
             "Card_right": simple(groups["Card_right"], 400, None, away[away[:, 0] > .1])}
    glass = Soup()
    for path, (x, y, z), (wide, tall), lean in zip(screen_pictures(OUT), ((-.394, -.842, .762), (0, -.7205, .735)), ((.29, .105), (.240, .140)), (.12, .20)):
        up, back = np.array([0, -math.sin(lean), math.cos(lean)]), np.array([0, math.cos(lean), math.sin(lean)])
        a, b, c, d = (np.array([x, y, z]) + [i * wide / 2, 0, 0] + up * j * tall / 2 for i, j in ((1, -1), (-1, -1), (-1, 1), (1, 1)))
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
    unwrap(list(low.values()), lambda name, c: 3 if name == "Screens" else 1.6 if name == "Steering_wheel" else 1.4 if c[:, 1].mean() < -.45 and c[:, 2].mean() > .5 else
           1.5 if abs(c[:, 0]).mean() < .13 and c[:, 1].mean() < .2 and c[:, 2].mean() < .9 else .5 if c[:, 2].mean() < .24 or c[:, 2].mean() > 1 else 1)
    pictures(bake(list(low.values()), high, material, size, quick=quick), OUT, NAME)
    for o in [o for o in bpy.data.objects if o not in low.values()]:
        bpy.data.objects.remove(o)
    attach(os.path.join(OUT, NAME + "_lod0.glb"), low, middle(rim).tolist())


if ONLY in ("", "outside"):
    outside()
if ONLY != "outside":
    inside(*((1024, True) if ONLY == "quick" else ()))
