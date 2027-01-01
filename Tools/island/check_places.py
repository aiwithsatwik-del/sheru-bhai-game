"""Read-only check of the 36 planned sites. No Blender, Unity or pip packages needed.

Compares the manifest with the exported road and ground data, not the imported
meshes. Positive heights mean terrain above the building origin, negative below.
"""
import gzip
import json
import math
import struct
from fit_place_pads import CITY, SHORE, IslandGrid

PLACES = CITY.parents[1] / "Art/places"

# Forecourt depths in metres from IslandLots.Approach. Default setbacks
# are 5 m. The additional metre joins the clear strip along each pavement.
APPROACH = {
    "capital_stadium": 14, "crown_station": 9, "mark_crown_tower": 9,
    "airport_terminal": 9, "airport_private_hangar": 20, "mark_airport_tower": 53,
    "airport_cargo": 64, "airport_fire_station": 64, "airport_flight_school": 64,
    "airport_vip_lounge": 64, "port_gantry": 81,
}


def rectangle(x, z, turn, width, depth, extra=0):
    """Oriented footprint with an optional apron only in the local +Z direction."""
    sin, cos = math.sin(math.radians(turn)), math.cos(math.radians(turn))
    return x + sin*extra/2, z + cos*extra/2, sin, cos, width/2, (depth+extra)/2


def obstructed(a, b, margin=1.5):
    """Check all four separating axes, leaving space to walk around the edge."""
    x, z, s, c, w, d = a
    other_x, other_z, sn, cs, width, depth = b
    dx, dz = other_x - x, other_z - z
    bound = w + d + width + depth + margin
    if abs(dx) > bound or abs(dz) > bound:
        return False
    cross, dot = abs(s*cs - c*sn), abs(c*cs + s*sn)
    return (abs(dx*c - dz*s) <= w + width*dot + depth*cross + margin and
            abs(dx*s + dz*c) <= d + width*cross + depth*dot + margin and
            abs(dx*cs - dz*sn) <= width + w*dot + d*cross + margin and
            abs(dx*sn + dz*cs) <= depth + w*cross + d*dot + margin)


def check_approaches(sites):
    """Check even lots suppressed by Unity, before any scene-dependent culling."""
    raw = (CITY / "island_lots.bytes").read_bytes()
    count, = struct.unpack_from("<i", raw)
    if len(raw) != 4 + count*32:
        raise ValueError("Invalid island_lots.bytes")
    lots = [rectangle(*lot[:5]) for lot in struct.iter_unpack("<6f2i", raw[4:])]
    sites_by_name = {s["name"]: (s["x"], s["z"], s["turn"], s["wide"], s["deep"])
                     for s in sites}
    for name, values in sites_by_name.items():
        court = rectangle(*values, APPROACH.get(name, 6))
        for i, lot in enumerate(lots):
            if obstructed(court, lot):
                raise ValueError(f"{name}: ordinary lot {i} blocks the building or approach")
        for other, footprint in sites_by_name.items():
            if name != other and obstructed(court, rectangle(*footprint)):
                raise ValueError(f"{name}: {other} blocks the building or approach")
    print(f"Clear approaches for {len(sites_by_name)} sites against {len(lots)} ordinary lots")


class Ground(IslandGrid):
    def __init__(self):
        super().__init__(gzip.decompress((CITY / "island.bytes").read_bytes()))

    def height(self, x, z):
        # Match the diagonal and delta encoding in IslandData.cs.
        tri = self.triangle(x, z)
        if all(self.kind[t] == 255 for t, _ in tri):
            raise ValueError("Unexpected old city hole")
        return sum(self.h[t]*w for t,w in tri) * .02 - 64

    def footprint(self, site, fx, fz):
        # Piecewise planar terrain reaches extrema at corners, internal grid
        # vertices, or intersections of rectangle edges with triangle edges.
        x = (site["x"] - self.x0) / self.step
        z = (site["z"] - self.z0) / self.step
        w = site["wide"] / (2 * self.step)
        d = site["deep"] / (2 * self.step)
        corners = [(x + u*fz + v*fx, z - u*fx + v*fz)
                   for u, v in ((-w, -d), (w, -d), (w, d), (-w, d))]
        for (a, b), (c, e) in zip(corners, corners[1:] + corners[:1]):
            yield self.height(a, b)
            for start, end in ((a, c), (b, e), (a-b, c-e)):
                for k in range(math.floor(min(start, end))+1, math.ceil(max(start, end))):
                    t = (k - start) / (end - start)
                    yield self.height(a + t*(c-a), b + t*(e-b))
        xs, zs = zip(*corners)
        for i in range(math.ceil(min(xs)), math.floor(max(xs))+1):
            for j in range(math.ceil(min(zs)), math.floor(max(zs))+1):
                if abs((i-x)*fz - (j-z)*fx) <= w and abs((i-x)*fx + (j-z)*fz) <= d:
                    yield self.height(i, j)


def front_road(site, fx, fz, roads):
    # A ray from the front is more useful than the nearest road at a corner.
    hits = []
    for road in roads:
        points = road["points"]
        for i in range(3, len(points), 3):
            ax, az = points[i-3] - site["x"], points[i-1] - site["z"]
            dx, dz = points[i] - points[i-3], points[i+2] - points[i-1]
            det = fz*dx - fx*dz
            if abs(det) < 1e-8:
                continue
            t = (fx*az - fz*ax) / det
            if 0 <= t <= 1:
                distance = (ax+t*dx)*fx + (az+t*dz)*fz
                if distance > 0:
                    gap = distance - site["deep"]/2 - road["width"]/2 - road["pavement"]
                    angle = math.degrees(math.atan2(abs(fx*dx + fz*dz), abs(det)))
                    hits.append((distance, gap, angle, road["name"]))
    return min(hits) if hits else None


def main():
    ground = Ground()
    world = json.loads((CITY / "world.json").read_text(encoding="utf-8"))
    check_approaches(world["sites"])
    sites = {s["name"]: s for s in world["sites"]}
    places = json.loads((PLACES / "places.json").read_text(encoding="utf-8"))["places"]
    if len(places) != 36 or len({p["name"] for p in places}) != 36:
        raise ValueError("Expected 36 unique places")
    print("Place                    ground min..max (m)   setback (m), road angle error (deg)")
    for p in places:
        name = p["name"]
        s = sites[name]
        if any(s[k] != p[k] for k in ("x", "z", "turn")) or (p["height"] and float(p["height"]) != s["y"]):
            raise ValueError(f"{name} disagrees with world.json")
        if not (PLACES / name / (name + ".fbx")).is_file():
            raise FileNotFoundError(name + ".fbx")
        if name == "mark_lion_statue":
            print(f"{name:24} old city terrain, height assigned by SceneBuilder")
            continue
        fx, fz = math.sin(math.radians(s["turn"])), math.cos(math.radians(s["turn"]))
        ys = [y - s["y"] for y in ground.footprint(s, fx, fz)]
        if name in SHORE:
            facing = "shore"
        elif name == "airport_private_hangar":
            facing = "runway"
        else:
            hit = front_road(s, fx, fz, world["roads"])
            if not hit or hit[1] > APPROACH.get(name, 6) + .1:
                raise ValueError(f"{name} approach does not reach a road")
            facing = f"{hit[1]:6.2f} m, {hit[2]:5.1f} deg  {hit[3]}" if hit else "NO ROAD"
        print(f"{name:24} {min(ys):+6.2f}..{max(ys):+6.2f}     {facing}")


if __name__ == "__main__":
    main()
