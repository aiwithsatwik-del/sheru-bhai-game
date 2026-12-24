"""Checks a walk, run or sprint clip against the numbers of a good one.
Usage: python Tools/check_walk.py walk Art/Animations/sheru_walk.fbx     (or run, or sprint)
For others: python Tools/check_walk.py walk Art/Animations/sherini/sherini_walk.fbx sherini     (or chhota)
Needs: pip install bpy numpy. The clip stays on the spot, faces -Y in Blender and has two steps.
It measures. It cannot see style, so always look at a front, a side and a back view too.
Tools/check_overlap.py finds hands and legs that go through the body. A clip must pass both."""
import sys
import bpy
import numpy as np
from mathutils import Vector

FPS = 30
PACE = {"walk": 1.5, "run": 4.9, "sprint": 7.5}       # metres per second in the game
# name: (unit, walk, run, sprint), each as (lowest, highest)
GOOD = {
    "speed the feet are made for": ("m/s", (1.3, 1.7), (4.2, 5.2), (6.5, 8.5)),
    "time with both feet in the air": ("%", (0, 0), (20, 40), (30, 55)),
    "knee sideways of the line hip to ankle": ("cm", (0, 5), (0, 6), (0, 6)),
    "knee bend when the foot lands": ("deg", (4, 18), (14, 32), (18, 38)),
    "knee bend at the most": ("deg", (52, 75), (85, 125), (100, 140)),
    "knee bend at the most while standing on it": ("deg", (12, 28), (35, 50), (35, 52)),
    "knee: biggest jerk between frames": ("deg", (0, 9), (0, 20), (0, 28)),
    "knee: times it changes direction": ("", (4, 4), (4, 4), (4, 4)),
    "toe jerk while the foot is in the air": ("cm", (0, 3.5), (0, 6), (0, 9)),
    "lowest height of the hips": ("m", (.93, .97), (.88, .96), (.88, .96)),
    "ankle lift": ("cm", (12, 24), (28, 55), (38, 70)),
    "toe above heel when the foot lands": ("deg", (12, 30), (-8, 20), (-20, 12)),
    "heel above toe just before lift-off": ("deg", (28, 60), (35, 75), (40, 80)),
    "foot from the middle line, on the ground": ("cm", (11, 13.5), (10, 13), (10, 13)),
    "hips up and down": ("cm", (2.5, 4.5), (6, 12), (6, 12)),
    "hips twist": ("deg", (3, 7), (3, 9), (3, 10)),
    "hips drop to the side": ("deg", (1.5, 4), (1.5, 4), (1.5, 4)),
    "hips travel side to side": ("cm", (3, 5), (1, 2.5), (1, 2.5)),
    "toes point outwards": ("deg", (6, 14), (2, 10), (0, 10)),
    "hand from the middle line, in front": ("cm", (24, 33), (18, 30), (17, 30)),
    "wrist from the middle line, passing the hip": ("cm", (35, 39), (35, 41), (35, 43)),
    "elbow bend while the hand passes the hip": ("deg", (8, 22), None, None),
    "head up and down": ("cm", (2, 4), None, None),
    "planted foot slides at the game's speed": ("cm", (0, 1.5), (0, 1.5), (0, 1.5)),
    "chest turns against the hips": ("deg", (8, 20), (15, 32), (18, 38)),
    "elbow bend changes by": ("deg", (12, 60), (15, 70), (20, 80)),
    "head turns": ("deg", (0, 6), (0, 7), (0, 8)),
}

