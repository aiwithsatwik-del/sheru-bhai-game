# Cutscene: ten news vans

The owner, 2026-12-24: after the ₹1 crore tip Sheru goes outside, and news vans race up and drift to a stop, "like in movies". **10 vans (the owner, 12:08 UTC, no longer 30), and 3 people from each: a reporter with a microphone, a camera man, and one with the sound pole or the lamp. So 30 people crowd around him.** They set up, praise him and ask questions. Sheru is nonchalant and has aura. It has to look very good. ChatGPT builds it (G136).

## The feeling

The whole world goes crazy, and one lion does not. Everything around him is fast, loud and shaking. He is slow, quiet and in the middle of the picture. That contrast is the joke and the beauty of it. He never hurries, never looks surprised, never smiles more than a corner of his mouth.

## When it plays

- After a tip of ₹1 crore, when he steps out of the front door, or off the veranda, on foot. Not if he already left through the garden more than 25 m away.
- The first time always, then after every fifth tip, so it stays special. Number kept in PlayerPrefs `"news"`. The other times two people outside only clap and wave.
- Not during a quest, a fight, police stars or a race. Then it waits for the next tip.
- **SKIP** at the top right from the first second, always. Skipping ends at the same place as watching.

## The film: about 50 seconds

Black bars glide in, the buttons go. Each shot has a clear reason. Lengths are a start, cut to the music.

| Shot | s | Picture | Sound and words |
|---|---|---|---|
| 1 | 3 | Inside the door, behind him: the door opens, bright light, his shape. He stops on the step and pulls his cuff straight. | Quiet. Sea, one bird. |
| 2 | 2 | Close: his eyes. He hears something and looks left without moving his head. | Far away engines, growing. |
| 3 | 5 | Low on the road, long lens: vans come out of the heat haze, one, three, then all ten, five from each side, wheel to wheel. | Engines, drums begin. |
| 4 | 4 | High from above, turning: **the drift.** All ten throw their tails out, slide sideways with smoking tyres and stop in a perfect half circle, noses out, one after the other on the beat, like a dance. | Brakes on the beat. |
| 5 | 4 | Wheel height, slow motion for 1 s: a van drifts straight at us, front wheels turned against the slide, stones and smoke fly, it stops 1 m from the camera. The door flies open and three people jump out, the camera man over us. | Tyres, then door and cable. |
| 6 | 5 | Fast cuts, under 1 s each: tripod legs snap open, lamp goes on, cable rolls out, microphone is switched on, a reporter fixes her hair in the mirror, the sound pole swings in. Thirty people run together and push for the best place. | A click on each beat. |
| 7 | 3 | From behind the crowd, over shoulders and cameras: all lamps go on at once, and he stands in the light. | Everything stops. One second of silence. |
| 8 | 6 | Slow motion, low, camera going back in front of him: he walks down the steps to the microphones, coat moving, camera flashes behind. | Deep bass, his theme. |
| 9 | 14 | Questions and answers, `news` lines: reporter from the front, he a little from below, each time shorter. She is excited, he is calm. | Lines in Telugu. |
| 10 | 3 | The receptionist and the chef in the café door, arms around each other, she holds up her phone. | `news_host` |
| 11 | 4 | He takes one step past the microphones, stops, does not turn round, last line, walks on. The reporters look at each other. | `news_last`, then the drums come back once. |
| 12 | 3 | High and wide: he walks out of the ring of lamps and vans, small and calm. The bars open, and the player has him again in the same movement. | |

**Aura:** the background always moves faster than he does. He is never cut off at the edge, always sharp, with a soft light from behind on his mane. No glowing ring and no lightning around him. The flashes stay soft: at most 3 bright ones in a second, never the whole screen white.

## Places and movement

