"""Second half of the island: places for the special buildings, the houses of the towns, ground kinds, and all files for the game.
Run plan_island.py first. Sizes of the buildings: Tools/island/buildings.json (name: [wide, deep])."""
import gzip, json, math, struct
from pathlib import Path
from fit_place_pads import fit_pads
import numpy as np
from scipy import ndimage as ndi
from PIL import Image, ImageDraw
import sys
ROOT = Path(__file__).resolve().parents[2]; OUT = ROOT / 'Game/Assets/Resources/City'
X0, Z0, STEP, NX, NZ = -7000., -12000., 8., 1751, 2126
D = np.load('/tmp/work/island_stage.npz'); H = D['H'].copy(); coast = D['coast']; edge = D['road_edge']; flat = D['flatmask']
S = json.load(open('/tmp/work/island_stage.json')); CITY = json.loads((OUT / 'city.json').read_text())
sizes = json.load(open(ROOT / 'Tools/island/buildings.json')); TOWNS = S['towns']; LAKES = S['lakes']
rng = np.random.default_rng(77)
xs, zs = X0 + STEP * np.arange(NX), Z0 + STEP * np.arange(NZ); XX, ZZ = np.meshgrid(xs, zs)
def at(f, x, z): return ndi.map_coordinates(f, [(np.asarray(z) - Z0) / STEP, (np.asarray(x) - X0) / STEP], order=1, mode='nearest')
def smooth(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)

# ---- what is taken, 2 m to the pixel
R = 2.; OX, OZ = int(14000 / R), int(17000 / R)
im = Image.new('L', (OX, OZ)); pen = ImageDraw.Draw(im)
def px(x, z): return (x - X0) / R, (z - Z0) / R
for r in S['roads'] + CITY['roads']:
    p = [px(x, z) for x, z in zip(r['points'][::3], r['points'][2::3])]; w = r['width'] / 2 + r['pavement'] + 2.5
    pen.line(p, 1, int(round(2 * w / R)), joint='curve')
for j in S['junctions']: x, z = px(j['at'][0], j['at'][2]); q = (j['size'] + 3) / R; pen.ellipse((x - q, z - q, x + q, z + q), 1)
pen.rectangle([*px(-960, -1208), *px(960, 448)], 1)
RUN = dict(x=3750, z=560, wide=2000, deep=66); APRON = (2740, 222, 4760, 640)
pen.rectangle([*px(2700, 500), *px(4800, 640)], 1)
busy = np.array(im) > 0; del im
for l in LAKES:
    b = l['box']; k = (XX > b[0]) & (XX < b[2]) & (ZZ > b[1]) & (ZZ < b[3]) & (H < l['level'] + 1); l['wet'] = k
lake = np.zeros(H.shape, bool)
for l in LAKES: lake |= l['wet']
lake_d = ndi.distance_transform_edt(~lake) * STEP; shore = np.minimum(coast, lake_d)
def cells(x, z, yaw, w, d, gap=0., step=1.6):
    a = math.radians(yaw); f = np.array([math.sin(a), math.cos(a)]); r = np.array([f[1], -f[0]])
    u = np.linspace(-w / 2 - gap, w / 2 + gap, max(2, int((w + 2 * gap) / step) + 1)); v = np.linspace(-d / 2 - gap, d / 2 + gap, max(2, int((d + 2 * gap) / step) + 1))
    U, V = np.meshgrid(u, v); return x + U.ravel() * r[0] + V.ravel() * f[0], z + U.ravel() * r[1] + V.ravel() * f[1]
def cell_ids(X, Z): return np.clip(((Z - Z0) / R).astype(int), 0, OZ - 1), np.clip(((X - X0) / R).astype(int), 0, OX - 1)
def free(x, z, yaw, w, d, gap, dry=12., high=5.):
    X, Z = cells(x, z, yaw, w, d, gap, 4. if w > 30 else 2.)
    if busy[cell_ids(X, Z)].any(): return False
    if at(shore, X, Z).min() < dry: return False
    y = at(H, X, Z); return y.max() - y.min() < high
