# Mansion, gate and wall kit

| Model | Triangles | Limit |
|---|---|---|
| mansion, built from 18 pieces | 10,580 | 15,000 |
| gate_lion, two pillars and two leaves | 2,788 | 3,000 |
| wall_piece, repeats every 5 m | 58 | 500 |

`estate.blend` holds all three. `estate_preview.jpg` shows the goal. Its stone and marble patterns are only for the picture, so the GLB files have plain colours.

Textures needed from ChatGPT, in Art/Textures:

- `stone`: cream blocks. One repeat covers 4 m.
- `marble`: black with thin gold veins. One repeat covers 6 m.
- `gold`, `wood`, `black` metal, `hedge`: one repeat covers 1 m.
- `glass`: dark blue with a soft sky reflection.

The gold lion heads already have their own normal maps. The sign letters are a separate piece. Medium and far versions are not made yet.

To rebuild: `python Tools/bake_lion.py Tools/data/lion.npz Tools/data`, then `python Tools/build_estate.py Tools/data/lion.npz OUT_DIR`.
