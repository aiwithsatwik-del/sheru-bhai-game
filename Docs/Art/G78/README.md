# Navigation

Run `Tools/city/draw_map.py` after generating the plots. North is positive z. Both maps use the same wordless 4096 square (380,405 bytes PNG, 4 MiB ASTC 8x8 payload on Android, no mip chain). The light shoreline and park contours are decorative.

[On foot](walk.jpg) at 1.30× and [at speed](speed.jpg) at 0.557× while driving at 120 km/h with scripted velocity. [City](city.jpg), [district](district.jpg), [block](block.jpg) at 1, 3.2 and 10×. Live UI Toolkit panel composited over the game camera at 1600 × 720.

Isolated Unity editor, Low. First frame with the map took 62 ms. The game paused, Lion Circle selected at (0, −500), zoom clamped at 10× and the destination remained on resume. The 96 scripted drag updates ran at 112.54 frames/s. A real touchscreen pinch and phone performance remain untested. The goal distance follows the road graph. Drawing the route itself belongs to the waypoint task.
