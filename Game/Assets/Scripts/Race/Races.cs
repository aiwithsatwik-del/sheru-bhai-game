using System.Collections.Generic;
using UnityEngine;

namespace SheruBhai
{
    /// <summary>
    /// Street races and drift contests against Tiger Bhai and Kaal Bhai. Talking to one of them opens the race card. The bet is a car
    /// or money: the winner takes the other one's car, for good, until it is won back. Only game money and game cars.
    /// </summary>
    public class Races : MonoBehaviour
    {
        const float DriftTime = 60, LeaveTime = 10;

        public static Races Now { get; private set; }

        public enum State { Free, Offer, Countdown, Race, Drift, Result }

        public Racer[] racers = new Racer[0];
        public Rect arena;                               // seen from above, x and z
        public Vector3 arenaStart, arenaSeat;            // where Sheru's car begins, and where the rival watches

        public State Is { get; private set; }

        // What the card says
        public Racer With { get; private set; }
        public bool ForDrift { get; private set; }
        public bool ForCars { get; private set; }
        public int Choice { get; private set; }

        RaceScreen screen;
        Game game;
        readonly Dictionary<Racer, GameObject> parked = new Dictionary<Racer, GameObject>();
        Vehicle mine;
        RaceCars.Entry myStake, hisStake;
        GameObject hisCar;
        RacePilot pilot;
        DriftMeter drift;
        float clock, outside, away, hisDrift, luck, myAlong, myAside, giveUpUntil;
        int counted;
        bool ahead, starting;
        GameObject taken;                                // the car that Sheru lost, until he has got out of it
        float takenAt;

        void Awake() => Now = this;

        void Start()
        {
            game = Game.Instance;
            RaceBook.Begin();
            RaceCars.Clear();
            RaceCars.Add(game.carPrefab, game.carName, RaceCars.Sheru);
            RaceCars.Add(game.whiteCarPrefab, Texts.Get("whitecar"), RaceCars.Sheru);
            RaceCars.Add(game.blueCarPrefab, Texts.Get("bluecar"), RaceCars.Sheru);
            foreach (var r in racers) RaceCars.Add(r.car, r.carName, r.id);
            foreach (var v in Vehicle.All.ToArray())                                // cars he lost earlier are not in front of the house any more
                if (RaceCars.Of(v) is RaceCars.Entry e && RaceCars.Owner(e) != RaceCars.Sheru) Destroy(v.gameObject);
            foreach (var r in racers)
            {
                Tint(r, r.person.gameObject);
                Park(r);
            }
            game.Quests.Started += QuestStarted;
            screen = new RaceScreen(this, game);
        }

        void OnDestroy()
        {
            if (game != null) game.Quests.Started -= QuestStarted;
            screen?.Dispose();
            if (Now == this) Now = null;
        }

        static void Tint(Racer r, GameObject who)
        {
            if (r.tint == Color.white) return;
            var block = new MaterialPropertyBlock();
            block.SetColor("_Tint", r.tint);
            foreach (var part in who.GetComponentsInChildren<Renderer>(true)) part.SetPropertyBlock(block);
        }

        /// <summary>Puts the car he can lose beside him.</summary>
        void Park(Racer r)
        {
            if (parked.TryGetValue(r, out var old) && old != null) Destroy(old);
            var e = RaceCars.StakeOf(r.id);
            if (e == null) return;
            var o = parked[r] = Instantiate(e.prefab, r.parkAt + Vector3.up * .1f, Quaternion.Euler(0, r.parkTurn, 0));
            o.GetComponent<Vehicle>().locked = true;
        }

        // ------------------------------------------------------------ the card

        /// <summary>The cars Sheru can take: what he drove last first, then the others he owns.</summary>
        public List<(string name, RaceCars.Entry entry, Vehicle here)> MyCars()
        {
            var list = new List<(string, RaceCars.Entry, Vehicle)>();
            var last = game.LastVehicle as Car;
            if (last != null && last.gameObject != taken && !last.locked)
            {
                var e = RaceCars.Of(last);
                list.Add((e != null ? e.name : "The car you drove last", e, last));
            }
            foreach (var e in RaceCars.OwnedBy(RaceCars.Sheru)) if (!list.Exists(c => c.Item2 == e)) list.Add((e.name, e, null));
            return list;
        }

