# White and gold supercar ("Vajra")

Made from a Sketchfab model by SparkyEdit, CC-BY-4.0. The licence is in `license.txt`. The credit line in `/CREDITS.md` must stay.

| Version | Triangles |
|---|---|
| Close | 14,688 |
| Medium | 7,390 |
| Far | 4,128 |

- No engine. The windows are tinted and see-through, with a very simple cabin behind them: seats, dash, lining and a steering wheel on the right. The far version has dark solid windows and no cabin.
- Metres, front facing -Y in Blender, tyres at height 0, both axles the same distance from the middle.
- `Body` and four wheels. Each wheel turns around its own centre: local X to spin, Z to steer.
- Four materials: `Car gloss`, `Car gold`, `Car rubber`, `Car glass`. The colours are in the mesh (COLOR_0). The driver sits at Blender (-0.36, -0.17, -0.08), at 85% size, so his mane stays under the roof. There are no pictures and no UVs, so nothing needs painting.
- No brand names or badges. The body shape is still that of a real car, which the owner should settle before release.

Make it again: `python -I Tools/car_white_gold/build.py SCENE.gltf Art/Kits/car_white_gold`, then `python Tools/to_unity.py car_white_gold`.
