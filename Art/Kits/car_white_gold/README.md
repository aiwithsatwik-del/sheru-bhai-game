# White and gold supercar ("Vajra")

Made from a Sketchfab model by SparkyEdit, CC-BY-4.0. The licence is in `license.txt`. The credit line in `/CREDITS.md` must stay.

| Version | Triangles |
|---|---|
| Close, with the inside | 19,523 |
| Medium | 7,883 |
| Far | 4,392 |

- No engine. The source has almost no inside, so the dashboard, screens, console, door panels, pedals and belts are our own.
- The windows are clear with a light blue-grey tint. Close up there is a full inside. The medium version has simple seats and a dash, the far version dark solid windows.
- Metres, front facing -Y in Blender, tyres at height 0, both axles the same distance from the middle.
- Parts: `Body`, `Inside` (close only), `Door_left` and `Door_right` (origin on the hinge, finished on the inner side), `Steering_wheel` (close and medium, origin in the middle of the rim) and four `Wheel_` parts that turn around their own centres.
- The doors swing 58 degrees up and outwards. Hinge axis and handle are in `CarPrefab` in `SceneBuilder.cs`.
- Outside, the colours are in the mesh and there are no pictures. Materials: `Car gloss`, `Car gold`, `Car rubber`, `Car glass`.
- Inside, `Car inside` uses one set of pictures at 2048: `*_inside_basecolor`, `normal`, `orm` (red shadow, green roughness, blue metal) and `emission` for the screens. ChatGPT may paint over the colours. The UVs may not change.
- Sheru drives at 85% size, so his mane stays under the roof.
- No brand names or badges. The body shape is still that of a real car, which the owner should settle before release.

Make it again: `python -I Tools/light_cars/white_gold.py SCENE.gltf Art/Kits/car_white_gold`, then `python Tools/to_unity.py car_white_gold`. It takes about four minutes.
