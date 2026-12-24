# The neighbour's house

Coast family home with a clay roof and a veranda. Hall with painted stairs, living room with a swing, kitchen with a dining table, bedroom, and the children's room. Built by `Tools/build_house.py`.

![preview](preview.jpg)

| Room | Triangles | Light picture |
|---|---|---|
| room_house_hall | 16,248 | light_house_hall.png |
| room_house_living | 18,989 | light_house_living.png |
| room_house_kitchen | 15,812 | light_house_kitchen.png |
| room_house_bedroom | 10,941 | light_house_bedroom.png |
| room_house_kids | 8,190 | light_house_kids.png |

Outside: 19,991 close, 6,397 medium, 1,421 far. The rooms are drawn only while the camera is in them or can see into them.

- `house_inside.glb` has one mesh for each room. `house.json` has the rooms, doorways, collision boxes, stairs, lamps and places to sit or stand. Same layout as `mansion_inside.json`.
- `shade_windows` is dark glass behind the windows. The game shows it while the rooms are switched off.
- Moving parts: `door_left`, `door_right`.
- Second stop of the quest Golden delivery. `house_door` and `house_welcome` are the places for the hand-over.
- Places of kind `floor` (round the carrom board) are for sitting on the floor.
- Materials: as in `mansion_inside`, plus steel, rubber, hedge, stone, glow (light strips, colour in the mesh) and clear (see-through glass). Cloth, paint, plaster, steel and rubber take their colour from the mesh.
- UV0 is in metres for the repeating pictures. The second UV map holds the baked light.

```
python Tools/build_house.py DIR
python Tools/bake_inside_light.py DIR --glb
python Tools/bake_inside_light.py DIR
python Tools/check_inside_walk.py --town DIR/house.json
python Tools/look_town.py DIR house OUT_DIR          pictures
python Tools/to_unity.py house house_inside
```

Build and bake in one go: the light pictures only fit the model they were made from.
