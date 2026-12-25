"""Turns finished models into Unity FBX files in Game/Assets/Art.

Usage: python Tools/to_unity.py [name ...]      (no names = every model that is ready)

Static models: all parts of one distance are joined into one mesh, NAME_LOD0/1/2.
Unity makes the distance switching from those names. Characters are copied from Art/Rig.
Needs: pip install bpy numpy pillow
"""
import json
import os
import shutil
import sys

import bpy
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from far_rooms import far_room  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "Game", "Assets", "Art")
STATIC = {  # name: folder, and parts that must stay separate because they move
    "mansion": ("Art/Kits/mansion", ("door_front_left", "door_front_right", "door_balcony_left", "door_balcony_right", "door_court_left", "door_court_right")),
    "mansion_inside": ("Art/Kits/mansion_inside", ("room_", "golden_crown")),
    "garage": ("Art/Kits/garage", ("door_", "shutter_", "shade_")),
    "garage_inside": ("Art/Kits/garage", ("room_",)),
    "cafe": ("Art/Kits/cafe", ("door_", "shade_")),
    "cafe_inside": ("Art/Kits/cafe", ("room_",)),
    "house": ("Art/Kits/house", ("door_", "shade_")),
    "house_inside": ("Art/Kits/house", ("room_",)),
    "auction": ("Art/Kits/auction", ("door_", "shade_")),
    "auction_inside": ("Art/Kits/auction", ("room_",)),
    "auction_props": ("Art/Kits/auction_props", ("prop_",)),        # antiques, desk, hammer, turning table, curtains and bidding boards
    "mansion_wing": ("Art/Kits/mansion_wing", ("room_",)),
    "gate_lion": ("Art/Kits/gate_lion", ("gate_leaf",)),
    "wall_post": ("Art/Kits/wall_piece", ()),
    "wall_corner": ("Art/Kits/wall_piece", ()),
    "wall_front": ("Art/Kits/wall_piece", ()),
    "wall_side": ("Art/Kits/wall_piece", ()),
    "wall_back": ("Art/Kits/wall_piece", ()),
    "fountain": ("Art/Models", ()),
    "palm": ("Art/Models", ()),
    "bike_sport": ("Art/Models", ("wheel", "fork", "handle")),
    "bike_super": ("Art/Private/bike_super", ("wheel", "fork")),        # test version only, on the owner's PC, never in the repository
    "car_gold_sport": ("Art/Models", ("wheel", "door", "steer")),
    "car_white_gold": ("Art/Kits/car_white_gold", ("steer", "wheel", "door", "inside")),
    "car_black_blue": ("Art/Kits/car_black_blue", ("steer", "wheel", "door", "inside")),
    "car_roadster": ("Art/Kits/car_roadster", ("steer", "wheel", "door", "inside")),      # test version only, see its README
}
# The owner's seven cars and the super bike: test versions only, on the owner's PC, never in the repository
PRIVATE_CARS = ("car_bijli", "car_samrat", "car_cheetah", "car_angaar", "car_badshah", "car_nawab", "car_pahadi")
STATIC.update({name: ("Art/Private/" + name, ("steer", "wheel", "door", "inside")) for name in PRIVATE_CARS})
# The owner's bikes and the P1, each with its own pictures for every distance. Only the first may be public, see CREDITS.md
OWNERS = {"bike_zx10r": "Art/Kits/bike_zx10r", **{name: "Art/Private/" + name for name in ("bike_h2", "bike_cbr", "car_p1")}}
STATIC.update({name: (folder, ("wheel", "fork") if name.startswith("bike_") else ("steer", "wheel", "door", "inside")) for name, folder in OWNERS.items()})
CHARACTERS = {
    "sheru": ("Art/Rig/sheru_rigged.fbx", "Art/Models/sheru/maps",
              {"basecolor": "sheru_basecolor.png", "normal": "sheru_normal.png", "orm": "sheru_orm.png"}),
    "gorilla_bodyguard": ("Art/Rig/gorilla_bodyguard_rigged.fbx", "Art/Kits/gorilla_bodyguard",
                          {"basecolor": "gorilla_bodyguard_basecolor.png", "normal": "gorilla_bodyguard_normal.png",
                           "orm": "gorilla_bodyguard_orm.png"}),
    **{n: (f"Art/Rig/{n}_rigged.fbx", f"Art/Kits/{n}/game",               # pictures collected by Tools/face/maps.py
           {k: f"{n}_{k}.png" for k in ("basecolor", "normal", "orm")}) for n in ("tiger_bhai", "kaal_bhai", "black_panther")},
    # the people of the auction house, dressed by Tools/auction_people.py
    "auctioneer": ("Art/Rig/auctioneer_rigged.fbx", "Art/Kits/auctioneer/game", {k: f"auctioneer_{k}.png" for k in ("basecolor", "normal", "orm")}),
    **{n: (f"Art/Rig/{like}_rigged.fbx", f"Art/Kits/{n}/game", {k: f"{n}_{k}.png" for k in ("basecolor", "second", "normal", "orm") if n != "guest_uncle" or k != "second"})
       for n, like in (("guest_jackal", "news_jackal"), ("guest_bear", "news_bear"), ("guest_tigress", "news_tigress"), ("guest_hornbill", "news_reporter"), ("guest_uncle", "town_uncle"))},
    "sherini": ("Art/Rig/sherini_rigged.fbx", "Art/Kits/sherini",       # Astra's pictures plus the mouth colours, made by Tools/face/face.py
                {"basecolor": "sherini_basecolor.png", "normal": "sherini_normal.png", "orm": "sherini_orm.png"}),
}

