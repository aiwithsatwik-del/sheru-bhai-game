"""Clean UVs for hard-surface models: bikes, cars, props and trees.

Usage:
  python make_uvs.py MODEL.glb OUT.glb [--tex 1024] [--same-shape Fronds] [--larger Lion_spout=1.8] [--seconds 60]
  blender -b --python Tools/make_uvs.py -- MODEL.blend OUT.blend --tex 1024

Replaces only the first UV map. Meshes, names, pivots, materials, colours and the
second UV map stay as they are.
- Each solid part is cut along hidden or sharp lines into as few pieces as possible.
- Copies of a part (four wheels, bolts, mirrored panels) share one place in the texture.
- --same-shape NAME also stacks parts of that object that differ in size or bend, like leaves.
- --larger NAME=1.8 gives an object 1.8 times the detail, for small things people look at.
- Pieces are straightened, and big ones stand upright.
Needs: pip install bpy numpy scipy pillow
"""
import argparse
import heapq
import os
import sys
import time
from collections import defaultdict
from multiprocessing import get_context

import numpy as np
from PIL import Image, ImageDraw
from scipy.fft import irfft2, rfft2
from scipy.ndimage import binary_dilation
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

EDGES = ((0, 1), (1, 2), (2, 0))
BIG = [np.inf]              # area above which a piece must fill its own box well


# ---------------------------------------------------------------- packing (no Blender in here)
def turn(w, r):
    for _ in range(r):
        w = np.stack([-w[..., 1], w[..., 0]], -1)
    return w


def mask(w, k):
    w = (w - w.reshape(-1, 2).min(0)) * k * 4
    e = np.ceil(w.reshape(-1, 2).max(0) / 4).astype(int) + 1
    im = Image.new("L", (e[0] * 4, e[1] * 4))
    d = ImageDraw.Draw(im)
    for t in w:
        d.polygon([tuple(p) for p in t], fill=1, outline=1)
    return np.array(im).reshape(e[1], 4, e[0], 4).max((1, 3)).astype(bool)


def place(job):
    """Largest pieces first, each at the lowest free spot. Different seeds give different layouts."""
    seed, masks, size, gap = job
    rng = np.random.default_rng(seed)
    area = [m[0].sum() for m in masks]
    order = sorted(range(len(masks)), key=lambda q: -area[q] * np.exp(rng.normal(0, .35 if seed else 0)))
    R = int(np.ceil(gap)) + 1
    yy, xx = np.mgrid[-R:R + 1, -R:R + 1]
    disk = np.hypot(xx, yy) <= gap + .5
    border = max(1, int(round(gap / 2)))
    full = np.ones((size, size), bool)
    full[border:-border, border:-border] = False
    lean = np.array([rng.random(), 1.]) if seed % 2 else np.array([1., rng.random()])
    where = {}
    for q in order:
        f = rfft2(full.astype(np.float32), workers=1)
        best = None
        for r, m in enumerate(masks[q]):
            h, w = m.shape
            if h >= size or w >= size:
                continue
            free = irfft2(f * np.conj(rfft2(m.astype(np.float32), (size, size))), (size, size))[:size - h, :size - w] < .5
            if not free.any():
                continue
            y, x = np.nonzero(free)
            c = lean[0] * (x + w * .5) + lean[1] * (y + h * .5)
            i = c.argmin()
            if best is None or c[i] < best[0]:
                best = (c[i], r, x[i], y[i])
        if best is None:
            return seed, None
        _, r, x, y = best
        big = binary_dilation(np.pad(masks[q][r], R), disk)
        h, w = big.shape
        y0, x0, y1, x1 = max(y - R, 0), max(x - R, 0), min(y - R + h, size), min(x - R + w, size)
        full[y0:y1, x0:x1] |= big[y0 - y + R:y1 - y + R, x0 - x + R:x1 - x + R]
        where[q] = (r, x, y)
    return seed, where


