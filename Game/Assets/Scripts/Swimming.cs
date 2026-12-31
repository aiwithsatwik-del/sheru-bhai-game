using UnityEngine;

namespace SheruBhai
{
    /// <summary>
    /// Sheru in the water: he floats, swims slowly or fast, dives, comes up and climbs out over an edge. Nobody drowns:
    /// after a while under water he comes up by himself. ChatGPT makes the clips (task G46). Until swim_idle and swim are
    /// there this stays off, and the sea brings him back to the beach as before.
    /// </summary>
    public class Swimming : MonoBehaviour
    {
        // The rules of the clips: the surface is this far above his origin, and the edge of a pool here
        const float Line = 1.5f, EdgeAhead = .45f, EdgeUp = 1.75f, ClimbAhead = 1;
        const float LieHigh = 1.35f, LieDeep = .88f;             // his body above the origin: swimming on top, and in swim_under
        const float StartDepth = 1.4f, StandDepth = 1.2f;       // he swims in deeper water and stands up in shallower water
        const float Slow = 1, Normal = 1.8f, Fast = 3, Below = 2;
        const float Breath = 22;

        Player player;
        CharacterController body;
        ClipPlayer clips;
        Transform[] tips;                       // hands and toes
        readonly Vector3[] tipWas = new Vector3[4];
        float tall, wide;
        Vector3 middle;
        bool inWater, sea, under, tipsKnown, fast, relaxing, edgeNear;
        float surface, bed, speed, sink, turnSpeed, tilt, roll, lie = LieHigh, clipUntil, pushing, air = Breath, nextRing, inSince, wet, wetShown, shakeAt;
        MaterialPropertyBlock look;

        // Climbing out
        float climb = -1, climbTime;
        bool climbClip;
        Vector3 climbFrom, climbStart, climbEnd;
        Quaternion climbTurn, climbTurnFrom;

        public bool InWater => inWater;
        /// <summary>True when the camera should go under water with him.</summary>
        public bool Under => inWater && under && surface - transform.position.y > (LieDeep + .35f) * player.Size;
        public float Surface => surface;
        /// <summary>An edge in front of him that he can climb.</summary>
        public bool EdgeNear => inWater && edgeNear;
        /// <summary>1 is a full breath.</summary>
        public float Air => air / Breath;
        public bool Ready => clips.Has("swim_idle") && clips.Has("swim");
        /// <summary>While he climbs out the clip carries him, so the camera has to know where he really is.</summary>
        public Vector3 CameraShift => climb >= 0 && climbClip ? (climbEnd - climbStart) * Mathf.SmoothStep(0, 1, climb / climbTime) : Vector3.zero;
        /// <summary>How much slower he walks in water, from 1 on land.</summary>
        public float WadeSpeed { get; private set; } = 1;

        public void Begin(Player owner)
        {
            player = owner;
            body = GetComponent<CharacterController>();
            clips = player.clips;
            tall = body.height;
            wide = body.radius;
            middle = body.center;
            look = new MaterialPropertyBlock();
            var animator = player.model.GetComponentInChildren<Animator>();
            if (animator != null && animator.isHuman)
                tips = new[] { animator.GetBoneTransform(HumanBodyBones.LeftHand), animator.GetBoneTransform(HumanBodyBones.RightHand), animator.GetBoneTransform(HumanBodyBones.LeftToes), animator.GetBoneTransform(HumanBodyBones.RightToes) };
        }

        /// <summary>Call every frame while he is on foot. Returns true while the water has him.</summary>
        public bool Tick(float fall, bool grounded)
        {
            float dt = Time.deltaTime, size = player.Size;
            WadeSpeed = 1;
            if (climb >= 0)
            {
                Climb(dt);
                return true;
            }
            if (!Ready || !Waters.At(transform.position, out float top, out bool isSea))
            {
                if (inWater) Leave();
                return false;
            }
            surface = top;
            sea = isSea;
            float deep = surface - transform.position.y;
            if (!inWater)
            {
                if (deep <= .05f) return false;
                bed = Bed();
                bool falling = !grounded && fall < -1.5f && deep > .8f * size;
                if (surface - bed > StartDepth * size && (deep > StartDepth * size || falling)) Enter(fall);
                else
                {
                    Wade(deep, size);
                    return false;
                }
            }
            if (dt <= 0) return true;
            Swim(dt, size);
            return inWater;
        }

