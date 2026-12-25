# Two bodyguards who follow Sheru

The owner asked for this on 2026-12-24: two bodyguards with guns, like real security. They follow Sheru wherever he goes, and when he drives, they follow in their own car. ChatGPT builds it (G100 to G105 in CHATGPT_TASKS.md). Claude checks each step (C160 to C164). Where a task and this page differ, the task wins.

## What it should feel like

Sheru is the boss, and everybody can see it: two big, serious gorillas in black suits, always a few steps behind, a black car always in his mirror. They are calm and good at their job, and a little funny when they speak. They must never be in the way. If the player has to walk around them once, push past them in a door, or cannot see Sheru because of them, it is wrong.

- **The guns are for show.** Nobody ever shoots, aims at anybody or threatens with them. No shots, flashes, bullets, magazines on the ground or reloading. No button for the gun. The game is 13+.
- **They save the boss.** When police chase Sheru, they hold the police back so he can escape. The owner asked for this on the same day. See "Saving the boss".
- They are two new gorillas. The four guards at the gate and the door stay where they are.
- What they say is Telugu, from `Dialogue/Telugu/guard_lines.csv`. Labels are English: "Bodyguard".

## Files

`Game/Assets/Scripts/Guards/`, `Game/Assets/Editor/Guards/`, `Game/Assets/Resources/Guards/`, `Tools/guards/`. No other file in `Game` changes, except in your own `Street` folder where a task says so.

| File in Scripts/Guards | What it does |
|---|---|
| `Guards.cs` | The one component in the scene. Knows both guards and their car, records Sheru's track, decides: on foot, in the car, waiting. `public static Guards Now` and `public bool On`. |
| `Guard.cs` | One guard on foot: follows, stands, steps aside, opens doors, gets in and out. Is an `ICanBeHit`. |
| `GuardCar.cs` | Says where their car goes and how fast. The driving itself is `Street/RoadDriver.cs`, the same as for the police. |
| `GunHold.cs` | A `BodyFit`: both hands on the gun, over any clip. |
| `SeatFit.cs` | A `BodyFit`: the passenger's pose. The driver uses the finished `DriverFit`. |
| `GuardTest.cs` | The automatic test, see "Test". |

The code rules of Docs/street.md count here too: one component per file, `Start` and not `Awake` for anything of the player, no memory for each frame, layer 2, `Time.deltaTime`. All guard code together stays under 0.3 ms per frame on the PC.

## Sheru's track

There is no NavMesh in the game, and none is needed: **where Sheru went, they can go too.** `Guards` records his places in a ring buffer of fixed size (300 points):
- On foot a point every 0.5 m, only while `player.OnGround`. Each point keeps the place and the time.
- In a vehicle a point every 3 m, only while `Vehicle.Grounded`, with his speed.
- A teleport (more than 8 m in one frame) clears the track.

They walk along this track, so they use the same doors and stairs as he did. If a straight line to a later point is free (sphere of 0.35 m at height 0.9, mask `~(1 << 2)`, and the ground on the way is never more than 0.4 m higher or lower), they cut the corner. In the open that makes it look natural, and in the villa they stay on the track.

## On foot

