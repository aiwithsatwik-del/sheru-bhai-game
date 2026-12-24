"""Collects the pictures a character wears in the game and paints the mouth colours into them.

Usage:  python Tools/face/maps.py tiger_bhai kaal_bhai black_panther

Takes Art/Textures/NAME/NAME_basecolor, _normal and _orm where the painter has delivered them, and makes stand-ins from
the kit for the rest: the starter colours, the baked normal map, and an orm from the baked shadow and FEEL below.
Writes Art/Kits/NAME/game/, which Tools/to_unity.py reads. The painter's own files are never changed.
"""
import json
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from face import ROOT, paint

FEEL = {"fur": (.8, 0), "mane": (.8, 0), "hands": (.8, 0), "tail": (.8, 0), "nose": (.45, 0), "shoes": (.4, 0), "boots": (.4, 0),
        "chain": (.25, 1), "gold": (.25, 1), "zip": (.35, 1), "gloves": (.5, 0)}       # roughness, metal; cloth is .75, 0


def orm(name, kit):
    ao = Image.open(f"{kit}/{name}_ao.png").convert("L")
    ids = np.asarray(Image.open(f"{kit}/{name}_id.png").convert("RGB").resize(ao.size, Image.NEAREST)).astype(int)
    out = np.dstack([np.asarray(ao), np.full(ao.size[::-1], 191, np.uint8), np.zeros(ao.size[::-1], np.uint8)])
    for material, colour in json.load(open(f"{kit}/{name}_regions.json"))["materials"].items():
        if material in FEEL:
            rgb = [int(colour[i:i + 2], 16) for i in (1, 3, 5)]
            here = np.abs(ids - rgb).max(2) < 12
            out[here, 1], out[here, 2] = FEEL[material][0] * 255, FEEL[material][1] * 255
    return Image.fromarray(out)


if __name__ == "__main__":
    for name in sys.argv[1:]:
        kit = os.path.join(ROOT, "Art/Kits", name)
        os.makedirs(f"{kit}/game", exist_ok=True)
        for kind in ("basecolor", "normal", "orm"):
            painted, stand_in = os.path.join(ROOT, "Art/Textures", name, f"{name}_{kind}.png"), f"{kit}/{name}_{kind}_starter.png"
            if os.path.exists(painted):
                im = Image.open(painted)
            else:
                im = orm(name, kit) if kind == "orm" else Image.open(stand_in if os.path.exists(stand_in) else f"{kit}/{name}_{kind}.png")
            im.convert("RGB").save(f"{kit}/game/{name}_{kind}.png")
            print(name, kind, im.size, "painted" if os.path.exists(painted) else "stand-in")
        paint(type("", (), {"d": json.load(open(os.path.join(ROOT, "Art/Rig", name + "_face.json")))}), None)