for person in ("cafe_host", "cafe_chef", "town_uncle", "town_girl"):
    rig = f"Art/Rig/{person}_rigged.fbx"
    if os.path.isfile(os.path.join(ROOT, rig)):
        CHARACTERS[person] = (rig, "Art/Kits/" + person,
                              {k: f"{person}_{k}.png" for k in ("basecolor", "normal", "orm")})

SURFACES = ["tex_stone", "tex_marble", "tex_gold", "tex_glass", "tex_wood", "tex_black_metal", "tex_hedge",
            "tex_trim", "tex_leaf", "tex_paving", "tex_floor", "tex_parquet", "tex_cloth", "tex_plaster", "tex_paint", "tex_steel", "tex_rubber", "cream_stone/tex_cream_stone", "road/tex_road", "grass/tex_grass", "sand/tex_sand",
            "tex_asphalt", "tex_asphalt_old", "tex_concrete", "tex_lane_paving", "tex_kerb", "tex_red_earth", "city/city_street", "city/city_facade"]


def mask(path, metallic, ao, roughness):
    """One picture for Unity: red is metallic, green is shadow, alpha is smoothness."""
    full = np.full_like(ao, 255)
    Image.fromarray(np.dstack([metallic, ao, full * 0, 255 - roughness])).save(path)


def surfaces(only=None):
    os.makedirs(os.path.join(OUT, "Textures"), exist_ok=True)
    for s in SURFACES:
        start, name = os.path.join(ROOT, "Art/Textures", s), os.path.basename(s)
        if only and name not in only:
            continue
        if not os.path.exists(start + "_basecolor.png"):
            print("not ready:", name)
            continue
        def grey(kind):
            return np.asarray(Image.open(f"{start}_{kind}.png").convert("L"))
        shutil.copy2(start + "_basecolor.png", os.path.join(OUT, "Textures", name + "_basecolor.png"))
        normal = Image.open(start + "_normal.png").convert("RGB")
        normal.save(os.path.join(OUT, "Textures", name + "_normal.png"))
        mask(os.path.join(OUT, "Textures", name + "_mask.png"), grey("metallic"), grey("ao"), grey("roughness"))
        print("surface", name)
    for name in ("town_pictures", "town_decals"):               # posters, menus and wear marks of the town buildings
        f = os.path.join(ROOT, "Art/Textures/town", name + "_basecolor.png")
        if os.path.exists(f) and (not only or name in only):
            shutil.copy2(f, os.path.join(OUT, "Textures", name + "_basecolor.png"))
            print("sheet", name)