def pack(pieces, tex, seconds):
    """pieces: list of (triangles in metres, may be turned). Returns the pieces inside the 0 to 1 square."""
    size = 512
    gap = {512: 4, 1024: 7, 2048: 13}.get(tex, tex / 150) * size / tex
    base = [[turn(w, r) for r in ((0, 1, 2, 3) if free else (0,))] for w, free in pieces]
    total = sum(np.abs(cross2(w)).sum() / 2 for w, _ in pieces)
    out, fill, step, t0, seed = None, .60, .04, time.time(), 0
    cpus = max(1, (os.cpu_count() or 2))
    with get_context("fork" if hasattr(os, "fork") else "spawn").Pool(cpus) as pool:
        while time.time() - t0 < seconds:
            k = np.sqrt(fill / total)
            masks = [[mask(w, k * size) for w in b] for b in base]
            hit = None
            for s, where in pool.imap_unordered(place, [(seed + i, masks, size, gap) for i in range(cpus * 3)]):
                hit = hit or where
            seed += cpus * 3
            if hit:
                out = [None] * len(pieces)
                for q, (r, x, y) in hit.items():
                    w = base[q][r]
                    out[q] = (w - w.reshape(-1, 2).min(0)) * k + np.array([x, y]) / size
                best = fill
                fill += step
            elif out is None and fill > .2:
                fill -= .04
            elif out is not None and step > .006:
                step *= .5
                fill = best + step
            else:
                break
    if out is None:
        raise SystemExit("The pieces do not fit. Try a larger --tex.")
    print("filled about %.0f%%" % (best * 100))
    return out


def cross2(t):
    a, b = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    return a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]


# ---------------------------------------------------------------- cutting
def groups(F, n):
    e = F[:, [0, 1, 1, 2]].reshape(-1, 2)
    return connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)), directed=False)[1]


