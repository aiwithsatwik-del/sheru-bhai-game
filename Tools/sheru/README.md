# How Sheru was built

One-off scripts for this model, kept as a record. They use fixed paths in `/tmp/w`. Needs `pip install bpy numpy scipy pillow` and `npm i meshoptimizer`.

Order: `prep.py` (turn, scale), `simp.mjs` (300k copy), `seg.py` (find materials), `low.py` (light body), `build.py` with `acc.py` (accessories, UV islands), `uv.py`, `bake.py`, `comp.py` (maps), `fin.py` (distance versions, export), `texel.py` and `guides.py` (texture kit).
