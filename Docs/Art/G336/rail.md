# Sheru City rail loop

The owner changed G336 to a background train around Sheru City. One existing WAP-4 pulls five blue coaches. There are no station stops, sales counters, fares, player controls or ticket prompts in this build. The earlier booking prototype is preserved separately. Sheru’s private modern train is pending the owner’s assets. See [the art list](private_train.md).

## Track and motion

The 6,020.8 m circuit runs at 23 m/s. A lap takes 261.77 seconds of game time. Four quarter circles of radius 250 m connect the four straight sections. Each vehicle samples its front and rear bogie positions separately. The leading car starts near the seafront and proceeds west. The elevated line passes over the two Lighthouse Bridge approaches. The poles and piers skip the road footprint at the crossing.

Run `py Tools/city/test_rail_circuit.py` to check the route against city.json and the 1,000 building lots. Minimum conservative building margin is 30.36 m to track centre, road-edge margin away from Lighthouse Bridge is 6.86 m and deck clearance there is 9.07 m.

## PC check

The isolated Unity development player rendered the [bridge](coast.jpg), [curve](curve.jpg) and [train](express.jpg). It ran the new C# assembly and loaded the compact mesh files directly using a QA loader and the existing city shader. The Editor returned code 198 before importing the scene. A fresh Unity build, the final RailExterior material and phone performance still require verification.

The player crossed the loop seam under accelerated game time with no change in the wallet. A 12,000-position check measured at most 0.25 mm of error over a half-metre advance and 10.12 cm maximum displacement between nominal coupling points in the bends. The adjacent coach connectors overlap to cover most of this movement. Distant scenery outside the current city still depends on regional terrain.

## Asset pipeline

The original downloads remain private. The optimized assets approved by the owner are on the office and train branches. The separately licensed Kirana shop is excluded from the public files. Only the engine is used on the moving train. The other packs are ready for separate placement, not as whole prop catalogues.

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

## Attribution

[Footbridge](https://sketchfab.com/3d-models/footbridge-c522e5e8badd475f9820d27f06d6153b) by finaltouch_1a, [Slum Area Village Lowpoly](https://sketchfab.com/3d-models/slum-area-village-lowpoly-b6877a2e54b844c5b96bc5eab80f2512) by 00amza and [WAP-4](https://sketchfab.com/3d-models/wap-4-indian-electric-engine-locomotive-ed30919c961142c1a77c931dc13ad5bd) by Prabhu Ram are credited under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The stairs and bridge structure were rebuilt, the village was reduced and atlased, and the train mesh and texture were repacked for the game. Retain credit with copies. The Kirana shop by nayan pachori is separately licensed under the Sketchfab Standard terms. Keep its source and game-ready standalone assets private.
