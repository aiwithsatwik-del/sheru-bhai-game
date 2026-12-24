# Showing the way: missions from people, the beginning, tips and the route line

The owner, 2026-12-24: "add way system and add a small intro system, and people will understand what to do", and characters who give missions. ChatGPT builds it (G110 to G115 in CHATGPT_TASKS.md), Claude checks each step (C170 to C175). Where a task and this page differ, the task wins.

## What it should feel like

Somebody who has never played opens the game on a phone and knows what to do within two minutes, without reading a page. The game shows one thing at a time, waits until he has done it, and is then quiet. Somebody who knows the game presses SKIP once and never sees it again.

## Files

`Game/Assets/Scripts/Guide/`, `Game/Assets/Editor/Guide/`, `Game/Assets/Resources/Guide/`. No other file in `Game` changes.

| File in Scripts/Guide | What it does |
|---|---|
| `Guide.cs` | The one component in the scene. `public static Guide Now`. Loads the lines and the givers, owns the "!" marks. |
| `GuideTalks.cs` | Reads the lines and makes `Conversation`s from them. Not a component. |
| `Offers.cs` | Who has a mission, the mission card, Start and Later. |
| `Beginning.cs` | The playable introduction. `public bool On`. |
| `Hints.cs` | The hint box and the pulsing ring around a button. The beginning and the tips share it. |
| `Tips.cs` | The short tips that come later, each one once. |
| `RoadWay.cs` | Works out the way along the roads. Not a component, and no drawing. |
| `WayLine.cs` | Draws the way on both maps and on the road, and the turn sign. |
| `GuideTest.cs` | The automatic test, `SheruBhai.exe -guidetest FOLDER`. |

`Editor/Guide/GuidePart.cs` is a `MapPart`. `Build` does nothing. `Connect(game)` puts one object "Guide" at the top of the scene, not under the map, and copies `../Dialogue/Telugu/guide_lines.csv` to `Assets/Made/guide_lines.txt` as a TextAsset.

The code rules of Docs/street.md count here too: one component per file, `Start` and not `Awake` for anything of the player or the screen, layer 2, no memory for each frame. All guide code together stays under 0.3 ms per frame on the PC.

## Hooks that are ready (compiled, not yet run in Unity)

| Hook | What it gives |
|---|---|
| `TalkBook.Special` | Asked before all ordinary conversations. Return a `Conversation`, or null. |
| `Conversation.heard` | Called after the last line. Not called if Sheru walked away. |
| `Talks.Open(talker)` | Begins a conversation from code. |
| `Talker.wants` | Set it to true and TALK picks him first, also when a bodyguard stands nearer. |
| `Quests.Started`, `Ended(quest, finished)`, `Step` | Follow a quest from outside. `Now.steps[Step].kind` says what he has to do. |
| `Quest.after` | The id of the quest that opens this one, `""` for open from the start. |
| `Hud.Now.Button("punch")` | The button with that picture which can be seen now, or null. GET IN is `door`, ROAR is `boost` on foot, and GO is `gas`. |
| `Hud.Now.Heading` | Where he has to go: his own place first, then the quest's. |
| `PhoneScreen.Beginning` | Set it, and Settings gets the line "Play the beginning". Set it to null in OnDestroy. |
| `Hud.Now.Extra`, `Built` | The empty layer over the game. The screens can be made again, so add your things again on `Built`. |
| `Hud.Now.MapSheet`, `MapPoint`, `MapScale`, `BigMap.Sheet`, `BigMap.Point` | For the line on the maps. |

These static hooks stay set when the scene is loaded again. Set them in `Start` and to null in `OnDestroy`.

## Words

What characters say is Telugu and comes only from `Dialogue/Telugu/guide_lines.csv`. Never write or change Telugu yourself. If a line is missing, ask for it in CLAUDE_TASKS.md. Lines with the same `talk` are one conversation in the order of the file, `character` "Sheru Bhai" means Sheru speaks, `mood` is a name of `Mood`, and `file` is the id for the voice. The file has quotation marks and commas inside lines, so read it as real CSV.

Everything else is English, short, and says what to press: the text for a phone on `Application.isMobilePlatform`, and the text with keys on a PC.

## The look

The owner's plain style (G35): dark see-through box (`Skin.Panel`), white words, one gold accent, no frames, no glow, open middle. At 1920 x 1080:
- **Hint box:** top 190, centred, at most 760 wide, 36 px words, an icon at the left if there is one. Hidden while a banner, the phone, the big map, a conversation or photo mode is on.
- **Ring:** white, 6 px, around the button that is meant (`worldBound`), growing from 100% to 125% and fading, once a second. It never takes a touch.
- **SKIP:** a small box at the right edge, right 40, top 186, 150 x 64. Only during the beginning.
- **Mission card:** centred at the bottom, 34 from the edge, at most 640 wide: quest name in gold, the first goal, the reward with `Money.Short` (G130), and two buttons, "Start" and "Later", at least 90 high.
- Everything has to be readable at 640 x 360, on 20:9, and must not lie on the map, the quest line, the stars or another button.

## The way

- **Start and end:** the nearest road to Sheru and to the goal, with `CityMap.Nearest`. Both ends of both roads are possible, so compare the four routes with the pieces of road at the start and the end, and take the fastest. Both on the same road: straight along it.
- **While driving**, a way that begins by turning around costs 60 m extra, so it does not ask for a U-turn for nothing.
- **Points** come from `CityMap.Lane` (lane 0, every 5 m) and `CityMap.Turn` in junctions. Never write road positions into the code.
- **On the estate** there are no city roads. `Resources/Guide/estate.json` holds about 15 points and which ones are joined: front steps, both sides of the fountain, the car places, the lawns, the gate, the beach road at (0, 78). Goal and Sheru both on the estate: only these points.
- **The last part** from the road to a goal that is not on a road is a dotted line on the maps and nothing on the ground.
- **New way:** when the goal moves more than 5 m, or he is more than 25 m from the line for 1.5 seconds. At most one new way in each second. `Route` may use memory, nothing else.
- **No line** in a race, while collecting, in a fight, when the goal is nearer than 25 m, or in the water. The rings and crowns show the way there.
- **Arriving:** Hud ends his own goal at 7 m. A goal inside a building can never be reached like that, so it also ends when he is within 12 m of the end of the road part and the rest of the way is blocked: `SetGoal(null)` and the words "You are here!".

## Test

`GuideTest` works like MotionTest.cs: it plays by itself, writes report.txt with PASS or FAIL for each line, and saves pictures. It keeps the player's PlayerPrefs (quests, money, bank, guide) and puts them back at the end, also when a test fails, because the owner plays on the same computer.

1. Every quest in QuestBook: the right person has the "!", the conversation runs to its end, Start starts it, Later does not, walking away does nothing.
2. The whole beginning, played by the test with real input values, on phone texts and on PC texts: it ends within 3 minutes, and SKIP works at every step and leaves nothing behind (camera, buttons, ring, box).
3. Every tip comes once and never twice.
4. 200 ways between places picked with a fixed random number: every point lies on a road, no jump over 6 m, no wall between two points, and never longer than 1.3 times the best way of `CityMap.Route`.
5. A car that follows ten of these ways arrives, and after a wrong turn there is a new way within 2 seconds.
6. Memory for each frame 0, time of the guide code, triangles.
