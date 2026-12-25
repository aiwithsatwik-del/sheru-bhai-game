# Sheru City road checks

Branch based on the world plan. Rebuild after changing a road with Python 3.13, Shapely 2.2, NetworkX, numpy, Matplotlib and Pillow.

1. Run `python Tools/city/plan_city.py` twice. The second run leaves both outputs unchanged. G70 brings the last Temple Hill hairpin onto a longer descent so the **inside** lane stays under 10%. Regenerate the bigger region with `python Tools/city/plan_world.py` if changing city IDs.
2. Run `python Tools/city/bake_city.py`. The editor reads the small compressed triangle cache in Art/City. Only SceneBuilder-generated meshes ship. A vertex is three little-endian floats. The header counts surface groups and pillars. Each group identifies its cell, material and vertex count.
3. Run Unity with `-batchmode -quit -executeMethod SheruBhai.EditorTools.CheckCity.Network` to check connectivity, nearest-road IDs, turns, walking loops and signal phases.
4. Rebuild the scene normally. Launch with `-citytest FOLDER`. Check city_test.csv for any rows below the header. The sweep tests the lane surfaces up to the circular junction, where traffic must follow Turn around the island.

## Isolated Play Mode

The initial 2,539 flags included terrace geometry projecting onto Coast Highway, palms growing through traffic lanes, and pavement closing off the ends of the bridges. Clipped the terrace, cleared both approaches, opened the kerbs through the abutments and matched the deck heights. The second scan found 132 flags, mostly the inside hairpin. After regrading, a concurrent quest test left Sheru himself in the final roadway. Running the tests separately gave 274,948 samples and no flags.

Real Rigidbody drives used the game's pilot steering with 0.02 s physics steps. No lost condition on either vehicle. These are sections driven, not whole race times.

| Section | Roadster (m) | Sports bike (m) |
|---|---:|---:|
| Ring Road | 302.3 | 302.1 |
| Coast Highway | 550.2 | 550.2 |
| Skyline Flyover | 723.1 | 723.3 |
| Lighthouse Bridge | 652.0 | 652.1 |
| Palace Avenue | 120.2 | 120.2 |
| Marina kerb out and back | 96.0 | 96.1 |

The player's CharacterController moved from the gate around the west side to (0, 0, −466.84) at Lion Circle. Full circle, Golden delivery and Beach round completed using the correct vehicle types and scripted placement at quest targets. No manual timed race was attempted.

## Camera review

[Views](../../../Art/City/review) at 1600 × 720. The [counts](views.csv) are conservative active city mesh triangles and submesh draws in the High camera frustum before GPU batching, excluding the estate and shadows. This is an editor check, not a phone benchmark. Compare the [first pass](first.csv). The first pictures showed an obscured plaza camera, steep seams beside the hill and too many distant draw submissions. Moved the camera, reworked the hill and grouped distant meshes. The second review showed unnecessary detail at altitude. Height now counts in streaming and the aerial capture waits for the one-cell-per-frame switches.

Only the first city and its junctions are drivable at this stage. The four connections continue in the graph. Their physical highways outside the map boundary belong to G332. No private model files are included.

The final overhead pass also uses eight-sided bridge piers and wider terrain triangles between roads. Compare [the early day and night views](early) with the final set. The island overview is a separate regional planning illustration.
