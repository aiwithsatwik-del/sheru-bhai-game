"""Makes Sheru's ten riding clips for the sports bikes from numbers: getting on and off, idle, start and the six riding loops.
Usage: python Tools/superbike_clips.py [clip ...]              writes Art/Animations/sheru_superbike_*.fbx and the lines in clips.csv
       python Tools/superbike_clips.py --look OUT.jpg BIKE.glb [clip:frame ...]      pictures with a bike under him, nothing is saved
All places are on the bike "bike_super" standing upright: Blender metres, the bike looks to -Y, his left is +X. The game moves
hips, hands and feet onto the places of each bike by itself, see RiderFit.cs.      Needs: pip install bpy numpy scipy pillow"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from scipy.interpolate import PchipInterpolator

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "Tools"))
SEAT = (0, .243, .934)                  # his hip bone on the saddle
GRIP = (.303, -.312, .919)              # wrists: the palm lies on the rubber
PEG = (.262, .340, .488)                # ankles: the ball of the foot stands on the peg
GROUND = (.42, .13, .105)               # left ankle with the foot flat on the road
TANK = (.14, -.13, 1.075)               # right wrist: the palm rests on the front of the tank while the bike leans
BESIDE = (.60, .05)                     # where he stands before and after
STAND = 9                               # degrees the bike leans on its stand, to his left

bpy.ops.wm.open_mainfile(filepath=ROOT + "/Art/Rig/sheru_rigged.blend")
S = bpy.context.scene
rig = bpy.data.objects["sheru_rig"]
PB = rig.pose.bones
for b in PB:
    b.rotation_mode = "QUATERNION"
    for c in list(b.constraints):
        b.constraints.remove(c)
REST = {b.name: b.matrix_local.to_quaternion() for b in rig.data.bones}
HEAD = {b.name: b.head_local.copy() for b in rig.data.bones}
LOCAL = {b.name: ((b.parent.matrix_local.inverted() if b.parent else Matrix()) @ b.matrix_local).copy() for b in rig.data.bones}
PARENT = {b.name: b.parent.name if b.parent else None for b in rig.data.bones}
BONES = [b.name for b in rig.data.bones if b.use_deform]            # parents come first
FINGERS = [n for n in BONES if any(k in n for k in ("Thumb", "Index", "Middle", "Ring", "Little"))]


def read(clip, frame=0):
    """Local turns of a finished clip, and where his bones are."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=f"{ROOT}/Art/Animations/sheru_{clip}.fbx", anim_offset=0)
    new = [o for o in bpy.data.objects if o not in before]
    a = next(o for o in new if o.type == "ARMATURE")
    S.frame_set(frame)
    w = {b.name: (a.matrix_world @ b.matrix).normalized() for b in a.pose.bones}
    turns = {}
    for n in BONES:
        m = (w[PARENT[n]].inverted() @ w[n]) if PARENT[n] else w[n]
        turns[n] = (LOCAL[n].inverted() @ m).to_quaternion()
    for o in new:
        bpy.data.objects.remove(o)
    return turns, w


IDLE, IDLE_AT = read("idle")
FIST = {}


def fist():
    """Fingers closed around the rubber, thumb below it. Local X curls them."""
    for s in ("Left", "Right"):
        for part, curl, thumb in (("Proximal", 36, 25), ("Intermediate", 82, 25), ("Distal", 55, 25)):
            for f in ("Index", "Middle", "Ring", "Little", "Thumb"):
                FIST[s + f + part] = Quaternion((1, 0, 0), math.radians(thumb if f == "Thumb" else curl))


fist()


def frame(forward=0, right=0, left=0):
    """A turn of the whole body: bent forward, turned to his right, leaning to his left."""
    r = math.radians
    return (Matrix.Rotation(r(-right), 3, "Z") @ Matrix.Rotation(r(forward), 3, "X") @ Matrix.Rotation(r(left), 3, "Y")).to_quaternion()


