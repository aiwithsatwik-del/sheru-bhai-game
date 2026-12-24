# People, traffic and police

The owner asked for this on 2026-12-24: people walk beside the road, and when we hit them, police stars come up and police come after us. ChatGPT builds it (tasks G80 to G89 in CHATGPT_TASKS.md). Claude checks each step (C80 to C89). This page holds the rules and numbers for all steps. Where a task and this page differ, the task wins.

## What it should feel like

Film comedy, 13+. A person who is hit flies in a funny arc, sits down dizzy with stars, gets up, shouts at Sheru and walks on. Nobody dies, bleeds or lies still. No guns, sticks or handcuffs. The police are loud, proud and a little slow, and catching Sheru ends with a scolding and a small fine. Being chased must be fun, and getting away must feel clever.

- Only grown-ups walk on the street. No children and no animals on all fours anywhere in this system.
- Everything people say is Telugu, from `Dialogue/Telugu/street_lines.csv`. Signs and labels are English.
- Hitting people never gives money, points or quest progress.

## Files

Places: `Game/Assets/Scripts/Street/`, `Game/Assets/Editor/Street/`, `Game/Assets/Resources/Street/` and `Tools/street/`. No other file in `Game` changes. The hooks (`MapPart`, `ICanBeHit`, `Vehicle.pilot`, `Vehicle.locked`, `Hud.Now.Extra`) are explained in "Rules for game code" in CHATGPT_TASKS.md.

| File in Scripts/Street | What it does |
|---|---|
| `Street.cs` | The one component in the scene. Holds the prefabs and the lines, fills and empties the street around the player, owns the pools. |
| `Walker.cs` | One person: walks, waits, steps aside, flies, sits dizzy, gets up, shouts, runs away. |
| `Traffic.cs` | Fills the roads, owns the pool, knows who is in which lane. |
| `TrafficCar.cs` | One car or bike of the town that follows a lane. |
| `Wanted.cs` | Heat, stars, who sees Sheru, getting away, being caught. |
| `RoadDriver.cs` | Drives any `Vehicle` through its pilot. Police and the bodyguards' car share it. |
| `PoliceCar.cs` | Decides where a police car goes and how fast. |
| `Officer.cs` | A policeman on foot. |
| `StreetHud.cs` | Stars, the caught ring, police marks on the small map, short speech over heads. |
| `StreetTest.cs` | The automatic test, see "Test". |

Rules for the code:
- Namespace `SheruBhai`, the same short style and comments as the other scripts.
- Every MonoBehaviour that the scene builder puts on an object has its own file with the same name, or the built game crashes at the start.
- Nothing in `Game.Awake` or your own `Awake` may use what `Player.Awake` makes. Use `Start`.
- Pools only. After the first 10 seconds nothing is created or destroyed, and nothing allocates memory each frame (no LINQ, no new lists, no string building in `Update`).
- Roads, lanes and pavements come only from `CityMap` (made in G70): `Length`, `Lane`, `Nearest`, `Exits`, `Route`, `WalkLength`, `Walk`, `Turn`, `TurnLength` and `StopAt`. The lights come from `CityLights`: `Green`, `Yellow` and `Walk(crossing)`. Never write road positions into the code.
- Everything on layer 2, like the player and his vehicles. Look for walls and ground with the mask `~(1 << 2)` and `QueryTriggerInteraction.Ignore`.
- Time comes from `Time.deltaTime`, so slow motion and the pause work by themselves.

## How many, and how heavy

| | Low | Medium | High |
|---|---|---|---|
| People at once | 10 | 16 | 24 |
| Traffic at once | 6 | 10 | 16 |
| Police cars at once, at most | 2 | 3 | 4 |
| Officers on foot at once, at most | 2 | 3 | 4 |
| Triangles for all of them together | 45,000 | 75,000 | 110,000 |

