using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;
#if ENABLE_INPUT_SYSTEM
using UnityEngine.InputSystem;
#endif

namespace SheruBhai.Tuning
{
    /// <summary>
    /// Tiger Bhai's workshop: stop in the garage's free bay and press WORKSHOP. It starts by itself, finds the bay (RepairBay) by itself,
    /// and gives every vehicle of Sheru the look he bought for its model. Also blows the horn.
    /// </summary>
    [DefaultExecutionOrder(-50)]                 // after Game has read the keys, before everybody who uses them, and before the camera users
    public class Workshop : MonoBehaviour
    {
        public static Workshop Now { get; private set; }

        RepairBay[] bays;
        readonly HashSet<Vehicle> seen = new HashSet<Vehicle>();
        Hud hud;
        VisualElement open, horn;
        bool touchHorn, honking;
        HornPlayer sounding;
        Vehicle source;
        WorkshopScreen screen;
        float nextLook;

        // The camera goes around the vehicle while the menu is open
        Vehicle vehicle;
        float yaw, pitch, distance, lastDrag, oldView;
        Camera eye;

        public bool IsOpen => screen != null;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Begin()
        {
            if (Game.Instance != null && Now == null) new GameObject("Workshop").AddComponent<Workshop>();
        }

        void Awake() => Now = this;
        void Start() => bays = FindObjectsByType<RepairBay>();

        /// <summary>Not a rival's, a policeman's or one that is locked.</summary>
        public static bool IsHis(Vehicle v) => v.pilot == null && !v.locked;

        void Update()
        {
            var game = Game.Instance;
            if (Time.unscaledTime > nextLook)
            {
                nextLook = Time.unscaledTime + .4f;
                seen.RemoveWhere(v => v == null);
                foreach (var v in Vehicle.All)
                {
                    if (v == null || !IsHis(v) || !seen.Add(v) || v.TryGetComponent<CustomLook>(out _)) continue;
                    var look = TuneSet.Of(TuneSet.ModelOf(v.gameObject));
                    if (!look.Stock) CustomLook.Put(v.gameObject, look);
                }
            }
            if (Hud.Now != hud && Hud.Now != null)
            {
                hud = Hud.Now;
                hud.Built += Buttons;
                if (hud.Extra != null) Buttons(hud.Extra);
            }
            if (IsOpen)
            {
                Ignore();
                if (vehicle == null || game.player.Vehicle != vehicle) Close();
                else HornInput(vehicle, screen.Look.horn);
                return;
            }
            var mine = game.player.Vehicle;
            bool here = mine != null && Mathf.Abs(mine.Speed) < .6f && InBay(mine.transform.position);
            Show(horn, mine != null);
            Show(open, here);
            if (Time.timeScale <= 0 || mine == null || game.player.PhoneOut) { Silence(); return; }
            HornInput(mine, -1);
            if (here && OpenPressed()) Open();
        }

        static void Show(VisualElement e, bool on)
        {
            if (e == null) return;
            var want = on ? DisplayStyle.Flex : DisplayStyle.None;
            if (e.style.display != want) e.style.display = want;
        }

        void Silence()
        {
            if (sounding) sounding.Release();
            sounding = null;
            source = null;
            honking = touchHorn = false;
        }

        void OnDisable() => Silence();

        void TouchHorn(bool down)
        {
            touchHorn = down;
            var player = Game.Instance.player;
            if (down && !IsOpen && Time.timeScale > 0 && player.Vehicle != null && !player.PhoneOut)
                HornInput(player.Vehicle, -1);
        }

        void HornInput(Vehicle v, int preview)
        {
            if (source && source != v) Silence();
            bool down = touchHorn, tap = false;
#if ENABLE_INPUT_SYSTEM
            var key = Keyboard.current?.hKey;
            down |= key?.isPressed == true;
            tap = key?.wasPressedThisFrame == true;
#endif
            if (!honking && (down || tap))
            {
                source = v;
                sounding = Horn.Sound(v.gameObject, preview < 0 ? Horn.Choice(v) : preview, true, preview < 0);
                honking = true;
            }
            if (!down && honking) Silence();
        }

