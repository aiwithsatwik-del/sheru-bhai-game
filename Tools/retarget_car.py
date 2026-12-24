"""Puts the owner's two car recordings (made on a Mixamo skeleton) on Sheru: getting into and out of a car.

Usage: python Tools/retarget_car.py FOLDER [car_get_in|car_get_out]        needs: pip install bpy scipy
FOLDER holds car_enter.fbx and car_exit.fbx. They must stay out of this public repository.
It writes Art/Animations/sheru_car_get_in.fbx and sheru_car_get_out.fbx, and the way he goes into Game/Assets/Scripts/CarSteps.cs.

The recordings show a high car with the driver on the left. Ours are low, the driver sits on the right and the door swings up,
so the recordings are mirrored, his hips go further down, his feet land beside our sill and on our floor, and he leans to
keep his mane out of the roof. The clips are made for car_white_gold. CarStep.cs moves them over for every other car.
Places are metres in the car, the way Unity counts them: x right, y up, z ahead, from the middle of the car on the ground.
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Tools"))
from retarget_jump import Recording, Sheru, heading, smooth  # noqa: E402
from retarget_walk import SIDES, Fitter, mirror, spin, write  # noqa: E402

SPEED = 1.5                                     # the recordings are slow, the game is not
# car_white_gold: the numbers of its Cabin and door in SceneBuilder.cs
SIZE = .85
HIPS, ANKLE, WHEEL, AXIS, RIM, RECLINE = Vector((.3625, .27, .22)), Vector((.13, .235, .8)), Vector((.362, .678, .575)), Vector((0, .251, -.968)), .156, 13
HINGE, SWING, HANDLE, ANGLE = Vector((.87, .65, .88)), Vector((.83, -.55, 0)).normalized(), Vector((-.006, -.027, -.975)), 78
ROOF = Vector((.5, 1.21, .02))                  # his left hand rests here while he climbs in

IN = {"rec": "car_enter", "first": 18, "last": 144, "slow": (18, 30), "seat": 160, "turn": math.pi / 2}
OUT = {"rec": "car_exit", "first": 8, "last": 146, "slow": (128, 146), "seat": 4, "turn": 0}


def u2b(v):
    return Vector((-v[0], -v[2], v[1]))


def bump(a, b, c, d, t):
    return smooth(a, b, t) * (1 - smooth(c, d, t))


def door(t, going_in):
    """How far the door is open, 0 to 1."""
    return bump(33, 50, 109, 124, t) if going_in else bump(22, 42, 115, 130, t)


def on_door(inside, opened):
    """The handle outside, or the place inside that he pulls. High up his hand slides to the lower edge, which is nearer to him."""
    at = Vector((HANDLE.x, HANDLE.y - (.45 if inside else .35) * opened, HANDLE.z))
    if inside:
        at = at + Vector((-.09, .02, -HANDLE.z * .6))
    # Unity turns the other way round than Blender, so the angle is negative here
    return HINGE + Quaternion(SWING, math.radians(ANGLE * opened)) @ at


def bend(points, x):
    for (a, p), (b, q) in zip(points, points[1:]):
        if x <= b or (b, q) == points[-1]:
            return p + (q - p) * (x - a) / (b - a)


class Seat:
    """The driving pose of DriverFit.cs, in his own metres."""

    def __init__(self, sheru, fitter):
        self.sheru, self.fitter = sheru, fitter
        s = sheru
        side = Vector((1, 0, 0))
        self.turn = {}
        back = -RECLINE
        for n in s.order:
            k = {"Hips": .9, "Spine": .9, "Chest": .75, "UpperChest": .55, "Neck": .2, "Head": 0}.get(n)
            a = back * k + (4 if n == "Neck" else 6 if n == "Head" else 0) if k is not None else 0
            if "Leg" in n:
                a = -60 if "Upper" in n else 0
            if "Foot" in n or "Toes" in n:
                a = -38
            if any(w in n for w in ("Shoulder", "Arm", "Hand")):
                a = back * .5
            self.turn[n] = Quaternion(side, math.radians(a)) @ s.rest[n]
        for n in ("ManeBack1", "ManeBack2", "Pendant"):
            p = s.bones[n].parent.name
            self.turn[n] = self.turn[p] @ s.rest[p].inverted() @ s.rest[n]


def arm(sheru, pose, root, side, wrist, pole, weight):
    """Two bones to a place, for the arm. Fingers and hand keep their turn against the lower arm."""
    s = sheru
    upper, lower, hand = side + "UpperArm", side + "LowerArm", side + "Hand"
    shoulder = s.joint(pose, root, upper)
    now = s.joint(pose, root, hand)
    wrist = now.lerp(wrist, weight)
    a, b = s.offset(lower).length, s.offset(hand).length
    span = wrist - shoulder
    far, axis = min(span.length, (a + b) * .995), span.normalized()
    out = (s.joint(pose, root, lower) - shoulder) * (1 - weight) + pole.normalized() * .3 * weight
    out = (out - axis * out.dot(axis)).normalized()
    c = (a * a - b * b + far * far) / (2 * far)
    elbow = shoulder + axis * c + out * math.sqrt(max(0, a * a - c * c))
    children = [n for n in s.order if n.startswith(side) and any(w in n for w in ("Hand", "Thumb", "Index", "Middle", "Ring", "Little"))]
    before = pose[lower].copy()
    for n, child, goal in ((upper, lower, elbow - shoulder), (lower, hand, shoulder + axis * far - elbow)):
        old = pose[n] @ s.rest[n].inverted() @ s.offset(child)
        pose[n] = old.rotation_difference(goal) @ pose[n]
    more = pose[lower] @ before.inverted()
    for n in children:
        pose[n] = more @ pose[n]


def make(sheru, rec, way):
    going_in = way is IN
    fitter = Fitter(rec, sheru)
    seat = Seat(sheru, fitter)
    k = fitter.size
    turn = spin(way["turn"])

    def shot(t):
        place, turned = mirror(rec.at(t))
        return {n: turn @ v for n, v in place.items()}, {n: turn @ q for n, q in turned.items()}

    base = shot(way["seat"])[0]["Hips"]

    def ground(p, back=None):
        """A place of the recording on the ground of our car: x to the right, z ahead."""
        d, f = -(p.x - base.x) * k, -(p.y - base.y) * k
        away = smooth(.1, .5, d) if back is None else back           # behind the open door
        if going_in:
            d2 = bend(((0, 0), (.7, .76), (1.08, .84), (1.42, 1.1)), d)
            f2 = f - .42 * away
        else:
            d2 = bend(((0, 0), (.8, .78), (1.28, .86), (1.6, 1.12)), d)
            f2 = f - .40 * away
        return Vector((HIPS.x + d2, 0, HIPS.z + f2))

    frames = [way["first"]]
    while frames[-1] < way["last"] - .1:
        frames.append(frames[-1] + (1 if way["slow"][0] <= frames[-1] < way["slow"][1] else SPEED))
    path, yaws, poses, seen = [], [], [], []
    stoop = [0] * len(frames)                   # how far he goes down to the handle, found in the first round
    for turn_of, i in [(0, i) for i in range(len(frames))] + [(1, i) for i in range(len(frames))]:
        t = frames[i]
        if turn_of == 1 and i == 0:
            wide = 6
            most = [max(stoop[max(0, j - 1):j + 2]) for j in range(len(stoop))]
            stoop = [sum(most[min(len(most) - 1, max(0, j + d))] * (wide - abs(d)) for d in range(-wide, wide + 1)) / wide ** 2 for j in range(len(most))]
            if going_in:
                stoop = [v * smooth(-1, 7, j) for j, v in enumerate(stoop)]
            else:
                stoop = [v * smooth(-1, 7, len(stoop) - 1 - j) for j, v in enumerate(stoop)]
        place, turned = shot(t)
        if going_in:
            small, low, sit = smooth(60, 92, t), smooth(77, 98, t), smooth(86, 106, t)
            feet = {"Left": smooth(78, 100, t), "Right": smooth(88, 102, t)}
            tilt, bow = 7 * bump(68, 86, 90, 106, t), -12 * bump(62, 76, 90, 108, t)
        else:
            small, low, sit = 1 - smooth(48, 84, t), 1 - smooth(54, 74, t), 1 - smooth(22, 58, t)
            feet = {"Right": 1 - smooth(44, 58, t), "Left": 1 - smooth(44, 66, t)}
            tilt, bow = 5 * bump(40, 58, 66, 80, t), -12 * bump(46, 58, 70, 84, t)
        size = 1 + (SIZE - 1) * small
        hips = ground(place["Hips"])
        changed = dict(place)
        for n in ("LeftFoot", "LeftToes", "RightFoot", "RightToes"):
            # The foot that is in the car first stays near him and goes ahead when he sits down
            ball = ground(place[n[:-4] + "Toes"], (1 - feet["Left"]) if n.startswith("Left") else None)
            v = u2b(ball - hips) / size / k
            off = place[n] - place[n[:-4] + "Toes"]
            changed[n] = Vector((v.x + off.x, v.y + off.y, place[n].z))
        changed["Hips"] = Vector((0, 0, place["Hips"].z))
        pose, root, ankles = fitter.fit((changed, turned), 0, 4)
        # Down into the low seat, with his back out of the door until his head is under the roof
        root = Vector((0, 0, root.z + (HIPS.y / SIZE - root.z) * low))
        leg = ("Leg", "Foot", "Toes")
        for n in sheru.order:
            if n in pose and n in seat.turn and not any(w in n for w in ("Arm", "Hand", "Thumb", "Index", "Middle", "Ring", "Little")):
                pose[n] = pose[n].slerp(seat.turn[n], feet[n[:5].strip("U") if n.startswith("Right") else "Left"] if any(w in n for w in leg) else sit)
        lean = Quaternion((0, 1, 0), -math.radians(tilt)) @ Quaternion((1, 0, 0), math.radians(bow))
        for n in sheru.order:
            if n in pose and not any(w in n for w in leg) and n != "Hips":
                part = {"Spine": .4, "Chest": .75}.get(n, 1)
                pose[n] = Quaternion().slerp(lean, part) @ pose[n]
        for side, sign in SIDES:
            spot = Vector((HIPS.x - sign * ANKLE.x, ANKLE.y, ANKLE.z))
            goal = u2b(spot - hips) / size
            w = feet[side]
            lift = (.16 if side == "Right" else .03) * math.sin(math.pi * w)                               # over the sill
            ankles[side] = ankles[side].lerp(goal, w) + Vector((0, 0, lift))
        def body(p):
            return u2b(p - hips) / size

        opened = door(t, going_in)
        outside, inside = ((bump(22, 29, 44, 52, t), bump(98, 108, 125, 131, t)) if going_in else
                           (bump(102, 113, 131, 139, t), bump(12, 21, 44, 52, t)))
        grip_at = on_door(inside > outside, opened) + (Vector((-.07, 0, -.03)) if inside > outside else Vector((.08, -.02, -.03)))

        def down(u):
            """He bends his knees and his back towards the handle."""
            bent, low_root = dict(pose), root - Vector((0, 0, .3 * u if outside > 0 or inside == 0 else 0))
            face = turned["Hips"] @ Vector((0, -1, 0)) if inside <= outside else Vector((-1, -.35, 0))
            side = Vector((0, 0, 1)).cross(Vector((face.x, face.y, 0)).normalized())
            for n in sheru.order:
                if n in bent and n != "Hips" and not any(w in n for w in leg):
                    part = {"Spine": .45, "Chest": .75, "Neck": .8, "Head": .55}.get(n, 1)
                    bent[n] = Quaternion(side, math.radians((52 if inside <= outside else 24) * u * part)) @ bent[n]
            fitter.legs(bent, low_root, {n: v.copy() for n, v in ankles.items()})
            return bent, low_root

        full = sheru.offset("RightLowerArm").length + sheru.offset("RightHand").length
        if turn_of == 0:
            if inside > .6 or outside > .6 and opened < .5:
                for u in range(0, 11):
                    tried, low_root = down(u / 10)
                    stoop[i] = u / 10
                    if (sheru.joint(tried, low_root, "RightUpperArm") - body(grip_at)).length < full * .94:
                        break
            continue
        pose, root = down(stoop[i])
        fitter.loose(pose, 0)

        # Hands: the wheel, the roof and the door
        axis = u2b(AXIS).normalized()
        wheel = {"Left": smooth(100, 122, t), "Right": smooth(125, 138, t)} if going_in else {"Left": 1 - smooth(12, 30, t), "Right": 1 - smooth(8, 16, t)}
        for side, sign in SIDES:
            grip = WHEEL + Vector((-sign * RIM * .98, RIM * .2, 0)) + AXIS * .035 + Vector((-sign * .03, -.03, 0))
            arm(sheru, pose, root, side, body(grip), Vector((sign * .62, .1, -.75)), wheel[side])
        if going_in:
            arm(sheru, pose, root, "Left", body(ROOF + Vector((0, .01, -.04))), Vector((.5, .6, -.2)), bump(58, 68, 78, 88, t))
            arm(sheru, pose, root, "Right", root + Vector((-.25, -.3, .14)), Vector((-.6, .5, -.3)), bump(56, 68, 97, 108, t))        # on his knee
        else:
            arm(sheru, pose, root, "Right", root + Vector((-.25, -.3, .14)), Vector((-.6, .5, -.3)), bump(44, 54, 66, 78, t))
        reached = (sheru.joint(pose, root, "RightUpperArm") - body(grip_at)).length / full
        if max(outside, inside) > 0:
            arm(sheru, pose, root, "Right", body(grip_at), Vector((-.5, .3, -.8)), max(outside, inside))         # the wrist is behind the palm
        yaw = heading(turned["Hips"] @ Vector((0, -1, 0)))
        path.append(hips)
        yaws.append(yaw)
        poses.append((pose, root))
        crossed = smooth(48, 66, t) if going_in else 1 - smooth(68, 92, t)
        seen.append((opened, size, small, low, crossed, outside, inside, reached, stoop[i], round(t, 1)))
    # He begins and ends the way he looks, in the seat he looks ahead
    for i in range(1, len(yaws)):
        yaws[i] += 2 * math.pi * round((yaws[i - 1] - yaws[i]) / (2 * math.pi))
    n = len(yaws) - 1
    soft = [sum(yaws[min(n, max(0, i + d))] * w for d, w in zip(range(-4, 5), (1, 2, 3, 4, 5, 4, 3, 2, 1))) / 25 for i in range(n + 1)]
    goal = 2 * math.pi * round((soft[n] if going_in else soft[0]) / (2 * math.pi))
    out = []
    for i, ((pose, root), t) in enumerate(zip(poses, frames)):
        w = smooth(70, 110, t) if going_in else 1 - smooth(20, 60, t)
        yaw = soft[i] * (1 - w) + goal * w - goal
        q = spin(yaw).inverted()
        out.append(({b: q @ r for b, r in pose.items()}, q @ root))
        path[i] = (path[i].x, -math.degrees(yaw), path[i].z)
    return out, path, seen


def main(folder, only=()):
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / "Art/Rig/sheru_rigged.blend"))
    bpy.context.scene.render.fps = 30
    sheru = Sheru()
    code = ROOT / "Game/Assets/Scripts/CarSteps.cs"
    for name, way in (("car_get_in", IN), ("car_get_out", OUT)):
        if only and name not in only:
            continue
        poses, path, seen = make(sheru, Recording(Path(folder) / f"{way['rec']}.fbx"), way)
        write(sheru, name, poses, False)
        rows = "".join(f"            {x:.3f}f, {y:.1f}f, {z:.3f}f, " + ", ".join(f"{v:.3f}f" for v in (row[0], *row[2:7])) + ",\n" for (x, y, z), row in zip(path, seen))
        head, rest = code.read_text().split(f"// {name} begins\n")
        code.write_text(head + f"// {name} begins\n" + rows + f"            // {name} ends\n" + rest.split(f"// {name} ends\n")[1])
        for i, ((x, y, z), row) in enumerate(zip(path, seen)):
            print("STEP", name, i, f"{x:.3f} {y:.1f} {z:.3f}", " ".join(f"{v:.3f}" for v in row))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