        /// <summary>The ground under the water. Looks past himself and past everything that floats or drives.</summary>
        float Bed()
        {
            float best = surface - 30;
            var from = new Vector3(transform.position.x, surface + .05f, transform.position.z);
            int n = Physics.RaycastNonAlloc(from, Vector3.down, Hits, 30, ~0, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < n; i++)
                if (Hits[i].rigidbody == null && !(Hits[i].collider is CharacterController)) best = Mathf.Max(best, Hits[i].point.y);
            return best;
        }

        static readonly RaycastHit[] Hits = new RaycastHit[12];

        /// <summary>The first solid thing on this line that is not himself, a person or a vehicle.</summary>
        static bool Find(Vector3 from, Vector3 way, float far, out RaycastHit found)
        {
            found = default;
            float least = float.MaxValue;
            int n = Physics.RaycastNonAlloc(from, way, Hits, far, ~0, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < n; i++)
            {
                if (Hits[i].rigidbody != null || Hits[i].collider is CharacterController || Hits[i].distance >= least) continue;
                least = Hits[i].distance;
                found = Hits[i];
            }
            return least < float.MaxValue;
        }

        /// <summary>Walking in shallow water: slower with every step deeper, and rings around his legs.</summary>
        void Wade(float deep, float size)
        {
            WadeSpeed = Mathf.Lerp(1, .42f, Mathf.InverseLerp(.15f, 1.2f, deep / size));
            if (deep > .5f * size) wet = Mathf.Max(wet, .6f);
            float pace = new Vector2(body.velocity.x, body.velocity.z).magnitude;
            if (pace < .4f || Time.time < nextRing) return;
            nextRing = Time.time + Mathf.Lerp(.5f, .22f, pace / 4);
            var at = new Vector3(transform.position.x, surface, transform.position.z);
            Splash.Touch(at + transform.right * Random.Range(-.2f, .2f) + transform.forward * .2f, transform.forward * pace, Mathf.Clamp01(pace / 6), true);
        }

        void Enter(float fall)
        {
            inWater = true;
            inSince = Time.time;
            under = relaxing = fast = tipsKnown = false;
            speed = Mathf.Min(new Vector2(body.velocity.x, body.velocity.z).magnitude, Normal);
            sink = Mathf.Max(fall, -5) * .45f;
            clipUntil = pushing = 0;
            air = Breath;
            wet = 1;
            // A short body around his chest and hips, because his legs are behind him when he swims
            body.height = tall * .5f;
            body.radius = wide;
            Middle(1.15f);
            player.Fight.Stop();
            float hard = Mathf.InverseLerp(-2, -9, fall);
            if (fall > -2.5f) return;
            Splash.In(new Vector3(transform.position.x, surface, transform.position.z), hard, player.Size);
            player.follow.Shake(.3f + hard);
            if (Once("swim_splash_in")) sink *= .3f;             // the clip sinks by itself
        }

        void Middle(float height) => body.center = new Vector3(middle.x, height, middle.z);

        /// <summary>Gives him his walking body back. The player goes on from here.</summary>
        public void Leave()
        {
            if (!inWater && climb < 0) return;
            inWater = under = relaxing = edgeNear = false;
            climb = -1;
            tilt = roll = speed = 0;
            body.height = tall;
            body.radius = wide;
            body.center = middle;
            player.model.localPosition = Vector3.zero;
            player.model.localRotation = Quaternion.identity;
            GameInput.TouchDown = GameInput.TouchUp = false;
            if (Time.time - inSince > 2) shakeAt = Time.time + .7f;
        }

