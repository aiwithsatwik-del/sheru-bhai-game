using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace SheruBhai
{
    /// <summary>Sheru's phone: quests, messages, map, garage, music, camera, Settings, and the Dialer where cheats are typed.</summary>
    public class PhoneScreen
    {
        const string FoundKey = "found_cheats";
        static readonly string[] Letters = { "", "ABC", "DEF", "GHI", "JKL", "MNO", "PQRS", "TUV", "WXYZ" };

        readonly Hud hud;
        readonly Game game;
        readonly VisualElement shade, body, screen;
        readonly List<Texture2D> pictures = new List<Texture2D>();          // photos that are loaded now
        readonly List<string> found = new List<string>();
        Label title, number, answer;
        VisualElement calling;
        string typed = "";
        float callEnds, closeAt;
        CheatBook.Result result;
        string resultName;
        bool closeAfterCall;

        public bool IsOpen { get; private set; }

        public PhoneScreen(Hud hud, Game game, VisualElement root)
        {
            this.hud = hud;
            this.game = game;
            foreach (var n in PlayerPrefs.GetString(FoundKey, "").Split(',')) if (n != "") found.Add(n);
            shade = Hud.Box("phone-shade", root);
            // Only the phone itself takes touches. Around it the game goes on.
            body = Hud.Box("phone", shade).Wear(Skin.Phone);
            body.pickingMode = PickingMode.Position;
            // W, A, S, D and Space move him or the car, so they must not walk through the phone's buttons. In a text field they write.
            body.RegisterCallback<NavigationMoveEvent>(Ignore, TrickleDown.TrickleDown);
            body.RegisterCallback<NavigationSubmitEvent>(Ignore, TrickleDown.TrickleDown);
            var bar = Hud.Box("phone-bar", body);
            Corner(bar, "home", "⌂", Home);
            title = Hud.Words("", "phone-title", bar);
            Corner(bar, "close", "✕", Close);
            screen = Hud.Box("phone-screen", body);
        }

        static void Ignore(EventBase e)
        {
            if (e.target is VisualElement v && (v is TextField || v.GetFirstAncestorOfType<TextField>() != null)) return;
            e.StopImmediatePropagation();
            (e.target as VisualElement)?.focusController?.IgnoreEvent(e);
        }

        /// <summary>True while he writes in a text field, so letters go there and not to the game.</summary>
        public bool Writing => IsOpen && body.focusController?.focusedElement is VisualElement v && (v is TextField || v.GetFirstAncestorOfType<TextField>() != null);

        static void Corner(VisualElement bar, string icon, string words, System.Action press)
        {
            var b = new Button(press);
            b.AddToClassList("corner");
            b.Wear(Skin.Tile);
            Picture(b, icon, words);
            bar.Add(b);
        }

        static void Picture(VisualElement parent, string icon, string words)
        {
            var picture = Icons.Find(icon);
            if (picture != null) Hud.Box("key-icon", parent).style.backgroundImage = picture;
            else Hud.Words(words, "key-digit", parent);
        }

        public void Open()
        {
            IsOpen = true;
            closeAt = 0;
            Home();
            shade.style.display = DisplayStyle.Flex;
            shade.schedule.Execute(() => { if (IsOpen) shade.AddToClassList("open"); });
        }

        public void Close()
        {
            if (!IsOpen) return;
            IsOpen = false;
            callEnds = 0;
            shade.RemoveFromClassList("open");
            shade.schedule.Execute(() => { if (!IsOpen) shade.style.display = DisplayStyle.None; }).StartingIn(180);
            hud.PhoneClosed();
        }

        void Page(string word)
        {
            screen.Clear();
            foreach (var p in pictures) Object.Destroy(p);
            pictures.Clear();
            title.text = Texts.Get(word);
            callEnds = 0;
            calling = null;
        }

        void Home()
        {
            Page("");
            title.text = System.DateTime.Now.ToString("h:mm");
            Hud.Words("Sheru Bhai", "home-title", screen);
            var grid = Hud.Box("apps", screen);
            App(grid, "dialer", "#5BE37D", "#1FA84A", Dialer);
            App(grid, "map", "#5AB8FF", "#1C74E0", Map);
            App(grid, "garage", "#FFB347", "#F07B12", Garage);
            App(grid, "quests", "#C08BFF", "#7A3FE0", QuestList);
            App(grid, "messages", "#6FE8C8", "#15A583", Messages);
            App(grid, "music", "#FF7FA6", "#E22E63", Music);
            App(grid, "camera", "#A9AEBB", "#646A78", Camera);
            App(grid, "bank", "#38C0AA", "#116D74", Bank);
            App(grid, "settings", "#8C93A3", "#4A505E", Settings);
        }

        void App(VisualElement grid, string name, string light, string dark, System.Action open)
        {
            var b = new Button(() =>
            {
                if (open != null) open();
                else hud.Toast(Texts.Get("soon"));
            });
            b.AddToClassList("app");
            if (open == null) b.AddToClassList("app-locked");
            var picture = Icons.Find("app_" + name);
            var tile = Hud.Box("app-tile", b).Wear(Skin.Paint(light, dark));
            if (picture != null) Hud.Box("app-icon", tile).style.backgroundImage = picture;
            else Hud.Words(Texts.Get(name).Substring(0, 1), "app-letter", tile);
            Hud.Words(Texts.Get(name), "app-name", b);
            if (name == "messages" && game.Quests.Unread > 0) Hud.Words(game.Quests.Unread.ToString(), "badge", tile);
            grid.Add(b);
        }

        internal void Bank()
        {
            Page("bank");
            var card = Hud.Box("bank-card", screen).Wear(Skin.Paint("#126867", "#123946"));
            var holder = Hud.Box("bank-holder", card);
            Hud.Words("Sheru Bhai", "bank-owner", holder);
            Hud.Words("•••• 7437", "bank-account spoken", holder);
            string total = Money.Short(game.Rupees);
            Hud.Words(total, "bank-total spoken" + (total.Length > 18 ? " compact" : ""), card);
            Hud.Words(Money.Full(game.Rupees), "bank-full spoken", card);
            Hud.Words("Recent activity", "bank-heading", screen);
            var list = List();
            if (game.Bank.Count == 0) Hud.Words("No payments yet", "bank-empty", list);
            var today = System.DateTime.Today;
            foreach (var item in game.Bank)
            {
                var row = Hud.Box("bank-entry", list).Wear(Skin.Tile);
                var top = Hud.Box("bank-holder", row);
                var name = Hud.Words(item.what, "bank-what", top);
                name.enableRichText = false;
                Hud.Words(item.Date(today), "bank-date", top);
                var amount = Hud.Words(Money.Change(item.amount), "bank-change spoken", row);
                amount.EnableInClassList("money-in", item.amount > 0);
            }
        }

        /// <summary>Opens a map on the whole screen in place of the small page below.</summary>
        public static System.Action BigMap;
        /// <summary>Starts the beginner's introduction again. Settings shows a line for it when this is set.</summary>
        public static System.Action Beginning;

        /// <summary>The whole map. A tap puts a gold mark there, and the small map shows the way.</summary>
        void Map()
        {
            if (BigMap != null)
            {
                Close();
                BigMap();
                return;
            }
            Page("map");
            var frame = Hud.Box("big-map", screen);
            frame.pickingMode = PickingMode.Position;
            frame.style.backgroundImage = hud.mapPicture;
            var area = hud.mapArea;
            VisualElement Pin(string look, Vector3 place)
            {
                var pin = Hud.Box("pin " + look, frame);
                pin.style.left = Length.Percent((place.x - area.xMin) / area.width * 100);
                pin.style.top = Length.Percent((area.yMax - place.z) / area.height * 100);
                return pin;
            }
            foreach (var v in Vehicle.All) Pin(v is Bike ? "pin-bike" : "pin-car", v.transform.position);
            var me = Pin("pin-me", game.player.transform.position);
            var mine = Icons.Find("pin_home");
            if (mine != null) me.style.backgroundImage = mine;
            var goal = Pin("pin-goal", hud.Goal ?? Vector3.zero);
            goal.style.display = hud.Goal.HasValue ? DisplayStyle.Flex : DisplayStyle.None;
            frame.RegisterCallback<PointerDownEvent>(e =>
            {
                float x = e.localPosition.x / frame.layout.width, y = e.localPosition.y / frame.layout.height;
                hud.SetGoal(new Vector3(area.xMin + x * area.width, 0, area.yMax - y * area.height));
                goal.style.left = Length.Percent(x * 100);
                goal.style.top = Length.Percent(y * 100);
                goal.style.display = DisplayStyle.Flex;
            });
            var row = Hud.Box("buttons", screen);
            Choice(row, "clear", false, () =>
            {
                hud.SetGoal(null);
                Map();
            });
            Choice(row, "go", true, () =>
            {
                if (hud.Goal.HasValue) Close();
                else hud.Toast(Texts.Get("tapmap"));
            });
        }

        static void Choice(VisualElement parent, string word, bool main, System.Action press)
        {
            var b = new Button(press);
            Hud.Words(Texts.Get(word), "tab-words", b);          // its own label, or the gold is drawn over the words
            b.AddToClassList("tab");
            if (main) b.AddToClassList("tab-on");
            b.Wear(main ? Skin.Main : Skin.Tile);
            parent.Add(b);
        }

        /// <summary>Sheru's bike and cars. One tap brings one next to him.</summary>
        internal void Garage()
        {
            Page("garage");
            var list = List();
            var broken = game.LastVehicle;
            if (broken != null && broken.Condition < .97f)
            {
                long price = System.Math.Min(game.Rupees, Money.Repair(broken.Condition));
                var row = Hud.Box("row", list).Wear(Skin.Tile);
                Hud.Words($"{Texts.Get("damaged")} {Mathf.RoundToInt(broken.Condition * 100)}%", "row-name", row);
                var repair = new Button(() =>
                {
                    RepairBay.Charge(game, hud, broken.Condition);
                    broken.Repair();
                    Garage();
                });
                Hud.Words($"{Texts.Get("repair")}  {Money.Short(price)}", "tab-words spoken", repair);
                repair.AddToClassList("tab");
                repair.AddToClassList("tab-on");
                repair.AddToClassList("repair");
                repair.Wear(Skin.Main);
                row.Add(repair);
            }
            var choices = new List<(string, string, System.Action)> { (Texts.Get("bike"), "bike_sport", game.BringBike), (game.carName, game.carPicture, game.BringCar) };
            if (game.superBikePrefab != null) choices.Insert(1, (Texts.Get("superbike"), "bike_super", game.BringSuperBike));
            for (int i = 0; i < game.moreBikes.Length; i++)
            {
                var b = game.moreBikes[i];
                choices.Insert(game.superBikePrefab != null ? 2 + i : 1 + i, (b.name, b.picture, () => game.BringBike(b)));
            }
            if (game.whiteCarPrefab != game.carPrefab) choices.Add((Texts.Get("whitecar"), "car_white_gold", game.BringWhiteCar));
            if (game.blueCarPrefab != null) choices.Add((Texts.Get("bluecar"), "car_black_blue", game.BringBlueCar));
            foreach (var car in game.moreCars) choices.Add((car.title, car.file, () => game.BringCar(car)));
            RaceCars.Garage(choices);
            foreach (var (name, picture, bring) in choices)
            {
                var card = Hud.Box("card", list).Wear(Skin.Tile);
                var image = Resources.Load<Texture2D>("Garage/" + picture);
                if (image != null) Hud.Box("card-picture", card).style.backgroundImage = image;
                var side = Hud.Box("card-side", card);
                Hud.Words(name, "card-name", side);
                Choice(side, "bring", true, () =>
                {
                    Close();
                    bring();
                });
            }
        }

        ScrollView List()
        {
            var list = new ScrollView();
            list.AddToClassList("list");
            list.verticalScrollerVisibility = ScrollerVisibility.Hidden;
            screen.Add(list);
            return list;
        }

        // ------------------------------------------------------------ quests and messages

        void QuestList()
        {
            Page("quests");
            var list = List();
            foreach (var q in QuestBook.All)
            {
                bool open = game.Quests.IsOpen(q), done = game.Quests.IsDone(q), now = game.Quests.Now == q;
                var card = Hud.Box(open ? "quest" : "quest quest-locked", list).Wear(Skin.Tile);
                var top = Hud.Box("quest-top", card);
                Hud.Words(q.name, "quest-name", top);
                Hud.Words(done ? Texts.Get("done") : Money.Short(q.rupees), done ? "quest-done" : "quest-reward spoken", top);
                Hud.Words(open ? "From " + q.from : Texts.Get("locked"), "quest-from", card);
                if (!open) continue;
                StartButton(card, q, done, now);
            }
        }

        void StartButton(VisualElement parent, Quest q, bool done, bool now) =>
            Choice(Hud.Box("quest-buttons", parent), now ? "stop" : done ? "again" : "start", !now && !done, () =>
            {
                if (now)
                {
                    game.Quests.Stop();
                    QuestList();
                    return;
                }
                hud.SetGoal(null);
                game.Quests.MarkRead(q);
                Close();
                game.Quests.StartQuest(q);
            });

        /// <summary>One row for each friend, the newest message first.</summary>
        void Messages()
        {
            Page("messages");
            var list = List();
            var shown = new HashSet<string>();
            for (int i = QuestBook.All.Count - 1; i >= 0; i--)
            {
                var q = QuestBook.All[i];
                if (!game.Quests.IsOpen(q) || !shown.Add(q.from)) continue;
                bool unread = false;
                foreach (var other in QuestBook.All) unread |= other.from == q.from && game.Quests.IsUnread(other);
                var row = new Button(() => Chat(q.from));
                row.AddToClassList("row");
                row.Wear(Skin.Tile);
                Hud.Words(q.from.Substring(0, 1), "face", Hud.Box("face-box", row).Wear(Skin.Paint("#6FE8C8", "#15A583")));
                var side = Hud.Box("row-side", row);
                Hud.Words(q.from, "row-name", side);
                Hud.Words(game.Quests.IsDone(q) ? q.thanks : q.message, "row-text spoken", side);
                if (unread) Hud.Box("dot", row);
                list.Add(row);
            }
        }

        void Chat(string friend)
        {
            Page("messages");
            title.text = friend;
            var list = List();
            VisualElement last = null;
            foreach (var q in QuestBook.All)
            {
                if (q.from != friend || !game.Quests.IsOpen(q)) continue;
                Hud.Words(q.message + "\n" + Money.Change(q.rupees), "bubble spoken", list).Wear(Skin.Tile);
                if (game.Quests.IsDone(q))
                {
                    Hud.Words("వస్తున్నా!", "bubble bubble-mine spoken", list).Wear(Skin.Paint("#3E9BFF", "#1C74E0"));
                    last = Hud.Words(q.thanks, "bubble spoken", list).Wear(Skin.Tile);
                }
                else StartButton(last = Hud.Box("", list), q, false, game.Quests.Now == q);
                game.Quests.MarkRead(q);
            }
            if (last != null) list.schedule.Execute(() => list.ScrollTo(last)).StartingIn(50);
        }

        // ------------------------------------------------------------ music and camera

        void Music()
        {
            Page("music");
            var list = List();
            for (int i = 0; i < MusicBox.Songs.Length; i++)
            {
                int song = i;
                bool on = game.Music.Playing == i;
                var row = new Button(() =>
                {
                    game.Music.Play(on ? -1 : song);
                    Music();
                });
                row.AddToClassList("row");
                row.Wear(Skin.Tile);
                var art = Hud.Box("face-box", row).Wear(i == 0 ? Skin.Paint("#FFD35C", "#F08A12") : i == 1 ? Skin.Paint("#5AD1FF", "#1C74E0") : Skin.Paint("#FF7FA6", "#C2269B"));
                Hud.Box("face-icon", art).style.backgroundImage = Icons.Find(on ? "pause" : "play");
                var side = Hud.Box("row-side", row);
                Hud.Words(MusicBox.Songs[i].name, on ? "row-name row-playing" : "row-name", side);
                Hud.Words(MusicBox.Songs[i].mood, "row-text", side);
                list.Add(row);
            }
            Hud.Words(Texts.Get("volume"), "small-title", list);
            var volume = new Slider(0, 1) { value = game.Music.Volume };
            volume.AddToClassList("volume");
            volume.RegisterValueChangedCallback(e => game.Music.SetVolume(e.newValue));
            list.Add(volume);
        }

        void Camera()
        {
            Page("camera");
            Choice(Hud.Box("buttons", screen), "takephoto", true, () =>
            {
                Close();
                hud.PhotoMode(true);
            });
            var files = PhotoCamera.Files();
            var list = List();
            if (files.Count == 0) Hud.Words(Texts.Get("nophotos"), "empty", list);
            var grid = Hud.Box("photos", list);
            foreach (var f in files)
            {
                var picture = PhotoCamera.Load(f);
                pictures.Add(picture);
                var b = new Button(() => ShowPhoto(picture));
                b.AddToClassList("photo");
                b.style.backgroundImage = picture;
                grid.Add(b);
            }
        }

        void ShowPhoto(Texture2D picture)
        {
            var full = Hud.Box("full-photo", shade);
            full.pickingMode = PickingMode.Position;
            full.style.backgroundImage = picture;
            full.RegisterCallback<PointerDownEvent>(e =>
            {
                full.RemoveFromHierarchy();
                e.StopPropagation();
            });
        }

        /// <summary>People whose free work is in the game. The licence of the white and gold car asks for this.</summary>
        void Credits()
        {
            Page("credits");
            var list = List();
            var credits = new List<string>
            {
                "Sheru Bhai\nGame code and buildings by Claude. Pictures, vehicles, textures and animations by ChatGPT.",
                "White and gold supercar\nThis work is based on \"McLaren White with Gold (Free)\" by SparkyEdit, licensed under CC-BY-4.0.\nsketchfab.com/3d-models/mclaren-white-with-gold-free-e33808bff0f648f5b496439a7d1499f2\ncreativecommons.org/licenses/by/4.0\nChanged: hidden parts removed, simplified, resized, recoloured, wheels and doors separated, inside rebuilt.",
                "Fonts\nBarlow Condensed by The Barlow Project Authors and Anek Telugu by The Anek Project Authors, SIL Open Font License 1.1.",
                "Icons\nSome shapes from Phosphor Icons (MIT)."
            };
            // The licence asks for this line as long as the car is in the game. The car itself is for test versions only.
            if (game.carPicture == "car_roadster")
                credits.Insert(2, "Gold roadster (test version only)\nThis work is based on \"Lamborghini Aventador Roadster | www.vecarz.com\" by vecarz, licensed under CC-BY-NC-4.0.\nsketchfab.com/3d-models/lamborghini-aventador-roadster-wwwvecarzcom-f2d7da886a6840b6a1e9ccc6e09675f4\ncreativecommons.org/licenses/by-nc/4.0\nChanged: hidden parts, badges and plate text removed, simplified, recoloured, wheels, doors and steering wheel separated.");
            if (game.blueCarPrefab != null)
                credits.Insert(2, "Black and blue supercar\nThis work is based on \"w motors lykan hypersport neon edition\" by amogusstrikesback2, licensed under CC-BY-4.0.\nsketchfab.com/3d-models/w-motors-lykan-hypersport-neon-edition-e3d26574e95645f3b58d9fb3f6b3af24\ncreativecommons.org/licenses/by/4.0\nChanged: badges and hidden parts removed, simplified, steering wheel moved to the right, wheels and doors separated, inside rebuilt.");
            if (game.superBikePrefab != null)
                credits.Insert(2, "Super bike (test version only)\n" + game.superBikeCredit);
            foreach (var b in game.moreBikes) credits.Insert(2, b.name + "\n" + b.credit);
            for (int i = 0; i < game.moreCars.Length; i++)
                credits.Insert(2 + i, $"{game.moreCars[i].title} (test version only)\n{game.moreCars[i].credit}\nChanged: badges and hidden parts removed, simplified, steering wheel moved to the right, wheels and doors separated, new pictures.");
            foreach (var words in credits) Hud.Words(words, "credit", list).Wear(Skin.Tile);
        }

        void Tabs(bool keypad)
        {
            var tabs = Hud.Box("tabs", screen);
            Tab(tabs, "keypad", keypad, Dialer);
            Tab(tabs, "found", !keypad, Found);
        }

        static void Tab(VisualElement tabs, string word, bool on, System.Action open)
        {
            var b = new Button(open);
            Hud.Words(Texts.Get(word), "tab-words", b);
            b.AddToClassList("tab");
            if (on) b.AddToClassList("tab-on");
            b.Wear(on ? Skin.Main : Skin.Tile);
            tabs.Add(b);
        }

        void Dialer()
        {
            Page("dialer");
            Tabs(true);
            typed = "";
            number = Hud.Words("", "number", screen);
            var keys = Hud.Box("keys", screen);
            for (int i = 1; i <= 9; i++) Key(keys, i.ToString(), Letters[i - 1]);
            var delete = new Button(() => Show(typed.Length > 0 ? typed.Substring(0, typed.Length - 1) : ""));
            delete.AddToClassList("key");
            delete.Wear(Skin.Tile);
            Picture(delete, "delete", "✕");
            keys.Add(delete);
            Key(keys, "0", "+");
            var call = new Button(Call);
            call.AddToClassList("key");
            call.AddToClassList("call");
            call.Wear(Skin.Call);
            Picture(call, "app_dialer", "✓");
            keys.Add(call);
        }

        void Key(VisualElement keys, string digit, string letters)
        {
            var b = new Button(() => { if (typed.Length < 12) Show(typed + digit); });
            b.AddToClassList("key");
            b.Wear(Skin.Tile);
            Hud.Words(digit, "key-digit", b);
            Hud.Words(letters == "" ? " " : letters, "key-letters", b);
            keys.Add(b);
        }

        void Show(string digits)
        {
            typed = digits;
            number.text = digits.Length > 5 ? digits.Insert(5, " ") : digits;
        }

        void Call()
        {
            if (typed == "" || callEnds > 0) return;
            result = game.Cheats.Dial(typed, out resultName);
            calling = Hud.Box("calling", screen);
            calling.pickingMode = PickingMode.Position;
            Hud.Box("ring", calling);
            Hud.Words(number.text, "number", calling);
            answer = Hud.Words(Texts.Get("calling"), "answer", calling);
            callEnds = Time.unscaledTime + .8f;
        }

        void Answer()
        {
            callEnds = 0;
            bool good = result == CheatBook.Result.TurnedOn || result == CheatBook.Result.Done;
            answer.text = Texts.Get(result switch
            {
                CheatBook.Result.TurnedOn => "on",
                CheatBook.Result.TurnedOff => "off",
                CheatBook.Result.Done => "done",
                CheatBook.Result.AllOff => "alloff",
                CheatBook.Result.NotReady => "soon",
                _ => "wrong"
            });
            if (resultName != "") Hud.Words(resultName, "answer-name spoken", calling);
            calling.AddToClassList(result == CheatBook.Result.Wrong ? "bad" : "good");
            if (result != CheatBook.Result.Wrong && result != CheatBook.Result.AllOff) Remember(CheatBook.Digits(typed));
            closeAfterCall = good;
            closeAt = Time.unscaledTime + 1.1f;
        }

        void Remember(string n)
        {
            if (found.Contains(n)) return;
            found.Add(n);
            PlayerPrefs.SetString(FoundKey, string.Join(",", found));
            PlayerPrefs.Save();
        }

        void Found()
        {
            Page("dialer");
            Tabs(false);
            var list = List();
            int shown = 0;
            foreach (var c in game.Cheats.All)
            {
                if (!found.Contains(c.number)) continue;
                shown++;
                var number = c.number;
                var row = new Button(() =>
                {
                    Dialer();
                    Show(number);
                    Call();
                });
                row.AddToClassList("row");
                row.Wear(Skin.Tile);
                Hud.Words(c.name, "row-name", row);
                Hud.Words(c.on ? Texts.Get("on") : c.number.Insert(5, " "), c.on ? "row-on" : "row-number", row);
                list.Add(row);
            }
            if (shown == 0) Hud.Words(Texts.Get("none"), "empty", list);
        }

        public void Settings()
        {
            Page("settings");
            options = List();
            string[] levels = { "low", "medium", "high" };
            int now = Mathf.Clamp(QualitySettings.GetQualityLevel(), 0, 2);
            Option("quality", Texts.Get(levels[now]), () =>
            {
                int next = (now + 1) % Mathf.Min(3, QualitySettings.names.Length);
                QualitySettings.SetQualityLevel(next, true);
                PlayerPrefs.SetInt("quality", next);
                Settings();
            });
            string[] speeds = { "slow", "normal", "fast" };
            int look = GameInput.LookSpeed < .8f ? 0 : GameInput.LookSpeed > 1.2f ? 2 : 1;
            Option("lookspeed", Texts.Get(speeds[look]), () =>
            {
                GameInput.LookSpeed = new[] { 1, 1.6f, .6f }[look];
                PlayerPrefs.SetFloat("look", GameInput.LookSpeed);
                Settings();
            });
            if (!Application.isMobilePlatform)
            {
                Option("controls", Texts.Get(RoundButton.ShowKeys ? "yes" : "no"), () =>
                {
                    PlayerPrefs.SetInt("keys", RoundButton.ShowKeys ? 0 : 1);
                    Close();
                    hud.Build();
                });
                Option("quit", "", Application.Quit);
            }
            if (Beginning != null) Option("beginning", Texts.Get("start"), () =>
            {
                Close();
                Beginning();
            });
            Option("credits", Texts.Get("show"), Credits);
            Option("counter", Texts.Get(hud.Stats.Visible ? "yes" : "no"), () =>
            {
                hud.Stats.Visible = !hud.Stats.Visible;
                PlayerPrefs.SetInt("stats", hud.Stats.Visible ? 1 : 0);
                Settings();
            });
        }

        ScrollView options;

        void Option(string word, string value, System.Action change)
        {
            var row = new Button(change);
            row.AddToClassList("row");
            row.Wear(Skin.Tile);
            Hud.Words(Texts.Get(word), "row-name", row);
            Hud.Words(value, "row-on", row);
            options.Add(row);
        }

        public void Update()
        {
            if (!IsOpen) return;
            float now = Time.unscaledTime;
            if (callEnds > 0 && now > callEnds) Answer();
            if (closeAt <= 0 || now < closeAt) return;
            closeAt = 0;
            if (closeAfterCall) Close();
            else Dialer();
        }
    }
}
