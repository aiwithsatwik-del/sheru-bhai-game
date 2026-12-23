using UnityEngine;
using UnityEngine.UIElements;

namespace SheruBhai
{
    /// <summary>The buttons on the screen while walking and driving, the minimap, coins and speed.</summary>
    [RequireComponent(typeof(UIDocument))]
    public class Hud : MonoBehaviour
    {
        public Texture2D mapPicture;
        public Rect mapArea = new Rect(-200, -200, 400, 400);     // the part of the world the picture shows, in metres
        public Font font;

        const float MapZoom = 1.5f;                              // screen pixels for each metre

        VisualElement safe, walk, drive, map, arrow, boostFill, toast, placeMark;
        Label coins, speed, toastText, place;
        bool? atCoast;
        RoundButton use, leave;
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
            Texts.Telugu = PlayerPrefs.GetInt("telugu", 1) == 1;
            Build();
        }

        void OnDestroy() => stats?.Dispose();

        /// <summary>Makes every screen again, for example after the language changes.</summary>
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

            // Places and sizes come from Art/UI/hud.js
            walk = Box("layer", safe);
            walk.Add(new Joystick());
            walk.Add(new RoundButton("punch", "PUNCH", GameInput.PressPunch, null, "accent").At(-210, 827, 194));
            walk.Add(new RoundButton("jump", "JUMP", GameInput.PressJump).At(-163, 620, 142));
            walk.Add(new RoundButton("run", "RUN", null, on => GameInput.TouchRun = on).At(-414, 899, 144));
            walk.Add(new RoundButton("roar", "ROAR", GameInput.PressRoar, null, "accent").At(-368, 533, 150));
            walk.Add(new RoundButton("wave", "DANCE", GameInput.PressDance).At(-302, 283, 124));
            use = new RoundButton(null, Texts.Get("ride"), GameInput.PressUse, null, "use");
            walk.Add(use);

            drive = Box("layer", safe);
            drive.Add(new RoundButton("left", "◀", null, on => GameInput.TouchLeft = on).At(190, 884, 180));
            drive.Add(new RoundButton("right", "▶", null, on => GameInput.TouchRight = on).At(398, 884, 180));
            drive.Add(new RoundButton("accelerator", "GO", null, on => GameInput.TouchGas = on, "accent").At(-202, 864, 210));
            drive.Add(new RoundButton("brake", "STOP", null, on => GameInput.TouchBrake = on).At(-430, 915, 166));
            drive.Add(new RoundButton("handbrake", "(P)", null, on => GameInput.TouchHandbrake = on).At(-440, 718, 136));
            drive.Add(new RoundButton("boost", "BOOST", null, on => GameInput.TouchBoost = on, "accent").At(-612, 812, 136));
            drive.Add(new RoundButton("lean", "DOWN", null, on => GameInput.TouchLeanForward = on, "bike").At(-318, 574, 130));
            drive.Add(new RoundButton("wheelie", "UP", null, on => GameInput.TouchWheelie = on, "bike").At(-148, 627, 124));
            leave = new RoundButton("exit", Texts.Get("leave"), Leave).At(-302, 283, 124);
            drive.Add(leave);
            var dial = Box("speed", drive);
            var line = Box("speed-line", dial);
            speed = Words("0", "speed-number", line);
            Words(Texts.Get("kmh"), "speed-unit", line);
            boostFill = Box("boost-fill", Box("boost", dial));

            safe.Add(new RoundButton("phone", "PHONE", OpenPhone).At(-151, 119, 124));
            safe.Add(new RoundButton("camera", "VIEW", () => game.follow.NextView()).At(-151, 283, 124));
            var money = Box("coins", safe);
            Box("coin", money);
            coins = Words("", "coins-number", money);
            shownCoins = -1;

            var tag = Box("tag", safe);
            placeMark = Box("tag-mark", tag);
            place = Words("", "tag-text", tag);
            atCoast = null;

            var frame = Box("map-frame", safe);
            map = Box("map", Box("map-clip", frame));
            map.style.backgroundImage = mapPicture;
            map.style.width = mapArea.width * MapZoom;
            map.style.height = mapArea.height * MapZoom;
            arrow = Box("map-arrow", frame);
            arrow.generateVisualContent += DrawArrow;

            toast = Box("toast", safe);
            toastText = Words("", "toast-text", toast);

            stats = new StatsPanel(safe) { Visible = statsOn };
            phone = new PhoneScreen(this, game, root);
            foreach (var e in safe.Children()) if (!(e is RoundButton)) e.pickingMode = PickingMode.Ignore;
            first = true;
            lastSpeed = -1;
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
                wasDriving = driving;
                first = false;
            }
            use.EnableInClassList("hidden", player.Nearby == null);
            if (driving)
            {
                int now = Mathf.RoundToInt(Mathf.Abs(player.Vehicle.Speed) * 3.6f);
                if (now != lastSpeed) speed.text = (lastSpeed = now).ToString();
                boostFill.style.width = Length.Percent(player.Vehicle.Boost * 100);
            }
            if (!Mathf.Approximately(shownCoins, game.Coins))
            {
                // Coins count up quickly instead of jumping
                shownCoins = shownCoins < 0 ? game.Coins : Mathf.MoveTowards(shownCoins, game.Coins, Mathf.Max(60, Mathf.Abs(game.Coins - shownCoins) * 4) * Time.unscaledDeltaTime);
                coins.text = Mathf.RoundToInt(shownCoins).ToString("N0");
            }
            MoveMap(player);
        }

        void MoveMap(Player player)
        {
            var from = player.Vehicle != null ? player.Vehicle.transform : player.transform;
            float x = (from.position.x - mapArea.xMin) * MapZoom, y = (mapArea.yMax - from.position.z) * MapZoom;
            const float half = 124;
            map.style.translate = new Translate(half - x, half - y, 0);
            bool coast = from.position.z > 66 || Mathf.Abs(from.position.x) > 58;
            if (coast != atCoast)
            {
                atCoast = coast;
                place.text = Texts.Get(coast ? "coast" : "estate");
                placeMark.EnableInClassList("coast", coast);
            }
            arrow.style.rotate = new Rotate(new Angle(from.eulerAngles.y, AngleUnit.Degree));
        }

        static void DrawArrow(MeshGenerationContext c)
        {
            var p = c.painter2D;
            p.fillColor = Color.white;
            p.strokeColor = new Color(.08f, .09f, .13f);
            p.lineWidth = 5;
            p.lineJoin = LineJoin.Round;
            p.BeginPath();
            p.MoveTo(new Vector2(26, 4));
            p.LineTo(new Vector2(47, 50));
            p.LineTo(new Vector2(26, 39));
            p.LineTo(new Vector2(5, 50));
            p.ClosePath();
            p.Fill();
            p.Stroke();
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
