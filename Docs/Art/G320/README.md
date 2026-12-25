# G320 · Straight driving

Run Unity in a separate project copy with all private models exported locally. The test rebuilds vehicle prefabs and fails if any production model is missing. Leave off the quit flag so Play Mode can finish.

```
Unity.exe -batchmode -projectPath Game -executeMethod SheruBhai.EditorTools.SceneBuilder.StraightDriving
```

Each of 11 cars and 5 bikes hit a side barrier from each direction at 30 m/s. The suite checks that the collision lowered condition. It preserves the dents and physics shapes, aligns the vehicle on a level road and clears the impact velocity and temporary engine stall. It sets the exact condition to separate sustained drift from the initial collision. A separate run calls Repair() on a wreck.

A virtual keyboard holds W through GameInput for 500 steps of 0.02 s. Each row includes two independent drives followed by one second of W+A or W+D. The limits apply to the worst heading and lateral position reached at any step. Differences in the magnitude of the turns must be below 0.5°. The suite also tests one wreck per model using Vehicle.Pilot and compares repairs to a fresh vehicle.

| Condition | Cases | Before max drift (m) | After max drift (m) | After max heading change (°) | Max turn difference (°) |
|---|---:|---:|---:|---:|---:|
| 1 | 32 | 0.008 | 0.007585 | 0.008423 | 0.1135 |
| 0.45 | 32 | 198.194 | 0.002247 | 0.005194 | 0.1052 |
| 0.2 | 32 | 149.391 | 0.000108 | 0.000034 | 0.0002 |
| 0 | 32 | 43.145 | 0.000041 | 0.000017 | 0.0002 |
| repair | 32 | — | 0.007585 | 0.008423 | 0.1135 |

[Original W runs](before.csv) · [Repaired runs, turns and fresh references](driving.csv)

The old damage bias affected all 96 low-condition cases. The corrected steering depends only on the player or pilot. No further sustained pull exceeded the limits. Dents, engine power loss, speed limits and the steam effect still use their existing logic. These are Play Mode physics measurements, not a test of uneven roads or the immediate impact impulse.
