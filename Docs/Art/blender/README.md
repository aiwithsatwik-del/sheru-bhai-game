# Stage 1 model review

Open [the local comparison page](../../Art/Models/review.html) in a browser. Each row links the assembly artwork, four Cycles views, source file, runtime GLB and measured geometry. The owner screenshots stay in References. A missing screenshot in a different checkout does not affect the GLB.

## Handoff

Models use metres, Z up and −Y forward in Blender. GLB uses glTF Y up. No camera, floor or studio lights are exported. The Blender file opens with the meshes only. Use material preview for reflective surfaces. Retain the COLOR_0 attribute for finish colors. Unity shaders that ignore vertex color will lose the alloy and trim colors. UV0 is the unique bake layout. Keep the repeat material UV channel separate from the lightmap or bake that pattern into UV0 first.

| Model | Motion and integration |
| --- | --- |
| bike_sport | Rotate both wheels on their local X axes. The front wheel is a child of Fork_and_bars. Steer about the normalized local vector (0, 0.36, 1). Mirrors and grips follow the clamp. |
| car_gold_sport | Use local X for wheel spin, Z at each front door hinge, and the normalized vector (0, 1, 0.28) at Steering_wheel. Vehicle right is −X when facing −Y. Tinted glazing is opaque for this exterior mesh. |
| fountain | The three tiers and pool share one continuous profile. Lion_spout faces −Y. Place the water outlet near (0, −0.415, 2.25) in Blender coordinates. Claude supplies water. |
| palm | Use the base as the planting point. Preserve cutout leaf silhouettes when preparing LODs. |

## Validation

Run Blender in background mode with factory settings and the script in this folder. Pass one model name after the double dash. Rebuilding replaces that model's outputs. Save any manual revisions separately first.

```
blender -b --factory-startup --python Docs/Art/blender/build.py -- bike_sport
node Docs/Art/blender/check.cjs Art/Models/bike_sport.glb
```

The build reports open or inconsistently wound edges, zero-area faces, zero-area UVs, triangle counts and pivots in each JSON file. The separate Node check reads the GLB and tests primary UV triangle interiors for overlaps. The checks do not prove clearance under animation or remove every concealed contact face between fitted parts. Confirm steering, rider fit, doors, shader inputs, LOD swaps and frame rate in Unity on device. The studio renders are visual targets, not phone performance tests.
