using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace SheruBhai.Tuning
{
    /// <summary>The menu of the workshop. Everything he taps shows on the vehicle at once, and he pays only when he takes it.</summary>
    public class WorkshopScreen
    {
        static readonly string[] Pages = { "Paint", "Finish", "Trim", "Wheels", "Neon", "Horn" };
        static readonly string[] Paints =
        {
            "#F4F1E8", "#B8BCC2", "#5A5E66", "#0B0B0E", "#8E0F1C", "#E0201B", "#FF6A13", "#FFC21A", "#D9A441", "#3E7D2A", "#0E5A44", "#13B5A6",
            "#1C7ED6", "#14307A", "#5B2A9D", "#E23C8E", "#F7B6CF", "#6B3E20", "#C7B08A", "#A8E10C"
        };
        static readonly string[] Lights = { "#FF1F3D", "#FF7A00", "#FFD000", "#39FF14", "#00E5FF", "#1F6BFF", "#A020FF", "#FF2BD6", "#FFFFFF" };

        readonly Workshop shop;
        readonly Vehicle vehicle;
        readonly string model;
        readonly TuneSet old;
        readonly VisualElement root, layer, tabs, list, buttons;
        readonly List<VisualElement> hidden = new List<VisualElement>();
        readonly Label price, balance;
        readonly Color? firstPaint, firstTrim;
        int page;

        public TuneSet Look { get; }

        public WorkshopScreen(Workshop shop, Vehicle vehicle, VisualElement root)
        {
            this.shop = shop;
            this.vehicle = vehicle;
            this.root = root;
            model = TuneSet.ModelOf(vehicle.gameObject);
            (firstPaint, firstTrim) = CustomLook.Colours(vehicle.gameObject);
            old = vehicle.GetComponent<CustomLook>().Look.Copy();
            Look = old.Copy();

            foreach (var e in root.Children())
            {
                if (e.style.display == DisplayStyle.None) continue;
                hidden.Add(e);
            }
            foreach (var e in hidden) e.style.visibility = Visibility.Hidden;

            layer = new VisualElement();
            layer.AddToClassList("layer");
            root.Add(layer);
            int finger = -1;
            layer.RegisterCallback<PointerDownEvent>(e =>
            {
                if (finger >= 0 || e.target != layer) return;
                finger = e.pointerId;
                layer.CapturePointer(finger);
            });
            layer.RegisterCallback<PointerMoveEvent>(e => { if (e.pointerId == finger) shop.Drag(e.deltaPosition); });
            void Let(int id)
            {
                if (id != finger || finger < 0) return;
                finger = -1;
                if (layer.HasPointerCapture(id)) layer.ReleasePointer(id);
            }
            layer.RegisterCallback<PointerUpEvent>(e => Let(e.pointerId));
            layer.RegisterCallback<PointerCancelEvent>(e => Let(e.pointerId));

            var panel = Hud.Box("workshop-panel", layer).Wear(Skin.Panel);
            panel.pickingMode = PickingMode.Position;                   // a tap beside a button does not turn the car
            var s = panel.style;
            s.position = Position.Absolute;
            s.left = s.top = s.bottom = 36;
            s.width = 700;
            Round(panel, 36);
            Pad(panel, 26, 32);
            var top = Row(panel);
            Hud.Words("WORKSHOP", "", top).style.fontSize = 52;
            balance = Hud.Words("", "", top);
            balance.style.fontSize = 32;
            balance.style.color = new Color(1, .77f, .24f);
            balance.AddToClassList("spoken");                           // this font has the rupee sign
            tabs = Row(panel);
            tabs.style.flexWrap = Wrap.Wrap;
            tabs.style.marginTop = 16;
            var scroll = new ScrollView { verticalScrollerVisibility = ScrollerVisibility.Hidden };
            scroll.style.flexGrow = 1;
            scroll.style.flexBasis = 0;
            scroll.style.marginTop = 18;
            panel.Add(scroll);
            list = scroll;
            price = Hud.Words("", "spoken", panel);
            price.style.fontSize = 34;
            price.style.marginTop = 10;
            price.style.marginBottom = 10;
            buttons = Row(panel);
            Show();
        }

        /// <summary>Takes the menu away and gives the game its buttons back.</summary>
        public void Remove()
        {
            layer.RemoveFromHierarchy();
            foreach (var e in hidden) e.style.visibility = StyleKeyword.Null;
        }

        void Cancel()
        {
            if (vehicle != null) CustomLook.Put(vehicle.gameObject, old);
            shop.Close();
        }

        void Take()
        {
            var game = Game.Instance;
            long cost = Look.PriceFrom(old);
            if (!Purse.Buy(game, cost, "Workshop")) return;
            TuneSet.Save(model, Look);
            CustomLook.Put(vehicle.gameObject, Look);
            var car = vehicle;
            shop.Close();
            game.Ding();
            if (Look.horn != old.horn) Horn.Blow(car);
            Hud.Now.Toast("Fresh from the workshop!");
        }

        void Change(Action change)
        {
            change();
            CustomLook.Put(vehicle.gameObject, Look);
            Show();
        }

        void Show()
        {
            tabs.Clear();
            for (int i = 0; i < Pages.Length; i++)
            {
                int to = i;
                var tab = Press(tabs, Pages[i], i == page, () =>
                {
                    page = to;
                    Show();
                });
                tab.style.width = Length.Percent(31.5f);
                tab.style.height = 66;
                tab.style.marginBottom = 10;
            }
            list.Clear();
            switch (page)
            {
                case 0: Colours(Paints, Look.paint, firstPaint, c => Look.paint = c); break;
                case 1: Names(TuneSet.Finishes, Look.finish, i => Look.finish = i); break;
                case 2:
                    if (firstTrim == null) Note("This one has no second colour.");
                    else Colours(Paints, Look.trim, firstTrim, c => Look.trim = c);
                    break;
                case 3:
                    Names(TuneSet.Wheels, Look.wheel, i => Look.wheel = i);
                    Note("Rim colour");
                    Colours(Paints, Look.rims, null, c => Look.rims = c);
                    break;
                case 4: Colours(Lights, Look.neon, null, c => Look.neon = c); break;
                case 5:
                    Names(TuneSet.Horns, Look.horn, i =>
                    {
                        Look.horn = i;
                        Horn.Blow(vehicle.gameObject, i);
                    });
                    break;
            }
            long cost = Look.PriceFrom(old), have = Purse.Balance(Game.Instance);
            balance.text = Purse.Price(have);
            bool enough = cost <= have, same = JsonUtility.ToJson(Look) == JsonUtility.ToJson(old);
            price.text = same ? "Tap to try. You pay only when you take it." : enough ? "Price  " + (cost == 0 ? "free" : Purse.Price(cost)) : "Price  " + Purse.Price(cost) + ". Not enough money";
            price.style.color = enough ? Color.white : new Color(1, .42f, .37f);
            buttons.Clear();
            Big(Press(buttons, same ? "Close" : "Cancel", false, Cancel));
            if (!same && enough) Big(Press(buttons, cost == 0 ? "Take it" : "Buy", true, Take));
        }

        static void Big(VisualElement b)
        {
            b.style.flexGrow = 1;
            b.style.flexBasis = 0;
            b.style.height = 92;
        }

        // ------------------------------------------------ pieces

        /// <summary>Round colours. The first one is how it came, with a line through it when that is nothing at all.</summary>
        void Colours(string[] all, string chosen, Color? stock, Action<string> set)
        {
            var box = Row(list);
            box.style.flexWrap = Wrap.Wrap;
            box.style.justifyContent = Justify.FlexStart;
            box.style.marginTop = 12;
            Swatch(box, stock ?? new Color(1, 1, 1, .1f), string.IsNullOrEmpty(chosen), "Stock", () => set(""));
            foreach (string c in all)
            {
                ColorUtility.TryParseHtmlString(c, out var color);
                Swatch(box, color, c == chosen, null, () => set(c));
            }
        }

        void Swatch(VisualElement parent, Color color, bool on, string words, Action pick)
        {
            var b = new Button(() => Change(pick));
            var s = b.style;
            s.width = s.height = 92;
            s.marginRight = 14;
            s.marginBottom = 14;
            s.alignItems = Align.Center;
            s.justifyContent = Justify.Center;
            s.backgroundColor = color;
            Round(b, 46);
            float wide = on ? 7 : 2;
            var edge = on ? new Color(1, .77f, .24f) : new Color(1, 1, 1, .35f);
            s.borderTopWidth = s.borderBottomWidth = s.borderLeftWidth = s.borderRightWidth = wide;
            s.borderTopColor = s.borderBottomColor = s.borderLeftColor = s.borderRightColor = edge;
            if (words != null)
            {
                var l = Hud.Words(words, "", b);
                l.style.fontSize = 24;
                l.style.color = color.grayscale > .55f && color.a > .5f ? Color.black : Color.white;
            }
            parent.Add(b);
        }

        void Names(string[] all, int chosen, Action<int> set)
        {
            var box = Row(list);
            box.style.flexWrap = Wrap.Wrap;
            for (int i = 0; i < all.Length; i++)
            {
                int to = i;
                var b = Press(box, all[i], i == chosen, () => Change(() => set(to)));
                b.style.width = Length.Percent(48.5f);
                b.style.height = 88;
                b.style.marginBottom = 14;
            }
        }

        void Note(string words)
        {
            var l = Hud.Words(words, "", list);
            l.style.fontSize = 34;
            l.style.marginTop = 12;
        }

        static Button Press(VisualElement parent, string words, bool main, Action press)
        {
            var b = new Button(press);
            b.AddToClassList("tab");
            if (main) b.AddToClassList("tab-on");
            b.style.flexGrow = 0;
            b.style.flexBasis = StyleKeyword.Auto;
            b.style.marginLeft = b.style.marginRight = 3;
            b.Wear(main ? Skin.Main : Skin.Tile);
            Hud.Words(words, "tab-words", b);
            parent.Add(b);
            return b;
        }

        static VisualElement Row(VisualElement parent)
        {
            var row = new VisualElement { pickingMode = PickingMode.Ignore };
            row.style.flexDirection = FlexDirection.Row;
            row.style.justifyContent = Justify.SpaceBetween;
            row.style.alignItems = Align.Center;
            row.style.flexShrink = 0;
            parent.Add(row);
            return row;
        }

        static void Round(VisualElement e, float r) => e.style.borderTopLeftRadius = e.style.borderTopRightRadius = e.style.borderBottomLeftRadius = e.style.borderBottomRightRadius = r;

        static void Pad(VisualElement e, float y, float x)
        {
            e.style.paddingTop = e.style.paddingBottom = y;
            e.style.paddingLeft = e.style.paddingRight = x;
        }
    }
}
