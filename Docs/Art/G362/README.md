# Memory, first pass

In the Windows development player, several generated surface assets still occupied 5,592,880 bytes each even with a mip limit of two. They were serialized with the ignore flag. The editor now places them in their own group so only Lite lowers them. At the plaza, tex_asphalt, its normal and mask each reported level 2 and 350,000 bytes. Sheru's base colour also reported level 2. The 4096 chart has no mips and stays sharp. The 20 largest assets are listed first in each file, followed by another 20 for comparison. The imported world textures and generated road material use ASTC for Android. Desktop results use DXT.

[Before at the plaza](before.csv) · [plaza](3plaza.csv) · [villa](3villa.csv) · [café](3cafe.csv) · [city](3city.csv) · [loaded mip details](3city_texture.csv) · [80 views](views.csv)

| Development player on Windows | Low | Lite |
|---|---:|---:|
| FPS over equal frame samples | 148.29 | 158.66 |
| Mean triangles | 73,673 | 26,599 |
| Peak triangles | 242,764 | 74,653 |
| Peak system memory, MiB | 773.9 | 739.0 |
| Peak allocated by Unity, MiB | 326.8 | 334.2 |

System memory peaks on Lite were 732.2 MiB at the plaza, 738.1 in the villa, 736.6 at the café and 739 in the city. The villa now uses the [original staircase](stairs.jpg) again. Six 1024 grass and bike textures still showed level 0 in the streamed texture report. Lite now requests the capped level explicitly for loaded streaming textures, added after this capture. Detailed interiors still dominate the mesh list. G363 addresses those. Audio policy uses streaming above a size threshold and compressed short clips. File size is a duration proxy.

The 600 MB target is unverified. Not tested on a real phone. Graphics-driver memory, development instrumentation and the contents of the local project affect these readings.