class Body:
    """His bones in the world, without waiting for Blender after every turn."""

    def __init__(self):
        self.q, self.p = {}, {}

    def chain(self, n, turn):
        """Puts a bone on its parent, with this world turn."""
        up = PARENT[n]
        self.p[n] = self.p[up] + self.q[up] @ LOCAL[n].translation
        self.q[n] = turn

    def follow(self, n, local):
        up = PARENT[n]
        self.chain(n, self.q[up] @ LOCAL[n].to_quaternion() @ local)

    def reach(self, a, b, c, target, pole):
        """Bends arm or leg so that c is at the target. Returns by how much it falls short."""
        for n in (b, c):
            self.follow(n, Quaternion())
        A, B, D = self.p[a], self.p[b], self.p[c]
        upper, lower = (B - A).length, (D - B).length
        way = target - A
        far = min(max(way.length, abs(upper - lower) + .001), (upper + lower) * .998)
        u = way.normalized()
        out = (pole - u * pole.dot(u)).normalized()
        cos = max(-1, min(1, (upper ** 2 + far ** 2 - lower ** 2) / (2 * upper * far)))
        joint = A + u * upper * cos + out * upper * math.sqrt(1 - cos * cos)
        self.q[a] = (B - A).rotation_difference(joint - A) @ self.q[a]
        self.follow(b, Quaternion())
        self.follow(c, Quaternion())
        self.q[b] = (self.p[c] - self.p[b]).rotation_difference(A + u * far - self.p[b]) @ self.q[b]
        self.follow(c, Quaternion())
        return way.length - far


def basis(f, s):
    f = f.normalized()
    s = (s - f * s.dot(f)).normalized()
    return Matrix((f, s, f.cross(s))).transposed()


def hand(side, fingers, index):
    """World turn of a hand whose fingers point one way and whose index finger is on the other side."""
    rest = basis(HEAD[side + "MiddleProximal"] - HEAD[side + "Hand"], HEAD[side + "IndexProximal"] - HEAD[side + "LittleProximal"])
    return (basis(Vector(fingers), Vector(index)) @ rest.inverted()).to_quaternion() @ REST[side + "Hand"]


# Everything a pose is made of. Left and right are written L and R, sizes are metres and degrees.
#   hx hy hz: hips    hp ht hl: hips bent forward, turned right, leaning left     b1 b2 b3: spine, chest, upper chest bent forward
#   bt bl: upper chest turned and leaning (the spine shares it)      np nt nl: neck and head    mb ms: mane back and sideways
#   Lx Ly Lz: wrist   Lh: 0 loose hand, 1 placed      Lk: 0 flat on something, 1 around the grip     Lf: fingers closed    La: elbow out
#   lx ly lz: ankle   lp lt: foot toes down, turned outwards      lo: knee out
def poses(d):
    body = Body()
    Q, V = body, Vector
    q = frame(d["hp"], d["ht"], d["hl"]) @ REST["Hips"]
    Q.p["Hips"], Q.q["Hips"] = V((d["hx"], d["hy"], d["hz"])), q
    for n, k, share in (("Spine", "b1", .35), ("Chest", "b2", .7), ("UpperChest", "b3", 1)):
        Q.chain(n, frame(d[k], d["ht"] + (d["bt"] - d["ht"]) * share, d["hl"] + (d["bl"] - d["hl"]) * share) @ REST[n])
    Q.chain("Neck", frame(d["b3"] * .45 + d["np"] * .55, (d["bt"] + d["nt"]) / 2, (d["bl"] + d["nl"]) / 2) @ REST["Neck"])
    Q.chain("Head", frame(d["np"], d["nt"], d["nl"]) @ REST["Head"])
    for n, share in (("ManeBack1", 1), ("ManeBack2", .6)):
        # Local X swings it towards the front, so the wind needs minus
        Q.follow(n, Quaternion((1, 0, 0), math.radians(-d["mb"] * share)) @ Quaternion((0, 0, 1), math.radians(d["ms"] * share)))
    Q.follow("Pendant", Quaternion((1, 0, 0), math.radians(max(0, d["b3"] * .9))))
    short = []
    for s, x, k in (("Left", 1, "L"), ("Right", -1, "R")):
        chest = frame(d["b3"], d["bt"], d["bl"])
        Q.chain(s + "Shoulder", chest @ frame(d[k + "s"] * .4) @ REST[s + "Shoulder"])
        Q.chain(s + "UpperArm", chest @ REST[s + "UpperArm"])
        out = d[k + "a"]
        short.append(Q.reach(s + "UpperArm", s + "LowerArm", s + "Hand", V((d[k + "x"], d[k + "y"], d[k + "z"])),
                             chest @ V((x * (.55 + out), .55, -.55 - out * .2))))
        loose = Q.q[s + "Hand"]
        flat = hand(s, (-x * .15, -.93, -.3), (-x * .85, -.2, .1))
        grip = hand(s, (-x * .25, -.87, -.42), (-x * .92, -.28, .14))
        thigh = hand(s, (x * .05, -.85, -.5), (-x * .9, .1, -.1))
        kind = d[k + "k"]
        placed = flat.slerp(grip, kind) if kind >= 0 else flat.slerp(thigh, -kind)
        Q.q[s + "Hand"] = loose.slerp(placed, d[k + "h"])
        if k == "R" and d.get("gas"):                           # the wrist turns around the rubber
            Q.q[s + "Hand"] = Quaternion((1, 0, 0), math.radians(-d["gas"])) @ Q.q[s + "Hand"]
        for n in FINGERS:
            if n.startswith(s):
                Q.follow(n, IDLE[n].slerp(FIST[n], d[k + "f"]))
        f = k.lower()
        hips = frame(0, d["ht"], 0)
        Q.chain(s + "UpperLeg", hips @ REST[s + "UpperLeg"])
        short.append(Q.reach(s + "UpperLeg", s + "LowerLeg", s + "Foot", V((d[f + "x"], d[f + "y"], d[f + "z"])), hips @ V((x * d[f + "o"], -.9, d[f + "u"]))))
        Q.chain(s + "Foot", frame(d[f + "p"], -x * d[f + "t"]) @ REST[s + "Foot"])
        Q.chain(s + "Toes", frame(min(0, d[f + "p"]) if d[f + "z"] > .2 else d[f + "p"] * .15, -x * d[f + "t"]) @ REST[s + "Toes"])
    d["short"] = max(short)
    return body


