using UnityEngine;

namespace SheruBhai
{
    /// <summary>
    /// Arcade bike. It cannot fall over by accident: the game holds it up, and the lean, wheelie and stoppie
    /// are drawn on the visible part. Works well with thumbs on a small phone.
    /// </summary>
    public class Bike : Vehicle
    {
        /// <summary>Where Sheru sits on this bike, in metres from its middle on the ground: x right, y up, z forward.</summary>
        [System.Serializable]
        public class Places
        {
            public Vector3 hips = new Vector3(0, .93f, -.25f);
            public Vector3 wrist = new Vector3(.305f, 1.005f, .365f);       // right side, the left is mirrored
            public Vector3 ankle = new Vector3(.275f, .525f, -.30f);
            public Vector3 ankleDown = new Vector3(.37f, .135f, -.13f);     // the left foot, when the bike stands still
        }

        public Places rider = new Places();
        /// <summary>The places the riding clips were made for, those of the super bike. RiderFit moves him from these to the ones of his bike.</summary>
        public static readonly Places ClipPlaces = new Places
        {
            hips = new Vector3(0, .934f, -.243f),
            wrist = new Vector3(.303f, .919f, .312f),
            ankle = new Vector3(.262f, .488f, -.34f)
        };
        /// <summary>First word of the riding clips made for this bike, such as "superbike". Empty: RiderFit poses him alone.</summary>
        public string riding = "";
        /// <summary>He is getting on or off. The bike does not listen to him and leans on its stand as far as Stand says, from 0 to 1.</summary>
        [System.NonSerialized] public bool parked;
        [System.NonSerialized] public float stand;
        const float StandLean = 9;
        public Transform visible;            // everything that leans
        public float wheelBase = 1.4f;
        public LayerMask ground = ~0;

        float lean, wheelie, wheelieSpeed, heading, airTime;
        Vector3 up = Vector3.up;
        Quaternion forkRest = Quaternion.identity;
        public Transform fork;
        public Vector3 forkAxis = new Vector3(0, 1, -.36f).normalized;

        public float WheelieAngle => wheelie;
        public float LeanAngle => lean;
        float Lock => Mathf.Lerp(20, 3, Mathf.InverseLerp(2, 18, Mathf.Abs(Speed)));
        public Quaternion BarTurn => fork == null ? Quaternion.identity : Quaternion.AngleAxis(steer * Lock, forkAxis);
        public bool Braking => Brake > 0 && Speed > 3;
        public bool WantsToGo => Gas > 0;
        protected override bool Waiting => parked;
        /// <summary>Where he stands before he gets on and after he got off: left of the bike, next to the seat.</summary>
        public Vector3 Step => transform.TransformPoint(StepPlace);
        public static readonly Vector3 StepPlace = new Vector3(-.6f, 0, -.05f);

        protected override void Awake()
        {
            base.Awake();
            rb.mass = 260;
            rb.constraints = RigidbodyConstraints.FreezeRotation;
            heading = transform.eulerAngles.y;
            if (fork != null) forkRest = fork.localRotation;
            var capsule = GetComponent<CapsuleCollider>();
            if (capsule != null) road = capsule.center.y - capsule.radius;
            if (visible != null)
            {
                frontTyre = Profile(frontWheels);
                rearTyre = Profile(rearWheels);
            }
        }

        protected override float SteerAngle => fork == null ? Lock : 0;

        public override void StartDriving(Player p)
        {
            base.StartDriving(p);
            heading = transform.eulerAngles.y;
        }

