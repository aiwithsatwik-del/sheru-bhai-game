"""Puts the owner's fighting recordings and the one where he stands up (made on a Mixamo skeleton) on Sheru.

Usage: python Tools/retarget_fight.py FOLDER [clip ...]        needs: pip install bpy scipy
FOLDER holds bag.fbx, block.fbx, punching.fbx, elbow.fbx, standing.fbx and fight_idle.fbx. They must stay out of this public repository.
It writes Art/Animations/sheru_<clip>.fbx and prints the line for clips.csv: hit frame and reach.

All fighting clips stand on the same two spots, the ones of fight_step_*, kick_* and hit_*, so his feet do not slide from one hit to the next.
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Tools"))
from retarget_jump import Recording, Sheru, load, smooth  # noqa: E402
from retarget_walk import SIDES, Fitter, ground, mirror, relative  # noqa: E402
from retarget_walk import write as export  # noqa: E402

STANCE = ROOT / "Art/Animations/sheru_fight_step_forward.fbx"
# clip: recording, mirrored, first frame, contact, last frame at full speed, frames back to the guard, what hits
HITS = {
    "punch_1": ("bag", False, 29, 34, 38, 10, "RightHand"),                     # right straight
    "punch_2": ("bag", False, 50, 55, 58, 11, "LeftHand"),                      # left straight
    "punch_4": ("bag", False, 71, 76, 80, 10, "RightHand"),                     # right again, with more shoulder
    "punch_3": ("punching", False, 10, 16, 25, 9, "LeftHand"),                  # left hook
    "punch_5": ("elbow", True, 100, 107, 113, 13, "RightLowerArm"),             # right elbow
    "finisher": ("elbow", True, 84, 107, 113, 14, "RightLowerArm"),             # left uppercut, then the right elbow
}
OUT = 4                                                                         # degrees the arms go out, he is wider than the man


def moved(sample, shift):
    """The recording with each foot put on its spot. The hips go along with the middle of the feet."""
    place = dict(sample[0])
    for side, _ in SIDES:
        for n in ("Foot", "Toes"):
            place[side + n] = place[side + n] + shift[side]
    place["Hips"] = place["Hips"] + (shift["Left"] + shift["Right"]) / 2
    return place, sample[1]


def shifts(sample, spots, size):
    return {side: ground(spots[side]) / size - ground(sample[0][side + "Toes"]) for side, _ in SIDES}


def home_is(sheru, pose, root):
    """From now on Fitter.fit(home=1) means this pose."""
    sheru.idle = {n: Matrix.Translation(sheru.joint(pose, root, n)) @ pose[n].to_matrix().to_4x4() for n in sheru.order}
    sheru.idle_turn = dict(pose)


class Body:
    """Keeps his hands and forearms out of his coat, mane and legs. He is wider than the man in the recordings."""
    PARTS = {"UpperChest": ("UpperChest", "Chest", "Spine", "Hips"), "Chest": ("Chest", "Spine", "Hips"),
             "Head": ("Head", "Neck", "ManeBack1", "ManeBack2"), "LeftUpperLeg": ("LeftUpperLeg", "LeftLowerLeg"), "RightUpperLeg": ("RightUpperLeg", "RightLowerLeg")}

    def __init__(self, sheru):
        self.sheru = sheru
        mesh = max((o for o in bpy.data.objects if o.type == "MESH" and o.find_armature() == sheru.rig), key=lambda o: len(o.data.polygons))
        names = [g.name for g in mesh.vertex_groups]
        at = [mesh.matrix_world @ v.co for v in mesh.data.vertices]
        owner = [names[max(v.groups, key=lambda g: g.weight).group] if v.groups else "" for v in mesh.data.vertices]
        self.trees = {part: BVHTree.FromPolygons(at, [tuple(p.vertices) for p in mesh.data.polygons if all(owner[v] in bones for v in p.vertices)])
                      for part, bones in self.PARTS.items()}
        head = [v for v, o in zip(at, owner) if o == "Head"]
        self.middle = sum(head, Vector()) / len(head)

    def push(self, pose, root, side):
        """How far the hand has to move to be clear, in the world. A ray from outside finds the surface in front of the hand."""
        s = self.sheru
        hand, lower = s.joint(pose, root, side + "Hand"), s.joint(pose, root, side + "LowerArm")
        knuckle = s.joint(pose, root, side + "MiddleProximal")
        finger = s.joint(pose, root, side + "MiddleIntermediate")
        thumb, index = s.joint(pose, root, side + "ThumbDistal"), s.joint(pose, root, side + "IndexIntermediate")
        best = Vector()
        for point, room in ((thumb, .05), (index, .045), (hand, .045), (hand.lerp(knuckle, .6), .05), (knuckle, .05), (finger, .035), (lower.lerp(hand, .6), .05)):
            for part, tree in self.trees.items():
                back = s.rest[part] @ pose[part].inverted()
                local = back @ (point - s.joint(pose, root, part)) + s.bones[part].head_local
                bone = s.bones[part]
                if part == "Head":
                    centre = self.middle
                elif "Leg" in part:
                    if not bone.tail_local.z - .06 < local.z < bone.head_local.z - .1:
                        continue
                    centre = bone.head_local.lerp(bone.tail_local, (bone.head_local.z - local.z) / (bone.head_local.z - bone.tail_local.z))
                else:
                    centre = Vector((0, bone.head_local.y, local.z))
                away = local - centre
                far = away.length
                away.normalize()
                hit = tree.ray_cast(centre + away * 1.2, -away, 1.2)[0]
                if hit is None:
                    continue
                short = (hit - centre).length + room - far
                if 0 < short < .3 and short > best.length:
                    best = back.inverted() @ (away * short)
        return best

    def reach(self, pose, root, side, move):
        s = self.sheru
        upper, lower, hand = side + "UpperArm", side + "LowerArm", side + "Hand"
        shoulder, elbow, wrist = (s.joint(pose, root, n) for n in (upper, lower, hand))
        a, b = s.offset(lower).length, s.offset(hand).length
        span = wrist + move - shoulder
        far, axis = min(span.length, (a + b) * .998), span.normalized()
        pole = elbow - shoulder + move * .5
        pole = (pole - axis * pole.dot(axis)).normalized()
        c = (a * a - b * b + far * far) / (2 * far)
        bent = shoulder + axis * c + pole * math.sqrt(max(0, a * a - c * c))
        for n, child, goal in ((upper, lower, bent - shoulder), (lower, hand, shoulder + axis * far - bent)):
            now = pose[n] @ s.rest[n].inverted() @ s.offset(child)
            pose[n] = now.rotation_difference(goal) @ pose[n]

    def clear(self, poses, loop):
        n = len(poses)
        for turn in range(6):
            for side, _ in SIDES:
                moves = [self.push(p, r, side) for p, r in poses]
                for _ in range(2 if turn < 5 else 1):                          # spread over the frames around, so the hand does not jump
                    near = [(moves[(i - 1) % n if loop else max(0, i - 1)], moves[(i + 1) % n if loop else min(n - 1, i + 1)]) for i in range(n)]
                    moves = [max((m, (m + a + b) / 3, a * .6, b * .6), key=lambda v: v.length) for m, (a, b) in zip(moves, near)]
                for (p, r), m in zip(poses, moves):
                    if m.length > .001:
                        self.reach(p, r, side, m)


def main(folder, only=()):
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / "Art/Rig/sheru_rigged.blend"))
    bpy.context.scene.render.fps = 30
    sheru = Sheru()
    body = Body(sheru)

    def write(name, poses, loop):
        poses = [(dict(p), r) for p, r in poses]
        body.clear(poses, loop)
        export(sheru, name, poses + poses[:1] if loop else poses, loop)

    step = load(STANCE)
    bpy.context.scene.frame_set(0)
    spots = {side: (step.matrix_world @ step.pose.bones[side + "Toes"].matrix).translation.copy() for side, _ in SIDES}
    recs = {}

    def rec(name):
        if name not in recs:
            recs[name] = Recording(Path(folder) / f"{name}.fbx")
        return recs[name]

    def wanted(name):
        return not only or name in only

    # Standing up: the right foot stays, the left one steps to where the idle has it
    if wanted("get_up"):
        r = rec("standing")
        fitter = Fitter(r, sheru)
        end = r.at(80)
        right = ground(sheru.idle["RightToes"].translation) / fitter.size - ground(end[0]["RightToes"])
        poses, last = [], 64
        for f in range(last + 1):
            t = f * 80 / last
            home = smooth(57, 77, t)
            pose, root, _ = fitter.fit(moved(r.at(t), {"Left": right, "Right": right}), 0, 13 + 14 * smooth(15, 25, t) * (1 - smooth(40, 55, t)), home)
            fitter.loose(pose, 6 * math.sin(math.pi * f / last) * (1 - home))
            for b in ("ManeBack1", "ManeBack2", "Pendant"):
                pose[b] = pose[b].slerp(sheru.idle_turn[b], home)
            poses.append((pose, root))
        write("get_up", poses, False)

    # The stance. Its first pose is the guard that every hit goes back to.
    r = rec("fight_idle")
    fitter = Fitter(r, sheru)
    middle = {n: sum((r.at(f)[0][n] for f in range(0, 99, 9)), Vector()) / 11 for n in ("LeftToes", "RightToes")}
    shift = shifts((middle, None), spots, fitter.size)
    poses = []
    for f in range(99 if wanted("fight_idle") else 1):
        pose, root, _ = fitter.fit(moved(r.at(f), shift), 0, OUT)
        fitter.loose(pose, 2 * math.sin(2 * math.pi * f / 16.5))
        poses.append((pose, root))
    if wanted("fight_idle"):
        write("fight_idle", poses, True)
    guard = [(dict(poses[0][0]), poses[0][1])]
    body.clear(guard, False)
    home_is(sheru, *guard[0])

    # Block: the high guard, breathing, and the lean away when a hit lands on it
    r = rec("block")
    fitter = Fitter(r, sheru)
    shift = shifts(r.at(44), spots, fitter.size)
    if wanted("block"):
        poses = []
        for f in range(40):
            pose, root, _ = fitter.fit(moved(r.at(44 + 1.2 * math.sin(2 * math.pi * f / 40)), shift), 0, OUT)
            fitter.loose(pose, 1.5 * math.sin(2 * math.pi * f / 40))
            poses.append((pose, root))
        write("block", poses, True)
    if wanted("block_hit"):
        poses = []
        for f in range(24):
            pose, root, _ = fitter.fit(moved(r.at(5 + f * 1.05), shift), 0, OUT)
            fitter.loose(pose, 5 * math.sin(math.pi * f / 23))
            poses.append((pose, root))
        write("block_hit", poses, False)

    for name, (which, mirrored, first, hit, last, back, part) in HITS.items():
        if not wanted(name):
            continue
        r = rec(which)
        fitter = Fitter(r, sheru)

        def shot(t):
            got = mirror(r.at(t)) if mirrored else r.at(t)
            return relative(got, Vector(), 0)

        shift = shifts(shot(hit), spots, fitter.size)
        poses, reach = [], 0
        for f in range(last - first + back + 1):
            over = max(0, first + f - last)
            t = first + f if not over else last + over * (1 - over / (2 * back))              # slows down while he goes back to the guard
            home = smooth(0, back, over)
            pose, root, _ = fitter.fit(moved(shot(t), shift), 0, 7 if name == "punch_4" else 2, home)
            fitter.loose(pose, 5 * math.sin(math.pi * f / (last - first + back)))
            for b in ("ManeBack1", "ManeBack2", "Pendant"):
                pose[b] = pose[b].slerp(sheru.idle_turn[b], home)
            poses.append((pose, root))
            if first + f == hit:
                tip = part if "Lower" in part else part.replace("Hand", "MiddleIntermediate")
                reach = -sheru.joint(pose, root, tip).y
        write(name, poses, False)
        print(f"ROW {name},{len(poses) - 1},{(len(poses) - 1) / 30:.4f},no,0,hit {hit - first} reach {reach:.3f},Tools/retarget_fight.py | hips lowered up to {fitter.stretch * 100:.1f} cm")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
