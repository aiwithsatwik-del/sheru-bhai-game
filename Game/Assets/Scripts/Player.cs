using UnityEngine;

namespace SheruBhai
{
    /// <summary>Sheru on foot: walk, run, jump, dance, roar, and getting on and off vehicles.</summary>
    [RequireComponent(typeof(CharacterController))]
    public class Player : MonoBehaviour
    {
        public Transform model;
        public ClipPlayer clips;
        public FollowCamera follow;
        public float walkSpeed = 1.5f, runSpeed = 4.9f, jumpHeight = 1.3f;

        // Changed by cheats
        [System.NonSerialized] public float runBoost = 1, jumpBoost = 1;

        const float JumpPush = .38f;       // the clip crouches first, but a phone game has to jump at once

        CharacterController body;
        Vector3 velocity, heading = Vector3.forward;
        float speed, pace, leanSide, leanForward, turnSpeed, lastGround, actionUntil, nextLookAround, standUp;
        bool wasGrounded = true;
        float seated = 1;
        Vector3 seatedFrom;
        Quaternion turnedFrom = Quaternion.identity;
        RiderFit rider;
        DriverFit driver;
        HandHold hands;
        Vector3 safePlace;
        Vehicle vehicle;

        public Vehicle Vehicle => vehicle;
        /// <summary>True while he looks at his phone.</summary>
        public bool PhoneOut { get; set; }
        public Vehicle Nearby { get; private set; }
        public float Size { get; private set; } = 1;
        public float Health { get; private set; } = 100;
        public bool OnGround => body.isGrounded;

        void Awake()
        {
            body = GetComponent<CharacterController>();
            safePlace = transform.position;
            rider = model.GetComponent<RiderFit>();
            driver = model.GetComponent<DriverFit>();
            hands = model.GetComponent<HandHold>();
            Fight = gameObject.AddComponent<PlayerFight>();
            Fight.Begin(this);
        }

        void Start() => follow.Follow(transform, this);

        public void SetSize(float size)
        {
            Size = size;
            transform.localScale = Vector3.one * size;
            if (vehicle == null) Teleport(transform.position + Vector3.up * .2f, transform.rotation);
        }

        public PlayerFight Fight { get; private set; }
        public void Heal() => Health = 100;
        public void Heal(float amount) => Health = Mathf.Min(100, Health + amount);
        public float Hurt(float amount) => Health = Mathf.Max(0, Health - amount);
        public void Tell(string action) => Did?.Invoke(action);

        /// <summary>Tells quests what he just did: "roar", "dance", "punch" or "jump".</summary>
        public event System.Action<string> Did;

        public void Teleport(Vector3 position, Quaternion rotation)
        {
            body.enabled = false;
            transform.SetPositionAndRotation(position, rotation);
            body.enabled = vehicle == null;
            velocity = Vector3.zero;
        }

        /// <summary>The phone while it is open, or the keys when he stands next to something he can drive.</summary>
        HandHold.Item InHand()
        {
            if (vehicle != null || Fight.Target != null || Fight.Busy || Fight.Blocking || Time.time < actionUntil || !body.isGrounded) return HandHold.Item.None;
            return PhoneOut ? HandHold.Item.Phone : Nearby != null && pace < 3 ? HandHold.Item.Keys : HandHold.Item.None;
        }

        void Update()
        {
            if (hands != null) hands.Hold(InHand());
            if (vehicle != null)
            {
                SitDown();
                if (GameInput.TakeUse()) GetOff();
                GameInput.TakeJump();
                GameInput.TakeDance();
                GameInput.TakePunch();
                GameInput.TakeKick();
                GameInput.TakeDodge();
                if (GameInput.TakeRoar())
                {
                    Game.Instance.Roar(transform.position);
                    Did?.Invoke("roar");
                }
                return;
            }
            Nearby = Vehicle.Closest(transform.position, 3.2f + Size);
            if (GameInput.TakeUse() && Nearby != null)
            {
                GetOn(Nearby);
                return;
            }
            Walk();
            StayInWorld();
        }

