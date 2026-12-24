# Painting kit: Black Panther

Made by Claude from the owner's Meshy model with `Tools/bring_character.py` and `Tools/paint_kit.py`. How to paint it: G150 in CHATGPT_TASKS.md.

- `black_panther_lod0.glb`: the light model, 16,400 triangles, with its **final UVs** in large named parts. Do not unwrap it again.
- On the UV sheet: `black_panther_uv_labels.png` (names), `_uv_edges.png` (edge map), `_uv_relief.png` (shapes), `_basecolor_starter.png` (flat colours), `_normal.png`, `_ao.png`, `_id.png` (materials).
- `Tools/uv_crop.py` cuts one part out for painting and lays it back.
- `guides_clay`, `guides_id`: how he looks from five sides. Only for looking, not for painting.
- `_regions.json`, `_marks.json`, `_parts.json`, `_patch.json`, `_uv_mask.png`, `views.json`: for the tools.
