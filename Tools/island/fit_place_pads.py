"""Finish the 36-building pads and Mirror Lake cliffs after the road cut.

Run with --output NEW_FILE to preview just this stage on existing game data.
Only heights change. No map layout, road, site, private asset or lot changes.
"""
import argparse
import gzip
import json
import math
from pathlib import Path
import struct

HERE = Path(__file__).resolve().parent
CITY = HERE.parents[1] / "Game/Assets/Resources/City"
SHORE = {"mark_lighthouse", "lake_dam_bay", "lake_island_lodge", "port_gantry",
         "coast_boatyard", "sea_gate_market", "palm_beach_hotel"}
SPECIAL = SHORE | {"mark_lion_statue", "airport_terminal", "mark_airport_tower",
                   "airport_private_hangar"}


class IslandGrid:
    def __init__(self, raw):
        self.header = raw[:24]
        magic, self.nx, self.nz, self.x0, self.z0, self.step = struct.unpack("<iiifff", self.header)
        n = self.nx * self.nz
        if magic != 0x314C5349 or self.step != 8 or len(raw) != 24 + 3*n:
            raise ValueError("Unexpected island format")
        low, high, self.kind = raw[24:24+n], raw[24+n:24+2*n], raw[24+2*n:]
        self.h = []
        for row in range(0, n, self.nx):
            h = 0
            for i in range(row, row + self.nx):
                h = (h + low[i] + (high[i] << 8)) & 65535
                self.h.append(h)

    def encode(self):
        low, high = bytearray(len(self.h)), bytearray(len(self.h))
        for row in range(0, len(self.h), self.nx):
            previous = 0
            for i in range(row, row + self.nx):
                delta = (self.h[i] - previous) & 65535
                low[i], high[i] = delta & 255, delta >> 8
                previous = self.h[i]
        return self.header + low + high + self.kind

    def triangle(self, x, z):
        i, j = math.floor(x), math.floor(z)
        if not (0 <= i < self.nx - 1 and 0 <= j < self.nz - 1):
            raise ValueError("Site outside island")
        u, v = x - i, z - j
        k = j * self.nx + i
        return ((k, 1-max(u,v)), (k+self.nx+1, min(u,v)),
                (k+(1 if u > v else self.nx), abs(u-v)))


def road_samples(roads, x, z, radius):
    # Sample the full carriageway and both pavements at <=1 m intervals.
    # A half-metre margin covers small differences in the cut at bends.
    for road in roads:
        half = road["width"]/2 + road["pavement"] + .5
        limit = radius + half
        p = road["points"]
        for t in range(3, len(p), 3):
            ax, ay, az, bx, by, bz = p[t-3:t+3]
            if (max(ax,bx) < x-limit or min(ax,bx) > x+limit or
                    max(az,bz) < z-limit or min(az,bz) > z+limit):
                continue
            dx, dz = bx-ax, bz-az
            length = math.hypot(dx, dz)
            if length < 1e-6:
                continue
            along, across = math.ceil(length), math.ceil(half*2)
            for i in range(along+1):
                u = i/along
                for j in range(across+1):
                    side = half*(2*j/across-1)/length
                    yield ax+dx*u+dz*side, ay+(by-ay)*u, az+dz*u-dx*side