def join(objects, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        o.data = o.data.copy()
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
    if len(objects) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = o.data.name = name
    return o


ONE_VERSION = {"mansion_inside", "mansion_wing", "garage_inside", "cafe_inside", "house_inside", "auction_inside"}       # the game switches whole rooms off instead
FAR_SHARE = {"room_tearoom": .52}        # its chairs and lamps are thin bars, which go missing with less
SHARES = {"palm": (.55, .28)}      # leaves with holes in them break if they lose too many triangles


def distances(name, parts):
    """Medium and far versions for a model that came as one file."""
    counts = []
    for lod, share in enumerate(SHARES.get(name, (.4, .12)), 1):
        total = 0
        for o in parts:
            far = o.copy()
            far.data = o.data.copy()
            bpy.context.collection.objects.link(far)
            far.name = far.data.name = o.name.replace("_LOD0", f"_LOD{lod}")
            bpy.ops.object.select_all(action="DESELECT")
            bpy.context.view_layer.objects.active = far
            far.select_set(True)
            m = far.modifiers.new("fewer", "DECIMATE")
            m.ratio = share
            bpy.ops.object.modifier_apply(modifier=m.name)
            far.data.calc_loop_triangles()
            total += len(far.data.loop_triangles)
        counts.append(total)
    return counts


def triangles(path):
    """Triangle count of a GLB file, read from its header."""
    with open(path, "rb") as f:
        f.seek(12)
        size = int.from_bytes(f.read(4), "little")
        f.read(4)
        g = json.loads(f.read(size))
    return sum(g["accessors"][p["indices"]]["count"] // 3 for n in g["nodes"] if "mesh" in n for p in g["meshes"][n["mesh"]]["primitives"])


def baked(name, files):
    """Uses ChatGPT's copies with a second UV set, as long as they still have the same shape as Claude's model.
    Also gives a clean spot in the baked picture (no shadow, wear or dirt) for the far version, which has no second UVs."""
    picture = os.path.join(ROOT, "Art/Textures", name, name + "_bake.png")
    out = os.path.join(OUT, name, name + "_bake.png")
    mine = [os.path.join(ROOT, "Art/Models", name, f"{name}_lod{i}.glb") for i in (0, 1)]
    if len(files) == 3 and os.path.exists(picture) and all(b"TEXCOORD_1" in open(f, "rb").read(2000000) for f in files[:2]):
        mine = files[:2]                                        # Tools/carry_bake.py already put the second UVs into Claude's model
    if len(files) < 3 or not all(map(os.path.exists, [picture, *mine])) or [triangles(f) for f in mine] != [triangles(f) for f in files[:2]]:
        if os.path.exists(out):
            os.remove(out)
        return files, None
    os.makedirs(os.path.dirname(out), exist_ok=True)
    shutil.copy2(picture, out)
    a = np.asarray(Image.open(picture).convert("RGB")).astype(int)
    n = 16
    h, w = a.shape[0] // n, a.shape[1] // n
    worst = (255 - a[..., 0] + a[..., 1] + a[..., 2])[:h * n, :w * n].reshape(h, n, w, n).max((1, 3))
    y, x = divmod(int(worst.argmin()), w)
    print(name, "uses its bake, clean spot off by", worst.min())
    return mine + files[2:], ((x + .5) / w, 1 - (y + .5) / h)


def static(name, folder, moving):
    files = [os.path.join(ROOT, folder, f"{name}_lod{i}.glb") for i in range(3)]
    files = [f for f in files if os.path.exists(f)]
    if not files:
        one = os.path.join(ROOT, folder, name + ".glb")
        files = [one] if os.path.exists(one) else []
    if not files:
        print("not ready:", name)
        return
    files, bake = baked(name, files)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    counts, order = [], {}
    for lod, f in enumerate(files):
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=f)
        parts = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
        for o in parts:                                         # material names repeat for each distance
            for s in o.material_slots:
                if s.material and s.material.name[-4:-3] == ".":
                    s.material = bpy.data.materials[s.material.name[:-4]]
        for o in parts:                                         # the second UVs carry the baked picture
            uvs = o.data.uv_layers
            if bake is not None and len(uvs) == 1:
                clean = uvs.new(name="UV_bake")
                clean.data.foreach_set("uv", np.tile(bake, len(clean.data)))
            elif bake is not None:
                uvs[1].name = "UV_bake"
        groups, seen = {}, {}
        for o in parts:
            key = next((m for m in moving if m in o.name.lower()), None)
            part = o.name if key else name
            if key and lod:                                     # Blender renames repeats, so match by order
                part = order[key][seen.setdefault(key, 0)]
                seen[key] += 1
            elif key:
                part = o.name.replace(".", "_")
                order.setdefault(key, []).append(part)
            groups.setdefault(part, []).append(o)
        for o in parts:                                         # the game puts moving parts together itself
            o.select_set(True)
        bpy.context.view_layer.objects.active = parts[0]
        bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
        total, made = 0, []
        for part, obs in groups.items():
            keep = part != name
            o = obs[0] if keep else join(obs, f"{part}_LOD{lod}")
            if keep:
                o.data = o.data.copy()
                o.name = o.data.name = f"{part}_LOD{lod}"
            made.append(o)
            o.data.calc_loop_triangles()
            total += len(o.data.loop_triangles)
        counts.append(total)
    if len(files) == 1 and name not in ONE_VERSION:
        counts += distances(name, made)
    if name in ONE_VERSION:                                     # and light copies of the rooms, far_room_NAME, for looking in from far away
        far = [far_room(o, "far_" + o.name, FAR_SHARE.get(o.name.split("_LOD")[0], .33)) for o in made if o.name.startswith("room_")]
        counts.append(sum(len(o.data.polygons) for o in far))
    os.makedirs(os.path.join(OUT, name), exist_ok=True)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, name, name + ".fbx"), use_selection=True, object_types={"MESH"},
                             apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y", bake_space_transform=True,
                             use_mesh_modifiers=True, mesh_smooth_type="FACE", use_tspace=False, path_mode="STRIP", bake_anim=False, colors_type="LINEAR")
    for i in bpy.data.images:
        if i.size[0] and i.packed_file and len(files) == 1:
            i.filepath_raw, i.file_format = os.path.join(OUT, name, i.name.lower() + "_basecolor.png"), "PNG"
            i.save()
    if name in ONE_VERSION:
        for f in sorted(os.listdir(os.path.join(ROOT, folder))):       # baked light, one picture for each room
            if f.startswith("light_") and f.endswith(".png"):
                shutil.copy2(os.path.join(ROOT, folder, f), os.path.join(OUT, name, f))
    for sheet in ("_inside_", "_detail_"):                       # seats and dashboard of a car, and its lamps, grilles and wheels
        start = os.path.join(ROOT, folder, name + sheet)
        if not os.path.exists(start + "orm.png"):
            continue
        for kind in ("basecolor", "normal", "emission"):
            if os.path.exists(f"{start}{kind}.png"):             # only some cars have screens that glow
                shutil.copy2(f"{start}{kind}.png", os.path.join(OUT, name, f"{name}{sheet}{kind}.png"))
        shadow, roughness, metal = np.asarray(Image.open(start + "orm.png").convert("RGB")).transpose(2, 0, 1)
        mask(os.path.join(OUT, name, f"{name}{sheet}mask.png"), metal, shadow, roughness)
    if name == "mansion_inside":                                 # ChatGPT's picture sheet, or the first one until it is there
        sheet = os.path.join(ROOT, "Art/Textures/mansion_inside/pictures_basecolor.png")
        first = os.path.join(ROOT, folder, "pictures_starter.png")
        shutil.copy2(sheet if os.path.exists(sheet) else first, os.path.join(OUT, name, "pictures_" + ("basecolor" if os.path.exists(sheet) else "starter") + ".png"))
    print(name, counts, sorted(m.name for m in bpy.data.materials if m.users))


