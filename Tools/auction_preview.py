"""Rough video of the auction films, made in Blender, to try camera moves and acting without Unity.

Usage: python Tools/auction_preview.py FILM OUT.mp4 [STEP] [--still SECONDS ...]
It reads Game/Assets/Resources/Auction/films.json, the same file the game plays. Light, gold dust, faces and sound are only in the game.
"""
import json
import math
import subprocess
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "Tools"), str(ROOT / "Art/Animations/auction")]
import auction_clips as A  # noqa: E402

DATA = json.loads((ROOT / "Game/Assets/Resources/Auction/films.json").read_text())
KIT = json.loads((ROOT / "Art/Kits/auction/auction.json").read_text())
SPOT = {p["name"]: p for p in KIT["places"]}
U = lambda v: Vector((-v[0], -v[2], v[1]))                 # Unity to Blender, both counted from the door
WIDE, HIGH = 640, 360
ROLE = {"$lover": "kaal_bhai", "$bidder": "tiger_bhai", "$loser": "tiger_bhai"}
TALL = {"clock", "throne"}


def model(path, keep=lambda n: True):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.type == "MESH" and not keep(o.name):
            o.hide_render = True
    return new


def paint():
    """Shows the game's pictures in the quick view."""
    for m in bpy.data.materials:
        if not m.node_tree:
            continue
        name = m.name.split(".")[0]
        file = next((f for f in (ROOT / f"Art/Textures/tex_{k}_basecolor.png" for k in (name, "black_metal" if name == "black" else name)) if f.exists()), None)
        if file and name not in ("cloth", "paint", "plaster"):
            n = m.node_tree.nodes.new("ShaderNodeTexImage")
            n.image = bpy.data.images.load(str(file), check_existing=True)
            m.node_tree.nodes.active = n


class Person:
    def __init__(self, who, like, picture=None):
        with bpy.data.libraries.load(str(ROOT / f"Art/Rig/{like}_rigged.blend")) as (there, here):
            here.objects = there.objects
        new = [o for o in here.objects if o.type in ("MESH", "ARMATURE")]
        for o in new:
            bpy.context.scene.collection.objects.link(o)
            o.hide_render = o.type == "MESH" and "LOD1" not in o.name
        if all(o.hide_render for o in new if o.type == "MESH"):          # some files number their distances: NAME, NAME.001, NAME.002
            skins = sorted((o for o in new if o.type == "MESH"), key=lambda o: -len(o.data.polygons))
            skins[min(1, len(skins) - 1)].hide_render = False
        self.who, self.rig = who, next(o for o in new if o.type == "ARMATURE")
        for p in self.rig.pose.bones:
            p.rotation_mode = "QUATERNION"
            for con in list(p.constraints):
                p.constraints.remove(con)
        self.rig.animation_data_clear()
        if picture:
            for o in new:
                for s in o.material_slots if o.type == "MESH" else ():
                    if not any(n.type == "TEX_IMAGE" for n in s.material.node_tree.nodes):
                        n = s.material.node_tree.nodes.new("ShaderNodeTexImage")
                        n.image = bpy.data.images.load(str(picture), check_existing=True)
                        s.material.node_tree.nodes.active = n
                    for n in s.material.node_tree.nodes:
                        if n.type == "TEX_IMAGE" and any(l.to_socket.name == "Base Color" for x in n.outputs for l in x.links):
                            n.image = bpy.data.images.load(str(picture), check_existing=True)
                            s.material.node_tree.nodes.active = n
        self.root = next(o for o in new if o.parent is None)
        self.at, self.yaw, self.up = Vector((0, 0, 0)), 0., 0.
        self.clip, self.began, self.old, self.oldBegan, self.fade, self.rest, self.offset = "sit", 0., None, 0., .3, "sit", 0.
        self.walk = None

    def play(self, clip, t, fade=.35, rest=None):
        self.old, self.oldBegan, self.clip, self.began, self.fade = self.clip, self.began, clip, t, fade
        if rest:
            self.rest = rest

    def pose(self, t):
        if self.clip != "walk" and not A.CLIPS[self.clip][2] and t - self.began > A.CLIPS[self.clip][1] / 30 - .05 and self.clip != self.rest and self.clip not in ("shock", "stand_up"):
            self.play(self.rest, t)
        local = self.solve(self.clip, max(0, t - self.began))
        u = max(0, min(1, (t - self.began) / self.fade))
        if self.old and u < 1:
            q, h = self.solve(self.old, t - self.oldBegan)
            local = ({k: q[k].slerp(v, u) if k in q else v for k, v in local[0].items()}, h.lerp(local[1], u))
        for k, v in local[0].items():
            self.rig.pose.bones[k].rotation_quaternion = v
        self.rig.pose.bones["Hips"].location = local[1]
        self.root.rotation_mode = "XYZ"
        self.root.location, self.root.rotation_euler = U((self.at[0], self.at[1] + self.up, self.at[2])), (0, 0, -math.radians(self.yaw))
        self.root.location = U((self.at[0], self.at[1] + self.up, self.at[2]))

    def solve(self, clip, t):
        if clip == "walk":
            frames = WALK
            f = frames[int(t * 30) % len(frames)]
            return dict(f[0]), f[1].copy()
        base, end, loop, moves, _ = A.CLIPS[clip]
        if clip not in CURVES:
            CURVES[clip] = A.curves(base, end, loop, moves)
        f = ((t + self.offset) * 30) % end if loop else min(max(t * 30, 0), end)
        A.pose(self.rig, CURVES[clip], f, end, loop)
        return {p.name: p.rotation_quaternion.copy() for p in self.rig.pose.bones }, self.rig.pose.bones["Hips"].location.copy()

    def world(self, v):
        """A place counted from him: x to his right, y up, z in front of him."""
        a = math.radians(self.yaw)
        x, y, z = v
        return Vector((self.at[0] + x * math.cos(a) + z * math.sin(a), self.at[1] + y, self.at[2] - x * math.sin(a) + z * math.cos(a)))


