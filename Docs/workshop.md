# The workshop

Stop a car or bike in the free bay of Tiger Bhai's garage. The button with the spray gun (U on a PC) opens the menu: paint, finish, trim, wheels, neon and horn. The horn is H, or the round button beside VIEW. All code is in `Game/Assets/Scripts/Tuning`. It starts by itself, so the scene has nothing new.

- **New cars need no code.** The paint is the colour with the largest area on the body, the trim is the next one, wheels are parts with "wheel" in their name. Materials that are not paint must say so: rubber, glass, glow, inside, leather, lamp.
- **For other code:** `CustomLook.Put(gameObject, new TuneSet { paint = "#8E0F1C", wheel = 2, neon = "#FF1F3D" })` gives any car or bike a look, also one that only stands there. `TuneSet.Save("car_white_gold", look)` makes it Sheru's look for that model, also after a restart. Vehicles with a `pilot` or `locked` never get his look by themselves.
- **Money:** prices are in rupees. `Purse.cs` uses the coins of today, and the bank once chatgpt/money is on main.
- Horns: `Tools/workshop/horns.py`. Buttons: `Tools/workshop/icons.js`.

Tested outside Unity: it compiles against main and against chatgpt/money, and the real code painted all three cars and the bike (picture in `Docs/Art/workshop`). Going back to stock gives the exact old triangles. **Not yet run in Unity:** the menu, the camera in the garage, the glow on the road, the horn's loudness, and a crash after tuning.
