using System.Collections.Generic;
using UnityEngine;

namespace SheruBhai
{
    /// <summary>What a bike and a car share: seat, driver, boost, wheels that turn, and rescue from the sea.</summary>
    [RequireComponent(typeof(Rigidbody))]
    public abstract class Vehicle : MonoBehaviour
    {
        public static readonly List<Vehicle> All = new List<Vehicle>();

        public Transform seat;
        public Transform[] frontWheels, rearWheels;
        public string[] rideClips = { "ride" };
        public bool hidesDriver;
        public float cameraDistance = 5, cameraHeight = 1.3f, exitDistance = 1.2f, wheelRadius = .33f;
        public float topSpeed = 45, power = 11;

        // Changed by cheats
        public static float SpeedCheat = 1;
        public static bool EndlessBoost;

        protected Rigidbody rb;
        protected Player driver;
        protected float steer, spin;
        float boost = 1, stuckSince = -1, stalledUntil, lastCrash, pullSide, nextSteam;
        readonly List<(MeshFilter part, Vector3[] shape, Vector3[] normals)> dented = new List<(MeshFilter, Vector3[], Vector3[])>();
        Vector3 safePlace;
        Quaternion safeTurn;
        Quaternion[] frontRest, rearRest;

        public float Speed { get; protected set; }
        public float Boost => boost;

        /// <summary>From -1 (left) to 1 (right).</summary>
        public float SteerAmount => steer;

        /// <summary>The wheel his hands hold, if the model has one as its own part.</summary>
        public Transform steeringWheel;

        /// <summary>1 is like new, 0 is a wreck that still crawls home. Crashes lower it, the garage repairs it.</summary>
        public float Condition { get; private set; } = 1;
        public bool Boosting { get; private set; }
        public bool Grounded { get; protected set; }

        protected virtual void Awake()
        {
            rb = GetComponent<Rigidbody>();
            rb.interpolation = RigidbodyInterpolation.Interpolate;
            rb.collisionDetectionMode = CollisionDetectionMode.ContinuousSpeculative;      // at full speed it moves a metre in one step
            safePlace = transform.position;
            safeTurn = transform.rotation;
            frontRest = Rests(frontWheels);
            rearRest = Rests(rearWheels);
        }

        static Quaternion[] Rests(Transform[] wheels)
        {
            var r = new Quaternion[wheels?.Length ?? 0];
            for (int i = 0; i < r.Length; i++) r[i] = wheels[i].localRotation;
            return r;
        }

        void OnEnable() => All.Add(this);
        void OnDisable() => All.Remove(this);

        public static Vehicle Closest(Vector3 from, float reach)
        {
            Vehicle best = null;
            float least = reach * reach;
            foreach (var v in All)
            {
                float d = (v.transform.position - from).sqrMagnitude;
                if (!v.Driven && !v.locked && d < least)
                {
                    least = d;
                    best = v;
                }
            }
            return best;
        }

        public virtual void StartDriving(Player p)
        {
            driver = p;
            Game.Instance.LastVehicle = this;
            rb.WakeUp();
        }

        public virtual void StopDriving() => driver = null;

        /// <summary>Lets the computer drive, such as a police car. Set it to null and the vehicle stands still again.</summary>
        public Pilot pilot;
        /// <summary>Sheru cannot get in.</summary>
        public bool locked;

        public class Pilot
        {
            public float gas, brake, steer;                      // 0 to 1, 0 to 1, and -1 (left) to 1 (right)
            public bool handbrake;
        }

