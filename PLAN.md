# Plan

The game rules, story, cast, look and model pipeline are in `Docs/gpt-brief.md`. Live tasks are in `CHATGPT_TASKS.md` and `CLAUDE_TASKS.md`.

Engine: Unity 6.7 LTS (6000.7.1f1) with Android Build Support. The owner said yes to building on 2026-12-23. Models come first while Unity installs.

## Stages

1. First playable: mansion, gate and beach road, with Sheru, one bike, one gold car and the first cheat codes. Test: steady 30 frames per second on a 3 GB phone.
2. Story and life: Sherini, Chhota Sheru, bodyguards, 5 quests, fights, first rival, garage, saving, traffic.
3. Full map: bazaar, village, hill road, stunt ground, 10 quests, the other friends and rivals.
4. Single-player release: all Telugu voices, music, Hindi and English text, store page.
5. Multiplayer: rooms, races, safe phrases, then typed chat with the language filter.
6. Voice chat: friends only, with reports and parent controls.

## Models without Tripo

The owner's Tripo credits ran out on 2026-12-23. Sheru was already made. ChatGPT builds the bike, car, fountain and palm in Blender. Claude builds the mansion, gate, wall and gorilla bodyguard.

Buildings should look as good as Tripo or better. The bike and car should be clean but with less fine detail. Animal faces will look weaker, starting with the gorilla. If the owner buys more credits, spend them on character heads first: gorilla, Sherini, Chhota Sheru, then the rest of the cast.

## Triangle budget for the whole view

The owner decided this on 2026-12-23. It counts everything the camera draws in one frame: map, characters, vehicles, traffic and shadows.

- Aim for 100,000 to 300,000 triangles in each frame on budget phones.
- Never go over 400,000.
- Claude puts a triangle and FPS counter in the test build and checks it on a real budget phone.

## Triangle limits for one model (close / medium / far)

| Model | Close | Medium | Far |
|---|---|---|---|
| Sheru | 20,000 | 8,000 | 2,400 |
| Other characters | 12,000 | 4,800 | 1,440 |
| Bikes | 15,000 | 6,000 | 1,800 |
| Cars | 20,000 | 8,000 | 2,400 |
| Mansion, all pieces | 30,000 | 12,000 | 3,600 |
| Fountain | 8,000 | 3,200 | 960 |
| Palm | 2,500 | 1,000 | 300 |
| Gate | 3,000 | 1,200 | 360 |
| Wall piece | 500 | 200 | 60 |

These are the most allowed, not targets. Finished models stay as they are. Only the player, his vehicle and one or two things beside him use the close version at once. Everything else uses medium or far.

Go lower whenever the picture looks the same on a phone.

## Animations

- Sheru: boss walk, run, sprint, jump with flip, landing roll, lean on car, sit on throne, wave, selfie, lion roar.
- Dances: four full-body dances that loop.
- Bike: get on, get off, lean, wheelie, stoppie, stand-up stunt, funny fall and get up.
- Car: door open, get in, get out, one-hand steering.
- Fights: three punches, two kicks, block, dodge, throw, slow-motion finisher, dizzy sit-down.
- Extra movement: mane, coat, chain and tail move by themselves, with a cheaper version for budget phones.

## Cheats

200 cheats, typed as phone numbers in the Dialer app on Sheru's phone. Every number is 74378 (SHERU on the keys) plus three digits. The full list and rules are in `Docs/cheat-codes.md`. The 20 marked "first" go in the first playable build. Single player only.