def local(body):
    out = {}
    for n in BONES:
        up = PARENT[n]
        out[n] = (LOCAL[n].to_quaternion().inverted() @ ((body.q[up].inverted() @ body.q[n]) if up else body.q[n]))
    return out, body.p["Hips"]


def leaned(p, degrees=STAND):
    """A place on the bike when it rests on its stand."""
    return tuple(Matrix.Rotation(math.radians(degrees), 3, "Y") @ Vector(p))


def at(prefix, p):
    return {prefix + a: v for a, v in zip("xyz", p)}


def mirror(p):
    return (-p[0], p[1], p[2])


BACK = dict(hp=18, b1=28, b2=37, b3=43)
RIDE = {**at("h", SEAT), **BACK, "ht": 0, "hl": 0, "bt": 0, "bl": 0, "np": 7, "nt": 0, "nl": 0, "mb": 14, "ms": 0,
        **at("L", GRIP), **at("R", mirror(GRIP)), "Lh": 1, "Rh": 1, "Lk": 1, "Rk": 1, "Lf": 1, "Rf": 1, "La": .55, "Ra": .55, "Ls": 0, "Rs": 0,
        **at("l", PEG), **at("r", mirror(PEG)), "lp": 10, "rp": 10, "lt": 8, "rt": 8, "lo": .16, "ro": .16, "lu": .5, "ru": .5, "gas": 0}


def shift(d, **more):
    """A copy with some numbers added to."""
    out = dict(d)
    for k, v in more.items():
        out[k] = out[k] + v
    return out


TUCK = {**RIDE, **at("h", (0, .285, .930)), "hp": 34, "b1": 50, "b2": 60, "b3": 64, "np": 14, "mb": 46, "La": .12, "Ra": .12, "lo": .02, "ro": .02, "lp": 16, "rp": 16}
BRAKE = {**RIDE, **at("h", (0, .262, .940)), "hp": 18, "b1": 30, "b2": 41, "b3": 48, "np": 9, "mb": -10, "La": .75, "Ra": .75, "Ls": 14, "Rs": 14, "lo": .03, "ro": .03, "lp": 4, "rp": 4}
WHEELIE = {**RIDE, **at("h", (0, .300, .938)), "hp": 26, "b1": 38, "b2": 46, "b3": 49, "np": -4, "nt": -10, "nl": 6, "bl": 3, "mb": 26, "La": .3, "Ra": .3, "Ls": 16, "Rs": 16, "lp": 16, "rp": 16}
LEFT = {**RIDE, **at("h", (.105, .262, .905)), "hl": 14, "ht": -8, "hp": 31, "b1": 46, "b2": 55, "b3": 59, "bl": 19, "bt": -4, "np": 12, "nt": -22, "nl": 17, "mb": 20, "ms": -8,
        "La": .85, "Ra": .1, "Rs": 16, "lo": .95, "lu": .12, "lt": 26, "lp": 16, "ro": -.05, "rp": 14}


