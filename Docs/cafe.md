# Life in the Coast Cafe

The owner asked for this on 2026-12-24 and told the full story at 12:05 UTC. **Two people work here: a receptionist at the register and a chef in the kitchen.** There are no waiters. ChatGPT builds it (G130 to G136 in CHATGPT_TASKS.md), Claude checks (C200 to C206). The cutscene afterwards is in Docs/cafe_news.md. Where a task and this page differ, the task wins.

## What it should feel like

A small café that lives without him. Then the richest lion in town sits down, and two people nearly burst with joy. She is so fast, so excited and so polite that it is funny. He is the calm in the middle: slow, relaxed, never impressed. Nobody is afraid of him, they love him. He never waits without seeing why, and he is never forced to do anything.

## Files

`Game/Assets/Scripts/Cafe/`, `Game/Assets/Editor/Cafe/`, `Game/Assets/Resources/Cafe/`, `Tools/cafe/`.

| File in Scripts/Cafe | What it does |
|---|---|
| `Cafe.cs` | The one component in the scene, `public static Cafe Now`. Who works, who sits where, the orders, when all of it sleeps. |
| `CafeGrid.cs` | Where people can walk, and the way from one place to another. Not a component. |
| `Worker.cs` | The receptionist or the chef: walks, works, carries. Is an `ICanBeHit`. |
| `Guest.cs` | One guest at a table. |
| `SheruOrder.cs` | The steps of his order. |
| `CafeMenu.cs` | The menu on the screen. |
| `CafeSay.cs` | Short Telugu lines over a head. |
| `NewsScene.cs`, `NewsVans.cs`, `CutCamera.cs` | The cutscene, see Docs/cafe_news.md. |
| `CafeTest.cs` | The automatic test, `SheruBhai.exe -cafetest FOLDER`. |

`Editor/Cafe/CafePart.cs` is a `MapPart` that builds nothing. In `Connect(game)` it puts one object "Cafe" at the top of the scene, makes the grid, copies `../Dialogue/Telugu/cafe_lines.csv` to `Assets/Made/cafe_lines.txt` as a TextAsset, and takes the seats from `SceneBuilder.Places()` with building `cafe`.

The code rules of Docs/street.md count here too: one component per file, `Start` and not `Awake` for the player and the screen, layer 2, `Time.deltaTime`, no memory for each frame, pools.

## Places

Metres in the café's own space, as in `Art/Kits/cafe/cafe.json` (Unity axes, floor y 0.30). In the world: the café stands at (-120, 0, 66), its turn is in `SceneBuilder.Town`. Claude tried these points on the finished café (main 1433233, boxes only): all are free and joined. Try them again in Unity, and again if furniture moves, and keep them in one table in `Resources/Cafe/work.json`: name, at, yaw, clips.

| Name | At (x, z) | Looks to | Who and what |
|---|---|---|---|
| `pan` | -6.98, -7.1 | -x | Chef: cook_pan, the iron pan with pakoras |
| `milk` | -6.98, -6.3 | -x | Chef: cook_stir, milk for chai |
| `dosa` | -6.98, -5.5 | -x | Chef: cook_dosa, the black plate |
| `chop` | -7.05, -4.35 | -x | Chef: cook_chop |
| `sink` | -7.05, -9.35 | -x | Either of them: wash_up |
| `hatch_in` | -4.1, -5.4 | +x | Kitchen side of the hatch: plate_up, cook_bell. She shouts here and takes the tray here in a hurry |
| `hatch_out` | -2.7, -5.4 | -x | Shop side of the hatch, behind the counter: she takes the other guests' trays |
| `seller` | from the kit, `cafe_seller` | from the kit | Receptionist: her place at the register |

The hatch joins kitchen and shop. Food goes through it, people do not. Around it the way is 8.7 m. The chef stays in the kitchen. For Sheru she runs all the way into the kitchen, because the owner wants to see it. For the other guests she uses the hatch.

**Seats with service:** names that begin with `cafe_booth_`, `cafe_chair_`, `cafe_bench_`, `cafe_stool_`, `cafe_reading_`, `cafe_veranda_`. On all others (terrace, garden, swing, umbrellas, floor cushions) he sits without service, and `Toast("Order inside or on the veranda")` comes once per visit.

