"""Makes the road plan of the city: Game/Assets/Resources/City/city.json and the picture Docs/city/city_map.png.

Usage: python Tools/city/plan_city.py            (needs: pip install shapely networkx matplotlib numpy)

Unity metres, x to the right, z to the sea, driving on the left. ROADS below is the only place where roads are changed.
The program splits the roads where they meet on the ground, finds the blocks between them, the walking loops and the
crossings, and stops with a message when a rule at the end (check) is broken.
"""
import json
import math
import os
import sys

import networkx as nx
import numpy as np
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import polygonize, unary_union

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "Game", "Assets", "Resources", "City", "city.json")
PICTURE = os.path.join(ROOT, "Docs", "city", "city_map.png")
ESTATE = (-268, -208, 268, 92)      # the present map. Only roads that are there already lie inside, and the five links

# kind: whole width between the kerbs, lanes in each direction, speed in km/h, pavement on each side
KINDS = {
    "highway": (19, 2, 100, 0),
    "avenue": (16, 2, 60, 4),
    "street": (10, 1, 45, 3),
    "lane": (7, 1, 25, 2),
    "coast": (12, 1, 70, 2),
    "hill": (8, 1, 45, 2),
}
# name, kind, corner radius, points (x, z), heights along the way as (share of the length, y)
ROADS = [
    ("Ring Road", "coast", 70, [(0, 80), (250, 80), (250, -190), (-250, -190), (-250, 80), (0, 80)], None),
    ("Coast Highway", "highway", 170, [(-180, 80), (-900, 80), (-900, -1150), (900, -1150), (900, 80), (180, 80)], None),
    ("Palace Avenue", "avenue", 0, [(0, -190), (0, -1150)], None),
    ("Crown Avenue", "avenue", 60, [(-900, -520), (-640, -520), (-400, -500), (400, -500), (640, -520), (900, -520)], None),
    # towers
    ("First Tower Street", "street", 0, [(-240, -300), (-240, -700)], None),
    ("Second Tower Street", "street", 0, [(-120, -300), (-120, -700)], None),
    ("Third Tower Street", "street", 0, [(120, -300), (120, -700)], None),
    ("Fourth Tower Street", "street", 0, [(240, -300), (240, -700)], None),
    ("Marina Street", "avenue", 90, [(-900, -330), (-640, -300), (640, -300), (900, -330)], None),
    ("Bank Street", "street", 0, [(-240, -400), (240, -400)], None),
    ("Theatre Street", "street", 0, [(-240, -600), (240, -600)], None),
    ("Garden Street", "avenue", 0, [(-240, -700), (240, -700)], None),
    ("Skyline Flyover", "avenue", 0, [(-400, -450), (400, -450)], [(0, 0), (.03, 0), (.18, 8), (.82, 8), (.97, 0), (1, 0)]),
    # west: beach villas and bazaar
    ("Bazaar Link", "street", 60, [(-250, -90), (-400, -100), (-640, -80), (-900, -110)], None),
    ("Temple Road", "street", 60, [(-400, 80), (-400, -100), (-420, -200), (-385, -300), (-405, -400), (-400, -500)], None),
    ("Spice Lane", "lane", 40, [(-505, -90), (-520, -200), (-490, -300), (-530, -400), (-515, -510)], None),
    ("Fishermen Road", "street", 60, [(-640, 80), (-640, -80), (-655, -200), (-640, -300), (-650, -400), (-640, -520)], None),
    ("Cloth Lane", "lane", 40, [(-770, -95), (-760, -200), (-780, -315), (-765, -420), (-775, -520)], None),
    ("Flower Lane", "lane", 40, [(-900, -215), (-760, -200), (-655, -205), (-520, -195), (-420, -200)], None),
    ("Silver Lane", "lane", 40, [(-900, -425), (-765, -420), (-650, -400), (-530, -405), (-405, -400)], None),
    ("Palm Villa Road", "street", 50, [(-400, 0), (-520, -10), (-640, 0)], None),
    # east: harbour and glass offices
    ("Harbour Link", "street", 60, [(250, -90), (400, -100), (900, -100)], None),
    ("Dock Road", "street", 40, [(400, 80), (400, -500), (400, -640)], None),
    ("Container Road", "street", 40, [(560, 80), (560, -650)], None),
    ("Shipyard Road", "street", 40, [(720, 80), (720, -680)], None),
    ("Crane Street", "street", 0, [(400, 0), (720, 0)], None),
    ("Warehouse Street", "street", 0, [(400, -200), (900, -200)], None),
    ("Innovation Road", "street", 80, [(240, -600), (400, -640), (560, -650), (720, -680), (900, -660)], None),
    ("Campus Street", "street", 0, [(400, -400), (720, -400)], None),
    ("Lighthouse Bridge", "coast", 90, [(320, 80), (320, 220), (400, 350), (560, 350), (640, 220), (640, 80)], [(0, 0), (.02, 0), (.2, 11), (.8, 11), (.98, 0), (1, 0)]),
    # north: homes, stadium, village, temple hill
    ("College Road", "street", 60, [(-120, -700), (-150, -850), (-140, -1000), (0, -1000)], None),
    ("Stadium Road", "street", 60, [(120, -700), (150, -850), (140, -1000), (0, -1000)], None),
    ("Mango Street", "street", 60, [(-330, -860), (-150, -850), (0, -850), (150, -850), (329, -815)], None),
    ("Lake Road", "street", 60, [(-240, -700), (-330, -720), (-330, -860), (-330, -1010), (-240, -1150)], None),
    ("Village Road", "street", 70, [(240, -700), (330, -760), (330, -870), (460, -900), (620, -840), (760, -900), (900, -880)], None),
    ("Paddy Lane", "lane", 60, [(460, -900), (500, -1010), (620, -1030), (740, -1010), (760, -900)], None),
    ("Mill Lane", "lane", 60, [(620, -840), (600, -750), (560, -650)], None),
    ("Coconut Lane", "lane", 60, [(620, -1030), (640, -1150)], None),
    ("Temple Hill Road", "hill", 28, [(-900, -640), (-590, -640), (-560, -700), (-600, -750), (-790, -750), (-825, -800), (-790, -850), (-620, -850), (-580, -900), (-620, -960), (-790, -960), (-830, -1010), (-790, -1060), (-470, -1060), (-430, -1000), (-430, -900), (-480, -820), (-430, -760), (-330, -760)],
     [(0, 0), (.03, 0), (.62, 50), (.63, 50), (.977, 0), (1, 0)]),
]
PLACES = {      # free plots for special things, as x, z and the size of the plot
    "Lion Circle": (0, -500, 60, 60), "Stadium": (240, -960, 130, 110), "Lake": (-240, -940, 110, 130),
    "Bazaar gate": (-400, -160, 10, 10), "Hill temple": (-700, -1015, 120, 70), "Lighthouse": (480, 400, 60, 40),
    "Stunt ground": (480, -50, 130, 80), "Ferry pier": (480, 130, 30, 80), "Clock tower": (-585, -300, 20, 20),
}
STATIONS = [(-250, 30), (240, -450), (-640, -240), (-640, 40), (400, -50), (720, -340), (330, -820), (-330, -900), (700, -880), (-700, -632)]      # police: near these points, on the pavement
DISTRICTS = {   # name: kind, x and z of the middle points that decide it (the first box that holds the block wins)
    "Sheru's Estate": ("estate", (-250, -190, 250, 80)), "Lion Heights": ("towers", (-400, -700, 400, -190)),
    "Palm Beach": ("beach", (-900, -100, -250, 80)), "Old Bazaar": ("bazaar", (-900, -640, -385, -80)),
    "Sea Gate Harbour": ("harbour", (250, -300, 900, 80)), "Crown Tech Park": ("offices", (240, -680, 900, -300)),
    "Temple Hill": ("hill", (-900, -1150, -330, -520)), "Mango Colony": ("homes", (-430, -1150, 330, -700)),
    "Green Village": ("village", (240, -1150, 900, -640)),
}