        void Walk()
        {
            float dt = Time.deltaTime;
            var move = GameInput.Move;
            var forward = Quaternion.Euler(0, follow.Yaw, 0) * new Vector3(move.x, 0, move.y);
            Fight.Tick(forward);
            bool run = GameInput.Run || move.magnitude > .92f && GameInput.TouchMove != Vector2.zero;
            // A light push walks and a full push runs. In between he jogs, so the stick feels exact.
            float push = move.magnitude, goal = run ? runSpeed : GameInput.TouchMove != Vector2.zero ? Mathf.Lerp(walkSpeed * .8f, runSpeed * .8f, Mathf.InverseLerp(.35f, .92f, push)) : walkSpeed;
            float want = push < .12f ? 0 : goal * (run ? runBoost : 1) * Mathf.Sqrt(Size);
            // Close to an opponent he keeps his eyes on him and steps sideways, unless the run button takes him away
            bool guard = Fight.Target != null && !GameInput.Run;
            if (Fight.Busy || Fight.Blocking) want = 0;
            else if (guard && want > 0) want = 2;
            speed = Mathf.MoveTowards(speed, want, (want > speed ? 11 : 16) * runBoost * dt);
            float before = pace;

            if (guard && !Fight.Dizzy)
            {
                var way = Fight.Target.transform.position - transform.position;
                way.y = 0;
                if (way.sqrMagnitude > .04f) transform.rotation = Quaternion.Slerp(transform.rotation, Quaternion.LookRotation(way), 1 - Mathf.Exp(-14 * dt));
                turnSpeed = 0;
            }
            else if (forward.sqrMagnitude > .01f && !Fight.Busy)
            {
                float angle = Mathf.Atan2(forward.x, forward.z) * Mathf.Rad2Deg;
                float turned = Mathf.SmoothDampAngle(transform.eulerAngles.y, angle, ref turnSpeed, .09f);
                transform.rotation = Quaternion.Euler(0, turned, 0);
            }

            if (body.isGrounded)
            {
                lastGround = Time.time;
                if (velocity.y < 0) velocity.y = -2;
            }
            // A jump still counts for a moment after leaving the ground, so it never feels ignored
            if (GameInput.TakeJump() && !Fight.Busy && Time.time - lastGround < .15f)
            {
                velocity.y = Mathf.Sqrt(2 * jumpHeight * jumpBoost * -Physics.gravity.y) * Mathf.Sqrt(Size);
                lastGround = -1;
                actionUntil = 0;
                Did?.Invoke("jump");
                if (clips.Restart(.06f, "jump_start", "jump_air", "idle")) clips.SkipTo("jump_start", JumpPush);
            }
            velocity.y += Physics.gravity.y * dt;
            if (forward.sqrMagnitude > .01f) heading = forward.normalized;
            var step = (guard ? heading : transform.forward) * speed + Fight.Dash + Vector3.up * velocity.y;
            body.Move(step * dt);
            // What he really does, so his legs slow down when he walks into a wall
            var real = body.velocity;
            real.y = 0;
            pace = Mathf.Min(speed, Mathf.Lerp(pace, real.magnitude, 1 - Mathf.Exp(-18 * dt)));
            if (dt > 0) LeanInto((pace - before) / dt, dt);

            if (GameInput.TakeDance())
            {
                Act(6, "dance_1", "dance", "wave", "idle_look_around");
                Did?.Invoke("dance");
            }
            if (GameInput.TakeRoar())
            {
                Act(2, "roar", "lion_roar");
                Game.Instance.Roar(transform.position);
                Did?.Invoke("roar");
                Fight.Roar();
            }
            if (Fight.Busy || Fight.Blocking)
            {
                actionUntil = 0;
                return;                         // the fight chooses the clip
            }
            if (guard && body.isGrounded && Time.time > actionUntil) Guard(want > .1f);
            else Animate(want > .1f);
        }

        void OnControllerColliderHit(ControllerColliderHit hit)
        {
            if (hit.moveDirection.y < -.3f || hit.rigidbody == null) return;
            if (hit.rigidbody.TryGetComponent<SwingDoor>(out var door)) door.Push(hit.point, transform.forward, Mathf.Max(speed, 1));
        }

        /// <summary>His body tips into a turn, forward when he sets off and back when he stops.</summary>
        void LeanInto(float push, float dt)
        {
            float side = body.isGrounded ? Mathf.Clamp(-turnSpeed * Mathf.Deg2Rad * pace / Size * 1.6f, -11, 11) : 0;
            float ahead = body.isGrounded ? Mathf.Clamp(push / Size * .55f, -5, 7) : 0;
            leanSide = Mathf.Lerp(leanSide, side, 1 - Mathf.Exp(-9 * dt));
            leanForward = Mathf.Lerp(leanForward, ahead, 1 - Mathf.Exp(-7 * dt));
            model.localRotation = Quaternion.Euler(leanForward - Fight.Jolt.x, Fight.Jolt.y, leanSide);
        }

        /// <summary>Guard up, with short steps in every direction.</summary>
        void Guard(bool moving)
        {
            wasGrounded = true;
            if (!moving)
            {
                clips.Play(.15f, "fight_idle", "idle");
                return;
            }
            var local = transform.InverseTransformDirection(heading);
            string side = Mathf.Abs(local.x) > Mathf.Abs(local.z) ? local.x > 0 ? "fight_step_right" : "fight_step_left" : local.z > 0 ? "fight_step_forward" : "fight_step_back";
            if (clips.Has(side)) clips.Play(.12f, side);
            else clips.Move(pace / Size, .14f);
        }

        /// <summary>Plays a clip once. Walking away stops it.</summary>
        public void Act(float seconds, params string[] names)
        {
            if (!body.isGrounded || !clips.Restart(.15f, names)) return;
            actionUntil = Time.time + seconds;
        }

