using UnityEngine;

namespace SheruBhai
{
    /// <summary>Camera behind Sheru or his vehicle. Drag to look around. It never goes through walls.</summary>
    public class FollowCamera : MonoBehaviour
    {
        public Transform target;
        public LayerMask walls = ~0;

        float yaw, pitch = 12, distance = 4.5f, lastTouch, shake;
        int view;
        float below;                         // 0 is above the water, 1 is under it with him
        Vector2 turning;
        Vector3 smoothed;
        Camera cam;
        Player player;

        public float Yaw => yaw;

        void Awake()
        {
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

        public void NextView() => view = (view + 1) % 3;
        public void Shake(float amount) => shake = Mathf.Max(shake, amount);
        public void Snap()
        {
            smoothed = target.position;
            yaw = target.eulerAngles.y;
        }

        void LateUpdate()
        {
            if (target == null) return;
            float dt = Time.unscaledDeltaTime;
            var look = GameInput.TakeLook();
            if (look.sqrMagnitude > .0001f) lastTouch = Time.unscaledTime;
            // A little smoothing takes the jitter out of a finger without making the camera feel late
            turning += look;
            var now = turning * (1 - Mathf.Exp(-32 * dt));
            turning -= now;
            yaw += now.x;
            pitch = Mathf.Clamp(pitch - now.y, -15, 65);

            var vehicle = player != null ? player.Vehicle : null;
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
            float near = view == 0 ? 1 : view == 1 ? 1.5f : .62f;
            var swim = player != null && vehicle == null && player.Swim.InWater ? player.Swim : null;
            float want = (vehicle != null ? vehicle.cameraDistance + speed * .035f : (swim != null ? 5 : 4.4f) * size) * near;
            distance = Mathf.Lerp(distance, want, 1 - Mathf.Exp(-5 * dt));
            float height = vehicle != null ? vehicle.cameraHeight : (swim == null ? 1.55f : swim.Under ? 1.45f : 1.95f) * size;
            var at = target.position + (swim != null ? swim.CameraShift : Vector3.zero);

            // The height is smoothed more than the ground position, so bumps feel soft
            smoothed.x = at.x;
            smoothed.z = at.z;
            smoothed.y = Mathf.Lerp(smoothed.y, at.y, 1 - Mathf.Exp(-12 * dt));

            var turn = Quaternion.Euler(pitch, yaw, 0);
            var pivot = smoothed + Vector3.up * height;
            if (vehicle == null) pivot += turn * new Vector3(.35f * size, 0, 0);
            float d = distance;
            if (Physics.SphereCast(pivot, .2f, turn * Vector3.back, out var hit, distance, walls, QueryTriggerInteraction.Ignore))
                d = Mathf.Max(.6f, hit.distance);
            var position = pivot + turn * Vector3.back * d;
            if (shake > .001f)
            {
                position += Random.insideUnitSphere * shake * .15f;
                shake = Mathf.Lerp(shake, 0, 1 - Mathf.Exp(-6 * dt));
            }
            // The picture is either above or under the water, never half in it
            below = Mathf.MoveTowards(below, swim != null && swim.Under ? 1 : 0, dt / .45f);
            if (swim != null)
                position.y = Mathf.Lerp(Mathf.Max(position.y, swim.Surface + .3f), Mathf.Min(position.y, swim.Surface - .3f), Mathf.SmoothStep(0, 1, below));
            World.UnderWater = Waters.At(position, out float top, out _) && position.y < top - .02f && (swim != null || below > 0);
            transform.SetPositionAndRotation(position, turn);
            float fov = 60 + Mathf.Clamp(Mathf.Abs(speed) * .35f, 0, 16) + (vehicle != null && vehicle.Boosting ? 6 : 0);
            cam.fieldOfView = Mathf.Lerp(cam.fieldOfView, fov, 1 - Mathf.Exp(-4 * dt));
        }
    }
}