**Aim at where he really sits, not at the seat point.** After G98 the two differ: at benches he sits up to 0.45 m to the side of it, in booths 0.30 m inside the open end, and the veranda chairs look half towards the road with the table beside his knee. So when somebody has sat down (Sheru or a guest), take P = the place of his hips on the floor, and the way he looks now. `Tools/check_seats.py` shows how he gets into each seat. P counts for everything below, for her turn and for where the plates go.

**The place to serve from:** the free grid point nearest to P, not behind his back, from which a line at 1.0 m height to P is clear. At most 1.2 m away, at booths 1.8 m: there she stands at the open end. Look for it again for each order.

**Where the food stands:** on the table top nearest to P, found with rays down, up to 1.3 m away and never behind him, with 5 cm to the edge and to things that stand there already. If it is within 0.55 m in front of him, he eats from there. Otherwise (reading corner, veranda) the plate or glass he eats from goes into his left hand at chest height, and back onto the table when it is empty. The clips stay the same, and code moves the left hand like `HandHold` does.

## Walking

No NavMesh. `CafePart` makes a grid of 0.10 m over tea room, kitchen and veranda with the real colliders: a point is free when a capsule of radius 0.24 fits. At a doorway the grid goes through, also when a door is shut: a worker opens it with `Use(true, own place)`. The way is A* with fixed arrays, at most one search in each frame, then smoothed so nobody walks like a chess piece. From `hatch_out` it is 4 to 14 m to the seats in the tea room and 16 to 23 m to the veranda, from the kitchen side of it 9 to 17 m and 18 to 25 m. At her sprint of 4.5 m/s that is at most 6 seconds.
- Nobody has a solid collider: a trigger capsule on layer 2, so punches find them and nobody ever blocks Sheru or a door.
- Two of them keep 0.5 m apart: the one without a tray steps aside or waits. Around Sheru and the bodyguards they walk in a small bow.
- Feet do not slide: `ClipPlayer.Move` with the real speed.

## The day in the café

| | Low | Medium | High |
|---|---|---|---|
| People who work | 2 | 2 | 2 |
| Guests | 2 | 4 | 6 |
| Triangles for all of them, with food | 14,000 | 24,000 | 36,000 |

- **Orders are real.** A guest sits, she goes to him, takes the order, calls it through the hatch, the chef makes it at the right place (dosa at the plate, pakora at the pan, chai at the milk), rings, and she brings it. Two people cannot serve six at once, so guests come one after the other. The guest eats for 40 to 70 seconds, pays and goes, or orders again. She wipes the table and takes the empty plates to the sink. No order is only shown in one place.
- Guests leave and come through the front door only when the camera does not see the door, or they walk the real way from the garden gate. Nobody appears or disappears in the picture.
- When there is no order, everybody still has something to do: chop, wipe, wash up, sort the register, talk for a moment. Nobody stands for longer than 6 seconds. No two people play the same clip at the same moment.
- **Things in the hands** hang on the hand bones, are there from the frame in which he takes them, and stay where he puts them. Steam over hot food and the pan: one small soft picture sheet, at most 6 at once.
- **Sounds:** sizzling, bell, plates, soft voices without words, quiet, only within 12 m. Make them yourself, no foreign recordings.
- **When Sheru comes in:** she calls a line `greet` from the register with a wave, two guests look at him, once per visit. Coming back within 3 minutes is the same visit.
- **Asleep:** farther than 60 m from the café nothing runs at all. From 60 to 25 m, or when `Rooms` does not draw the room they are in, only their steps in the order go on, without clips and without drawing.
- **Hit or punched:** he jumps aside or staggers, says a line `hey`, and goes on. A tray never falls on anybody. No coins, no quest progress. Once stars exist (G83), a punch counts like one on the street. After the second punch in a visit they do not serve him for 60 seconds.
- **In a fight, a race or a quest with a clock** nobody comes to his table.

## Sheru's order

