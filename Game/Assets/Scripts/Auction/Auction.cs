using System.Collections;
using System.Collections.Generic;
using System.Linq;
using SheruBhai.Tuning;
using UnityEngine;

namespace SheruBhai
{
    /// <summary>
    /// The auction house beside the café. Sheru walks to the gold ring at its door and joins. Four things are sold, against three rich rivals.
    /// Waiting calmly until the auctioneer calls "twice" fills his aura, and a full aura allows one bid that is far too high.
    /// This file has the rules. AuctionFilm.cs plays the films, AuctionHud.cs the screen and AuctionBook.cs the things and lines.
    /// </summary>
    public class Auction : MonoBehaviour
    {
        [System.Serializable]
        public class Person
        {
            public string id, title;
            public bool lovesCars;
            public Color tint = Color.white;
            public Transform root;
            public ClipPlayer clips;
            public Face face;
            [System.NonSerialized] public string rest;      // the loop he goes back to
        }

        public AuctionFilm film;
        public Transform table, door, marker, people;
        public Transform[] parking;
        public GameObject[] shown, owned;            // the antiques on the table, and in the row of things he has won. Names are ids.
        public Person host;
        public Person[] rivals, crowd;

        const int Selling = 4;
        const float JoinReach = 1.7f, OnceAfter = 3.2f, TwiceAfter = 5.4f, SoldAfter = 7.6f, AuraBid = 10;

        // What the screen shows
        public bool Running { get; private set; }
        public bool CanJoin { get; private set; }
        public bool Bidding { get; private set; }
        public bool InScene { get; private set; }
        public AuctionLot Lot { get; private set; }
        public int Number { get; private set; }
        public int Count { get; private set; }
        public long Price { get; private set; }
        public string Leader { get; private set; } = "";
        public bool Leads { get; private set; }
        public float Aura { get; private set; } = .5f;
        public string Call { get; private set; } = "";
        public bool Huge { get; private set; }
        public string Speaker { get; private set; } = "";
        public string Line { get; private set; } = "";
        public long Next => Price == 0 ? AuctionBook.Clean(Lot.worth * .4) : Price + AuctionBook.StepFor(Price);

        readonly HashSet<string> won = new HashSet<string>();
        Game game;
        Player player;
        Face sheru;
        AuctionHud screen;
        System.Func<bool> otherRest;
        GameObject car;                              // the one on the table
        bool bid, pass, aura, skip, parked, told;
        float lineUntil, hugeUntil, voiceUntil;
        Face speaking;

        void Start()
        {
            game = Game.Instance;
            player = game.player;
            sheru = player.GetComponentInChildren<Face>(true);
            foreach (var id in PlayerPrefs.GetString("auction_won", "").Split(',')) if (id != "") won.Add(id);
            foreach (var p in rivals) Tint(p);
            film.Setup(this);
            foreach (var o in shown) o.SetActive(false);
            ShowOwned();
            screen = new AuctionHud(this, Hud.Now);
            // Sitting and sleeping use the same hook, so both are asked
            otherRest = player.Rest;
            player.Rest = Rest;
        }

        public IEnumerable<Person> Everybody => rivals.Concat(crowd).Append(host);

        void OnDestroy()
        {
            screen?.Dispose();
            if (player != null && player.Rest == Rest) player.Rest = otherRest;
        }

        static void Tint(Person p)
        {
            var block = new MaterialPropertyBlock();
            block.SetColor("_Tint", p.tint);
            foreach (var r in p.root.GetComponentsInChildren<Renderer>(true)) r.SetPropertyBlock(block);
        }

        /// <summary>The player asks this each frame while he is on foot, before he uses the buttons himself.</summary>
        bool Rest()
        {
            if (Running)
            {
                bid |= GameInput.TakeUse();
                pass |= GameInput.TakeDodge();
                aura |= GameInput.TakeRoar();
                skip |= GameInput.TakeJump() && InScene;
                return true;
            }
            if (otherRest != null && otherRest())
            {
                CanJoin = false;
                return true;
            }
            var away = player.transform.position - door.position;
            away.y = 0;
            CanJoin = away.magnitude < JoinReach && game.Quests.Now == null && player.Fight.Target == null && !player.Fight.Dizzy && player.OnGround
                && Vehicle.Closest(player.transform.position, 3.2f + player.Size) == null;
            if (!CanJoin || !GameInput.TakeUse()) return false;
            CanJoin = false;
            if (Lots().Count == 0)
            {
                Hud.Now.Toast("Sheru already owns everything here");
                return false;
            }
            StartCoroutine(Show());
            return true;
        }

