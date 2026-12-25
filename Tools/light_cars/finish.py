"""Finishes a car made by many.py: door numbers, licence, README and the picture for the phone.

Usage: python -I Tools/light_cars/finish.py KEY SOURCE_FOLDER OUT_DIR      (KEY as in CARS in many.py, or bike_super)
"""
import json
import math
import os
import shutil
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from many import CARS, Matrix, Vector, bpy, tree_of  # noqa: E402

# game name, how the doors open, turning axis of the right door as the game counts it (+58 degrees opens), and the outer door handle as (y, z) in the source
UP, OUT_ = "up and outwards", "outwards"
DOORS = {
    "ferrari": ("Bijli", OUT_, (0, -1, .06), (.36, .69)), "tourbillon": ("Samrat", UP, (1, -.35, 0), (.18, .72)), "bolide": ("Cheetah", UP, (1, -.30, 0), (.28, .70)),
    "mc765": ("Angaar", UP, (1, -.35, 0), (.30, .72)), "bmw": ("Badshah", OUT_, (0, -1, 0), (.30, .78)), "maybach": ("Nawab", OUT_, (0, -1, 0), (-.20, .905)),
    "jeep": ("Pahadi", OUT_, (0, -1, 0), (-.33, 1.13)),
}


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    bpy.context.view_layer.update()
    return {o.name: o for o in bpy.data.objects if o.type == "MESH"}


def triangles(o):
    o.data.calc_loop_triangles()
    v = np.array([o.matrix_world @ x.co for x in o.data.vertices])
    return v[np.array([t.vertices[:] for t in o.data.loop_triangles])]


