using UnityEngine;

namespace SheruBhai
{
    /// <summary>Camera behind Sheru or his vehicle. Drag to look around. It never goes through walls.</summary>
    [DefaultExecutionOrder(50)]                      // before Rooms and ViewKeeper, which ask what it sees
    public partial class FollowCamera : MonoBehaviour
    {
        public Transform target;
        public LayerMask walls = ~0;

        float yaw, pitch = 12, distance = 4.5f, lastTouch, shake;
        float below;                         // 0 is above the water, 1 is under it with him
        Vector2 turning;
        Vector3 smoothed;
        float room = 99;                     // how far back the walls let the camera go
        Camera cam;
        Player player;

        public float Yaw => yaw;

        /// <summary>A place to look at instead of him, for example while he sits. Null goes back to him.</summary>
        public struct Shot
        {
            public Vector3 at;                       // on the ground, in the world
            public float height, distance;
        }

        public Shot? Own;
        Vector3 aside;                               // from him to that place, so the camera glides there
        float lift;

        void Awake()
        {
            LoadViews();
            cam = GetComponent<Camera>();
            cam.nearClipPlane = .15f;
            cam.farClipPlane = 450;
        }

        public void Follow(Transform newTarget, Player owner)
        {
            player = owner;
            if (target == null)
            {
                yaw = newTarget.eulerAngles.y;
                smoothed = newTarget.position;
            }
            target = newTarget;
        }

        public void Shake(float amount) => shake = Mathf.Max(shake, amount);
        public void Snap()
        {
            smoothed = target.position;
            yaw = target.eulerAngles.y;
        }

        void LateUpdate()
        {
            cam.farClipPlane = 450 * World.Sight;
            if (target == null) return;
            float dt = Time.unscaledDeltaTime;
            var vehicle = player != null ? player.Vehicle : null;
            float changing = ChangeView(vehicle);
            var look = GameInput.TakeLook();
            if (look.sqrMagnitude > .0001f) lastTouch = Time.unscaledTime;
            // A little smoothing takes the jitter out of a finger without making the camera feel late
            turning += look;
            var now = turning * (1 - Mathf.Exp(-32 * dt));
            turning -= now;
            if (vehicle != null && shown >= 3 && !player.Climbing && Own == null)
            {
                RideView(vehicle, now, dt, changing);
                return;
            }
            ShowHands(false);
            cam.nearClipPlane = .15f;
            yaw += now.x;
            pitch = Mathf.Clamp(pitch - now.y, -15, 65);

            float speed = vehicle != null ? vehicle.Speed : 0;
            if (vehicle != null && Time.unscaledTime - lastTouch > 1.2f && Mathf.Abs(speed) > 1.5f)
            {
                float behind = target.eulerAngles.y + (speed < -1 ? 180 : 0);
                yaw = Mathf.LerpAngle(yaw, behind, 1 - Mathf.Exp(-4 * dt));
                pitch = Mathf.Lerp(pitch, 11, 1 - Mathf.Exp(-2 * dt));
            }

            if (vehicle == null && Time.unscaledTime - lastTouch > 1)
                yaw += GameInput.Move.x * 38 * dt;               // running sideways slowly brings the view around

            float size = player != null ? player.Size : 1;
            float near = range;
            var swim = player != null && vehicle == null && player.Swim.InWater ? player.Swim : null;
            float want = (vehicle != null ? vehicle.cameraDistance + speed * .035f : (swim != null ? 5 : 4.4f) * size) * near;
            if (Own != null) want = Own.Value.distance * near;
            distance = changing < 1 ? want : Mathf.Lerp(distance, want, 1 - Mathf.Exp(-5 * dt));
            float height = vehicle != null ? vehicle.cameraHeight : (swim == null ? 1.55f : swim.Under ? 1.1f : 1.95f) * size;
            float glide = 1 - Mathf.Exp(-5 * dt);
            aside = Vector3.Lerp(aside, Own != null ? Own.Value.at - target.position : Vector3.zero, glide);
            lift = Mathf.Lerp(lift, Own != null ? Own.Value.height - height : 0, glide);
            height += lift;
            var at = target.position + aside + (swim != null ? swim.CameraShift : Vector3.zero);

            // The height is smoothed more than the ground position, so bumps feel soft
            smoothed.x = at.x;
            smoothed.z = at.z;
            smoothed.y = Mathf.Lerp(smoothed.y, at.y, 1 - Mathf.Exp(-12 * dt));

            var turn = Quaternion.Euler(pitch, yaw, 0);
            var pivot = smoothed + Vector3.up * height;
            RaycastHit hit;
            if (vehicle == null)
            {
                // Over his shoulder, but not when a wall is there: a cast that starts inside a wall does not feel it
                float side = .35f * size;
                if (Physics.SphereCast(pivot, .2f, turn * Vector3.right, out hit, side, walls, QueryTriggerInteraction.Ignore)) side = hit.distance;
                pivot += turn * Vector3.right * side;
            }
            float free = Physics.SphereCast(pivot, .2f, turn * Vector3.back, out hit, distance, walls, QueryTriggerInteraction.Ignore) ? hit.distance : 99;
            // In at once, so it never looks through a wall, and back out softly, so it does not jump in small rooms
            room = free < room ? free : Mathf.Lerp(room, free, 1 - Mathf.Exp(-5 * dt));
            float d = Mathf.Min(room, distance);
            var position = pivot + turn * Vector3.back * d;
            if (vehicle == null) position += Vector3.up * .3f * size * Mathf.InverseLerp(1.8f, .6f, d);         // close by it looks over his mane
            if (shake > .001f)
            {
                position += Random.insideUnitSphere * shake * .15f;
                shake = Mathf.Lerp(shake, 0, 1 - Mathf.Exp(-6 * dt));
            }
            // The picture is either above or under the water, never half in it
            below = Mathf.MoveTowards(below, swim != null && swim.Under ? 1 : 0, dt / .45f);
            if (swim != null)
                position.y = Mathf.Lerp(Mathf.Max(position.y, swim.Surface + .3f), Mathf.Min(position.y, swim.Surface - .3f), Mathf.SmoothStep(0, 1, below));
            var travel = position - pivot;
            if ((shake > .001f || swim != null || d < 1.8f) && Physics.SphereCast(pivot, .2f, travel.normalized, out hit, travel.magnitude, walls, QueryTriggerInteraction.Ignore))
                position = pivot + travel.normalized * hit.distance;
            World.UnderWater = Waters.At(position, out float top, out _) && position.y < top - .02f && (swim != null || below > 0);
            transform.SetPositionAndRotation(position, turn);
            float fov = 60 + Mathf.Clamp(Mathf.Abs(speed) * .35f, 0, 16) + (vehicle != null && vehicle.Boosting ? 6 : 0);
            cam.fieldOfView = Mathf.Lerp(cam.fieldOfView, fov, 1 - Mathf.Exp(-4 * dt));
        }
    }
}
