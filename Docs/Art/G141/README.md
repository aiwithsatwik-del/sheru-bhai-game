# G141 | Wheel clearance in Unity Play mode

Unity 6000.7.1f1 ran 17 scenarios on each of the three car prefabs at 50 physics steps per second. All 51 cases passed across 39,600 wheel samples, including 37,810 road contacts. The smallest measured tyre-to-panel clearance was **14.81 mm**. The biggest measured contact error along the suspension ray rounded to **0.00 mm**. See [all cases](results.csv) and [every wheel at every step](wheels.csv).

| Car | Front / rear radius (mm) | Steering limit | Minimum panel gap (mm) | Peak upward speed parked for 5 s (m/s) | Top speed (m/s) | Peak upward speed under braking / 30 m/s kerb / 6 m drop (m/s) |
|---|---:|---:|---:|---:|---:|---:|
| [White and gold](car_white_gold_compare.jpg) | 350 / 350 | 24° | 14.92 | 0.022 | 58.05 | 0.350 / 0.812 / 0.415 |
| [Roadster](car_roadster_compare.jpg) | 325 / 345 | 28° | 14.81 | 0.043 | 58.05 | 0.080 / 0.841 / 0.485 |
| [Black and blue](car_black_blue_compare.jpg) | 325 / 345 | 28° | 14.91 | 0.021 | 58.07 | 0.076 / 0.353 / 0.411 |

The comparison pictures use the same 1.7 m camera with day lighting above and night lighting below. Left shows the original panels at the old 140 mm wheel limit. Right shows the generated arch at the measured limit. These are staged travel extremes. [The original report](fault.jpg) shows the fault in the game.

![White and gold at both compression limits](car_white_gold_compare.jpg)

## What changed during testing

1. The first pass exposed a parked bump stop, triangles crossing the wheel well and a hard kick on kerbs. The stop now starts two thirds of the way up from the modelled wheel centre. The prefab builder opens intersecting triangles on generated copies of the three legacy kits. Swept collision and cancelling only inward speed at the stop reduced the kick.
2. The first pictures had a dark opening frame, poor contrast under the sill and some pre-impact frames where the minimum panel gap tied. The camera now warms up, the light separates the wheels from the ground, and the test records peak compression during the event. Each scenario JPG shows the windscreen, side and low front. For example, see the [roadster on a kerb](car_roadster_kerb15.jpg), [white and gold after impact](car_white_gold_wall.jpg) and [black and blue landing](car_black_blue_drop6.jpg).

## Fit and measurements

The original outer paint estimates spanned 10 to 135 mm. Including inner panels and all three detail levels in a steered cylinder test found obstructions even at home. The builder trims the swept volume on the affected prefab meshes, allowing 22 mm of rise plus a clearance margin. It then measures the result in 5 mm steps at 1° steering intervals. All six axles measured **20 mm** of usable upward travel. The source kits, tyre sizes, seats and cabin transforms are unchanged. New kits with insufficient room fail prefab generation.

The Play mode test steps Unity physics with pilot input and interpolation off. It checks the four wheel poses after placement, expands each tyre cylinder to the nearest panel triangle across all detail levels, and rebuilds the gauge after damage. The gauge measures to 0.1 mm resolution. Wheels 0 and 1 are the front axle. The other two are the rear axle. A blank road value means the ray did not find contact within travel. Road error measures the distance along the axle's suspension ray minus its radius. It does not measure sidewall clearance against a vertical kerb face.

Cases cover parking, full throttle, braking from 58 m/s, full steering input both ways parked and starting at 10 m/s, an 80 mm kerb at 5, 15 and 30 m/s, and 1, 3 and 6 m free drops at 15 m/s onto flat ground. Cheats use 1.8 times speed and 2.6 m/s² gravity. The wall test uses the estate wall's 47 × 3 × 1.2 m collision box at 24 m/s, then removes it and accelerates. The second crash pushes into an opposing car. The obstacle is out of the way for the review cameras. Both crashes reduced vehicle condition on all three cars.

## Repeat

From the repository root in a separate Unity project copy with game art present, run the following command with graphics enabled. The Play mode callback exits the editor when finished. Omit `-quit`.

```powershell
Unity.exe -batchmode -projectPath Game -executeMethod SheruBhai.EditorTools.WheelTest.Run -logFile g141.log
```

Add new prefab names to `WheelTest.Cars` to repeat the same suite. Unity logged an editor search-index exception during startup. The project compiled, entered Play mode and finished the suite with exit code 0. The isolated course leaves controller feel, interpolated movement, hill approaches and the full estate scene for in-game review.
