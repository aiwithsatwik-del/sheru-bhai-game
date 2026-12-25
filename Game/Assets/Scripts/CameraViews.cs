using UnityEngine;
using UnityEngine.UIElements;

namespace SheruBhai
{
    public partial class FollowCamera
    {
        const float ChangeSeconds = .25f;
        static readonly string[] ViewKeys = { "view.foot", "view.car", "view.bike" };
        static readonly string[] ViewNames = { "Near", "Normal", "Far", "Driver's seat", "Bonnet" };
        readonly int[] choices = new int[3];
        int mode = -1, view, shown;
        bool crossing;
        float changed = -10, fromRange = 1, range = 1;
        float lookSide, lookDown;
        public SkinnedMeshRenderer hands;
        Renderer[] thirdPerson;
        bool inside;
        VisualElement shutter;

        static int ViewCount(int kind) => kind == 1 ? 5 : kind == 2 ? 4 : 3;
        static float Range(int index) => index == 0 ? .62f : index == 2 ? 1.5f : 1;
        public string ViewName => view == 3 && mode == 2 ? "Handlebar" : ViewNames[view];

        void LoadViews()
        {
            for (int i = 0; i < choices.Length; ++i)
                choices[i] = Mathf.Clamp(PlayerPrefs.GetInt(ViewKeys[i], 1), 0, ViewCount(i) - 1);
        }

        void SelectMode(Vehicle vehicle)
        {
            int next = vehicle is Car ? 1 : vehicle is Bike ? 2 : 0;
            if (next == mode) return;
            mode = next;
            view = shown = choices[mode];
            range = fromRange = Range(view);
            crossing = false;
            changed = -10;
            lookSide = lookDown = 0;
            turning = Vector2.zero;
        }

        public void NextView()
        {
            if (!isActiveAndEnabled || player == null || Time.timeScale <= 0 || Hud.Now?.Phone?.IsOpen == true) return;
            SelectMode(player.Vehicle);
            view = choices[mode] = (view + 1) % ViewCount(mode);
            PlayerPrefs.SetInt(ViewKeys[mode], view);
            PlayerPrefs.Save();
            fromRange = range;
            crossing = shown >= 3 || view >= 3;
            changed = Time.unscaledTime;
            Hud.Now?.Toast(ViewName, 1);
        }

        // Interpolate orbit distance inside the wall cast. For disjoint spaces the
        // camera eases out, changes anchors under a shutter, then eases in.
        float ChangeView(Vehicle vehicle)
        {
            SelectMode(vehicle);
            if (GameInput.TakeView()) NextView();
            float t = Mathf.Clamp01((Time.unscaledTime - changed) / ChangeSeconds);
            range = Mathf.Lerp(fromRange, Range(view), Mathf.SmoothStep(0, 1, t));
            bool special = crossing;
            if (special && shown != view && t >= .5f)
            {
                lookSide = lookDown = 0;
                turning = Vector2.zero;
                yaw = target.eulerAngles.y;
                pitch = 12;
                smoothed = target.position;
                room = 99;
            }
            if (!special || t >= .5f) shown = view;
            if (special && t < 1 && Hud.Now?.Extra != null)
            {
                if (shutter == null || shutter.parent != Hud.Now.Extra)
                {
                    shutter = new VisualElement { pickingMode = PickingMode.Ignore };
                    shutter.style.position = Position.Absolute;
                    shutter.style.left = shutter.style.right = shutter.style.bottom = shutter.style.top = -256;
                    shutter.style.backgroundColor = Color.black;
                    Hud.Now.Extra.Add(shutter);
                }
                shutter.style.opacity = Mathf.SmoothStep(0, 1, Mathf.Min(t, 1 - t) * 2.6f);
            }
            else ClearShutter();
            return t;
        }

        void ClearShutter()
        {
            shutter?.RemoveFromHierarchy();
            shutter = null;
        }

        void ShowHands(bool show)
        {
            if (inside == show || hands == null) return;
            inside = show;
            thirdPerson ??= player.model.GetComponentsInChildren<Renderer>(true);
            foreach (var r in thirdPerson)
                if (r != null && r != hands) r.forceRenderingOff = show;
            hands.enabled = show;
        }

        void OnDisable()
        {
            ShowHands(false);
            ClearShutter();
            if (cam != null) cam.nearClipPlane = .15f;
        }

        void RideView(Vehicle vehicle, Vector2 drag, float dt, float t)
        {
            lookSide = Mathf.Clamp(lookSide + drag.x, -96, 96);
            lookDown = Mathf.Clamp(lookDown - drag.y, -27, 36);
            if (Time.unscaledTime - lastTouch > 1.3f && Mathf.Abs(vehicle.Speed) > 1)
            {
                lookSide = Mathf.Lerp(lookSide, 0, 1 - Mathf.Exp(-4 * dt));
                lookDown = Mathf.Lerp(lookDown, 0, 1 - Mathf.Exp(-4 * dt));
            }
            var root = vehicle.transform;
            Vector3 point;
            float tilt;
            if (vehicle is Car car)
            {
                var c = car.cabin;
                point = shown == 4 ? new Vector3(0, c.wheel.y + .29f, c.wheel.z + .62f)
                    : new Vector3(c.hips.x, Mathf.Min(c.roof - .095f, c.wheel.y + .245f), c.hips.z - .10f);
                tilt = shown == 4 ? 6 : 15;
            }
            else
            {
                var bike = (Bike)vehicle;
                point = new Vector3(0, bike.rider.wrist.y + .34f, bike.rider.wrist.z - .36f);
                tilt = 16;
            }
            ShowHands(shown == 3);
            var turn = root.rotation * Quaternion.Euler(tilt + lookDown, lookSide, 0);
            yaw = turn.eulerAngles.y;
            cam.nearClipPlane = .06f;
            cam.fieldOfView = (shown == 4 ? 65 : 77) + Mathf.Min(8, Mathf.Abs(vehicle.Speed) * .15f);
            point.z += .07f * Mathf.Sin(t * Mathf.PI);
            var eye = root.TransformPoint(point);
            var start = root.TransformPoint(new Vector3(0, point.y, 0));
            Vector3 path = eye - start;
            if (Physics.SphereCast(start, .13f, path.normalized, out var hit, path.magnitude, walls, QueryTriggerInteraction.Ignore))
                eye = start + path.normalized * hit.distance;
            transform.SetPositionAndRotation(eye, turn);
            World.UnderWater = false;
        }
    }
}