# What is different for the others, as (walk, run). They have no sprint. Without a line here Sheru's number counts.
OTHERS = {
    "sherini": ({"walk": 1.4, "run": 4.2}, {
        "wrist from the middle line, passing the hip": (None, None),       # Tools/check_overlap.py tells it
        "elbow bend while the hand passes the hip": (None, None),
        "head up and down": (None, None),
        "hips up and down": ((3, 6), (6, 12)),
        "speed the feet are made for": ((1.3, 1.5), (3.8, 4.6)),
        "lowest height of the hips": ((.86, .92), (.81, .91)),
        "foot from the middle line, on the ground": ((7, 9), (4, 7)),
        "hips twist": ((6, 8), (6, 9)),
        "hips drop to the side": ((3, 4), (2, 4)),
        "hips travel side to side": ((0, 3), (0, 2)),
        "toes point outwards": ((5, 7), (3, 6)),
        "hand from the middle line, in front": ((22, 27), (17, 24)),
        "chest turns against the hips": ((8, 14), (15, 26)),
    }),
    "chhota": ({"walk": 1.1, "run": 3.6}, {
        "wrist from the middle line, passing the hip": (None, None),       # Tools/check_overlap.py tells it
        "elbow bend while the hand passes the hip": (None, None),
        "head up and down": (None, None),
        "speed the feet are made for": ((1.0, 1.2), (3.2, 4.0)),
        "knee sideways of the line hip to ankle": ((0, 3), (0, 3.5)),
        "knee bend at the most": ((55, 85), (85, 130)),
        "knee: biggest jerk between frames": ((0, 13), (0, 28)),
        "toe jerk while the foot is in the air": ((0, 3.5), (0, 6)),
        "lowest height of the hips": (None, None),          # after he is on the skeleton
        "ankle lift": ((7, 14), (15, 32)),
        "foot from the middle line, on the ground": ((5, 7), (3, 5)),
        "hips up and down": ((2, 4), (3, 7)),
        "hips twist": ((5, 8), (6, 10)),
        "hips drop to the side": ((2, 4), (2, 5)),
        "hips travel side to side": ((0, 2), (0, 1.5)),
        "hand from the middle line, in front": ((14, 20), (13, 20)),
        "planted foot slides at the game's speed": ((0, 1), (0, 1)),
        "chest turns against the hips": ((10, 20), (18, 32)),
    }),
}


def bend(a, b):
    return np.degrees(np.arccos(np.clip((a * b).sum(1), -1, 1)))