- **Places:** one behind him on the left, one on the right, 2.6 m back and 1.4 m to the side while he walks, 3.5 m back while he runs. Turn these places slowly with the way he goes, not with where he looks, so they do not run around him when he turns on the spot.
- **Speed:** the same as his, a little more when they are far. Under 0.8 m from their place they stop, and they start again only when he is more than 1.8 m from where he stood. Use `ClipPlayer.Move(real speed, .2f)`, so feet do not slide. Top speed 8 m/s, and with the cheat "Super run" as fast as he is.
- **Standing:** they turn outwards and look around like security, each to his own side. After 20 seconds one looks at his watch or shifts his weight. The two never do the same thing at the same time: start one of them half a clip later.
- **Never in the way:** they never stop his body. Use `Physics.IgnoreCollision` between his CharacterController and theirs, and set it again every time either of them was switched off and on (getting off a vehicle and `Teleport` do that to his), because Unity forgets it. When he comes closer than 1.1 m, they step aside at 2.5 m/s, sideways to the way he goes.
- **Never in the picture:** nobody stands inside a wedge of 12 degrees to each side of the line from the camera to Sheru. If one is nearer than 1.3 m to the camera, switch his renderers off until he is out again.
- **Doors:** they never stop within 1.3 m of a `SwingDoor`, `RollDoor` or `Rooms.Doorway`. A door that is shut on their way they open with `Use(true, own place)`, and in `OnControllerColliderHit` they push it like Player does. The first one through waits until the second is through as well.
- **Inside a house** (`Rooms.At(place) >= 0`, look up all `Rooms` once in `Start`): they stay 3.5 m behind on the track, and stand with their back to a wall. They follow him into every room, because the owner wants them with him at all times. In a room smaller than 5 x 5 m only one comes in and stands beside the door, and the other one waits outside it.
- **Not into the bathroom:** when Sheru is in the bathroom, both wait outside until he comes out. The villa gets a room named `bathroom` with two places outside its door, `bath_guard_left` and `bath_guard_right` (from `SceneBuilder.Places()`; yaw is the way they look, away from the door). They go there, stand with their backs to the door, and leave the way out free. `Bath.Private` (Scripts/Rest/Bath.cs) is true while he is in there. As long as that file is not there, test the bounds of the room yourself. A guard who is inside when Sheru goes in leaves first. Other bathrooms, without such places: one on each side of the door.
- **Seats:** 0.9 m in front of a seat stays free while Sheru sits there or goes there.
- **Far behind:** more than 45 m along the track, or stuck for 4 seconds: put them on a track point 10 to 20 m behind him that the camera does not see. Check both the camera's view and a free line. If there is no such point, wait. Nobody ever appears or disappears in the picture.
- **Jumping:** where the track goes up or down more than 0.4 m between two points, they jump it (`jump_start`, `jump_air`, `jump_land`) if it is less than 1.6 m, and otherwise count as stuck.

## Swimming, bike, fights and all the rest

| Sheru | What they do |
|---|---|
| swims in the sea or a pool | They stop on the last dry point (`player.LastDry`), at least 1 m from the water, look at him, and walk along the edge if he swims along it. Line escort_004, once. When he is out, they come back, with escort_005. They never go into water deeper than 0.3 m. |
| gets on the bike | They take their car, the same as when he drives a car. |
| talks to somebody | They stand still, 3 m away, and turn outwards. |
| fights (`player.Fight.Target`) | They go 5 m back and watch. They never help, because it is his fight and the quests count on that. After a win: escort_012. |
| punches or kicks one of them | `Punched`: he staggers one step (`hit_light`), escort_007, and goes on. He never hits back. |
| drives into one of them | `Hit`: he jumps aside (`dodge`), from 6 m/s he sits dizzy, gets up, escort_008. No stars and no fine, because he is family. |
| has police stars | They hold the police back so he can get away. See "Saving the boss". Until G105 is built they only follow him. |
| was caught or was put somewhere else | The track is cleared, and they come back as in "Far behind". |
| is in photo mode | They stay in the picture. That is what the owner wants to show. |
| starts "Everyone dances" | They dance too: add both to `game.crowd` in `Connect`. Do not change their clip while `game.EveryoneDances` is on and they stand. |
| gives himself a giant or tiny body | Distances times `player.Size`, but at least the normal ones. |

The owner, 2026-12-25: they are kept or sent away in the phone app "Security", and stay outside at the auction and similar events (G325, which wins over this page).

If `Guards.Now.On` is false, both of them and their car go away, out of the picture first. It is saved in PlayerPrefs as "guards" and is on at the start. Claude adds the switch to the phone's Settings.

## Saving the boss

When the stars come up, the guards work for his escape. It is film comedy: big, polite gorillas who are suddenly very much in the way. **No shot, no aiming, no punch, nobody hurt.** The guns stay on their straps, pointing down, because both hands are needed. Nobody falls into water, off a roof or in front of a car.

