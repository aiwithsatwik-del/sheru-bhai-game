"""Preview CMU 104_02 on Sheru. Run blender.exe --background --python Tools/retarget_bvh.py.

Use the local recording in TEMP/cmu_g57 or TEMP. Only the eight PNGs are
written to the project. The pose keys stay in Blender's in-memory scene.
"""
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
        if any(finger in bone.name for finger in ("Index", "Middle", "Ring", "Little")):
            bend = 26 if "Intermediate" in bone.name else 16
            bone.rotation_quaternion = Quaternion((1, 0, 0), math.radians(bend))
    return rig


def setup_studio(scene):
    scene.render.engine = "CYCLES"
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


def floor_height(meshes):
    graph = bpy.context.evaluated_depsgraph_get()
    return min((obj.matrix_world @ v.co).z for mesh in meshes
               for obj in (mesh.evaluated_get(graph),) for v in obj.data.vertices)


def key_pose(rig, deltas, translation, meshes, frame):
    set_rotations(rig, deltas)
    hips = rig.pose.bones["Hips"]
    to_local = hips.bone.matrix_local.to_quaternion().inverted()
    hips.location = to_local @ translation
    # Match the supporting shoe to the floor after scaling to Sheru's legs.
    # Correct the entire pelvis, leaving the other foot free to swing.
    bpy.context.view_layer.update()
    translation.z -= floor_height(meshes)
    hips.location = to_local @ translation
    hips.keyframe_insert("location", frame=frame)
    for name in deltas:
        rig.pose.bones[name].keyframe_insert("rotation_quaternion", frame=frame)


# Zero-based samples in 104_02. Left heel strikes at about 212 and 360,
# right at 284. Avoid the calibration pose and the start/stop of the take.
START, END = 212, 360
PLANTED = {"Left": (232, 268), "Right": (304, 340)}
TORSO = {"Hips": "Hips", "Spine": "LowerBack", "Chest": "Spine",
         "UpperChest": "Spine1", "Neck": "Neck1", "Head": "Head"}


def retarget(rig, joints, rows, dt):
    scene = bpy.context.scene
    meshes = [o for o in scene.objects if o.type == "MESH" and not o.hide_render]
    scene.render.fps = 30
    scene.render.fps_base = 1
    step = round(1 / (dt * scene.render.fps))
    indices = range(START, END, step)
    scene.frame_start, scene.frame_end = 1, len(indices)

    # CMU is Y-up. Turn the trajectory to Blender -Y, preserving hip sway.
    travel = Vector(rows[END][:3]) - Vector(rows[START][:3])
    basis = (Quaternion((0, 0, 1), -math.atan2(travel.x, travel.z))
             @ Quaternion((1, 0, 0), math.pi / 2))
    poses = [forward_kinematics(joints, rows[i], basis) for i in indices]
    center = sum((p["Hips"] for p, _ in poses), Vector()) / len(poses)
    bones = rig.data.bones
    scale = sum(bones["Left" + part].length for part in ("UpperLeg", "LowerLeg"))
    scale /= sum(joints["Left" + part][1].length for part in ("Leg", "Foot"))

    # Calibrate habitual orientation in the actor's frame. Use mid-stance
    # instead of the stride mean for shoes so toe-off doesn't bias them.
    neutral = {}
    for name in joints:
        start, end = START, END
        for side, window in PLANTED.items():
            if name in (side + "Foot", side + "ToeBase"):
                start, end = window
        neutral[name] = average_rotation([q[name] for i, (_, q) in zip(indices, poses)
                                          if start <= i <= end]).inverted()

    for frame, (points, rotations) in enumerate(poses, 1):
        delta = {name: q @ neutral[name] for name, q in rotations.items()}
        target = {name: delta[source] for name, source in TORSO.items()}
        for side, sign in zip(SIDES, (1, -1)):
            target[side + "Shoulder"] = delta[side + "Shoulder"]
            for part, source, child, width in (
                ("UpperArm", "Arm", "ForeArm", .33),
                ("LowerArm", "ForeArm", "Hand", .14),
                ("UpperLeg", "UpLeg", "Leg", .065),
                ("LowerLeg", "Leg", "Foot", -.015),
            ):
                # Aim the actual A-pose segment down the recorded limb.
                # Adapt lateral spread to the jacket and wider hips while
                # preserving the measured swing and elbow/knee flexion.
                direction = (points[side + child] - points[side + source]).normalized()
                direction.x = sign * width + .42 * direction.x
                bone = bones[side + part]
                rest = bone.tail_local - bone.head_local
                target[bone.name] = rest.rotation_difference(direction)
            wrist = delta[side + "Hand"] @ delta[side + "ForeArm"].inverted()
            target[side + "Hand"] = wrist @ target[side + "LowerArm"]
            for part, source in (("Foot", "Foot"), ("Toes", "ToeBase")):
                # Sheru's long shoes would push the supporting foot off the
                # ground during swing. Soften downward pitch after toe-off.
                angles = delta[side + source].to_euler()
                angles.x -= .44 * max(0, angles.x - math.radians(4))
                target[side + part] = angles.to_quaternion() @ Quaternion((0, 0, 1), sign * .075)
        offset = (points["Hips"] - center) * scale
        offset.y = 0
        key_pose(rig, target, offset, meshes, frame)


def main():
    motion = load_motion()
    rig = load_rig()
    scene = bpy.context.scene
    retarget(rig, *motion)
    setup_studio(scene)
    OUT.mkdir(parents=True, exist_ok=True)
    for i in range(8):
        frame = 1 + round(i * scene.frame_end / 8)
        scene.frame_set(frame)
        scene.render.filepath = str(OUT / f"walk_side_{i+1:02d}.png")
        print(f"Side view {i+1}/8, frame {frame}", flush=True)
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
