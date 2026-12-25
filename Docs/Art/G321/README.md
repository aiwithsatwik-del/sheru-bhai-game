# G321 · Camera checks

The columns link to the in-game views from the coastal road and the sea. Each strip runs from top to bottom in the order listed.

| State | Views in order | Day | Night |
|---|---|---|---|
| On foot | Near, normal, far | [3 views](day/foot.jpg) | [3 views](night/foot.jpg) |
| Driving | Near, normal, far, driver's seat, bonnet | [5 views](day/car.jpg) | [5 views](night/car.jpg) |
| Riding | Near, normal, far, handlebar | [4 views](day/bike.jpg) | [4 views](night/bike.jpg) |
| Swimming | Near, normal, far | [3 views](day/swim.jpg) | [3 views](night/swim.jpg) |

## Recheck in the estate

1. Cycle V through every row, holding a press to confirm the view changes only once. The view label lasts one second. Swimming shares the foot choice.
2. Open the phone, press V and close it. The old view should remain. Press V again to advance. Try a right-stick click and the VIEW button in a car and on a bike.
3. Turn the driver's head by dragging, then accelerate and release. The view should settle back to the road. Test beside a wall.
4. Choose far on foot, driver's seat in the roadster and near on the bike. Relaunch, revisit each and confirm those choices.

Use the normal scene builder to refresh the first-person hand mesh. It uses Sheru's existing weights, skeleton, materials and driver animations. His third-person model stays intact. Changes between cameras on opposite sides of the roof use a short fade and separate anchors so the camera never travels through the roof.

## Observed in the isolated Unity editor

Before the fix the virtual keyboard reported V held but the single-frame edge was false. None of 12 attempted changes reached the original views in this test. The new rising-edge check worked across all four states. The test used Input System keyboard state, virtual right-stick presses, the actual VIEW button callback and the phone's open/close methods. While the phone was open V left the view alone. Immediately after closing, V went from Normal to Far.

The first captures showed the chain over the bars, cut-off hands and too much sleeve. The camera now has a separate arm skin and closer handlebar anchor. The new arm mesh uses 3,423 vertices. Both day and night passes completed 15 V changes each. After a separate editor launch all three stored choices returned, a 24° drag turned the cockpit 23.49° in seven frames, and a test wall 1.8 m behind the player left 0.20 m clearance. The photographed vehicles are the roadster and the sports bike.
