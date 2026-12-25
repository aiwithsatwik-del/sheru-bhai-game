# WAP-4 · engine art

Derived from [WAP-4 | Indian Electric Engine Locomotive](https://sketchfab.com/3d-models/wap-4-indian-electric-engine-locomotive-ed30919c961142c1a77c931dc13ad5bd) by [Prabhu Ram](https://sketchfab.com/virtualmakes), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Retain attribution and indicate modifications on redistribution.

| Mesh | Triangles |
| --- | ---: |
| Source glTF | 441,387 |
| Near | 20,580 |
| Medium | 4,828 |
| Far | 1,060 |

[Review image](comparison.jpg) shows the supplied source and those three levels from top to bottom using the same light. The original model's lettering and colour remain. Lower levels replace pipes and grills with projected detail. The comparison is an orthographic asset preview. Rail gameplay and collision are separate tasks.

The shell uses eight closed bevel rings. Wheels are separate turned profiles. Contact bars, insulators, steps, frame rails, buffers and grilles use new geometry. Close detail includes welded, quadric-simplified original equipment. Some small parts and silhouette details differ. Model Y points up. The rail contact plane is at 0. The assumed overall length is 18.8 m and can be adjusted to match the final track.

A shared 2048² atlas projects six views of the supplied mesh, with nearest-surface fill beyond island edges. The linear normal and occlusion maps come from depth gradients. Metallic and roughness are approximations in the blue and green channels of ORM. The OBJ preview uses only base colour. All assets use the same atlas. Reduce the mip level for distant use.

To rebuild, supply the original folder containing scene.gltf, scene.bin and textures to bake.py from the repository root. Python requires numpy, moderngl, scipy, Pillow and fast-simplification. The script writes the OBJ kit and a QA comparison. Keep the source textures alongside the supplied scene.