Sitting is G96 and G98. `SheruOrder` needs a little more from `Resting`, which is your file as well: `public static Resting Now`, `Seat At` (null when he does not sit), and `bool Do(string clip, float seconds)`, which plays a seated clip in place of sit_idle and goes back to it. While an order is on he does not fall asleep (sit_nod). E, the stick and jump always let him get up, at every step.

| Step | What happens | Time |
|---|---|---|
| 1 Sees him | As soon as he sits: spot_boss at the register, then sprint to his table, skid_stop. If she carries something, she puts it on the next table first. | there within 6 s |
| 2 Asks | namaste, then the lines `welcome` ("What would you like, sir?"). After the first visit `again`. | 3 to 6 s, a tap goes on |
| 3 Menu | The big menu opens. He plays sit_menu, she ask_order. | as long as he likes |
| 4 Order | ORDER: sit_order, line `order`, she says `hurry` and sprints off. The clock starts. | second 0 |
| 5 Shout | In the kitchen door: shout_door, line `shout`: "Sheru Bhai is here!" | about second 3, at the latest 6 |
| 6 Chef | no_way, lines `chef` ("Are you kidding me? Really? Wow, I'll make it fast!"). Then he works at 1.3 to 2 times the speed at the places that fit the order. | to second 9 |
| 7 Whispers | She waits with hop_wait, they whisper (`whisper`), guests whisper too (`guests`). | between 9 and 18 |
| 8 Ready | She takes the plate or tray that fits **the number of things**: 1 small plate, 2 or 3 medium tray, 4 to 6 large tray, 7 to 10 the feast tray. plate_up, everything chosen lies on it, cook_bell. | at the latest second 20, for the veranda 18 |
| 9 Run | sprint_tray to his table, skid_stop, and not a drop is lost. | to second 27 |
| 10 Serve | serve, line `serve`. | **at the latest second 30** |
| 11 Eat | He eats and drinks every chosen thing with the clip that fits it, two bites or sips each. EAT takes the next one, otherwise he goes on by himself after 2 s. Then it becomes its `_empty` model. 15 health each. Line `tasty` once. DONE ends it at any time. She is back at the register and looks over. | 6 s for each thing |
| 12 Bill | She comes: bill, line `bill` with the sum on the screen. sit_pay, at `pay N` the bill goes off: "Coast Cafe: Masala dosa, Laddu". | 5 s |
| 13 Tip | ask_tip, line `ask_tip`. He says `give_tip`, and **₹1,00,00,000** go off: "Coast Cafe: tip". Her phone sounds, tip_shock, line `thanks`, and she shouts it to the kitchen (`tell_chef`). The chef looks out of the hatch with no_way. | 10 s |
| 14 Free | Line `bye`. He may sit on, order again from step 3, or go. When he goes outside, the news vans come: Docs/cafe_news.md. | |

**The camera helps to tell it.** Steps 5 to 7 happen where the player cannot always look. So after ORDER a small picture (a quarter of the width, top right under the buttons, thin white edge) shows the kitchen: her shout, the chef's face, the cooking. A tap makes it large, another tap small. On Low there is no second picture, because it draws the scene twice. Instead the camera itself cuts to the kitchen from second 3 to 12 and comes back. The player can end that with a touch.

- **Always in time.** Count from ORDER in game time. If she is not on her way by second 21, or would come later than second 28, she takes a shorter way or a higher speed (up to 5.5 m/s). If that is not enough, and only when the camera does not see her, she is put on a point 4 m before the table. In the last resort the serving clip is shortened. The time is never missed, and nobody ever sees a trick.
- **If he gets up before the food comes:** she stops, line `leaves`, the order is off, nothing to pay. If he gets up after that: he pays the bill (not the tip) as he goes, and the food is cleared away.
- **Too little money:** then he pays what he has. No debts and no scolding.
- **The tip is ₹1 crore each time**, a number in one place: `SheruOrder.Tip`. It comes by itself, as the owner told it, and needs no button.
- **Talking** uses `Talks`, so that the faces move. Add your conversations with `who = "cafe_host"` to `TalkBook.All` in `Start`, each with a `when` for its step, so that only one ever fits, and take them out in `OnDestroy`. Do not use `TalkBook.Special`: it belongs to the guide. Her `Talker` is only switched on at Sheru's table. It turns her back to where she looked at the start of the game, so set her turn yourself afterwards. Sheru's talking clip must not pull him out of the seat: if `Player.Act` does that, add `if (Resting) return;` as its first line.
- **Bodyguards** keep the place to serve from free.