def other(d):
    """The same pose on the other side."""
    out = dict(d)
    for k, v in d.items():
        if k[0] in "LlRr" and len(k) == 2:
            swap = {"L": "R", "R": "L", "l": "r", "r": "l"}[k[0]] + k[1]
            out[swap] = -v if k[1] == "x" else v
        elif k in ("hx", "ht", "hl", "bt", "bl", "nt", "nl", "ms"):
            out[k] = -v
    return out


SIT = {**RIDE, **at("h", (.012, .232, .926)), "hp": 14, "b1": 27, "b2": 36, "b3": 43, "np": 5, "hl": 1.5, "bl": -1, "mb": 0,
       **at("L", (.235, .035, .985)), "Lk": -1, "Lf": .25, "La": .75, "Ra": .35, **at("l", GROUND), "lp": 0, "lt": 14, "lo": .35, "lu": .35, "Rs": 10}


def breathe(f, length, d, amount=1.0, buzz=0.0):
    """One breath in two seconds, and a little trembling from engine and road that fits the loop."""
    a = 2 * math.pi * f / length
    turns = max(1, round(length / 60))
    v = math.sin(a * turns)
    late = math.sin(a * turns - .7)
    shake = math.sin(a * turns * 7) + .6 * math.sin(a * turns * 11 + 1)
    return shift(d, b2=.7 * v * amount, b3=1.3 * v * amount, np=-.5 * late * amount, hz=.002 * v * amount + buzz * .0011 * shake, La=.03 * late, Ra=.03 * v,
                 mb=(2.2 * late + buzz * 2.5 * math.sin(a * turns * 5 + .4)) * amount, ms=buzz * 2 * math.sin(a * turns * 3))


def keys(table, first=None):
    """Smooth curves through poses: {frame: numbers that differ from the pose before}."""
    frames = sorted(table)
    full, now = [], dict(first or {})
    for f in frames:
        now = {**now, **table[f]}
        full.append(dict(now))
    curves = {k: PchipInterpolator(frames, [p[k] for p in full]) for k in full[0]}
    return lambda f: {k: float(c(min(max(f, frames[0]), frames[-1]))) for k, c in curves.items()}


def standing():
    """The numbers that come closest to frame 0 of sheru_idle, beside the bike."""
    w, off = IDLE_AT, Vector((*BESIDE, 0))
    p = lambda n: tuple(w[n].translation + off)
    return {**RIDE, **at("h", p("Hips")), "hp": 0, "b1": 1, "b2": 2, "b3": 3, "np": 1, "mb": 0, **at("L", p("LeftHand")), **at("R", p("RightHand")),
            "Lh": 0, "Rh": 0, "Lk": 0, "Rk": 0, "Lf": 0, "Rf": 0, "La": .2, "Ra": .2, **at("l", p("LeftFoot")), **at("r", p("RightFoot")),
            "lp": 0, "rp": 0, "lt": 4, "rt": 8, "lo": .1, "ro": .1, "lu": 0, "ru": 0}


