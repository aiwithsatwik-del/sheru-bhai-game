"""Takes pictures of a building from build_garage.py and the like, with ChatGPT's textures and warm lamps.

Usage: python look_town.py DIR NAME OUT_DIR view [view ...]      views are in VIEWS below
SAMPLES, WIDTH and THREADS can be set in the environment. VERSION=1 or 2 shows the medium or far version of the outside.
Views that start with game_ stand where the player's camera is and have the same angle as in the game.
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

DIR, NAME, OUT, WANT = os.path.abspath(sys.argv[1]), sys.argv[2], os.path.abspath(sys.argv[3]), sys.argv[4:]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(ROOT, "Art")
VIEWS = {  # camera, looks at, lens, shutters open, night
    "garage": {
        "front": ((-5, -17, 2.3), (.3, 0, 3.3), 24, True, False),
        "dusk": ((11, -16, 2.), (-.5, 0, 3.4), 24, True, True),
        "corner": ((-19, -13, 6), (-1, 3, 3), 26, False, False),
        "workshop": ((1.4, .9, 2.), (-5.2, 8.5, 1.9), 19, True, False),
        "workshop2": ((-9.1, 1.5, 2.1), (-.2, 9.6, 2.), 19, True, False),
        "bench": ((-3.3, 8.7, 1.75), (-5.2, 13, 1.55), 24, True, False),
        "stairs": ((-3.6, 10.6, 1.8), (3, 5.4, 2.7), 20, True, False),
        "reception": ((3.75, .75, 1.75), (7.4, 6.2, 1.4), 19, True, False),
        "reception2": ((9.2, 5.9, 1.8), (3.8, 2.6, 1.3), 19, True, False),
        "store": ((3.75, 12.7, 1.8), (8, 9.3, 1.2), 19, True, False),
        "store2": ((8.7, 8.1, 1.8), (4.2, 12.9, 1.3), 20, True, False),
        "bar": ((5.9, 9.2, 5.3), (9.6, 10.2, 4.8), 22, True, False),
        "side": ((17, -13, 2.2), (6, 4, 3.2), 24, True, False),
        "lounge": ((3.8, 9.9, 5.3), (7.3, 2.5, 4.4), 19, True, False),
        "lounge2": ((4.1, 2., 5.35), (7.6, 11.5, 4.5), 19, True, False),
    },
    "cafe": {
        "front": ((-7, -16, 2.2), (0, 0, 3.4), 24, True, False),
        "dusk": ((9, -15, 2.), (-.6, 0, 3.4), 24, True, True),
        "corner": ((17, -11, 5.5), (2, 4, 3.2), 26, True, False),
        "veranda": ((8.1, -3., 1.9), (-3, -.8, 1.9), 20, True, False),
        "terrace": ((7.8, .8, 6.5), (-4, 8, 5.6), 19, True, False),
        "tearoom": ((-2.4, .7, 1.95), (-1.4, 9, 1.6), 16, True, False),
        "tearoom2": ((2.6, 10.1, 2.1), (-6, 1.5, 1.5), 17, True, False),
        "booths": ((-3.2, 8.6, 1.8), (-8, 3.4, 1.4), 20, True, False),
        "counter": ((-1., 3.3, 1.8), (2.8, 6.6, 1.5), 20, True, False),
        "sweets": ((.1, 4.2, 1.55), (1.7, 5.6, 1.1), 28, True, False),
        "kitchen": ((4.8, .75, 1.95), (7.4, 8.5, 1.3), 17, True, False),
        "kitchen2": ((7.8, 10.2, 2.), (4.4, 2.6, 1.2), 17, True, False),
        "game_side": ((34, 7, 2.6), (8.5, 5, 3), 17.5, True, False),
        "game_left": ((-20, -14, 2.4), (0, 0, 3), 17.5, True, False),
        "game_right": ((20, -14, 2.4), (0, 0, 3), 17.5, True, False),
        "game_back": ((-16, 26, 2.4), (0, 11, 3), 17.5, True, False),
        "game_door": ((-2.5, -8., 2.3), (-2.5, 2, 2), 17.5, True, False),
        "game_chairs": ((4.9, -4.6, 2.1), (3.6, -1.7, .9), 17.5, True, False),
        "game_terrace": ((7, 1.5, 6.9), (-4, 8, 5.4), 17.5, True, False),
        "game_in": ((-2.5, 1., 2.3), (-1, 9, 1.3), 17.5, True, False),
        "game_chairs_night": ((4.9, -4.6, 2.1), (3.6, -1.7, .9), 17.5, True, True),
        "game_in_night": ((-2.5, 1., 2.3), (-1, 9, 1.3), 17.5, True, True),
        "corner_seats": ((-.4,4.2,1.64),(1.3,1.1,1.),23,True,False),
        "low_veranda": ((.48,-3.55,1.51),(3.71,-1.63,1.),26,True,False),
        "cane_seats": ((-4.82,4.2,1.68),(-3.3,6.65,1.08),24,True,False),
        "deck_seats": ((-.21,4.92,6.06),(-4,7.59,5.4),25,True,False),
        "game_table": ((-2.1, 4.5, 1.9), (-3.5, 6.2, .9), 17.5, True, False),
    },
    "house": {
        "front": ((-8, -16, 2.3), (.3, 0, 3.9), 24, True, False),
        "dusk": ((8.5, -15.5, 2.), (-.4, 0, 3.8), 24, True, True),
        "corner": ((17, -14, 6.5), (1, 2, 3.6), 26, True, False),
        "veranda": ((6.3, -2.2, 2.05), (-3, -.9, 1.6), 20, True, False),
        "hall": ((-1.2, .5, 2.1), (.6, 7.5, 2.6), 16, True, False),
        "landing": ((-1.2, 9.4, 5.45), (.7, 2.5, 3.6), 17, True, False),
        "living": ((-2.1, .6, 2.1), (-5.2, 7.5, 1.4), 17, True, False),
        "living2": ((-2.3, 9.3, 2.1), (-5.6, 2.2, 1.4), 17, True, False),
        "kitchen": ((2.1, .6, 2.1), (5.2, 6.8, 1.4), 17, True, False),
        "kitchen2": ((2.2, 6.2, 2.0), (5.6, 9.6, 1.5), 19, True, False),
        "table": ((3.0, 1.2, 1.9), (4.5, 3., 1.25), 24, True, False),
        "bedroom": ((-2.1, .6, 5.4), (-5.4, 7., 4.6), 17, True, False),
        "bedroom2": ((-2.4, 7.8, 5.3), (-5.8, 4., 4.6), 18, True, False),
        "kids": ((2.1, .6, 5.4), (5., 7., 4.5), 17, True, False),
        "kids2": ((6.4, 7.3, 5.4), (2.4, 3.4, 4.5), 17, True, False),
    },
    "auction": {
        "front": ((-8, -17, 2.2), (.3, 0, 4.2), 24, True, False),
        "dusk": ((9, -16, 2.), (-.5, 0, 4.2), 24, True, True),
        "corner": ((21, -15, 7), (3, 6, 3.4), 26, True, False),
        "hall": ((-1.9, 1.6, 2.1), (.6, 18, 3.1), 17, True, False),
        "stage": ((-3.4, 8.2, 2.3), (.8, 18, 3.), 22, True, False),
        "back": ((-3, 17.4, 2.7), (2., 4, 2.4), 17, True, False),
        "chair": ((-1.9, 14.3, 1.5), (.1, 11.8, 1.1), 32, True, False),
        "rivals": ((5.2, 15.2, 1.9), (3.9, 11.9, .9), 26, True, False),
        "wall": ((2, 10.4, 2.2), (-10.8, 9.6, 3.2), 22, True, False),
        "above": ((8.4, 3, 7.2), (-1, 14, 1.2), 18, True, False),
    },
}
bpy.ops.wm.open_mainfile(filepath=os.path.join(DIR, NAME + ".blend"))
sc = bpy.context.scene
TEX = {"stone": "tex_stone", "trim": "tex_trim", "marble": "tex_marble", "wood": "tex_wood", "gold": "tex_gold", "black": "tex_black_metal", "leaf": "tex_leaf"}
for kind in ("cloth","plaster","paint","steel","rubber","floor","parquet"):
    if os.path.isfile(os.path.join(ART, "Textures", "tex_" + kind + "_normal.png")):
        TEX[kind] = "tex_" + kind
for m in bpy.data.materials:
    t = m.node_tree
    p = t.nodes["Principled BSDF"]
    base = p.inputs["Base Color"]
    if m.name in TEX:
        def pic(kind, data=True):
            n = t.nodes.new("ShaderNodeTexImage")
            n.image = bpy.data.images.load(os.path.join(ART, "Textures", TEX[m.name] + "_" + kind + ".png"))
            if data:
                n.image.colorspace_settings.name = "Non-Color"
            return n.outputs[0]
        if m.name != "leaf":
            t.links.new(pic("basecolor", False), base)
        if os.path.isfile(os.path.join(ART, "Textures", TEX[m.name] + "_normal.png")):
            t.links.new(pic("roughness"), p.inputs["Roughness"])
            k = t.nodes.new("ShaderNodeNormalMap")
            k.inputs["Strength"].default_value = .7
            t.links.new(pic("normal"), k.inputs["Color"]), t.links.new(k.outputs[0], p.inputs["Normal"])
    if m.name in ("cloth", "paint", "plaster", "light", "glow", "steel", "rubber"):
        a = t.nodes.new("ShaderNodeVertexColor")
        a.layer_name = "Col"
        if m.name in TEX:
            mix = t.nodes.new("ShaderNodeMixRGB")
            mix.blend_type = "MULTIPLY"
            mix.inputs[0].default_value = 1
            t.links.new(base.links[0].from_socket, mix.inputs[1])
            t.links.new(a.outputs[0], mix.inputs[2])
            t.links.new(mix.outputs[0], base)
        else:
            t.links.new(a.outputs[0], base)
        if m.name in ("light", "glow"):
            t.links.new(a.outputs[0], p.inputs["Emission Color"])
            p.inputs["Emission Strength"].default_value = 5
    if m.name == "town_decals":
        n = t.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(os.path.join(ART, "Textures","town","town_decals_basecolor.png"))
        t.links.new(n.outputs[0],base)
        t.links.new(n.outputs[1],p.inputs["Alpha"])
    if m.name == "town_pictures":
        n = t.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(os.path.join(ART,"Textures","town","town_pictures_basecolor.png"))
        t.links.new(n.outputs[0],base)
    if m.name in ("pictures", "screen"):
        n = t.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(os.path.join(ART, "Kits", "mansion_inside", "pictures_starter.png"))
        t.links.new(n.outputs[0], base)
        if m.name == "screen":
            t.links.new(n.outputs[0], p.inputs["Emission Color"])
            p.inputs["Emission Strength"].default_value = 1.4
    if m.name == "clear":                                  # thin glass: mostly see-through, a little shine
        g, s, x = t.nodes.new("ShaderNodeBsdfTransparent"), t.nodes.new("ShaderNodeBsdfGlossy"), t.nodes.new("ShaderNodeMixShader")
        g.inputs[0].default_value, s.inputs["Roughness"].default_value = (.82, .88, .9, 1), .02
        f = t.nodes.new("ShaderNodeFresnel")
        f.inputs[0].default_value = 1.35
        t.links.new(f.outputs[0], x.inputs[0]), t.links.new(g.outputs[0], x.inputs[1]), t.links.new(s.outputs[0], x.inputs[2])
        t.links.new(x.outputs[0], t.nodes["Material Output"].inputs[0])


def bring(path, at, yaw=0.):
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    top = [o for o in set(bpy.data.objects) - old if o.parent is None]
    for o in top:
        o.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ o.matrix_world


for o in list(bpy.data.objects):
    if o.name.startswith("shade_") or "_LOD" in o.name and not o.name.endswith("_LOD" + os.environ.get("VERSION", "0")):
        o.hide_render = True
if NAME == "garage":
    bring(f"{ART}/Kits/car_white_gold/car_white_gold_lod0.glb", (-6.65, 4.9, 1.82)), bring(f"{ART}/Kits/car_white_gold/car_white_gold_lod0.glb", (-.85, 4.6, .04))
    bring(f"{ART}/Models/bike_sport.glb", (4.3, -3.4, .02), 25)
bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, -.06))
g = bpy.data.materials.new("lawn")
g.use_nodes = True
g.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.1, .17, .05, 1)
bpy.context.object.data.materials.append(g)
for l in json.load(open(os.path.join(DIR, "lamps_blender.json"))):
    d = bpy.data.lights.new("lamp", "POINT")
    d.energy, d.shadow_soft_size, d.color = l["power"], l["size"], (1, .84, .64)
    o = bpy.data.objects.new("lamp", d)
    o.location = l["at"]
    o.visible_glossy = False
    sc.collection.objects.link(o)
w = bpy.data.worlds.new("sky")
sc.world = w
w.use_nodes = True
back = w.node_tree.nodes["Background"].inputs
d = bpy.data.lights.new("sun", "SUN")
d.angle = .02
sun = bpy.data.objects.new("sun", d)
sun.rotation_euler = Vector((-.314, .591, -.743)).to_track_quat("-Z", "Y").to_euler()
sc.collection.objects.link(sun)
cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
sc.collection.objects.link(cam)
sc.camera = cam
c = sc.cycles
sc.render.engine, c.samples, c.use_denoising, c.max_bounces, c.sample_clamp_indirect = "CYCLES", int(os.environ.get("SAMPLES", 48)), True, 6, 3
c.use_light_tree, sc.render.use_persistent_data = True, True
sc.render.threads_mode, sc.render.threads = "FIXED", int(os.environ.get("THREADS", 4))
sc.render.resolution_x = int(os.environ.get("WIDTH", 1600))
sc.render.resolution_y = sc.render.resolution_x * 9 // 16
sc.view_settings.view_transform, sc.view_settings.look = "AgX", "AgX - Punchy"
sc.render.image_settings.file_format, sc.render.image_settings.quality = "JPEG", 92
os.makedirs(OUT, exist_ok=True)
parts = [o for o in bpy.data.objects if o.name.startswith("shutter_")]
rest = {o.name: o.matrix_world.copy() for o in parts}
for v in WANT or VIEWS[NAME]:
    at, to, lens, opened, night = VIEWS[NAME][v]
    for o in parts:
        o.matrix_world = rest[o.name]
        if opened:
            k = int(o.name[-1])
            o.matrix_world = Matrix.Translation((o.location.x, .7 + .84 * (5 - k) + .42, 4.51)) @ Matrix.Rotation(math.radians(-90), 4, "X")
    back[0].default_value, back[1].default_value = ((.035, .05, .12, 1), .5) if night else ((.42, .62, 1, 1), .9)
    d.energy, d.color = (.05, (.6, .7, 1)) if night else (4.2, (1, .93, .82))
    cam.location, cam.data.lens = at, lens
    cam.rotation_euler = (Vector(to) - cam.location).to_track_quat("-Z", "Y").to_euler()
    indoor = at[1] > 0 and v not in ("terrace", "game_terrace", "game_side", "game_back")
    sc.view_settings.exposure = 1.1 if night else .7 if indoor else 0
    sc.render.filepath = os.path.join(OUT, v + ".jpg")
    bpy.ops.render.render(write_still=True)
