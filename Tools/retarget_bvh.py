"""Retarget CMU 104_02 to Sheru's in-place walk at 30 fps.

blender.exe --background --python Tools/retarget_bvh.py
Append -- --export to bake the FBX instead of rendering both camera views.
The original rig and recording are read-only.
"""
import sys
import math
import tempfile
from pathlib import Path
from urllib.request import urlopen

import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "Docs/Art/G57"
URL = "https://raw.githubusercontent.com/una-dinosauria/cmu-mocap/master/data/104/104_02.bvh"
SIDES = ("Left", "Right")


def recording():
    temp = Path(tempfile.gettempdir())
    for directory in (temp / "cmu_g57", temp):
        path = directory / "104_02.bvh"
        if path.is_file():
            print("Reading", path)
            return path.read_text(encoding="ascii")
    with urlopen(URL, timeout=45) as response:
        return response.read().decode("ascii")


def load_motion():
    # Keep the zero-length hip, spine and shoulder joints. Their rotations
    # still contribute to the orientation of every joint further down.
    header, motion = recording().split("MOTION")
    joints, stack = {}, []
    channel = 0
    for line in header.splitlines():
        parts = line.split()
        if not parts:
            continue
        if parts[0] in ("ROOT", "JOINT"):
            name = parts[1]
        elif parts[0] == "End":
            name = None
        elif parts[0] == "{":
            stack.append(name)
        elif parts[0] == "}":
            stack.pop()
        elif parts[0] == "OFFSET":
            offset = Vector(tuple(map(float, parts[1:])))
        elif parts[0] == "CHANNELS":
            count = int(parts[1])
            if parts[-3:] != ["Zrotation", "Yrotation", "Xrotation"]:
                raise ValueError("Expected CMU ZYX channels")
            parent = stack[-2] if len(stack) > 1 else None
            joints[name] = (parent, offset, channel + count - 3)
            channel += count
    count, timing, *data = motion.strip().splitlines()
    rows = [list(map(float, row.split())) for row in data if row.strip()]
    if len(rows) != int(count.split()[-1]) or any(len(r) != channel for r in rows):
        raise ValueError("Incomplete BVH motion")
    return joints, rows, float(timing.split()[-1])


def forward_kinematics(joints, row, basis):
    positions, rotations = {}, {}
    for name, (parent, offset, i) in joints.items():
        # Blender XYZ applies X first, hence Rz @ Ry @ Rx for column vectors.
        local = Euler(tuple(math.radians(v) for v in row[i:i+3][::-1])).to_quaternion()
        base = rotations[parent] if parent else basis
        rotations[name] = base @ local
        origin = positions[parent] if parent else basis @ Vector(row[:3])
        positions[name] = origin + base @ offset
    return positions, rotations


def load_rig():
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / "Art/Rig/sheru_rigged.blend"))
    rig = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE" and "Hips" in o.pose.bones)
    rig.animation_data_clear()
    for obj in bpy.context.scene.objects:
        if obj.type == "MESH":
            obj.hide_render = not obj.name.endswith("_LOD0")
            obj.hide_viewport = obj.hide_render
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
        bone.rotation_mode = "QUATERNION"
    return rig


def setup_studio(scene):
    scene.render.engine = "CYCLES"
    scene.render.use_persistent_data = True
    scene.cycles.samples = 8
    scene.cycles.max_bounces = 3
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 640, 800
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "AgX"
    scene.world = bpy.data.worlds.new("Skylight")
    scene.world.color = (0.32, 0.36, 0.46)

    # A continuous slate backdrop curved up behind the far side of the rig.
    profile = [(6, 0), (-1.2, 0)]
    for i in range(1, 17):
        angle = math.pi * i / 32
        profile.append((-1.2 - math.sin(angle), 1 - math.cos(angle)))
    profile.append((-2.2, 6))
    mesh = bpy.data.meshes.new("Sweep")
    mesh.from_pydata([(x, y, z) for x, z in profile for y in (-8, 8)], [],
                     [(i, i+1, i+3, i+2) for i in range(0, 2*len(profile)-2, 2)])
    sweep = bpy.data.objects.new("Backdrop", mesh)
    scene.collection.objects.link(sweep)
    slate = bpy.data.materials.new("Slate")
    if bpy.app.version < (5, 0, 0):
        slate.use_nodes = True
    shader = slate.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (0.045, 0.08, 0.13, 1)
    shader.inputs["Roughness"].default_value = .85
    mesh.materials.append(slate)
    for polygon in mesh.polygons:
        polygon.use_smooth = True

    center = Vector((0, -0.015, 1.0))
    bpy.ops.object.camera_add(location=(5, center.y, center.z + .45))
    camera = scene.camera = bpy.context.object
    camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 2.32
    for location, power, size, tint in (
        ((2.6, -3, 4.2), 390, 3.0, (1, 0.89, 0.76)),
        ((2, 2, 2.2), 115, 2.5, (0.72, 0.84, 1)),
        ((-1.3, 1.5, 3), 270, 1.8, (1, 0.91, 0.79)),
    ):
        bpy.ops.object.light_add(type="AREA", location=location)
        light = bpy.context.object
        light.data.energy, light.data.size, light.data.color = power, size, tint
        light.rotation_euler = (center - light.location).to_track_quat("-Z", "Y").to_euler()

    return sweep, camera, center


