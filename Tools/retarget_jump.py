"""Puts the owner's jump recording (Jump.fbx, made on a Mixamo skeleton) on Sheru as the three jump clips of the game.

Usage: python Tools/retarget_jump.py PATH/TO/Jump.fbx        needs: pip install bpy scipy
The recording itself must stay out of this public repository. It writes Art/Animations/sheru_jump_start, _air and _land.fbx.

The game lifts the body, so the arc of the jump is taken out of the hips and the feet. The recording is
0.54 s in the air and the game's jump 1.03 s, so the part in the air is played slower. Both feet stand where the
idle puts them, so nothing slides before or after the jump.
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion, Vector
from scipy.interpolate import PchipInterpolator

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Tools"))
import export_clip  # noqa: E402

FPS = 30
LAUNCH, TOP, TOUCH = 23, 31.15, 39.3                          # frames of the recording
# (frame of the clip, frame of the recording). Player.cs knows the launch, frame 10 of the first clip, as JumpWindUp.
START = ((0, 7), (5.5, 16.5), (10, LAUNCH), (26, TOP))
AIR = ((0, TOP), (16, TOUCH), (36, TOUCH))                    # from frame 16 on it goes round: ClipPlayer.LoopFrom
LAND = ((0, TOUCH), (4, 43), (12, 52), (24, 62))

NAMES = {"Hips": "Hips", "Spine": "Spine", "Chest": "Spine1", "UpperChest": "Spine2", "Neck": "Neck", "Head": "Head"}
for side in ("Left", "Right"):
    for ours, theirs in (("Shoulder", "Shoulder"), ("UpperArm", "Arm"), ("LowerArm", "ForeArm"), ("Hand", "Hand"),
                         ("UpperLeg", "UpLeg"), ("LowerLeg", "Leg"), ("Foot", "Foot"), ("Toes", "ToeBase")):
        NAMES[side + ours] = side + theirs
    for ours, theirs in (("Thumb", "Thumb"), ("Index", "Index"), ("Middle", "Middle"), ("Ring", "Ring"), ("Little", "Pinky")):
        for i, part in enumerate(("Proximal", "Intermediate", "Distal")):
            NAMES[f"{side}{ours}{part}"] = f"{side}Hand{theirs}{i + 1}"


def smooth(a, b, x):
    x = min(1, max(0, (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


def load(path):
    """An armature from an FBX file."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(path), anim_offset=0)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        o.hide_render = True
    return next(o for o in new if o.type == "ARMATURE")


def heading(v):
    return math.atan2(v.x, -v.y)


class Recording:
    def __init__(self, path):
        self.rig = load(path)
        self.key = {n: next(b.name for b in self.rig.data.bones if b.name.split(":")[-1] == m) for n, m in NAMES.items()}
        m = self.rig.matrix_world
        self.rest = {n: (m @ self.rig.data.bones[k].matrix_local).to_quaternion() for n, k in self.key.items()}
        self.aim = {n: (m.to_3x3() @ (self.rig.data.bones[k].tail_local - self.rig.data.bones[k].head_local)).normalized()
                    for n, k in self.key.items()}
        self.stand = self.at(0)

    def at(self, frame):
        """Where every joint is, and how far each bone has turned from its rest pose, both in the world."""
        bpy.context.scene.frame_set(int(frame), subframe=frame - int(frame))
        m = self.rig.matrix_world
        place, turn = {}, {}
        for n, k in self.key.items():
            w = m @ self.rig.pose.bones[k].matrix
            place[n], turn[n] = w.translation.copy(), w.to_quaternion() @ self.rest[n].inverted()
        return place, turn