Read the level with `QualitySettings.GetQualityLevel()` (0, 1, 2) and follow it when it changes. When police come, traffic makes room: traffic and police cars together never go over the traffic number plus two.

- Only the two nearest people use the close version. Traffic uses the close version only for one car within 8 m. Beyond 30 m people cast no shadow.
- Beyond 40 m a person moves only every second frame, beyond 70 m every fourth, with the time added up.
- All the street code together stays under 1 ms per frame on the PC, seen in the Profiler.

## People

They appear between 25 and 90 m from the player, never where the camera can see them closer than 60 m, and go away beyond 110 m. Some districts are busier. A walk names its district, and the `blocks` of that district have a kind: bazaar 1.5, beach 1.2, towers and offices 1, homes and harbour 0.7, village 0.5, hill 0.2. The table above stays the most.

They keep to the left half of the pavement with a small offset of their own, walk 1.1 to 1.5 m/s and turn smoothly. At a corner they go on, or take a crossing if no car is nearer than 20 m or 3 seconds. Now and then one stops for 3 to 8 seconds, looks around, looks at a phone or talks with another one who stops too. Two people never stand in each other, and nobody walks through Sheru: they step around him.

They notice things:
- Sheru walks by within 3 m: one in five waves or greets him.
- A vehicle comes at them faster than 6 m/s and would reach them within 1.2 s: six out of ten jump aside in time. The others freeze with their hands up. So careless driving hits somebody, and careful driving nobody.
- A roar within 8 m: they jump and run away for 4 seconds. No stars for that.
- Somebody is hit within 20 m: they run away from Sheru, and one of them holds a phone to the ear.

## Traffic

- **Place:** cars appear on lanes 80 to 180 m away, out of sight, and go away beyond 220 m. Most drive on highways and avenues, some on streets, only autos and scooters in lanes. Never on the estate.
- **Speed:** the speed of the road, each driver between 85% and 110% of it. Pull 2.5 m/s2, normal brake 3, hard brake 8. Slower in corners, so that the sideways pull stays under 3 m/s2.
- **Gap:** 2 m plus 1.2 seconds of driving to whoever is in front, and Sheru, his vehicle, the police and the bodyguards' car count too. A row of cars starts one after the other, half a second apart, not all at once.
- **Changing lanes:** only where the road has two lanes in that direction, with an indicator for one second first, and when the other lane is free 12 m behind and 8 m ahead. Autos and scooters keep to lane 0.
- **Lamps:** brake lights when braking, indicators before turning, front lights at night (glowing faces, no real lamps).
- **Horn:** short honk when somebody stands in the way for 2 seconds or cuts in, at most one honk per second in the whole town and three different horns.
- **Sheru's driving:** they brake for him if they can. Coming at them on the wrong side they flash, honk and steer to the edge.
- **After a crash:** the car stands for 4 seconds, honks, then drives on at half speed to the next junction. If it lies on its side or stands across the road, it goes away when nobody looks, or after 25 seconds with a small fade. Cars behind it drive around or wait at most 6 seconds.
- **A siren behind them:** they move to the edge and let the police pass.
- **Never a jam that stays:** a car that has not moved for 20 seconds without a red light goes away when out of sight.

## Crossroads

- Where a car goes is decided 60 m before the junction, so it is in the right lane: left turn from lane 0, right turn from the inner lane.
- **signal:** green only for one arm at a time, and 2 seconds of red for everyone in between. A car enters only if there is room for it behind the junction, so the middle never fills up. Left turns also wait for their green.
- **stop:** halt at the line, then the one who came first drives first.
- **merge:** the smaller road waits for a gap of 4 seconds.
- **roundabout:** who is inside goes first. Clockwise, because we drive on the left.
- Every junction has a small list of reserved paths. Two cars whose paths cross are never in the junction together.
- **Crossings:** people go with the light of the road they cross at red. Without a light a car stops 3 m before the crossing when somebody is on it or waits at its kerb. After 15 seconds the group lets some cars through.

