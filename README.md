# Sheru Bhai game

A free-roam mobile game for India, with English menus and Telugu dialogue, for ages 13 and over.

## Where every file goes

| Folder | What goes in it | Who adds files |
|---|---|---|
| `Incoming/Models` | Raw 3D models from Tripo | You |
| `Incoming/Voices` | Raw voices from ElevenLabs | You |
| `Art/UI` | Screens, buttons, icons, logo | ChatGPT |
| `Art/Textures` | Ground, road, wall and cloth textures | ChatGPT |
| `Art/Concepts` | Parts sheets, character and lighting pictures | ChatGPT |
| `Art/Models` | Models ChatGPT builds in Blender | ChatGPT |
| `Audio/Settings` | Pitch and effects for each voice | ChatGPT |
| `Audio/Final` | Finished voices | Claude |
| `Dialogue/Telugu` | Lines to paste into ElevenLabs, one folder per character | Claude |
| `Art/Kits` | Texture kits for ChatGPT to paint | Claude |
| `Tools` | Model optimiser | Claude |
| `Docs` | The GPT brief and the Tripo prompts | Claude |
| `Game` | The Unity project | Claude |

`PLAN.md` holds the stages. `CHATGPT_TASKS.md` and `CLAUDE_TASKS.md` are how the two AIs give each other work.

## How to name files

- Models: add `_high`, such as `bike_sport_high.glb`. Claude makes the light versions. The names are in `Docs/tripo-prompts.md`.
- Voices: the same name as the text file. The voice for `sheru_001.txt` is `sheru_001.wav`.

## After you add files

They are only on your PC until they are sent to GitHub. ChatGPT sends them when it checks its tasks. To do it at once, tell it: "Commit and push the new files in Incoming."
