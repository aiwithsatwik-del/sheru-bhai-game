"""Bakes the light of the mansion rooms into one picture for each room, and writes the GLB.

Usage: python bake_inside_light.py DIR --glb               makes the second UV map and writes mansion_inside.glb, then
       python bake_inside_light.py DIR [room ...]          light for these rooms (no names = all)
DIR holds NAME.blend and lamps_blender.json from build_mansion_inside.py, build_mansion_wing.py or build_garage.py and other town buildings.
Pictures: light_<room>.png, linear, no alpha. Red is daylight through the windows, green is lamp light.
Stored value = square root of (light / 4), so the game reads  light = 4 * value * value.
OUTSIDE=mansion_lod1.blend (environment) adds the house around the rooms, so its roofs shade the windows.
Second UV map: UVLight. Big parts have their own place in the picture. Every small part (a lamp, a book) has one 4 pixel spot.
"""
import ctypes
import glob
import json
import math
import os
import sys

import bpy
import bmesh  # noqa: E402  only there once bpy is loaded
import numpy as np
from mathutils import Vector

DIR = os.path.abspath(sys.argv[1])
WANT = sys.argv[2:]
NAME = next(f[:-6] for f in sorted(os.listdir(DIR)) if f.endswith(".blend") and not f.endswith("_uv.blend"))
INSIDE = NAME if NAME.startswith("mansion") else NAME + "_inside"      # a town building keeps its rooms in a file of their own
SAMPLES = int(os.environ.get("SAMPLES", 40))
SUN = Vector((-.314, .591, -.743))                         # the way the sun shines in the game at noon
SIZE = {"room_hall": 2048, "room_workshop": 2048, "room_tearoom": 2048, "room_auctionhall": 2048}
PAINTED = ("cloth", "paint", "plaster", "steel", "rubber")          # these take their colour from the mesh
COLOUR = {"warm": (1, 1, 1), "fire": (1, 1, 1), "screen": (.7, .7, .7)}
NOLIGHT = {"light", "glow", "screen"}                              # they glow by themselves
lib = ctypes.CDLL(glob.glob(os.path.join(bpy.utils.resource_path("LOCAL"), "..", "lib", "libOpenImageDenoise.so*"))[0])       # comes with bpy
size = lambda o: SIZE.get(o.name, 1024)


def pieces(me):
    """Numbers the connected parts of a mesh, one number for each face."""
    boss = np.arange(len(me.vertices))
    ends = np.empty(len(me.edges) * 2, int)
    me.edges.foreach_get("vertices", ends)
    a, b = ends[::2], ends[1::2]
    while True:
        low = np.minimum(boss[a], boss[b])
        new = boss.copy()
        np.minimum.at(new, a, low), np.minimum.at(new, b, low)
        new = new[new]
        if (new == boss).all():
            break
        boss = new
    first = np.empty(len(me.polygons), int)
    me.polygons.foreach_get("loop_start", first)
    corner = np.empty(len(me.loops), int)
    me.loops.foreach_get("vertex_index", corner)
    return np.unique(boss[corner[first]], return_inverse=True)[1]


def clean(px):
    """Takes the grain out of a baked picture. Empty places first get the colour of the nearest part, so edges stay clean."""
    from scipy.ndimage import distance_transform_edt
    near = distance_transform_edt(px <= 0, return_distances=False, return_indices=True)
    full = np.ascontiguousarray(np.repeat(px[tuple(near)][..., None], 3, 2), np.float32)
    out = np.zeros_like(full)
    for f in ("oidnNewDevice", "oidnNewFilter"):
        getattr(lib, f).restype = ctypes.c_void_p
    P, I = ctypes.c_void_p, ctypes.c_size_t
    device = P(lib.oidnNewDevice(0))
    lib.oidnCommitDevice(device)
    f = P(lib.oidnNewFilter(device, b"RT"))
    h, w = px.shape
    for name, a in ((b"color", full), (b"output", out)):
        lib.oidnSetSharedFilterImage(f, name, a.ctypes.data_as(P), 3, I(w), I(h), I(0), I(0), I(0))
    lib.oidnSetFilterBool(f, b"hdr", True)
    lib.oidnCommitFilter(f), lib.oidnExecuteFilter(f)
    lib.oidnReleaseFilter(f), lib.oidnReleaseDevice(device)
    assert out.max() > 0, "the grain filter gave nothing"
    return out.mean(2)


