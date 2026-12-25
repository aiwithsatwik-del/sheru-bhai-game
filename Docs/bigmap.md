# The big map: plan

The owner, 2026-12-25: a map "at the size of GTA 5", with police station, military base, airport, houses, skyscrapers without insides, a train line, planes, and a very large and really good new terrain. ChatGPT builds it all (G330 to G338 in `CHATGPT_TASKS.md`). Our own land in the style of Andhra Pradesh: never copy the roads, places or names of another game.

## Size and places

The world is **9 x 9 km = 81 km²**, about the size usually given for GTA 5. Unity metres: x -4500 to 4500, z -8000 to 1000, z towards the sea. The city of `Docs/city/README.md` stays exactly where it is and is the first piece. Everything else grows around it. The rectangles are a start: G330 may move an edge up to 300 m, but no two places may overlap.

| Place | x | z | What is there |
|---|---|---|---|
| Sheru City | -960 to 960 | -1210 to 450 | The present plan, G70 to G78. Estate, garage, café, first towers |
| Crown City | -1300 to 1300 | -3700 to -1700 | The big capital: 250 skyscrapers without insides, 60 to 320 m, main station, stadium, police headquarters |
| Palm Suburbs | -3400 to -1400 | -3300 to -900 | 700 houses with gardens and walls, a school, shops, parks, the gym |
| Fishing Coast | -4300 to -1300 | -700 to 300 | Beach, huts, boats, lighthouse, coconut groves |
| Sheru Airport | 1700 to 4300 | -1500 to -500 | Runway 1,800 m, taxiway, terminal, tower, hangars |
| Port and factories | 1500 to 3300 | -2700 to -1700 | Containers, cranes, power station, goods trains |
| Rice Country | -4300 to -1500 | -5200 to -3400 | Paddy fields, canals, five villages, windmills |
| Lion Lake | -1200 to 1000 | -5400 to -4000 | Lake, dam one can drive over, island, campsite |
| Red Canyon | 1200 to 4300 | -5800 to -3000 | Red rock, desert road, arches, jumps, a small town |
| Army base | 2600 to 4100 | -7400 to -6100 | Fence, gate, hangars, short runway, training ground |
| Eastern Hills | -4500 to 2400 | -8000 to -5600 | Forest mountains up to 450 m, hairpins, waterfall, temple on the top |

Between them is countryside: never more than 40 seconds of fast driving without something worth looking at. Police stations: headquarters in Crown City, and one each in the suburbs, port, canyon town and villages, besides those of the first city.

## Roads and rails

- About 150 km of road, the 30 km of the first city included: a 26 km highway ring, two highways across, country roads, dirt tracks, hill hairpins. Four roads join the first city's Coast Highway and avenues, at real junctions. Driving on the left.
- One railway ring of about 22 km with six stations: Sheru City, Airport, Port, Crown City, Rice Country, Lion Lake. Slope at most 2.5 percent, curves at least 250 m radius. It crosses roads on bridges, apart from four level crossings with barriers.
- `Tools/city/plan_world.py` writes `Game/Assets/Resources/City/world.json` in the same form as city.json, and `Docs/city/world_map.png`. Never edit the JSON by hand.

## How it stays fast on a budget phone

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
