# Coast Café • direction and review

The original 720p visit remains the baseline. The new capture runs at 1920 × 1080, 24 fps with stereo audio. The film follows the first visit with all ten dishes selected. The total is ₹310 before a ₹1,00,00,000 tip.

## What changed after watching

| Cut | What stood out | Revision |
| --- | --- | --- |
| Baseline • 2m 21s | At 36s the host has a broken profile. At 93s an eye appears behind her ear. Table rings remain after props move. The meal stays in a frontal shot for about 26 seconds. | The host used the same material in both places. The original colour bake contains projected face and cloth fragments. The fabric import now repaints the affected areas from mesh coordinates through the three UV layouts. Added stone caps and brass rims. Planned the shots in [the storyboard](storyboard.md). |
| First • 3,446 frames | The chair crosses the lens during the pull. Frame 829 sees the wall on the return. The phone reads as a prop. Guests sit at a bare table. The music arrives before the gift. The wrist misses a far target by up to 24.2 cm. | Reframed the seat and return. Cut to the pan during the doorway crossing. Added guest food, finger placement, High depth of field and the first van effects. Moved the musical accent to payment. |
| Second • 3,409 frames | Table edge in frame 69, counter blocks the greeting in frame 141, wall at frame 551. A longer arm solve still misses distant plates by 24.4 cm. Plates vanish during standing. | Moved the lens outside furniture, changed the greeting cut, showed the stove during the outbound crossing. Added spine lean and a near-edge pickup. Retained the dishes into the exit. Added window motion, amplitude analysis and broader contact checks. |
| Third • 3,351 frames | Wrist error fell to 4.4 cm maximum. The table-height test still flagged cuffs and hands. The bill was a thin bar. The phone hand covered the payment target. Tyre trails were clear but smoke was hard to see. | Tucked the elbows and lifted the hand path over the edge. Reworked the receipt, rupee symbol, index fingertip and celebration. Replaced the brake particle simulation with puffs placed from each rear wheel on the shot clock. Faded the end of the mix. |
| Fourth • 3,351 frames | The bill and tip read clearly. The left edge of the chair still fills the shot at frame 67. At frame 1,034 the cup sits behind straight fingers. The wrist maximum was 4.51 cm. | Moved the low camera inside the chair line and turned the drinking angle toward the cup. Measured the glass before lifting it, aligned the knuckles with the vessel and curled the fingers and thumb around opposite sides. |
| Fifth • 3,351 frames | The camera clears the chair. The glass turns with Sheru's hand and the thumb opposes his fingers. The three vans stop with a minimum recorded gap of 2.24 m. | The first cup is small beside Sheru's paw. The chair pull and bite gestures still have some loose contact. Skin around the host's ear and collar needs finer blending. |

Each recording was decoded in full. Review used chronological one-second contact sheets, additional targeted frames, cue logs and the entire audio track. The review is sampled visually. Each frame also has numerical checks. In the last cut the mean luma of individual frames ranged from 78.49 to 135.16 on the 8-bit scale. The flags describe proximity, with some contacts hidden by clothing or furniture.

## What the numbers mean

The test player measures each wrist target during the central portion of each bite, and the position of the tray after serving. The later captures also check Sheru's deformed vertices against a band at the tabletop, the knuckles, an estimated chair back and distance to the host's centre. The chair estimate does not follow its slide. These checks flag frames to inspect. They cannot certify that every visible surface is clear.

The fifth pass lasts 139.625 seconds. All 25 dialogue clips finished inside their cues. The transfer lands at 82.79 seconds, the street scene starts at 98.04 seconds and the third reporter starts at 120.75 seconds. SKIP returned control to the player. A separate sofa test passed seating, greeting, menu and standing. That test needed manual process cleanup after Unity logged shutdown.

Of 310 measured wrist targets, 95% were within 1.30 cm. The largest deviation was 4.51 cm. The tray stayed at its set height across 815 measured frames. The script flagged one hand frame (124), 59 body or cuff frames, 61 chair frames and zero host clearance frames. I checked all 116 distinct flagged images. The table hides the knuckle as Sheru sits. In the low shot his palm passes close to the chair rail, then releases early. The seat estimate overlaps his jacket on the way up. Some loose contacts or brief clipping remain possible.

The meal reuses the same reach for several solids. The phone screen, background patrons and steam are stylised. The lighting uses material highlights and soft shadows, with limited room reflections. The van slide and suspension use animated paths. Speech drives the jaw alongside the face poses, with limited individual lip shapes. The Telugu lines, room, tyres, camera sounds and score were mixed against the recording's event log and ducked around speech. The playable version mixes them at runtime.

[Seven comparisons](Before-After.jpg) show the earlier capture on the left and the fifth pass on the right. The images compare the same story moments at different times.

## Performance

Separate 1280 × 720 Windows development-player runs, without frame dumps, with a scripted clock and sound output disabled. Wall rates include test automation and snapshots. Interior draw calls and triangles come from the end of the meal sequence. Street rates combine all 16 shots by elapsed time. Memory is peak sampled Unity used memory during the street sequence in MiB. Each row is one run. Low used the fewest draw calls and triangles but had a lower interior frame rate than Medium. Previous runs before the grip changes measured 320, 284 and 178 interior fps respectively. The variation is too large to project these timings onto a phone.

| Tier | Interior fps | Calls | Triangles | Street fps | Street peak triangles | MiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Low | 158 | 158 | 149,350 | 161 | 228,655 | 458 |
| Medium | 211 | 203 | 346,467 | 166 | 511,277 | 561 |
| High | 189 | 276 | 341,985 | 151 | 604,555 | 602 |

Low uses cheaper background guests and skips the window meshes, steam, additional lighting, depth of field and tyre trails. Medium keeps window cloth, a fill light, steam and tracks. High adds shadowed fill, plants, dust, depth of field and tyre smoke. All three measurements use the player from f51001d. The High street run includes the final smoke mesh. Low and Medium do not instantiate that mesh. A physical Android GPU, thermal throttling and battery consumption remain untested.

## Reproducing the review

Use an isolated copy with separate player settings. This game branch contains the scene, graphics, music and effects. The private voice session and its voiced movie stay local. Copy the matching 48 kHz mono WAV files into `Game/Assets/Resources/Cafe/Voices` before building locally. The game also accepts the existing `Resources/Voices` location. There are 38 files in the dialogue sheet. The first-visit path uses 25, including the two diners. Alternate and repeat lines do not all occur in this cut.

Use the existing `SheruBhai.EditorTools.CafePart.RefreshTest` Unity entry point on the prepared isolated project. Check that the product name is **Sheru Cafe Three Tests** before running the harness. The switches are `-cafe3test <new-output-folder> -cafeQuality 2 -renderCafe -screen-fullscreen 0 -screen-width 1920 -screen-height 1080 -noaudio`. Omit `-renderCafe` for performance checks. The quality index runs from zero to two. The harness checks billing, bank records, the door, all news shots, separation between vans and restoration of control after SKIP.

Run `py -3.13 Tools/cafe/verify_visit.py <take> --voices <voice-folder>` for coverage and `py -3.13 Tools/cafe/mix_visit.py <take> <voice-folder>` for the 48 kHz mix. The movie uses the same assets as the player, mixed offline against frame events. FFmpeg and NumPy are required for the mix. In the live game, playback and ducking respond to menu and service events.