        List<AuctionLot> Lots()
        {
            var left = AuctionBook.Lots.Where(l => !won.Contains(l.id) && (l.IsCar ? Prefab(l) != null : shown.Any(s => s.name == l.id))).ToList();
            // Antiques and cars take turns, and the most precious one comes last
            var cars = left.Where(l => l.IsCar).OrderBy(_ => Random.value).Take(Selling / 2).ToList();
            var things = left.Where(l => !l.IsCar).OrderBy(_ => Random.value).Take(Selling - cars.Count).ToList();
            if (cars.Count + things.Count < Selling) cars = left.Where(l => l.IsCar).Take(Selling - things.Count).ToList();
            return cars.Concat(things).OrderBy(l => l.worth).ToList();
        }

        GameObject Prefab(AuctionLot l) => new[] { game.whiteCarPrefab, game.blueCarPrefab }.FirstOrDefault(p => p != null && p.name == l.car);

        void Update()
        {
            if (game == null) return;
            float away = Vector3.Distance(player.transform.position, transform.position);
            bool near = away < 45;
            if (people.gameObject.activeSelf != near) people.gameObject.SetActive(near);
            if (!parked && away < 90)
            {
                parked = true;                        // his cars from before only take memory when he comes here
                foreach (var l in AuctionBook.Lots) if (l.IsCar && won.Contains(l.id)) Park(l, MakeCar(l));
            }
            if (!told && away < 32 && !Running && player.Vehicle == null)
            {
                told = true;
                Hud.Now.Toast("Auction: walk to the gold ring");
            }
            marker.gameObject.SetActive(!Running && near);
            marker.Rotate(0, 40 * Time.deltaTime, 0, Space.World);
            if (Line != "" && Clock > lineUntil) Speaker = Line = "";
            if (Huge && Clock > hugeUntil)
            {
                Huge = false;
                Call = "";
            }
            if (Running) Clock += Step;
            screen.Refresh();
        }

        /// <summary>A recorded voice is speaking, so the music steps back.</summary>
        public bool Voice => Clock < voiceUntil;

        /// <summary>Seconds of the show. It goes on in slow motion, and stops while the phone is open.</summary>
        public float Clock { get; private set; }
        public static float Step => Time.timeScale <= 0 ? 0 : Time.captureFramerate > 0 ? 1f / Time.captureFramerate : Mathf.Min(Time.unscaledDeltaTime, .1f);

        public void PressSkip() => skip = true;
        public bool SkipAsked => skip;

        // ------------------------------------------------------------ what the films ask for

        IEnumerator Film(string name)
        {
            InScene = true;
            skip = false;
            screen.Refresh();                                                // now, or the walking buttons are there for one more picture
            yield return film.Play(name);
            Call = "";
            Huge = false;
            InScene = false;
        }

        /// <summary>Somebody says a line of the book. Nobody means Sheru.</summary>
        public void Tell(Person p, string key)
        {
            var b = AuctionBook.Find(key);
            if (p == null) SheruSays(key == "Aura" ? Pick(AuctionBook.Aura) : key == "Won" ? Pick(AuctionBook.Won) : b);
            else Say(p, key == "$bid" ? AuctionBook.Rivals[p.id][0] : key == "$win" ? AuctionBook.Rivals[p.id][2] : b);
        }

        static AuctionBook.Said Pick(AuctionBook.Said[] all) => all[Random.Range(0, all.Length)];

        /// <summary>The number of the big bid, over the whole screen.</summary>
        public void ShowBid()
        {
            Call = Money.Short(Price);
            Huge = true;
            hugeUntil = Clock + 1.7f;
        }

        public void ShowSold() => Call = "SOLD TO " + (Leads ? "SHERU BHAI" : Leader.ToUpperInvariant());

        public void Hush()
        {
            Speaker = Line = "";
            voiceUntil = 0;
            if (speaking != null) speaking.Quiet();
        }

        void Say(Person p, AuctionBook.Said said) => Say(p.title, p.face, said);
        void SheruSays(AuctionBook.Said said) => Say("Sheru Bhai", sheru, said);

        void Say(string who, Face face, AuctionBook.Said said)
        {
            if (said == null) return;
            Speaker = who;
            Line = said.text;
            var voice = Resources.Load<AudioClip>("Voices/" + said.id);
            if (voice != null) AuctionFilm.Heard?.Invoke(said.id, 1, 0);
            if (speaking != null && speaking != face) speaking.Quiet();
            speaking = face;
            float seconds = face.Say(said.text, voice, 16);
            voiceUntil = voice != null ? Clock + seconds : 0;
            lineUntil = Clock + .3f + Mathf.Max(seconds, 1 + said.text.Length * .045f);
        }

