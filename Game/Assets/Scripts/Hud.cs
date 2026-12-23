using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace SheruBhai
{
    /// <summary>The buttons on the screen while walking and driving, the minimap, coins and speed. Places and sizes follow the owner's reference pictures.</summary>
    [RequireComponent(typeof(UIDocument))]
    public class Hud : MonoBehaviour
    {
        public Texture2D mapPicture;
        public Rect mapArea = new Rect(-200, -200, 400, 400);     // the part of the world the picture shows, in metres
        public Font font;

        const float MapZoom = 1.5f;                              // screen pixels for each metre

        VisualElement safe, walk, drive, frame, map, arrow, healthBar, boostBar, speedRow, toast, homePin, coastPin;
        readonly List<VisualElement> bikePins = new List<VisualElement>(), carPins = new List<VisualElement>();
        float shownHealth = -1;
        Label coins, speed, toastText;
        bool? atCoast;
        Label north;
        VisualElement goalMark;
        Vector3? goal;
        RoundButton use;
        Vehicle near;
        PhoneScreen phone;
        StatsPanel stats;
        Rect lastSafe;
        int lastSpeed = -1;
        float shownCoins, toastUntil;
        bool wasDriving, first = true;

        Game game;

        public StatsPanel Stats => stats;

        void Start()
        {
            game = Game.Instance;
            Build();
        }

        void OnDestroy() => stats?.Dispose();

        /// <summary>Makes every screen again.</summary>
        public void Build()
        {
            bool statsOn = stats?.Visible ?? PlayerPrefs.GetInt("stats", Debug.isDebugBuild ? 1 : 0) == 1;
            stats?.Dispose();
            var root = GetComponent<UIDocument>().rootVisualElement;
            root.Clear();
            root.AddToClassList("root");
            if (font != null) root.style.unityFontDefinition = FontDefinition.FromFont(font);

            root.Add(new LookArea());
            safe = Box("safe", root);
            lastSafe = default;

            walk = Box("layer", safe);
            walk.Add(new Joystick());
            walk.Add(new RoundButton("punch", "PUNCH", GameInput.PressPunch).At(-375, 452, 170).Key("C"));
            walk.Add(new RoundButton("jump", "JUMP", GameInput.PressJump).At(-163, 605, 182).Key("SPACE"));
            walk.Add(new RoundButton("run", "RUN", null, on => GameInput.TouchRun = on).At(-164, 833, 176).Key("SHIFT"));
            walk.Add(new RoundButton("boost", "ROAR", GameInput.PressRoar).At(-264, 98, 132).Key("R"));
            walk.Add(new RoundButton("dance", "DANCE", GameInput.PressDance).At(166, 330, 86).Key("G"));
            use = new RoundButton("door", Texts.Get("ride"), GameInput.PressUse, null, "use").At(-160, 348, 130).Key("F");
            walk.Add(use);

            drive = Box("layer", safe);
            drive.Add(new RoundButton("left", "LEFT", null, on => GameInput.TouchLeft = on).At(191, 783, 172).Key("A"));
            drive.Add(new RoundButton("right", "RIGHT", null, on => GameInput.TouchRight = on).At(399, 783, 172).Key("D"));
            drive.Add(new RoundButton("gas", "GO", null, on => GameInput.TouchGas = on).At(-158, 895, 172).Key("W"));
            drive.Add(new RoundButton("brake", "STOP", null, on => GameInput.TouchBrake = on).At(-368, 895, 168).Key("S"));
            drive.Add(new RoundButton("handbrake", "HOLD", null, on => GameInput.TouchHandbrake = on).At(-549, 895, 136).Key("SPACE"));
            drive.Add(new RoundButton("boost", "BOOST", null, on => GameInput.TouchBoost = on).At(-549, 735, 124).Key("SHIFT"));
            drive.Add(new RoundButton("lean", "DOWN", null, on => GameInput.TouchLeanForward = on, "bike").At(-397, 655, 148).Key("Q"));
            drive.Add(new RoundButton("wheelie", "UP", null, on => GameInput.TouchWheelie = on, "bike").At(-180, 655, 148).Key("E"));
            drive.Add(new RoundButton("door", Texts.Get("leave"), Leave).At(-160, 348, 110).Key("F"));

            safe.Add(new RoundButton("phone", "PHONE", OpenPhone).At(565, 963, 132).Key("TAB"));
            safe.Add(new RoundButton("camera", "VIEW", () => game.follow.NextView()).At(-105, 98, 132).Key("V"));
            safe.Add(new RoundButton("back", "MENU", OpenMenu).At(67, 330, 86));

            // Speed and coins stand on the thin health line. The yellow part is boost.
            var line = Box("line", safe);
            speedRow = Box("speed", line);
            speed = Words("0", "speed-number", speedRow);
            Words(Texts.Get("kmh"), "speed-unit", speedRow);
            var money = Box("coins", line);
            Box("coin", money).style.backgroundImage = Icons.Find("pin_home");
            coins = Words("", "coins-number", money);
            var bars = Box("bars", safe);
            healthBar = Box("bar-fill bar-health", Box("bar", bars));
            boostBar = Box("bar-fill bar-boost", Box("bar bar-short", bars));
            shownHealth = shownCoins = -1;
            atCoast = null;

            frame = Box("map-frame", safe);
            map = Box("map", Box("map-clip", frame));
            map.style.backgroundImage = mapPicture;
            map.style.width = mapArea.width * MapZoom;
            map.style.height = mapArea.height * MapZoom;
            bikePins.Clear();
            carPins.Clear();
            coastPin = Pin("coast");
            homePin = Pin("home");
            goalMark = Box("map-goal", frame);
            north = Words("N", "map-north", frame);
            arrow = Box("map-arrow", frame);
            arrow.generateVisualContent += DrawArrow;

            toast = Box("toast", safe);
            toastText = Words("", "toast-text", Box("toast-box", toast).Wear(Skin.Panel));

            stats = new StatsPanel(safe) { Visible = statsOn };
            phone = new PhoneScreen(this, game, root);
            foreach (var e in safe.Children()) if (!(e is RoundButton)) e.pickingMode = PickingMode.Ignore;
            first = true;
            lastSpeed = -1;
        }

        /// <summary>A small coloured sign at the edge of the map.</summary>
        VisualElement Pin(string kind)
        {
            var pin = Box("sign sign-" + kind, frame);
            Box("sign-icon", pin).style.backgroundImage = Icons.Find("pin_" + kind);
            return pin;
        }

        public static VisualElement Box(string cssClass, VisualElement parent)
        {
            var e = new VisualElement { pickingMode = PickingMode.Ignore };
            foreach (var c in cssClass.Split(' ')) e.AddToClassList(c);
            parent.Add(e);
            return e;
        }

        public static Label Words(string text, string cssClass, VisualElement parent)
        {
            var l = new Label(text) { pickingMode = PickingMode.Ignore };
            foreach (var c in cssClass.Split(' ')) l.AddToClassList(c);
            parent.Add(l);
            return l;
        }

        void OpenPhone()
        {
            phone.Open();
            game.Pause(true);
        }

        void OpenMenu()
        {
            OpenPhone();
            phone.Settings();
        }

        public void PhoneClosed() => game.Pause(false);

        void Leave()
        {
            var v = game.player.Vehicle;
            if (v != null && Mathf.Abs(v.Speed) > 6) Toast(Texts.Get("slowfirst"));
            GameInput.PressUse();
        }

        public void Toast(string words)
        {
            toastText.text = words;
            toastUntil = Time.unscaledTime + 2.2f;
            toast.AddToClassList("show");
        }

        void Update()
        {
            if (safe == null) return;
            FitSafeArea();
            stats.Update();
            phone.Update();
            if (toastUntil > 0 && Time.unscaledTime > toastUntil)
            {
                toastUntil = 0;
                toast.RemoveFromClassList("show");
            }

            var player = game.player;
            bool driving = player.Vehicle != null;
            if (first || driving != wasDriving)
            {
                walk.style.display = driving ? DisplayStyle.None : DisplayStyle.Flex;
                drive.style.display = driving ? DisplayStyle.Flex : DisplayStyle.None;
                drive.EnableInClassList("in-car", driving && player.Vehicle is Car);
                speedRow.style.display = boostBar.parent.style.display = driving ? DisplayStyle.Flex : DisplayStyle.None;
                wasDriving = driving;
                first = false;
            }
            use.EnableInClassList("hidden", player.Nearby == null);
            if (player.Nearby != near)
            {
                near = player.Nearby;
                if (near != null) use.ShowIcon(near is Bike ? "pin_bike" : "door");
            }
            if (driving)
            {
                int now = Mathf.RoundToInt(Mathf.Abs(player.Vehicle.Speed) * 3.6f);
                if (now != lastSpeed) speed.text = (lastSpeed = now).ToString();
                boostBar.style.width = Length.Percent(Mathf.Round(Mathf.Clamp01(player.Vehicle.Boost) * 100));
            }
            if (!Mathf.Approximately(shownCoins, game.Coins))
            {
                // Coins count up quickly instead of jumping
                shownCoins = shownCoins < 0 ? game.Coins : Mathf.MoveTowards(shownCoins, game.Coins, Mathf.Max(60, Mathf.Abs(game.Coins - shownCoins) * 4) * Time.unscaledDeltaTime);
                coins.text = Mathf.RoundToInt(shownCoins).ToString("N0");
            }
            if (!Mathf.Approximately(shownHealth, player.Health))
            {
                shownHealth = shownHealth < 0 ? player.Health : Mathf.MoveTowards(shownHealth, player.Health, 80 * Time.unscaledDeltaTime);
                healthBar.style.width = Length.Percent(Mathf.Clamp(shownHealth, 0, 100));
                healthBar.EnableInClassList("low", shownHealth < 35);
            }
            if (GameInput.TakePhone())
            {
                if (phone.IsOpen) phone.Close();
                else OpenPhone();
            }
            if (GameInput.TakeView()) game.follow.NextView();
            MoveMap(player);
        }

        /// <summary>A place to go. It shows as a gold mark on the small map until he gets there.</summary>
        public void SetGoal(Vector3? place) => goal = place;
        public Vector3? Goal => goal;

        /// <summary>The map turns with the camera, so up on the map is always straight ahead.</summary>
        void MoveMap(Player player)
        {
            const float halfWidth = 162, halfHeight = 122;
            var from = player.Vehicle != null ? player.Vehicle.transform : player.transform;
            var here = from.position;
            float x = (here.x - mapArea.xMin) * MapZoom, y = (mapArea.yMax - here.z) * MapZoom, yaw = game.follow.Yaw;
            map.style.transformOrigin = new TransformOrigin(x, y, 0);
            map.style.translate = new Translate(halfWidth - x, halfHeight - y, 0);
            map.style.rotate = new Rotate(new Angle(-yaw, AngleUnit.Degree));
            arrow.style.rotate = new Rotate(new Angle(from.eulerAngles.y - yaw, AngleUnit.Degree));

            float a = -yaw * Mathf.Deg2Rad, cos = Mathf.Cos(a), sin = Mathf.Sin(a);
            void Put(VisualElement e, Vector3 place, float inside = 0)
            {
                var d = new Vector2(place.x - here.x, here.z - place.z) * MapZoom;
                d = new Vector2(d.x * cos - d.y * sin, d.x * sin + d.y * cos);
                // A place outside the picture waits at the edge, in its own direction
                d /= Mathf.Max(1, Mathf.Abs(d.x) / (halfWidth - inside), Mathf.Abs(d.y) / (halfHeight - inside));
                e.style.translate = new Translate(d.x, d.y, 0);
            }
            Put(north, here + Vector3.forward * 1000);
            Put(homePin, Vector3.zero);
            Put(coastPin, new Vector3(0, 0, mapArea.yMax * .5f));
            int bikes = 0, cars = 0;
            foreach (var v in Vehicle.All)
            {
                if (v == null || v == player.Vehicle) continue;
                bool bike = v is Bike;
                var pins = bike ? bikePins : carPins;
                int n = bike ? bikes++ : cars++;
                if (n >= 3) continue;
                if (n == pins.Count)
                {
                    pins.Add(Pin(bike ? "bike" : "car"));
                    arrow.BringToFront();
                }
                pins[n].style.display = DisplayStyle.Flex;
                Put(pins[n], v.transform.position);
            }
            for (int i = bikes; i < bikePins.Count; i++) bikePins[i].style.display = DisplayStyle.None;
            for (int i = cars; i < carPins.Count; i++) carPins[i].style.display = DisplayStyle.None;

            bool coast = here.z > 66 || Mathf.Abs(here.x) > 58;
            if (coast != atCoast)
            {
                if (atCoast.HasValue) Toast(Texts.Get(coast ? "coast" : "estate"));
                atCoast = coast;
            }
            if (goal.HasValue && Vector2.Distance(new Vector2(goal.Value.x, goal.Value.z), new Vector2(here.x, here.z)) < 7)
            {
                goal = null;
                Toast(Texts.Get("arrived"));
            }
            goalMark.style.display = goal.HasValue ? DisplayStyle.Flex : DisplayStyle.None;
            if (goal.HasValue) Put(goalMark, goal.Value, 14);
        }

        static void DrawArrow(MeshGenerationContext c)
        {
            var p = c.painter2D;
            p.fillColor = Color.white;
            p.BeginPath();
            p.MoveTo(new Vector2(18, 1));
            p.LineTo(new Vector2(31, 34));
            p.LineTo(new Vector2(18, 26));
            p.LineTo(new Vector2(5, 34));
            p.ClosePath();
            p.Fill();
        }

        /// <summary>Keeps buttons away from the camera notch and round corners.</summary>
        void FitSafeArea()
        {
            var area = Screen.safeArea;
            if (area == lastSafe || Screen.width == 0) return;
            var size = safe.parent.layout.size;
            if (float.IsNaN(size.x) || size.x < 1) return;
            lastSafe = area;
            float sx = size.x / Screen.width, sy = size.y / Screen.height;
            safe.style.left = area.xMin * sx;
            safe.style.right = (Screen.width - area.xMax) * sx;
            safe.style.top = (Screen.height - area.yMax) * sy;
            safe.style.bottom = area.yMin * sy;
        }
    }
}
