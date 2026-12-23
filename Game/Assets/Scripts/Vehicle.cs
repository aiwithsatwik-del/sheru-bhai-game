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
        float boost = 1, stuckSince = -1;
        Vector3 safePlace;
        Quaternion safeTurn;
        Quaternion[] frontRest, rearRest;

        public float Speed { get; protected set; }
        public float Boost => boost;
        public bool Boosting { get; private set; }
        public bool Grounded { get; protected set; }

        protected virtual void Awake()
        {
            rb = GetComponent<Rigidbody>();
            rb.interpolation = RigidbodyInterpolation.Interpolate;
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
                if (v.driver == null && d < least)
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
            rb.WakeUp();
        }

        public virtual void StopDriving() => driver = null;

        protected float Gas => driver != null ? GameInput.Gas : 0;
        protected float Brake => driver != null ? GameInput.Brake : 0;
        protected bool Handbrake => driver == null || GameInput.Handbrake;
        protected float SteerInput => driver != null ? GameInput.Steer : 0;
        protected float Top => topSpeed * SpeedCheat * (Boosting ? 1.35f : 1);
        protected float Pull => power * SpeedCheat * (Boosting ? 1.9f : 1);

        protected virtual void Update()
        {
            Boosting = driver != null && GameInput.Boost && Gas > 0 && (boost > .02f || EndlessBoost);
            boost = Mathf.Clamp01(boost + (Boosting && !EndlessBoost ? -.28f : .07f) * Time.deltaTime);
            if (EndlessBoost) boost = 1;
            spin += Speed / Mathf.Max(.1f, wheelRadius) * Mathf.Rad2Deg * Time.deltaTime;
            TurnWheels(frontWheels, frontRest, steer * SteerAngle);
            TurnWheels(rearWheels, rearRest, 0);
            Rescue();
        }

        protected virtual float SteerAngle => 28;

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
            if (p.y < World.SeaLevel - .6f || stuckSince > 0 && Time.time - stuckSince > 1.5f) PutAt(safePlace + Vector3.up * .5f, safeTurn);
        }

        public void PutAt(Vector3 position, Quaternion turn)
        {
            rb.linearVelocity = rb.angularVelocity = Vector3.zero;
            rb.position = position;
            rb.rotation = turn;
            transform.SetPositionAndRotation(position, turn);
            Speed = 0;
            stuckSince = -1;
        }
    }
}
