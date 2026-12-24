# Gold roadster ("Toofan"): TEST VERSION ONLY

**Not for a store release or any version that earns money.** The source is a Sketchfab model by vecarz under CC-BY-NC-4.0, which forbids commercial use. That changes only when the maker's written permission is on file. The licence is in `license.txt`, and the credit in `/CREDITS.md` and on the game's Credits page must stay as long as the car is in the game.

## How to take it out

1. Delete `Art/Kits/car_roadster`, `Game/Assets/Art/car_roadster` (with its .meta file) and `Game/Assets/Resources/Garage/car_roadster.png`.
2. Run menu "Sheru" 1 again. The parked cars, the garage, the quests and cheat 74378002 then use the white and gold supercar, and the credit leaves the Credits page by itself.
3. Tidy up: `Tools/light_cars/roadster.py`, the `car_roadster` lines in `Tools/to_unity.py` and `Tools/driver_fit.py`, and the credit in `CREDITS.md`.

## The model

| Version | Triangles |
|---|---|
| Close, with the inside | 19,332 |
| Medium | 9,296 |
| Far | 3,958 |

- Changed from the source: engine and hidden parts removed, simplified from 640,149 triangles, painted gold, badges, the name on the dashboard and the number plate text left out, steering wheel moved to the right, wheels and doors separated, inside in brown and dark leather.
- The windows are clear with a light blue-grey tint. Close up there is a full inside. The medium version has simple seats and a dash, the far version dark solid windows.
- Metres, front facing -Y in Blender, tyres at height 0, both axles the same distance from the middle.
- Parts: `Body`, `Inside` (close only), `Door_left` and `Door_right` (origin on the hinge, finished on the inner side), `Steering_wheel` (close and medium, origin in the middle of the rim) and four `Wheel_` parts that turn around their own centres.
- The doors swing 58 degrees up and outwards. Hinge axis and handle are in `CarPrefab` in `SceneBuilder.cs`.
- Outside, the colours are in the mesh and there are no pictures. Materials: `Car gloss`, `Car gold`, `Car rubber`, `Car glass`.
- Inside, `Car inside` uses one set of pictures at 2048: `*_inside_basecolor`, `normal`, `orm` (red shadow, green roughness, blue metal) and `emission` for the screens. ChatGPT may paint over the colours. The UVs may not change.
- Sheru drives at 80% size, because the roof is only 1.12 m high.

Make it again: `python -I Tools/light_cars/roadster.py SCENE.gltf Art/Kits/car_roadster`, then `python Tools/to_unity.py car_roadster`. It takes about four minutes.
