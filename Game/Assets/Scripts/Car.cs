using UnityEngine;

namespace SheruBhai
{
    /// <summary>Easy arcade car. Four springs hold it up, tyres grip sideways, and the handbrake lets the back slide.</summary>
    public class Car : Vehicle
    {
        public float springLength = .35f, spring = 32, damper = 3.6f;
        public float roomFront = .10f, roomRear = .14f;
        public float frontRadius = .35f, rearRadius = .35f;
        public float steeringLimit = 28;
        // What makes one car drive differently from another. The numbers of every extra car are in Editor/CarList.cs
        public float springRest = .12f;             // a larger one lets it stand lower
        public float balance = .25f;                // height of its weight
        public float steerSpeed = 2.8f;
        public float gripFront = .92f, gripRear = .8f, gripSlide = .16f;            // how much of a slide the tyres stop. The last is with the handbrake
        public float holdFront = 17, holdRear = 16;                                 // the most they can hold, m/s2
        protected override float SteerAngle => steeringLimit;
        public LayerMask ground = ~0;
        public Cabin cabin = new Cabin();           // where DriverFit puts the driver

        // The driver's door. Without a door part of its own he hops in, as before.
        public Transform door;
        public Vector3 doorAxis = Vector3.up, doorHandle;               // the handle is counted from the hinge, with the door shut
        public float doorAngle = -62;
        public bool doorRises;                                          // it goes up instead of only outwards
        public float doorWeight = 1;                                    // a heavy one is slower and sounds deeper
        /// <summary>How far the front wheels are seen to turn. In a narrow arch that is less than the car really steers.</summary>
        public float steeringShown = 28;
        protected override float ShownAngle => Mathf.Min(steeringShown, steeringLimit);

        CarDoor swing;
        Vector3 doorHome;
        public bool DoorMoving => swing != null && swing.Moving;
        public float DoorOpen => swing != null ? swing.Open : 0;
        /// <summary>Open far enough to climb in or out, while it still settles.</summary>
        public bool DoorReady => swing != null && swing.Goal > .5f && swing.Open > .93f;
        /// <summary>1 opens it and 0 closes it. See CarDoor for how it moves.</summary>
        public void MoveDoor(float to) => swing?.Move(to);
        /// <summary>His hand is on the handle until the door is this far open. Then it comes too close to him.</summary>
        public float DoorHeld => doorRises ? .34f : .24f;

        /// <summary>The handle outside.</summary>
        public Vector3 Handle => door.TransformPoint(doorHandle);
        /// <summary>From him into the door, at a right angle to it.</summary>
        public Vector3 IntoDoor => transform.rotation * (swing.Turned(swing.Open) * Vector3.left);
        /// <summary>Where he pulls it from inside: on the inner side, a little in front of his shoulder.</summary>
        public Vector3 InnerHandle
        {
            get
            {
                float part = Mathf.Clamp((doorHome.z - cabin.hips.z - .2f) / Mathf.Max(.1f, -doorHandle.z), .35f, 1);
                return door.TransformPoint(doorHandle * part + new Vector3(-.12f, 0, 0));
            }
        }

        // Where he stands, in the car's own metres on the ground: at the handle, and out of the way of the open door
        Vector3 StepPlace => new Vector3(doorHome.x + doorHandle.x + .42f, 0, doorHome.z + doorHandle.z - (doorRises ? .24f : .36f));
        public Vector3 BackPlace => StepPlace + (doorRises ? new Vector3(.06f, 0, -.08f) : new Vector3(.17f, 0, -.27f));
        public Vector3 DoorStep => transform.TransformPoint(StepPlace);
        public Vector3 DoorBack => transform.TransformPoint(BackPlace);
        /// <summary>From 0 to 1, how far he has stepped back from the handle.</summary>
        public float SteppedBack => doorRises ? Mathf.SmoothStep(0, 1, Mathf.InverseLerp(.02f, .35f, DoorOpen)) : Mathf.SmoothStep(0, 1, Mathf.InverseLerp(.12f, .5f, DoorOpen));

