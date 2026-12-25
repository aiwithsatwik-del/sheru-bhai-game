using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace SheruBhai
{
    /// <summary>The buttons on the screen while walking and driving, the minimap, rupees and speed. Places and sizes follow the owner's reference pictures.</summary>
    [RequireComponent(typeof(UIDocument))]
    public class Hud : MonoBehaviour
    {
        public Texture2D mapPicture;
        public Rect mapArea = new Rect(-200, -200, 400, 400);     // the part of the world the picture shows, in metres
        public Font font;

        const float MapZoom = 1.5f;                              // screen pixels for each metre

        VisualElement safe, stick, walk, drive, frame, map, arrow, healthBar, boostBar, speedRow, toast, homePin, coastPin;
        readonly List<VisualElement> bikePins = new List<VisualElement>(), carPins = new List<VisualElement>();
        float shownHealth = -1;
        Label balance, delta, speed, toastText, taskText, taskClock, bannerTitle, bannerText, badge;
        VisualElement task, banner, photo, fight, foe, foeBar;
        Label foeName;
        Fighter shownFoe;
        float shownFoeHealth = -1;
        float bannerUntil;
        int shownUnread = -1;
        bool? atCoast;
        Label north;
        VisualElement goalMark;
        Vector3? goal;
        RoundButton use, talk, punch, jump, dive, rise;
        bool wasSwimming, wasEdge;
        VisualElement speech;
        Label speechName, speechText;
        Vehicle near;
        SwingDoor nearDoor;
        PhoneScreen phone;
        StatsPanel stats;
        Rect lastSafe;
        int lastSpeed = -1;
        long shownBalance, fromBalance, recentChange;
        float countStart, lastChange = -10, toastUntil;
        internal PhoneScreen Phone => phone;
        bool wasDriving, first = true;

        Game game;

        /// <summary>The one on the screen now.</summary>
        public static Hud Now { get; private set; }

        void Awake() => Now = this;

        public StatsPanel Stats => stats;

        /// <summary>For parts of the screen that have their own file. Built is called every time the screens are made, and gives an empty layer over the game.</summary>
        public event System.Action<VisualElement> Built;
        public VisualElement Extra { get; private set; }

        /// <summary>The picture of the small map. Things added to it, such as a route, move and turn with it. MapPoint gives their place.</summary>
        public VisualElement MapSheet => map;
        public Vector2 MapPoint(Vector3 place) => new Vector2(place.x - mapArea.xMin, mapArea.yMax - place.z) * MapZoom;
        /// <summary>1 is close, smaller shows more of the city.</summary>
        public float MapScale = 1;

        /// <summary>Hides the buttons for walking and fighting, but not the joystick. Used while he sits.</summary>
        public bool HideWalk { get; set; }
        bool wasHidden;

        void Start()
        {
            game = Game.Instance;
            game.Quests.Finished += Reward;
            game.MoneyChanged += MoneyChanged;
            game.Quests.Said += Toast;
            game.player.PhoneDropped += () => phone?.Close();
            document = GetComponent<UIDocument>();
            EnsureScreen();
        }

        UIDocument document;
        bool ready;
        int attempts, retryFrame;

        // UIDocument can lose its root while UI Toolkit attaches the panel.
        // Check membership, not visibility (photo mode and films hide valid UI).
        bool EnsureScreen()
        {
            if (ready && safe?.panel != null && safe.parent == document.rootVisualElement &&
                Extra?.parent == safe && badge?.panel == safe.panel) return true;
            if (Time.frameCount < retryFrame || !document.isActiveAndEnabled) return false;
            if (ready)
            {
                Debug.LogWarning("HUD lost its UI document. Rebuilding controls.", this);
                if (phone.IsOpen) phone.Close();
                ready = false;
            }
            retryFrame = Time.frameCount + Mathf.Min(60, 1 << Mathf.Min(attempts++, 6));
            try
            {
                if (document.rootVisualElement?.panel == null)
                {
                    if (attempts < 3) return false;
                    document.enabled = false;
                    document.enabled = true;
                    if (document.rootVisualElement?.panel == null) return false;
                }
                Build();
                return true;
            }
            catch (System.Exception error)
            {
                // Preserve the original stack and rate-limit repeated initialization failures.
                if (attempts == 1 || attempts % 10 == 0) Debug.LogException(error, this);
                Extra = null;
                return false;
            }
        }

        void OnDestroy()
        {
            if (game != null)
            {
                game.MoneyChanged -= MoneyChanged;
                game.Quests.Finished -= Reward;
                game.Quests.Said -= Toast;
            }
            stats?.Dispose();
        }

        void Reward(string name, string reward) => Banner(name, Texts.Get("complete") + "  " + reward);

        void MoneyChanged(long total, long change)
        {
            float now = Time.unscaledTime;
            recentChange = now - lastChange <= 1 ? recentChange + change : change;
            fromBalance = shownBalance;
            countStart = lastChange = now;
            if (ready) DisplayChange();
        }

        void DisplayChange()
        {
            delta.text = recentChange == 0 ? "" : Money.Change(recentChange);
            delta.EnableInClassList("money-in", recentChange > 0);
            FitBalance();
        }

        // Keep the phone button clear even at the account limit. Leave
        // speed and balance on the baseline when the change needs more room.
        void FitBalance()
        {
            balance.EnableInClassList("small-balance", wasDriving && balance.text.Length > 17);
            delta.EnableInClassList("change-above", wasDriving || balance.text.Length + delta.text.Length > 23);
        }

        void UpdateBalance()
        {
            if (shownBalance != game.Rupees)
            {
                double t = (Time.unscaledTime - countStart) / .6;
                long next = t >= 1 ? game.Rupees : fromBalance + (long)((game.Rupees - fromBalance) * t);
                if (shownBalance != next)
                {
                    balance.text = Money.Short(shownBalance = next);
                    FitBalance();
                }
            }
            if (recentChange != 0 && Time.unscaledTime - lastChange >= 2)
            {
                recentChange = 0;
                DisplayChange();
            }
        }

        /// <summary>Makes every screen again.</summary>
        public void Build()
        {
            ready = false;
            bool statsOn = stats?.Visible ?? PlayerPrefs.GetInt("stats", Debug.isDebugBuild ? 1 : 0) == 1;
            stats?.Dispose();
            stats = null;
            var root = GetComponent<UIDocument>().rootVisualElement;
            root.Clear();
            root.AddToClassList("root");
            if (font != null) root.style.unityFontDefinition = FontDefinition.FromFont(font);

            root.Add(new LookArea());
            safe = Box("safe", root);
            lastSafe = default;
            shownHealth = shownFoeHealth = -1;

            stick = Box("layer", safe);
            stick.Add(new Joystick());
            walk = Box("layer", safe);
            walk.Add(punch = new RoundButton("punch", "PUNCH", GameInput.PressPunch).At(-375, 452, 170).Key("C"));
            walk.Add(jump = new RoundButton("jump", "JUMP", GameInput.PressJump).At(-163, 605, 182).Key("SPACE"));
            // In the water these two take their places: down, and up or out over the edge
            walk.Add(dive = new RoundButton("dive", "DOWN", null, on => GameInput.TouchDown = on).At(-375, 650, 170).Key("C"));
            walk.Add(rise = new RoundButton("swim_up", "UP", GameInput.PressJump, on => GameInput.TouchUp = on).At(-163, 605, 182).Key("SPACE"));
            dive.style.display = rise.style.display = DisplayStyle.None;
            wasSwimming = wasEdge = false;
            walk.Add(new RoundButton("run", "RUN", null, on => GameInput.TouchRun = on).At(-164, 833, 176).Key("SHIFT"));
            walk.Add(new RoundButton("boost", "ROAR", GameInput.PressRoar).At(-264, 98, 132).Key("R"));
            walk.Add(new RoundButton("dance", "DANCE", GameInput.PressDance).At(166, 330, 86).Key("G"));
            fight = Box("layer", walk);
            fight.Add(new RoundButton("kick", "KICK", GameInput.PressKick).At(-375, 650, 146).Key("E"));
            fight.Add(new RoundButton("block", "BLOCK", null, on => GameInput.TouchBlock = on).At(-375, 838, 156).Key("Q"));
            fight.Add(new RoundButton("dodge", "DODGE", GameInput.PressDodge).At(-560, 744, 136).Key("X"));
            foe = Box("foe", safe);
            foeName = Words("", "foe-name", foe);
            foeBar = Box("bar-fill bar-foe", Box("foe-bar", foe));
            use = new RoundButton("door", Texts.Get("ride"), GameInput.PressUse, null, "use").At(-160, 348, 130).Key("F");
            walk.Add(use);
            talk = new RoundButton("talk", Texts.Get("talk"), GameInput.PressTalk, null, "use").At(-330, 290, 130).Key("T");
            walk.Add(talk);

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

            Extra = Box("layer", safe);

            var phoneButton = new RoundButton("phone", "PHONE", OpenPhone).At(565, 963, 132).Key("TAB");
            badge = Words("", "badge badge-big", phoneButton);
            safe.Add(phoneButton);
            shownUnread = -1;
            safe.Add(new RoundButton("camera", "VIEW", () => game.follow.NextView()).At(-105, 98, 132).Key("V"));
            safe.Add(new RoundButton("back", "MENU", OpenMenu).At(67, 330, 86));

            // Speed and balance stand on the thin health line. The yellow part is boost.
            var line = Box("line", safe);
            speedRow = Box("speed", line);
            speed = Words("0", "speed-number", speedRow);
            Words(Texts.Get("kmh"), "speed-unit", speedRow);
            balance = Words(Money.Short(shownBalance = game.Rupees), "balance spoken", line);
            delta = Words("", "balance spoken change", line);
            DisplayChange();
            var bars = Box("bars", safe);
            healthBar = Box("bar-fill bar-health", Box("bar", bars));
            boostBar = Box("bar-fill bar-boost", Box("bar bar-short", bars));
            shownHealth = shownFoeHealth = -1;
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

            // What to do now, at the top in the middle
            task = Box("task", safe);
            var taskBox = Box("task-box", task).Wear(Skin.Panel);
            taskText = Words("", "task-text", taskBox);
            taskClock = Words("", "task-clock", taskBox);
            banner = Box("banner", safe);
            bannerTitle = Words("", "banner-title", banner);
            bannerText = Words("", "banner-text spoken", banner);

            // What somebody is saying, at the bottom in the middle
            speech = Box("speech", safe);
            var speechBox = Box("speech-box", speech).Wear(Skin.Panel);
            speechName = Words("", "speech-name", speechBox);
            speechText = Words("", "speech-text spoken", speechBox);

            toast = Box("toast", safe);
            toastText = Words("", "toast-text spoken", Box("toast-box", toast).Wear(Skin.Panel));

            stats = new StatsPanel(safe) { Visible = statsOn };
            photo = Box("layer photo-mode", root);
            photo.Add(new RoundButton("app_camera", "PHOTO", TakePhoto).At(-158, 540, 172));
            photo.Add(new RoundButton("close", "CLOSE", () => PhotoMode(false)).At(-105, 98, 110));
            phone = new PhoneScreen(this, game, root);
            task.style.display = photo.style.display = taskClock.style.display = DisplayStyle.None;
            foreach (var e in safe.Children()) if (!(e is RoundButton)) e.pickingMode = PickingMode.Ignore;
            first = true;
            lastSpeed = -1;
            Built?.Invoke(Extra);                       // last, because others also put things on the small map
            ready = true;
            attempts = retryFrame = 0;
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

        internal void OpenPhone()
        {
            phone.Open();
            game.player.PhoneOut = true;
            MakeRoom(true);
        }

        /// <summary>The phone lies in the lower right corner, so the buttons there move over, and those in the middle of the picture go.</summary>
        void MakeRoom(bool on)
        {
            GameInput.TouchRun = GameInput.TouchGas = GameInput.TouchBrake = GameInput.TouchHandbrake = GameInput.TouchBoost = false;
            foreach (var layer in new[] { walk, drive }) layer.EnableInClassList("beside-phone", on);
        }

        bool stopped;                       // Settings from the menu button stop the game, the phone alone does not

        void OpenMenu()
        {
            OpenPhone();
            stopped = true;
            game.Pause(true);
            phone.Settings();
        }

        /// <summary>Hides the game buttons and shows only the shutter. Drag to choose what is in the picture.</summary>
        public void PhotoMode(bool on)
        {
            safe.style.display = on ? DisplayStyle.None : DisplayStyle.Flex;
            photo.style.display = on ? DisplayStyle.Flex : DisplayStyle.None;
        }

        void TakePhoto() => game.Photos.Take(() => photo.style.display = DisplayStyle.None, () =>
        {
            PhotoMode(false);
            Toast(Texts.Get("saved"));
        });

        void Banner(string name, string words)
        {
            bannerTitle.text = name;
            bannerText.text = words;
            bannerUntil = Time.unscaledTime + 4;
            banner.AddToClassList("show");
        }

        /// <summary>Kick, block and dodge only show near an opponent, with his strength at the top.</summary>
        void ShowFight()
        {
            var target = game.player.Vehicle == null ? game.player.Fight.Target : null;
            if (target != shownFoe || shownFoeHealth < 0)
            {
                shownFoe = target;
                shownFoeHealth = 0;
                fight.style.display = foe.style.display = target != null ? DisplayStyle.Flex : DisplayStyle.None;
                if (target != null) foeName.text = target.title;
                else GameInput.TouchBlock = false;
            }
            if (target == null || Mathf.Approximately(target.Health, shownFoeHealth)) return;
            shownFoeHealth = target.Health;
            foeBar.style.width = Length.Percent(Mathf.Clamp01(shownFoeHealth) * 100);
        }

        void ShowQuest()
        {
            var q = game.Quests;
            bool on = q.Now != null && q.Line != "";
            task.style.display = on ? DisplayStyle.Flex : DisplayStyle.None;
            if (on)
            {
                if (taskText.text != q.Line) taskText.text = q.Line;
                if (taskClock.text != q.Clock)
                {
                    taskClock.text = q.Clock;
                    taskClock.style.display = q.Clock == "" ? DisplayStyle.None : DisplayStyle.Flex;
                    taskClock.EnableInClassList("hurry", q.Hurry);
                }
            }
            if (bannerUntil > 0 && Time.unscaledTime > bannerUntil)
            {
                bannerUntil = 0;
                banner.RemoveFromClassList("show");
                if (q.Unread > 0) Toast(Texts.Get("newmessage"));
            }
            if (Time.frameCount % 15 != 0 && shownUnread >= 0) return;
            int unread = q.Unread;
            if (unread == shownUnread) return;
            shownUnread = unread;
            badge.text = unread.ToString();
            badge.style.display = unread > 0 ? DisplayStyle.Flex : DisplayStyle.None;
        }

        public void PhoneClosed()
        {
            game.player.PhoneOut = false;
            MakeRoom(false);
            if (stopped) game.Pause(false);
            stopped = false;
        }

        void Leave()
        {
            var v = game.player.Vehicle;
            if (v != null && Mathf.Abs(v.Speed) > 6) Toast(Texts.Get("slowfirst"));
            GameInput.PressUse();
        }

        public void Toast(string words)
        {
            if (toastText == null) return;
            toastText.text = words;
            toastUntil = Time.unscaledTime + 2.2f;
            toast.AddToClassList("show");
        }

        void Update()
        {
            if (!EnsureScreen()) return;
            FitSafeArea();
            stats.Update();
            ShowQuest();
            ShowFight();
            phone.Update();
            GameInput.Writing = phone.Writing;
            if (toastUntil > 0 && Time.unscaledTime > toastUntil)
            {
                toastUntil = 0;
                toast.RemoveFromClassList("show");
            }

            var player = game.player;
            bool driving = player.Vehicle != null;
            if (first || driving != wasDriving || HideWalk != wasHidden)
            {
                wasHidden = HideWalk;
                stick.style.display = driving ? DisplayStyle.None : DisplayStyle.Flex;
                walk.style.display = driving || HideWalk ? DisplayStyle.None : DisplayStyle.Flex;
                drive.style.display = driving ? DisplayStyle.Flex : DisplayStyle.None;
                drive.EnableInClassList("in-car", driving && player.Vehicle is Car);
                speedRow.style.display = boostBar.parent.style.display = driving ? DisplayStyle.Flex : DisplayStyle.None;
                wasDriving = driving;
                FitBalance();
                first = false;
            }
            bool swimming = player.Swim.InWater, edge = player.Swim.EdgeNear;
            if (swimming != wasSwimming)
            {
                wasSwimming = swimming;
                punch.style.display = jump.style.display = swimming ? DisplayStyle.None : DisplayStyle.Flex;
                dive.style.display = rise.style.display = swimming ? DisplayStyle.Flex : DisplayStyle.None;
            }
            if (edge != wasEdge) rise.ShowIcon((wasEdge = edge) ? "climb_out" : "swim_up");
            if (!driving)
            {
                // The yellow line is his breath
                bool air = swimming && player.Swim.Air < .99f;
                boostBar.parent.style.display = air ? DisplayStyle.Flex : DisplayStyle.None;
                if (air) boostBar.style.width = Length.Percent(Mathf.Round(player.Swim.Air * 100));
            }
            use.EnableInClassList("hidden", player.Nearby == null && player.NearDoor == null);
            talk.EnableInClassList("hidden", game.Talks.Near == null && game.Talks.With == null);
            if (speechText.text != game.Talks.Line)
            {
                speechName.text = game.Talks.Speaker;
                speechText.text = game.Talks.Line;
                speech.EnableInClassList("show", game.Talks.Line != "");
            }
            if (player.Nearby != near || player.NearDoor != nearDoor)
            {
                near = player.Nearby;
                nearDoor = player.NearDoor;
                if (near != null || nearDoor != null) use.ShowIcon(near is Bike ? "pin_bike" : near != null ? "door" : "house_door");
            }
            if (driving)
            {
                int now = Mathf.RoundToInt(Mathf.Abs(player.Vehicle.Speed) * 3.6f);
                if (now != lastSpeed) speed.text = (lastSpeed = now).ToString();
                boostBar.style.width = Length.Percent(Mathf.Round(Mathf.Clamp01(player.Vehicle.Boost) * 100));
            }
            UpdateBalance();
            float strong = driving ? player.Vehicle.Condition * 100 : player.Health;         // in a vehicle the green line is the vehicle
            if (!Mathf.Approximately(shownHealth, strong))
            {
                shownHealth = shownHealth < 0 ? strong : Mathf.MoveTowards(shownHealth, strong, 80 * Time.unscaledDeltaTime);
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
        /// <summary>Where the gold mark on the map is: his own place first, then the quest's.</summary>
        public Vector3? Heading => goal ?? game.Quests.Target;

        /// <summary>The button with this picture that can be seen now, for example to point at it. Null if there is none.</summary>
        public RoundButton Button(string icon)
        {
            RoundButton found = null;
            GetComponent<UIDocument>().rootVisualElement.Query<RoundButton>(icon).ForEach(b =>
            {
                if (found != null || b.ClassListContains("hidden")) return;
                for (VisualElement e = b; e != null; e = e.parent) if (e.resolvedStyle.display == DisplayStyle.None) return;
                found = b;
            });
            return found;
        }

        /// <summary>The map turns with the camera, so up on the map is always straight ahead.</summary>
        void MoveMap(Player player)
        {
            const float halfWidth = 162, halfHeight = 122;
            var from = player.Vehicle != null ? player.Vehicle.transform : player.transform;
            var here = from.position;
            float x = (here.x - mapArea.xMin) * MapZoom, y = (mapArea.yMax - here.z) * MapZoom, yaw = game.follow.Yaw;
            map.style.transformOrigin = new TransformOrigin(x, y, 0);
            map.style.translate = new Translate(halfWidth - x, halfHeight - y, 0);
            map.style.scale = new Scale(new Vector3(MapScale, MapScale, 1));
            map.style.rotate = new Rotate(new Angle(-yaw, AngleUnit.Degree));
            arrow.style.rotate = new Rotate(new Angle(from.eulerAngles.y - yaw, AngleUnit.Degree));

            float a = -yaw * Mathf.Deg2Rad, cos = Mathf.Cos(a), sin = Mathf.Sin(a);
            void Put(VisualElement e, Vector3 place, float inside = 0)
            {
                var d = new Vector2(place.x - here.x, here.z - place.z) * MapZoom * MapScale;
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
            var target = Heading;
            goalMark.style.display = target.HasValue ? DisplayStyle.Flex : DisplayStyle.None;
            if (target.HasValue) Put(goalMark, target.Value, 14);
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
