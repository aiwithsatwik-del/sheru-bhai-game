"""Cuts one named part out of a UV sheet for painting, and lays the painted part back without touching its neighbours.

  python Tools/uv_crop.py list  NAME
  python Tools/uv_crop.py cut   NAME "face" OUT_DIR           starter, relief, edges and mask of this part, square, 1536 px
  python Tools/uv_crop.py paste NAME "face" PAINTED.png SHEET.png     SHEET is made from the starter if it is not there yet

paste prints how well the painted outline fits. Parts and guides come from Tools/paint_kit.py. Needs: pip install numpy pillow scipy
"""
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation, distance_transform_edt, label

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIDE = 1536


def main():
    do, name = sys.argv[1:3]
    kit = os.path.join(ROOT, "Art/Kits", name, name)
    parts = json.load(open(kit + "_parts.json"))
    if do == "list":
        for p in parts:
            print(p["part"], "-", round(p["area"] * 1e4), "square cm")
        return
    p = next((p for p in parts if p["part"] == sys.argv[3]), None)
    if p is None:
        sys.exit("No such part. Try: list")
    layout = np.asarray(Image.open(kit + "_uv_mask.png").convert("L")) > 127
    size = layout.shape[0]
    x0, y0, x1, y1 = (int(round(v * size)) for v in p["box"])
    islands, _ = label(layout, np.ones((3, 3)))
    inside = islands[max(y0, 0):y1 + 1, max(x0, 0):x1 + 1]
    best, fit = 0, -1
    for i in np.unique(inside[inside > 0]):            # the island that fills this box
        y, x = np.nonzero(islands == i)
        off = abs(x.min() - x0) + abs(x.max() - x1) + abs(y.min() - y0) + abs(y.max() - y1)
        if best == 0 or off < fit:
            best, fit = i, off
    mask = islands == best
    side = int(max(x1 - x0, y1 - y0) * 1.08) + 8
    left, top = (x0 + x1 - side) // 2, (y0 + y1 - side) // 2
    box = (left, top, left + side, top + side)
    if do == "cut":
        out = sys.argv[4]
        os.makedirs(out, exist_ok=True)
        alone = Image.fromarray((mask * 255).astype(np.uint8)).crop(box)
        for kind in ("basecolor_starter", "uv_relief", "uv_edges"):
            im = Image.new("RGB", (side, side), "white")
            im.paste(Image.open(f"{kit}_{kind}.png").convert("RGB").crop(box), (0, 0), alone)
            im.resize((SIDE, SIDE), Image.LANCZOS).save(os.path.join(out, kind.split("_")[-1] + ".png"))
        alone.resize((SIDE, SIDE), Image.LANCZOS).save(os.path.join(out, "mask.png"))
        print("cut", p["part"], "to", out)
        return
    new, sheet = Image.open(sys.argv[4]).convert("RGB"), sys.argv[5]
    if new.width != new.height:
        sys.exit(f"The painted part must be square like its guide, but is {new.width} x {new.height}")
    new = np.asarray(new.resize((side, side), Image.LANCZOS))
    here = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).crop(box)) > 127
    paint = new.min(2) < 244                           # everything that is not the white ground
    print(f"outline: {(here & ~paint).sum() / here.sum():.1%} of the part is white, {(paint & ~here).sum() / here.sum():.1%} painted outside it")
    i = distance_transform_edt(~(here & paint) if (here & paint).any() else ~here, return_distances=False, return_indices=True)
    edge = here & ~paint & binary_dilation(~here, iterations=8)      # a thin white rim takes the colour beside it
    new = np.where(edge[..., None], new[i[0], i[1]], new)
    old = np.asarray(Image.open(sheet if os.path.exists(sheet) else kit + "_basecolor_starter.png").convert("RGB").resize((size, size))).copy()
    room = np.zeros_like(old)
    yy, xx = np.nonzero(mask)
    room[yy, xx] = new[yy - top, xx - left]
    near = binary_dilation(mask, iterations=6) & ~(layout & ~mask)
    j = distance_transform_edt(~mask, return_distances=False, return_indices=True)
    old[near] = room[j[0], j[1]][near]
    os.makedirs(os.path.dirname(os.path.abspath(sheet)), exist_ok=True)
    Image.fromarray(old).save(sheet)
    print("laid", p["part"], "on", sheet)


if __name__ == "__main__":
    main()
