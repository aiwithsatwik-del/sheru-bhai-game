using UnityEngine;
using UnityEngine.UIElements;

namespace SheruBhai
{
    /// <summary>The screen of the auction: what is for sale, the price, Sheru's aura and his buttons. It hides the rest of the screen meanwhile.</summary>
    public class AuctionHud
    {
        readonly Auction auction;
        readonly Hud hud;
        VisualElement layer, card, bar, speech, top, bottom, pin, fade;
        Label title, about, worth, price, leader, next, bank, call, name, words, auraWords;
        RoundButton join, bid, pass, aura, skip;
        bool hiding;

        public AuctionHud(Auction owner, Hud screen)
        {
            auction = owner;
            hud = screen;
            hud.Built += Build;
            if (hud.Extra != null) Build(hud.Extra);
        }

        public void Dispose() => hud.Built -= Build;

        void Build(VisualElement extra)
        {
            layer = Hud.Box("layer auction", extra);
            var sheet = Resources.Load<StyleSheet>("Auction/Auction");
            if (sheet != null) layer.styleSheets.Add(sheet);
            fade = Hud.Box("fade", layer);
            top = Hud.Box("bars-top", layer);
            bottom = Hud.Box("bars-bottom", layer);

            card = Hud.Box("lot", layer).Wear(Skin.Panel);
            title = Hud.Words("", "lot-title", card);
            about = Hud.Words("", "lot-about", card);
            worth = Hud.Words("", "lot-worth spoken", card);
            price = Hud.Words("", "lot-price spoken", card);
            leader = Hud.Words("", "lot-leader", card);

            call = Hud.Words("", "call", layer);
            var purse = Hud.Box("purse", layer).Wear(Skin.Panel);
            bank = Hud.Words("", "purse-bank spoken", purse);
            next = Hud.Words("", "purse-next spoken", purse);
            auraWords = Hud.Words("", "purse-aura", purse);
            bar = Hud.Box("aura-fill", Hud.Box("aura-bar", purse));

            speech = Hud.Box("said", layer).Wear(Skin.Panel);
            name = Hud.Words("", "speech-name", speech);
            words = Hud.Words("", "speech-text spoken", speech);

            layer.Add(join = new RoundButton("auction", "AUCTION", GameInput.PressUse).At(-160, 348, 150).Key("F"));
            layer.Add(bid = new RoundButton("auction_bid", "BID", GameInput.PressUse).At(-163, 640, 190).Key("F"));
            layer.Add(aura = new RoundButton("auction_aura", "AURA", GameInput.PressRoar).At(-385, 640, 170).Key("R"));
            layer.Add(pass = new RoundButton("auction_pass", "PASS", GameInput.PressDodge).At(-163, 850, 140).Key("X"));
            layer.Add(skip = new RoundButton("auction_skip", "SKIP", auction.PressSkip).At(-105, 98, 120).Key("SPACE"));

            pin = Hud.Box("auction-pin", hud.MapSheet);
            var at = hud.MapPoint(auction.door.position);
            pin.style.left = at.x - 9;
            pin.style.top = at.y - 9;
            if (sheet != null) pin.styleSheets.Add(sheet);
            Refresh();
        }

        static void Show(VisualElement e, bool on)
        {
            var want = on ? DisplayStyle.Flex : DisplayStyle.None;
            if (e.style.display != want) e.style.display = want;
        }

        static void Write(Label l, string text)
        {
            if (l.text != text) l.text = text;
        }

        public void Refresh()
        {
            if (layer == null) return;
            var a = auction;
            if (a.Running || hiding) HideOthers(a.Running);
            Show(join, a.CanJoin);
            Show(skip, a.InScene);
            Show(bid, a.Bidding);
            Show(pass, a.Bidding && !a.Leads);
            Show(aura, a.Bidding && !a.Leads && a.Aura >= 1);
            bid.style.opacity = a.Leads ? .35f : 1;
            top.EnableInClassList("in", a.InScene);
            bottom.EnableInClassList("in", a.InScene);
            fade.style.opacity = a.Running ? 1 - a.film.Fade : 0;
            call.EnableInClassList("huge", a.Huge);
            Show(card, a.Lot != null && !a.film.Aura);                      // nothing is in the way of his big moment
            Show(bar.parent.parent, a.Bidding);
            Show(speech, a.Line != "");
            Write(name, a.Speaker);
            Write(words, a.Line);
            Write(call, a.Call);
            if (a.Lot == null) return;
            Write(title, $"{a.Lot.name}  ({a.Number} of {a.Count})");
            Write(about, a.Lot.about);
            Write(worth, "Worth about " + Money.Short(a.Lot.worth));
            Write(price, a.Price == 0 ? "No bid yet" : Money.Short(a.Price));
            Write(leader, a.Leader);
            leader.EnableInClassList("his", a.Leads);
            Write(bank, "Bank " + Money.Short(Game.Instance.Rupees));
            Write(next, a.Leads ? "You have the highest bid" : Game.Instance.Rupees < a.Next ? "Not enough rupees" : "Your next bid " + Money.Short(a.Next));
            Write(auraWords, a.Aura >= 1 ? "AURA FULL" : "AURA  (wait for GOING TWICE)");
            bar.style.width = Length.Percent(Mathf.Round(a.Aura * 100));
        }

        /// <summary>Hidden by visibility, because the game itself switches "display" of these parts.</summary>
        void HideOthers(bool on)
        {
            hiding = on;
            var extra = layer.parent;
            foreach (var e in extra.Children()) if (e != layer) See(e, !on);
            foreach (var e in extra.parent.Children()) if (e != extra) See(e, !on);
        }

        static void See(VisualElement e, bool on) => e.style.visibility = on ? StyleKeyword.Null : new StyleEnum<Visibility>(Visibility.Hidden);
    }
}
