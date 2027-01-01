using System.Collections.Generic;
using UnityEngine;

namespace SheruBhai
{
    /// <summary>
    /// A heavy door on a real hinge. Sheru, bikes and cars push it open from both sides. It swings, slows down
    /// and falls shut again by itself. Sheru can also open and close it with the door button. It sleeps when nobody touches it, so it costs nothing.
    /// </summary>
    [RequireComponent(typeof(Rigidbody))]
    public class SwingDoor : MonoBehaviour
    {
        public static readonly List<SwingDoor> All = new List<SwingDoor>();
        const float Wide = 88, HandleHeight = 1.02f;

        public float width = 1.7f;

        Rigidbody rb;
        HingeJoint hinge;
        BoxCollider box;
        Quaternion shut;
        float closeAt, goal, giveUp;
        bool driven, placeDoor;

        /// <summary>How far it stands open, in degrees. The sign says to which side.</summary>
        public float Angle => Mathf.DeltaAngle(shut.eulerAngles.y, transform.eulerAngles.y);
        public bool IsOpen => Mathf.Abs(Angle) > 20;
        /// <summary>True while the door button moves it.</summary>
        public bool Moving => driven;

        void OnEnable() => All.Add(this);
        void OnDisable() => All.Remove(this);

        void Awake()
        {
            rb = GetComponent<Rigidbody>();
            hinge = GetComponent<HingeJoint>();
            box = GetComponent<BoxCollider>();
            placeDoor = GetComponentInParent<PlaceProximity>() != null;
            shut = transform.rotation;
            rb.centerOfMass = box.center;
            rb.solverIterations = 12;
            rb.Sleep();
        }

        /// <summary>The handle on the side where somebody stands.</summary>
        public Vector3 Handle(Vector3 from)
        {
            float side = transform.InverseTransformPoint(from).z >= box.center.z ? 1 : -1;
            float handleX = placeDoor ? width - .2f : box.center.x + Mathf.Sign(box.center.x) * (box.size.x / 2 - .2f);
            return transform.TransformPoint(new Vector3(handleX, HandleHeight, box.center.z + side * box.size.z / 2));
        }

        /// <summary>From this place straight into the door.</summary>
        public Vector3 Into(Vector3 from) => transform.forward * (transform.InverseTransformPoint(from).z >= box.center.z ? -1 : 1);

        /// <summary>The closest door he can take by the handle.</summary>
        public static SwingDoor Closest(Vector3 from, float reach)
        {
            SwingDoor best = null;
            foreach (var d in All)
            {
                var way = d.Handle(from) - from;
                if (way.y < .3f || way.y > 1.9f) continue;                  // it belongs to another floor
                way.y = 0;
                if (way.magnitude >= reach) continue;
                reach = way.magnitude;
                best = d;
            }
            return best;
        }

        // Some island jambs need an asymmetric box. The latch still belongs at the
        // end of the actual leaf, independent of the clearance around the frame.
        Vector3 ShutEdge => transform.position + shut * Vector3.right * (placeDoor ? width : box.center.x * 2);

        /// <summary>The other half of a double door, or null.</summary>
        public SwingDoor Partner()
        {
            var edge = ShutEdge;
            foreach (var d in All)
                if (d != this && Vector3.Distance(d.ShutEdge, edge) < .3f) return d;
            return null;
        }

        /// <summary>Opens it away from him, or closes it.</summary>
        public void Use(bool open, Vector3 from)
        {
            float side = Mathf.Sign((Quaternion.Inverse(shut) * (from - transform.position)).z) * Mathf.Sign(box.center.x);
            if (open) Game.Instance.Door(.3f);
            goal = open ? side * Wide : 0;
            driven = true;
            giveUp = Time.time + 1.6f;
            hinge.useSpring = false;
            rb.WakeUp();
        }

        void DriveSpeed(float speed)
        {
            var spin = Vector3.up * speed;
            rb.angularVelocity = spin;
            // The island hinges are pinned to the world. Their centre of mass travels
            // in an arc. Leaving that velocity behind when braking spins the leaf
            // back up on the next physics step, especially with a narrow collider.
            if (placeDoor)
                rb.linearVelocity = Vector3.Cross(spin, rb.worldCenterOfMass - hinge.connectedAnchor);
        }

        void Drive()
        {
            float left = goal - Angle;
            bool there = Mathf.Abs(left) < 2;
            if (!there && Time.time < giveUp)
            {
                DriveSpeed(Mathf.Clamp(left * Mathf.Deg2Rad * 6, -2.4f, 2.4f));
                return;
            }
            driven = false;
            DriveSpeed(0);
            closeAt = Time.time + (goal == 0 ? 0 : 12);                     // left open, it stays open for a while
            if (goal != 0) return;
            Game.Instance.Door(.7f);
            closeAt = 0;
            hinge.useSpring = true;
        }

        /// <summary>Called while Sheru walks against the door.</summary>
        public void Push(Vector3 point, Vector3 way, float speed)
        {
            if (driven) return;
            way.y = 0;
            // Pushing near the hinge still opens it, only slower, as with a real door
            float arm = Mathf.Max(.45f, Vector3.Distance(new Vector3(point.x, 0, point.z), new Vector3(transform.position.x, 0, transform.position.z)) / width);
            float side = Mathf.Sign(Vector3.Dot(Vector3.Cross(point - transform.position, way), Vector3.up));
            float want = side * Mathf.Clamp(speed / width, 1.1f, 3.2f) * arm;
            var spin = rb.angularVelocity;
            if (Mathf.Abs(spin.y) < Mathf.Abs(want) || spin.y * want < 0) rb.angularVelocity = new Vector3(0, Mathf.MoveTowards(spin.y, want, 14 * Time.deltaTime), 0);
            Hold();
        }

        void OnCollisionStay(Collision c)
        {
            if (!driven) Hold();
        }

        void Hold()
        {
            closeAt = Mathf.Max(closeAt, Time.time + 2.5f);
            hinge.useSpring = false;
        }

        void FixedUpdate()
        {
            if (driven)
            {
                Drive();
                return;
            }
            if (hinge.useSpring || closeAt <= 0 || Time.time < closeAt) return;
            // Nobody stands in the way any more, so it falls shut
            var player = Game.Instance.player.transform.position;
            if ((player - transform.position).sqrMagnitude < (width + 1) * (width + 1)) return;
            closeAt = 0;
            rb.WakeUp();
            hinge.useSpring = true;
        }
    }
}
