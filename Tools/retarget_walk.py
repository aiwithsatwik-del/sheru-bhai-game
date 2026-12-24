"""Puts the owner's five walking recordings (made on a Mixamo skeleton) on Sheru, with mirrored turns and a phone version of each.

Usage: python Tools/retarget_walk.py FOLDER        needs: pip install bpy scipy
FOLDER holds walk.fbx, left_turn.fbx, turn_180.fbx, back.fbx and stop.fbx. The recordings must stay out of this public repository.
It writes Art/Animations/sheru_<clip>.fbx and sheru_<clip>_phone.fbx, and prints the paths that Player.cs needs.

Every clip stays on the spot. The game moves and turns him: loops at an even pace, the 180 turns and the stops along the
printed path (StepPath in Player.cs), so a foot on the ground stays where it is.
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Tools"))
import export_clip  # noqa: E402
from retarget_jump import Recording, Sheru, heading, smooth  # noqa: E402

SIDES = (("Left", 1), ("Right", -1))
ARM = ("Arm", "Hand", "Thumb", "Index", "Middle", "Ring", "Little", "Shoulder")
UP = Vector((0, 0, 1))
# clip: recording, mirrored, first and last frame, frame where the loop begins (left heel down), metres each foot goes outwards
LOOPS = {
    "walk": ("walk", False, 31, 8, .068), "walk_left": ("left_turn", False, 36, 9, .05),
    "walk_right": ("left_turn", True, 36, 25, .05), "walk_back": ("back", False, 36, 26, .045),
}
ONCE = {
    "walk_turn_right": ("turn_180", False, 0, 30, .05), "walk_turn_left": ("turn_180", True, 0, 30, .05),
    "walk_stop": ("stop", False, 36, 62, .06), "walk_stop_right": ("stop", True, 36, 62, .06),
}
ARMS_OUT = {"walk": 5, "walk_left": 5, "walk_right": 5, "walk_back": 5, "walk_turn_right": 5, "walk_turn_left": 5, "walk_stop": 5, "walk_stop_right": 5}


def spin(yaw):
    return Quaternion(UP, yaw)


def other(name):
    return name.replace("Left", "Right") if "Left" in name else name.replace("Right", "Left")


def mirror(sample):
    place, turn = sample
    return ({other(n): Vector((-v.x, v.y, v.z)) for n, v in place.items()},
            {other(n): Quaternion((q.w, q.x, -q.y, -q.z)) for n, q in turn.items()})


def relative(sample, at, yaw):
    """The same pose seen from a point on the ground that faces yaw."""
    q = spin(yaw).inverted()
    return {n: q @ (v - at) for n, v in sample[0].items()}, {n: q @ r for n, r in sample[1].items()}


class Fitter:
    def __init__(self, rec, sheru):
        self.sheru = sheru
        self.src = {n: rec.rig.matrix_world @ rec.rig.data.bones[k].head_local for n, k in rec.key.items()}     # the T pose
        self.aim = rec.aim
        b = sheru.bones
        leg = b["LeftUpperLeg"].head_local.z - b["LeftFoot"].head_local.z
        self.size = leg / (self.src["LeftUpperLeg"].z - self.src["LeftFoot"].z)
        self.stretch = 0

    def sole(self, pose, side, ankle):
        """Heel, ball and tip of the shoe."""
        s = self.sheru
        foot, toes = side + "Foot", side + "Toes"
        rest = s.bones[foot].head_local
        out = [ankle + pose[foot] @ s.rest[foot].inverted() @ (Vector((rest.x, rest.y + .075, 0)) - rest)]
        ball = ankle + pose[foot] @ s.rest[foot].inverted() @ s.offset(toes)
        flat = s.bones[toes].head_local
        turn = pose[toes] @ s.rest[toes].inverted()
        out.append(ball + turn @ Vector((0, 0, -flat.z)))
        out.append(ball + turn @ Vector((0, -.09, -flat.z)))
        return out

    def fit(self, sample, wide, out, home=0):
        """Sheru's pose for a pose of the recording that is already seen from his place. home 1 is the idle."""
        s = self.sheru
        place, turn = sample
        pose = {}
        for n in s.order:
            if n not in turn:
                continue
            fix = Quaternion()
            if any(w in n for w in ARM + ("Leg",)):
                b = s.bones[n]
                fix = (b.tail_local - b.head_local).normalized().rotation_difference(self.aim[n])
            pose[n] = turn[n] @ fix @ s.rest[n]
        body = pose["UpperChest"] @ s.rest["UpperChest"].inverted()
        for side, sign in SIDES:
            swing = Quaternion(body @ Vector((0, 1, 0)), -sign * math.radians(out))
            for n in s.order:
                if n.startswith(side) and any(w in n for w in ARM[:-1]):
                    pose[n] = swing @ pose[n]
        if home > 0:
            mixed = {}
            for n in s.order:
                if n not in pose:
                    continue
                p = s.bones[n].parent
                if p is None:
                    mixed[n] = pose[n].slerp(s.idle_turn[n], home)
                else:
                    ours = pose[p.name].inverted() @ pose[n]
                    mixed[n] = mixed[p.name] @ ours.slerp(s.idle_turn[p.name].inverted() @ s.idle_turn[n], home)
            pose = mixed
        k = self.size
        root = Vector((place["Hips"].x * k, place["Hips"].y * k, s.bones["LeftFoot"].head_local.z + (place["Hips"].z - self.src["LeftFoot"].z) * k - .008))
        root = root.lerp(s.idle["Hips"].translation, home)
        ankles = {}
        for side, sign in SIDES:
            foot, toes = side + "Foot", side + "Toes"
            for n in (foot, toes):
                pose[n] = (turn[n] @ s.rest[n]).slerp(s.idle_turn[n], home)
            ball = place[toes] * k + spin(heading(turn[foot] @ Vector((0, -1, 0)))) @ Vector((sign * wide, 0, 0))
            ball.z = s.bones[toes].head_local.z + (place[toes].z - self.src[toes].z) * k
            ball = ball.lerp(s.idle[toes].translation, home)
            ankle = ball - pose[foot] @ s.rest[foot].inverted() @ s.offset(toes)
            low = min(p.z for p in self.sole(pose, side, ankle))
            lift = min(place[toes].z - self.src[toes].z, place[foot].z - self.src[foot].z)
            down = 1 - smooth(.008, .04, lift)                          # the sole lies exactly on the ground while his foot stands
            ankle.z -= low if low < 0 else low * down
            ankles[side] = ankle
        self.legs(pose, root, ankles)
        return pose, root, ankles

    def legs(self, pose, root, ankles):
        s = self.sheru
        # A leg that is too short pulls the hips down
        for _ in range(3):
            for side, _sign in SIDES:
                hip = s.joint(pose, root, side + "UpperLeg")
                full = (s.offset(side + "LowerLeg").length + s.offset(side + "Foot").length) * .996
                flat = (ankles[side] - hip).to_2d().length
                need = math.sqrt(max(.01, full * full - flat * flat))
                over = hip.z - ankles[side].z - need
                if over > 0:
                    root.z -= over
                    self.stretch = max(self.stretch, over)
        for side, _sign in SIDES:
            upper, lower, foot = side + "UpperLeg", side + "LowerLeg", side + "Foot"
            hip, knee = s.joint(pose, root, upper), s.joint(pose, root, lower)
            a, b = s.offset(lower).length, s.offset(foot).length
            span = ankles[side] - hip
            reach, axis = min(span.length, (a + b) * .999), span.normalized()
            ahead = (pose[foot] @ s.rest[foot].inverted() @ Vector((0, -1, 0)))
            out = (knee - hip) + .12 * Vector((ahead.x, ahead.y, 0)).normalized()
            out = (out - axis * out.dot(axis)).normalized()
            along = (a * a - b * b + reach * reach) / (2 * reach)
            bent = hip + axis * along + out * math.sqrt(max(0, a * a - along * along))
            for n, child, goal in ((upper, lower, bent - hip), (lower, foot, hip + axis * reach - bent)):
                now = pose[n] @ s.rest[n].inverted() @ s.offset(child)
                pose[n] = now.rotation_difference(goal) @ pose[n]

    def loose(self, pose, lag):
        """Hair and chain."""
        s = self.sheru
        for n, amount in (("ManeBack1", lag), ("ManeBack2", lag * 1.3), ("Pendant", abs(lag) * 1.2)):
            p = s.bones[n].parent.name
            pose[n] = pose[p] @ s.rest[p].inverted() @ s.rest[n] @ Quaternion((1, 0, 0), math.radians(amount))