class Sheru:
    def __init__(self):
        self.rig = bpy.data.objects["sheru_rig"]
        self.rig.animation_data_clear()
        for b in self.rig.pose.bones:
            for c in list(b.constraints):
                b.constraints.remove(c)
            b.rotation_mode = "QUATERNION"
        self.bones = self.rig.data.bones
        self.rest = {b.name: b.matrix_local.to_quaternion() for b in self.bones}
        self.order = [b.name for b in self.bones if b.use_deform]
        idle = load(ROOT / "Art/Animations/sheru_idle.fbx")
        bpy.context.scene.frame_set(0)
        self.idle = {n: idle.matrix_world @ idle.pose.bones[n].matrix for n in self.order}
        self.idle_turn = {n: m.to_quaternion() for n, m in self.idle.items()}

    def offset(self, name):
        b = self.bones[name]
        return b.head_local - b.parent.head_local

    def joint(self, pose, root, name):
        """The place of a joint for bone rotations in the world."""
        b = self.bones[name]
        if not b.parent:
            return root
        p = b.parent.name
        return self.joint(pose, root, p) + pose[p] @ self.rest[p].inverted() @ self.offset(name)

    def key(self, pose, root, frame):
        for n in self.order:
            b, p = self.bones[n], self.rig.pose.bones[n]
            if b.parent:
                parent = b.parent.name
                local = (self.rest[parent].inverted() @ self.rest[n]).inverted() @ pose[parent].inverted() @ pose[n]
            else:
                local = self.rest[n].inverted() @ pose[n]
                p.location = self.rest[n].inverted() @ (root - b.head_local)
                p.keyframe_insert("location", frame=frame)
            local.make_compatible(p.rotation_quaternion)
            p.rotation_quaternion = local
            p.keyframe_insert("rotation_quaternion", frame=frame)


def arc(frame):
    """How high the jump of the recording carries the body, in metres."""
    if not LAUNCH < frame < TOUCH:
        return 0
    a, b = (frame - LAUNCH) / FPS, (TOUCH - frame) / FPS
    return .5 * 9.81 * a * b


