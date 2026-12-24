"""Which seats of a building can Sheru reach? The same tests as G96 and G98.

python3 Tools/check_seats.py Art/Kits/cafe/cafe.json [part of a name]

front  he stands at S + 0.75 m forward and sits down
side   he stands 0.5 to 0.7 m beside S (chairs and stools at tables), in booths up to 1.6 m
gap    benches: the nearest free front beside the table
none   the seat shows no button
It does not test the way to the seat, only the place where he stands.
"""
import json
import math
import sys

RADIUS, LOW, HIGH, FORWARD = .24, .35, 1.5, .75
SIDE = ("cafe_booth_", "cafe_chair_", "cafe_stool_", "cafe_terrace_", "cafe_umbrella_",
        "garage_stool_", "kitchen_stool_", "house_dining_", "house_desk")
BENCH = ("cafe_bench_",)

data = json.load(open(sys.argv[1]))
wanted = sys.argv[2] if len(sys.argv) > 2 else ""


def span(box):
    return box["centre"][1] - box["size"][1] / 2, box["centre"][1] + box["size"][1] / 2


def ground(x, y, z):
    """The highest top under the point, 0.2 to 0.9 m below the seat."""
    tops = [span(b)[1] for b in data["boxes"] if distance(b, x, z) == 0]
    return max((t for t in tops if .2 <= y - t <= .9), default=y - .47)


def distance(box, x, z):
    a = math.radians(box.get("yaw", 0))
    dx, dz = x - box["centre"][0], z - box["centre"][2]
    u, v = dx * math.cos(a) - dz * math.sin(a), dx * math.sin(a) + dz * math.cos(a)
    return math.hypot(max(0, abs(u) - box["size"][0] / 2), max(0, abs(v) - box["size"][2] / 2))


def room(place, side, forward, floor):
    a, (x, _, z) = math.radians(place["yaw"]), place["at"]
    x += side * math.cos(a) + forward * math.sin(a)
    z += forward * math.cos(a) - side * math.sin(a)
    return min((distance(b, x, z) for b in data["boxes"]
                if span(b)[1] > floor + LOW and span(b)[0] < floor + HIGH), default=9)


def nearest(place, first, last, forward, floor):
    for step in range(first, last + 1):
        for side in (-step / 10, step / 10):
            if room(place, side, forward, floor) >= RADIUS:
                return side
    return None


count = {}
for place in data["places"]:
    name = place["name"]
    if place["kind"] != "sit" or wanted not in name:
        continue
    a, (x, y, z) = math.radians(place["yaw"]), place["at"]
    floor = ground(x + .48 * math.sin(a), y, z + .48 * math.cos(a))
    front, result, side = room(place, 0, FORWARD, floor), "none", None
    if front >= RADIUS:
        result = "front"
    elif name.startswith(BENCH):
        side = nearest(place, 1, 12, FORWARD, floor)
        result = "none" if side is None else "gap"
    elif name.startswith(SIDE):
        side = nearest(place, 5, 16 if "booth" in name else 7, 0, floor)
        result = "none" if side is None else "side"
    count[result] = count.get(result, 0) + 1
    print(f"{result:5}  {name:24} front {front:.2f} m" + ("" if side is None else f", stands {side:+.1f} m to the side"))
print(count)