# ---------------------------------------------------------------- the phone

PHONE_AT = Vector((.008, -.45, 1.27))          # in front of the chest when he stands
PHONE_FACE = Vector((0, .62, .78)).normalized()  # the screen looks at his eyes
PHONE_UP = Vector((0, -.78, .62)).normalized()


def phone(sheru, pose, root, t):
    """Both hands hold the phone in front of his chest, the thumbs write. t goes from 0 to 1 over the loop. Returns the phone's middle."""
    s = sheru
    pose = dict(pose)
    # He looks down, steadier than the walk
    body = pose["UpperChest"] @ s.rest["UpperChest"].inverted()
    yaw = heading(body @ Vector((0, -1, 0)))
    side_axis = spin(yaw) @ Vector((1, 0, 0))
    for n, angle in (("Neck", 20), ("Head", 44)):
        calm = Quaternion(side_axis, math.radians(angle)) @ spin(yaw) @ s.rest[n]
        pose[n] = pose[n].slerp(calm, .85)
    for n, p in (("ManeBack1", "Head"), ("ManeBack2", "ManeBack1")):
        pose[n] = pose[p] @ s.rest[p].inverted() @ s.rest[n] @ Quaternion((1, 0, 0), math.radians(9))
    chest = s.joint(pose, root, "UpperChest")
    turned = spin(yaw)
    at = Vector((chest.x, chest.y, chest.z)) + turned @ (PHONE_AT - s.bones["UpperChest"].head_local)
    face, up = turned @ PHONE_FACE, turned @ PHONE_UP
    for side, sign in SIDES:
        inward = turned @ Vector((-sign, 0, 0))
        along = (up * .93 + inward * .30 - face * .10).normalized()
        palm = (inward - along * inward.dot(along)).normalized()
        palm = (palm * .93 + face * .30).normalized()
        palm = (palm - along * palm.dot(along)).normalized()
        thumb = palm.cross(along) * (1 if palm.cross(along).dot(face) > 0 else -1)            # the side of the index finger
        wrist = at - along * .092 - inward * .108 - face * .030 - up * .01
        pose[side + "Shoulder"] = pose["UpperChest"] @ s.rest["UpperChest"].inverted() @ s.rest[side + "Shoulder"]
        upper, lower, hand = side + "UpperArm", side + "LowerArm", side + "Hand"
        a, b = s.offset(lower).length, s.offset(hand).length
        shoulder = s.joint(pose, root, upper)
        span = wrist - shoulder
        reach, axis = min(span.length, (a + b) * .998), span.normalized()
        pole = turned @ Vector((sign * 1.1, .1, -1))
        pole = (pole - axis * pole.dot(axis)).normalized()
        c = (a * a - b * b + reach * reach) / (2 * reach)
        elbow = shoulder + axis * c + pole * math.sqrt(max(0, a * a - c * c))
        for n, child, goal in ((upper, lower, elbow - shoulder), (lower, hand, wrist - elbow)):
            pose[n] = (s.rest[n].inverted() and s.offset(child).rotation_difference(goal)) @ s.rest[n]
        # The hand: knuckles along, index finger up to the screen side
        bones = s.bones
        rest_along = (bones[side + "MiddleProximal"].head_local - bones[hand].head_local).normalized()
        across = bones[side + "IndexProximal"].head_local - bones[side + "LittleProximal"].head_local
        across = (across - rest_along * across.dot(rest_along)).normalized()
        frame = Matrix((rest_along, across, rest_along.cross(across))).transposed()
        want = Matrix((along, thumb, along.cross(thumb))).transposed()
        turn = (want @ frame.inverted()).to_quaternion()
        pose[hand] = turn @ s.rest[hand]
        bend_axis = along.cross(palm).normalized()
        for i, finger in enumerate(("Index", "Middle", "Ring", "Little")):
            total = 0
            for joint, part in enumerate(("Proximal", "Intermediate", "Distal")):
                total += (50, 72, 45)[joint] + i * 3
                b_ = bones[side + finger + part]
                straight = turn @ (b_.tail_local - b_.head_local).normalized()
                # Fingers close together before they bend
                level = (along + thumb * (.05 - i * .035)).normalized()
                pose[side + finger + part] = Quaternion(bend_axis, math.radians(total)) @ straight.rotation_difference(level) @ turn @ s.rest[side + finger + part]
        beat = 2 * math.pi * (4 * t + (0 if sign > 0 else .5))
        tap = max(0, math.sin(beat)) ** 2
        slide = math.sin(2 * math.pi * (t + (0 if sign > 0 else .3)))
        for joint, part in enumerate(("Proximal", "Intermediate", "Distal")):
            b_ = bones[side + "Thumb" + part]
            goal = (along * (.75 + .1 * slide) + inward * (.25, .62, .8)[joint] + face * ((.62, .22, -.05)[joint] + .22 * (1 - tap))).normalized()
            pose[side + "Thumb" + part] = (b_.tail_local - b_.head_local).rotation_difference(goal) @ s.rest[side + "Thumb" + part]
    return pose, at


