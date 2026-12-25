# G140 · Mouth checks

Unity 6000.7.1f1, isolated project and player settings. Base revision 9fb9456. Use [Sheru close](sheru_0_pairs.jpg) and [Sheru medium](sheru_1_pairs.jpg) to see the change at the corners. The blue backdrop makes a missing triangle easy to spot. The material still culls back faces.

## Reading the sheets

The columns show −45°, front, +45° and profile. In each pair the original is above the repair. The first three pairs show rest, speech and roar in daylight. The last three use cool night lighting with a warm fill. These are controlled Unity head portraits, with each imported skinned pose baked for capture. They use the game materials.

| Character | Close | Medium | Close comparison | Medium comparison |
|---|---|---|---|---|
| Sheru | [15 poses](sheru_0.jpg) | [15 poses](sheru_1.jpg) | [Pairs](sheru_0_pairs.jpg) | [Pairs](sheru_1_pairs.jpg) |
| Gorilla | [15 poses](gorilla_bodyguard_0.jpg) | [15 poses](gorilla_bodyguard_1.jpg) | [Pairs](gorilla_bodyguard_0_pairs.jpg) | [Pairs](gorilla_bodyguard_1_pairs.jpg) |
| Sherini | [15 poses](sherini_0.jpg) | [15 poses](sherini_1.jpg) | [Pairs](sherini_0_pairs.jpg) | [Pairs](sherini_1_pairs.jpg) |

Rows in the 15-pose sheets run from rest through jaw, wide, round, bite, smile, sad, left blink, right blink, brows up and brows down. Each individual shape uses 100%. Then come 60% jaw with wide, round and smile. The last row is the roar with full jaw, 25% wide and brows down. Sunglasses cover the blink on Sheru and the guard.

## Repairs and checks

1. Fixed reversed triangles on both detail levels and reconnected the gorilla's two coincident corner points. The six mouth linings now meet their lip edges with no open or inconsistently directed edges. Recessed teeth and tongue and turned the lower teeth around the jaw hinge.
2. The first comparison showed a dark line dividing Sheru's tongue, too little clearance above the floor of the mouth and a glimpse of green behind Sherini's teeth. Adjusted the inner floor during jaw opening, lifted the tongue and brought the back of Sherini's mouth forward to clear the collar. Retested all poses. No tooth or tongue triangles intersected the outer lip surface in the 90 Blender pose checks.
3. Compared the Blender files against the originals. Same bones, skin weights, face shape names, UV coordinates, triangle totals and far mesh positions. Close and medium totals are 29,918 / 11,957 for Sheru, 10,517 / 3,565 for the guard and 14,090 / 6,932 for Sherini.

## Play Mode

Ran the estate scene in a separate Unity project. Played the walk, run, car_drive and bike_ride clips for 300 frames each at 30 fps. The highest non-blink weight on either body was zero. These were controlled clip tests with the movement controller disabled.

On each forced detail level the Telugu test line reached 69.37% jaw and returned to zero within half a second of the end. Roar reached 99.45% and returned to zero within two seconds. Then opened the actual three-line gate conversation through Talks.Open. Both speakers moved their jaws (Sheru 68.47%, guard 69.34%) and returned to zero. Game.Roar also reached 99.45% and closed by two seconds. The test called the game actions directly.

The next build should still be checked with live inputs, normal camera distance changes and device quality settings. These tests ran in the editor.
