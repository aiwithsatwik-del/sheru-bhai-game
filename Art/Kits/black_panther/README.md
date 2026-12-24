# Painting kit: Black Panther

Made by Claude from the owner's Meshy model with `Tools/bring_character.py` and `Tools/paint_kit.py`.

- `black_panther_lod0.glb`: the light model, 16,400 triangles, with its **final UVs**. Do not unwrap it again, the skeleton and the face are being made on it.
- `guides_clay`: the five views to paint over. `guides_id`: the same views with one flat colour for each material.
- `black_panther_uv_layout.png`, `black_panther_id.png`: the flat layout and the material map. The pink square in the layout belongs to the inside of the mouth. Leave it empty.
- `black_panther_normal.png`, `black_panther_ao.png`: baked from the heavy model.
- `texels.npz` is not in git. `python Tools/paint_kit.py black_panther` makes it again.

The material borders are drawn roughly. Where the shape and the map differ, the shape wins.