        void FixedUpdate()
        {
            float dt = Time.fixedDeltaTime;
            heading = Mathf.Abs(Mathf.DeltaAngle(heading, transform.eulerAngles.y)) > 45 ? transform.eulerAngles.y : heading;
            var flat = Quaternion.Euler(0, heading, 0);
            var middle = transform.position + Vector3.up * .6f;
            const float reach = 1.05f;
            bool front = Physics.Raycast(middle + flat * Vector3.forward * wheelBase * .5f, Vector3.down, out var a, reach, ground, QueryTriggerInteraction.Ignore);
            bool rear = Physics.Raycast(middle - flat * Vector3.forward * wheelBase * .5f, Vector3.down, out var b, reach, ground, QueryTriggerInteraction.Ignore);
            Grounded = front || rear;

            var wantUp = Vector3.up;
            if (front && rear)
            {
                var along = (a.point - b.point).normalized;
                wantUp = Vector3.Cross(along, flat * Vector3.right);
            }
            up = Vector3.Slerp(up, wantUp, 1 - Mathf.Exp(-(Grounded ? 14 : 2) * dt));

            var velocity = rb.linearVelocity;
            var forward = Vector3.ProjectOnPlane(flat * Vector3.forward, up).normalized;
            Speed = Vector3.Dot(velocity, forward);
            steer = SteerTo(steer, SteerInput, 3.6f, dt);
            if (Mathf.Abs(steer) < .001f && SteerInput == 0) steer = 0;

            // Turning: sharp when slow, wide when fast
            float turn = steer * Mathf.Lerp(115, 42, Mathf.InverseLerp(5, 45, Mathf.Abs(Speed))) * Mathf.Clamp01(Mathf.Abs(Speed) / 4) * Mathf.Sign(Speed);
            if (Handbrake && Driven && Speed > 5) turn *= 1.6f;
            if (!Grounded) turn *= .5f;
            heading += turn * dt;

            if (Grounded)
            {
                airTime = 0;
                float push = 0;
                if (Gas > 0 && Speed < Top) push = Pull * (1 - Mathf.Clamp01(Speed / Top) * .7f);
                if (Brake > 0) push = Speed > .8f ? -17 : Speed > -3 ? -4 : 0;
                if (!Driven || parked) push = -Mathf.Clamp(Speed * 6, -12, 12);
                else if (Handbrake) push -= Mathf.Clamp(Speed * 3, -9, 9);
                else if (Gas == 0 && Brake == 0) push -= Mathf.Clamp(Speed, -1, 1) * 1.6f;
                forward = Vector3.ProjectOnPlane(Quaternion.Euler(0, heading, 0) * Vector3.forward, up).normalized;
                float slip = Handbrake && Driven ? 2.2f : 11;
                var sideways = Vector3.ProjectOnPlane(velocity, up) - forward * Speed;
                velocity -= sideways * (1 - Mathf.Exp(-slip * dt));
                velocity += forward * push * dt;
                rb.linearVelocity = velocity;
            }
            else airTime += dt;

            Lean(dt, turn);
            rb.MoveRotation(Quaternion.LookRotation(Vector3.ProjectOnPlane(Quaternion.Euler(0, heading, 0) * Vector3.forward, up), up));
        }

        void Lean(float dt, float yawRate)
        {
            // Use the signed corner acceleration. Compress the angle for arcade
            // steering and leave room for the rider's own lean on top of the bike.
            float speed = Mathf.Abs(Speed);
            float corner = yawRate * Speed * Mathf.Deg2Rad;
            float limit = 36 * speed / (speed + 7);
            float want = -limit * corner / Mathf.Sqrt(corner * corner + 36);
            if (!Driven) want = StandLean;            // rests on its stand
            if (Driven && parked)
            {
                lean = Mathf.MoveTowards(lean, StandLean * stand, 60 * dt);             // his clip lifts it or puts it down
                wheelie = Mathf.MoveTowards(wheelie, 0, 60 * dt);
                wheelieSpeed = 0;
                return;
            }
            lean = Mathf.Lerp(lean, want, 1 - Mathf.Exp(-10 * dt));
            if (want == 0 && Mathf.Abs(lean) < .03f) lean = 0;

            // Wheelie lifts the front, leaning forward lifts the back while braking
            float pull = 0;
            if (driver != null && !parked && GameInput.Wheelie && Speed > 3) pull = Gas > 0 ? 150 : 70;
            if (driver != null && GameInput.LeanForward && Speed > 3 && (Brake > 0 || !Grounded)) pull = -130;
            wheelieSpeed += (pull - wheelie * 3.2f) * dt;
            wheelieSpeed *= Mathf.Exp(-3.5f * dt);
            wheelie += wheelieSpeed * dt * 3;
            if (pull == 0 && Grounded) wheelie = Mathf.MoveTowards(wheelie, 0, 60 * dt);
            wheelie = Mathf.Clamp(wheelie, -32, 58);
        }

