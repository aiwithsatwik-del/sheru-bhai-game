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
        protected override float SteerAngle => steeringLimit;
        public LayerMask ground = ~0;
        public Cabin cabin = new Cabin();           // where DriverFit puts the driver

        // The driver's door. Without a door part of its own he hops in, as before.
        public Transform door;
        public Vector3 doorAxis = Vector3.up, doorHandle;               // the handle is counted from the hinge, with the door shut
        public float doorAngle = -62;

        Quaternion doorRest;
        float doorOpen, doorGoal;
        public bool DoorMoving => !Mathf.Approximately(doorOpen, doorGoal);
        public float DoorOpen => doorOpen;
        /// <summary>1 opens it and 0 closes it. It takes a little less than half a second.</summary>
        public void MoveDoor(float to) => doorGoal = to;
        /// <summary>Outside is the handle, inside the part he pulls it shut with.</summary>
        public Vector3 Handle(bool inside) => door.TransformPoint(doorHandle + new Vector3(inside ? -.09f : 0, inside ? .02f : 0, inside ? .25f : 0));
        /// <summary>Where he stands to open it.</summary>
        public Vector3 DoorStep => transform.TransformPoint(Vector3.Scale(door.localPosition + doorHandle, new Vector3(1, 0, 1)) + new Vector3(.5f, 0, -.22f));

        protected override void Update()
        {
            base.Update();
            if (door == null || !DoorMoving) return;
            if (doorOpen <= 0) Game.Instance.Door(.35f);
            doorOpen = Mathf.MoveTowards(doorOpen, doorGoal, Time.deltaTime / .42f);
            door.localRotation = Quaternion.AngleAxis(doorAngle * Mathf.SmoothStep(0, 1, doorOpen), doorAxis) * doorRest;
            if (doorOpen <= 0) Game.Instance.Door(.8f);
        }

        readonly RaycastHit[] hits = new RaycastHit[4];
        readonly float[] heights = new float[4];
        Vector3[] wheelHome;
        Transform[] wheels;

        protected override void Awake()
        {
            base.Awake();
            if (door != null) doorRest = door.localRotation;
            // Swept collision avoids speculative contacts with low kerbs
            // outside the chassis, especially at the speed cheat's top speed.
            rb.collisionDetectionMode = CollisionDetectionMode.ContinuousDynamic;
            rb.mass = 1200;
            rb.centerOfMass = new Vector3(0, .25f, .05f);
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
            steer = SteerTo(steer, SteerInput * limit, 2.8f, dt);

            SeatWheels();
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
                float press = Mathf.Clamp01((springLength - .12f + rise) / reach);
                float closing = -Vector3.Dot(rb.GetPointVelocity(top), hit.normal);
                float lift = Mathf.Max(0, press * spring + damper * closing / reach + BumpStop(rise, Room(i)));
                rb.AddForceAtPosition(hit.normal * (lift * rb.mass * .25f), top);

                var turn = transform.rotation * Quaternion.Euler(0, front ? steer * SteerAngle : 0, 0);
                var forward = Vector3.ProjectOnPlane(turn * Vector3.forward, hit.normal).normalized;
                var side = Vector3.Cross(hit.normal, forward);
                var v = rb.GetPointVelocity(hit.point);

                // Tyres stop sideways movement. The back tyres let go with the handbrake, so the car drifts.
                float grip = front ? .92f : Handbrake && Driven ? .16f : .8f;
                float slide = -Vector3.Dot(v, side) * grip / dt;
                float most = front ? 17 : Handbrake && Driven ? 6 : 16;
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
        void SeatWheels()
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
            if (correction > 0)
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

        // Refresh after the physics step, including landings and sharp kerbs.
        void LateUpdate() => SeatWheels();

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
