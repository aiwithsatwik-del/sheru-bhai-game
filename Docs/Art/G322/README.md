# G322 · Vehicle horns

Tested in an isolated Unity 6000.7.1f1 estate project based on 3ffe8ce. The [asset measurements](levels.csv) cover the decoded Ogg files. [Credits](../../../CREDITS.md) list the original Sound effects and edits for each. The supercar combines retuned SUV and bike layers.

## Results

| Check | Result |
|---|---|
| Stock model lookup | 16 distinct effect and pitch pairs for 11 car and 5 bike IDs |
| Load from Resources in Play Mode | 13/13 effects, three mono 44.1 kHz sections each |
| FFmpeg loudness | −16.03 to −15.99 integrated LUFS, highest peak −2.41 dBTP |
| Compressed size | 14,022 to 32,261 bytes per file, limit 150,000 |
| Offline loop join | All 13 jumps smaller than the largest ordinary sample step of their loops |
| H down and up | Sustain active while held, all sources stopped after release |
| Touch callback pressed and released together | Still active at 65 ms, finished by 465 ms |
| Closed car and overhead test collider | Low-pass and echo on, both off outside after removing cover |
| Gate guard 4 m away and piloted bike 9 m away | Guard played jump_start and bike answered |
| Workshop | 7/7 preview selections matched, stock plus six upgrades |

The tests used a virtual keyboard, the HUD callback and the game's audio components. They did not measure an actual phone speaker or final mix. The guard and pilot were placed for the test. Recheck with street populations when G80 and G82 arrive.

## Recheck in game

1. Tap H, then hold it for several seconds and release. Repeat with HORN. Listen for the initial attack, steady loop and release. A tap only plays a short beep. Swap between a car and a bike.
2. With the workshop open, preview stock and all six choices. Ship is appended to keep older save indices intact. Verify the chosen horn after restarting.
3. Compare a closed driver's seat with a distant chase camera. The cabin filter is 1,750 Hz. Follow a horn from 8 m to 32 m to check logarithmic falloff. Drive under cover to hear a 125 ms echo. Cover detection uses an overhead ray up to 12 m.
4. Try near an idle talker and a piloted vehicle. Reactions have a three-second cooldown. Workshop previews and replies should never trigger another reply.

Keep the section boundaries in Horn.cs in sync with levels.csv if remastering. The old procedural workshop generator would overwrite the edited sounds.
