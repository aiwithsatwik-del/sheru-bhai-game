"""Takes pictures of the villa's rooms by day, with ChatGPT's textures and all lamps on.

Usage: python look_villa.py DIR OUT_DIR [room or view ...]      views are in VIEWS below, no names = all rooms in DIR
DIR holds mansion_inside.blend or mansion_wing.blend and lamps_blender.json, from build_mansion_inside.py or build_mansion_wing.py.
SAMPLES, WIDTH and THREADS can be set in the environment. A surface without a texture yet is shown in one plain colour.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector

DIR, OUT, WANT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3:]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(ROOT, "Art")
VIEWS = {  # camera, looks at, lens. A view belongs to the room its name starts with.
    "mansion_inside": {
        "hall": ((0, -1.2, 2.3), (0, 9, 3.6), 20), "hall_gallery": ((-8.6, 1.2, 7.2), (4, 9, 4.2), 20), "hall_door": ((0, 13.8, 4.7), (0, 0, 4.3), 20),
        "living": ((-10.8, 1, 2.4), (-20, 6.2, 1.5), 20), "living_back": ((-25, 8.4, 2.4), (-16, 2, 1.6), 20), "living_tv": ((-17, 1.1, 1.9), (-19.6, 8.5, 1.6), 20),
        "dining": ((-10.6, 10, 2.5), (-19, 13, 1.4), 20), "dining_back": ((-25, 15, 2.4), (-15, 11.5, 1.4), 20),
        "throne": ((10.6, 1.2, 2.4), (21, 6.4, 3.4), 19), "throne_back": ((22.6, 8.6, 6.5), (14, 2, 3), 18),
        "kitchen": ((10.6, 14.9, 2.5), (18, 10.6, 1.3), 20), "kitchen_back": ((23, 14.8, 2.3), (14, 11, 1.4), 20),
        "bedroom": ((-10.8, 1.2, 7.3), (-18, 7, 6.4), 20), "bedroom_back": ((-12, 8.3, 7.2), (-22, 3, 6.4), 20),
        "chhota_room": ((-10.6, 10.2, 7.4), (-14.8, 13.6, 6.2), 18), "chhota_room_back": ((-16.6, 15.2, 7.3), (-12, 10, 6.2), 18),
        "dressing": ((-25, 10, 7.3), (-19, 13.5, 6.5), 18), "dressing_back": ((-18.6, 15, 7.3), (-23, 10.5, 6.4), 18),
        "game_room": ((10.6, 15.1, 7.5), (18, 11, 6.3), 19), "game_room_back": ((22.5, 15.1, 7.4), (13, 11, 6.2), 19),
    },
    "mansion_wing": {
        "gallery_low": ((-24.6, 23.75, 2.2), (0, 23.75, 2), 18), "gallery_high": ((21.4, 23.2, 7.1), (0, 23.75, 6.8), 18),
        "pool": ((-10.6, 26, 2.7), (-20, 32, 1), 19), "pool_back": ((-25.1, 26, 2.5), (-15, 33, 1.2), 19),
        "gym": ((-1, 25.9, 2.6), (-6, 32, 1.3), 18), "gym_back": ((-9.2, 35, 2.7), (-3, 28, 1.2), 18),
        "cinema": ((8.6, 25.9, 2.9), (3.5, 33, 1.7), 18), "cinema_back": ((1, 34.6, 2.4), (5, 28, 1.3), 18),
        "showroom": ((9.9, 25.9, 2.6), (18, 32, 1.3), 18), "showroom_back": ((23.2, 30.2, 2.6), (13, 28, 1.4), 18),
        "library": ((-13.9, 26, 7.4), (-21, 32, 6.4), 18), "library_back": ((-25.2, 34.9, 7.4), (-16, 28, 6.5), 18),
        "sherini_room": ((-3.8, 26, 7.3), (-9, 32.5, 6.3), 18), "sherini_room_back": ((-12.4, 34.5, 7.3), (-5, 28, 6.3), 18),
        "music_studio": ((-2.4, 26, 7.3), (4, 33, 6.4), 18), "music_studio_back": ((7.7, 35, 7.6), (1, 28, 6), 18),
        "trophy_hall": ((9, 26, 7.4), (17, 31.5, 6.6), 18), "trophy_hall_back": ((23.2, 34.8, 7.4), (14, 28, 6.4), 18),
    },
}
NAME = next(n for n in VIEWS if os.path.exists(os.path.join(DIR, n + ".blend")))
views = {k: v for k, v in VIEWS[NAME].items() if not WANT or any(k == w or k == w + "_back" for w in WANT)}
if not views:
    sys.exit("No such view. There are: " + ", ".join(VIEWS[NAME]))
bpy.ops.wm.open_mainfile(filepath=os.path.join(DIR, NAME + ".blend"))
sc = bpy.context.scene
TEX = {"black": "tex_black_metal"}                         # the others are called like their material
TINTED = ("cloth", "paint", "plaster", "light")
missing = set()
for m in bpy.data.materials:
    t = m.node_tree
    p = t.nodes["Principled BSDF"]
    base = p.inputs["Base Color"]
    colour = None

    def picture(path, data):
        n = t.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(path)
        if data:
            n.image.colorspace_settings.name = "Non-Color"
        return n.outputs[0]

    path = os.path.join(ART, "Textures", TEX.get(m.name, "tex_" + m.name))
    if os.path.exists(path + "_basecolor.png"):
        colour = picture(path + "_basecolor.png", False)
        t.links.new(picture(path + "_roughness.png", True), p.inputs["Roughness"])
        k = t.nodes.new("ShaderNodeNormalMap")
        t.links.new(picture(path + "_normal.png", True), k.inputs["Color"]), t.links.new(k.outputs[0], p.inputs["Normal"])
    elif m.name in ("floor", "parquet", "cloth", "paint", "plaster", "water"):
        missing.add("tex_" + m.name)
    if m.name in ("pictures", "screen"):
        path = os.path.join(ART, "Textures", "mansion_inside", "pictures_basecolor.png")
        colour = picture(path if os.path.exists(path) else os.path.join(ART, "Kits", "mansion_inside", "pictures_starter.png"), False)
    if m.name in TINTED:                                   # the colour in the mesh is multiplied with the picture
        a = t.nodes.new("ShaderNodeVertexColor")
        a.layer_name = "Col"
        x = t.nodes.new("ShaderNodeVectorMath")
        x.operation, x.inputs[1].default_value = "MULTIPLY", (1, 1, 1) if m.name == "light" else base.default_value[:3]
        t.links.new(a.outputs[0], x.inputs[0])
        if colour:
            t.links.new(colour, x.inputs[1])
        colour = x.outputs[0]
    if colour:
        t.links.new(colour, base)
        if m.name in ("light", "screen"):
            t.links.new(colour, p.inputs["Emission Color"])
if missing:
    print("No texture yet, so plain colour:", ", ".join(sorted(missing)))
COLOUR = {"warm": (1, .8, .55), "fire": (1, .5, .2), "screen": (.5, .65, 1)}
for l in json.load(open(os.path.join(DIR, "lamps_blender.json"))):
    d = bpy.data.lights.new("lamp", "POINT")
    d.energy, d.shadow_soft_size, d.color = l["power"], l["size"], COLOUR[l["colour"]]
    o = bpy.data.objects.new("lamp", d)
    o.location, o.visible_glossy = l["at"], False
    sc.collection.objects.link(o)
d = bpy.data.lights.new("sun", "SUN")
d.energy, d.angle, d.color = 4, .02, (1, .93, .8)
sun = bpy.data.objects.new("sun", d)
sun.rotation_euler = Vector((-.314, .591, -.743)).to_track_quat("-Z", "Y").to_euler()
sc.collection.objects.link(sun)
sc.world = bpy.data.worlds.new("sky")
sc.world.use_nodes = True
sky = sc.world.node_tree.nodes["Background"].inputs
sky[0].default_value, sky[1].default_value = (.5, .7, 1, 1), 1.4
cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
cam.data.clip_start = .05
sc.collection.objects.link(cam)
sc.camera = cam
c = sc.cycles
sc.render.engine, c.samples, c.use_denoising, c.max_bounces, c.sample_clamp_indirect = "CYCLES", int(os.environ.get("SAMPLES", 48)), True, 6, 4
sc.render.use_persistent_data = True
sc.render.threads_mode, sc.render.threads = "FIXED", int(os.environ.get("THREADS", 4))
sc.render.resolution_x = int(os.environ.get("WIDTH", 1600))
sc.render.resolution_y = sc.render.resolution_x * 9 // 16
sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure = "AgX", "AgX - Medium High Contrast", .5
sc.render.image_settings.file_format, sc.render.image_settings.quality = "JPEG", 92
os.makedirs(OUT, exist_ok=True)
for name, (at, to, lens) in views.items():
    cam.location, cam.data.lens = at, lens
    cam.rotation_euler = (Vector(to) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(OUT, name + ".jpg")
    bpy.ops.render.render(write_still=True)