        bool Once(string clip)
        {
            float length = clips.Length(clip);
            if (length <= 0 || !clips.Restart(.12f, clip)) return false;
            clipUntil = Time.time + length - .08f;
            return true;
        }

        void Swim(float dt, float size)
        {
            var stick = GameInput.Move;
            float push = stick.magnitude;
            bool moving = push > .12f, touch = GameInput.TouchMove != Vector2.zero;
            bool jump = GameInput.TakeJump(), down = GameInput.SwimDown, up = GameInput.SwimUp;
            GameInput.TakePunch();
            GameInput.TakeKick();
            GameInput.TakeDodge();
            GameInput.TakeUse();
            if (GameInput.TakeRoar())
            {
                Game.Instance.Roar(transform.position);
                player.Tell("roar");
                var here = new Vector3(transform.position.x, surface, transform.position.z);
                for (int i = 1; i < 4 && !under; i++) Splash.Ring(here, 1.8f * i * size);
            }
            if (GameInput.TakeDance() && !under && clips.Has("swim_relax"))
            {
                relaxing = !relaxing;
                if (relaxing) player.Tell("dance");
            }
            if (moving || jump || down) relaxing = false;

            // ---- the way he swims
            float full = under ? Below : GameInput.Run ? Fast : touch && push < .75f ? Slow : Normal;
            if (under && GameInput.Run) full = Below * 1.3f;
            float want = moving ? full * player.runBoost * Mathf.Sqrt(size) : 0;
            // Strokes build up speed, and after the last one he glides
            speed = Mathf.MoveTowards(speed, want, (want > speed ? 2.6f : 1.5f + speed * .35f) * Mathf.Max(1, player.runBoost) * dt);
            var wish = Quaternion.Euler(0, player.follow.Yaw, 0) * new Vector3(stick.x, 0, stick.y);
            if (moving)
            {
                float angle = Mathf.Atan2(wish.x, wish.z) * Mathf.Rad2Deg;
                float turned = Mathf.SmoothDampAngle(transform.eulerAngles.y, angle, ref turnSpeed, Mathf.Lerp(.2f, .34f, speed / Fast), 200);
                transform.rotation = Quaternion.Euler(0, turned, 0);
            }
            else turnSpeed = Mathf.Lerp(turnSpeed, 0, 1 - Mathf.Exp(-6 * dt));

            // ---- up and down
            bed = Bed();
            float y = transform.position.y;
            float afloat = surface + (sea ? Waters.Wave(transform.position, true) : Waters.Wave(transform.position, false)) - Line * size;
            bool room = surface - bed > (Line + .35f) * size;
            if (!under && down && room && Time.time > clipUntil)
            {
                under = true;
                Middle(LieDeep);
                sink = -1.2f;
                if (Once("swim_dive")) player.Tell("dive");
                Splash.In(Front(.5f), .25f, size);
            }
            else if (under)
            {
                air -= dt;
                bool rise = up || jump || air <= 0;
                float go = rise ? 1.7f : down ? -1.5f : 0;
                sink = Mathf.MoveTowards(sink, go, 5 * dt);
                if (y >= afloat - .06f * size && sink > .2f || !room)
                {
                    under = false;
                    Middle(1.15f);
                    Once("swim_up");
                    Splash.In(Front(.1f), .2f, size);
                }
            }
            if (!under)
            {
                air = Mathf.Min(Breath, air + dt * 9);
                // A soft spring keeps him at the surface, and shallow ground carries him
                sink += ((Mathf.Max(afloat, bed + .02f) - y) * 24 - sink * 7.5f) * dt;
            }
            float lowest = bed - .33f * size;                        // under water he lies flat, so his body stays about half a metre above the floor
            if (under && y + sink * dt < lowest) sink = Mathf.Max(sink, (lowest - y) * 4);

            var step = transform.forward * speed + Vector3.up * sink;
            if (sea) step += Current();
            body.Move(step * dt);
            float real = Vector3.Dot(body.velocity, transform.forward);
            speed = Mathf.Min(speed, Mathf.Max(real + .6f, 0));                       // against a wall he stops

            // ---- he stands up on the beach
            if (!under && surface - bed < StandDepth * size)
            {
                Leave();
                player.Teleport(new Vector3(transform.position.x, Mathf.Max(transform.position.y, bed + .02f), transform.position.z), transform.rotation);
                return;
            }

            // ---- out over an edge: the jump button, or just swimming against it
            edgeNear = !under && Edge(moving ? wish.normalized : transform.forward, size);
            pushing = edgeNear && moving && speed < 1.2f ? pushing + dt : 0;
            if (edgeNear && Time.time > clipUntil && (jump || pushing > .3f))
            {
                StartClimb();
                return;
            }

            Pose(dt, size);
        }

