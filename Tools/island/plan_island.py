"""The island: coast, land, roads, towns, sites. Writes world.json, island.bytes, island_lots.bytes and /tmp previews.
pip install numpy scipy shapely networkx pillow, then: python Tools/island/plan_island.py
Metres, x to the east, z to the north. The present city stays where it is (x -960..960, z -1208..448)."""
import gzip, json, math, struct, sys
from pathlib import Path
import numpy as np, networkx as nx, shapely as sh
from scipy import ndimage as ndi
from scipy.interpolate import splprep, splev
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import substring, unary_union
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'Game/Assets/Resources/City'
CITY = json.loads((OUT / 'city.json').read_text())
X0, Z0, STEP, NX, NZ = -7000., -12000., 8., 1751, 2126
rng = np.random.default_rng(2027)
xs, zs = X0 + STEP * np.arange(NX), Z0 + STEP * np.arange(NZ)
XX, ZZ = np.meshgrid(xs, zs)


def noise(metres, seed):
    r = np.random.default_rng(seed)
    n, m = int(NZ * STEP / metres) + 5, int(NX * STEP / metres) + 5
    g = r.standard_normal((n, m))
    return ndi.map_coordinates(g, [(ZZ - Z0) / metres + 1, (XX - X0) / metres + 1], order=3, mode='nearest').astype('f4')


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def at(field, x, z):
    return ndi.map_coordinates(field, [(np.asarray(z) - Z0) / STEP, (np.asarray(x) - X0) / STEP], order=1, mode='nearest')


def curve(points, step=14, ring=False):
    p = np.array(points, float)
    if len(p) == 2:
        return LineString(p)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1) ** .5)]
    tck, _ = splprep(p.T, u=d / d[-1], s=0, k=min(3, len(p) - 1), per=ring)
    q = np.array(splev(np.linspace(0, 1, 3000), tck)).T
    l = LineString(q)
    n = max(2, int(l.length / step) + 1)
    return LineString([l.interpolate(t).coords[0] for t in np.linspace(0, l.length, n)])


# ------------------------------------------------------------------ coast
COAST = [(-960,94),(-1500,330),(-1900,1000),(-2050,1900),(-2700,2700),(-3500,3350),(-4350,3500),(-4950,3000),(-4750,2250),
 (-5350,1700),(-5950,900),(-5700,100),(-5250,-600),(-5600,-1500),(-6150,-2300),(-6250,-3300),(-5700,-4200),(-5050,-4900),
 (-5150,-5800),(-5650,-6600),(-5550,-7600),(-4900,-8450),(-4000,-9150),(-3400,-9900),(-2500,-10450),(-1500,-10550),(-600,-10150),
 (0,-9650),(700,-9800),(1500,-9400),(2000,-8700),(2700,-8350),(3600,-8600),(4500,-8100),(4850,-7100),(4500,-6200),(4800,-5500),
 (5600,-4900),(6000,-3900),(5800,-3000),(5050,-2400),(4850,-1700),(5350,-900),(5600,0),(5650,900),(5150,1800),(4300,2350),
 (3300,2250),(2600,1650),(2050,850),(1500,330),(960,94)]
ISLES = [(6390,520,290,1180,4),(5000,-10480,840,680,-10),(3500,-10700,330,190,20),(2350,-10420,300,200,-15),(1350,-9950,150,120,0),(4640,-9330,170,210,20),
 (-2900,4150,330,190,25),(-3900,4350,420,170,-12),(-4900,4050,260,150,40),(-2050,3500,170,120,0),(-6350,2300,250,390,-20),(-6550,1350,170,200,0),
 (-6550,-1000,130,260,10),(-6350,-5350,260,210,30),(-6250,-8000,260,440,12),(-5900,-8900,330,190,-35),(-5000,-9900,420,200,-28),
 (-4200,-10700,300,160,-12),(-3000,-11300,380,150,8),(500,-10850,300,150,25),(-3500,-10800,110,80,0),(6500,-2000,120,420,3),(6600,-5200,170,330,-10),
 (6350,-5900,140,110,30),(5750,-7700,250,330,-25),(6250,2450,190,240,30),(5900,3000,150,110,0),(4700,3250,300,140,-20),(400,2300,190,110,20),(-450,2750,110,80,0),(1500,3300,150,100,-30)]

mask = Image.new('L', (NX, NZ))
pen = ImageDraw.Draw(mask)
def pix(ps): return [((x - X0) / STEP, (z - Z0) / STEP) for x, z in ps]
pen.polygon(pix(list(curve(COAST, 30).coords) + [(960, -500), (-960, -500)]), 255)
for x, z, a, b, turn in ISLES:
    t = np.linspace(0, math.tau, 60); c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    pen.polygon(pix([(x + a * math.cos(q) * c - b * math.sin(q) * s, z + a * math.cos(q) * s + b * math.sin(q) * c) for q in t]), 255)
