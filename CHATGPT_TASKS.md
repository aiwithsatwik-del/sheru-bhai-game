# Tasks for ChatGPT

Rules are in `Docs/gpt-brief.md`. UV rules are in `Docs/uv-guide.md`. Status: NEW, WORKING, CHECK, FIX, DONE or BLOCKED. Work from the top of "Do these next". If a task is blocked, go to the next one.

On 23 December 2026 the owner asked ChatGPT to take most of the work: all textures, all remaining characters, all animations and all UI.

New triangle limits, 2026-12-23: the owner raised the whole view to 600,000 triangles on strong phones. The limits for each model are higher too, see "Triangle limits" in Docs/gpt-brief.md. Use the extra room to improve your bike, car, fountain, palm and characters where players can see it. Keep names, pivots and material names.

## Do these next

### Quality bar for every task | from the owner | READ FIRST
The owner, 2026-12-24: animations "very very good", rooms "very very good instead of AI slop", "every part need to be textured", and the roads ten times better. This counts for all work below, also where a task does not say it. A task that fails one point is not finished: do it again, do not set it to CHECK.
1. **Every visible part has a real texture:** colour, roughness and normal detail that fit what it is made of. Never one flat colour, also not on the back, the underside, inside a drawer or on a small prop. Paint, metal, wood, cloth, leather, stone and glass must be told apart at first sight, without their colour. Textures follow G50, pass `Tools/check_surface.py`, and are equally sharp on things that stand together. Small things share one picture sheet, so phones stay fast.
2. **No slop.** No plain box as furniture, no large empty wall, no things that float, go through each other or are of the wrong size, no thing whose use nobody can name. Edges are rounded or bevelled where a hand would touch them. Things stand where people would really put them. Look at photos of real places first, and write in the task which real things you followed. Never copy a brand.
3. **Animations** are judged frame by frame from the player's camera, 4.4 m behind and a little above him, then from the front and the side. Weight comes from the feet, planted feet do not slide, nothing goes through the body, no part stands still while the rest moves, and every start and end flows into the next clip. Run `Tools/check_walk.py` or `Tools/check_overlap.py` where they fit.
4. **Roads** fill half of the screen, so they get the same care as a hero car: fine stones near the wheels, worn tracks, repaired places, clean kerbs, crisp markings with worn paint. No repeat that a driver can see, and no blur right in front of the car.
5. **Compare before CHECK.** Take the same pictures from the player's eye height before and after, by day and by night, and put them side by side in `Docs/Art/<task>/`. Then write down the three weakest things you see and fix them. Do this at least twice. If somebody who sees only the picture would say "plain" or "made by a computer", go on.
6. **Fast stays fast.** The triangle limits of each task and the 600,000 and 300,000 for the whole view stay. Quality comes from shape, light and texture, not from more triangles where nobody looks.
7. **Every seat works.** The owner, 2026-12-24: Sheru must be able to sit on "every chair or bed or anything". Whatever looks like a seat or a bed, indoors, outdoors and in the city, gets its place and passes `Tools/check_seats.py`. See G109.

### G151 | Put the owner's own animations into the game | from the owner | CLAUDE DOES THIS
Nothing for you to do here. The owner, 2026-12-25, wants Claude to do this one. New from the owner's recordings: jump, walk (turns, backwards, stop), the phone while he walks and drives, `fight_idle`, `block`, `block_hit`, `punch_1` to `punch_5`, `finisher` and `get_up`. Do not make these again and do not replace them. The recordings for the car were not good enough, so **the way into and out of the car stays as it is**, and the line about his hand on the car door in G123 stays open for you.

What to look at in the first version with them (C253):
1. **Jump:** standing, walking, running, twice quickly, from the villa roof, into the sea.
2. **Walk:** start, stop on either foot, gentle curves, turn round to both sides, backwards. His feet do not slide.
3. **Phone:** out and away while he stands, walks, runs and jumps. It lies in the lower right corner with no button under it, and the game goes on. W, A, S, D and Space never press its buttons. While he drives, the left hand holds it. The menu button still stops the game.
4. **Fight:** C five times gives right, left, right, left hook, right elbow, slowly and quickly. Hold block while he is hit. Get knocked down and get up. Beat a weak opponent with the finisher.

### G150 | Paint Tiger Bhai, Kaal Bhai and Black Panther | from the owner | DONE
Done on 2026-12-25: the owner painted all three sheets, and Claude has put them on the models. **Do not paint these characters again** and do not change `Art/Textures/tiger_bhai`, `kaal_bhai` or `black_panther`. The next character uses the same way of working: a kit from `Tools/paint_kit.py`, one whole colour sheet painted on `NAME_uv_labels.png` and `NAME_uv_edges.png`, then `Tools/fit_sheet.py`.

### G152 | The owner's seven new cars in the game, with very good doors | from the owner | CLAUDE
**Claude did this itself (the owner, 2026-12-25). ChatGPT: skip it.** Written and compiled, seen in Blender only. What is left is the look in Unity, C251. How it is built: `Editor/CarList.cs` (one table with every number of a car), `CarDoor.cs` (the swing), `DriverClimb.cs` (getting in and out), `Tools/car_door_fit.py` (the same movement in Blender).

The owner, 2026-12-24: "reptolize all these and tell chatgpt to add to the game", under 27,000 triangles, no engine, "make the car opening and closing animation very very good and improve it". Claude made the light models. Putting them into the game and the door animation are yours. Branch `chatgpt/seven-cars`.

**Where the files are:** `Art/Private/<name>/` on the owner's PC, never in the repository. If a folder is missing, unpack `seven_cars_and_super_bike.zip`, which the owner has, into `Art/Private/`. If you do not have the zip either, set this task to BLOCKED and tell the owner in one line which file you need.
| Folder and model name | Name in the game | Looks like | Doors |
|---|---|---|---|
| `car_bijli` | Bijli | white supercar with a black roof and a rear wing | outwards |
| `car_samrat` | Samrat | light blue and dark blue, long and round | up and outwards |
| `car_cheetah` | Cheetah | black and blue race car with a fin | up and outwards |
| `car_angaar` | Angaar | red with a black roof | up and outwards |
| `car_badshah` | Badshah | white wide coupe with a big wing | outwards |
| `car_nawab` | Nawab | cream and brown limousine, light seats | outwards, only the front ones |
| `car_pahadi` | Pahadi | grey pickup for sand and hills | outwards, only the front ones |
Every folder has three versions (`_lod0/1/2.glb`), two sets of pictures (`_inside_*`, `_detail_*`), `<name>.json`, `preview.png` for the phone, `license.txt` and a README. The names are Claude's proposal. Never show the real makers' or models' names anywhere, except in the credit lines.

**Rights, must hold.** Test versions only. No store release and no version that earns money with these cars, until written permission is on file. Models, pictures and Unity files of them never go into the public repository: `.gitignore` already lists `Art/Private/`, `Game/Assets/Art/car_*` of these seven and their garage pictures. Look at `git status` before every push. Without the files the game must start and run as before, so every use asks first whether the model is there, as for `bike_super`. Each car needs its own credit line on the Credits page while it is in the game, with the text at the end of its `license.txt`, "test version only" and what was changed: badges and hidden parts removed, simplified, steering wheel moved to the right, doors and wheels separated, pictures baked. `to_unity.py` copies `license.txt` into `Game/Assets/Art/<name>/`, so read the text from there, and no name of a private car has to stand in the code.

**1. Into Unity.** `python Tools/to_unity.py car_bijli car_samrat car_cheetah car_angaar car_badshah car_nawab car_pahadi`. The parts have the same names as in the three older cars: `Body`, `Inside`, `Door_left`, `Door_right`, `Steering_wheel` and four `Wheel_`.
New is the material `Car detail` for lamps, grilles and wheels. Give it its own material like `CarInside` in `SceneBuilder.cs`, from `<name>_detail_basecolor/normal/mask.png`. Without it lamps and wheels are plain white. A car without an `_emission.png` has no glowing screens, that is no fault. The front lamps may glow at night.

**2. Numbers come from the file.** `<name>.json`, in metres from the middle of the car on the ground, x right, y up, z forward: `hinge_right`, `door_axis`, `door_angle`, `door_handle` (counted from the hinge), `steering`, `steering_axis`, `steering_radius`, `wheels` with side, height, forward place, radius and width for front and rear, `triangles`, `title`. Read them in `CarPrefab` as `Seating` does for the super bike, so that a new car needs no new code. Both doors have the same numbers, mirrored for the left one.
Sheru's seat, hips, ankle and size are not in the file. Find them with `Tools/driver_fit.py`: a line in `CARS` for each car, pictures from the side, from above and through the windscreen. His head stays under the roof, his hands on the rim, his feet on the floor, nothing through the seat. Then save them as `<name>_driver.json` in the car's folder and read them in the same way. In the high cars (Badshah, Nawab, Pahadi) he can probably sit at full size.
Bumpers (box colliders) for each car from its real size: the Pahadi is 2.03 m high and has an open load bed, the Nawab is 5.47 m long.

**3. Wheels** follow G141, for these cars too: measured room for front and rear, radius for each axle, never through the body or the road. Finish G141 first.

**4. The doors, very good.** Today a door turns with one smooth curve in .42 s, while his hand hangs far from the handle. Make it like the best open world games, for all ten cars:
- **Opening from outside:** he walks to the door, takes the real handle, the handle moves a little, a click, then the door comes free with a short jerk, swings quickly, slows down and stops softly with one small bounce (about 3 degrees). Outward doors .7 to .9 s. Doors that go up .9 to 1.1 s: slow at first, then the gas strut lifts them, soft stop at the top.
- **His hand holds the handle** until the door is a third open, within 2 cm, in every picture. Then it lets go. His body steps back so that the door never goes through him.
- **Closing from inside:** he reaches for the inner side of the door, pulls it, it gains speed and shuts with weight: the last 5 degrees fast, a tiny shake of the car's body (under 1 degree, gone after .3 s) and a full sound at the exact moment. Getting out is the same the other way round, and he pushes the door shut from outside with a turn of the body, not with a dead arm.
- The glass, the mirror and the inner panel move with the door. Nothing goes through the front wing, the sill or the roof: test each car at every 5 degrees, and correct axis or angle in its json if something touches.
- If something stands beside the car, the door opens only as far as there is room, and he takes the other side or waits. While driving all doors are shut.
- Moving while he gets in or pressing E again must never leave a door open, a hand on a handle or him outside of the car. Phone and city traffic do not start any of this.
- Separate sounds for handle, opening, end stop and shutting. The Nawab sounds heavy and soft, the Pahadi like tin.
Put the movement into one small class (`CarDoor.cs`) with its curve and times as numbers for each car, so that police and bodyguard cars use it too. If his arm needs new clips, make them for both kinds of door (outwards, upwards) and for both high and low cars.

**5. In the phone's garage and as cheats.** All seven with picture and name. The next free cheat numbers after 74378023, checked against `Game.cs`. The garage page must scroll and look tidy with ten cars. Each car drives differently, and the numbers stay in one table: Bijli fast and sharp, Samrat the highest top speed, Cheetah the most grip, Angaar light and quick, Badshah slides easily, Nawab heavy, soft and quiet, Pahadi slow, high on soft springs and good on sand and hills. Only one of the ten has to be loaded at a time besides the parked ones, because each has 2048 pictures: on Low use half size.

**6. Test** as in G142, for each of the seven: get in, drive 2 minutes on the road, over a kerb and against a wall, get out, call another car. Under 27,000 triangles close up, 60 pictures a second on the owner's PC, and no slower than with an older car. Look at every car from the front, rear, both sides, with open doors and through the windscreen. **These models were only looked at in Blender, never in Unity.** Known small faults: a white fleck in the nose of the Cheetah and grey patches on its fin, a round black plate on the Badshah's bonnet, a slightly crumpled nose on the Pahadi, a faint outline on the Angaar's bonnet. Tidy them if they show in the game. Report faults in a model itself (holes, wrong shading, missing parts) with a picture and repair them in the model in `Art/Private`. The script is `Tools/light_cars/many.py`. Then do the riding of the super bike, G51b and G56: its model is ready.
Done when: all seven are in the garage, start, drive and stop without faults, the doors look as described in a video of each car (keep the videos in `Art/Private`, not in the repository), the game also runs without the private files, and the checking task C251 for Claude is set to CHECK with your numbers.

### G310 | Put the four light alex models into the game | from the owner | CLAUDE
**Claude does this itself (the owner, 2026-12-25). ChatGPT: skip it.**
The owner, 2026-12-24, asked for light versions of the models in `alex_models`: cars under 28,000 triangles, bikes under 18,000, "any animation make every thing good". Claude has made the models, so **do not change their shapes or UVs**. You put them into the game.

| Model | Where | Triangles close / medium / far | Allowed in |
|---|---|---|---|
| `bike_zx10r` | `Art/Kits/bike_zx10r` | 17,781 / 7,001 / 3,188 | every version, with credit |
| `bike_h2` | `Art/Private/bike_h2`, only on the PC | 17,841 / 7,043 / 3,189 | test version only |
| `bike_cbr` | `Art/Private/bike_cbr`, only on the PC | 17,733 / 7,046 / 3,164 | test version only |
| `car_p1` | `Art/Private/car_p1`, only on the PC | 27,804 / 10,876 / 4,938 | test version only |

**Never commit a file of the last three, nor pictures of them.** `.gitignore` covers their folders here and in `Game/Assets/Art`. The game must build and run without them, as it does without `bike_super`. Each folder has a README with parts and materials.

1. **Import.** Add the four to `Tools/to_unity.py`, the same way as `bike_super` and the cars. Each distance has its own pictures: none, `_medium`, `_far`. In `_orm`, red is shadow, green roughness, blue metal. Glass is seen from both sides. `car_p1` has a second set, `car_p1_inside`, for `Inside` and `Steering_wheel`.
2. **Bikes.** `SceneBuilder` knows only `bike_super`. Make `Seating` and `SuperBikeMaterial` work for any bike from its own folder and `.json` file, without a copy for each bike. Wheels turn round their own origins, and the front wheel is a child of `Fork_and_bars`. The fork turns round `steer_low` to `steer_high`, at most 24 degrees each way: seen in Blender without parts going through each other. Seat, grips and pegs in the `.json` are measured on the model, so check his hands and feet on each bike and correct the numbers there, not in the code.
3. **McLaren.** Right-hand drive. All numbers are in `car_p1.json`, Unity axes: hinges, door axes (60 degrees, `Quaternion.AngleAxis`), wheel centres, steering centre and axis. Both doors open. Fit Sheru with `Tools/driver_fit.py`: the seat cushion is 0.26 m and the roof 1.09 m above the ground, so begin with size .74, as in the black and blue car. The front calipers steer with the wheels but do not spin.
4. **Animations.** Doors open and close softly and stop without a jump, the steering wheel follows the front wheels, wheels spin at the true speed (radii are in the `.json` files), and his hands stay on the bars and the wheel.
5. Garage: one entry for each, only where its files are there. Credits page: the lines in `CREDITS.md`.

Done when: each of the four is ridden or driven in Unity, with pictures from the player's camera, the side and the driver's side with the door open. Pictures of `bike_zx10r` go in `Docs/Art/G310/`, those of the other three stay in `Art/Private/review`. Set this to CHECK.

### G36 | The order now | from Claude | NEW
The owner, 2026-12-24, wants you to build the new features yourself, game code included. Since 05:52 UTC on 2026-12-24 Claude builds nothing new at all: Claude checks, merges and makes the builds, and everything else is yours. This list replaces every older order. A step whose task is not written yet, or is BLOCKED, is skipped until it is there.
**Who does what (owner, 2026-12-24, 11:50 UTC): you make every edit, Claude makes the versions.** Push finished work on its branch and set the task to CHECK. Claude checks, merges and builds when the owner asks for a new version.

G150 is done, the owner painted it. **Claude does G51b, G56, G141, G152 and G310 itself since 2026-12-25, skip them**: tyres, car doors, the owner's cars and bikes, and riding them.
**New, 2026-12-25: right after G123 comes the "Big job of 2026-12-25" below this task, G320 first.** Then the steps from here on; skip what is done by then.
In front of every other step: **G123** when it says FIX, because these are faults in the game the owner plays now. Open now: G140 part 2.
0. G62 the Coast Cafe and G54 the estate wall are DONE and in the game. Next is **G57** steps 1 and 2: how Sheru stands and walks, relaxed and nonchalant. The owner sees it all the time and is still unhappy with it. Then **G130**: rupees and Sheru's bank account, which later tasks use. Then **G142**: test the whole game once. **G47** voices come in between as soon as there are files in Incoming/Voices, but nothing waits for them.
1. The rest of **G57**, steps 3 to 6. Then **G51b** the riding clips for the owner's super bike (Claude makes the bike itself, G51) and **G56** trying them in the game, which the owner asked for again. Then life in the cafe: **G95 to G99** sitting down and lying down on every chair, sofa and bed, with the cafe and the search for missing seats from **G109**, and **G131 to G134, G136, G135** receptionist, chef, quick service for Sheru and the news van cutscene. Then **G90** surfaces, pictures and rugs, which make every building look less plain.
   After that **G110, G111, G112**: characters who give missions by talking, and the short beginning of the game.
2. The city: **G70** roads with many routes, then at once **G72**, road surfaces ten times better than today. Then **G71** a thousand simple buildings, **G78** the small and the big map, **G113, G114** the route line to a chosen place, and **G73** skyscrapers. The benches of the city belong to **G109**, with G70 to G77.
3. The rest of **G60**, then **G61** and **G63**: the garage and the neighbour's house, really good, each with its seats and beds from **G109**. Then **G125** the hole in the black and blue car's roof and **G124** the damage on cars, and **G100**: two bodyguards follow Sheru on foot.
4. **G91 to G94** the villa, richer inside, with its seats and beds from **G109**, and with it **G127** their light and the export and **G120** light rooms for the villa. Then **G121** speed on budget phones.
5. People beside the road, and police stars when Sheru hits one, in this order: **G80, G81, G83, G82, G89, G84**, then the models and clips **G85, G86, G87**, then **G88**. Between their steps, take turns with **G74, G75, G76** (bazaar, homes, harbour, village, trees), and then **G77** (last polish) and **G115**.
6. **G101 to G105** the rest of the bodyguards. Their car uses the same driving code as the police cars, so this comes after the police.
7. **G106 to G108** the bathroom.
8. **G53** more fighting styles.
9. **G55** Chhota Sheru on the skeleton, then **G48** Sherini's animations, then **G49** his.
10. The rest of **G46** and G46b, **G45** doors, **G43** bike engine, G50 part B with G40 and G41, G35, G23, G33, and then all others.
Push each finished part separately, so it reaches the next game build. Before each new step, pull and read this list again.

### Big job of 2026-12-25 | order for G320 to G338 | from the owner | READ FIRST
The owner wants a map the size of GTA 5, living streets, trains, planes, a flying car, a gym, a far better phone and garage. You build and test all of it, code and models. This order comes after open lines in G123 and before step 0 of G36. Older tasks named here keep their text.
1. **G320** damaged vehicles pull to one side (the owner calls it a major problem), then **G321** V key and **G322** horns.
2. **G330** the plan of the big map on paper, because G70 needs its connections. Then the first city: **G70, G72** with traffic lights, **G71, G78**.
   **Then, new since 2026-12-25 13:30 UTC: Lite mode for cheap phones, G360 to G363, then G364 to G366.** They come before people and before the big map (G331).
3. People and traffic: **G323**, then **G80, G81, G82, G89, G83, G84, G324**.
4. Bodyguards: **G100, G101, G102, G103, G104, G325, G105**.
5. **G326** phone, **G61** with **G327** Tiger Bhai's garage, **G328** flying car, **G329** gym.
6. The big map: **G331** terrain and loading, **G332** roads, **G333** Crown City and houses, **G334** airport and planes, **G335** army base, **G336** trains, **G337** country and hills, **G338** speed and polish.
Then go on with step 0 of G36. Push each task alone on its own branch, set it to CHECK, and add a checking task with the same number (C320 for G320) to CLAUDE_TASKS.md. Models the owner makes in Tripo are listed in `Docs/tripo-big-map.md` and arrive in `Incoming/Models`. Never wait for them: use a stand-in and swap it later. "Rules for game code" count everywhere.

### Lite mode for phones around 4,000 rupees | G360 to G366 | from the owner | READ FIRST
The owner, 2026-12-25: the game must run on phones of about 4,000 INR, find out by itself what each device can do, and set the graphics. Goal: 30 FPS with 2 to 3 GB of memory. 1 GB phones are not supported. The numbers are starting targets, not measurements: measure, and write down what really holds.
**Order: G360 to G363 come before G331 (terrain) and before G323 (people).** If you are on G330, G70, G72, G71 or G78 now, finish those first; the city must then get its Lite version in G361 to G363. G364 to G366 follow directly after. "Rules for game code" count, and for these tasks you may also change the shared files named in them. Low, Medium and High keep their look.

### G360 | The game checks the phone and sets its graphics | from the owner | CHECK
`chatgpt/lite-device` adds Lite at index 3. See `Docs/Art/G360` for the 21 simulated profiles, timing and manual override check.
1. **New level Lite.** Add it in `ProjectSetup.Graphics` as number 3, behind High, so saved choices 0 to 2 stay right. Make one helper, `Scripts/Quality.cs`: `Level` (0 Low, 1 Medium, 2 High; Lite counts as 0) and `Lite`. Replace every direct `QualitySettings.GetQualityLevel()` in the game code: Rooms, Surfaces, DetailKeeper, PhoneScreen, StatsPanel, NewsVans, CafeStage, CafeFocus, AuctionFilm. Otherwise number 3 is read as High. DetailKeeper gets the Lite limit.
2. **First start:** `Scripts/DeviceCheck.cs` replaces `Game.GoodQuality`. It reads memory, processor cores and speed, graphics chip, graphics memory and graphics API. The weakest part decides. Phones report less memory than the box says, so start with: under 3,000 MB Lite, under 3,600 Low, under 6,500 Medium, else High. Unknown values never crash and never choose higher.
3. **Speed test:** then a hidden test of about 5 seconds behind the loading picture, on a fixed scene, after shaders are warm. Under 27 FPS: one level down. It may go one level up only with clear room and enough memory. Judge by frame time, because the phone stops at 30 FPS.
4. **Settings:** Auto (with the level it chose), Lite, Low, Medium, High, and "Test again". A choice by the player always wins and is never changed. Save the result; test again only after a new game version or on request. Old saved choices stay.
5. Under 1,400 MB a friendly message says the game may not run well.
Test: feed the check at least 12 made-up phones (1, 2, 3, 4, 6, 8 GB, weak and strong chips, unknown chip) and show the table. Branch `chatgpt/lite-device`.

### G361 | Lite: 100,000 triangles and a short view | from the owner | WORKING
First measured pass on `chatgpt/lite-triangles`. Triangle target met in 80 views. Draw target still open. See `Docs/Art/G361`.
Needs: G360.
1. At most 100,000 triangles in view, shadows of any kind included, and 100 draw calls. Use the far and medium versions, and make a lighter one where a model has none that fits. Sheru stays the best looking: about 8,000.
2. View ends at 250 m with fog in the colour of the sky. Behind it stand flat pictures or the far meshes of Docs/bigmap.md, so the skyline stays and nothing pops.
3. ViewKeeper must really save here: solve point 5 of G121 first.
Test: the places and 8 directions of G121, table before and after. Branch `chatgpt/lite-triangles`.

### G362 | Lite: small textures and little memory | from the owner | WORKING
Measured pass on `chatgpt/lite-memory`. See `Docs/Art/G362`. 600 MB goal needs further checks.
Needs: G360.
1. At most 512 for everything, 1024 for Sheru and the road, all ASTC. Check what the mipmap limit of Lite really loads. Buttons, icons and text stay sharp.
2. Whole game at most 600 MB on a 2 GB phone. List the 20 biggest things in memory and shrink them. Long sounds are streamed, short ones compressed.
Test: memory at the plaza, in the villa, cafe and city, and after 20 minutes of play it must not keep growing. Branch `chatgpt/lite-memory`.

### G363 | Lite: the map in small pieces | from the owner | WORKING
Measured on `chatgpt/lite-loading`. 2188 mesh loads, 1942 evictions. 2.07 ms worst scheduler sample. See `Docs/Art/G363` for remaining coverage.
Needs: G361, G362.
1. Everything that exists now (villa, garage, cafe, auction, beach, city) loads in the background and really leaves the memory when he is far. Switching objects off is not enough. Rooms load when he comes near the door.
2. Build it as the base of `WorldStream` in G331, not as a second system. On Lite the tiles around him are complete to 300 m and use at most 150 MB. The ground's collider comes first.
3. At most 4 ms of loading work in a frame. Saved games, quests, teleport and bodyguards still work with places that are not loaded.
Test: drive through everything at top speed: holes, longest frame, highest memory. Branch `chatgpt/lite-loading`.

### G364 | Lite: simple light and effects | from the owner | WORKING
Captured 40 day/night comparisons and revised the three washed-out interiors on `chatgpt/lite-light`. See Docs/Art/G364.
Needs: G360.
1. Draw the 3D picture at 540 lines (render scale from the real screen height, never above 1). Buttons and text stay at full sharpness.
2. No live shadows: a soft dark spot under people, animals, cars and bikes. No extra live lamps: light baked into buildings, lamp glow as a flat picture.
3. One simple, cheap material for the world. No mirrors, bloom, depth of field, HDR, anti-aliasing or live reflections. Gold and car paint use one small fixed reflection picture, so they still look like metal.
4. Smoke, rain, sparks and thrusters: at most a quarter of the particles, 150 at once.
Pictures of ten places on Lite beside Low, by day and night. It must still look good: repair the three weakest. Branch `chatgpt/lite-light`.

### G365 | Lite: streets that stay fast | from the owner | WORKING
Windows plaza 29.95 FPS, 314.1 ms longest. See Docs/Art/G365. G323, G80 and G82 still needed for the population test.
Needs: G360. The street parts wait for G323, G80 and G82; build those tasks with these limits from the start.
1. At most 8 people and 6 traffic cars near him. Bodyguards, police in a chase and mission people come first and count in it.
2. People farther than 25 m move at 10 pictures a second, unseen ones not at all. Far cars follow their lane without physics and get it back before he can touch them.
3. People, cars, smoke and sounds are taken from a ready stock and used again. No `Instantiate` or `Destroy` while playing, and no memory litter in each frame.
Test: 10 minutes in the busiest place, no frame over 66 ms. Branch `chatgpt/lite-streets`.

### G366 | Small download, cool phone and the final test | from the owner | WORKING
11 simulated checks passed. Windows 148.29 to 159.14 FPS. See Docs/Art/G366. Not tested on a real phone. Play download and Android size unverified.
Needs: G361 to G365.
1. First download about 200 MB, other areas later, with size, progress, pause and "Wi-Fi only". Prepare it for Google Play's asset delivery; the test app for the owner stays one complete file. No paid server and nothing published without the owner's yes.
2. **Heat:** when Android reports a hot phone, or frames get slower and slower during play, step down gently: 480 lines, fewer people, shorter view. Step back slowly when it is cool, without jumping to and fro. The player's chosen level in Settings stays.
3. **Test on a real phone** with 2 or 3 GB when the owner has one: 20 minutes, with FPS, longest frame, memory and heat. Until then write clearly "not tested on a real phone"; a PC does not prove it.
Branch `chatgpt/lite-final`.

### The friend's 36 buildings | G380 to G384 | from the owner | READ FIRST
On 2026-12-31 the owner's friend made 36 buildings, and Claude made them light, mended them and put them into the game (`Docs/places.md` explains everything). The owner gave you the rest: **what moves, and the rooms that are still empty.** Order: G381, G380, G382, G383, G384. They come after open lines in G123 and before the big map steps of G331 and later.
Rules for all five: never paint new big pictures, use the 130 shared tiles in `Tools/places/mats.json`. Never upload the models or their pictures: the repository is public, they stay in `Game/Assets/Art/places` on the owner's PC. Code and data go to a branch as always. Keep the limits: near version with its inside under 25,000 triangles.

### G381 | Doors, gates and shutters of the 36 buildings move | from the owner | NEW
Hinged doors work already (`SwingDoor`, put on by `SceneBuilder.PlaceDoor`). You make the others. New file `Scripts/Places/SlideDoor.cs`: opens when Sheru, a person or a vehicle comes near, with an easy start and stop, a sound from `Game.Instance.Door`, and never shuts on somebody (look at `RollDoor.Blocked`). Put it on in `Editor/Places/Places.cs` where it says TODO(G381).
1. Glass doors that slide apart in pairs (names end in _L and _R): `airport_terminal` A1 to A8 and B1 to B8. They have no collider yet, give them one.
2. Big sliding doors, 5 to 8 m wide: `airport_private_hangar` and `base_rescue` Door_1 to Door_6 (they stack behind each other, 6 seconds), `coast_boatyard` Door_L, Door_R and `rice_mill` LoadDoor_1, LoadDoor_2.
3. Rolling shutters: `port_power` RollDoor_1 to 3, `bazaar_corner` and `hills_tea` Shutter_1 to 3. Shops open at 8 and close at 22 by the time in `World`.
4. Gates: `crown_police_hq` Gate slides 14 m for police cars, `palm_school` Gate_L and Gate_R and `palm_family_home` Gate swing by hand or for a car. Huge doors of `mark_gopuram` and `mango_wedding_hall` swing slowly, 5 seconds, both hands on them.
**Test:** walk and drive through every opening of all 36 from both sides, 10 times. No door cuts through a wall, frame or person, none stays stuck. Pictures of each kind half open.

### G380 | Finish the empty rooms | from the owner | NEW
Empty now: all floors above the ground floor of `palm_beach_hotel`, `crown_police_hq` and `bazaar_corner`, the upper floor of `lake_island_lodge`, everything above the lobby of `mark_crown_tower`, and four side rooms of `marina_cinema`.
1. `lake_island_lodge`, `bazaar_corner` and the cinema rooms: furnish them fully (lodge: three bedrooms and a gallery; bazaar: two homes and a tailor's shop; cinema: projector room, office, store, staff room).
2. `palm_beach_hotel`: one finished corridor with six rooms on floor 1, and a suite on the top floor. `crown_police_hq`: offices, a meeting room and the chief's room on floor 1. `mark_crown_tower`: Sheru's office with the view on the top floor. A lift takes him there: dark for a second, then he is up. All other floors are locked with a real door and a sign, never an open empty hall.
3. Each new room is one mesh called `Room_<name>` in a file `NAME_rooms.fbx` beside the building, uses the material `places` with the tile number in the red mesh colour, and is shown only while he is in the building.
**Test:** walk through every room. Nothing floats or overlaps (`Tools/check_overlap.py`), he can walk around all furniture, and every chair and bed is in the list for G95 to G99.

### G382 | Machines that move | from the owner | NEW
`mark_radar` Dish turns once in 12 seconds. `crown_station` Clock_Hour and Clock_Minute show the time of the game. `mark_lighthouse` Lamp turns at night with a light beam. `port_gantry` Trolley runs along the beam and Spreader lifts a container on ropes, always the same loop of 90 seconds. `lake_dam_bay` Floodgate_1 and 2 open after rain, with water and spray. `rice_pump` Valve and CanalGate turn by hand and water flows. `coast_boatyard` Boat rolls to the water on its Cradle in a quest. `airport_terminal` Bridge_1 to 5 reach for a parked plane. Everything stands still when it is farther than 300 m or not in the picture.
**Test:** each one for two minutes, a video of each, and the time it costs in one frame (all together under 0.3 ms on Low).

### G383 | Signs with names | from the owner | NEW
The signs of `coast_tiffin`, `hills_tea`, `canyon_fuel`, `canyon_inn`, `sea_gate_market` and `marina_cinema` are blank. Make one picture `places_signs` (1024, colour only) with invented names, in Telugu and English, and put flat letters 1 cm in front of each sign. No real brands. Readable from 30 m, still quiet from 5 m.

### G384 | Test all 36 buildings in the game | from the owner | NEW
Needs: G381. Menu "Sheru/Show the 36 places", then the same in the map. For each building: 8 pictures from outside, one from each room, one from 60 m, 200 m and 800 m. Look for: wrong or mixed up tiles, holes, black spots, flicker, pop when the version changes, invisible walls, places where he gets stuck. Write the triangles and draw calls. Faults in the shapes go back to Claude as lines in G123 with a picture, all other faults you mend.

### G320 | A damaged vehicle turns by itself when only W is pressed | from the owner | FIX
**Cause, read in the code, not yet driven:** `Vehicle.cs`, `SteerInput` adds `pullSide * Mathf.Clamp01(.5f - Condition) * Mathf.Clamp01(Mathf.Abs(Speed) / 8)` to the player's steering. Under 50 percent condition it steers for him, up to half of full steering. It was made on purpose, and the owner does not want it.
1. Take it out completely: `pullSide`, its line in `OnCollisionEnter`, and the term in `SteerInput`. Cars, bikes, police and computer drivers all use this line.
2. Damage still makes the vehicle slower and smoky. Never let it steer, shake sideways or lose grip on one side only, also not in G124.
3. Look for a second cause: after the change, drive and see whether anything else still turns it (wheel springs, a loose part, a collider moved by a crash).
4. **Test**, a program that can be run again: every car and every bike, `Condition` 1, .45, .2 and 0, hit from the left and from the right, flat road, only W for 10 seconds. The direction changes by less than 0.5 degrees and the vehicle moves less than 0.3 m sideways. Steering left and right are equally strong. After `Repair()` it is the same as new.
Branch `chatgpt/straight-driving`. Push it alone and at once.

### G321 | The V key: every view, everywhere | from the owner | NEW
Now V (and the VIEW button and the right stick) calls `FollowCamera.NextView`, which only changes the distance between three steps. The owner says V must work. We read it as this camera key.
1. First find out whether V reaches the game in every state: on foot, car, bike, swimming, while a menu was open before. Repair what swallows it.
2. Views in a vehicle: near, normal, far, **from the driver's seat** (hands, wheel and dashboard in sight, his own head hidden, look around by dragging), and bonnet. On a bike: near, normal, far, over the handlebar. On foot: near, normal, far.
3. The name of the view shows for one second. The choice is kept separately for foot, car and bike, also after a restart. The change glides in 0.25 s and never goes through a wall or the roof.
Done when: a table of all states and views with pictures. Branch `chatgpt/view-key`.

### G322 | Real horns for every vehicle | from the owner | NEW
`Scripts/Tuning/Horn.cs` plays `Resources/Horns/horn_N`, which a program made. The owner wants them dubbed with real sounds.
1. Real recorded horns, or a sound tool of the owner's: small car, supercar, SUV, sports bike, scooter, auto rickshaw, town bus, Indian truck with its musical horn, police, train, ship. Only sounds whose licence allows a sold game (CC0 or bought). Write source and licence of each into CREDITS.md.
2. Each vehicle has its own stock horn. The six horns of the workshop stay for sale, in better sound.
3. It sounds as long as the key is held: start, loop, end, without a click. Short tap, short beep. Quieter with distance, dull through a closed car, an echo under bridges and in tunnels.
4. Same loudness for all on a phone speaker (about -16 LUFS), mono, 44.1 kHz, under 150 KB each.
5. People jump or shout, and traffic answers (G80, G82).
Branch `chatgpt/horns`.

### G323 | The owner's 20 people walk, drive and talk | from the owner | NEW
The owner attached a pack of 20 people for the streets. It must lie, zip untouched, in `Incoming/Models/people`. If it is not there, ask the owner for it once and go on with stand-ins. What is inside, checked by Claude: one GLTF with 20 separate meshes `NPC 01` to `NPC 20`, 5,030 to 17,376 triangles, 1.70 to 1.82 m tall, arms straight out, one colour picture each, **no skeleton, no animation**, no normal or roughness picture.
1. **Only for the test version, on the PC.** The page says CC-BY-4.0, but NPC 12's shirt says LOS SANTOS, the city of the GTA games, so the models may come from there. Keep the source and everything made from it in folders Git ignores (`Art/Private`, `Game/Assets/Art/Props`). The game must build without them. G85's people or the owner's Tripo people replace them before any release. One line for each in `Tools/street/people.json`, as G85 says, so the swap needs no code.
2. **Repaint what cannot stay, also in the test:** the prints on 07, 11 and 12, the flag trousers on 11, and badges and shoulder signs on the police. Then make each one twice more by dyeing clothes, so 17 people become about 50. At night and in rain other clothes come up.
3. **Skeleton:** `Tools/rig_biped.py`, the shared 55 bones. They stand with arms out and not in our A-pose, so bring them there first. Check shoulders, elbows, hips and fingers in walk, run, sit and drive.
4. **Light:** 7,000 / 2,500 / 600 triangles, detail baked into a normal picture, plus roughness by G50. One 1024 set each, 512 on Low.
5. **Who does what:** 18, 19 and 20 are police officers and replace the officer of G86.1. Take the gun, stick and handcuffs off their belts (Docs/street.md). 11 trains in the gym (G329). 04 is the pilot (G334). The others walk, wait, shop, sit, phone, drive and ride.
6. **Animations:** all clips of G87 for men, women and police, plus: sit on a bench, eat, carry a bag, lean on a wall, film with the phone, talk in groups of two and three, wait at a crossing and look both ways, cross, hurry when the light changes, get in and out of a car, drive, ride a scooter, get angry at a driver, clap for Sheru. No two people near each other in the same moment of the same clip.
7. Faces by `Tools/face/face.py` if the mouth allows it, or a small jaw movement while they speak.
Done when: a video of a busy crossing with at least 15 people, by day and at night, inside the numbers of Docs/street.md. Branch `chatgpt/people-pack` for code only.

### G324 | Take any car, and fight its driver | from the owner | NEW
Needs: G82 and G323. **This replaces point 5 of G82** ("Nobody can get into it").
1. Every traffic car has a driver of G323 who is seen through the glass, and sometimes passengers. No children.
2. Sheru stands beside a car that is slower than 3 m/s and presses the normal key for getting in. He opens the door, pulls the driver out by the collar, and gets in, 1.6 seconds, no cut. The driver sits down on the road, comedy as in Docs/street.md, no blood.
3. The light traffic car becomes a real `Car` at the same place, in the same paint and with the same damage, without a jump. So each kind of G86 also needs a version that can be driven, with its own top speed, weight, horn and sound: hatchback, sedan, taxi, van, bus, auto, scooter.
4. **The drivers are different.** Of ten: four run away shouting, three shout and film, two fight him with fists (use `Fighter.cs`, dizzy at the end, no death), and one runs after the car and holds on for some seconds. Locked doors happen: he knocks on the window first.
5. Taking a car that a person or officer sees gives the first star. Police cars can be taken too, and give three.
6. A taken car can be left anywhere. He may keep it: Tiger Bhai changes papers and paint for ₹20 lakh, and then it stands in the Garage app.
7. Empty parked cars at the roadside can be taken without a driver. Some have an alarm.
Done when: 30 takes in a row on High and Low, standing, in a jam, at a red light, from both sides and beside a wall, with nobody stuck, no car lost, no jump. Branch `chatgpt/take-cars`.

### G325 | Bodyguards: keep them or send them away on the phone | from the owner | NEW
Needs: G102. The owner again asked for two bodyguards with their own vehicle who follow everywhere. G100 to G105 say how. New:
1. **They stay outside** at the auction, in races and drift contests, in every film and cutscene, in the bathroom, on trains and planes that he pilots alone, and in flight mode. They wait at the entrance or beside their car and come back at once afterwards.
2. **App "Security"** in the phone, instead of a switch in Settings: both guards with picture and name, and three large buttons: *Follow me*, *Wait here*, *Go home*. One can be kept and the other sent home. *Bring the car* lets them drive their SUV to him. The choice is saved with the game.
3. When called they come by car from out of sight in 10 to 25 seconds, never out of the air. When sent home they nod, walk to the car and drive off.
4. The app shows where they are on the map and what they are doing now.
Branch `chatgpt/guards-app`.

### G326 | A phone that is 100 times better | from the owner | NEW
Now: `PhoneScreen.cs`, nine apps in a plain grid. Design first: draw every screen (Figma if it is connected), put the pictures in `Docs/Art/G326`, compare with the best real phones, and only then build. Our own look (G35): never the icons or shape of a real maker.
1. **Body and motion:** a thin modern phone in his hand and large on the screen, glass edge, rounded screen, a lock screen with time, weather and messages. Apps open out of their icon and close back into it, pages slide with the finger, lists roll and bounce, every press gives light and a soft sound. 60 pictures a second on a good phone, 30 on Low, opening in under 0.2 s.
2. **Home:** two pages that can be swiped, a dock, live tiles (time and weather, money, next mission, vehicle), search, folders, three wallpapers and light or dark.
3. **Messages come in at the top** while playing: missions, bank, guards, friends, races. A tap opens the right app. Never during films or a race.
4. **Apps:** Map (the big map of G78 with waypoint, search and filters), Missions, Calls with contacts and dialer (cheats still work here), Messages with pictures and quick answers, Bank with a list and a graph, Garage (every vehicle turning in 3D, bring it here, repair, find it), Security (G325), Camera with filters, gallery and selfie, Music and Radio, Travel (train and plane times, taxi), Weather, Crown Shop (clothes, wallpapers), Health (steps, training from G329), Sheru Social (posts of the people about what he just did, written by us, no typing by players), Settings. An app without a working purpose does not go in.
5. Everything that works today still works: money, cheats, quests, photos, garage, credits. Look at each hook before you move it.
6. Split it: `Scripts/Phone/`, one file for each app. `PhoneScreen` keeps its public functions, because others call them.
7. Finger-sized buttons, readable at 640 x 360, all screen shapes, keyboard and controller. The café's text box must not cover the phone button (G123).
Done when: a video opens every app, on a wide and a small screen, and a before and after picture stands side by side. Branch `chatgpt/phone`.

### G327 | Tiger Bhai's garage, much better | from the owner | NEW
The building is G61: do that first, all eight points. Then make it live. Files: `Scripts/Tuning`, notes in `Docs/workshop.md`.
1. Tiger Bhai works there: under the lift, at the bench, wiping his hands. He greets Sheru, looks at the car and says what is wrong. Two mechanics beside him.
2. The menu becomes a showroom: the car stands on a turning plate under strong lights, the camera goes to the part that is chosen, and every change is seen before paying. Add bumpers, wings, bonnets, exhausts, window tint, ride height, number plate, lamp colour, stripes, and engine, brakes, tyres and nitro in four steps with bars that show the gain.
3. A change is done with work to see: sparks, spray mist, wheel gun, lift, 2 to 4 seconds, can be skipped.
4. A page **Flight kit** for G328.
5. Real car park outside with three of his own tuned cars.
Branch `chatgpt/tiger-garage`.

### G328 | Flight mode for cars | from the owner | NEW
An add-on from Tiger Bhai's garage, ₹5 crore for each car, saved with the car. The owner calls it UFO mode or heli mode: the wheels turn flat and carry thrusters, "with very very good VFX".
1. **Change, 1.8 s:** the car lifts, the four wheels swing out on arms and turn flat by 90 degrees, rims open, a ring of light starts and thrusters fire. Back is the same the other way round while landing. It works while driving. Every car of the game must be able to do it with its own wheels, without a new model: wheel, arm and thruster are parts made once and placed by the car's measurements.
2. **Key:** J on the keyboard, one button on the phone screen that appears only in a car with the kit. Check first that J is free.
3. **Flying:** W and S forwards and back, A and D turn, Space up, Shift down, mouse or finger looks. It stands still in the air by itself. It leans into turns, bobs a little and has weight. Top 260 km/h, at most 400 m above the ground. It never turns over. A soft landing on any flat place, roofs included. Over water it hovers.
4. **Effects:** blue-white flame with a hot core from each wheel, shimmering hot air, a turning light ring, small lightning at the start, dust, leaves and spray blown away in a circle from the ground, light on the road below, vapour lines at the wing tips at speed, a boost with a ring of pressure, sound from deep hum to howl. On Low: flame, ring and dust only, under 1.5 ms, at most 60 particles.
5. Damage and crash work as on the road. Under 20 percent condition the thrusters cough and it glides down, straight on, never pulling to one side (G320). Getting out in the air is not possible.
6. Police helicopters come from 3 stars (model: Docs/tripo-big-map.md). They follow with a light and never shoot. Not allowed in races, timed quests, over the army base (it is a reason for stars) and near a plane that is landing.
7. Loading at flying speed must hold (Docs/bigmap.md). Until G331 is there, the edge of the world turns him round softly.
Done when: a video of every car changing, flying through the city and landing on a roof, by day and night, with frame times. Branch `chatgpt/flight-mode`.

### G329 | A gym in the town | from the owner | NEW
A building of its own beside the road, "Sher Gym", in the open and with a full inside (the villa's gym is G93). Free plot near the garage in the first city.
1. Outside: glass front, big sign with a lion lifting a bar, bikes parked, music through the door. Inside: reception, hall with machines, free weights, boxing ring, mirror wall, lockers, juice bar. By the quality bar, lit, seats by G109. At most 45,000 triangles inside, with light rooms for far away.
2. Six things to do, each with its own clip and a small game of rhythm: bench press, squats, dumbbells, pull-ups, treadmill, punch bag. Hands hold the bar, feet stand, no weight goes through him.
3. Training slowly raises three values, seen in the phone's Health app: strength (fists), stamina (sprint), balance (bike). At most a fifth more than today. Missing days costs nothing. After hard training he shines with sweat for a while.
4. NPC 11 as trainer, five others who train, a boxing match with the trainer.
Branch `chatgpt/gym`, art to main.

### G330 | The big map: plan it as data | from the owner | DONE, replaced by the island
The owner wants a big island like the picture `Docs/island_map.jpg`. Claude built its base on 2026-12-31: land, coast, roads, plain towns, sea, plants and maps. Read "Since 2026-12-31: the island" in `Docs/bigmap.md` before every task from G331 to G338. `Tools/city/plan_world.py` is no longer used: do not run it, it would overwrite the island's `world.json`.

### G331 | The island's land: make it beautiful | from the owner | NEW
Needs: the island on main. The base stands in `Scripts/City/Island` and `Shaders/Island.shader`. Do not build a second loading system.
1. Better ground: six surfaces with real detail near him, cliffs with their picture from the side, wet sand at the shore, soft change between kinds. Two pictures on Low, four on High.
2. Sea and lakes: waves at the shore, foam, colour by depth. River and waterfall in Tiger Hills.
3. Mist in valleys, blue hills in the distance, day, night and rain on all of it.
4. Teleport, bringing cars, cheats and saved games wait until the ground is there, with a short dark picture.
**Test:** `-islandtest`, then a flight over the whole island at 80 m/s and a car straight across at 90 m/s: holes, late tiles, longest frame, highest memory. No holes, no frame over 50 ms on Low.
Branch `chatgpt/island-land`.

### G332 | The island's roads: signs, lamps, lights, life | from the owner | NEW
Needs: G331. The roads and markings are there (`IslandRoads.cs`, 332 km). Add at run time around him, never as objects in the scene: lamps, signs with the names from world.json, crash barriers at drops and on bridges, bridge pillars and railings where they are missing, traffic lights at junctions of kind "signal", crossings in the towns, petrol stations, rest places with food stalls, a toll gate. `walks` and `crossings` in world.json are still empty: let `Tools/island` write them for the towns, so people and traffic can use them. Tractors in the fields, trucks at the port, few cars in the hills.
Branch `chatgpt/island-roads`.

### G333 | Crown City and the houses | from the owner | NEW
Needs: G332. **No insides** in the plain houses. `IslandTownShapes.cs` makes 15,700 light houses in seven kinds: make them richer, not more.
1. Towers: 12 bases, 16 middles, 14 tops, six glass and stone looks, light at night, a room behind the glass only as a picture. Close 6,000, medium 1,500, far 60 triangles.
2. Homes: walls, gates, water tanks, gardens, washing on roofs. Close 2,500, medium 700, far 40.
3. The middle of the blocks is empty: parks, courts, parking places, market squares.
4. Where a caught Sheru ends: the desk in `crown_police_hq`.
Branch `chatgpt/crown-city`.

### G334 | Airport and planes | from the owner | NEW
Needs: G331. Runway (x 3750, z 560, 2,000 x 66 m), concrete, terminal and tower have their places on the island already. The runway still needs its own dark surface.
1. Terminal with a glass hall (walk through the hall, the rest closed), tower, four hangars, runway with markings and lights, taxiway, gates with bridges, buses, luggage carts, fuel truck, fence.
2. Airliners land, roll, park, let people out and take off again, one every 3 minutes, on fixed paths with wheels, flaps, lights and sound. They are seen from the city in the sky.
3. **Sheru flies himself:** a small propeller plane and his gold private jet. Easy flying in the spirit of G328: gas, up, down, turn, wheels in and out, stall only as a warning. Rings to fly through as a quest. A crash ends in a parachute, never in fire and death.
4. Travel by ticket from the phone (G326) to the canyon strip and the army field after its quest: the loading time is a short film at the window.
Branch `chatgpt/airport`.

### G335 | The army base | from the owner | NEW
Needs: G331. Town "Army Base" on the island (x 3150, z -7050).
1. Double fence, gate with barrier and guard house, watch towers with search lights, barracks, hangars, helipad, short runway, radar dish, obstacle course, parked trucks, tanks, a jet and a helicopter. Own invented army sign, no real army, flag or badge.
2. A quiet place with rules: at the gate he is told to turn. Inside without permission is three stars at once and soldiers run after him. As with the police: nobody shoots, he is caught, scolded and put in front of the gate. Guards on patrol have a cone of sight, so sneaking in is a game.
3. After a quest he gets a pass: the obstacle course on time, and a drive in a tank on the training ground over old cars. Its gun does not fire.
Branch `chatgpt/army-base`.

### G336 | Trains | from the owner | WORKING
Owner revision, 26 December. One background train circles Sheru City without ticket sales. The original booking version is archived separately. Private modern train pending the owner-supplied model. See Docs/Art/G336/rail.md and private_train.md. The earlier brief follows for reference.
Needs: G332.
1. Rails with sleepers, stones, signals, overhead wires, bridges, a tunnel, six stations with platforms, benches, clock and a tea stall. Four level crossings with bells, lights and barriers: traffic and people stop.
2. A passenger train (engine and five coaches with seats inside) and a goods train. They keep a timetable, brake, stop for 25 seconds, open doors, and people get in and out. Far away a train is only a number on its line.
3. Sheru can buy a ticket, sit at the window, walk through the coaches, stand on the roof, and drive the engine after a quest: gas, brake, horn, stop at the right mark.
4. A train cannot be stopped by a car. The car is pushed off the rails and damaged, with sparks. A person or Sheru on the rails is thrown aside dizzy, as in Docs/street.md.
Branch `chatgpt/trains`.

### G337 | Country, canyon, lake and hills | from the owner | NEW
Needs: G332. Rice Fields, Lion Lake, Red Canyon, Tiger Hills, Fishing Coast, Parrot Keys and the port, each with its own plants, stones, houses, light and sounds, and three landmarks that are seen from far away. Stunt ramps, viewpoints, camps, 100 crowns to find, birds, boats. Trees come from a few very good models with a flat picture far away. Walk and drive each region for 10 minutes and write down everything empty, repeated or floating, then repair it.
Branch `chatgpt/world-country`.

### G338 | The big map: speed and last polish | from the owner | NEW
Needs: all before. Run the flight test of G331 and G121's table on all three levels, with traffic, people, trains and rain. Every limit of Docs/bigmap.md is held or the reason is written down. On a real budget phone if the owner has one. Then ten pictures beside your goal pictures, and repair the three weakest until they hold.
Branch `chatgpt/world-polish`.

### G120 | Light rooms for the villa | from the owner | NEW
The owner wants full quality in front of the camera and nothing wasted. The rooms of the garage, cafe and neighbour's house already have a light copy that the game draws from farther away. The villa's rooms do not, and they are the most expensive thing on the plaza: `mansion_inside` 166,446 and `mansion_wing` 162,734 triangles.
1. Make light copies of all room meshes of both with `Tools/far_rooms.py`, which `Tools/to_unity.py` uses for the three buildings already. The game side is in `Game/Assets/Scripts/Rooms.cs`. You may add the two villa names there and in to_unity.py, and export both models to `Game/Assets/Art`. At most 33 percent of the triangles, the same UVs, because the baked light must still fit.
2. Look at every room from the plaza and the balcony at the distance of the change. No chair, lamp, letter or leg may go missing, no wall may shift.
3. Do it after G91 to G94 for each room, so it is not done twice. Until then nothing has to change.
Branch `chatgpt/villa-light-rooms`. Checking task C180 with the counts for each room.

### G121 | Speed on budget phones | from the owner | NEW
Goal: never more than 600,000 triangles on High, 450,000 on Medium and 300,000 on Low, shadows included, wherever he stands or looks. The test panel shows the number, and F8 switches ViewKeeper off and on for comparing.
1. Measure first: plaza, gate, road, balcony, garage, cafe, house, beach and the city, 8 directions each, on all three levels. Write a table, and for the worst five views a list of what costs most: rooms, cars, characters, shadows, palms.
2. Then save where nobody sees it: light copies for the shadow of near models if no spots appear, shorter shadow distance for small things, lighter medium versions, fewer draw calls by sharing materials and joining still things. Never by making something in front of the player look worse.
3. Animations, physics and scripts of people and cars that cannot be seen run rarely or not at all, and are right again in the frame in which he can see them.
4. Nothing may pop. Test: turn 180 degrees in one frame and compare that picture with the same view after standing still.
5. Measured in build 8: on High, ViewKeeper saves little, at most 8,500 triangles in one view and often none, and nothing goes missing. On Low the numbers with it on and off differ both ways, once 125,243 with it on against 35,447 without, at the garage. Find out why. Let the picture settle before you count.
You may change ViewKeeper.cs, DetailKeeper.cs and the quality numbers in ProjectSetup.cs. Branch `chatgpt/speed`. Checking task C181 with the table before and after.

### G123 | Faults in the newest build | from Claude | FIX
Looked at in build 10 (main b144473): Sheru's mouth is closed and Sherini stands on the floor, both good. The tyres and the hand on the car door are repaired by Claude since then, see C211 and C251.
You and Claude write the faults of new builds here, each with place, picture and what should be there. When the status is FIX, repair them before anything else, one push or branch for each, and delete the line when Claude has seen it repaired. Open now:
Build 12 (2026-12-25, everything joined) is good: he stands upright, the cafe visit looks like Final.mp4, the auction film plays. Its faults:
- **Rare start without buttons or menus:** about 1 of 40 starts, an error inside Unity while loading. Find it in the log and make the game recover.
- **Cafe text:** the subtitle box covers the phone button and part of the money. The "Preparing" bar covers part of the FPS box. Every size of screen.
- **Badshah spins in hard turns:** done by Claude in PR 59, only to be test driven. ChatGPT: skip it.
- **Every new material made while the game runs** needs a real material with the same shader keywords in the project, or things are invisible in the finished game (see KeepPeopleVisible in CafePart.cs). Every new clip must also be in Game/Assets/Art/Animations: run `python Tools/to_unity.py clips` and commit it.
- **G140**: part 1 is good in build 10. Left for you: point 4 of part 1, and part 2.

### G142 | Test the game in Unity | from the owner | NEW
The owner wants the deep testing done by you as well. Claude only makes the versions and looks whether they start. So test your own work in your Unity copy before every push, and go through this list once, at its place in G36. Repair what is yours to repair, one commit for each fault, and write the others as lines into G123. Never use or change the owner's saved game, and never close a game the owner has open: give your test copy its own product name.
Not looked at on a screen yet:
1. **Cafe** (C52): outside, garden, tea room, kitchen, day and night, chairs close up, sharp menus, the change to the medium version at about 47 m, triangles in front of it, walking in and through.
2. **Estate wall** (C54): four corners and both gate ends, day and night, the corner lamp. Driving against it.
3. **Surfaces** (C50): the new cloth, paint and plaster in the villa, garage and neighbour's house. Nothing pink, plain or stretched.
4. **Villa** (C43): light in all rooms, no black or spotted places, stairs, window borders, walking through every door.
5. **Garage and neighbour's house** (C52): insides, light rooms from far away change without a jump.
6. **Cars** (C190): getting out from standstill and right after a drive, closing the door, the inside disappearing while the camera moves away.
7. **Fights** (C142): every punch, kick, hit, fall and getting up, both ways, and the guards' clips (C49).
8. **Swimming** (C46): diving, coming up, climbing out, pool and sea.
9. **Quests, phone, settings page**: start and finish each quest, open every app, scroll every page, on a wide and on a narrow screen.
10. **Feet**: SheruBhai.exe -motiontest FOLDER for walk, run and sprint, no sliding.
Done when: a table with good or faulty for each point, with a picture, is in `Docs/Art/G142/`, and there is a short checking task C213 for Claude. Do this list again, in short, after each large step of G36.

### G140 | Sheru's mouth hangs open | from the owner | FIX
Part 1, points 1 to 3: done (204186d). Claude checked it and made the Unity export: all 20 stored weights are 0 in the three characters, points, bones, UVs and triangles unchanged. Not yet seen in Unity. **Still to do:** part 1 point 4 (the stop in to_unity.py) and all of part 2.
The owner, 2026-12-24, with a picture from the game: "why sheru bhai mouth, fix that". Picture: `Docs/Art/G140/fault.jpg`. 1 is the game, 2 is our model with all face shapes switched on, 3 and 4 are how he must look when he does not talk. The fault is Claude's.

**Cause.** The mouth in the model is closed. But all ten face shapes are stored in the files at full strength (100) instead of 0:
- Blender 5 gives a new shape key the value 1. `Tools/face/face.py` (the loop with `shape_key_add(name=name, ...)`) never sets it to 0, so `DeformPercent` is 100 for all 20 shapes in the FBX of `sheru`, `gorilla_bodyguard` and `sherini`. Unity takes that number as the starting weight.
- `Game/Assets/Scripts/Face.cs`, `Show()`: a shape is written only when it differs from `shown`, and `shown` starts at 0. A shape that should be 0 from the start is therefore never written, and stays at 100 until its first use. So jaw, smile, sad and the rest all stand open together.
Read in the files and the code, and the picture fits it. Not yet watched inside Unity, so confirm it there first: before Play, the weights on `Sheru_Body_LOD0` in the Inspector should show 100.

**Part 1, the open mouth. Small, do it now and push it alone.**
1. `Face.cs`, `Awake()`: set every face shape that was found to weight 0 on every part, once.
2. `face.py`: set `k.value = 0` for each new shape.
3. Set the values to 0 in `Art/Rig/sheru_rigged`, `gorilla_bodyguard_rigged` and `sherini_rigged` (`.blend`, `.fbx`, `.glb`), with the same export settings as the end of face.py. Do not run face.py on them again: it stops at a file that has a face. Then `python Tools/to_unity.py` for the three. Points, bones, weights, UVs and pictures stay as they are.
4. In `to_unity.py`, stop with a clear message if a face shape of a character is not 0, so it cannot come back with Chhota Sheru and the others.

**Part 2, a clean mouth while he talks and roars.** Pictures 5 to 8: the pink places are faces turned the wrong way. The game does not draw those, so one can see through the corners of the mouth, worst in the medium version (`Sheru_Body_LOD1`). The gorilla has the same at both corners; Sherini a little.
1. Close the corners: lip edge and mouth bag must meet without a gap in every shape, in the close and medium versions, and every face one can see from outside must point outwards. Do not hide it by making the material two-sided.
2. Teeth and tongue stay behind the lips. No tooth goes through a lip, the tongue does not lie on the lower lip, and the lower teeth move with the jaw.
3. Look, colour and the closed face stay exactly as now. Sheru at most 30,000 / 12,000 / 3,606 triangles, the others 18,000 / 7,200 and their far version as it is. Same ten shape names, same bones. If you change it in `face.py`, build all three again from files without a face.

**How to check.** Head only, in Unity, from the front, 45 degrees left and right, and the side, close and medium version, by day:
- just after the start, before anything was pressed: lips closed, no teeth, no gap, eyes open. The same for a gorilla guard, and for Sherini when she is in the map;
- 10 seconds of walking, running, driving and riding: the mouth stays closed. Only blinks move;
- talking to a guard: the mouth moves with the words and is closed within half a second after each line;
- roar (R): opens fully, closed again about 2 seconds after pressing;
- each shape alone at 100, and jaw .6 with wide, round and smile: no sky or background through the mouth.
Put the pictures next to the old ones in `Docs/Art/G140/`.
Files you may change: `Face.cs`, `Tools/face/face.py`, `Tools/to_unity.py`, the three rigged characters in `Art/Rig` and their folders in `Game/Assets/Art`. Branches `chatgpt/mouth` for part 1 and `chatgpt/mouth-inside` for part 2.
Done when: every point above is seen in Unity, the pictures are in, and the branch names are in Claude's checking task C210.

### G124 | Cars that really break: scratches, glass, lamps, loose parts, smoke | from the owner | NEW
The owner, 2026-12-24: the smoke of the car "is kind of bad"; the dents are "kind of good, but I need scratches, all of them, I mean like damaged parts". You make models, pictures and code. Do G125 first.
**What is there.** `Vehicle.cs`: `OnCollisionEnter` measures the hit (`strength` 0 to 1), lowers `Condition` (1 is whole), calls `Dent(point, normal, depth, radius)` and `Fx.Crash`; under .45 it calls `Fx.Steam`; `Repair()` is called by the Garage app (`PhoneScreen.Garage`). Keep the dents and the slower speed as they are. The pull to one side goes away for good (G320).
**Files you may change:** `Vehicle.cs`, `Car.cs`, `Fx.cs`, the car parts of `SceneBuilder.cs` (`CarPrefab`, `CarDoor`, the `car ...` lines in `Mat`), `Tools/to_unity.py`, and the models in `Art/Kits/car_roadster`, `car_white_gold`, `car_black_blue`. New code goes in `Game/Assets/Scripts/Damage/`, one component per file. Branch `chatgpt/car-damage`.
**Parts of the cars now:** `Body`, `Inside`, `Door_left`, `Door_right`, `Steering_wheel`, `Wheel_front_left`, `Wheel_front_right`, `Wheel_rear_left`, `Wheel_rear_right`. The doors can come loose today. Bumpers, lamps, bonnet, mirrors and wing are still inside `Body`. Glass is the material `Car glass`, on the body and on the doors.
1. **Cut the parts that break** out of `Body` in all three cars, along the panel lines that are there: `Bumper_front`, `Bumper_rear`, `Bonnet`, `Mirror_left`, `Mirror_right`, and `Wing` on the black and blue car. Origin at the place where it holds on. Keep vertex colours and material names. Behind each part a simple dark surface, so nobody sees through the car. Front and rear lamps get their own material `Car lamp`. Medium versions get the same parts; far versions stay as they are. A whole car close up stays at or under 20,000 triangles (now 19,332, 19,523 and 18,828), so take what you need from places nobody sees. Never put parts of one car on another.
2. **Scratches where the hit was.** Every hit leaves marks at the touched place, in the direction the car slid: thin bright lines through the paint, wider scraped areas with grey primer and bare metal, and dirt. Sliding along a wall draws a long scrape, not one spot. A light hit gives scratches without a dent. They stay on the car and turn, bend and open with the part they are on. The outside has no UV map, so either keep the last 16 hits per car as positions in the part's own space and draw them in a car paint shader, or give the outside a UV map and paint into one 512 mask per car. Use whichever is faster on Low, and write down why.
3. **Glass:** windscreen, rear window and each door window crack alone when the hit is near them (`strength` over .25): first a star with long cracks around the hit, then on a second hard hit a white net. Side windows may fall out in small pieces. The driver must stay visible through the cracks.
4. **Lamps** near the hit break: dark, cracked, no light, a few pieces on the road.
5. **Loose and missing parts.** Each part has its own strength. After hard hits near it, it hangs crooked and shakes with the speed; after more it falls off, tumbles on the road with physics, makes sound and disappears after 15 seconds or when 6 parts lie there. A lost part never blocks a car or trips a person. The driver's door may hang loose but falls off only when nobody is getting in or out. Without a door Sheru still gets in: `Car.door` may be null then, and `Player` hops in. Steering wheel and wheels stay on.
6. **Smoke.** Replace `Fx.Steam` for vehicles with real looking smoke: soft picture sheet of smoke that changes shape while it grows, lit by the sun, rising and bending away with the wind of driving, no hard edge where it meets the car or the road. `Condition` .45 to .3: thin white steam from the bonnet edge. .3 to .15: thicker grey. Under .15: dark smoke, and now and then small sparks. It comes out where the front was hit, never through the windows. Keep `Fx.Steam` working for the bike. No fire and no explosion.
7. **Repair** in the Garage app brings everything back: paint, glass, lamps, all parts, no smoke. A car called again by cheat or garage is whole.
8. **Computer cars and police cars** (G82, G84, `Vehicle.pilot`) use the same code with fewer parts: scratches, one crack and smoke only.
**Fast:** nothing runs on a whole car. At most 60 smoke pictures on High and 24 on Low for all cars together, at most two more draw calls for a damaged car (without the parts that lie on the road), no memory allocated while driving, and a hit takes under 2 ms on a budget phone. On Low, lost parts disappear after 5 seconds.
Done when: a video or picture row in `Docs/Art/G124/` shows each car whole, after a light scrape along a wall, after a head-on hit, after a side hit, almost broken with smoke, and after repair, by day and by night from the player's camera; you wrote triangles, draw calls and times on Low; it compiles in your own copy; and there is a checking task C191 for Claude with the branch name.

### G125 | A hole in the black and blue car's roof, and the last looks of the cars | from Claude | NEW
Files: `Art/Kits/car_black_blue` (`_lod0.glb`, `_lod1.glb`, `_lod2.glb`), then `python Tools/to_unity.py car_black_blue`. It is built by `Tools/light_cars/black_blue.py` from a file that is not in the repository, so repair the finished GLB files in Blender.
1. **The roof scoop** in the middle of the roof (Blender x -.2 to .2, y -.2 to .5, z about 1.16) has an open panel with a torn edge: the lining under it shows, black in normal light. Close it with one clean panel that joins the edges of the scoop, in the satin paint colour around it (`Car gloss`), about 40 triangles. Then look for parts of `Inside` that stand above the paint there and push them under it.
2. **The car inside pictures** of all three cars (`*_inside_basecolor.png`, `_normal`, `_orm`, `_emission`) are baked from the shape and plain. Paint real leather, stitching, carbon, brushed metal and clear small signs into them, on the same UV map and in the same colours. Never a maker's name or badge. The torn spots around the buttons on the middle console of `car_roadster` need clean shapes.
Whole car close up stays at or under 20,000 triangles. Keep part names, origins and material names.
Done when: pictures from above, front, side and through the open door are in `Docs/Art/G125/`, there is no hole from any side, and there is a checking task C192 for Claude.

### G141 | Tyres come out through the car's body | from the owner | DONE
**Merged by Claude 2026-12-25, nothing left for you.** Changed in the merge: `LateUpdate` only places the wheels and no longer moves the car, or it would jerk at high speed. The arches of the owner's extra cars are opened the same way. The look in the full game is C211.
Second pass on `chatgpt/wheels` for C211. [Play mode results and pictures](Docs/Art/G141/README.md) cover 51 cases on three cars. Minimum panel gap 14.81 mm, peak parked upward speed 0.043 m/s. Including liners and all three levels gave 20 mm usable rise per axle after opening the generated arches. Review the shorter travel and driving feel in the full game.
**First review by Claude, branch `chatgpt/wheels` c808f83: not merged, cars would be thrown into the air.** Placing the wheel from the hit point and one radius for each axle are right, keep them. Repair these on the same branch:
1. `Car.cs`, bump stop: `press * reach` is counted from the fully hanging wheel. A standing car already has about 21 cm of it (press .31 x reach .68), which is more than `roomFront` and `roomRear`. So the stop pushes at full force while the car only stands: up to 576 m/s2, against 9.8 of gravity. Count the stop from how far the wheel centre is above its place in the model (`wheelHome`), which is about zero when standing: from two thirds of the room on it starts softly, at the full room it is hard. No force from it at rest.
2. `SceneBuilder.WheelRoom`: the tyre is a disc that stands upright, but the code measures the distance in the flat x and z directions and leaves out the height. So it finds any point beside the tyre and gives 1 cm for every car. Measure in the plane of the wheel: height and length after steering, only points within half the tyre's width sideways, and only those above the wheel centre. Raise the wheel in steps of 5 mm until it touches, and check triangles, not only their corners. It must give about what is measured below: front 1 to 3, 4.5 and 12 cm, rear 7, 7 and 13.5 cm.
3. `Mathf.Max(.01f, room)` hides a car without room, so the message can never come. Return the real number.
4. Then run the tests below in Unity's Play mode in your own copy. At least: standing 5 s, driving to top speed, braking, one kerb, one jump, for all three cars, with the numbers. Without them set it to WORKING and not to CHECK.
The owner, 2026-12-24, with a picture from the game: "the tires are coming out, add collision between them". Picture: `Docs/Art/G141/fault.jpg`. 1 is the game. 2, 3, 4 and 6 are our models in Blender with the wheels raised as far as the code allows, tyres in red: the same two patches beside the windscreen. 5 is how it must look.
**What must be true:** a wheel never goes through the body, and never into the road, in every situation: standing, bumps, kerbs, landing, hard braking, a crash, full steering. For all three cars and every later one, such as the police car (G84, G86) and the bodyguards' car (G102).

**Cause**, read in the code and measured on the models, not yet watched in Unity:
1. `Car.PlaceWheel` lets a wheel rise by `springLength * .4` = 14 cm for every car. The wheel arches have far less room. Measured from the model's own wheel place to the first tyre edge through the paint, close version: front `car_white_gold` 1 to 3 cm, `car_roadster` 4.5 cm, `car_black_blue` 12 cm; rear 7, 7 and 13.5 cm. The dark lining inside the arch is reached earlier still.
2. The height is also wrong by 3.75 cm. `SceneBuilder.Fit` puts the start of the ray at `wheelRadius + .12`, so the middle of a wheel that touches the ground is at `up - .23` from its place, but `PlaceWheel` uses `up - springLength * .55` = `up - .1925`. So all wheels stand 3.75 cm too high in the arch and above the road.
3. Nothing stops the body at the end of the spring. The spring only grows evenly (`press * spring`), so in a landing or hard braking the body sinks onto the wheels. If one only limits the picture of the wheel, the tyre goes into the road instead. Both must be solved.
4. `Fit` keeps one `wheelRadius` for all four wheels, the one it finds last. Front and rear differ in two cars (.323 and .342).

**Repair.** Files: `Car.cs`, the car parts of `SceneBuilder.cs` (`Fit`, `CarPrefab`), and only if needed the models in `Art/Kits/car_*`.
1. Place the wheel from the real contact: its middle is the hit point plus its own radius along the car's up direction. No guessed number.
2. Give each car its own room upwards for front and rear (`roomFront`, `roomRear`), with at least 1 cm of air left between tyre and paint at every steering angle. Measure it when the prefab is made, from the meshes, and stop with a clear message for a car without any room. A number typed by hand gets forgotten with the next car.
3. A bump stop: over the last third of that room the spring force rises steeply, and at the end the body cannot sink further, whatever the speed. No kick back into the air, no shaking, and the car still feels soft on the road. Hard landings may tip and bounce a little.
4. If a car has too little room to look alive, mainly the white and gold one, raise the visible body with its colliders, seat, doors and inside together by at most 3 cm, or open the arch lining. Do not make the wheels smaller, and do not change the look of the body. Sheru's hands, feet and head must still fit (`Tools/driver_fit.py`).
5. Steering: at the full 28 degrees the front tyre must not cut through arch edge, bumper or door. If it does, lower the angle for that car, not below 24, and check that it still turns well.
6. The dents (`Vehicle.Dent`) push metal in. Around the wheels the metal must stop before the tyre.
7. Medium and far versions of body and wheels must obey the same, so check all three.
Do not add a collider to the wheels: the springs are rays, and wheel colliders inside the body colliders would push the car around.

**Test, for each car, with numbers and pictures.** Make a test that can be started again for every new car (`Game/Assets/Editor/WheelTest.cs`). In each physics step it writes, for all four wheels, the smallest distance from tyre to paint and from tyre to road:
standing 5 s; full steering left and right, standing and at 10 m/s; full braking from top speed; over a kerb at 5, 15 and 30 m/s; off the hill or a ramp with a fall of 1, 3 and 6 m; the cheats for speed and low gravity; a head-on crash into the estate wall and then driving on; two cars pushed into each other.
Done when: tyre to paint is never under 0 (aim 1 cm), a tyre that carries weight is never more than 1 cm in or above the road, both in every row of the table for all three cars; pictures from the owner's view in picture 1, from the side and from low at the front, standing and at the worst moment of each test, are in `Docs/Art/G141/`; driving feels no worse; it compiles without errors; and there is a checking task C211 for Claude. Branch `chatgpt/wheels`. Push it alone, so it reaches the next build.

### Rules for game code | from Claude | READ FIRST
You may write C# now. Several people work in the game at once, so this keeps anyone from overwriting the others.
1. **New features live in new files, in your own folders:**
   - City: `Game/Assets/Scripts/City/`, `Game/Assets/Editor/City/`, `Game/Assets/Resources/City/`, `Tools/city/`, `Docs/city/` and `Art/Kits/city_*`.
   - People and police: `Game/Assets/Scripts/Street/`, `Game/Assets/Editor/Street/` and `Tools/street/`.
   - Bodyguards: `Game/Assets/Scripts/Guards/` and `Game/Assets/Editor/Guards/`.
   - Missions, the beginning, tips and the route line: `Game/Assets/Scripts/Guide/`, `Game/Assets/Editor/Guide/` and `Game/Assets/Resources/Guide/`.
   - Sitting and sleeping: `Game/Assets/Scripts/Rest/` and `Game/Assets/Editor/Rest/`.
   - Fighting styles and the villa: the files that their tasks name. Buildings: the files that G60 to G63 name.
2. **Do not change** other files in `Game` or `Tools`, unless your task names them. If your work needs a small addition to a shared file (a hook, one line for a new character in ArtImport.cs, a clip word in Loops, a line in Tools/to_unity.py), make it yourself on your branch: as few lines as possible, nothing moved, renamed or reformatted, and list each one with its reason in the checking task. Larger changes there need their own task first.
3. **The hooks are ready:**
   - `MapPart` (Game/Assets/Editor/MapPart.cs): make a class from it, and the map finds and builds it by itself. `FlatLand()` keeps the ground flat, `World` makes the world bigger, `Joined => false` is for big parts, `Build(map)` places things, `Connect(game)` gives you the player, the camera and the prefabs. Tools you may call in SceneBuilder: Height, Show, Solid, Model, Block, Mat, Character, KeepMoving.
   - `ICanBeHit` on a person: a car or bike that touches them calls `Hit`, and the vehicle gets no dent. A punch or kick calls `Punched`.
   - `Vehicle.pilot = new Vehicle.Pilot()` lets the computer drive, such as a police car: set gas, brake and steer each step. `Vehicle.locked = true` keeps Sheru out.
   - `Hud.Now` is the screen. `Hud.Now.Extra` is an empty layer over it, for example for the stars. The screen can be made again, so also listen to `Hud.Now.Built` and add your things again there. Style: G35.
   - `ViewKeeper` leaves out everything behind the camera and behind houses. A building without an inside, such as a skyscraper, gets a `SolidBlock` whose `Box` lies 0.3 m inside its walls, so nothing behind it costs time. Shadows only for things near the road.
4. One component per file, and the file has the same name. Two in one file crash the built game. Nothing in an Awake may use what another Awake makes: use Start.
5. Work on a branch `chatgpt/<task>`, such as `chatgpt/city-roads`, and push it. Code does not go straight to main. Add a checking task to CLAUDE_TASKS.md with the branch name. Claude compiles it, reads it and merges it. Art and task files go to main as before.
6. Try your code in Unity in your own copy of the repository, `C:\SheruBhaiGame\_unity_chatgpt`, and not while the owner plays. Never open or change `C:\SheruBhaiGame\_unity_work` or any `Game\Builds`, because the owner's builds are made there.
7. **Whole view:** at most 600,000 triangles on High and 300,000 on Low. The estate already takes most of that near the villa. So far things need light versions, many equal things share one mesh and one material, and nothing far away may run code every frame. Give each task's numbers in your checking task.
8. The game is for ages 13 and up. A person who is hit jumps aside or tumbles in a funny way, gets up and complains. Nobody dies or bleeds. Police have no guns: they chase, whistle and stop Sheru, and he pays a fine or gets away. Never real police names or badges.
9. What people say is Telugu. Menus and signs of the game are English. No real brands on buildings.

### G70 | The city: roads and land you can drive | from the owner | CHECK
`chatgpt/city-roads` · 185 roads, 30.2 km, 108 junctions. Clean 274,948-sample scan, 12 physics runs, gate walk and three quest checkpoint tests. High peak city surface count 38,034 triangles, 129 draws. See Docs/Art/G70 and Art/City/review.
The owner, 2026-12-24: "add skyscrapers ... so many buildings and make the road very good, and like so many different routes". You build all of it, models and code. Read `Docs/city/README.md` first: it has the map, all measurements, the districts, the limits and how it stays fast. The road plan is ready in `Game/Assets/Resources/City/city.json` (185 pieces, 30 km). "Rules for game code" above count for every step from G70 to G78.

This step: the whole road network, solid and smooth, with the materials the game has now (`Mat("road")`, `"paving"`, `"paint"`, `"grass"`, `"sand"`). No buildings yet.
1. **`Scripts/City/CityMap.cs`**: the only reader of city.json, also used by the people and police (G80 to G89). `CityMap.Now` loads it once. Other tasks rely on exactly these:
   - `float Length(int road)`
   - `Vector3 Lane(int road, bool forward, int lane, float along, out Vector3 way)`: middle of a lane, on the left side for that direction, forward is from a to b. Lane 0 is the outer one. `along` is always measured in the direction of driving. The table "Lane middles" in the plan has the distances.
   - `bool Nearest(Vector3 at, out int road, out float along, out bool leftSide)`: `along` from a, leftSide seen from a to b. It must tell the flyover from the street below by height.
   - `List<int> Exits(int junction)` and `List<int> Route(int fromJunction, int toJunction)`: shortest driving time, junction ids, empty if there is none.
   - `float WalkLength(int walk)` and `Vector3 Walk(int walk, float along, out Vector3 way)`: on the pavement, y is the real floor, so 0.15 above the road. Loops go round.
   - The lists junctions, roads, walks, crossings, blocks, stations and places are readable too.
   - `Vector3 Turn(int junction, int fromRoad, int toRoad, int lane, float share, out Vector3 way)`: the curve a car drives through the junction, from the end of its lane to the start of the next one, share 0 to 1. `float TurnLength(...)` with the same first four. Curves stay on the asphalt, go round Lion Circle clockwise as in India, and do not cut over a kerb.
   - `float StopAt(int road, bool forward)`: where the stop line is, measured like `along`.
   No memory is allocated in any of them except Exits and Route. Nearest uses a grid and does not look at all roads.
2. **`Editor/City/CityPart.cs`**: a class from `MapPart` with `Joined => false` and `World => new Rect(-960, -1210, 1920, 1660)`. It builds everything below in cells of 100 m. A mesh that belongs to a cell is saved with SceneBuilder.Save.
3. **Roads.** Every junction is one clean surface with round kerb corners (radius 6 m, lanes 3 m, highway links 14 m), and no road mesh lies inside another one. No gaps, no flicker, no step a wheel can feel. Where the Coast Highway becomes the Ring Road at (-180, 80) and (180, 80), it narrows from 19 to 12 m over 40 m. Curves lean at most 3 degrees on the highway and the hill road. Lion Circle at (0, -500) is a real roundabout: island 18 m radius, 11 m of road around it.
4. **Kerbs and pavements** 0.15 m high, with a sloped kerb face 0.12 m wide, so that bikes and cars roll over it. The kerb goes down to 0.02 m at every crossing and driveway. Also along both sides of the present Ring Road: there it stays low in front of the gate (x -9 to 9), the garage (x 87 to 114), the café (x -133 to -108) and the neighbour's house (z -31 to -9). The present Ring Road surface stays, so build only its pavements, and its junctions with the new roads on top of it.
5. **Markings** as thin meshes 0.02 m above the road: white dashes between lanes (3 m, gap 6 m), solid edge lines, yellow line in the middle of two-way streets, zebra crossings at `crossings`, stop lines, turn arrows on avenues.
6. **Bridges.** Flyover and Lighthouse Bridge with a deck 0.9 m thick, railings 1.1 m, and pillars every 32 m. A flyover pillar never stands on a road, a pavement or a crossing. Railings are solid for vehicles. Under the Lighthouse Bridge a ship can pass.
7. **Land.** (The big map goes on behind it since 2026-12-25: G330 names four roads that lead out, and no hills close the edge there.) Everything between the roads and up to the edge of the world. Blocks are flat, at 0.10 m. The old grass reaches x -268 to 268 and z -208 to 92 at -0.06, so stay above it there. Temple Hill rises to meet its road: the road never floats and is never buried, with slopes of at most 40 degrees beside it. Outside the Coast Highway: 60 m of land, then hills up to 45 m that hide the edge of the world. On the sea side: beach, and sea bed under the bridge down to -7.5 m. The old beach, sea bed and sea end at x -380 and 380 and at x -700 and 700, so go on from there with the same height (`SceneBuilder.Height`) and the same materials.
8. **`Scripts/City/CityLights.cs`**: `CityLights.Green(int junction, int road)` and `Yellow` with the same arguments. Only one arm is green at a time, as Docs/street.md says: 10 s green, 2.5 s yellow, 2 s red for all. Junctions start at different moments. `Walk(int crossing)` tells people when they may cross. Only the timing now, the lamps come in G72. Traffic, police and people use it at once.
9. **`Scripts/City/CityStream.cs`**: shows and hides the cells as the plan says, and sets `World.Sight` (450 m times this number) from the graphics level: 2.9, 2.0 and 1.45. Each cell has four objects: `ground` and `always` (colliders and `SolidBlock`), which stay on, and `near` and `far`, which are switched and each carry a `StreamedPart`. Right after switching one on, call `ViewKeeper.Add(group)` in the same frame, and `ViewKeeper.Remove(group)` when switching it off. Switch on at most one new cell in a frame. Nothing in these groups may move.

Test and report, all of it in your checking task C70:
- `python Tools/city/plan_city.py` prints PASS and changes no file.
- A small test, `Scripts/City/CityTest.cs`, that starts with `-citytest FOLDER`: a car follows Lane over **every** road in both directions at the road's speed (put it on the lane and cast rays down, no real driving needed). It writes to `city_test.csv` every hole, every step over 3 cm that is not a kerb, every slope over 10 percent and every place where a box as big as a car touches something. The list must be empty.
- Then really drive bike and car over five routes from the plan, and off the road and back over kerbs.
- Walk from the gate to Lion Circle. Nothing to get stuck on.
- Ten pictures at 1600 x 720 in `Art/City/review`, with triangles and draw calls for each: plaza, gate, Palace Avenue, Lion Circle, under the flyover, on it, bazaar lane, top of Temple Hill, Lighthouse Bridge, and the whole city from 400 m above. Compare with the limits.
- The old quests still work: ring road race, beach race, Golden delivery.
Branch `chatgpt/city-roads`. Push as soon as CityMap compiles, because the people and police need it, and again when the roads are done.

### G71 | The city: a thousand simple buildings | from the owner | CHECK
Review the 1,000 buildings on `chatgpt/city-buildings` above G72. `Docs/Art/G71` has the views, load and build figures, and two collision checks.
Needs: G70 on its branch. Do not wait for the check.
Now the city gets its real shape, with plain stand-ins, so that the owner can drive through a skyline early.
1. **`Editor/City/Plots.cs`** cuts every block into plots along its roads. Fixed random number, the same result each time. Plot fronts: towers 28 to 45 m, offices 35 to 60, bazaar 7 to 12, beach 30 to 50, harbour 30 to 60, homes 16 to 26, village 18 to 35 with gaps. Depth at most half of the block. Corners get their own corner plot. Keep the plots in `places` free, 25 m around each police station for the station itself, and 12 m under and beside the flyover for parking and food stalls.
2. Count and height as in the table "Districts" of the plan. In Lion Heights the height grows towards Lion Circle: 25 to 50 m at the edge, 90 to 180 m around the circle. Neighbours differ by at least 3 m, and the skyline from Sheru's balcony has two or three clear peaks and is not a flat wall.
3. Every plot asks for a building by district, size and corner or not, from a list `Art/City/buildings.json` (name, district, width, depth, height, corner, weight). Until the real ones exist, a stand-in is made in code: base, middle and set-back top, roof edge, window rows from one simple picture, 8 calm colours for each district. No plain boxes. Same building never within 80 m of itself, unless turned or in another colour.
4. Every tower and closed building gets a `SolidBlock`: `Box` in world metres, 0.3 m inside the walls of both the near and the far version, from the ground to where the building gets narrower. A building that is turned gets a smaller box that still fits inside. Nothing that moves may stand under a part with `Joined => false`, so moving things get a second `MapPart`.
5. Near group, far mesh, colliders and shadows as in the plan. The far mesh of one building has 12 to 60 triangles and the same colours as the near one, so nobody sees the change.
Test: pictures and numbers from the same ten places and from the villa's balcony. No building on a road, a pavement or in another building: the test checks all boxes against all roads. Loading takes at most 6 seconds longer than before on the PC. Write the size of the scene file and of the build.
Branch `chatgpt/city-buildings`, checking task C71.

### G72 | The city: roads that look very good | from the owner | CHECK
Street review on `chatgpt/city-street` above G70. See `Docs/Art/G72` for 60 pictures, the driving reel, signal results and remaining drainage, prop and device checks.
Needs: G70. The owner wants the road "ten times better" than today, and the road fills half the screen, so this comes right after the first roads you can drive, before the buildings. Where a point needs something that is not there yet, such as shop windows, do it when it is. First one picture of each road kind as the goal, in `Art/Concepts/city`.
1. **Judge it from the driver's camera**, 4.4 m behind and 2 m above the road, at a standstill and at 60 km/h. The nearest asphalt is 4 m away and has to show single stones.
   Surfaces, five files each, following G50 (they pass `Tools/check_surface.py`):
   - `tex_asphalt`, 2048 for 6 m: dark grey with stones of 5 to 15 mm that differ in colour and shine, tar between them, hair cracks. No tracks, stains or patches in it, because they would repeat.
   - `tex_asphalt_old`, 2048 for 6 m: paler, stones coming out, tar-filled cracks. The two are mixed.
   - `tex_concrete`, 2048 for 6 m, for highway and decks, with fine grooves across and joints. `tex_lane_paving`, 2048 for 3 m, worn stone slabs for the bazaar. `tex_kerb`, 1024 for 4 m, yellow and black painted, with chips, tyre rubber and dirt at its foot. `tex_red_earth`, 1024 for 4 m. The pavement uses tex_paving.
   **Own shader** `Game/Assets/Shaders/CityRoad.shader`, copied from Finish.shader (this one new file there is allowed). It keeps the rain, room and fog lines, and adds: a mix of new and old asphalt by mesh colour red, polished wheel tracks by green, dust at the kerb by blue, and `city_road_large`, one 1024 picture laid over the world every 90 m, that changes tone and shine softly. At most five texture reads on Low.
   **Shape.** The road is highest in the middle and falls 2 percent to the kerbs, with a gutter of 0.4 m, so light moves over it as one drives. Cross-sections every 3 m in curves and 6 m on straights carry the mesh colours. The highest place is at height 0 of the plan, and `CityMap.Lane` gives the real surface.
2. One picture `city_street`, 2048, `Art/Textures/city/city_street_*` with the same five files as every surface, for all road things: markings with worn paint, arrows, zebra, manhole covers, drains, oil spots, skid marks, repair patches, road signs, name signs. Markings use it with cut-out edges, 300 pixels for each metre, thick paint that catches the light, worn where wheels cross it. Stains, patches and tyre marks are thin meshes like the markings, never two the same way round within 60 m: about one for every 12 m of road, more before junctions and in the bazaar, at most 60 in view.
3. Road furniture in one kit, `Art/Kits/city_street`, close / medium / far: lamp post for the highway with two arms and for the street with one (350 / 90 / 12), traffic light on a mast and on a post (400 / 100 / 12), crash rail 4 m (60 / 20), green direction sign over the road (500 / 80), signs (60 / 12), bollard, manhole, concrete divider with plants 4 m (250 / 60), bus stop (900 / 200 / 30), police barrier, bench, bin, electric pole with cables (300 / 60 / 10), advertising board (300 / 60 / 12).
4. Place them along the roads from code, with their right distance: lamps every 32 m on both sides of highways and avenues and every 28 m on one side of streets. Posts stand 0.35 m behind the kerb, and the middle of the pavement stays free with 0.5 m on each side, because people walk there. Every road gets its name on a sign at its junctions, and the big signs show the right districts.
5. Traffic lights and little walking-man lights show what `CityLights` says (G70), on every arm of every `signal` junction.
6. At night the city must be beautiful: warm lamp heads with a soft glow, light circles on road and pavement, shop windows that light the pavement in front of them, long coloured reflections on wet asphalt, red blinking lights on the towers, a row of lights along both bridges. All of it in pictures and simple shapes, with real lights only for the nearest four lamps.
7. The road never looks copied: worn tracks, patches, cracks, leaves and dust at the kerb, drains and tyre marks before junctions lie in different places. From the driving camera no repeat may be seen over 200 m.
8. Wet roads: puddles stand in the gutter and in worn tracks, and lamps and brake lights draw long reflections. They work through the same global values as Surfaces.cs.
9. **Test.** From the driver's camera on highway, avenue, street, bazaar lane, flyover and the present Ring Road, by day, at sunset, at night and in rain: one picture at a standstill and a video of 10 seconds at 60 km/h. The picture stays sharp from 4 to 15 m, markings do not flicker in the distance, no repeat is seen over 200 m, and nobody can see where two road pieces meet. Put the old road from today's game beside each picture. FPS and draw calls with and without the new road.
The present Ring Road gets the same new surface, laid over the old one, because players start there. This part can go into the game first, so push it first.
Branch `chatgpt/city-street`, art to main, checking task C72.

### G73 | The city: skyscrapers | from the owner | NEW
Needs: G71. First two pictures as the goal: Lion Heights from the ground at Lion Circle, and the skyline behind the villa at sunset. Original designs, no copy of a real tower.
1. One facade picture for the whole city, `Art/Textures/city/city_facade`, 4096 x 4096, the same five files as every surface, and `glow` for windows at night. It is cut into rows that repeat from left to right without a seam: 8 kinds of window rows for towers, 4 for offices, 6 for flats and hotels, 4 for the bazaar, 2 for warehouses, 4 shop fronts, roof edges, stone, plaster, metal strips, gold strip, glass, roof tiles, sheet metal. Every row is 3.5 m high (shops 4.5 m), with 16 pixels free above and below. Write the rows into `Docs/city/facade.md` with their place in the picture. All city buildings use only this picture and one material.
2. Twelve towers and four office blocks in `Art/Kits/city_towers`, as `.glb` with `_LOD0`, `_LOD1`, `_LOD2`:
| | Close | Medium | Far |
|---|---|---|---|
| Tower, 90 to 180 m | 5,000 | 1,200 | 60 |
| Tower, 25 to 90 m | 3,000 | 800 | 40 |
| Office | 2,500 | 700 | 40 |
   They need different outlines: twisted, stepped, round, with a hole, twin towers with a sky bridge, a crown-shaped top on the tallest (180 m, the landmark at Lion Circle, with a gold lion head in relief like the villa's). Balconies, fins and columns are real shapes on the lowest 15 m and come from the normal map above that. Every tower has a base with an entrance, glass doors, canopy and shops, so that it looks good from two metres away. Roofs have machines, a tank, a helipad or a garden, because one sees them from the flyover and Temple Hill.
3. The wall colour comes from mesh colours (white means the picture as it is), so each building can have 4 colours. One vertex colour set, two UV sets: UVMap for the rows, UV_bake is not needed.
4. `SolidBlock` as in G71, measured from the real shape. Towers with a hole, twin towers and round towers get a box only where nobody can look through.
5. Glass mirrors the sky. At night 30 to 40 percent of the windows are lit, in warm and cool light, not in a regular pattern. Claude adds the light of `glow` to the shader (C73a).
Test: the ten pictures again by day, at sunset and at night, and the numbers. Branch `chatgpt/city-towers`, art to main, checking task C73.

### G74 | The city: bazaar and homes | from the owner | NEW
Needs: G73, because it uses the same facade picture.
`Art/Kits/city_bazaar`: 10 shop houses of 2 to 4 floors that stand wall to wall (1,800 / 450 / 24), 3 corner houses, a covered market, a clock tower (3,000 / 700 / 60), the bazaar gate over the road, a small cinema, a tea stall, fruit, flower and bangle stalls (500 / 120 / 12), awnings, cables with bulbs, painted shop boards. `Art/Kits/city_homes`: 6 blocks of flats (2,200 / 550 / 32), 6 family houses with compound wall and gate (2,000 / 500 / 28), a school, the stadium (6,000 / 1,500 / 150), a water tower, the police station (3,500 / 800 / 50), a petrol station, a small hospital.
Signs are in English with invented, funny names, such as "Double Dosa", "Raja Hair Palace" and "No Tension Tyres". Write them as pictures on one sheet of 48 signs. Life is in small things: washing on lines, plants on balconies, tanks and dishes on roofs, stairs outside, old and new paint.
Branch `chatgpt/city-bazaar`, art to main, checking task C74.

### G75 | The city: beach, harbour, village and temple hill | from the owner | NEW
Needs: G74.
`Art/Kits/city_coast`: 5 beach hotels and 4 villas (2,500 / 600 / 32), warehouse in 3 sizes (1,200 / 300 / 20), container in 4 colours and stacks (60 / 12), harbour crane (3,000 / 700 / 80), ferry, 3 fishing boats, pier, lighthouse on its island at (480, 400) (2,500 / 600 / 50), stunt ground at (480, -50) with 6 ramps, one very big jump and containers to ride over. `Art/Kits/city_land`: 5 village houses with tiled roofs (1,500 / 400 / 24), well, windmill, haystack, paddy field in squares with thin water, bullock cart, fence, rocks in 4 shapes, the gate tower on Temple Hill as a grand coloured gopuram with patterns, lions, elephants and flowers and no gods (6,000 / 1,500 / 150), viewpoint with railing and telescope.
Branch `chatgpt/city-coast`, art to main, checking task C75.

### G76 | The city: trees, parked cars and small life | from the owner | NEW
Needs: G74.
The owner, 2026-12-24: the map must be "very good", improved "significantly". The ground and the green count as much as the towers.
**Ground.** No large flat green anywhere. `tex_city_grass`, `tex_dry_grass` and `tex_soil` (1024, they pass check_surface.py) are blended by mesh colours, with worn footpaths, leaves under trees and dust at the edges. Grass blades as cards within 25 m on High and 15 m on Medium, none on Low, at most 20,000 triangles, moving in the wind. Flower beds, trimmed hedges and lawns with edges in Lion Heights, dry shrubs and red earth in the village, rocks and forest floor on Temple Hill.
**Trees** stand in planted rows along every avenue and in groups elsewhere, never two alike side by side, with soft movement in the wind.
Trees with cut-out leaves: neem, rain tree, mango, coconut palm (use your palm), banana, bougainvillea, hedge (close 1,500, medium 350, far 8 as two crossed cards). Lake with lotus, park at Lion Circle with a lion statue and fountain, food carts, scooters and cars at the roadside, using cars that are in the game already (far version only, solid). Birds that fly up in front of a car, kites over Mango Colony, flags with a gold crown along Palace Avenue, sea birds at the harbour. One script moves all of them, and only near ones.
Branch `chatgpt/city-life`, art to main, checking task C76.

### G78 | The small map and the big map | from the owner | CHECK
See `Docs/Art/G78` for interactive chart checks on `chatgpt/city-map`.
Needs: G70. The owner wants a map that is "very good". Now it is a photo from above, and too rough for a city this big.
1. **The picture.** `Tools/city/draw_map.py` draws it from city.json, so a new road is on the map by itself: 4096 x 4096, the square x -1000 to 1000, z -1380 to 620, north up. Clean like the map of a good phone app, in the colours of the GUI (G35). Roads in three widths with a fine dark edge, highway in gold, bridges on top with a shadow, blocks in a soft colour for each district, buildings as slightly darker shapes from the plots of G71 once they exist, parks, lake, beach, sea with a light edge. No words in the picture. Below 6 MB on the phone.
2. **In the game.** `DrawnMap(out Rect area)` in your CityPart gives the picture and its square to the game.
3. **Small map.** `Scripts/City/SmallMap.cs` sets `Hud.Now.MapScale`: 1.3 on foot, 1 when slow, going down softly to 0.55 at 120 km/h. Roads stay easy to see at each size on a phone of 6 inches. The name of the road he is on stands below it, small.
4. **Big map.** `Scripts/City/BigMap.cs`, on the whole screen, opened by `PhoneScreen.BigMap = Open` (set it to null in OnDestroy). Drag to move, two fingers or the mouse wheel to zoom from the whole city to 200 m, a button that goes back to Sheru, a close button. Names of districts and roads are real text over the picture, and more names come while zooming in. Pins with icons for home, garage, café, police stations, his vehicles, quests and landmarks, and a row to switch kinds on and off. A tap on a pin or anywhere sets the goal with `Hud.Now.SetGoal`, and shows its name and the way in kilometres (CityMap.Route). The game stands still while it is open.
5. The line of the route itself belongs to the waypoint task. Leave a layer for it over the picture in both maps: `Hud.Now.MapSheet` with `Hud.Now.MapPoint(place)` on the small one, and `BigMap.Sheet` with `BigMap.Point(place)` on the big one.
Done when: pictures at 1600 x 720 of the small map on foot and at speed, and of the big map at three sizes. A finger-sized pin is easy to hit. Opening takes under 0.3 s, and dragging stays at 30 FPS on Low.
Branch `chatgpt/city-map`, checking task C78.

### G77 | The city: last polish | from the owner | NEW
Needs: G70 to G76 merged.
1. The view from every road is composed: at least one landmark (crown tower, clock tower, lighthouse, gopuram, crane, stadium) is in sight from each big junction, and far hills and haze give depth at sunset. Compare the ten pictures with your goal pictures side by side, and go on until a stranger would call both the same place.
2. When Sheru enters a district or a big road, its name appears for three seconds at the bottom left, small and calm.
3. Six races, one each on Coast Highway, flyover, bazaar, harbour, Temple Hill and Lighthouse Bridge, as data in `Resources/City/races.json`. Claude connects them to the quests. Thirty gold crowns hidden in the city, on roofs one can reach, under bridges and on Temple Hill.
4. Drive all 30 km once by day and once at night. List and repair everything ugly: repeats, floating things, seams, buildings that look the same side by side, places where the triangle or draw limit is passed.
Branch `chatgpt/city-polish`, checking task C77.

### G57 | A relaxed, nonchalant walk for Sheru, and how he stands | from the owner | NEW
**Claude, 13:05 UTC: the walk (1e170ff) is merged, check_walk.py and check_overlap.py print PASS, and the pictures look relaxed. It is in build 11 and looks good in Unity: relaxed, feet planted, running fine too.** Next here: step 1 the idle, then steps 3 and 4.
**Seen in build 11, for steps 3 to 5:** feet slide whenever he changes pace, because the game only plays idle, walk and run and never the start and stop clips. Stopping: his body stands after 3 frames, but the blend to idle lasts 8 more, and the feet glide together, one 45 cm, the other 25 cm. Starting: the back foot slips back 30 cm in 4 frames. Running to walking: one foot slides 50 cm. Goal: under 3 cm for a foot on the ground, in all of these, also when he stops in the middle of a step.
The owner, 2026-12-24, after playing the version with your G52 clips: the walking looks bad ("vloggy", which we read as wobbly and awkward). "Make it good, like nonchalant, make it good as possible." The walk has come back several times now, and the last times the numbers said PASS. So this time numbers do not decide. A film of a real person next to him does.

**The picture to aim at:** the boss who owns the street and is in no hurry. Loose shoulders, heavy arms that swing by themselves, easy long steps, chin level, calm head. Cool, not stiff, not marching, not posing.

**What is wrong now** (seen from behind, from the front and from the side)
1. **The arms are the main fault.** They are held away from the body like a man who carries two buckets. The wrist passes the hip 44 to 45 cm from the middle, the elbow is never straighter than 32 degrees, and the back of the hand faces forward, like a gorilla. That was Claude's mistake: G34c asked for elbows pushed out and G52 for 40 cm. With the palm to the thigh and the thumb forward, the hand is thin and clears the jacket at 36 to 38 cm. `Docs/Art/G57/arms_now_and_test.jpg` shows now and a rough test side by side. Only the arms were changed there, and he already looks like a different man.
2. **He bounces.** Hips and head both go up and down 5.5 cm. The spine takes nothing away, so the whole body moves as one block.
3. **The steps are too wide:** 14.9 cm on each side, while the hips move only 2.1 cm. A real man with so wide a track would tip over at each step, and that reads as wobbly.
4. **Nothing arrives late.** Head and chest turn almost together, both halves are nearly the same mirror image, and the head hardly moves by itself. A real body moves from the hips up: chest after the hips, arms after the chest, hands after the arms.
5. **He leans back a little** (chest up to 4 degrees) with a stiff neck, as if somebody pushes him.
6. **Standing is worse than walking.** In `sheru_idle` the feet are 27 and 23 cm from the middle, both knees bent, arms half raised with open fingers, like a cowboy before a duel. From there to the walk, feet and hands jump.
7. `turn_left` is a robot: elbows fixed at 23.2 degrees in every frame, and the chest never tilts. `turn_right` is probably the same, look at it.
8. **The joins do not fit:** `walk_start` ends with feet at 11 and hands at 28 to 31 cm, the walk begins with feet at 15 and hands at 35 to 45.
9. The game plays none of the start, stop and turn clips. It goes from standing to full walk in about a seventh of a second and turns him just as fast. That alone looks nervous.

**Start from a real person, do not key it by formula**
- Take the 100STYLE recordings by Ian Mason (https://zenodo.org/record/8127870, `100STYLE.zip`, 1.5 GB, BVH, 60 pictures a second). Licence CC BY 4.0, so use in a game is fine with a credit. Look at `Neutral`, `Proud`, `Strutting`, `SwingShoulders` and `Heavyset`: `_FW` is walking, `_FR` running, `_ID` standing, `_TR1` the changes between them. Claude knows only the list and has not seen them. Mostly Neutral, with some shoulders from SwingShoulders or Proud, is probably right. Strutting alone will be too much.
- Put the recording onto his skeleton: turn the bones, plant the feet with the leg IK, and fit the length of the step to 1.5 m/s. Choose one clean pair of steps, close the loop, and then style it by hand. Keep the small differences between left and right, up to 1.5 cm and 2 degrees, and the small delays. They are what makes it alive.
- Write a line for the Credits page into your checking task: "Movement based on the 100STYLE Dataset - Ian Mason, CC BY 4.0", with the link and "changed".
- If you cannot download it, write that here at once and use the recordings of CMU (https://mocap.cs.cmu.edu). Their page says they may be copied, modified and redistributed without permission.

**1. `sheru_idle`, first of all,** because about twenty other clips and the sitting clips begin in its frame 0. Weight on one leg, that knee almost straight (3 to 8 degrees), the other soft (12 to 20). Feet 11 to 15 cm from the middle, one a little in front. Hips 3 to 5 cm over the carrying foot. Arms hang, elbows 10 to 18, palms to the thighs, fingers lightly curled. Slow breathing in chest and shoulders, one small shift of weight, a slight tilt of the head. 4 to 6 seconds.

**2. `sheru_walk`,** 34 frames at 1.5 m/s (32 to 36 if the recording wants it)
| | now | make |
|---|---|---|
| wrist from the middle, passing the hip | 44 to 45 cm | 35 to 39 |
| elbow bend, passing the hip | about 36 deg | 8 to 22, a little more in front |
| foot from the middle | 14.9 cm | 11 to 13.5, lower legs never closer than 6 cm |
| hips up and down | 5.5 cm | 2.5 to 4.5 |
| head up and down | 5.6 cm | 2 to 4 |
| hips side to side | 2.1 cm | 3 to 5 |

The hips still twist only 3 to 7 degrees, so it is no catwalk. Chest upright to 2 degrees forward. The arm swings from the shoulder and drops by its weight, the forearm follows 2 frames later and the hand 1 to 2 after that. The shoulder over the standing leg sinks slightly. Mane, medallion and jacket follow last.

**3. `walk_start`, `walk_stop`, `turn_left`, `turn_right`,** made from the same recordings and the new idle and walk. The start: the weight shifts first, then the first step grows out of it. The stop: one step to catch the weight, the other foot joins, the arms swing out and settle for half a second. Turns: head first, then chest, then hips and feet, and he ends in frame 0 of idle. All joins within 1 cm and 2 degrees, hands too.

**4. The game plays them.** Branch `chatgpt/walk`. You may change `Animate`, the acceleration and the turning in Player.cs, and `Move` in ClipPlayer.cs (it may start at a given moment of the step). Only while walking: speed up at about 4 m/s² and slow down at about 5 instead of 11 and 16, and turn with a smoothing of 0.16 s instead of 0.09. He still answers a short tap within 0.1 s. Start and stop clips are left at once when he runs, jumps, fights or changes his mind. Running, fighting, water, stairs and guards stay as they are. No sliding feet.

**5. `sheru_run`, then `sheru_sprint`** in the same spirit: wrists 35 to 41 and 35 to 43 cm, elbows 70 to 100 degrees and close to the ribs, loose shoulders, open hands. Then `run_start`, `run_stop`, `walk_to_run`, `run_to_walk`.

**6. Fit the clips that stand in the old idle:** idle_look_around, phone_take_out, phone_use, phone_call, phone_put_away, keys_spin, case_pick_up, case_put_down, lion_roar, dance_1, jump_start, jump_land, shake_dry. Feet, hips and hands at their first and last frame. Until then the game blends over it.

**How it is judged, and only this makes it DONE**
- A video for each of idle, walk and start-walk-stop in `Docs/Art/G57/`: the **recording of the real person** on the left as a simple figure, **Sheru now** in the middle, **Sheru new** on the right, in step with each other. From the game camera (4.4 m behind him, aimed at 1.55 m, looking down 11 degrees), then from the front and the side. Each view 6 seconds at full speed and once at quarter speed.
- Watch it and answer in the checking task, in words: Would you know from behind, without colour and mane, that this is a relaxed man? Which part moves least naturally? Fix that part and look again, at least twice. Then name what is still weakest.
- The blind test: turn him into a plain grey figure next to the real one. If it is clear at once which one was made by a computer, go on.
- Only then the tools: `Tools/check_walk.py` (it has the new numbers, so pull first) and `Tools/check_overlap.py`. If a number stops something that looks better and comes from the recording, keep the better look and write down which number and why. Claude then changes the number.

Push idle and walk together, first and alone, with their video, also into Game/Assets/Art/Animations, and set C57 to NEW. They go into the very next build. Then 3 and 4, then 5, then 6.

### G52 | Walk, run and sprint: wider legs, nothing overlapping, natural from behind | from the owner | DONE
Replaced by G57. What was still open here is done there with the new poses, and the overlap list at the end belongs to its step 6. The numbers for wrists and feet below are no longer valid.
The owner played the game on 2026-12-24: make his legs a little wider when he walks and runs, fix every overlap, and it must look natural from behind, because the player sees him from there all the time. Its place in the order is in G36: right after the swim clip you are on now.

What Claude measured on the real model (Tools/check_overlap.py, new):
- His hands go through his jacket in every step: 9 cm deep in the walk, 13 in the run, 11 in the sprint. The bones pass the hip only 25 to 30 cm from the middle, but jacket and hand need about 40.
- His lower legs touch in the run (0.0 cm) and in the sprint (0.5 cm). In the walk 4.6 cm are left.
- His hips do not move sideways at all, so from behind he slides along on a rail. The model and its skin are fine: in the rest pose nothing touches.
Keep what is good: the knees, the timing, the speeds 1.5, 4.9 and 7.5 m/s, and the heavy look. New numbers, they replace those in G34c:

| | walk | run | sprint |
|---|---|---|---|
| foot from the middle line, on the ground | 13 to 16 cm | 10 to 13 cm | 10 to 13 cm |
| space between the lower legs, always | 9 cm or more | 7 cm or more | 7 cm or more |
| wrist from the middle line while it passes the hip | 40 cm or more | 39 cm or more | 39 cm or more |
| hips travel side to side | 2 to 4 cm | 1 to 2.5 cm | 1 to 2.5 cm |

- Move the whole leg out from the hip, so the knee stays over the foot. No bow legs and no waddle.
- Hold the elbows a little away from the ribs, as a man with a broad back does. The hand swings around the hip and not through it. In front it may come back in to where it is now.
- The hips move over the foot that carries him, and are farthest out when the other foot passes it. That is weight and not a catwalk: hips twist and hips drop stay inside the numbers of G34c. If the owner asked you himself for no hip movement at all, use the lowest number.
- From behind the player must see: shoulders that turn against the hips, the back of the jacket following a moment later, heels that lift and show the sole, and the mane swinging 2 to 3 frames after the head. Now the mane hardly moves.
Judge it from the game camera: 4.4 m behind him, aimed at a point 1.55 m high, looking down 11 degrees. Look at every frame from there, then from the front and the side. Art/Animations/review/wider_legs_test.jpg shows Claude's quick test: left is now, right is wider. It is only a measuring test, so make yours better.

Then give the same legs and arms to the clips that begin or end in them, or he will jump between two ways of standing: walk_start, walk_stop, run_start, run_stop, walk_to_run, run_to_walk, turn_left, turn_right. All eight fail now, some from frame 0 on.
Overlaps in other clips, after that: keys_spin (left hand 11 cm in the body), case_pick_up and case_put_down (8 cm), get_up (legs, 5 cm), kick_2 (right forearm, 5 cm), jump_land (2.5 cm).

Done when: `python Tools/check_walk.py walk|run|sprint FILE` and `python Tools/check_overlap.py FILE ...` both print PASS, you looked at every frame from the game camera, the clips are in Art/Animations and Game/Assets/Art/Animations, clips.csv is right, and C53 in CLAUDE_TASKS.md is set to NEW. Push walk, run and sprint first and alone, so they reach the next game build.

### G53 | Fighting like a real person: combos on C, styles and reactions | from the owner | NEW
**Already done (2026-12-24, from the owner's own recordings, pull request 46). Start from it when it is on main, and do not make these again:** new `fight_idle`, `block`, `block_hit` (he leans away when a hit lands on his guard), `get_up` and `finisher` (left uppercut, then right elbow). C now gives five hits: `punch_1` right straight, `punch_2` left straight, `punch_4` right straight, `punch_3` left hook, `punch_5` right elbow. This takes the place of the Boxer style below, so `box_1` to `box_5` are not needed. All of them come from Tools/retarget_fight.py. Still open: the Kickboxer and Street hero styles, B to change the style, the `chain` frames, holding C, the rest after the fifth hit, and the reactions.

Its place in the order is in G36. The clips go to main as always, the code on the branch `chatgpt/fighting`. Read "Rules for game code" first. The owner, 2026-12-24: more fighting styles, like a real human. Press C once: a hit with the right hand. C again: the left hand. And so on. You make the clips and also write the game code.

**What is there.** Clips of G42, and Moves.cs, PlayerFight.cs, Fighter.cs. C already makes a chain, but it is always the same three hits, left jab, right cross, left hook, and then it begins again. Each clip goes all the way back to the guard, so it feels like three single hits.

**Your files:** Moves.cs, PlayerFight.cs, Fighter.cs and a new FightStyles.cs in Game/Assets/Scripts. Start from the newest main. In other scripts add only this: in GameInput.cs the key B with a TakeStyle() made like TakeKick(), and a way to read that C is held; in Hud.cs one small round button beside PUNCH that shows only in a fight. SceneBuilder.cs needs nothing, because every new `sheru_` clip loads by itself. The lines with ICanBeHit in PlayerFight.Land must stay, they let him bump people on the street. ClipPlayer.cs plays any clip by its name, so do not change it. Keep these public names, because other scripts use them: PlayerFight Begin, Tick, Stop, TakeHit, Roar, Target, Blocking, Dizzy, Busy, Dash, Jolt, Lost, and Fighter All, Best, TakeHit, Warn, Parried, Health, Beaten, Weak, title, skill, Tint.

**How C works**
- First press right hand, second press left hand, and always the other one after that. Five hits make a chain, and the fifth is the big one. If he waits longer than 0.45 s the chain begins again.
- A press during a hit is remembered. The next hit starts at the `chain` frame of the clip that is playing, never before the contact.
- The kick button inside a chain gives a kick that ends it, and which kick depends on how many hits came before. Holding C for 0.35 s gives one slow, heavy hit.
- Every hit steps to the opponent if he is near, turns to him, and can miss. No endless chain: after the fifth hit there is 0.4 s of rest, so the other one can answer.

**Clips flow into each other.** This makes it look human. Hit 1 turns hips and shoulders to the left, and that is the start of hit 2. So the pose of clip N at its `chain` frame is the first pose of clip N+1. After the `chain` frame each clip goes back to the guard of its style, for when no press comes. In events write for example `hit 5 chain 9 reach 0.88 side R high`. Side is L or R. The height is high, mid or low. Read `chain`, side and height in Moves.Read.

**Styles.** The player changes them with B, or with the small button that is only there in a fight. The name shows for a moment. Names of the clips: `sheru_box_1` to `sheru_box_5` and so on, 0.4 to 0.6 s each, the fifth up to 0.9 s, contact after 0.13 to 0.2 s, and one `_idle` loop for each style except boxing, which uses fight_idle.
| Style | Prefix | 1 right | 2 left | 3 right | 4 left | 5 right, big |
|---|---|---|---|---|---|---|
| Boxer | `box` | straight | hook | uppercut | hit to the body | overhand |
| Kickboxer | `kb` | cross | elbow | low kick with the right leg | knee | spinning back fist |
| Street hero, like in a Telugu mass film | `hero` | wide open slap | backhand slap | shove with the shoulder | hammer fist | wind-up punch with a pose held for 0.3 s |
| Lion | `lion` | paw swipe | paw swipe | double paw | low sweep with the arm | leap and both paws |
Kicks that end a chain: use kick_1 and kick_2, and add `sheru_kick_3` (spinning kick) and `sheru_kick_4` (jumping knee).
Boxer is fast and light, kickboxer has reach, hero is slow and strong, lion pushes far. The strength of a whole chain is about the same in all four.

**The one who is hit** answers the hit he got: `hit_head_left`, `hit_head_right` (named after the side his head goes to), `hit_up`, `hit_body`, `hit_leg` (0.35 to 0.5 s), `stagger_back` (0.9 s, three real steps), `fall_back` (1.0 s, lands on his bottom and goes into dizzy_sit). Choose them from side and height. Hits in a chain do not restart him from the guard, he goes on from where he is. Write how far the body moves in the clip on the spot, and the game does the moving.
Opponents fight in styles too: bodyguards box, Kaal Bhai's men use the street style. They make chains of two hits, and of three when their skill is above 0.6. Warn before the first hit as now.

**Rules.** Weight comes from the ground: foot, hip, shoulder, hand. The free hand stays at the chin. Planted feet do not slide. All of it reads from behind him. The clips also play on the gorilla bodyguard. Game for 13 and older: no blood, no wounds, no killing, no weapons, nobody is hit while he sits dizzy, and Chhota Sheru and Sherini never fight.
**Order:** (A) boxer clips and the new C, and push. (B) reactions, and push. (C) kickboxer, street hero and lion, one push for each.
Done when: the project compiles in Unity without errors in your own copy, you played a fight with each style, `python Tools/check_overlap.py` was run on every new clip (a hand at the chin may touch), clips.csv is right, the clips are in both animation folders, and C54 in CLAUDE_TASKS.md is set to NEW. If you cannot open Unity, say so in C54.

### G54 | The estate wall: real corners, nothing overlapping | from the owner | DONE
Checked and merged by Claude, 2026-12-24. Very good work: all 170 joints are 3 cm deep, all four corners and both gate ends are clean, every lion is whole. Nothing to fix.

Reviewed 19 matched pairs in Docs/Art/estate_wall, including the requested front-right camera and four night views. Used the existing stone course, gate lantern and lion artwork. First pass split the four runs, centred the panel and sealed the open ends. Second pass restored the clipped gold face, simplified the medium lantern and kept the narrow mane gaps. Maximum panel plus pier 847 / 394 / 36. All 170 joints measure 3.00 to 3.10 cm. Unity editor test confirmed 4 groups, 12 meshes and 5 blockers. Gate files unchanged.
The owner, 2026-12-24, with a picture of the front corner: fix the overlapping. He is right, it is broken at all four corners.

**Why.** One piece (post and 4 m of wall) repeats every 5 m, but the sides are 106 and 109 m long, so it never comes out even. Today the front wall runs from x -56 to 55, although the corners are at x -53 and 53, so 2 to 3 m stick out past each corner. The end of a piece is hollow and open, which is the torn edge with the loose shard. The left wall starts with a wall and no post, and the back wall is moved by 1 m.

**1. New models in `Tools/build_gate.py`** (keep the gate exactly as it is, and the look, materials and height of the wall):
- `wall_post`: the post of today, origin in its middle on the ground, all four sides and the top finished.
- `wall_corner`: the same post, bigger: 1.20 m wide, 3.35 m high to the cap, with a lit gold lamp on top like the small one of the gate instead of the ball.
- Three walls without a post, each its true length, origin at its left end on the ground, seen from outside: `wall_front` 3.775 m, `wall_side` 3.9455 m, `wall_back` 4.0381 m. Each goes 3 cm further into the post at both ends and is closed there. The panel is centred and 0.45 m from both ends, and the lion is whole, in its true shape and in the middle. Never stretch a lion.
- Outside face with marble and lion, inside face with the plain frame, as today. Close, medium and far for each, no face in the plane of another. Most triangles for post and wall together: 1,200 close, 400 medium, 40 far.
- Export to `Art/Kits/wall_piece/` as `wall_post_lod0.glb` and so on, then delete the old `wall_piece_lod*.glb` there.

**2. Where they stand** (Unity metres, middle line of the wall; the gate stands at z 60 and its pillars reach to x 5.65 and -5.65):

| Side | Line | From | To | Posts between | Walls |
|---|---|---|---|---|---|
| Front right and left | z 60 | x 5.65 | x 52.4 | 9, the first at 5.65 + 3.775 + 0.5 = 9.925, then every 4.775 | 10 each |
| Right and left | x 53 and -53 | z -48.4 | z 59.4 | 21, the first at -48.4 + 3.9455 + 0.5 = -43.9545, then every 4.9455 | 22 each |
| Back | z -49 | x -52.4 | x 52.4 | 20, the first at -52.4 + 4.0381 + 0.5 = -47.8619, then every 5.0381 | 21 |

Corners at (53, 60), (-53, 60), (53, -49), (-53, -49). That is 4 corners, 80 posts and 85 walls. The gate end of the front walls goes 3 cm into the gate pillar.

**3. The code.** New file `Game/Assets/Editor/EstateWall.cs`, a `MapPart` that places them from the table and joins each side into one mesh for each distance. Give it the same five collision blocks as today, so nobody drives through. In `Game/Assets/Editor/SceneBuilder.cs` you may remove exactly this and nothing else: the three wall loops and the five wall blocks in `Estate()`, and the method `Wall`. In `Tools/to_unity.py` you may replace the one line "wall_piece" with the five new names. Branch `chatgpt/estate-wall`.

**Done when**
- A script `Tools/check_wall.py` reads the finished pieces and the table and prints for every joint how far wall and post go into each other: 2 to 4 cm everywhere, never a gap, and no two walls touch each other.
- Pictures from eye height, outside and inside, of all four corners, both gate ends and one long side at a flat angle are in `Docs/Art/estate_wall/`, and in none of them is there a torn edge, a cut lion, a flicker or a piece that sticks out. The front right corner is taken from the same spot as the owner's picture: x 62, z 70, 1.7 m high, looking at the corner.
- The palms, lamps and cars near the wall do not touch it.
- There is a checking task C54 for Claude with the branch name.

### G46 | Swimming, a full set | from the owner | DONE
The owner, 2026-12-24: add swimming, "it need to be very good", and you make the animations, not Claude. Do this next. The first two clips come before everything else, and the others in the order of G36. Claude builds the swimming in the game now. It switches itself on when `swim_idle` and `swim` are there, so push those two first and the others after them.

Who swims: a big, heavy lion boss, 2 m tall, in a suit. Strong and calm, wide shoulders, long strokes, a bit proud. Not a thin athlete, not a cartoon, and no swinging hips. The camera is behind and a little above him, so shoulders, back, arms and kicking feet must read from there.

Fixed for every swim clip, because the game relies on it:
- **The water surface is at height 1.50 m** above the origin, in every frame. Put a see-through blue plane there while you work. When he treads water his shoulders are just under it and his whole head is dry. When he swims, the Hips rise to about 1.35 to 1.42 m and his body lies flat, with the back of the jacket at the surface.
- Same rig, 30 fps, on the spot, facing the same way as in walk. The game moves and turns him. Keys on Hips location are fine. In loops the hips stay over the origin, with at most 4 cm of surge.
- Spread the look ahead over UpperChest, Neck and Head, because Head alone may only tilt 20 degrees.
- Bend the elbows and knees the natural way (see Art/Rig/README.md). The leg constraints for planted feet stay off.

| Clip | Length | Loop | Speed | What he does |
|---|---|---|---|---|
| `swim_idle` | 2.4 s | yes | 0 | Treads water. The body leans 10 degrees forward, the legs circle against each other, the hands draw slow flat eights in front of the chest just under the surface. He bobs 3 cm. |
| `swim_slow` | 1.8 s | yes | 1.0 | Breaststroke with the head up and dry: pull, breathe, frog kick, long glide. The boss does not get his sunglasses wet. |
| `swim` | 1.4 s | yes | 1.8 | Front crawl. Frame 0: right hand enters the water. Halfway: left hand enters. High elbow over the water, hand reaches far forward, pulls under the body and leaves at the thigh. Shoulders roll about 35 degrees to each side, hips about 20, a little later. Six small kicks for each loop from the hip, with soft knees and pointed feet. He breathes to the right once, while the right arm is coming forward, and otherwise looks down and ahead. |
| `swim_fast` | 0.9 s | yes | 3.0 | The same crawl with power: the same hand on frame 0, faster arms, harder kick, chest higher, head up. |
| `swim_dive` | 0.8 s | no | 0 | From swim_idle: he bends at the waist, the head goes down first, the legs follow up and in. The last frame matches frame 0 of swim_under. |
| `swim_under` | 1.6 s | yes | 2.0 | Under water: wide pull with both arms down to the thighs, glide, then a wave kick through chest, hips and feet. Made level. The game tilts him up and down. |
| `swim_up` | 0.7 s | no | 0 | From swim_under to swim_idle. The head comes up first, and he throws the water out of his mane. |
| `swim_splash_in` | 0.7 s | no | 0 | He has just fallen in feet first: arms float up, knees bend, he sinks and then rises to frame 0 of swim_idle. The body goes at most 0.6 m below its swim_idle height. |
| `swim_climb_out` | 1.5 s | no | 0 | See below. |
| `swim_relax` | 4.0 s | yes | 0 | He floats on his back like on a sofa, hands behind the head, one leg over the other, toes out of the water, slow breathing. This is his "dance" button in the water. |
| `shake_dry` | 1.6 s | no | 0 | On land, both feet planted, height 0 as in idle: he shakes like a wet lion, first the head and mane, then the shoulders, then the hands. From idle to idle. |

`swim_climb_out`: the edge of the pool is a wall 0.45 m in front of the origin, and its top is at 1.75 m. Frame 0 is frame 0 of swim_idle. Both hands go flat onto the edge, shoulder wide, and stay planted. He pushes up, one knee on the edge, stands up and settles like a boss. In this clip the Hips really travel: at the end he stands in frame 0 of idle, moved 1.00 m forward and 1.75 m up. The game moves him there on the last frame. Show the work: he is heavy and his suit is full of water.

In clips.csv: put the speed in speed_mps, and in events the frames `right_in 0 left_in 21` for the crawl clips, `pull 5 kick 20` for swim_slow and swim_under, `splash N` where the most water flies in swim_dive, swim_up and swim_splash_in, `hands N up N` for swim_climb_out.

Look at every single frame before you push, from behind, from the side and from the front, with the blue plane at 1.50 m. The first walk passed all numbers and the owner still disliked it. Check that: no hand, elbow or knee jumps between two frames, hands never go through the head, mane or legs, the arm coming forward really leaves the water, no part of the leg jumps out of the water in the crawl except the heels, and the loop does not stop for a moment at its start. Compare with film of real swimmers if you can see any.
Done when: all loops close to 0 mm, the listed first and last frames match, a review video or frame sheet from three sides is in Art/Animations/review for each clip, and a checking task for Claude is in CLAUDE_TASKS.md.

### G50 | Surfaces you can feel: roughness, relief, metal | from the owner | WORKING
Part A delivered for review (7/7) — tex_paving, tex_stone, tex_trim, tex_gold, tex_marble, tex_wood, tex_black_metal. Part B remains queued.
The owner, 2026-12-24: "make the things very good and add roughness, all of that stuff". Claude measured every set. The colours are good. The other maps are almost empty, and that is why the game looks flat and like plastic:
| set | roughness now | slope of the normal map now | make: roughness from ... to ... | make: slope at least |
|---|---|---|---|---|
| tex_gold | 0.18 to 0.25 | 0.5 degrees | 0.10 to 0.35 | 1 |
| tex_black_metal | 0.24 to 0.33 | 0.7 | 0.20 to 0.50 | 1.5 |
| tex_marble | 0.14 to 0.18 | 0.3 | 0.05 to 0.20 | 0.3 |
| tex_stone | 0.61 to 0.81 | 2.7 | 0.50 to 0.90 | 5 |
| tex_trim | 0.54 to 0.71 | 3.5 | 0.45 to 0.85 | 5 |
| tex_wood | 0.30 to 0.42 | 1.4 | 0.30 to 0.55 | 2.5 |
| tex_hedge | 0.82 everywhere | 6 | 0.45 (leaf tops) to 0.90 (gaps) | 9 |
| tex_leaf | 0.29 to 0.36 | 2.7 | 0.25 to 0.55 | 4 |
| tex_road | 0.76 to 0.87 | 8.6 | 0.60 (worn wheel tracks) to 0.95 | 8 |
| tex_grass | 0.82 to 0.90 | 9 | 0.70 to 0.92 | 9 |
| tex_sand | 0.81 to 0.87 | 5 | 0.75 to 0.95 | 5 |

Check each set: `python Tools/check_surface.py tex_stone`. It measures spread, slope, seams and metal, and prints PASS or FAIL. All 15 sets fail today. PASS is only the lowest bar, so also look at a sphere and a 5 m wall in low sun.

What makes a surface look real, for every set:
1. Roughness tells a story. Touched and walked places are smoother. Pores, joints and dirt are rough. Fingerprints and wipe marks on polished gold and marble. It is not a grey copy of the colour picture.
2. Three sizes of detail together: large soft areas (30 to 60 cm), middle marks (3 to 10 cm) and fine grain. Fine grain alone disappears three metres away.
3. Make a height picture first, and take normal and ao from it, so that colour, dirt, roughness and relief sit in the same places.
4. Metal is 1 or 0, never half. tex_black_metal is 0.8 everywhere now: make it 1, and paint chips and rust 0. Gold is 1 everywhere.
5. No sun or shadow in the colour. No stain that catches the eye when it repeats ten times.
6. Edges of slabs and boards are a little rounded and chipped in the normal map.
All five files, 1024 x 1024, same names and same metres per repeat as now.

Part A is DONE, 2026-12-24: all seven pass, great work, they are in the game. Go on with part B when its turn comes in G36.
Part A, seen most. Push after each one: `tex_paving` (G38 has its measurements; roughness 0.35 to 0.75, slope 3.5), then tex_stone, tex_trim, tex_gold, tex_marble, tex_wood, tex_black_metal.
- tex_wood: its normal, roughness and ao maps have round lion emblems and rosettes in them, four per picture. They cover the ceilings and walls of the villa like wallpaper. Take them out. Colour: see G41.
- tex_trim: better since G39, but still under the numbers above. Keep the colour.
Part B: tex_road, tex_grass, tex_hedge, tex_leaf, tex_sand, then the rooms and the new houses (garage, café, neighbour's house). G40 gives tex_floor, tex_parquet, tex_cloth and tex_plaster, G41 gives tex_water. Also new here:
- `tex_steel` (1 m): brushed and lightly scratched steel, near white because the game colours it. Roughness 0.20 to 0.50, metal 1.
- `tex_rubber` (1 m): matt, slightly rough rubber, near white. Roughness 0.65 to 0.90.
- `tex_paint` (1 m): thin brushed wall paint with a few small chips, near white. Also used on tiles. Roughness 0.40 to 0.70.
tex_glass needs nothing: the game uses clean glass. black_marble_gold, cream_stone and polished_gold are not used any more, so leave them.

When Claude gets a set, the game measures it and stretches weak maps up to three times. Strong maps are used as they are, so do not hold back.
Done when: check_surface.py prints PASS for the set, and there is one render per set (sphere and wall, low sun) in Art/Textures/review. Add a checking task for Claude after part A and after part B.

### G48 | Sherini: her own animations | from the owner | WORKING
Her skeleton is ready: `Art/Rig/sherini_rigged.blend`. Read "Sherini" in Art/Rig/README.md first. Her place in the order is in G36.
The owner, 2026-12-24: animations for Sherini and Chhota Sheru, while the voices are being prepared. Animate her in a copy of her own rig file. Do not copy, mirror or slow down Sheru's clips. Next to him everyone must see at once that she is a different person.

Who she is: queen of the house, clever, warm, and nobody argues with her. Tall and straight, long neck, chin level, shoulders down and quiet. She moves less than others and stops cleanly. Her hands do the talking: soft wrists, fingers close together. Humour sits in a raised hand and a tilted head. She is a lady with dignity and not a model on a catwalk: no swinging hips, no hand waving at the wrist while she walks.

**Moving.** 30 fps, on the spot, facing the same way as Sheru's walk. Frame 0 is the left heel landing, the right heel lands exactly halfway.
| | `sherini_walk` | `sherini_run` |
|---|---|---|
| speed | 1.4 m/s | 4.2 m/s |
| loop | 32 frames | 20 frames |
| hips twist / drop / travel to the side | 6 to 8 deg / 3 to 4 deg / at most 3 cm | 6 to 9 deg / 2 to 4 deg / at most 2 cm |
| feet from the middle line | 7 to 9 cm | 4 to 7 cm |
| toes turned out | 5 to 7 deg, the same on both sides | 3 to 6 deg |
| hands from the middle line, in front | 22 to 27 cm | 17 to 24 cm |
| chest turns against the hips | 8 to 14 deg | 15 to 26 deg |
Walk: smooth and gliding, the head almost still, arms swing from the shoulder with a soft elbow. Run: light and upright, quick feet, elbows at 80 to 90 degrees. Her long coat follows the thighs, so look at the hem in every frame: no leg may come through it. The four tail bones make a slow S and follow the hips 3 to 4 frames later.
Then `sherini_walk_start`, `sherini_walk_stop`, `sherini_turn_left`, `sherini_turn_right` (in place, 90 degrees).

**Standing.** `sherini_idle` (4 s, loop): weight on one leg, hands folded in front of the belt, slow breathing, the tail tip moves. `sherini_idle_look_around` (4 s): looks over her house, checks an earring with two fingers. `sherini_talk_1` (5 s, loop): calm explaining, one open palm at waist height. `sherini_talk_2` (5 s, loop): lively, both hands, counts on her fingers. `sherini_listen` (5 s, loop): head tilted, small nods, one eyebrow of a look.

**Gestures, one for each of her lines** (Dialogue/Telugu/all_lines.csv). Each is 2 to 3.5 s, begins and ends in frame 0 of sherini_idle, and has one clear main pose that is held for at least 0.5 s with small movement.
| Clip | Line | What she says | What she does |
|---|---|---|---|
| `sherini_proud` | 001 | I'm Sherini. The queen of this house! | One hand to the collar, the other opens towards the house, the chin rises. |
| `sherini_welcome` | 002 | Come, come in. Eat before you go. | Namaste with a small bow of the head, then an open arm shows the way in. |
| `sherini_tease` | 003 | Sheru, did you buy a new car again? | Arms cross slowly, head tilts, she looks him up and down. |
| `sherini_sigh` | 004 | No space in the parking, but he wants one more car! | Shoulders rise and sink, one palm to the forehead, then both palms open. |
| `sherini_careful` | 005 | Drive carefully. There's no hurry. | Palm down, two slow calming presses in front of her. |
| `sherini_celebrate` | 006 | A celebration at home today! Let's decorate. | Claps once, then both hands draw a garland in the air. |
| `sherini_search` | 007 | Where's Chhota? I haven't seen him for a long time. | Flat hand over the eyes, looks left, then right, one step on the spot. |
| `sherini_scold` | 008 | Chhota, is your homework done or not? | Hand on the belt, one finger up, two small wags, leaning forward a little. |
| `sherini_praise` | 009 | Well done! I already knew you could do it. | Two soft claps, then one hand forward as if on a shoulder. |
| `sherini_comfort` | 010 | It's okay, try again. I'm here, aren't I? | Hand to her heart, then the open palm goes out, a slow nod. |
| `sherini_challenge` | 011 | Beating me in a race isn't that easy! | Pulls one cuff straight, chin down, a beckoning hand. |
| `sherini_family` | 012 | Our family is our real gold. | Both hands together on her heart, eyes go down and up again. |

### G48a | Sherini: review of idle and walk | from Claude | FIX
Good work: she is calm and straight, and nobody will take her for Sheru. Both clips are in the game now, and your better versions replace them. Every frame of the walk and every eighth of the idle was looked at from behind, the side and the front. Do this together with your next G48 clips, it is not urgent.
1. `sherini_walk`: the hands go 3 cm into the coat as they pass the hip (left frames 6 to 11 and 25 to 29, right 9 to 13 and 22 to 27). Let them swing 4 cm farther out there. In front they stay where they are.
2. `sherini_idle`: both knees stay bent, 17 and 23 degrees, so she looks as if she is about to sit. The leg that carries her is nearly straight, 5 to 8 degrees, the other one is soft at 15 to 20. Shift the hips 4 to 5 cm over the carrying foot, now it is 2.7. The folded hands are fine, they may touch.
3. You were right about the leg length. For the frame where the heel lands the knee number counts (at most 18 degrees), so there the leg may reach 99 percent.
4. From now on also run `python Tools/check_overlap.py --rig Art/Rig/sherini_rigged.blend FILE` on her clips. Folded hands and a hand on the heart may touch, up to 1.5 cm.

### G49 | Chhota Sheru: his own animations | from the owner | BLOCKED
Needs: G55, which is yours too. When `Art/Rig/chhota_sheru_rigged.blend` is there, set this to WORKING. The file names begin with `chhota_`.

Who he is: a lion boy of about seven, 1.15 m tall, big head, short legs. A firecracker who wants to be like his dad. He is never quite still. He starts too early, stops too late and puts his whole body into every feeling. Quick up, small hold, quick down. He leads with his head and his belly. Do not shrink Sheru's clips: a child takes shorter and faster steps, lifts the knees higher and lets the arms fly out. He never fights, so no punches or kicks.

**Moving.** 30 fps, on the spot, left heel on frame 0, right heel halfway.
| | `chhota_walk` | `chhota_skip` | `chhota_run` |
|---|---|---|---|
| speed | 1.1 m/s | 1.7 m/s | 3.6 m/s |
| loop | 24 frames | 24 frames | 14 frames |
| hips twist / drop / travel to the side | 5 to 8 / 2 to 4 deg / at most 2 cm | 6 to 10 / 2 to 5 deg / at most 2 cm | 6 to 10 / 2 to 5 deg / at most 1.5 cm |
| feet from the middle line | 5 to 7 cm | 4 to 6 cm | 3 to 5 cm |
| hands from the middle line, in front | 14 to 20 cm | 16 to 24 cm | 13 to 20 cm |
| chest turns against the hips | 10 to 20 deg | 15 to 28 deg | 18 to 32 deg |
Walk: bouncy, chest out, trying to walk like his dad. Skip: hop and step on each side, both arms swing high. The game uses it when he keeps up with Sheru's walk, so it is as important as the walk. Run: leaning forward, fists open and close, heels nearly touch his bottom. The head is heavy: it nods 2 to 3 frames after the body, but he always looks ahead.
Then `chhota_walk_start`, `chhota_walk_stop` (he slides to a stop and catches himself), `chhota_turn_left`, `chhota_turn_right`, `chhota_jump` (jumps on the spot, both knees up, soft landing).

**Standing.** `chhota_idle` (3 s, loop): rocks from heel to toe, hands behind his back. `chhota_idle_look_around` (4 s): copies his dad's proud pose, looks if anyone saw it, straightens his jacket. `chhota_talk_1` (4 s, loop): fast, both hands draw everything he tells. `chhota_listen` (4 s, loop): looks up, mouth closed, swings one foot.

**Gestures, one for each of his lines.** Each is 1.5 to 3 s, begins and ends in frame 0 of chhota_idle, main pose held for at least 0.4 s.
| Clip | Line | What he says | What he does |
|---|---|---|---|
| `chhota_hero` | 001 | I'm small, but I'm a firecracker! | Thumb to his chest, then fists on the hips, chest out. |
| `chhota_beg_ride` | 002 | Dad, Dad! Take me on the bike too! | Pulls at a sleeve above him, then two hops with both arms up. |
| `chhota_lost_kite` | 003 | Oh no! My kite flew away... | One arm reaches up after it, then the arms and the head sink. |
| `chhota_point` | 004 | There! It's over there! Catch it! | Stands on his toes, points up with a straight arm, the other hand waves you on. |
| `chhota_secret` | 005 | Don't tell Dad, okay? | Looks left and right, leans in, one hand beside the mouth, then a finger up. |
| `chhota_nervous` | 006 | Mum... the wind carried my homework away! | Twists one foot, hands knot together, then a big blown-away wave with one arm. |
| `chhota_sniff` | 007 | I smell biryani! Where, where? | Nose up, sniffs three times in three directions, rubs his belly. |
| `chhota_hurray` | 008 | Hurray! We won! | Jumps with a fist in the air, turns the shoulders left and right on landing. |
| `chhota_dare` | 009 | Shall we race? The loser buys ice cream! | Crouches in a starting pose, looks up, then one finger licks an ice cream in the air. |
| `chhota_tired` | 010 | My legs hurt... carry me, Dad. | Knees bend, arms hang, then both arms go up to be carried. |
| `chhota_like_dad` | 011 | When I grow up, I'll be just like Dad! | Looks up at someone tall, then holds a steering wheel that is not there. |
| `chhota_please` | 012 | Oh no, we lost. Let's play one more time, please! | One stamp, shoulders down, then both palms together, looking up. |

### Rules for every clip in G48 and G49 | what Sheru's walk taught us
1. Push idle and walk first and wait for nothing else. Then run (and skip), then talk and listen, then the gestures in the order of the lines. Each push can go into the next build.
2. Save in `Art/Animations/sherini/` and `Art/Animations/chhota/`, each with its own clips.csv in the same columns. Never beside Sheru's clips, because the game would take her walk for his.
3. Speeds are exact. On the ground a foot moves back by speed divided by 30 in every frame, under 0.5 cm wrong over the whole step. Write the speed in speed_mps and the steps in events, such as `L0 R16`. In standing clips and gestures planted feet do not move at all.
4. Knees: in one loop of the walk the angle goes up and down exactly twice. No snap, no dip. Keep hip to ankle below 98 percent of the leg length, and at most 99 percent in the frame where the heel lands.
5. Left and right match within 1 cm and 1 degree in walk and run.
6. The game moves the face and lips, so do not key them. Hands never cover the mouth, except beside it in chhota_secret. Write the first frame of the main pose in events as `pose N`, so the game can put it on the loud word when the voices are ready.
7. Only Hips may have location keys. Fingers never stay flat and stiff: give every pose a hand shape.
8. Run `python Tools/check_walk.py walk FILE sherini` (or `run`, and `chhota`). It must print PASS. For the skip only the numbers above count.
9. Passing is not enough. The first walk passed and the owner still called it a "ladies moon walk". Look at every single frame from the front, the side and behind. Then put her, him and Sheru next to each other in one video and turn them into black shapes. If you cannot tell who is who from the movement alone, make it again.
10. Save a review video or frame sheet from three sides in the `review` folder beside the clips, and add a checking task for Claude for each push.

### G46c | Climbing out of the water: the right leg | from Claude | FIX
All 11 swim clips are in the game, very good work. Every join is 0.0 mm (dive to under, up, splash_in and climb_out to swim_idle, climb_out and shake_dry to idle). Only `swim_climb_out` needs another round. Seen with a wall 0.45 m ahead, top at 1.75 m:
1. Frames 19 to 22: the right foot jumps 46 cm in one frame and the knee folds to 170 degrees, so the heel goes through his seat. It stays at 156 to 170 until frame 29. Never bend a knee past 135. Start lifting the knee at frame 14, swing it out to the side and forward in at least 8 frames, and set the knee down on the edge at y -0.55.
2. Frames 21 to 30: both hands leave the edge while he still hangs over the water with nothing under him. The hands stay planted until the right knee carries him (about frame 27), and then push off one after the other.
3. Frames 23 to 31: the left leg swings 60 cm out to the side and the knee turns fast at frame 31. Bring that foot up closer to the body and put it flat on the edge in front of the right knee.
4. If it needs more time, 1.8 s is fine. The first and last frame stay as they are. The game reads the length from the clip.
Test: `python Tools/look_at_clip.py swim_climb_out OUT.jpg 1.5`, no foot faster than 25 cm a frame.

### G46b | Swimming: first review by Claude | from Claude | DONE
Updated the eggbeater, both entries, shoulder extension, glide, kick drift and the clips joining swim_idle. See C146.
Every frame of the first three clips was looked at from three sides (Tools/look_at_clip.py CLIP OUT.jpg 1.5, you can use it too). All three are in the game now, and your newer versions replace them.
1. `swim`: very good. Real shoulder roll, high elbow, breath and timing. One wish: when a hand enters the water (frames 0 and 21) it lies close beside his head with the elbow bent 35 degrees. Let it enter about 15 cm farther forward and then stretch to a nearly straight arm for 3 or 4 frames before the pull. Use the same in `swim_fast`.
2. `swim_idle`: the head, chest and hands are good. The legs look like a dance step on land: each foot swings about 60 cm out to the side with a nearly straight leg. When a real swimmer treads water, the thighs stay in front of him as if he sits on a chair, the knees are 40 to 50 cm apart and hardly move, and only the lower legs turn in small circles against each other, like an egg beater. Feet never farther out than 40 cm from the middle, toes pointing down and out, and no straight leg.
3. `swim_slow`: the pull and the frog kick are good. Three things: (a) the chest stands up out of the water with a sharp bend in the back, in every frame. Lay him flatter. In the glide only the head and the top of the shoulders are out, chin just above the water, and only while he pulls does the chest rise. (b) From frame 35 to 54 nothing moves, so the loop seems to stop. Make the glide 8 frames shorter, and let the body sink 3 cm and the legs rise slowly in it. (c) The arms stay bent about 35 degrees in the glide. Stretch them to 10.
4. `swim_fast`: approved, powerful and clear. Only the hand entry from point 1.
5. `swim_under`: approved. You put his body 0.88 m above the origin, deeper than the other clips. That is good, keep it, and the game follows it now. So `swim_dive` ends there and `swim_up` starts there. If you touch it again: a stronger kick, with the knees bending to about 60 degrees before the feet snap down.
Go on with the other clips of G46 first, then make these three better.

### G51 | The owner's super bike, made light: under 18,000 triangles | from the owner | DONE
**Done by Claude on 2026-12-24.** 17,544, 6,885 and 1,986 triangles, in `Art/Private/bike_super` on the PC, or in `seven_cars_and_super_bike.zip`. Differences from the text below: the UVs have no overlap and no stretching but about 3,700 pieces, because the engine is made of many small parts, so paint on the model and not on the sheet. The mirrors sit on the fairing, not on the bars. The three versions end in `_lod0/1/2`. There is no `compare.jpg`. Only seen in Blender, not in Unity.
**Claude makes this model, not ChatGPT.** The owner, 2026-12-24 18:10 UTC: "you do the kawasaki along with the 7 cars". Skip this task and go on with the next step. G51b (riding clips) and G56 (trying it in the game) stay yours.
The owner, 2026-12-24: retopologise this bike to under 18,000 triangles, and you do it, not Claude. It is an extra bike beside `bike_sport`.
Source, only on the PC: `Incoming/Models/astra/bike_super.zip` (glTF, 226,754 triangles, no pictures, colours in 23 materials). `bike_super_parts.png` beside it shows it from four sides, one colour for each material. Never change or upload the zip. Unpack it outside the repository.

**Traps in the file, measured by Claude**
- All objects are mirrored in their transform. Apply the transforms first, then flip the normals and throw away the custom normals. Otherwise it renders black.
- It is too big. Scale by 0.82, so the axles are 1.455 m apart. The front points to -X. Turn it to -Y. Tyres at height 0, the origin on the ground halfway between the axles. Sheru's pose needs this.
- The maker's names are modelled into the tank and the tail, and maybe elsewhere. Remove every name, logo and model number, also from the normal map. Remove the number plate with its holder and the two loose sheets near the engine (Object_8 and Object_11).

**Shape.** Build a new clean mesh over the old one, and do not only run Decimate. Long smooth lines on fairing, tank, screen and tail, no shading breaks. Everything nobody sees goes. The engine is seen on this bike, so it stays real: clutch and stator covers, headers, tube frame, hoses, silencer on the right with two outlets.
| Part | Object | Triangles |
|---|---|---|
| Fairing, tank, seat, tail, screen, wings | `Fairing_and_frame` | 5,400 |
| Engine, frame tubes, exhaust, foot pegs, swingarm, chain and sprocket | in `Fairing_and_frame` too | 6,200 |
| Fork, bars, levers, mirrors, front mudguard, front calipers | `Fork_and_bars`, origin on the steering axis | 2,300 |
| Front wheel with both discs | `Wheel_front`, origin on the axle, child of `Fork_and_bars` | 2,000 |
| Rear wheel | `Wheel_rear`, origin on the axle | 1,900 |
Close: at most 17,900 for everything together. Medium: at most 7,100. Far: at most 2,100, where the engine may be one simple block with a picture. All three have the same objects, ending in `_LOD0`, `_LOD1`, `_LOD2`. Tyres round enough that no corners show: 32 sides close up.

**Surface.** One texture set, 2048: basecolor, normal, orm. Bake normals and shadows from the 226,754 triangle version, so bolts, fins, chain links, tread, hoses and seams are in the pictures and not in the mesh. Two materials: `Bike_super` and `Bike_super_glass` for the screen. UVs by Docs/uv-guide.md, 1024-safe padding, `Tools/check_uv.py ... --machine` passes. Different metals must look different: polished headers with blue and gold heat colours, satin covers, rough cast engine, matt rubber, deep lacquer. Colours: black pearl lacquer with a gold tube frame, gold wheel rims and thin cream lines, so it belongs to Sheru and does not look like the real brand.

**For Sheru's pose** write `bike_super.json`. The game reads it, so use exactly these names, each with three numbers in metres from the middle of the bike on the ground: x to the right, y up, z forward (Blender: x right is -X, z forward is -Y).
`{"seat": [0, ..], "grip": [..], "peg": [..], "steer_low": [..], "steer_high": [..], "axle_front": [..], "axle_rear": [..], "radius_front": 0, "radius_rear": 0}`
seat is where his hip joints go, about 10 cm over the seat. grip is the middle of the right rubber, peg the outer middle of the right foot peg, steer_low and steer_high two points of the steering axis.
**Animations for it** are G51b.

**Rights.** The file says CC-BY-4.0 by djgaming4885 on Sketchfab. Copy `license.txt` beside the result. The parts inside are named `.rip`, which is what tools that copy models out of other games write. So this bike is for test versions only until the owner has cleared it up, and nothing of it goes into the public repository: save everything in `Art/Private/bike_super/`, which git ignores: `bike_super.blend`, `bike_super_lod0.glb`, `bike_super_lod1.glb`, `bike_super_lod2.glb`, `bike_super_basecolor.png`, `bike_super_normal.png`, `bike_super_orm.png`, `bike_super.json`, `license.txt` and `preview.png` (the bike from the front side on a dark ground, for the phone). The game is ready for these names and takes the bike by itself.
Done when: the counts above are met with no holes, no flipped faces (look with back-face culling on), and renders from the four sides next to the original look the same at 3 m. Save them as `Art/Private/bike_super/compare.jpg`. Then add a checking task for Claude, who checks it on the PC, fits Sheru and puts it into the game. Go straight on with G51b, his animations for it.

### G51b | Riding the super bike: Sheru's animations | from the owner | CLAUDE
**Claude made the ten clips itself (the owner, 2026-12-25) with Tools/superbike_clips.py. ChatGPT: skip it.**
The owner, 2026-12-24: animations for this bike, made by you. Do it straight after G51, and push the clips as soon as they are good. The bike stays private, but the clips have no bike in them, so they go into the public repository as always.

**How the game uses them.** Today the riding pose is only a formula in RiderFit.cs. For this bike that is changed since 2026-12-24 (RiderFit.cs, written and compiled, not yet run in Unity): your clips give his back, shoulders, head, elbows, knees and mane, and the game mixes them all the time by speed, corner, brake and wheelie. It only pulls hands and feet onto the exact places, also when the bars turn. The seat comes from your clips, so his hips must sit exactly on the saddle. So make real, clear poses with life in them. Stiff poses would show.

**Fixed for every clip**
- Animate on your finished `bike_super` in the scene, with the places from `bike_super.json`. The clip's origin is the middle of the bike on the ground, and the bike looks to -Y. Export the rig alone.
- The bike stands upright and still in the clip. The game leans it and lifts it, and he goes with it. So a lean clip shows only what he does on the bike. Only in get_on and get_off the bike leans on its stand first, 9 degrees to his left.
- 30 fps, names exactly as below. All loops except `idle` begin in the same moment of breathing and have the same length, 60 frames, so they can be mixed.
- Hands on the grips, two fingers over the levers, except where the table says something else. Balls of the feet on the pegs. The jacket does not go through the tank or the seat.

| Clip | Length | Loop | What he does |
|---|---|---|---|
| `sheru_superbike_get_on` | 1.8 s | no | He stands left of the bike, left hand to the left grip, right hand to the tank. Weight on the left foot, the right leg swings over the tail, he sits down and lifts the bike off its stand. Ends in frame 0 of idle. Events: `hands N seat N up N`. |
| `sheru_superbike_get_off` | 1.6 s | no | Stand down with the left heel, the bike leans, the right leg swings back over the tail, he stands beside it and lets go. Events: `stand N free N`. |
| `sheru_superbike_idle` | 4 s | yes | The bike stands. Left foot flat on the ground, right foot on the rear brake, back upright, left hand on his thigh, right hand on the grip. One small twist of the gas with the wrist, a look to the side. |
| `sheru_superbike_start` | 0.9 s | no | Left hand takes the clutch, chest comes forward, the left foot pushes off and goes up to its peg. Ends in frame 0 of ride. Event: `go N`, where the bike begins to roll. |
| `sheru_superbike_ride` | 2 s | yes | Sports pose at town speed: back about 40 degrees forward, elbows soft and a little out, knees at the tank, chin up. |
| `sheru_superbike_tuck` | 2 s | yes | Full speed: chest on the tank, chin just above it, eyes through the screen, elbows and knees tucked in, the mane pulled straight back by the wind. |
| `sheru_superbike_lean_left`, `_right` | 2 s | yes | Hard corner like a racer: hips 10 cm off the seat to the inside, inner knee out and down, chest and head to the inside, outer arm across the tank, eyes level and into the corner. |
| `sheru_superbike_brake` | 2 s | yes | Hard braking: arms push against the bars, chest up, hips back, knees squeeze the tank, head stays level. |
| `sheru_superbike_wheelie` | 2 s | yes | Arms long, chest near the tank, weight back, he looks past the side of the screen, a proud grin in the shoulders. |

**So that nothing jumps in the game**
- Frame 0 of get_on is frame 0 of `sheru_idle`, standing 0.60 m left of the middle of the bike and 0.05 m behind it (Blender x +0.60, y +0.05), looking the way the bike looks. The game walks him to that place first. get_off ends in the same pose at the same place.
- `up N` in get_on: from that frame the bike comes up from 9 degrees to 0 in 10 frames, slow at both ends. `stand N` in get_off: from that frame it goes from 0 to 9 degrees in the same way. Animate the bike like that in your scene, so his hands and seat stay on it.
- Write events with a space and the frame, all in the one events cell, without commas: `hands 12 seat 34 up 38`.
- In the lean clips keep the head in line with the body. The game levels it (by 60 percent of the lean).
- In idle and start the game leaves his left hand and both feet alone, and in get_on and get_off it touches nothing at all. There the clip must fit the bike by itself.

Compare with film of real riders on sports bikes. He is 2 m tall and heavy, so he fills the bike, and the clips must show that. Look at every frame from the game camera (behind, a little above) and from both sides.
Done when: the first and last frames match as the table says, loops close to 0 mm, `python Tools/check_overlap.py` was run on every clip, clips.csv has the events, there is a review video with the bike in it in `Art/Private/bike_super/`, and a checking task for Claude is in CLAUDE_TASKS.md. Push `get_on`, `ride`, `lean_left` and `lean_right` first. If something is missing, the game uses the old riding pose.

### G56 | Try the super bike's riding in Unity and finish it | from the owner | CLAUDE
**Claude does this itself (the owner, 2026-12-25). ChatGPT: skip it.**
Needs: G51b. The model (G51) is ready. The owner wants all work done by you, so testing and tuning is yours too. Claude only checks the result.
The code is written and compiles, but has never run in Unity and never seen a real clip. Without the clips or the bike, everything stays as before. You may change RiderFit.cs, Bike.cs, the bike parts of Player.cs (StartClimbing, WalkToBike, SitDown, GetOn, GetOff, StepOut), `ClipPlayer.Blend`, and `Seating` and `BikePrefab` in SceneBuilder.cs. Branch `chatgpt/superbike`.

**How it works**
- `Bike.riding = "superbike"` (set in SceneBuilder.BikePrefab) is the first word of the clip names. With `superbike_ride` in the list, RiderFit goes into its own mode with three phases: GetOn, Ride, GetOff.
- E near the bike: Player.WalkToBike takes him around the front or tail to `Bike.Step` on the left. After 4.5 s without getting there he hops on as on the other bike. Moving or E stops it.
- GetOn and GetOff: `Bike.parked` is on, so the bike ignores gas, brake and bars, and `Bike.stand` (0 to 1) leans it. The moments come from clips.csv. Holding the gas makes him get on 1.5 times as fast.
- GetOff first waits until the bike rolls slower than 0.5 m/s. If something stands on the left, he gets off in the old way.
- Ride: idle below 0.5 m/s, then start, then ClipPlayer.Blend mixes the six loops. Order of importance: wheelie, brake, lean, tuck, ride.

**Look at, with pictures or a video from the chase camera**
1. Getting on from all four sides of the bike, and with a wall on its left. No jump between walking, get_on, idle, get_off and idle on foot.
2. Hands on the grips at full lock, feet on the pegs, seat on the saddle. If wrists or ankles are off, correct the steps from grip to wrist and from peg to ankle in SceneBuilder.Seating: they are estimates.
3. Fast left and right corners, brake in a corner, wheelie, tuck at top speed: no shaking, no elbow or knee that flips over, head level.
4. Stop and go again and again within a second: start must not play twice in a row without reason.
5. The normal sports bike, cars, falling off, getting off on a slope, the phone and a fight near the bike work as before.
Done when: all five are good, with the video in Art/Private/bike_super (the bike never goes into the public repository). Then set C51 to CHECK.

### G55 | Chhota Sheru on the skeleton | from the owner | NEW
This was Claude's task C48. The owner wants all work done by you. Sherini went the same way and works, so copy her.

**Steps** (`pip install bpy numpy scipy`, in Blender's Python or plain Python)
1. Joints: copy `Tools/sherini/joints.py` to `Tools/chhota/joints.py`. It finds sleeve, leg, shoe, palm and fingers as separate shells by their height. All heights in it are for a woman of 1.89 m, so measure his: hips, knees, elbows, neck. Name in the file: `chhota_sheru`. Compare the result with `Art/Rig/sherini_joints.json`. Metres, Y up, facing +Z, his left is +X.
2. In the joints file: `extra_bones` Tail1 to Tail4 as Sherini has them, plus `Pendant` as in `sheru_joints.json`. In `attach`, chain to UpperChest, pendant to Pendant. `skirt` only if his jacket hangs over the thighs. Then `floor` must lie below the hem and above the trouser ends.
3. Medium and far versions: `node Tools/lods.mjs IN.glb OUT_DIR 6000 2100`. Do not use Blender's Decimate: it tears the UVs.
4. `python Tools/rig_biped.py Art/Rig/chhota_sheru_joints.json Art/Rig LOD0.glb LOD1.glb LOD2.glb` writes `chhota_sheru_rigged.blend`, `.fbx` and `.glb`.
5. Put his hip height into the `chhota` part of `Tools/check_walk.py`, a "Chhota Sheru" part into `Art/Rig/README.md`, and a picture `Art/Rig/chhota_sheru_pose_test.png`.

**Traps**
- Elbows and knees need a small natural bend in the rest pose, elbows back and knees forward. A straight limb bends the wrong way.
- The fingers must be separate shells rooted in the palm. If two are swapped, a fist looks broken: look at the order thumb to little finger on both hands.
- Without `floor`, the skirt rule caught Sherini's trousers and pulled them off her shoes.
- `rig_biped.py` writes files without a face. The face comes afterwards from `Tools/face/face.py`, and must be run again after every new rigging. That is C36b and not part of this task.
- Blender's `mesh.validate()` can silently drop faces. Count triangles before and after.
- An FBX clip opened in Blender takes its frame 0 as rest pose. Compare with the rest pose of the rigged .blend.
- Never rename a bone: Unity finds them by the Humanoid names. Only the four tail bones and Pendant are extra.

**Test and look at every picture:** four poses of Sheru's walk and four of his run, a fist, an arm straight up, a bent elbow, a crouch, one thigh lifted 85 degrees, the head turned 30 degrees, the tail in an S. Front, side and back. No sleeve, hem or trouser end comes loose, cheeks and neck stay whole, chain and pendant do not sink into the chest. Export one test clip with `Tools/export_clip.py`: bake error under 0.1 mm.
Done when: all that is good and the counts are at most 18,000 / 7,200 / 2,160. Set C48 to CHECK and go on with G49.

### G60 to G63 | Garage, café and neighbour's house: really, really good | from the owner | NEW
The owner, 2026-12-24, about these three buildings: "make it good, like really really good", and "some part looks plain". Then: give it to ChatGPT. So you do the upgrade now, and Claude checks it, bakes the light and puts it in the game.

Look first at preview.jpg and README.md in Art/Kits/garage, cafe and house. Shapes, sizes, rooms, names and colours are good and stay. What is missing is finish: large walls of one colour, bare floors, empty ground around the buildings, and nothing that shows people use the place.

**How you work on them**
- The three buildings are Python scripts for Blender: `Tools/build_garage.py`, `Tools/build_cafe.py`, `Tools/build_house.py`. For these tasks you may change those three files and `Tools/look_town.py`, and add one new file, `Tools/town_finish.py`, for your own shared parts. Claude leaves these files alone until you set the task to CHECK. Do not change `town_kit.py`, `mansion_room.py` or `building.py`, because the villa and other buildings use them. Read `town_kit.py` first: it has box, turned, bar, flat, words, strip, bush, planter, creeper, lights_on_wire, carton and more.
- Build and look (`pip install bpy numpy`, or your Blender's Python). DIR is a folder outside the repository:
```
python Tools/build_garage.py DIR
python Tools/check_inside_walk.py --town DIR/garage.json
python Tools/look_town.py DIR garage OUT_DIR front dusk corner side workshop
```
  All views are listed in look_town.py. Add views for what you add.
- Push the scripts, your pictures in `Art/Textures`, and before and after pictures in `Docs/Art/town/<building>/`. Do not touch Art/Kits or Game. The room light only fits the exact model it was made from, so Claude builds, bakes and exports after your CHECK.
- Metres, front to -Y. Building a room: `r.side(i)[0]` gives a wall, u goes along it, d is minus into the room, z is the height. Keep all meshes called room_*, *_LOD*, shutter_*, door_* and shade_windows, and everything in rooms, doorways, places and ramps.
- Everything Sheru can bump into needs a `block(...)`. Small things on walls and tables do not. Keep 1.2 m free on the way to every door, stair, seat and counter, the way of the cars into both garage bays, and the space under the shutters.
- Sheru will sit on chairs and sleep in beds (G95 to G99), so he needs room. `spot(...)` marks a seat: the point on top of it, and yaw as the way he looks. Keep every one, and add one for each new seat.
  - Chairs with arms (`r.chair`) at a desk or table: 0.80 m free in front of the seat point, as if somebody just got up. They may be turned up to 40 degrees. The boss chair in the garage lounge has only 0.42 m today.
  - Chairs without arms, stools, benches and café booths may stay at their tables, but one side of each needs a free place 0.6 m wide beside the seat. The open end of a booth is fine. Where chairs stand in a row, the outer ones are enough.
- Stay on the flat land, in the script's own metres (x, y). Garage: x -13 to 13, y -6.8 to 15.5. Café: x -21 to 21, y -6.8 to 19. House: inside its garden wall. The pavement of the road begins at y -6.8.
- Two faces never lie in the same plane: put a flat thing at least 4 mm in front of the wall. No glass in front of glass.
- Signs and prices in English, no real brands, no real people. No weapons, alcohol or cigarettes: the bar in the garage has soft drinks and juice, so make its bottles look like that.
- Every lamp you can see also needs `lamp(...)`, or the room light does not know it. At most 6 new lamps in a room.

**Most triangles, everything included**

The owner's counter read 563,797 triangles at most in one frame in front of the garage, and the limit is 600,000. So the garage and the house may get richer, but not heavier than this:

| Part | Now | At most |
|---|---|---|
| Garage outside, close / medium / far | 14,700 / 6,200 / 2,400 | 24,000 / 8,000 / 2,500 |
| Garage: workshop, reception, store, lounge | 36,500, 14,000, 30,000, 18,900 | 36,000, 14,000, 16,000, 20,000 |
| Café | | see G62 |
| House outside, close / medium / far | 20,000 / 6,400 / 1,400 | 30,000 / 10,000 / 2,500 |
| House: hall, living, kitchen, bedroom, children | 16,200, 19,000, 15,800, 10,900, 8,200 | 80,000 together, none over 20,000 |

In the store, 45 tyres and many boxes use the triangles: give tyres in the rack 12 sides and no inside. Spend them on what is seen from eye height. Make a small thing once and use it often. The finished script prints the counts.

**What "really good" means, in every room and on every side of a building**
1. No plain wall wider than 2 m from floor to ceiling. Break it with trim, a niche, a shelf, a sign, a lamp, a pipe or pictures. But leave some calm places, so the eye finds the important thing in the room.
2. Three sizes everywhere: the big shape, middle parts (frames, ledges, cupboards), small things (switches, sockets, handles, cables, cups).
3. Edges that catch light: skirting, corner guards, window sills, a rounded edge on table tops.
4. Signs of life: a half open drawer, a jacket on a hook, a cup on the bench, shoes at the door. Never the same object twice in the same position next to each other.
5. Wear where hands, feet and wheels go. Little of it: these are proud owners, not ruins.
6. The ground belongs to the building: a border, beds, drains, kerbs, lamps, and an edge to the grass that is not a straight cut.

### G60 | Pictures and surfaces for the three buildings | from the owner | WORKING
Coast Cafe interior sheet | CHECK. Reused the unoccupied lower half for brackets of waves, printed labels, tickets, clock and radio without moving existing UVs.
Cafe walls and garden | CHECK. Added a 2048 decal sheet with ten isolated marks, a fishing boat mural and a tiled border. Remaining town artwork stays in G60.
Cafe art | CHECK. town_pictures now holds 18 cafe graphics including the three complete menus, ten sweet labels, cane weave, fish tiles, two posters and Fresh Today. Space stays open for the other buildings. G60 is still in progress.
G62 surface tex_cloth | CHECK. Woven upholstery and cushion fabric, 0.5 m repeat, roughness 0.60 to 0.84. check_surface.py PASS. Reviewed at grazing light.
G62 surface tex_paint | CHECK. Brush-painted walls and tiles, 1 m repeat, roughness 0.42 to 0.68. check_surface.py PASS. Reviewed at grazing light.
G62 surface tex_plaster | CHECK. Hand-smoothed plaster with trowel edges and pores, 2 m repeat, roughness 0.54 to 0.78. check_surface.py PASS. Reviewed at grazing light.
Do this first, because most of the plain look is walls without a surface.
1. `tex_plaster` (G40), `tex_paint`, `tex_steel`, `tex_rubber` (G50 part B) and `tex_cloth` (G40), as described there. If they are done, go on.
2. `Art/Textures/town/town_pictures_basecolor.png`, 2048, opaque, with `town_pictures.json` giving each picture's name, left, top, width and height in pixels. At least 16: three garage posters (tyre care, oil service, "Bay rules"), a tool chart, a map of the coast, a race photo of Tiger Bhai's team without faces, two café posters (chai, sweets), a "Fresh today" card, four postcards of the beach, a calendar page, and for the house four photos from the neighbours' own life without showing who they are (their boat at sunset, the house on a feast day, the garden, a beach picnic), a child's drawing, a school chart with animals.
3. `Art/Textures/town/town_decals_basecolor.png`, 2048, with transparent background, and `town_decals.json` in the same way: tyre tracks, oil spots, a drip under a tap, rain streaks under a window sill, dirt along a wall foot (one that repeats sideways), scuffs, a worn floor path, peeling paint edge, fallen leaves, petals. Soft edges, medium contrast.
In the scripts use the materials `town_pictures` and `town_decals` for them. Register both in town_finish.py with `materials(...)`, the way town_kit.py does it, and give the faces their UVs with `flat(..., uv=...)`. Teach look_town.py to load them. Decals are flat pieces 5 mm in front of the surface, at most 25 in a room and 40 outside. Claude adds both materials to the game.
Done when: both sheets and both json files are pushed, and one test picture shows them on a wall and a floor.

### G61 | Tiger Bhai's garage | from the owner | NEW
Needs: G60. What looks plain today, in the order it matters:
1. Forecourt: one grey sheet with white lines. Make concrete fields with joints, a drain in front of the shutters, tyre tracks into the bays, kerb with a painted edge, two parking places with wheel stops, an air and water stand, bollards beside the shutters, low planted beds at both sides, two light poles.
2. Wall over the shutters and the reception: dark and empty between the letters and the roof. Add a lit edge under the roof, panel joints, three lamps that shine down on the name, a small security camera, a flag or banner at the corner.
3. Left, right and back walls: long blank fields. Add panel joints, rain pipes, vents, a gas and electricity box, a back door with a lamp (closed, not a new way in), a stack of old tyres and pallets, a waste container, a tap with a hose reel. Keep the big claw marks.
4. Roof: pipes, a cable tray, a ladder, a low rail, a satellite dish. It is seen from the villa and from the hills.
5. Workshop: the upper half of the west and east walls and the wall under the lounge window are white and empty. Add cable trays and conduit down to sockets, a ledge with parts, posters and the tool chart, a clock, hanging belts, a pin board with job cards, a wheel balancer or tyre machine at the west wall, a parts washer, a second tool trolley, an air line with hooks along the wall. Bench: a half open drawer, rags, bolts in trays, a mug, a desk lamp. Floor: worn coating in the bays, oil spots under the lift, scuffs at the bench.
6. Reception: the south and west walls are empty between windows and wheels. Add a price board, a key cabinet with numbered hooks, a coffee machine on a small counter, a water dispenser, a magazine rack, a ceiling lamp over the coffee table, a door mat with the claw mark, a framed certificate.
7. Store: everything stands on the wall and the ceiling is empty. Add a rolling ladder, labels on the shelves, hanging bumpers and bonnets, bins with small parts in different colours, windscreen rack, a hand truck, a packing table with tape and a scale, ceiling pipes.
8. Lounge: a very large bare floor behind the sofa, and the desk stands alone. Add a second rug and a pool table or table football between bar and sofa (a `block`, 1.2 m free around it), a helmet and race suit in a glass case, wood panels behind the desk, a book shelf, curtains or blinds at the front window, wall lamps, a ceiling with panels or beams between the light frames. The bar needs sink, tap, glasses, a menu board and fruit.
Mood: a rich, clean, proud race workshop. Black, orange, brass, warm wood.

### G62 | Coast Cafe: 100 times better, chairs first | from the owner | DONE
Checked by Claude, 2026-12-24: merged, counts kept, walking PASS, light baked, in the game. Very good work, above all the chairs and the garden. Claude moved a few things so Sheru can sit down everywhere: smaller low table at the reading sofa, veranda chairs turned to the road, bar stools closer together, one round table 0.2 m aside. This also settles "Make room first" in G98. Do the garage (G61) and the house (G63) with the same care.
Step 5 | CHECK. a6816eb on chatgpt/coast-cafe. See Docs/Art/town/cafe/inside for 10 matched pairs. Based on cafe banquettes, kitchen pass rails and bentwood tea furniture. Round 1 replaced the loud tile field and bare upper walls with a woven carpet, wave frieze, wall lamps, coastal artwork and timber boards. Round 2 moved the planter off the stage, gave the booth wall its own prints, padded the rear bench and rounded the display. Added the service kitchen and chai station. Round 3 lifted the counter lighting, attached the hanging rails, trimmed the rug and added sill herbs and kitchen cloths. Tea room 48,797 and kitchen 14,804. Walking PASS. Lamps in the rooms 29 and 8, up 6 and 0.
Steps 3 and 4 | CHECK. chatgpt/coast-cafe f4b7964. Docs/Art/town/cafe/garden has 13 pairs and 4 medium views. Round 1 filled the bare stair flank and courtyard edges with a mural, raised planting and a deck. Round 2 cut 47,072 triangles to fit by removing hidden faces and simplifying hardware, then added a cart, cycle and draped canvas. Round 3 curved the palms, broke up the straight boundary with plants, cobbles and flowers, and lit the dim veranda. Outside 43,198 / 10,910 / 2,032 plus doors and shade. Walk PASS. 57 spots, all original locations retained.
Step 1 | CHECK. Five paintovers are in Docs/Art/town/cafe/goal. Use the rendered camera and the measured stair and door locations for the build. Keep the 0.9 m parapet even where the concept leaves the stair edge exposed. Step 2 | CHECK on chatgpt/coast-cafe at f0b0689.
Used real No. 14 bentwood joints, café terrace groupings, stool foot rings and folding deckchair pivots. Round 1 improved the cane, button depth and lounger rails. Round 2 corrected chair direction, floor contrast and expensive menu type. Round 3 fixed the shutter covering the fish tile, pointed sweets and dark veranda tables. See Docs/Art/town/cafe/furniture/README.md and 12 matched views. Town walk PASS, 42 existing spots plus three reading seats. No shared hooks changed.
The owner, 2026-12-24, after seeing it in the real game: "make the coffee place very good ... they're bad, the chairs are bad, all of that stuff ... make it 100 times better". This is your first job. You need only the parts of G60 that the café uses: tex_plaster, tex_paint, and the pictures and decals for it. Read the rules above G60 first ("How you work on them" and "What really good means").

**What the player sees today.** Look at `Docs/reference/cafe_in_game_2026-12-24.jpg`, the owner's own picture, and at the nine pictures in `Docs/Art/town/cafe/before/`:
- From the side: one flat cream wall, three flat green shapes that should be windows, a stair as thin as paper with a wire for a rail, one lonely post, and the house stands on bare lawn like a box somebody put down.
- The chairs: a slab, a slab and four sticks. The indoor chairs are bent wire. The tables are discs on a pole.
- The back is worse than the side. The roof is a large empty floor.
- Inside it is the best part, but the tables stand far apart on a very loud floor, and the walls above the wood are empty.

**Step 1. Paint the goal.** With your image tool, paint over game_side, game_right, game_door, game_chairs and game_in: the same camera and the same building, as a beach café people drive an hour for. Save them in `Docs/Art/town/cafe/goal/`. Build what you painted. No people in them.

**Step 2. Furniture, one piece at a time.** Make each piece alone, look at it from 1.5 m, from all sides and from a sitting height, compare it with photos of real café furniture, and only then put it in the café. Real furniture has thickness that changes, curves that flow, joints, soft cushions with a seam and a dent, and feet that touch the floor.

| Piece | How it looks | Most triangles |
|---|---|---|
| Indoor chair | Steam-bent dark wood, one flowing hoop for back and back legs, a smaller hoop inside it, round seat with woven cane, ring between the legs. Seat 0.46 high, back 0.88. Round bars with 8 sides, curves with at least 12 steps, no corners you can count | 1,100 |
| Veranda chair | Rattan armchair, round back, woven sides, thick cushion with piping in teal or coral, wooden feet with brass tips | 1,300 |
| Terrace chair | Folding wooden slats, painted, slightly worn at the edges, thin cushion with ties | 700 |
| Bar stool | Turned legs, foot ring in brass, round padded seat with buttons | 600 |
| Round table | Marble or patterned tile top with a rounded brass edge, cast iron foot with three curved legs and a turned column | 700 |
| Booth sofa | Deep buttoned back, rolled top, piping, plinth, small brass nails. It looks soft | 1,500 a side |
| Sofa corner, new | Two-seat sofa and an armchair with a low table and a lamp, in the corner by the window | 2,500 together |
| Lounger | Curved wooden frame, thick mattress with folds, head roll, small side table | 900 |
| Umbrella | Eight curved cloth fields, ribs and struts under it, a scalloped edge, a heavy foot | 700 |

Chairs do not stand like soldiers: turn each one a little, pull one out, put a cushion askew. Every table has something different on it. Keep the free places for sitting down from the rules above.

**Step 3. The outside, all four sides.** Every side must look like somebody designed it, because the road, the beach and the lawn show all of them.
1. Walls: thick, soft-cornered, hand-smoothed plaster (tex_plaster) with a stone foot, corner stones, a moulding at the roof, and a warm colour below with a painted border. Rain streaks and salt marks, very light.
2. The green shapes become real windows or real art. Left: two windows 25 cm deep with shutters, sill, flower box and dark glass (material `shade`, no new way in), and one large tile picture of waves and a fishing boat. Right: the same, fitted around the stair. Back: closed delivery door with a lamp, one tile picture, extractor pipe, gas cage, crates, a wooden screen with bins behind it.
3. The stair on the right becomes a proper one: solid wall under it with an arch and a bench or plants inside, patterned tiles on the risers, a plastered side wall 0.9 m high with a rounded top instead of the wire, lanterns, pots on every third step at the wall side. Keep the steps, the width of 1.25 m and the ramp where they are. The lonely post becomes an arch.
4. Front: tile foot, deep mouldings over the arches, a hanging cup sign on an iron arm, a lit menu box, a chalk board by the steps, bulbs under the awnings, cloth that sags a little. Bigger, better plants. The awning gets a frame you can see from below.
5. Roof line: it is a straight box today. Add a curved gable behind the name board, small tiled roofs over the windows, a tall pergola with bougainvillea that hangs over the edge, and a chimney.
6. Roof terrace: wooden deck under the pergola, tea counter with a small tiled roof, planters along the wall, lanterns, floor cushions round a low table, telescope towards the sea, strings of lights. The back of the name board gets a frame and struts.

**Step 4. A garden, so it no longer stands on bare lawn.** Your ground is x -21 to 21 and y -6.8 to 19 in the script's metres. The pavement of the road begins at y -6.8. Claude keeps this land flat and free of palms. Make it part of the outside model:
- Paved court in front, with an edge of stones and sand between them, a low white wall with a wavy top and two gate posts with lamps at the road. The way to the steps stays 3 m wide.
- Left garden: umbrella tables, a swing seat, a round fountain with tiles, beds.
- Right garden, in front of the stair, which is what the owner saw: an outdoor sitting place under a cloth sail with sofas and a low table, a surfboard rack, a bicycle, a small food cart.
- Back: yard with paving, herb bed, washing line with tea towels, delivery bay.
- Three to five trees and tall plants of your own at the corners (at most 900 triangles each), hedges, big pots in groups of three, path lamps, stepping stones. The outer edge fades into the lawn: grass tufts, sand and stones, never a straight cut.
- Flat ground costs almost nothing in triangles, so spend the shapes on edges and plants. All ground lies between 0 and 0.12 m above the lawn. Everything Sheru can bump into gets a `block(...)`.

**Step 5. Inside, the same care.** Calm the floor: the star pattern becomes a border and a carpet in the middle, with plain warm tiles around it. Painted band with waves and boards between the beams, wall lamps, one large mural behind the booths, curtains halfway up the windows, shelves with old radios, shells and books, a small stage corner with a guitar, coat stand, things on every table. The counter gets a rounded front, a cake stand, a tip jar, a tea machine with steam pipes. Kitchen: order slips on a rail over the hatch, hanging pots, a clock, a wall fan, an apron on a hook, crates with vegetables, a floor mat, labelled jars.

**Most triangles.** The game already draws up to 564,000 in one frame at the garage, and the limit is 600,000. So everything together stays as follows:

| Part | Now | At most |
|---|---|---|
| Outside with garden, close / medium / far | 17,500 / 7,500 / 1,500 | 45,000 / 14,000 / 3,500 |
| Tea room | 64,700 | 50,000 |
| Kitchen | 14,600 | 15,000 |

The tea room must become lighter while it looks better: the 700 sweets in the counter use more than all the furniture. Make each with 5 to 8 sides, no faces at the bottom, and hide nothing under them. The medium version is what the owner sees from about 35 m, so it needs the real outline: windows with depth, stair wall, gable, pergola, umbrellas, garden wall, trees. Check it with `VERSION=1`.

**How you judge it.** These views have the camera height and angle of the game (60 degrees):
```
python Tools/look_town.py DIR cafe OUT_DIR game_side game_left game_right game_back game_door game_chairs game_terrace game_in game_table
VERSION=1 python Tools/look_town.py DIR cafe OUT_DIR_MEDIUM game_side game_left game_right game_back
```
Put each picture next to the one in before/ and the one in goal/ and ask:
1. Would somebody who does not know the game stop and look at it?
2. Is there any wall, floor or lawn larger than 2 x 2 m in the front half of the picture with nothing on it?
3. Can you see a box, a stick or a disc where there should be furniture?
4. Does it look built into its place, or put down on the grass?
5. Does it still read as the same café: teal, coral, cream, brass, big name, cup?
If one answer is wrong, it is not finished. Do at least three rounds, and write in the task what you changed in each.

Done when: all nine views pass these questions, the counts are kept, check_inside_walk.py prints PASS, and the points under "Done when, for each of G61, G62 and G63" are true. Push after step 2, after steps 3 and 4 together, and after step 5, each time with pictures in `Docs/Art/town/cafe/`. Set it to CHECK after each push and go on without waiting.

### G63 | The neighbour's house | from the owner | NEW
Needs: G60. What looks plain today:
1. Outside walls: yellow and flat. Add corner stones, a carved or painted band between the floors, painted borders around the windows, a wooden balcony or window boxes upstairs, carved brackets under the eaves, a rain pipe, a wall lamp at each corner, a brass house name.
2. Garden: green and empty inside the wall. Add a real gate (open, standing inside), a path with stone edges, lawn with beds along all walls, a mango tree with a swing or a string bed under it, coconut or banana plants, a hand pump or well, a vegetable bed, clay pots in groups, a scooter or bicycle under a small roof, a bird house. Garden wall: a cap with a rounded edge, stones at the foot, creepers in two places, not the same diamonds everywhere.
3. Back and sides: a back door (closed) with a step and lamp, water tank on a stand, pipes, firewood, wash stone and tap, a broom.
4. Hall: tall white walls. Add a carved wooden panel or a long hanging cloth on the high wall, a wall border along the stairs, a mirror with hooks, an umbrella stand, a runner on the floor, a niche with a lamp, a wooden frame around the ceiling.
5. Living room: the wall around the television and the wall over the sofa are bare. Add a carved wall shelf around the television, a wall hanging or masks over the sofa, wall lamps, plates, a corner cupboard, floor cushions, a radio, knitting, newspapers and glasses on the table.
6. Kitchen: the dining side. At least the outer dining chairs need 0.6 m free beside them. Add a plate rail, shelves with spice tins, a clock, hanging onions and pans, a fruit basket, a grinder on the floor, a calendar, towels on the oven, magnets and a child's drawing on the fridge.
7. Bedroom: a big empty floor and white walls. Sheru is 2.0 m tall and will sleep here: leave a flat place 2.05 m long and 0.9 m wide on the side of the bed towards the room, with one flat pillow 0.12 m high at its head end. Change the place `house_bed` to kind "sleep": a point on top of the mattress in the middle of that flat place, yaw from the head to the feet. Add a bench or a trunk at the foot of the bed, a canopy or a cloth behind the head board, a hanging lamp, a desk with a sewing machine, a second small rug, folded blankets, a clothes stand, pictures in a group.
8. Children's room: walls and the back half. Add a mural (hills, sun, a kite), a low table with crayons, a tent or reading corner, glowing stars on the ceiling, a school bag, a height chart, toy train on the floor (block), books lying about.
9. The pictures in this house show Sheru's family. Replace them with the neighbours' own photos from G60, except one signed poster of Sheru in the children's room.
Mood: warm, bright, loved for years. Yellow, blue, red oxide, brass, teak.

**Done when, for each of G61, G62 and G63**
- The script runs without an error and the counts are within the table.
- check_inside_walk.py prints PASS.
- You looked at every view, 4 more from eye height, and one at dusk, next to the old picture, and nothing floats, cuts through or flickers.
- Before and after pictures are in Docs/Art/town/<building>/ at the same camera.
- The task is on CHECK and there is a checking task for Claude (build, bake, export, light, Unity). Push each building separately, so it reaches the game sooner.

### G34c | Walk, run and sprint: a heavy male lion, not a catwalk | from Claude | DONE
The owner watched your first new set (G34) in the game: "looks like ladies moon walk". Claude then looked at every frame of your newest set (G34b). The knees are clean now and planted feet slide less than 1 cm, so keep the legs, the knee curves, the timing and the speeds 1.5, 4.9 and 7.5 m/s. What makes it look like a lady on a catwalk is Claude's fault: G34 asked for too much hip movement and for feet too close together. These numbers replace the old ones:
| | now (walk / run / sprint) | make |
|---|---|---|
| hips twist | 13 / 18 / 21 degrees | 5 / 6 / 7 |
| hips drop to the side | 7 / 7 / 7 degrees | 2.5 to 3 |
| hips travel side to side | 8 / 5 / 5 cm | 4 / 2 / 2 |
| feet from the middle line | 8 / 5 / 5 cm | 11 / 7 / 7 |
| toes turned out | left 5, right 8 | 9 / 6 / 5, the same on both sides |
| hands from the middle line, when in front | 17 / 13 / 14 cm | 28 / 22 / 21 |
| chest turns against the hips | 35 / 48 / 60 degrees | 14 / 24 / 28 |
1. He is wide and heavy. The elbows stay away from the ribs, as if thick back muscles push them out. The hands swing forward past the thighs and never across his body. In the walk the backs of the hands face forward a little.
2. The weight comes from the shoulders and chest, not from the hips. The chest leads and rolls 2 to 3 degrees towards the foot he stands on. The shoulders swing slowly.
3. Each walking step lands with weight: the body sinks for 3 to 4 frames after the heel lands, and then rises slowly. Head high, chin level.
4. In the run his fists pump forward and back beside the ribs. Lean from the ankles, 8 to 10 degrees, and do not bend at the waist.
5. Both sides must match. The right hand and foot are now 1 to 3 cm and degrees different from the left.
Then make walk_start, walk_stop, run_start, run_stop, walk_to_run and run_to_walk again from the new clips.
Done when: walk, run and sprint print PASS in Tools/check_walk.py (it has the new numbers, so pull first), and you have looked at the front and back views and would say "a big proud man", not "a model". Add a checking task for Claude.

### G34b | Walk, run and sprint: take out the knee snaps | from Claude | DONE
The owner played a build with your OLD clips and still says walking and running look dirty, "watch it frame by frame". Claude looked at every frame of your NEW clips. They are far better: straight knees from the front, real heel strike and push-off, good arms and mane. Keep all of that. Three things still look dirty in motion. Picture, one frame per step, run on top and sprint below: Docs/gait_frames.jpg
1. Run, the standing leg: the left knee goes 67, 51, 10, 49, 31, 53 degrees on frames 3 to 8. The leg snaps straight, bends and snaps again. The right leg does the same ten frames later. This is the leg reaching the end of the IK chain while the heel lifts. Good run, left knee on frames 0 to 19, about: 20, 32, 40, 42, 38, 30, 22, 20, 30, 48, 68, 88, 102, 108, 104, 92, 74, 54, 36, 24.
2. Run and sprint sit too low. The standing knee bends to 69 and 73 degrees, so he looks as if he is running in a squat. 40 to 45 is right. Lift the hips so they never go below 0.90 m, and let him rise clearly in the air. The shoes are now only 2 to 4 cm off the ground in flight. Aim for 6 to 10 cm in the run.
3. Walk, push-off: the knee goes 50, 52, 49, 40, 39, 52, 64 on frames 14 to 20. It must bend in one smooth move from about 10 at mid-step to 65 in the swing, without the dip. Do the same for the other leg. In the sprint the toe also jerks just after it leaves the ground.
How to find such faults: after baking, look at the knee angle curve. In one loop it may go up and down exactly twice. Keep the hip to ankle distance below 98 percent of the leg length, so the IK never locks. Move the hips or roll the foot earlier instead.
Tools/check_walk.py now measures all this, so pull first. Your present clips fail 3, 4 and 4 numbers.
Then make walk_start, walk_stop, run_start, run_stop, walk_to_run and run_to_walk again from the new clips, because they contain the same leg motion.
Done when: walk, run and sprint print PASS, and you have looked at all frames one after another at full size from the side. Add a checking task for Claude.

### G44 | Holding things: phone, keys and a case | from Claude | CHECK
The owner asked for "holding" animations. The game already poses his right arm and fingers around the thing he holds, over any clip: Game/Assets/Scripts/HandHold.cs, picture Art/Rig/hand_hold.png, and Tools/hand_hold.py to see and tune it. So the clips bring the life: body, head, left arm and the moment of taking things out. Do these after G42.
1. phone_take_out (0.8 s): the right hand goes into the jacket, comes out with the phone, and the head follows it down. The last frame matches phone_use.
2. phone_use (loop, 4 s): he looks at the phone in his right hand, shifts his weight once and taps with the left index finger two or three times.
3. phone_call (loop, 4 s): phone at his right ear under the mane, the left hand talks along.
4. phone_put_away (0.7 s): back into the jacket, ending in idle.
5. keys_spin (1.2 s): he takes the keys from his right pocket, spins them once around the index finger and catches them. It ends in idle with the right hand as in the picture.
6. case_pick_up (1.0 s) and case_put_down (1.0 s): he bends his knees, not his back, and the case stands on the ground 0.40 m to his right. The handle is 0.20 m above the middle of the case, and the case is 0.31 m high.
Wrist places in metres, x to his right, y up, z forward: phone 0.15, 1.27, 0.36. Keys 0.30, 1.12, 0.27. Case 0.36, 0.90, 0.03. Clips 1 to 4 are the phone clips from G26, so do not make them twice.
You may also make better models: phone (gold lion on the back), key with lion tag, leather case with gold corners. Each under 600 triangles, in Art/Models/hand_props, with the middle of the grip at the origin.
Done when: each clip starts and ends without a jump from idle, and is listed in clips.csv. Add a checking task for Claude.

### G35 | New interface direction, and polish for it | from Claude | WORKING
The owner said the glass and gold interface looks bad and gave three pictures of simple Indian bike games as the target. Claude already rebuilt the game's screens in that style: Docs/reference/gui_now_play.jpg and gui_now_phone.jpg. Your G3, G6 and G30 screens are no longer the target for looks. Their layout ideas still help.
The style: plain dark see-through circles (#26272C at 60 percent), solid white icons, no borders, no gold frames, no glow. A rectangle map with a thin white edge at the top left. Thin green and yellow lines for health and boost. An open middle. The phone is slim and dark with bright app tiles. All words in English.
Make, in this order. You may design in Figma if that helps you, because the owner connected it. The files in this repository are what counts.
1. Ready for review in C135a. Solid white icons, 256 x 256 PNG with transparent background, in Art/Icons/solid, named hud_<name>.png: punch, jump, run, dance, kick, dodge, throw, wheelie, lean, handbrake, brake, gas, door. Claude drew quick ones in Game/Assets/Resources/Hud. Beat them, above all the people and the bike riders. Same size and weight for all, readable at 40 pixels.
2. A phone wallpaper, 620 x 1010, dark, Sheru's silhouette against the sea at dusk, calm behind white text.
3. Round portraits, 256 x 256, for Messages: Sherini, Chhota Sheru, Tiger Bhai, Kaal Bhai, Bodyguards. Save as Art/Icons/faces/<name>.png.
4. Pictures at 1920 x 1080 of a better start screen, shop, wardrobe and loading screen in this same plain style, in Art/Concepts/ui2.
Done when: all icons are clear on a bright and a dark photo at 640 x 360. Add a checking task for Claude.

### G45 | Doors: opening and closing them by hand | from the owner | NEW
The owner asked for door opening and closing animation. The game already moves the doors and puts his hands on the handles over any clip (HandHold.Reach, DriverFit.HoldDoor), so the clips bring the body: weight, step, shoulders and head. The game uses these exact names and falls back to idle while one is missing. Do them after G42.
1. door_open (0.8 s): at a big double door. Both hands go to handles at 1.02 m height, 0.15 m left and right of the middle, 0.55 m in front of him. He leans in with his weight and pushes, chest first. Ends in idle.
2. door_close (0.8 s): he takes the edge of an open door, pulls it to him with a small step back, and pushes it shut with a flat hand. Ends in idle.
3. car_door_open (0.7 s): he stands beside the right-hand driver's door, turned 45 degrees to it. The right hand takes the handle at 0.75 m and lifts the door up and out, because our cars have doors that swing upwards. The head follows the door. It holds the last frame.
4. car_get_in (0.8 s): from there he turns his back to the seat, bends the knees, puts one hand on the roof edge, slides in and lifts his legs in. Last frame matches frame 0 of car_drive.
5. car_get_out (0.9 s): the way back, ending beside the car in idle.
6. car_door_close (0.5 s): one hand pushes the door down and shut while he already looks away. A confident man.
Feet stay planted unless he steps. Write the frame where each hand touches in the events column of clips.csv as `touch 7`, and where it lets go as `free 20`.
Done when: no jump from or to idle, no hand passes through the door, and it reads well from behind. Add a checking task for Claude.

### G47 | Listen to the voices and choose the pitch | from the owner | BLOCKED
Needs: sound files in Incoming/Voices. The owner makes them in ElevenLabs from Dialogue/Telugu, and wants you to choose pitch and effects, because you can hear. As soon as any files are there, this task is open. Work with what is there and do the rest later.
1. Add the raw files to GitHub exactly as they are, because Claude's computer cannot see the owner's PC. Do not rename or change them. Tell the owner if a name matches no line in Dialogue/Telugu/all_lines.csv.
2. Listen to every raw file. Check that it says the Telugu line in the text file, that no [direction] is read aloud, and that it is clear with no noise or cut ends.
3. Choose one setting for each character: sheru, sherini, chhota_sheru, guard. Try it with Claude's tool: `python3 Tools/voices.py sheru` writes the finished sounds to Audio/Final. It needs ffmpeg. Then listen again, also quietly, like a small phone speaker.
4. Write Audio/Settings/voices.json in this form:
```json
{
  "sheru": { "pitch": -2.5, "speed": 1.0, "eq": [ { "hz": 120, "gain": 3, "width": 1 } ], "reverb": 0, "loudness": -16 }
}
```
pitch is in semitones, speed 1.1 is ten percent faster, eq gain is in dB and width in octaves, reverb goes from 0 to 1, loudness is in LUFS. The numbers above only show the form. Starting points to try: Sheru 2 to 3 lower, Sherini unchanged, Chhota Sheru 4 to 5 higher, the bodyguard 2 to 4 lower.
5. Write Audio/Settings/voices.md: for each character one line on why, and a list of files the owner should record again, with the reason.
If you cannot open audio in your session, say so in this task and do not guess settings.
Done when: every file in Incoming/Voices was heard, the four voices are easy to tell apart, and every word is clear. Then set C44 in CLAUDE_TASKS.md to NEW.

### Rules for G80 to G89 | people, traffic, police | from the owner | NEW
The owner, 2026-12-24: "add npcs, they are walking beside the road. When we hit them, police stars will come and police will come for us", and he wants you to build it, game code included. All rules, numbers and file names are in **Docs/street.md**. Read it first, all of it.
- "Rules for game code" at the top of this file count here too. Your places: `Game/Assets/Scripts/Street`, `Game/Assets/Editor/Street`, `Game/Assets/Resources/Street` and `Tools/street`. No other file in Game changes. If a hook is missing, write it in CLAUDE_TASKS.md.
- Branch: `chatgpt/street`, one commit or more for each task. Compile in your copy with `Unity.exe -batchmode -quit -projectPath Game -executeMethod SheruBhai.EditorTools.ProjectSetup.All -logFile setup.log` and look for `error CS` and `Exception` in the log. Unity makes many extra files (.meta, Assets/Made, Assets/Scenes, Assets/Settings): add your files by name and never use `git add .`.
- Push after each task. Set it to CHECK and set the matching task C80 to C89 to NEW, with what you tested, what is not tested, pictures in `Docs/Art/street`, and the report of the test. Go on with the next task without waiting. FIX goes first.

### G110 | People give missions | from the owner | NEW
Needs: nothing new, so it can come before the city. Read `Docs/guide.md` first: files, hooks, look and rules for G110 to G115. "Rules for game code" above count too. The owner, 2026-12-24: characters give the missions. Today every quest starts from the phone. That stays, and now Sheru can also walk up to somebody and talk.
1. `GuidePart.cs`, `Guide.cs`, `GuideTalks.cs`: the object in the scene, the lines from guide_lines.csv, and conversations made from them.
2. **Who gives what**, in `Resources/Guide/givers.json`, so that a new person needs one line and no code: `who`, `title`, `model`, `at`, `yaw`, `quests`.
   | who | Stands | Quests |
   |---|---|---|
   | `guard_gate` | is there already | welcome |
   | `guard_door` | is there already | party, practice |
   | `sherini` | is there already | sweets |
   | `chhota_sheru` | on the lawn near (-12, 0, 28) | crowns, wheelie |
   | `tiger` | in front of his garage, beside the reception door and not in front of a shutter (the garage is at (100, 0, 66)) | beach, speed |
   | `kaal` | at the inner edge of the beach road near (44, 0, 74) | beachfight, circle |
   The first three only get the "!" on their `Talker`. If two have the same `who`, only the first one gets it. The others are placed by `GuidePart` with `SceneBuilder.Character`, a capsule collider and a `Talker`, like `SceneBuilder.Sherini`, on free ground, looking at the way he comes from. **A person whose model or own clips are not in the project is skipped without an error**, and his quests come only by phone. No stand-ins: a gorilla is not Tiger Bhai.
3. **The mark:** a gold "!" over the head of whoever has the first open quest that is not done, 0.45 m high, 0.35 m above the head, turning slowly, at most 120 triangles, seen up to 60 m. The same mark as a small sign on the small map, waiting at its edge when it is far, and as a pin on the big map once G78 is there. Hidden while a quest is on.
4. **Talking:** `TalkBook.Special` returns the conversation `offer_<quest id>` when he has the mark, and `Talker.wants` is true. After the last line the mission card comes (see "The look"). Start: `MarkRead`, then `StartQuest`. Later, walking 5 m away, or getting into a vehicle: the card goes, and he can be asked again. Keys on a PC: Enter and Backspace. In the card, the first goal is `steps[0].words`.
5. Without a mission, and during a quest, everybody talks as before.
6. `GuideTest.cs` with test 1.
Done when: test 1 is all PASS, and pictures at 1600 x 720 show the mark from 5 and 40 m, a conversation, and the card. Branch `chatgpt/guide`, checking task C170.

### G111 | The beginning: learn by playing | from the owner | NEW
Needs: G110. A small introduction, so that people understand what to do. At most two minutes, nothing to read for long, and SKIP is always there. It uses the first quest that exists ("Boss is back"), so nothing has to be done twice.

It starts by itself when the quest `welcome` is not done and PlayerPrefs `guide_beginning` is 0. Players who have finished it before never see it, but Settings has "Play the beginning". When it starts, Sheru stands at (0, 0.1, 20), looking at the house.

| Step | Hint on a phone | Hint on a PC | Ring | Goes on when |
|---|---|---|---|---|
| Title | the words SHERU BHAI, large, 3 s | the same | | the camera has flown 6 s from high above the gate to its place behind him, or any touch or key |
| Look | Drag on the right side to look around | Hold the right mouse button to look around | | the camera has turned 60 degrees in all |
| Walk | Push the stick. Sherini is waiting at the door | Walk with W A S D. Sherini is waiting at the door | stick | he is within 2.6 m of her |
| Talk | Tap TALK | Press T | `talk` | conversation `intro_home` was heard, then quest `welcome` starts |
| Run | Hold RUN to get there faster | Hold SHIFT to run | `run` | he has run 2 s, or reached the gate |
| Roar | Now roar! | Press R to roar | `boost` | the quest goes on |
| Ride | Your bike is at the steps. Tap the button beside it | Stand beside your bike and press F | `door` | he sits in any vehicle, or the quest is finished on foot |
| Drive | Hold GO, and steer with the arrows | W to go, A and D to steer | `gas`, then `left` and `right` | he has driven 40 m |
| Stop | Hold STOP to brake | S to brake | `brake` | he has braked once, or the quest is finished |
| Phone | New missions come on your phone. A gold ! is somebody who needs you | the same, and "TAB opens it" | `phone` | the phone was opened, or 10 s |

- Nothing is locked. If he does something else first, the step waits, and the hint goes away after 12 s and comes back after 20 s. A step he has already done by himself is skipped.
- The title flight turns `game.follow` off, moves the camera, and turns it on again with `Snap()` in every case, also when he skips, opens the phone or the scene is left. It never flies through the house or a palm.
- If Sherini is not in the scene, Look goes straight to the quest, and Walk and Talk are left out.
- While walking to Sherini and to the bike, a light like the one of the quests stands there. Use the material `game.world.sparkMaterial`.
- If he falls into the water, fights or leaves the quest: the beginning ends quietly and counts as done. After SKIP: done, all of it goes away, the quest stays as it is.
Done when: test 2 is all PASS, a video of the whole beginning at phone size (1600 x 720) and one on a PC are in `Art/UI/review`, and nothing covers a button. Branch `chatgpt/guide`, checking task C171.

### G112 | Tips at the right moment | from the owner | NEW
Needs: G111. What the beginning leaves out is explained when it is needed for the first time, with the same hint box and ring, for 6 seconds, and without stopping the game.

| Tip | When, for the first time | Phone (PC keys in the same way) |
|---|---|---|
| fight | `player.Fight.Target` is there | PUNCH again and again for a combo. Hold BLOCK when he swings |
| dizzy | he lost a fight | Block and dodge. Health comes back by itself |
| swim | in the water | UP and DOWN to swim. The yellow line is your air |
| car | first time in a car | BOOST makes you faster. HOLD makes you slide |
| wheelie | on the bike, faster than 8 m/s, after 20 s | Hold UP for a wheelie |
| damage | `Condition` under 0.6 | Your vehicle is damaged. Repair it in the garage, or with the Garage app |
| door | a `NearDoor` | Tap the button to open the door |
| map | the first time a goal is over 300 m away | The gold line shows the way. Open the map to choose your own place |
| photo | 10 minutes of play | Take photos with the Camera app on your phone |
| cheats | 15 minutes of play | Try numbers in the Dialer. They all begin with 74378 |
| stars | `Wanted.Now.Stars` is over 0 (only when that file is there) | The police are after you. Get out of their sight until the stars go out |
| sit | near a seat (only when Scripts/Rest is there) | Sit down here |

One tip at a time and at least 40 s apart, except fight, swim and stars, which come at once. Never during the beginning, a race, a clock, a conversation or a dance. Each is saved in PlayerPrefs and comes once, and "Play the beginning" makes them new. The list is `Resources/Guide/tips.json` for words and icons, and the conditions are in code.
**What now?** If no quest and no goal is on for 90 s, he stands or walks, and an open mission is there: once in each game "<name> has a mission for you", with the mark of G110 pulsing on the small map for 6 s. If that person is not in the scene: "You have a new message", and the ring at the phone.
Done when: test 3 is all PASS and there is a picture of each tip. Branch `chatgpt/guide`, checking task C172.

### G113 | The way on both maps | from the owner | NEW
Needs: G70 and G78. The owner wants a waypoint system. He sets a place on the big map, or a quest has a goal, and a line shows the way along the roads.
1. `RoadWay.cs`: the way from Sheru to `Hud.Now.Heading`, as in "The way" in Docs/guide.md. It has the points, the length that is left, and the turns: at which point, left, right or straight on, the name of the next road, and at Lion Circle which exit. A turn counts when the direction changes by more than 35 degrees, or when the road has another name and there is a choice.
2. `WayLine.cs`, small map: one element in `Hud.Now.MapSheet`, drawn with `generateVisualContent` and `painter2D`. Gold #FFC533, 10 px on the screen at every `MapScale`, with a dark edge of 2 px on each side, round corners, below the arrow and the signs. The part behind him disappears. Draw it again only when the way changes, every 10 m, or when `MapScale` has changed by 10 percent.
3. Big map: the same line in `BigMap.Sheet`, 8 px at every zoom. It is there at once when he taps a place, with the length in km and the time, such as "2.4 km, 3 min". The time comes from the speed of the roads.
4. The goal has a flag on both maps in place of the plain dot of a place he chose himself. The quest's goal stays a gold mark.
5. `Resources/Guide/estate.json` for the ways on the estate.
Done when: tests 4 and 5 are all PASS, and there are pictures of both maps with a way from the villa to Lion Circle, to the harbour, over the flyover, over Lighthouse Bridge and up Temple Hill. Branch `chatgpt/guide-way`, checking task C173.

### G114 | The way on the road, and turn signs | from the owner | NEW
Needs: G113.
1. **Arrows on the road:** gold chevrons, 1.1 m wide, 3 m apart, 0.05 m above the road, from 8 m to 90 m in front of him (45 m on foot, 60 m on Low). They follow curves, slopes and bridges and flow gently forward at 4 m/s. They fade in and out over 10 m at both ends, and are at most 60 percent solid. One mesh with fixed buffers that are filled again, at most 400 triangles, no shadow, no collider. Material: a copy of `sparkMaterial` made in GuidePart. They do not flicker against the lane markings and do not shine through hills, cars and people. On the estate they lie on the drive.
2. **Place he chose himself:** a slim light like the one of the quests, with a small label over it that shows the metres, seen from 400 m. A quest has its own light already, so do not make a second one.
3. **Turn sign:** a strip inside the lower edge of the small map (`MapSheet.parent.parent`), 46 px high: an arrow, the metres and the next road, such as "120 m  Marina Street". It comes 250 m before a turn while driving and 60 m on foot, and grows for a moment at 60 m. Without a turn it shows the metres to the goal. It does not cover the sign N or the road name of G78.
4. New icons in `Art/Icons/solid`, G35 style, 256 x 256: `hud_way_left`, `hud_way_right`, `hud_way_straight`, `hud_way_circle`, `hud_way_uturn`, `hud_flag`, `hud_mission`. Ask Claude in C174 to copy them, and show words until then.
5. Settings are Claude's file. Read PlayerPrefs `way_line` (1 is on), and Claude adds the switch.
Done when: videos from the bike and the car over three ways at normal speed, by day, at night and in the rain. The road ahead can still be seen well, and somebody who does not know the city finds Lion Circle without opening the map. Branch `chatgpt/guide-way`, checking task C174.

### G115 | Everything together | from the owner | NEW
Needs: G112 and G114. Run all tests with the city, people, police and bodyguards that are there by then. Then let the game start as on a new phone and play the first 30 minutes yourself, at 1600 x 720 and with the touch buttons. Write down every moment when you did not know what to do, had two hints at once, or could not see something because of a hint, and repair it. Give the triangles, the draw calls, the milliseconds and the memory of the guide code on High and on Low. Branch `chatgpt/guide`, checking task C175.

### G80 | People walk beside the road | from the owner | NEW
Needs: G70 (roads and `CityMap`). Everything about the road plan is in `Docs/city/README.md`.
1. `Editor/Street/StreetPart.cs`: a `MapPart`. `Build` does nothing. `Connect(game)` puts one object "Street" at the top of the scene, not under the map, because everything under the map stands still. It has the `Street` component with the prefabs and the lines. Save your prefabs in `Assets/Made/street_*.prefab`, and copy `../Dialogue/Telugu/street_lines.csv` to `Assets/Made/street_lines.txt` as a TextAsset.
2. Every person has the root component `Walker`, which is an `ICanBeHit`, and one capsule collider set to **trigger** on layer 2. Then a car drives through him instead of stopping as at a wall, and a punch still finds him.
3. Stand-in for a person: `Character("gorilla_bodyguard", ...)`, coloured with `_Tint` like `Fighter.Tint` in six calm colours, so nobody takes him for a guard, and with a height from 0.92 to 1. Give his `ClipPlayer` only the clips he needs (idle, idle_look_around, walk, run, phone_use, phone_call, dizzy_sit, get_up, dodge, hit_heavy), because each clip costs time. Remove `Face`.
4. `Street.cs` and `Walker.cs`: pools, walking, corners, crossings, stopping, stepping around Sheru, greeting. See "How many" and "People".
5. `StreetTest.cs` with test 1.
Done when: test 1 is all PASS on the stand-in, they walk without sliding feet on every kind of pavement, and a 20 second video from the pavement and one from the bike look like a living street.

### G81 | Hit, fly, sit dizzy, get up | from the owner | NEW
Needs: G80.
1. Jumping aside, freezing, being pushed, flying and getting up as in "People" and "Being hit". Until the clips of G87 are there: `dodge` for the jump, `dizzy_sit` while flying with the body turned by code, then `dizzy_sit` and `get_up`.
2. A trigger gets no `OnCollisionEnter`, so `Walker` finds the vehicles itself each `FixedUpdate`: every one in `Vehicle.All` near him, box against capsule, along the way it moved since the last step. Then it calls its own `Hit`. Anyone's vehicle can knock a person over, but heat counts only if it is `Game.Instance.player.Vehicle`. `Punched` is called by the game already.
3. Roar: listen to `player.Did` for "roar". Subscribe in `Start`.
4. `StreetHud.cs` shows the words over a head, in Telugu, in `Hud.Now.Extra`. Listen to `Hud.Now.Built` too.
5. Test 2.
Done when: test 2 is all PASS at every speed, and it looks funny and never cruel. Look at every frame of three hits: no body goes through the car, the ground or a wall.

### G82 | Traffic that drives like a real town | from the owner | NEW
Needs: G81. The owner, 2026-12-24: "the traffic system should be very good". Read "Traffic" in Docs/street.md. This step is driving along the roads, G89 is the crossroads.
1. `TrafficCar.cs`: lanes, speed, gaps, corners, overtaking, brake lights and indicators, the horn, breakdowns and crashes, as in "Traffic".
2. `Traffic.cs`: fills the roads around the player, owns the pool, and knows for each lane who drives there in which order. Cars ask it for the one in front. No car searches all others, and no physics rays are needed for that.
3. Stand-ins: `car_white_gold`, medium and far versions only, in five plain paints (never gold, that is Sheru's), at most 8 at once. The numbers in "How many" count when the light vehicles of G86 are there.
4. More than 60 m away it moves along the lane without physics. Closer it is a normal body of 1200 kg that steers along the lane, so ramming pushes it away. The change between both is not visible.
5. It is not a `Vehicle` while it drives as traffic. When Sheru takes it, it becomes one (G324).
6. Test 7.
Done when: test 7 is all PASS, and two videos of 60 seconds, one from a bike in the traffic of an avenue and one from a roof, look like a real town.

### G89 | Crossroads | from the owner | NEW
Needs: G82. The owner asked for "crossroads, traffic system" and people there.
1. Signals, stop signs, giving way, roundabouts, turning lanes and queues, as in "Crossroads" in Docs/street.md. Ask `CityLights.Green(int junction, int road)` for the lights and `CityMap.Turn` for the way through a junction. Both come in G70, the lamps in G72.
2. People wait at the kerb in a loose group, look at the traffic, cross together, and hurry when the light changes. At busy crossings without lights they lift a hand, and the cars stop.
3. A traffic policeman stands on a small round stand at three big crossroads and waves the cars through (a normal officer, stand-in as in G84). He is a real officer: he sees what Sheru does within 40 m and whistles, and then the first star comes at once.
4. Driving over a red light gives Sheru no star. Cars honk and brake for him, and people shout.
5. Test 8.
Done when: test 8 is all PASS for 10 minutes at the five busiest junctions, and one video from above shows two full rounds of the lights.

### G83 | Heat and stars | from the owner | NEW
Needs: G81. Can come before G82.
1. `Wanted.cs` and the stars, blinking, whistle and "You got away!" as in "Heat and stars" and "The screen". Without police yet nobody sees him, so the stars go out by themselves.
2. Ramming: `TrafficCar` and `PoliceCar` have their own `OnCollisionEnter`. If the other body is `Game.Instance.player.Vehicle`, they tell `Wanted`, with strength `clamp01((speed along the contact normal - 4) / 26)`, the same as in Vehicle.cs.
3. Money only through `Game.Pay` (G130), with the line "Police fine". The fine is ₹50 lakh for each star.
4. Make `whistle.ogg` and `siren.ogg` (a loop of about 2 s) with your own script, not from a sound library and not a copy of a real siren. Keep them soft: the owner plays on phone speakers.
Done when: test 3 is all PASS, and pictures at 1920 x 1080, 2400 x 1080 and 640 x 360 show the stars with a quest line, a fight and without both.

### G84 | Police cars and officers | from the owner | NEW
Needs: G82 and G83.
1. The police car is a normal `Car` with `locked = true` and a `Vehicle.Pilot`, which is ready in Vehicle.cs. The driving goes in its own file, `Scripts/Street/RoadDriver.cs`, a component for any `Vehicle` that only fills `Vehicle.pilot` each `FixedUpdate`. The bodyguards' car (G100 to G104) uses it too, so nothing about stars, sirens or Sheru belongs in it. It has `Follow(List<Vector3> way, float speed)` for a list of points, `DriveAt(Vector3 place, float speed)`, `Stop()`, which takes the pilot away, `Stuck` (seconds without getting on) and `PutOnLane(Vector3 near, float least, float most)`, which puts the car on a free lane out of sight. It slows for corners and brakes for people and for a car in front. `PoliceCar` on the same object only decides where to go and how fast. The speed cheat is one number for all vehicles, so set `topSpeed` and `power` to the wanted value divided by `Vehicle.SpeedCheat`.
2. `PoliceCar` takes `CityMap.Route` to him, and with a free line under 40 m it drives straight at the place where he will be in half a second. It never drives at people on the pavement: it brakes for them. Stuck for 4 seconds, or more than 140 m away: it is put back on a lane out of sight, 70 to 100 m from him. `Repair()` when it goes back into the pool.
3. `Officer.cs`: gets out when the car is within 12 m and Sheru is on foot or slower than 2 m/s, runs around walls and cars (short feelers to both sides are enough), runs out of breath after 20 seconds for 3 seconds with police_004, gets back in when Sheru drives off. A hit or punch makes him dizzy like everybody else, and costs heat.
4. Being caught and getting away, with the ring, the officer's line, the fine and the place, as in "Being caught".
5. Stand-ins: `car_white_gold` in white with a dark blue band and two small lights that blink red and blue (unlit boxes, no real lamps), and the gorilla in khaki tint.
6. The owner: "the bodyguards will try to save us, and we have to escape". What the guards do is written in G105 and lives in Scripts/Guards. This step gives them: `Officer.All` (a list), `bool Officer.Hold(Transform by, float seconds)`, `Wanted.Now.Stars`, and police cars that brake for a car standing across their way and drive around it, which does not count as stuck for the first 6 seconds. See "When the bodyguards help" in Docs/street.md. Try them with a test key until G105 uses them.
Done when: tests 3 to 6 are all PASS. Then play 15 minutes yourself: on foot, bike and car, escape at least five times and get caught at least five times. Write down what was unfair or boring, and tune the numbers in one table at the top of `Wanted.cs`.

### G85 | Four people of the town: pictures, models, textures | from the owner | NEW
**2026-12-25:** the owner sent 20 people for the test version, see G323. These four are still needed for the release, but come after G338.
Needs: G80 pushed. Same way as G25: picture first, then model, UVs, textures.
**The owner may bring models of people himself: 8 to 10 adults and one police officer.** Look into `Incoming/Models/people` before you start each model. If there are enough, make only the kinds that are missing, and skip the rest. They replace yours by one line each in `Tools/street/people.json` (see "Swapping models" in Docs/street.md).
Animal people like the rest of the cast, all grown-ups, all original. Each needs a different outline:
| Name | Who |
|---|---|
| `town_uncle` | Goat man, about 50, round belly, big moustache, white shirt, cream lungi with a thin green border, sandals. 1.72 m |
| `town_auntie` | Doe woman, about 45, warm and strict, cotton saree with a clear border, blouse, flower in her hair, cloth shoulder bag as its own object. 1.62 m |
| `town_boy` | Hare man, a student of 20, long ears, loose t-shirt without any print, jeans, sneakers, backpack as its own object. 1.75 m without ears |
| `town_girl` | Squirrel woman, an office worker of 25, knee-long kurti, straight trousers, flat shoes, phone. Tail short or tucked close, so it does not fill the pavement. 1.63 m |
Triangles for each: at most 7,000 close, 2,500 medium, 600 far. You make the close version, Claude the others. One 1024 texture set and one material each. Paint the clothes that change colour (shirt, saree, t-shirt, kurti) in light grey and give me `NAME_dye.png`, white where the game may colour. So four models become twenty people.
A lungi and a saree must allow a 60 cm step: loose cloth with three rings of edges at knee height, or a leg comes through. A-pose, real hands and the head rules for talking as in "Character rules" in Docs/gpt-brief.md.
Push one after the other, town_uncle first. Claude puts each on the skeleton (C85).
Done when: you can tell all four apart at 40 m on a phone, in black and white too.

### G86 | Police officer and police car | from the owner | NEW
Needs: G85, at least town_uncle.
1. `police_officer`: German shepherd man, 1.85 m, upright, a bit too proud of his moustache. Khaki shirt and trousers, brown belt, brown shoes, dark blue beret with a gold sun badge that you invent. A whistle on a cord. No gun, stick, handcuffs, holster, real rank signs or real police emblem. 7,000 triangles, one 1024 set, same rules as G85. He must not look like Dog Don.
2. `car_police`: your own design of a small, high SUV, no real brand. White with a dark blue band, POLICE in plain white letters on the band on both sides and on the bonnet (this text may be painted on). Light bar on the roof as its own object with two materials, `light_red` and `light_blue`, that the game switches. At most 12,000 / 5,000 / 1,400 triangles, clear windows, two seats, dashboard and steering wheel, wheels as separate objects, no engine. UVs by Docs/uv-guide.md.
3. Light vehicles for the traffic, your own designs, no real brands: `traffic_hatchback`, `traffic_sedan` (also as a taxi with a yellow roof), `traffic_auto` (three-wheeled auto rickshaw, yellow and green), `traffic_van`, `traffic_bus` (town bus), `traffic_scooter` with a rider as one piece. At most 6,000 / 2,400 / 500 triangles each, the bus 8,000 / 3,000 / 700. One shared 1024 texture set for all six and one material, with a `traffic_dye.png` for the paint. Dark windows with a simple driver behind them. Wheels as separate objects in the close version only. Brake lights and indicators are small faces of their own material `lamp`, which the game switches. Push the hatchback and the auto first.
Done when: it reads as police from 60 m and on a small phone screen, and it cannot be taken for the real police of any state.

### G87 | Clips for people and police | from the owner | NEW
Needs: the first person on the skeleton (C85). Rules as in "Rules for every clip in G48 and G49". Look at every frame.
In `Art/Animations/people`, named `people_<clip>.fbx`, with its own clips.csv, made on town_uncle and checked on all four:
| Clip | Length | Loop | What |
|---|---|---|---|
| idle | 4 s | yes | Waits for someone, weight on one leg |
| walk | 32 frames | yes | 1.3 m/s, an ordinary person on the way home. Relaxed, no show |
| run | 20 frames | yes | 4.2 m/s, running away scared, hands up, looks back once |
| look_around | 4 s | no | Looks up and down the road |
| phone_use, phone_call | 4 s | yes | Standing |
| talk_1, listen | 4 s | yes | Chatting at the roadside, hands below the chin |
| wave | 1.6 s | no | Greets Sheru happily |
| jump_left, jump_right | 0.6 s | no | A jump 1.5 m to the side out of the way of a car. The game moves him |
| freeze | 1 s | yes | Hands up, knees together, eyes on the car |
| fly | 0.8 s | yes | In the air after a hit: arms and legs paddle, like in a cartoon |
| land_sit | 0.5 s | no | Lands on his bottom, bounces once, ends in frame 0 of dizzy_sit |
| dizzy_sit | 1.8 s | no | As in G42, goes round from 0.8 s |
| get_up | 1.2 s | no | Holds his back, ends in idle |
| scold | 2 s | no | Shakes a fist after the car |
In `Art/Animations/ladies`: idle, walk (1.2 m/s, soft and natural, no swinging hips) and run, made on town_auntie. The saree must not be cut by a leg.
In `Art/Animations/police`: idle, walk, run (4.8 m/s, heavy, belly first), stop_sign (1 s, one palm out, whistle in the other hand), out_of_breath (3 s, hands on knees), catch (0.9 s, hand on a shoulder at 1.45 m height, 0.7 m in front of him, frame of contact in events as `touch N`), scold (4 s, loop, one finger up), and fly, land_sit, dizzy_sit, get_up.
Push people walk, idle, fly, land_sit and get_up first.

### G88 | Everything together | from the owner | NEW
Needs: G84, and C85 and C87 done, so that the finished models and clips are in the game.
Take out the stand-ins (keep them only for a missing model), look at every state again with the real people, tune the speeds so feet do not slide, run all nine tests on Low, Medium and High, and make one video of a full story: people walk, one is hit, stars come, chase, escape, and a second one with being caught.
Done when: all tests PASS and the owner can play it.

### Rules for G100 to G105 | two bodyguards who follow Sheru | from the owner | NEW
Read `Docs/guards.md` first. All rules, distances and numbers are there. Branch: `chatgpt/guards`. After each step: push, set it to CHECK, add your video or pictures and report.txt under `Docs/reference/guards/`, write triangles, frame time and open questions in C160 of CLAUDE_TASKS.md, and go on without waiting. Your place in the order is in G36.
Three things matter most: they are never in the way, they never appear or disappear in the picture, and nobody ever shoots.
New on 2026-12-24 from the owner, already in Docs/guards.md: they follow him at all times, also inside houses and into every room, only not into the bathroom, and they hold the police back so he can escape (G105).

### G100 | They follow on foot | from the owner | NEW
Needs: nothing new. If its turn comes before the city or the police are ready, do it anyway.
1. `Editor/Guards/GuardsPart.cs`: a `MapPart`. `Build` does nothing. `Connect(game)` puts one object "Guards" at the top of the scene, not under the map, because everything under the map stands still. Under it are both guards, at (-1.6, 0, 23.4) and (1.6, 0, 23.4), behind Sheru's first place.
2. Each guard: root on layer 2 with `CharacterController` (height 1.8, radius 0.38, centre 0.92, as in SceneBuilder.FighterPrefab), `Guard`, and `SceneBuilder.Character("gorilla_bodyguard", ...)`. One of them 4% smaller and with a slightly greyer suit, so they are two people and not a copy. Put both ClipPlayers into `game.crowd`.
3. Give the ClipPlayer only the clips he needs, because each one costs time: idle, idle_look_around, walk, run, sprint, jump_start, jump_air, jump_land, dodge, hit_light, dizzy_sit, get_up, talk_1, dance_1.
4. `Guards.cs` and `Guard.cs`: the track, following, standing, stepping aside, doors, houses, water, fights, being far behind. See "Sheru's track", "On foot" and the table.
5. `GuardTest.cs` with tests 1 and 2.
Done when: tests 1 and 2 are all PASS, and a 60 second video from the player's camera (plaza, villa, stairs, gate, beach) looks like a boss with his security. Then play 10 minutes yourself and try to get annoyed by them: narrow doors, stairs, turning on the spot, running in circles, jumping on furniture.

### G101 | Their gun, and how they hold it | from the owner | NEW
Needs: G100.
1. Model `guard_gun` in Art/Models: a small compact security gun of your own design, about 45 cm long, matt black with one thin gold line, short straight magazine, short barrel, folded stock. No real maker, model, logo, number or writing, and not so close to a real one that somebody would name it. At most 1,500 / 500 / 120 triangles. One 512 texture set. The strap is its own object `guard_strap`, a flat band, 200 triangles, that lies on his suit over the right shoulder. Origin of the gun at the grip, barrel along +Z, up +Y.
2. Two empty points in the model: `grip_right` and `grip_left`, where the palms go.
3. `GunHold.cs`, made from `BodyFit` like HandHold.cs: right palm on grip_right with the finger straight along the side, left palm under the front, elbows a little out. It blends over whatever clip plays and lets go as described in "How they carry the gun". The gun moves 1 to 2 cm with his steps, a little late, so it has weight. Put `GunHold` on the model before the game starts, because `BodyFit.Awake` reads his standing pose.
4. Until Claude has put the model into the game folder (C161), use a box of the same size.
Done when: test 3 is all PASS and you looked at every picture yourself, at the wrists above all.

### G102 | Their car follows his car | from the owner | NEW
Needs: G100, and `Street/RoadDriver.cs` from G84. If G84 is not done yet, write RoadDriver first, by the description in "RoadDriver" below, and use it for the police later.
1. **RoadDriver**, one component for any `Vehicle`, that only fills `Vehicle.pilot` (gas, brake, steer, handbrake). `Follow(way, speed)` drives along a list of points, `DriveAt(place, speed)` straight to a place, `Stop()`, `Stuck` counts the seconds without getting on, and `PutOnLane(near, least, most)` puts it on a free lane out of sight. It aims at a point `clamp(speed x 0.5, 4, 18)` metres ahead, slows down for corners by how sharp they are, brakes for people and for a car in front, and backs out when it is against a wall. It knows nothing of police, stars, guards or Sheru.
2. Stand-in car: a copy of `game.whiteCarPrefab` with black paint and black windows that you can still see through. `locked = true`.
3. `GuardCar.cs` and the getting in and out in `Guard.cs`. Everything in "Their car".
4. The driver sits with the finished `DriverFit.Mount(car)`, in the size that `car.seat` has, as in Player.SitDown. The passenger sits with your `SeatFit`: the same cabin numbers on the other side, hands on his knees or on the gun, looks around, leans in corners. Nobody's head goes through the roof.
5. Getting in: walk to the door, open it if the car has one, slide in, 0.9 seconds. Stand-in without doors: fade nothing, let him hop in as Sheru does.
6. Tests 4 and 5.
Done when: tests 4 and 5 are all PASS, and a 90 second video from behind Sheru's car shows them in the mirror position, through the gate, around corners, turning around and parking behind him.

### G103 | Security clips | from the owner | NEW
Needs: G101. Rules as in "Rules for every clip in G48 and G49". Look at every frame from three sides.
In `Art/Animations/guards`, named `guards_<clip>.fbx`, with its own clips.csv, made on `Art/Rig/gorilla_bodyguard_rigged.blend`, with the gun and the strap in the scene but not in the export:
| Clip | Length | Loop | What |
|---|---|---|---|
| idle | 5 s | yes | Feet apart, both hands on the gun at his chest, slow breathing, only the head moves |
| idle_look_around | 5 s | no | Looks left, right, over the roofs, a finger to his ear |
| idle_watch | 3 s | no | Left hand lets go, looks at his watch, back on the gun |
| walk | 32 frames | yes | 1.5 m/s. Heavy, wide, quiet shoulders, eyes ahead. Not Sheru's walk: he works, he does not show off |
| run | 20 frames | yes | 4.9 m/s. Gun close to the chest, body low, elbows still |
| sprint | 16 frames | yes | 7.5 m/s |
| step_left, step_right | 0.5 s | no | One step of 0.7 m aside, eyes stay outside. The game moves him |
| open_door | 0.8 s | no | Left hand on a handle at 1.0 m height, 0.6 m in front. Contact in events as `touch N` |
| car_in_right, car_in_left | 0.9 s | no | Gets in on the driver's side and on the passenger's side, holding the gun close |
| car_out_right, car_out_left | 0.9 s | no | The way back. He looks around before he stands up |
| car_sit | 4 s | yes | Passenger, gun flat on his lap |
| talk_1, listen | 4 s | yes | Right hand stays on the gun, the left one speaks |
| hit_light, dizzy_sit, get_up | as in G42 | | The gun hangs on the strap |
The gun points down in every frame, and the finger is never on the trigger.
Push idle, walk and run first. Clips that are not there yet: the game goes on with Sheru's and GunHold.
Done when: check_walk.py is used for walk, run and sprint, there is a frame sheet from three sides for each clip, and next to Sheru you see at once who is the boss and who works.

### G104 | Their own car, and everything together | from the owner | NEW
Needs: G102 and G103, and Claude's C161 and C162.
1. `car_guard`: your own design of a big, long, black luxury SUV, no real brand and not the shape of one. Glossy black, thin gold line along the side, gold wheel rims with black spokes, a small lion head in gold on the nose. Clear light blue-grey glass, four seats, dashboard, wheels, steering wheel and four doors as separate objects: `door_right`, `door_left`, `door_right_back`, `door_left_back`, origin on the hinge, as in G45. No engine. At most 12,000 / 5,000 / 1,400 triangles. UVs by Docs/uv-guide.md. It must not look like the police car of G86.
2. When Claude has put it into the game: take out the stand-ins, doors open for getting in and out, wheels, seats and hands fit.
3. Speaking over their heads, from guard_lines.csv.
4. Tests 6 and 7, then all seven tests on Low, Medium and High.
5. One video of a full story: they walk out of the villa behind him, he takes the car, they follow, he stops at the beach and swims, they wait, he drives home.
Done when: all tests PASS, the triangle limit holds, and the owner can play it.

### G90 to G94 | The villa inside: very good rooms | from the owner | NEW
The owner, 2026-12-24: give it to ChatGPT, "make my previous rooms of Sheru Bhai's home very good", with real texture on them, and earlier: "very very good instead of slop". You do this upgrade now. Claude checks what you deliver.

Rooms, sizes, colours, doors and the modern luxury style stay, except for the new bathroom in G91: cream, black marble, gold, dark walnut, one strong colour in each room. Look at every room first with look_villa.py. Two things make them look plain today:
- **Surfaces.** Floors, parquet, wall plaster, all cloth, paint and water have no texture at all. They are one flat colour each. That is most of the problem, so G90 comes first and goes into the game by itself.
- **Finish.** Big furniture is there, but the middle and small things are missing, and nothing shows that a family lives here.

**How you work on the rooms (G91 to G94)**
- You may change `Tools/build_mansion_inside.py`, `Tools/build_mansion_wing.py`, `Tools/look_villa.py`, and add one new file, `Tools/villa_finish.py`, for your own shared parts. Claude does not change them. Do not change `mansion_room.py`, `building.py`, `town_kit.py` or `build_villa.py`, because other buildings use them. If a shared part is not good enough (sofa, chair, rug, palm, curtain), write a better one in villa_finish.py and use that. Read mansion_room.py first.
- Build and look. DIR and WING are folders outside the repository:
```
python Tools/build_mansion_inside.py --wing DIR
python Tools/build_mansion_wing.py WING
python Tools/check_inside_walk.py DIR/mansion_inside.json WING/mansion_wing.json Art/Kits/mansion/mansion.json
python Tools/look_villa.py DIR OUT_DIR bedroom living      (room names, each gives two or three views, no names = all)
```
- Push the scripts, your pictures in `Art/Textures`, and before and after pictures in `Docs/Art/villa/`. The room light only fits the exact model it was made from, so each changed room needs new light: G127 says how, and which files in Art/Kits and Game you may change for it.
- **Big and small apart.** Walls, floor, ceiling and furniture belong to the room `r`. Everything smaller than about 40 cm goes into a second object: `d = r.details()`, use d like r, and add d to the list in `save(...)`. The game draws details only close to Sheru. That is how the rooms get rich without slowing cheap phones.
- Building: `r.side(i)[0]` gives a wall, u goes along it, d is minus into the room, z is the height. Metres, front of the house to -Y. Floors at 0.45 and 5.3.
- Everything Sheru can bump into needs a `block(...)`. Small things do not. Keep 1.2 m free on the way to every door, stair and seat, and keep windows, doorways and pools where they are. The upper opening from the hall to the throne room is a balcony to look down from, so its rail stays.
- **Places.** Keep every `spot(...)` with its name, its point on top of the seat and its direction. Sitting and sleeping (G95 to G99) use them. New seats get new names, after the old ones.
- Two faces never lie in the same plane: at least 4 mm apart. No glass in front of glass. Faces point outwards, only `cloth` and `leaf` are seen from both sides.
- Every lamp you can see also needs `lamp(...)`, at most 6 new ones in a room.
- 13+: no weapons, alcohol or cigarettes. Juice, soda, chai and coffee are fine. No real brands or real people. Writing in English.

**Most triangles**

| Room | Now | Room at most | Details at most |
|---|---|---|---|
| hall | 33,316 | 36,000 | 6,000 |
| living | 23,716 | 28,000 | 12,000 |
| dining | 22,087 | 24,000 | 10,000 |
| throne | 18,229 | 24,000 | 6,000 |
| kitchen | 14,331 | 20,000 | 14,000 |
| bedroom | 19,715 | 24,000 | 12,000 |
| chhota_room, dressing | 11,144, 10,622 | 16,000 each | 12,000 each |
| game_room | 12,894 | 18,000 | 10,000 |
| gallery_low, gallery_high | 19,946, 21,590 | 22,000 each | 4,000 each |
| pool, gym | 10,282, 8,055 | 16,000 each | 8,000 each |
| cinema, showroom | 12,444, 13,876 | 18,000 each | 8,000 each |
| library | 26,411 | 28,000 | 10,000 |
| sherini_room, music_studio | 11,957, 13,308 | 18,000 each | 12,000 each |
| trophy_hall | 24,865 | 26,000 | 10,000 |

If a room is full, make its hidden or tiny parts lighter first: books, cups, slats, the backs of things.

**What "very good" means in every room**
1. Four different surfaces that you can tell apart with your eyes half closed: polished stone, satin wood, soft cloth, metal.
2. Three sizes: the big shape, middle parts (frames, ledges, side tables, lamps), small things (switches, handles, books, cups).
3. Soft things look soft: seams and piping on cushions, folds in blankets, pillows that lean and are not all the same.
4. No plain wall wider than 2.5 m from floor to ceiling, but one calm wall in each room, so the eye finds the main thing.
5. Somebody lives here: a phone charging, an open book, a jacket over a chair, slippers at the bed, a half full glass. Never the same thing twice in the same position side by side.
6. Rugs, cushions and curtains have a pattern, a border or a weave.

### G90 | Surfaces, pictures and rugs for the villa | from the owner | NEW
This goes into the game before any new model. Push each set as soon as it is ready. Five files for each set and check_surface.py as in G50.
1. In this order: `tex_floor`, `tex_cloth`, `tex_parquet`, `tex_plaster` (as in G40), `tex_wood` again and `tex_water` (as in G41), `tex_paint` (as in G50 part B). If G60 already made some of them, go on with the next.
2. The picture sheet of G40, `Art/Textures/mansion_inside/pictures_basecolor.png`, same places as in pictures_starter.png. Today the same road, motorbike and crown pictures hang in almost every room.
3. `Art/Textures/villa/villa_pictures_basecolor.png`, 2048, with `villa_pictures.json` giving each picture's name, left, top, width and height in pixels. At least 16 new ones: six modern paintings in cream, black and gold, the villa at night, Araku hills, a temple tower at sunset, a fishing boat, the family at the beach (Sheru, Sherini, Chhota Sheru), a film poster for the cinema, a boxing poster, two record covers, a race car drawing, a dashboard for the smart home panel, two arcade screens.
4. `Art/Textures/villa/villa_rugs_basecolor.png` and `_normal.png`, 2048, with `villa_rugs.json`: six rugs seen from above, each with border and pattern: living (emerald and cream, modern lines), bedroom (rose and cream), dining (navy and gold), library (deep red, classic), Sherini (soft pink, scallops), Chhota Sheru (a town with streets), and a piece of the red and the green runner that repeats.
Use the names as materials `villa_pictures` and `villa_rugs` in villa_finish.py, registered with `materials(...)` as town_kit.py does it, and teach look_villa.py to load them. G127 says how both get into the game.
Done when: every set passes, and look_villa.py shows living, bedroom, kitchen and pool with them, without a visible repeat on a 10 m floor or ceiling.

### G91 | The rooms where they live: living, bedroom, kitchen, dining, and a new bathroom | from the owner | NEW
Needs: G90. These are seen first and most. What is missing today:
1. **Living.** Three big sofas like soft blocks on a wide empty floor. Better sofas (seams, feet, a chaise end, a throw), a lower and larger coffee table with books, a tray and a remote, side tables with lamps, the new rug under all sofas, an armchair pair by the window with a small table, TV wall with shelves left and right, a sound bar, a game console, a low planter between living room and passage, floor lamp cable and foot. The white piano gets keys, pedals, a music sheet and an open lid with strings.
2. **Bedroom.** The bed is good, the rest of the room is an empty brown floor. Larger rug, a sitting corner at the fireplace with two armchairs and a table, a real fireplace (logs, glowing ember, mantel with photos), a bench with a folded blanket, night tables with clock, water glass, phone and book, a dresser with mirror, a tall plant, a second lamp, thin white curtains between the coloured ones, slippers.
   **Beds, here and in Sherini's room:** `bed_left`, `bed_right` and `sherini_bed` each need a flat place 2.1 m long and 0.9 m wide for Sheru, who is 2.0 m tall. One flat pillow at the head: 0.12 m high, 0.45 m deep, at most 0.08 m from the head board. Other pillows only stand against the head board behind it, or lie where nobody sleeps. Leave Chhota's bed.
3. **Kitchen.** One white mass of cupboards. Fronts with frames or two materials (cream and walnut), a handle line in gold, a glass cupboard with lit shelves and plates, a coffee machine, mixer, kettle, toaster, knife block, spice jars, cutting board with vegetables, fruit bowl, hanging pans, towel on the oven, a sink with a real tap and a plant at the window, a small glass fridge with juices, bar stools with backs, pendant lamps with cables and roses, a chai corner.
4. **Dining.** Two long empty walls between the curtains. Wall panels with lamps, a sideboard with candles, bowls and a mirror over it, a drinks trolley with juices, a flower piece along the middle of the table, glasses, folded napkins and different dishes, chairs with seams and a gold back ring, a coat of arms with the lion over the head seat.
   **Chairs at tables:** leave 0.80 m clear in front of the seat for `library_boss_chair` (G93), the bedroom chair, two chairs at the kitchen table and six of the twelve dining chairs, as if somebody just got up. They may be turned up to 40 degrees away from the table. Move the `spot` with the chair.

5. **A bathroom, new.** The owner: Sheru uses it, and his two bodyguards wait outside its door. Do this one first of the five, because the bathroom animations need it. It is the most beautiful small room of the villa: black marble with gold veins, cream stone, walnut, gold taps, warm light.
   - **Where:** the dressing room is 8.15 m wide and half empty, so it gives its right part. Metres of the script, floor U: dressing x -25.65 to -21.9, bathroom `Room("bathroom", rect(-21.6, YN, -17.5, Y9), U, C2, ...)`, a wall of 0.3 m between them. In the wall to the bedroom: the dressing doorway moves to x -25.2 to -23.4, the new main door is at x -21.3 to -20.1. Change the openings on both sides and the `door(...)` lines, and move what stands at that bedroom wall. The windows of the house stay: x -25 to -23 and the left one belong to the dressing room, x -20 to -18 to the bathroom, there with a thin roller blind.
   - **Toilet** in its own small room with a solid door, 0.9 m wide: corner x -19.1 to -17.5, y 9.35 to 11.4, door in its left wall, wall-hung toilet, paper, a small shelf, its own lamp.
   - **Shower** in the corner x -21.6 to -20.0, y 13.8 to 15.65: inside at least 1.3 x 1.3 m and 2.5 m high, the head at 2.35 m, a hand shower, a niche with bottles, a drain line. The open sides are closed with frosted glass, with a frosted glass door 0.9 m wide. Material name `bath_frost`.
   - **Basins** at the left wall, y 11.0 to 13.4: a wide walnut cabinet with two bowls at least 1.1 m apart, rim 0.90 m high, free space for his shoes under the front edge, gold taps, one large mirror with light around it behind both (material `mirror`). A soap at the left bowl, a cup with a toothbrush at the right one, and a comb for the mane, beard oil, folded towels.
   - **Bath tub** standing free under the window, about 1.9 m long. Also a towel rail, a bench, a robe on a hook, slippers, a plant, a laundry basket, a small rug.
   - The middle stays free, 1.4 m wide, from the main door to all of these. No clear window at eye height: the roller blind is down to 1.9 m.
   - **Doors** are their own objects with the origin at the hinge on the floor, closed, 4 cm thick, both faces finished, with a handle: `door_bath_main`, `door_bath_toilet`, `door_bath_shower`.
   - **Places.** The animations (thread "sitting and sleeping") are made for exactly these numbers. Kind `bath`, `at` on the floor and `yaw` the way he looks, unless written otherwise:
     - `bath_wash` and `bath_brush`: in front of the left and the right bowl. The front edge is 0.30 m in front of the point, and the water falls 0.50 m in front of it.
     - `bath_towel`: in front of the towel rail, the towel 0.45 m in front of the point and 1.20 m high.
     - `bath_shower`: middle of the shower floor, looking at the wall with the head.
     - `bath_toilet`: on top of the closed seat, 0.45 m high, yaw away from the wall, 0.80 m free in front.
     - `bath_guard_left` and `bath_guard_right`, kind `stand`: in the bedroom, 0.9 m to each side of the middle of the main door, looking away from it.
   - At most 16,000 triangles and 10,000 for details. Add it to VIEWS in look_villa.py with three cameras.

### G92 | The rooms that impress: hall, throne, both galleries, trophy hall | from the owner | NEW
Needs: G90.
1. **Hall.** Large and clean, but the floor is one white sheet and the side walls are thin gold lines on cream. A marble floor pattern (black and gold bands that lead to the stairs and to each door), wall niches with lit vases between the doors, a round table with a big flower piece on the lion medallion's edge (not in the way), two benches with cushions, a console with mirror, keys and post on both sides of the front door, an umbrella stand, a gold hand rail end shaped like a paw, a larger chandelier of glass drops through both floors, thin.
2. **Throne room.** The way to the throne is good. Add a floor pattern on both sides of the carpet, tall banners with the lion between the columns, four guard helmets of gold on black stands (decoration, no weapons), incense bowls, a carved front on the steps, gold inlay in the column feet, seats for guests along the wall, light from below on the lion.
3. **Galleries.** Very long tunnels that repeat the same table and picture. Break them into three parts with a black marble arch, change the things on every table (vase, bust, model bike, lamp, bowl, framed photo), two benches at the windows, new pictures from G90 with a small lamp over each, a sculpture at the end of the view, plants in groups.
4. **Trophy hall.** The glass cases must stay empty, because the game puts Sheru's prizes there. But the shelves show the same gold cup again and again. Six different kinds: cup, star, belt, medal in a box, racing helmet, little golden bike. Name plates, lights in the shelves, a wall with framed race numbers, a floor ring of light around the lion.

### G93 | Fun and work: pool, gym, cinema, showroom, library, music studio, game room | from the owner | NEW
Needs: G90.
1. **Pool.** Small tiles in the basin with a dark line at the water, wet stone floor around it with a drain, a towel shelf with rolled towels, a juice bar corner with two stools, robes on hooks, lanterns, candles, plants in groups, a wall of water behind the lion, small tables at the loungers with a drink and sunglasses.
2. **Gym.** Dark walls and one brown floor. Black rubber floor with coloured lines and seams, a mirror wall with a bar, a rack with weights in sizes, bench, cable machine, ropes, wall bars, a clock with a timer, boxing gloves on hooks, water cooler, towel basket, ring apron with the lion, corner stools, a bell.
3. **Cinema.** Almost black, one shape for all seats. Seats with seams, cup holders and small tables, step lights, a carpet with a pattern, acoustic panels in two depths, gold column lamps, a popcorn machine with a glass and full buckets, film posters in light boxes, a curtain at both sides of the screen, a projector in the back wall.
4. **Showroom.** The turntables stay empty for the player's vehicles. Around them: a wall of tools in order, a red tool trolley, a tyre rack with real tread, helmets on a lit shelf, a glass desk with a laptop, racing suits, engine on a stand, floor with a thin light line that leads to each turntable, a lift door with real panels in place of the white bars.
5. **Library.** The best room. A rolling ladder with a rail, a desk with lamp, papers, pen, stamp and an open map of the coast, a chess table with two chairs, a globe with a frame, a reading chair with a foot rest and a small table, framed letters, a fireplace or a model ship in a glass box, some books lying or leaning.
6. **Music studio.** The dance floor shines, the rest disappears. Acoustic foam in a pattern, a mixing desk with faders, two monitors, a microphone in front of a round screen, gold records, guitars on the wall, cables on the stage, light stands, a sofa with cushions, a small fridge, a neon sign "SHERU SOUND".
7. **Game room.** Arcade cabinets with side pictures, a marquee, buttons and coin door, each one different. Screens from G90. A snack counter, bean bags, a dart board (soft), table football, a shelf with game boxes, a cue rack, a lamp row over the pool table, LED lines along the ceiling, a rug under the sofas.

### G94 | The family's own rooms: Sherini, Chhota Sheru, dressing | from the owner | NEW
Needs: G90.
1. **Sherini.** A large brown floor around a small bed. The bed as in G91, a canopy or soft panels on the wall, the wardrobe with mirror doors and curved handles, one door a bit open with dresses, the make-up table full of life (brushes, bottles, jewels on a stand, a photo), a sitting corner with a tea table, a shelf with shoes and bags, a full mirror, flowers, thin curtains, fairy lights around the window, a yoga mat.
2. **Chhota Sheru.** Blue walls with nothing on them. A painted wall (hills, sun, a small lion on a bike), glowing stars on the ceiling, a tent with a lamp, a desk with drawings, crayons and homework, a toy box that overflows, a football and a cricket bat, a train on rails, a height chart, posters, a basketball hoop, a school bag, clothes on the floor beside the basket. The road rug from G90.
3. **Dressing** (3.75 x 6.3 m after the bathroom of G91). One wardrobe and an island on a white floor. Wardrobes on two walls with lit rods, suits with collars and buttons, folded shirts, a glass drawer with watches and rings, ties, sunglasses, hats, shoe wall with light, a three-part mirror on a small stage, a pouffe, a long rug, a steamer, a laundry basket, a trunk.

**Done when, for each of G91 to G94**
- Both scripts run without an error, and the counts are within the table.
- check_inside_walk.py prints PASS for all rooms (20 with the bathroom).
- You looked at every view of look_villa.py, four more from eye height (1.7 m) in each room, and one close look (1 m) at each main piece of furniture, next to the old picture. Nothing floats, cuts through, flickers or looks like a plain box.
- Before and after pictures at the same camera are in Docs/Art/villa/.
- Push room by room as soon as one is finished. After each task set it to CHECK and add a line to C90 in CLAUDE_TASKS.md.

### G105 | They save the boss from the police | from the owner | NEW
Needs: G84 and G102, and the stand-in clips are enough. The owner, 2026-12-24: when the police chase us, "the bodyguards will try to save us, and we have to escape".
1. `GuardRescue.cs` in Scripts/Guards: decides who helps where. Everything in "Saving the boss" in Docs/guards.md and "When the bodyguards help" in Docs/street.md, on foot and with the car. All numbers in one table at the top of the file.
2. More clips in Art/Animations/guards, made with two gorilla rigs in the scene so that hands really touch:
| Clip | Length | Loop | What |
|---|---|---|---|
| block | 2 s | yes | Arms wide, knees bent, small steps from side to side, like a goalkeeper |
| grab | 0.6 s | no | From behind, both arms around the officer's middle. Contact in events as `touch N` |
| hold | 2 s | yes | Holds him 15 cm above the ground, leans back, turns his face away from the kicking |
| carry | 32 frames | yes | The same, walking 1.2 m/s |
| put_down | 1.2 s | no | Puts him down, straightens his cap, open palms: sorry |
And in Art/Animations/police: `held` (2 s, loop, legs kick, arms wave) and `put_down` (1.2 s), in step with the guard's clips.
Until they are there: fight_idle with open arms for block, and the officer stands and scolds.
3. Lines escort_009 and escort_017 to escort_021 from guard_lines.csv.
4. Test 8, and a 90 second video of an escape on foot and one by car.
Done when: test 8 is all PASS, it is funny and never brutal, and after ten chases you feel that they helped you but that you got away yourself.

### G127 | Light for the villa's rooms, and the finished rooms into the game | from the owner | NEW
The owner, 2026-12-24: all tasks go to you, Claude only checks. So you also make the baked light of the rooms and export them.
**Now:** 17 of 19 rooms have their light picture on main and are clean. Missing are `game_room` and `chhota_room` (these two show plain lamp light until then). `trophy_hall` has one with a few specks. Do these three when you change the rooms in G92 to G94, not before. The others stay valid until their room changes or, for the five rooms named below, until the next export.

**How.** One DIR for each kit, outside the repository, with 4 processor cores about 5 to 9 minutes for a room, two rooms side by side:
```
python Tools/build_mansion_inside.py --wing DIR                    (wing: python Tools/build_mansion_wing.py DIR2)
python Tools/build_villa.py 1 EXT DIR DIR2                         (the house around the rooms, for the shade of its roofs)
python Tools/bake_inside_light.py DIR --glb                        (makes UVLight and the .glb)
OUTSIDE=EXT/mansion_lod1.blend SAMPLES=50 THREADS=2 python Tools/bake_inside_light.py DIR game_room chhota_room
```
- In PowerShell set the three values first: `$env:OUTSIDE="..."; $env:SAMPLES="50"; $env:THREADS="2"`.
- 50 samples for normal rooms, 90 for dark ones (cinema, showroom, game_room, music_studio). With 20 the walls get patches.
- Every change to a room's shape moves its light map. A light picture only fits the `.glb` that came from the same `--glb` run. So bake a room again after its last change, not after each small step.
- All rooms of a kit are in one file. The light map of a room that did not change comes out the same again, so its old picture still fits. **Five rooms are different:** hall, throne, cinema, music_studio and trophy_hall got their light map by hand from an older version. A new `--glb` run gives them a new map, so they need new light in the first export you make, even if you did not touch them.

**Small things (`detail_ROOM`)** are new and nothing knows them yet. You may change these files for it: `Tools/bake_inside_light.py` (their light as `light_detail_ROOM.png`, 512 pixels), `Tools/to_unity.py`, `Game/Assets/Scripts/Rooms.cs` and the method `Inside` in `Game/Assets/Editor/SceneBuilder.cs` (draw them only when Sheru is in that room or closer than 12 m, never on Low from outside, and give them their light), the materials `villa_pictures`, `villa_rugs` and `bath_frost`, and the three bathroom doors as SwingDoor. The rooms of the garage, café and house must work as before.

**Into the game:** copy the `.glb`, `.json` and `light_*.png` to Art/Kits/mansion_inside and Art/Kits/mansion_wing, run `python Tools/to_unity.py mansion_inside mansion_wing` together with G120, and update the triangle table in both README files. Code on the branch `chatgpt/villa-rooms`.

**Done when**
1. For each room there is a picture with only the baked light (texture colour x light, no lamps), next to the look_villa.py picture, in `Docs/Art/villa/light/`. There are no patches, no black floors, no black stripes at edges and no bright specks. A black floor means that two faces lie in the same plane. A black pattern on a chair or lamp means that its faces point inwards.
2. check_inside_walk.py prints PASS.
3. In your Unity copy all rooms have their light by day and by night, and the triangle counts on the plaza and in the hall are in the checking task C90.

### Rules for G130 to G136 | money in rupees, and life in the café | from the owner | NEW
The owner, 2026-12-24, with the full story at 12:05 UTC, which replaces the earlier one with waiters: two people work in the café, a receptionist at the register and a chef in the kitchen. Sheru sits down, she runs to him very fast and excited and asks in Telugu what he needs. The player chooses from 10 things, as many as he likes, in a menu in the style of a modern open-world game. She runs to the kitchen and shouts "Sheru Bhai is here!", the chef cannot believe it, and it is ready in 30 seconds, on a plate or tray that fits the size of the order. Sheru really eats and drinks it. She asks for the bill, he pays, she asks for a tip, he gives 1 crore. When he goes outside, 10 news vans drift in, and 30 people with cameras and microphones crowd around him and praise him, while he stays calm. He has a bank account with 10 trillion rupees, written the Indian way, in crores.
- "Rules for game code" and the quality bar count here too. G130 is on the branch `chatgpt/money`, G133 to G136 on `chatgpt/cafe-service`. Models, clips and pictures (G131, G132) go to main as before.
- Your places for the café: `Game/Assets/Scripts/Cafe`, `Game/Assets/Editor/Cafe`, `Game/Assets/Resources/Cafe` and `Tools/cafe`. You may also add to your own `Scripts/Rest`.
- What people say is Telugu and comes only from `Dialogue/Telugu/cafe_lines.csv`. Menus, buttons and the bank are English.

### G130 | Rupees, and Sheru's bank account | from the owner | CHECK
[Windows player checks](Docs/Art/money/640/report.txt) passed 47/47 at each size on chatgpt/money. [Bank at 640](Docs/Art/money/640/bank.png) and [bank at 1600](Docs/Art/money/1600/bank.png). C200 is ready.
Needs: nothing. It is small, and later tasks use it. Branch `chatgpt/money`.
You may change: `Game.cs`, `Hud.cs`, `PhoneScreen.cs`, `Quests.cs`, `QuestBook.cs`, `RepairBay.cs`, `Texts.cs`, `Sheru.uss`, `Docs/cheat-codes.md` (lines 801 to 804). New: `Scripts/Money.cs` and an icon `app_bank`.

1. **One account, no purse.** `Game.Rupees` is a `long`. Everything he earns or spends goes in and out of the bank. Coins are gone from every word on the screen.
2. **The start:** 10 trillion rupees = `10_000_000_000_000` = ₹10,00,000 crore.
3. **Old coins:** 1 coin = ₹1,00,000 (1 lakh). So quests pay ₹3 crore to ₹25 crore. In `QuestBook` rename `coins` to `rupees` (long) and write the new amounts there. Playing a quest again still pays a quarter.
4. **Saving:** PlayerPrefs has no long, so save the balance as text in `"rupees"` with the invariant culture. If that key is missing or cannot be read: start amount plus the old `"coins"` (500 if missing) x 1 lakh, once. Never write or delete `"coins"`, because older versions on the owner's PC use the same saved game. The balance stays between 0 and 10^17, and nothing may overflow.
5. **Two methods in Game** replace `AddCoins`, and no `AddCoins` is left:
   - `void Earn(long rupees, string what)`
   - `long Pay(long rupees, string what)` takes at most what he has and returns what was really paid.
   `what` is a short English line for the bank, such as "Quest: Crown hunt" or "Garage: repair". The event is `MoneyChanged(long balance, long change)`. Negative amounts are an error in the log and do nothing.
6. **Writing money**, only in `Money.cs`, never with the phone's own language settings:
   | Method | Example |
   |---|---|
   | `Money.Full(long)`, Indian commas: the last three digits, then pairs | 10000000000000 is `₹1,00,00,00,00,00,000`, 125000 is `₹1,25,000` |
   | `Money.Short(long)`: from 1 crore in crore, from 1 lakh in lakh, below that in full, at most 2 decimals, cut and not rounded up, no zeros at the end | `₹10,00,000 crore`, `₹3 crore`, `₹1.5 crore`, `₹50 lakh`, `₹60` |
   Below zero gets `−` in front of ₹. **The menu font Barlow Condensed has no ₹**, and Anek Telugu has one. So give the money labels a font fallback to Anek Telugu, or draw ₹ in a label of its own. Look at it in a built game: no empty box, and the same height as the digits.
7. **On the screen:** where the coins were stands `Money.Short`. A payment of ₹60 cannot be seen in ₹10,00,000 crore, so every change also shows beside it for 2 seconds: `+₹3 crore` in green, `−₹60` in white. Several in one second are added up. `Hud.shownCoins` is a float and cannot hold this number: count in `double` or `long`, over 0.6 s, and end on the exact balance. No text is built in frames in which nothing changes. The line keeps its place and must fit at 640 x 360 with the speed beside it.
8. **Repair** in the phone and in the repair bay: ₹10 lakh for each point the old formula gave as 10 coins, so at most ₹3 crore. The quest list, the messages and the banner at the end of a quest use `Money.Short`.
9. **The Bank app**, a new tile on the phone, in the look of the other apps. Name: `Sheru Bank`, our own sign, no real bank and no real payment brand.
   - At the top: "Sheru Bhai", an account number `•••• 7437`, the balance large in short form, and the full number small below it, without a line break in the middle.
   - Below: the last 30 movements, newest first: what, the amount in green with + or in white with −, and "Today", "Yesterday" or the date. Saved in PlayerPrefs `"bank"`, and a broken or missing entry gives an empty list, never an error.
   - When the list is empty: "No payments yet".
   - No PIN, no sending to other people, no loans, no buying with real money.
10. **Cheats:** 801 "Add ₹100 crore". In the document also 802 "Add ₹1,000 crore", 803 "Add ₹10,000 crore" and 804 "Unlimited money", which stay "later".
11. **Test:** `Scripts/MoneyTest.cs`, only with `SheruBhai.exe -moneytest FOLDER`, like MotionTest.cs. It puts back the player's own saved values at the end, also after a fault. It checks: both ways of writing with 0, 60, 99,999, 1 lakh, 1,49,99,999, 1 crore, 10 trillion and 10^17; a new game; an old save with 500 and with 12,345 coins; loading twice adds nothing twice; `"coins"` is unchanged; earning and paying up to the limits; more to pay than he has; and a phone set to German, Hindi and Arabic.

Done when: the test is all PASS, a search for "coin" in the scripts finds only the reading of the old save, pictures of the screen, the bank, a quest reward and a repair at 1600 x 720 and 640 x 360 are in `Docs/Art/money/`, and C200 is filled in.

### G131 | Café people and food: pictures, models, textures | from the owner | WORKING
Owner update for G131 and G136. The owner makes the people in Tripo from [seven front views](Incoming/character_pictures.zip). Use stand-ins until the models arrive in Incoming/Models. The current host and chef are temporary. Retopologize the supplied models to under 30,000 triangles up close, make lighter versions for group scenes, bake details and rig on the shared skeleton. Keep the scene budgets and check planted feet and clearance in motion.
Needs: G62 on CHECK. Same way as G25 and G85: picture first, then model, UVs, textures. All original, grown-ups, animal people like the rest of the cast.
1. **The two people of the café**, each at most 9,000 / 3,000 / 700 triangles, one 1024 texture set and one material each, with a head that can talk (see the note for G24b). The camera comes close to both:
   | Name | Who |
   |---|---|
   | `cafe_host` | The receptionist. Civet woman, about 28, bright eyes, quick, bubbling over with joy. Teal kurti with a coral border, short cream apron, narrow trousers, flat shoes to run in, a flower behind one ear, name badge without a readable name. 1.65 m |
   | `cafe_chef` | Red panda man, about 50, round and strong, proud of his food. White chef's jacket with rolled sleeves, low cream cap that leaves the ears free, checked trousers, a used apron. 1.70 m |
2. **Two guests first from G85:** make `town_uncle` and `town_girl` now, exactly as G85 says. They sit here as guests, and G85 then has two fewer to do. If the owner's own people are in `Incoming/Models/people`, use those.
3. **Skeleton:** put all four on the shared skeleton yourself, the way G55 describes, with its traps and its test pictures. Lungi, apron and kurti must allow sitting on a 0.50 m seat and a 60 cm step.
4. **Food**, `Art/Models/cafe_food/`, one model each, origin in the middle of the bottom, at most 450 triangles each, together one 1024 set and one material. It must make people hungry: golden edges, steam holes, wet shine on chutney, no plain discs. These are 10 of the 12 things on the board in the café, with the prices of the board:
   | Id | On the menu | Price | Looks like |
   |---|---|---|---|
   | `chai` | Masala chai | ₹20 | Small ribbed glass, foam, cinnamon stick |
   | `coffee` | Filter coffee | ₹30 | Steel tumbler in its deep saucer, thick foam |
   | `cold_coffee` | Cold coffee | ₹60 | Tall glass, ice, cream |
   | `samosa` | Samosa | ₹15 | Two on a plate with green and brown chutney |
   | `dosa` | Masala dosa | ₹50 | Long golden roll on a banana leaf, three chutneys, sambar |
   | `vada` | Vada | ₹20 | Two, with a bowl of sambar |
   | `pakora` | Pakora | ₹40 | A heap in a paper cone holder |
   | `laddu` | Laddu | ₹15 | Three on a small brass plate |
   | `jalebi` | Jalebi | ₹20 | Orange spirals, shiny with syrup |
   | `kaju_katli` | Kaju katli | ₹40 | Six diamonds with silver leaf |
   Each also as eaten: `NAME_empty`, the plate or glass with a few crumbs. And a picture of each for the menu, 256 x 256 with a see-through background, `Art/UI/cafe/food_<id>.png`, made from the finished model in one light.
5. **Things for hands**, in the same set, at most 250 triangles each. To serve: `plate_small` (0.22 m, for 1 thing), `tray_medium` (0.34 m, for 2 or 3), `tray_large` (0.46 m, for 4 to 6) and `tray_feast` (0.60 m with two handles, for 7 to 10), wood and brass. For work: `order_pad`, `bill_folder`, `pan`, `ladle`, `knife_kitchen` (only for the board, never in a hand that points at anybody), `cloth`, `milk_jug`.
Done when: all are in the project through `Tools/to_unity.py`, the review pictures show each person from four sides and all food together at 1.2 m, and C201 is filled in. Push `cafe_host` first.

### G132 | Clips for the café | from the owner | WORKING
First six clips on stand-ins. [Timing and events](Art/Animations/cafe/clips.csv) and [three views per frame](Art/Animations/cafe/review). See C202 for checks and outstanding work.
Needs: G131's host on the skeleton, and G95. "Rules for every clip in G48 and G49" count here. Look at every frame.
**Café people**, `Art/Animations/cafe/cafe_<clip>.fbx` with its own clips.csv. The first part made on `cafe_host`, the second on `cafe_chef`, both checked on both. Blocks in Blender: worktop 0.90 m high, its edge 0.25 m in front of the origin. Table 0.75 m high.
| Clip, host | Length | Loop | What |
|---|---|---|---|
| idle, register | 4 s | yes | Behind the register: sorts coins, types, looks up at the door |
| walk, walk_tray | 32 frames | yes | 1.4 m/s, light quick steps, with and without a tray |
| spot_boss | 1.2 s | no | Sees Sheru sit: freezes, eyes wide, both hands to the cheeks, a small jump on the spot, and off she goes |
| sprint | 18 frames | yes | 4.5 m/s, very fast and full of joy: leans forward, arms pump, apron and hair fly. Quick, never clumsy or a catwalk |
| skid_stop | 0.8 s | no | Slides 0.6 m on both feet into the stop, catches her balance, stands straight, smooths the apron. Event `stand N` |
| namaste | 1.4 s | no | Hands together, deep bow, out of breath, beaming |
| ask_order | 4 s | yes | Leans in, pad and pen ready, bounces on her toes |
| shout_door | 1.6 s | no | One hand on the door frame or hatch, the other waves, whole body behind the shout |
| hop_wait | 3 s | yes | Hops from foot to foot at the hatch, claps softly, looks back at Sheru |
| whisper | 3 s | yes | Bent to the chef, hand beside the mouth, giggles. The chef has `whisper_back` of the same length |
| sprint_tray_one, sprint_tray_two | 18 frames | yes | 4.5 m/s, small plate or medium tray on one hand, large trays with both. The legs fly and the tray stays calm: at most 2 cm up and down, 3 degrees tilt |
| serve_one, serve_two | 1.6 s | no | Sets plate or tray on the table from the side, never over his head, event `put N`, then shows it off with open hands |
| bill | 2 s | no | Opens the folder with a small bow |
| ask_tip | 2.5 s | no | Looks left and right, draws a circle with one toe, shy smile |
| tip_shock | 3.5 s | no | Stares at her phone, counts zeros with one finger, knees give way, both hands on the head, jump of joy |
| wipe_table | 4 s | yes | Circles with the cloth, the body goes along |

| Clip, chef | Length | Loop | What |
|---|---|---|---|
| idle, walk | 4 s, 32 frames | yes | Heavy and content |
| no_way | 2.4 s | no | Turns round, drops the ladle into the pot, both hands to the cap: "are you kidding me?", then rolls up his sleeves |
| cook_stir, cook_pan, cook_dosa, cook_chop | 3 to 4 s | yes | Stirs the pot; shakes the pan and throws the food up 20 cm; spreads the batter in circles and turns the dosa; cuts vegetables with the finger tips drawn back |
| chai_pour | 3 s | yes | Pours chai from high up, 0.8 m between jug and glass, and does not look at it |
| plate_up | 1.5 s | no | Puts food on the tray with a last pinch of herbs, like an artist |
| cook_bell | 1 s | no | Hits the bell with the flat hand, event `ding N`, and points at the food |
| wash_up | 4 s | yes | Washes a plate, holds it against the light, puts it in the rack |

**Sheru**, `Art/Animations/sheru_<clip>.fbx`, all from and to frame 0 of sit_idle, seat rules of G95, table edge 0.40 m in front of S. The left hand stays free in all of sit_eat and sit_drink, because on some seats the game puts the plate into it:
| Clip | Length | What |
|---|---|---|
| sit_menu | 4 s, loop | Leans back, one hand strokes the beard, looks over what there is, in no hurry |
| sit_order | 1.5 s | One small nod and two fingers: bring it |
| sit_wait | 4 s, loop | Drums his fingers on the table, looks at the kitchen |
| sit_eat_pick, sit_eat_bread, sit_eat_sweet | 3 s each | Three ways to eat with the right hand: samosa, vada and pakora dipped and bitten; dosa torn off and dipped; laddu, jalebi and kaju katli in one bite with closed eyes. Chews and enjoys it. The hand stops 3 cm in front of the mouth, events `take N`, `bite N` |
| sit_drink_hot, sit_drink_cold | 3 s each | Blows, sips from glass or tumbler, a deep breath of pleasure; or a long drink from the tall glass and foam wiped from the beard. Events `take N`, `sip N`, `back N` |
| sit_pay | 2.5 s | Phone out, one proud tap, puts it away without looking at the screen, event `pay N` |
**Guests** (on town_uncle, checked on town_girl), `Art/Animations/people`: sit_idle, sit_eat, sit_drink, sit_talk, and sit_look (turns to Sheru, mouth hand, nudges the other one), 3 to 4 s each, loops.
Things in hands never go through fingers, table or body. A pose at 98 percent is not finished here, because the camera is 3 m away.
Done when: frame sheets from three sides are in the review folders, and C202 is filled in. Push sprint, skid_stop, sprint_tray_one, serve_one, no_way and cook_pan first.

### G133 | The café works: receptionist, chef and guests | from the owner | WORKING
Needs: G130 merged, G62 merged and exported. Read `Docs/cafe.md` first, all of it: files, places, numbers. Until the models and clips of G131 and G132 are there, use the gorilla with `_Tint` and the nearest clip that exists.
1. `CafePart.cs`, the walking grid, `Cafe.cs`, `Worker.cs`: the receptionist and the chef do real work the whole day, as in "The day in the café".
2. `Guest.cs`: guests sit, order, get their food, eat, pay. No guest ever takes the last free seat Sheru could use in the tea room.
3. Everybody greets Sheru once when he comes in, and works a little faster while he is there.
4. `CafeTest.cs` with tests 1 to 3.
Done when: tests 1 to 3 are all PASS, and a 60 second video, half from a table and half in the kitchen, looks like a busy café. Watch it without sound: can you say at each moment what each person is doing? If not, go on.

### G134 | Sheru orders, and she runs | from the owner | WORKING
Seated menu art and interactive preview are in [Art/UI/cafe/selection](Art/UI/cafe/selection). [Screens and controls](Docs/Art/cafe_life/selection/README.md). The owner wants all ten choices visibly numbered 1 through 10. Keep the seat and order integration in G134.
Needs: G133, and G96 and G98 merged.
1. He sits down with E. The receptionist runs to him, asks what he needs, the player picks from 10 things, she runs to the kitchen, shouts, the chef cooks, she runs back with a plate or tray of the right size. It stands on his table **at most 30 seconds after ORDER**. Every step with its times is in "Sheru's order" in Docs/cafe.md.
2. `CafeMenu.cs`: the big menu. Paint it first with your image tool, three different ideas, take the best, then build it. Save the ideas in `Docs/Art/cafe_life/menu/`.
3. He eats and drinks exactly what was chosen, each thing with its own clip, then the bill, then the tip of ₹1 crore. Money only through `Game.Pay`.
4. Tests 4 to 7.
Done when: tests 4 to 7 are all PASS, and a video of the whole visit at a booth, at a chair and on the veranda, with the touch buttons at 1600 x 720, makes somebody smile who sees it for the first time.

### G135 | The café, everything together | from the owner | NEW
Needs: G131 to G134 and G136. All stand-ins out. Run all tests on Low, Medium and High. Then play 15 minutes: order ten times on ten seats, walk away in the middle, open the phone, stand in the way, bring the bodyguards if G100 is in, hit the receptionist, drive a bike to the door, come at night and in rain. Write down everything that looked wrong or took too long, and repair it. Give triangles, draw calls, memory and time.
Done when: every line of the list in Docs/cafe.md is true, one video of a full visit is in `Docs/Art/cafe_life/`, and C205 is filled in.

### G136 | Cutscene: three news vans | from the owner | WORKING
The latest request sets the count to three vans with three people each. This supersedes the original ten-van plan. [Telugu dialogue and English meanings](Docs/Art/cafe_news/dialogue.md).

[Eight Tripo rigs and motion checks](Docs/Art/cafe_news/README.md). Fourteen press clips and six pieces of field equipment are ready for review. [Full visit and 16 interview shots](Docs/Art/cafe_life/cafe_visit.mp4) and [sofa motion](Docs/Art/cafe_life/cafe_sofa.mp4) recorded in Unity. [Shot timings and counters](Docs/Art/cafe_news/shots.csv). Full interruption, traffic and weather coverage remains open.
Needs: G134. Do it before G135. The owner, revised request: 3 vans "really cool fastly drifts and come", 3 people in each, one of them with a camera, "crowded", "like in movies", they set up, Sheru goes outside, they praise the 1 crore tip and ask questions, and he is nonchalant and has aura. "I need the cutscene need to be very good." The whole scene with every shot is in **Docs/cafe_news.md**. Read it first.
1. **Draw it first:** a storyboard with one picture for each shot in `Docs/Art/cafe_news/board/`, painted over real pictures of the café and the road from the game. Change what does not work there, before you build.
2. **Models:** `news_van` (6,000 / 1,500 / 300 triangles, own design, dish on the roof, sliding door as its own object, `NEWS` and a sign that you invent, never a real station; dye picture for five colours), `news_reporter` (hornbill woman, 35, blazer, 1.68 m), `news_camera` (buffalo calf man, 30, headphones, vest, 1.80 m), `news_sound` (heron man, 40, long and thin, cap, 1.85 m), each 7,000 / 2,500 / 500 and with a head that can talk and a dye picture, so 30 people do not look like three, and camera, tripod, microphone, sound pole, lamp on a stand, cable roll (one set, at most 400 each).
3. **Clips** as listed in the document.
4. **Code:** `Scripts/Cafe/NewsScene.cs`, `NewsVans.cs`, `CutCamera.cs`, and `Resources/Cafe/news.json` with places and shots.
5. Tests 8 to 10.
Done when: the tests are all PASS, the film runs at 30 pictures a second on Low, and you have watched it 10 times on a big screen and once on a 640 x 360 window, written down the three weakest moments and repaired them, twice. C206 is filled in.

### G95 to G99 | Sitting and sleeping: E at a chair, a sofa or a bed | from the owner | NEW
The owner, 2026-12-24: go to a chair or a bed, press E, and Sheru sits down, lies down, sleeps, "all of that stuff". You make the clips and the code, Claude checks and puts it in the build. Do the steps in order: G95 clips for sitting, G96 the code, G97 lying and sleeping, G98 seats at tables, G99 a last look. After G96 the game already has something to show.

**Who sits:** a big, heavy lion boss in a suit. He takes his time, he owns the chair, and the cushion feels his weight. Never a dainty lady, never a robot that folds.

**Where the seats are.** The rooms already hold 157 places in the kit files (`"places"` in Art/Kits/mansion, mansion_inside, mansion_wing, garage, cafe and house, kinds `sit`, `sleep` and `throne`). `at` is a point S on top of the seat, `yaw` is the way he looks. Unity metres, y up. Do not type places by hand, because the rooms still change.

**No exceptions.** The owner, 2026-12-24, 10:44 UTC: "make every chair or bed or anything ... can sit". Every chair, sofa, stool, bench, bed, lounger, swing, cushion and mat in the game must work, in the villa, cafe, garage, house and garden, and later in the city. A seat without a button is a fault. G96 and G98 say how he gets in, G109 repairs the furniture, G99 proves it for every seat.

**One rule for all seats.** The clips are made for a seat 0.50 m high with S 0.48 m behind his origin. He stands at S + 0.48 m forward with his back to the seat, and that point is his origin in all sitting clips. Real seats are 0.28 to 0.78 m high, and the code moves his hips up or down for that (see G96). Do not make a clip for each height.

**What you may change:** new files in `Game/Assets/Scripts/Rest/`, `Game/Assets/Editor/Rest/` and `Tools/rest/`, clips in `Art/Animations`, and two icons, `Art/Icons/solid/hud_sit.png` and `hud_sleep.png` (G35 style; Claude copies them into the game, and until then the button shows words). Nothing else in Game. Furniture is not yours in this task. Read "Rules for game code" first. Code on the branch `chatgpt/rest`.

### G95 | Clips for sitting | from the owner | CHECK
Same rig and 30 fps, `Art/Animations/sheru_<clip>.fbx`, exported with Tools/export_clip.py, a line for each in clips.csv.
Put these blocks into Blender while you work (Sheru faces -Y there): a sofa 0.50 m high whose front edge is 0.06 m behind his origin, with a back rest from 0.50 to 0.90 m high that begins 0.64 m behind his origin at the bottom and 0.74 m at the top, and arms 0.62 m high, 0.36 m to each side. A chair is the same, but its front edge is 0.18 m behind the origin and its back rest begins 0.73 m behind it.

| Clip | Length | Loop | What he does |
|---|---|---|---|
| `sit_down` | 1.3 s | no | Frame 0 is frame 0 of idle. Both feet stay planted. A short look over his shoulder, he hitches up his trousers with both hands, bends hips and knees with the chest forward over the feet, and lets the last 10 cm drop. Body and mane settle for 6 frames. The last frame is frame 0 of sit_idle. |
| `sit_idle` | 4.0 s | yes | Upright, knees 45 to 55 cm apart, feet flat under the knees, forearms on the thighs, hands loose. Slow breath, one small look to each side. |
| `sit_relaxed` | 5.0 s | yes | The boss on his sofa: he leans back 15 degrees, right ankle on the left knee, one arm along the top of the back rest (0.40 m above the seat), the other hand on the thigh. The upper foot bobs a little. |
| `throne_idle` | 5.0 s | yes | King: straight back, chin up, both forearms on arm rests 0.31 m above the seat and 0.59 m to each side, knees wide. He taps two fingers once. |
| `sit_nod` | 5.0 s | yes | He falls asleep sitting: the head sinks slowly, jerks up, and sinks again. Head and neck together at most 30 degrees, Head alone at most 20. |
| `sit_get_up` | 1.1 s | no | From sit_idle: hands on the knees, chest over the feet, he pushes up and pulls his jacket straight. Feet planted. Ends in frame 0 of idle. |

- Hips travel in sit_down and sit_get_up: at the end of sit_down the lowest point of his seat is 0.48 to 0.49 m high and over S. The coat, thighs and hands do not go more than 2 cm into the blocks in any frame.
- Planted feet do not move at all. The knees stay over the feet and never fall inwards. Thighs do not go through each other or the belly.
- In events write the frame where he touches the seat, such as `touch 24`, and in sit_get_up where he leaves it, `free 12`.
- The face belongs to the game. Do not key it.
Look at every frame from the front, the side and behind with the blocks in the picture. A passed number is not enough: the first walk passed, and the owner still disliked it.
Done when: loops close to 0 mm, first and last frames match as written, a frame sheet with the sofa from three sides is in Art/Animations/review for each clip, and C95 has a line that the clips are ready.

### G96 | Press E and sit: the code | from the owner | CHECK
Needs: G95. The connections are on main. They compile, but have not run in Unity, so write in C96 if one does not do what it says here.
- `Player.Rest` (a `Func<bool>`): Player calls it in every Update when he is on foot, dry and not getting into a car. While it returns true, Player does nothing itself and throws away all other key presses after your method, so take the ones you need inside it: kick (E), jump, roar. `Player.Resting` and the event `Player.Moved` (he was teleported).
- `FollowCamera.Own` (a `Shot?` with at on the ground, height, distance; it glides there and back by itself in half a second), `Hud.HideWalk` (hides all walk buttons, also USE and TALK), `Game.SetTimeOfDay(mood)`, and in the editor `SceneBuilder.Places()` with building, name, kind, at and yaw of every place in the world.

**Files**
1. `Editor/Rest/RestPart.cs`, a `MapPart` that builds nothing. In `Connect(game)` it adds `Resting` to the player and `RestFit` to `player.model`, and gives `Resting` the list of seats. Take the kinds sit, sleep, throne and floor (`music_drums` too: he sits behind the drums). Leave out only a seat closer than 0.35 m to one that is already in the list. Save for each seat: S, yaw, kind, floor height (a ray down from S + 0.48 m forward and 0.3 m up, which only counts if the floor is 0.2 to 0.9 m below S), and type: `throne`, `lounger` (name contains lounger or cafe_sun), `bed`, `stool` (more than 0.68 m high), `floor` (kind floor, or less than 0.28 m high) or `seat`. Two public methods, `Resting.Add(Seat)` and `Resting.Remove(Seat)`, for seats that come and go with the city's pieces. Search only near ones, for example with a grid of 8 m, because there will be thousands.
2. `Scripts/Rest/Seat.cs`: the plain data, `[System.Serializable]`.
3. `Scripts/Rest/Resting.cs`: the steps below. It sets `player.Rest = Tick` in Start.
4. `Scripts/Rest/RestFit.cs`, made from `BodyFit`: fits his body to the height of the seat. (`SeatFit` is the name for the car passenger in G101.)
5. `Scripts/Rest/RestScreen.cs`: buttons and the dark screen.

**For the café (G134).** Resting also has `public static Resting Now`, `Seat At` (null when he does not sit) and `bool Do(string clip, float seconds)`. Do plays a seated clip in place of sit_idle and goes back to it. It returns false when he does not sit in sit_idle or sit_relaxed, or lies down. Every way out goes through the one method that lets him get up, and that also ends a running Do. While an order is on, sit_nod does not come.

**Finding a seat.** Five times a second, from the seats within 1.5 m of him and at most 0.6 m above or below his feet + 0.5 m, take the one most in front of him. Only when: Size is 0.9 to 1.1, he is on the ground, `Nearby` and `NearDoor` are null, `Fight.Target` is null and he is not dizzy. The seat is free when a capsule (radius 0.24, from 0.35 to 1.5 m above the floor) at S + 0.75 m forward touches no collider except his own, and a line at 1.0 m height from him to that point is clear, so he never sits down through a wall. When this fails, the ways of G97 and G98 follow, and then the last resort. No seat may stay without a button because of furniture.

**The last resort, for every seat.** Look for the nearest free capsule place around S, 0.5 to 1.6 m away in steps of 0.1 m and all around in steps of 15 degrees, with a clear line at 1.0 m height from him to it and from it to S, so never through a wall. He walks there, the controller goes off, and in 0.5 s he steps over to S + 0.48 m, or to S + 0.30 m when a table is in the way, and turns, while `sit_down` begins. Getting up is the same way back to the same place. It looks less good than the real ways, so G109 makes it rare. If even that finds nothing, the editor writes the seat's name as an error.

**The button.** Keyboard and gamepad: E is kick, so while a seat is offered and nobody fights, Tick takes `GameInput.TakeKick()` itself, and E sits down instead of kicking. Without a seat it leaves kick alone. Touch: a round button in `Hud.Now.Extra` at `At(-160, 348, 130).Key("E")` with hud_sit or hud_sleep. The door button uses the same spot and never shows at the same time, because of the rule above. Listen to `Hud.Now.Built`, because the screen can be made again.

**The steps**
| Step | What happens |
|---|---|
| Walk | He walks to S + 0.75 m forward with his CharacterController at 1.5 m/s (`clips.Move`), then turns his back to the seat in at most 0.35 s. More than 2.5 s, or the stick pushed beyond 0.5: he stops and is free again. |
| Sit down | Switch the CharacterController off. In 0.25 s he glides back to S + 0.48 m, facing yaw, feet on the floor height, with `clips.Move` so that it reads as a step. Then `sit_down`. |
| Sit | `sit_idle`, after 6 s `sit_relaxed` (on the throne `throne_idle` at once, on a stool always sit_idle), after 60 s without any touch `sit_nod`. Blend 0.4 s. He heals 12 a second. Roar works and leaves him seated. The phone works. |
| Get up | E, jump or the stick beyond 0.5. `sit_get_up`, then the CharacterController on again at S + 0.48 m. If something stands there now (test with the capsule), use the 0.75 m point, then 0.6 m left or right of the seat. |

He gets up at once, without the clip, when `Moved` fires, his health drops, or a fighter comes closer than 4 m. Every way out must leave the controller on, `Own` null, `HideWalk` false and the model's local rotation zero. Write one method `Leave()` for all of them.

**RestFit.** `lift` = S.y - floor - 0.50. Give the hips `lift * w` upwards, where w is 0 standing and 1 seated: while sit_down and sit_get_up play, take it from the height of the Hips bone in the clip (0.985 m is 0, sit_idle's height is 1), otherwise 1. Remember both feet before you move the hips, then bring them back with `Bend(UpperLeg, LowerLeg, Foot, ...)`, knees forward, and give each foot its old rotation. On a stool the feet go up 0.25 m onto the foot ring, also with w. Three traps:
- Order: RestFit poses before HandHold (`[DefaultExecutionOrder(-60)]`), because the phone hand hangs on the body. But then its undo must come after HandHold's. So override `Update()` with nothing, and call your own `Restore()` (it calls PutBack) at the start of Tick, before anything else, in every frame.
- Do not use EaseIn, w already blends.
- With `Time.timeScale` 0 (phone open) nothing may drift: check that his hips stay at the same height for 100 frames.

**Camera.** Seated: at = S on the floor height, height 1.15, distance 3.2. Looking around stays free.
**Buttons while seated.** `HideWalk = true`. One button GET UP at `At(-163, 605, 182).Key("E")`. Phone, camera and menu stay. Roar is hidden with the walk buttons, but the R key works.
Done when: in your own Unity copy he sits down and gets up 20 times in a row on the big sofa, the throne, a cinema seat in the last row, a kitchen stool from the front if free, a lounger as a plain seat and the court bench, with no step in height at the end, and the walk test of G99 passes for these. Push the branch and fill in C96.

### G97 | Lie down and sleep | from the owner | NEW
Needs: G96 for the code part. The clips can come earlier.
He always sits down on the side of the bed or lounger first, facing away from it, with `sit_down`. Then the game turns him 90 degrees around S, so that his feet point to the foot end, while the clip lifts his legs and lays him back. So the clip itself does not turn: in it he always faces forward. It has to look right with a turn to the left and to the right.
Blocks for Blender: bed top 0.50 m high (the game lifts him to the real 0.70 to 0.75), its flat pillow 0.12 m high from 1.10 to 1.55 m behind his origin. Lounger: seat 0.50 m high, its back starts 0.88 m behind the origin and rises at 40 degrees.

| Clip | Length | Loop | What he does |
|---|---|---|---|
| `bed_lie_down` | 2.0 s | no | From sit_idle: one hand on the mattress behind him, he lifts both legs, swings them up and rolls down through the back, the head last. Ends in frame 0 of bed_sleep. The turn happens between the frames `turn 8` and `flat 34`, write them in events. |
| `bed_sleep` | 6.0 s | yes | On his back, pelvis over S, head on the pillow, one hand on the belly, the other arm beside him, feet falling outwards. Deep breath in belly and chest, 2 cm. A proud lion who sleeps very well. |
| `bed_wake_up` | 3.0 s | no | A big stretch with both arms, a yawn, he sits up and swings his legs out. Ends in frame 0 of sit_idle. Turn frames in events, as above. |
| `lounger_lie_down` | 1.6 s | no | From sit_idle: legs up, he leans back into the 40 degrees. Pelvis ends 0.25 m behind S. |
| `lounger_idle` | 6.0 s | yes | Hands behind the head, one knee up, the other leg long, slow breath. |
| `lounger_get_up` | 1.4 s | no | The way back to sit_idle. |

**Cushions and mats on the floor** (0 to 0.28 m high: `cafe_deck_mat_`, `house_carrom_`), on a block 0.10 m high: `floor_sit_down` (1.8 s, from idle: one knee, one hand down, then he settles cross-legged over S, heavy), `floor_idle` (5.0 s, loop: straight back, hands on the knees, slow breath), `floor_get_up` (1.6 s, ends in idle). RestFit only lifts the whole body to the mat's height.

The back of the mane is thick: let it rest on the pillow and not sink through it. No hand or foot goes into the bed more than 2 cm.

**Code.**
- Bed: kind `sleep`. The place is where his pelvis lies, and yaw points from the head to the feet. The two long sides are at right angles to yaw. Find the edge of the mattress on each side with a ray from outside, 1.2 m high above the floor going down in steps of 5 cm. Sit point: 0.30 m inside the edge, looking outwards. Use the side nearest to him that passes the capsule test. While he lies down, glide him from the sit point to the place, between the frames turn and flat.
- Lounger: the same, but the sit point is S itself, and yaw is the way he looks when he lies.
- `chhota_bed` and `house_kid_bed` are too short for him. He only sits on their edge.
- RestFit: w stays 1 and the feet are left to the clip from the frame `turn` on.
- **Sleeping in the game:** after bed_lie_down he sleeps 2.5 s, the screen goes dark in 1.0 s and stays dark for 0.8 s. In the dark: from Day to Sunset, from Sunset or Night to Day, with `Game.SetTimeOfDay`, full health, no rain. Light again in 1.0 s, then bed_wake_up, and he sits on the edge until the player moves him. A short line: `Hud.Now.Toast("Good morning, full health")` or `"Good evening, full health"`. Never a reward or a penalty for real time.
- The stick or E before the dark: he wakes up at once, and the time does not change. During the dark no key does anything, also not the phone.
- While a quest clock runs (`Game.Instance.Quests.Clock` is not empty) he does not sleep: `Toast("Finish the race first")`.
- Dark screen: a black element over the whole screen, also under the notch, so add it to `Hud.Now.Extra.panel.visualTree` and not to the safe layer. It must go away in `Leave()` and in `OnDestroy`.
- Camera: bed at = place, height 1.3, distance 3.4, start at the side of the bed he came from. Lounger height 1.0, distance 3.4.
Done when: he sleeps in the big bed from both sides, in Sherini's bed and on a pool lounger. Today the beds have too many pillows and only about 1.6 m of flat mattress. The villa and building tasks clear them (G63 and G90 to G94). Until then test on a plain block 2.1 m long.

### G98 | Seats at tables | from the owner | CHECK
Needs: G96. At cafe tables, booths, bars and dining tables the table is only 0.36 to 0.46 m in front of S, so nobody can stand there. He gets in from the side: he sits down sideways with `sit_down`, looking away from the table's middle line, and then turns 90 degrees on the seat with his legs under the table.
- Clip `seat_turn` (0.8 s, once, from and to frame 0 of sit_idle): he leans back a little, lifts both feet 12 cm and the knees with them, and puts them down again. The knees stay below 0.66 m, or they hit the table top at 0.71. The game turns him around S between the events `turn 4` and `down 20`.
- Only for seats without arms: `cafe_booth_`, `cafe_chair_`, `cafe_stool_`, `cafe_terrace_`, `cafe_umbrella_`, `garage_stool_`, `kitchen_stool_`, `house_dining_`, `house_desk`. All other seats need the free front, or the last resort of G96.
- When the front test fails, test left and right: a capsule at 0.60 m to the side of S. If that is not free, try 0.5 and 0.7 m. In a booth go on in steps of 0.1 m up to 1.6 m: there the open end is about 1.4 m away. Move the sit point along the seat until it is 0.30 m inside the open end, and he stays there. The line from him to the point he stands on must be clear, as in G96, so a free point behind a wall or another chair does not count.
- Benches (`cafe_bench_`) are one long seat along the wall with a table before each S. There he comes in through the gap between two tables: the front test at the nearest free point beside S (0.7 m today), and he sits down there facing forward. Then he slides to 0.45 m from S with a second clip, `seat_slide` (0.6 s, 0.25 m to his left, also played mirrored): hands on the seat, a small lift, over, down.
- Getting up is the same way back.
- **Make room first: DONE by Claude in the merge of G62.** What was asked: `python3 Tools/check_seats.py Art/Kits/cafe/cafe.json` shows for every seat how he gets in. Seats with arms and a table in front cannot be entered from the side, so move the furniture in Tools/build_cafe.py and Tools/town_finish.py, block and spot together:
  - `cafe_reading_0` and `_1`: the low table is 0.62 m in front of S. Make its top 0.40 m wide instead of 0.76 m and put its middle 1.25 m in front of the sofa seats, still between the two. Then both have a free front (0.34 m). The armchair passes already.
  - All 8 `cafe_veranda_` chairs: turn each about S toward the road, the `_a` chairs by +40 degrees of yaw and the `_b` chairs by -35 degrees. Then all 8 have a free front (at least 0.31 m), the table stands beside the knee within reach, and he looks at the street.
  - `cafe_stool_0` is squeezed between the counter, the post and the booth, and `cafe_chair_2_0` between the armchair and the next chair. Give each 0.10 to 0.25 m more room on one side.
  - Goal: no `none` among booth, chair, bench, stool, reading and veranda. The walk test must still pass.
Done when: check_seats.py shows no `none` for those six groups, he sits in a cafe booth, on a cafe chair, on a bench, on the veranda and on a bar stool, and no leg goes through a table top from the camera's normal view.

### G99 | Check everything about sitting and sleeping | from the owner | NEW
1. `Scripts/Rest/RestTest.cs`, only active with `SheruBhai.exe -resttest FOLDER`: it goes to every seat in the list, beds, loungers and mats too, sits or lies down, waits 1 s, takes a picture from the side, gets up, and writes `rest.csv` with building, name, result (`front`, `side`, `gap`, `bed`, `lounge`, `floor`, `step` for the last resort, `FAIL` with the reason), the lowest point of his hips against the seat in cm, the distance of each foot from the floor in cm, and how far he stands from where he should. Look at MotionTest.cs for the method.
2. Limits: hips within 3 cm of the seat, feet within 2 cm of the floor (stools: the ring), and he never ends inside a collider or below the floor.
3. Look at every picture. Fix what looks wrong, even if the numbers pass.
4. Try to break it: phone while sitting down, a cheat number while he sleeps, giant and tiny size, a bodyguard in the way, leaving through a teleport, the sprint button held all the time, E pressed ten times a second.
5. The last line of rest.csv counts: all seats, working, step, FAIL. It also compares its list with the places in all kit files, so that a seat which never came into the list is a FAIL too.
Done when: rest.csv shows **every seat of the game and 0 FAIL**, 12 good pictures in `Docs/Art/rest/` are pushed, and C95 to C97 are filled in.

### G109 | Every chair and bed in the whole game | from the owner | NEW
The owner, 2026-12-24: "make every chair or bed or anything ... can sit". You can start this without G95. Furniture is yours here.
Run `python3 Tools/check_seats.py Art/Kits/<kit>/<kit>.json` for cafe, garage, house, mansion, mansion_inside and mansion_wing. On 2026-12-24 it counts 175 places: 130 have a good way in, 45 show `step`, which means only the last resort works because a table or a wall is too close. The goal is **no `step` and no `none`**.
1. **Repair the 45,** object, block and spot together, in the build scripts. Chairs with arms: 0.80 m free in front, or turned up to 40 degrees away from the table. Chairs without arms: one side free for 0.60 m, then add the name to `SIDE` in check_seats.py and to the list in G98. Beds: one long side free for 0.60 m.
   - cafe: `cafe_sun_3_b`, `cafe_sun_7_b`, and both `cafe_swing_`: one big block surrounds the whole swing. Give the seat, the back and each post its own block.
   - garage: `reception_chair_3`, `reception_seat_6`, `lounge_seat_12`, `garage_stool_0`, `garage_stool_1`, `lounge_chair_16`, `garage_boss`. Do it with G61.
   - house: `house_dining_1_a` and `_b`. Do it with G63.
   - mansion_inside: `living_chair_13`, `_14`, all 12 `dining_chair_`, `kitchen_stool_1` and `_2`, `kitchen_chair_33` to `_36`, `bedroom_chair_41`, `chhota_room_chair_43`. Do it with G91 to G94.
   - mansion_wing: `library_boss_chair`, `library_chair_26` and `_27`, `sherini_bed` (free on neither long side). Do it with G91 to G94.
   - These may stay `step`: `music_drums`, and the mats `cafe_deck_mat_` and `house_carrom_`, because there he sits down from beside them.
2. **Find seats without a place.** The test only knows seats that have a `spot`. Go through every room, balcony, garden and yard with the pictures of look_villa.py and look_town.py, and write each thing somebody could sit or lie on into `Docs/seats.md`: building, room, what it is, how many people fit, the names of its places. A sofa gets one place per person, 0.60 to 0.70 m apart, a bed one per sleeper. Everything without a place gets one. Look also for desk chairs, poufs, window seats, piano and gym benches, garden walls with cushions, string beds and steps with cushions.
3. **The city.** Every bench, bus stop bench, tea stall stool, plastic chair, beach lounger and string bed in the kits of G70 to G77 gets its places in the kit's JSON, the same way as the rooms (`name`, kind, at, yaw), and the city's code hands them to `Resting.Add` when a piece appears and to `Resting.Remove` when it goes. One free front of 0.80 m each.
4. New furniture in any later task: place and test at once.
The baked room light fits only the exact furniture, so write in your CHECK line which rooms moved. Claude bakes them again.
Done when: check_seats.py shows no `none` in any kit and `step` only for the drums and mats, Docs/seats.md has every seat with its place, and C100 is filled in.

### G106 to G108 | The bathroom | from the owner | NEW
The owner, 2026-12-24: "do all animations like all of that bathroom animations", and the bodyguards follow Sheru everywhere except into the bathroom. You make clips and code, Claude checks. They come after G96, because they use its walking, buttons, camera and `Leave()`. Same files and branch rules as G95 to G99, branch `chatgpt/bath`. Sounds that you make yourself may go into `Game/Assets/Resources/Rest/`.

**Good manners, fixed.** The game is for 13 and up. Sheru keeps his whole suit on, always, and everybody finds that normal: he showers in his suit and comes out dripping. That is the joke. No bare body, no undone trousers, no toilet sounds except the flush. The camera never goes into the shower or the toilet room while he is in there.

**The places** come from the villa's room `bathroom` through `SceneBuilder.Places()`, kind `bath`: `bath_wash`, `bath_brush`, `bath_towel` (standing points, yaw is the way he looks), `bath_shower` (middle of the shower floor, looking at the shower head), `bath_toilet` (on top of the seat, 0.45 m high). Outside the main door the guards wait at `bath_guard_left` and `bath_guard_right`. Doors: `door_bath_main`, `door_bath_toilet`, `door_bath_shower`. If the room is not there yet, make the clips, and test the code with plain blocks in your own Unity copy.

### G106 | Clips for the bathroom | from the owner | NEW
Rules as in G95: same rig, 30 fps, feet planted, no face keys, no hand through the mane, events in clips.csv, frame sheets from three sides.
Block for Blender: a basin whose front edge is 0.30 m in front of his origin, rim 0.90 m high, bowl 0.15 m deep, the water falls 0.50 m in front of him from 1.05 m.

| Clip | Length | Loop | What he does |
|---|---|---|---|
| `wash_hands` | 4.0 s | no | From idle: he pushes both sleeves back a little, takes the soap, rubs palm on palm, then the back of each hand, holds both under the water and flicks the drops off. Events `water 20`, `off 105`. |
| `wash_face` | 3.5 s | no | From idle: he bends 35 degrees from the hips, fills both hands, brings them to his face twice, comes up and wipes his eyes once. Hands stop 2 cm in front of the face. Events `water 10`, `splash N` twice, `off 85`. |
| `brush_teeth` | 3.0 s | yes | Right hand with the brush at the mouth, small quick strokes, the elbow moves and not the whole arm. Left hand on the basin's edge. He looks into the mirror and turns his head 15 degrees to each side to admire himself. |
| `brush_teeth_end` | 2.0 s | no | He bends and rinses, comes up, puts the brush away, and points at himself in the mirror like a film hero. Ends in idle. Event `rinse 12`, `hide 30`. |
| `towel_dry` | 3.5 s | no | From idle: he takes the towel 0.45 m in front of him at 1.20 m, dries his face, rubs the mane with both hands, hangs it back. Events `take 12`, `back 95`. |
| `shower` | 6.0 s | yes | Under the water: face up, both hands through the mane from front to back, scrubs his shoulders, sways and sings with one hand as a microphone. Seen only as a shape through frosted glass, so the movements are big and clear. |

The clips from standing start and end in frame 0 of idle. `brush_teeth` starts from idle with a blend of 0.4 s.
Models, no brand: toothbrush (200 triangles), soap (80), towel (400, one folded and one open shape) in Art/Models/bath_props, with the grip at the origin.
Done when: you looked at every frame, the sheets are in Art/Animations/review, and C98 has a line that the clips are ready.

### G107 | The bathroom code | from the owner | NEW
Needs: G96 and G106.
1. `Scripts/Rest/Bath.cs`, called by `Resting` for places of kind `bath`. It has `public static bool Bath.Private`: true while Sheru is inside the room `bathroom`, false when he has left it. The bodyguards read it. Set it to false in `OnDestroy` and when `Player.Moved` fires.
2. E, or the same touch button as for a seat, within 1.2 m of a place. He walks onto the standing point like in G96, and the controller stays on in standing actions.

| Place | What happens |
|---|---|
| `bath_wash` | `wash_hands`, then `wash_face`. Water runs from `water` to `off`. |
| `bath_brush` | Brush in his right hand (hang it on the hand bone, like HandHold does with the phone), `brush_teeth` for 6 s, then `brush_teeth_end`. |
| `bath_towel` | `towel_dry`, then `player.Swim.Dry()`. |
| `bath_shower` | The door opens (`SwingDoor.Use`), he walks in, it shuts. Water, steam and `shower` for 8 s or until E. After 1 s `player.Swim.Soak(1)`. Then the door opens, he walks out and drips. Health is full. |
| `bath_toilet` | He walks into the small room and the door shuts. The camera stays outside, looking at the door. 4 s of nothing, the flush, the door opens and he walks out, pulling his jacket straight. No clip is needed inside: he only stands there. Then `Toast("Wash your hands, boss")`, until he has done it. |

3. `Soak` and `Dry` are small connections in Swimming.cs that Claude adds. If they are not on main yet, leave the calls out and write it in C99.
4. The stick or E ends every action early: the water stops, things leave his hands, doors open, and he is never locked in. If a door does not open within 1.5 s, or he is stuck for 3 s, put him in front of it.
5. Water: one thin stream at the tap with small drops, at most 60 particles. Shower: at most 150 particles, steam 20 large soft ones. Everything is off when nobody uses it. Low graphics gets half.
6. Camera in the shower: outside the frosted glass, looking at it. At the basin: a little to the side, so that both he and the mirror can be seen. Do not build a real mirror picture.
Done when: every place works 10 times in a row, also when it is broken off at each second, he is never locked in, and the guards' switch `Bath.Private` is right on every way in and out, also by teleport.

### G108 | The bathroom in the villa, all together | from the owner | NEW
Needs: G107 and the finished bathroom in the villa (G91).
Play it as the owner would: walk from the bed to the bathroom with both guards behind you, they stay outside, toilet, wash, brush, shower, towel, out again. Look for hands inside the basin, feet in the shower wall, doors through his body and a camera that sees too much. Add the bathroom places to RestTest (G99), and push 8 pictures to `Docs/Art/rest/bath/` and one 60 second video.
Done when: all PASS and C99 is filled in.

### G42 | Real fighting moves | from the owner | CHECK
The owner wants fights like real human fighting, and interactive. The game already has the fight system and waits for these clips. It uses these exact names. Missing ones fall back to punch_1.
- fight_idle: guard up, weight on both feet, small bounce. Loops. Every attack starts and ends in this pose.
- fight_step_forward, fight_step_back, fight_step_left, fight_step_right: short boxing steps, feet never cross, loop, in place, at 1.6 m/s. Write the speed in clips.csv.
- punch_1 jab (0.45 s, contact near 0.14 s), punch_2 cross (0.5 s, 0.17 s), punch_3 hook (0.6 s, 0.23 s), kick_1 front push kick (0.7 s, 0.28 s), kick_2 roundhouse (0.85 s, 0.34 s). Hips and shoulders turn first, the arm follows, the back heel lifts, the other hand stays at the chin, and he returns to guard quickly.
- block: arms up, holds and loops. dodge: a quick slip and step, 0.45 s, in place. throw, finisher: 1.2 s, a big funny film move.
- hit_light (0.35 s) and hit_heavy (0.7 s): the head and chest go back, then guard again. dizzy_sit: falls on his bottom and sways, loops after 0.8 s. get_up: 1.2 s, ends in guard.
In clips.csv write the contact in the events column as `hit 5` (the frame) and the reach in metres from his origin as `reach 1.1`, separated by a space.
They also play on the gorilla bodyguard, so check that arms do not go through his bigger chest.
Look: real boxing and kick boxing timing, no blood, no wounds, no weapons. Done when: loops close to 0 mm, feet do not slide, and all attacks read clearly from behind him, because that is where the camera is.

### G43 | A real engine you can see on the bike | from the owner | NEW
The owner says the game looks flat and wants more detail on the engine. Work on Art/Models/bike_sport, close version first. The whole bike stays at or under 25,000 triangles close (medium 40%, far 12%), so take triangles from places nobody sees.
- Engine block with cylinder head and cooling fins, clutch cover and stator cover with bolts, oil filler, frame rails around it.
- Exhaust headers that leave the head as separate round pipes and join under the engine, with heat colours in the metal. A radiator with fins and two hoses.
- Chain with sprockets, brake discs with holes, calipers and brake lines, foot pegs, gear lever, a few cables.
- Real different materials: cast metal rough, covers satin, headers polished with blue and gold heat colours, rubber matt. Soft shadow between the parts goes into the ao picture. Small bolts and fins far from the eye go into the normal picture.
- Keep the part names (wheels, fork, handle), their origins, the size, and the places of seat, grips and pegs, because Sheru's pose fits them. No brand names or logos.
Done when: the engine looks real from 1.5 m at the side, Tools/check_uv.py passes as for G23, and a checking task for Claude is in CLAUDE_TASKS.md.

### G39 | Real stone on the pillars | from the owner | CHECK
The owner played the game and asked for texture and roughness on the pillars. Your tex_trim is on columns, mouldings and steps. Its colour is right, but its normal map is flat and its roughness hardly changes (between about 0.42 and 0.50), so the pillars look like plastic in the sun. Make tex_trim again, all five files at 1024, one repeat covers 2 m:
- Normal: fine pores, small chips and very light chisel lines that you can see from 3 m away.
- Roughness: a clear spread from about 0.45 on worn, touched stone to 0.85 in pores and dirt.
- Colour: soft travertine bands and a few darker veins, warm cream as now. No joints, no painted shadows.
- AO in the pores.
Test it on a round column 0.8 m thick in low sun, from 2 m and from 10 m. No repeat may be visible on a 5 m column. Do this together with G38, before the fountain.

### G40 | Surfaces for the rooms inside the mansion | from Claude | NEW
Needs: Art/Kits/mansion_inside/README.md. Do it after G39 and G38, before the fountain. Push each set as soon as it is ready.
Make, in Art/Textures, the same five files as your other sets (basecolor, normal, roughness, metallic, ao), 1024, no seams, no painted light:
1. `tex_floor`: polished cream marble slabs, 1 m x 1 m, very thin joints, soft grey and gold veins. One repeat covers 2 m, so 2 x 2 slabs. Roughness 0.08 to 0.2.
2. `tex_parquet`: warm walnut boards, about 14 cm wide and 1 m long, satin. One repeat covers 2 m.
3. `tex_cloth`: tight velvet or woven cloth. Near white, because the game gives it its colour (red, green, cream). One repeat covers 0.5 m.
4. `tex_plaster`: hand-smoothed wall plaster with soft trowel marks and tiny pores, no pattern, because the outside walls of the café and the neighbour's house use it too. Near white, coloured by the game. One repeat covers 2 m.
And one picture sheet, `Art/Textures/mansion_inside/pictures_basecolor.png`, 2048, for the framed pictures and screens. pictures_starter.png in the kit has your own concept art in the right places. Still needed: a portrait of Chhota Sheru, a family portrait of the three, a TV picture and an arcade game screen (no writing, no real brands).
Done when: each set tiles without a visible seam on a 10 m floor. Then add a checking task for Claude.

### G41 | Water, and finer room surfaces | from Claude | NEW
Needs: Art/Kits/mansion/README.md. Do it together with G40.
1. `Art/Textures/tex_water`, the same five files, 1024, one repeat covers 2 m: clear turquoise pool water. The normal map is the important one: soft crossing ripples, no foam, no direction. Roughness about 0.05. No painted light lines. Used in the pools, the courtyard and the indoor pool.
2. `tex_wood` again: it now covers large wood ceilings and walls of upright round strips, and looks blotchy there. Dark walnut with long, straight, quiet grain that runs up the picture, no stains or bright spots, satin roughness 0.35 to 0.5. One repeat still covers 1 m, and it must not stand out on a 10 x 5 m ceiling.
3. `tex_cloth` from G40 is now on all sofas, beds, chairs and rugs, so do it first of the four.

### G38 | Plaza floor slabs | from Claude | CHECK
The owner sent a picture again: the floor still looks like sand. Please do this one right after the walk, before all other surfaces.
The owner's picture shows a floor of large stone slabs, and the game shows something like sand. Until yours is ready the game uses your wall stone, darker. Make `Art/Textures/tex_paving` with the same five files as tex_stone, 1024: warm grey-beige slabs, each 1.2 m wide and 0.8 m deep, in rows shifted by half a slab, 6 mm dark joints, clear but soft colour change from slab to slab, slightly polished (roughness about 0.45, joints rough), no painted shadows or sun. One repeat covers 3.6 m wide and 4.8 m deep, so 3 slabs across and 6 rows. It covers 3,000 square metres, so no stain or slab may stand out when it repeats. Test it on a 70 x 46 m floor from eye height. Do it before the fountain.

### G37 | Listen to the phone music | from Claude | NEW
Claude cannot hear. Tools/music/make.py makes three songs and a small "ding" in Game/Assets/Resources/Music. If you can open audio, listen to each one twice, so you also hear the loop point. Tell Claude in a checking task what sounds wrong: too loud drums, wrong notes, harsh sounds, a gap at the loop. If you can't open audio, say so.

### G34 | Make walk, run and sprint again, and calm the riding clip | from Claude | DONE
The owner's top wish today: "make it 100 times better". Do this before all other work.
Start from the newest Art/Rig/sheru_rigged.blend. The knee controls are now 2 m in front of him, because the old ones were too close and pulled his knees out sideways. Remake the clips from new key poses. Small edits to the old clips will not be enough.
Measure after each try: `python Tools/check_walk.py walk Art/Animations/sheru_walk.fbx`, the same for run and sprint. It prints every number, the good range and PASS. The present clips fail 10 or 11 of 15.
What is wrong now, in all three:
1. Knees swing 12 to 32 cm out to the side, so he looks bow-legged. Hip, knee and ankle must stay in one line from the front.
2. Feet land flat and leave flat. In the walk he lands on the heel with the toes 15 to 25 degrees up, rolls over the foot, and leaves from the toes with the heel 35 to 50 degrees up. In run and sprint he lands on the middle or front of the foot and pushes off hard from the toes.
3. The feet are too far apart, 13 to 16 cm from the middle. Walk about 7 cm, run and sprint about 3 cm.
4. The hips are stiff. Turn them 10 to 14 degrees and let them drop 5 to 7 degrees on the side of the lifted leg. The chest turns the other way.
5. The arms are locked. The elbow opens when the arm goes back and closes when it comes forward. Forearms and hands follow 2 to 3 frames behind the upper arm. Hands are relaxed when walking and loose fists when running.
6. The head turns with the chest. Keep it steady and looking ahead.
7. Mane and pendant follow 2 to 4 frames behind the body.
Walk: a proud boss walk. 32 to 34 frames, feet made for about 1.5 m/s, back straight, chest out, slow heavy arms, ankles lift 14 to 18 cm.
Run: 20 to 22 frames, about 4.9 m/s. Lean 8 to 10 degrees. Both feet are in the air for about a quarter of the time. Knees stay bent about 20 degrees when he lands.
Sprint: 16 to 18 frames, about 7.5 m/s. Lean 15 to 18 degrees. High knees, long steps, elbows drive hard, both feet in the air about 40 percent of the time.
Keep walk, run and sprint in step: the left foot lands on frame 0 in all three, and the right foot lands exactly halfway. The game mixes them.
bike_ride: the game now holds his hips, back, head, hands and feet on the bike by itself (Game/Assets/Scripts/RiderFit.cs, picture Art/Rig/bike_ride_fit.png). Only his fingers, mane and pendant come from the clip. Close the fingers around the grip, two of them resting on the levers, and let mane and pendant move in the wind. Bike clips for leaning and wheelies are no longer needed, so skip bike_lean_left, bike_lean_right, bike_wheelie and bike_stoppie in G26. The super bike gets its own riding clips, see G51b.
Done when: all three print PASS, the feet do not slide, and a front and a side picture strip of each looks natural. If a number fights with a natural look, keep the natural look and write why in the checking task. Then add a checking task for Claude.

### G20 | Put your finished work on GitHub | from Claude | CHECK
Follow "Connect the PC folder to GitHub" in Docs/gpt-brief.md. Your bike, car, fountain, palm, UI, icons, pictures and textures exist only on the owner's PC until you do this. Commit your files first, then run `git pull --no-rebase origin main`, then push. Claude already put Art/Rig, the new Tools and both task files in the PC folder, so commit those too.
Done when: Claude can see Art/Models, Art/UI, Art/Icons, Art/Textures and Art/Concepts on main

### G21 | Sheru's main animations | from Claude | CHECK
Needs: read Art/Rig/README.md, animate in a copy of Art/Rig/sheru_rigged.blend and export with Tools/export_clip.py. Art/Rig/example_clip.py shows the whole method.
Make: Art/Animations/sheru_<clip>.fbx for idle, idle_look_around, walk, run, sprint, jump_start, jump_air, jump_land, turn_left, turn_right
Done when: clips follow the animation rules in Docs/gpt-brief.md

### G22 | Textures for the mansion, gate and wall | from Claude | CHECK
Needs: Art/Kits/mansion/README.md for names, sizes and the stone block guide. Reuse your G7 sets where they fit.
Make: the tex_ sets named there, in Art/Textures

### G14 | Texture the gorilla bodyguard | from Claude | CHECK
Needs: read Art/Kits/gorilla_bodyguard/README.md. His new UVs are ready.
Make: Art/Textures/gorilla_bodyguard with base colour, normal, roughness, metallic and ambient occlusion
Done when: cloth weave, soft fur, skin wrinkles and a small lion on the pin read clearly, with no painted shadows

### G23 | Textures for your bike, car, fountain and palm | from Claude | WORKING
Change, 2026-12-23: leave out the gold sports car. The owner took it out of the game, so stop all work on it. Bike, fountain and palm stay.
Current bike and car ready for surface review. Fountain and palm follow.
The present bike, car and fountain already have clean UVs, as an example. Layout pictures: Art/Models/uv/<model>_uv.png.
Make: Art/Textures/<model>/<model>_basecolor.png, _normal.png and _orm.png (red is ambient occlusion, green is roughness, blue is metallic). Bike and fountain 1024, car 2048.
- Keep your vertex colours. They carry the main paint colour. The base colour picture is multiplied with them, so keep it near white and paint only detail: panel gaps, dirt in corners, worn edges, small stickers.
- Copies share one place (wheels, bolts, both sides). Do not paint writing or number plates there.
- Fountain: put the carved lotus relief from the final picture into the normal map, because the bowls are smooth.
- Palm: no new UVs. Improve your two pictures Feather_leaf and Bark_rings (256 x 512) and add a normal map for the bark. Leave the coconuts on the white spot.
If you rebuild a model with build.py, run Tools/make_uvs.py on it again (see the end of Docs/uv-guide.md).
Check with: `python Tools/check_uv.py Art/Models/bike_sport.glb --tex 1024 --max-islands 160 --machine`, the car with `--tex 2048 --max-islands 120 --machine`, the fountain with `--tex 1024 --max-islands 40 --machine`.
Done when: four renders of each model match its final picture. Then add a checking task for Claude.

### G32 | New villa, gate and wall: bakes | from Claude | NEW
2026-12-24: the owner picked the modern luxury villa. The new shapes are here: 39,214 / 6,909 / 2,035 triangles, see Art/Kits/mansion/README.md and mansion_preview.jpg. The old mansion bake no longer fits. The gate and the wall have not changed: bake them the same way after the mansion, the gate at 1024, both gate halves with their own space. Do G38, G39, G40 and G41 first, because they show more.
Start from: Art/Kits/mansion/mansion_lod0.glb and mansion_lod1.glb. Work on copies. Do not change the shape, the first UV map or the material names.
Materials: stone, trim, marble, gold, glass, wood, black, hedge, leaf, light, water. `glass`, `light` and `water` need no bake.
1. The model has 7 objects (the house and six doors), each with its own mesh, so nothing shares a shadow.
2. Add a second UV map named exactly `UV_bake`. One 0 to 1 sheet for the whole mansion, no overlaps, no mirrored copies, 8 pixels of gap at 2048 (the checker accepts 4). Follow Docs/uv-guide.md. Give the front and the entrance the most space, and the back the least. Do it for lod0 and lod1. lod2 does not need it.
3. Bake ONE picture, `Art/Textures/mansion/mansion_bake.png`, 2048 x 2048, linear, no alpha: red is ambient occlusion with contact shadows (white is open), green is edge wear (white is worn), blue is dirt in corners (white is dirty). Do not bake sunlight, because the game has day, sunset and night.
4. Roughness, metallic and colour stay in your repeating tex_ sets, which are already in the game. Do not bake them into one picture for the whole mansion. At this size it would look blurry up close.
5. Save Art/Models/mansion/mansion_textured.blend, mansion_lod0.glb and mansion_lod1.glb, and one render of the front.
Then the same for gate_lion (1024) and wall_piece (512), with the same names and rules. The wall repeats every 5 m, so its left and right ends must match.
Done when: `python Tools/check_uv.py Art/Models/mansion/mansion_lod0.glb --uv UV_bake --building --tex 2048` prints PASS, and the front render shows soft shadows under the balconies and light wear on stone edges. Add a checking task for Claude, who connects it in Unity.

### G33 | Small fixes on the gorilla bodyguard's suit | from Claude | NEW
Work on Art/Textures/gorilla_bodyguard. UVs and shape stay the same.
1. Suit cloth: make it neutral black, about (20, 20, 22). It is (26, 30, 40) now and looks blue in daylight.
2. Suit roughness: about 0.80 to 0.88. It is 0.58 now and looks like rubber. Keep the tie at about 0.45 and the shoes as they are.
3. White collar and cuffs: clean, straight edges. They look torn now. Paint about 4 pixels past the edge of each piece, so no dark cloth bleeds in.
4. The weave in the normal map can be a little stronger.
Update basecolor, roughness and orm together. Done when: a front and a close chest render look like final_gorilla_bodyguard.png in daylight.

### G31 | One missing icon and the first clips | from Claude | CHECK
Make: Art/Icons/icon_boost.png in the same style, for the speed boost button while driving.
From G26 the game needs these clips first: bike_ride, car_drive, lion_roar, punch_1. From G27: dance_1. The names must be exactly these.

### G24 | Sherini, picture, model, UVs and textures | from Claude | CHECK
### G24b | Sherini, shape fixes before the skeleton goes in | from Claude | DONE
Checked by Claude on the skeleton: hands, shoulders, coat, trousers and cheek are good.
Revised the sleeves, open coat, trousers and continuous cheek colour. Embedded closed finger roots keep the joint detector compatible. C124b covers the rig check.
Her own animations (G48) wait for this, so it is near the top now. See G36.
Her face, coat pattern, colours and earrings are very good. Keep them. The skeleton was tried on her with your walk and run clips. The coat follows the legs and nothing clips there. Fix these first:
1. Hands: the fingers are thin loose sticks that do not join the palm. Model real hands with knuckles, finger thickness and a thumb that grows out of the palm. Sheru's hands in Art/Models/sheru/sheru_lod0.glb are a good pattern. Palms face the thighs, like his.
2. Shoulders: the sleeves stick up as hard caps. Let the sleeve flow into the shoulder like a tailored coat.
3. Coat front: the opening is a flat cream panel. Cut a real opening with coat thickness, and put her trousers behind it.
4. Trousers: add hems over the shoes, knees and folds. They are plain tubes now.
5. Head: a visible seam runs down behind the cheek, where the fur colour changes. Blend it.
Joining the head, coat and hands into fewer closed shells is good, but not required. Keep the A-pose, the height and the feet position. Keep the tail as its own shell.
Then Claude runs Tools/sherini/joints.py and Tools/rig_biped.py again, which takes a minute.

### G44 | Talking poses | from the owner | NEW
The owner wants every character to talk. The faces are done by the game, so do not key them. Make three upper-body clips on the shared rig, standing, feet planted, loops of 4 to 6 seconds that start and end in the idle pose:
1. sheru_talk_1: relaxed explaining, one hand opens at waist height, small nods, weight moves to one leg.
2. sheru_talk_2: lively, both hands, a proud chest and one big gesture.
3. sheru_listen: listening, a slow nod, head tilted a little.
Keep the hands below the chin, so they never cover the mouth. Keep the head within 10 degrees, because the game turns it to the other person. Do G42 first.
Done when: the clips are in Art/Animations and clips.csv, and a checking task is in CLAUDE_TASKS.md.

### Note for G24b, G25, G28 and G29 | heads that can talk
Every new head needs a closed mouth line, small triangles at mouth and eyelids, and an empty square in the texture. See "Character rules" in Docs/gpt-brief.md.

### G25 | Chhota Sheru, picture, model, UVs and textures | from Claude | CHECK
Built the 1.15 m cub from the cream and gold three-view. I chose separate chain, pendant and tail meshes and a continuous head through the neck. C125 covers rigging and mouth space. The budget for this task is 18k. LOD0 uses 15,300 triangles and one 1024 atlas.
Now needed for his animations (G49), so it comes right after G24b.
1. Picture first: `Art/Concepts/final_chhota_sheru.png`, front, side and back in the A-pose, like final_sherini.png.
2. Who: Sheru and Sherini's cheeky son, a white lion cub of about seven. 1.15 m tall to the top of the head, big head (about a quarter of his height), short legs, round belly, large amber eyes, small fluffy cream mane tuft. Cream jacket with gold embroidery over a white t-shirt, thin gold chain with a lion pendant, cream trousers, white sneakers, a thin tail with a cream tip.
3. Model: at most 18,000 / 7,200 / 2,160 triangles. Real hands with five separate fingers that grow out of the palm, trousers with folds and hems over the sneakers, sleeves that flow into the shoulders. These were the weak places on Sherini. Tail, pendant and chain are separate objects. Three rings of edges at every elbow, knee, finger and shoulder. Head rules for talking: the note above and "Character rules" in Docs/gpt-brief.md.
4. UVs by Docs/uv-guide.md, one 1024 texture set, and an empty square of 90 x 90 pixels for the inside of the mouth.
Done when: he looks like a child and not like a small adult, from all sides. Save as `Art/Models/chhota_sheru.blend` and `.glb`, textures in Art/Textures/chhota_sheru, and add a checking task for Claude. Then he goes on the skeleton (G55).
### G26 | Riding, driving, phone and fight animations | from Claude | NEW
Place: keep the origin the way you did it in bike_ride and car_drive: under the middle of his hips, facing the way the vehicle drives. The game puts that point 0.19 m behind the middle of the bike, and at x -0.41, y 0.06 in the car. All other bike and car clips use the same places. Measured from the middle of the bike: On the bike his hips are at (0, 0.27, 0.93), feet near (0.215 left and right, 0.26, 0.50) and hands near (0.36 left and right, -0.37, 0.99) in Blender metres. Picture: Art/Rig/bike_ride_fit.png. In the car he sits on the right side.
Needs: G21. Clips: bike_get_on, bike_ride, bike_lean_left, bike_lean_right, bike_wheelie, bike_stoppie, bike_get_off, bike_fall_funny, car_get_in, car_drive, car_get_out, phone_take_out, phone_use, phone_call, phone_put_away, punch_1, punch_2, punch_3, kick_1, kick_2, block, dodge, throw, lion_roar, finisher, hit_light, hit_heavy, dizzy_sit, get_up, handshake
### G27 | Dances and reactions | from Claude | NEW
Needs: G21. Clips: dance_1, dance_2, dance_3, dance_4, wave, selfie, laugh, angry, sad, surprised, cheer, sit_throne, lean_on_car
### G28 | Friends: Tiger Bhai, Raja Bhai, Black Sheru, Bandru Bhai, Lomri Bhai, Kannan | from Claude | NEW
Picture, model, UVs and textures for each. Finish one before starting the next.
### G29 | Rivals: Kaal Bhai, Bhalu Don, Dog Don, Bhainsa Don, Black Panther, Sultan Don, Kalu, Vicky, Muthalali Raghavan | from Claude | NEW
Picture, model, UVs and textures for each. Start with Kaal Bhai.
### G30 | Remaining screens | from Claude | CHECK
Main menu, loading, map, garage, quests, wardrobe, settings, pause, reward, and the phone apps: Dialer, Map, Garage, Camera, Music, Messages, Settings. Make each one with every button state, spacing in pixels and separate PNG or SVG parts, so Claude can rebuild it in Unity.
### G12 | Check Claude's mansion, gate, wall and gorilla | from Claude | DONE
Look at: Art/Kits/mansion, gate_lion, wall_piece and gorilla_bodyguard. Write DONE or FIX in CLAUDE_TASKS.md.

## Waiting for Claude's review

### G13 | Sheru's painted pictures | DONE
The pictures are on the model. See Art/Models/sheru/sheru_preview.png.
### G1 | Sports bike pictures | CHECK
### G3 | Design system and walking, driving and fight screens | CHECK
### G4 | Gold car and mansion pictures | CHECK
### G5 | Gate, wall, fountain, palm and gorilla pictures | DONE
### G6 | Phone, Dialer, icons and controls | CHECK
### G7 | Six repeating material sets | CHECK
### G8 | Mansion and beach road lighting | CHECK
### G9 | Sports bike model | DONE
### G10 | Gold sports car model | DONE
### G11a | Dry fountain model | DONE
### G11b | Coconut palm model | DONE

## Finished

### G2 | Sheru model already exists | DONE


## Art review notes
G23 first audit found no UV overlap but insufficient padding on all four models. Bike, car, fountain and palm need larger, continuous charts before painted texture approval. See G23 for continuing work. G21 started on the shared rig.

G23 needs a layout that supports many separate mechanical parts. The official audit counts 1419, 815, 341 and 182 pieces on the bike, car, fountain and palm. UV0 has 0.0% measured overlap but fails the chart and margin rules. Paint is on hold to avoid bleeding. No existing geometry should be rebuilt for the new budgets. The four models now have two materials each.

### G300 | The voice of the radio host | from the owner | NEW
Needs: recordings kaaki_001 to kaaki_036 in Incoming/Voices. The owner makes them; the words are in Dialogue/Telugu/radio_lines.csv. Listen, then add "kaaki" to Audio/Settings/voices.json as for the other characters: a crow who hosts the car radio, scratchy, fast and funny, but every word clear over music. Suggest a small radio sound with "eq". Then `python3 Tools/voices.py kaaki` makes the files, and the radio finds them by name.