def take(x, z, yaw, w, d, gap=0.): busy[cell_ids(*cells(x, z, yaw, w, d, gap))] = True

# ---- places beside the roads: x, z, direction to the road, half width, height, town, road
front = []
town_xy = np.array([[t['x'], t['z'], t['rx'], t['rz']] for t in TOWNS])
def town_of(x, z):
    q = np.sqrt(((x - town_xy[:, 0]) / town_xy[:, 2]) ** 2 + ((z - town_xy[:, 1]) / town_xy[:, 3]) ** 2); i = int(q.argmin()); return i if q[i] < 1.22 else -1
for i, r in enumerate(S['roads']):
    p = np.array(r['points']).reshape(-1, 3)
    if r['bridge'] and r['kind'] in ('coast',): pass
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p[:, [0, 2]], axis=0), axis=1))]
    for s in np.arange(10, L[-1] - 8, 12.):
        q = [np.interp(s, L, p[:, k]) for k in range(3)]; e = [np.interp(min(s + 3, L[-1]), L, p[:, k]) - np.interp(s - 3, L, p[:, k]) for k in (0, 2)]
        n = math.hypot(*e); e = (e[0] / n, e[1] / n)
        for side in (1, -1): front.append((q[0], q[2], q[1], e[1] * side, -e[0] * side, r['width'] / 2 + r['pavement'], i))
front = np.array(front); fy = np.degrees(np.arctan2(-front[:, 3], -front[:, 4]))      # the building looks back at the road
kindof = np.array([r['kind'] for r in S['roads']])[front[:, 6].astype(int)]; nameof = np.array([r['name'] for r in S['roads']])[front[:, 6].astype(int)]
sites, by = [], {}
def pad(x, z, yaw, w, d, y):
    """Flat ground for one building, softly joined to the land. The roads keep theirs."""
    a = math.radians(yaw); reach = max(w, d) * .75 + 60
    zi, xi = np.where((np.abs(XX - x) < reach) & (np.abs(ZZ - z) < reach)) if False else np.mgrid[max(0, int((z - reach - Z0) / STEP)):min(NZ, int((z + reach - Z0) / STEP) + 1), max(0, int((x - reach - X0) / STEP)):min(NX, int((x + reach - X0) / STEP) + 1)].reshape(2, -1)
    dx, dz = xs[xi] - x, zs[zi] - z; u = np.abs(dx * math.cos(a) - dz * math.sin(a)) - w / 2 - 10; v = np.abs(dx * math.sin(a) + dz * math.cos(a)) - d / 2 - 10
    o = np.maximum(u, v); t = smooth(1 - o / 34) * smooth((edge[zi, xi] - 9) / 5) * (coast[zi, xi] > 8) * ~lake[zi, xi]
    H[zi, xi] = H[zi, xi] * (1 - t) + t * y
def put(name, x, z, yaw, y, w, d, flatten=True):
    take(x, z, yaw, w, d, 5)
    if flatten: pad(x, z, yaw, w, d, y)
    sites.append(dict(name=name, x=round(float(x), 2), y=round(float(y), 2), z=round(float(z), 2), turn=round(float(yaw) % 360, 1), wide=w, deep=d)); by[name] = (x, z)
