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
import bmesh  # noqa: E402  (only there after bpy)

SOURCE, OUT = sys.argv[1:3]
ONLY = sys.argv[3] if len(sys.argv) > 3 else ""                              # "outside" or "inside" to make one half
NAME = "car_roadster"
# y, height and radius of the wheel, x of its middle, half its width
FRONT, REAR = (-1.345, .325, .325, .865, .125), (1.355, .345, .345, .857, .155)
RIM_Y, RIM_Z, RIM_X, RIM_R = 1.355, .345, .857, .297                    # the rear left rim, used for all four wheels
#         body half, rim, tyre sides, corners sharper than this stay sharp, cabin half
# how deep the dark parts under the panels are pushed, door skin, door window and mirror
# The cabin numbers are for the medium version. The close one gets the full inside from inside.py
LEVELS = [(3050, 880, 26, 40, 480, .006, 330, 230), (2200, 380, 18, 50, 200, .015, 150, 120), (1330, 170, 12, 80, 0, .03, 60, 60)]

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
MIRROR = ("102_41", "mirror_l_315", "mirror_r_319")
HINGE = (.90, -.86, .66)                                            # the doors open upwards around their front end
WIPERS = ("161_266", "162_264", "163_272", "164_274", "165_270")
TAN, GREY = (.24, .11, .04), (.035, .034, .036)
CABIN = {"54.004": TAN, "zxadea": TAN, "54_142": GREY, "52_138": GREY, "54.002": GREY, "54.006": GREY, "obj001_323": GREY,
         "Interior 5.007": GREY, "53_140": GREY}


def match(name, table):
    return next((k for k in table if name.startswith(k)), None)


def underside(sides, cabin):
    s = box((-.56, -2.05, .12), (.56, -1.32, .46)).join(box((-.56, .52, .12), (.56, 1.95, .46)), box((-.90, -.88, .10), (.90, .90, .13)),
                                                        box((-.68, .62, .46), (.68, 1.90, .74)), box((-.5, .52, .46), (.5, .64, .95)))
    if not cabin:                                       # closed windows: something dark behind every small gap
        s.join(box((-.80, -.88, .13), (.80, .60, .46)), box((-.5, -.3, .4), (.5, .55, .95)))
    axles = [(y, z, r, .55, x + .125) for y, z, r, x, _ in (FRONT, REAR)]
    return s.join(arches(axles, sides))


def of_door(name, lo, hi):
    """Which loose pieces swing with the left door: its skin, window and mirror outside, its panel inside."""
    if name.startswith(MIRROR):
        return True
    if name.startswith("68_21"):
        return abs(lo[1] + .98) < .03 and abs(hi[1] - .35) < .03
    if name.startswith("120_49"):
        return abs(lo[1] + .79) < .03 and abs(hi[1] - .20) < .03
    return not match(name, PARTS) and lo[0] > .64 and hi[1] < .16 and lo[1] > -.95 and hi[2] < .92


def in_cabin(name, lo, hi):
    """Small dark bits of the inside that belong to outside parts."""
    return PARTS[match(name, PARTS)][0] == RUBBER and lo[1] > -1.05 and hi[1] < .5 and lo[2] > .15 and hi[2] < .95


def behind_door(name, lo, hi):
    """The dark sheet behind the door gap would close the open door. The door has its own edge instead."""
    return name.startswith("73.002") and lo[1] < -1.1 and hi[2] < .85