def main(kind, path, who="sheru"):
    pace, own = OTHERS.get(who, (PACE, {}))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = FPS
    bpy.ops.import_scene.fbx(filepath=path, anim_offset=0)
    rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    first, last = (int(round(v)) for v in rig.animation_data.action.frame_range)
    frames = []
    for f in range(first, last):                    # the last frame repeats the first
        bpy.context.scene.frame_set(f)
        frames.append({b.name: (rig.matrix_world @ b.matrix).copy() for b in rig.pose.bones})
    n = len(frames)
    at = lambda b: np.array([d[b].translation[:] for d in frames])
    along = lambda b: np.array([(d[b].to_3x3() @ Vector((0, 1, 0))).normalized()[:] for d in frames])
    yaw = lambda l, r: np.degrees(np.arctan2(*(at(l) - at(r))[:, [1, 0]].T))
    out = {k: [] for k in GOOD}
    air = np.ones(n, bool)
    for s in ("Left", "Right"):
        hip, knee, ankle, toe = (at(s + b) for b in ("UpperLeg", "LowerLeg", "Foot", "Toes"))
        flat = ankle[:, 2] - toe[:, 2]
        rest = np.median(flat[np.argsort(ankle[:, 2] + toe[:, 2])[:max(3, n // 6)]])     # both low: foot is flat
        down = (toe[:, 2] < toe[:, 2].min() + .02) | (ankle[:, 2] < ankle[:, 2].min() + .02)
        # one foot is on the ground once in a loop: keep the longest stretch
        runs, best = 0, (0, 0)
        for i in range(2 * n):
            runs = runs + 1 if down[i % n] else 0
            if min(runs, n) > best[0]:
                best = (min(runs, n), i)
        ground = [(best[1] - best[0] + 1 + i) % n for i in range(best[0])]
        air[ground] = False
        length = np.linalg.norm(toe - ankle, axis=1)
        tilt = np.degrees(np.arcsin(np.clip((flat - rest) / length, -1, 1)))            # heel up is positive
        bent = bend(along(s + "UpperLeg"), along(s + "LowerLeg"))
        mid = ground[len(ground) // 4: max(len(ground) // 4 + 2, len(ground) * 3 // 4)]
        steps = [(ankle[(i + 1) % n, 1] - ankle[i, 1]) * FPS for i in mid]
        out["speed the feet are made for"].append(np.median(steps))
        t = np.clip((hip[:, 2] - knee[:, 2]) / np.maximum(hip[:, 2] - ankle[:, 2], .05), 0, 1)
        out["knee sideways of the line hip to ankle"].append(np.abs(knee[:, 0] - hip[:, 0] - t * (ankle[:, 0] - hip[:, 0])).max() * 100)
        out["knee bend when the foot lands"].append(bent[ground[0]])
        out["knee bend at the most"].append(bent.max())
        out["knee bend at the most while standing on it"].append(max(bent[i] for i in ground if abs(tilt[i]) < 12))   # flat foot
        out["knee: biggest jerk between frames"].append(np.abs(np.roll(bent, -1) - 2 * bent + np.roll(bent, 1)).max())
        turns = [d for d in np.diff(np.append(bent, bent[0])) if abs(d) > 1.5]          # small wobbles do not count
        out["knee: times it changes direction"].append(sum(a * b < 0 for a, b in zip(turns, turns[1:] + turns[:1])))
        jerk = np.linalg.norm(np.roll(toe, -1, 0) - 2 * toe + np.roll(toe, 1, 0), axis=1) * 100
        flying = [i for i in range(n) if not {(i - 1) % n, i, (i + 1) % n} & set(ground)]
        out["toe jerk while the foot is in the air"].append(jerk[flying].max())
        out["ankle lift"].append(np.ptp(ankle[:, 2]) * 100)
        out["toe above heel when the foot lands"].append(-tilt[ground[0]])
        out["heel above toe just before lift-off"].append(tilt[ground[-1]])
        out["foot from the middle line, on the ground"].append(abs(ankle[mid, 0].mean() - at("Hips")[:, 0].mean()) * 100)
        way = (toe - ankle)[mid]
        out["toes point outwards"].append(np.degrees(np.arctan2(way[:, 0] * (1 if s == "Left" else -1), -way[:, 1])).mean())
        hand = at(s + "Hand")
        out["hand from the middle line, in front"].append(abs(hand[hand[:, 1].argmin(), 0] - at("Hips")[:, 0].mean()) * 100)
        middle = at("Hips")
        beside = [abs(hand[i, 0] - middle[i, 0]) * 100 for i in range(n) if abs(hand[i, 1] - middle[i, 1]) < .12]
        out["wrist from the middle line, passing the hip"].append(min(beside, default=99))
        flat_now = [i for i in ground if toe[i, 2] < toe[:, 2].min() + .01 and toe[(i + 1) % n, 2] < toe[:, 2].min() + .01]
        out["planted foot slides at the game's speed"].append(sum(abs(toe[(i + 1) % n, 1] - toe[i, 1] - pace[kind] / FPS) for i in flat_now) * 100)
        elbow = bend(along(s + "UpperArm"), along(s + "LowerArm"))
        out["elbow bend changes by"].append(np.ptp(elbow))
        out["elbow bend while the hand passes the hip"].append(np.mean([elbow[i] for i in range(n) if abs(hand[i, 1] - middle[i, 1]) < .12] or [0]))
    out["time with both feet in the air"] = [air.mean() * 100]
    out["hips travel side to side"] = [np.ptp(at("Hips")[:, 0]) * 100]
    out["hips up and down"] = [np.ptp(at("Hips")[:, 2]) * 100]
    out["head up and down"] = [np.ptp(at("Head")[:, 2]) * 100]
    out["lowest height of the hips"] = [at("Hips")[:, 2].min()]
    hips, chest = yaw("LeftUpperLeg", "RightUpperLeg"), yaw("LeftUpperArm", "RightUpperArm")
    out["hips twist"] = [np.ptp(hips)]
    legs = at("LeftUpperLeg") - at("RightUpperLeg")
    out["hips drop to the side"] = [np.ptp(np.degrees(np.arctan2(legs[:, 2], np.abs(legs[:, 0]))))]
    out["chest turns against the hips"] = [np.ptp(chest - hips)]
    head = [d["Head"].to_3x3() @ frames[0]["Head"].to_3x3().inverted() for d in frames]
    out["head turns"] = [np.ptp(np.degrees([m.to_euler("XYZ").z for m in head]))]

    which = ("walk", "run", "sprint").index(kind) + 1
    bad = 0
    print(f"{kind}: {n} frames, {n / FPS:.2f} s")
    for name, row in GOOD.items():
        good = own[name][which - 1] if name in own else row[which]
        if good is None:
            continue
        low, high = good
        ok = all(low - .5 * (row[0] in ("cm", "deg", "%")) <= v <= high + .5 * (row[0] in ("cm", "deg", "%")) for v in out[name])
        bad += not ok
        print(f"  {'ok ' if ok else 'FIX'} {name:42s} {' / '.join(f'{v:.{2 if row[0] == 'm' else 1}f}' for v in out[name]):>14s} {row[0]:4s} good: {low} to {high}")
    print("PASS" if not bad else f"{bad} numbers to fix")
    return bad


if __name__ == "__main__":
    who = sys.argv[3] if len(sys.argv) == 4 else "sheru"
    if len(sys.argv) not in (3, 4) or who not in ("sheru", *OTHERS) or sys.argv[1] not in OTHERS.get(who, (PACE,))[0]:
        sys.exit(__doc__)
    sys.exit(bool(main(sys.argv[1], sys.argv[2], who)))
