"""Pictures of every frame of a clip on Sheru, from the side, from behind and from the front, and the biggest jumps between frames.
Usage: python Tools/look_at_clip.py CLIP OUT.jpg [water height, for example 1.5] [every Nth frame]     needs bpy, numpy and pillow."""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
clip, out = sys.argv[1], sys.argv[2]
water = float(sys.argv[3]) if len(sys.argv) > 3 else None
every = int(sys.argv[4]) if len(sys.argv) > 4 else 1
bpy.ops.wm.open_mainfile(filepath=ROOT + "/Art/Rig/sheru_rigged.blend")
S = bpy.context.scene
rig = bpy.data.objects["sheru_rig"]
P = rig.pose.bones
for b in P:
    b.rotation_mode = "QUATERNION"
    for c in list(b.constraints):
        b.constraints.remove(c)
before = set(bpy.data.objects)
bpy.ops.import_scene.fbx(filepath=ROOT + f"/Art/Animations/sheru_{clip}.fbx", anim_offset=0)
new = [o for o in bpy.data.objects if o not in before]
src = next(o for o in new if o.type == "ARMATURE")
f0, f1 = (int(round(v)) for v in src.animation_data.action.frame_range)
frames = []
for f in range(f0, f1 + 1):
    S.frame_set(f)
    frames.append({b.name: (src.matrix_world @ b.matrix).copy() for b in src.pose.bones})
for o in new:
    bpy.data.objects.remove(o)
local = {b.name: ((b.parent.matrix_local.inverted() if b.parent else Matrix()) @ b.matrix_local).inverted() for b in rig.data.bones}


def pose(d):
    for b in P:
        if b.name not in d:
            continue
        parent = b.parent.name if b.parent else None
        m = local[b.name] @ (d[parent].inverted() @ d[b.name] if parent in d else d[b.name])
        b.rotation_quaternion = m.to_quaternion()
        b.location = m.translation if b.name == "Hips" else (0, 0, 0)
    bpy.context.view_layer.update()


# ---- numbers
names = ["Hips", "Head", "LeftHand", "RightHand", "LeftLowerArm", "RightLowerArm", "LeftLowerLeg", "RightLowerLeg", "LeftFoot", "RightFoot"]
place = np.array([[d[n].translation[:] for n in names] for d in frames])
fast = np.linalg.norm(np.diff(place, axis=0), axis=2)
hard = np.linalg.norm(np.diff(place, 2, axis=0), axis=2)
print(f"{clip}: {len(frames)} frames, last equals first within {np.linalg.norm(place[0] - place[-1], axis=1).max() * 1000:.1f} mm")
for i, n in enumerate(names):
    k = int(hard[:, i].argmax())
    print(f"{n:14s} height {place[:, i, 2].min():.2f} to {place[:, i, 2].max():.2f} m, fastest {fast[:, i].max() * 100:4.1f} cm a frame, hardest change {hard[k, i] * 100:4.1f} cm at frame {k + 1}, middle {np.median(hard[:, i]) * 100:.1f}")


def bend(d, a, b, c):
    u, v = d[a].translation - d[b].translation, d[c].translation - d[b].translation
    return 180 - math.degrees(u.angle(v))


for s in ("Left", "Right"):
    knee = [bend(d, s + "UpperLeg", s + "LowerLeg", s + "Foot") for d in frames]
    elbow = [bend(d, s + "UpperArm", s + "LowerArm", s + "Hand") for d in frames]
    print(s, "knee", " ".join(f"{k:.0f}" for k in knee))
    print(s, "elbow", " ".join(f"{k:.0f}" for k in elbow))

# ---- pictures
S.render.engine = "BLENDER_WORKBENCH"
S.display.shading.light = "STUDIO"
S.display.shading.color_type = "TEXTURE"
S.display.shading.show_cavity = True
S.display.shading.show_shadows = False
S.render.film_transparent = False
for o in bpy.data.objects:
    if o.name.endswith(("LOD1", "LOD2")):
        o.hide_render = True
if water is not None:
    bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 0, water))
    m = bpy.data.materials.new("water")
    m.diffuse_color = (.1, .45, .7, .35)
    bpy.context.object.data.materials.append(m)
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
S.collection.objects.link(cam)
S.camera = cam
cam.data.type = "ORTHO"
cam.data.ortho_scale = 2.9
S.render.resolution_x, S.render.resolution_y = 400, 330
S.render.image_settings.file_format = "PNG"
middle = Vector((0, 0, 1.25 if water else 1))
lift = 1.3 if water else .8
views = [(-6, 0, lift), (0, 6, lift * 1.6), (0, -6, lift)]
try:
    bpy.ops.render.render(write_still=False)
except RuntimeError:                                        # no graphics card: slower, but the same picture
    S.render.engine = "CYCLES"
tiles = []
for f in range(0, len(frames), every):
    pose(frames[f])
    for v, eye in enumerate(views):
        cam.location = middle + Vector(eye)
        cam.rotation_euler = (-Vector(eye)).to_track_quat("-Z", "Y").to_euler()
        S.render.filepath = f"/tmp/_look_{clip}.png"
        bpy.ops.render.render(write_still=True)
        t = Image.open(S.render.filepath).convert("RGB")
        ImageDraw.Draw(t).text((8, 6), f"{f} {('side', 'behind', 'front')[v]}", fill=(255, 255, 255))
        tiles.append(t)
wide = 6 if len(tiles) > 6 else len(tiles)
sheet = Image.new("RGB", (400 * wide, 330 * math.ceil(len(tiles) / wide)))
for i, t in enumerate(tiles):
    sheet.paste(t, (i % wide * 400, i // wide * 330))
sheet.save(out, quality=88)