        static readonly Collider[] near = new Collider[8];

        /// <summary>False when a wall, a palm or another car stands in the way of the door or of him.</summary>
        public bool DoorHasRoom(Player him)
        {
            if (swing == null) return false;
            for (int i = 1; i <= 4; i++)
            {
                var edge = door.parent.TransformPoint(doorHome + swing.Turned(i / 4f) * doorHandle);
                if (Taken(edge, .1f, him)) return false;
            }
            return !Taken(DoorBack + transform.up, .28f, him);
        }

        bool Taken(Vector3 at, float radius, Player him)
        {
            int n = Physics.OverlapSphereNonAlloc(at, radius, near, ~0, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < n; i++)
                if (!near[i].transform.IsChildOf(transform) && (him == null || !near[i].transform.IsChildOf(him.transform))) return true;
            return false;
        }

        /// <summary>The body shakes a little when the door falls shut.</summary>
        public void DoorSlammed() => rb.AddRelativeTorque(Vector3.forward * (.1f / Mathf.Max(.5f, doorWeight)), ForceMode.VelocityChange);

        /// <summary>He does not set off before he sits and the door is shut.</summary>
        protected override bool Waiting => driver != null && (driver.Climbing || DoorOpen > .02f);

        protected override void Update()
        {
            base.Update();
            swing?.Tick(Time.deltaTime);
        }

        readonly RaycastHit[] hits = new RaycastHit[4];
        readonly float[] heights = new float[4];
        Vector3[] wheelHome;
        Transform[] wheels;

        protected override void Awake()
        {
            base.Awake();
            if (door != null)
            {
                swing = new CarDoor(this, door);
                doorHome = door.localPosition;
            }
            // Swept collision avoids speculative contacts with low kerbs
            // outside the chassis, especially at the speed cheat's top speed.
            rb.collisionDetectionMode = CollisionDetectionMode.ContinuousDynamic;
            rb.mass = 1200;
            rb.centerOfMass = new Vector3(0, balance, .05f);
            rb.angularDamping = 1.5f;
            wheels = new Transform[4];
            for (int i = 0; i < 2; i++)
            {
                if (frontWheels != null && i < frontWheels.Length) wheels[i] = frontWheels[i];
                if (rearWheels != null && i < rearWheels.Length) wheels[i + 2] = rearWheels[i];
            }
            wheelHome = new Vector3[4];
            for (int i = 0; i < 4; i++) if (wheels[i] != null) wheelHome[i] = wheels[i].localPosition;
        }

        void FixedUpdate()
        {
            float dt = Time.fixedDeltaTime;
            Speed = Vector3.Dot(rb.linearVelocity, transform.forward);
            // Smaller steering at high speed keeps the car easy to control
            float limit = Mathf.Lerp(1, .26f, Mathf.InverseLerp(4, 38, Mathf.Abs(Speed)));
            steer = SteerTo(steer, SteerInput * limit, steerSpeed, dt);

            SeatWheels(true);
            int touching = 0;
            for (int i = 0; i < 4; i++)
            {
                bool front = i < 2;
                float radius = Radius(i);
                var top = transform.TransformPoint(wheelHome[i]) + transform.up * .12f;
                float reach = springLength + radius;
                var hit = hits[i];
                if (hit.collider == null || heights[i] < -springLength * .5f) continue;
                touching++;
                float rise = heights[i];
                float press = Mathf.Clamp01((springLength - springRest + rise) / reach);
                float closing = -Vector3.Dot(rb.GetPointVelocity(top), hit.normal);
                float lift = Mathf.Max(0, press * spring + damper * closing / reach + BumpStop(rise, Room(i)));
                rb.AddForceAtPosition(hit.normal * (lift * rb.mass * .25f), top);

                var turn = transform.rotation * Quaternion.Euler(0, front ? steer * SteerAngle : 0, 0);
                var forward = Vector3.ProjectOnPlane(turn * Vector3.forward, hit.normal).normalized;
                var side = Vector3.Cross(hit.normal, forward);
                var v = rb.GetPointVelocity(hit.point);

                // Tyres stop sideways movement. The back tyres let go with the handbrake, so the car drifts.
                float grip = front ? gripFront : Handbrake && Driven ? gripSlide : gripRear;
                float slide = -Vector3.Dot(v, side) * grip / dt;
                float most = front ? holdFront : Handbrake && Driven ? 6 : holdRear;
                rb.AddForceAtPosition(side * Mathf.Clamp(slide, -most, most) * rb.mass * .25f, hit.point + transform.up * .12f);

                float push = 0;
                if (Gas > 0 && Speed < Top) push = Pull * (1 - Mathf.Clamp01(Speed / Top) * .75f);
                if (Brake > 0) push = Speed > 1 ? -15 : Speed > -9 ? -6 : 0;
                if (!Driven || Handbrake && !front) push -= Mathf.Clamp(Speed * 4, -7, 7);
                else if (Gas == 0 && Brake == 0) push -= Mathf.Clamp(Speed, -1, 1) * 1.4f;
                rb.AddForceAtPosition(forward * push * rb.mass * .25f, hit.point + transform.up * .2f);
            }
            Grounded = touching > 1;
            if (Grounded) rb.AddForce(-transform.up * Mathf.Abs(Speed) * .25f, ForceMode.Acceleration);
            else rb.AddRelativeTorque(new Vector3(0, SteerInput * 1.5f, 0), ForceMode.Acceleration);
        }

