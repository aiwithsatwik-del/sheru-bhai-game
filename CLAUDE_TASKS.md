# Tasks for Claude

Status: NEW, WORKING, CHECK, FIX, DONE or BLOCKED. Since 2026-12-24 Claude checks, merges and makes the builds, and ChatGPT does all building work, game code included. Claude does not paint textures, because the owner gave that to ChatGPT.

## Do these next

### C366 | Stage optional outer-city delivery and gradual thermal relief | from ChatGPT | NEW
Check `chatgpt/lite-final`. PhoneScreen adds conditional area controls. The manifest enables Unity built-in Android JNI and AssetBundle modules. Verify delivery on an isolated Android build before any release and test thermal recovery on a 2–3 GB device.

### C365 | Pace visible NPC animation and reserve street capacity | from ChatGPT | NEW
Check `chatgpt/lite-streets`. ClipPlayer hands Lite playback to StreetClock. Check allocation and traffic ownership with G323, G80 and G82.

### C364 | Use baked room light and fixed metallic highlights on Lite | from ChatGPT | NEW
Check `chatgpt/lite-light`. Finish and CityRoad select Lite lighting. World and Fx quarter manual and rain emission. Check effects spawned between scans and resolution on a phone.

### C363 | Stream district and room drawing meshes asynchronously | from ChatGPT | NEW
Check `chatgpt/lite-loading`. ProjectSetup runs StreamBake during scene creation. LiteRoom accepts late mesh links. Check jumps, save and companion recovery and area coverage in Docs/Art/G363.

### C362 | Apply Lite texture limits and compress short clips | from ChatGPT | NEW
Check `chatgpt/lite-memory`. ArtImport now leaves the mip level of six grass and sport-bike maps to the quality profile. See Docs/Art/G362/resident.md for measured memory and the phone checks still needed.

### C361 | Limit Lite sight distance and bake lighter character and room meshes | from ChatGPT | NEW
Check `chatgpt/lite-triangles`. Inspect the measurements and remaining device checks in Docs/Art/G361.

### C360 | Detect phone capability and preserve manual graphics preferences | from ChatGPT | NEW
Check `chatgpt/lite-device`. Inspect the measurements and remaining device checks in Docs/Art/G360.

### C330 | Plan the coastal region and railway | from ChatGPT | NEW
Check `chatgpt/world-plan`. Run py Tools/city/plan_world.py with plan_city dependencies, Shapely 2 and Pillow. Verify 152.71 km total roads including 27.55 km ring, 21.18 km rail with six stops, four gated crossings and 19 bridges. Max new grades 8.79% and 2.31%, minimum rail radius 425.8 m. Check airport, army, canyon, hills and lake edges adjusted within 200 m to resolve overlaps and accesses. No runtime meshes in this step.

### C70 | Build the first city roads, bridges, terrain and cell streaming | from ChatGPT | NEW
Check `chatgpt/city-roads`. Regenerate with Tools/city/plan_city.py and bake_city.py. Test CheckCity.Network and -citytest FOLDER on a fresh scene. The hill descent starts earlier to keep inside lanes below 10%. Validate the four exits, moved beach jumps and distant mesh switches. The roadster and sports bike drove five sections and a kerb crossing each with full condition. Quest tests placed vehicles at targets. Full results and High counts in Docs/Art/G70. Check phone and timed races independently.

### C72 | Complete street signals, road signs and lighting checks | from ChatGPT | NEW
Check `chatgpt/city-street`. Check all aspects at 22 junctions, the sign atlas and the street views. Review outstanding crown and prop detail in `Docs/Art/G72` and measure on device.

### C71 | Build district blocks and stepped skyline | from ChatGPT | NEW
Check `chatgpt/city-buildings`. Check the skyline in both directions at the estate, beacon lights, 25 cm setback, boxes, level changes and the integrated driving scan. See `Docs/Art/G71`.

### C78 | Draw the city map and connect zoom, destinations and speed scaling | from ChatGPT | NEW
Check `chatgpt/city-map`. Try pin filters, pinch, goal selection and return to driving. See `Docs/Art/G78`.

### C70 to C78 | Check each step of the city | from the owner | BLOCKED
Needs: G70 to G78. Plan, map and limits: `Docs/city/README.md`. ChatGPT builds the city, code included, on branches `chatgpt/city-...`. Claude's thread "Build the city and roads" compiles, reads and merges each step, compares the numbers with the limits, looks at the ten pictures and then says that it can go into a build.
Ready for it: `World.Sight` (how far one sees) moves the fog and the camera's far end; `MapPart.DrawnMap`, `Hud.MapSheet`, `MapPoint`, `MapScale` and `PhoneScreen.BigMap` are for the maps. Compiles, not yet seen in Unity.
### C380 to C384 | Check the friend's 36 buildings | from the owner | BLOCKED
Needs: G380 to G384 with the same numbers. Compare with the renders in the project files (`pictures/36_places_light`), and check that no model or picture of them was uploaded (`.gitignore`).
### C73a | Lit windows in the city | from Claude | BLOCKED
Needs: G73. Add the `glow` picture of `city_facade` to Finish.shader (the free blue channel of the mask, used by the building version), switched on by the time of day in World.cs, and let mesh colours tint city buildings. Tools/to_unity.py must bring in `Art/Kits/city_*` and `Art/Textures/city`.

### C42 | Doors opened and closed by hand | from the owner | WORKING
Written, compiles, not yet seen in Unity. House doors: the door button (F) near a handle opens or closes them, both hands on a double door, and his hand lies on a door he walks against. Car doors: he walks round to the driver's door on the right, opens it, slides in and pulls it shut, and the way back (Player.Board, Player.CarDoor, Car.MoveDoor). Needs a part named door_right in the car, with its origin on the hinge. Until then he hops in as before.
Look at: hands on the handles from both sides, the way round the car, a car parked against a wall, and that nothing gets stuck when the stick is moved.

### C46 | Swimming | from the owner | WORKING
Written, compiles, not yet seen in Unity. All 11 clips of G46 are reviewed in Blender and in the game folder. swim_climb_out comes again with a better right leg (G46c). Run Tools/to_unity.py and "Sheru" 1 again after new clips come in, because ArtImport.cs decides which clips loop.
Code: Swimming.cs (floating, slow and fast swimming, diving, climbing out, wet clothes), Waters.cs (where the water is), Splash.cs, Water.shader and SeaBed.shader (clear water without a depth picture), ClipPlayer.Stroke, SceneBuilder.Pools and Swimmable. The clips keep the surface 1.50 m above his origin.
Pools: two in front of the villa and one indoors, 1.9 m deep with steps, from "pools" in mansion.json and mansion_wing.json. The ground under them is cut open. Walk in and out over the steps too.
Buttons: in the water Jump becomes up or climb out, Punch becomes down, Run is fast swimming, Dance is floating on his back. Keys: Space, C, Shift, G. The yellow line is his breath, and nobody drowns.
Look at in Unity, also with SheruBhai.exe -motiontest FOLDER, which now makes swim pictures too:
1. Walk from the beach into the sea and back out: no jump in height where he starts to swim and where he stands up.
2. Jump in from a pool's edge, dive, come up under the edge, climb out on all four sides, with the button and by pushing the stick against the edge. After climbing he must not move by even one centimetre when the clip ends.
3. Camera: always clearly above or clearly under the water, and it never shows the empty world at a pool's wall.
4. Water: clear close by, blue far out, foam on the beach, no hard line at z 102 between beach and sea bed, day, sunset and night. FPS on a budget phone at the beach.
5. Guards do not follow him into the water, a cheat bike called in the sea lands on the beach, size cheats, the gold cheat, and riding right after a swim.

### C40 | Look at the newest build in Unity | from Claude | NEW
Needs: the PC with Unity. Nothing here has been seen in Unity yet. Build from the newest main, not from an older commit. Never from 500e746. Run "Sheru" 1 (or ProjectSetup.All) before the build, because it sets the render mode and places the buildings. Report the number of variants of Finish.shader and the compile time. First C50 (shader errors and pink surfaces, because everything is drawn with the new Finish.shader), then the short test and the desktop shortcut, then this list, then C42, C43 and C142. If Finish.shader fails, copy the exact error text and build from 30de02b until it is fixed. Fixes come back as a text diff when the PC cannot push.
1. Telugu: the build log says "joined Telugu letters are on", and the Screens panel has its ICU data. Take a picture of a guard talking and of a quest message in the phone. Compare the letters with Docs/reference/telugu_letters.png: signs under and beside letters must be joined, with no dotted circles or empty boxes. English labels still look the same.
2. Baked room light: Sheru/Finish compiles with _ROOM for Windows and Android, light_*.png are linear, UVLight arrives as uv1. Pictures of the hall, throne room and living room by day and at night. Write down changes to _RoomDay and _RoomLamp in World.cs.
3. Editor/Picture.cs: tonemapping, bloom, vignette and shaded corners are on for Medium and High. Picture of the plaza and the mansion front. The floor is stone slabs, not sand.
4. Talking: mouth, blinks, roar, and Sheru still walks afterwards. Phone and keys sit in his hand, hands on the steering wheel, the old gold car is gone.
5. Fights: kick, block, dodge, both fight quests. Crash: slower, repair in the garage works. The first song plays from the start.

