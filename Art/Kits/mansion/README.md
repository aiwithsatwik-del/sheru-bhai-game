# Mansion (modern luxury villa), gate and wall kit

The owner picked this style on 2026-12-24: flat roofs, glass walls, gold strips, pools and the lion on a black marble tower.

| Model | Close | Medium | Far | Limits |
|---|---|---|---|---|
| mansion | 39,214 | 6,909 | 2,035 | 60,000 / 24,000 / 7,200 |
| gate_lion | 11,478 | 1,774 | 568 | 12,000 / 3,200 / 960 |
| wall_piece, repeats every 5 m | 1,426 | 331 | 16 | 1,500 / 480 / 150 |

Files end in `_lod0` (close), `_lod1` (medium) and `_lod2` (far). `mansion_preview.jpg` shows the goal, with the real rooms behind the glass.

- `mansion.json`: for the game, in Unity coordinates. Collision boxes of everything outside (terrace, pools, tower, railings), the six doors, and places for cars and seats. The house walls are in `mansion_inside.json` and `mansion_wing.json`.
- `pools` in both JSON files (`mansion.json`, `mansion_wing.json`): the three swimming pools, 1.9 m deep, water area only. The model has no water surface there, because the game draws it. The ground needs a hole under each one.
- Doors are their own objects, hinge at the origin: `door_front_*`, `door_balcony_*` (bedroom to its terrace), `door_court_*` (back gallery to the courtyard).
- `glass` is one-sided and faces outwards. From inside it is not drawn, so the view is free. See-through glass shows the real rooms, because every window lines up with one.

Metres in one repeat: `tex_stone` 3, `tex_trim` 2, `tex_marble` 6, `water` 2, `tex_gold`, `tex_wood`, `tex_black_metal`, `tex_hedge` and `tex_leaf` 1.

```
python Tools/build_mansion_inside.py --wing INSIDE_DIR
python Tools/build_mansion_wing.py WING_DIR
python Tools/build_villa.py 0 OUT_DIR INSIDE_DIR WING_DIR          (0, 1 or 2 for the version)
python Tools/check_inside_walk.py INSIDE_DIR/mansion_inside.json WING_DIR/mansion_wing.json OUT_DIR/mansion.json
```
The gate and wall: `python Tools/build_gate.py Tools/data/lion.npz OUT_DIR 0`.
