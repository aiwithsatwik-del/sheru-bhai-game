# G362 · 20-minute memory run

Windows development player, 960 × 540, Lite, 30 FPS cap. A rotating camera visited ten locations every minute. This run used the memory build before WorldStream and the lighter shader. It is a rendering soak, not a manual playthrough.

35,934 frames across 20 one-minute windows, about 29.95 FPS. All 20 end-of-minute Unity allocation readings were 333.6 MiB. System memory peaked at 731.8 MiB sampled, then fluctuated sharply as the player ran in the background. These readings cannot establish Android process memory. There is no increase in sampled Unity allocation at the reported precision. Longest frame 288.6 ms in minute 16 while a separate editor build was active.

The 600 MB target is unverified. Not tested on a real phone. The later texture audit continued to find some grass and bike maps resident at 1024.
