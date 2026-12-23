using UnityEngine;

namespace SheruBhai
{
    /// <summary>
    /// A heavy door on a real hinge. Sheru, bikes and cars push it open from both sides. It swings, slows down
    /// and falls shut again by itself. It sleeps when nobody touches it, so it costs nothing.
    /// </summary>
    [RequireComponent(typeof(Rigidbody))]
    public class SwingDoor : MonoBehaviour
    {
        public float width = 1.7f;

        Rigidbody rb;
        HingeJoint hinge;
        float closeAt;

        void Awake()
        {
            rb = GetComponent<Rigidbody>();
            hinge = GetComponent<HingeJoint>();
            rb.centerOfMass = GetComponent<BoxCollider>().center;
            rb.solverIterations = 12;
            rb.Sleep();
        }

        /// <summary>Called while Sheru walks against the door.</summary>
        public void Push(Vector3 point, Vector3 way, float speed)
        {
            way.y = 0;
            // Pushing near the hinge still opens it, only slower, as with a real door
            float arm = Mathf.Max(.45f, Vector3.Distance(new Vector3(point.x, 0, point.z), new Vector3(transform.position.x, 0, transform.position.z)) / width);
            float side = Mathf.Sign(Vector3.Dot(Vector3.Cross(point - transform.position, way), Vector3.up));
            float want = side * Mathf.Clamp(speed / width, 1.1f, 3.2f) * arm;
            var spin = rb.angularVelocity;
            if (Mathf.Abs(spin.y) < Mathf.Abs(want) || spin.y * want < 0) rb.angularVelocity = new Vector3(0, Mathf.MoveTowards(spin.y, want, 14 * Time.deltaTime), 0);
            Hold();
        }

        void OnCollisionStay(Collision c) => Hold();

        void Hold()
        {
            closeAt = Time.time + 2.5f;
            hinge.useSpring = false;
        }

        void FixedUpdate()
        {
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