        protected override void Update()
        {
            base.Update();
            if (fork != null) fork.localRotation = BarTurn * forkRest;
            if (visible == null) return;
            // The bike turns around the wheel that stays on the ground
            float pivotZ = wheelie > 0 ? -wheelBase * .5f : wheelBase * .5f;
            var tilt = Quaternion.Euler(-wheelie, 0, lean);
            // in a wheelie around its axle, and in a corner around the middle of its round tyre, so no tyre sinks into the road
            var pivot = new Vector3(0, wheelRadius, pivotZ);
            var tyre = new Vector3(0, .085f * Mathf.InverseLerp(9, 25, Mathf.Abs(lean)), 0);
            var pitch = Quaternion.Euler(-wheelie, 0, 0);
            visible.localRotation = tilt;
            visible.localPosition = pivot - pitch * pivot + pitch * (tyre - Quaternion.Euler(0, 0, lean) * tyre);
            SeatTyres();
        }

        float road;
        float[] frontTyre, rearTyre;

        // Measure the tread in the axle frame once. A wide rear tyre supports
        // the bike at a different height from a narrow front tyre in a bend.
        float[] Profile(Transform[] wheels)
        {
            if (wheels == null || wheels.Length == 0) return null;
            var wheel = wheels[0];
            MeshFilter mesh = null;
            foreach (var part in wheel.GetComponentsInChildren<MeshFilter>(true))
                if (!part.name.Contains("_LOD1") && !part.name.Contains("_LOD2")) { mesh = part; break; }
            if (mesh == null || mesh.sharedMesh == null || !mesh.sharedMesh.isReadable) return null;
            var matrix = visible.worldToLocalMatrix * mesh.transform.localToWorldMatrix;
            var centre = visible.InverseTransformPoint(wheel.position);
            var radii = new float[21];
            var vertices = mesh.sharedMesh.vertices;
            for (int k = 0; k < vertices.Length; k++)
            {
                Vector3 v = matrix.MultiplyPoint3x4(vertices[k]) - centre;
                vertices[k] = new Vector3(v.x, Mathf.Sqrt(v.y * v.y + v.z * v.z), 0);
            }
            for (int i = 0; i < radii.Length; i++)
            {
                float angle = (i - 10) * 5 * Mathf.Deg2Rad;
                float x = Mathf.Sin(angle), y = Mathf.Cos(angle);
                foreach (var v in vertices) radii[i] = Mathf.Max(radii[i], v.x * x + v.y * y);
            }
            return radii;
        }

        float Support(float[] profile, Vector3 axle)
        {
            // Some wheel pivots include the brake disc, offsetting the tread from centre.
            float bank = Mathf.Asin(Mathf.Clamp(-(visible.localRotation * axle).y, -1, 1)) * Mathf.Rad2Deg;
            float t = Mathf.Clamp(10 + bank / 5, 0, profile.Length - 1);
            int i = Mathf.Min((int)t, profile.Length - 2);
            return Mathf.Lerp(profile[i], profile[i + 1], t - i);
        }

        void SeatTyres()
        {
            if (frontTyre == null || rearTyre == null) return;
            var front = transform.InverseTransformPoint(frontWheels[0].position);
            var rear = transform.InverseTransformPoint(rearWheels[0].position);
            float f = front.y - Support(frontTyre, BarTurn * Vector3.right);
            float r = rear.y - Support(rearTyre, Vector3.right);
            // A stunt deliberately lifts one wheel. Otherwise pitch the whole
            // assembly around its midpoint until both tyre patches meet the road.
            float level = 1 - Mathf.Clamp01(Mathf.Abs(wheelie) / 3);
            float angle = Mathf.Atan2(f - r, front.z - rear.z) * Mathf.Rad2Deg * level;
            var adjust = Quaternion.AngleAxis(angle, Vector3.right);
            var centre = (front + rear) * .5f;
            float height = Mathf.Lerp(Mathf.Min(f, r), (f + r) * .5f, level);
            visible.localPosition = centre + adjust * (visible.localPosition - centre) + Vector3.up * (road - height);
            visible.localRotation = adjust * visible.localRotation;
        }
    }
}
