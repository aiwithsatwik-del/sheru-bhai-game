"""Brings many bought or hired models into the game in one go.

Put each model in a folder for its kind, as a .zip, .glb, .gltf, .fbx or .obj:
    Incoming/Models/buildings   cars   bikes   plants   props   people
Then run one of these:
    python Tools/bring_in.py                                    (needs: pip install bpy numpy)
    blender -b --factory-startup -P Tools/bring_in.py -- [options]
Options: --from FOLDER  --only NAME  --again

It never changes the files in Incoming. For every model it checks the licence, size, parts and UVs, moves it to the
ground, makes close, medium and far versions, shrinks the pictures, and writes Game/Assets/Art/Props/NAME.
Game/Assets/Art/Props/report.md lists what is READY, what needs a look (CHECK) and what must not be used (STOP).
The scene builder reads catalogue.json there and gives every READY and CHECK model a place in the world.
Docs/new-models.md explains the rest.
"""
import argparse
import hashlib
import json
import math
import os
import re
import shutil
import sys
import tempfile
import zipfile

import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "Game", "Assets", "Art", "Props")
# kind: most triangles close up, picture size, the side that is measured, and its usual length in metres
KINDS = {
    "buildings": (20000, 1024, "height", 3, 60), "cars": (15000, 1024, "length", 2.4, 13), "bikes": (15000, 1024, "length", 1.3, 2.8),
    "plants": (4000, 512, "height", .2, 25), "props": (3000, 512, "longest", .1, 12), "people": (18000, 1024, "height", .8, 2.6),
}
MODELS = (".glb", ".gltf", ".fbx", ".obj")
UNITS = (1, .01, .001, .0254, .3048, 100, 10, .1)
BIGGEST = 2 * 1024 ** 3                       # bytes in one unpacked zip
# Words in a licence file, strongest first
FORBIDDEN = (r"non-?\s?commercial", r"\bnc\b", r"by-nc", r"personal use", r"editorial", r"no-?\s?derivatives", r"by-nd", r"all rights reserved")
CREDIT = (r"cc-by", r"creative commons attribution", r"licenses/by/", r"attribution")
FREE = (r"\bcc0\b", r"public domain", r"publicdomain")


def find(folder):
    """Every model with its kind. A zip or a folder is one model."""
    for kind in KINDS:
        top = os.path.join(folder, kind)
        if not os.path.isdir(top):
            continue
        for f in sorted(os.listdir(top)):
            path = os.path.join(top, f)
            if os.path.isdir(path) or f.lower().endswith(MODELS + (".zip",)):
                yield kind, path


def neat(path, kind, taken):
    base = re.sub(r"[^a-z0-9]+", "_", os.path.splitext(os.path.basename(path))[0].lower()).strip("_")[:40] or "model"
    name = f"{kind.rstrip('s')}_{base}"
    n = 2
    while name in taken:
        name = f"{kind.rstrip('s')}_{base}_{n}"
        n += 1
    return name


def digest(path):
    h = hashlib.sha256()
    files = [path] if os.path.isfile(path) else sorted(os.path.join(r, f) for r, _, fs in os.walk(path) for f in fs)
    for f in files:
        with open(f, "rb") as s:
            while block := s.read(1 << 20):
                h.update(block)
    return h.hexdigest()


def unpack(path, folder):
    """Opens a zip safely: nothing outside the folder, no links, no huge surprise. Zips inside it are opened once."""
    with zipfile.ZipFile(path) as z:
        if sum(i.file_size for i in z.infolist()) > BIGGEST:
            raise ValueError("the zip is larger than 2 GB when it is opened")
        for i in z.infolist():
            to = os.path.realpath(os.path.join(folder, i.filename))
            if not to.startswith(os.path.realpath(folder) + os.sep) or (i.external_attr >> 28) == 0xA:
                continue
            z.extract(i, folder)


def choose(folder):
    """The best model file: GLB or glTF first, then FBX, then OBJ, and the biggest of those."""
    found = [os.path.join(r, f) for r, _, fs in os.walk(folder) for f in fs if f.lower().endswith(MODELS) and "__MACOSX" not in r]
    if not found:
        return None
    rank = {".glb": 0, ".gltf": 0, ".fbx": 1, ".obj": 2}
    return min(found, key=lambda f: (rank[os.path.splitext(f)[1].lower()], -os.path.getsize(f)))