def average_rotation(samples):
    # An antipodal quaternion encodes the same pose. Align signs before averaging.
    total = Quaternion((0, 0, 0, 0))
    for q in samples:
        total += q if q.dot(samples[0]) >= 0 else -q
    return total.normalized()


def set_rotations(rig, deltas):
    # A global rotation delta acts on the entire rest frame, including bone
    # roll. Remove the parent's motion and express the result in local axes.
    for name, delta in deltas.items():
        bone = rig.pose.bones[name]
        rest = bone.bone.matrix_local.to_quaternion()
        parent = deltas[bone.parent.name] if bone.parent else Quaternion()
        local = rest.inverted() @ parent.inverted() @ delta @ rest
        local.make_compatible(bone.rotation_quaternion)
        bone.rotation_quaternion = local


FRAMES = 34
FPS = 30
STEP = 1.5 / FPS
STRIKE = 212, 360  # consecutive left heel contacts in 104_02
TORSO = {"Hips": "Hips", "Spine": "LowerBack", "Chest": "Spine",
         "UpperChest": "Spine1", "Neck": "Neck1", "Head": "Head"}
rad = math.radians


def capture():
    joints, rows, dt = load_motion()
    start, end = STRIKE
    if abs(dt * 120 - 1) > .001:
        raise ValueError("Expected 120 Hz CMU 104_02")
    travel = Vector(rows[end][:3]) - Vector(rows[start][:3])
    basis = (Quaternion((0, 0, 1), -math.atan2(travel.x, travel.z))
             @ Quaternion((1, 0, 0), math.pi / 2))
    poses = [forward_kinematics(joints, rows[round(start + i*(end-start)/FRAMES)], basis)
             for i in range(FRAMES)]
    # Center each captured orientation on its own mean before transferring
    # it to the rig. Circular smoothing also bridges the two heel strikes.
    neutral = {n: average_rotation([q[n] for _, q in poses]).inverted() for n in joints}
    samples = []
    for p, q in poses:
        sample = {"sway": p["Hips"].x, "rise": p["Hips"].z}
        for name in joints:
            sample[name] = Vector((q[name] @ neutral[name]).to_euler())
        for side in SIDES:
            u = p[side+"ForeArm"] - p[side+"Arm"]
            v = p[side+"Hand"] - p[side+"ForeArm"]
            sample[side+"Swing"] = math.atan2(-(u+v).y, -(u+v).z)
            sample[side+"Bend"] = u.angle(v)
            sample[side+"Knee"] = (p[side+"Leg"] - p[side+"UpLeg"]).x
        samples.append(sample)
    for _ in range(2):
        samples = [{k: (samples[i-1][k] + 2*v + samples[(i+1) % FRAMES][k]) / 4
                    for k, v in row.items()} for i, row in enumerate(samples)]

    def fit(key, low, high, axis=None):
        values = [s[key] if axis is None else s[key][axis] for s in samples]
        a, b = min(values), max(values)
        for s, x in zip(samples, values):
            value = low + (high-low) * (x-a)/(b-a)
            if axis is None:
                s[key] = value
            else:
                s[key][axis] = value

    fit("sway", -.020, .020)
    fit("rise", -.002, .002)
    fit("Hips", rad(-1.4), rad(1.4), 1)
    fit("Hips", rad(-3), rad(3), 2)
    fit("Head", rad(-2), rad(2), 2)
    for side in SIDES:
        fit(side+"Swing", rad(-15), rad(26))
        fit(side+"Bend", rad(10), rad(29))
        fit(side+"Knee", -.008, .008)
    return samples


def aim(bones, name, direction):
    b = bones[name]
    return (b.tail_local - b.head_local).rotation_difference(direction)


def joint(bones, pose, name, root):
    b = bones[name]
    if not b.parent:
        return root
    return (joint(bones, pose, b.parent.name, root)
            + pose[b.parent.name] @ (b.head_local - b.parent.head_local))