m = np.array(mask) > 0
dist = ndi.distance_transform_edt(m) * STEP - ndi.distance_transform_edt(~m) * STEP
n600, n250, n110, n50, n24 = noise(620, 1), noise(250, 2), noise(110, 3), noise(50, 4), noise(24, 5)
small = np.zeros_like(dist)
for x, z, a, b, _ in ISLES: small = np.maximum(small, np.exp(-((XX - x) / (a + 200)) ** 2 - ((ZZ - z) / (b + 200)) ** 2))
city_near = np.maximum(np.abs(XX) - 960, np.maximum(ZZ - 448, -1208 - ZZ))       # metres outside the present city
calm = smooth(city_near / 420)
marina = np.exp(-((XX - 6390) / 420) ** 4 - ((ZZ - 520) / 1500) ** 4)
dist += calm * (1 - .25 * np.clip(small * 1.3, 0, 1)) * (1 - .72 * marina) * (95 * n600 + 66 * n250 + 28 * n110 + 9 * n50)
coast = np.where(city_near < 0, np.where(ZZ > 94, 94 - ZZ, 200), dist)
# beside the city the beach runs on in the same line
side = smooth(1 - city_near / 330) * (ZZ > -500)
coast = coast * (1 - side) + side * np.minimum(200, 94 - ZZ)
# keep only one body for each island, no crumbs
lab, k = ndi.label(coast > 0); size = ndi.sum_labels(np.ones_like(lab), lab, np.arange(k + 1))
coast = np.where((coast > 0) & (size[lab] < 60), -4, coast)
land = coast > 0
coast = (ndi.distance_transform_edt(land) - ndi.distance_transform_edt(~land)) * STEP * .75 + coast * .25
coast = ndi.gaussian_filter(coast, 1.1)

# ------------------------------------------------------------------ land
def hump(x, z, a, b, turn=0):
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn)); u, v = XX - x, ZZ - z
    return np.exp(-((u * c + v * s) / a) ** 2 - ((-u * s + v * c) / b) ** 2)

LAKES = [dict(name='Lion Lake', x=-120, z=-5600, a=880, b=520, level=16.), dict(name='Mirror Lake', x=-3450, z=-7050, a=330, b=230, level=62.),
         dict(name='Lotus Tank', x=-1500, z=-3700, a=230, b=170, level=12.)]
hills = hump(-2500, -7700, 1500, 900, 25) * 430 + hump(-3900, -7600, 700, 900) * 170 + hump(-900, -8300, 900, 600) * 90 + hump(700, -7500, 700, 600) * 150 \
      + hump(-5500, -3000, 380, 800) * 95 + hump(-4300, 2500, 420, 420) * 105 + hump(3000, -5300, 900, 700) * 55 + hump(4900, 1300, 400, 350) * 45
for x, z, a, b, _ in ISLES[6:]: hills += hump(x, z, a * .7, b * .7) * (24 + 8 * math.sin(x))
hills *= 1 - .85 * hump(-900, -9550, 1000, 620)                          # South Haven lies on flat land
canyon = np.clip(hump(3500, -4700, 1500, 1050) * 1.5 + hump(3000, -5700, 900, 600), 0, 1)
wet = np.clip(hump(-3700, -4500, 1500, 900) * 1.35 + hump(-2600, -5000, 800, 700), 0, 1)
ridge = 1 - np.abs(n250 * .6 + n110 * .35 + n600 * .3)
broad = noise(1100, 7)
inland = smooth(coast / 420)
H = 1.2 + 5.5 * inland + smooth(coast / 1500) * (9 + 7 * broad) + inland * (3.2 * n250 + 1.3 * n110) * (1 - .8 * wet)
H += hills * smooth(coast / 260) * np.clip(.62 + .42 * ridge, .15, 1.3)
H += smooth(hills / 90) * (9 * n110 + 4 * n50 + 1.6 * n24) * smooth(coast / 200)
mesa = 60 * smooth((n600 * .55 + n250 * .5 - .12) / .16) + 36 * smooth((n250 * .5 + n110 * .45 - .45) / .14)
H += canyon * smooth(coast / 350) * (mesa + 2.5 * n50 + 14)
H = np.maximum(H, 1.0 + .012 * np.clip(coast, 0, 400))
sea = np.where(coast > -60, -.6 + coast * .115, -7.5 + (coast + 60) * .05); sea = np.maximum(sea, -24 + 1.5 * n250)
beach = smooth(coast / 70)
H = np.where(coast > 0, -.6 + (coast * .055) * (1 - beach) + (H + .6) * beach, sea)
flatn = [ndi.gaussian_filter(H, 7), ndi.gaussian_filter(H, 26)]
for l in LAKES:
    q = ((XX - l['x']) / l['a']) ** 2 + ((ZZ - l['z']) / l['b']) ** 2 + .16 * n250 + .07 * n110
    q = np.maximum(q, .93 * (((XX - l['x']) / l['a']) ** 2 + ((ZZ - l['z']) / l['b']) ** 2))       # the lake stays inside its box
    r = np.sqrt(np.clip(q, 0, 9))
    shore = l['level'] + np.clip((r - 1) * 30, -9, 2.5)
    w = smooth((1.75 - r) / .5)
    H = H * (1 - w) + w * np.where(r < 1.12, shore, np.maximum(H, l['level'] + 2.5))
    X, Z = np.where(q < 1.3 ** 2, XX, l['x']), np.where(q < 1.3 ** 2, ZZ, l['z'])
    l['box'] = (l['x'] - 1.12 * l['a'], l['z'] - 1.12 * l['b'], l['x'] + 1.12 * l['a'], l['z'] + 1.12 * l['b'])
    ins = (XX > l['box'][0]) & (XX < l['box'][2]) & (ZZ > l['box'][1]) & (ZZ < l['box'][3]) & (r > 1.12)
    H = np.where(ins, np.maximum(H, l['level'] + 1.2), H)