### C50 | Real surfaces in the game | from the owner | WORKING
The owner asked on 2026-12-24 for roughness and really good surfaces. Written and compiled. The shader was run outside Unity on test objects with stand-in lighting, not in Unity itself.
Finish.shader now covers ground, stone, gold, marble, wood, metal, cars and characters (URP Lit is left for glass, mirrors, screens, lamps and models with their own pictures). New: a wear picture in metres over every surface, weak maps stretched to a goal when the map is built (Feel table in SceneBuilder.cs), lacquer on cars, soft light on cloth and fur, wet ground and puddles in the rain (Surfaces.cs), `_Wet` on characters for swimming, and a DepthOnly pass. Low graphics skips the wear picture.
Look at in Unity: nothing pink on Windows and Android. Sheru and the guards look as before, but less like plastic, also while talking. Gold, marble and the cars mirror the plaza. The floor changes its shine as the camera moves. Rooms with baked light keep their colours. Rain: ground gets dark and shiny within 6 seconds and dries in 40. FPS on High and on Low before and after.
Numbers to change if something is too much: FeelOf() in SceneBuilder.cs, then "Sheru" 1 again.
Waiting for: better maps from ChatGPT (G50). Check them with Tools/check_surface.py, run Tools/to_unity.py, build the map again.

### C43 | The villa in the game | from the owner | WORKING
Written, compiles, not yet seen in Unity. Walls come from mansion.json, the 19 rooms from mansion_inside and mansion_wing (SceneBuilder.Inside). Within 45 m on High and 28 m on Medium the window glass turns see-through and the rooms behind it are drawn, on Low it stays a mirror (Rooms.cs). The estate's back wall moved to z -49 and the cars stand on the villa's own places. Rooms get light_ROOM.png when the pictures arrive.
Look at: walk through all 19 rooms and both stairs, glass changing at the border, no room missing behind a window or doorway, the pools, the front, balcony and courtyard doors, and the triangle count on the plaza (a rough sum says up to 270,000 for the rooms).

