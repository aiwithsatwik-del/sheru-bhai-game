# G363 · Streaming check

Windows development player, D3D11, 960 × 540. Same 80 settled camera directions as G361. With ViewKeeper on, mean frame rate 156.9 FPS, peak system memory 714.2 MiB, peak Unity allocated 298.7 MiB. Triangle counts match the pre-streaming run. No missing resource errors.

The initial route run in initial.csv hit 6.02 ms. The second build caches distances and residency, limits scans to 128 eviction candidates and stops scheduling new work after 1.25 ms. The 80-view table belongs to the first build.

The route probe follows CityMap lane 0 at 65 m/s, taking up to three longest city sections per named corridor (Palace Avenue, Skyline Flyover, Coast Highway, Lighthouse Bridge and Ring Road). It jumps between sections. Each frame casts down through the road. Results at the end of each of 11 sections:

- 0 missed ground rays, 258.84 ms longest rendered frame. No claim about off-route holes.
- Worst measured WorldStream LateUpdate 2.07 ms. This includes request scheduling, linking and eviction. Unity's background IO and engine-side integration are outside this timer.
- 2188 completed loads and 1942 actual mesh unloads. Largest sampled mesh residency 37.42 MiB and player system memory 684.2 MiB. These are section-end samples, not continuous peak guarantees.

The generated scene retains colliders and interaction anchors. WorldStream swaps room drawing meshes at 92 m and district detail at 335 m on Lite with 42 m of hysteresis. Background requests are nearest first. Shared materials, actor rigs, coarse silhouettes and game logic stay resident. The test covers a moving camera and road collision, not driver physics or an end-to-end quest. Full café, beach, auction and garage eviction, visual pop-in during hard teleports, save recovery, bodyguards and phone-side 4 ms integration still need verification. Keep G363 open.