# ------------------------------------------------------------------ roads
KINDS = {'highway': (19, 2, 100, 0), 'avenue': (16, 2, 60, 4), 'street': (10, 1, 50, 3), 'coast': (12, 1, 60, 2),
         'hill': (8, 1, 40, 0), 'country': (8, 1, 65, 0), 'dirt': (6, 1, 35, 0)}
W, S_, E = (-900, -520), (0, -1150), (900, -520)
MAIN = [
 ('Sheru Coast Highway', 'highway', [W,(-1750,-640),(-2900,-500),(-4250,-350),(-4950,-1300),(-5350,-2450),(-5000,-3700),(-4350,-4700),(-4450,-5900),(-4850,-6900),(-4400,-7900),
   (-3500,-8850),(-2300,-9750),(-900,-9550),(300,-9100),(1350,-8600),(2600,-7800),(3700,-7800),(4180,-6950),(3900,-6000),(4350,-5250),(5150,-4300),(5150,-3450),(4450,-2600),(4250,-1650),(4250,-900),(3000,-720),(1800,-700),E]),
 ('Crown Expressway', 'highway', [S_,(60,-1750),(480,-3000),(1000,-4150),(1650,-5000),(1850,-6200),(1500,-7300),(1350,-8600)]),
 ('Granary Highway', 'highway', [(-5350,-2450),(-3900,-2750),(-2300,-2850),(-900,-2750),(480,-3000),(2300,-2850),(4450,-2600)]),
 ('Cape Road', 'coast', [(-2900,-500),(-2650,500),(-2850,1500),(-3500,2500),(-4150,2900),(-4250,2050),(-4950,1200),(-4850,300),(-4250,-350)]),
 ('Airport Loop', 'avenue', [(3000,-720),(2250,-50),(2500,1050),(3400,1750),(4500,1650),(5150,850),(5080,-250),(4250,-900)]),
 ('Lotus Avenue', 'avenue', [(640,-1150),(820,-1700),(1450,-2150),(2300,-2850)]),
 ('Rice Road', 'country', [(-2300,-2850),(-2950,-3800),(-2700,-5000),(-1950,-6000),(-900,-6500)]),
 ('Bullock Road', 'country', [(-4350,-4700),(-3500,-4500),(-2850,-4450),(-1400,-4500),(0,-4350),(1000,-4150)]),
 ('Lake Road', 'country', [(-1400,-4500),(-1500,-5500),(-900,-6500),(300,-6550),(1200,-6250),(1850,-6200)]),
 ('Temple Ascent', 'hill', [(-1950,-6000),(-2700,-6450),(-1950,-6850),(-2950,-7150),(-2050,-7500),(-2900,-7950),(-2400,-8500),(-3500,-8850)]),
 ('Forest Pass', 'country', [(-900,-6500),(-700,-7300),(-1250,-8000),(-800,-8800),(-900,-9550)]),
 ('Mirror Road', 'country', [(-4450,-5900),(-3850,-6350),(-3050,-6150),(-1950,-6000)]),
 ('Arch Road', 'country', [(1650,-5000),(2500,-4700),(3300,-4450),(4200,-4500),(5150,-4300)]),
 ('Canyon Drive', 'country', [(2300,-2850),(2550,-3700),(2500,-4700),(2950,-5500),(3900,-6000)]),
 ('Red Trail', 'dirt', [(2550,-3700),(3300,-3500),(4100,-3750),(4200,-4500)]),
 ('Garrison Road', 'country', [(1850,-6200),(2500,-6450),(3150,-6450),(4180,-6950)]),
 ('Marina Bridge', 'avenue', [(5080,-250),(5650,-420),(6300,-330),(6390,500),(6330,1350),(5750,1250),(5150,850)]),
 ('Moonlight Causeway', 'coast', [(3700,-7800),(4150,-8600),(4640,-9330),(4900,-10000),(4950,-10500)]),
 ('Parrot Keys Causeway', 'coast', [(4950,-10500),(4300,-10620),(3500,-10700),(2350,-10420),(1350,-9950),(850,-9450),(300,-9100)]),
 ('Coconut Trail', 'dirt', [(-2650,500),(-2330,330),(-2080,-20),(-1800,-330),(-1750,-640)]),
 ('Dock Road', 'avenue', [(4250,-1700),(4640,-1640),(4800,-1350),(4640,-1080),(4250,-1050)]),
 ('Terminal Road', 'avenue', [(2250,-50),(2800,85),(3750,100),(4550,70),(5080,-250)]),
 ('Fern Trail', 'dirt', [(-3850,-6350),(-4000,-7100),(-3500,-7500),(-2950,-7150)]),
]
#        name            x     z     rx   rz  gap turn  ring      mix of building styles: house shops flats tower ware hut office
TOWNS = [('Crown City', 480,-3000,1650,1080,215, 12,'avenue',(0,.25,.35,.2,0,0,.2)), ('Palm Suburbs',-2550,-1500,1050,620,150,-18,'street',(.8,.1,.1,0,0,0,0)),
 ('Mango Colony',-4150,-1900,620,560,150,14,'street',(.5,.2,.3,0,0,0,0)), ('Fishing Coast',-3600,900,560,640,150,32,'street',(.45,.25,0,0,0,.3,0)),
 ('Port District',3350,-1750,680,560,205,3,'avenue',(0,.1,.1,0,.8,0,0)), ('Paddy Village',-3600,-3900,330,260,120,22,'street',(.35,.15,0,0,0,.5,0)),
 ('Canal Village',-2750,-5150,330,270,120,-12,'street',(.35,.15,0,0,0,.5,0)), ('Windmill Village',-4250,-5400,290,260,120,8,'street',(.35,.15,0,0,0,.5,0)),
 ('Lake Town',250,-6800,460,270,130,5,'street',(.6,.3,.1,0,0,0,0)), ('Canyon Town',3650,-4550,470,320,140,-8,'street',(.6,.3,0,0,.1,0,0)),
 ('Army Base',3150,-7050,520,380,170,10,'street',(0,0,.2,0,.7,0,.1)), ('South Haven',-950,-9450,560,300,140,6,'street',(.55,.3,.15,0,0,0,0)),
 ('Marina Island',6380,510,125,900,190,3,'street',(0,.2,.5,.2,0,0,.1)), ('Moonlight Island',5000,-10450,560,420,150,-15,'street',(.5,.3,.2,0,0,0,0)),
 ('Hill Station',-1250,-8000,270,240,115,20,'street',(.7,.3,0,0,0,0,0)), ('Airport Town',2700,1250,330,300,150,0,'street',(.2,.3,.3,0,.2,0,0))]
