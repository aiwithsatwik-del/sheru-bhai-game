# Inside the mansion

Nine rooms at their real place inside `mansion`, 166,390 triangles together. The game shows only the rooms you can see.

| Room | Triangles |
|---|---|
| room_hall | 33,316 |
| room_living | 23,716 |
| room_dining | 22,087 |
| room_throne | 18,229 |
| room_kitchen | 14,303 |
| room_bedroom | 19,687 |
| room_chhota_room | 11,144 |
| room_dressing | 10,622 |
| room_game_room | 12,894 |
| golden_crown | 392 |

- `mansion_inside.glb`: the model. First UV map repeats, second (`UVLight`) is for baked light.
- `mansion_inside.json`: for the game, in Unity coordinates. Collision boxes (house walls, floors, furniture), stair ramps, room bounds, doorways between rooms, lamps, windows (`min` and `max` in Unity coordinates, for seeing a room from the garden), and places to sit, sleep or stand. For places, yaw 0 looks to +Z.
- `light_<room>.png`: baked light on `UVLight`, linear. Red is daylight, green is lamp light. Light = 4 x value x value.
- `pictures_starter.png`: framed pictures and screens, made from ChatGPT's concept art.

## Materials

Metres in one repeat: trim 2, marble 6, floor 2, parquet 2, plaster 2, cloth 0.5, gold, wood, black, paint 1.

- `cloth`, `paint`, `plaster` and `light` are multiplied with the colours in the mesh.
- `cloth` and `leaf` must show both sides.
- `pictures` and `screen` use the picture sheet on the first UV map. `screen` and `light` glow.
- `crystal` is bright glass, `mirror` is a perfect mirror. Neither needs a picture.

## Build it again

```
python Tools/build_mansion_inside.py --wing DIR
python Tools/bake_inside_light.py DIR --glb
OUTSIDE=mansion_lod1.blend python Tools/bake_inside_light.py DIR          (add room names to do them side by side)
python Tools/check_inside_walk.py DIR/mansion_inside.json
```
