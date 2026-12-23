# Sheru Bhai game

A free-roam mobile game for India, in Telugu, for ages 13 and over.

## Where every file goes

| Folder | What goes in it | Who adds files |
|---|---|---|
| `Incoming/Models` | Raw 3D models from Tripo | You |
| `Incoming/Voices` | Raw voices from ElevenLabs | You |
| `Art/UI` | Screens, buttons, icons, logo | Astra |
| `Art/Textures` | Ground, road, wall and cloth textures | Astra |
| `Art/Concepts` | Character pictures for Tripo, lighting pictures | Astra |
| `Audio/Settings` | Pitch and effects for each voice | Astra |
| `Audio/Final` | Finished voices | Claude |
| `Dialogue/Telugu` | Lines to paste into ElevenLabs, one folder per character | Claude |
| `Docs` | The GPT brief and the Tripo prompts | Claude |
| `Game` | The Unity project | Claude |

`PLAN.md` holds the tasks. `STATUS.md` holds the messages between Claude and Astra.

## How to name files

- Models: `sheru_high.glb` for the detailed one and `sheru_light.glb` for the light one. The names are in `Docs/tripo-prompts.md`.
- Voices: the same name as the text file. The voice for `sheru_001.txt` is `sheru_001.wav`.

## After you add files

They are only on your PC until they are sent to GitHub. Tell Astra in Codex: "Commit and push the new files in Incoming."
