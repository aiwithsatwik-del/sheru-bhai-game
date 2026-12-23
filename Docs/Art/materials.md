# Surface handoff

Art/Textures contains 1024-square source PNGs. Use sRGB for basecolor only. The tangent-space normal uses positive Y. Metallic, roughness and ao are linear scalar maps. Smoothness is one minus roughness. For the lower device tier use a packed mask and drop the fine normal on distant props. Keep source PNGs out of the player build.

| Surface | Metres per repeat | Placement |
| --- | --- | --- |
| cream_stone | 2 | Entrance, columns and trim |
| black_marble_gold | 2.8 | Plaques and wall inserts. Phase offset or rotate complete panels at joints to break up repeating veins. |
| polished_gold | 0.6 | Keep the brushing horizontal along rails. Let reflections supply bright highlights. |
| road | 2 | Asphalt, with separate road lines |
| grass | 1.5 | Lawn and verge |
| sand | 1.8 | Beach above wet shoreline |

Run materials.cjs with Node and sharp to rebuild the six sets. Generation wraps noise, blade stamps, surface gradients and occlusion at tile boundaries. Inspect a 2 by 2 repeat at both viewing distances.