def licence(folder):
    """What the files say. It only reads; the owner decides when nothing is written down."""
    for r, _, fs in os.walk(folder):
        for f in sorted(fs):
            if not f.lower().endswith((".txt", ".md", ".html", ".rtf")) and "licen" not in f.lower():
                continue
            with open(os.path.join(r, f), encoding="utf-8", errors="ignore") as s:
                text = s.read(200000)
            low = text.lower()
            for words, answer in ((FORBIDDEN, "forbidden"), (CREDIT, "credit"), (FREE, "free")):
                if any(re.search(w, low) for w in words):
                    return answer, " ".join(text.split())[:600]
    return "unknown", ""


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    end = os.path.splitext(path)[1].lower()
    if end in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=path)
    elif end == ".fbx":
        bpy.ops.import_scene.fbx(filepath=path)
    else:
        bpy.ops.wm.obj_import(filepath=path)
    return [o for o in bpy.context.scene.objects if o.type == "MESH" and len(o.data.polygons) and not o.hide_render]


def count(o):
    o.data.calc_loop_triangles()
    return len(o.data.loop_triangles)


def pick(o):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def join(parts, name):
    bones = any(m.type == "ARMATURE" for o in parts for m in o.modifiers)
    depth = bpy.context.evaluated_depsgraph_get()
    made = []
    for o in parts:                                              # keeps the shape the maker sees, with every modifier
        mesh = bpy.data.meshes.new_from_object(o.evaluated_get(depth), preserve_all_data_layers=True, depsgraph=depth)
        mesh.transform(o.matrix_world)
        if o.matrix_world.determinant() < 0:
            mesh.flip_normals()
        for i, layer in enumerate(mesh.uv_layers):               # parts only keep their UVs together under one name
            layer.name = f"UV{i}"
        new = bpy.data.objects.new(o.name, mesh)
        bpy.context.collection.objects.link(new)
        made.append(new)
    bpy.ops.object.select_all(action="DESELECT")
    for o in made:
        o.select_set(True)
    bpy.context.view_layer.objects.active = made[0]
    if len(made) > 1:
        bpy.ops.object.join()
    whole = bpy.context.view_layer.objects.active
    whole.name = whole.data.name = name
    for o in list(bpy.data.objects):
        if o != whole:
            bpy.data.objects.remove(o)
    return whole, bones


def points(o):
    v = np.empty(len(o.data.vertices) * 3)
    o.data.vertices.foreach_get("co", v)
    return v.reshape(-1, 3)


def ground(o, kind, notes):
    """Finds the unit, then puts the middle of the model on the ground."""
    v = points(o)
    size = v.max(0) - v.min(0)
    _, _, side, least, most = KINDS[kind]
    measure = {"height": size[2], "length": max(size[0], size[1]), "longest": size.max()}[side]
    unit = next((u for u in UNITS if least <= measure * u <= most), None)
    if unit is None:
        unit = 1
        notes.append(f"strange size: {side} {measure:.2f} m")
    elif unit != 1:
        notes.append(f"the size was in another unit, times {unit}")
    low, high = v.min(0), v.max(0)
    o.data.transform(Matrix.Scale(unit, 4) @ Matrix.Translation(-Vector(((low[0] + high[0]) / 2, (low[1] + high[1]) / 2, low[2]))))
    return [round(float(s * unit), 3) for s in size]


def reduce(o, goal):
    pick(o)
    for _ in range(10):
        now = count(o)
        if now <= goal * 1.02:
            break
        m = o.modifiers.new("fewer", "DECIMATE")
        m.ratio = max(goal / now, .25)                           # one very big step would damage thin parts
        m.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=m.name)
        if count(o) >= now:
            break
    return count(o)


def source(socket):
    """The picture behind a material input, and which colour channel is used."""
    channel, seen = None, 0
    while socket is not None and socket.is_linked and seen < 8:
        seen += 1
        link = socket.links[0]
        node = link.from_node
        if node.type == "TEX_IMAGE":
            return node.image, 3 if link.from_socket.name == "Alpha" else channel
        if node.type in ("SEPARATE_COLOR", "SEPRGB"):
            channel = list(node.outputs).index(link.from_socket)
        socket = next((s for s in node.inputs if s.is_linked and s.type in ("RGBA", "VECTOR", "VALUE")), None)
    return None, None


