"""The map picture of the island for the game (north up, 17 km square) and the big atlas picture with names. After export_island.py."""
import json, math
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parents[2]; RES = ROOT / 'Game/Assets/Resources/City'
D = np.load('/tmp/work/island_final.npz'); H, kind, coast = D['H'], D['kind'], D['coast']
W = json.loads((RES / 'world.json').read_text()); C = json.loads((RES / 'city.json').read_text())
N = 4096; M = 17000 / N
g = (np.arange(N) + .5) * M; X, Z = np.meshgrid(-8500 + g, 5000 - g)
iz, ix = (Z + 12000) / 8, (X + 7000) / 8
S = lambda f, o=1: ndi.map_coordinates(f.astype('f4'), [iz, ix], order=o, mode='nearest')
h, c = S(H), S(coast)
c = np.where((X < -7000) | (X > 7000), np.minimum(c, -300), c)
PAL = np.array([(126,158,92),(158,166,98),(196,128,84),(74,118,70),(142,134,118),(236,218,170),(164,184,98),(176,172,158),(60,150,170),(186,188,188),(108,138,96)], 'f4')
k = np.where(kind == 255, 7, kind); rgb = np.zeros((N, N, 3), 'f4')
weights = [ndi.gaussian_filter((k == i).astype('f4'), .8) for i in range(11)]
for i in range(11): rgb += S(weights[i])[..., None] * PAL[i]
gz, gx = np.gradient(ndi.gaussian_filter(H, .7), 8); shade = np.clip(1 + (S(gx) - S(gz)) * 1.15, .5, 1.32)
rgb *= shade[..., None]
n = ndi.gaussian_filter(np.random.default_rng(3).standard_normal((N, N)), 1.2) * 9; rgb += n[..., None] * (c > 0)[..., None]
deep = np.clip(-c / 520, 0, 1)[..., None] ** .6
sea = np.array((104, 196, 200)) * (1 - deep) + np.array((22, 84, 122)) * deep
a = np.clip(c / 9 + .5, 0, 1)[..., None]; rgb = rgb * a + sea * (1 - a)
for l in W['lakes']:
    w = (np.abs(X - l['x']) < l['wide'] / 2) & (np.abs(Z - l['z']) < l['deep'] / 2) & (h < l['level']); dd = np.clip((l['level'] - h) / 7, 0, 1)[..., None]
    rgb = np.where(w[..., None], np.array((92, 186, 196)) * (1 - dd) + np.array((36, 112, 146)) * dd, rgb)
im = Image.fromarray(np.clip(rgb, 0, 255).astype('u1')); pen = ImageDraw.Draw(im, 'RGBA')
P = lambda x, z: ((x + 8500) / M, (5000 - z) / M)
def rect(x, z, yaw, w, d):
    t = math.radians(yaw); f = np.array((math.sin(t), math.cos(t))); r = np.array((f[1], -f[0]))
    return [P(x + r[0] * u * w / 2 + f[0] * v * d / 2, z + r[1] * u * w / 2 + f[1] * v * d / 2) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
import struct
b = (RES / 'island_lots.bytes').read_bytes()
for i in range(struct.unpack('<i', b[:4])[0]):
    x, z, yaw, w, d, t, s, q = struct.unpack('<6f2i', b[4 + 32 * i:36 + 32 * i]); pen.polygon(rect(x, z, yaw, w, d), (96, 98, 104, 255) if t > 30 else (222, 212, 194, 255) if s != 4 else (168, 160, 150, 255))
for q in C['blocks']: pen.polygon([P(x, z) for x, z in zip(q['outline'][::3], q['outline'][2::3])], (150, 152, 142, 255))
for r in W['runways']: pen.polygon(rect(r['x'], r['z'], 0, r['wide'], r['deep']), (74, 78, 84, 255)); pen.line([P(r['x'] - r['wide'] / 2 + 40, r['z']), P(r['x'] + r['wide'] / 2 - 40, r['z'])], (255, 255, 255, 230), 2)
order = ['dirt', 'street', 'hill', 'country', 'coast', 'avenue', 'highway']; roads = sorted(W['roads'] + C['roads'], key=lambda r: order.index(r['kind']) if r['kind'] in order else 1)
for turn in (0, 1):
    for r in roads:
        p = [P(x, z) for x, z in zip(r['points'][::3], r['points'][2::3])]; wide = {'highway': 6, 'avenue': 5, 'street': 3, 'dirt': 2}.get(r['kind'], 4)
        pen.line(p, ((70, 66, 58, 255) if turn == 0 else (255, 190, 72, 255) if r['kind'] == 'highway' else (255, 226, 150, 255) if r['kind'] == 'avenue' else (206, 178, 132, 255) if r['kind'] == 'dirt' else (250, 248, 240, 255)), wide + 2 if turn == 0 else wide, joint='curve')
for s in W['sites']: pen.polygon(rect(s['x'], s['z'], s['turn'], s['wide'], s['deep']), (214, 96, 62, 255))
im.save(ROOT / 'Art/City/island_map.png', optimize=True)
# atlas
big = im.crop((int(1300 / M), 0, int(15700 / M), N)); pen = ImageDraw.Draw(big); F = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
dx = int(1300 / M)
def text(s, x, z, size, col=(255, 255, 255)):
    u, v = P(x, z); pen.text((u - dx, v), s, col, ImageFont.truetype(F, size), 'mm', stroke_width=max(3, size // 9), stroke_fill=(24, 40, 48))
for d in W['districts']: text(d['name'].upper(), d['x'], d['z'], 62 if d['name'] == 'Crown City' else 40)
text('SHERU CITY', 0, -330, 52, (255, 210, 90))
pen.text((60, 50), 'SHERU ISLAND', (255, 214, 110), ImageFont.truetype(F, 120), stroke_width=10, stroke_fill=(18, 40, 56))
k = 2000 / M; pen.line([(80, N - 90), (80 + k, N - 90)], (255, 255, 255), 10); pen.text((80 + k / 2, N - 130), '2 km', (255, 255, 255), ImageFont.truetype(F, 44), 'mm')
Path('/mnt/project-files/island-map').mkdir(exist_ok=True); big.save('/mnt/project-files/island-map/sheru_island_map.jpg', quality=90); big.resize((big.width // 3, N // 3)).save('/tmp/work/a.png'); im.crop((2000, 1300, 3000, 2300)).save('/tmp/work/b.png')
