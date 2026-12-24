# Life in the Coast Cafe

The owner asked for this on 2026-12-24: people work in the kitchen, Sheru sits down, a man comes and talks very nicely to him because he is rich, he chooses from about 10 things, they hurry because it is Sheru Bhai and are there within 30 seconds, and they serve everybody else too. Then they ask for a tip, and Sheru gives 1 crore. ChatGPT builds it (G130 to G135 in CHATGPT_TASKS.md), Claude checks each step (C200 to C205). Where a task and this page differ, the task wins.

## What it should feel like

A café that lives without him: something is always on the fire, somebody always carries something. Then the richest lion in town comes in, and everybody stands a little straighter. Service is so fast and so polite that it is funny. Nobody is afraid of him, they love him. He never waits without seeing why, and he is never forced to do anything.

## Files

`Game/Assets/Scripts/Cafe/`, `Game/Assets/Editor/Cafe/`, `Game/Assets/Resources/Cafe/`, `Tools/cafe/`.

| File in Scripts/Cafe | What it does |
|---|---|
| `Cafe.cs` | The one component in the scene, `public static Cafe Now`. Who works, who sits where, the orders, when all of it sleeps. |
| `CafeGrid.cs` | Where people can walk, and the way from one place to another. Not a component. |
| `Worker.cs` | One cook, barista or waiter: walks, works, carries. Is an `ICanBeHit`. |
| `Guest.cs` | One guest at a table. |
| `SheruOrder.cs` | The steps of his order. |
| `CafeMenu.cs` | The menu on the screen. |
| `CafeSay.cs` | Short Telugu lines over a head. |
| `CafeTest.cs` | The automatic test, `SheruBhai.exe -cafetest FOLDER`. |

`Editor/Cafe/CafePart.cs` is a `MapPart` that builds nothing. In `Connect(game)` it puts one object "Cafe" at the top of the scene, makes the grid, copies `../Dialogue/Telugu/cafe_lines.csv` to `Assets/Made/cafe_lines.txt` as a TextAsset, and takes the seats from `SceneBuilder.Places()` with building `cafe`.

The code rules of Docs/street.md count here too: one component per file, `Start` and not `Awake` for the player and the screen, layer 2, `Time.deltaTime`, no memory for each frame, pools.

## Places

Metres in the café's own space, as in `Art/Kits/cafe/cafe.json` (Unity axes, floor y 0.30). In the world: the café stands at (-120, 0, 66), its turn is in `SceneBuilder.Town`. Claude tried these points on the finished café (main 1433233, boxes only): all are free and joined. Try them again in Unity, and again if furniture moves, and keep them in one table in `Resources/Cafe/work.json`: name, at, yaw, clips.

| Name | At (x, z) | Looks to | Who and what |
|---|---|---|---|
| `pan` | -6.98, -7.1 | -x | Cook: cook_pan, the iron pan with pakoras |
| `milk` | -6.98, -6.3 | -x | Barista: cook_stir, milk for chai |
| `dosa` | -6.98, -5.5 | -x | Cook: cook_dosa, the black plate |
| `chop` | -7.05, -4.35 | -x | Cook: cook_chop |
| `sink` | -7.05, -9.35 | -x | Second waiter or barista: wash_up |
| `hatch_in` | -4.1, -5.4 | +x | Kitchen side of the hatch: cook_bell |
| `hatch_out` | -2.7, -5.4 | -x | Shop side of the hatch, behind the counter: waiters take the tray |
| `seller` | from the kit, `cafe_seller` | from the kit | Barista: chai_pour, serves the counter |

The hatch joins kitchen and shop. Food goes through it, people do not. Around it the way is 8.7 m, so cook and barista stay in the kitchen while they cook, and waiters stay in front.

**Seats with service:** names that begin with `cafe_booth_`, `cafe_chair_`, `cafe_bench_`, `cafe_stool_`, `cafe_reading_`, `cafe_veranda_`. On all others (terrace, garden, swing, umbrellas, floor cushions) he sits without service, and `Toast("Order inside or on the veranda")` comes once per visit.

**Aim at where he really sits, not at the seat point.** After G98 the two differ: at benches he sits up to 0.45 m to the side of it, in booths 0.30 m inside the open end, and the veranda chairs look half towards the road with the table beside his knee. So when somebody has sat down (Sheru or a guest), take P = the place of his hips on the floor, and the way he looks now. `Tools/check_seats.py` shows how he gets into each seat. P counts for everything below, for the waiter's turn and for where the menu card and the plates go.

**The place to serve from:** the free grid point nearest to P, not behind his back, from which a line at 1.0 m height to P is clear. At most 1.2 m away, at booths 1.8 m: there the waiter stands at the open end. Look for it again for each order.