class Part:
    """One solid shell: welded points P and faces F."""

    def __init__(self, P, F):
        self.P, self.F = P, F
        n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
        self.area = np.linalg.norm(n, axis=1) / 2
        self.N = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        self.C = P[F].mean(1)
        ed = defaultdict(list)
        for i, f in enumerate(F):
            for a, b in EDGES:
                ed[tuple(sorted((int(f[a]), int(f[b]))))].append(i)
        self.edges = ed
        self.near = [[] for _ in F]
        # two triangles that make one flat four-sided face stay together, so a copy cut the other way still fits
        long = [max((tuple(sorted((int(f[a]), int(f[b])))) for a, b in EDGES), key=lambda e: round(float(np.linalg.norm(P[e[0]] - P[e[1]])), 5)) for f in F]
        self.twin = {}
        for e, v in ed.items():
            if len(v) == 2:
                a, b = v
                bend = 1 - float(self.N[a] @ self.N[b])                 # 0 flat, 1 right angle, 2 folded
                cost = float(np.linalg.norm(self.C[a] - self.C[b])) * (1 + 6 * bend) + 1e-6
                if long[a] == e == long[b] and bend < .1:
                    self.twin[a], self.twin[b] = b, a
                    cost *= .02
                self.near[a].append((b, cost, e))
                self.near[b].append((a, cost, e))

    def spread(self, seeds, inside):
        dist, own, tree = {}, {}, set()
        heap = [(0., s, s, None) for s in seeds]
        while heap:
            d, f, s, e = heapq.heappop(heap)
            if f in dist:
                continue
            dist[f], own[f] = d, s
            if e:
                tree.add(e)
            for g, c, e2 in self.near[f]:
                if g in inside and g not in dist:
                    heapq.heappush(heap, (d + c, g, s, e2))
        return dist, own, tree

    def seams(self, faces):
        """Edges to cut so that this set of faces opens into one flat sheet."""
        inside = set(faces)
        # start from the middle of the largest, most outward area, so the cut ends up on the far side
        root = max(faces, key=lambda f: self.area[f] * (1.2 + self.N[f] @ (self.C[f] - self.C[faces].mean(0)) / (np.ptp(self.C[faces], 0).max() + 1e-9)))
        tree = self.spread([root], inside)[2]
        cut, rim = set(), set()
        for f in faces:
            for a, b in EDGES:
                e = tuple(sorted((int(self.F[f][a]), int(self.F[f][b]))))
                v = [g for g in self.edges[e] if g in inside]
                if len(v) != 2:
                    rim.add(e)
                elif e not in tree:
                    cut.add(e)
        at = defaultdict(set)
        for e in cut | rim:
            at[e[0]].add(e)
            at[e[1]].add(e)
        todo = [v for v in at if len(at[v]) == 1]
        if not rim and len(cut) and all(len(x) <= 1 for x in at.values()):
            todo = []
        while todo:                                                      # drop loose ends of the cut
            v = todo.pop()
            if len(at[v]) != 1:
                continue
            e = next(iter(at[v]))
            if e in rim or len(cut) <= 2:
                continue
            cut.discard(e)
            for u in e:
                at[u].discard(e)
                if len(at[u]) == 1:
                    todo.append(u)
        return cut | rim

    def bits(self, faces, label):
        label = dict(zip(faces, label))
        label = [label[min(f, self.twin[f])] if self.twin.get(f) in label else label[f] for f in faces]
        """Connected pieces of equal label. Crumbs join the neighbour with the longest shared border."""
        label = dict(zip(faces, label))
        total = self.area[faces].sum()
        for _ in range(200):
            inside, out = set(faces), []
            while inside:
                f = min(inside)
                same = {g for g in inside if label[g] == label[f]}
                bit = list(self.spread([f], same)[0])
                out.append(bit)
                inside -= set(bit)
            crumbs = [b for b in out if self.area[b].sum() < .06 * total or len(b) < 2]
            if len(out) < 3 or not crumbs:
                return out
            b = min(crumbs, key=lambda b: self.area[b].sum())
            own, border = set(b), defaultdict(float)
            for f in b:
                for g, _, e in self.near[f]:
                    if g in label and g not in own:
                        border[label[g]] += np.linalg.norm(self.P[e[0]] - self.P[e[1]])
            if not border:
                return out
            new = max(border, key=border.get)
            for f in b:
                label[f] = new
        return out

    def ways(self, faces):
        """Different ways to divide a set of faces."""
        X = self.P[self.F[faces]].reshape(-1, 3)
        w = np.repeat(self.area[faces], 3) + 1e-12
        X = X - np.average(X, axis=0, weights=w)
        axes = np.linalg.eigh((X * w[:, None]).T @ X)[1].T                # thinnest direction first
        for ax in axes:
            yield self.bits(faces, (self.N[faces] @ ax > .05).astype(int))
        for ax in axes[:0:-1]:
            yield self.bits(faces, ((self.C[faces] - self.C[faces].mean(0)) @ ax > 0).astype(int))
        inside = set(faces)
        a = max(self.spread([faces[0]], inside)[0].items(), key=lambda x: x[1])[0]
        b = max(self.spread([a], inside)[0].items(), key=lambda x: x[1])[0]
        own = self.spread([a, b], inside)[1]
        yield self.bits(faces, [int(own.get(f) == a) for f in faces])

    def rings(self):
        """A big turned shape, such as a fountain bowl, opens best as separate rings: tops, sides and undersides."""
        if self.area.sum() < 3 * BIG[0]:
            return None
        used = np.unique(self.F)
        X = self.P[used]
        X = X - (X.min(0) + X.max(0)) / 2
        size = np.ptp(X, 0).max()
        profile = np.unique(np.round(np.stack([np.hypot(X[:, 0], X[:, 1]), X[:, 2]], 1) / size * 500), axis=0)
        if len(used) < 100 or len(profile) > len(used) / 8:
            return None
        up = self.N[:, 2]
        return list((up > .6).astype(int) - (up < -.6).astype(int) + 1)

    def unfold(self, faces):
        """Fold the faces out like a paper model. Exact when it works, None when it tears."""
        inside, flat = set(faces), {}
        root = max(faces, key=lambda f: self.area[f])
        dist = {}
        heap = [(0., root, None, None)]
        while heap:
            d, f, back, e = heapq.heappop(heap)
            if f in dist:
                continue
            dist[f] = d
            q = self.F[f]
            u = {}
            if back is None:
                ex = self.P[q[1]] - self.P[q[0]]
                l = np.linalg.norm(ex)
                ey = np.cross(self.N[f], ex / l)
                v = self.P[q[2]] - self.P[q[0]]
                u = {q[0]: np.zeros(2), q[1]: np.array([l, 0]), q[2]: np.array([v @ ex / l, v @ ey])}
            else:
                i = next(i for i in range(3) if tuple(sorted((int(q[i]), int(q[(i + 1) % 3])))) == e)
                a, b, c = q[i], q[(i + 1) % 3], q[(i + 2) % 3]
                ex = self.P[b] - self.P[a]
                l = max(np.linalg.norm(ex), 1e-12)
                v = self.P[c] - self.P[a]
                x, y = v @ ex / l, np.linalg.norm(np.cross(ex / l, v))
                ua, ub = flat[back][a], flat[back][b]
                dx = (ub - ua) / max(np.linalg.norm(ub - ua), 1e-12)
                u = {a: ua, b: ub, c: ua + dx * x + np.array([-dx[1], dx[0]]) * y}
            flat[f] = u
            for g, c, e2 in self.near[f]:
                if g in inside and g not in dist:
                    heapq.heappush(heap, (d + c, g, f, e2))
        if len(flat) != len(faces):
            return None
        # tears are only allowed where the piece would be cut anyway
        cut, torn, planned = self.seams(faces), 0., 0.
        for e, v in self.edges.items():
            v = [f for f in v if f in inside]
            if len(v) == 2:
                l = np.linalg.norm(self.P[e[0]] - self.P[e[1]])
                planned += l * (e in cut)
                torn += l * (max(np.abs(flat[v[0]][q] - flat[v[1]][q]).max() for q in e) > .02 * l)
        if torn > 1.5 * planned + 1e-9:
            return None
        return np.array([[flat[f][v] for v in self.F[f]] for f in faces])