## When the bodyguards help

What the guards do is in G105 (Scripts/Guards). They hold the police up. They never hurt anybody, and their gun stays down on the strap and is never pointed at police or people.
- `Officer.Hold(by, seconds)`: a guard stands in the officer's way with open arms. The officer stands, struggles and scolds, and can neither run nor catch. At most 5 seconds, then he slips past and cannot be held again for 10 seconds. It returns false when it is not possible. A held officer still sees Sheru.
- The guards' car may stand across in front of a police car. The police car brakes, honks and drives around it (RoadDriver). For the first 6 seconds that does not count as stuck.
- At most one officer for each guard and one blocked place at a time, so from 3 stars on some police always get through.
- A held officer does not count for being caught, so the ring runs back. The time for getting away does not change. The guards win Sheru time, but he has to get away himself.
- None of it gives heat, also not when the guards' car touches a police car. The police never catch or chase the guards.

## Swapping models

`Tools/street/people.json` lists everybody who can appear: `name` (folder in Game/Assets/Art), `kind` (walker, officer), `clips` (people, ladies or police), `share` (how often), `size`, and `colours` for the dye picture. `StreetPart` reads it. A name whose model is not in the project is skipped, and without any walker the stand-in is used. So a new person needs one line and no code. The same list has `traffic` with name, share, and `only` (kinds of road). Models that the owner brings can have up to 18,000 triangles. Claude makes the light versions, and only those are used in the crowd.

## Being hit

By a vehicle, measured against its box and not only its middle, using the way it moved since the last step, so nothing is skipped at 60 m/s:
- Under 3 m/s: the person is pushed aside, scolds and walks on. No stars.
- From 3 m/s: he flies the way the vehicle goes and a little to the side. Distance `clamp(speed * 0.35, 2, 9)` metres, top of the arc `clamp(speed * 0.06, 0.4, 2)` metres. Look along the way for walls first and shorten the flight. He always lands on ground, never in water, in a wall or on a roof.
- Then he sits dizzy for 2.5 s (`Fx.Dizzy`), gets up, shouts one line and walks to the pavement. If a vehicle stands on him, he slides out sideways first.
- `Fx.Hit`, `Game.Thump`, a small camera shake, slow motion `SlowMoment(.4f, .25f)` at most once in 3 seconds. The vehicle loses 12% of its speed and gets no dent.

By Sheru's punch or kick: he staggers one metre back, sits down dizzy, and the rest is the same. While he sits, flies or gets up he cannot be hit again.

## Heat and stars

`Wanted` counts heat from 0 to 520.

Only what Sheru does himself counts: his punches and kicks, and the vehicle he drives (`Game.Instance.player.Vehicle`). The bodyguards and their car never give him heat. How the bodyguards help is in "When the bodyguards help".

| What Sheru did | Heat |
|---|---|
| Knocked a person over with a vehicle | 40 |
| Punched or kicked a person | 35 |
| Rammed a traffic car (strength over 0.3) | 15 |
| Rammed a police car (strength over 0.2) | 40 |
| Knocked an officer over | 60 |

| Stars | From heat | Police cars (Low / Medium / High) | Top speed | Officers run |
|---|---|---|---|---|
| 1 | 30 | 1 / 1 / 1 | 22 m/s | 4.4 m/s |
| 2 | 90 | 1 / 2 / 2 | 28 | 4.6 |
| 3 | 180 | 2 / 2 / 3 | 34 | 4.8 |
| 4 | 300 | 2 / 3 / 4 | 40 | 5.0 |
| 5 | 450 | 2 / 3 / 4, and two of them drive ahead and stand across the road | 46 | 5.2 |

Sheru runs 4.9 m/s, so at first he can outrun an officer.