def beside(name, near, radius, extra=None, back=5., high=9., dry=14., apart=45., closest=False, spread=True):
    w, d = sizes[name]; pre = name.split('_')[0]
    for grow in (1, 1.5, 2.3, 4):
        c = near(front[:, 0], front[:, 1]) if callable(near) else np.hypot((front[:, 0] - near[0]), front[:, 1] - near[1]) / radius
        ok = (c < grow) & ~np.isin(kindof, ['highway'] if w < 60 else [])
        if extra is not None: ok &= extra(front[:, 0], front[:, 1])
        o = np.where(ok)[0]; o = o[np.argsort(c[o])] if closest else rng.permutation(o)
        for i in o[:6000]:
            off = front[i, 5] + back + d / 2; x, z = front[i, 0] + front[i, 3] * off, front[i, 1] + front[i, 4] * off
            if spread and any(math.hypot(x - u, z - v) < apart * (1 if grow < 2 else .5) + w / 2 for n, (u, v) in by.items() if n.split('_')[0] == pre): continue
            if free(x, z, fy[i], w, d, 4, dry, high): put(name, x, z, fy[i], front[i, 2] - .25, w, d); return True
    print('NO PLACE', name); return False
T = {t['name']: t for t in TOWNS}
def town(*names, grow=1.12):
    def f(x, z): return np.min([np.hypot((x - T[n]['x']) / T[n]['rx'], (z - T[n]['z']) / T[n]['rz']) / grow for n in names], 0)
    return f
LION, MIRROR = LAKES[0], LAKES[1]
def by_lake(l, m=70): return lambda x, z: at(np.where(l['wet'], 0, ndi.distance_transform_edt(~l['wet']) * STEP), x, z) < m
def own(name, x, z, yaw, w=None, d=None, y=None): w0, d0 = sizes[name]; put(name, x, z, yaw, float(at(H, [x], [z])[0]) if y is None else y, w0, d0)
def shore_spot(name, x, z, away, field, reach=700, off=None):
    """The free place at the water that lies nearest to (x, z). Its back looks to the water, or its front with away=False."""
    w, d = sizes[name]; off = d / 2 + 16 if off is None else off; gz, gx = np.gradient(ndi.gaussian_filter(field, 3), STEP)
    zi, xi = np.where((np.hypot(XX - x, ZZ - z) < reach) & (np.abs(field - off) < 6)); o = np.argsort(np.hypot(xs[xi] - x, zs[zi] - z))
    for i in o:
        u, v = gx[zi[i], xi[i]], gz[zi[i], xi[i]]; yaw = math.degrees(math.atan2(u, v)) + (0 if away else 180); px_, pz = xs[xi[i]], zs[zi[i]]
        if free(px_, pz, yaw, w, d, 3, 5, 14): own(name, px_, pz, yaw); return
    print('NO SHORE', name)

# by hand first
put('mark_lion_statue', 0, -500, 180, 0, *sizes['mark_lion_statue'], flatten=False)
AY = 7.
own('airport_terminal', 3750, 100 + 12 + 34 + 34, 180, y=AY); own('mark_airport_tower', 3560, 172, 180, y=AY); own('airport_private_hangar', 4330, 175, 0, y=AY)
for n, x in (('airport_cargo', 4240), ('airport_fire_station', 3470), ('airport_flight_school', 4420), ('airport_vip_lounge', 3950)): own(n, x, 172 if x != 4240 else 178, 180, y=AY)
beside('airport_metro_stop', (3750, 60), 500, closest=True)
shore_spot('mark_lighthouse', -4700, 3500, True, coast, 1500, 42)
shore_spot('lake_dam_bay', 600, -5300, True, lake_d); shore_spot('lake_island_lodge', -900, -5250, False, lake_d); shore_spot('lake_boat_club', -300, -6150, False, lake_d)
shore_spot('lake_fishing_cabin', -3300, -7250, False, lake_d); shore_spot('port_gantry', 5000, -1350, True, coast, 1200, 30); shore_spot('coast_boatyard', -2300, 900, True, coast, 1200)
shore_spot('coast_surf_club', -2100, 500, False, coast, 1200); shore_spot('marina_yacht_club', 6250, 300, True, coast, 900); shore_spot('sea_gate_market', 1300, 180, True, coast, 1200, 50)
shore_spot('palm_beach_hotel', -1250, 130, False, coast, 1200, 60)
beside('mark_rock_arch', (3300, -4150), 700, high=30, closest=True); beside('mark_gopuram', (-2300, -6250), 700, high=16, closest=True)
beside('mark_radar', (3100, -7400), 900, high=16); beside('hills_falls_bridge', (-1100, -7300), 700, high=20); beside('mark_crown_tower', (480, -2900), 700, closest=True, back=9)
beside('capital_stadium', town('Crown City', grow=1.35), 1, back=14, high=25); beside('crown_station', town('Crown City'), 1, back=8)
beside('crown_arcade', town('Crown City'), 1); beside('port_power', town('Port District'), 1); beside('lake_camp', (-1300, -5400), 900)
AREA = dict(palm=('Palm Suburbs',), mango=('Mango Colony',), bazaar=('Mango Colony', 'Crown City', 'Fishing Coast'), marina=('Marina Island', 'Moonlight Island'), crown=('Crown City',), capital=('Crown City',),
            canyon=('Canyon Town',), rice=('Paddy Village', 'Canal Village', 'Windmill Village'), port=('Port District',), lake=('Lake Town',), airport=('Airport Town',), coast=('Fishing Coast',), base=('Army Base',), hills=('Hill Station',), sea=('Fishing Coast',))
