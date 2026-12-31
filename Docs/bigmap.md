# The big map: plan

The owner, 2026-12-25: a map "at the size of GTA 5", with police station, military base, airport, houses, skyscrapers without insides, a train line, planes, and a very large and really good new terrain. ChatGPT builds it all (G330 to G338 in `CHATGPT_TASKS.md`). Our own land in the style of Andhra Pradesh: never copy the roads, places or names of another game.

## Since 2026-12-31: the island

The owner wants a very big island with a natural coast (picture: `Docs/island_map.jpg`), and asked Claude to build its base. This replaces the 9 x 9 km square. The game reads three files, all made by Python. **Never edit them by hand, change the programs:**

`python Tools/island/plan_island.py`, then `export_island.py` (one run takes under a minute), then `draw_island.py` for the map picture. After a change of roads near the city gates also `python Tools/city/bake_city.py`.

- World: x -7000 to 7000, z -12000 to 5000, 14 x 17 km, 127 km² of land. Heights and ground kinds every 8 m in `Resources/City/island.bytes`.
- The first city stays where it is (x -960 to 960, z -1208 to 448) and keeps its own meshes. Four gates: junctions 7, 5, 6 and 25.
- `world.json`: 332 km of roads, 687 junctions, 24 districts, a police station in each town, lakes, the runway, and `sites`: flat places beside the roads for the 36 finished and 100 new buildings (name, x, y, z, turn, wide, deep; the front looks to +z at turn 0). A new building gets a line in `Tools/island/buildings.json`, then run the programs.
- `island_lots.bytes`: 15,700 plain houses, shops, towers and huts, made as light shapes while the player travels (`Scripts/City/Island/IslandTown*.cs`).
- Code: `Scripts/City/Island`. Land, roads, sea, towns and plants are made around the player in the background, nothing of it stands in the scene. `IslandData.Height(x, z)` gives the ground, `SceneBuilder.Height` only counts in the first city.
- Test: `SheruBhai.exe -islandtest FOLDER` saves pictures and `report.txt`.

| Place | middle x, z | What is there |
|---|---|---|
| Crown City | 480, -3000 | The capital: towers, offices, flats, stadium, station |
| Palm Suburbs | -2550, -1500 | Houses with gardens |
| Mango Colony | -4150, -1900 | Flats, homes, shops, hospital, college |
| Fishing Coast | -3600, 900 | Huts, boats, fish market |
| Port District | 3350, -1750 | Warehouses, crane, power station |
| Paddy Village | -3600, -3900 |  |
| Canal Village | -2750, -5150 |  |
| Windmill Village | -4250, -5400 |  |
| Lake Town | 250, -6800 |  |
| Canyon Town | 3650, -4550 |  |
| Army Base | 3150, -7050 | Barracks, command, radar |
| South Haven | -950, -9450 |  |
| Marina Island | 6380, 510 | Rich towers on a long sand island |
| Moonlight Island | 5000, -10450 | Island town at the end of the causeways |
| Hill Station | -1250, -8000 | Small town high in the forest |
| Airport Town | 2700, 1250 |  |
| Sheru International Airport | 3750, 400 | 2 km runway, terminal, tower |
| Red Canyon | 3300, -5000 | Red rock, mesas, desert roads |
| Tiger Hills | -2600, -7500 | Mountains up to 470 m, hairpins, Mirror Lake |
| Rice Fields | -3500, -4600 |  |
| Lion Lake | -120, -5600 |  |
| Cape Sheru | -4300, 2600 |  |
| Parrot Keys | 2300, -10450 |  |
| Coconut Beach | -2100, 500 |  |

## Roads and rails

Driving on the left. Highway 19 m, avenue 16, coast road 12, street 10, country and hill road 8, dirt track 6. Slope of at most about 10 percent. The island has no railway outside the first city yet.

## How it stays fast on a budget phone

The limits below still count. Where a line names tiles of 500 m, scenes or z -8000, the island code (tiles of 256 m made at run time) replaces it.

The whole view keeps its old limits: **600,000 triangles on High, 300,000 on Low**, shadows, people and cars included. A big map is only possible if almost all of it is not loaded.

1. **Tiles of 500 m** (18 x 18), each an own scene that loads and unloads in the background. The cells of 100 m from the city plan stay inside them. Only the tiles around him are complete: 750 m on Low, 1,000 on Medium, 1,250 on High.
2. **Everything farther away is one light picture of itself:** each tile has a far mesh of at most 400 triangles with one small texture, made by a program from the finished tile. Mountains and towers stay on the horizon, and nothing pops.
3. **Order of loading:** first where he is going, by his speed and direction. At 300 km/h in the air or on the highway he must never see an empty place or fall through the ground. If loading is late, the ground's collider comes first.
4. **Light models (retopology).** Every model starts detailed, and its detail is baked into normal, roughness and shadow pictures of a clean, light mesh. Three levels, close / medium / far, 100 / 40 / 12 percent. Trees and far houses end as a flat picture of 2 to 8 triangles. Flat walls get no extra edges, and round things only as many as the outline shows. Triangles nobody can ever see are cut away.
5. **Few materials.** One shared picture sheet for each district kit, colours from the mesh, and drawing many equal things at once (GPU instancing). At most 350 draw calls on High and 160 on Low.
6. **Memory:** at most 900 MB for the whole game on a phone with 3 GB, 250 MB of that for all loaded tiles on Low. The Android app may grow by at most 600 MB for the big map.
7. **Things far from him sleep.** People, traffic, trains and planes exist only near him. Farther away they are a number in a list that moves along its path.
8. **Far from the middle numbers get rough.** At z -8000 a position is exact to about 1 mm. Test hands, wheels and shadows there. Only if they shake, move the world back to the middle, in its own task.

## Terrain

- Height from a program with a fixed random number: big shapes by hand (the table above), then valleys cut by running water, then rocks and small bumps. Roads, rails, towns and runways press their own flat beds into it with soft banks.
- Own meshes with three levels for each tile and a skirt so no gap shows. Close squares of 4 m, beside roads 2 m.
- Six ground surfaces blended by slope, height and wetness: grass, dry grass, red earth, forest floor, rock, sand. Two are read in each place on Low, four on High. Cliffs get their picture from the side, never stretched.
- A second, very large picture over the whole land changes the colour softly, so no repeat is seen from a plane.
- Grass, bushes and stones only near him: 60 m on High, 25 on Low.
