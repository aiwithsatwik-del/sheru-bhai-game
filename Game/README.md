# The Unity project

Claude writes this folder. Nobody else changes files here.

## Open it
1. Open this `Game` folder in Unity 6000.7.1f1 through Unity Hub.
2. In the top menu choose **Sheru > 1  Set up project and build the map**. This makes the settings, materials and the scene `Assets/Scenes/Estate.unity`.
3. Press Play. Keyboard: WASD to move, Shift to run or boost, Space to jump or hold the brake, F to get on and off, C punch, R roar, G dance, Q and E bike tricks, V camera view, Tab phone, right mouse button to look. A game controller works too: sticks to move and look, triggers to drive.
4. **Sheru > 2** makes the Android test app (needs Android Build Support). **Sheru > 3** makes the Windows test game.
5. **Sheru > 4** counts the triangles in four views and saves pictures in `Game/Builds/Pictures`.

Without opening Unity: `Unity.exe -batchmode -quit -projectPath Game -executeMethod SheruBhai.EditorTools.ProjectSetup.All -logFile setup.log`

## New art
Run `python Tools/to_unity.py` after new models, clips or textures arrive, then choose **Sheru > 1** again. The map is built by code, so changes made by hand in the scene are lost.

| Folder | What is in it |
|---|---|
| `Assets/Scripts` | The game: walking, bike, car, camera, weather, cheats, quests, phone and buttons |
| `Assets/Editor` | Project setup, import rules and the map builder |
| `Assets/Shaders` | Sky, sea and sparks |
| `Assets/UI` | Styles and the font (Barlow Condensed, SIL Open Font License) |
| `Assets/Resources/Hud` | White button icons, made by `Tools/hud_icons/make.js`. A few use Phosphor (MIT) shapes. |
| `Assets/Resources/Music` | Songs for the phone, made by `Tools/music/make.py` |
| `Assets/Art` | Made by `Tools/to_unity.py`. Do not edit. |

Code rule: every MonoBehaviour that the scene builder puts on an object needs its own file with the same name. Two in one file compile fine, but the built game crashes at the start.
