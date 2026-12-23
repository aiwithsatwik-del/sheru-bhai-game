# Mansion, gate and wall kit

| Model | Close | Medium | Far | Limits |
|---|---|---|---|---|
| mansion | 10,580 | 4,563 | 1,729 | 15,000 / 6,000 / 1,800 |
| gate_lion | 2,788 | 836 | 360 | 3,000 / 1,200 / 360 |
| wall_piece, repeats every 5 m | 58 | 58 | 18 | 500 / 200 / 60 |

Files end in `_lod0` (close), `_lod1` (medium) and `_lod2` (far). `estate_preview.jpg` shows the goal. The GLB files have plain colours for now.

These models use repeating textures, so ChatGPT does not paint over the views. The `views` pictures show which material goes where: sand is stone, purple is marble, yellow is gold, light blue is glass, brown is wood, grey is black metal, green is hedge.

Make in `Art/Textures`, each with base colour, normal, roughness, metallic and ambient occlusion:

- `tex_stone`: cream blocks. One repeat covers 4 m. Put the joints exactly where `guide_stone_blocks.png` has lines.
- `tex_marble`: black with thin gold veins. One repeat covers 6 m.
- `tex_gold`, `tex_wood`, `tex_black_metal`, `tex_hedge`: one repeat covers 1 m.
- `tex_glass`: dark blue with a soft sky reflection.

The gold lion heads already have their own normal maps. The sign letters are a separate piece.

To rebuild: `python Tools/bake_lion.py Tools/data/lion.npz Tools/data`, then `python Tools/build_estate.py Tools/data/lion.npz OUT_DIR 0` (0, 1 or 2 for the version).