        /// <summary>Why this bet cannot be for cars. Null means it can.</summary>
        public string NoCarBet()
        {
            if (With == null) return null;
            if (RaceCars.StakeOf(With.id) == null) return With.title + " has no car left to lose";
            var cars = MyCars();
            var e = cars.Count > 0 ? cars[Choice % cars.Count].entry : null;
            if (e == null || RaceCars.Owner(e) != RaceCars.Sheru) return "You cannot bet this car";
            return RaceCars.OwnedBy(RaceCars.Sheru).Count < 2 ? "This is your last car, so race for money" : null;
        }

        public void Offer(string id)
        {
            if (Is != State.Free && Is != State.Offer || game.player.Vehicle != null) return;
            With = System.Array.Find(racers, r => r.id == id);
            if (With == null) return;
            Choice = 0;
            ForDrift = false;
            ForCars = NoCarBet() == null;
            Is = State.Offer;
            screen.ShowCard();
        }

        public void Change(int line)
        {
            if (Is != State.Offer) return;
            if (line == 0) ForDrift = !ForDrift;
            else if (line == 1)
            {
                if (!ForCars && NoCarBet() is string why) Hud.Now.Toast(why);
                else ForCars = !ForCars;
            }
            else Choice = (Choice + 1) % Mathf.Max(1, MyCars().Count);
            if (ForCars && NoCarBet() != null) ForCars = false;
            screen.ShowCard();
        }

        public void Close()
        {
            if (Is != State.Offer) return;
            Is = State.Free;
            screen.HideCard();
        }

        // ------------------------------------------------------------ start

        public void Begin()
        {
            var cars = MyCars();
            if (Is != State.Offer || cars.Count == 0) return;
            var (_, entry, here) = cars[Choice % cars.Count];
            starting = true;
            game.Quests.Stop();
            starting = false;
            screen.HideCard();
            screen.Dark();

            var at = ForDrift ? arenaStart : RaceRoad.At(RaceRoad.Grid, -2.8f, out _);
            var way = Vector3.back;
            var player = game.player;
            mine = here != null ? here : game.Bring(entry.prefab);
            var turn = Quaternion.LookRotation(way);
            mine.PutAt(at + Vector3.up * .3f, turn);
            mine.Repair();
            if (mine is Car c && c.door != null) c.MoveDoor(0);
            player.Teleport(at + Vector3.up * .3f + turn * Vector3.right * 2, turn);
            player.Drive(mine);
            game.follow.Snap();

            myStake = ForCars ? entry : null;
            hisStake = ForCars ? RaceCars.StakeOf(With.id) : null;
            if (parked.TryGetValue(With, out var his) && his != null) his.SetActive(false);
            if (ForDrift)
            {
                drift = new DriftMeter(mine);
                hisDrift = 0;
                luck = Random.Range(.85f, 1.15f);
                With.person.transform.SetPositionAndRotation(arenaSeat, Quaternion.LookRotation(new Vector3(arena.center.x, arenaSeat.y, arena.center.y) - arenaSeat));
                if (With.person.clips != null) With.person.clips.Play(.1f, "idle_look_around", "idle", "breathing");
            }
            else
            {
                With.person.gameObject.SetActive(false);
                var prefab = (hisStake ?? RaceCars.StakeOf(With.id))?.prefab;
                var grid = RaceRoad.At(RaceRoad.Grid, 2.8f, out _);
                hisCar = Instantiate(prefab != null ? prefab : With.car, grid + Vector3.up * .3f, turn);
                var car = hisCar.GetComponent<Car>();
                car.locked = true;
                Seat(With, car);
                pilot = hisCar.AddComponent<RacePilot>();
                pilot.Begin(With.topSpeed, With.power, With.cornerSpeed);
                pilot.other = mine;
                Hold(car, true);
                myAlong = RaceRoad.Grid;
                ahead = true;
            }
            Hold(mine, true);
            Is = State.Countdown;
            clock = 3.6f;
            counted = 4;
            outside = away = 0;
        }

        /// <summary>He sits in the car and really drives it, with DriverFit like Sheru.</summary>
        static void Seat(Racer r, Car car)
        {
            if (r.body == null || car.seat == null) return;
            var o = Instantiate(r.body, car.seat);
            o.name = "Driver";
            o.transform.localPosition = Vector3.zero;
            o.transform.localRotation = Quaternion.identity;
            Tint(r, o);
            var clips = o.GetComponent<ClipPlayer>();
            if (clips != null) clips.Play(0, "car_drive", "idle");
            var fit = o.GetComponent<DriverFit>();
            if (fit != null) fit.Mount(car);
        }

