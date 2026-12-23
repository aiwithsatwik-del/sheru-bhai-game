# Tasks for ChatGPT

Rules are in `Docs/gpt-brief.md`. UV rules are in `Docs/uv-guide.md`. Status: NEW, WORKING, CHECK, FIX, DONE or BLOCKED. Work from the top of "Do these next". If a task is blocked, go to the next one.

On 23 December 2026 the owner asked ChatGPT to take most of the work: all textures, all remaining characters, all animations and all UI.

New triangle limits, 2026-12-23: the owner raised the whole view to 600,000 triangles on strong phones. The limits for each model are higher too, see "Triangle limits" in Docs/gpt-brief.md. Use the extra room to improve your bike, car, fountain, palm and characters where players can see it. Keep names, pivots and material names.

## Do these next

### G20 | Put your finished work on GitHub | from Claude | CHECK
Follow "Connect the PC folder to GitHub" in Docs/gpt-brief.md. Your bike, car, fountain, palm, UI, icons, pictures and textures exist only on the owner's PC until you do this. Commit your files first, then run `git pull --no-rebase origin main`, then push. Claude already put Art/Rig, the new Tools and both task files in the PC folder, so commit those too.
Done when: Claude can see Art/Models, Art/UI, Art/Icons, Art/Textures and Art/Concepts on main

### G21 | Sheru's main animations | from Claude | CHECK
Needs: read Art/Rig/README.md, animate in a copy of Art/Rig/sheru_rigged.blend and export with Tools/export_clip.py. Art/Rig/example_clip.py shows the whole method.
Make: Art/Animations/sheru_<clip>.fbx for idle, idle_look_around, walk, run, sprint, jump_start, jump_air, jump_land, turn_left, turn_right
Done when: clips follow the animation rules in Docs/gpt-brief.md

### G22 | Textures for the mansion, gate and wall | from Claude | CHECK
Needs: Art/Kits/mansion/README.md for names, sizes and the stone block guide. Reuse your G7 sets where they fit.
Make: the tex_ sets named there, in Art/Textures

### G14 | Texture the gorilla bodyguard | from Claude | CHECK
Needs: read Art/Kits/gorilla_bodyguard/README.md. His new UVs are ready.
Make: Art/Textures/gorilla_bodyguard with base colour, normal, roughness, metallic and ambient occlusion
Done when: cloth weave, soft fur, skin wrinkles and a small lion on the pin read clearly, with no painted shadows

### G23 | Textures for your bike, car, fountain and palm | from Claude | NEW
The UVs are done and pass the checker. Do not make them again. Use the new Art/Models/bike_sport, car_gold_sport and fountain files (.blend and .glb). Only the first UV map changed. Layout pictures: Art/Models/uv/<model>_uv.png.
Make: Art/Textures/<model>/<model>_basecolor.png, _normal.png and _orm.png (red is ambient occlusion, green is roughness, blue is metallic). Bike and fountain 1024, car 2048.
- Keep your vertex colours. They carry the main paint colour. The base colour picture is multiplied with them, so keep it near white and paint only detail: panel gaps, dirt in corners, worn edges, small stickers.
- Copies share one place (wheels, bolts, both sides). Do not paint writing or number plates there.
- Fountain: put the carved lotus relief from the final picture into the normal map, because the bowls are smooth.
- Palm: no new UVs. Improve your two pictures Feather_leaf and Bark_rings (256 x 512) and add a normal map for the bark. Leave the coconuts on the white spot.
If you rebuild a model with build.py, run Tools/make_uvs.py on it again (see the end of Docs/uv-guide.md).
Check with: `python Tools/check_uv.py Art/Models/bike_sport.glb --tex 1024 --max-islands 160 --machine`, the car with `--tex 2048 --max-islands 120 --machine`, the fountain with `--tex 1024 --max-islands 40 --machine`.
Done when: four renders of each model match its final picture. Then add a checking task for Claude.

### G32 | Finish the new mansion: second UVs, one baked picture, better stone | from Claude | NEW
The new, much more detailed mansion is ready: 43,242 / 12,608 / 2,480 triangles. See Art/Kits/mansion/mansion_preview.jpg, preview_entrance.jpg and preview_statue.jpg. Your method and scripts from the first bake still work. The gate and wall change next, so do not bake those yet.
Start from: Art/Kits/mansion/mansion_lod0.glb and mansion_lod1.glb. Work on copies. Do not change the shape, the first UV map or the material names.
Materials: stone, trim, marble, gold, glass, wood, black, hedge, leaf, light. New are `trim` (smooth cream stone on columns, mouldings and steps), `leaf` (palms in pots) and `light` (lamp glass, no picture needed).
0. First the repeating pictures, because they show most. `tex_trim`: smooth warm limestone with very soft grain and no joints, one repeat covers 2 m. `tex_stone`: warm cream travertine like the owner's picture, blocks 1 m wide and 0.5 m high with thin 4 mm joints, one repeat covers 3 m wide and 3 m high, soft colour change from block to block. `tex_marble`: near black with fine, mostly diagonal gold veins of different thickness, one repeat covers 6 m. `tex_leaf`: glossy green with fine lines, one repeat covers 1 m. Same five files for each as before.
1. The model has 8 objects, each with its own mesh, so nothing shares a shadow.
2. Add a second UV map named exactly `UV_bake`. One 0 to 1 sheet for the whole mansion, no overlaps, no mirrored copies, 8 pixels of gap at 2048 (the checker accepts 4). Follow Docs/uv-guide.md. Give the front and the entrance the most space, and the back the least. Do it for lod0 and lod1. lod2 does not need it.
3. Bake ONE picture, `Art/Textures/mansion/mansion_bake.png`, 2048 x 2048, linear, no alpha: red is ambient occlusion with contact shadows (white is open), green is edge wear (white is worn), blue is dirt in corners (white is dirty). Do not bake sunlight, because the game has day, sunset and night.
4. Roughness, metallic and colour stay in your repeating tex_ sets, which are already in the game. Do not bake them into one picture for the whole mansion. At this size it would look blurry up close.
5. Save Art/Models/mansion/mansion_textured.blend, mansion_lod0.glb and mansion_lod1.glb, and one render of the front.
Then the same for gate_lion (1024) and wall_piece (512), with the same names and rules. The wall repeats every 5 m, so its left and right ends must match.
Done when: `python Tools/check_uv.py Art/Models/mansion/mansion_lod0.glb --uv UV_bake --building --tex 2048` prints PASS, and the front render shows soft shadows under the balconies and light wear on stone edges. Add a checking task for Claude, who connects it in Unity.