**On foot**
- Each guard takes the officer who is nearest to Sheru, never both the same one, if that officer is within 15 m of Sheru and 20 m of the guard. He runs between them and spreads his arms (`block`). The officer has to run around him. Do not call `Hold` for this, because after a hold he is free for 10 seconds.
- If the officer comes within 3 m of Sheru, the guard takes him around the middle from behind or from the side, lifts him a little and carries him 2 to 4 m away from Sheru (`grab`, `hold`). `officer.Hold(guard, 5)`. The officer kicks with his legs and scolds. After 5 seconds the guard puts him down gently, straightens his cap and says sorry (`put_down`). The same officer cannot be held again for 10 seconds.
- **If an officer is already catching Sheru** (the ring is filling), this comes before everything else: the guard pulls him off, the ring runs back, line escort_017. That works once for each guard in every 20 seconds.
- Both feet of the officer stay above free ground: check the way with the same sphere as on the track, and hold him on the spot if there is no room.

**With the car**
- If Sheru drives and a police car is within 60 m behind him, their SUV drops back between them, stays in front of the police car for up to 6 seconds, and drives a little slower than it, never under 8 m/s. Then it lets it pass and catches up again. It may take the place of a police car's way, but it never rams: at most 3 m/s difference when they touch.
- If they are far enough ahead (30 m) on a street, it may stop across the lane for up to 6 seconds, then clear the road. Never on a crossing with people on it.
- One police car at a time, and 8 seconds of rest between two blocks. The police car brakes and drives around the SUV by itself (RoadDriver).
- If Sheru gets out, they get out too and help on foot.

**Then back to him.** When no officer or police car is near him, or he is more than 60 m away, they let go and catch up as in "Far behind". When the stars are gone: escort_020.

**So that it stays a game**
- They help, but Sheru has to get away himself. The time for getting away in Docs/street.md does not change. A held officer cannot catch him, but he still sees him.
- They hold at most two officers and block one car. So with 1 star they nearly always save him, and from 3 stars somebody always gets through.
- They give Sheru no heat, whatever they do. They themselves are never arrested. If Sheru is caught, they stand beside him with their heads down, escort_021.
- In the 3 minutes of test 8 Sheru stands still in the open: caught within 60 seconds at 3 stars and more, even with their help.
- Nothing of this happens in quests where police are off.

From the police side use `Officer.All`, `bool Officer.Hold(by, seconds)` and `Wanted.Now.Stars`, made in G84. Read "When the bodyguards help" in Docs/street.md first. `Hold` keeps its waiting time itself. G105 also needs `Officer.MoveHeld(place, turn)`, with which a guard carries an officer he holds. Add it there, because Scripts/Street is yours too. If `Guards.Now` is off, police work as before.

## Their car

- It is a normal `Car` with `locked = true`, one of its own, always the same. At the start it stands at (-21, 0.02, 21), turned -60. Check that the place is free.
- **Getting in:** when Sheru sits in a vehicle and has moved 3 m, they run to their car if it is nearer than 25 m with a free way. They get in from both sides: driver on the right, passenger on the left. If the car is farther away, or he is already 30 m gone, they run after him until the camera does not see them, and then the car comes along the track behind him with both of them inside.
- **Following:** it drives along his track, `max(9, speed x 0.9)` metres behind him, at most 35 m. `RoadDriver.Follow` gets the points, and the speed is his speed at that point, a little more when the gap is too big. So it takes the same gate, the same road and the same hill as he does. On a straight road let it drive half a metre beside his line, so it does not look tied to him.
- **Faster than he is:** topSpeed 78 (his boost) and a little more power than his car. Do not divide by the speed cheat here: with the cheat they are faster too.
- **Far behind:** over 60 m it may drive up to 1.3 times his speed. If `CityMap.Route` is less than half as long as his track, it takes the route. More than 140 m away, on its back, or stuck for 4 seconds: `PutAt` on a track point 50 to 80 m behind him, out of the picture, already driving at his speed (at most 20 m/s) with free road ahead. Then `Repair()`.
- **He turns around and comes at them:** it pulls over to the left, stops, lets him pass, and goes on from the nearest new point.
- **He goes backwards:** it brakes, and rolls back at up to 4 m/s if the road behind is free.
- **Never a problem for him:** while it moves, its colliders ignore his vehicle, or a small touch would damage his car (`Vehicle.OnCollisionEnter`). When it stands, it is solid again, but only once the two do not overlap. It brakes for people. While `Quests.Clock` is not empty it stays at least 25 m behind and never overtakes, so it is never in his way in a race.
- **He stops and gets out:** it stops 7 to 10 m behind him, at the left edge if there is a road, never in a gate, a door, on a crossing or on the spot where he gets out. They get out 1 second after he did. If he gets in again while they are getting out, they turn around and get in again.
- **He goes far away on foot:** the car stays where it is. When he drives again, "Getting in" counts.
- No siren, no horn concert: at most two short honks when he turns around and comes at them.

