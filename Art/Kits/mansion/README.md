# Mansion, gate and wall kit

| Model | Close | Medium | Far | Limits |
|---|---|---|---|---|
| mansion | 43,242 | 12,608 | 2,480 | 60,000 / 24,000 / 7,200 |
| gate_lion | 2,788 | 836 | 360 | 3,000 / 1,200 / 360 |
| wall_piece, repeats every 5 m | 58 | 58 | 18 | 500 / 200 / 60 |

Files end in `_lod0` (close), `_lod1` (medium) and `_lod2` (far). `mansion_preview.jpg` shows the goal. The GLB files have plain colours.

These models use repeating textures from `Art/Textures`, each with base colour, normal, roughness, metallic and ambient occlusion:

- `tex_stone`: cream blocks, one repeat covers 3 m. `tex_trim`: smooth cream stone, 2 m. `tex_marble`: black with gold veins, 6 m.
- `tex_gold`, `tex_wood`, `tex_black_metal`, `tex_hedge`, `tex_leaf`: one repeat covers 1 m.
- `tex_glass`: dark blue with a soft sky reflection.

To rebuild the mansion: `python Tools/build_mansion.py Tools/data/lion.npz OUT_DIR 0` (0, 1 or 2 for the version). The gate and wall still come from `Tools/build_estate.py`.