        void Animate(bool moving)
        {
            bool grounded = body.isGrounded || Time.time - lastGround < .1f;
            if (grounded && !wasGrounded && velocity.y < -3)
            {
                follow.Shake(Mathf.Clamp(-velocity.y * .03f, 0, 1) * Size);
                if (clips.Restart(.05f, "jump_land")) standUp = Time.time + .25f;
            }
            wasGrounded = grounded;
            if (!grounded)
            {
                if (velocity.y < 0 || clips.Finished) clips.Play(.15f, "jump_air", "idle");
                return;
            }
            if (moving) actionUntil = standUp = 0;
            if (Time.time < actionUntil || Time.time < standUp) return;
            if ((moving || pace > .4f) && clips.Move(pace / Size, .14f))
            {
                nextLookAround = Time.time + 9;
                return;
            }
            if (Time.time > nextLookAround && clips.Has("idle_look_around"))
            {
                nextLookAround = Time.time + 14;
                Act(4, "idle_look_around");
                return;
            }
            clips.Play(.25f, "idle", "breathing");
            clips.SetSpeed(1);
        }

        /// <summary>A short hop from where he stood to the seat.</summary>
        void SitDown()
        {
            if (seated >= 1) return;
            seated = Mathf.Min(1, seated + Time.deltaTime / .35f);
            float t = Mathf.SmoothStep(0, 1, seated);
            transform.localPosition = Vector3.Lerp(seatedFrom, Vector3.zero, t) + Vector3.up * Mathf.Sin(t * Mathf.PI) * .3f;
            transform.localRotation = Quaternion.Slerp(turnedFrom, Quaternion.identity, t);
        }

        void GetOn(Vehicle v)
        {
            vehicle = v;
            Nearby = null;
            body.enabled = false;
            speed = pace = leanSide = leanForward = 0;
            model.localRotation = Quaternion.identity;
            transform.SetParent(v.seat, true);
            seatedFrom = transform.localPosition;
            turnedFrom = transform.localRotation;
            seated = 0;
            transform.localScale = Vector3.one;
            model.gameObject.SetActive(!v.hidesDriver);
            if (!clips.Play(.25f, v.rideClips))
            {
                Debug.LogWarning($"SHERU: the clip {v.rideClips[0]} is missing, so he stands on the {v.name}. Run menu Sheru > 1 again.");
                clips.Play(.1f, "idle");
            }
            clips.SetSpeed(1);
            if (hands != null) hands.Drop();
            if (rider != null && v is Bike bike) rider.Mount(bike);
            if (driver != null && v is Car car && !v.hidesDriver) driver.Mount(car);
            v.StartDriving(this);
            follow.Follow(v.transform, this);
            GameInput.Clear();
        }

        public void GetOff()
        {
            var v = vehicle;
            if (v == null || Mathf.Abs(v.Speed) > 6) return;
            vehicle = null;
            if (rider != null) rider.Dismount();
            if (driver != null) driver.Dismount();
            v.StopDriving();
            transform.SetParent(null, true);
            model.gameObject.SetActive(true);
            transform.localScale = Vector3.one * Size;
            // Use the left side, or the right side if something is in the way
            var side = -v.transform.right * v.exitDistance;
            if (Physics.CheckSphere(v.transform.position + side + Vector3.up, .4f, ~0, QueryTriggerInteraction.Ignore)) side = -side;
            var place = v.transform.position + side + Vector3.up * .3f;
            Teleport(place, Quaternion.Euler(0, v.transform.eulerAngles.y, 0));
            follow.Follow(transform, this);
            GameInput.Clear();
        }

        void StayInWorld()
        {
            if (body.isGrounded && transform.position.y > .02f && Time.frameCount % 30 == 0) safePlace = transform.position;
            if (transform.position.y < World.SeaLevel - .9f || transform.position.y < -20) Teleport(safePlace + Vector3.up * .3f, transform.rotation);
        }
    }

    /// <summary>How fast each moving clip was animated, in metres per second. These come from clips.csv.</summary>
    public static class ClipSpeeds
    {
        public static float Walk = 1.22f, Run = 2.8f, Sprint = 4.3f;

        /// <summary>Reads lines such as "sheru_walk,...". The column that names speed is found from the first line.</summary>
        public static void Read(string csv)
        {
            var lines = csv.Split('\n');
            if (lines.Length < 2) return;
            var head = lines[0].Split(',');
            int column = System.Array.FindIndex(head, h => h.ToLowerInvariant().Contains("speed") || h.ToLowerInvariant().Contains("m/s"));
            if (column < 0) return;
            foreach (var line in lines)
            {
                var cells = line.Split(',');
                if (cells.Length <= column || !float.TryParse(cells[column].Trim(), System.Globalization.NumberStyles.Float,
                    System.Globalization.CultureInfo.InvariantCulture, out var value) || value <= .1f) continue;
                var name = ClipPlayer.ShortName(cells[0].Trim().Replace(".fbx", ""));
                if (name == "walk") Walk = value;
                else if (name == "run") Run = value;
                else if (name == "sprint") Sprint = value;
            }
        }
    }
}