        public bool Driven => driver != null || pilot != null;
        /// <summary>The driver is not ready yet, for example because he still climbs on.</summary>
        protected virtual bool Waiting => false;
        protected float Gas => driver != null ? Waiting ? 0 : GameInput.Gas : pilot != null ? pilot.gas : 0;
        protected float Brake => driver != null ? Waiting ? 0 : GameInput.Brake : pilot != null ? pilot.brake : 0;
        protected bool Handbrake => driver != null ? !Waiting && GameInput.Handbrake : pilot == null || pilot.handbrake;
        protected float SteerInput => Driven ? Mathf.Clamp((driver != null ? Waiting ? 0 : GameInput.Steer : pilot.steer) + pullSide * Mathf.Clamp01(.5f - Condition) * Mathf.Clamp01(Mathf.Abs(Speed) / 8), -1, 1) : 0;
        protected float Top => topSpeed * Mathf.Lerp(.35f, 1, Mathf.Sqrt(Condition)) * SpeedCheat * (Boosting ? 1.35f : 1);
        protected float Pull => (Time.time < stalledUntil ? 0 : power) * Mathf.Lerp(.5f, 1, Condition) * SpeedCheat * (Boosting ? 1.9f : 1);

        protected virtual void Update()
        {
            Boosting = driver != null && GameInput.Boost && Gas > 0 && (boost > .02f || EndlessBoost);
            boost = Mathf.Clamp01(boost + (Boosting && !EndlessBoost ? -.28f : .07f) * Time.deltaTime);
            if (EndlessBoost) boost = 1;
            spin += Speed / Mathf.Max(.1f, wheelRadius) * Mathf.Rad2Deg * Time.deltaTime;
            TurnWheels(frontWheels, frontRest, steer * ShownAngle);
            TurnWheels(rearWheels, rearRest, 0);
            if (Condition < .45f && Time.time > nextSteam && driver != null)
            {
                nextSteam = Time.time + Mathf.Lerp(.05f, .16f, Condition / .45f);
                Fx.Steam(transform.position + transform.forward * (this is Car ? 1.5f : .3f) + transform.up * .85f, 1 - Condition);
            }
            if (IslandLand.Solid(transform.position)) Rescue();          // far from Sheru there is no ground yet, and it stands still
        }

        /// <summary>How hard it hit decides the damage. Rolling over bumps and landing softly does nothing.</summary>
        void OnCollisionEnter(Collision c)
        {
            if (Time.time - lastCrash < .25f || c.contactCount == 0) return;
            if (c.rigidbody != null && c.rigidbody.TryGetComponent<SwingDoor>(out _)) return;
            if (c.collider.GetComponentInParent<ICanBeHit>() is ICanBeHit soft)
            {
                soft.Hit(this, c.GetContact(0).point, c.relativeVelocity.magnitude);
                return;
            }
            var touch = c.GetContact(0);
            float hit = Mathf.Abs(Vector3.Dot(c.relativeVelocity, touch.normal));
            hit -= touch.normal.y > .7f ? 10 : 4;                       // wheels and springs take most of a landing
            if (hit <= 0) return;
            lastCrash = Time.time;
            float strength = Mathf.Clamp01(hit / 26);
            Condition = Mathf.Clamp01(Condition - strength * .55f);
            pullSide = transform.InverseTransformPoint(touch.point).x >= 0 ? 1 : -1;     // it drags to the broken side
            if (strength > .3f) stalledUntil = Time.time + strength;
            var middle = Vector3.zero;                                   // a flat hit touches at the corners, but the dent belongs between them
            for (int i = 0; i < c.contactCount; i++) middle += c.GetContact(i).point / c.contactCount;
            Dent(middle, touch.normal, .05f + strength * .2f, .45f + strength * .5f);
            if (driver == null) return;
            Fx.Crash(touch.point, strength);
            driver.follow.Shake(.5f + strength * 2.5f);
            Game.Instance.Crash(.3f + strength * .7f);
        }