        Vector3 Front(float ahead)
        {
            var p = transform.position + transform.forward * ahead * player.Size;
            return new Vector3(p.x, surface, p.z);
        }

        /// <summary>Far out the sea carries him back, so there is no wall in the water.</summary>
        Vector3 Current()
        {
            var p = transform.position;
            float x = Mathf.InverseLerp(Waters.SeaSide - 15, Waters.SeaSide, Mathf.Abs(p.x)) * -Mathf.Sign(p.x);
            float z = -Mathf.InverseLerp(Waters.SeaEnd - 20, Waters.SeaEnd, p.z);
            if (IslandData.Ready)
            {
                var all = IslandWays.World;                      // the sea goes all around the island
                x = Mathf.InverseLerp(all.xMin + 60, all.xMin + 30, p.x) - Mathf.InverseLerp(all.xMax - 60, all.xMax - 30, p.x);
                z = Mathf.InverseLerp(all.yMin + 60, all.yMin + 30, p.z) - Mathf.InverseLerp(all.yMax - 60, all.yMax - 30, p.z);
            }
            return new Vector3(x, 0, z) * (Fast * 1.4f * Mathf.Max(1, player.runBoost) * Mathf.Sqrt(player.Size));
        }

        void Pose(float dt, float size)
        {
            // Under water his body points where he goes. The model turns around his middle, not around his feet.
            float goTilt = under ? Mathf.Clamp(-Mathf.Atan2(sink, Mathf.Max(speed, .7f)) * Mathf.Rad2Deg, -55, 55) : 0;
            float goRoll = Mathf.Clamp(-turnSpeed * .11f, -16, 16) * Mathf.Clamp01(speed);
            tilt = Mathf.Lerp(tilt, goTilt, 1 - Mathf.Exp(-5 * dt));
            roll = Mathf.Lerp(roll, goRoll, 1 - Mathf.Exp(-5 * dt));
            var turn = Quaternion.Euler(tilt, 0, roll);
            lie = Mathf.Lerp(lie, under ? LieDeep : LieHigh, 1 - Mathf.Exp(-6 * dt));
            var centre = Vector3.up * lie;
            player.model.localRotation = turn;
            player.model.localPosition = centre - turn * centre;

            if (Time.time < clipUntil) return;
            float pace = speed / Mathf.Sqrt(size);
            if (under)
            {
                clips.Play(.3f, "swim_under", "swim");
                clips.SetSpeed(Mathf.Clamp(Mathf.Max(pace, Mathf.Abs(sink)) / Below, .45f, 1.5f));
            }
            else if (relaxing) clips.Play(.6f, "swim_relax", "swim_idle");
            else if (pace < .25f)
            {
                fast = false;
                clips.Play(.4f, "swim_idle");
            }
            else
            {
                // Breaststroke and crawl do not mix, so he changes from one to the other at two different speeds
                fast = fast ? pace > 1.2f : pace > 1.4f;
                if (fast || !clips.Has("swim_slow")) clips.Stroke(pace, Normal, Fast, .35f);
                else
                {
                    clips.Play(.4f, "swim_slow");
                    clips.SetSpeed(Mathf.Clamp(pace / Slow, .6f, 1.5f));
                }
            }
        }