def rounded(points, radius, step=6):
    """The line through the points with round corners, one point about every `step` metres."""
    p = [np.array(q, float) for q in points]
    ring = np.allclose(p[0], p[-1])
    out = [p[0]]
    for i in range(1, len(p) - 1):
        a, b = p[i - 1] - p[i], p[i + 1] - p[i]
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        a, b = a / la, b / lb
        angle = math.acos(np.clip(a @ b, -1, 1))
        if radius <= 0 or angle > math.pi - .01:
            out.append(p[i])
            continue
        cut = min(radius / math.tan(angle / 2), la * .48, lb * .48)
        r = cut * math.tan(angle / 2)
        centre = p[i] + (a + b) / np.linalg.norm(a + b) * (r / math.sin(angle / 2))
        s, e = p[i] + a * cut - centre, p[i] + b * cut - centre
        turn = math.atan2(s[0] * e[1] - s[1] * e[0], s @ e)
        n = max(3, int(abs(turn) * r / step))
        for k in range(n + 1):
            t = turn * k / n
            out.append(centre + np.array([s[0] * math.cos(t) - s[1] * math.sin(t), s[0] * math.sin(t) + s[1] * math.cos(t)]))
    out.append(p[-1])
    line = LineString(out)
    return LineString([line.interpolate(d) for d in np.linspace(0, line.length, max(2, int(line.length / step) + 1))]) if not ring and radius <= 0 else line


