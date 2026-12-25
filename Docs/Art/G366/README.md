# G366 · Owner build and phone checks

**Not tested on a real phone.** ADB reported zero connected devices. No store upload, server or charge. A desktop result cannot establish 30 FPS, heat, 600 MB or a 200 MB initial download on a 2 GB phone.

## Windows development player
D3D11, RTX 5060 Laptop GPU, 960 × 540, 10 locations × 8 headings. The same 14-frame window and 6 warm-up frames after each F8 change. Low is the pre-Lite baseline and Lite is the integrated build. Both have the frame cap and adaptive detail disabled. The last Lite rerun followed the six-map importer correction and ran after the plaza test. Background load differed from earlier runs. Use the rates as observations. The final build also waits for nearby stream requests to settle before sampling.

| Counter with ViewKeeper on | Low | Lite |
|---|---:|---:|
| FPS, harmonic mean | 148.29 | 159.14 |
| Longest sampled frame, ms | 15.63 | 16.41 |
| Mean triangles | 73673 | 26599 |
| Peak triangles | 242764 | 74653 |
| Mean draws | 156.8 | 70.8 |
| Peak draws | 369 | 177 |
| Views above 100 draws | 57 | 22 |
| Peak sampled system MiB | 773.9 | 708.9 |
| Peak Unity allocated MiB | 326.8 | 299.3 |

See [Low](../G361/low.csv), [Lite after the importer correction](../G362/repeat.csv), [previous Lite pass](views.csv), [the earlier 20-minute soak](../G362/soak.md), [the moving route](../G363/README.md), [lighting](../G364/README.md) and [the plaza](../G365/README.md). 0 of 80 settled views drew more triangles with ViewKeeper on.

## Repeating the integrated check

The final test-only driver is included as LiteProbe.cs.txt. Use an isolated clone, company Sheru QA, product Sheru G123 QA and a separate save location. Keep the probe outside the shipping game. Copy it into the runtime assembly of that clone as LiteProbe.cs, build a Windows development player with the generated scene and start with -liteprobe followed by an empty test output path and -fastviews. The -lightshots option runs the comparison captures. The -soak and -busy options exercise the two timed protocols against the new build. Earlier timed data was collected on earlier branches. Disable simultaneous builds and repeat on a quiet machine when diagnosing the stalls.

The 100-draw limit still fails at 22 views, with the worst facing southwest in the garage. A further pass should reduce the number of separate materials and renderers. On the first integrated run the grass and sport bike maps still returned mip 0 for 1024 sources, see 3city_texture.csv. [After the correction](../G362/resident.md), the six maps used 0.42 MiB instead of 6.67 MiB. Baked surfaces are brighter at noon on Lite.

## Heat and delivery

The standalone QA runner passed all 11 simulated checks in governor.csv. The Android-specific runtime also compiled with UNITY_ANDROID and SHERU_PLAY_AREAS against Unity's reference assemblies. This did not run Java, Google Play or phone sensors. API 29+ reads thermal status once per second. Eight sustained slow samples or a severe report lower the budget over six seconds. After 45 cool samples the game eases back over 24 seconds. It does not write a graphics preference. Optional street capacity will fall to five ambient plus reserved people in total and four traffic slots when G80/G82 use the hooks.

The owner's default build keeps all areas resident on disk. For a separate Play rehearsal, use a clean generated Android project, define SHERU_PLAY_AREAS, rebuild the scene and verify the city_outer.androidpack importer's delivery type is on demand. It contains only distant district detail beyond 650 m. Collision and fallback silhouettes stay in the main scene. The Settings rows appear only with that catalogue. Pause cancels a request and resume asks Play again. Retention of partially downloaded bytes is up to Play. Wi-Fi policy uses Unity reachability and does not establish metering on a hotspot. Verify pack path, progress, cancellation and re-entry in a local Play test before release.

The complete Windows build report is 636,633,324 bytes. It is not a mobile download estimate. Android build size, pack fetch, 200 MB first install, thermal behavior and real-phone testing are outstanding.