def open_flat(P, F, seams):
    import bpy
    used = np.unique(F)
    new = np.full(len(P), -1)
    new[used] = np.arange(len(used))
    me = bpy.data.meshes.new("t")
    k = 1 / max(np.ptp(P[used], 0).max(), 1e-9)
    me.from_pydata((P[used] * k).tolist(), [], new[F].tolist())
    ob = bpy.data.objects.new("t", me)
    bpy.context.scene.collection.objects.link(ob)
    me.uv_layers.new(name="UVMap")
    cut = {tuple(sorted((int(new[a]), int(new[b])))) for a, b in seams}
    for e in me.edges:
        e.use_seam = tuple(sorted(e.vertices)) in cut
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.unwrap(method="MINIMUM_STRETCH", iterations=25, fill_holes=True, margin=0)
    bpy.ops.object.mode_set(mode="OBJECT")
    u = np.empty(len(me.loops) * 2, np.float32)
    me.uv_layers[0].data.foreach_get("uv", u)
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    return u.reshape(-1, 3, 2).astype(float)


def judge(P, F, u):
    """Share of the area that is stretched, or lies on top of itself, or is turned over."""
    E = P[F]
    a3 = np.linalg.norm(np.cross(E[:, 1] - E[:, 0], E[:, 2] - E[:, 0]), axis=1) / 2
    a2 = cross2(u) / 2
    if a2.sum() < 0:
        u = u * [-1, 1]
        a2 = -a2
    if a2.sum() <= 0 or not np.isfinite(u).all():
        return 1., 1., u
    u = u * np.sqrt(a3.sum() / np.abs(a2).sum())
    ex = E[:, 1] - E[:, 0]
    l = np.linalg.norm(ex, axis=1)
    ok = (a3 > 1e-10) & (l > 1e-8)
    ex = ex / np.maximum(l, 1e-12)[:, None]
    n = np.cross(ex, E[:, 2] - E[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    ey = np.cross(n, ex)
    q = E[:, 2] - E[:, 0]
    L = np.zeros((len(F), 2, 2))
    L[:, 0, 0] = l
    L[:, 1, 0], L[:, 1, 1] = (q * ex).sum(1), (q * ey).sum(1)
    J = np.linalg.inv(L[ok]) @ (u[:, 1:] - u[:, :1])[ok]
    s = np.linalg.svd(J, compute_uv=False)
    bad = (s[:, 0] / np.maximum(s[:, 1], 1e-9) > 1.9) | (s[:, 0] > 2.2) | (s[:, 1] < .4) | (cross2(u)[ok] < 0)
    stretched = a3[ok][bad].sum() / a3.sum()
    w = (u - u.reshape(-1, 2).min(0)) / max(np.ptp(u.reshape(-1, 2), 0).max(), 1e-9) * 380 + 2
    count = np.zeros((384, 384), np.uint8)
    for t in w:
        lo, hi = np.floor(t.min(0)).astype(int), np.ceil(t.max(0)).astype(int) + 1
        x, y = np.meshgrid(np.arange(lo[0], hi[0]) + .5, np.arange(lo[1], hi[1]) + .5)
        d = (t[1, 0] - t[0, 0]) * (t[2, 1] - t[0, 1]) - (t[1, 1] - t[0, 1]) * (t[2, 0] - t[0, 0])
        if abs(d) < 1e-9:
            continue
        a = ((x - t[0, 0]) * (t[2, 1] - t[0, 1]) - (y - t[0, 1]) * (t[2, 0] - t[0, 0])) / d
        b = ((t[1, 0] - t[0, 0]) * (y - t[0, 1]) - (t[1, 1] - t[0, 1]) * (x - t[0, 0])) / d
        count[lo[1]:hi[1], lo[0]:hi[0]] += (a > 1e-6) & (b > 1e-6) & (a + b < 1 - 1e-6)
    return stretched, (count > 1).sum() / max(1, (count > 0).sum()), u


def straighten(P, F, u, upright):
    """Turn a piece so its box is smallest. Big pieces also get their top at the top."""
    pts = u.reshape(-1, 2)
    best = min(np.radians(np.arange(0, 90, 1.)), key=lambda t: np.prod(np.ptp(pts @ rot(t).T, 0)))
    u = u @ rot(best).T
    if upright:
        X = P[F].reshape(-1, 3)
        c = np.linalg.lstsq(np.c_[u.reshape(-1, 2), np.ones(len(X))], X[:, 2] - X[:, 1] * .05, rcond=None)[0][:2]
        u = turn(u, int(np.argmax([(turn(c[None], r)[0])[1] for r in range(4)])))
    return u


def rot(t):
    return np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]])