def chain(bones, pose, upper, lower, span, pole):
    # Analytic two-bone IK. Keep the joint in the captured bend plane,
    # respecting the unequal segment lengths on Sheru's left and right.
    a, b = bones[upper].length, bones[lower].length
    d = span.length
    if d > a + b + .00001:
        raise ValueError(f"{upper} out of reach by {1000*(d-a-b):.2f} mm")
    axis = span.normalized()
    along = (a*a - b*b + d*d) / (2*d)
    normal = (pole - axis * pole.dot(axis)).normalized()
    segment = axis * along + normal * math.sqrt(max(0, a*a - along*along))
    pose[upper] = aim(bones, upper, segment)
    pose[lower] = aim(bones, lower, span-segment)


def hand(bones, pose, side, sign, pitch, roll):
    # Align the plane across the knuckles with the thigh. The thumb is
    # forward. Aim each phalanx individually to remove the A-pose fan.
    name = side+"Hand"
    across = bones[side+"LittleProximal"].head_local - bones[side+"IndexProximal"].head_local
    down = bones[name].tail_local - bones[name].head_local
    normal = across.cross(down).normalized()
    rest = Matrix((normal, across.normalized(), normal.cross(across).normalized())).transposed()
    swing = Euler((pitch, -sign*.035, roll)).to_quaternion()
    palm = swing @ Quaternion((0, 1, 0), math.pi) @ rest.to_quaternion().inverted()
    pose[name] = palm
    for i, finger in enumerate(("Index", "Middle", "Ring", "Little")):
        for j, segment in enumerate(("Proximal", "Intermediate", "Distal")):
            bend = rad((7, 22, 34)[j] + i*2)
            converge = (1.5-i) * (.040 if j == 0 else .005)
            direction = swing @ Vector((-sign*math.sin(bend), converge, -math.cos(bend)))
            key = side + finger + segment
            pose[key] = aim(bones, key, direction)
    for segment in ("Proximal", "Intermediate", "Distal"):
        key = side+"Thumb"+segment
        pose[key] = aim(bones, key, swing @ Vector((-sign*.18, -.12, -1)))


def arms(bones, pose, root, samples, frame, side, sign):
    row = samples[frame]
    pose[side+"Shoulder"] = Euler(row[side+"Shoulder"]).to_quaternion()
    upper, lower = side+"UpperArm", side+"LowerArm"
    shoulder = joint(bones, pose, upper, root)
    a, b = bones[upper].length, bones[lower].length
    angle = row[side+"Swing"]
    flex = row[side+"Bend"]
    # Bring the wrist inward only after it clears the jacket.
    front = min(1, max(0, (angle - rad(12)) / rad(14)))
    width = .369 + .005*math.cos(3*angle) - .066 * front*front*(3-2*front)
    dx = root.x + sign*width - shoulder.x
    length = math.sqrt(a*a + b*b + 2*a*b*math.cos(flex) - dx*dx)
    span = Vector((dx, -length*math.sin(angle), -length*math.cos(angle)))
    chain(bones, pose, upper, lower, span, Vector((sign*.38, 1, 0)))
    prev = samples[frame-1]
    hand(bones, pose, side, sign, -.68*prev[side+"Swing"] - .21*flex,
         .28*prev[side+"Hand"].z)


# Heel contact through toe-off. Positive pitch raises the heel. During
# the roll the forefoot stays planted and the ankle arcs around the ball.
HEIGHT = (.942, .948, .954, .960, .967, .9735, .977, .978, .977, .974, .969, .965, .961, .956, .950, .945, .943)
ROLL = (-16, -12, -6, -2, 0, 0, 0, 0, 0, 0, 0, 0, 1, 3, 6, 10, 16, 24, 34, 46)
# Ankle path during swing in metres (back, up, foot pitch, toe pitch).
# The last sample leads into the next heel contact at 5 cm per frame.
SWING = (
    (.471, .221, 50, 7), (.480, .243, 53, 19), (.473, .258, 52, 32), (.444, .270, 48, 39),
    (.387, .267, 43, 40), (.303, .253, 36, 35), (.198, .230, 28, 28),
    (.075, .205, 20, 20), (-.052, .182, 11, 11), (-.167, .164, 2, 2),
    (-.262, .153, -6, -6), (-.329, .147, -12, -12), (-.365, .143, -16, -16),
    (-.373, .133, -18, -18),
)


def shoe(bones, side, sign, phase):
    foot, toe = bones[side+"Foot"], bones[side+"Toes"]
    ball = toe.head_local - foot.head_local
    yaw = sign*rad(8) - math.atan2(ball.x, -ball.y)
    flat = Quaternion((0, 0, 1), yaw)
    def tilt(deg):
        return Quaternion((1, 0, 0), rad(deg)) @ flat

    x = sign*.129
    if phase < len(ROLL):
        pitch = ROLL[phase]
        pos = Vector((x, -.386 + phase*STEP, .1035 if sign > 0 else .1044))
        pivot = ball if pitch > 0 else Vector((0, .072, -pos.z))
        pos += flat @ pivot - tilt(pitch) @ pivot
        return pos, tilt(pitch), tilt(min(pitch, 0))
    y, z, pitch, toe_pitch = SWING[phase-len(ROLL)]
    return Vector((x, y, z)), tilt(pitch), tilt(toe_pitch)


