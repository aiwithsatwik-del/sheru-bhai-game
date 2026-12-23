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

        VisualElement safe, walk, drive, map, arrow, dial, ring, toast, placeMark;
        float shownHealth = -1, shownBoost = -1, dialShown = -1;
        Label coins, speed, toastText, place;
        bool? atCoast;
        Label north;
        VisualElement goalMark;
        Vector3? goal;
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
            walk.Add(new RoundButton("punch", "PUNCH", GameInput.PressPunch, null, "accent").At(-210, 827, 194).Key("C"));
            walk.Add(new RoundButton("jump", "JUMP", GameInput.PressJump).At(-163, 620, 142).Key("SPACE"));
            walk.Add(new RoundButton("run", "RUN", null, on => GameInput.TouchRun = on).At(-414, 899, 144).Key("SHIFT"));
            walk.Add(new RoundButton("roar", "ROAR", GameInput.PressRoar, null, "accent").At(-368, 533, 150).Key("R"));
            walk.Add(new RoundButton("wave", "DANCE", GameInput.PressDance).At(-302, 283, 124).Key("G"));
            use = new RoundButton(null, Texts.Get("ride"), GameInput.PressUse, null, "use").Key("F");
            walk.Add(use);

            drive = Box("layer", safe);
            drive.Add(new RoundButton("left", "◀", null, on => GameInput.TouchLeft = on).At(190, 884, 180).Key("A"));
            drive.Add(new RoundButton("right", "▶", null, on => GameInput.TouchRight = on).At(398, 884, 180).Key("D"));
            drive.Add(new RoundButton("accelerator", "GO", null, on => GameInput.TouchGas = on, "accent").At(-202, 864, 210).Key("W"));
            drive.Add(new RoundButton("brake", "STOP", null, on => GameInput.TouchBrake = on).At(-430, 915, 166).Key("S"));
            drive.Add(new RoundButton("handbrake", "(P)", null, on => GameInput.TouchHandbrake = on).At(-440, 718, 136).Key("SPACE"));
            drive.Add(new RoundButton("boost", "BOOST", null, on => GameInput.TouchBoost = on, "accent").At(-612, 812, 136).Key("SHIFT"));
            drive.Add(new RoundButton("lean", "DOWN", null, on => GameInput.TouchLeanForward = on, "bike").At(-318, 574, 130).Key("Q"));
            drive.Add(new RoundButton("wheelie", "UP", null, on => GameInput.TouchWheelie = on, "bike").At(-148, 627, 124).Key("E"));
            leave = new RoundButton("exit", Texts.Get("leave"), Leave).At(-302, 283, 124).Key("F");
            drive.Add(leave);
            dial = Box("dial", drive).Wear(Skin.Panel);
            dial.generateVisualContent += DrawDial;
            speed = Words("0", "speed-number", dial);
            Words(Texts.Get("kmh"), "speed-unit", dial);
            shownBoost = dialShown = shownHealth = -1;

            safe.Add(new RoundButton("phone", "PHONE", OpenPhone).At(-151, 119, 124).Key("TAB"));
            safe.Add(new RoundButton("camera", "VIEW", () => game.follow.NextView()).At(-151, 283, 124).Key("V"));
            var money = Box("coins", safe).Wear(Skin.Panel);
            var crown = Icons.Find("crown");
            var coin = Box("coin", money);
            if (crown != null) coin.style.backgroundImage = crown;
            coins = Words("", "coins-number", money);
            shownCoins = -1;

            var tag = Box("tag", safe).Wear(Skin.Panel);
            placeMark = Box("tag-mark", tag);
            place = Words("", "tag-text", tag);
            atCoast = null;

            var frame = Box("map-frame", safe).Wear(Skin.Accent);
            map = Box("map", Box("map-clip", frame));
            map.style.backgroundImage = mapPicture;
            map.style.width = mapArea.width * MapZoom;
            map.style.height = mapArea.height * MapZoom;
            arrow = Box("map-arrow", frame);
            arrow.generateVisualContent += DrawArrow;

            ring = Box("map-ring", frame);
            ring.generateVisualContent += DrawHealth;
            north = Words("N", "map-north", frame);
            goalMark = Box("map-goal", frame);

            toast = Box("toast", safe);
            toastText = Words("", "toast-text", Box("toast-box", toast).Wear(Skin.Panel));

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
                float boost = player.Vehicle.Boost;
                if (dialShown != now || Mathf.Abs(boost - shownBoost) > .01f)
                {
                    dialShown = now;
                    shownBoost = boost;
                    dial.MarkDirtyRepaint();
                }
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
                ring.MarkDirtyRepaint();
            }
            if (GameInput.TakePhone())
            {
                if (phone.IsOpen) phone.Close();
                else OpenPhone();
            }
            if (GameInput.TakeView()) game.follow.NextView();
            MoveMap(player);
        }

        static readonly Color GoldLight = new Color(1, .9f, .62f), GoldDark = new Color(.93f, .6f, .16f), Teal = new Color(.35f, .89f, .71f), Dim = new Color(1, 1, 1, .13f);

        /// <summary>Gold line for speed, teal line inside it for boost.</summary>
        void DrawDial(MeshGenerationContext c)
        {
            var size = dial.layout.size;
            if (float.IsNaN(size.x)) return;
            var centre = size / 2;
            float r = size.x / 2 - 24, share = Mathf.Clamp01(dialShown / 260);
            Skin.Arc(c, centre, r, 14, -130, 130, Dim, Dim);
            Skin.Arc(c, centre, r, 14, -130, -130 + 260 * share, GoldDark, share > .75f ? new Color(1, .42f, .27f) : GoldLight);
            Skin.Arc(c, centre, r - 17, 7, -130, 130, Dim, Dim);
            Skin.Arc(c, centre, r - 17, 7, -130, -130 + 260 * Mathf.Clamp01(shownBoost), new Color(.12f, .6f, .62f), Teal);
        }

        void DrawHealth(MeshGenerationContext c)
        {
            var size = ring.layout.size;
            if (float.IsNaN(size.x)) return;
            float full = Mathf.Clamp01(shownHealth / 100);
            Skin.Arc(c, size / 2, size.x / 2 - 5, 9, 188, 352, new Color(.05f, .06f, .09f, .85f), new Color(.05f, .06f, .09f, .85f));
            var color = full > .35f ? Teal : new Color(1, .4f, .33f);
            Skin.Arc(c, size / 2, size.x / 2 - 5, 9, 190, 190 + 160 * full, color * new Color(.55f, .8f, .8f, 1), color);
        }

        /// <summary>A place to go. It shows as a gold mark on the small map until he gets there.</summary>
        public void SetGoal(Vector3? place) => goal = place;
        public Vector3? Goal => goal;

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
            if (goal.HasValue && Vector2.Distance(new Vector2(goal.Value.x, goal.Value.z), new Vector2(from.position.x, from.position.z)) < 7)
            {
                goal = null;
                Toast(Texts.Get("arrived"));
            }
            goalMark.style.display = goal.HasValue ? DisplayStyle.Flex : DisplayStyle.None;
            if (!goal.HasValue) return;
            var away = new Vector2(goal.Value.x - from.position.x, from.position.z - goal.Value.z) * MapZoom;
            away = Vector2.ClampMagnitude(away, half - 14);
            goalMark.style.translate = new Translate(away.x, away.y, 0);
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
