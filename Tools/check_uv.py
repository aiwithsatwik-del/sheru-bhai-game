"""Checks a model's UVs against Docs/uv-guide.md.
Usage: python check_uv.py MODEL.glb [--tex 1024] [--max-islands 40] [--character] [--mirrored] [--object NAME] [--picture uv.png]
Pieces that lie exactly on top of each other are copies of one part. They count once and may overlap.
Needs: pip install bpy numpy pillow"""
import argparse, os, sys
import numpy as np, bpy
from PIL import Image, ImageDraw

a = argparse.ArgumentParser(); a.add_argument('model'); a.add_argument('--tex', type=int, default=1024); a.add_argument('--max-islands', type=int, default=40)
a.add_argument('--character', action='store_true', help='clothes and fur have ragged edges, so 60% filled is enough'); a.add_argument('--mirrored', action='store_true', help='pieces overlap on purpose'); a.add_argument('--object'); a.add_argument('--picture'); a.add_argument('--uv', help='name of the UV map to check, instead of the first one')
a.add_argument('--building', action='store_true', help='many parts on one sheet, so many small pieces are fine, but copies may not share a place')
a.add_argument('--machine', action='store_true', help='bikes, cars and fountains: many separate parts, so some are small'); a = a.parse_args()
a.model = os.path.abspath(a.model)
bpy.ops.wm.read_factory_settings(use_empty=True)
if a.model.endswith('.blend'): bpy.ops.wm.open_mainfile(filepath=a.model)
else: bpy.ops.import_scene.gltf(filepath=a.model)
T, W = [], []                               # UV and world triangles
seen = set()
for o in bpy.data.objects:
    if o.type != 'MESH' or (a.object and o.name != a.object) or (o.data.name in seen and not a.uv): continue
    seen.add(o.data.name); m = o.data
    if not m.uv_layers: sys.exit(f'FAIL: {o.name} has no UV map')
    layer = a.uv or 0
    if a.uv == 'UV_bake' and a.uv not in m.uv_layers and len(m.uv_layers) == 2: layer = 1      # Blender forgets the name when it reads a GLB
    elif a.uv and a.uv not in m.uv_layers: sys.exit(f'FAIL: {o.name} has no UV map called {a.uv}')
    m.calc_loop_triangles(); uv = np.array([x.uv[:] for x in m.uv_layers[layer].data]); M = np.array(o.matrix_world)
    v = np.array([x.co[:] for x in m.vertices])@M[:3, :3].T+M[:3, 3]
    for t in m.loop_triangles: T.append(uv[list(t.loops)]); W.append(v[list(t.vertices)])
T, W = np.array(T), np.array(W)
# islands: triangles that share the same UV corner and the same point in space
key = np.round(np.concatenate([T, W], 2).reshape(-1, 5), 5); _, k = np.unique(key, axis=0, return_inverse=True); k = k.reshape(-1, 3)
par = np.arange(k.max()+1)
def find(i):
    while par[i] != i: par[i] = par[par[i]]; i = par[i]
    return i
for x, y, z in k: par[find(x)] = find(y); par[find(y)] = find(z)
isl = np.unique([find(x) for x in k[:, 0]], return_inverse=True)[1]; n = isl.max()+1
# copies: pieces with the same outline box and area in the texture count as one
box = np.concatenate([np.full((n, 2), 9e9), np.full((n, 2), -9e9)], 1)
for c in range(3): np.minimum.at(box[:, :2], isl, T[:, c]); np.maximum.at(box[:, 2:], isl, T[:, c])
e1, e2 = T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]; size = np.bincount(isl, np.abs(e1[:, 0]*e2[:, 1]-e1[:, 1]*e2[:, 0])/2); first = np.arange(n)
for i in range(0 if a.building else n):      # baked shadows are different on each copy
    same = np.nonzero((np.abs(box[:i]-box[i]).max(1) < .0006) & (np.abs(size[:i]-size[i]) < .02*size[i]+1e-7))[0]
    if len(same): first[i] = first[same[0]]
