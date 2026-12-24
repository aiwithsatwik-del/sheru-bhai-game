"""Checks that Sheru can walk from outside into every room, with the boxes and ramps the game uses.

Usage: python Tools/check_inside_walk.py mansion_inside.json [mansion_wing.json [mansion.json]]
       python Tools/check_inside_walk.py --town garage.json
With mansion.json (the outside) he starts on the drive, and must also reach the bedroom terrace and the courtyard.
He is 0.6 m wide, 1.9 m high and steps up at most 0.3 m, on a 0.2 m grid. Doors count as open.
"""
import collections
import json
import math
import sys

import numpy as np

CELL, WIDE, TALL, STEP = .2, .3, 1.9, .3
data = {"boxes": [], "ramps": [], "rooms": []}
town = "--town" in sys.argv                                # a town building: he starts in front of it, on the ground
files = [a for a in sys.argv[1:] if a != "--town"]
for f in files:
    more = json.load(open(f))
    for k in data:
        data[k] += more.get(k, [])
xs, zs = np.arange(-26, 28, CELL), np.arange(-17 if len(files) < 2 else -37, 5 if len(files) < 3 else 14, CELL)       # Unity x and z
if town:
    xs, zs = np.arange(-16, 16, CELL), np.arange(-22, 7, CELL)
X, Z = np.meshgrid(xs, zs, indexing="ij")
tops, solid = [(np.ones_like(X, bool), np.zeros_like(X))], []
for b in data["boxes"]:
    (x, y, z), (w, h, d), a = b["centre"], b["size"], math.radians(b["yaw"])
    u = (X - x) * math.cos(a) - (Z - z) * math.sin(a)
    v = (X - x) * math.sin(a) + (Z - z) * math.cos(a)
    tops.append(((abs(u) <= w / 2) & (abs(v) <= d / 2), np.full_like(X, y + h / 2)))
    solid.append(((abs(u) < w / 2 + WIDE) & (abs(v) < d / 2 + WIDE), y - h / 2, y + h / 2))
for r in data["ramps"]:
    (x0, y0, z0), (x1, y1, z1) = r["from"], r["to"]
    long = math.hypot(x1 - x0, z1 - z0)
    t = ((X - x0) * (x1 - x0) + (Z - z0) * (z1 - z0)) / long ** 2
    side = abs((X - x0) * (z1 - z0) - (Z - z0) * (x1 - x0)) / long
    tops.append(((t >= -.02) & (t <= 1.02) & (side <= r["width"] / 2), y0 + (y1 - y0) * t))
for i in range(3 if len(files) < 3 and not town else 0):   # the front steps, when the outside is not there
    o = .38 * (2 - i)
    tops.append(((abs(X) < 6.75 + o) & (Z < 6.45 + o) & (Z > 1.5), np.full_like(X, .15 * (i + 1))))


def stand(i, j):
    out = []
    for h in sorted({round(float(y[i, j]), 3) for m, y in tops if m[i, j]}):
        if not any(m[i, j] and lo < h + TALL and hi > h + STEP for m, lo, hi in solid):
            out.append(h)
    return out


start = (int(np.argmin(abs(xs))), int(np.argmin(abs(zs - (4 if len(files) < 3 else 12)))), .45 if len(files) < 3 and not town else 0.)
seen, todo, cache = {start}, collections.deque([start]), {}
while todo:
    i, j, h = todo.popleft()
    for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
        if not (0 <= a < len(xs) and 0 <= b < len(zs)):
            continue
        for k in cache.setdefault((a, b), None) or cache.__setitem__((a, b), stand(a, b)) or cache[a, b]:
            if abs(k - h) <= STEP + 1e-6 and (a, b, k) not in seen:
                seen.add((a, b, k))
                todo.append((a, b, k))
bad = False
for r in data["rooms"]:
    lo, hi = r["min"], r["max"]
    n = sum(lo[0] < xs[i] < hi[0] and lo[2] < zs[j] < hi[2] and lo[1] - .1 < h < hi[1] for i, j, h in seen)
    area = r["area"]
    print(f"{r['name']:12} {n * CELL ** 2:6.0f} m2 to walk on of {area:4.0f}")
    bad |= n * CELL ** 2 < area * (.2 if r["name"] == "pool" else .3)      # most of the pool room is water
if len(files) > 2:
    for name, x0, x1, z0, z1, h0 in (("terrace", 8.9, 26.3, .1, 4.5, 5.3), ("courtyard", -6.5, 6.5, -21.9, -16.1, .45)):
        n = sum(x0 < xs[i] < x1 and z0 < zs[j] < z1 and abs(h - h0) < .1 for i, j, h in seen)
        print(f"{name:12} {n * CELL ** 2:6.0f} m2")
        bad |= n * CELL ** 2 < 25
print("FAIL" if bad else "PASS")