def check_face_defaults(path):
    """Read binary FBX nodes directly so the importer cannot reset a bad default."""
    import struct
    with open(path, "rb") as src:
        if src.read(23) != b"Kaydara FBX Binary  \0\x1a\0":
            raise ValueError(f"{path}: expected a binary FBX to verify face weights")
        version, = struct.unpack("<I", src.read(4))
        header = struct.Struct("<QQQB" if version >= 7500 else "<IIIB")

        def nodes(start, limit):
            while start + header.size <= limit:
                src.seek(start)
                end, count, size, length = header.unpack(src.read(header.size))
                if not end:
                    break
                name = src.read(length)
                data = src.tell()
                if end > limit or end < data + size:
                    raise ValueError(f"{path}: invalid FBX node at {start}")
                yield name, data, data + size, end
                start = end

        for tag, _, children, stop in nodes(27, os.path.getsize(path)):
            if tag != b"Objects":
                continue
            channels, defaults = set(), []
            for obj, begin, fields, end in nodes(children, stop):
                # Blender also writes animated number properties on the mesh.
                # Unity can use these even if DeformPercent itself is zero.
                if obj == b"Geometry":
                    for field, _, first, last in nodes(fields, end):
                        if field != b"Properties70":
                            continue
                        for kind, start, finish, _ in nodes(first, last):
                            if kind != b"P":
                                continue
                            src.seek(start)
                            data = src.read(finish - start)
                            if data[:1] != b"S":
                                continue
                            n = 5 + struct.unpack_from("<I", data, 1)[0]
                            if data[n:n+11] == b"S\x06\x00\x00\x00Number" and data[-9:-8] == b"D":
                                defaults.append((data[5:n].decode("utf8", "replace"), struct.unpack("<d", data[-8:])[0]))
                if obj != b"Deformer":
                    continue
                src.seek(begin)
                props = src.read(fields - begin)
                if not props.endswith(b"BlendShapeChannel"):
                    continue
                # Blender writes channel id (L), name (S), type (S).
                channel = props[14:].split(b"\0", 1)[0].decode("utf8", "replace")
                channels.add(channel)
                for key, pos, after, _ in nodes(fields, end):
                    if key != b"DeformPercent":
                        continue
                    src.seek(pos)
                    kind = src.read(1)
                    if kind not in (b"D", b"F"):
                        raise ValueError(f"{path}: unsupported DeformPercent for {channel}")
                    weight, = struct.unpack("<d" if kind == b"D" else "<f", src.read(after - pos - 1))
                    if weight != 0:
                        raise ValueError(f"{path}: {channel} has DeformPercent {weight:g}. "
                                         "Set all face shapes to 0 and export the rig again.")
            for channel, weight in defaults:
                if channel in channels and weight != 0:
                    raise ValueError(f"{path}: mesh property {channel} is {weight:g}. "
                                     "Set all face shapes to 0 and export the rig again.")
            return
        raise ValueError(f"{path}: missing FBX Objects section")