RUNWAYS = [dict(name='Sheru International', x=3750, z=560, wide=2000, deep=66), dict(name='Base strip', x=2750, z=-7300+150, wide=0, deep=0)][:1]
AIRPORT = box(2620, 130, 4880, 700)

flatmask = np.zeros_like(H)
cs = STEP * 4                                                           # dry land, 45 m from the water
DRY = unary_union([box(xs[i] - cs / 2, zs[j] - cs / 2, xs[i] + cs / 2, zs[j] + cs / 2) for j, i in zip(*np.where(coast[::4, ::4] > 45)) for j, i in [(j * 4, i * 4)]])
lines = [(n, k, curve(p)) for n, k, p in MAIN]
GATE = [Point(p) for p in ((-900, -520), (0, -1150), (900, -520), (640, -1150))]
for i, (n, k, l) in enumerate(lines):                                   # every end meets another road exactly
    c = list(l.coords)
    for e in (0, -1):
        p = Point(c[e])
        if min(g.distance(p) for g in GATE) < 2: continue
        o = min((w for j, (_, _, w) in enumerate(lines) if j != i), key=lambda w: w.distance(p)); d = o.distance(p)
        assert d < 90, (n, c[e], d)
        q = o.interpolate(o.project(p)); a = np.array(c[1 if e == 0 else -2]); v = np.array(q.coords[0]) - a; v = v / np.linalg.norm(v)
        f = tuple(np.array(q.coords[0]) + v * .6)
        c = [f] + c[1:] if e == 0 else c[:-1] + [f]
    lines[i] = (n, k, LineString(c))