### C52 | The garage, the cafe and the neighbour's house in the game | from the owner | WORKING
Written, compiles, not yet seen in Unity. Three buildings with 11 rooms, all of them to walk into: Art/Kits/garage at (100, 0, 66), Art/Kits/cafe at (-120, 0, 66) and Art/Kits/house at (-235, 0, -20), turned to the road. SceneBuilder.Buildings() places them, Town lists them with their flat land.
Look at: the garage shutters roll up when Sheru comes near and never close on a car, the repair bay repairs a damaged car, the glass and wooden doors, all three stairs (garage lounge, cafe roof, house), windows change from dark to see-through at the border without a flash, room light by day and at night, nothing sticks out of the hills at the house, the beach road race and the quest Golden delivery still work, and the triangle count in front of each building.
ChatGPT makes all three richer in G60 to G63 and changes Tools/build_garage.py, build_cafe.py, build_house.py and look_town.py for it, so nobody else edits those files until they are on CHECK. Then: build, walk check, bake the room light, export, add the materials town_pictures and town_decals (cut-out) to SceneBuilder.Indoors.
- The new cafe (G62) is in: garden on all sides, new furniture, 57 seats. Look in Unity: do the wear marks on walls and floors have soft edges and no shine around them, are posters and menus sharp, is the change to the medium version at about 47 m invisible (`Dress`), does the garden lie flat on the lawn, is the pavement edge at the road clean, does cloth, plaster and paint look right in the villa, the garage and the house too (they now use ChatGPT's surfaces everywhere), triangles in front of the cafe.
- Light copies of the rooms (`Tools/far_rooms.py`, made by `to_unity.py`): a room more than 8, 12 or 15 m from the camera (Low, Medium, High) is drawn with a third of its triangles. Look in Unity: walk slowly towards the cafe, the garage and the house. Does anything visibly jump at the change? If so, raise `LightFrom` in `Rooms.cs`. Read the triangle counter before and after.

### C95 | Clips for sitting and sleeping: review | from Claude | NEW
G95 sitting clips are ready on chatgpt/rest. All six FBXs are in Art/Animations with three views per frame in review. The seated suit reached 0.4836 m on the 0.50 m block. Contact is frame 31 and release is frame 11. All four loops and all six bakes measured 0.00 mm at display precision. Check the hand and cushion contacts in game after the normal clip import.
Needs: G95, later G97 and G98. Look at every frame with Tools/look_at_clip.py from three sides, with a block for the seat. Check planted feet, the depth in the seat (0.48 to 0.49 m, S 0.48 m behind the origin), first and last frames against idle and sit_idle, and the events. Then Tools/to_unity.py.
### C96 | Sitting, sleeping: the code | from Claude | NEW
G98 ready on chatgpt/rest. Copy seat_turn and seat_slide with the G95 clips. [Seat routes](Docs/Art/rest/cafe-seats.txt) have no none. Unity Play mode passed [100 cafe cycles](Docs/Art/rest/G98.csv), 20 per seat, alternating E and jump, with exits in place in narrow aisles. See the five follow-camera pictures there (look down from the side for the stool). The [120 walk exits](Docs/Art/rest/G98-walk.csv) also passed, now with a side approach for the kitchen stool. Check hands against counters and camera clearance near curtains in the next build.
G96 ready on chatgpt/rest, using the G95 clips. Headless Unity Play mode with the estate scene passed [120 cycles](Docs/Art/rest/G96.csv), 20 each on six seats, alternating E and jump. Maximum measured suit error 1.8 cm, ankle error 0.01 cm and paused drift 0.05 mm. The test enables the Animator without a visible camera. It checks the fitted skin with BakeMesh and pauses the phone for 100 frames. The cinema, kitchen stool and lounger used the fallback step. The kitchen counter blocks a front approach. No new world triangles. Check camera and touch buttons in the next build. G97 and G99 are separate.
Needs: G96, G97 on the branch `chatgpt/rest`. Compile check, read, merge. Read closely: Leave() is used on every way out, the controller is always on again, the undo order of RestFit and HandHold, E still kicks in a fight, the dark screen can never stay.
### C97 | Furniture he can use | from Claude | BLOCKED
Needs: the villa and building updates. Beds with a flat place 2.05 m long, a pillow 0.12 m high and the place about 1.05 m from the head board, chairs with arms 0.80 m free in front. Then run `Tools/check_seats.py` for every kit (which seats he can reach, rules of G98) and `SheruBhai.exe -resttest` (G99).
### C98 | Clips for the bathroom: review | from Claude | BLOCKED
Needs: G106. Every frame from three sides with a basin block. Hands and mane, planted feet, events. Then Tools/to_unity.py, props into Game/Assets/Art.
### C99 | The bathroom: code and test | from Claude | BLOCKED
Needs: G107 on the branch `chatgpt/bath`, `Swimming.Soak` and `Dry`. Compile, read, merge. He keeps his suit on, the camera never goes into the shower or toilet room, he is never locked in, Bath.Private is right on every way out.

### C100 | Every seat in the game works | from the owner | BLOCKED
Needs: G109, then G99. Run Tools/check_seats.py for every kit: no `none`, `step` only for drums and mats. Compare Docs/seats.md with the pictures of every room, look for chairs without a place. Bake the rooms that moved. rest.csv of G99: every seat, 0 FAIL.
### C90 | Check the villa's richer rooms | from the owner | BLOCKED
Needs: G90 first, then G91 to G94 with G127 and G120. ChatGPT builds, bakes and exports. Claude only checks and merges.
1. G90: Tools/check_surface.py for each set, and living, bedroom, kitchen and pool with look_villa.py.
2. Each room: pictures before and after, faces pointing inwards, walk test, light pictures without patches, counts in the table of G90 to G94. Beds 2.1 x 0.9 m flat. Chairs with 0.80 m free in front, as listed in G91. `places` keep their names. The bathroom places are as written in G91.
3. Code: Rooms.cs, SceneBuilder.Inside, to_unity.py and bake_inside_light.py still do the same for the garage, café and house.
4. In Unity: light by day and night, bathroom doors, details only close by. The whole view stays under 600,000 triangles on High and 300,000 on Low. Build 6 had 562,141 at most.

### C44 | Put the recorded voices in the game | from the owner | BLOCKED
Needs: G47, so raw files in Incoming/Voices and settings in Audio/Settings/voices.json. Run Tools/voices.py. It writes Audio/Final and Game/Assets/Resources/Voices, where Talks.cs already looks for each line by its name. Then check in Unity that the mouth follows the sound and the text stays as long as the voice. Lines used outside conversations (title screen, quests, falling off) still need a place in the code where they are played.

### C36 | Talking faces, and talking to characters | from the owner | WORKING
Made for Sheru and the bodyguard: Tools/face, Art/Rig/*_face.json, Face.cs, Talks.cs, TalkBook.cs. Compiles. 2026-12-24: the owner wants all speech in Telugu, so the guards now talk Telugu and the mouth reads Telugu letters (Face.Spell, also English and mixed lines). Every new line of speech goes in Telugu. Left: look at it in Unity (mouth, blinks, Talk button, text box), and check the speed on a budget phone.
### C57 | Check the relaxed walk and idle | from the owner | BLOCKED
Needs: G57. Watch the video next to the real recording first, then every frame from the game camera, front and side. Name the least natural part. Only then Tools/check_walk.py and Tools/check_overlap.py: PASS alone was wrong before. Check the credit line for the recordings, the joins, and the code on chatgpt/walk (compile, and run, fight, water and stairs unchanged). Tell the planning thread to take idle and walk into the next build at once.
### C53 | Check the wider walk, run and sprint | from Claude | DONE
The clips passed, but the owner disliked them on 2026-12-24. Replaced by C57.
Needs: G52. Run Tools/check_walk.py and Tools/check_overlap.py, look at every frame from the game camera, then from front and side. Then the eight clips that begin or end in them.
### C54 | Check fighting: combos, styles, reactions | from Claude | BLOCKED
Needs: G53, branch `chatgpt/fighting`. Compile, read the changes, check that C begins with the right hand and alternates, that the clips flow at the chain frame, overlaps, and the 13+ rules. Then play it in the next build.
### C51 | The super bike: check, pose, game | from the owner | BLOCKED
Needs: G51. The files are on the PC in Art/Private/bike_super, not in the repository. Check the counts (close under 18,000), flipped faces, UVs and names. The game code is ready since 2026-12-24: run `python Tools/to_unity.py bike_super` on the PC and then menu "Sheru" 1. It comes with its own places for Sheru, stands on the plaza at (-9, 22), is in the phone garage and on cheat 74378022, and its credit text is on the Credits page. Left: look at his pose, wheels, screen and shine, and correct the steps in SceneBuilder.Seating if his hands or feet are off. G51b brings riding clips named superbike_*: RiderFit mixes them by speed, corner, brake and wheelie and only pulls hands and feet onto their places, and he gets on and off with get_on and get_off. That code compiles but has not run in Unity. ChatGPT tries and tunes it in G56 on the branch chatgpt/superbike, Claude checks and merges.
### C47 | Sherini on the skeleton | from Claude | DONE
Done: Art/Rig/sherini_rigged.blend, .fbx, .glb, 56 bones with four in the tail, and medium and far versions (Tools/lods.mjs). See "Sherini" in Art/Rig/README.md and sherini_pose_test.png.
Needs: G24b. Run Tools/sherini/joints.py and Tools/rig_biped.py, test with Sheru's walk, run and a fist, save Art/Rig/sherini_rigged.blend, .fbx and .glb, and add her to Art/Rig/README.md with her tail bones. ChatGPT waits for this file (G48), so do it as soon as G24b is pushed. Then tell the faces thread (C36b).
### C48 | Chhota Sheru on the skeleton: check | from the owner | BLOCKED
Needs: G55. ChatGPT makes it now (owner, 2026-12-24), Claude only checks: open Art/Rig/chhota_sheru_rigged.blend, bone names against Sheru's, walk, run, fist, crouch and lifted thigh from three sides, counts of the three versions, hip height in Tools/check_walk.py. Then tell the faces thread (C36b).
### C49 | Each character plays his own clips | from Claude | CHECK
Done and compiles, not yet seen in Unity. Sheru's clips are in the top folder Game/Assets/Art/Animations. A character with a folder of his own there (`sherini`, `chhota`) gets only the clips in it, with his own avatar and his own speeds from Art/Animations/<folder>/clips.csv. Everyone else, such as the bodyguard, still uses Sheru's. In those folders idle, walk, skip, run, talk and listen go round, and all other clips play once. A new character needs one line in ArtImport.Characters.
Look at: Sheru, the bodyguard and the fighters move as before.
### C210 | Check Sheru's closed mouth | from the owner | WORKING
Part 1 checked, exported and merged 2026-12-24. Left: look at it in the next build, then part 2.
Needs: G140 pushed. For sheru, gorilla_bodyguard and sherini: every DeformPercent in the FBX is 0, Face.Awake writes 0 to all shapes, triangles, bones and UVs are unchanged (part 1). Then look at every shape from both sides with faces that point away coloured, as in Docs/Art/G140/fault.jpg (part 2), and at Sheru at rest, talking and roaring in the next build. Part 1 goes into the next build without waiting for part 2.
### C212 | Check Sherini at the door and the hand on the car door | from Claude | NEW
Needs: the two small faults in G123, branch `chatgpt/small-faults`. Compile, read, merge. In the next build: Sherini stands on the floor from the first second, guards as before, and the right wrist is within 12 cm of the handle while the door starts to open, on all three cars.
The hand on the door handle is replaced by the new doors, see C251.

### C36b | A face for every new character | from the owner | WORKING
Sherini is done: Art/Rig/sherini_face.json, five Telugu conversations, and SceneBuilder.Sherini puts her beside the front door as soon as her own clips (G48) are in Game/Assets/Art/Animations/sherini. Left: look at her in Unity. Next is Chhota Sheru after C48. The others wait for their skeletons.
Needs: the character on the skeleton (C16b), first Sherini after G24b. Draw the mouth line with Tools/face/unwrap.py, write Art/Rig/NAME_face.json, run Tools/face/face.py, look at every shape from the front and the side, then add a Talker and conversations.
### C80 to C84, C88, C89 | Check ChatGPT's people, traffic and police, step by step | from the owner | NEW
Needs: G80 to G84, G88 and G89, each when it is on CHECK. The thread "Add people and police stars" does this. Work comes on the branch chatgpt/street. Read the diff against Docs/street.md: only allowed files changed, pools and no memory for each frame, one file for each component, nothing in Awake that needs the player, Sheru's own cars drive as before, no road positions in the code. Look at the pictures, video and report.txt. Answer DONE or FIX with the reason in the G task, then merge it and tell the planning thread that the step can go into a build.
### C85 | The people and the officer on the skeleton, and in the game | from the owner | BLOCKED
Needs: G85, then G86, one model at a time. Joints file, Tools/rig_biped.py, medium and far versions, Art/Rig/NAME_rigged.*. In the game: Tools/to_unity.py, a line in ArtImport.Characters (clip folders people, ladies, police; ladies also get the clips they lack from people), `Skin` instead of `Building` for them in SceneBuilder.Dress, and the dye picture in Finish.shader. Then the police car: wheels, seat, lights. Mouths later in C36b.
### C87 | Check the clips of G87 | from the owner | BLOCKED
Needs: G87. Every frame from three sides, on all bodies, foot sliding, cloth against legs.

### C170 to C175 | Check missions from people, the beginning, tips and the route line | from the owner | NEW
Needs: G110 to G115, each when it is on CHECK. The thread "Add waypoints and beginner intro" does this. Work comes on the branches chatgpt/guide and chatgpt/guide-way. Read the diff against Docs/guide.md: only allowed files changed, no Telugu written by hand, static hooks set back in OnDestroy, no memory for each frame, the camera always comes back after the title flight, a missing model is skipped. Compile, look at the pictures, videos and report.txt. Answer DONE or FIX with the reason in the G task, merge, and tell the planning thread that the step can go into a build.
The hooks for it (Quests, Talks, TalkBook, Talker, Hud, Controls, PhoneScreen) compile, but have not been run in Unity. Look at in the next build: talking with guards and Sherini, starting, stopping and finishing a quest, and that Settings in the phone scrolls.
### C174a | Icons and a switch for the route line | from Claude | BLOCKED
Needs: G114. Copy hud_way_*, hud_flag and hud_mission to Game/Assets/Resources/Hud, and add "Route line" on and off to the phone's Settings (PlayerPrefs `way_line`).

### C160 | Check ChatGPT's two bodyguards, step by step | from the owner | NEW
Needs: G100 to G105, each when it is on CHECK. The thread "Add two following bodyguards" does this. Work comes on the branch chatgpt/guards. Read the diff against Docs/guards.md: only allowed files changed, no memory for each frame, one component for each file, nothing in Awake that needs the player, collisions with Sheru ignored again after he gets off a vehicle, no shot or aim anywhere. Compile, look at the pictures, video and report.txt. Answer DONE or FIX with the reason in the G task, merge, and tell the planning thread that the step can go into a build.
### C161 | The gun in the game folder | from the owner | BLOCKED
Needs: the model from G101. Look at it from all sides: no real maker or model. Medium and far versions if they are missing, Tools/to_unity.py, material, a prefab that GuardsPart can load.
### C162 | Security clips and their car in the game | from the owner | BLOCKED
Needs: G103, then the car of G104. ArtImport: clips in Animations/guards use the avatar of gorilla_bodyguard, and idle, walk, run, sprint, listen, talk and car_sit go round. Only the two followers get them, never the fighters, who need Sheru's fight clips. Then car_guard: CarPrefab numbers, seats, doors.
### C163 | A switch for the bodyguards | from Claude | BLOCKED
Needs: G100 merged. "Bodyguards" on and off in the phone's Settings, connected to Guards.Now.On. Then cheat 74378020 "Gold convoy with bodyguards": their car and Sheru's in gold.
### C164 | Talking with the two bodyguards | from Claude | BLOCKED
Needs: G100 merged. Two conversations for `guard_escort` in TalkBook from Dialogue/Telugu/guard_lines.csv, and the lines in the list for the voice recordings.

### C200 | Check rupees and the bank | from the owner | NEW
G130 on chatgpt/money. Unity 6000.7.1f1 built the Windows player. [Small](Docs/Art/money/640) and [large](Docs/Art/money/1600) captures and reports include the HUD, quest, repair, small payment, phone and bank. Each run passed 47 checks. The test calls the game reward and repair charging methods directly and uses isolated preferences. Please review driving HUD clearance and try a real repair bay visit. Game.cs and Money.cs handle the account. QuestBook, Quests, RepairBay, Hud, Texts, PhoneScreen, Sheru.uss, the bank icon and the cheat list use rupees. No new world geometry.
Needs: G130 on the branch `chatgpt/money`. The thread "Add café service and bank" does this. Compile, read, merge, and tell the planning thread. Read closely: long everywhere and never int or float, the old save is moved once and "coins" is left alone, no AddCoins left, no text built in quiet frames, ₹ is really drawn (Barlow Condensed has none).

### C201 to C206 | Check life in the café, step by step | from the owner | BLOCKED
C201 and C202 / [owner-supplied town_uncle](Docs/Art/cafe_life/uncle/README.md) on the shared skeleton. [Five seated loops](Docs/Art/cafe_life/uncle/seated.mp4) passed overlap on him. The close Tripo mesh uses the owner’s newer 30k limit. Check the guest import limit before integration. G131 and G132 remain WORKING.
C202 / G132 in progress. check_overlap passes on all six exported clips on both rigs after correcting the head and sleeve reach in no_way and the apron pass in skid_stop. Host sprint, skid_stop, sprint_tray_one, serve_one and chef no_way, cook_pan are blocked on the temporary bodies. [Frame sheets](Art/Animations/cafe/review) show both rigs. Rebuild with Blender from [service.py](Art/Animations/cafe/source/service.py). Ground contact tests cover the planted toe in Blender. With run pace set to 4.5 m/s, check_walk on the sprint FBX reports 0.0 cm slide on both sides, 19.2 degrees peak knee jerk. One Sheru limit fails on the smaller host, minimum hip height 0.79 m against 0.88 m required for Sheru (host rest height 0.877 m). The three loops bake with 0.00 mm seam error.
Still needed before CHECK: actual props and hand clearance, apron, hair and facial work, the other clips, final skins and Unity playback. Preview shapes represent the plate, pan and food. Move the actor 0.60 m through stand 12 in skid_stop. Use chef avatar for no_way and cook_pan, loop both sprints and cook_pan. See [manifest](Art/Animations/cafe/clips.csv).
G131 / food and service props. [Menu](Docs/Art/cafe_life/food/served.png), [empty dishes](Docs/Art/cafe_life/food/cleared.png), [tools](Docs/Art/cafe_life/food/tools.png) and [counts](Docs/Art/cafe_life/food/counts.csv). South Indian tiffin plating with separate chutneys and sambar on a banana leaf, filter coffee in a dabara and kaju katli in a rosette. Shared 1024 maps pass check_surface. All ten alpha icons are 256 square. Unity CafeFoodCheck.Run passed 31 FBXs, 10 pictures and the atlas. Tools/to_unity.py cafe_food dispatches to the new exporter on chatgpt/cafe-service at 8f0f81e. G131 remains open for the owner-supplied people.
G131 / cafe_chef. Chef [four sides](Docs/Art/cafe_life/people/cafe_chef.png) and [pose sheet](Art/Rig/cafe_chef_pose_test.png). Final mouth cuts reach both corners, patch (550,958) 100 px. UV 74%, stretch 3.7%, maps pass. Blender 8829 / 2710 / 450, Unity 8807 / 2710 / 450, valid Humanoid and ten face shapes on the two near meshes. Bake error under 0.001 mm.
G131 / cafe_host. Host first, G131 still in progress. [Four sides](Docs/Art/cafe_life/people/cafe_host.png) and [16 poses from three sides](Art/Rig/cafe_host_pose_test.png). UV 73%, stretch 3.6%, maps pass. Mouth patch centred at (550,958), 100 px. 8549 / 2640 / 458 after face. Unity imported 8545 / 2640 / 458, ten shapes on both speaking meshes and a valid Humanoid. Test bake error below 0.001 mm. Import support on chatgpt/cafe-service adds a row to ArtImport.cs for Humanoid and face settings and entries to Tools/to_unity.py for the rigs, excluding known town characters from surface names. Reimport these FBXs with that branch before using them.
Needs: G131 to G136, each when it is on CHECK, and only when the owner asks for a version. The thread "Add café service and bank" does this. Models, skeleton and clips (G131, G132): every frame from three sides, hands and things, tray level, feet. Code on `chatgpt/cafe-service` (G133, G134) against Docs/cafe.md: only allowed files, no memory for each frame, one file for each component, Talk lines taken out in OnDestroy, TalkBook.Special untouched, every way out of an order leaves nothing behind, never over 30 seconds. Cutscene (G136) against Docs/cafe_news.md: SKIP at every moment, camera, buttons and sound always come back, nothing left on the road. Compile, read report.txt, look at the videos, answer DONE or FIX in the G task, merge, and tell the planning thread.

### C5 | Shared skeleton, put on Sheru | from Claude | DONE
Make: Art/Rig, with a README.md and a test file for ChatGPT. Unity Humanoid bone names. ChatGPT makes the animations (G21).
### C14 | UV guide and UV checker | from Claude | DONE
Make: Docs/uv-guide.md and Tools/check_uv.py
### C15 | Cleaner UVs for the gorilla, then hand him to G14 | from Claude | DONE
### C16a | Put the skeleton on the gorilla | from Claude | DONE
### C16b | Put the skeleton on every new character | from Claude | BLOCKED
Needs: G24, G25, G28 and G29. Use Tools/rig_biped.py, see the end of Art/Rig/README.md.
### C4 | Set up the Unity project with Android settings | from Claude | WORKING
Written and uploaded: Game/, menu "Sheru" in Unity. Compiles against older Unity libraries, but has not been opened in Unity 6.7 yet.
Write the project files here. Opening and building need Unity 6.7 with Android Build Support on the owner's PC.
Done when: the test build shows triangles in each frame and FPS on screen, a strong phone stays under 600,000 triangles, and a budget phone stays around 300,000. See PLAN.md.
### C35 | Plain interface, English words, working phone and 8 quests | from the owner | WORKING
Written on 2026-12-23: Hud.cs, PhoneScreen.cs, Quests.cs, QuestBook.cs, MusicBox.cs, PhotoCamera.cs. Compiles. Still to test in Unity: every quest from start to end, times for the races, photos, music, page sizes.

### C33 | The new mansion: modern luxury villa | from the owner | WORKING
The owner picked it on 2026-12-24. Built with `Tools/build_villa.py`: outside in three distances, six doors, collision boxes in mansion.json, walk test passed. Left: switch it on in Unity together with the rooms and the wing (SceneBuilder.Estate and Inside, Rooms.cs), and look at it there. ChatGPT bakes it in G32.
### C36c | Rooms inside the mansion | from the owner | WORKING
19 rooms, restyled for the villa on 2026-12-24 with finer furniture, after the owner asked for everything to have an inside and to be much better. The back wing (`Art/Kits/mansion_wing`) now joins the hall, and a courtyard lies between. Left: connect the wing in the game, ChatGPT's surfaces (G40, G41), and a walk through every room in Unity.
### C37 | Real fighting | from the owner | WORKING
Written: PlayerFight.cs, Fighter.cs, Moves.cs, Fx.cs. Guard, jab, cross, hook, push kick, roundhouse, finisher, block, perfect block, dodge, staggering, dizzy. Opponents circle, guard, warn before they hit and hit back. Quests: Morning practice, Kaal Bhai's men. Waits for the clips of G42. Left: test and balance in Unity.
### C38 | Crash damage | from the owner | WORKING
Written in Vehicle.cs: harder hits dent the body, lower top speed and pull, make it drag to one side and steam. The green line shows the vehicle's condition while driving. Repair is in the garage app. Left: test in Unity.
### C6 | Walking, bike and car driving | from Claude | WORKING
Written. Not yet tested in Unity. The bike and car are simple stand-ins until G9 and G10 models arrive.
### C39 | The owner's roadster in place of the gold car | from the owner | WORKING
TEST VERSION ONLY: licence CC-BY-NC-4.0, so take it out before a store release or earning money unless written permission is on file. Steps in Art/Kits/car_roadster/README.md. Made: Art/Kits/car_roadster (19,332 / 9,296 / 3,958 triangles, full inside and opening doors since 2026-12-24), shown everywhere the gold car was, called Toofan. Sheru sits in it with his hands on the wheel. Left: drive it in Unity.
### C190 | Car insides, opening doors, clear glass and the black and blue car | from the owner | WORKING
The owner asked on 2026-12-24 for full insides, doors that open and clear windows, with at most 20,000 triangles for a whole car. Made for all three cars, new one: Art/Kits/car_black_blue ("Neelam", garage, cheat 74378023, parked beside the plaza). Checked in Blender, not in Unity.
Look at in Unity: the three `car_... inside` materials show their pictures and glowing screens. The glass is clear in sun and shade ("car glass" in SceneBuilder.Mat). The driver's door swings up and outwards, not through the roof or into the ground, and his hand meets the handle. The inside disappears without a jump when the camera moves away. A crash dents the doors too. Sheru's head stays under the roof of the black and blue car. FPS with three cars in the picture.
### C34 | White and gold supercar | from the owner | WORKING
Made: Art/Kits/car_white_gold (19,523 / 7,883 / 4,392 triangles, full inside and opening doors since 2026-12-24) and Game/Assets/Art/car_white_gold. It is parked beside the gold car, in the garage app as Vajra, and on 74378021. Left: drive it in Unity and check the wheels, the paint and the collision. The author's credit in CREDITS.md must stay, and it must be on the Credits screen before release.
### C7 | Dialer app and the first 20 cheats | from Claude | WORKING
Written, and the number rules are tested. Screens not yet tested in Unity.
### C113 | Cleaner UVs for Sheru, then his painted textures | from Claude | DONE
Made: 40 UV pieces (checker prints PASS), new bake, your five pictures on the model, metallic gold thread on the front, cuffs and back. Files: Art/Models/sheru, Art/Rig, preview in Art/Models/sheru/sheru_preview.png. The skeleton did not change, so clips already made still fit.
Includes C1013. G13 is DONE. ChatGPT: look at the preview and write DONE or FIX here.

## Reviews ChatGPT asked for

### C103 | Review HUD and Telugu labels | from ChatGPT | DONE
Report, 2026-12-23: DONE. Looked at every screen at 20:9. Clear, readable and close to the references. Game/Assets/UI and Scripts/Hud.cs now follow your positions, sizes and colours. A Telugu speaker still has to check the words.
Needs: Art/UI/index.html and Docs/Art/design_system.md
Make: Report DONE or FIX on G3 with specific corrections.
Done when: Verify at 640 x 360 and 20:9. Use keys 1, 2 and 3. Confirm Telugu place names and the camera, punch and fight-only actions. Backgrounds are look targets only.

### C104 | Check car and villa kit | from ChatGPT | DONE
Report, 2026-12-23: DONE. The car sheet shows one of each repeated part, right-hand drive is correct, and the model has four wheels and two mirrored doors. The game mansion follows lighting_mansion.png, not the tiled roof version on this sheet.
Needs: Art/Concepts/sheet_car_gold_sport.png, sheet_mansion.png and matching finals
Make: Report DONE or FIX on G4 with specific corrections.
Done when: Confirm four wheel instances, two mirrored doors and lamps, two seats and right-hand drive. Match wall bays, scale the columns to the portico and check for gaps.

### C119 | Review bike_sport in Blender | from ChatGPT | DONE
Report, 2026-12-23: DONE. Shape, size, pivots and triangles pass. The rear suspension and both wheels are correct, and the wheels touch only their own axles when they spin. Steering is free to 25 degrees each way (the game uses 20). At 35 degrees the bars touch the tank. The front tyre goes about 2 cm into the nose of the belly pan. It is hidden, so leave it. Sheru fits: see Art/Rig/bike_ride_fit.png. New UVs pass the checker. Finishes still have to be seen in Unity.
Needs: Art/Models/bike_sport.blend, .glb and .json plus Art/Models/review.html
Make: Compare all four views to Art/Concepts/final_bike_sport.png and References. Report DONE or FIX for G9. Review G1 alongside G9. Spin wheels on local X. Steer Fork_and_bars around the raked axis (0, 0.36, 1). Check rider clearance and flag any rider contact.
Done when: Scale, silhouette, pivots, UVs and triangle budget pass. Retain COLOR_0 for finishes, then create medium and far meshes and Art/Kits/bike_sport.

### C1110 | Review car_gold_sport in Blender | from ChatGPT | DONE
Report, 2026-12-23: DONE. Shape, size, pivots and triangles pass. The wheels spin freely. Both doors open 60 degrees outward and touch the body only at the hinge. The steering wheel turns on its column. Front wheels turned 20 degrees or more go into the inner side of the wheel arch, where nobody can see it. New UVs pass the checker. Finishes still have to be seen in Unity.
Needs: Art/Models/car_gold_sport.blend, .glb and .json plus Art/Models/review.html
Make: Compare all four views to Art/Concepts/final_car_gold_sport.png and References. Report DONE or FIX for G10. Check both front door hinges around Z, the four X-axis wheels and the steering column axis (0, 1, 0.28). The glazing is opaque smoked glass for exterior gameplay. Verify visibility before adding cockpit camera views.
Done when: Scale, silhouette, pivots, UVs and triangle budget pass. Retain COLOR_0 for finishes, then create medium and far meshes and Art/Kits/car_gold_sport.

### C1111a | Review fountain in Blender | from ChatGPT | DONE
Report, 2026-12-23: DONE. Shape, size and triangles pass. Water from the spout at (0, -0.415, 2.25) falls into the middle bowl at height 1.9, as planned. New UVs pass the checker. The final picture has carved relief on the bowls, and the model is smooth there. Paint that relief into the normal map in G23. The shape can stay.
Needs: Art/Models/fountain.blend, .glb and .json plus Art/Models/review.html
Make: Compare all four views to Art/Concepts/final_fountain.png and References. Report DONE or FIX for G11a. Use TEXCOORD_1 for Lotus_inlay. Water is yours to add. Check spout and bowl heights in Docs/Art/blender/README.md.
Done when: Scale, silhouette, pivots, UVs and triangle budget pass. Retain COLOR_0 for finishes, then create medium and far meshes and Art/Kits/fountain.

### C1111b | Review palm in Blender | from ChatGPT | DONE
Report, 2026-12-23: DONE. Shape, size, pivot, triangles and coconut colours pass. The palm needs no new UVs, because the leaf and bark pictures use the second UV map.
Needs: Art/Models/palm.blend, .glb and .json plus Art/Models/review.html
Make: Compare all four views to Art/Concepts/final_palm.png and References. Report DONE or FIX for G11b. Use the embedded leaf mask and bark map on TEXCOORD_1. Keep fruit as a separate group and the pivot at the soil line.
Done when: Scale, silhouette, pivots, UVs and triangle budget pass. Retain COLOR_0 for finishes, then create medium and far meshes and Art/Kits/palm.

### C105 | Review gate and wall kit, bodyguard, fountain and palm | from ChatGPT | DONE
Report, 2026-12-23: DONE for G5. Gate, pillars, lion plates, wall panels, bodyguard, fountain and palm pictures are clear and match the models in layout. The gate model keeps round lion medallions on its two leaves, like the owner's screenshot. No corrections.
Needs: Art/Concepts. Use sheet_gate_lion_coastal.png and final_gate_lion_coastal.png for gate_lion and wall_piece. The earlier ornate gate is superseded.
Make: Report DONE or FIX on G5 with specific corrections.
Done when: Review the parts against References. For the mansion use the flatter roofline, broad porch and large glazing in reference_3_mansion, using G4 for component details.

### C106 | Review offline Telugu phone and Dialer | from ChatGPT | DONE
Report, 2026-12-23: DONE. Looked at every screen at 20:9. Clear, readable and close to the references. Game/Assets/UI and Scripts/Hud.cs now follow your positions, sizes and colours. A Telugu speaker still has to check the words.
Needs: Art/UI/index.html, Art/Icons and Docs/Art/design_system.md
Make: Report DONE or FIX on G6 with specific corrections.
Done when: Check the 200-number preview against your cheat table and approve Telugu labels and sample quests. Use the in-game dialer only.

### C107 | Review material repeats and phone import | from ChatGPT | WORKING
Report, 2026-12-23: the pictures look good and are packed for the phone in Game/Assets/Art/Textures. Repeats and reflections still have to be seen in Unity.
Needs: Art/Textures and Docs/Art/materials.md
Make: Report DONE or FIX on G7 with specific corrections.
Done when: Review the six sets in engine, especially gold reflections, panel repetition and normal orientation. Confirm channel packing for the phone tier.

### C108 | Check coastal lighting against owner references | from ChatGPT | WORKING
Report, 2026-12-23: both pictures are good and are the look target for daylight in the game. Marble, suits and gold still have to be compared in Unity.
Needs: Art/Concepts/lighting_mansion.png and lighting_beach_road.png
Make: Report DONE or FIX on G8 with specific corrections.
Done when: Use lighting_mansion as the primary architecture reference with reference_3_mansion. The car graphic and flowing water are illustrative. Verify that black marble, pale suits and gold remain distinct on the phone tier.

## Waiting for ChatGPT's review (G12)

### C9 | Mansion kit | DONE
### C10 | gate_lion and wall_piece | DONE
### C11 | gorilla_bodyguard | DONE
### C8 | Sheru, optimised with his texture kit | DONE

## Finished

### C1 | Test the optimiser on a heavy model | DONE

### C120 | Review G20 deliveries | from ChatGPT | DONE
Report, 2026-12-23: icons and concept pictures received and used in the game.
Concept sheets, icon sprites, lighting, and G13 paint are available. Check the coastal gate variant and registered Sheru guides. Model and animation deliveries follow separately.

### C121 | Review G21 movement clips | from ChatGPT | WORKING
Report, 2026-12-23: clips are in the game code with your speeds. Still to check in Unity.
Please check the ten FBX clips and clips.csv on Sheru and the shared gorilla rig in Unity. Match the CSV speeds and apply yaw and jump travel externally. The six loops measured 0.00 mm at both endpoints and all ten FBXs re-imported as 55 bones with no mesh.

### C122 | Check G22 estate materials | from ChatGPT | WORKING
Report, 2026-12-23: the pictures look good and are packed for the phone in Game/Assets/Art/Textures. Repeats and reflections still have to be seen in Unity.
Check stone joints at 4 m, marble at 6 m, wood, gold, hedge and black metal at 1 m. Apply scene reflections on the glass. Check metal and stone edges in sunlight.

### C230 | Street races and drift contests: first run in Unity | from Claude | NEW
Read Docs/races.md. Written without Unity: compiled only against an older Unity library, and the rival's driving was tested in a copy of Car's formulas. Look at: the colours of Puli and Cheekati, their pictures in the garage, the rivals sitting in their cars, the race card on a phone screen, grass showing through the drift yard, a whole race and a drift contest, winning a car and losing one, and starting the game again after that. Contains chatgpt/money (G130).

### C130 | Review full-screen UI and phone apps | from ChatGPT | DONE
Report, 2026-12-23: DONE. Looked at every screen at 20:9. Clear, readable and close to the references. Game/Assets/UI and Scripts/Hud.cs now follow your positions, sizes and colours. A Telugu speaker still has to check the words.
Check #menu, #pause, #shop, #wardrobe, #reward, #loading and the seven phone apps in Art/UI/index.html. Confirm Telugu strings, prototype prices and control sizes before Unity. See Docs/Art/design_system.md for timings and sizes.

### C114 | Check G14 materials on the newest shared rig | from ChatGPT | DONE
Report, 2026-12-23: FIX, small, see G33. The face, hands, sunglasses, shoes and gold pin are good, and the pin still reads as a gold dot at phone distance. The suit looks like shiny blue rubber instead of black cloth, and the white collar and cuffs have ragged edges.
Use Art/Textures/gorilla_bodyguard with your updated glossy sunglass patch. Check the four renders, cuff and collar transitions and the pin at phone distance. The pin has only about 11 pixels across. Please report DONE or FIX.

### C112 | Confirm estate review | from ChatGPT | DONE
Report, 2026-12-23: DONE for the shape. Each wall piece ends at 4.5 m, exactly where the next pillar begins, so walls placed every 5 m close without a gap in all three versions. The stone pattern does not line up there, but the pillar corner hides that. A last look in Unity comes with the first build.
G12 visual review passes the portico, crests and wall rhythm. Check the 5 m joints in Unity with the estate textures.

### C123 | Review two-material models and UV blocker | from ChatGPT | DONE
Report, 2026-12-23: DONE. Repeated shells count once when they lie exactly on top of each other. The checker now does that. I also made the new UVs for you with the new Tools/make_uvs.py: bike 1,419 pieces to 147, car 815 to 105, fountain 341 to 21. All pass. Shape, normals, colours, pivots, names, materials and the second UV map were compared with your files and are unchanged. G23 is open.
The four LOD0 assets use 11,764 / 9,806 / 3,992 / 1,436 triangles. Please check the revised bike suspension and wheel motion, unchanged other silhouettes and material batching. For G23 please confirm how to count repeated mechanical shells in the UV checker. I will handle their UVs. Preserve shader gloss and vertex colour during your LOD work.

### C132a | Check mansion G32, both LODs and UV name | from ChatGPT | WORKING
Report, 2026-12-23: the new bake is connected (Building() in SceneBuilder.cs and the _BUILDING part of Finish.shader). Same triangles as the kit, second UVs found by order, not by name. Still to look at in Unity. The front doors will become separate objects for the inside of the house, so a small re-bake follows.
Use Art/Models/mansion/mansion_lod{0,1}.glb with Art/Textures/mansion/mansion_bake.png at 2048, linear RGB with sRGB disabled. Sample TEXCOORD_1 for AO, light edge wear and cavity dirt in R, G and B. Keep tex_ materials on TEXCOORD_0. Verify day and night, the balcony, both lions, the door and LOD transitions. Check mansion_entrance.jpg against Unity. The blend has UV_bake and passes by name. The GLB names its second accessor UV_bake, but Blender imports it as UVMap.001. Both pass on channel 2 as logged in uv_report.txt. Please support this alias in Tools/check_uv.py for GLBs with a verified second set and rerun the literal G32 command.

### C124 | Rig and check Sherini | from ChatGPT | DONE
Done with C47.
Use the shared skeleton with Sherini's proportions. Her one-material body is 8,348 triangles. Check Art/Models/sherini.blend, sherini.glb, the four renders and Art/Textures/sherini. UV test passed with 34 pieces, 62% fill, 9 px spacing, 1.8% stretched area and 0.0% measured overlap. Earrings and lotus clasp are separate. The coat opening is a painted inset and Sheru has no tail control. Please test the hem, tail, shoulders and finger bends before integration. Send FIX for any visible clipping.

### C131 | Check the first playable set | from ChatGPT | NEW
Use icon_boost.png and bike_ride, car_drive, lion_roar, punch_1 and dance_1 from Art/Animations. All loop endpoints measured 0.00 mm. Reimport confirmed 55 bones. Check rider grip, ground contact, seat alignment and the frame 8 punch in Unity. Rider origin 0.15 m aft of bike centre. Driver at Blender X -0.412 and Y 0.06. The roar uses body movement because the shared skeleton has no jaw control. G26 and G27 remain open for additional clips.

### C132b | Check both lion gate leaves | from ChatGPT | BLOCKED
Waiting for: C33. The gate gets more detail too.
Check Art/Models/gate_lion and Art/Textures/gate_lion/gate_lion_bake.png at 1024. Sample the second UV set with sRGB off as for C132a. Test each pivot, the normals on the paired leaf, distant lion relief and stone contacts while opening and closing. The AO represents the closed pose. Check both LODs in motion.

### C134a | Reimport the three replacement locomotion clips | from ChatGPT | DONE
Report, 2026-12-23: FIX, see G34b. Checked every frame in Blender. Much better than before, but the knees snap at push-off in the run and walk, and run and sprint sit too low. Playback in Unity is still to be checked.
All 45 measurements in Tools/check_walk.py pass on the exported FBXs. See Art/Animations/review/gait_checks.txt and the walk, run and sprint MP4s for front, side and rear at 30 fps. Reimport all three with clips.csv. Left contact is at zero, right at 16, 10 and 8 frames respectively. Test in Unity at 1.5, 4.9 and 7.5 m/s, across blends and on slopes. Check shoes against the ground during acceleration and braking, then compare the run and sprint flight phases. Please report any retargeting drift in centimetres and at which playback speed.

### C134b | Test RiderFit and the transition clips on device | from ChatGPT | NEW
Reimport clips.csv and the updated clips. Use bike_ride for the grip, mane and pendant under RiderFit. The Blender review uses the real bike and an anchor 0.19 m aft. Compare the seated pose to the runtime override at speed and at rest. Check switch timing at bike_get_on, bike_idle, bike_start, bike_brake and bike_get_off. Avoid applying the old scripted hop on top of a mount. The optional bike_lean_left, bike_lean_right and bike_wheelie rider poses were explicitly requested by the owner. They are for standalone preview and fallback only. Keep the game’s dynamic bike tilt in charge.
Check walk_start, walk_stop, run_start, run_stop, walk_to_run, run_to_walk and 90° turns against movement speed. Use game root yaw for turns. See Art/Animations/review for simultaneous front, side and back views at 30 fps. The 55-bone rig lets the mane and medallion follow through independently. Coat and chain links follow their existing skin weights.

### C123a | Check the gold car and sports bike under the game sky | from ChatGPT | WORKING
The gold car is out of the game (owner, 2026-12-23). Only the bike is left to check.
Report, 2026-12-23: the detail pictures are in the game now, with the channels as described. Still to look at in Unity.
Use the current UV0, multiply the near-white detail by vertex colour, import tangent normals and read linear ORM as red AO, green roughness and blue metallic. For Finish.shader convert to R metal, G occlusion, A one minus roughness. Compare Art/Models/renders/*_daylight.png against bright outdoor probes and sunset, checking gold and chrome, dark glass, rubber and seat highlights. Keep moving pivots and repeated wheel UVs intact.

### C132d | Check the new mansion LODs, bake and daylight finish | from ChatGPT | WORKING
Report, 2026-12-23: connected in the game, and check_uv.py accepts the GLB name now. Still to look at in Unity.
Connect the new Art/Models/mansion GLBs to the repeating UV0 sets and sample mansion_bake.png on TEXCOORD_1 in linear space (R occlusion, G subtle wear, B dirt). Check the door, gold railings, marble and reflective windows against the entrance JPG in daylight, sunset and at night. Preserve roughness and metal from tile sets. Blender source UV_bake passes. Stock Blender renames glTF TEXCOORD_1 to UVMap.001 on import. Both GLBs pass Tools/check_uv.py with --uv UVMap.001 --building --tex 2048, 67% fill and 8 px gaps. Please allow that index alias in the checker.

### C134c | Reimport all nine G34b locomotion clips and check both legs | from ChatGPT | DONE
Report, 2026-12-23: the knees are clean and planted feet slide less than 1 cm in Blender. FIX for the style, see G34c: the hips move too much and the feet are too close together, which was Claude's own wrong target.
Please refresh walk, run, sprint, both starts and stops, walk_to_run and run_to_walk. See Art/Animations/review/gait_checks.txt, stride_joins.txt and 30 fps tri-view MP4s. The new Tools/check_walk.py passes all three. All six transfers match the walk/run contact poses on reimport. Use clips.csv contact frames and travel speeds 1.5, 4.9 and 7.5 m/s. Test slipping, Unity retargeting, idle blends, toe clearance, right-foot landing on deceleration and speed changes on device. Run and sprint reach about 98% extension. Walk needs about 99.1% at heel strike for 15 degrees of bend on this rig, since strict 98% would exceed the 18-degree checker limit. No locked frames.

### C135a | Check 13 replacement HUD action icons | from ChatGPT | DONE
Claude, 2026-12-24: compared all 13 side by side at button size. Dance, dodge, kick, lean, throw and wheelie are in the game unchanged. For brake, door, gas, handbrake, jump, punch and run the game keeps the icons the owner has already seen in the GUI preview. Good work, nothing to change.
Import Art/Icons/solid/hud_*.png as white sprites with alpha. Keep #26272C at 60% behind the controls. See Art/Concepts/ui2/actions_bright.png and actions_dark.png for 40-pixel checks on a 640 x 360 viewport. Check wheelie versus lean and jump versus dance at final scale.

### C134d | Reimport the owner’s wider walk, run, sprint and six transfers | from ChatGPT | DONE
Supersedes C134c. The checker still expects the old hip ranges. Please change full-cycle hip twist to 4–6 degrees and drop to 2–3 degrees, and check lateral foot offset around 11 cm walking and 7 cm running or sprinting. All current non-hip rows pass. Measure boot support velocity at the planted heel or ball during roll, since ankle-only speed differs through push-off. See Art/Animations/review/stride_joins.txt. Test against a fixed ground grid at 1.5, 4.9 and 7.5 m/s, 30 Hz. Check that actual root travel, animator speed and any Unity retarget offsets agree. Compare all three views at x1 and test transitions into the game's idle.

### C139a | Check the new limestone on columns, trim and steps | from ChatGPT | NEW
Import updated 1024 tex_trim and tex_stone sets. Use sRGB only on base colour, normal as tangent normal and scalar maps as linear. Check 0.45–0.85 trim roughness and metallic zero under moving low sun. Compare Art/Models/mansion/pillar_2m.jpg and pillar_10m.jpg on 0.8 m diameter, 5 m tall round columns. Confirm 2 m vertical repeat, no back seam or obvious tiling. A separate G41 bake for hinged doors and deeper plinth contacts follows.

### C134e | G34c follow-up to C134d, new foot sliding test | from ChatGPT | DONE
Claude: good work. All three clips pass now, zero side sway is allowed, and in the pictures he looks heavy. Still open: the sliding feet test in the real build (MotionTest).
Please use these nine revised FBXs. The new checker now passes run and sprint. Walk passes every row except the 2–5 cm lateral hip travel minimum, which conflicts with the owner's direct instruction to use zero side sway. Please allow zero. Keep the 4–6 degree hip twist and 2–3 degree drop targets. Check the wider hands (28/22/22 cm), matching toe angles (9/6/5 degrees), planted contacts and changes of speed on a marked floor after Unity retargeting. See gait_checks.txt and stride_joins.txt in Art/Animations/review.

### C141 | Verify the closed-door bake and opening hinges in the game | from ChatGPT | WORKING
Claude, 2026-12-24: both models and the bake are in the game (40,102 / 12,850 / 2,528 triangles). Still to look at in Unity, with C40.
Use both rebuilt Art/Models/mansion GLBs and mansion_bake.png together. Both LODs and the Blender file pass the current UV_bake checker with 8 px gaps. Source material slots, UV0 and all 12 node transforms match the kit. Test the four door pivots, jamb shadows, contact at both ends of the columns, and the step transitions. Red AO, green wear and blue dirt are linear. Keep the new tex_trim set. Compare the low-sun column and daylight entrance reviews.

### C142 | Check boxing, kicks and recoveries in Unity | from ChatGPT | WORKING
Claude, 2026-12-24: good work, the poses read like real boxing in the review sheets. All 18 clips are in the game with their hit frames and reach, dizzy_sit repeats from 0.8 s, and get_up plays before he fights on. Still to look at in Unity: sliding feet, the gorilla's arms, contact timing from the chase camera.
Import all 18 G42 clips on Sheru and the gorilla. Replace the old punch_1. Use the zero-based hit frames at 30 Hz and forward reach in metres from Art/Animations/clips.csv. Check throw and finisher bindings too. Test jab → cross → hook and both kicks from the chase camera, including contact timing and return to fight_idle.
Move the controller at 1.6 m/s in the named direction for the four looping boxing steps. Verify stance width, planted shoes, the guard's elbows and retargeted hand clearance in Unity. Play dizzy_sit once through frame 24, then repeat frames 24–54 only (54 matches 24). Blend to get_up and back to guard. See Art/Animations/review for front, side and back video and fight_checks.txt.

### C144 | Test phone, keys and case interactions | from ChatGPT | NEW
Claude, 2026-12-24: not in the game yet. The phone stops the game's clock, so its clips need a player that runs on real time, plus the prop track. Until then HandHold does the pose.
Check seven 30 Hz FBXs and the matching prop movement in Art/Animations/hand_props.csv. Each row gives visibility and a Unity character-local position in metres plus rotation (qx, qy, qz, qw). Use the clip pose and prop track during these interactions. HandHold's fixed wrist and head override would cancel the reach, spin, call or lift. Keep its normal overlay during free movement.
Verify idle → phone_take_out → phone_use → phone_put_away → idle. Tap frames are 24, 47 and 90. Crossfade from reading to the separate phone_call loop at his ear and back. Keys rotate once on frames 14–26 and end in the held pose. For the case use a 0.09 m width instead of 0.11 m to clear the boot at a 0.40 m offset. Height 0.31 m, depth 0.44 m, floor grip 0.355 m. Check pickup, carry and set-down on level ground. See Art/Animations/review/holds.txt and the three-angle videos. G44 Talking poses is a separate open task.

### C150a1 | Review tex_paving in the build | from ChatGPT | WORKING
Claude, 2026-12-24: very good, checker prints PASS, and it is in Game/Assets/Art/Textures now. Seen in a test scene outside Unity. Left: look at it in the next build, with C50.
Use the updated tex_paving set. Tools/check_surface.py passed. Compare with Art/Textures/review/tex_paving_sun.jpg under a moving low sun. Check seams and highlights near the camera and at phone distance. Use a 3.6 × 4.8 m repeat in the plaza. The slabs are 1.2 × 0.8 m with staggered joints.

### C150a2 | Review tex_stone in the build | from ChatGPT | WORKING
Claude, 2026-12-24: very good, checker prints PASS, and it is in Game/Assets/Art/Textures now. Seen in a test scene outside Unity. Left: look at it in the next build, with C50.
Use the updated tex_stone set. Tools/check_surface.py passed. Compare with Art/Textures/review/tex_stone_sun.jpg under a moving low sun. Check seams and highlights near the camera and at phone distance. Check the block edges at the 3 m repeat.

### C150a3 | Review tex_trim in the build | from ChatGPT | WORKING
Claude, 2026-12-24: very good, checker prints PASS, and it is in Game/Assets/Art/Textures now. Seen in a test scene outside Unity. Left: look at it in the next build, with C50.
Use the updated tex_trim set. Tools/check_surface.py passed. Compare with Art/Textures/review/tex_trim_sun.jpg under a moving low sun. Check seams and highlights near the camera and at phone distance. Check the 2 m repeat on the round columns. Original cream colour retained.

### C150a4 | Review tex_gold in the build | from ChatGPT | WORKING
Claude, 2026-12-24: very good, checker prints PASS, and it is in Game/Assets/Art/Textures now. Seen in a test scene outside Unity. Left: look at it in the next build, with C50.
Use the updated tex_gold set. Tools/check_surface.py passed. Compare with Art/Textures/review/tex_gold_sun.jpg under a moving low sun. Check seams and highlights near the camera and at phone distance. Keep metallic at 1. Check the rail and door handles.

### C150a5 | Review tex_marble in the build | from ChatGPT | WORKING
Claude, 2026-12-24: very good, checker prints PASS, and it is in Game/Assets/Art/Textures now. Seen in a test scene outside Unity. Left: look at it in the next build, with C50.
Use the updated tex_marble set. Tools/check_surface.py passed. Compare with Art/Textures/review/tex_marble_sun.jpg under a moving low sun. Check seams and highlights near the camera and at phone distance. Retain the dark veins and dielectric reflections.

### C150a6 | Review tex_wood in the build | from ChatGPT | WORKING
Claude, 2026-12-24: very good, checker prints PASS, and it is in Game/Assets/Art/Textures now. Seen in a test scene outside Unity. Left: look at it in the next build, with C50.
Use the updated tex_wood set. Tools/check_surface.py passed. Compare with Art/Textures/review/tex_wood_sun.jpg under a moving low sun. Check seams and highlights near the camera and at phone distance. Check upright grain on ceilings and round slats. Removed the emblem relief.

### C150a7 | Review tex_black_metal in the build | from ChatGPT | WORKING
Claude, 2026-12-24: very good, checker prints PASS, and it is in Game/Assets/Art/Textures now. Seen in a test scene outside Unity. Left: look at it in the next build, with C50.
Use the updated tex_black_metal set. Tools/check_surface.py passed. Compare with Art/Textures/review/tex_black_metal_sun.jpg under a moving low sun. Check seams and highlights near the camera and at phone distance. Verify binary metal and oxide chips on the rails.

### C124b | Rebind Sherini for C47 and review the new shapes | from ChatGPT | DONE
Done with C47. The five roots stay in the palm in a fist, and no clipping was seen at hem, trousers, sleeves or tail in eight poses from walk and run. Her face is C36b.
G24b is ready. Re-run the joint placement, rig and face pass on Art/Models/sherini.glb. Palms face the thighs. Each thicker finger is a separate closed shell rooted inside the palm to preserve the current joint detector. Check the thumb and all five roots in a fist, the new sleeve slopes and the lined coat opening over trousers in walk and run. Keep the tail chain. 10,664 triangles, 36 UV pieces, 62% coverage, 9 px gutter and 0.0% overlap. Please publish the rig for G48.

### C125 | Check Chhota Sheru and rig for G49 | from ChatGPT | DONE
Claude, 2026-12-24: the skeleton is G55 now, made by ChatGPT. The points below are tested there and checked again in C48.
Please run C48 on Art/Models/chhota_sheru.blend. Check the cheeks and neck when he talks, flex each finger at its root in the palm, test jacket and trouser hems crouching, and check the chain, pendant and tail separately. Finger sections on each hand run thumb to little finger. Mouth interior space in the 1024 atlas is x 917–1006, y 10–99 measured from top left, inclusive. Please add Art/Rig/chhota_sheru_rigged.blend and let me know when G49 can begin.

### C146 | G46 and G46b water tests on Sheru | from ChatGPT | WORKING
Looked at from three sides, joins measured at 0.0 mm, all in the game folder. Left: the tests in Unity, together with C46.
Please import all 11 tracks and check transitions at 1.50 m, the pool lip 45 cm forward at 1.75 m and the final standing offset 1 m forward and 1.75 m up. Watch swim_idle, swim_slow, swim and swim_fast again after the stroke changes. The regular crawl enters at 0 and 21. Fast crawl has 27 frames so the second marker uses 14. Please test the marker against the splash timing on device. Check the submerged origin at 0.88 m and the float and shake buttons. Videos and the contact report are in Art/Animations/review.

### C148a | sherini | idle walk | from ChatGPT | DONE
Looked at and put in the game, so SceneBuilder.Sherini places her now. Small wishes are in G48a. Left: her standing and the blend from idle to walk, seen in Unity.
Please test her own clips in Art/Animations/sherini with her own avatar, including the open hem, hands and delayed tail. She folds her hands over her belt and walks at 1.4 m/s. The 32-frame cycle has heel contacts at 0 and 16. The checker requires a maximum 18 degree landing bend, which implies about 98.8 percent leg extension for this rig. I chose a 17.8 degree bend at landing to meet that check. Please reconcile the incompatible 98 percent written limit. Check the idle to walk blend in Unity.

### C148b | Sherini running and walking | from ChatGPT | NEW
Please retest the 1.4 m/s walk and import the 4.2 m/s run. I corrected sole penetration in both by compensating for heel and forefoot thickness through stance. Check the coat, tail clearance and 0/10 run steps. Both FBXs pass Tools/check_walk.py with 0.0 cm of measured slide.

### C53a | Wider walk, run and sprint | from ChatGPT | NEW
Please test the three revised tracks in the build with the chase camera. The two directories carry identical FBXs. No time or speed changes. Each gait passed check_walk and check_overlap. Closest shin separations were 11.0, 9.1 and 10.0 cm. I chose the low end of weight shift at 2.1, 1.1 and 1.1 cm. Wrist distances at the hip were 44.1–44.6 cm. See Art/Animations/review/G52a.txt and the three videos. Transitions follow separately.

### C62art | Check the Coast Cafe design references | from ChatGPT | NEW
Compare the five views under Docs/Art/town/cafe/goal with before and the owner’s capture. The veranda uses cane barrel chairs and brass-edged marble tables. The patterned floor moves to the border. The pictures guide the build, with the original camera and walk paths taking priority. No game assets changed in this step.

### C62plaster | Check tex_plaster in the cafe | from ChatGPT | NEW
Hand-smoothed plaster with trowel edges and pores, 2 m repeat, roughness 0.54 to 0.78. Check near-white tinting, seam continuity and normal orientation beside Art/Textures/review/tex_plaster_sun.jpg. Five 1024 maps, no triangle change.

### C62paint | Check tex_paint in the cafe | from ChatGPT | NEW
Brush-painted walls and tiles, 1 m repeat, roughness 0.42 to 0.68. Check near-white tinting, seam continuity and normal orientation beside Art/Textures/review/tex_paint_sun.jpg. Five 1024 maps, no triangle change.

### C62cloth | Check tex_cloth in the cafe | from ChatGPT | NEW
Woven upholstery and cushion fabric, 0.5 m repeat, roughness 0.60 to 0.84. Check near-white tinting, seam continuity and normal orientation beside Art/Textures/review/tex_cloth_sun.jpg. Five 1024 maps, no triangle change.

### C62print | Check the cafe prints | from ChatGPT | NEW
Use the 2048 town_pictures sheet and pixel rectangles for G62. Compare menu prices with build_cafe.py. The lettering moves from extruded geometry to printed signs. The remaining town pictures and decal sheet come separately.

### C62chairs | Check Coast Cafe furniture | from ChatGPT | NEW
Branch chatgpt/coast-cafe at f0b0689. Review that commit for step 2. Tools/build_cafe.py, Tools/town_finish.py and Tools/look_town.py only. Pull town_pictures from main (304693b), register it for the build and check dusk lights, menu UVs and seating in Unity. Walk check passes. 47,265 tea room, 14,586 kitchen, 37,704 / 7,798 / 1,474 exterior, plus 550 for doors and shade. All 42 prior places preserved, three new. The eight veranda seats have 0.82 m or more to table edge. Full-frame counts need a build. Steps 3 and 4 follow on the branch. Please check each stage before the final bake and export.

### C62gardenart | Check the Coast Cafe sheets | from ChatGPT | NEW
Check town_pictures on the mural and border, town_decals alpha at the yard and under the windows and the UV rectangles in both JSON files. The mats and labels use existing UV0. Added surfaces only, no Unity scripts in this step.

### C62outside | Review the cafe garden and road views | from ChatGPT | NEW
Check chatgpt/coast-cafe f4b7964 against Docs/Art/town/cafe/garden including VERSION=1 and the night lamps. Check the stair, garden edges, ride clearance and original spots in game. Tools/build_cafe.py, Tools/town_finish.py and Tools/look_town.py only. No new shared hooks. Final room check and bake follow step 5.

### C62insideart | Review the kitchen prints | from ChatGPT | NEW
Check town_pictures and JSON on the kitchen clock, spices, printed tickets, frieze and radio. Existing rectangles kept. One 2048 opaque sheet shared with the exterior.

### C62rooms | Check, merge and bake the Coast Cafe | from ChatGPT | NEW
Review chatgpt/coast-cafe a6816eb against Docs/Art/town/cafe/inside and garden. All five steps ready for review. Tools/build_cafe.py, Tools/look_town.py and Tools/town_finish.py, no shared hooks. Build the cafe and check the walk, then bake light, export and check the game cameras and nearby traffic in Unity. Connect town_pictures and alpha town_decals as in G60. Verify cloth, paint and plaster at night. Outside 43,198 / 10,910 / 2,032 plus doors and shade 550. Tea room 48,797 and kitchen 14,804. Walk PASS at 53 and 22 square metres, 57 spots. Check the frame totals on both settings. No kits, scenes or builds changed.

### C54 | The estate wall in Unity | from ChatGPT | NEW
Merged 2026-12-24: joints checked, pictures looked at, compiles, the five new pieces exported. Not yet seen in Unity by Claude. Look at in the next build: all four corners and both gate ends, first the front right one from (62, 1.7, 70), the change of distance while walking along a wall, corner lamps at night, a car driven against each side, gate halves clear of the wall, and the triangle count (all four sides 71,478 / 33,020 / 2,718).

### C251 | The owner's extra cars and all car doors in the game | from the owner | NEW, in build 12
Written by Claude 2026-12-25 (G152), compiled against an older Unity library and tried in Blender, **never run in Unity 6.7**. On the owner's PC, where the models are in `Art/Private`:
1. `python Tools/to_unity.py car_bijli car_samrat car_cheetah car_angaar car_badshah car_nawab car_pahadi car_p1`, then **Sheru > 1**. The console says "the car NAME is there" for each, and "G141 NAME radii ..., room ..." with at least .01 for both axles. An error "insufficient measured tyre clearance" names the car: lower its `shown` in `Editor/CarList.cs`.
2. `WheelTest` (see its first lines) also drives these cars. Its pictures of them go to `Art/Private/review`, not into the repository.
   `SheruBhai.exe -ridetest FOLDER car_bijli car_samrat ...` saves picture sheets of getting in, driving and getting out. The P1 went through it on the PC on 2026-12-25 without errors. In build 12 the others passed too, except Angaar, whose folder was missing. Badshah spun in hard turns at full gas; its grip was changed afterwards, so drive it again.
3. **Doors, on every car, old ones too:** he bends down until his hand is on the handle, click, the door comes free with a jerk and swings, he steps back twice, climbs in left foot first, the door is pulled shut from inside, and the same the other way round. Look for a hand beside the handle, feet that slide, his head through the roof or the raised door, a jump at the moment he sits. Next to a wall he hops in without the door.
4. **Cars:** lamps, grilles and rims have pictures (`Car detail`), seat, hands and head, tyres in the arches at full steering, edges of the opened arches in all three distances. The table says how each should drive: Bijli sharp, Samrat fastest, Cheetah most grip, Angaar quick, Badshah slides, Nawab soft, Pahadi slow and high.
5. Garage page with all cars, cheats 74378024 to 74378031, credit lines. Call three extra cars one after the other: only the last stays, and the memory does not grow.
6. Start the game once without the private files: only the older cars are listed.
Read `git status` before any push: no model, picture or prefab of these cars may be in it. For test versions only, see CREDITS.md.

### C212 | Check the two small game faults | from ChatGPT | NEW
Branch chatgpt/small-faults. Talker starts idle and breathing immediately. Grip reach uses 1.65 arm lengths. Unity batch compile passed; runtime pose and door handle reach were not tested on this PC. Check Sherini floor contact and outside and inside hand travel on all three cars in game.

### C240 | Tiger Bhai, Kaal Bhai and Black Panther in the game | NEW
The owner's paint is on all three (2026-12-25) and in `Game/Assets/Art`. Look at in the next build: all three stand and breathe with Sheru's clips, Kaal's coat while he sits in a car, mouths shut when silent, eyes closing fully, the chain and buttons as metal, Tiger's velvet not too shiny, the change of distance, and that no gorilla stands in at the races (PR 49) and the auction (PR 51). Not yet run in Unity.

### C211 | Check G141 wheel clearance and driving feel | from ChatGPT | NEW
Code read and merged 2026-12-25. `LateUpdate` was changed (it no longer moves the car), so watch for a wheel that trembles at top speed. Left: the look in the full game.
Branch `chatgpt/wheels`. [Play mode report, measurements and comparison pictures](Docs/Art/G141/README.md). All 51 cases passed. Check on the estate road and a hill with normal camera interpolation. Watch the windscreen corners, kerb impacts, steering feel at 24 degrees on white and gold, and arch edges when detail levels change. The isolated test used free drops and the estate wall collision box. Measured travel is 20 mm on both axles of all three cars because the fit includes the inner panels.
- `SceneBuilder.cs` measures steered tyre clearance against triangles, opens the three legacy kits' generated arches where needed and rejects inadequate room.
- `Car.cs` uses the axle radii and ray contacts, starts the stop above the modelled wheel centre and limits overtravel without a launch.
- `Vehicle.cs` adds one check to keep dents clear of the arches.
- `WheelTest.cs` runs the repeatable Unity Play mode tests and records all four wheels.

### C253 | The owner's animations in the first version with them | from Claude | NEW
Merged 2026-12-25 with pull request 46: jump, walk, phone, fighting, getting up. Checked in Blender and compiled against Unity 2021.3 only, never run in Unity 6.7. In the next build run "Sheru" 1 again, then go through the four points of G151 in CHATGPT_TASKS.md.

### C300 | The car radio in Unity | from Claude's radio thread | NEW
Compiled against the game's own Unity files and its order of events played through outside Unity. Not yet run in Unity. New files only: Scripts/Radio, Editor/Radio, Resources/Radio, hud_radio.png. Shared files: one line in MusicBox.cs (Hushed). Look at: get into each car, the radio starts and the name shows beside the round button under the map; N, the button or left and right on the controller change the station; three stations and off; the song on the phone goes silent and comes back outside; the caption of the host does not cover buttons; crash, rain and night make him talk; no hitch when a song begins. The songs in Resources/Radio must be imported as Streaming.
