using System.Collections.Generic;
using UnityEngine;

namespace SheruBhai
{
    [RequireComponent(typeof(Player))]
    public sealed class Resting : MonoBehaviour
    {
        enum Phase { Free, Walk, Turn, Step, Down, EnterTable, Sit, ExitTable, Up, Return }
        public static Resting Now { get; private set; }
        public List<Seat> seats = new List<Seat>();
        public Seat At => phase == Phase.Sit ? target : null;
        public Seat Offer { get; private set; }
        public bool OrderActive { get; set; }
        public bool Busy => phase != Phase.Free;
        public string Route { get; private set; }
        public Vector3 Approach { get; private set; }

        readonly Dictionary<Vector2Int, List<Seat>> cells = new Dictionary<Vector2Int, List<Seat>>();
        readonly Collider[] overlaps = new Collider[32];
        readonly RaycastHit[] hits = new RaycastHit[32];
        readonly RestScreen screen = new RestScreen();
        Player player;
        CharacterController body;
        RestFit fit;
        Hud hud;
        Seat target;
        Phase phase;
        Vector3 origin, stand;
        Quaternion turnFrom, entry;
        Vector3 pivot, finish;
        bool AtTable => Route == "side" || Route == "gap";
        static readonly string[] SideNames = { "cafe_booth_", "cafe_chair_", "cafe_stool_", "cafe_terrace_",
            "cafe_umbrella_", "garage_stool_", "kitchen_stool_", "house_dining_", "house_desk" };
        float timer, nextScan, health, idle, action;
#if UNITY_EDITOR
        readonly HashSet<Seat> warned = new HashSet<Seat>();
#endif
        static Vector2Int Cell(Vector3 p) => new Vector2Int(Mathf.FloorToInt(p.x / 8), Mathf.FloorToInt(p.z / 8));

        void Index(Seat s)
        {
            var cell = Cell(s.at);
            if (!cells.TryGetValue(cell, out var list)) cells.Add(cell, list = new List<Seat>());
            list.Add(s);
        }

        public void Add(Seat s)
        {
            if (s == null || seats.Contains(s)) return;
            seats.Add(s);
            if (player != null) Index(s);
        }

        public void Remove(Seat s)
        {
            if (s == null || !seats.Remove(s)) return;
            if (cells.TryGetValue(Cell(s.at), out var list)) list.Remove(s);
            if (target == s) Leave();
            if (Offer == s) Offer = null;
        }

        void Start()
        {
            Now = this;
            player = GetComponent<Player>();
            body = GetComponent<CharacterController>();
            fit = player.model.GetComponent<RestFit>();
            foreach (var s in seats) Index(s);
            player.Rest = Tick;
            player.Moved += Moved;
            hud = Hud.Now;
            hud.Built += screen.Build;
            if (hud.Extra != null) screen.Build(hud.Extra);
        }

        void OnDestroy()
        {
            if (Now == this) Now = null;
            if (player != null)
            {
                player.Rest = null;
                player.Moved -= Moved;
            }
            if (hud != null) hud.Built -= screen.Build;
        }

        void Moved()
        {
            if (Busy) Leave(true);
            Offer = null;
            nextScan = 0;
        }

        public bool Do(string clip, float seconds)
        {
            if (At == null || action > 0 || seconds <= 0 ||
                (player.clips.Playing != "sit_idle" && player.clips.Playing != "sit_relaxed") ||
                !player.clips.Restart(.25f, clip)) return false;
            action = seconds;
            idle = 0;
            return true;
        }

        bool Clear(Vector3 place, float radius = .24f)
        {
            int n = Physics.OverlapCapsuleNonAlloc(place + Vector3.up*.35f, place + Vector3.up*1.5f,
                radius, overlaps, ~0, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < n; i++) if (!overlaps[i].transform.IsChildOf(transform)) return false;
            return n < overlaps.Length;
        }

        bool Visible(Vector3 a, Vector3 b, float height = 1)
        {
            Vector3 line = b-a;
            int n = Physics.RaycastNonAlloc(a + Vector3.up*height, line.normalized, hits, line.magnitude, ~0, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < n; i++) if (!hits[i].transform.IsChildOf(transform)) return false;
            return n < hits.Length;
        }

