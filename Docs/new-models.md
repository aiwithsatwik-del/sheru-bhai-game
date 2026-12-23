# Bringing in many models

## For the owner
1. Open `C:\SheruBhaiGame\Incoming\Models`.
2. Put each zip, untouched, into the folder of its kind: `buildings`, `cars`, `bikes`, `plants`, `props` (benches, lamps, signs, shops' things) or `people`. Make a folder if it is not there.
3. Best formats: GLB, or FBX with its pictures in the same zip. OBJ also works. A `.blend` or `.max` file alone does not.
4. Tell Claude "models are in".

One zip is one model. Keep the maker's licence or agreement inside the zip.

## For Claude and ChatGPT
Run `python Tools/bring_in.py` (or with Blender, see the top of the file), then menu "Sheru" 1. Only new or changed files are done again.

| Kind | Close up | Pictures | Place in the world |
|---|---|---|---|
| buildings | 20,000 | 1024 | inside of the road, facing it |
| cars, bikes | 15,000 | 1024 | parked at the roadside |
| plants | 4,000 | 512 | open land |
| props | 3,000 | 512 | beach walk |
| people | 18,000 | 1024 | waits for the skeleton (Tools/rig_biped.py) |

Medium has 40% and far 12% of that. `Game/Assets/Art/Props/report.md` lists every model as READY, CHECK (used, but look at the note) or STOP (not used). Look at each `preview.jpg`.
- STOP because of the licence: only the owner can solve it, with the maker's written permission.
- A car with separate wheels can be made drivable: copy how `Art/Kits/car_white_gold` and `CarPrefab` do it.
- Prepared models stay on the owner's PC. This repository is public, so `Game/Assets/Art/Props` and the zips are not uploaded.