for name in sorted((n for n in sizes if n not in by), key=lambda n: -max(sizes[n])):
    a = AREA[name.split('_')[0]]; w = max(sizes[name]); beside(name, town(*a), 1, high=14 if a[0] in ('Hill Station',) else 9, apart=30 if w < 40 else 60)
print('sites', len(sites), 'of', len(sizes))

# ---- police stations: one in every larger town
stations = []
for t in TOWNS:
    c = np.hypot(front[:, 0] - t['x'], front[:, 1] - t['z']); 
    i = int(np.where(np.isin(kindof, ['highway']), 1e9, c).argmin()); o = front[i, 5] - 1.5
    stations.append(dict(id=len(CITY['stations']) + len(stations), district=t['name'], at=[round(float(front[i, 0] + front[i, 3] * o), 2), round(float(front[i, 2]), 2), round(float(front[i, 1] + front[i, 4] * o), 2)], turn=round(float(fy[i]) % 360, 1)))

# ---- houses
lots = []; HOUSE, SHOP, FLATS, TOWER, WARE, HUT, OFFICE = range(7)
def size(style, core):
    u = rng.uniform
    return [(u(9, 14), u(9, 13), u(4.5, 8)), (u(8, 16), u(10, 15), u(4.2, 11)), (u(16, 26), u(13, 18), 3.2 * rng.integers(4, 9) + 1), (u(24, 36), u(24, 34), 3.4 * rng.integers(13, 26) * (.7 + 1.1 * core)),
            (u(24, 46), u(18, 30), u(7, 12)), (u(6, 9), u(5.5, 8), u(4, 5.5)), (u(20, 34), u(18, 26), 3.6 * rng.integers(5, 13))][style]
def lot(x, z, yaw, w, d, h, style):
    take(x, z, yaw, w, d, .6); lots.append((x, z, yaw % 360, w, d, h, style, int(rng.integers(8))))