        /// <summary>Keeps a car on its place until GO. It still stands on its springs.</summary>
        static void Hold(Vehicle v, bool on)
        {
            if (v == null) return;
            v.GetComponent<Rigidbody>().constraints = on ? RigidbodyConstraints.FreezePositionX | RigidbodyConstraints.FreezePositionZ | RigidbodyConstraints.FreezeRotationY : RigidbodyConstraints.None;
        }

        // ------------------------------------------------------------ while it runs

        void Update()
        {
            if (screen == null) return;
            if (Time.timeScale > 0) Step(Time.deltaTime);
            screen.Update();
        }

        void Step(float dt)
        {
            TakeAway();
            switch (Is)
            {
                case State.Offer:
                    if (game.player.Vehicle != null || Vector3.Distance(game.player.transform.position, With.person.transform.position) > 5) Close();
                    break;
                case State.Countdown:
                    clock -= dt;
                    if (StillThere(dt)) Count();
                    break;
                case State.Race:
                    clock += dt;
                    if (StillThere(dt)) Race(dt);
                    break;
                case State.Drift:
                    clock -= dt;
                    if (StillThere(dt)) Drift(dt);
                    break;
                case State.Result:
                    clock -= dt;
                    if (clock <= 0) Clean();
                    break;
            }
        }

        void Count()
        {
            int n = Mathf.CeilToInt(clock);
            if (n == counted) return;
            counted = n;
            if (n > 0)
            {
                if (n > 3) return;
                screen.Big(n.ToString(), ForDrift ? "Drift with the hand brake inside the yard" : With.laps == 1 ? "One lap" : With.laps + " laps", 1);
                game.Ding();
                return;
            }
            screen.Big("GO!", "", 1.2f);
            game.Ding();
            Hold(mine, false);
            if (hisCar != null) Hold(hisCar.GetComponent<Vehicle>(), false);
            if (pilot != null) pilot.go = true;
            Is = ForDrift ? State.Drift : State.Race;
            clock = ForDrift ? DriftTime : 0;
        }

        /// <summary>He has a moment to get back into the car before it counts as giving up.</summary>
        bool StillThere(float dt)
        {
            if (mine != null && game.player.Vehicle == mine)
            {
                away = 0;
                return true;
            }
            away += dt;
            screen.Hint = "Get back into your car!  " + Mathf.CeilToInt(LeaveTime - away);
            if (mine != null && away < LeaveTime) return true;
            End(false);
            return false;
        }

        void Race(float dt)
        {
            var here = mine.transform.position;
            bool on = RaceRoad.Follow(here, ref myAlong, out myAside);
            pilot.otherAlong = myAlong;
            pilot.otherAside = on ? myAside : 99;
            RaceRoad.At(myAlong, 0, out var way);
            bool wrong = on && mine.Speed > 4 && Vector3.Dot(mine.transform.forward, way) < -.4f;
            outside = on && !wrong ? 0 : outside + dt;
            // The first jump on the beach road shows its high side to somebody who comes this way
            bool wall = on && myAside < .5f && here.z > 70 && here.x > -230 && here.x < -122;
            if (away <= 0) screen.Hint = wrong ? "Wrong way!" : !on ? "Back to the road!" : wall ? "Keep right, ramp ahead!" : "";
            if (outside > 5)
            {
                outside = 0;
                screen.Dark();
                mine.PutAt(RaceRoad.At(myAlong, 2, out way) + Vector3.up * .3f, Quaternion.LookRotation(way));
                game.follow.Snap();
            }
            float goal = RaceRoad.Line + With.laps * RaceRoad.Length;
            bool first = myAlong >= pilot.Along;
            if (first != ahead)
            {
                ahead = first;
                if (!first && clock > 4) screen.Say(With.title, RaceBook.Shout(With.id, RaceBook.When.Passes));
            }
            int lap = Mathf.Clamp(1 + Mathf.FloorToInt((myAlong - RaceRoad.Line) / RaceRoad.Length), 1, With.laps);
            screen.Task(ahead ? "1st" : "2nd", (With.laps > 1 ? $"Lap {lap}/{With.laps}   " : "") + $"{Mathf.Max(0, Mathf.CeilToInt((goal - myAlong) / 10) * 10)} m to go", clock, false);
            if (myAlong >= goal) End(true);
            else if (pilot.Along >= goal) End(false);
        }

