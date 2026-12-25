"""The owner's super bike, made light: under 18,000 triangles close up (task G51 in CHATGPT_TASKS.md).

Usage: python -I Tools/light_bikes/bike_super.py SCENE.gltf OUT_DIR [quick]
Needs the same packages as Tools/light_cars/many.py, whose helpers it uses.
The result is for test versions only and stays out of the public repository (Art/Private/bike_super).

Places in this file are in the source's own units: front is -X, right is +Y, up is Z, the bike's middle is y = MID.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "light_cars"))
import common  # noqa: E402
import inside as ins  # noqa: E402
import many  # noqa: E402
from common import *  # noqa: E402,F403
from many import Part, high_mesh, joined, lighter, low_mesh, shape_only, tidy, unwrap, visible, widen  # noqa: E402

BIKE, GLASS_ = "Bike_super", "Bike_super_glass"
MID, SCALE, FRONT, REAR, GROUND = -.0655, .82, (-.823, .302), (.951, .332), -.0787

# colour (linear), metal, roughness for each source material: our own colours, black pearl, gold and cream, not the maker's
LOOKS = {
    "Vt_Liu.001": ((.010, .010, .014), .30, .16), "Vt_Liu.006": ((.78, .47, .13), 1, .27), "Material.001": ((.66, .39, .11), 1, .30), "Material.002": ((.66, .39, .11), 1, .30),
    "Vt_Liu.005": ((.013, .013, .014), 0, .86), "Vt_Liu.009": ((.42, .42, .43), 1, .34), "Vt_Liu.020": ((.36, .34, .30), 1, .36), "Vt_Liu.013": ((.30, .22, .10), 1, .38),
    "Vt_Liu.002": ((.50, .45, .39), 1, .24), "Vt_Liu": ((.22, .22, .23), 1, .30), "Vt_Liu.003": ((.13, .12, .11), 1, .42), "Vt_Liu.011": ((.17, .17, .175), .9, .52),
    "Vt_Liu.016": ((.014, .014, .015), 0, .55), "Vt_Liu.010": ((.34, .33, .31), 1, .33), "Vt_Liu.007": ((.52, .50, .46), 1, .20), "Vt_Liu.017": ((.012, .012, .012), 0, .6),
    "Vt_Liu.018": ((.10, .10, .10), .6, .5), "Vt_Liu.012": ((.012, .012, .012), 0, .6), "seat": ((.030, .019, .012), 0, .62), "Vt_Liu.021": ((.55, .57, .60), 1, .06),
    "Vt_Liu.008": ((.55, .57, .60), 1, .06), "material_0": ((.010, .012, .018), 0, .15), "lamp": ((.75, .77, .80), 0, .08), "tail": ((.55, .008, .006), 0, .15), "screen": ((.02, .02, .022), 0, .04),
}
# the maker's names are raised letters here: the pictures become smooth in these boxes
NAMES = [((-.32, -1, .95), (.10, 1, 1.20)), ((.60, -1, .90), (1.02, 1, 1.13))]
LACQUER = ("Vt_Liu.001", "seat", "Vt_Liu.021", "Vt_Liu.008", "lamp", "tail", "material_0")


def read(source):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=source)
    bpy.context.view_layer.update()
    out = []
    for o in bpy.data.objects:
        if o.type != "MESH" or o.name.startswith("Icosphere"):
            continue
        m = np.array(o.matrix_world)
        v = np.array([x.co[:] for x in o.data.vertices]) @ m[:3, :3].T + m[:3, 3]
        out.append((o.name, o.data.materials[0].name, v[np.array([f.vertices[:] for f in o.data.polygons])]))
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    return out


def sort_piece(name, material, p, lo, hi):
    """Which part of the bike a loose piece belongs to, and its look."""
    at, size = (lo + hi) / 2, np.linalg.norm(hi - lo)
    if name in ("Object_8", "Object_11", "Object_17"):
        return None, material                           # loose sheets, indicators on the plate holder
    if name == "Object_62" and at[0] > .85:
        return None, material                           # number plate and its holder
    if at[0] > 1.0 and at[2] < .95 and name == "Object_100":
        return None, material
    if at[0] < -.93 and abs(at[1] - MID) < .03 and .85 < at[2] < 1.02 and size < .09:
        return None, material                           # the maker's sign on the nose
    if material == "Vt_Liu.001" and size < .16 and any(np.all(lo > a) and np.all(hi < b) for a, b in NAMES):
        return None, material                           # letters
    if material == "Vt_Liu.015":
        if hi[2] > 1.15:
            return "glass", "screen"
        return "lacquer", "lamp" if at[0] < 0 else "tail"
    if material == "Vt_Liu.019":
        return "lacquer", "lamp" if at[0] < 0 else "tail"
    if name == "Object_100" and at[2] > .8 and 0 < at[0] < .8 and size > .3:
        return "lacquer", "seat"
    if name in ("Object_47", "Object_53", "Object_35"):
        return "wheel_front", material
    if name in ("Object_41", "Object_59", "Object_29"):
        return "wheel_rear", material
    near = hi[0] < -.49 and hi[2] < .90 and abs(at[1] - MID) < .17 and not (lo[2] > .70 and at[0] < -.63) and not (size < .06 and at[2] > .72) and name != "Object_90"
    bars = name in ("Object_76", "Object_78", "Object_70", "Object_72", "Object_74") and at[0] > -.60 and at[2] > .74
    if near or bars or name == "Object_88":
        return "fork", material
    return ("lacquer" if material in LACQUER else "engine"), material


def place(p):
    """From the file to the game: metres, front -Y, right -X, tyres on the ground, the middle between the axles."""
    mid = (FRONT[0] + REAR[0]) / 2
    return np.stack([-(p[..., 1] - MID), p[..., 0] - mid, p[..., 2] - GROUND], -1) * SCALE


def materials():
    for name, (colour, metal, rough) in LOOKS.items():
        if name in bpy.data.materials:
            bpy.data.materials.remove(bpy.data.materials[name])
        m = ins.flat(name, colour, metal, rough)
        tree, b = m.node_tree, ins.shader(m)
        new, link = tree.nodes.new, tree.links.new
        if name not in ("Vt_Liu.001", "Vt_Liu.002"):
            continue
        at, cut = new("ShaderNodeNewGeometry"), new("ShaderNodeSeparateXYZ")
        link(at.outputs["Position"], cut.inputs[0])
        def calc(kind, x, y):
            n = new("ShaderNodeMath")
            n.operation = kind
            for i, v in enumerate((x, y)):
                if isinstance(v, (int, float)):
                    n.inputs[i].default_value = v
                else:
                    link(v, n.inputs[i])
            return n.outputs[0]
        if name == "Vt_Liu.002":                        # heat on the headers: gold, then blue, then clean steel towards the box
            ramp = new("ShaderNodeValToRGB")
            link(calc("DIVIDE", calc("SUBTRACT", cut.outputs[2], .10), .45), ramp.inputs[0])
            for spot, c in ((.15, (.50, .45, .39, 1)), (.45, (.55, .34, .14, 1)), (.68, (.30, .16, .24, 1)), (.85, (.12, .16, .36, 1))):
                ramp.color_ramp.elements.new(spot).color = c
            ramp.color_ramp.elements[0].color = (.5, .45, .39, 1)
            ramp.color_ramp.elements[-1].color = (.16, .20, .34, 1)
            link(ramp.outputs[0], b.inputs["Base Color"])
        else:                                           # two thin lines, cream and gold, rising from the nose to the tail
            height = calc("SUBTRACT", cut.outputs[2], calc("MULTIPLY", cut.outputs[1], .13))
            last = None
            for middle, half, c in ((.800, .0055, (.80, .70, .50, 1)), (.783, .0022, (.78, .47, .13, 1))):
                on = calc("MULTIPLY", calc("COMPARE", height, middle), 1.)
                on.node.inputs[0].links[0].from_node.inputs[2].default_value = half
                mix = new("ShaderNodeMix")
                mix.data_type = "RGBA"
                a, d = [i for i in mix.inputs if i.type == "RGBA"]
                d.default_value = c
                if last is None:
                    a.default_value = (*colour, 1)
                else:
                    link(last, a)
                link(on, mix.inputs[0])
                last = next(o for o in mix.outputs if o.type == "RGBA")
            link(last, b.inputs["Base Color"])


def smooth_names(found, low, size):
    """Bakes where every point of the picture lies in space, and takes the raised letters out of the pictures there."""
    m = bpy.data.materials[BIKE]
    tree = m.node_tree
    out = next(n for n in tree.nodes if n.type == "OUTPUT_MATERIAL")
    back = out.inputs[0].links[0].from_socket
    at, light, picture = tree.nodes.new("ShaderNodeNewGeometry"), tree.nodes.new("ShaderNodeEmission"), tree.nodes.new("ShaderNodeTexImage")
    tree.links.new(at.outputs["Position"], light.inputs[0])
    tree.links.new(light.outputs[0], out.inputs[0])
    image = bpy.data.images.new("where", size, size, alpha=True, float_buffer=True)
    image.colorspace_settings.name = "Non-Color"
    picture.image = image
    tree.nodes.active = picture
    for o in low:
        o.hide_render = False
    ins.only(low)
    bpy.context.scene.cycles.samples = 1
    bpy.ops.object.bake(type="EMIT", use_selected_to_active=False, use_clear=True)
    a = np.empty(size * size * 4, np.float32)
    image.pixels.foreach_get(a)
    a = a.reshape(size, size, 4)[::-1]
    tree.links.new(back, out.inputs[0])
    for n in (at, light, picture):
        tree.nodes.remove(n)
    lacquer = found["colour"].max(-1) < .06
    for lo, hi in NAMES:
        c = place(np.array([lo, hi], float))
        lo, hi = c.min(0), c.max(0)
        k = np.all((a[..., :3] > lo) & (a[..., :3] < hi), -1) & (np.abs(a[..., 0]) > .035) & lacquer
        found["normal"][k] = .5, .5, 1
        found["ao"][k] = np.maximum(found["ao"][k], .9)
        print("smoothed", int(k.sum()), "points of the picture where a name was", flush=True)


def main(source, out, quick=False):
    os.makedirs(out, exist_ok=True)
    groups, pegs, grips, tubes, seat = {}, [], [], [], []
    for name, material, p in read(source):
        for g, lo, hi in pieces(p):
            part, look = sort_piece(name, material, p[g], lo, hi)
            if part:
                groups.setdefault(part, []).append((look, p[g]))
            at = (lo + hi) / 2
            if name == "Object_76" and len(p[g]) > 200 and at[1] > .22 and -.45 < at[0] < -.33 and .92 < at[2] < 1.0:
                grips.append((lo, hi))
            if hi[1] > .20 and .25 < at[0] < .55 and .15 < at[2] < .55 and name == "Object_86" and hi[1] - lo[1] > .06:
                pegs.append((name, lo.round(3).tolist(), hi.round(3).tolist()))
            if name == "Object_88" and len(p[g]) == 30 and hi[2] - lo[2] > .3:
                tubes.append(p[g].reshape(-1, 3))
            if part and look == "seat":
                seat.append(p[g])
    print("grip", grips, "\npegs", pegs, "\ntubes", len(tubes), "seat", [(s.min((0, 1)).round(2).tolist(), s.max((0, 1)).round(2).tolist()) for s in seat])
    groups = {k: [(m, place(p)) for m, p in v] for k, v in groups.items()}
    print({k: sum(len(p) for _, p in v) for k, v in groups.items()})
    flat = lambda p: np.repeat(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])[:, None], 3, 1)
    unit = lambda n: n / np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-12)
    solid = tree_of(*[p for k, v in groups.items() if k != "glass" for _, p in v])
    look = rays(110, -.55)

    common.MATERIALS += [BIKE, GLASS_]
    many.KINDS[:] = common.MATERIALS
    finishes()
    for name in (BIKE, GLASS_):
        ins.flat(name, (1, 1, 1))["own"] = True
    share = {"lacquer": 5450, "engine": 6300, "fork": 2350, "wheel_front": 1950, "wheel_rear": 1850, "glass": 160}
    high, low = [], {}
    for k, v in groups.items():
        soup = Soup()
        by = {}
        for m, p in v:
            by.setdefault(m, []).append(p)
        for m, l in by.items():
            p = np.concatenate(l)
            if k.startswith("wheel"):                   # it turns, so it must be right from every side: it hides only itself
                own = tree_of(*[q for _, q in v])
                state = widen(p, visible(p, own, look=rays(110, -1)))
            else:
                state = widen(p, visible(p, solid, look=look))
            q = Part(m, m, p, unit(flat(p)), np.zeros((len(p), 3, 2))).only(state != 0, state == -1)
            if not len(q.p):
                continue
            s = smooth(Soup().add(q.p, q.n, RUBBER, DARK), 40)
            q.n = s.all()[1]
            high.append(Part(m, m, s.all()[0], q.n, q.uv))
            soup.add(s.all()[0], q.n, GLASS_ if k == "glass" else BIKE, (1, 1, 1))
        if os.environ.get("BIKE_CACHE"):
            import pickle
            pickle.dump(soup, open(os.environ["BIKE_CACHE"] + k, "wb"))
        low[k] = tidy(soup, share[k], 42, .06, .006) if k in ("engine", "glass") else shape_only(soup, share[k])
    print("low", {k: s.count() for k, s in low.items()}, sum(s.count() for s in low.values()), flush=True)

    objects = {k: low_mesh(k, s) for k, s in low.items()}
    order = list(objects.values())
    unwrap(order, lambda n, p: {"lacquer": 1.25, "glass": .5}.get(n, 1.), 2048)
    materials()
    size = 512 if quick else 2048
    found = ins.bake(order, high_mesh(high), bpy.data.materials[BIKE], size, .010, quick)
    for o in list(bpy.data.objects):
        if o not in order:
            bpy.data.objects.remove(o)
    smooth_names(found, order, size)
    ins.pictures(found, out, "bike_super")
    for f in os.listdir(out):
        if "_inside_" in f:
            os.replace(os.path.join(out, f), os.path.join(out, f.replace("_inside_", "_")))

    tube = np.concatenate([place(t) for t in tubes])
    side = tube[tube[:, 0] > 0]
    way = np.linalg.svd(side - side.mean(0), full_matrices=False)[2][0]
    way *= np.sign(way[2])
    way = np.array([0, way[1], way[2]]) / np.hypot(way[1], way[2])
    back = np.array([0, way[2], -way[1]])               # the steering axis runs beside the fork, a little behind it
    on = np.array([0, *side.mean(0)[1:]]) + back * .033
    steer = [on + way * ((z - on[2]) / way[2]) for z in (.55, .92)]
    axle = [place(np.array([a[0], MID, a[1]])) for a in (FRONT, REAR)]
    radius = [(objects[k], a) for k, a in (("wheel_front", axle[0]), ("wheel_rear", axle[1]))]
    radius = [float(max(np.linalg.norm(np.array(v.co)[1:] - a[1:]) for v in o.data.vertices)) for o, a in radius]
    unity = lambda p: [round(float(v), 4) for v in (-p[0], p[2], -p[1])]
    top = tree_of(*[place(s) for s in seat]).ray_cast(Vector(place(np.array([.36, MID, 3.]))), Vector((0, 0, -1)))[0]
    grip = place((grips[0][0] + grips[0][1]) / 2)
    peg = max((p for p in pegs), key=lambda p: p[2][1])
    peg = place(np.array([(peg[1][0] + peg[2][0]) / 2, peg[2][1] - .035, (peg[1][2] + peg[2][2]) / 2]))
    places = dict(seat=unity(np.array(top) + [0, 0, .10]), grip=unity(grip), peg=unity(peg), steer_low=unity(steer[0]), steer_high=unity(steer[1]), axle_front=unity(axle[0]), axle_rear=unity(axle[1]),
                  radius_front=round(radius[0], 4), radius_rear=round(radius[1], 4))
    places["seat"][0] = 0
    json.dump(places, open(os.path.join(out, "bike_super.json"), "w"), indent=1)
    print(places)

    final = {"Fairing_and_frame": joined([objects[k] for k in ("lacquer", "engine", "glass")], "Fairing_and_frame"), "Fork_and_bars": joined([objects["fork"]], "Fork_and_bars", steer[1]),
             "Wheel_front": joined([objects["wheel_front"]], "Wheel_front", axle[0]), "Wheel_rear": joined([objects["wheel_rear"]], "Wheel_rear", axle[1])}
    for o in final.values():                            # plain white, the pictures carry the colours
        for a in list(o.data.color_attributes):
            o.data.color_attributes[a.name].name = "Color"
    counts = []
    for lod, goal in enumerate((None, (4600, 900, 750, 700), (1240, 260, 270, 260))):
        some = {}
        for i, (n, o) in enumerate(final.items()):
            some[n] = o if lod == 0 else lighter(o, goal[i], n + "_low")
            some[n].location = o.location
        counts.append(write(some, out, lod))
        if lod:
            for o in some.values():
                bpy.data.objects.remove(o)
    print("DONE", counts)


def write(parts, out, lod):
    for n, o in parts.items():
        o.name = o.data.name = f"{n}_LOD{lod}"
        o.data.validate()
    wheel, fork = parts["Wheel_front"], parts["Fork_and_bars"]
    bpy.context.view_layer.update()
    wheel.parent = fork
    wheel.matrix_parent_inverse = fork.matrix_world.inverted()
    ins.only(list(parts.values()))
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, f"bike_super_lod{lod}.glb"), export_format="GLB", use_selection=True, export_yup=True, export_image_format="NONE", export_tangents=False, export_vertex_color="NONE",
                              export_animations=False)
    if lod == 0:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, "bike_super.blend"), copy=True)
    wheel.parent = None
    wheel.matrix_parent_inverse = Matrix()
    total = {n: many.count(o) for n, o in parts.items()}
    print(f"lod{lod}", sum(total.values()), total, flush=True)
    for n, o in parts.items():
        o.name = o.data.name = n + "_kept"
    return sum(total.values())


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], len(sys.argv) > 3)