ON = {   # getting on: the frames of the moments are also in clips.csv
    0: {},
    6: {**at("h", (.57, .11, .925)), "hp": 8, "b1": 13, "b2": 18, "b3": 22, "bt": 8, "np": 20, "nt": 12, **at("L", (.55, -.30, 1.06)), **at("R", (.22, -.20, 1.10)), "Lh": .5, "Rh": .4,
        **at("l", (.72, .16, .165)), "lp": 14, "La": 1.0, "Lf": .1, "Rf": .05},
    11: {**at("h", (.52, .17, .915)), "hp": 22, "b1": 33, "b2": 41, "b3": 46, "bt": 16, "np": 24, **at("L", leaned(GRIP)), "Lh": 1, "Lk": 1, "Lf": .9, "La": 1.3,
         **at("R", TANK), "Rh": 1, "Rk": 0, "Rf": .1, "Ra": .8, **at("l", (.56, .17, .105)), "lp": 0},
    16: {**at("h", (.45, .185, .925)), "hp": 28, "b1": 38, "b2": 44, "b3": 47, "hl": 5, "bl": 6, "np": 18, "nt": 6, "Lf": 1, **at("r", (.52, .42, .34)), "rp": 40, "ru": -.3},
    21: {**at("h", (.38, .20, .965)), "hp": 38, "b1": 42, "b2": 43, "b3": 43, "hl": 14, "bl": 11, "ht": 14, "bt": 6, **at("r", (.60, .70, .93)), "rp": 56, "ro": 1.2, "ru": .1, "rt": 24},
    23: {**at("r", (.46, .77, 1.22)), "ro": 1.5, "ru": .5},
    26: {**at("h", (.29, .21, 1.00)), "hp": 40, "b1": 42, "b2": 42, "b3": 41, "hl": 20, "bl": 12, "ht": 10, **at("r", (-.02, .74, 1.27)), "rp": 46, "ro": 1.4, "ru": .5, "rt": 28},
    31: {**at("h", (.20, .23, 1.00)), "hp": 30, "b1": 38, "b2": 43, "b3": 46, "hl": 12, "bl": 8, "ht": 0, "bt": 0, **at("r", (-.40, .58, .90)), "rp": 26, "ro": 1.1, "ru": .6, "rt": 16},
    36: {**at("h", leaned((0, .235, .945))), "hp": 18, "b1": 31, "b2": 39, "b3": 44, "hl": 7, "bl": 4, "np": 12, "nt": 0, **at("r", leaned(mirror(PEG))), "rp": 10, "ro": .2, "rt": 8,
         "La": .6},
    39: {**at("l", (.49, .15, .135)), "lp": 8},          # a small step inwards, he sits lower now
    42: {**at("h", (.07, .232, .928)), "hp": 15, "b1": 28, "b2": 37, "b3": 44, "hl": 3, "bl": 1, "np": 7, **at("r", leaned(mirror(PEG), 4)), **at("R", leaned(mirror(GRIP), 4)), "Rk": 1, "Rf": .9,
         **at("L", leaned(GRIP, 4)), "ru": .5, **at("l", GROUND), "lp": 0},
    47: {**at("h", (.015, .232, .926)), "hp": 14, "b1": 27, "b2": 36, "b3": 43, "np": 4, **at("r", mirror(PEG)), **at("R", mirror(GRIP)), "Rf": 1, **at("L", (.265, -.21, .99)), "Lf": .7, "Lk": .5},
    54: SIT,
}
# Getting off is not only the same backwards: he looks where he steps and lets go late
OFF_AT = {54: 0, 47: 5, 42: 11, 36: 15, 39: 13, 31: 21, 26: 26, 23: 29, 21: 31, 16: 36, 11: 40, 6: 44, 0: 48}


def off():
    full, now = {}, standing()
    for f in sorted(ON):
        now = {**now, **ON[f]}
        full[OFF_AT[f]] = dict(now)
    for f, turn in ((15, -18), (21, -26), (26, -20), (31, -10)):
        full[f]["nt"] = turn
    full[5].update(at("L", GRIP), Lk=1, Lf=1)
    full[11].update(at("L", leaned(GRIP, 6)), **at("R", leaned(mirror(GRIP), 6)), hx=.09)
    full[15].update(at("L", leaned(GRIP)), Lk=1, Lf=1)
    return full


def eased(a, b, t):
    t = min(max(t, 0), 1)
    t = t * t * (3 - 2 * t)
    return {k: a[k] + (b[k] - a[k]) * t for k in a}