def flatten(part, faces):
    """Best flat version of a set of faces, and whether it is good enough."""
    F = part.F[faces]
    best = None
    for way in ("smooth", "fold"):
        u = open_flat(part.P, F, part.seams(faces)) if way == "smooth" else part.unfold(faces)
        if u is None:
            continue
        stretched, over, u = judge(part.P, F, u)
        bad = max(0, stretched - .06) + 5 * max(0, over - .004)
        if len(faces) > 1 and part.area[faces].sum() > BIG[0]:           # big star shapes waste the texture
            full = np.abs(cross2(u)).sum() / 2 / min(np.prod(np.ptp(u.reshape(-1, 2) @ rot(t).T, 0)) for t in np.radians(range(0, 90, 5)))
            bad += max(0, .5 - full)
        if best is None or bad < best[0]:
            best = (bad, u)
        if not bad:
            break
    return best[0], best[1]


def pieces_of(part):
    known = {}

    def look(faces):
        key = tuple(sorted(faces))
        if key not in known:
            known[key] = flatten(part, list(key))
        return known[key][0]

    everything = list(range(len(part.F)))
    todo, done = [list(b) for b in part.bits(everything, part.rings() or [0] * len(everything))], []
    while todo:
        faces = todo.pop()
        if len(faces) < 2 or not look(faces):
            done.append(set(faces))
            look(faces)
            continue
        best = None
        for way in part.ways(faces):
            if len(way) < 2:
                continue
            score = sum(1 + 1.5 * (look(b) > 0) for b in way)
            if best is None or score < best[0]:
                best = (score, way)
            if score <= 2:
                break
        if best is None:
            done.append(set(faces))
            continue
        todo += best[1]
    # join neighbours again where the result still opens flat
    tried = set()
    while len(done) > 1:
        border = defaultdict(float)
        home = {f: i for i, d in enumerate(done) for f in d}
        for e, v in part.edges.items():
            if len(v) == 2 and home[v[0]] != home[v[1]]:
                border[tuple(sorted((home[v[0]], home[v[1]])))] += np.linalg.norm(part.P[e[0]] - part.P[e[1]])
        for (a, b), _ in sorted(border.items(), key=lambda x: -x[1]):
            key = (min(done[a]), min(done[b]), len(done[a]), len(done[b]))
            if key in tried:
                continue
            tried.add(key)
            if not look(done[a] | done[b]):
                done[a] |= done.pop(b)
                break
        else:
            break
    out = []
    for d in done:
        look(d)
        k = tuple(sorted(d))
        out.append((np.array(k), known[k][1]))
    return out