def sole_vertices(body):
    # Only evaluate the sole region, including vertices with blended weights.
    return [[v.index for v in body.data.vertices if v.co.z < .065 and sign*v.co.x > 0]
            for sign in (1, -1)]


def place_legs(rig, pose, root, row, frame, body, soles):
    bones = rig.data.bones
    contacts = []
    for side, sign in zip(SIDES, (1, -1)):
        phase = (frame if sign == 1 else frame + FRAMES//2) % FRAMES
        ankle, pose[side+"Foot"], pose[side+"Toes"] = shoe(bones, side, sign, phase)
        upper = side+"UpperLeg"
        hip = joint(bones, pose, upper, root)
        pole = Vector((sign*.11 + row[side+"Knee"], -1, 0))
        chain(bones, pose, upper, side+"LowerLeg", ankle-hip, pole)
        if phase < len(ROLL):
            contacts.append((side, ankle, hip, pole, soles[SIDES.index(side)]))
    # Remove the last few mm of sole deformation independently for each foot,
    # including double support. Keep both horizontal coordinates locked.
    for _ in range(2):
        set_rotations(rig, pose)
        bpy.context.view_layer.update()
        mesh = body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        for side, ankle, hip, pole, indices in contacts:
            ankle.z -= min(mesh.vertices[k].co.z for k in indices)
            chain(bones, pose, side+"UpperLeg", side+"LowerLeg", ankle-hip, pole)
    set_rotations(rig, pose)


def build(rig):
    scene = bpy.context.scene
    scene.render.fps, scene.render.fps_base = FPS, 1
    scene.frame_start, scene.frame_end = 0, FRAMES
    bones = rig.data.bones
    samples = capture()
    body = bpy.data.objects["Sheru_Body_LOD0"]
    soles = sole_vertices(body)
    for f in range(FRAMES+1):
        i = f % FRAMES
        row = samples[i]
        root = Vector((row["sway"], .005, HEIGHT[i % (FRAMES//2)] + row["rise"]))
        pose = {name: Euler(row[src]).to_quaternion() for name, src in TORSO.items()}
        for name in ("Spine", "Chest", "UpperChest"):
            angles = pose[name].to_euler()
            angles.x = rad(1) + .35*angles.x
            pose[name] = angles.to_quaternion()
        # A little delayed motion, in armature space, for the weighted tips.
        for name, delay in (("ManeBack1", 1), ("ManeBack2", 2)):
            pose[name] = Euler(samples[i-delay]["Head"]).to_quaternion()
        pose["Pendant"] = pose["UpperChest"].slerp(Euler(samples[i-2]["Spine1"]).to_quaternion(), .45)
        for side, sign in zip(SIDES, (1, -1)):
            arms(bones, pose, root, samples, i, side, sign)
        hips = rig.pose.bones["Hips"]
        hips.location = bones["Hips"].matrix_local.to_quaternion().inverted() @ (root-bones["Hips"].head_local)
        place_legs(rig, pose, root, row, i, body, soles)
        hips.keyframe_insert("location", frame=f)
        for name in pose:
            rig.pose.bones[name].keyframe_insert("rotation_quaternion", frame=f)


def render(scene):
    sweep, camera, center = setup_studio(scene)
    OUT.mkdir(parents=True, exist_ok=True)
    for view, angle in (("side", 0), ("back", math.pi/2)):
        sweep.rotation_euler.z = angle
        camera.location = center + Quaternion((0, 0, 1), angle) @ Vector((5, 0, .45))
        camera.rotation_euler = (center-camera.location).to_track_quat("-Z", "Y").to_euler()
        # Show heel contact and the last grounded toe on both steps.
        for i, frame in enumerate((0, 2, 8, 13, 17, 19, 25, 30)):
            scene.frame_set(frame)
            scene.render.filepath = str(OUT / f"walk_{view}_{i+1:02d}.png")
            print(view, i+1, "frame", frame, flush=True)
            bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    rig = load_rig()
    build(rig)
    if "--export" in sys.argv:
        sys.path.insert(0, str(ROOT / "Tools"))
        import export_clip
        export_clip.save(rig, str(ROOT / "Art/Animations/sheru_walk.fbx"), 0, FRAMES, loop=True)
    else:
        render(bpy.context.scene)