        void Drift(float dt)
        {
            var p = mine.transform.position;
            bool inside = arena.Contains(new Vector2(p.x, p.z));
            if (drift.Tick(inside, dt)) screen.Hint2("Crash! Those points are gone");
            if (away <= 0) screen.Hint = inside ? "" : "Drift inside the yard!";
            // He goes first in every moment, so Sheru always sees how many points he needs
            float share = Mathf.Clamp01(1 - clock / DriftTime);
            hisDrift = With.driftScore * luck * Mathf.Clamp01(share + .035f * Mathf.Sin(share * 40) * share * (1 - share) * 4);
            screen.Chain(drift.Chain, drift.Times, drift.Drifting);
            screen.Task($"You {drift.Total:N0}", $"{With.title} {hisDrift:N0}", Mathf.Max(0, clock), clock < 10);
            if (clock > 0) return;
            drift.Bank();
            End(drift.Safe >= hisDrift);
        }

        public void GiveUp()
        {
            if (Is != State.Race && Is != State.Drift && Is != State.Countdown) return;
            if (Time.unscaledTime > giveUpUntil)
            {
                giveUpUntil = Time.unscaledTime + 3;
                Hud.Now.Toast(ForCars ? "Press again to give up. You will lose your car!" : "Press again to give up");
                return;
            }
            giveUpUntil = 0;
            End(false);
        }

        void QuestStarted(Quest q)
        {
            if (starting) return;
            if (Is == State.Offer) Close();
            else if (Is != State.Free && Is != State.Result) End(false);
        }

        // ------------------------------------------------------------ the end

        void End(bool won)
        {
            if (Is == State.Result || Is == State.Free) return;
            Is = State.Result;
            clock = 5;
            Hold(mine, false);
            screen.Hint = "";
            screen.EndTask();
            string words;
            if (ForCars)
            {
                if (won)
                {
                    RaceCars.Give(hisStake, RaceCars.Sheru);
                    words = hisStake.name + " is yours! It is in your garage";
                }
                else
                {
                    RaceCars.Give(myStake, With.id);
                    words = $"{With.title} takes {myStake.name}. Win it back!";
                    if (mine != null)
                    {
                        taken = mine.gameObject;
                        mine.locked = true;
                        takenAt = 0;
                    }
                }
            }
            else if (won)
            {
                game.Earn(With.purse, "Race: won against " + With.title);
                words = Money.Change(With.purse);
            }
            else words = Money.Change(-game.Pay(With.purse, "Race: lost to " + With.title));
            if (won) game.world.Fireworks(8);
            screen.Big(won ? "YOU WIN!" : With.title.ToUpperInvariant() + " WINS", words, 5);
            screen.Say(With.title, RaceBook.Shout(With.id, !won ? RaceBook.When.Won : ForCars ? RaceBook.When.LostCar : RaceBook.When.LostMoney));
            if (pilot != null)
            {
                pilot.go = false;                        // he brakes behind the line
                pilot = null;
            }
        }

        void Clean()
        {
            Is = State.Free;
            if (hisCar != null) Destroy(hisCar);
            hisCar = null;
            drift = null;
            mine = null;
            var person = With.person;
            person.gameObject.SetActive(true);
            person.transform.SetPositionAndRotation(Beside(With), Quaternion.Euler(0, With.parkTurn, 0));
            if (person.clips != null) person.clips.Play(0, "idle", "breathing");
            Park(With);
            screen.Clear();
        }

        /// <summary>He stands at the driver's side of his car.</summary>
        public static Vector3 Beside(Racer r) => r.parkAt + Quaternion.Euler(0, r.parkTurn, 0) * new Vector3(2.4f, 0, .6f);

        /// <summary>The lost car brakes, Sheru gets out, and then it is gone.</summary>
        void TakeAway()
        {
            if (taken == null) return;
            var v = taken.GetComponent<Vehicle>();
            if (game.player.Vehicle == v)
            {
                var body = v.GetComponent<Rigidbody>();
                body.linearVelocity *= Mathf.Exp(-2.5f * Time.deltaTime);
                takenAt = Time.time + 3;
                if (Mathf.Abs(v.Speed) < 4) game.player.GetOff();
                return;
            }
            if (Time.time < takenAt) return;
            foreach (var other in Vehicle.All.ToArray())           // and every other one of the same kind that he called from the phone
                if (other != null && other != v && !other.locked && !other.Driven && RaceCars.Of(other) is RaceCars.Entry e && RaceCars.Owner(e) != RaceCars.Sheru) Destroy(other.gameObject);
            Destroy(taken);
            taken = null;
        }

        /// <summary>The rival's car while a race is on, for the small map.</summary>
        public Vector3? Rival => hisCar != null ? hisCar.transform.position : (Vector3?)null;
    }
}