def smooth(t):
    return t * t * (3 - 2 * t)


def height(profile, share):
    if not profile:
        return 0.0
    for (a, ya), (b, yb) in zip(profile, profile[1:]):
        if share <= b:
            return ya + (yb - ya) * ((share - a) / (b - a) * .7 + smooth((share - a) / (b - a)) * .3)
    return profile[-1][1]


def main():
    lines = {name: rounded(pts, r) for name, _, r, pts, _ in ROADS}
    kind = {name: k for name, k, *_ in ROADS}
    profile = {name: h for name, *_, h in ROADS}
    level = lambda n, d: height(profile[n], d / lines[n].length)

    # where the roads meet: crossings on the same height, and ends that touch another road
    cuts = {n: {} for n in lines}
    junctions = []

    def junction(x, z):
        for j in junctions:
            if math.dist((x, z), j["xz"]) < 12:
                return j
        junctions.append({"id": len(junctions), "xz": (x, z)})
        return junctions[-1]

    names = list(lines)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            found = []
            hit = lines[a].intersection(lines[b])
            for g in getattr(hit, "geoms", [hit]):
                if not g.is_empty:
                    found += [g] if g.geom_type == "Point" else [Point(g.coords[0]), Point(g.coords[-1])]
            for one, other in ((a, b), (b, a)):
                for c in (lines[one].coords[0], lines[one].coords[-1]):
                    if lines[other].distance(Point(c)) < 9:
                        found.append(lines[other].interpolate(lines[other].project(Point(c))))
            # GEOS may return the two ends of the ring or bridge in either order.
            if {a,b} in ({'Coast Highway','Ring Road'},{'Coast Highway','Lighthouse Bridge'}):
                found.sort(key=lambda p:p.x)
            for g in found:
                da, db = lines[a].project(g), lines[b].project(g)
                if abs(level(a, da) - level(b, db)) > 4.5:
                    continue                                     # one road passes over the other
                j = junction(g.x, g.y)
                cuts[a][round(da, 1)] = j
                cuts[b][round(db, 1)] = j

    roads = []
    for n, line in lines.items():
        width, lanes, speed, walk = KINDS[kind[n]]
        marks = sorted(cuts[n].items())
        ring = Point(line.coords[0]).distance(Point(line.coords[-1])) < 1
        spans = [(d0, d1, j0, j1) for (d0, j0), (d1, j1) in zip(marks, marks[1:])]
        if ring:
            (d0, j0), (d1, j1) = marks[-1], marks[0]
            spans.append((d0, d1 + line.length, j0, j1))
        for d0, d1, j0, j1 in spans:
            if j0 is j1 and d1 - d0 < 30:
                continue
            count = max(2, int(math.ceil((d1 - d0) / 6)) + 1)
            pts = []
            for d in np.linspace(d0, d1, count):
                q = line.interpolate(d % line.length if ring else d)
                pts.append([q.x, height(profile[n], (d % line.length) / line.length if ring else d / line.length), q.y])
            pts[0][0], pts[0][2] = j0["xz"]
            pts[-1][0], pts[-1][2] = j1["xz"]
            roads.append(dict(id=len(roads), name=n, kind=kind[n], a=j0["id"], b=j1["id"], width=width, lanes=lanes, speed=speed,
                              pavement=walk, bridge=bool(profile[n]) and kind[n] != "hill", exists=n == "Ring Road", points=pts, length=d1 - d0))
    graph = nx.MultiGraph()
    for r in roads:
        graph.add_edge(r["a"], r["b"], key=r["id"], length=r["length"])
    for j in junctions:
        arms = [r for r in roads for e in (r["a"], r["b"]) if e == j["id"]]
        kinds = {r["kind"] for r in arms}
        j["arms"] = len(arms)
        j["kind"] = ("roundabout" if math.dist(j["xz"], (0, -500)) < 5 else "signal" if len(arms) > 3 and kinds & {"avenue", "highway"}
                     else "merge" if "highway" in kinds else "stop")
        j["size"] = 34 if j["kind"] == "roundabout" else max(r["width"] for r in arms) / 2 + 5
        j["y"] = float(np.mean([r["points"][0 if r["a"] == j["id"] else -1][1] for r in arms]))

    # blocks, walking loops and crossings
    ground = [r for r in roads if not r["bridge"]]
    line = lambda r: LineString([(p[0], p[2]) for p in r["points"]])
    faces = [f for f in polygonize(unary_union([line(r) for r in ground])) if f.area > 900]
    districts = []
    for name, (k, (x0, z0, x1, z1)) in DISTRICTS.items():
        districts.append(dict(name=name, kind=k, area=box(x0, z0, x1, z1)))

    def district(poly):
        c = poly.representative_point() if not poly.contains(poly.centroid) else poly.centroid
        near = [d for d in districts if d["area"].contains(c)]
        return near[0] if near else min(districts, key=lambda d: d["area"].distance(c))

    circle = Point(0, -500)
    decks = unary_union([line(r).buffer(r["width"] / 2 + 2) for r in roads if r["bridge"]])
    blocks, walks = [], []
    for f in faces:
        near = [r for r in ground if line(r).distance(f) < 1]
        edge = f.difference(unary_union([line(r).buffer(r["width"] / 2 + max(r["pavement"], 2.5), join_style=1) for r in near] + [circle.buffer(38)]))
        path = f.difference(unary_union([line(r).buffer(r["width"] / 2 + max(r["pavement"], 2.5) / 2, join_style=1) for r in near] + [circle.buffer(36)]))
        d = district(f)
        for g in getattr(path, "geoms", [path]):
            if g.area > 700:
                loop = g.simplify(.15)
                walks.append(dict(id=len(walks), district=d["name"], points=[(x, z) for x, z in loop.exterior.coords[:-1]], line=LineString(loop.exterior.coords)))
        if d["kind"] == "estate":
            continue
        for g in getattr(edge.difference(decks), "geoms", [edge.difference(decks)]):
            if g.area > 700:
                blocks.append(dict(id=len(blocks), district=d["name"], kind=d["kind"], poly=g.simplify(.2)))
    crossings = []
    for j in junctions:
        if j["arms"] < 3:
            continue
        for r in ground:
            for end in {("a", 0), ("b", -1)}:
                if r[end[0]] != j["id"] or r["kind"] == "highway" or r["length"] < 3 * j["size"]:
                    continue
                l = line(r)
                d = j["size"] + 3
                at, ahead = (l.interpolate(d), l.interpolate(d + 1)) if end[1] == 0 else (l.interpolate(l.length - d), l.interpolate(l.length - d - 1))
                way = np.array([ahead.x - at.x, ahead.y - at.y])
                side = np.array([-way[1], way[0]]) / np.linalg.norm(way) * (r["width"] / 2 + max(r["pavement"], 2.5) / 2)
                ends = []
                for s in (1, -1):
                    p = Point(at.x + side[0] * s, at.y + side[1] * s)
                    w = min(walks, key=lambda w: w["line"].distance(p))
                    if w["line"].distance(p) < 4:
                        q = w["line"].interpolate(w["line"].project(p))
                        ends.append((w["id"], q.x, q.y))
                if len(ends) == 2 and ends[0][0] != ends[1][0]:
                    crossings.append(dict(road=r["id"], junction=j["id"], walkA=ends[0][0], walkB=ends[1][0], a=ends[0][1:], b=ends[1][1:]))

    def land(x, z):                         # height of the pavement: the same as the nearest road on the ground
        p = Point(x, z)
        r = min(ground, key=lambda r: line_of[r["id"]].distance(p))
        k = line_of[r["id"]].project(p) / line_of[r["id"]].length * (len(r["points"]) - 1)
        i = min(int(k), len(r["points"]) - 2)
        return r["points"][i][1] + (r["points"][i + 1][1] - r["points"][i][1]) * (k - i)

    line_of = {r["id"]: line(r) for r in ground}
    stations = []
    for x, z in STATIONS:                    # looking at the road, on the side where a building can stand behind it
        p = Point(x, z)
        w = min((w for w in walks if w["district"] != "Sheru's Estate"), key=lambda w: w["line"].distance(p))
        q = w["line"].interpolate(w["line"].project(p))
        r = min(ground, key=lambda r: line_of[r["id"]].distance(q))
        to = line_of[r["id"]].interpolate(line_of[r["id"]].project(q))
        stations.append(dict(id=len(stations), district=w["district"], at=[round(q.x, 2), round(land(q.x, q.y), 2), round(q.y, 2)], turn=round(math.degrees(math.atan2(to.x - q.x, to.y - q.y)) % 360, 1)))
    problems = check(roads, junctions, graph, blocks, walks, crossings)
    num = lambda v: round(float(v), 2)
    flat = lambda pts: [num(v) for p in pts for v in p]
    for w in walks:
        w["points"] = [(x, land(x, z), z) for x, z in w["points"]]
    data = dict(
        version=1, about="Made by Tools/city/plan_city.py. Do not edit by hand. Metres, x right, z to the sea, driving on the left. Points are x,y,z,x,y,z...",
        estate=[ESTATE[0], ESTATE[1], ESTATE[2], ESTATE[3]],
        junctions=[dict(id=j["id"], kind=j["kind"], size=num(j["size"]), arms=j["arms"], at=[num(j["xz"][0]), num(j["y"]), num(j["xz"][1])]) for j in junctions],
        roads=[dict({k: r[k] for k in ("id", "name", "kind", "a", "b", "width", "lanes", "speed", "pavement", "bridge", "exists")}, length=num(r["length"]), points=flat(r["points"])) for r in roads],
        walks=[dict(id=w["id"], district=w["district"], points=flat(w["points"])) for w in walks],
        crossings=[dict(id=i, road=c["road"], junction=c["junction"], walkA=c["walkA"], walkB=c["walkB"],
                        a=flat([(c["a"][0], land(*c["a"]), c["a"][1])]), b=flat([(c["b"][0], land(*c["b"]), c["b"][1])])) for i, c in enumerate(crossings)],
        blocks=[dict(id=b["id"], district=b["district"], kind=b["kind"], area=round(b["poly"].area), outline=flat([(x, land(x, z), z) for x, z in b["poly"].exterior.coords[:-1]])) for b in blocks],
        stations=stations,
        places=[dict(name=n, x=x, z=z, wide=w, deep=d) for n, (x, z, w, d) in PLACES.items()])
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    # A no-op run must preserve the exported data and its cartography.
    previous = None
    if os.path.isfile(OUT):
        with open(OUT) as f:
            previous = json.load(f)
    if previous != data:
        with open(OUT, "w") as f:
            json.dump(data, f, separators=(",", ":"))
    if previous != data or not os.path.isfile(PICTURE) or "--redraw" in sys.argv:
        draw(data, blocks, roads)
    print(f"{len(roads)} roads, {sum(r['length'] for r in roads) / 1000:.1f} km, {len(junctions)} junctions, {len(blocks)} blocks, {len(walks)} walking loops, {len(crossings)} crossings, {os.path.getsize(OUT) // 1024} KB")
    print("\n".join(problems) if problems else "PASS")
    return 1 if problems else 0


