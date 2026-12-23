# Plan

The game rules, story, cast and look are in `Docs/gpt-brief.md`. This file holds the stages and tasks.

Engine: Unity 6.7 LTS (6000.7.1f1), with Android Build Support. The owner is installing it. Nobody starts game code before the owner says yes to building.

## Stages

1. First playable: mansion, gate and beach road, with Sheru, one bike and one gold car. Test: steady 30 frames per second on a 3 GB phone.
2. Story and life: Sherini, Chhota Sheru, bodyguards, 5 quests, fights, first rival, garage, saving, traffic.
3. Full map: bazaar, village, hill road, stunt ground, 10 quests, the other friends and rivals.
4. Single-player release: all Telugu voices, music, Hindi and English text, store page.
5. Multiplayer: rooms, races, safe phrases, then typed chat with the language filter.
6. Voice chat: friends only, with reports and parent controls.

## Tasks for Stage 1

Y is the owner, A is Astra, C is Claude.

| Task | What to do | Needs first | Checked by |
|---|---|---|---|
| A1 | Explain the game back in a short summary | | Owner |
| A2 | Front, side and back pictures of Sheru | A1 | Claude, then owner |
| A3 | Pictures of the walking, driving and fight screens | A1 | Claude, then owner |
| Y3 | Make Sheru in Tripo | A2 | Claude |
| Y4 | Make the other seven Stage 1 models in Tripo | | Claude |
| Y5 | Make raw voices for the first 36 lines | | Astra |
| C1 | Set up the Unity project | Owner's yes | Owner |
| C2 | Build the texture kit and test it on one model | C1, Y4 | Astra |
| A4 | Cast sheet | A2 | Owner |
| A5 | Icons and buttons | A3 | Claude |
| A6 | Ground, road, wall and marble textures | A1 | Claude |
| A7 | Sky, colour and lighting pictures | A1 | Claude |
| C3 | Rig Sheru: walk, run, jump, punch, dance | Y3, C2 | Astra |
| C4 | Bike and car driving | C1, Y4 | Owner |
| C5 | Build the mansion and beach road | C2, A6, A7 | Astra |
| A9 | Choose voice pitch and effects | Y5 | Owner |
| C6 | Apply voice settings and add the voices | A9, C1 | Astra |
| C7 | First test build | C3, C4, C5, A5 | Astra |
| Y6 | Play it on a budget phone | C7 | |

Astra's tasks A8 and A10 to A12 are in `Docs/gpt-brief.md`.