        float Radius(int i) => i < 2 ? frontRadius : rearRadius;
        float Room(int i) => i < 2 ? roomFront : roomRear;

        // The damper uses contact velocity, so acquiring a ray after a jump
        // does not differentiate a fictitious previous compression of zero.
        static float BumpStop(float rise, float room)
        {
            float t = Mathf.Clamp01(3 * rise / room - 2);
            return 32 * t * t;
        }

        // Resolve overtravel along the four parallel spring axes. Only cancel
        // velocity into the stop. A positional error must never become a kick.
        void SeatWheels(bool mayPush)
        {
            Vector3 up = transform.up;
            float correction = 0;
            for (int i = 0; i < 4; i++)
            {
                var home = wheelHome[i];
                var top = transform.TransformPoint(home) + up * springLength;
                float radius = Radius(i);
                float reach = radius + springLength * 1.5f;
                bool hitRoad = Physics.Raycast(top, -up, out hits[i], reach, ground, QueryTriggerInteraction.Ignore);
                float rise = hitRoad ? Vector3.Dot(hits[i].point + up * radius - transform.TransformPoint(home), up)
                                     : -springLength * .5f;
                heights[i] = rise;
                correction = Mathf.Max(correction, rise - Room(i));
            }
            if (correction > 0 && mayPush)
            {
                // Rigidbody.position alone leaves the visible transform at
                // the old height until the following physics step.
                rb.position += correction * up;
                transform.position = rb.position;
                float closing = Vector3.Dot(rb.linearVelocity, up);
                if (closing < 0) rb.linearVelocity -= closing * up;
            }
            for (int i = 0; i < 4; i++)
            {
                heights[i] -= correction;
                if (wheels[i] != null)
                    wheels[i].localPosition = wheelHome[i] + Vector3.up * Mathf.Max(-springLength * .5f, heights[i]);
            }
        }

        // Between two physics steps only the wheels are placed. Moving the car here would jerk it forward at high speed,
        // because what is seen lies a little behind the real place.
        void LateUpdate() => SeatWheels(false);

        internal bool ProtectArch(Vector3 worldPoint)
        {
            var p = transform.InverseTransformPoint(worldPoint);
            for (int i = 0; i < 4; i++)
            {
                var d = p - wheelHome[i];
                // Protect the whole steered volume plus the maximum dent depth.
                if (Mathf.Abs(d.x) < Radius(i) + .29f && Mathf.Abs(d.z) < Radius(i) + .29f
                    && d.y < Radius(i) + Room(i) + .25f) return true;
            }
            return false;
        }
    }
}
