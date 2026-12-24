"""The full inside of a light car: a simple mesh that carries the looks of a detailed one in its pictures.

Used by the car files in this folder. Needs: pip install bpy numpy meshoptimizer scipy fast-simplification pillow

1. `simple` keeps what can be seen through the windows and the open doors, and brings it down to a few thousand triangles.
2. `unwrap` lays all inside parts of one car out on one picture, with more room for the dashboard and the steering wheel.
3. `bake` copies colour, small shapes, metal, roughness and soft shadows from the detailed inside to that picture.
4. `attach` puts the inside into the close version of the car. Door panels become part of their doors.
"""
import os
import time


from common import *  # noqa
import bmesh  # noqa: E402  (only there after bpy)
from scipy import ndimage  # noqa: E402

INSIDE = "Car inside"


def skin_of(p, cell):
    """One closed, clean surface around loose sheets and pieces, about one cell outside of them."""
    from scipy.ndimage import distance_transform_edt, gaussian_filter
    from skimage.measure import marching_cubes
    low = p.min((0, 1)) - 5 * cell
    shape = np.ceil((p.max((0, 1)) + 5 * cell - low) / cell).astype(int) + 1
    empty = np.ones(shape, bool)
    longest = np.max([np.linalg.norm(p[:, i] - p[:, i - 1], axis=1) for i in range(3)], 0)
    steps = np.clip(np.ceil(longest / (cell * .7)).astype(int), 1, 4000)
    for k in np.unique(steps):                          # points closer than a cell, all over every triangle
        a, b = np.meshgrid(np.arange(k + 1), np.arange(k + 1))
        a, b = a[a + b <= k] / k, b[a + b <= k] / k
        some = p[steps == k]
        for chunk in np.array_split(some, max(1, len(some) * len(a) // 3000000)):
            q = chunk[:, None, 0] * (1 - a - b)[None, :, None] + chunk[:, None, 1] * a[None, :, None] + chunk[:, None, 2] * b[None, :, None]
            empty[tuple(np.round((q.reshape(-1, 3) - low) / cell).astype(int).T)] = False
    away = gaussian_filter(np.minimum(distance_transform_edt(empty), 4).astype(np.float32), .6)
    points, t, _, _ = marching_cubes(away, 1.)
    return points * cell + low, t[:, ::-1]


def without_folds(soup, near=.008, eye=(0, .1, .85)):
    """Where the front and the back of a thin wall swapped places, the back would cover the front. This drops the
    back, which is the one that looks away from the people in the car."""
    p, n, m, c = soup.all()
    face = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    face /= np.maximum(np.linalg.norm(face, axis=1, keepdims=True), 1e-12)
    tree = tree_of(p)
    covers = np.zeros(len(p), int)
    for share in ((1, 1, 1), (4, 1, 1), (1, 4, 1), (1, 1, 4)):
        at = np.einsum("ijk,j->ik", p, np.array(share) / sum(share))
        for i, (a, f) in enumerate(zip(at, face)):
            hit = tree.ray_cast(Vector(a + f * 1e-4), Vector(f), near)
            covers[i] += hit[0] is not None and np.dot(face[hit[2]], f) < -.3
    stays = (covers < 2) | (np.einsum("ij,ij->i", face, np.array(eye) - p.mean(1)) > 0)
    s = Soup()
    s.p, s.n, s.m, s.c = [p[stays]], [n[stays]], [m[stays]], [c[stays]]
    return s


def simple(parts, target, shell, look, cell=.006, crumb=.05, angle=45):
    """`parts` is a list of (points, normals). Pieces smaller than `crumb` only stay in the pictures."""
    import fast_simplification
    kept = [p[g] for p, _ in parts for g, lo, hi in pieces(p) if np.linalg.norm(hi - lo) > crumb]
    kept = np.concatenate(kept)
    points, t = skin_of(kept, cell)
    a, b, c = points[t].transpose(1, 0, 2)
    if np.einsum("ij,ij->", np.cross(b - a, c - a), a - points.mean(0)) < 0:
        t = t[:, ::-1]
    count = len(t)
    points, t = fast_simplification.simplify(points.astype(np.float32), t.astype(np.int32), target_count=target * 10, agg=5)[:2]
    tree = tree_of(kept)
    points = np.array([tree.find_nearest(Vector(v))[0] * .85 + Vector(v) * .15 for v in points])       # back onto the real surface
    q = points[t].astype(float)
    n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    q, n = seen(q, np.repeat(n[:, None], 3, 1), shell or tree_of(q), look, (1,))
    soup = without_folds(simplify(smooth(Soup().add(q, n, RUBBER, DARK), 180), target, .01, .0005))
    print("inside part: source", len(kept), "skin", count, "seen", len(q), "simple", soup.count(), "of", target, flush=True)
    return smooth(soup, angle)


def mesh(name, soup, material):
    p, n, _, _ = soup.all()
    points, first, ids = np.unique(np.round(p.reshape(-1, 3), 5), axis=0, return_index=True, return_inverse=True)
    t = ids.reshape(-1, 3)
    ok = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
    ok &= np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1) > 1e-9
    once = np.zeros(len(t), bool)
    once[np.unique(np.sort(t, 1), axis=0, return_index=True)[1]] = True
    ok &= once
    me = bpy.data.meshes.new(name)
    me.from_pydata(p.reshape(-1, 3)[first].tolist(), [], t[ok].tolist())
    me.materials.append(material)
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    me.normals_split_custom_set(n[ok].reshape(-1, 3).tolist())
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return o


def only(objects, active=None):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        o.hide_set(False)
        o.select_set(True)
    bpy.context.view_layer.objects.active = active or objects[0]


def unwrap(objects, important, margin=.003):
    """`important(name, points)` says how much bigger than normal a face should be in the picture."""
    only(objects)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=margin, area_weight=.3, scale_to_bounds=False)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode="OBJECT")
    for o in objects:
        b = bmesh.new()
        b.from_mesh(o.data)
        uv = b.loops.layers.uv.active
        b.faces.ensure_lookup_table()
        todo = set(range(len(b.faces)))
        while todo:                                     # one connected area of the picture at a time
            island, stack = [], [todo.pop()]
            while stack:
                f = b.faces[stack.pop()]
                island.append(f)
                for l in f.loops:
                    for m in l.edge.link_loops:
                        if m.face.index in todo and (m[uv].uv - l.link_loop_next[uv].uv).length < 1e-6 and (m.link_loop_next[uv].uv - l[uv].uv).length < 1e-6:
                            todo.discard(m.face.index)
                            stack.append(m.face.index)
            grow = important(o.name, np.array([f.calc_center_median() for f in island]))
            for f in island:
                for l in f.loops:
                    l[uv].uv *= grow
        b.to_mesh(o.data)
        b.free()
    only(objects)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="FRACTION", margin=margin, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")


