# Street races and drift contests

Tiger Bhai waits on the beach road at (72, 66) and Kaal Bhai at (-72, 66), each beside his car. Talk to one (T), and after his last line the race card opens: contest, bet, and which car Sheru takes.

| | Tiger Bhai | Kaal Bhai |
|---|---|---|
| Street race | 1 lap of the ring road, 1.4 km | 2 laps |
| Drift contest, 60 s in the yard at (184, -28) | about 3,000 points | about 5,500 points |
| Money bet | ₹5 crore | ₹10 crore |
| His car | Puli (orange) | Cheekati (black and red) |

- **Winner takes the car.** A lost car leaves the phone's garage until Sheru wins it back. A won car is in the garage. Sheru can never lose his last car, and bikes and unknown cars cannot be bet. The bets are only game cars and game money.
- Getting out for 10 s, starting a quest or GIVE UP counts as losing.
- Drift points: speed times angle. A chain is worth up to five times more, and a crash takes the points that are not safe yet.

## Files
`Scripts/Race`: Races (the flow), RaceScreen (card and screen), RacePilot (the rival drives), RaceRoad (the course), DriftMeter, RaceCars (who owns what), RaceBook (Telugu lines), Racer (the numbers). `Editor/Race/RacePart.cs` builds the yard, arch, spots, rivals and their two cars, and holds all numbers of the table.

Small additions to shared files: `Game.Bring(prefab)`, `Player.Drive(vehicle)`, and one line in `PhoneScreen.Garage` that calls `RaceCars.Garage`.

## Real models for the rivals
The gorilla stands in, in another colour. Put `tiger_bhai` or `kaal_bhai` in `Assets/Art` like Sherini (also a line in `ArtImport.Characters` and her name in `SceneBuilder.Dress`), and build the map again. When G110 places Tiger Bhai and Kaal Bhai too, let it use these two people instead of a second pair.

## Cars
Puli is made from the white and gold car and Cheekati from the black and blue one, both CC-BY-4.0, with changed colours. Their credits already stand on the Credits page. The Lamborghini is never used for this.
