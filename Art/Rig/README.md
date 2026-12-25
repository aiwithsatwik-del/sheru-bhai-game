# The shared skeleton

One skeleton for every two-legged character. Bone names are Unity Humanoid names, so a clip made on Sheru also plays on the gorilla and everyone else.

| File | Use |
|---|---|
| `sheru_rigged.blend` | **Animate in a copy of this file.** Textures are inside it. |
| `sheru_rigged.fbx`, `sheru_rigged.glb` | Sheru with the skeleton, for Unity and for viewing |
| `example_clip.py` | A small tested example: key, plant the feet, export |
| `example_clip.fbx` | What the example makes. Only a breathing test, not the real idle. |
| `../../Tools/export_clip.py` | Bakes and exports a clip. Always export with this. |
| `pose_test.png` | The bends that were tested |

## Start here

```
blender -b Art/Rig/sheru_rigged.blend -P Art/Rig/example_clip.py
```

It must print `loop gap 0.00 mm` and `bake error` below 0.1 mm. Then copy its method for each clip. Render a few frames of every clip and look at them before you call it done.

## How the bones turn

Sheru faces -Y in Blender, his left is +X, and Z is up. All values below are local rotations from the rest pose (arms hanging a little out from the body).

**+X is always the natural bend.** It is the same sign on the left and the right side.

| Bone | +X does | Z does |
|---|---|---|
| Hips, Spine, Chest, UpperChest, Neck, Head | leans forward | +Z leans to his right |
| Shoulder | moves forward | left +Z and right -Z lift it |
| UpperArm | swings forward | left +Z and right -Z lift it out. 55 degrees gives a T-pose. |
| LowerArm | bends the elbow | leave at 0 |
| Hand | bends towards the palm | turns the wrist sideways |
| Finger bones | curl. About 65 on each makes a fist. | spread |
| UpperLeg | swings forward | left +Z and right -Z move it out |
| LowerLeg | bends the knee | leave at 0 |
| Foot, Toes | lift the toes up | turn sideways |
| ManeBack1, ManeBack2 | swing towards the front | swing sideways |
| Pendant | swings away from the chest | swings sideways |

Y twists any bone along its length. Hips location: local Y is up, so -Y crouches. Set `rotation_mode = "XYZ"` before you key Euler angles.

## Keep the feet planted

Each leg has two constraints that are off by default:

- `LeftLowerLeg` and `RightLowerLeg`: **Leg IK**
- `LeftFoot` and `RightFoot`: **Foot flat**

Set both to influence 1 and the foot follows `CTRL_LeftFoot` or `CTRL_RightFoot`. Move and turn those to make steps. `CTRL_LeftKnee` and `CTRL_RightKnee` aim the knees. They stand 2 m in front of him, so the knees stay in line with the feet. Leave them there for walking and running. You can key the influence. The four `CTRL_` bones never reach the game, because the export tool bakes them into the leg bones.

In loops that stay on the spot (walk, run), a planted foot slides backwards at a steady speed. Write that speed in metres per second in `clips.csv`, so the game can move him at the same speed.

## Rules

- 55 bones reach the game. Never rename, add, remove or move one in edit mode.
- 30 frames per second, one clip per file, named `sheru_<clip>.fbx`, in `Art/Animations`.
- Only Hips may have location keys. Never key scale.
- Do not export the mesh with a clip.
- Sunglasses follow Head, the watch follows LeftLowerArm, the chain follows UpperChest and the medallion follows Pendant. They need no keys. Swing Pendant and the two mane bones for follow-through, a few frames behind the body.
- Keep the head within about 20 degrees up or down. At 25 degrees a mane tip begins to poke out at the back.
- Sheru has no tail bones, because his model has no tail.
- His face moves with blend shapes, not bones. See "Faces" below.

## Gorilla bodyguard

`gorilla_bodyguard_rigged.blend`, `.fbx` and `.glb`. Same bone names, 52 bones, because he has no mane or medallion. Clips made for Sheru play on him. See `gorilla_bodyguard_pose_test.png`. Do not turn his head more than about 25 degrees, or a gap opens at the collar.

## Sherini

`sherini_rigged.blend`, `.fbx` and `.glb`. **Animate her in a copy of `sherini_rigged.blend`**, and export with the same `Tools/export_clip.py`. 56 bones reach the game: the shared ones without the mane and the medallion, plus `Tail1`, `Tail2`, `Tail3` and `Tail4`. Tail1 is at the hips and Tail4 is the tip. See `sherini_pose_test.png`.