def check(roads, junctions, graph, blocks, walks, crossings):
    bad = []
    for name, _, radius, points, _ in ROADS:            # a road that touches nothing at one end would be cut off without a word
        whole, made = rounded(points, radius).length, sum(r["length"] for r in roads if r["name"] == name)
        if whole - made > 15:
            bad.append(f"FAIL: {whole - made:.0f} m of {name} are missing, because an end touches no road")
    if not nx.is_connected(graph):
        bad.append(f"FAIL: the roads fall into {nx.number_connected_components(graph)} parts")
    ends = [n for n in graph if graph.degree(n) == 1]
    if ends:
        bad.append(f"FAIL: dead ends at {[tuple(round(v) for v in junctions[n]['xz']) for n in ends]}")
    for u, v, k in nx.bridges(nx.Graph(graph)) and [(u, v, 0) for u, v in nx.bridges(nx.Graph(graph)) if graph.number_of_edges(u, v) == 1]:
        bad.append(f"FAIL: only one way between junctions {u} and {v}")
    for r in roads:
        p = np.array(r["points"])
        run = np.linalg.norm(np.diff(p[:, [0, 2]], axis=0), axis=1)
        steep = np.max(np.abs(np.diff(p[:, 1])) / np.maximum(run, .1))
        if steep > .1:
            bad.append(f"FAIL: {r['name']} {r['id']} climbs {steep:.0%}")
        if r["length"] < 25:
            bad.append(f"FAIL: {r['name']} {r['id']} is only {r['length']:.0f} m long")
        if r["name"] == "Ring Road":
            continue
        for x, _, z in p[1:-1]:
            if ESTATE[0] + 2 < x < ESTATE[2] - 2 and ESTATE[1] + 2 < z < 70 and not (abs(x) > 244 or z < -184):
                bad.append(f"FAIL: {r['name']} runs through the estate at {x:.0f}, {z:.0f}")
                break
    for i, a in enumerate(roads):                       # roads side by side must not overlap
        la = LineString([(x, z) for x, _, z in a["points"]])
        for b in roads[i + 1:]:
            if {a["a"], a["b"]} & {b["a"], b["b"]}:
                continue
            lb = LineString([(x, z) for x, _, z in b["points"]])
            if la.distance(lb) < (a["width"] + b["width"]) / 2 + 3:
                near = la.interpolate(la.project(lb.interpolate(lb.project(la.centroid))))
                ya = max(p[1] for p in a["points"])
                yb = max(p[1] for p in b["points"])
                if abs(ya - yb) < 4.5:
                    bad.append(f"FAIL: {a['name']} {a['id']} and {b['name']} {b['id']} are {la.distance(lb):.0f} m apart near {near.x:.0f}, {near.y:.0f}")
    walkers = nx.Graph()
    walkers.add_nodes_from(w["id"] for w in walks)
    walkers.add_edges_from((c["walkA"], c["walkB"]) for c in crossings)
    parts = sorted(nx.connected_components(walkers), key=len, reverse=True)
    if len(parts[0]) < .9 * len(walks):
        bad.append(f"FAIL: people can reach only {len(parts[0])} of {len(walks)} walking loops")
    return bad