## The menu on the screen

The owner wants it "like GTA 6 selection theme". So: bold, cinematic, sure of itself, like the choosing screens of the newest big open-world games. **Our own design:** no logo, letters, picture, sound or screen layout taken from GTA or any other game.
- **The whole screen.** The café behind it gets dark and warm (a colour layer from deep violet to coral, like the last light at our beach, no costly blur). The camera glides in 0.4 s to a low shot of Sheru leaning back at the left edge. He is part of the design.
- **The chosen thing is the star:** a large picture of the food, about 45 percent of the height, a soft light behind it, its name in very large, narrow capitals, slightly slanted, running partly behind the food, and the price in gold.
- **Ten cards** in one row along the bottom, 2 rows of 5 on narrow screens. Each has its picture, name, price, and a small number once it is in the order. The card in focus is larger and lit.
- **Several things:** a tap on a card puts it in focus and into the order, a second tap takes it out. All ten can be ordered, one of each. At the right edge "YOUR ORDER" grows with small pictures and the sum, and the plate below them grows with it: small plate, tray, large tray, feast tray.
- **Movement:** cards come in one after the other (0.03 s apart), the big food slides in with the direction of the finger and settles, a short clean click of our own. Everything answers in the same frame. No waiting for an animation, no flashing.
- `ORDER` large in gold, dark until something is chosen. `NOT NOW` small: closes it, line `leaves`, and a button MENU calls her again while he sits.
- **Keys:** 1 to 9 and 0 choose, arrows and Enter too, Space orders, Backspace is not now. Gamepad: stick, A, X orders, B. These do nothing else while it is open.
- After ORDER one line at the top in the middle: "Your order 0:24", then "Ready!". It gives way to a quest line and a banner. While eating: EAT, DONE and GET UP. Nothing covers phone, map or money.
- Font Barlow Condensed, ₹ from Anek Telugu (see G130). Readable at 640 x 360 and on 20:9, cards at least 90 high at 1920 x 1080. Listen to `Hud.Now.Built`. At most 4 MB of pictures, loaded when he sits down and freed when he goes.
- Things and prices come from `Resources/Cafe/menu.json` and are the same as on the board in the café.

## Words

Telugu only from `Dialogue/Telugu/cafe_lines.csv`, read as real CSV. The columns are the same as in guide_lines.csv: `talk` is the name used on this page. Lines with the same `talk` and different speakers are one conversation, in order. `greet`, `shout`, `whisper`, `guests`, `tell_chef`, `hey`, `other_guest` are single lines over the head, picked in turn and never the same twice in a row. Never write or change Telugu yourself: ask in CLAUDE_TASKS.md.

## Test

`CafeTest` works like MotionTest.cs: it plays by itself, writes report.txt with PASS or FAIL and saves pictures. It puts the player's saved values (money, bank) back at the end, also after a fault.
1. The grid: every work place and the place to serve from at every seat with service can be reached from `hatch_out` and `hatch_in`. The list of ways with their lengths.
2. Ten minutes of the café at 4 times the speed: at least 8 guests served, nobody stuck, in a wall, in a table or in another person, nobody idle longer than 6 s, feet slide less than 3 cm a step.
3. Memory for each frame 0, all café code under 0.4 ms per frame on the PC, triangles as in the table, nothing runs beyond 60 m.
4. An order of one, of three and of all ten things at every seat with service, with the time from ORDER to the last plate: never over 30.0 s. The same with Sheru's guards standing around, with a full café and with slow motion.
5. The money: bill and tip exactly right, two lines in the bank, also with ₹50 on the account.
6. Leaving at every step, by getting up, teleport, a fighter and the phone: nothing stays behind (menu, clock, buttons, small picture, camera, tray, Talker), and the next visit works.
7. Pictures of each step from the player's camera, and of the menu at 1920 x 1080, 1600 x 720 and 640 x 360.
Tests 8 to 10 are in Docs/cafe_news.md.