# ---------------------------------------------------------------- whole model
def lengths(P, F):
    return np.stack([np.linalg.norm(P[F[:, a]] - P[F[:, b]], axis=1) for a, b in EDGES], 1)


def match(A, B, loose):
    """For copies of one shape: the face of A under each face of B, and the A point for each B point."""
    if len(A.F) != len(B.F) or len(A.P) != len(B.P):
        return None
    if A is B:
        return np.arange(len(A.F)), np.arange(len(A.P))
    if loose:                                           # same build order, other size or bend
        pairs = {(int(b), int(a)) for x, y in zip(A.F, B.F) for a, b in zip(x, y)}
        if len(pairs) == len(A.P):
            back = np.empty(len(A.P), int)
            back[[b for b, _ in pairs]] = [a for _, a in pairs]
            if len(set(back.tolist())) == len(back):
                return np.arange(len(A.F)), back
    size = np.ptp(A.P, 0).max()
    if abs(A.area.sum() - B.area.sum()) > .01 * A.area.sum() or size > 1.8 * np.ptp(B.P, 0).max():
        return None
    ca, cb = A.P.mean(0), B.P.mean(0)
    tol = .003 * size + 2e-5
    ra, rb = np.sort(np.linalg.norm(A.P - ca, axis=1)), np.sort(np.linalg.norm(B.P - cb, axis=1))
    if np.abs(ra - rb).max() > tol:
        return None
    # a corner frame: middle, plus two far apart points of one shape, looked up in the other
    da = np.linalg.norm(A.P - ca, axis=1)
    p = int(da.argmax())
    off = np.linalg.norm(np.cross(A.P - ca, (A.P[p] - ca) / da[p]), axis=1)
    q = int(off.argmax())
    db = np.linalg.norm(B.P - cb, axis=1)
    frame = lambda x, y, m: np.stack([x, y, np.cross(x, y) * m], 1)
    from scipy.spatial import cKDTree
    tree = cKDTree(B.P)
    X = frame(A.P[p] - ca, A.P[q] - ca, 1)
    if abs(np.linalg.det(X)) < 1e-15:
        return None
    X = np.linalg.inv(X)
    dpq = np.linalg.norm(A.P[p] - A.P[q])
    for p2 in np.nonzero(np.abs(db - da[p]) < tol)[0][:60]:
        for q2 in np.nonzero((np.abs(db - da[q]) < tol) & (np.abs(np.linalg.norm(B.P - B.P[p2], axis=1) - dpq) < tol))[0][:12]:
            for m in (1, -1):
                T = frame(B.P[p2] - cb, B.P[q2] - cb, m) @ X
                d, to = tree.query((A.P - ca) @ T.T + cb)
                if d.max() > tol * 2 or len(np.unique(to)) != len(to):
                    continue
                back = np.empty(len(to), int)
                back[to] = np.arange(len(to))
                C = A.P[back[B.F]].mean(1)
                n = np.cross(*(A.P[back[B.F[:, k]]] - A.P[back[B.F[:, 0]]] for k in (1, 2))) * m
                n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
                # distance from the middle of each B face to each A face
                E = A.P[A.F]
                under = np.empty(len(C), int)
                for i in range(len(C)):
                    v = C[i] - E[:, 0]
                    e1, e2 = E[:, 1] - E[:, 0], E[:, 2] - E[:, 0]
                    a11, a12, a22 = (e1 * e1).sum(1), (e1 * e2).sum(1), (e2 * e2).sum(1)
                    b1, b2 = (v * e1).sum(1), (v * e2).sum(1)
                    det = np.maximum(a11 * a22 - a12 ** 2, 1e-20)
                    s, t = (b1 * a22 - b2 * a12) / det, (b2 * a11 - b1 * a12) / det
                    outside = np.maximum(0, np.maximum(-s, np.maximum(-t, s + t - 1)))
                    under[i] = (np.abs((v * A.N).sum(1)) / size + outside + (1 - A.N @ n[i])).argmin()
                if (np.abs(((C - E[under, 0]) * A.N[under]).sum(1)) > tol * 3).any() or ((A.N[under] * n).sum(1) < .9).any():
                    continue
                return under, back
    return None