for name, x, z, rx, rz, gap, turn, ring, mix in TOWNS:
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    ph = rng.uniform(0, 6, 4)
    blob = curve([(x + rx * r * math.cos(t), z + rz * r * math.sin(t)) for t in np.linspace(0, math.tau, 25)[:-1]
                  for r in [1 + .10 * math.sin(2 * t + ph[0]) + .07 * math.sin(3 * t + ph[1]) + .03 * math.sin(5 * t + ph[2])]] +
                 [(x + rx * r0, z) for r0 in [1 + .10 * math.sin(ph[0]) + .07 * math.sin(ph[1]) + .03 * math.sin(ph[2])]], ring=True)
    area = Polygon(blob.coords).buffer(0)
    lines.append((name + ' Ring', ring, LineString(blob.coords)))
    if unary_union([w for _, _, w in lines[:len(MAIN)]]).distance(lines[-1][2]) > 1:      # nothing leads there yet: two or three roads do
        got = []
        for a in np.arange(0, math.tau, .13):
            ray = LineString([(x, z), (x + 4000 * math.cos(a), z + 4000 * math.sin(a))]); o = ray.intersection(lines[-1][2])
            if o.is_empty: continue
            o = max(getattr(o, 'geoms', [o]), key=lambda w: w.distance(Point(x, z)))
            m = min((w for _, _, w in lines[:len(MAIN)]), key=lambda w: w.distance(o)); t = m.interpolate(m.project(o)); l = LineString([o, t])
            if at(coast, *np.array([l.interpolate(f, normalized=True).coords[0] for f in np.linspace(0, 1, 40)]).T).min() > 25 and not Polygon(blob.coords).buffer(-5).intersects(l): got.append((l.length, l))
        used = []
        for d, l in sorted(got, key=lambda t: t[0]):
            if len(used) == 3 or used and d > 1500 or any(l.distance(o) < 1.1 * min(rx, rz) for o in used): continue
            used.append(l); a, b = np.array(l.coords); v = (b - a) / d; n_ = np.array([-v[1], v[0]])
            lines.append((name + ' Road', 'avenue' if ring == 'avenue' else 'country', curve([a - v * 3, a + (b - a) * .35 + n_ * min(40, d * .07), a + (b - a) * .7 - n_ * min(25, d * .04), b + v * .6])))
    R = max(rx, rz) * 1.4
    for way in (0, 1):
        g = gap * (1 if way else 1.35)
        names = [('Street', 'Lane', 'Row', 'Walk')[way * 2 + (i % 2)] for i in range(99)]
        for i, o in enumerate(np.arange(-R + rng.uniform(.3, .7) * g, R, g)):
            t = np.arange(-R, R + 1, 25)
            u, v = (t, np.full_like(t, o)) if way else (np.full_like(t, o), t)
            bend = min(60, gap * .3)
            u, v = u + bend * np.sin(v / (R * .5) + ph[1]) + .3 * bend * np.sin(v / 130 + i * .4), v + bend * np.sin(u / (R * .55) + ph[2]) + .3 * bend * np.sin(u / 150 + i * .3)
            l = LineString(np.c_[x + u * c - v * s, z + u * s + v * c]).intersection(area)
            for q in getattr(l, 'geoms', [l]):
                if q.length > 110:
                    kind = 'avenue' if name in ('Crown City',) and i % 3 == 1 else 'street'
                    lines.append((f'{name.split()[0]} {names[i]} {i + 1}', kind, q))

