# How Sheru was built

One-off scripts for this model, kept as a record. They use fixed paths in `/tmp/w`. Needs `pip install bpy numpy scipy pillow` and `npm i meshoptimizer`.

Order: `prep.py` (turn, scale), `simp.mjs` (300k copy), `seg.py` (find materials), `low.py` (light body), `build.py` with `acc.py` (accessories, UV islands), `uv2.py` (seams and unwrap), `pack.py` (pack 40 pieces), `bake.py`, `comp.py` (starter maps), `texel.py` and `guides.py` (texture kit), `Tools/project_views.py` (painted views), `paint.py` (metal, roughness, edge wear), `fin.py` (distance versions, export).