## How they carry the gun

One small, compact security gun, your own design, that nobody can take for a real model. It hangs on a black strap over the right shoulder, across the chest, pointing down and to the left at 45 degrees. Right hand on the grip with the **finger straight along the side, never on the trigger**, left hand under the front. While running it is close to the chest. In the car it lies on the lap of the passenger, and the driver's hangs at his chest. When they talk, wave, jump, sit dizzy, dance or open a door, the left hand or both hands let go and the gun hangs on its strap. It must never point at Sheru, at people or at the camera.

## How heavy

| | Low | Medium | High |
|---|---|---|---|
| Both guards, both guns and the car together | 12,000 | 20,000 | 32,000 |

At most one of the two in the close version on Low and Medium. Beyond 30 m no shadow. Read the level with `QualitySettings.GetQualityLevel()`.

## Speaking

Short lines over the head, with the same speech as in `Street/StreetHud.cs` (make that method public and static for this, it is your file). At most one line every 25 seconds from both together, never while Sheru talks to somebody, and never the same line twice in a row. Real conversations with the TALK button: Claude adds them to TalkBook as `guard_escort`. Give each guard a `Talker` with that name, but switch it off while they walk, and note that `Talker` turns him back to where he looked at the start of the game, so set his turn yourself after a talk.

## Test

`SheruBhai.exe -guardtest FOLDER` works like `-motiontest` (see MotionTest.cs): it plays by itself, writes `report.txt` with PASS or FAIL and saves a picture of every scene. It grows with each step:

1. Sheru walks and runs a fixed way: plaza, front door, hall, stairs, a small room, back out, gate, beach, along the water. Both guards arrive within 6 seconds each time, are never in a wall, under the floor or in the water, feet slide less than 3 cm for each step.
2. In all of test 1: he is never slowed down by a guard, no guard stops within 1.3 m of a door, no guard in the camera wedge for more than 0.5 seconds, and nobody appears or disappears in the picture.
3. Gun: in every state a picture from the front, the side and behind. Hands on the gun within 2 cm, muzzle under the horizon, never through the belly, the legs or the strap.
4. Driving: he drives from the plaza through the gate, one full round on the road at 15, 35 and 58 m/s, with a turn around, backwards, over a hill, and with sudden braking. The car is never more than 8 seconds stuck, never touches him while moving, never in the sea, and his car has the same `Condition` at the end.
5. Getting in and out ten times quickly, at the villa, on the road, at the beach, and from the bike.
6. Sea, pool, fight, punch, being hit, police stars, being caught, cheats for size and speed, and guards off and on.
7. FPS, triangles, memory for each frame (must be 0) and the time of the guard code.
8. Chases at 1, 3 and 5 stars, on foot, on the bike and in the car, each once with the guards and once without. Write down how often he got away and how long it took. With them he gets away clearly more often, but not always. No officer in a wall, in water or held longer than 5 seconds, no gun raised, no heat from the guards, everybody back at his place 15 seconds after the stars are gone. Also a bathroom: both wait outside, and nobody stands in the door when he comes out.