def character(name, fbx, maps, files):
    check_face_defaults(os.path.join(ROOT, fbx))
    os.makedirs(os.path.join(OUT, name), exist_ok=True)
    shutil.copy2(os.path.join(ROOT, fbx), os.path.join(OUT, name, name + ".fbx"))
    for kind, f in files.items():
        if kind != "orm":
            shutil.copy2(os.path.join(ROOT, maps, f), os.path.join(OUT, name, f"{name}_{kind}.png"))
            continue
        ao, roughness, metallic = np.moveaxis(np.asarray(Image.open(os.path.join(ROOT, maps, f)).convert("RGB")), 2, 0)
        mask(os.path.join(OUT, name, name + "_mask.png"), metallic, ao, roughness)
    print(name, "copied")


def private(name):
    """Pictures of the owner's bikes and cars, their places, credit text and picture for the phone."""
    folder = os.path.join(ROOT, OWNERS.get(name, "Art/Private/" + name))
    if not os.path.isdir(os.path.join(OUT, name)):
        return
    details(name, os.path.join(folder, name))
    sets(name, os.path.join(folder, name))
    for f in (name + ".json", "license.txt", "preview.png"):
        if os.path.exists(os.path.join(folder, f)):
            shutil.copy2(os.path.join(folder, f), os.path.join(OUT, name, f))
        else:
            print(name, "has no", f)


