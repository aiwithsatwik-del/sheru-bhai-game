# Lite geometry

[Low](low.csv) · [First Lite pass](initial.csv) · [Room pass](rooms.csv)

Windows development player on an RTX 5060 Laptop GPU. Same isolated save, 960 × 540 camera target, ten positions, eight headings each. One explicit camera render per sample. The frame cap and adaptive LOD feedback are disabled, and the scene settles for 55 frames after moving and six after switching ViewKeeper. Each measurement covers 14 frames. The triangle and draw columns use Unity render counters. Mesh counts at the right exclude shadows and serve as an independent diagnostic. An earlier run returned no render counters and black frames and was discarded.

| Metric with ViewKeeper | Low | Lite, room pass |
|---|---:|---:|
| Throughput, frames/s | 148.29 | 155.78 |
| Mean triangles | 73,673 | 24,244 |
| Peak triangles | 242,764 | 61,043 |
| Mean draws | 156.8 | 70.8 |
| Peak draws | 369 | 177 |
| Peak system memory, MiB | 773.9 | 754.6 |
| Peak Unity allocated, MiB | 326.8 | 333.9 |

The camera, LOD bias and active cells now stay fixed for both sides of the F8 comparison. An unsettled previous frame, newly visible cells and adaptive LOD changes could previously be counted under the opposite toggle. With settled samples ViewKeeper increased triangles in **0 of 80** comparisons on each quality. On Low looking south at the plaza, 104,836 became 95,364. This rules out a reversal in this build under these controls. It does not establish which transient caused the old outlier.

The villa was drawing up to nine rooms including both galleries. It started at 192,133 triangles even on Lite. The editor now builds smaller meshes for rooms with no distant version. The room pass reduced that peak to 51,108. Visual review showed a damaged carpet on the stair treads, so the hall alone keeps its original geometry after this table. The separate 250 m camera clip and matching fog keep the far city meshes at the horizon. Sheru's two larger body meshes reduce from 24,153 and 9,654 triangles to 7,992 and 7,943 with 10 face shapes. The existing 2,897 triangle distant body remains available.

22 of 80 room-pass views still exceed 100 draw calls. This remains open. The next memory pass also checks the restored staircase. These results are not phone measurements.