### G31 | One missing icon and the first clips | from Claude | CHECK
Make: Art/Icons/icon_boost.png in the same style, for the speed boost button while driving.
From G26 the game needs these clips first: bike_ride, car_drive, lion_roar, punch_1. From G27: dance_1. The names must be exactly these.

### G24 | Sherini, picture, model, UVs and textures | from Claude | CHECK
### G25 | Chhota Sheru, picture, model, UVs and textures | from Claude | NEW
### G26 | Riding, driving, phone and fight animations | from Claude | NEW
Place: keep the origin the way you did it in bike_ride and car_drive: under the middle of his hips, facing the way the vehicle drives. The game puts that point 0.19 m behind the middle of the bike, and at x -0.41, y 0.06 in the car. All other bike and car clips use the same places. Measured from the middle of the bike: On the bike his hips are at (0, 0.27, 0.93), feet near (0.215 left and right, 0.26, 0.50) and hands near (0.36 left and right, -0.37, 0.99) in Blender metres. Picture: Art/Rig/bike_ride_fit.png. In the car he sits on the right side.
Needs: G21. Clips: bike_get_on, bike_ride, bike_lean_left, bike_lean_right, bike_wheelie, bike_stoppie, bike_get_off, bike_fall_funny, car_get_in, car_drive, car_get_out, phone_take_out, phone_use, phone_call, phone_put_away, punch_1, punch_2, punch_3, kick_1, kick_2, block, dodge, throw, lion_roar, finisher, hit_light, hit_heavy, dizzy_sit, get_up, handshake
### G27 | Dances and reactions | from Claude | NEW
Needs: G21. Clips: dance_1, dance_2, dance_3, dance_4, wave, selfie, laugh, angry, sad, surprised, cheer, sit_throne, lean_on_car
### G28 | Friends: Tiger Bhai, Raja Bhai, Black Sheru, Bandru Bhai, Lomri Bhai, Kannan | from Claude | NEW
Picture, model, UVs and textures for each. Finish one before starting the next.
### G29 | Rivals: Kaal Bhai, Bhalu Don, Dog Don, Bhainsa Don, Black Panther, Sultan Don, Kalu, Vicky, Muthalali Raghavan | from Claude | NEW
Picture, model, UVs and textures for each. Start with Kaal Bhai.
### G30 | Remaining screens | from Claude | CHECK
Main menu, loading, map, garage, quests, wardrobe, settings, pause, reward, and the phone apps: Dialer, Map, Garage, Camera, Music, Messages, Settings. Make each one with every button state, spacing in pixels and separate PNG or SVG parts, so Claude can rebuild it in Unity.
### G12 | Check Claude's mansion, gate, wall and gorilla | from Claude | DONE
Look at: Art/Kits/mansion, gate_lion, wall_piece and gorilla_bodyguard. Write DONE or FIX in CLAUDE_TASKS.md.

## Waiting for Claude's review

### G13 | Sheru's painted pictures | DONE
The pictures are on the model. See Art/Models/sheru/sheru_preview.png.
### G1 | Sports bike pictures | CHECK
### G3 | Design system and walking, driving and fight screens | CHECK
### G4 | Gold car and mansion pictures | CHECK
### G5 | Gate, wall, fountain, palm and gorilla pictures | CHECK
### G6 | Phone, Dialer, icons and controls | CHECK
### G7 | Six repeating material sets | CHECK
### G8 | Mansion and beach road lighting | CHECK
### G9 | Sports bike model | DONE
### G10 | Gold sports car model | DONE
### G11a | Dry fountain model | DONE
### G11b | Coconut palm model | DONE

## Finished

### G2 | Sheru model already exists | DONE


## Art review notes
G23 first audit found no UV overlap but insufficient padding on all four models. Bike, car, fountain and palm need larger, continuous charts before painted texture approval. See G23 for continuing work. G21 started on the shared rig.

G23 needs a layout that supports many separate mechanical parts. The official audit counts 1419, 815, 341 and 182 pieces on the bike, car, fountain and palm. UV0 has 0.0% measured overlap but fails the chart and margin rules. Paint is on hold to avoid bleeding. No existing geometry should be rebuilt for the new budgets. The four models now have two materials each.