def fit_site(grid, s, roads, heights=None):
    # The original 9-14 m road exclusion left even the front wall on
    # sloping ground (most setbacks are 5 m). First level the footprint
    # including its surrounding interpolation vertices on the 8 m grid.
    a = math.radians(s["turn"])
    fx, fz = math.sin(a), math.cos(a)
    w, d = s["wide"]/2, s["deep"]/2
    x, z = s["x"], s["z"]
    target = round((s["y"]+64)*50)
    radius = math.hypot(w,d) + 2*grid.step
    changes = {}
    i0 = math.floor((x-grid.x0-radius)/grid.step)
    i1 = math.floor((x-grid.x0+radius)/grid.step)
    j0 = math.floor((z-grid.z0-radius)/grid.step)
    j1 = math.floor((z-grid.z0+radius)/grid.step)
    for i in range(max(0,i0), min(grid.nx,i1+1)):
        for j in range(max(0,j0), min(grid.nz,j1+1)):
            dx = i*grid.step + grid.x0 - x
            dz = j*grid.step + grid.z0 - z
            outside = max(abs(dx*fz-dz*fx)-w, abs(dx*fx+dz*fz)-d)
            k = i+j*grid.nx
            if outside <= grid.step*1.15 and grid.kind[k] not in (8,255) and target != grid.h[k]:
                changes[k] = target-grid.h[k]

    # Constrain raises only, keeping the ground >=10 cm under road samples.
    # Triangle weights match IslandData.Height. Reducing a raise cannot
    # invalidate an earlier constraint, even where two roads meet.
    for xx, yy, zz in road_samples(roads, x, z, radius):
        tri = grid.triangle((xx-grid.x0)/grid.step, (zz-grid.z0)/grid.step)
        lift = sum(w*max(0,changes.get(k,0)) for k,w in tri)
        if lift == 0:
            continue
        base = sum(w*(grid.h[k]+min(0,changes.get(k,0))) for k,w in tri)
        room = max(0, (yy+64-.10)*50-base)
        if lift > room:
            for k, weight in tri:
                if weight > 0 and changes.get(k,0) > 0:
                    changes[k] = int(changes[k]*room/lift)
    for k, delta in changes.items():
        if delta:
            grid.h[k] += delta
            if heights is not None:
                heights[divmod(k, grid.nx)] = grid.h[k]*.02 - 64
    return any(changes.values())


def mirror_bank(grid, heights):
    """Round off the vertical cut from plan_island's shore mask at Mirror Lake.

    Keep the flat strand, lake bed and cabin. Fade back to the original ridge
    well before Fern Trail and Temple Ascent. Heights are in 2 cm steps.
    """
    n = grid.nx
    beach = round((62 + 2.5 + 64)*50)
    area = {}
    for j in range(grid.nz):
        z = (grid.z0 + j*grid.step + 7050)/230
        if abs(z) >= 1.42:
            continue
        for i in range(grid.nx):
            x = (grid.x0 + i*grid.step + 3450)/330
            r = math.hypot(x,z)
            k = j*n+i
            if r >= 1.42 or grid.h[k] <= beach:
                continue
            t = min(1., (1.42-r)/.19)
            area[k] = t*t*(3-2*t)
    # Relax only the band where the bank breaks vertically. Blend the
    # high side down, never raise the floor or spread water into the hills.
    around = (-1,1,-n,n)
    active = {k for k in area if any(grid.h[k]-grid.h[k+d] > 65*50 for d in around)}
    if not active:
        return
    for _ in range(16):
        active.update({k+d for k in active for d in around if k+d in area})
    values = {k:float(grid.h[k]) for k in active}
    for _ in range(104):
        values = {k: min(grid.h[k], max(beach,
                    (2*v+sum(values.get(k+d,grid.h[k+d]) for d in around))/6))
                  for k,v in values.items()}
    for k,v in values.items():
        grid.h[k] += round((v-grid.h[k])*area[k])
        if heights is not None:
            heights[divmod(k,n)] = grid.h[k]*.02 - 64


def fit_pads(raw, sites, roads, heights=None):
    roadside = set(json.loads((HERE / "first36.json").read_text(encoding="utf-8"))) - SPECIAL
    grid = IslandGrid(raw)
    mirror_bank(grid, heights)
    for s in sites:
        if s["name"] in roadside:
            # A constraint on a later triangle can free a little space on
            # an earlier one. Each pass moves vertices strictly closer to
            # their quantized target, so stop when no more steps fit.
            while fit_site(grid, s, roads, heights):
                pass
    return grid.encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    world = json.loads((CITY / "world.json").read_text(encoding="utf-8"))
    raw = gzip.decompress((CITY / "island.bytes").read_bytes())
    result = fit_pads(raw, world["sites"], world["roads"])
    with args.output.open("xb") as f:
        f.write(gzip.compress(result, 9, mtime=0))
    print("Wrote", args.output)
