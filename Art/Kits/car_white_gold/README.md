# White and gold supercar ("Vajra")

Made from a Sketchfab model by SparkyEdit, CC-BY-4.0. The licence is in `license.txt`. The credit line in `/CREDITS.md` must stay.

| Version | Triangles |
|---|---|
| Close | 14,630 |
| Medium | 7,383 |
| Far | 4,128 |

- Outside only. The windows are dark and solid, so there is no interior and no engine.
- Metres, front facing -Y in Blender, tyres at height 0, both axles the same distance from the middle.
- `Body` and four wheels. Each wheel turns around its own centre: local X to spin, Z to steer.
- Three materials: `Car gloss`, `Car gold`, `Car rubber`. The colours are in the mesh (COLOR_0). There are no pictures and no UVs, so nothing needs painting.
- No brand names or badges. The body shape is still that of a real car, which the owner should settle before release.

Make it again: `python -I Tools/car_white_gold/build.py SCENE.gltf Art/Kits/car_white_gold`, then `python Tools/to_unity.py car_white_gold`.