for i, r in enumerate(S['roads']):
    if r['kind'] == 'highway': continue
    p = np.array(r['points']).reshape(-1, 3); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p[:, [0, 2]], axis=0), axis=1))]
    for side in (1, -1):
        s = 9.
        while s < L[-1] - 9:
            q = [np.interp(s, L, p[:, k]) for k in (0, 2)]; ti = town_of(*q)
            if ti < 0:
                # a lonely farm or hut now and then
                s += rng.uniform(60, 420) if r['kind'] in ('country', 'coast', 'dirt') else 1e9
                if s > L[-1] - 9: break
                q = [np.interp(s, L, p[:, k]) for k in (0, 2)]; mix = (.5, 0, 0, 0, 0, .5, 0); core = 0; far = rng.uniform(8, 26); lonely = True
                if town_of(*q) >= 0: continue
            else:
                t = TOWNS[ti]; mix = t['mix']; core = max(0, 1 - math.hypot((q[0] - t['x']) / t['rx'], (q[1] - t['z']) / t['rz'])); far = rng.uniform(1.2, 4.5); lonely = False
                if t['name'] == 'Crown City': mix = np.array([0, .3, .5, .02, 0, 0, .18]) * (1 - core) + np.array([0, .1, .14, .42, 0, 0, .34]) * core
            style = int(rng.choice(7, p=np.array(mix) / np.sum(mix))); w, d, h = size(style, core)
            if style == SHOP: far = 1.
            m = s + w / 2; put_ = False
            if m < L[-1] - 6:
                q = [np.interp(m, L, p[:, k]) for k in (0, 2)]; e = [np.interp(min(m + 4, L[-1]), L, p[:, k]) - np.interp(m - 4, L, p[:, k]) for k in (0, 2)]; n = math.hypot(*e)
                nx_, nz_ = e[1] / n * side, -e[0] / n * side; yaw = math.degrees(math.atan2(-nx_, -nz_)); o = r['width'] / 2 + r['pavement'] + 2.6 + far + d / 2; x, z = q[0] + nx_ * o, q[1] + nz_ * o
                if free(x, z, yaw, w, d, .3, 14, 3.5 if h < 20 else 5): lot(x, z, yaw, w, d, h, style); put_ = True
                if put_ and not lonely and style in (HOUSE, FLATS, SHOP, HUT, WARE) and rng.random() < .3:            # a second row behind the first
                    s2 = int(rng.choice([HOUSE, HUT] if style in (HOUSE, HUT) else [HOUSE, FLATS] if style != WARE else [WARE])); w2, d2, h2 = size(s2, 0); o2 = o + d / 2 + d2 / 2 + rng.uniform(5, 9); x, z = q[0] + nx_ * o2, q[1] + nz_ * o2
                    if free(x, z, yaw + 180, w2, d2, 1, 14, 3.5): lot(x, z, yaw + (180 if rng.random() < .3 else 0), w2, d2, h2, s2)
            s += (w + {HOUSE: rng.uniform(3, 9), SHOP: .5, FLATS: rng.uniform(3, 7), TOWER: rng.uniform(6, 14), WARE: rng.uniform(4, 10), HUT: rng.uniform(4, 14), OFFICE: rng.uniform(4, 8)}[style]) if put_ else 5
print('houses', len(lots), np.bincount([l[6] for l in lots], minlength=7))
(OUT / 'island_lots.bytes').write_bytes(struct.pack('<i', len(lots)) + b''.join(struct.pack('<6f2i', *l) for l in lots))

# ---- what the ground is made of
gz, gx = np.gradient(H, STEP); slope = np.hypot(gx, gz); n = D['n110'] * .6 + D['n50'] * .5
kind = np.zeros(H.shape, 'u1'); dryish = (D['n600'] * .7 + D['n250'] * .5) > .55; kind[dryish] = 1
wood = (D['hills'] + 22 * n > 62) | ((D['n600'] * .5 + D['n250'] * .7 + .3 * n) > 1.02); kind[wood] = 3
kind[(D['wet'] + .1 * n > .42)] = 6; kind[(D['wet'] + .1 * n > .42) & (n > .75)] = 0
marsh = (coast > 40) & (coast < 230) & (ZZ < -2500) & (XX < -4300) & (n > -.1) & (H < 5) & (D['hills'] < 30); kind[marsh] = 10
kind[D['canyon'] + .09 * n > .33] = 2; kind[(D['canyon'] > .3) & (slope > .55)] = 4
kind[(slope > .72) & (kind != 2)] = 4; kind[(D['hills'] > 260) & (slope > .5)] = 4
kind[(D['flatmask'] + .12 * n > .55)] = 7
suburb = np.zeros(H.shape, bool)
for t in TOWNS:
    if t['mix'][0] + t['mix'][5] > .5: suburb |= np.hypot((XX - t['x']) / t['rx'], (ZZ - t['z']) / t['rz']) < 1.5