def retarget(rec, sheru, frame, home, fly, sway, clear, ahead):
    """One pose. home: 1 is the idle. fly: 1 rising, -1 falling, moves the mane and the pendant. sway: small arm movement in a long fall.
    clear: degrees the left arm goes out, because Sheru is wider than the man in the recording and his hand would go into the coat.
    ahead: degrees it goes forward, for the same reason."""
    place, turn = rec.at(frame)
    first, first_turn = rec.stand
    size = sheru.idle["Hips"].translation.z / first["Hips"].z
    up = Vector((0, 0, arc(frame)))
    pose = {}
    for n in sheru.order:
        if n not in NAMES:
            continue
        fit = Quaternion()
        if any(w in n for w in ("Arm", "Hand", "Thumb", "Index", "Middle", "Ring", "Little", "Leg", "Shoulder")):
            b = sheru.bones[n]
            fit = (b.tail_local - b.head_local).normalized().rotation_difference(rec.aim[n])          # A pose against T pose
        pose[n] = turn[n] @ fit @ sheru.rest[n]
    for s, sign in (("Left", 1), ("Right", -1)):
        swing = Quaternion((0, 1, 0), -sign * math.radians(7 * sway + (clear if s == "Left" else 0)))
        if s == "Left":
            swing = swing @ Quaternion((1, 0, 0), -math.radians(ahead))
        for n in sheru.order:
            if n.startswith(s) and any(w in n for w in ("Arm", "Hand", "Thumb", "Index", "Middle", "Ring", "Little")):
                pose[n] = swing @ pose[n]
    # The idle, bone by bone against the parent, so arms do not shrink on the way
    if home > 0:
        mixed = {}
        for n in sheru.order:
            if n not in pose:
                continue
            p = sheru.bones[n].parent
            if p is None:
                mixed[n] = pose[n].slerp(sheru.idle_turn[n], home)
                continue
            ours = pose[p.name].inverted() @ pose[n]
            theirs = sheru.idle_turn[p.name].inverted() @ sheru.idle_turn[n]
            mixed[n] = mixed[p.name] @ ours.slerp(theirs, home)
        pose = mixed
    root = sheru.idle["Hips"].translation + ((place["Hips"] - first["Hips"] - up) * size) * (1 - home)
    for s in ("Left", "Right"):
        foot, toes, upper, lower = s + "Foot", s + "Toes", s + "UpperLeg", s + "LowerLeg"
        flat = sheru.idle_turn[foot]
        ours = heading(sheru.idle[toes].translation - sheru.idle[foot].translation)
        yaw = Quaternion((0, 0, 1), ours - heading(first[toes] - first[foot]))
        for n in (foot, toes):
            tilt = yaw @ turn[n] @ first_turn[n].inverted() @ yaw.inverted()
            pose[n] = Quaternion().slerp(tilt, 1 - home) @ sheru.idle_turn[n]
        ankle = sheru.idle[foot].translation + ((place[foot] - first[foot] - up) * size) * (1 - home)
        # Two bones to the ankle. The knee stays on the side where the recording has it.
        hip = sheru.joint(pose, root, upper)
        knee = sheru.joint(pose, root, lower)
        a, b = sheru.offset(lower).length, sheru.offset(foot).length
        span = ankle - hip
        reach = min(span.length, (a + b) * .998)
        axis = span.normalized()
        out = knee - hip
        out += .06 * (Quaternion((0, 0, 1), ours) @ Vector((0, -1, 0)))                                # steady when the leg is nearly straight
        out = (out - axis * out.dot(axis)).normalized()
        along = (a * a - b * b + reach * reach) / (2 * reach)
        bent = hip + axis * along + out * math.sqrt(max(0, a * a - along * along))
        for n, child, goal in ((upper, lower, bent - hip), (lower, foot, hip + axis * reach - bent)):
            now = pose[n] @ sheru.rest[n].inverted() @ sheru.offset(child)
            pose[n] = now.rotation_difference(goal) @ pose[n]
    # Hair and chain stay behind when he goes up and lift when he comes down
    side = Vector((1, 0, 0))
    for n, amount in (("ManeBack1", 9 * fly), ("ManeBack2", 9 * fly), ("Pendant", max(0, -fly) * 24)):
        p = sheru.bones[n].parent.name
        rest = sheru.rest[p].inverted() @ sheru.rest[n]
        pose[n] = pose[p] @ rest @ Quaternion(side, math.radians(amount))
        if home > 0:
            pose[n] = pose[n].slerp(sheru.idle_turn[n], home)
    return pose, root


def main(path):
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / "Art/Rig/sheru_rigged.blend"))
    bpy.context.scene.render.fps = FPS
    rec, sheru = Recording(path), Sheru()
    for name, keys in (("jump_start", START), ("jump_air", AIR), ("jump_land", LAND)):
        curve = PchipInterpolator(*zip(*keys))
        last = keys[-1][0]
        poses = []
        for f in range(last + 1):
            home = fly = sway = clear = ahead = 0
            if name == "jump_start":
                home = 1 - smooth(0, 5, f)
                fly = smooth(7, 13, f) * (1 - f / last)
                ahead = 9 * smooth(0, 4, f) * (1 - smooth(7, 10, f))
            elif name == "jump_air":
                fly = -smooth(0, 16, f)
                sway = math.sin(math.pi * (f - 16) / 20) ** 2 if f > 16 else 0
            else:
                home = smooth(7, last, f)
                clear = 22 * smooth(3, 9, f)
                fly = -(1 - smooth(0, 7, f)) + .35 * math.sin(math.pi * smooth(4, 16, f))
            poses.append(retarget(rec, sheru, float(curve(f)), home, fly, sway, clear, ahead))
        sheru.rig.animation_data_clear()
        for f, (pose, root) in enumerate(poses):
            sheru.key(pose, root, f)
        print("----", name)
        export_clip.save(sheru.rig, str(ROOT / f"Art/Animations/sheru_{name}.fbx"), 0, last)


if __name__ == "__main__":
    main(sys.argv[-1])
