using UnityEngine;

namespace SheruBhai
{
    /// <summary>Easy arcade car. Four springs hold it up, tyres grip sideways, and the handbrake lets the back slide.</summary>
    public class Car : Vehicle
    {
        public Vector3 wheelCorner = new Vector3(.82f, .45f, 1.35f);
        public float springLength = .35f, spring = 32, damper = 3.6f;
        public float roomFront = .10f, roomRear = .14f;
        public float frontRadius = .35f, rearRadius = .35f;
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

        readonly float[] squash = new float[4];
        Vector3[] wheelHome;
        Transform[] wheels;

        protected override void Awake()
        {
            base.Awake();
            if (door != null) doorRest = door.localRotation;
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

            int touching = 0;
            for (int i = 0; i < 4; i++)
            {
                bool front = i < 2;
                var local = new Vector3(i % 2 == 0 ? -wheelCorner.x : wheelCorner.x, wheelCorner.y, front ? wheelCorner.z : -wheelCorner.z);
                var top = transform.TransformPoint(local);
                float radius = front ? frontRadius : rearRadius;
                float room = front ? roomFront : roomRear;
                float reach = springLength + radius;
                if (!Physics.Raycast(top, -transform.up, out var hit, reach, ground, QueryTriggerInteraction.Ignore))
                {
                    squash[i] = 0;
                    PlaceWheel(i, 0);
                    continue;
                }
                touching++;
                float press = 1 - hit.distance / reach;
                float change = (press - squash[i]) / dt;
                squash[i] = press;
                float compression = Mathf.Min(press * reach, room);
                PlaceWheel(i, hit.point + transform.up * radius, compression);
                float stopStart = room * .66f;
                float stop = compression > stopStart ? spring * 18f * (compression - stopStart) / Mathf.Max(.01f, room - stopStart) : 0;
                float lift = Mathf.Max(0, press * spring + change * damper + stop) * rb.mass * .25f;
                rb.AddForceAtPosition(hit.normal * lift, top);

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

        void PlaceWheel(int i, float up)
        {
            if (wheels[i] == null) return;
            var p = wheelHome[i];
            p.y += Mathf.Clamp(up - springLength * .55f, -springLength * .5f, springLength * .4f);
            wheels[i].localPosition = Vector3.Lerp(wheels[i].localPosition, p, .4f);
        }

        void PlaceWheel(int i, Vector3 worldCentre, float compression)
        {
            if (wheels[i] == null) return;
            Vector3 local = transform.InverseTransformPoint(worldCentre);
            var p = wheelHome[i];
            p.y = Mathf.Min(local.y, wheelHome[i].y + (i < 2 ? roomFront : roomRear));
            wheels[i].localPosition = Vector3.Lerp(wheels[i].localPosition, p, .4f);
        }
    }
}