def carry(A, pieces, B, under, back):
    """The UVs of A, moved onto its copy B."""
    U, sheet, out = np.zeros((len(A.F), 3, 2)), np.zeros(len(A.F), int), np.zeros((len(B.F), 3, 2))
    for i, (faces, u) in enumerate(pieces):
        U[faces], sheet[faces] = u, i
    spots = defaultdict(list)                           # every place a point has in each piece
    for f in range(len(A.F)):
        for c in range(3):
            spots[sheet[f], A.F[f, c]].append(U[f, c])
    for f, g in enumerate(under):
        e = A.P[A.F[g]]
        L = np.linalg.pinv(np.stack([e[1] - e[0], e[2] - e[0]], 1))
        for c in range(3):
            v = back[B.F[f, c]]
            s, t = L @ (A.P[v] - e[0])
            guess = U[g, 0] + s * (U[g, 1] - U[g, 0]) + t * (U[g, 2] - U[g, 0])
            out[f, c] = min(spots[sheet[g], v] or [guess], key=lambda x: np.abs(x - guess).sum())
    return out


def off_size(part, u):
    """Share of the surface that is much larger or smaller in the texture than it should be."""
    return np.abs(np.abs(cross2(u)) / 2 - part.area).sum() / part.area.sum()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("model"); p.add_argument("out", nargs="+")
    p.add_argument("--tex", type=int, default=1024)
    p.add_argument("--same-shape", action="append", default=[])
    p.add_argument("--larger", action="append", default=[])
    p.add_argument("--seconds", type=float, default=60)
    a = p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
    a.model, a.out = os.path.abspath(a.model), [os.path.abspath(o) for o in a.out]
    import bpy
    if a.model.endswith(".blend"):
        bpy.ops.wm.open_mainfile(filepath=a.model)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=a.model)
    parts, target = [], {}
    for ob in [o for o in bpy.data.objects if o.type == "MESH"]:
        me = ob.data
        if any(len(f.vertices) != 3 for f in me.polygons):
            raise SystemExit(ob.name + " has faces with more than three corners. Triangulate it first.")
        M = np.array(ob.matrix_world)
        P = np.array([v.co for v in me.vertices]) @ M[:3, :3].T + M[:3, 3]
        F = np.array([f.vertices[:] for f in me.polygons])
        _, first, w = np.unique(np.round(P, 5), axis=0, return_index=True, return_inverse=True)
        first_seen = np.sort(first)                                      # keep the original order, so copies match
        re = np.empty(len(first), int)
        re[np.argsort(first)] = np.arange(len(first))
        P, F = P[first_seen], re[w.reshape(-1)][F]
        shell = groups(F, len(P))[F[:, 0]]
        target[ob.name] = np.zeros((len(F), 3, 2))
        for s in dict.fromkeys(shell):
            idx = np.nonzero(shell == s)[0]
            used = np.unique(F[idx])
            new = np.full(len(P), -1)
            new[used] = np.arange(len(used))
            q = Part(P[used], new[F[idx]])
            q.where, q.loose = (ob.name, idx), any(n in ob.name for n in a.same_shape)
            parts.append(q)
    parts.sort(key=lambda q: -q.area.sum())
    kinds = []
    for q in parts:
        for k in kinds:
            o = match(k[0][0], q, q.loose and k[0][0].loose)
            if o is not None:
                k.append((q, o))
                break
        else:
            kinds.append([(q, match(q, q, True))])
    print(len(parts), "separate parts,", len(kinds), "different shapes")
    total = sum(k[0][0].area.sum() for k in kinds)
    BIG[0] = .03 * total
    grow = {n: float(v) for n, v in (x.split("=") for x in a.larger)}
    sheets, home, todo, kinds = [], [], kinds, []
    while todo:
        k = todo.pop(0)
        q = k[0][0]
        done = pieces_of(q)
        # a copy whose triangles run the other way across a cut would tear, so it gets its own place
        own = off_size(q, carry(q, done, q, *k[0][1]))
        torn = [c for c in k[1:] if off_size(c[0], carry(q, done, *c[:1], *c[1])) > own + .03]
        k = [c for c in k if all(c is not t for t in torn)]
        while torn:
            c = torn.pop(0)[0]
            same = [(c, match(c, c, True))]
            left = []
            for b, _ in torn:
                o = match(c, b, c.loose and b.loose)
                same.append((b, o)) if o is not None else left.append((b, None))
            torn = left
            todo.append(same)
        kinds.append(k)
        for faces, u in done:
            big = q.area[faces].sum() > .02 * total
            sheets.append((straighten(q.P, q.F[faces], u, big) * grow.get(q.where[0], 1), not big))
            home.append((k, faces))
    print(len(sheets), "UV pieces")
    placed = defaultdict(list)
    for u, (k, faces) in zip(pack(sheets, a.tex, a.seconds), home):
        placed[id(k)].append((faces, u))
    for k in kinds:
        for B, (under, back) in k:
            name, idx = B.where
            target[name][idx] = carry(k[0][0], placed[id(k)], B, under, back)
    for name, uv in target.items():
        me = bpy.data.objects[name].data
        me.uv_layers[0].data.foreach_set("uv", uv.astype(np.float32).ravel())
        me.update()
    for out in a.out:
        if out.endswith(".blend"):
            bpy.ops.wm.save_as_mainfile(filepath=out, compress=True, copy=True)
        else:
            bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_vertex_color="ACTIVE", export_all_vertex_colors=True)
        print("saved", out)


if __name__ == "__main__":
    main()
