# Town uncle · owner Tripo mesh

The original FBX had 20,573 triangles, a normal map, no base color and no rig. The close mesh was rebuilt with hole repair, voxel remeshing, simplification and additional edges for bending clothing. A new UV layout carries the baked normals, color and packed occlusion, roughness and metal values. The costume follows G85. The original file remains untouched.

Three skinned levels have 25,096 / 2,490 / 598 triangles. All three passed rest checks for non-manifold edges, face winding, degenerate triangles and surface intersections. Four bone weights maximum. The first two levels carry ten facial shapes. The shared biped has 52 deforming bones. [Face](face.png) · [Fit](guest.png).

[Watch the five performances](seated.mp4) or open seated_performance.blend. The preview includes a chair, facial cues and timing proxies for a bite and tumbler. Only the close body is animated for the preview. Use the separate FBXs in Art/Animations/people for skeleton motion. Their loops cover 120, 96, 96, 90 and 90 intervals at 30 fps. [Events and foot drift](../../../../Art/Animations/people/clips.csv). The five FBXs passed Tools/check_overlap.py on town_uncle. Bake errors rounded to 0.00 mm. The largest measured foot drift was 0.00094 mm in Blender.

Before CHECK, test the guest clips on the other owner models and verify seating, food attachment, face playback and clearance in Unity. The material and shape keys are in the rigged files. Preview props are separate from exported skeletons.