def picture(folder, name, path, view, look, lens, size=(1280, 720)):
    """A picture on a dark ground, with the materials as the game has them."""
    s = bpy.context.scene
    for m in bpy.data.materials:
        b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m.node_tree else None
        if not b:
            continue
        t, kind = m.node_tree, m.name.split(".")[0]
        start = {"Car inside": f"{name}_inside", "Car detail": f"{name}_detail", "Bike_super": name}.get(kind)
        for l in [l for l in t.links if l.to_node == b]:
            t.links.remove(l)
        if start:
            def image(what, space):
                n = t.nodes.new("ShaderNodeTexImage")
                n.image = bpy.data.images.load(os.path.join(folder, f"{start}_{what}.png"))
                n.image.colorspace_settings.name = space
                return n
            t.links.new(image("basecolor", "sRGB").outputs[0], b.inputs["Base Color"])
            cut, normal = t.nodes.new("ShaderNodeSeparateColor"), t.nodes.new("ShaderNodeNormalMap")
            t.links.new(image("orm", "Non-Color").outputs[0], cut.inputs[0])
            t.links.new(cut.outputs[1], b.inputs["Roughness"])
            t.links.new(cut.outputs[2], b.inputs["Metallic"])
            t.links.new(image("normal", "Non-Color").outputs[0], normal.inputs[1])
            t.links.new(normal.outputs[0], b.inputs["Normal"])
        elif "glass" in kind.lower():
            b.inputs["Base Color"].default_value, b.inputs["Alpha"].default_value, b.inputs["Roughness"].default_value = (.3, .4, .46, 1), .16, .03
        else:
            c = t.nodes.new("ShaderNodeVertexColor")
            c.layer_name = "Color"
            t.links.new(c.outputs[0], b.inputs["Base Color"])
            b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = {"Car gloss": (0, .12), "Car gold": (1, .25)}.get(kind, (0, .7))
            b.inputs["Coat Weight"].default_value = kind == "Car gloss"
    w = bpy.data.worlds.new("w")
    s.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (.035, .038, .05, 1)
    ground = bpy.data.meshes.new("ground")
    ground.from_pydata([(-40, -40, 0), (40, -40, 0), (40, 40, 0), (-40, 40, 0)], [], [(0, 1, 2, 3)])
    m = bpy.data.materials.new("ground")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (.012, .012, .015, 1), .32
    ground.materials.append(m)
    s.collection.objects.link(bpy.data.objects.new("ground", ground))
    for at, wide, power, colour in (((0, 0, 4.2), 4.5, 330, (1, .97, .92)), ((-4.5, -3.5, 2.2), 2.5, 260, (1, .93, .82)), ((4, -3, 1.8), 2, 130, (.75, .85, 1)), ((2.5, 5, 2.4), 2.5, 200, (.85, .9, 1))):
        l = bpy.data.lights.new("l", "AREA")
        l.size, l.energy, l.color = wide, power, colour
        o = bpy.data.objects.new("l", l)
        o.location = at
        o.rotation_euler = (Vector((0, 0, .5)) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
        s.collection.objects.link(o)
    c = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    s.collection.objects.link(c)
    c.location, c.data.lens = view, lens
    c.rotation_euler = (Vector(look) - Vector(view)).to_track_quat("-Z", "Y").to_euler()
    s.camera = c
    s.render.engine, s.cycles.samples, s.cycles.use_denoising = "CYCLES", 48, True
    s.cycles.transparent_max_bounces = 12
    s.render.resolution_x, s.render.resolution_y = size
    s.view_settings.view_transform, s.view_settings.exposure = "AgX", .7
    s.render.image_settings.file_format, s.render.filepath = "PNG", path
    bpy.ops.render.render(write_still=True)


def main(key, source, out):
    shutil.copy2(os.path.join(source, "license.txt"), os.path.join(out, "license.txt"))
    if key == "bike_super":
        load(os.path.join(out, "bike_super_lod0.glb"))
        picture(out, key, os.path.join(out, "preview.png"), (-2.1, -2.5, 1.05), (0, -.02, .52), 48)
        return
    car, (title, way, axis, handle) = CARS[key], DOORS[key]
    name = car["name"]
    file = os.path.join(out, name + ".json")
    places = json.load(open(file))
    parts = load(os.path.join(out, name + "_lod0.glb"))
    hinge = np.array(places["hinge_right"])
    shift = -hinge[2] - car["hinge"][1]                 # the source is not centred between its axles
    y, z = handle[0] + shift, handle[1]
    hit = tree_of(triangles(parts["Door_right"])).ray_cast(Vector((-3, y, z)), Vector((1, 0, 0)))[0]
    axis = np.array(axis, float) / np.linalg.norm(axis)
    places.update(title=title, door_axis=[round(float(v), 4) for v in axis], door_angle=58, door_handle=[round(float(v), 4) for v in np.array([-hit[0], z, -y]) - hinge])
    json.dump(places, open(file, "w"), indent=1)
    words = open(os.path.join(source, "license.txt"), encoding="utf-8").read().strip()
    licence = next(l.split(":", 1)[1].split("(")[0].strip() for l in words.splitlines() if "license type" in l)
    close, medium, far = places["triangles"]
    open(os.path.join(out, "README.md"), "w", encoding="utf-8").write(f"""# "{title}" ({name})

**Test versions only, and never in the public repository.** Licence of the file: {licence}, see `license.txt`. Its credit goes on the Credits page.

| Version | Triangles |
|---|---|
| Close, with the inside | {close:,} |
| Medium | {medium:,} |
| Far | {far:,} |

- No engine, no badges, no maker's names. The driver sits on the right.
- Metres, front facing -Y in Blender, tyres at height 0, both axles the same distance from the middle.
- Parts: `Body`, `Inside`, `Door_left`, `Door_right` (origin on the hinge), `Steering_wheel` (origin in the middle of the rim), four `Wheel_` parts that turn around their own centres. The far version has no inside.
- The doors open {way}, 58 degrees. `{name}.json` has the numbers for the game: hinge, axis and handle of the right door, steering wheel with its axis and radius, wheels. x right, y up, z forward, metres.
- Outside, the colours are in the mesh: `Car gloss`, `Car gold`, `Car rubber`, `Car glass`. `Car detail` (lamps, grilles, wheels) uses `{name}_detail_*.png` and `Car inside` uses `{name}_inside_*.png`: basecolor, normal, orm (red shadow, green roughness, blue metal).
- Everything has UVs. The paint has its own map without overlaps, ready for scratches and stickers. Do not change the UVs of `Car detail` and `Car inside`.

Make it again: `python -I Tools/light_cars/many.py {key} SCENE.gltf OUT_DIR`, then `python -I Tools/light_cars/finish.py {key} SOURCE_FOLDER OUT_DIR`.
""")
    tall = car["length"] / 4.8
    picture(out, name, os.path.join(out, "preview.png"), (-3.3 * tall, -4.6 * tall, 1.35 * tall + (.35 if key == "jeep" else 0)), (0, -.05, .52 if key != "jeep" else .85), 46)
    print("FINISHED", name, places)


if __name__ == "__main__":
    main(*sys.argv[1:4])