        bool TableWay(Seat s)
        {
            bool bench = s.name.StartsWith("cafe_bench_");
            bool booth = s.name.StartsWith("cafe_booth_");
            if (!bench && !System.Array.Exists(SideNames, prefix => s.name.StartsWith(prefix))) return false;
            var right = s.Facing * Vector3.right;
            float near = Vector3.Dot(transform.position-s.Ground,right) > 0 ? 1 : -1;
            int end = bench ? 12 : booth ? 16 : 7;
            for (int i = bench ? 1 : 5; i <= end; i++)
            {
                float distance = (bench ? i : i == 5 ? 6 : i == 6 ? 5 : i)*.1f;
                for (int j=0; j<2; j++)
                {
                    Vector3 side = right * (j == 0 ? near : -near);
                    Vector3 place = s.Ground + distance*side + (bench ? s.Forward*.75f : Vector3.zero);
                    if (!Clear(place) || !Visible(transform.position,place) || !Visible(place,s.Ground,1.5f)) continue;
                    Approach = Aisle(place,s);
                    Route = bench ? "gap" : "side";
                    entry = bench ? s.Facing : Quaternion.LookRotation(side);
                    pivot = s.Ground + side*(bench ? Mathf.Min(distance,.45f) : booth ? Mathf.Max(0,distance-.24f-.30f) : 0);
                    stand = bench ? s.Ground + side*distance + s.Forward*.48f : pivot + side*.48f;
                    finish = pivot + s.Forward*.48f;
                    return true;
                }
            }
            return false;
        }

        // The standing controller has a wider skin than the access probe.
        // At a narrow counter, walk to a clear point on the aisle side of the
        // gap. Step the last few centimetres with the controller disabled.
        Vector3 Aisle(Vector3 gap, Seat seat)
        {
            float radius = body.radius + body.skinWidth;
            if (Clear(gap,radius)) return gap;
            Vector3 current = new Vector3(transform.position.x, seat.floor, transform.position.z);
            if ((current-gap).sqrMagnitude < .85f*.85f && Mathf.Abs(transform.position.y-seat.floor) < .12f &&
                Visible(current,gap)) return current;
            for (int ring = 1; ring <= 10; ring++)
            {
                for (int j = 0; j < 24; j++)
                {
                    var p = gap + Quaternion.Euler(0, j*15, 0)*(-seat.Forward)*(ring*.1f);
                    if ((p-seat.Ground).sqrMagnitude > 2.56f || !Clear(p,radius)) continue;
                    if (Visible(transform.position,p) && Visible(p,gap)) return p;
                }
            }
            return gap;
        }

        bool FindWay(Seat seat)
        {
            entry = seat.Facing;
            pivot = seat.Ground;
            Vector3 s = seat.Ground;
            stand = s + seat.Forward*.48f;
            Approach = s + seat.Forward*.75f;
            Route = "front";
            if (Clear(Approach) && Visible(transform.position, Approach) && Visible(Approach,s,1.5f)) return true;
            if (TableWay(seat)) return true;
            Route = "step";
            float best = float.PositiveInfinity;
            for (int ring = 5; ring <= 16; ring++)
            {
                for (int angle = 0; angle < 360; angle += 15)
                {
                    Vector3 p = s + Quaternion.Euler(0, angle, 0)*seat.Forward*(ring*.1f);
                    float distance = (transform.position-p).sqrMagnitude;
                    if (distance >= best || !Clear(p) || !Visible(transform.position, p) || !Visible(p, s)) continue;
                    best = distance;
                    Approach = p;
                }
            }
            if (!Clear(stand)) stand = s + seat.Forward*.30f;
            if (!float.IsInfinity(best)) return true;
#if UNITY_EDITOR
            if (warned.Add(seat)) Debug.LogWarning("No clear route from here to " + seat.name);
#endif
            return false;
        }

