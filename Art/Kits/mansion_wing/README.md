# Back wing of the mansion

Two galleries and eight rooms behind a courtyard, 162,580 triangles together, one mesh for each room.

| Room | Triangles |
|---|---|
| room_gallery_low | 19,946 |
| room_gallery_high | 21,590 |
| room_pool | 10,156 |
| room_gym | 8,055 |
| room_cinema | 12,444 |
| room_showroom | 13,876 |
| room_library | 26,383 |
| room_sherini_room | 11,957 |
| room_music_studio | 13,308 |
| room_trophy_hall | 24,865 |

- It stands at y 16 to 36 (Blender), x -26 to 24, 9.9 m high, floors at 0.45 and 5.3 m. The courtyard between house and wing is open to the sky.
- It joins the hall through four doorways. `build_mansion_inside.py --wing` opens them.
- `mansion_wing.json` has the same layout as `mansion_inside.json`. New kinds of places: `vehicle` (turntables in the showroom) and `prize` (glass cases for quest prizes).
- New material: `water`, 2 m in one repeat. The rest is the same as in `mansion_inside`.

```
python Tools/build_mansion_wing.py DIR
python Tools/bake_inside_light.py DIR --glb
python Tools/check_inside_walk.py INSIDE_DIR/mansion_inside.json DIR/mansion_wing.json
```
