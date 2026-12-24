# The city: plan

The owner, 2026-12-24: skyscrapers, "so many buildings", no insides needed, a "very good" road and "so many different routes". ChatGPT builds it (tasks G70 to G77 in `CHATGPT_TASKS.md`), Claude made this plan and checks each step.

![Map](city_map.png)

## The road plan

`Game/Assets/Resources/City/city.json` is made by `python Tools/city/plan_city.py` and is the one source for roads, blocks, pavements, crossings and police stations. Never edit the JSON by hand. To move a road, change `ROADS` in the program and run it. It must print PASS: no dead ends, two ways to every junction, no slope over 10 percent, no roads that overlap.

30 km of road, 108 junctions, 81 blocks. Unity metres, x to the right, z towards the sea, **driving on the left**. Points are flat lists `x,y,z,x,y,z`, so `JsonUtility` can read them.

| List | What is in it |
|---|---|
| `junctions` | id, kind (`signal`, `stop`, `merge`, `roundabout`), size (radius that is kept free of kerbs, in metres), arms, at |
| `roads` | one piece between two junctions: id, name, kind, a, b, width between the kerbs, lanes in each direction, speed (km/h), pavement on each side, bridge, exists (the present ring road), length, points along the middle |
| `walks` | closed loops along the middle of the pavement, one around each block |
| `crossings` | walkA, walkB, a, b: where people cross a road |
| `blocks` | the land for buildings, behind the pavement: outline, area, district, kind |
| `stations` | police stations: the place on the pavement where Sheru stands, and the turn that looks at the road |
| `places` | free plots for special things: x, z, wide, deep |

All heights in the file are the road surface. The pavement is 0.15 m higher.

| Kind | Width | How it is divided, from the middle | Lane middles |
|---|---|---|---|
| highway | 19 | divider 1.6, lanes 3.6 + 3.6 each way, shoulder 1.5. Crash rails, no pavement | 2.6 and 6.2 |
| avenue | 16 | planted divider 2, lanes 3.5 + 3.5 each way. Pavement 4 | 2.75 and 6.25 |
| street | 10 | lane 3.5 each way, parking strip 1.5. Pavement 3 | 1.75 |
| coast | 12 | lane 3.5 each way, shoulder 2.5. Pavement 2 | 1.75 |
| hill | 8 | lane 3.5 each way, edge 0.5. Pavement 2, rail on the valley side | 1.75 |
| lane | 7 | lane 3.5 each way. Pavement 2 | 1.75 |

The divider ends 3 m before a junction. Lane 0 is the outer one, beside the pavement.

## Routes to drive

| Route | Length | Feeling |
|---|---|---|
| Coast Highway | 5.4 km | Fast, all around the city, sea on one side |
| Ring Road | 1.4 km | The present road around the estate |
| Palace Avenue | 960 m | Straight from Sheru's back door through the towers and Lion Circle |
| Crown Avenue, Marina Street | 1.8 km each | Across the whole city |
| Skyline Flyover | 800 m | 8 m up, between the skyscrapers |
| Lighthouse Bridge | 725 m | 11 m above the sea, big curve |
| Temple Hill Road | 2.1 km | Hairpins up to 50 m with a view over everything |
| Bazaar lanes | 2.6 km | Narrow, crooked, colourful |
| Dock, Container and Shipyard Road | 2 km | Wide, cranes and containers, stunt ground |
| Village Road and Paddy Lane | 1.4 km | Green fields, coconut trees |

## Districts

| District | Kind | Buildings | Look |
|---|---|---|---|
| Lion Heights | towers | about 200, 25 to 180 m high, tallest at Lion Circle | Glass, cream stone and gold strips, like the villa. Shops with canopies on the ground floor |
| Crown Tech Park | offices | about 60, 15 to 60 m | Blue glass, white frames, lawns and parking |
| Old Bazaar | bazaar | about 350, 2 to 4 floors, wall to wall | Painted plaster in pink, yellow, sea green and blue, balconies, sheet awnings, water tanks, cables |
| Palm Beach | beach | about 40, 2 to 8 floors | White hotels and villas, terraces, pools, palms |
| Sea Gate Harbour | harbour | about 70, 8 to 14 m | Warehouses, container stacks, cranes, fish market |
| Mango Colony | homes | about 170, 2 to 6 floors | Flats and family houses, compound walls, gates, mango trees, stadium, lake |
| Green Village | village | about 60, 1 or 2 floors | Tiled roofs, verandas, paddy fields, wells, a windmill |
| Temple Hill | hill | about 15 | Forest, rocks, viewpoints, a gopuram-style gate tower at the top |

About 950 buildings. The coast, plants and colours are Andhra Pradesh. Names are invented. Signs are in English. No real shops, brands, flags, parties, gods or people.

## Limits

They count for the main camera, everything in view, without shadows. The whole game may use 600,000 on High and 300,000 on Low. People, traffic and police have 110,000 and 45,000 of that.

| | High | Medium | Low |
|---|---|---|---|
| The whole city in one view | 250,000 | 180,000 | 120,000 |
| of that: ground, roads, markings, kerbs | 40,000 | 30,000 | 20,000 |
| of that: buildings | 150,000 | 110,000 | 75,000 |
| of that: trees, lamps, signs and small things | 60,000 | 40,000 | 25,000 |
| Draw calls of the city | 250 | 180 | 120 |
| Detailed buildings within | 140 m | 100 m | 70 m |
| Small things within | 90 m | 70 m | 45 m |
| Shadows from the city within | 70 m | 45 m | none |
| How far one sees | 1,300 m | 900 m | 650 m |

City textures: at most 60 MB on the phone in ASTC on High, and half the size on Low.

## How it stays fast

- The city is cut into **cells of 100 m**. Each cell has ground and roads (one mesh for each material), a **far mesh** with all its buildings in one, and a **near group** with the detailed buildings and small things.
- `CityStream.cs` shows the near group or the far mesh by distance, with 15 m difference between on and off, and works on at most one cell in each frame. It allocates nothing while playing.
- All buildings share **one material** and one facade picture. Colour differences are in the mesh colours, so nothing needs its own material.
- Colliders: one or a few boxes for each building, always there. Roads and pavements use their own ground meshes as colliders. Small things that can be driven over have none.
- Placement uses a fixed random number, so the city is the same after every build.
