# bike_zx10r

Light version of "Kawasaki zx10r" by FREEZLER, licence CC-BY-4.0 (license.txt).
The licence allows commercial use with credit. The credit line must stay in the game's credits.

Triangles, close / medium / far: 17,781 / 7,001 / 3,188. The original has 339,936.
Files: `bike_zx10r_lod0.glb`, `_lod1`, `_lod2`, with their own textures: no word is close, `_medium`, `_far`.
`_orm` holds shadow in red, roughness in green, metal in blue. `_normal` is OpenGL style (green up).
Front is -Y in Blender, the ground is height 0, real metres.
Parts: Fairing_and_frame, Fork_and_bars (origin on the steering axis), Wheel_front (child of the fork) and Wheel_rear (origins on the axles). Seat, grips, pegs, steering axis and axles are in the .json file: Unity axes, x right, y up, z forward, metres.
Glass is a separate see-through material, `Bike_zx10r_glass`: draw it from both sides.
Makers' names and badges were taken off the paint. compare.jpg: original left, light version right.
Checked in Blender only, not in Unity.