def make(clip):
    """Returns the number of the last frame, whether it loops, and a function that gives the pose of a frame."""
    if clip in LOOPS:
        d, amount, buzz = LOOPS[clip]
        return 60, True, lambda f: breathe(f, 60, d, amount, buzz)
    if clip == "idle":
        def pose(f):
            a = 2 * math.pi * f / 120
            look = max(0, math.sin(a * .5 - .55)) ** 2 * (math.sin(math.pi * f / 120) ** 2)
            twist = math.exp(-((f - 78) / 6) ** 2) + .7 * math.exp(-((f - 92) / 5) ** 2)
            d = breathe(f, 120, SIT, 1.2)
            return shift(d, nt=34 * look, np=2 * look, bt=5 * look, hx=.004 * math.sin(a), bl=.8 * math.sin(a), gas=16 * twist, b3=.6 * twist)
        return 120, True, pose
    if clip == "start":
        go = keys({0: {}, 6: {**at("L", GRIP), "Lk": 1, "Lf": 1, "La": .55, "hp": 15, "b1": 28, "b2": 37, "b3": 44, "np": 5, "hy": SEAT[1]},
                   10: {**at("l", (.41, .20, .115)), "lp": 14, "gas": 14, "hp": 17, "b1": 28, "b2": 37, "b3": 44, "Ra": .5},
                   14: {**at("l", (.40, .38, .20)), "lp": 34, "lu": .1},
                   20: {**at("l", (.33, .43, .47)), "lp": 22, "lo": .3, "gas": 6},
                   27: RIDE}, SIT)
        return 27, False, go
    if clip == "get_on":
        return 54, False, keys(ON, standing())
    if clip == "get_off":
        return 48, False, keys(off())
    raise SystemExit("no such clip: " + clip)


LOOPS = {"ride": (RIDE, 1, .6), "tuck": (TUCK, .7, 1), "lean_left": (LEFT, .7, .7), "lean_right": (other(LEFT), .7, .7), "brake": (BRAKE, .6, .5), "wheelie": (WHEELIE, .8, .7)}
CLIPS = ["get_on", "get_off", "idle", "start", *LOOPS]
EVENTS = {"get_on": "hands 11 seat 36 up 38", "get_off": "stand 5 free 40", "start": "go 10"}


def fitted(d, places, degrees):
    """What RiderFit.cs does for another bike: hips, hands and feet move with its seat, grips and pegs, as far as they are near them."""
    d = dict(d)

    def move(k, mine, its, near, far):
        here = Vector((d[k + "x"], d[k + "y"], d[k + "z"]))
        share = min(max((far - (here - Vector(leaned(mine, degrees))).length) / (far - near), 0), 1)
        d.update(at(k, here + (Vector(leaned(its, degrees)) - Vector(leaned(mine, degrees))) * share))
    move("h", SEAT, places["seat"], .16, .45)
    for k, mine, its in (("L", GRIP, places["grip"]), ("l", PEG, places["peg"])):
        move(k, mine, its, .05, .2)
        move(k.upper() == k and "R" or "r", mirror(mine), mirror(its), .05, .2)
    return d


def bones_of(clip, f, pose, places=None):
    """Local turns for one frame. At the ends beside the bike it is exactly the idle clip."""
    d = pose(f)
    if places:
        d = fitted(d, places, lean_of(clip, f))
    turns, hips = local(poses(d))
    near = {"get_on": f / 8, "get_off": (48 - f) / 8}.get(clip, 1)
    if near < 1:
        t = max(near, 0) ** 2 * (3 - 2 * max(near, 0))
        turns = {n: IDLE[n].slerp(turns[n], t) if IDLE[n].dot(turns[n]) >= 0 else (-IDLE[n]).slerp(turns[n], t) for n in turns}
        hips = (IDLE_AT["Hips"].translation + Vector((*BESIDE, 0))).lerp(hips, t)
    return turns, hips, d


def show(turns, hips):
    for n, q in turns.items():
        PB[n].rotation_quaternion = q
        PB[n].location = (0, 0, 0)
    PB["Hips"].location = REST["Hips"].inverted() @ (hips - HEAD["Hips"])


def lean_of(clip, f):
    """How far the game leans the bike on its stand."""
    rise = lambda n: (lambda t: t * t * (3 - 2 * t))(min(max((f - n) / 10, 0), 1))
    return STAND * (1 - rise(38)) if clip == "get_on" else STAND * rise(5) if clip == "get_off" else 0