- `news.json`: 10 places for vans on the road and its edges in front of the café, in one half circle, with the way of each, and 30 places for the people in three rows: low, standing, and behind them on van steps and roofs. Found once with the real colliders, looked at in a top view, and 4 spare places. The people leave 5 m free in front of the steps. No van on the café's ground, in a tree, in the sea or in another van.
- Vans follow curves with wheels that turn and steer. **A real drift:** the tail swings out 50 to 80 degrees while the van still slides along its old way, front wheels steer against it, the body leans to the outside and rocks twice after the stop, the back wheels smoke. Each van has its own angle and moment, and two cross close to each other without touching. No physics and no `Vehicle`. Smoke for the nearest four (two on Low), curved tyre marks for all, which fade after the scene.
- Before shot 3 the place is made free out of the picture: traffic stops 80 m away, Sheru's own vehicle and the guards' car stay where they are and the vans use the spare places. Bodyguards stand to the left and right behind him, hands folded.
- **The crowd** stands close, 1.6 m from him in the front, and makes way when he walks: it opens in front of him and closes behind him. Nobody touches him, nobody stands in another person, no two do the same at the same moment.
- At the end crews pack in the background while the player already plays. The vans drive off within 25 s and disappear only where nobody looks. If he drives away, they go at once when out of the picture. They never block the road for him.

## How heavy

| | Low | Medium | High |
|---|---|---|---|
| Vans close / medium / far | 1 / 3 / 6 | 2 / 4 / 4 | 3 / 7 / 0 |
| News people, always 30: close / medium / far | 2 / 6 / 22 | 3 / 12 / 15 | 6 / 16 / 8 |
| Whole picture in every shot, at most | 300,000 | 450,000 | 600,000 |

- Close versions only for the vans a shot shows from under 10 m. All vans share one mesh for each distance and one material, drawn together. People in the far version move only every third frame, and on Low the last row uses still poses.
- The rooms of the café are not drawn after shot 1. Shadows only for him, the front row and the lamps as one soft light. No real lamp on Low, lit pictures instead.
- Load models, sound and people while he eats (in small pieces, no jerk), and free everything afterwards. At least 30 pictures a second on Low.

## Clips

`Art/Animations/news/`: camera_jump_out, crew_jump_out (1.2 s), crowd_push (loop, on the toes, pushing for a place), step_aside (0.8 s), camera_run (loop, camera on the shoulder), camera_film (loop), tripod_set (1.2 s), sound_pole (loop), lamp_set (1 s), reporter_run (loop), reporter_hair (1.2 s), reporter_ask (loop, microphone towards him), reporter_wow (1.5 s), clap (loop).
`sheru_`: aura_stop (2 s, stops, straightens his cuff), aura_walk (loop, 0.9 m/s, for the slow motion; from the walk of G57, even calmer), aura_stand (loop, one hand in the pocket, weight on one leg), aura_answer (2 s, chin a little up, one small movement of the hand), aura_leave (2 s, passes the microphones without a look). Rules as in G132.

## Code

- `NewsScene.cs` plays the shots from `news.json` (time, camera from and to, field of view, who does what), so shots can be changed without code. `CutCamera.cs` moves the camera with soft starts and ends, a little hand shake only in shots 5 and 6, and never goes through a wall. `NewsVans.cs` drives the vans.
- One method `End()` for the end, SKIP, teleport, phone, app in the background and `OnDestroy`: follow camera on again with `Snap()`, buttons, bars, sound, slow motion, traffic and Sheru's place right, controls free. He always ends on free ground, 6 m in front of the steps.
- Nobody can hit him or be hit during the film. The phone does not open.
- Talking moves the faces like `Talks` does. The lines come from `Dialogue/Telugu/cafe_lines.csv`, with the words at the bottom, readable at 640 x 360. A shot waits until its line can be read. His first answer and his last one speak of tea and stay the same when he ordered something else: he does not explain himself.
- Music: 50 s of our own, drums and deep bass with a South Indian touch, `Resources/Music/news.ogg`. Not like any known film song.

## Tests (part of CafeTest)

8. The whole film on Low, Medium and High: pictures a second, triangles and draw calls for each shot, one picture of each shot. No van in another van, wall, tree or in Sheru.
9. SKIP at every half second, also during slow motion, and with the app sent to the background: every time all is as it was, he stands on free ground and nothing stays on the road after 30 s, no people, vans, smoke or marks.
10. By day, sunset, night and rain, with his car and bike parked in front, with and without bodyguards, from the door and from the veranda. It plays the first time, then after five more tips, and not during a quest or a fight.