CURVES, WALK, RIGHT = {}, [], set()


def read_walk():
    """The game's walking clip."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(ROOT / "Art/Animations/sheru_walk.fbx"))
    new = [o for o in bpy.data.objects if o not in before]
    rig = next(o for o in new if o.type == "ARMATURE")
    first, last = map(int, rig.animation_data.action.frame_range)
    for f in range(first, last):
        bpy.context.scene.frame_set(f)
        WALK.append(({p.name: p.matrix_basis.to_quaternion() for p in rig.pose.bones if p.name in RIGHT}, rig.pose.bones["Hips"].matrix_basis.to_translation()))
    for o in new:
        bpy.data.objects.remove(o)


def ease(u, how):
    return u * u * (3 - 2 * u) if how == "both" else u * u if how == "in" else 1 - (1 - u) ** 2 if how == "out" else u


def pair(v, n, u):
    """n numbers that may be followed by n more to go to."""
    a, b = np.array(v[:n], float), np.array(v[n:2 * n] if len(v) >= 2 * n else v[:n], float)
    return a + (b - a) * u


class Stage:
    def __init__(self, car=None, thing="gramophone"):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        model(ROOT / "Art/Kits/auction/auction_inside.glb")
        for o in model(ROOT / "Art/Kits/auction/auction_lod0.glb", lambda n: "door_" in n):
            if "door_" in o.name:
                setattr(self, "left" if "left" in o.name else "right", o)
        self.props = {o.name[5:]: o for o in model(ROOT / "Art/Kits/auction_props/auction_props.glb") if o.name.startswith("prop_")}
        self.table = Vector((0, 1.05, -19.5))
        for n, o in self.props.items():
            o.hide_render = n not in ("table", "desk", "curtain_left", "curtain_right", "hammer") and not (car is None and n in (thing, "pedestal" if thing not in TALL else ""))
            if n in ("table", "pedestal", thing):
                o.location = U(self.table + Vector((0, .06 if n != "table" else 0, 0)) + Vector((0, .92 if n == thing and thing not in TALL else 0, 0)))
        host = SPOT_HOST
        self.people = {}
        for who, like, spot, picture in [("sheru", "sheru", "auction_sheru", None), ("tiger_bhai", "tiger_bhai", "auction_tiger", ROOT / "Game/Assets/Art/tiger_bhai/tiger_bhai_basecolor.png"), ("kaal_bhai", "kaal_bhai", "auction_kaal", ROOT / "Game/Assets/Art/kaal_bhai/kaal_bhai_basecolor.png"), ("black_panther", "black_panther", "auction_panther", ROOT / "Game/Assets/Art/black_panther/black_panther_basecolor.png"), ("vip", "town_uncle", "auction_vip", None)]:
            self.people[who] = Person(who, like, picture)
            self.sit(self.people[who], SPOT[spot]["at"], SPOT[spot]["yaw"])
        like = {"guest_jackal": "news_jackal", "guest_bear": "news_bear", "guest_tigress": "news_tigress", "guest_hornbill": "news_reporter"}
        for i, g in enumerate(DATA["guests"]):
            p = self.people[f"g{i}"] = Person(f"g{i}", like[g["model"]], ROOT / f"Art/Kits/{g['model']}/game/{g['model']}_{'second' if g['suit'] else 'basecolor'}.png")
            self.sit(p, SPOT[g["seat"]]["at"], SPOT[g["seat"]]["yaw"])
            p.offset = i * .77
        h = self.people["host"] = Person("host", "auctioneer")
        h.at, h.yaw, h.clip, h.rest = Vector(host[:3]), host[3], "host_idle", "host_idle"
        d = self.props["desk"]
        d.location, d.rotation_mode, d.rotation_euler = U(h.world((0, -.16, .5))), "XYZ", (0, 0, -math.radians(host[3]))
        self.car = None
        if car:
            self.car = [o for o in model(ROOT / f"Art/Kits/{car}/{car}_lod1.glb") if o.parent is None]
            for o in self.car:
                o.location = U(self.table + Vector((0, .07, 0))) + o.location
        s = self.people["sheru"]
        s.clip = s.rest = "sit_boss"
        self.curtain, self.doors = 0., 0.
        global RIGHT
        RIGHT |= {p.name for p in s.rig.pose.bones if not p.name.startswith("CTRL")}
        read_walk()
        for p in self.people.values():
            RIGHT_OF[p.who] = {b.name for b in p.rig.pose.bones}
        paint()
        sc = bpy.context.scene
        sc.render.engine = "BLENDER_WORKBENCH"
        sc.display.shading.light, sc.display.shading.color_type, sc.display.shading.show_cavity = "STUDIO", "TEXTURE", False
        sc.display.render_aa = "FXAA"
        sc.world = bpy.data.worlds.new("w")
        sc.world.color = (1, .85, .6)
        sc.display.shading.background_type = "WORLD"
        sc.view_settings.view_transform = "Standard"
        self.cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        sc.collection.objects.link(self.cam)
        sc.camera = self.cam
        self.cam.data.sensor_fit = "VERTICAL"
        sc.render.resolution_x, sc.render.resolution_y = WIDE, HIGH
        sc.render.image_settings.file_format = "JPEG"

    @staticmethod
    def sit(p, at, yaw):
        p.at, p.yaw = Vector(at), yaw

    def who(self, name):
        name = ROLE.get(name, name)
        groups = {"rivals": ["tiger_bhai", "kaal_bhai", "black_panther"], "guests": [k for k in self.people if k[0] == "g" and k[1].isdigit()] + ["vip"]}
        groups["room"] = groups["rivals"] + groups["guests"]
        return [self.people[k] for k in groups.get(name, [name]) if k in self.people]

    def act(self, a, t):
        what = a["what"]
        if what == "clip":
            for i, p in enumerate(self.who(a["who"])):
                p.play(a["a"], t + a.get("over", 0) * (i * .618 % 1), rest="sit_calm" if a["a"] in ("one_finger", "sit_down") else a["a"] if A.CLIPS[a["a"]][2] else None)
        elif what == "phone":
            p = self.people["sheru"]
            p.rest = "sit_boss" if a["to"] else "sit_calm"
            if p.clip in ("sit_boss", "sit_calm"):
                p.play(p.rest, t, .8)
        elif what == "place":
            pass
        elif what in ("curtain", "doors"):
            self.moves = [m for m in getattr(self, "moves", []) if m[0] != what] + [(what, getattr(self, what), a["to"], t, max(a.get("over", 0), .01))]
        elif what == "walk":
            self.people["sheru"].walk = ([tuple(map(float, q.split(","))) for q in a["who"].split(";")], a["to"], t)
            self.people["sheru"].play("walk", t, .3)

    def tick(self, t):
        for name, a, b, at, over in getattr(self, "moves", []):
            u = min(1, (t - at) / over)
            setattr(self, name, a + (b - a) * u * u * (3 - 2 * u))
        for n, x in (("curtain_left", 7.25), ("curtain_right", -7.25)):
            c = self.props[n]
            c.location, c.scale = Vector((-x, 15.85, 1.05)), (.16 + .84 * self.curtain, 1, 1)
        for o, s in ((self.left, -1), (self.right, 1)):
            o.rotation_mode, o.rotation_euler = "XYZ", (0, 0, math.radians(self.doors * s * DOOR))
        p = self.people["sheru"]
        if p.walk:
            path, pace, at = p.walk
            left, yaw = (t - at) * pace, p.yaw
            for i, (a, b) in enumerate(zip(path, path[1:])):
                d = math.dist(a, b)
                if left < d or i == len(path) - 2:
                    u = min(1, left / d)
                    x, z = a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u
                    p.at = Vector((x, .2 + .14 * max(0, 1 - max(0, math.hypot(x, z + 11.75) - 1.42) / .3), z))
                    want = math.degrees(math.atan2(b[0] - a[0], b[1] - a[1]))
                    p.yaw += max(-14, min(14, (want - p.yaw + 180) % 360 - 180))
                    if u >= 1 and i == len(path) - 2:
                        p.walk = None
                        if p.clip == "walk":
                            p.play("sit_down", t + .25)
                            p.rest = "sit_calm"
                    break
                left -= d
        elif p.clip in ("sit_down", "sit_calm", "sit_boss", "flick", "one_finger"):
            p.at, p.yaw = Vector(SPOT["auction_sheru"]["at"]), 180
        if p.clip == "sit_down":
            u = min(1, max(0, (t - p.began) / .5))
            p.yaw = 180

    def shot(self, s, u, t):
        u = ease(u, s.get("ease", ""))
        on = ROLE.get(s["on"], s["on"])

        def place(anchor, v):
            if anchor == "hall":
                return Vector(v)
            if anchor == "table":
                return self.table + Vector(v)
            if anchor == "seat":
                q = Person.__new__(Person)
                q.at, q.yaw = Vector(SPOT["auction_sheru"]["at"]), 180
                return q.world(v)
            return self.people[anchor].world(v)
        if "orbit" in s:
            a, r, h = (float(pair(s[k], 1, u)[0]) for k in ("orbit", "radius", "height"))
            eye = place(on, (r * math.sin(math.radians(a)), h, r * math.cos(math.radians(a))))
        else:
            eye = place(on, pair(s["eye"], 3, u))
        look = place(ROLE.get(s.get("lookOn"), s.get("lookOn")) or on, pair(s["look"], 3, u))
        e, l = U(eye), U(look)
        self.cam.location = e
        self.cam.rotation_mode = "QUATERNION"
        self.cam.rotation_quaternion = (l - e).to_track_quat("-Z", "Y")
        self.cam.data.angle = math.radians(float(pair(s["lens"], 1, u)[0]))
        self.cam.data.clip_start = .05


SPOT_HOST = (4.7, 1.21, -17.0, -14)
DOOR, RIGHT_OF = 1, {}


def main():
    args = sys.argv[1:]
    film = next(f for f in DATA["films"] if f["name"] == args[0])
    stills = [float(x) for x in args[args.index("--still") + 1:]] if "--still" in args else None
    step = int(args[2]) if len(args) > 2 and args[2].isdigit() else 2
    st = Stage("car_white_gold" if args[0] in ("present_car", "win", "aura", "cover") else None)
    st.curtain = 1. if args[0] in ("arrive", "present_car", "present_thing") else 0.
    st.moves = []
    if args[0] == "leave" or args[0].startswith("present"):
        st.people["sheru"].clip = "sit_calm"
    total = sum(s["seconds"] for s in film["shots"])
    acts = sorted(film["acts"], key=lambda a: a["at"])
    folder = Path(f"/tmp/preview_{args[0]}")
    folder.mkdir(exist_ok=True)
    for f in folder.glob("*.jpg"):
        f.unlink()
    n = 0
    for frame in range(0, int(total * 30), step):
        t = frame / 30
        while acts and acts[0]["at"] <= t:
            st.act(acts.pop(0), t)
        st.tick(t)
        draw = stills is None or any(-1e-6 < t - x < step / 30 - 1e-6 for x in stills)
        at = 0
        for s in film["shots"]:
            if t < at + s["seconds"]:
                break
            at += s["seconds"]
        if not draw:
            for p in st.people.values():                   # clips still change over while nothing is drawn
                if p.clip != "walk" and not A.CLIPS[p.clip][2] and t - p.began > A.CLIPS[p.clip][1] / 30 - .05 and p.clip not in ("shock", "stand_up"):
                    p.play(p.rest, t)
            continue
        for p in st.people.values():
            p.pose(t)
        st.shot(s, (t - at) / s["seconds"], t)
        bpy.context.scene.render.filepath = str(folder / f"{n:04d}.jpg")
        bpy.ops.render.render(write_still=True)
        n += 1
    if stills is None:
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(30 / step), "-i", str(folder / "%04d.jpg"), "-c:v", "libx264", "-pix_fmt", "yuv420p", args[1]], check=True)
    print("pictures", n)


if __name__ == "__main__":
    main()
