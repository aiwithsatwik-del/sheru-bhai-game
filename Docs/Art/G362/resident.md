# Resident texture correction

The grass and sport bike have three 1024 maps each. At the loading camera, the streaming importer originally left them at their largest level despite the limit. ArtImport now lets the global quality limit select their chain directly and LiteAssets updates cached imports. The original dimensions and overrides for the other levels are unchanged. Read the profiler bytes when checking non-streaming textures. Their streaming level alone does not describe the effective resolution.

| Map | Before bytes | After bytes |
|---|---:|---:|
| bike_sport_mask | 1398576 | 87856 |
| tex_grass_basecolor | 699512 | 44152 |
| tex_grass_normal | 1398576 | 87856 |
| bike_sport_basecolor | 699512 | 44152 |
| tex_grass_mask | 1398576 | 87856 |
| bike_sport_normal | 1398576 | 87856 |
| Total | 6993328 | 439728 |

Measured at the city in the integrated Windows development build. See resident.csv and repeat.csv. After this correction the 80-view run averaged 159.14 FPS (harmonic), 26599 triangles and 70.8 draws. It peaked at 74653 triangles, 177 draws, 708.9 MiB system memory and 299.3 MiB Unity allocated. Device memory and ASTC remain unverified.