- Her hips stand at 0.93 m. Turning values are the same as in the table above.
- The coat has no bones of its own. Each side follows its own thigh, so it opens by itself when a leg goes forward. No leg came through in four poses of a walk, four of a run and with one thigh lifted 85 degrees. Still look at the hem in every frame of a new clip.
- Earrings follow Head and the lotus clasp follows Spine. They need no keys.
- About 65 on each finger bone and 35 on each thumb bone closes the hand. The thumb then points forward. Turn it further over the fingers when a clip needs a tight fist.
- Tested with Sheru's walk and run, a fist, a raised arm, a bent elbow, a turned neck and a lifted leg. Not opened in Unity yet.
- Her face is in the close and medium versions, see "Faces". The bones did not change, so clips already begun in an older copy still fit. Her medium version uses the head of the close one, because a coarse face cannot be cut cleanly.
- Three versions: 10,664, 4,260 and 2,100 triangles. The names ending in `.001` and `.002` are the medium and far ones. Hide them while you animate.
- Made with `Tools/lods.mjs` (medium and far versions), `Tools/sherini/joints.py`, `Tools/rig_biped.py` and then `Tools/face/face.py` for the face. Her pictures with the mouth colours are in `Art/Kits/sherini`; the originals in `Art/Textures/sherini` stay as they were painted.

## Tiger Bhai, Kaal Bhai and Black Panther

`tiger_bhai_rigged`, `kaal_bhai_rigged`, `black_panther_rigged` (`.blend`, `.fbx`, `.glb`). 56 bones with the names above, so Sheru's clips fit; each has a tail of four bones. Triangles close, medium and far, mouth included: Tiger Bhai 17,931 / 7,150 / 2,149, Kaal Bhai 17,922 / 7,053 / 2,142, Black Panther 17,911 / 6,955 / 2,155.

They came as heavy models from Meshy without colours. How they were made, and how to make the next one:

1. `python Tools/bring_character.py HEAVY.glb NAME HEIGHT` makes it light and gives it UVs. `Art/Kits/NAME/NAME_regions.json` says what is fur, coat, boots.
2. `python Tools/paint_kit.py NAME` makes the painting kit for ChatGPT.
3. `python Tools/joints_from_shape.py NAME` finds the joints and fingers from `NAME_marks.json`.
4. `FACE=height,depth node Tools/lods.mjs Art/Kits/NAME/NAME_lod0.glb OUT 6000 2160`, then `python Tools/rig_biped.py`.
5. Write `NAME_face.json` (read the mouth from `Tools/face/unwrap.py`), `python Tools/face/maps.py NAME`, `python Tools/face/face.py Art/Rig/NAME_face.json`.
6. A line for NAME in `Tools/to_unity.py` and in `ArtImport.Characters`, then `python Tools/to_unity.py NAME`.

The paint: `Art/Textures/NAME/owner_sheet.png` is the sheet as the owner painted it. `python Tools/fit_sheet.py NAME Art/Textures/NAME/owner_sheet.png` lines every part up, repairs the parts listed in `Art/Kits/NAME/NAME_repairs.json` and makes the normal and orm maps. Then `Tools/face/maps.py NAME` and `Tools/to_unity.py NAME`. Kaal Bhai's right coat front wears the mirrored paint of the left one (`Tools/mirror_uv.py`).

## Faces

Sheru, the bodyguard, Sherini, Tiger Bhai, Kaal Bhai and Black Panther can talk, blink and show moods. The face is ten blend shapes in the close and medium versions, so the skeleton has no new bones and every old clip still fits:

`jaw_open` `mouth_wide` `mouth_round` `mouth_bite` `smile` `sad` `blink_left` `blink_right` `brow_up` `brow_down`

- The game moves them (`Game/Assets/Scripts/Face.cs`). **Do not key them in body clips.**
- `Tools/face/face.py` makes them from `NAME_face.json`: it cuts the lips open, adds the inside of the mouth, teeth and tongue, and paints their colours into an empty spot of the texture (`"patch"`, in pixels of a 1024 map).
- `Tools/rig_biped.py` makes the files without a face. If you ever run it again, run `python Tools/face/face.py Art/Rig/NAME_face.json` straight after it, then `python Tools/to_unity.py NAME`.
- If the base colour, normal or orm picture is painted again, keep that spot, or run both steps again.

## Not tested yet

The skeleton and the example were loaded back into Blender and matched. They have not been opened in Unity yet.

## For Claude: a new character

`python Tools/rig_biped.py JOINTS.json OUT_DIR LOD0.glb LOD1.glb LOD2.glb`. Only the joint positions change. Start from `sheru_joints.json`.

If the body is made from Sheru's body, copy his skin weights with `weights_from` in the joint file. It bends much better than automatic weights. `Tools/gorilla/joints.py` shows how.
