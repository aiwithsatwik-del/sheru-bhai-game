# Coast Cafe seated menu

Open [the interactive preview](../../../../Art/UI/cafe/selection/index.html) in a browser from a full checkout. It uses the existing Barlow Condensed and Anek Telugu fonts. [First view](start.png) · [Three picks at 1920 × 1080](1920.png) · [20:9](1600.png) · [Small screen](640.png) · [All ten](all.png)

Move the pointer or use the arrows to preview. Click, tap or press Enter to toggle. Keys 1 to 9 and 0 pick items 1 to 10. The options run down the right side. A turquoise diamond marks each selected dish. The lower left shows the picks in order. Space confirms and Backspace leaves. Standard controller inputs are stick or D-pad for focus, A to toggle, X to confirm and B to leave.

The front end runs locally. Confirming emits a cafe-order event and shows the total. No payment, seat, camera or kitchen state is changed. The illustration uses Sheru's painted front reference. This screen is a visual target for G134. Keep G134 open for the in-game handoff, camera, data binding, sound and tests.

## Menu art
Both transparent atlases have three columns and two rows of 512 pixel cells. Read from the upper left across each row. These are the large selection illustrations. The small model renders remain available for other uses.

| Atlas | Top | Bottom |
| --- | --- | --- |
| south.webp | chai, coffee, cold_coffee | samosa, dosa, vada |
| sweets.webp | pakora, laddu, jalebi | kaju_katli, round tray, feast tray |

The three WebP files total 1,309,866 bytes on disk. Measure resident texture memory separately in Unity. Food and prices follow G131. All ten total ₹310. Masala chai, samosa and masala dosa total ₹85.

Tested locally at 1920 × 1080, 1600 × 720 and 640 × 360. Verified a disabled empty order, all ten picks and removals, arrow wraparound, confirm, leave, reopen and simulated standard controller input. Touch checked in a standalone 1280 × 720 browser preview.