        // ------------------------------------------------------------ climbing out

        /// <summary>Looks for a wall in front of him with a flat top that he can reach and stand on.</summary>
        bool Edge(Vector3 way, float size)
        {
            var from = new Vector3(transform.position.x, surface - .08f, transform.position.z);
            if (!Find(from, way, 1.05f * size, out var wall) || Mathf.Abs(wall.normal.y) > .3f) return false;
            var normal = new Vector3(wall.normal.x, 0, wall.normal.z).normalized;
            if (Vector3.Angle(way, -normal) > 50) return false;
            var probe = wall.point - normal * .12f;                       // a pool's rim can be narrow
            if (!Find(new Vector3(probe.x, surface + 1.1f * size, probe.z), Vector3.down, 1.3f * size, out var top)) return false;
            float up = top.point.y - surface;
            if (up < -.1f || up > .85f * size || top.normal.y < .9f) return false;

            climbTurn = Quaternion.LookRotation(-normal);
            climbStart = wall.point + normal * (EdgeAhead * size);
            climbStart.y = top.point.y - EdgeUp * size;
            climbEnd = climbStart - normal * (ClimbAhead * size) + Vector3.up * (EdgeUp * size);
            climbEnd.y += .02f;
            // Behind a narrow rim the ground is lower. He steps down there, but never off a roof.
            if (!Find(climbEnd + Vector3.up * .5f, Vector3.down, 1.8f * size, out _)) return false;
            float r = wide * size * .8f;
            return !Blocked(climbEnd + Vector3.up * (r + .5f * size), climbEnd + Vector3.up * (tall * size - r), r);
        }

        static readonly Collider[] Near = new Collider[8];

        bool Blocked(Vector3 a, Vector3 b, float r)
        {
            int n = Physics.OverlapCapsuleNonAlloc(a, b, r, Near, ~0, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < n; i++) if (Near[i] != body) return true;
            return false;
        }

        void StartClimb()
        {
            climb = 0;
            climbFrom = transform.position;
            climbTurnFrom = transform.rotation;
            speed = sink = pushing = 0;
            relaxing = edgeNear = false;
            body.enabled = false;
            climbClip = clips.Has("swim_climb_out");
            climbTime = climbClip ? clips.Length("swim_climb_out") : .75f;
            if (climbClip) clips.Restart(.12f, "swim_climb_out");
            else clips.Play(.2f, "jump_air", "idle");
            Splash.Out();
        }

        void Climb(float dt)
        {
            GameInput.TakeJump();
            GameInput.TakePunch();
            GameInput.TakeKick();
            GameInput.TakeDodge();
            GameInput.TakeUse();
            GameInput.TakeDance();
            GameInput.TakeRoar();
            climb += dt;
            float t = Mathf.Clamp01(climb / climbTime), settle = Mathf.SmoothStep(0, 1, climb / .18f);
            transform.rotation = Quaternion.Slerp(climbTurnFrom, climbTurn, settle);
            tilt = Mathf.Lerp(tilt, 0, settle);
            roll = Mathf.Lerp(roll, 0, settle);
            var turn = Quaternion.Euler(tilt, 0, roll);
            player.model.localRotation = turn;
            player.model.localPosition = Vector3.up * LieHigh - turn * (Vector3.up * LieHigh);
            var place = Vector3.Lerp(climbFrom, climbStart, settle);
            if (!climbClip)
            {
                // Without the clip: first up, then forward onto the edge
                place.y = Mathf.Lerp(place.y, climbEnd.y, Mathf.SmoothStep(0, 1, t / .7f));
                float over = Mathf.SmoothStep(0, 1, (t - .4f) / .6f);
                place.x = Mathf.Lerp(place.x, climbEnd.x, over);
                place.z = Mathf.Lerp(place.z, climbEnd.z, over);
            }
            transform.position = place;
            if (Random.value < dt * 40) Splash.Drip(transform.position + CameraShift + Vector3.up * Random.Range(.6f, 1.5f), 0);
            if (t < 1) return;
            var end = climbEnd;
            Leave();
            player.Teleport(end, climbTurn);
            clips.Play(climbClip ? .01f : .2f, "idle", "breathing");     // the clip already stands there, so there is nothing to blend
        }

