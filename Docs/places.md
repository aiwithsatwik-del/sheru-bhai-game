# The friend's 36 buildings

Made by the owner's friend (2026-12-31), made light by Claude with `Tools/places`. Folder: `Game/Assets/Art/places`.

**The models and pictures are not in this repository, because it is public.** They are on the owner's PC and in the project files (`places36/`, parts of one zip). Unpack them so that `Game/Assets/Art/places/places_basecolor.png` and `Game/Assets/Art/places/airport_terminal/airport_terminal.fbx` exist. Without them the game builds as before, only without these buildings.

## Where they stand
`Game/Assets/Art/places/places.json`: x, z, turn, and a height (empty means the height of the land). The front looks to +z before turning. Change a number, then menu "Sheru" 1.

## What is in one FBX
| Object | What it is |
|---|---|
| NAME_LOD0 | the outside from close by, material `places` (and `places_glass`) |
| inside | all rooms, drawn only together with LOD0 |
| part_... | everything that moves, with its origin on the hinge, or in the middle if it slides |
| NAME_LOD1, NAME_LOD2 | shells for the distance with their own baked pictures (1024 and 256: colour, normal, mask) |
| solid | the walls to bump into, never drawn |

Mask pictures: red is metal, green is shadow, blue is glow, alpha is smoothness.

## One set of pictures for all
`places_basecolor`, `places_normal` and `places_mask` hold 130 tiles in 16 x 9 fields. Unity makes a stack of them (Texture2DArray). The red mesh colour times 255 is the tile number (`Tools/places/mats.json`), the first UVs repeat freely inside a tile, and alpha is how clear glass is. So a building with 50 materials is one draw call. `NAME_bake` and `NAME_inside_bake` (second UVs) add soft shadow (red), worn edges (green) and dirt (blue). Shader: `Shaders/Places.shader`.

## Making them again, or new ones
`Tools/places`: `ext.py` takes the tiles out of the files, `prep.py` throws away what nobody can see and pulls surfaces apart that lie in each other, `build.py NAME` makes the three versions and bakes, `tidy.py NAME` cleans the baked pictures of the distant versions (always run it after build.py), `look.py NAME near,medium,far` renders them. The paths at the top are those of Claude's machine. Needs `pip install bpy embreex scipy pillow` and `npm install meshoptimizer`.