def shader(material):
    return next((n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if material.node_tree else None


def see_through(material):
    b = shader(material)
    return bool(b and b.inputs["Alpha"].is_linked)


def show(materials, sockets):
    """Makes every material glow with its own values, so they can be baked. One name gives a colour, three give
    red, green and blue. "glow" is a number set on the material, for screens and lamps."""
    back = []
    for m in materials:
        b, tree = shader(m), m.node_tree
        out = next(n for n in tree.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
        light = tree.nodes.new("ShaderNodeEmission")
        mix = tree.nodes.new("ShaderNodeCombineColor")
        if len(sockets) > 1:
            tree.links.new(mix.outputs[0], light.inputs["Color"])
        for i, name in enumerate(sockets):
            goal = mix.inputs[i] if len(sockets) > 1 else light.inputs["Color"]
            if name == "glow":
                goal.default_value = m.get("glow", 0)
            elif b.inputs[name].is_linked:
                tree.links.new(b.inputs[name].links[0].from_socket, goal)
            else:
                v = b.inputs[name].default_value
                goal.default_value = v if len(sockets) > 1 or hasattr(v, "__len__") else (v, v, v, 1)
        back.append((tree, out, out.inputs[0].links[0].from_socket, (light, mix)))
        tree.links.new(light.outputs[0], out.inputs[0])
    return back


def restore(back):
    for tree, out, socket, made in back:
        tree.links.new(socket, out.inputs[0])
        for n in made:
            tree.nodes.remove(n)


def bake(low, high, material, size, reach=.025, quick=False):
    """Returns the pictures as arrays with values from 0 to 1. `high` objects need Principled materials."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.use_denoising = False
    scene.render.use_simplify = True
    scene.cycles.texture_limit_render = "1024"
    scene.render.bake.margin = max(4, size // 256)
    tree = material.node_tree
    node = tree.nodes.new("ShaderNodeTexImage")
    tree.nodes.active = node
    copies = []                                         # one object, so the detailed inside is prepared only once
    for o in low:
        copies.append(o.copy())
        copies[-1].data = o.data.copy()
        bpy.context.collection.objects.link(copies[-1])
    only(copies)
    bpy.ops.object.join()
    target = copies[0]
    for o in low:
        o.hide_render = True
    decals = [o for o in high if any(see_through(s.material) for s in o.material_slots)]
    solid = [o for o in high if o not in decals]
    for group in (decals, solid):                       # the time grows with the number of objects
        if len(group) > 1:
            only(group)
            bpy.ops.object.join()
            del group[1:]
    high = decals + solid
    used = lambda objects: list({s.material.name: s.material for o in objects for s in o.material_slots}.values())

    def one(kind, sources, samples, size=size, reach=reach):
        image = bpy.data.images.new(kind, size, size, alpha=True, float_buffer=True)
        image.colorspace_settings.name = "Non-Color"
        node.image = image
        scene.cycles.samples = samples
        only([*sources, target], target)
        start = time.time()
        bpy.ops.object.bake(type=kind, use_selected_to_active=True, cage_extrusion=reach, max_ray_distance=reach * 2.5, use_clear=True)
        print(f"baked {kind} in {time.time() - start:.0f} s", flush=True)
        a = np.empty(size * size * 4, np.float32)
        image.pixels.foreach_get(a)
        bpy.data.images.remove(image)
        return a.reshape(size, size, 4)[::-1].copy()

    def smaller(a):
        return (a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) / 4

    def value(sockets, sources):
        """Twice the size and then made smaller, for clean edges."""
        back = show(used(sources), sockets)
        a = one("EMIT", sources, 1 if quick else 2, size * 2)
        if sources is solid:
            a = whole(a, one("EMIT", sources, 1, size * 2, .07))
        restore(back)
        return smaller(a)

    def whole(a, far):
        """Where the simple shape is too far from the detailed one, looks further, then takes the nearest colour."""
        for more in (far, None):
            missed = a[..., 3] < .5
            if more is None:
                y, x = ndimage.distance_transform_edt(missed, return_distances=False, return_indices=True)
                more = a[y, x]
            a = np.where(missed[..., None], more, a)
        return a

    found = {}
    for o in high:
        o.hide_render = o in decals
    found["colour"] = value(["Base Color"], solid)[..., :3]
    surface = value(["Metallic", "Roughness", "glow"], solid)
    found["metal"], found["rough"], found["glow"] = (surface[..., i:i + 1] for i in range(3))
    normal = whole(*(one("NORMAL", solid, 1 if quick else 3, size * 2, r) for r in (reach, .07)))
    turned = normal[..., 2:3] < .45                     # some parts of a source are inside out
    found["normal"] = smaller(np.where(turned, 1 - normal, normal))[..., :3]
    ao, far = one("AO", solid, 8 if quick else 40, size // 2), one("AO", solid, 8, size // 2, .07)
    dark = turned[::4, ::4, 0] & (ao[..., 0] < .15)     # and get no light at all there
    ao[dark, 3] = far[dark, 3] = 0
    found["ao"] = whole(ao, far)[..., :3].repeat(2, 0).repeat(2, 1)
    if decals:                                          # letters and signs lie on top, with their own transparency
        for o in high:
            o.hide_render = o not in decals
        cover = value(["Alpha"], decals)
        colour = value(["Base Color"], decals)
        share = np.clip(cover[..., :1], 0, 1)
        found["colour"] = found["colour"] * (1 - share) + colour[..., :3] * share
    for o in high:
        o.hide_render = False
    bpy.data.objects.remove(target)
    return found


def pictures(found, folder, name, lift=lambda c: c):
    """Saves colour, normal and one picture with shadow, roughness and metal, as the game wants them."""
    from PIL import Image
    def put(a, kind, size=None):
        im = Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))
        if size:
            im = im.resize((size, size), Image.LANCZOS)
        im.save(os.path.join(folder, f"{name}_inside_{kind}.png"))
    def srgb(c):
        c = np.clip(c, 0, 1)
        return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)
    size = len(found["colour"])
    put(srgb(lift(found["colour"])), "basecolor")
    put(found["normal"], "normal")
    put(np.dstack([found["ao"][..., 0], found["rough"][..., 0], found["metal"][..., 0]]), "orm", size // 2)
    if found["glow"].max() > .02:
        put(srgb(lift(found["colour"]) * found["glow"]), "emission", size // 2)


def flat(name, colour, metal=0., rough=.5, glow=0., like=None):
    """A plain material. With `like` it keeps the small shapes (normal picture) of that material."""
    m = like.copy() if like else bpy.data.materials.new(name)
    m.name = name
    m.use_nodes = True
    b = shader(m)
    for socket, v in (("Base Color", (*colour, 1)), ("Metallic", metal), ("Roughness", rough), ("Alpha", 1)):
        for l in list(b.inputs[socket].links):
            m.node_tree.links.remove(l)
        b.inputs[socket].default_value = v
    m["glow"] = glow
    return m


def own_part(p, n, look, pattern=None):
    """A detailed piece for the pictures. Patterns are small shapes in the surface: quilt and holes."""
    name = f"{look}{pattern}"
    m = bpy.data.materials.get(name) or flat(name, *look)
    if pattern and "patterned" not in m:
        m["patterned"] = True
        tree = m.node_tree
        new, link = tree.nodes.new, tree.links.new
        place, cut = new("ShaderNodeNewGeometry"), new("ShaderNodeSeparateXYZ")
        link(place.outputs["Position"], cut.inputs[0])

        def calc(kind, a, b=None):
            c = new("ShaderNodeMath")
            c.operation = kind
            for i, v in enumerate((a, b)):
                if v is None:
                    continue
                if isinstance(v, (int, float)):
                    c.inputs[i].default_value = v
                else:
                    link(v, c.inputs[i])
            return c.outputs[0]

        x, y, z = cut.outputs
        if "quilt" in pattern:                          # diamonds that follow the seat or the door
            along, across = (z, y) if "door" in pattern else (calc("ADD", calc("MULTIPLY", y, -.8), z), x)
            size, power, deep = 45, .5, .008
            waves = [calc("ABSOLUTE", calc("SINE", calc("MULTIPLY", calc(k, along, across), size))) for k in ("ADD", "SUBTRACT")]
            height = calc("POWER", calc("MINIMUM", *waves), power)
        else:                                           # small round holes of a speaker
            deep = .0015
            waves = [calc("SINE", calc("MULTIPLY", v, 700)) for v in (y, z)]
            height = calc("SUBTRACT", 1, calc("GREATER_THAN", calc("MULTIPLY", *waves), .25))
        bump = new("ShaderNodeBump")
        bump.inputs["Distance"].default_value = deep
        link(height, bump.inputs["Height"])
        link(bump.outputs[0], shader(m).inputs["Normal"])
    o = mesh("part", Soup().add(p, n, RUBBER, DARK), m)
    o.data.uv_layers.new(name="UVMap")
    return o


def made(b):
    """Triangles and normals of a small bmesh."""
    bmesh.ops.triangulate(b, faces=b.faces[:])
    bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
    p = np.array([[v.co[:] for v in f.verts] for f in b.faces])
    n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    b.free()
    s = smooth(Soup().add(p, np.repeat(n[:, None], 3, 1), RUBBER, DARK), 40)
    return s.p[0], s.n[0]


def rounded(b, edge):
    bmesh.ops.bevel(b, geom=b.edges[:] + b.verts[:], offset=edge, segments=3, profile=.5, affect="EDGES", clamp_overlap=True)


def block(centre, size, edge, pitch=0., lean=0.):
    """A box with round edges. `pitch` follows a slope, `lean` tips an upright plate backwards."""
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1)
    bmesh.ops.scale(b, vec=size, verts=b.verts[:])
    rounded(b, min(edge, min(size) * .49))
    b.transform(Matrix.Translation(centre) @ Matrix.Rotation(pitch + lean, 4, "X"))
    return made(b)


def disc(centre, radius, thick, pitch=0., side=0.):
    b = bmesh.new()
    bmesh.ops.create_cone(b, cap_ends=True, segments=40, radius1=radius, radius2=radius * .95, depth=thick)
    b.transform(Matrix.Translation(centre) @ Matrix.Rotation(side, 4, "Y") @ Matrix.Rotation(pitch, 4, "X"))
    return made(b)


def wedge(outline, half_width, edge):
    """A side view, given as (y, z) points, made as wide as `half_width` to both sides."""
    b = bmesh.new()
    left, right = ([b.verts.new((x, y, z)) for y, z in outline] for x in (-half_width, half_width))
    b.faces.new(left)
    b.faces.new(right[::-1])
    for i in range(len(outline)):
        j = (i + 1) % len(outline)
        b.faces.new((left[i], right[i], right[j], left[j]))
    bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
    rounded(b, edge)
    return made(b)


def bar(points, radius, flat_by=1.):
    """A round bar through the points. A small `flat_by` makes it a strap."""
    points = [Vector(p) for p in points]
    b = bmesh.new()
    rings = []
    for i, p in enumerate(points):
        d = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
        u = d.cross(Vector((0, 0, 1)) if abs(d.z) < .8 else Vector((1, 0, 0))).normalized()
        v = d.cross(u)
        rings.append([b.verts.new(p + u * math.cos(a) * radius + v * math.sin(a) * radius * flat_by) for a in np.linspace(0, 2 * math.pi, 13)[:-1]])
    for one, two in zip(rings, rings[1:]):
        for k in range(12):
            b.faces.new((one[k], one[k - 1], two[k - 1], two[k]))
    b.faces.new(rings[0])
    b.faces.new(rings[-1][::-1])
    return made(b)


def screen(o, path):
    """Puts a glowing picture on a flat screen, upright and readable for the driver."""
    m = flat("screen " + o.name, (0, 0, 0), 0, .25, 1.)
    tree = m.node_tree
    t = tree.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(path)
    tree.links.new(t.outputs[0], shader(m).inputs["Base Color"])
    o.data.materials.clear()
    o.data.materials.append(m)
    p = np.array([v.co for v in o.data.vertices])
    low, high = p.min(0), p.max(0)
    for u in o.data.uv_layers[:]:
        o.data.uv_layers.remove(u)
    u = o.data.uv_layers.new(name="UVMap")
    for l in o.data.loops:                             # the driver looks towards -Y, so his right is -X
        q = p[l.vertex_index]
        u.data[l.index].uv = (high[0] - q[0]) / (high[0] - low[0]), (q[2] - low[2]) / (high[2] - low[2])


def screen_pictures(folder):
    """Own pictures for the two screens, so no brand shows. Returns the paths of the dials and of the map."""
    from PIL import Image, ImageDraw, ImageFont
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    fonts = os.path.join(root, "Game", "Assets")
    font = next(os.path.join(d, f) for d, _, fs in os.walk(fonts) for f in sorted(fs) if f.startswith("Barlow") and f.endswith(".ttf"))
    letters = lambda size: ImageFont.truetype(font, size)
    gold, white, grey, red = (232, 176, 72), (238, 240, 245), (92, 98, 112), (214, 48, 38)
    dials = Image.new("RGB", (1024, 512), (5, 6, 9))
    d = ImageDraw.Draw(dials)
    d.ellipse((282, 26, 742, 486), outline=(40, 44, 54), width=26)
    d.arc((282, 26, 742, 486), 135, 262, fill=gold, width=26)
    d.arc((282, 26, 742, 486), 370, 405, fill=red, width=26)
    for i in range(10):
        a = math.radians(135 + i * 30)
        x, y = 512 + 178 * math.cos(a), 256 + 178 * math.sin(a)
        d.text((x, y), str(i), font=letters(40), fill=red if i > 7 else white, anchor="mm")
    d.text((512, 236), "0", font=letters(170), fill=white, anchor="mm")
    d.text((512, 336), "km/h", font=letters(44), fill=grey, anchor="mm")
    d.text((512, 420), "N", font=letters(70), fill=gold, anchor="mm")
    for x, words, share in ((130, "FUEL", .8), (894, "OIL", .5)):
        d.text((x, 390), words, font=letters(44), fill=grey, anchor="mm")
        d.arc((x - 100, 150, x + 100, 350), 150, 390, fill=(40, 44, 54), width=18)
        d.arc((x - 100, 150, x + 100, 350), 150, 150 + 240 * share, fill=gold, width=18)
    road = Image.new("RGB", (768, 512), (16, 21, 30))
    d = ImageDraw.Draw(road)
    d.polygon([(520, 0), (768, 0), (768, 512), (640, 512), (590, 300)], fill=(20, 52, 78))
    for line in ([(0, 130), (330, 150), (560, 90)], [(100, 0), (150, 260), (120, 512)], [(330, 0), (330, 512)], [(0, 380), (330, 350), (600, 400)]):
        d.line(line, fill=(66, 74, 90), width=16, joint="curve")
    d.line([(150, 430), (145, 262), (330, 250), (330, 150), (470, 118)], fill=gold, width=16, joint="curve")
    d.polygon([(150, 400), (122, 462), (150, 446), (178, 462)], fill=white)
    d.ellipse((450, 98, 490, 138), fill=red)
    d.rectangle((0, 0, 768, 62), fill=(8, 10, 14))
    d.text((24, 31), "Sheru Bhai", font=letters(44), fill=gold, anchor="lm")
    d.text((744, 31), "18:30", font=letters(44), fill=white, anchor="rm")
    paths = os.path.join(folder, "screen_dials.png"), os.path.join(folder, "screen_map.png")
    dials.save(paths[0])
    road.save(paths[1])
    return paths


def attach(path, low, steering_at):
    """Adds the inside to the close version. `low` has Inside, Card_left, Card_right and Steering_wheel."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    finishes()                                          # the same plain materials as in the other versions
    for o in new:
        for s in o.material_slots:
            s.material = next(m for m in bpy.data.materials if m.name.split(".")[0] == s.material.name.split(".")[0] and m.get("own"))
    for m in [m for m in bpy.data.materials if not m.get("own") and m.name.split(".")[0] in MATERIALS]:
        bpy.data.materials.remove(m)
    for m in bpy.data.materials:                        # clean names again, the game looks for them
        if m.get("own"):
            m.name = m.name.split(".")[0]
    shader(bpy.data.materials[INSIDE]).inputs["Base Color"].default_value = (1, 1, 1, 1)
    for o in low.values():
        c = o.data.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
        c.data.foreach_set("color", np.ones(len(o.data.loops) * 4, np.float32))
        o.data.color_attributes.render_color_index = o.data.color_attributes.active_color_index = 0
    for side in ("left", "right"):
        door = next(o for o in new if o.name.startswith("Door_" + side))
        for a in door.data.color_attributes:
            a.name = "Color"
        door.data.uv_layers.new(name="UVMap")
        for u in low["Card_" + side].data.uv_layers:
            u.name = "UVMap"
        only([low["Card_" + side], door], door)
        bpy.ops.object.join()
        door.name = "Door_" + side
    if "Screens" in low:
        only([low["Screens"], low["Inside"]], low["Inside"])
        bpy.ops.object.join()
    wheel = low["Steering_wheel"]
    wheel.data.transform(Matrix.Translation(-Vector(steering_at)))
    wheel.location = steering_at
    keep = [o for o in new if o.type == "MESH"] + [low["Inside"], wheel]
    total = {}
    for o in keep:
        o.data.calc_loop_triangles()
        total[o.name] = len(o.data.loop_triangles)
    only(keep)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_image_format="NONE",
                              export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_tangents=False, export_animations=False)
    print("lod0 with inside", sum(total.values()), total)