def outside():
    source = [p for p in load(SOURCE) if not match(p[0], CLEAR)]
    inside = underside(8, True).p
    shell = tree_of(*inside, *[p for name, m, p, _ in source if (match(name, PARTS) or match(name, CABIN) or match(name, WIPERS)
                                                                or "tyre" in name) and PARTS.get(match(name, PARTS), "?")[0] != GLASS])
    look = rays(70, -.15)
    body, far, under, skin, trim, wipers, rim, cabin, cards, steering, spokes, lining = (Soup() for _ in range(12))
    for name, material, p, n in source:
        if match(name, PARTS):
            hp, hn = half(p, n)
            want = PARTS[match(name, PARTS)]
            for g, lo, hi in pieces(hp) if len(hp) else ():
                if behind_door(name, lo, hi) or in_cabin(name, lo, hi):
                    continue
                if name.startswith(("Roof 6.013", "Roof 6.003")):
                    lining.add(hp[g][:, ::-1] - [0, 0, .012], -hn[g][:, ::-1], RUBBER, DARK)       # the inner side of the roof
                shown = seen(hp[g], hn[g], shell, look)
                if not len(shown[0]):
                    continue
                if name.startswith("31124"):           # the plate lies in the paint, so lift it out
                    shown = shown[0] + [0, .012, 0], shown[1]
                if name.startswith(UNDER):
                    under.add(*shown, *want)
                elif of_door(name, lo, hi):
                    (skin if want[0] == METAL and not name.startswith(MIRROR) else trim).add(*shown, *want)
                else:
                    body.add(*shown, *want)
                    if not name.startswith(FAR_SKIPS):
                        far.add(*shown, *want)
        elif match(name, CABIN):
            p, n = half(p, n)
            fewer = simplify(Soup().add(p, n, RUBBER, CABIN[match(name, CABIN)]), 6000)    # some seats have 50,000 triangles
            p, n = seen(np.concatenate(fewer.p), np.concatenate(fewer.n), shell, look)
            for g, lo, hi in pieces(p):
                (cards if of_door(name, lo, hi) else cabin).add(p[g], n[g], RUBBER, CABIN[match(name, CABIN)])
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
    for lod, (body_target, rim_target, sides, sharp, cabin_target, deep, skin_target, trim_target) in enumerate(LEVELS):
        shell = Soup().join(far if lod else body, pushed(under, deep))
        whole = both(simplify(smooth(shell, sharp), body_target))
        whole.join(underside(max(5, sides // 3), cabin_target > 0))
        if lod < 2:
            whole.join(rough(wipers, 120 if lod == 0 else 60, .008 if lod == 0 else .015))
        flat = simplify(smooth(skin, sharp), skin_target)
        door = Soup().join(flat, simplify(smooth(trim, sharp), trim_target), edging(flat, .09))
        back = simplify(flat, 40)                       # closes the door behind its panel
        door.add(np.concatenate(back.p)[:, ::-1] - [.06, 0, 0], -np.concatenate(back.n)[:, ::-1], RUBBER, DARK)
        whole.join(both(edging(flat, .17, 1.006, False)))
        if lod == 0:
            whole.join(both(rough(lining, 120, .003)))
        if lod == 1:
            whole.join(both(rough(cabin, cabin_target, .04)))
            door.join(rough(cards, 60, .04))
        if lod == 2:
            for k in whole.m + door.m:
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
        if lod == 1:
            turning = simplify(smooth(steering, 80), cabin_target // 4).join(rough(spokes, cabin_target // 6, .025)), middle(steering)
        save(OUT, NAME, lod, whole, wheels, turning, shift, 1, (door, HINGE))



STEERING = ("51_235", "199_", "198_", "203_", "204_", "202_", "201_", "200_", "195_", "197_")
LOGOS = ("327_255",)
INSIDE_PARTS = ("52_138", "54", "zxadea", "55_152", "217_", "obj001", "obj005", "53_140", "60_158", "61_160", "208_", "207_", "57_154", "206_", "205_",
                "211_", "218_", "219_", "zxc123", "230_", "232_", "238_", "231_", "237_", "187_", "212", "213_", "214_", "215_", "216_", "209_", "210_",
                "189_", "59_17", "192_", "193_", "58_156", "Plane00", "arrow_bg", "dash00", "56_337", "hand_brake", "high_beam", "shikuo", "Interior",
                "Glass 6.003", "Glass 6.013", "Roof 6.011", "Roof 6.015", "Roof 6.017", "73.006", "mirror_m", "Chassis 6")


SCREENS = ("58_156", "205_168")                                     # dials, map
COGNAC, CHARCOAL, STITCH = (.27, .115, .042), (.036, .036, .040), (.62, .40, .12)
COLOURS = {  # part: colour, metal, roughness. The rest keeps its own dark pictures
    "zxadea": (COGNAC, 0, .48), "54.002": (COGNAC, 0, .48), "54.004": (CHARCOAL, 0, .55), "54.008": (CHARCOAL, 0, .55),
    "54.006": ((.60, .37, .11), 1, .32), "obj005": (CHARCOAL, 0, .5), "217_": (STITCH, 0, .6), "218_": (STITCH, 0, .6),
    "219_": (STITCH, 0, .6), "211_": (STITCH, 0, .6), "Interior 5.007": ((.028, .028, .031), 0, .8), "Roof 6.01": ((.05, .048, .047), 0, .9),
    "Glass 6.003": ((.05, .048, .047), 0, .9), "53_140": ((.022, .022, .024), 0, .95), "198_": ((.60, .37, .11), 1, .3),
}


# The maker's name on the dashboard, twice: part and the box it is in
SCRIPT = {"61_160": ((.25, -2, 0), (2, 2, 2)), "217_": ((.23, -.73, .63), (.40, -.68, .68))}


# In the leather below it the name is pressed in, so that piece is made flat again
PRESSED, PRESSED_LOW, PRESSED_HIGH = "54.002", (.225, -.76, .632), (.40, -.66, .678)


def flatten(p, n):
    """Moves the corners in that box onto the smooth surface around them."""
    q, m = p.reshape(-1, 3).copy(), n.reshape(-1, 3).copy()
    low, high = np.array(PRESSED_LOW), np.array(PRESSED_HIGH)
    box = ((q > low) & (q < high)).all(1)
    around = ((q > low - (.03, 0, .012)) & (q < high + (.03, 0, .012))).all(1) & ~box & (m[:, 1] > .3)
    terms = lambda x, z: np.stack([np.ones_like(x), x, z, x * x, x * z, z * z], -1)
    k = np.linalg.lstsq(terms(q[around, 0], q[around, 2]), q[around, 1], rcond=None)[0]
    y = terms(q[:, 0], q[:, 2]) @ k
    box &= np.abs(q[:, 1] - y) < .02
    x, z = q[box, 0], q[box, 2]
    flat_ = np.stack([-(k[1] + 2 * k[3] * x + k[4] * z), np.ones_like(x), -(k[2] + k[4] * x + 2 * k[5] * z)], -1)
    q[box, 1], m[box] = y[box], flat_ / np.linalg.norm(flat_, axis=1, keepdims=True)
    return q.reshape(p.shape), m.reshape(n.shape)


def cut(o, low, high):
    b = bmesh.new()
    b.from_mesh(o.data)
    gone = [f for f in b.faces if all(low[i] < v < high[i] for i, v in enumerate(f.calc_center_median()))]
    bmesh.ops.delete(b, geom=gone, context="FACES")
    b.to_mesh(o.data)
    b.free()


def inside(size=2048, quick=False):
    from inside import INSIDE, attach, bake, flat, mesh, pictures, screen, screen_pictures, simple, unwrap
    shift = np.array([0, -(FRONT[0] + REAR[0]) / 2, 0])
    source = [(name, m, (p * [-1, 1, 1])[:, ::-1] + shift, (n * [-1, 1, 1])[:, ::-1]) for name, m, p, n in load(SOURCE)]    # driver on the right
    groups = {"Inside": [], "Card_left": [], "Card_right": [], "Steering_wheel": []}
    glass = Soup()
    closed = []                                         # what blocks the view with both doors open
    for name, _, p, n in source:
        if match(name, SCRIPT):
            low, high = SCRIPT[match(name, SCRIPT)]
            stays = ~((p.mean(1) > low) & (p.mean(1) < high)).all(1)
            p, n = p[stays], n[stays]
        if name.startswith(PRESSED):
            p, n = flatten(p, n)
        if name.startswith(STEERING):
            groups["Steering_wheel"].append((p, n))
        elif name.startswith(SCREENS):
            glass.add(p + n * .003, n, RUBBER, DARK)
        elif match(name, INSIDE_PARTS):
            closed.append(p)
            for g, lo, hi in pieces(p):
                side = 1 if lo[0] + hi[0] > 0 else -1
                a, b = sorted((lo[0] * side, hi[0] * side))
                door = of_door(name, (a, lo[1] - shift[1], lo[2]), (b, hi[1] - shift[1], hi[2]))
                groups[("Card_left" if side > 0 else "Card_right") if door else "Inside"].append((p[g], n[g]))
        elif match(name, PARTS) and PARTS[match(name, PARTS)][0] != GLASS:
            for g, lo, hi in pieces(p):
                side = 1 if lo[0] + hi[0] > 0 else -1
                a, b = sorted((lo[0] * side, hi[0] * side))
                at = (name, (a, lo[1] - shift[1], lo[2]), (b, hi[1] - shift[1], hi[2]))
                if not of_door(*at) and not behind_door(*at):
                    closed.append(p[g])
    look = rays(240, -.12)
    shell, alone = tree_of(*closed), rays(60, -2)
    rim = Soup().add(*next(((p * [-1, 1, 1])[:, ::-1] * [-1, 1, 1], n) for name, _, p, n in source if name.startswith("51_235")), RUBBER, DARK)
    away = rays(200, -2)
    soups = {"Inside": simple(groups["Inside"], 4700, shell, look),
             "Steering_wheel": simple(groups["Steering_wheel"], 560, None, alone, .004, .03),
             "Card_left": simple(groups["Card_left"], 420, None, away[away[:, 0] < -.1]),
             "Card_right": simple(groups["Card_right"], 420, None, away[away[:, 0] > .1])}
    soups["Screens"] = glass
    dials, road = screen_pictures(OUT)
    high = []
    for o in list(bpy.data.objects):
        if o.type != "MESH" or not match(o.parent.parent.name, STEERING + INSIDE_PARTS) or o.parent.parent.name.startswith(LOGOS):
            continue
        name = o.parent.parent.name
        m = Matrix.Translation(shift) @ Matrix.Diagonal((-1, 1, 1, 1)) @ o.matrix_world
        o.parent = None
        o.matrix_world = Matrix()
        o.data.transform(m)
        o.data.flip_normals()
        look = match(name, COLOURS)
        if look:
            o.data.materials[0] = flat(name, *COLOURS[look], like=o.data.materials[0])
        if name.startswith(SCREENS):
            screen(o, dials if name.startswith(SCREENS[0]) else road)
        if name.startswith(PRESSED):
            me = o.data
            corner = np.array([l.vertex_index for l in me.loops])
            at = np.array([v.co[:] for v in me.vertices])
            flat_at, turned = flatten(at[corner], np.array([l.vector[:] for l in me.corner_normals]))
            at[corner] = flat_at
            me.vertices.foreach_set("co", at.astype(np.float32).reshape(-1))
            me.normals_split_custom_set(turned.tolist())
        if match(name, SCRIPT):
            cut(o, *SCRIPT[match(name, SCRIPT)])
        high.append(o)
    for o in list(bpy.data.objects):
        if o not in high:
            bpy.data.objects.remove(o)
    material = bpy.data.materials.new(INSIDE)
    material.use_nodes = True
    low = {k: mesh(k, s, material) for k, s in soups.items()}
    unwrap(list(low.values()), lambda name, c: 4 if name == "Screens" else 1.7 if name == "Steering_wheel" else 1.5 if c[:, 1].mean() < -.45 and c[:, 2].mean() > .5 else
           1.5 if abs(c[:, 0]).mean() < .16 and c[:, 1].mean() < 0 else .6 if c[:, 2].mean() < .25 or c[:, 2].mean() > .97 else 1)
    pictures(bake(list(low.values()), high, material, size, quick=quick), OUT, NAME, lambda c: c * 1.25 + .010)
    for o in [o for o in bpy.data.objects if o not in low.values()]:
        bpy.data.objects.remove(o)
    attach(os.path.join(OUT, NAME + "_lod0.glb"), low, middle(rim).tolist())


if ONLY in ("", "outside"):
    outside()
if ONLY != "outside":
    inside(*((1024, True) if ONLY == "quick" else ()))
