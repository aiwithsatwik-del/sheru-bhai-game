# Street pass

The 22 signal junctions have vehicle and pedestrian lamps. Each approach gets 10 seconds of green, 2.5 seconds of amber and a 2 second clearance before the next turn. CityLights uses game time, so pausing also stops the clock. Traffic and pedestrian agents still need to consume the API in their later tasks.

A clean Unity editor test on the isolated Windows project found zero failures in 20,416 phase samples and 7,040 lamp states across 88 approaches. The road scan repeated with 274,948 lane samples and no faults. The bake placed 1,195 lamps. The [views](views) show 15 positions in daylight, at sunset, at night and in rain. [Counts](views.csv) are per-camera frustum triangles and submesh submissions for city geometry, before driver batching. They exclude other scene objects.

[Driving reel](drives.mp4) runs through highway, avenue, street, bazaar, flyover and ring at 60 km/h in each setting. These are scripted camera passes at 12 frames per second. The reel predates the last signs and shelter pass. [Capture timings](timing.csv) include image readback and encoding. They do not measure handset performance.

The original surface kit uses generated aggregate, cracks, concrete, paving, kerb and earth textures. Seven sets passed the surface check. Direction boards use the road data. [Visakhapatnam waterfront](https://www.hindustantimes.com/india-news/inside-vizag-s-silent-and-steady-ascent-101763924469357-amp.html) informed the coastal boulevard. No reference image is shipped.

## Review still needed

The deck follows the surveyed longitudinal grade. It does not have a physical 2 percent drainage crown throughout. Street props share cell distances, with fewer individual detail stages than the full art brief. Check sign readability, wet highlights and light pools on a phone. The street test precedes buildings and live traffic.

## Integrated rerun

A Windows build exposed a missing UV varying in a no-detail variant on both DirectX backends. The road now forwards UV0 independently of the normal map switch. The old asphalt and large wear textures have independent samplers so a stripped detail map cannot leave them unbound. The same shader supports illuminated bays and tower lights for G71.

The road audit now follows the entry, circulation and exit of Lion Circle on each valid lane instead of omitting the central area. With G71 present, 284,824 samples including 10,184 turn samples gave zero faults. The 88-approach signal check also repeated with no failures.

The 24 [paired views](compare) keep the buildings, road shape, kerbs, markings and time of day in place. Left uses the original road material and hides the new street furniture. Right restores the new materials and furniture. These are controlled substitutions in one scene, not archival screenshots. Each [timing](compare/fps.csv) covers 16 camera renders after warm-up in the Windows batch editor at 1600 × 720, without JPEG encoding. Median throughput was 120.06 frames/s with the original material and 131.96 with the new streets. Median visible city submeshes went from 119.5 to 124. Short samples with the original always first are sensitive to cache and scheduling effects. They cannot establish a speedup or phone FPS.