**Where the food stands:** on the table top nearest to P, found with rays down, up to 1.3 m away and never behind him, with 5 cm to the edge and to things that stand there already. If it is within 0.55 m in front of him, he eats from there. Otherwise (reading corner, veranda) the plate or glass he eats from goes into his left hand at chest height, and back onto the table when it is empty. The clips stay the same, and code moves the left hand like `HandHold` does.

## Walking

No NavMesh. `CafePart` makes a grid of 0.10 m over tea room, kitchen and veranda with the real colliders: a point is free when a capsule of radius 0.24 fits. At a doorway the grid goes through, also when a door is shut: a worker opens it with `Use(true, own place)`. The way is A* with fixed arrays, at most one search in each frame, then smoothed so nobody walks like a chess piece. From `hatch_out` it is 4 to 14 m to the seats in the tea room and 16 to 23 m to the veranda, so up to 7 seconds at 3.4 m/s.
- Nobody has a solid collider: a trigger capsule on layer 2, so punches find them and nobody ever blocks Sheru or a door.
- Two of them keep 0.5 m apart: the one without a tray steps aside or waits. Around Sheru and the bodyguards they walk in a small bow.
- Feet do not slide: `ClipPlayer.Move` with the real speed.

## The day in the café

| | Low | Medium | High |
|---|---|---|---|
| People who work | 3 (cook, barista, 1 waiter) | 4 | 4 |
| Guests | 2 | 4 | 6 |
| Triangles for all of them, with food | 15,000 | 26,000 | 40,000 |

- **Orders are real.** A guest sits, a waiter goes to him, takes the order, calls it to the kitchen, the cook makes it at the right place (dosa at the plate, pakora at the pan, chai at the milk and the counter), puts it on the hatch and rings, a waiter brings it. The guest eats for 40 to 70 seconds, pays and goes, or orders again. A waiter wipes the table and takes the empty plates to the sink. No order is only shown in one place.
- Guests leave and come through the front door only when the camera does not see the door, or they walk the real way from the garden gate. Nobody appears or disappears in the picture.
- When there is no order, everybody still has something to do: chop, wipe, wash up, sort cups, talk for a moment. Nobody stands for longer than 6 seconds. No two people play the same clip at the same moment.
- **Things in the hands** hang on the hand bones, are there from the frame in which he takes them, and stay where he puts them. Steam over hot food and the pan: one small soft picture sheet, at most 6 at once.
- **Sounds:** sizzling, bell, plates, soft voices without words, quiet, only within 12 m. Make them yourself, no foreign recordings.
- **When Sheru comes in:** the nearest waiter does namaste and says a line `greet`, two guests look at him, once per visit. Coming back within 3 minutes is the same visit.
- **Asleep:** farther than 60 m from the café nothing runs at all. From 60 to 25 m, or when `Rooms` does not draw the room they are in, only their steps in the order go on, without clips and without drawing.
- **Hit or punched:** he jumps aside or staggers, says a line `hey`, and goes on. A tray never falls on anybody. No coins, no quest progress. Once stars exist (G83), a punch counts like one on the street. After the second punch in a visit they do not serve him for 60 seconds.
- **In a fight, a race or a quest with a clock** nobody comes to his table.

## Sheru's order

Sitting is G96 and G98. `SheruOrder` needs a little more from `Resting`, which is your file as well: `public static Resting Now`, `Seat At` (null when he does not sit), and `bool Do(string clip, float seconds)`, which plays a seated clip in place of sit_idle and goes back to it. While an order is on he does not fall asleep (sit_nod). E, the stick and jump always let him get up, at every step.

| Step | What happens | Time |
|---|---|---|
| 1 Sees him | A waiter without a tray goes to him at once. If both carry something, one puts it down first. | there within 6 s of sitting down |
| 2 Welcome | namaste, then the lines `welcome`. After the first visit `again`. | 4 to 7 s, TALK or a tap goes on |
| 3 Menu | menu_give, the menu opens on the screen, Sheru plays sit_menu | as long as he likes |
| 4 Order | ORDER: sit_order, line `order`, the waiter says `hurry` and runs. The clock on the screen starts. | second 0 |
| 5 Kitchen | The waiter calls `shout` on the way. Cook and barista leave all else and answer (`kitchen`). They make exactly what he ordered, each at its place, at 1.3 times the speed of the clips. Sheru can see them through the hatch. Guests look and whisper (`guests`). | second 1 to 19 |
| 6 Bell | cook_bell. The tray holds what he ordered. | at the latest second 20, for the veranda second 18 |
| 7 Run | hurry_tray to his table. The second waiter goes on serving the others. | second 20 to 27 |
| 8 Serve | serve, line `serve`. Everything stands on the table. | **at the latest second 30** |
| 9 Eat | EAT: one bite or sip each press, or he goes on by himself every 4 s. After 3 bites of a thing it becomes its `_empty` model. Every thing gives 15 health. Line `tasty` once. The waiter stands 2 m away and is ready. | about 20 s |
| 10 Tip | When all is eaten, the waiter comes: ask_tip, line `ask_tip`. Sheru: sit_pay, line `give_tip`. At `pay N` the bill and **₹1,00,00,000** go off, two lines in the bank: "Coast Cafe: Masala dosa, Laddu" and "Coast Cafe: tip". The waiter's phone sounds, tip_shock, line `thanks`. All who work there clap for 3 seconds. | 10 s |
| 11 Free | Line `bye`. He may sit on, order again from step 3, or go. | |