def pixels(image, size):
    """A copy of a picture, no larger than size, as numbers from 0 to 1."""
    if image is None or not image.has_data and not image.size[0]:
        return None
    copy = image.copy()
    copy.colorspace_settings.name = image.colorspace_settings.name
    big = max(copy.size)
    if not big:
        return None
    if big > size:
        copy.scale(max(1, copy.size[0] * size // big), max(1, copy.size[1] * size // big))
    a = np.empty(copy.size[0] * copy.size[1] * 4, np.float32)
    copy.pixels.foreach_get(a)
    a = a.reshape(copy.size[1], copy.size[0], 4)
    bpy.data.images.remove(copy)
    return a


def write(a, path, colour):
    i = bpy.data.images.new("out", a.shape[1], a.shape[0], alpha=True)
    i.colorspace_settings.name = "sRGB" if colour else "Non-Color"
    i.alpha_mode = "CHANNEL_PACKED"
    i.pixels.foreach_set(a.astype(np.float32).ravel())
    i.filepath_raw, i.file_format = path, "PNG"
    i.save()
    bpy.data.images.remove(i)


def fit(a, shape):
    """Same picture in another size, nearest pixel. Only used to line up channels."""
    y = (np.arange(shape[0]) * a.shape[0] / shape[0]).astype(int)
    x = (np.arange(shape[1]) * a.shape[1] / shape[1]).astype(int)
    return a[y][:, x]


def materials(o, folder, size, notes):
    """Writes each material's pictures the way the game reads them. Plain materials that look the same become one."""
    done, places, slots = [], {}, []
    for slot in o.material_slots:
        m = slot.material
        b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m and m.node_tree else None
        value = lambda n, d: b.inputs[n].default_value if b and n in b.inputs else d
        base = tuple(value("Base Color", m.diffuse_color if m else (.7, .7, .7, 1)))
        info = {"metallic": round(float(value("Metallic", 0)), 3), "smoothness": round(1 - float(value("Roughness", .6)), 3),
                "color": [round(float(c), 4) for c in base[:3]], "alpha": 1.0, "cutout": False, "pictures": False, "mesh_colors": False}
        get = lambda n: source(b.inputs[n]) if b and n in b.inputs else (None, None)
        glass = float(value("Transmission Weight", 0)) > .3 or not (b and b.inputs["Alpha"].is_linked) and float(value("Alpha", 1)) < .95
        if glass:
            info["alpha"] = .4
        colour, normal, metal, rough, alpha = (get(n)[0] for n in ("Base Color", "Normal", "Metallic", "Roughness", "Alpha"))
        inks = [l.from_node.type for l in (b.inputs["Base Color"].links if b else ())]
        info["mesh_colors"] = colour is None and bool(o.data.color_attributes) and any(k in ("VERTEX_COLOR", "ATTRIBUTE", "MIX") for k in inks)
        key = (json.dumps(info, sort_keys=True), *(i.name if i else "" for i in (colour, normal, metal, rough, alpha)))
        if key in places:
            slots.append(places[key])
            continue
        number = len(done)
        start = os.path.join(folder, f"m{number}_")
        if any((colour, normal, metal, rough)) and not info["mesh_colors"]:
            info["pictures"] = True
            a = pixels(colour, size)
            if a is None:
                linear = np.array(base[:3])
                a = np.ones((8, 8, 4), np.float32)
                a[..., :3] = np.where(linear < .0031308, linear * 12.92, 1.055 * np.maximum(linear, 1e-6) ** (1 / 2.4) - .055)
            info["cutout"] = alpha is not None and not glass and float((a[..., 3] < .5).mean()) > .01
            if not info["cutout"]:
                a[..., 3] = 1
            write(a, start + "basecolor.png", True)
            n = pixels(normal, size)
            n = n if n is not None else np.tile(np.array([.5, .5, 1, 1], np.float32), (8, 8, 1))
            write(n, start + "normal.png", False)
            mp, rp = pixels(metal, size // 2), pixels(rough, size // 2)
            shape = next((p.shape for p in (rp, mp) if p is not None), (8, 8, 4))
            mask = np.ones(shape, np.float32)
            mask[..., 0], mask[..., 2], mask[..., 3] = info["metallic"], 0, info["smoothness"]
            if mp is not None:
                mask[..., 0] = fit(mp, shape)[..., get("Metallic")[1] or 0]
            if rp is not None:
                mask[..., 3] = 1 - fit(rp, shape)[..., get("Roughness")[1] or 0]
            write(mask, start + "mask.png", False)
        places[key] = number
        slots.append(number)
        done.append(info)
    index = np.zeros(len(o.data.polygons), np.int32)
    o.data.polygons.foreach_get("material_index", index)
    index = np.array(slots or [0])[np.clip(index, 0, max(0, len(slots) - 1))]
    if not done:
        done = [{"metallic": 0, "smoothness": .4, "color": [.7, .7, .7], "alpha": 1.0, "cutout": False, "pictures": False, "mesh_colors": False}]
        notes.append("no materials, so it is grey")
    o.data.materials.clear()
    for i in range(len(done)):
        o.data.materials.append(bpy.data.materials.new(f"m{i}"))
    o.data.polygons.foreach_set("material_index", index.astype(np.int32))
    if len(done) > 6:
        notes.append(f"{len(done)} materials, slow on phones: ask ChatGPT for one picture sheet")
    return done


def picture(o, path):
    """A small preview as the maker coloured it."""
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples, s.cycles.use_denoising = 12, False
    s.render.resolution_x = s.render.resolution_y = 384
    v = points(o)
    centre, far = Vector((v.max(0) + v.min(0)) / 2), float(np.linalg.norm(v.max(0) - v.min(0)))
    eye = bpy.data.objects.new("eye", bpy.data.cameras.new("eye"))
    way = Vector((.75, -1, .45)).normalized()
    eye.location = centre + way * far * 1.6
    eye.rotation_euler = way.to_track_quat("Z", "Y").to_euler()
    eye.data.lens, eye.data.clip_end = 50, far * 10
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.rotation_euler = 3, (.8, .2, .6)
    for x in (eye, sun):
        bpy.context.collection.objects.link(x)
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (.6, .7, .8, 1)
    s.world, s.camera = world, eye
    s.view_settings.view_transform = "Standard"
    s.view_settings.exposure = -.6
    s.render.image_settings.file_format = "JPEG"
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)
    for x in (eye, sun):
        bpy.data.objects.remove(x)


def bring(kind, path, name, temp):
    notes, stop = [], None
    if path.lower().endswith(".zip"):
        unpack(path, temp)
        for inner in [os.path.join(r, f) for r, _, fs in os.walk(temp) for f in fs if f.lower().endswith(".zip")]:
            unpack(inner, os.path.splitext(inner)[0])
        folder = temp
    else:
        folder = path if os.path.isdir(path) else None
    model = choose(folder) if folder else path
    said, text = licence(folder) if folder else ("unknown", "")
    if said == "forbidden":
        stop = "the licence file does not allow use in a game that earns money"
    elif said == "credit":
        notes.append("needs a credit line in CREDITS.md")
    elif said == "unknown":
        notes.append("no licence found: ask the owner who made it")
    if model is None:
        return {"name": name, "kind": kind, "status": "STOP", "notes": ["no GLB, glTF, FBX or OBJ inside"], "licence": said}
    if stop:
        return {"name": name, "kind": kind, "status": "STOP", "notes": [stop], "licence": said, "licence_text": text}
    parts = load(model)
    if not parts:
        return {"name": name, "kind": kind, "status": "STOP", "notes": ["the file has no shapes in it"], "licence": said}
    names = " ".join(o.name.lower() for o in parts)
    whole, bones = join(parts, name + "_LOD0")
    before, limit = count(whole), KINDS[kind][0]
    size = ground(whole, kind, notes)
    if kind in ("cars", "bikes"):
        notes.append("parked only" + (", it has wheel parts, so it can be made drivable" if "wheel" in names or "tire" in names or "tyre" in names else ": the wheels are not separate parts"))
    if kind == "people":
        notes.append("needs the game's skeleton before it can walk" + (", its own bones were left out" if bones else ""))
    out = os.path.join(OUT, name)
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    flat = not whole.data.uv_layers
    picture(whole, os.path.join(out, "preview.jpg"))           # before the materials are taken apart
    done = materials(whole, out, KINDS[kind][1], notes)
    if flat and any(m["pictures"] for m in done):
        notes.append("no UV map, so its pictures cannot show")
    if before > 3_000_000:
        notes.append("very heavy source")
    numbers = [reduce(whole, limit)]
    if before > limit * 12:
        notes.append("lost over 90% of its triangles: look at it closely")
    if numbers[0] > limit * 1.1:
        notes.append(f"could not go under {limit} triangles")
    for lod, share in ((1, .4), (2, .12)):
        far = whole.copy()
        far.data = whole.data.copy()
        far.name = far.data.name = f"{name}_LOD{lod}"
        bpy.context.collection.objects.link(far)
        numbers.append(reduce(far, max(60, int(numbers[0] * share))))
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.fbx(filepath=os.path.join(out, name + ".fbx"), use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_ALL",
                             axis_forward="-Z", axis_up="Y", bake_space_transform=True, mesh_smooth_type="FACE", path_mode="STRIP", bake_anim=False, colors_type="LINEAR")
    return {"name": name, "kind": kind, "status": "CHECK" if notes else "READY", "notes": notes, "licence": said, "licence_text": text,
            "size": size, "before": before, "triangles": numbers, "materials": done}


def report(items):
    count_of = lambda s: sum(i["status"] == s for i in items)
    lines = ["# New models", "", f"{len(items)} models: {count_of('READY')} READY, {count_of('CHECK')} CHECK, {count_of('STOP')} STOP.", "",
             "| Model | Kind | Status | Triangles before | Close / medium / far | Size (m) | Notes |", "|---|---|---|---|---|---|---|"]
    for i in sorted(items, key=lambda i: (i["status"] != "STOP", i["status"] != "CHECK", i["name"])):
        lines.append(f"| {i['name']} | {i['kind']} | {i['status']} | {i.get('before', '')} | {' / '.join(map(str, i.get('triangles', [])))} | {' x '.join(f'{s:.1f}' for s in i.get('size', []))} | {'; '.join(i['notes'])} |")
    with open(os.path.join(OUT, "report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--from", dest="start", default=os.path.join(ROOT, "Incoming", "Models"))
    p.add_argument("--only")
    p.add_argument("--again", action="store_true", help="also do models that did not change")
    a = p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None if not bpy.app.binary_path else [])
    os.makedirs(OUT, exist_ok=True)
    book = os.path.join(OUT, "catalogue.json")
    items = json.load(open(book, encoding="utf-8"))["models"] if os.path.exists(book) else []
    for kind, path in find(a.start):
        if a.only and a.only.lower() not in path.lower():
            continue
        code, file = digest(path), kind + "/" + os.path.basename(path)
        old = next((i for i in items if i["file"] == file), None)
        if old and old["code"] == code and not a.again:
            continue
        twin = next((i for i in items if i["code"] == code and i["file"] != file), None)
        if twin:
            print("the same model again, skipped:", file, "=", twin["name"])
            continue
        name = old["name"] if old else neat(path, kind, {i["name"] for i in items})
        with tempfile.TemporaryDirectory() as temp:
            try:
                item = bring(kind, path, name, temp)
            except Exception as e:                               # one broken file must not stop the other ninety-nine
                item = {"name": name, "kind": kind, "status": "STOP", "notes": [f"could not be read: {type(e).__name__}: {' '.join(str(e).split())[:160]}"], "licence": "unknown"}
        item.update(file=file, code=code)
        if item["status"] == "STOP":
            shutil.rmtree(os.path.join(OUT, name), ignore_errors=True)
        items = [i for i in items if i["file"] != file] + [item]
        with open(book, "w", encoding="utf-8") as f:             # after each one, so nothing is lost when it is interrupted
            json.dump({"models": items}, f, indent=1)
        report(items)
        print(item["status"], name, item.get("triangles", ""), "; ".join(item["notes"]))


main()