- The first star comes one second after the deed, with a whistle. Police arrive after 4 to 8 seconds from at least 70 m away, out of sight, with a siren that you hear before you see them.
- **Getting away:** a police car sees him within 60 m and an officer within 30 m, if a line between them is free. While nobody sees him, the stars blink. After 8, 11, 14, 18 or 22 seconds without being seen (for 1 to 5 stars) all stars go out together: `Ding`, and the words "You got away!". Any new deed or being seen again starts the count again.
- **Safe places:** on the estate (inside the walls) the police wait at the gate and cannot see him. In deep water officers wait on the beach.
- **Timed quests:** while `Quests.Clock` is not empty, or a fight quest is on, no heat is counted, police go away, and no new traffic appears within 150 m. People still fall and get up.

## Being caught

- On foot: an officer stays within 1.4 m for 1 second.
- In a vehicle: it is slower than 1.5 m/s for 2.5 seconds with an officer or police car within 6 m.
- A ring around the stars fills up while this happens and runs back when he gets loose. He can always still break free before it is full.
- Then: controls off, the officer puts a hand on his shoulder and says a line, the screen goes dark for 0.4 s, and Sheru stands at the nearest entry of `stations` in city.json, on the real floor (the file has the road height, and the pavement is 0.15 m higher). Without one he stands outside his gate at (0, 0, 74). His vehicle stands beside him. Health is full, stars are gone.
- The fine is ₹50 lakh for each star (`Game.Pay`, G130), but never more than a quarter of his money. The words on the screen, with `Money.Short`: "Caught! Fine: ₹1 crore".
- If a quest is on, he keeps the quest and stays where he is. Only the stars go, and the fine is paid.
- No waiting time, no lost vehicle, no lost progress.

## The screen

Follow the owner's look: plain, white icons, no gold frames, middle of the screen open. Make the elements in `StreetHud.cs` and set their style in code. They hang in `Hud.Now.Extra` and are made again on `Hud.Now.Built`, because the screens can be made again.

- Stars: five in a row, right of the middle at the top: 46 px each, 8 px apart, right edge 360 px from the right, top 34 px, at 1920 x 1080. Lit stars are white and the others are white at 25%. Without stars the row is hidden. Move the row down to 96 px when the quest line is longer than the free space. It must never cover the map, the quest line, ROAR or VIEW, also on 20:9 and on 640 x 360.
- A new star pops in from 160% size within 0.2 s.
- Police cars and officers are small dots on the map, blue and red in turn, twice a second.
- Speech over heads: at most one person at a time within 20 m, white text with a soft dark shadow, class `spoken`, 2.5 s, placed over the head and kept inside the screen.

## Test

`SheruBhai.exe -streettest FOLDER` works like `-motiontest` (see MotionTest.cs): it plays by itself, writes `report.txt` with PASS or FAIL for each line and saves a picture of every scene. It grows with each step:

1. 60 seconds of standing at five places in the city: number of people, nobody in a wall, in water, under the ground or on the road away from a crossing, feet slide less than 3 cm for each step.
2. A car at 5, 15, 30 and 55 m/s into a person: always hit once, always up again within 6 seconds, on the ground, outside every wall.
3. Heat and stars after each deed in the table, blinking, and stars out after the right time.
4. A chase of 3 minutes at each star level: police never more than 8 seconds stuck, never in the sea, never on the estate.
5. Caught on foot, on the bike and in the car: place, fine, health, controls work again.
6. The bodyguards' help: held officers and blocked cars go on after the right time, and Sheru can still be caught when he just stands there.
7. Traffic for 10 minutes: no car inside another one, on a pavement or on the wrong side, gaps kept, nobody stands longer than 20 seconds without a reason, and a car that Sheru leaves standing in the lane is driven around.
8. The five busiest junctions for 10 minutes: no two cars with crossing paths inside together, nobody drives at red, every arm empties, and no person is touched by traffic.
9. FPS, triangles of the street, memory allocated for each frame (must be 0) and the time of the street code.
