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

## Triangle limits (light / medium / far)

| Model | Light | Medium | Far |
|---|---|---|---|
| Sheru | 12,000 | 4,800 | 1,440 |
| Other characters | 8,000 | 3,200 | 960 |
| Bikes and cars | 10,000 | 4,000 | 1,200 |
| Mansion, all pieces | 15,000 | 6,000 | 1,800 |
| Gate / fountain / palm | 3,000 / 4,000 / 1,500 | 40% | 12% |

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
