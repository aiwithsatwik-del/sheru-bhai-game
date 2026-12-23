"""Put painted pictures of a model back onto its texture.

Usage:
  python project_views.py KIT_DIR PAINTED_DIR OUT.png [--base BASECOLOR.png]

KIT_DIR holds views.json and texels.npz. PAINTED_DIR holds pictures named like
the guides (front.png, back.png, left.png, right.png, face.png), in the same
framing. Views that are missing are skipped. Texels that no picture shows keep
the base colour. Needs: pip install numpy pillow
"""
import argparse, json, os
import numpy as np
from PIL import Image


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
    base = Image.open(a.base or os.path.join(a.kit, "sheru_basecolor_starter.png")).convert("RGB").resize((size, size))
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
        g = 700
        gi = np.clip((t * g).astype(int), 0, g - 1) * g + np.clip((u * g).astype(int), 0, g - 1)
        z = np.full(g * g, -9., np.float32); np.maximum.at(z, gi[inside], depth[inside])
        seen = inside & (depth > z[gi] - 0.012 * max(v["span"], .5)) & (facing > .12)
        x = np.clip(u[seen] * w - .5, 0, w - 1.001); y = np.clip(t[seen] * h - .5, 0, h - 1.001)
        x0, y0 = x.astype(int), y.astype(int); fx, fy = (x - x0)[:, None], (y - y0)[:, None]
        s = (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x0 + 1] * fx * (1 - fy)
             + img[y0 + 1, x0] * (1 - fx) * fy + img[y0 + 1, x0 + 1] * fx * fy)
        k = np.clip(facing[seen], 0, 1) ** 4 * v.get("priority", 1)
        total[seen] += s * k[:, None]; weight[seen] += k
        print(f"{name}: {seen.sum()} texels")
    new = np.zeros_like(total); ok = weight > 1e-4
    new[ok] = total[ok] / weight[ok, None]
    mix = np.clip(weight / .02, 0, 1)[:, None]
    out = base.copy()
    out[ty, tx] = new * mix + base[ty, tx] * (1 - mix)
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