        // ------------------------------------------------------------ water on him and around him

        void LateUpdate()
        {
            Wet();
            if (tips == null || player.Vehicle != null) return;
            if (!inWater || climb >= 0 || Time.deltaTime <= 0)
            {
                tipsKnown = false;
                return;
            }
            // Every hand and foot that goes through the surface makes its own splash, so it always fits the clip
            for (int i = 0; i < tips.Length; i++)
            {
                if (tips[i] == null) continue;
                var p = tips[i].position;
                bool hand = i < 2;
                if (tipsKnown && !under && tipWas[i].y > surface && p.y <= surface)
                {
                    var v = (p - tipWas[i]) / Time.deltaTime;
                    Splash.Touch(new Vector3(p.x, surface, p.z), transform.forward * speed, Mathf.Clamp01(v.magnitude / (hand ? 7 : 5)) * (hand ? 1 : .8f), hand);
                }
                tipWas[i] = p;
            }
            tipsKnown = true;
            if (under || Time.time < nextRing) return;
            nextRing = Time.time + (speed > .4f ? .3f : 1.1f);
            Splash.Ring(Front(speed > .4f ? .35f : 0), (speed > .4f ? 1 + speed * .45f : 1.5f) * player.Size, .55f);
        }

        /// <summary>Dark, shiny cloth and fur after a swim. It drips and dries in the sun.</summary>
        void Wet()
        {
            if (!inWater && climb < 0 && wet > 0)
            {
                wet = Mathf.Max(0, wet - Time.deltaTime / 45);
                if (wet > .75f && tips != null && player.Vehicle == null && Random.value < Time.deltaTime * 9)
                    Splash.Drip(transform.position + Vector3.up * Random.Range(.8f, 1.7f) * player.Size, 0);
            }
            if (Mathf.Abs(wet - wetShown) < .02f && (wet > 0 || wetShown == 0)) return;
            wetShown = wet;
            look.SetFloat("_Wet", wet);
            foreach (var r in Game.Instance.sheruRenderers) if (r != null) r.SetPropertyBlock(wet > 0 ? look : null);
        }

        /// <summary>Makes him at least this wet, from 0 to 1, for example under the shower. He dries as always.</summary>
        public void Soak(float amount) => wet = Mathf.Max(wet, Mathf.Clamp01(amount));

        /// <summary>He used a towel: dry at once, and he does not shake himself any more.</summary>
        public void Dry() => wet = shakeAt = 0;

        /// <summary>On land, once he stands still, he shakes like a wet lion. Returns true at the moment he should start.</summary>
        public bool WantsToShake(bool standing)
        {
            if (shakeAt <= 0) return false;
            if (Time.time > shakeAt + 6)
            {
                shakeAt = 0;
                return false;
            }
            if (!standing || Time.time < shakeAt || !clips.Has("shake_dry")) return false;
            shakeAt = 0;
            StartCoroutine(Shake());
            return true;
        }

        System.Collections.IEnumerator Shake()
        {
            float until = Time.time + 1.3f;
            yield return new WaitForSeconds(.2f);
            while (Time.time < until && clips.Playing == "shake_dry")
            {
                for (int i = 0; i < 2; i++) Splash.Drip(transform.position + Vector3.up * Random.Range(1.35f, 1.8f) * player.Size, 1);
                yield return null;
            }
            wet = Mathf.Min(wet, .7f);
        }
    }
}