        Seat Find()
        {
            var cell = Cell(transform.position);
            float score = float.NegativeInfinity;
            Seat best = null;
            for (int x = -1; x <= 1; x++)
            for (int z = -1; z <= 1; z++)
            {
                if (!cells.TryGetValue(cell + new Vector2Int(x,z), out var list)) continue;
                foreach (var s in list)
                {
                    Vector3 offset = s.at-transform.position;
                    if (s.Occupied || Mathf.Abs(offset.y-.5f) > .6f) continue;
                    offset.y = 0;
                    if (offset.sqrMagnitude > 2.25f || !Visible(transform.position, s.Ground, 1.5f)) continue;
                    float rank = Vector3.Dot(transform.forward,offset.normalized) - offset.magnitude*.1f;
                    if (rank <= score) continue;
                    best = s;
                    score = rank;
                }
            }
            return best != null && FindWay(best) ? best : null;
        }

        void Set(Phase next)
        {
            phase = next;
            timer = 0;
            origin = transform.position;
            turnFrom = transform.rotation;
        }

        bool Threat()
        {
            foreach (var f in Fighter.All)
                if (f != null && !f.Beaten && (f.transform.position-transform.position).sqrMagnitude < 16) return true;
            return false;
        }

        void Sit()
        {
            player.clips.Play(.4f, target.type == "throne" ? "throne_idle" : "sit_idle");
            Set(Phase.Sit);
        }

        void Rise()
        {
            fit.transition = true;
            player.clips.Restart(.28f, "sit_get_up");
            Set(Phase.Up);
        }

        void Shift(bool leaving)
        {
            string clip = Route == "gap" ? "seat_slide" : "seat_turn";
            player.clips.Restart(.1f, clip);
            player.clips.SetSpeed(0);
            fit.slide = Route == "gap";
            Set(leaving ? Phase.ExitTable : Phase.EnterTable);
        }

        void ShiftFrame()
        {
            bool leaving = phase == Phase.ExitTable;
            bool gap = Route == "gap";
            float duration = gap ? .6f : .8f;
            float frame = Mathf.Min(timer, duration)*30;
            float w = Mathf.SmoothStep(0,1,Mathf.InverseLerp(4, gap ? 14 : 20, frame));
            if (leaving) w = 1-w;
            // Sample the same foot lift in reverse on exit. Stop short of
            // the wrap on imported looping tracks.
            player.clips.SkipTo(gap ? "seat_slide" : "seat_turn", Mathf.Clamp(leaving ? duration-timer : timer, 0, duration-.001f));
            Quaternion face = Quaternion.Slerp(entry, target.Facing, w);
            Vector3 place = gap ? Vector3.Lerp(stand, finish, w) : pivot + face*Vector3.forward*.48f;
            transform.SetPositionAndRotation(place,face);
            if (timer < duration) return;
            player.clips.SetSpeed(1);
            if (leaving) Rise();
            else Sit();
        }

