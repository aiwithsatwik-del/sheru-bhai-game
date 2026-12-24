# Coast Cafe

Tea room with a sweet counter, booths, a reading corner and a small stage, a full kitchen behind a serving hatch, a veranda, a garden on all four sides, and a roof terrace up the outside stairs. Furniture, garden and finish by ChatGPT (G62). Built by `Tools/build_cafe.py` with the parts in `Tools/town_finish.py`.

![preview](preview.jpg)

| Room | Triangles | Light picture |
|---|---|---|
| room_tearoom | 48,833 | light_tearoom.png |
| room_cafe_kitchen | 14,804 | light_cafe_kitchen.png |

Outside with garden: 43,198 close, 10,910 medium, 2,032 far. The rooms are drawn only while the camera is in them or can see into them.

- `cafe_inside.glb` has one mesh for each room. `cafe.json` has the rooms, doorways, collision boxes, stairs, lamps and places to sit or stand. Same layout as `mansion_inside.json`.
- `shade_windows` is dark glass behind the windows. The game shows it while the rooms are switched off.
- Moving parts: `door_left`, `door_right`.
- First stop of the quest Golden delivery. `cafe_counter` and `cafe_seller` are the places for the hand-over.
- Materials: as in `mansion_inside`, plus steel, rubber, hedge, stone, glow (light strips, colour in the mesh) and clear (see-through glass), town_pictures (posters, menus, tiles) and town_decals (wear marks with soft edges, outside only). Both sheets are in Art/Textures/town. Cloth, paint, plaster, steel and rubber take their colour from the mesh.
- UV0 is in metres for the repeating pictures. The second UV map holds the baked light.

```
python Tools/build_cafe.py DIR
python Tools/bake_inside_light.py DIR --glb
python Tools/bake_inside_light.py DIR
python Tools/check_inside_walk.py --town DIR/cafe.json
python Tools/look_town.py DIR cafe OUT_DIR          pictures
python Tools/to_unity.py cafe cafe_inside
```

Build and bake in one go: the light pictures only fit the model they were made from.
