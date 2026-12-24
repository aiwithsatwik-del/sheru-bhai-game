"""Checks a repeating surface before it goes to the game: is there really something to see in the maps?

Usage: python Tools/check_surface.py tex_stone [tex_gold ...]      (no names = every set in Art/Textures)

Prints each number, the wanted range and PASS or FAIL.
rough spread   difference between the smoothest and the roughest places (5th to 95th percentile)
slope          average tilt of the normal map in degrees, 0 is a flat sheet of plastic
seam           the step across the picture's edge compared with the biggest step inside, 1 or less is seamless
emptiness      share of the roughness detail that is left at a quarter of the size: low means only fine noise,
               which disappears a few metres away
Needs: pip install numpy pillow
"""
import glob
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Art", "Textures")
WANT = {  # least rough spread, least slope in degrees
    "tex_stone": (.30, 5), "tex_trim": (.30, 5), "tex_cream_stone": (.25, 5), "tex_paving": (.30, 3.5), "tex_road": (.20, 8),
    "tex_grass": (.15, 9), "tex_sand": (.12, 5), "tex_hedge": (.20, 9), "tex_leaf": (.20, 4),
    "tex_marble": (.12, .3), "tex_floor": (.12, .3), "tex_wood": (.20, 2.5), "tex_parquet": (.20, 2),
    "tex_gold": (.20, 1), "tex_polished_gold": (.20, 1), "tex_black_metal": (.25, 1.5), "tex_steel": (.25, 1.2),
    "tex_rubber": (.18, 4), "tex_cloth": (.12, 7), "tex_plaster": (.18, 2.5), "tex_paint": (.18, 2), "tex_water": (0, 6),
}
METAL = {"tex_gold", "tex_polished_gold", "tex_black_metal", "tex_steel"}


def grey(path):
    return np.asarray(Image.open(path).convert("L")).astype(np.float32) / 255


def seam(a):
    """Step over the edge compared with the biggest step inside. Slab joints are big steps too, so they don't count as a seam."""
    out = []
    for m in (a, a.T):
        inside = np.abs(np.diff(m, axis=1)).mean(0).max() + 1e-3
        out.append(np.abs(m[:, 0] - m[:, -1]).mean() / inside)
    return max(out)


def check(start):
    name = os.path.basename(start)
    missing = [k for k in ("basecolor", "normal", "roughness", "metallic", "ao") if not os.path.exists(f"{start}_{k}.png")]
    if missing:
        print(f"{name}: FAIL, missing {', '.join(missing)}")
        return False
    rough, metal = grey(start + "_roughness.png"), grey(start + "_metallic.png")
    n = np.asarray(Image.open(start + "_normal.png").convert("RGB")).astype(np.float32) / 127.5 - 1
    slope = float(np.degrees(np.arcsin(np.clip(np.hypot(n[..., 0], n[..., 1]), 0, 1))).mean())
    low, high = np.percentile(rough, [5, 95])
    small = np.asarray(Image.fromarray((rough * 255).astype(np.uint8)).resize((rough.shape[1] // 4, rough.shape[0] // 4), Image.BOX)).astype(np.float32) / 255
    left = float(small.std() / max(rough.std(), 1e-4))
    colour = grey(start + "_basecolor.png")
    joint = max(seam(rough), seam(colour), seam(n[..., 0]), seam(n[..., 1]))
    want_spread, want_slope = WANT.get(name, (.18, 2))
    mixed = float(((metal > .15) & (metal < .85)).mean())
    rows = [
        ("rough spread", high - low, f">= {want_spread:.2f}", high - low >= want_spread - .005),
        ("slope", slope, f">= {want_slope}", slope >= want_slope - .05),
        ("seam", joint, "<= 1.5", joint <= 1.5),
        ("emptiness", left, ">= 0.45", left >= .45 or want_spread == 0),
        ("half metal", mixed, "<= 0.05", mixed <= .05),
        ("metal", float(metal.mean()), ">= 0.80" if name in METAL else "<= 0.20", metal.mean() >= .8 if name in METAL else metal.mean() <= .2),
        ("size", rough.shape[0], ">= 1024", rough.shape[0] >= 1024),
    ]
    good = all(r[3] for r in rows)
    print(f"{name}: {'PASS' if good else 'FAIL'}   roughness {low:.2f} to {high:.2f}")
    for what, value, want, ok in rows:
        if not ok:
            print(f"    {what:13} {value:6.2f}   wanted {want}")
    return good


def main():
    found = {os.path.basename(f)[:-len("_basecolor.png")]: f[:-len("_basecolor.png")] for f in sorted(glob.glob(os.path.join(ROOT, "**", "tex_*_basecolor.png"), recursive=True))}
    names = sys.argv[1:] or list(found)
    bad = [n for n in names if n not in found]
    for n in bad:
        print(f"{n}: FAIL, no such set in Art/Textures")
    good = [check(found[n]) for n in names if n in found]
    sys.exit(0 if good and all(good) and not bad else 1)


if __name__ == "__main__":
    main()