        // ------------------------------------------------------------ the show

        IEnumerator Show()
        {
            Running = true;
            bid = pass = aura = skip = false;
            var lots = Lots();
            Count = lots.Count;
            film.Open();
            yield return Film("arrive");
            for (Number = 1; Number <= Count; Number++)
            {
                Lot = lots[Number - 1];
                Price = 0;
                Leader = Call = "";
                Leads = false;
                yield return Present();
                yield return Sell();
                PutAway();
            }
            Lot = null;
            yield return Film("leave");
            Finish();
        }

        /// <summary>All films in a row, for AuctionTest. Nothing is bought and nothing is saved.</summary>
        internal IEnumerator Demo()
        {
            Running = true;
            CanJoin = false;
            Count = 2;
            film.Open();
            yield return Film("arrive");
            Number = 1;
            Lot = AuctionBook.Lots.First(l => l.id == "solid_gold");
            yield return Present();
            Bidding = true;
            film.Cover();
            yield return Wait(3.2f);
            yield return Raise(rivals[0]);
            yield return Raise(null);
            yield return Raise(rivals[1]);
            Aura = 1;
            Price = Lot.worth * (long)AuraBid;
            Leader = "Sheru Bhai";
            Leads = true;
            Bidding = false;
            yield return Film("aura");
            film.SaidIt = true;
            yield return Film("win");
            PutAway();
            Number = 2;
            Lot = AuctionBook.Lots.First(l => l.id == "gramophone");
            Price = 0;
            Leader = "";
            Leads = false;
            yield return Present();
            Bidding = true;
            film.Cover();
            yield return Wait(1.5f);
            yield return Raise(rivals[2]);
            Bidding = false;
            yield return Lose(rivals[2]);
            PutAway();
            Lot = null;
            yield return Film("leave");
            Finish();
        }

        IEnumerator Raise(Person who)
        {
            Price = Next;
            Leads = who == null;
            Leader = who == null ? "Sheru Bhai" : who.title;
            film.Bidder = who;
            film.Cut(who == null ? "sheru_bid" : "rival_bid");
            yield return Wait(2.6f);
        }

        IEnumerator Wait(float seconds)
        {
            for (float t = 0; t < seconds; t += Step) yield return null;
        }

        void Finish()
        {
            Running = InScene = Bidding = Huge = false;
            player.PhoneOut = false;
            Lot = null;
            Call = Speaker = Line = "";
            film.Close();
            player.Teleport(door.position, door.rotation * Quaternion.Euler(0, 180, 0));
            player.clips.Play(.01f, "idle", "breathing");
            GameInput.Clear();
            game.follow.Snap();
        }

        /// <summary>The curtain opens, and there it is.</summary>
        IEnumerator Present()
        {
            table.localRotation = Quaternion.Euler(0, Lot.IsCar ? -24 : 0, 0);
            if (Lot.IsCar)
            {
                car = MakeCar(Lot);
                car.transform.SetParent(table, true);
                car.transform.SetLocalPositionAndRotation(Vector3.up * .07f, Quaternion.identity);
            }
            else foreach (var o in shown) o.SetActive(o.name == Lot.id);
            film.Lover = rivals.Where(r => r.lovesCars == Lot.IsCar).OrderBy(_ => Random.value).FirstOrDefault() ?? rivals[0];
            StartCoroutine(Spin(Lot));
            yield return Film(Lot.IsCar ? "present_car" : "present_thing");
        }

        IEnumerator Spin(AuctionLot lot)
        {
            while (Running && Lot == lot)
            {
                table.Rotate(0, 6 * Step, 0);
                yield return null;
            }
        }