def sets(name, start):
    """Pictures of the medium and far versions, where a model has its own for them, and the lamps that glow."""
    for part in ("", "_medium", "_far", "_inside_medium", "_inside_far"):
        if os.path.exists(f"{start}{part}_emission.png"):
            shutil.copy2(f"{start}{part}_emission.png", os.path.join(OUT, name, f"{name}{part}_emission.png"))
        if not part or not os.path.exists(f"{start}{part}_orm.png"):
            continue
        for kind in ("basecolor", "normal"):
            shutil.copy2(f"{start}{part}_{kind}.png", os.path.join(OUT, name, f"{name}{part}_{kind}.png"))
        shadow, roughness, metal = np.moveaxis(np.asarray(Image.open(f"{start}{part}_orm.png").convert("RGB")), 2, 0)
        mask(os.path.join(OUT, name, f"{name}{part}_mask.png"), metal, shadow, roughness)


def animations():
    clips = os.path.join(ROOT, "Art", "Animations")
    os.makedirs(os.path.join(OUT, "Animations"), exist_ok=True)
    for f in sorted(os.listdir(clips)):
        if f.endswith((".fbx", ".csv")):
            shutil.copy2(os.path.join(clips, f), os.path.join(OUT, "Animations", f))
            print("clip", f)


def details(name, start=None):
    """Detail pictures for models whose colours are in the mesh."""
    start = start or os.path.join(ROOT, "Art/Textures", name, name)
    if not all(os.path.exists(f"{start}_{k}.png") for k in ("basecolor", "normal", "orm")):
        return
    for kind in ("basecolor", "normal"):
        shutil.copy2(f"{start}_{kind}.png", os.path.join(OUT, name, f"{name}_{kind}.png"))
    ao, roughness, metallic = np.moveaxis(np.asarray(Image.open(start + "_orm.png").convert("RGB")), 2, 0)
    mask(os.path.join(OUT, name, name + "_mask.png"), metallic, ao, roughness)
    print("details", name)


def main():
    want = sys.argv[1:] or [*STATIC, *CHARACTERS]
    if "cafe_food" in want or (not sys.argv[1:] and os.path.isdir(os.path.join(ROOT, "Art/Models/cafe_food"))):
        from cafe.food_export import export
        export(ROOT, OUT, details)
        want = [n for n in want if n != "cafe_food"]
    some = [n for n in want if n not in CHARACTERS and n.startswith(("tex_", "city_", "town_"))]        # surfaces by name
    if some:
        surfaces(some)
        want = [n for n in want if n not in some]
    if "clips" in want:                                         # only the animations
        animations()
        want.remove("clips")
    for n in want:
        if n in STATIC:
            static(n, *STATIC[n])
            if n in ("bike_sport", "car_gold_sport", "fountain"):
                details(n)
            if n == "bike_super" or n in PRIVATE_CARS or n in OWNERS:
                private(n)
        else:
            character(n, *CHARACTERS[n])
    if not sys.argv[1:]:
        surfaces()
        animations()
        for f in ("lion_40", "lion_100", "lion_350", "lion_1200"):
            shutil.copy2(os.path.join(ROOT, "Art/Kits/mansion", f + "_normal.png"), os.path.join(OUT, "mansion", f + "_normal.png"))


main()
