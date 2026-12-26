# Coastal Link development build

G336 is in progress. The first city has a separate office material dependency in chatgpt/office-glass. Leave the player's main checkout and save alone when testing.

## Ride check

Approach Sheru City at (315, 9, -1200). The access ramp is on the platform side, 12 m along the platform from the ticket counter. Use F or tap the booking button at the counter. Choose one of the five onward stops, coach C1 to C5 and one of ten window seats. The counter displays the route fare and checks the rupee balance before a single debit. The trip is for the current session. There is no ticket persistence after quitting.

Wait for the next service or advance to its stop. Walk to the indicated coach. Board when the train is stationary and the door is open. The camera follows the window seat. Let the train run or skip the ride. On arrival Sheru returns to the platform. The counter and tea kiosk have temporary geometry. The timetable accelerates and brakes at 1.1 m/s², cruises at up to 32 m/s and stops for 25 seconds. The opposing freight service runs continuously.

The PC clock test ran the C# CoastalService class with equivalent scalar math and the route distances from world.json. All 30 directed journeys and six door cycles passed. One lap took 986.52 s, checked at 59,192 sample points. Peak measured acceleration was 1.104 m/s² including floating-point error. Run `py Tools/city/test_coastal_service.py "<Unity Editor>/Data/DotNetSdk"`.

C# compilation of both assemblies passed. Unity batch mode exited with code 198 before import due to an unavailable Editor license. In-game ticket clicks, wallet, seat and camera, bridge clearance, collision, reflections, visual quality and phone performance still require playtesting. Long-distance terrain and roads depend on G331/G332. NPC boarding, working crossings, signals, a tunnel, impact response, free movement through coaches, roof access and the driving quest are still open. The automatic ride currently snaps between the platform and seat.

## Private art pipeline

The source files stay outside Git. The optional local pack overlays Game/Assets/Resources/City/Rail. Without the pack the public checkout uses procedural running gear and a small tea kiosk. Offices already tagged in the city use the glass shader independently of the pack. The bridge, station office group, cover, locomotive and wagons use the supplied meshes locally. The village and full street, signal, skyline and railway prop collections are prepared for placement separately. Do not place an entire prop catalogue as one object.

Use a clean QA/railwork scratch folder. Set CITY_SOURCES to a directory containing the ten filenames in Tools/city/rail/ingest.py, with a copy of the FBX named cover.fbx. With Python 3.13, usd-core, ufbx, numpy, scipy, moderngl, Pillow, fast-simplification, shapely and mapbox-earcut, run the scripts from the repository root in this order.

1. Run ingest.py, then reduce_assets.py for welding, duplicate removal and quadric simplification.
2. Run envelope.py and repair.py for the office outline, bridge rebuild and connected part retention.
3. Run pack.py for the baked UVs, compact vertex attributes, colour atlas and level meshes. The default output is QA/optimized-rail. Use CITY_OUTPUT for a different destination.
4. Run bench.py to compare indexed geometry. The separate glass_preview.py reads the installed local pack and produces the two day and two night views.

The OBJ groups lacked complete material files. Projected office UVs, shared generated artwork, baked colours and a local density term replace missing surface data. Small hardware is simplified. The railmesh importer checks lengths and indices, uses 16-bit indices and discards CPU mesh copies after upload.

| Supplied set | Source triangles | Near | Medium | Far |
|---|---:|---:|---:|---:|
| Footbridge | 28,348 | 1,692 | 1,356 | 540 |
| FBX cover | 976 | 976 | 416 | 416 |
| Wagon | 21,978 | 4,279 | 1,439 | 1,439 |
| Office | 159,049 | 1,122 | 528 | 251 |
| Village | 16,153 | 16,139 | 9,801 | 5,008 |
| Kirana | 815 | 815 | 698 | 452 |
| Rail props | 1,550,580 | 20,520 | 4,298 | 4,298 |
| Street props | 39,465 | 9,600 | 4,090 | 1,413 |
| Signals | 1,091,898 | 9,808 | 3,774 | 1,608 |
| Skyline | 22,806 | 11,644 | 8,300 | 3,590 |
| Total | 2,932,068 | 76,595 | 34,700 | 19,015 |

The standalone 1280 × 720 Intel UHD test submits all ten sets with the same unlit shader, one indexed draw and one clear per asset. Median times across 20 passes after four warmups varied between runs. Source took 8.64–11.41 ms and near took 1.96–4.48 ms. The benchmark's position, colour and 32-bit index buffers fell from 65.94 to 4.78 MiB. These numbers exclude loading, textures, the rest of the scene, CPU gameplay and Unity. They are not a device FPS or game memory measurement. All 36 packed mesh buffers passed length, finite coordinate and index checks.

## Attribution for local art

[Footbridge](https://sketchfab.com/3d-models/footbridge-c522e5e8badd475f9820d27f06d6153b) by finaltouch_1a, [Slum Area Village Lowpoly](https://sketchfab.com/3d-models/slum-area-village-lowpoly-b6877a2e54b844c5b96bc5eab80f2512) by 00amza and [WAP-4](https://sketchfab.com/3d-models/wap-4-indian-electric-engine-locomotive-ed30919c961142c1a77c931dc13ad5bd) by Prabhu Ram are credited under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The stairs and bridge structure were rebuilt, the village was reduced and atlased, and the train mesh and texture were repacked for the game. Retain credit with copies. The Kirana shop by nayan pachori is separately licensed under the Sketchfab Standard terms. Keep its source and game-ready standalone assets private.