- **Always in time.** Count from ORDER in game time. If the waiter is not on his way by second 21, or would come later than second 28, he takes a shorter way or a higher speed (up to 5 m/s). If that is not enough, and only when the camera does not see him, he is put on a point 4 m before the table. In the last resort the serving clip is shortened. The time is never missed, and nobody ever sees a trick.
- **If he gets up before the food comes:** the waiter stops, line `leaves`, the order is off, nothing to pay. If he gets up after that: he pays the bill (not the tip) as he goes, and the food is cleared away.
- **Too little money:** then he pays what he has. No debts and no scolding.
- **The tip is ₹1 crore each time**, a number in one place: `SheruOrder.Tip`. It comes by itself, as the owner told it, and needs no button.
- **Talking** uses `Talks`, so that the faces move. Add your conversations with `who = "cafe_waiter"` to `TalkBook.All` in `Start`, each with a `when` for its step, so that only one ever fits, and take them out in `OnDestroy`. Do not use `TalkBook.Special`: it belongs to the guide. The waiter's `Talker` is only switched on at Sheru's table. It turns him back to where he looked at the start of the game, so set his turn yourself afterwards. Sheru's talking clip must not pull him out of the seat: if `Player.Act` does that, add `if (Resting) return;` as its first line.
- **Bodyguards** keep the place to serve from free.

## The menu on the screen

The owner's plain style (G35): dark see-through panel, white words, one gold accent. On the right half, so Sheru and the waiter stay in the picture.
- Head "Coast Cafe", below it two columns with five things each: picture, name, price as `Money.Full`. Each at least 92 high at 1920 x 1080. A tap picks it (gold edge and a tick), another tap lets it go. At most 3 at once; a fourth: `Toast("The tray holds three")`.
- Below: the sum, `ORDER` (dark until something is picked), `NOT NOW`. NOT NOW closes it, line `leaves`, the waiter goes, and a small button MENU calls him again while Sheru sits.
- On a PC: 1 to 9 and 0 pick, Enter orders, Backspace is not now. These keys do nothing else while it is open.
- After ORDER a small line at the top in the middle: "Your order 0:24" counting down, and "Ready!" when it stands there. It gives way to a quest line and to a banner.
- During eating: the buttons EAT and GET UP. Nothing here covers the phone, the map or the money.
- Readable at 640 x 360 and on 20:9. The screens can be made again: listen to `Hud.Now.Built`.
- Things and prices come from `Resources/Cafe/menu.json` and are the same as on the board in the café.

## Words

Telugu only from `Dialogue/Telugu/cafe_lines.csv`, read as real CSV. The columns are the same as in guide_lines.csv: `talk` is the name used on this page. Lines with the same `talk` and different speakers are one conversation, in order. `greet`, `shout`, `kitchen`, `guests`, `hey`, `other_guest` are single lines over the head, picked in turn and never the same twice in a row. Never write or change Telugu yourself: ask in CLAUDE_TASKS.md.

## Test

`CafeTest` works like MotionTest.cs: it plays by itself, writes report.txt with PASS or FAIL and saves pictures. It puts the player's saved values (money, bank) back at the end, also after a fault.
1. The grid: every work place and the place to serve from at every seat with service can be reached from `hatch_out` and `hatch_in`. The list of ways with their lengths.
2. Ten minutes of the café at 4 times the speed: at least 12 guests served, nobody stuck, in a wall, in a table or in another person, nobody idle longer than 6 s, feet slide less than 3 cm a step.
3. Memory for each frame 0, all café code under 0.4 ms per frame on the PC, triangles as in the table, nothing runs beyond 60 m.
4. An order of three things at every seat with service, with the time from ORDER to the last plate: never over 30.0 s. The same with Sheru's guards standing around, with a full café and with slow motion.
5. The money: bill and tip exactly right, two lines in the bank, also with ₹50 on the account.
6. Leaving at every step, by getting up, teleport, a fighter and the phone: nothing stays behind (menu, clock, buttons, tray, Talker), and the next visit works.
7. Pictures of each step from the player's camera, and of the menu at 1920 x 1080, 1600 x 720 and 640 x 360.