# ---------------------------------------------------------------- clips

def write(sheru, name, poses, loop):
    sheru.rig.animation_data_clear()
    for f, (pose, root) in enumerate(poses):
        sheru.key(pose, root, f)
    print("----", name)
    export_clip.save(sheru.rig, str(ROOT / f"Art/Animations/sheru_{name}.fbx"), 0, len(poses) - 1, loop=loop)


def ground(v):
    return Vector((v.x, v.y, 0))


def main(folder, only=()):
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / "Art/Rig/sheru_rigged.blend"))
    bpy.context.scene.render.fps = 30
    sheru = Sheru()
    recs = {}

    def sample(rec, frame, mirrored):
        got = recs.setdefault(rec, None) or Recording(Path(folder) / f"{rec}.fbx")
        recs[rec] = got
        return mirror(got.at(frame)) if mirrored else got.at(frame)

    def both(name, poses, loop):
        write(sheru, name, poses, loop)
        last = len(poses) - 1
        write(sheru, name + "_phone", [(phone(sheru, p, r, f / last)[0], r) for f, (p, r) in enumerate(poses)], loop)

    for name, (rec, mirrored, last, begin, wide) in LOOPS.items():
        if only and name not in only:
            continue
        a, z = sample(rec, 0, mirrored), sample(rec, last, mirrored)
        fitter = Fitter(recs[rec], sheru)
        way = ground(z[0]["Hips"] - a[0]["Hips"])
        turned = 0
        if "left" in name or "right" in name:
            q = z[1]["Hips"] @ a[1]["Hips"].inverted()
            turned = heading(q @ Vector((0, -1, 0)))
        back = name == "walk_back"
        lead = heading(-way if back else way) - turned / 2
        poses = []
        for f in range(last):
            t = (begin + f) % last
            part = t / last
            if turned:
                radius = way.length / (2 * math.sin(turned / 2))
                angle = turned * part
                along = Vector((radius * (1 - math.cos(angle)), -radius * math.sin(angle), 0))
                at = spin(lead) @ along
            else:
                at = way * part
            yaw = turned * part + (0 if turned else lead)
            seen = relative(sample(rec, t, mirrored), ground(a[0]["Hips"]) + at, yaw)
            pose, root, _ = fitter.fit(seen, wide, ARMS_OUT[name])
            fitter.loose(pose, 2.5 * math.sin(4 * math.pi * f / last))
            poses.append((pose, root))
        poses.append(poses[0])
        length = (abs(turned) * way.length / (2 * abs(math.sin(turned / 2)))) if turned else way.length
        print(f"PATH {name}: {length * fitter.size / (last / 30):.3f} m/s, {math.degrees(turned) / (last / 30):.1f} degrees a second, hips lowered up to {fitter.stretch * 100:.1f} cm")
        both(name, poses, True)

    for name, (rec, mirrored, first, last, wide) in ONCE.items():
        if only and name not in only:
            continue
        a, z = sample(rec, first, mirrored), sample(rec, last, mirrored)
        fitter = Fitter(recs[rec], sheru)
        k = fitter.size
        n = last - first
        stop = "stop" in name
        shots = [sample(rec, first + f, mirrored) for f in range(n + 1)]
        start = ground(shots[0][0]["Hips"])
        sway = shots[0][0]["LeftToes"].lerp(shots[0][0]["RightToes"], .5).x if stop else 0
        path, yaws = [], []
        if stop:
            # The standing foot stays, and at the end both feet are where the idle has them
            still, sign = ("Left", 1) if mirrored else ("Right", -1)
            foot = shots[0][0][still + "Toes"] * k + Vector((sign * wide, 0, 0))
            begin = Vector((sway * k, start.y * k, 0))
            end = ground(foot) - ground(sheru.idle[still + "Toes"].translation)
            v = 1.0 / 30                                            # metres a frame when it begins
            for f in range(n + 1):
                x = f / n
                h00, h10, h01 = 2*x**3 - 3*x**2 + 1, x**3 - 2*x**2 + x, -2*x**3 + 3*x**2
                at = begin * h00 + Vector((0, -v * n, 0)) * h10 + end * h01
                path.append(at)
                yaws.append(0)
        else:
            raw, total = [], 0
            for i, shot in enumerate(shots):
                y = heading(shot[1]["Hips"] @ Vector((0, -1, 0)))
                if raw:
                    y += 2 * math.pi * round((raw[-1] - y) / (2 * math.pi))
                raw.append(y)
            goal = math.pi if raw[-1] > 0 else -math.pi
            for f in range(n + 1):
                near = [raw[min(n, max(0, f + d))] for d in (-2, -1, 0, 1, 2)]
                y = sum(v * w for v, w in zip(near, (1, 2, 3, 2, 1))) / 9
                y = y - raw[0] * (1 - f / n) + (goal - raw[-1]) * f / n
                yaws.append(0 if f == 0 else goal if f == n else y)
                path.append(ground(shots[f][0]["Hips"] - Vector((shots[0][0]["Hips"].x * (1 - f / n) + shots[n][0]["Hips"].x * f / n, 0, 0))) * k)
        poses = []
        for f in range(n + 1):
            seen = relative(shots[f], path[f] / k, yaws[f])
            home = 0
            pose, root, ankles = fitter.fit(seen, wide, ARMS_OUT[name])
            if stop:
                home = smooth(4, n, f)
                pose, root, ankles = fitter.fit(seen, wide, ARMS_OUT[name], home)
                # The standing foot does not slide while the rest goes home
                still = "Left" if mirrored else "Right"
                fixed = ground(foot) - path[f]
                now = ankles[still] + pose[still + "Foot"] @ sheru.rest[still + "Foot"].inverted() @ sheru.offset(still + "Toes")
                ankles[still] += Vector((fixed.x - now.x, fixed.y - now.y, 0))
                fitter.legs(pose, root, ankles)
            fitter.loose(pose, 3 * math.sin(math.pi * f / n) * (1 - home))
            if stop:
                for b in ("ManeBack1", "ManeBack2", "Pendant"):
                    pose[b] = pose[b].slerp(sheru.idle_turn[b], home)
            poses.append((pose, root))
        # x to his right, z ahead and degrees to his right, the way Unity counts
        print(f"PATH {name}: hips lowered up to {fitter.stretch * 100:.1f} cm")
        print("  new Vector3[] {", ", ".join(
            f"new({-(p - path[0]).x:.3f}f, {-math.degrees(y):.1f}f, {-(p - path[0]).y:.3f}f)" for p, y in list(zip(path, yaws))[::2]), "}")
        both(name, poses, False)

    if not only or "idle" in only:
        idle = next(o for o in bpy.data.objects if o.type == "ARMATURE" and o.animation_data and o.animation_data.action
                    and "Hips" in o.pose.bones and o != sheru.rig)
        poses = []
        for f in range(85):
            bpy.context.scene.frame_set(f)
            m = {n: idle.matrix_world @ idle.pose.bones[n].matrix for n in sheru.order}
            pose = {n: v.to_quaternion() for n, v in m.items()}
            poses.append((phone(sheru, pose, m["Hips"].translation.copy(), f / 84)[0], m["Hips"].translation.copy()))
        write(sheru, "idle_phone", poses, True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
