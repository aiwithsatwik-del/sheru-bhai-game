# Tiger Bhai's garage

Workshop with a car lift and two roll-up doors, reception, tyre and parts store, and a lounge upstairs with a bar and a window over the workshop. Built by `Tools/build_garage.py`.

![preview](preview.jpg)

| Room | Triangles | Light picture |
|---|---|---|
| room_workshop | 36,496 | light_workshop.png |
| room_reception | 13,963 | light_reception.png |
| room_store | 29,970 | light_store.png |
| room_lounge | 18,885 | light_lounge.png |

Outside: 14,714 close, 6,202 medium, 2,359 far. The rooms are drawn only while the camera is in them or can see into them.

- `garage_inside.glb` has one mesh for each room. `garage.json` has the rooms, doorways, collision boxes, stairs, lamps and places to sit or stand. Same layout as `mansion_inside.json`.
- `shade_windows` is dark glass behind the windows. The game shows it while the rooms are switched off.
- Moving parts: `shutter_1_1` to `shutter_2_5` (panels from the floor up, see RollDoor.cs), `door_left`, `door_right`.
- Places of kind `car` (a show car on the lift) and `park` (the repair bay, see RepairBay.cs).
- Materials: as in `mansion_inside`, plus steel, rubber, hedge, stone, glow (light strips, colour in the mesh) and clear (see-through glass). Cloth, paint, plaster, steel and rubber take their colour from the mesh.
- UV0 is in metres for the repeating pictures. The second UV map holds the baked light.

```
python Tools/build_garage.py DIR
python Tools/bake_inside_light.py DIR --glb
python Tools/bake_inside_light.py DIR
python Tools/check_inside_walk.py --town DIR/garage.json
python Tools/look_town.py DIR garage OUT_DIR          pictures
python Tools/to_unity.py garage garage_inside
```

Build and bake in one go: the light pictures only fit the model they were made from.
