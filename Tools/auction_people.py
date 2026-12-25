"""Dresses the people of the auction house in evening colours, from the models of the news people.

Usage: python Tools/auction_people.py
The auctioneer is the jackal with a white shirt, a wine red waistcoat, black trousers and a gold tie, and gets a face that can talk.
Each guest has two suits. Pictures go to Art/Kits/NAME/game, where Tools/to_unity.py finds them.
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter, maximum_filter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# what: (hue from, hue to, least saturation, most saturation, least value, most value, lowest, highest) in degrees, 0..1 and metres
# above the floor, then the new colour and how bright this cloth usually is. The light and dark of the folds stays.
SHIRT, VEST, GREY = (195, 262, .2, 1, .47, 1, .7, 1.5), (195, 262, .16, 1, 0, .47, .7, 1.5), (0, 360, 0, .24, .12, 1, .1, 1.02)
BROWN, OLIVE = (8, 48, .3, 1, .12, 1, .85, 1.52), (52, 130, .15, 1, .04, .8, .1, 1.1)
TEAL, NIGHT = (140, 205, .2, 1, .03, 1, .7, 1.48), (195, 270, .08, 1, .03, .8, .1, 1.1)
WINE = (315, 360, .25, 1, .05, 1, .7, 1.45)
WHO = {
    "auctioneer": ("news_jackal", [(SHIRT, (236, 230, 218), .68), (VEST, (104, 14, 26), .3), (GREY, (34, 33, 38), .55)], None),
    "guest_jackal": ("news_jackal", [(VEST, (40, 40, 46), .3), (SHIRT, (225, 222, 214), .68)], [(SHIRT, (206, 178, 120), .68), (VEST, (70, 40, 24), .3), (GREY, (92, 74, 58), .55)]),
    "guest_bear": ("news_bear", [(BROWN, (30, 36, 60), .5), (OLIVE, (40, 40, 48), .26)], [(BROWN, (96, 22, 34), .5), (OLIVE, (58, 50, 46), .26)]),
    "guest_tigress": ("news_tigress", [(TEAL, (112, 16, 44), .33)], [(TEAL, (188, 148, 66), .33), (NIGHT, (60, 34, 40), .27)]),
    "guest_hornbill": ("news_reporter", [(WINE, (16, 86, 66), .45)], [(WINE, (64, 40, 110), .45)]),
    "guest_uncle": ("town_uncle", [], None),
}


def heights(model, n):
    """How high above the floor each point of the picture is worn."""
    code = f"""
import bpy, numpy as np
bpy.ops.wm.open_mainfile(filepath={ROOT + '/Art/Rig/' + model + '_rigged.blend'!r})
me = bpy.data.objects[{model!r}].data
uv, z = me.uv_layers[0].data, [v.co.z for v in me.vertices]
np.save({'/tmp/heights_' + model + '.npy'!r}, np.array([[(uv[l].uv.x, uv[l].uv.y, z[me.loops[l].vertex_index]) for l in p.loop_indices[i:i + 1] + p.loop_indices[j:j + 2]] for p in me.polygons for i, j in [(0, k) for k in range(1, len(p.loop_indices) - 1)]]))
"""
    subprocess.run([sys.executable, "-c", code.replace("p.loop_indices[", "list(p.loop_indices)[")], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    out = np.full((n, n), np.nan, np.float32)
    for t in np.load(f"/tmp/heights_{model}.npy"):
        x, y = t[:, 0] * n, (1 - t[:, 1]) * n
        x0, x1, y0, y1 = int(max(0, x.min() - 1)), int(min(n, x.max() + 2)), int(max(0, y.min() - 1)), int(min(n, y.max() + 2))
        gx, gy = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
        d = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
        if abs(d) < 1e-9:
            continue
        a = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / d
        b = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / d
        c = 1 - a - b
        hit = (a > -.02) & (b > -.02) & (c > -.02)
        out[y0:y1, x0:x1][hit] = (a * t[0, 2] + b * t[1, 2] + c * t[2, 2])[hit]
    near = distance_transform_edt(np.isnan(out), return_distances=False, return_indices=True)
    return out[tuple(near)]


def dress(im, rules, z):
    im = im.convert("RGB")
    a = np.asarray(im).astype(np.float32) / 255
    hsv = np.asarray(im.convert("HSV")).astype(np.float32)
    h, s, v = hsv[..., 0] * 360 / 255, hsv[..., 1] / 255, a.max(2)
    masks = np.stack([(h >= r[0]) & (h <= r[1]) & (s >= r[2]) & (s <= r[3]) & (v >= r[4]) & (v <= r[5]) & (z >= r[6]) & (z <= r[7]) for r, _, _ in rules]).astype(np.float32) if rules else []
    if len(rules) == 0:
        return im
    soft = np.stack([gaussian_filter(m, 2.) for m in masks])
    pick = soft.argmax(0)                                  # each point belongs to the cloth around it, so no old colour stays on an edge
    share = np.clip((maximum_filter(gaussian_filter(masks.max(0), 1.), 3) - .25) / .35, 0, 1)
    out = a.copy()
    for i, (_, colour, usual) in enumerate(rules):
        new = np.clip(np.array(colour) / 255 * np.clip(v / usual, .4, 1.45)[..., None], 0, 1)
        out = np.where((pick == i)[..., None], a * (1 - share[..., None]) + new * share[..., None], out)
    return Image.fromarray((out * 255).round().astype(np.uint8))


def main():
    for name, (model, one, two) in WHO.items():
        src, dst = f"{ROOT}/Art/Textures/{model}/{model}_", f"{ROOT}/Art/Kits/{name}/game/"
        os.makedirs(dst, exist_ok=True)
        first = Image.open(src + "basecolor.png")
        z = heights(model, first.width)
        dress(first, one, z).save(dst + name + "_basecolor.png")
        if two:
            dress(first, two, z).save(dst + name + "_second.png")
        for kind in ("normal", "orm"):
            Image.open(src + kind + ".png").convert("RGB").save(f"{dst}{name}_{kind}.png")
        print(name)
    # his own skeleton file, then the mouth
    code = f"""
import bpy
bpy.ops.wm.open_mainfile(filepath={ROOT + '/Art/Rig/news_jackal_rigged.blend'!r})
for old, new in (('news_jackal_LOD2', 'auctioneer.002'), ('news_jackal_LOD1', 'auctioneer.001'), ('news_jackal', 'auctioneer')):
    o = bpy.data.objects[old]
    o.name = o.data.name = new
    if o.data.shape_keys:                                  # his first face could hardly open the mouth
        o.shape_key_clear()
bpy.data.objects['news_jackal_rig'].name = 'auctioneer_rig'
for i in bpy.data.images:
    i.name = i.name.replace('news_jackal', 'auctioneer')
bpy.ops.wm.save_as_mainfile(filepath={ROOT + '/Art/Rig/auctioneer_rigged.blend'!r})
"""
    subprocess.run([sys.executable, "-c", code], check=True, stdout=subprocess.DEVNULL)
    subprocess.run([sys.executable, ROOT + "/Tools/face/face.py", ROOT + "/Art/Rig/auctioneer_face.json"], check=True)


if __name__ == "__main__":
    main()