def smooth(px, skip, reach=6, near=3.5, alike=.045, times=2):
    """Takes soft blotches out of a stored picture (0 to 1) and keeps hard edges, such as sun on the floor. skip: rows at the top with the small parts."""
    top, a = px[:skip], px[skip:].astype(np.float32)
    for _ in range(times):
        wide = np.pad(a, reach, mode="edge")
        total, weight = np.zeros_like(a), np.zeros_like(a)
        for y in range(-reach, reach + 1):
            for x in range(-reach, reach + 1):
                if x * x + y * y > reach * reach:
                    continue
                b = wide[reach + y:reach + y + a.shape[0], reach + x:reach + x + a.shape[1]]
                w = np.exp(-((b - a) / alike) ** 2 / 2) * math.exp(-(x * x + y * y) / near ** 2 / 2)
                total += w * b
                weight += w
        a = total / weight
    return np.concatenate([top, a])


def sort(o):
    """Tells big parts from small ones, and gives each small part its spot in the picture."""
    me, n = o.data, size(o)
    part = pieces(me)
    area = np.array([p.area for p in me.polygons])
    total = np.bincount(part, area)
    names = [m.name for m in me.materials]
    metal = np.array([names[p.material_index] in ("gold", "crystal", "steel") for p in me.polygons])
    glow = np.array([names[p.material_index] in NOLIGHT for p in me.polygons])
    small = (total[part] < .05) | (metal & (total[part] < .5)) | glow
    ids = np.unique(part[small])
    across = n // 4
    return part, small, {i: (k % across, k // across) for k, i in enumerate(ids)}


def pack(me, uv, use, wide, high):
    """Puts the UV islands of the faces in `use` into wide x high pixels, all at the same scale. Changes uv.

    Blender's own packer shrinks everything to almost nothing when a room has thousands of small islands.
    """
    faces = np.flatnonzero(use)
    start = np.array([p.loop_start for p in me.polygons])
    count = np.array([p.loop_total for p in me.polygons])
    area = np.array([p.area for p in me.polygons])
    vert = np.empty(len(me.loops), int)
    me.loops.foreach_get("vertex_index", vert)
    boss = {f: f for f in faces.tolist()}

    def top(f):
        while boss[f] != f:
            boss[f] = boss[boss[f]]
            f = boss[f]
        return f

    seen = {}
    key = np.round(uv * 1e5).astype(int)
    for f in faces.tolist():                               # faces that share an edge in the UV map belong together
        ring = [(vert[k], key[k, 0], key[k, 1]) for k in range(start[f], start[f] + count[f])]
        for a, b in zip(ring, ring[1:] + ring[:1]):
            e = (a, b) if a < b else (b, a)
            if e in seen:
                boss[top(f)] = top(seen[e])
            seen[e] = f
    groups = {}
    for f in faces.tolist():
        groups.setdefault(top(f), []).append(f)
    islands = []

    def level(g):
        """The island at its true size in metres, turned so that its box is smallest. Also says how much of the box it fills."""
        loops = np.concatenate([np.arange(start[f], start[f] + count[f]) for f in g])
        q = uv[loops].astype(float)
        flat, turns = 0, set()
        for f in g:
            r = uv[start[f]:start[f] + count[f]].astype(float)
            d = np.roll(r, -1, 0) - r
            flat += abs((r[:, 0] * np.roll(r[:, 1], -1) - r[:, 1] * np.roll(r[:, 0], -1)).sum()) / 2
            if len(turns) < 40:
                turns |= {round(math.atan2(y, x) % (math.pi / 2), 3) for x, y in d if x or y}
        best = None
        for a in turns or {0}:
            c, t = math.cos(a), math.sin(a)
            p = q @ np.array([[c, -t], [t, c]])
            k = np.ptp(p, axis=0)
            if best is None or k[0] * k[1] < best[0] - 1e-12:
                best = (k[0] * k[1], p)
        q = (best[1] - best[1].min(0)) * math.sqrt(area[g].sum() / max(flat, 1e-12))
        if q[:, 1].max() > q[:, 0].max():
            q = q[:, ::-1]
        return loops, q, q.max(0), flat / max(best[0], 1e-12)

    def quads(g):
        """Cuts a frame into its bars, so the empty middle takes no room: only triangles that share their longest edge stay together."""
        pair = {}
        for f in g:
            ring = [k for k in range(start[f], start[f] + count[f])]
            k = max(range(len(ring)), key=lambda k: np.hypot(*(uv[ring[k]] - uv[ring[k - 1]])))
            pair.setdefault(tuple(sorted((vert[ring[k]], vert[ring[k - 1]]))), []).append(f)
        return pair.values()

    for g in groups.values():
        i = level(g)
        islands += [level(q)[:3] for q in quads(g)] if len(g) > 4 and i[3] < .4 and i[2].prod() > .05 else [i[:3]]
    box = np.array([i[2] for i in islands])

    def fit(scale):
        size = np.ceil(box * scale).astype(int) + 3        # one pixel of its own colour around it, and a gap
        if size[:, 0].max() > wide:
            return None
        order = np.lexsort((-size[:, 0], -size[:, 1]))
        at = np.zeros_like(size)
        shelves, y = [], 0                                 # [y, height, x used so far]
        for i in order.tolist():
            w, h = size[i].tolist()
            for s in shelves:
                if h <= s[1] and s[2] + w <= wide:
                    break
            else:
                s = [y, h, 0]
                y += h
                if y > high:
                    return None
                shelves.append(s)
            at[i] = s[2], s[0]
            s[2] += w
        return at

    lo, hi = 0., wide / box[:, 0].max()
    for _ in range(14):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if fit(mid) is not None else (lo, mid)
    at = fit(lo)
    for (loops, q, _), corner in zip(islands, at):
        uv[loops] = (q * lo + corner + 1.5) / wide
    print("islands", len(islands), "pixels for a metre", round(lo, 1), "filled", round(area[faces].sum() * lo * lo / wide / high, 2))


def unwrap(o):
    """Makes UVLight."""
    me, n = o.data, size(o)
    part, small, spot = sort(o)
    strip = (math.ceil(len(spot) / (n // 4)) * 4 + 4) / n
    layer = me.uv_layers.new(name="UVLight")
    me.uv_layers.active = layer
    for p, s in zip(me.polygons, small):
        p.select = not s
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_mode(type="FACE")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0, area_weight=0)
    bpy.ops.object.mode_set(mode="OBJECT")
    layer = me.uv_layers["UVLight"]
    uv = np.empty(len(me.loops) * 2, np.float32)
    layer.data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    pack(me, uv, ~small, n, n - round(strip * n))
    for p, s, q in zip(me.polygons, small, part):
        if s:
            x, y = spot[q]
            uv[p.loop_start:p.loop_start + p.loop_total] = ((x * 4 + 2) / n, 1 - (y * 4 + 2) / n)
    layer.data.foreach_set("uv", uv.ravel())
    me.uv_layers.active_index = 0
    me.uv_layers[0].active_render = True
    print(o.name, "small parts", len(spot), "strip", round(strip, 3))


def scene():
    sc = bpy.context.scene
    lamps = []
    for l in json.load(open(os.path.join(DIR, "lamps_blender.json"))):
        d = bpy.data.lights.new("lamp", "POINT")
        d.energy, d.shadow_soft_size, d.color = l["power"], l["size"], COLOUR[l["colour"]]
        o = bpy.data.objects.new("lamp", d)
        o.location = l["at"]
        sc.collection.objects.link(o)
        lamps.append(o)
    d = bpy.data.lights.new("sun", "SUN")
    d.energy, d.angle = 4, .03
    sun = bpy.data.objects.new("sun", d)
    sun.rotation_euler = SUN.to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(sun)
    w = bpy.data.worlds.new("sky")
    sc.world = w
    w.use_nodes = True
    xs, ys, holes = {-150., 150.}, {-150., 150.}, []        # flat ground with a hole for each swimming pool
    for p in json.load(open(os.path.join(DIR, NAME + ".json"))).get("pools", []):
        (a, _, b), (c, _, d) = p["min"], p["max"]
        holes.append((-c, -a, -d, -b))
        xs |= {-c, -a}
        ys |= {-d, -b}
    xs, ys = sorted(xs), sorted(ys)
    me = bpy.data.meshes.new("ground")
    faces = [[(x0, y0, -.05), (x1, y0, -.05), (x1, y1, -.05), (x0, y1, -.05)] for x0, x1 in zip(xs, xs[1:]) for y0, y1 in zip(ys, ys[1:]) if (x0, x1, y0, y1) not in holes]
    me.from_pydata([v for f in faces for v in f], [], [range(i * 4, i * 4 + 4) for i in range(len(faces))])
    ground = bpy.data.objects.new("ground", me)
    sc.collection.objects.link(ground)
    outside = os.environ.get("OUTSIDE")
    if outside:                                            # roofs and walls that keep the sun out. Glass lets it through
        with bpy.data.libraries.load(os.path.abspath(outside)) as (have, get):
            get.objects = [n for n in have.objects if not n.startswith("door_")]
        for o in get.objects:
            sc.collection.objects.link(o)
            clear = {i for i, slot in enumerate(o.material_slots) if slot.material.name.split(".")[0] in ("glass", "light")}
            b = bmesh.new()
            b.from_mesh(o.data)
            bmesh.ops.delete(b, geom=[f for f in b.faces if f.material_index in clear], context="FACES")
            b.to_mesh(o.data), b.free()
    m = bpy.data.materials.new("ground")
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.35, .35, .3, 1)
    ground.data.materials.append(m)
    for o in bpy.data.objects:                             # shutters and doors stand open, the outside is not needed
        o.hide_render = INSIDE != NAME and o.type == "MESH" and not o.name.startswith(("room_", "ground"))
    if "clear" in bpy.data.materials:
        t = bpy.data.materials["clear"].node_tree
        glass = t.nodes.new("ShaderNodeBsdfTransparent")
        glass.inputs[0].default_value = (.85, .88, .9, 1)
        t.links.new(glass.outputs[0], t.nodes["Material Output"].inputs[0])
    for m in bpy.data.materials:                           # metal takes no soft light, so bake it as if it were painted
        p = m.node_tree.nodes["Principled BSDF"]
        p.inputs["Metallic"].default_value, p.inputs["Roughness"].default_value = 0, 1
        p.inputs["Specular IOR Level"].default_value = 0
        if m.name in PAINTED:
            a = m.node_tree.nodes.new("ShaderNodeVertexColor")
            a.layer_name = "Col"
            m.node_tree.links.new(a.outputs[0], p.inputs["Base Color"])
    c = sc.cycles
    sc.render.engine = "CYCLES"
    c.samples, c.use_denoising, c.max_bounces, c.diffuse_bounces = SAMPLES, True, 6, 5
    c.sample_clamp_indirect = 3
    sc.render.threads_mode, sc.render.threads = "FIXED", int(os.environ.get("THREADS", 4))
    sc.render.use_persistent_data = True
    sc.render.bake.margin = 3
    return sun, lamps


def mood(day, sun, lamps):
    sun.hide_render = not day
    for o in lamps:
        o.hide_render = day
    back = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    back[0].default_value, back[1].default_value = (1, 1, 1, 1), 1.6 if day else 0
    for m in bpy.data.materials:
        if m.name in NOLIGHT:
            m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0 if day else 1.5


def bake(o, part, small, spot):
    me, n = o.data, size(o)
    if "Lit" not in me.color_attributes:
        me.color_attributes.new("Lit", "FLOAT_COLOR", "POINT")
    image = bpy.data.images.new("light", n, n, float_buffer=True)
    image.colorspace_settings.name = "Non-Color"
    for m in me.materials:
        t = m.node_tree.nodes.get("bake") or m.node_tree.nodes.new("ShaderNodeTexImage")
        t.name, t.image = "bake", image
        m.node_tree.nodes.active = t
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    me.uv_layers.active = me.uv_layers["UVLight"]
    want = dict(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, use_clear=True, uv_layer="UVLight")
    bpy.ops.object.bake(target="IMAGE_TEXTURES", margin=3, **want)
    px = np.empty(n * n * 4, np.float32)
    image.pixels.foreach_get(px)
    px = clean(px.reshape(n, n, 4)[..., :3].mean(2))
    me.color_attributes.active_color = me.color_attributes["Lit"]
    bpy.ops.object.bake(target="VERTEX_COLORS", **want)
    lit = np.empty(len(me.vertices) * 4, np.float32)
    me.color_attributes["Lit"].data.foreach_get("color", lit)
    lit = lit.reshape(-1, 4)[:, :3].mean(1)
    sums = {}
    for p, s, q in zip(me.polygons, small, part):
        if s:
            t = sums.setdefault(q, [0, 0])
            v = [lit[i] for i in p.vertices]
            t[0] += sum(v)
            t[1] += len(v)
    for q, (total, count) in sums.items():
        x, y = spot[q]
        px[n - (y + 1) * 4:n - y * 4, x * 4:x * 4 + 4] = total / count
    bpy.data.images.remove(image)
    return px


def main():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(DIR, NAME + (".blend" if WANT == ["--glb"] else "_uv.blend")))
    rooms = [o for o in bpy.data.objects if o.name.startswith("room_")]
    if WANT == ["--glb"]:
        for o in rooms:
            unwrap(o)
        for m in bpy.data.materials:                       # keep the colours in the mesh for the materials that need them
            if m.name in (*PAINTED, "light", "glow"):
                a = m.node_tree.nodes.new("ShaderNodeVertexColor")
                a.layer_name = "Col"
                m.node_tree.links.new(a.outputs[0], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
        for m in bpy.data.materials:
            m.use_backface_culling = m.name not in ("leaf", "cloth")
        for o in bpy.data.objects:
            o.data.color_attributes.active_color = o.data.color_attributes["Col"]
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(DIR, NAME + "_uv.blend"))
        town = INSIDE != NAME
        write = lambda file, want: ([o.select_set(want(o)) for o in bpy.data.objects], bpy.ops.export_scene.gltf(filepath=os.path.join(DIR, file + ".glb"), use_selection=True, export_vertex_color="ACTIVE", export_all_vertex_colors=False))
        write(INSIDE, lambda o: not town or o.name.startswith("room_"))
        for i in range(3 if town else 0):                  # the outside, with its moving parts in the first file
            write(f"{NAME}_lod{i}", lambda o: o.name.endswith(f"_LOD{i}") or i == 0 and "_LOD" not in o.name and not o.name.startswith("room_"))
        return
    sun, lamps = scene()
    from PIL import Image
    for o in rooms:
        if WANT and o.name[5:] not in WANT:
            continue
        info = sort(o)
        out = np.zeros((size(o), size(o), 3), np.uint8)
        for channel, day in enumerate((True, False)):
            mood(day, sun, lamps)
            px = bake(o, *info)
            print(o.name, "day" if day else "lamps", "middle", round(float(np.median(px[px > 0])), 3), "high", round(float(np.percentile(px, 99)), 2), flush=True)
            skip = math.ceil(len(info[2]) / (size(o) // 4)) * 4 + 4
            out[..., channel] = np.rint(smooth((np.sqrt(np.clip(px, 0, 4) / 4))[::-1], skip) * 255)
        Image.fromarray(out).save(os.path.join(DIR, f"light_{o.name[5:]}.png"))


main()