        bool Tick()
        {
            fit.Restore();
            if (phase == Phase.Free)
            {
                bool allowed = player.Size >= .9f && player.Size <= 1.1f && player.OnGround && !player.PhoneOut &&
                    player.Nearby == null && player.NearDoor == null && player.Fight.Target == null && !player.Fight.Dizzy;
                if (!allowed) Offer = null;
                else if (Time.time >= nextScan)
                {
                    nextScan = Time.time + .2f;
                    Offer = Find();
                }
                screen.Show(Offer, false);
                if (Offer == null || Offer.Occupied || !GameInput.TakeKick()) return false;
                target = Offer;
                Offer = null;
                target.Occupied = true;
                health = player.Health;
                player.model.localRotation = Quaternion.identity;
                hud.HideWalk = true;
                Set(Phase.Walk);
            }
            screen.Show(null, At != null);
            if (player.Health < health || Threat())
            {
                Leave();
                return false;
            }
            if (Time.timeScale == 0 || player.PhoneOut)
            {
                idle = 0;
                return true;
            }
            bool moving = GameInput.Move.sqrMagnitude > .25f;
            float dt = Time.deltaTime;
            timer += dt;
            switch (phase)
            {
                case Phase.Walk:
                    if (moving || timer > 2.5f) { Leave(); return false; }
                    Vector3 way = Vector3.ProjectOnPlane(Approach-transform.position, Vector3.up);
                    if (way.magnitude < (AtTable ? .115f : .055f))
                    {
                        Set(Phase.Turn);
                        break;
                    }
                    transform.rotation = Quaternion.RotateTowards(transform.rotation, Quaternion.LookRotation(way), dt*520);
                    body.Move(Vector3.ClampMagnitude(way, 1.5f*dt) + Vector3.down*dt*3);
                    player.clips.Move(1.5f, .14f);
                    break;
                case Phase.Turn:
                    transform.rotation = Quaternion.Slerp(turnFrom, entry, timer/.35f);
                    player.clips.Move(.45f, .12f);
                    if (timer < .35f) break;
                    body.enabled = false;
                    player.follow.Own = new FollowCamera.Shot { at = pivot, height = 1.15f, distance = 3.2f };
                    Set(Phase.Step);
                    break;
                case Phase.Step:
                    float duration = Route == "step" ? .5f : .25f;
                    transform.position = Vector3.Lerp(origin, stand, Mathf.SmoothStep(0,1,timer/duration));
                    player.clips.Move(1.1f, .1f);
                    if (timer < duration) break;
                    fit.seat = target;
                    fit.transition = true;
                    player.clips.Restart(.15f, "sit_down");
                    Set(Phase.Down);
                    break;
                case Phase.Down:
                    if (timer < player.clips.Length("sit_down")) break;
                    fit.transition = false;
                    if (AtTable) Shift(false);
                    else Sit();
                    break;
                case Phase.EnterTable:
                case Phase.ExitTable:
                    ShiftFrame();
                    break;
                case Phase.Sit:
                    if (moving || GameInput.TakeKick() || GameInput.TakeJump())
                    {
                        action = 0;
                        if (AtTable) Shift(true);
                        else Rise();
                        break;
                    }
                    if (GameInput.TakeRoar())
                    {
                        Game.Instance.Roar(transform.position);
                        player.Tell("roar");
                        idle = 0;
                    }
                    player.Heal(12*dt);
                    if (action > 0)
                    {
                        action -= dt;
                        if (action <= 0) player.clips.Play(.4f, "sit_idle");
                    }
                    else
                    {
                        idle = OrderActive ? 0 : idle + dt;
                        string want = target.type == "throne" ? "throne_idle" : target.type == "stool" || AtTable ? "sit_idle" :
                            idle >= 60 ? "sit_nod" : idle >= 6 ? "sit_relaxed" : "sit_idle";
                        if (want != player.clips.Playing) player.clips.Play(.4f, want);
                    }
                    break;
                case Phase.Up:
                    if (timer < player.clips.Length("sit_get_up")) break;
                    fit.seat = null;
                    if (Route == "step" || AtTable) Set(Phase.Return);
                    else Leave();
                    break;
                case Phase.Return:
                    player.clips.Move(1.2f, .1f);
                    transform.position = Vector3.Lerp(origin, Approach, Mathf.SmoothStep(0,1,timer/.5f));
                    if (timer >= .5f) Leave();
                    break;
            }
            health = player.Health;
            return true;
        }

        void Leave(bool teleported = false)
        {
            fit.Restore();
            fit.seat = null;
            fit.slide = false;
            if (!body.enabled && !teleported && target != null)
            {
                Vector3 side = target.Facing*Vector3.right*.6f;
                if (AtTable || (Route == "step" && Clear(Approach))) transform.position = Approach;
                else if (!Clear(transform.position))
                {
                    if (Clear(Approach)) transform.position = Approach;
                    else if (Clear(stand-side)) transform.position = stand-side;
                    else if (Clear(stand+side)) transform.position = stand+side;
                }
            }
            body.enabled = true;
            if (target != null) target.Occupied = false;
            Offer = target = null;
            idle = action = 0;
            OrderActive = false;
            player.follow.Own = null;
            hud.HideWalk = false;
            player.model.localRotation = Quaternion.identity;
            screen.Show(null, false);
            player.clips.Play(.15f, "idle");
            Set(Phase.Free);
        }
    }
}