def network():
    main = [l for _, _, l in lines[:len(MAIN)]]
    G = nx.MultiGraph()
    keep = []
    solid = unary_union([l.buffer(46, cap_style=2) for l in main])
    for i, (n, k, l) in enumerate(lines):
        if i >= len(MAIN) and not n.endswith(' Road'):                                              # side streets do not run beside a main road
            parts = l.difference(AIRPORT.buffer(60)).intersection(DRY); cut = []
            for q in getattr(parts, 'geoms', [parts]):
                near = q.intersection(solid)
                bad = [w.buffer(.5) for w in getattr(near, 'geoms', [near]) if w.length > 150]
                q = q.difference(unary_union(bad)) if bad else q
                cut += [w for w in getattr(q, 'geoms', [q]) if w.length > 60]
            # an end that lost its ring reaches for the main road beside it
            for q in cut:
                c = list(q.coords)
                for e in (0, -1):
                    p = Point(c[e]); r = min(main, key=lambda w: w.distance(p)); d = r.distance(p)
                    if .01 < d < 75: 
                        t = r.interpolate(r.project(p)); f = (t.x + (t.x - p.x) / d * .5, t.y + (t.y - p.y) / d * .5)
                        c = [f] + c if e == 0 else c + [f]
                keep.append((n, k, LineString(c)))
        else: keep.append((n, k, l))
    cuts = [{0., l.length} for _, _, l in keep]
    tree = sh.STRtree([l for _, _, l in keep])
    for a, b in tree.query([l for _, _, l in keep], predicate='intersects').T:
        if a >= b: continue
        c = keep[a][2].intersection(keep[b][2])
        for p in getattr(c, 'geoms', [c]):
            p = p.centroid if p.geom_type != 'Point' else p
            if p.is_empty: continue
            cuts[a].add(keep[a][2].project(p)); cuts[b].add(keep[b][2].project(p))
    ids, pos, edges = {}, [], []
    def node(p):
        q = (round(p[0] / 1.5), round(p[1] / 1.5))
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                if (q[0] + dx, q[1] + dz) in ids: return ids[q[0] + dx, q[1] + dz]
        ids[q] = len(pos); pos.append(np.array(p, float)); return ids[q]
    for (n, k, l), c in zip(keep, cuts):
        o = sorted(c); o = [o[0]] + [v for u, v in zip(o, o[1:]) if v - u > .8]
        for u, v in zip(o, o[1:]):
            q = np.array(substring(l, u, v).coords)
            edges.append([node(q[0]), node(q[-1]), n, k, q])
    # join junctions that lie too close together: the smaller street gives way
    fixed = {node(p): i for p, i in ((W, 7), (S_, 5), (E, 6), ((640, -1150), 25))}
    order = ['dirt', 'street', 'hill', 'country', 'coast', 'avenue', 'highway']
    parent = list(range(len(pos)))
    def find(i):
        while parent[i] != i: i = parent[i]
        return i
    rank = {}
    for a, b, n, k, q in edges:
        for e in (a, b): rank[e] = max(rank.get(e, 0), order.index(k))
    for f in fixed: rank[f] = 99
    from scipy.spatial import cKDTree
    P = np.array(pos)
    pairs = sorted(cKDTree(P).query_pairs(44), key=lambda p: np.linalg.norm(P[p[0]] - P[p[1]]))
    for a, b in pairs:
        a, b = find(a), find(b)
        if a == b or np.linalg.norm(P[a] - P[b]) > 44: continue
        if rank.get(a, 0) < rank.get(b, 0): a, b = b, a
        if b in fixed: continue
        parent[b] = a
    done, seen = [], {}
    for a, b, n, k, q in edges:
        A, B = find(a), find(b)
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
        if A == B and L[-1] < 500: continue
        for new, old, s in ((A, a, L), (B, b, L[-1] - L)):
            q = q + (P[new] - P[old]) * np.clip(1 - s / min(120, L[-1] * .5), 0, 1)[:, None]
        q[0], q[-1] = P[A], P[B]
        key = (min(A, B), max(A, B)); mid = q[len(q) // 2]
        if any(np.linalg.norm(mid - m2) < 40 for m2 in seen.get(key, [])): continue
        seen.setdefault(key, []).append(mid)
        done.append([A, B, n, k, q])
    # loose ends of small streets are taken away until every road leads on
    for _ in range(6):
        deg = {}
        for e in done:
            deg[e[0]] = deg.get(e[0], 0) + 1; deg[e[1]] = deg.get(e[1], 0) + 1
        ok = [e for e in done if not any(deg[v] == 1 and v not in fixed for v in e[:2])]
        if len(ok) == len(done): break
        done = ok
    g = nx.Graph((e[0], e[1]) for e in done); g.add_edges_from((f, -1) for f in fixed if f in g)
    big = max(nx.connected_components(g), key=len)
    return P, [e for e in done if e[0] in big], {f: i for f, i in fixed.items()}

P, edges, fixed = network()
print('edges', len(edges), 'km', round(sum(LineString(e[4]).length for e in edges) / 1000, 1), 'gates', [f in {v for e in edges for v in e[:2]} for f in fixed])

# towns lie on calm land
wet_level = -.6
for name, x, z, rx, rz, *_ in TOWNS:
    q = np.sqrt(((XX - x) / rx) ** 2 + ((ZZ - z) / rz) ** 2); high = min(112., float(at(flatn[1], [x], [z])[0])); soft = .75 if high > 45 or name in ('South Haven', 'Lake Town') else .4
    t = smooth((1.12 + soft - q) / soft); goal = high + np.clip((flatn[1] - high) * (.3 if soft > .5 or name in ('Canyon Town', 'Army Base') else .7), -.035 * rx, .035 * rx)
    H = np.where(coast > 0, H * (1 - t) + t * np.maximum(goal, np.minimum(H, 2.2)), H); flatmask = np.maximum(flatmask, smooth((1.3 - q) / .25))
ap = np.maximum(np.maximum(2560 - XX, XX - 4940), np.maximum(100 - ZZ, ZZ - 760)); apm = smooth(1 - ap / 220)
H = H * (1 - apm) + apm * 7.
# beside the city
near = smooth(1 - city_near / 260) * (ZZ <= 94)
H = H * (1 - near) + near * .1
seabed = np.where(ZZ < 116, -.06 - (np.clip(ZZ, 94, 116) - 94) / 22 * 2.54, np.maximum(-7.5, -2.6 - (ZZ - 116) / 59 * 4.9))
nb = smooth(1 - city_near / 200) * (ZZ > 94)
H = H * (1 - nb) + nb * seabed

# ------------------------------------------------------------------ road heights: one smooth net with shared junctions
base = ndi.gaussian_filter(H, 2.5)
idx, rows, coords = {v: i for i, v in enumerate(sorted({v for e in edges for v in e[:2]}))}, [], []
n = len(idx); chains = []
for a, b, name, k, q in edges:
    l = LineString(q); c = max(2, int(round(l.length / 16)) + 1)
    pts = np.array([l.interpolate(t).coords[0] for t in np.linspace(0, l.length, c)])
    chain = [idx[a]] + list(range(n, n + c - 2)) + [idx[b]]; n += c - 2
    chains.append((chain, pts, l.length / (c - 1)))
XY = np.zeros((n, 2))
for ch, pts, _ in chains: XY[ch] = pts
ground = at(base, XY[:, 0], XY[:, 1]); raw = at(H, XY[:, 0], XY[:, 1]); cd = at(coast, XY[:, 0], XY[:, 1])
over = (cd < 6) & (raw < .9)
want = np.where(over, 5.5, np.maximum(ground + .4, 1.6)); weight = np.where(over, .25, 1.)
gates = {idx[f]: 0. for f in fixed if f in idx}
stiff = np.zeros(n)
def solve(wt, lam):
    r, c, v = [], [], []; diag = wt.copy(); rhs = wt * want
    for g_, y in gates.items(): diag[g_] += 1e6; rhs[g_] = 1e6 * y
    for (ch, _, d), l in zip(chains, lam):
        for a, b in zip(ch, ch[1:]): r += [a, b, a, b]; c += [a, b, b, a]; v += [l * .6, l * .6, -l * .6, -l * .6]
        for a, b, e in zip(ch, ch[1:], ch[2:]):
            for i, u in ((a, 1), (b, -2), (e, 1)):
                for j, w in ((a, 1), (b, -2), (e, 1)): r.append(i); c.append(j); v.append(l * 40 * u * w)
    A = coo_matrix((v, (r, c)), shape=(n, n)).tocsr() + coo_matrix((diag, (range(n), range(n))), shape=(n, n)).tocsr()
    return spsolve(A.tocsc(), rhs)
lam = np.array([{'highway': 14., 'avenue': 5., 'hill': 1.}.get(e[3], 3.) for e in edges]); limit = np.array([{'highway': .055, 'hill': .1, 'dirt': .11}.get(e[3], .08) for e in edges])
for turn in range(24):
    Y = solve(weight, lam)
    steep = np.array([max(abs(Y[a] - Y[b]) / d for a, b in zip(ch, ch[1:])) for ch, _, d in chains])
    bad = steep > limit
    if not bad.any(): break
    lam[bad] = np.minimum(lam[bad] * 1.8, 6e3)
side = [n in range(len(steep)) and steep[n] > limit[n] * 1.15 and edges[n][3] == 'street' and not edges[n][2].endswith(('Ring', 'Road')) for n in range(len(steep))]
print('streets too steep, left out', sum(side), [(e[2], [int(v) for v in e[4][len(e[4]) // 2]], round(float(s), 2)) for e, s, l, o in zip(edges, steep, limit, side) if s > l * 1.1 and not o])
gone = [v for e, o in zip(edges, side) if o for v in e[:2]]
edges, chains = [e for e, o in zip(edges, side) if not o], [c for c, o in zip(chains, side) if not o]
print('grade', round(float(steep.max()), 3), 'too steep', int(bad.sum()), 'turns', turn)

# ------------------------------------------------------------------ press the roads into the land
near_d, near_y, press = np.full(H.shape, 1e9, 'f4'), np.zeros(H.shape, 'f4'), H.copy()
roads, junctions, jid = [], [], {}
def world_id(v):
    if v in fixed: return fixed[v]
    if v not in jid: jid[v] = len(CITY['junctions']) + len(jid)
    return jid[v]
deg = {}
for e in edges:
    for v in e[:2]: deg.setdefault(v, []).append(e[3])
samples = []
for (a, b, name, k, q), (ch, pts, d) in zip(edges, chains):
    w, lanes, speed, pave = KINDS[k]
    y = Y[ch]; wet_part = over[ch]
    bridge = bool(wet_part.sum() * d > 24)
    roads.append(dict(id=len(CITY['roads']) + len(roads), name=name, kind=k, a=world_id(a), b=world_id(b), width=w, lanes=lanes, speed=speed, pavement=pave,
                      bridge=bridge, exists=False, length=round(float((len(ch) - 1) * d), 2), points=[round(float(v), 2) for p, h in zip(pts, y) for v in (p[0], h, p[1])]))
    fine = max(2, int(d / 4))
    for i in range(len(ch) - 1):
        for t in range(fine):
            f = t / fine; g_ = 0
            if over[ch[i]] and over[ch[i + 1]]: continue
            samples.append((*(pts[i] * (1 - f) + pts[i + 1] * f), y[i] * (1 - f) + y[i + 1] * f, w / 2 + pave))
for v, i in sorted(jid.items(), key=lambda t: t[1]):
    kinds = deg[v]; big = max(KINDS[k][0] / 2 + KINDS[k][3] for k in kinds)
    junctions.append(dict(id=i, at=[round(float(P[v][0]), 2), round(float(Y[idx[v]]), 2), round(float(P[v][1]), 2)], arms=len(kinds),
                          kind='merge' if len(kinds) < 3 else 'signal' if any(k in ('highway', 'avenue') for k in kinds) else 'stop', size=round(big + 3.5 if len(kinds) > 2 else 8, 1)))
from scipy.spatial import cKDTree
SA = np.array(samples)
ii = np.where(ndi.binary_dilation(ndi.binary_dilation(np.zeros(H.shape, bool)), iterations=1))
mk = np.zeros(H.shape, bool); mk[np.clip(((SA[:, 1] - Z0) / STEP).round().astype(int), 0, NZ - 1), np.clip(((SA[:, 0] - X0) / STEP).round().astype(int), 0, NX - 1)] = True
reach = ndi.distance_transform_edt(~mk) * STEP < 90
zi, xi = np.where(reach); tree = cKDTree(SA[:, :2])
D, I = tree.query(np.c_[xs[xi], zs[zi]], k=6, workers=-1)
edge = D - SA[I, 3]                                                   # metres beside the paved width
flat_y = np.where(edge < 12, SA[I, 2] - .35, np.inf).min(1)           # where two roads are near, the land stays under both
j = edge.argmin(1); e1, y1 = edge[np.arange(len(j)), j], SA[I[np.arange(len(j)), j], 2] - .35
t = smooth((e1 - 12) / 60)
h0 = H[zi, xi]
H[zi, xi] = np.where(np.isfinite(flat_y), flat_y, y1 * (1 - t) + h0 * t)
road_edge = np.full(H.shape, 1e3, 'f4'); road_edge[zi, xi] = e1

np.savez_compressed('/tmp/work/island_stage.npz', H=H.astype('f4'), coast=coast.astype('f4'), canyon=canyon.astype('f4'), wet=wet.astype('f4'), hills=hills.astype('f4'), road_edge=road_edge, flatmask=flatmask.astype('f4'), city=city_near.astype('f4'), apm=apm.astype('f4'), n110=n110, n50=n50, n600=n600, n250=n250)
json.dump(dict(roads=roads, junctions=junctions, lakes=[{k: v for k, v in l.items()} for l in LAKES], towns=[dict(name=t[0], x=t[1], z=t[2], rx=t[3], rz=t[4], mix=t[8]) for t in TOWNS]), open('/tmp/work/island_stage.json', 'w'))
print('land km2', round(float((coast > 0).sum() * 64 / 1e6), 1), 'height', H.max(), 'junctions', len(junctions), 'bridges km', sum(r['length'] for r in roads if r['bridge']) / 1000)
