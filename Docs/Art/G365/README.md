# G365 · Plaza, 10 minutes

Windows development player, Lite, 960 × 540. Eight active ClipPlayer components on entry including the hero. A rotating plaza camera, 180 rendered warm-up frames, 30 FPS cap and one explicit scene render per frame. See minutes.csv. This is the existing scene before G323, G80 and G82. No synthetic live traffic is counted.

- 29.95 frames per second (frames divided by 600 s), 314.1 ms longest frame. 2 one-minute windows exceeded 66 ms. The earlier memory run and an editor build overlapped. The 314 ms stall coincided with a stall in the other player. Causation is unproven.
- Peak sampled Unity allocation 293.8 MiB, peak system sample 675.6 MiB. Mean triangle and draw samples are in the table.
- A 10-component AudioSource stock rejected overflow, released all slots and completed 10,000 take/return cycles. GC.GetAllocatedBytesForCurrentThread measured 0 bytes across the warmed loop. This is not a claim about allocation across the entire game.
- Reserving 2 guards, 1 police officer and 1 mission actor leaves 4 of 8 pedestrian slots. Two police cars and one mission car leave 3 of 6 traffic slots. A test Rigidbody was kinematic at 120 m and restored contacts and 11 m/s at 70 m with 30 m/s closing speed.
- ClipPlayer uses the manual graph clock for visible Lite NPCs, with a tenth-second cadence beyond 25 m and no evaluation while hidden. Recording and the hero keep their existing clocks.

The street spawners must call FreePeople and FreeCars and return surplus ambient actors before new priority arrivals. MoveTraffic is a lane-to-physics helper for the future traffic fleet. The generic pool accepts prepared people, vehicles, sounds and smoke. Existing player-summoned vehicles are outside this pool. Full population, whole-frame allocations and the 66 ms goal remain open.