kind[(kind == 7) & suburb & (n > -.25)] = 0; kind[(kind == 7) & suburb] = 1
kind[(coast > 0) & (coast < 46 + 14 * n) & (H < 4.5) & (slope < .5)] = 5
kind[(lake_d < 14) & (slope < .5)] = 5
kind[lake] = 8; kind[(XX > APRON[0]) & (XX < APRON[2]) & (ZZ > APRON[1]) & (ZZ < APRON[3]) & (D['road_edge'] > 0)] = 9
kind[coast <= 0] = 8
city = (np.abs(XX) <= 960) & (ZZ >= -1208) & (ZZ <= 448); kind[city] = 255
q = np.round((H + 64) / .02).clip(0, 65535).astype('u2'); delta = q.copy(); delta[:, 1:] = q[:, 1:] - q[:, :-1]
raw = struct.pack('<3i3f', 0x314C5349, NX, NZ, X0, Z0, STEP) + (delta & 255).astype('u1').tobytes() + (delta >> 8).astype('u1').tobytes() + kind.tobytes()
if (ROOT / 'Tools/island/first36.json').exists():
    raw = fit_pads(raw, sites, S['roads'], H)
(OUT / 'island.bytes').write_bytes(gzip.compress(raw, 9, mtime=0))
np.savez_compressed('/tmp/work/island_final.npz', H=H, kind=kind, coast=coast)

# ---- the world file
districts = [dict(name=t['name'], bounds=[t['x'] - t['rx'], t['z'] - t['rz'], t['x'] + t['rx'], t['z'] + t['rz']], x=t['x'], z=t['z']) for t in TOWNS] + \
    [dict(name=a, bounds=[x - w, z - d, x + w, z + d], x=x, z=z) for a, x, z, w, d in (('Sheru International Airport', 3750, 400, 1150, 330), ('Red Canyon', 3300, -5000, 1300, 900), ('Tiger Hills', -2600, -7500, 1700, 1100),
     ('Rice Fields', -3500, -4600, 1200, 900), ('Lion Lake', -120, -5600, 1000, 620), ('Cape Sheru', -4300, 2600, 900, 900), ('Parrot Keys', 2300, -10450, 1500, 400), ('Coconut Beach', -2100, 500, 500, 700))]
B = dict(version=1, about='Made by Tools/island. Do not edit by hand. Metres, x to the east, z to the north, driving on the left.', junctions=S['junctions'], roads=S['roads'], walks=[], crossings=[], blocks=[], stations=stations,
         places=[], districts=districts, sites=sites, lakes=[dict(name=l['name'], x=(l['box'][0] + l['box'][2]) / 2, z=(l['box'][1] + l['box'][3]) / 2, wide=l['box'][2] - l['box'][0], deep=l['box'][3] - l['box'][1], level=l['level'], depth=9) for l in LAKES],
         runways=[RUN])
ART = ROOT / 'Game/Assets/Art/places'
if (ROOT / 'Tools/island/first36.json').exists():
    first = json.load(open(ROOT / 'Tools/island/first36.json')); ART.mkdir(parents=True, exist_ok=True)
    (ART / 'places.json').write_text(json.dumps(dict(places=[dict(name=s['name'], x=s['x'], z=s['z'], turn=s['turn'], height='' if s['name'] == 'mark_lion_statue' else str(s['y'])) for s in sites if s['name'] in first]), indent=1))
(OUT / 'world.json').write_text(json.dumps(B, separators=(',', ':')))
for f in ('island.bytes', 'island_lots.bytes', 'world.json'): print(f, round((OUT / f).stat().st_size / 1e6, 2), 'MB')
print('steepest under houses ok; kinds', np.bincount(kind.ravel())[:11])
