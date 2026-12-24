# Café cast and press crew

[Watch the interview movement study](interview.mp4) · [Camera and microphone](equipment/camera.png) · [Clip timings](../../../Art/Animations/news/clips.csv)

The eight rigs use the owner's Tripo geometry. The last two bear uploads were byte-identical. The supplied materials had normal detail only. Colour comes from the original character concepts projected onto the front of each mesh, blended into painted garment and fur masks with fine surface detail. The supplied tangent normals were transformed into the new UV basis. The front views have the strongest likeness. Side seams and the long-distance models still warrant review under game lighting.

| Rig in Art/Rig | Close | Medium | Far | UV fill | Stretched | Portrait |
|---|---:|---:|---:|---:|---:|---|
| cafe_host_tripo | 8980 | 2774 | 660 | 62% | 3.3% | [Civet](../cafe_life/host/face.png) |
| cafe_chef_tripo | 5146 | 2950 | 680 | 62% | 2.3% | [Red panda](../cafe_life/chef/face.png) |
| news_reporter | 4250 | 2470 | 488 | 61% | 1.4% | [Hornbill](reporter/face.png) |
| news_camera | 5280 | 2470 | 498 | 60% | 1.2% | [Buffalo](camera/face.png) |
| news_bear | 6960 | 2468 | 484 | 61% | 1.2% | [Bear](bear/face.png) |
| news_tigress | 6968 | 2470 | 488 | 62% | 0.2% | [Tigress](tigress/face.png) |
| news_leopard | 6950 | 2470 | 498 | 62% | 1.3% | [Leopard](leopard/face.png) |
| news_jackal | 6968 | 2470 | 488 | 62% | 1.3% | [Jackal](jackal/face.png) |

Each GLB contains three meshes, one material and 52 deform joints. Show one mesh at a time. Each close mesh passed Tools/check_uv.py with --character --tex 1024 and --object set to its rig name. All had 39 islands, no tiny islands, at least six pixels of separation and 0.0% overlap as measured by that checker. The checker tracks overlap between islands. It cannot rule out folds within a patch. All 24 resting meshes were checked for open edges, winding, intersections, tiny faces and weight counts.

## Playback

Use the rig in the second column of the news manifest. Each reporter has three clips and each operator has one. Six [café clips](../../../Art/Animations/cafe/tripo/clips.csv) use the two supplied café rigs. The older stand-ins remain available. Tools/check_overlap.py passed all 20 rig and clip pairs. This checks limbs against the character and does not test prop or scenery contact. News foot and toe joint drift measured under 0.002 mm. Host sprint toe movement differed from the 4.5 m/s travel by at most 0.09 mm per planted frame. These measurements use joints, not shoe surface contact.

The 453-frame Blender preview adds a field kit, facial keys and camera movement. The FBX files carry skeletal movement. Attach the equipment separately and drive facial keys in the scene. The kit includes a 396-triangle shoulder camera, a 312-triangle microphone, a 332-triangle tripod, a 188-triangle lamp, a 184-triangle boom and a 344-triangle reel. The prop origin for the camera is its shoulder saddle. The microphone origin is in the grip.

Run the Blender scripts from the repository root with Tools available. The interview source and review sheets are in Art/Animations/news. The café source and review sheets are in Art/Animations/cafe/tripo. G136 is in progress. This is a motion and asset review, before Unity integration and shot testing.

## Vans and shot planning

[Storyboard](board/twelve_shots.png) · [Arrival blocking](van/arrival.mp4) · [Inspect the animated Blender file](van/arrival.blend) · [Closed](van/front.png) · [Open](van/open.png)

The twelve panels follow the shot order in Docs/cafe_news.md. The board uses the supplied project café views and Sheru concept. The sketch is for framing. The owner reduced the scene to three vans with three crew per van. The twelve panels are an earlier storyboard. The updated animated layout uses three vans. The road and café in that layout are simple blocks with placeholder measurements. Check placements against the real game before using any trajectories.

The camera and van kit lives in Art/Models/news. The three van GLBs have 5,176, 994 and 216 triangles respectively, seven moving or fixed parts and one shared material per file. Use the dye mask on the base colour with the five swatches in news_van.json. Replace the masked colour in linear space. The vehicle faces negative Y in Blender. Wheels rotate around local X at a radius of 0.38 m, and the steering axis is Z. Slide the door outward 0.168 m before moving it 1.585 m toward the rear. Use the close mesh for exits. The far mesh has a solid cab.

The 174-frame blocking scene uses linked instances with three preview materials to show the liveries. It includes two opposing approaches, staggered drift stops, countersteering, suspension movement, rear tracks and a cut to the door. The smallest separating gap between the conservative vehicle rectangles at frame samples was 3.237 m. The door-to-wheel mesh check passed at 61 samples for each LOD. These checks cover the staging scene. Crowd routing, tyre smoke, the near crossing, real map collisions, runtime performance and the full edit remain open.

Rebuild from the repository root in this order.

```powershell
blender -b --python Art/Models/news/build_van.py
blender -b --python Art/Models/news/arrival.py -- movie
blender -b --python Art/Models/news/check_van.py
```

The vehicle design uses original graphics. Physical references included the [Sony shoulder camera manual](https://pro.sony/en_CG/pdf/products/shoulder-camcorders/pxw-x400#page=11) and [PTS satellite news vehicle examples](https://www.pts.gr/services-solutions/outside-broadcast-systems/item/40-satelite-news-gathering-vehicles).

## Repainting a crew member

Use the [UV guides](uv) with the matching base colour under Art/Textures. The island colours and triangle outlines are guides only. The colour map uses sRGB. Preserve island outlines and edge bleed. Keep normals and roughness in non-colour space. Use the front and three-quarter renders in this folder to review the result before packing a new file.