        static bool OpenPressed()
        {
#if ENABLE_INPUT_SYSTEM
            var keys = Keyboard.current;
            return keys != null && keys.uKey.wasPressedThisFrame;
#else
            return false;
#endif
        }

        void Buttons(VisualElement layer)
        {
            layer.Add(horn = new RoundButton("horn", "HORN", null, TouchHorn).At(-264, 98, 110).Key("H"));
            layer.Add(open = new RoundButton("workshop", "TUNE", Open).At(-330, 348, 130).Key("U"));
            horn.style.display = open.style.display = DisplayStyle.None;
        }

        bool InBay(Vector3 place)
        {
            foreach (var bay in bays)
            {
                if (bay == null) continue;
                var p = bay.transform.InverseTransformPoint(place);
                if (Mathf.Abs(p.x) < bay.size.x / 2 && Mathf.Abs(p.z) < bay.size.z / 2 && p.y > -1 && p.y < bay.size.y) return true;
            }
            return false;
        }

        /// <summary>Nothing he presses in the menu may drive, get out or open the phone.</summary>
        static void Ignore()
        {
            GameInput.TakePhone();
            GameInput.TakeView();
            GameInput.TakeLook();
            GameInput.Clear();
        }

        public void Open()
        {
            var game = Game.Instance;
            if (IsOpen || game.player.Vehicle == null || Time.timeScale <= 0) return;
            Silence();
            vehicle = game.player.Vehicle;
            game.Pause(true);
            game.follow.enabled = false;
            eye = game.follow.GetComponent<Camera>();
            oldView = eye.fieldOfView;
            yaw = vehicle.transform.eulerAngles.y + 145;             // from the front corner
            pitch = 12;
            distance = vehicle is Bike ? 3.4f : 5.4f;
            lastDrag = -9;
            screen = new WorkshopScreen(this, vehicle, hud.GetComponent<UIDocument>().rootVisualElement);
        }

        public void Close()
        {
            if (!IsOpen) return;
            Silence();
            screen.Remove();
            screen = null;
            var game = Game.Instance;
            eye.fieldOfView = oldView;
            game.follow.enabled = true;
            if (vehicle != null) game.follow.Snap();
            vehicle = null;
            game.Pause(false);
        }

        public void Drag(Vector2 by)
        {
            yaw += by.x * .3f;
            pitch = Mathf.Clamp(pitch + by.y * .2f, 2, 50);
            lastDrag = Time.unscaledTime;
        }

        void LateUpdate()
        {
            if (!IsOpen || vehicle == null) return;
            float dt = Time.unscaledDeltaTime;
            if (Time.unscaledTime - lastDrag > 2.5f) yaw += 9 * dt;
            var turn = Quaternion.Euler(pitch, yaw, 0);
            var middle = vehicle.transform.position + Vector3.up * .65f;
            float free = distance;
            if (Physics.SphereCast(middle, .2f, turn * Vector3.back, out var hit, distance, Game.Instance.follow.walls, QueryTriggerInteraction.Ignore)) free = Mathf.Max(2, hit.distance);
            eye.fieldOfView = 50;
            // The menu covers the left side, so he sees the car in what is left of the screen
            float aside = Mathf.Tan(25 * Mathf.Deg2Rad) * eye.aspect * free * .34f;
            eye.transform.SetPositionAndRotation(middle + turn * new Vector3(0, 0, -free), turn);
            var from = eye.transform.position;
            float room = Physics.SphereCast(from, .2f, turn * Vector3.left, out hit, aside, Game.Instance.follow.walls, QueryTriggerInteraction.Ignore) ? hit.distance : aside;
            eye.transform.position = from + turn * Vector3.left * room;
        }

        void OnDestroy()
        {
            if (hud != null) hud.Built -= Buttons;
            if (Now == this) Now = null;
        }
    }
}
