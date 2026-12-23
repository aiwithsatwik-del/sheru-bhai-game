# Inside the mansion

Nine rooms at their real place inside `mansion`, about 158,000 triangles together. The game shows only the rooms you can see.

| Room | Triangles | Room | Triangles |
|---|---|---|---|
| room_hall (both floors, stairs, gallery) | 37,411 | room_bedroom | 16,535 |
| room_living | 17,682 | room_chhota_room | 11,591 |
| room_dining | 18,119 | room_dressing | 11,314 |
| room_throne (two floors high) | 22,182 | room_game_room | 12,540 |
| room_kitchen | 10,280 | golden_crown (own object, for quests) | 392 |

- `mansion_inside.glb`: the model. First UV map repeats, second (`UVLight`) is for baked light.
- `mansion_inside.json`: for the game, in Unity coordinates. Collision boxes (house walls, floors, furniture), stair ramps, room bounds, doorways between rooms, lamps, and places to sit, sleep or stand. For places, yaw 0 looks to +Z.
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
python Tools/build_mansion_inside.py DIR          (add --wing for the doorways to the back wing)
python Tools/bake_inside_light.py DIR --glb
python Tools/bake_inside_light.py DIR
python Tools/check_inside_walk.py DIR/mansion_inside.json
```