def draw(data, blocks, roads):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon as Shape, Rectangle
    colour = dict(estate="#f3e3b3", towers="#b9c7e6", beach="#f6e7c4", bazaar="#f3c9a5", harbour="#c4d3d6", offices="#c9dff0", hill="#b5cfa0", homes="#e6d3e4", village="#cfe3b0")
    tarmac = dict(highway="#3d4350", avenue="#59606e", street="#6d7482", lane="#8b8f98", coast="#59606e", hill="#6d7482")
    fig, ax = plt.subplots(figsize=(19, 15.6), dpi=100)
    ax.set_facecolor("#dfe8d2")
    ax.add_patch(Rectangle((-1100, 92), 2200, 500, color="#8fc7de"))
    ax.add_patch(Rectangle((-1100, 86), 2200, 14, color="#f0dfae"))
    for b in blocks:
        ax.add_patch(Shape(list(b["poly"].exterior.coords), color=colour[b["kind"]]))
    ax.add_patch(Rectangle((-240, -180), 480, 250, color=colour["estate"]))
    unit = 19 * 72 / 2060
    for r in sorted(roads, key=lambda r: r["bridge"]):
        p = np.array(r["points"])
        if r["bridge"]:
            ax.plot(p[:, 0], p[:, 2], color="white", lw=(r["width"] + 8) * unit, solid_capstyle="round")
        ax.plot(p[:, 0], p[:, 2], color="#b8862b" if r["bridge"] else tarmac[r["kind"]], lw=(r["width"] + 3) * unit, solid_capstyle="round")
    seen = set()
    for name, (k, (x0, z0, x1, z1)) in DISTRICTS.items():
        own = [b["poly"] for b in blocks if b["district"] == name]
        c = max(own, key=lambda g: g.area).centroid if name == "Temple Hill" else unary_union(own).centroid if own else Point(0, -60)
        ax.text(c.x, c.y, name, ha="center", va="center", fontsize=17, weight="bold", color="#1b2230", bbox=dict(fc="white", ec="none", alpha=.85, boxstyle="round,pad=.3"), zorder=9)
    for r in sorted(roads, key=lambda r: -r["length"]):
        if r["name"] in seen or r["kind"] in ("street", "lane"):
            continue
        seen.add(r["name"])
        p = r["points"][len(r["points"]) // 2]
        ax.text(p[0], p[2] + 17, r["name"], ha="center", fontsize=11, color="#1b2230", bbox=dict(fc="white", ec="none", alpha=.75, pad=1.5), zorder=8)
    for p in data["places"]:
        ax.plot(p["x"], p["z"], "o", color="#b3261e", ms=7, zorder=8)
        ax.text(p["x"] + 14, p["z"], p["name"], fontsize=10, va="center", color="#7a1712", zorder=8)
    for s in data["stations"]:
        ax.plot(s["at"][0], s["at"][2], "s", color="#1d4ed8", ms=8, zorder=8)
    ax.set_xlim(-1030, 1030)
    ax.set_ylim(-1230, 460)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.subplots_adjust(0, 0, 1, 1)
    os.makedirs(os.path.dirname(PICTURE), exist_ok=True)
    fig.savefig(PICTURE)


if __name__ == "__main__":
    raise SystemExit(main())
