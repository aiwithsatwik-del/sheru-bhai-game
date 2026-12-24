"""Put painted pictures of a model back onto its texture.

Usage:
  python project_views.py KIT_DIR PAINTED_DIR OUT.png [--base BASECOLOR.png]

KIT_DIR holds views.json and texels.npz. PAINTED_DIR holds pictures named like
the guides (front.png, back.png, left.png, right.png, face.png), in the same
framing. Views that are missing are skipped. Places that no picture shows take
the colour of the nearest painted place with the same material.
Needs: pip install numpy pillow scipy
"""
import argparse, json, os
import numpy as np
from PIL import Image
from scipy.ndimage import binary_erosion, map_coordinates, maximum_filter
from scipy.spatial import cKDTree


def main():
    p = argparse.ArgumentParser()
    p.add_argument("kit"); p.add_argument("painted"); p.add_argument("out")
    p.add_argument("--base")
    a = p.parse_args()
    views = json.load(open(os.path.join(a.kit, "views.json")))
    d = np.load(os.path.join(a.kit, "texels.npz"))
    size = int(d["size"]); ty, tx = d["y"].astype(int), d["x"].astype(int)
    P = d["pos"].astype(np.float32); N = d["nrm"].astype(np.float32) / 127.0
    body = d["part"] == 0
    id_map = next(os.path.join(a.kit, f) for f in sorted(os.listdir(a.kit)) if f.endswith("_id.png"))
    starter = id_map.replace("_id.png", "_basecolor_starter.png")
    base = Image.open(a.base or (starter if os.path.exists(starter) else id_map)).convert("RGB").resize((size, size))
    base = np.asarray(base, np.float32)
    total = np.zeros((len(P), 3), np.float32); weight = np.zeros(len(P), np.float32)
    for name, v in views.items():
        path = os.path.join(a.painted, name + ".png")
        if not os.path.exists(path):
            print("no picture for", name); continue
        img = np.asarray(Image.open(path).convert("RGB"), np.float32)
        h, w = img.shape[:2]
        if h != w:
            raise SystemExit(f"{name}.png must be square like its guide, but is {w} x {h}")
        c, right, up, toward = (np.array(v[k], np.float32) for k in ("center", "right", "up", "toward_camera"))
        q = P - c
        u = (q @ right / v["span"] + .5); t = (.5 - q @ up / v["span"]); depth = q @ toward
        facing = N @ toward
        inside = (u > 0) & (u < 1) & (t > 0) & (t < 1) & body
        # depth picture from the texels themselves, to skip hidden surfaces
        g = int(min(700, v["span"] / .0018))      # cells must be larger than texels, or holes appear
        gi = np.clip((t * g).astype(int), 0, g - 1) * g + np.clip((u * g).astype(int), 0, g - 1)
        z = np.full(g * g, -9., np.float32); np.maximum.at(z, gi[inside], depth[inside])
        # keep off the outline, where the white background would bleed in
        solid = z.reshape(g, g) > -8
        solid = binary_erosion(solid | np.roll(solid, 1, 0) | np.roll(solid, 1, 1), iterations=1)
        # look one cell around too, so a hand in front does not leave its colour on the leg behind
        near = maximum_filter(z.reshape(g, g), 5 if v["span"] > 1 else 3).ravel()
        seen = inside & (depth > near[gi] - max(0.012 * v["span"], .012)) & (facing > .3) & solid.ravel()[gi]
        at = [t[seen] * h - .5, u[seen] * w - .5]
        s = np.stack([map_coordinates(img[..., c], at, order=1, mode="nearest") for c in range(3)], 1)
        # a steep power lets one picture win, so two drawings never ghost over each other
        edge = np.minimum(np.minimum(u, 1 - u), np.minimum(t, 1 - t))[seen]
        k = np.clip(facing[seen], 0, 1) ** 8 * v.get("priority", 1) * np.clip(edge / .06, 0, 1)
        if v.get("priority", 1) > 2:
            k *= 8
        total[seen] += s * k[:, None]; weight[seen] += k
        print(f"{name}: {seen.sum()} texels")
    ok = (weight > 2e-5) & body
    new = np.zeros_like(total); new[ok] = total[ok] / weight[ok, None]
    # hidden places: nearest painted texels of the same material
    ids = np.asarray(Image.open(id_map).convert("RGB").resize((size, size), 0)).astype(int)
    ids = (ids[ty, tx] @ [65536, 256, 1])
    # gold thread that no picture shows is hidden inside the jacket: treat it as plain cloth
    ids[body & ~ok & (ids == 0xFFA000)] = 0xE05050
    for m in np.unique(ids[body]):
        need = np.nonzero(body & ~ok & (ids == m))[0]; have = np.nonzero(ok & (ids == m))[0]
        if not len(need):
            continue
        if len(have) < 50:
            new[need] = base[ty, tx][need]; continue
        if m not in (0xFFA000, 0xFF6000):      # do not smear gold thread over plain cloth
            c = new[have]; plain = c.max(1) - c.min(1) < 75
            have = have[plain] if plain.sum() > 50 else have
        d2, j = cKDTree(P[have]).query(P[need], k=12, workers=-1)
        w2 = 1 / (d2 + .002); new[need] = (new[have[j]] * w2[..., None]).sum(1) / w2.sum(1)[:, None]
    out = base.copy()
    out[ty[body], tx[body]] = new[body]
    # push island colours outwards so no gaps show at the seams
    filled = np.zeros((size, size), bool); filled[ty, tx] = True
    for _ in range(12):
        for ax, sh in ((0, 1), (0, -1), (1, 1), (1, -1)):
            f2 = np.roll(filled, sh, ax); take = f2 & ~filled
            out[take] = np.roll(out, sh, ax)[take]; filled |= take
    Image.fromarray(out.clip(0, 255).astype(np.uint8)).save(a.out)
    print(f"painted {ok[body].mean():.0%} of the body")


if __name__ == "__main__":
    main()