isl = np.unique(first, return_inverse=True)[1][isl]; copies = n-(isl.max()+1); n = isl.max()+1
cross = lambda p, q: p[:, 0]*q[:, 1]-p[:, 1]*q[:, 0]
Auv = np.abs(cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]))/2; A3 = np.linalg.norm(np.cross(W[:, 1]-W[:, 0], W[:, 2]-W[:, 0]), axis=1)/2
S = 1024; own = np.full((S, S), -1, np.int32); over = 0
for i in np.argsort(isl, kind='stable'):
    im = T[i]*S; lo = np.floor(im.min(0)).astype(int).clip(0, S-1); hi = np.ceil(im.max(0)).astype(int).clip(0, S-1)
    x, y = np.meshgrid(np.arange(lo[0], hi[0]+1)+.5, np.arange(lo[1], hi[1]+1)+.5); p, q, r = im; d = (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])
    if abs(d) < 1e-9: continue
    u = ((x-p[0])*(r[1]-p[1])-(y-p[1])*(r[0]-p[0]))/d; w = ((q[0]-p[0])*(y-p[1])-(q[1]-p[1])*(x-p[0]))/d
    c = (u > 1e-6) & (w > 1e-6) & (u+w < 1-1e-6); s = own[lo[1]:hi[1]+1, lo[0]:hi[0]+1]; over += int((c & (s >= 0) & (s != isl[i])).sum()); s[c] = isl[i]
fill = (own >= 0).mean(); overlap = over/max(1, (own >= 0).sum())
# stretch: how far each triangle is from an even scale
ok = (A3 > 1e-9) & (Auv > 1e-12); e = np.zeros(len(T))
P = W[:, 1:]-W[:, :1]; Q = T[:, 1:]-T[:, :1]
ex = P[:, 0]/np.maximum(np.linalg.norm(P[:, 0], axis=1), 1e-12)[:, None]; nn = np.cross(P[:, 0], P[:, 1]); nn /= np.maximum(np.linalg.norm(nn, axis=1), 1e-12)[:, None]; ey = np.cross(nn, ex)
L = np.stack([np.stack([(P[:, j]*ex).sum(1), (P[:, j]*ey).sum(1)], 1) for j in (0, 1)], 1)
J = np.linalg.inv(L[ok])@Q[ok]; sv = np.linalg.svd(J, compute_uv=False); ratio = sv[:, 0]/np.maximum(sv[:, 1], 1e-12); wt = A3[ok]/A3[ok].sum()
bad = float(wt[ratio > 2].sum()); dens = np.sqrt(Auv[ok]/A3[ok])*a.tex; o = np.argsort(dens); med = dens[o][np.searchsorted(np.cumsum(wt[o]), .5)]
flip = float(wt[cross(Q[:, 0], Q[:, 1])[ok] < 0].sum())
# smallest gap between two pieces, in texture pixels
gap = None
for g in range(1, 17):
    hit = False
    for dx, dy in ((g, 0), (0, g), (g, g), (g, -g)):
        b = np.roll(own, (dy, dx), (0, 1)); hit |= ((own != b) & (own >= 0) & (b >= 0))[17:-17, 17:-17].sum() > 20
    if hit: gap = g; break
gap = (gap-1 if gap else 16)*a.tex/S; tiny = int((np.bincount(isl, Auv)/np.maximum(1, np.bincount(first)[np.unique(first)]) < (12/a.tex)**2).sum())
need = {1024: 6, 2048: 12}.get(a.tex, a.tex/170)
if a.building: need = 4
few = max(2, a.max_islands//10) if a.machine else 2; full = .55 if a.machine else .60 if a.character else .65
R = [('Pieces', n, a.building or n <= a.max_islands, 'any' if a.building else f'at most {a.max_islands}'), ('Tiny pieces', tiny, a.building or tiny <= few, 'any' if a.building else f'at most {few}'), ('Filled space', f'{fill:.0%}', fill >= full, f'at least {full:.0%}'),
     ('Overlap', f'{overlap:.1%}', a.mirrored or overlap < .005, 'under 0.5%'), ('Stretched area', f'{bad:.1%}', bad < .05, 'under 5%'), ('Smallest gap', f'{gap:.0f} px', gap >= need, f'at least {need:.0f} px'),
     ('Outside the square', f'{(T.min() < -1e-4) or (T.max() > 1.0001)}', T.min() >= -1e-4 and T.max() <= 1.0001, 'False')]
for x, v, good, want in R: print(f'{"ok  " if good else "FIX "} {x}: {v} ({want})')
print(f'     Copies that share a place with another part: {copies}')
print(f'     Pixels for each metre: {med:.0f}, mirrored area {min(flip, 1-flip):.0%}, triangles {len(T)}')
print('PASS' if all(r[2] for r in R) else 'FAIL')
if a.picture:
    rng = np.random.default_rng(4); pal = np.vstack([rng.integers(90, 235, (n, 3)), [[25, 25, 30]]]).astype(np.uint8); im = Image.fromarray(pal[own][::-1]); d = ImageDraw.Draw(im)
    for t in T: d.polygon([(p[0]*S, S-p[1]*S) for p in t], outline=(20, 20, 20))
    im.save(a.picture)
