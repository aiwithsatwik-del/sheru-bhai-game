# First skyline

[South approach by day](views/day_south.jpg) · [after dark](views/night_south.jpg) · [from the estate](views/day_skyline.jpg) · [street level](views/day_palace.jpg)

All 1,000 buildings are generated stand-ins. Horizontal window bands, glazed mullions, crossed braces, a shared window bay, eight base tints, roof setbacks, street level bands and varied heights give the districts a first silhouette. There are 78 corner plots. The tallest building reaches 173.61 m and 31 have red lights. The original balcony camera looks out to sea, so a second estate view faces the city.

| District type | Buildings |
|---|---:|
| Towers | 205 |
| Offices | 62 |
| Bazaar | 370 |
| Beach | 45 |
| Harbour | 73 |
| Homes | 170 |
| Village | 60 |
| Hill | 15 |

## Reproduce

Generate the scene after the roads. The editor reads `Art/City/buildings.json`, cuts plots with seed 71 and exports `Art/City/plots.json`. Run `py -3.13 Tools/city/check_plots.py` with Shapely 2. The independent test checks rotated footprints including their projecting trim against each other, streets, pavements, viaduct clearances, police reservations and landmark plots. The first pass found trim projecting over 19 edges. Insetting construction by 25 cm per side brought the result to zero conflicts over 185 roads.

## Isolated Windows check

- 167 building cells. Two colliders per building and an inset world-aligned occluder. A far building uses 20 triangles, or 30 with its beacon.
- [38 views](views) and [frustum counts](views.csv) on High. Peak triangles 57,531 and peak submesh submissions 241. These are city mesh counts before batching. Other game objects and shadow passes are excluded.
- [Lane scan](city_test.csv) has no fault rows after 284,824 samples. Signals repeated with no failures.
- Scene file 26,285,479 bytes, up from 22,856,644. Editor scene reopen after saving took 413 ms versus 768 ms in the earlier street run. Entering play took 1,544 ms versus 1,712 ms for the backup scene load. Cache variation affects single runs. A cold handset load has not been measured.
- Windows x64 QA player with LZ4 compression and a separate product identity, 557,549,677 bytes. This includes the rest of the project and local test harness. Neither the binary nor generated scene is checked in.

The estimator and photos are for the first city. The block catalogue still uses one template per district and some narrow streets have similar rows. Detailed storefronts, actual tenants and destination interiors come later. The Unity editor logged a search-index exception on startup. The tests completed and the player build was checked separately.