        /// <summary>Pushes the metal in around the place that was hit. Wheels stay round.</summary>
        void Dent(Vector3 point, Vector3 way, float depth, float radius)
        {
            if (dented.Count == 0)
                foreach (var f in GetComponentsInChildren<MeshFilter>(true))
                {
                    if (f.sharedMesh == null || !f.sharedMesh.isReadable || IsWheel(f.transform)) continue;
                    dented.Add((f, f.sharedMesh.vertices, f.sharedMesh.normals));
                }
            foreach (var (part, shape, _) in dented)
            {
                var mesh = part.mesh;                                    // its own copy, so other cars stay whole
                var v = mesh.vertices;
                var n = mesh.normals;
                var at = part.transform.InverseTransformPoint(point);
                var push = part.transform.InverseTransformDirection(way);
                float scale = part.transform.lossyScale.x, r = radius / scale, deep = depth / scale, most = .24f / scale;
                bool changed = false;
                for (int i = 0; i < v.Length; i++)
                {
                    var from = v[i] - at;
                    float d = from.magnitude / r;
                    if (d >= 1) continue;
                    if (this is Car car && car.ProtectArch(part.transform.TransformPoint(shape[i]))) continue;
                    float fall = (1 - d * d) * (1 - d * d), crease = .75f + .5f * Mathf.PerlinNoise(v[i].x * scale * 9 + 5, v[i].z * scale * 9 + v[i].y * scale * 7);
                    v[i] = shape[i] + Vector3.ClampMagnitude(v[i] + push * deep * fall * crease - shape[i], most);
                    if (n.Length == v.Length) n[i] = (n[i] - from.normalized * d * (1 - d) * 1.6f * Mathf.Clamp01(deep * scale * 6)).normalized;
                    changed = true;
                }
                if (!changed) continue;
                mesh.vertices = v;
                mesh.normals = n;
            }
        }

        bool IsWheel(Transform t)
        {
            foreach (var set in new[] { frontWheels, rearWheels })
                foreach (var w in set ?? new Transform[0]) if (w != null && t.IsChildOf(w)) return true;
            return false;
        }

        public void Repair()
        {
            Condition = 1;
            stalledUntil = 0;
            foreach (var (part, shape, normals) in dented)
            {
                var mesh = part.mesh;
                mesh.vertices = shape;
                mesh.normals = normals;
            }
        }

        protected virtual float SteerAngle => 28;
        /// <summary>How far the front wheels are seen to turn at full steering.</summary>
        protected virtual float ShownAngle => SteerAngle;

        /// <summary>Soft at first and then firm, and it straightens faster than it turns. That makes buttons feel like a wheel.</summary>
        protected static float SteerTo(float now, float want, float speed, float dt)
        {
            bool back = Mathf.Abs(want) < Mathf.Abs(now) || want * now < 0;
            float eased = Mathf.Lerp(now, want, 1 - Mathf.Exp(-(back ? 12 : 7) * dt));
            return Mathf.MoveTowards(now, eased, (back ? speed * 2 : speed) * dt);
        }

        void TurnWheels(Transform[] wheels, Quaternion[] rest, float turn)
        {
            for (int i = 0; i < rest.Length; i++)
                wheels[i].localRotation = Quaternion.Euler(0, turn, 0) * Quaternion.Euler(spin % 360, 0, 0) * rest[i];
        }

        void Rescue()
        {
            var p = transform.position;
            bool upright = transform.up.y > .7f;
            if (Grounded && upright && p.y > .1f && Time.frameCount % 60 == 0)
            {
                safePlace = p;
                safeTurn = Quaternion.Euler(0, transform.eulerAngles.y, 0);
            }
            bool stuck = !upright && rb.linearVelocity.sqrMagnitude < 1;
            if (!stuck) stuckSince = -1;
            else if (stuckSince < 0) stuckSince = Time.time;
            if (IslandWays.Under(p, out float top))
            {
                PutAt(new Vector3(p.x, top + 1, p.z), Quaternion.Euler(0, transform.eulerAngles.y, 0));
                return;
            }
            bool sunk = p.y < World.SeaLevel - .6f || IslandData.Ready && Waters.At(p, out float water, out _) && p.y < water - .8f;
            if (sunk || stuckSince > 0 && Time.time - stuckSince > 1.5f) PutAt(safePlace + Vector3.up * .5f, safeTurn);
        }

        public void PutAt(Vector3 position, Quaternion turn)
        {
            IslandLand.Need(position);
            if (rb.isKinematic) rb.isKinematic = false;                 // IslandLand held it
            rb.linearVelocity = rb.angularVelocity = Vector3.zero;
            rb.position = position;
            rb.rotation = turn;
            transform.SetPositionAndRotation(position, turn);
            Speed = 0;
            stuckSince = -1;
        }
    }
}
