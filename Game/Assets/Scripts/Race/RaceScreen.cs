using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace SheruBhai
{
    /// <summary>The race card, the countdown, place and points while racing, and the rivals on the small map. It lives in the free layer of the Hud.</summary>
    public class RaceScreen
    {
        readonly Races races;
        readonly Game game;
        Hud hud;
        VisualElement layer, card, task, banner, speech, shade, hintBox, chain;
        Label taskText, taskSide, taskClock, bannerTitle, bannerText, speechName, speechText, hint, chainText;
        RoundButton quit;
        readonly List<VisualElement> homes = new List<VisualElement>();
        VisualElement rival;
        float bannerUntil, speechUntil, hintUntil, dark;
        bool cardOpen;
        string hintNow = "", taskNow = "", sideNow = "", clockNow = "", chainNow = "";

        public string Hint { get; set; } = "";
        string flash = "";

        public RaceScreen(Races races, Game game)
        {
            this.races = races;
            this.game = game;
        }

        public void Dispose()
        {
            if (hud != null) hud.Built -= Build;
        }

        /// <summary>The Hud may start after the races, and it can make its screens again, so this looks for it.</summary>
        void Find()
        {
            if (hud != null || Hud.Now == null || Hud.Now.Extra == null) return;
            hud = Hud.Now;
            hud.Built += Build;
            Build(hud.Extra);
        }

        void Build(VisualElement extra)
        {
            layer = Hud.Box("layer", extra);
            task = Hud.Box("task", layer);
            var box = Hud.Box("task-box", task).Wear(Skin.Panel);
            taskText = Hud.Words(taskNow, "task-clock", box);
            taskText.style.marginLeft = 0;
            taskSide = Hud.Words(sideNow, "task-text", box);
            taskSide.style.marginLeft = 26;
            taskClock = Hud.Words(clockNow, "task-clock", box);

            hintBox = Hud.Box("task", layer);
            hintBox.style.top = 116;
            hint = Hud.Words(hintNow, "task-clock hurry", Hud.Box("task-box", hintBox).Wear(Skin.Panel));
            hint.style.marginLeft = 0;

            chain = Hud.Box("task", layer);
            chain.style.top = 190;
            chainText = Hud.Words(chainNow, "banner-text", chain);

            banner = Hud.Box("banner", layer);
            bannerTitle = Hud.Words("", "banner-title", banner);
            bannerText = Hud.Words("", "banner-text spoken", banner);
            speech = Hud.Box("speech", layer);
            var said = Hud.Box("speech-box", speech).Wear(Skin.Panel);
            speechName = Hud.Words("", "speech-name", said);
            speechText = Hud.Words("", "speech-text spoken", said);

            quit = new RoundButton("close", "GIVE UP", races.GiveUp).At(-105, 228, 96);
            layer.Add(quit);
            shade = Hud.Box("layer", layer);
            shade.style.backgroundColor = Color.black;
            shade.style.opacity = 0;
            card = null;
            homes.Clear();
            rival = null;
            if (cardOpen) ShowCard();
            Show();
        }

        static void On(VisualElement e, bool on) => e.style.display = on ? DisplayStyle.Flex : DisplayStyle.None;

        void Show()
        {
            bool running = races.Is == Races.State.Countdown || races.Is == Races.State.Race || races.Is == Races.State.Drift;
            On(task, running && taskNow != "");
            On(quit, running);
            On(chain, races.Is == Races.State.Drift && chainNow != "");
            On(hintBox, running && hintNow != "");
        }

        // ------------------------------------------------------------ the card

        public void ShowCard()
        {
            cardOpen = true;
            if (layer == null) return;
            card?.RemoveFromHierarchy();
            var r = races.With;
            card = new VisualElement();                                   // it catches touches, so the camera does not turn behind it
            card.Wear(Skin.Phone);
            var s = card.style;
            s.position = Position.Absolute;
            s.left = Length.Percent(50);
            s.top = 170;
            s.width = 760;
            s.marginLeft = -380;
            s.paddingLeft = s.paddingRight = 40;
            s.paddingTop = s.paddingBottom = 30;
            s.borderTopLeftRadius = s.borderTopRightRadius = s.borderBottomLeftRadius = s.borderBottomRightRadius = 44;
            layer.Add(card);
            Hud.Words(r.title, "quest-name", card).style.color = new Color(1, .77f, .24f);
            var cars = races.MyCars();
            var mine = cars.Count > 0 ? cars[races.Choice % cars.Count].name : "None";
            var stake = RaceCars.StakeOf(r.id);
            Line(0, "1", "Contest", races.ForDrift ? "Drift contest" : r.laps == 1 ? "Street race, 1 lap" : $"Street race, {r.laps} laps");
            Line(1, "2", "Bet", races.ForCars ? "Winner takes the car" : "Money: " + Money.Short(r.purse));
            Line(2, "3", "Your car", mine);
            string win = races.ForCars && stake != null ? $"Win: {stake.name}.  Lose: {mine}." : $"Win or lose {Money.Short(r.purse)}.";
            var words = Hud.Words(win, "quest-from spoken", card);
            words.style.marginTop = 6;
            words.style.whiteSpace = WhiteSpace.Normal;
            var row = Hud.Box("tabs", card);
            row.style.marginTop = 22;
            Choice(row, "Not now", RoundButton.ShowKeys ? "BACKSPACE" : "", false, races.Close);
            Choice(row, "Start", RoundButton.ShowKeys ? "ENTER" : "", true, races.Begin);
        }

        void Line(int line, string key, string name, string value)
        {
            var row = new Button(() => races.Change(line));
            row.AddToClassList("row");
            row.Wear(Skin.Tile);
            Hud.Words((RoundButton.ShowKeys ? key + "   " : "") + name, "row-name", row);
            Hud.Words(value + "  ›", "row-on spoken", row);
            row.style.marginTop = 12;
            row.style.marginBottom = 0;
            card.Add(row);
        }

        static void Choice(VisualElement row, string words, string key, bool main, System.Action press)
        {
            var b = new Button(press);
            b.AddToClassList("tab");
            if (main) b.AddToClassList("tab-on");
            b.Wear(main ? Skin.Main : Skin.Tile);
            Hud.Words(key == "" ? words : $"{words}  ({key})", "tab-words", b);
            row.Add(b);
        }

        public void HideCard()
        {
            cardOpen = false;
            card?.RemoveFromHierarchy();
            card = null;
        }

        // ------------------------------------------------------------ while it runs

        public void Task(string first, string second, float seconds, bool hurry)
        {
            string clock = $"{(int)seconds / 60}:{(int)seconds % 60:00}";
            if (layer == null) return;
            if (first != taskNow) taskText.text = taskNow = first;
            if (second != sideNow) taskSide.text = sideNow = second;
            if (clock != clockNow) taskClock.text = clockNow = clock;
            taskClock.EnableInClassList("hurry", hurry);
        }

        public void EndTask() => taskNow = chainNow = "";

        public void Chain(float points, int times, bool on)
        {
            string words = points < 1 ? "" : $"DRIFT +{points:N0}" + (times > 1 ? $"  x{times}" : "");
            if (words == chainNow || layer == null) return;
            chainText.text = chainNow = words;
            chainText.style.color = on ? new Color(1, .77f, .24f) : Color.white;
        }

        /// <summary>A hint that stays for two seconds, also when nothing else is wrong.</summary>
        public void Hint2(string words)
        {
            flash = words;
            hintUntil = Time.unscaledTime + 2;
        }

        public void Big(string title, string words, float seconds)
        {
            if (layer == null) return;
            bannerTitle.text = title;
            bannerText.text = words;
            bannerUntil = Time.unscaledTime + seconds;
            banner.AddToClassList("show");
        }

        public void Say(string who, string words)
        {
            if (layer == null || words == "") return;
            speechName.text = who;
            speechText.text = words;
            speechUntil = Time.unscaledTime + 4;
            speech.AddToClassList("show");
        }

        /// <summary>Black for a moment while the cars are moved to the start.</summary>
        public void Dark() => dark = 1.5f;

        public void Clear()
        {
            Hint = flash = "";
            taskNow = sideNow = chainNow = "";
        }

        public void Update()
        {
            Find();
            if (layer == null) return;
            float now = Time.unscaledTime;
            if (bannerUntil > 0 && now > bannerUntil)
            {
                bannerUntil = 0;
                banner.RemoveFromClassList("show");
            }
            if (speechUntil > 0 && now > speechUntil)
            {
                speechUntil = 0;
                speech.RemoveFromClassList("show");
            }
            if (dark > 0 || shade.resolvedStyle.opacity > 0)
            {
                shade.style.opacity = Mathf.Clamp01(dark);
                dark = Mathf.Max(0, dark - Time.unscaledDeltaTime * 2);
            }
            string words = now < hintUntil ? flash : Hint;
            if (words != hintNow) hint.text = hintNow = words;
            Show();
            Pins();
            var keys = Keyboard.current;
            if (!cardOpen || keys == null || hud.Phone != null && hud.Phone.IsOpen) return;
            if (keys.digit1Key.wasPressedThisFrame) races.Change(0);
            else if (keys.digit2Key.wasPressedThisFrame) races.Change(1);
            else if (keys.digit3Key.wasPressedThisFrame) races.Change(2);
            else if (keys.enterKey.wasPressedThisFrame) races.Begin();
            else if (keys.backspaceKey.wasPressedThisFrame) races.Close();
        }

        /// <summary>Gold dots where the rivals stand, and a red one for the car he races against.</summary>
        void Pins()
        {
            if (hud.MapSheet == null) return;
            if (homes.Count == 0)
            {
                foreach (var r in races.racers) homes.Add(Dot(new Color(1, .77f, .24f)));
                rival = Dot(new Color(1, .3f, .22f));
            }
            bool free = races.Is == Races.State.Free || races.Is == Races.State.Offer;
            for (int i = 0; i < homes.Count; i++)
            {
                On(homes[i], free);
                if (free) Put(homes[i], races.racers[i].parkAt);
            }
            On(rival, races.Rival.HasValue);
            if (races.Rival.HasValue) Put(rival, races.Rival.Value);
        }

        VisualElement Dot(Color color)
        {
            var dot = Hud.Box("race-dot", hud.MapSheet);
            var s = dot.style;
            s.position = Position.Absolute;
            s.width = s.height = 18;
            s.borderTopLeftRadius = s.borderTopRightRadius = s.borderBottomLeftRadius = s.borderBottomRightRadius = 9;
            s.backgroundColor = color;
            return dot;
        }

        void Put(VisualElement dot, Vector3 place)
        {
            var p = hud.MapPoint(place);
            dot.style.translate = new Translate(p.x - 9, p.y - 9, 0);
        }
    }
}