def save(names):
    import export_clip
    table = ROOT + "/Art/Animations/clips.csv"
    lines = open(table, encoding="utf-8").read().splitlines()
    for clip in names:
        last, loop, pose = make(clip)
        rig.animation_data_clear()
        old, worst = {}, 0
        for f in range(last + 1):
            turns, hips, d = bones_of(clip, 0 if loop and f == last else f, pose)
            worst = max(worst, d["short"])
            for n, q in turns.items():
                if n in old and q.dot(old[n]) < 0:
                    turns[n] = -q
            old = turns
            show(turns, hips)
            for n in turns:
                PB[n].keyframe_insert("rotation_quaternion", frame=f)
            PB["Hips"].keyframe_insert("location", frame=f)
        print(f"{clip}: farthest a hand or foot misses its place: {worst * 100:.1f} cm")
        export_clip.save(rig, f"{ROOT}/Art/Animations/sheru_superbike_{clip}.fbx", 0, last, loop)
        name = "superbike_" + clip
        line = f"{name},{last},{round(last / 30, 4)},{'yes' if loop else 'no'},0,{EVENTS.get(clip, '')},made by Tools/superbike_clips.py"
        lines = [x for x in lines if not x.startswith(name + ",")] + [line]
    open(table, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")


def places_of(file):
    """Hips, wrists and ankles for a bike, from its json. The same steps are in SceneBuilder.Seating."""
    if not os.path.exists(file):
        return None
    p = json.load(open(file))
    step = {"seat": (0, 0, 0), "grip": (.015, .062, -.062), "peg": (0, .1, -.06)}
    game = {k: [a + b for a, b in zip(p[k], step[k])] for k in step}
    return {k: (v[0], -v[2], v[1]) for k, v in game.items()}


def look(out, bike, wanted):
    """Pictures from the left, from behind right and from the front. A json beside the bike says where its seat, grips and pegs are."""
    from PIL import Image, ImageDraw
    places = places_of(bike.replace("_lod0.glb", ".json"))
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=bike)
    root = bpy.data.objects.new("bike", None)
    S.collection.objects.link(root)
    for o in [o for o in bpy.data.objects if o not in before and o != root and o.parent is None]:
        o.parent = root
    for o in bpy.data.objects:
        if "LOD1" in o.name or "LOD2" in o.name:
            o.hide_render = True
    S.render.engine = "CYCLES"
    S.cycles.samples, S.cycles.use_denoising, S.cycles.max_bounces = 6, True, 2
    S.render.use_persistent_data = True
    S.view_settings.view_transform = "Standard"
    S.world = bpy.data.worlds.new("w")
    S.world.use_nodes = True
    b = S.world.node_tree.nodes.get("Background") or S.world.node_tree.nodes.new("ShaderNodeBackground")
    b.inputs[0].default_value, b.inputs[1].default_value = (.8, .87, 1, 1), 1
    sun = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN"))
    sun.data.energy, sun.rotation_euler = 2.5, (.8, .5, .6)
    S.collection.objects.link(sun)
    bpy.ops.mesh.primitive_plane_add(size=12)
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    S.collection.objects.link(cam)
    S.camera, cam.data.type, cam.data.ortho_scale = cam, "ORTHO", 2.35
    S.render.image_settings.file_format = "JPEG"
    n = 400
    S.render.resolution_x = S.render.resolution_y = n
    sheet = Image.new("RGB", (n * len(wanted), n * 3))
    for i, w in enumerate(wanted):
        clip, f = w.split(":")
        turns, hips, d = bones_of(clip, int(f), make(clip)[2], places)
        show(turns, hips)
        side = float(lean_of(clip, int(f)))
        root.rotation_euler = (0, math.radians(side), 0)
        for j, place in enumerate(((5, 0, 1.2), (-2.2, 4.2, 2.2), (0, -5, 1.4))):
            cam.location = place
            cam.rotation_euler = (Vector((.1, 0, .95)) - Vector(place)).to_track_quat("-Z", "Y").to_euler()
            S.render.filepath = os.path.splitext(os.path.abspath(out))[0] + "_part.jpg"
            bpy.ops.render.render(write_still=True)
            sheet.paste(Image.open(S.render.filepath).convert("RGB"), (i * n, j * n))
        ImageDraw.Draw(sheet).text((i * n + 6, 6), f"{w} short {d['short'] * 100:.1f} cm", fill=(200, 0, 0))
        os.remove(S.render.filepath)
    sheet.save(out, quality=88)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "--look":
        look(a[1], a[2], a[3:] or [c + ":0" for c in LOOPS])
    else:
        save(a or CLIPS)