        /// <summary>One thing, from the first bid to the hammer.</summary>
        IEnumerator Sell()
        {
            // Everybody has a most he will pay, so waiting is a real risk and Sheru can always win if he wants to
            var most = rivals.ToDictionary(r => r, r => Lot.worth * Random.Range(.7f, 1.6f) * (r.lovesCars == Lot.IsCar ? 1.25f : 1));
            Person leader = null;
            float quiet = 0, rivalIn = Random.Range(1f, 2.2f);
            int called = 0;
            bool out_ = false;
            Bidding = true;
            film.Cover();
            bid = pass = aura = false;
            while (true)
            {
                yield return null;
                float dt = Step;
                quiet += dt;
                rivalIn -= dt;
                if (aura && Aura >= 1 && !Leads && game.Rupees >= Next)
                {
                    Aura = 0;
                    Price = System.Math.Min(game.Rupees, System.Math.Max(Lot.worth, Next) * (long)AuraBid);
                    Leader = "Sheru Bhai";
                    Leads = true;
                    Bidding = false;
                    yield return Film("aura");
                    yield return Win(true);
                    yield break;
                }
                if (bid && !Leads)
                {
                    if (game.Rupees >= Next)
                    {
                        out_ = false;
                        Aura = Mathf.Min(1, Aura + (called == 2 ? .5f : called == 1 ? .25f : .08f));
                        Price = Next;
                        Leader = "Sheru Bhai";
                        Leads = true;
                        leader = null;
                        quiet = called = 0;
                        Call = "";
                        rivalIn = Random.Range(1.2f, 6.2f);
                        film.Cut("sheru_bid");
                        game.Ding();
                    }
                }
                if (pass && !Leads) out_ = true;
                bid = pass = aura = false;
                if (rivalIn <= 0)
                {
                    rivalIn = float.MaxValue;
                    var ready = rivals.Where(r => r != leader && most[r] >= Next).ToArray();
                    if (ready.Length > 0)
                    {
                        leader = ready[Random.Range(0, ready.Length)];
                        Price = Next;
                        Leader = leader.title;
                        Leads = false;
                        quiet = called = 0;
                        Call = "";
                        film.Bidder = leader;
                        film.Cut("rival_bid");
                        game.Ding();
                        // Sometimes they push each other up. Otherwise they wait for him.
                        if (Random.value < .4f || out_) rivalIn = Random.Range(1.6f, 3f);
                    }
                    else if (Leads)
                    {
                        var tired = rivals[Random.Range(0, rivals.Length)];
                        Say(tired, AuctionBook.Rivals[tired.id][1]);
                    }
                }
                if (out_ && leader != null) quiet += dt;                         // without him it goes twice as fast
                int now = quiet > TwiceAfter ? 2 : quiet > OnceAfter ? 1 : 0;
                if (now > called)
                {
                    called = now;
                    Call = now == 1 ? "GOING ONCE" : "GOING TWICE";
                    Say(host, now == 1 ? AuctionBook.Once : AuctionBook.Twice);
                    host.clips.Restart(.2f, "auction_host_point", "idle");
                }
                if (quiet > SoldAfter) break;
            }
            Bidding = false;
            if (Leads) yield return Win(false);
            else yield return Lose(leader);
        }

        IEnumerator Win(bool withAura)
        {
            Buy();
            film.SaidIt = withAura;
            if (withAura) game.world.Fireworks(6);
            yield return Film("win");
        }

        IEnumerator Lose(Person winner)
        {
            film.Bidder = winner;
            yield return Film(winner == null ? "nobid" : "lose");
        }

        /// <summary>The money goes, and the thing is his from now on, also after the game is closed.</summary>
        void Buy()
        {
            game.Pay(Price, "Auction: " + Lot.name);
            won.Add(Lot.id);
            PlayerPrefs.SetString("auction_won", string.Join(",", won));
            PlayerPrefs.Save();
        }

        void PutAway()
        {
            foreach (var o in shown) o.SetActive(false);
            if (car != null)
            {
                if (won.Contains(Lot.id)) Park(Lot, car);
                else Destroy(car);
                car = null;
            }
            ShowOwned();
        }

        void ShowOwned()
        {
            foreach (var o in owned) o.SetActive(won.Contains(o.name));
        }

        // ------------------------------------------------------------ cars

        GameObject MakeCar(AuctionLot l)
        {
            var o = Instantiate(Prefab(l), table.position, table.rotation);
            var body = o.GetComponent<Rigidbody>();
            body.isKinematic = true;
            body.interpolation = RigidbodyInterpolation.None;
            o.GetComponent<Vehicle>().enabled = false;                          // only to look at, until it is his
            o.name = l.name;                                                    // the workshop keeps a look for each name
            var changed = TuneSet.Of(l.name);
            CustomLook.Put(o, changed.Stock ? l.look : changed);
            return o;
        }

        void Park(AuctionLot l, GameObject o)
        {
            int place = AuctionBook.Lots.Where(x => x.IsCar).ToList().IndexOf(l) % parking.Length;
            o.transform.SetParent(null, true);
            var body = o.GetComponent<Rigidbody>();
            var v = o.GetComponent<Vehicle>();
            o.transform.SetPositionAndRotation(parking[place].position, parking[place].rotation);
            body.isKinematic = false;
            body.interpolation = RigidbodyInterpolation.Interpolate;
            v.enabled = true;
            v.PutAt(parking[place].position, parking[place].rotation);
        }
    }
}
