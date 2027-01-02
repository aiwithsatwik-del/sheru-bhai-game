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
        public float walkSpeed = 1.65f, runSpeed = 4.9f, jumpHeight = 1.3f;

        // Changed by cheats
        [System.NonSerialized] public float runBoost = 1, jumpBoost = 1;

        // Seconds in jump_start: his feet leave the ground, and where a jump on the move begins. Standing still he crouches first.
        // On the move, or when the stick is pushed during the crouch, he jumps at once. Tools/retarget_jump.py makes the clip.
        const float JumpWindUp = 10 / 30f, JumpPush = .27f;

        CharacterController body;
        Vector3 velocity, heading = Vector3.forward;
        float speed, pace, leanSide, leanForward, turnSpeed, lastGround, actionUntil, nextLookAround, standUp, launch;
        bool wasGrounded = true;
        float seated = 1;
        Vector3 seatedFrom;
        Quaternion turnedFrom = Quaternion.identity;
        RiderFit rider;
        Transform spine, head;
        Quaternion spineRest, headRest;
        bool leaning, walking;
        DriverFit driver;
        HandHold hands;
        Vector3 safePlace;
        Vehicle vehicle;

        // Doors
        SwingDoor usedDoor, otherDoor, pushedDoor;
        float doorUntil, pushedUntil;
        Car boarding, closing;                          // the car he walks to, and the one whose door he is shutting from outside
        Bike climbing;                                  // the bike he walks to
        readonly System.Collections.Generic.List<Vector3> path = new System.Collections.Generic.List<Vector3>();
        float boardClock, leaveClock = -1, gripClock;
        bool throughDoor, steppingOut;                  // he climbs in or out through the open door
        Vector3 climbFrom;                              // where he stood, in the car's own metres

        public Vehicle Vehicle => vehicle;
        /// <summary>He is getting into a car or out of it through its door.</summary>
        public bool Climbing => throughDoor || leaveClock >= 0;
        /// <summary>True while his phone is open. The game goes on, so he can walk and drive with it.</summary>
        public bool PhoneOut { get; set; }
        /// <summary>He needs his hands, so the phone has to go away.</summary>
        public event System.Action PhoneDropped;
        public Vehicle Nearby { get; private set; }
        /// <summary>A house door he can open or close.</summary>
        public SwingDoor NearDoor { get; private set; }
        public float Size { get; private set; } = 1;
        public float Health { get; private set; } = 100;
        public bool OnGround => body.isGrounded;

        void Awake()
        {
            body = GetComponent<CharacterController>();
            safePlace = transform.position;
            rider = model.GetComponent<RiderFit>();
            var animator = model.GetComponent<Animator>();
            if (animator != null && animator.isHuman)
            {
                spine = animator.GetBoneTransform(HumanBodyBones.Spine);
                head = animator.GetBoneTransform(HumanBodyBones.Head);
            }
            driver = model.GetComponent<DriverFit>();
            hands = model.GetComponent<HandHold>();
            Fight = gameObject.AddComponent<PlayerFight>();
            Fight.Begin(this);
            Swim = gameObject.AddComponent<Swimming>();
            Swim.Begin(this);
        }

        void Start()
        {
            // ClipPlayer normally culls off-camera actors. Keep the player's
            // pose advancing even when a corner briefly hides him from view.
            var animator = model.GetComponent<Animator>();
            if (animator != null) animator.cullingMode = AnimatorCullingMode.AlwaysAnimate;
            follow.Follow(transform, this);
        }

        public void SetSize(float size)
        {
            Size = size;
            transform.localScale = Vector3.one * size;
            if (vehicle == null) Teleport(transform.position + Vector3.up * .2f, transform.rotation);
        }

        public PlayerFight Fight { get; private set; }
        public Swimming Swim { get; private set; }
        /// <summary>The last place where he stood on dry land.</summary>
        public Vector3 LastDry => safePlace;
        public void Heal() => Health = 100;
        public void Heal(float amount) => Health = Mathf.Min(100, Health + amount);
        public float Hurt(float amount) => Health = Mathf.Max(0, Health - amount);
        public void Tell(string action) => Did?.Invoke(action);

        /// <summary>Tells quests what he just did: "roar", "dance", "punch" or "jump".</summary>
        public event System.Action<string> Did;

        public void Teleport(Vector3 position, Quaternion rotation)
        {
            turnSpeed = curve = leanSide = leanForward = 0;
            walking = false;
            StopBoarding();
            Swim.Leave();
            IslandLand.Need(position);
            body.enabled = false;
            transform.SetPositionAndRotation(position, rotation);
            body.enabled = vehicle == null;
            velocity = Vector3.zero;
            Moved?.Invoke();
        }

        /// <summary>He was put somewhere else at once, for example home after the sea.</summary>
        public event System.Action Moved;

        /// <summary>Sitting and sleeping. Called each frame when he is on foot and dry. While it returns true he does not walk or fight.</summary>
        public System.Func<bool> Rest;
        /// <summary>He sits or lies now.</summary>
        public bool Resting { get; private set; }

        /// <summary>The phone while it is open, or the keys when he stands next to something he can drive.</summary>
        HandHold.Item InHand()
        {
            if (Resting) return PhoneOut ? HandHold.Item.Phone : HandHold.Item.None;
            if (Swim.InWater || vehicle != null || boarding != null || climbing != null || closing != null || Time.time < doorUntil || Time.time < pushedUntil || Fight.Target != null || Fight.Busy || Fight.Blocking || Time.time < actionUntil) return HandHold.Item.None;
            if (PhoneOut) return HandHold.Item.Phone;
            return !body.isGrounded ? HandHold.Item.None : Nearby != null && pace < 3 ? HandHold.Item.Keys : HandHold.Item.None;
        }

        void Update()
        {
            RestoreLean();
            walking = false;
            if (PhoneOut && Time.timeScale > 0 && vehicle == null && (Swim.InWater || Fight.Busy || Fight.Dizzy)) PhoneDropped?.Invoke();
            var item = InHand();
            if (hands != null) hands.Hold(item);
            clips.Phone = item == HandHold.Item.Phone;
            if (driver != null) driver.Texting = PhoneOut;
            Resting = false;
            if (vehicle != null)
            {
                SitDown();
                CarDoor();
                if (rider != null && rider.IsOff) StepOut();
                if (vehicle == null) return;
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
            if (boarding != null || climbing != null)
            {
                Nearby = null;
                NearDoor = null;
                if (boarding != null) Board();
                else WalkToBike();
                return;
            }
            if (Swim.Tick(velocity.y, body.enabled && body.isGrounded))
            {
                StandStill();
                return;
            }
            if (Rest != null && Rest())
            {
                Resting = true;
                StandStill();
                // What he pressed while he sat must not happen when he gets up
                GameInput.TakeUse();
                GameInput.TakeJump();
                GameInput.TakeDance();
                GameInput.TakePunch();
                GameInput.TakeKick();
                GameInput.TakeDodge();
                GameInput.TakeRoar();
                return;
            }
            Nearby = Vehicle.Closest(transform.position, 3.2f + Size);
            NearDoor = Nearby == null && Fight.Target == null && !Fight.Dizzy ? SwingDoor.Closest(transform.position, 1.25f * Mathf.Max(1, Size)) : null;
            if (GameInput.TakeUse())
            {
                if (Nearby is Car c && c.door != null && !c.hidesDriver && FitsDoor && body.isGrounded)
                {
                    StartBoarding(c);
                    return;
                }
                if (Nearby is Bike b && rider != null && rider.ClimbsOn(b) && Size < 1.25f && body.isGrounded)
                {
                    StartClimbing(b);
                    return;
                }
                if (Nearby != null)
                {
                    GetOn(Nearby);
                    return;
                }
                if (NearDoor != null) UseDoor(NearDoor);
            }
            HandsOnDoors();
            Walk();
            StayInWorld();
        }

        void StandStill()
        {
            Nearby = null;
            NearDoor = null;
            closing = null;
            velocity = Vector3.zero;
            speed = pace = turnSpeed = leanSide = leanForward = 0;
            actionUntil = standUp = launch = 0;
            wasGrounded = true;
            step = null;
            backwards = false;
            wanted = curve = 0;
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
            want *= Swim.WadeSpeed;
            bool free = !guard && !Fight.Busy && !Fight.Blocking && !Fight.Dizzy && launch <= 0 && Time.time - lastGround < .12f && velocity.y <= 0 && Swim.WadeSpeed > .9f && Time.time >= actionUntil;
            Backwards(move, forward, ref want, run, free);
            var slide = Steps(forward, want, run, free, dt);
            wanted = want;
            speed = Mathf.MoveTowards(speed, want, (want > speed ? 11 : 16) * runBoost * dt);
            float before = pace;
            float yawRate = 0;

            if (guard && !Fight.Dizzy)
            {
                var way = Fight.Target.transform.position - transform.position;
                way.y = 0;
                if (way.sqrMagnitude > .04f) transform.rotation = Quaternion.Slerp(transform.rotation, Quaternion.LookRotation(way), 1 - Mathf.Exp(-14 * dt));
                turnSpeed = 0;
            }
            else if (step == null && forward.sqrMagnitude > .01f && !Fight.Busy)
            {
                float angle = Mathf.Atan2(forward.x, forward.z) * Mathf.Rad2Deg + (backwards ? 180 : 0);
                float yaw = transform.eulerAngles.y;
                float turned = Mathf.SmoothDampAngle(yaw, angle, ref turnSpeed, .09f);
                if (dt > 0 && !backwards && free && Mathf.Abs(Mathf.DeltaAngle(yaw, angle)) > .35f)
                    yawRate = Mathf.DeltaAngle(yaw, turned) / dt;
                transform.rotation = Quaternion.Euler(0, turned, 0);
            }
            else turnSpeed = 0;

            if (body.isGrounded)
            {
                lastGround = Time.time;
                if (velocity.y < 0) velocity.y = -2;
            }
            // A jump still counts for a moment after leaving the ground, so it never feels ignored
            if (GameInput.TakeJump() && launch <= 0 && !Fight.Busy && Time.time - lastGround < .15f)
            {
                if (PhoneOut) PhoneDropped?.Invoke();
                step = null;
                actionUntil = 0;
                bool still = want <= 0 && pace < .4f && !guard && body.isGrounded;
                if (clips.Restart(.06f, "jump_start", "jump_air", "idle") && !still) clips.SkipTo("jump_start", JumpPush);
                launch = still && clips.Playing == "jump_start" ? Time.time + JumpWindUp : Time.time;
                standUp = launch;
            }
            if (launch > 0 && (Fight.Busy || Fight.Dizzy || guard && launch > Time.time)) launch = 0;       // a hit or a punch ends the crouch
            if (launch > 0 && (Time.time >= launch || want > 0))
            {
                if (Time.time < launch) clips.SkipTo("jump_start", JumpWindUp);
                launch = 0;
                velocity.y = Mathf.Sqrt(2 * jumpHeight * jumpBoost * -Physics.gravity.y) * Mathf.Sqrt(Size);
                lastGround = -1;
                Did?.Invoke("jump");
            }
            velocity.y += Physics.gravity.y * dt;
            if (forward.sqrMagnitude > .01f) heading = forward.normalized;
            var go = step != null ? Vector3.zero : (guard ? heading : backwards ? -transform.forward : transform.forward) * speed;
            body.Move((go + Fight.Dash + Vector3.up * velocity.y) * dt + (step != null ? slide : Vector3.zero));
            // What he really does, so his legs slow down when he walks into a wall
            var real = body.velocity;
            real.y = 0;
            if (step != null) speed = pace = step.stops ? 0 : walkSpeed * Mathf.Sqrt(Size);
            else pace = Mathf.Min(speed, Mathf.Lerp(pace, real.magnitude, 1 - Mathf.Exp(-18 * dt)));
            if (dt > 0) LeanInto(yawRate, step != null || backwards ? 0 : (pace - before) / dt, dt);
            curve = Mathf.Lerp(curve, Mathf.Clamp(yawRate / 70, -1, 1), 1 - Mathf.Exp(-10 * dt));
            if (Mathf.Abs(curve) < .001f) curve = 0;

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

        // ------------------------------------------------------------ steps that a clip leads

        const float BackSpeed = 1.05f;          // walk_back was made for this pace
        StepPath step;
        float stepClock, stepRate, wanted, curve;
        Quaternion stepFrom;
        bool backwards;

        /// <summary>
        /// From standing with his back to the camera, pulling back walks him backwards. With run, or while he already walks, he turns round.
        /// </summary>
        void Backwards(Vector2 move, Vector3 forward, ref float want, bool run, bool free)
        {
            bool pulls = want > 0 && !run && move.y < -.4f && Mathf.Abs(move.x) < .7f;
            if (!backwards)
            {
                backwards = pulls && free && step == null && pace < .3f && clips.Has("walk_back") && Vector3.Angle(transform.forward, forward) > 130;
                if (!backwards) return;
                speed = 0;
            }
            if (!free || want > 0 && !pulls || want <= 0 && speed < .05f)
            {
                backwards = false;
                speed = pace = 0;
            }
            else if (want > 0) want = BackSpeed * Mathf.Sqrt(Size);
        }

        /// <summary>
        /// Turning round and stopping while he walks. The clip leads: this gives how far he moves in this frame and turns him,
        /// so the foot he stands on does not slide.
        /// </summary>
        Vector3 Steps(Vector3 forward, float want, bool run, bool free, float dt)
        {
            if (step != null && (!free || clips.Playing != step.clip || step.stops && want > 0)) step = null;
            if (step == null)
            {
                float most = 2.4f * Mathf.Sqrt(Size);
                if (!free || backwards || pace < .9f * Mathf.Sqrt(Size) || pace > most) return Vector3.zero;
                StepPath next = null;
                if (want <= 0 && wanted > 0) next = StepPath.Nearest(clips.Stride, StepPath.Stop, StepPath.StopRight);
                else if (want > 0 && !run)
                {
                    float angle = Vector3.SignedAngle(transform.forward, forward, Vector3.up);
                    if (Mathf.Abs(angle) > 165) next = StepPath.Nearest(clips.Stride, StepPath.TurnLeft, StepPath.TurnRight);
                    else if (Mathf.Abs(angle) > 135) next = angle < 0 ? StepPath.TurnLeft : StepPath.TurnRight;
                }
                if (next == null || !clips.Has(next.clip) || !clips.Restart(.12f, next.clip)) return Vector3.zero;
                step = next;
                stepClock = 0;
                stepRate = step.stops ? 1.1f : 1.2f;
                stepFrom = transform.rotation;
                turnSpeed = 0;
            }
            clips.SetSpeed(stepRate);
            var was = step.At(stepClock);
            stepClock += dt * stepRate;
            var now = step.At(stepClock);
            transform.rotation = stepFrom * Quaternion.Euler(0, now.y, 0);
            var moved = stepFrom * new Vector3(now.x - was.x, 0, now.z - was.z) * Size;
            if (stepClock < step.Length) return moved;
            if (!step.stops)
            {
                clips.GoOnFrom(step.ends);
                speed = pace = walkSpeed * Mathf.Sqrt(Size);
            }
            else speed = pace = 0;
            step = null;
            return moved;
        }

        void OnControllerColliderHit(ControllerColliderHit hit)
        {
            if (hit.moveDirection.y < -.3f || hit.rigidbody == null) return;
            if (hit.rigidbody.TryGetComponent<SwingDoor>(out var door))
            {
                door.Push(hit.point, transform.forward, Mathf.Max(speed, 1));
                pushedDoor = door;
                pushedUntil = Time.time + .2f;
            }
        }

        // ------------------------------------------------------------ doors

        /// <summary>Opens or closes a house door by hand. A double door takes both hands.</summary>
        void UseDoor(SwingDoor d)
        {
            bool open = !d.IsOpen;
            usedDoor = d;
            otherDoor = d.Partner();
            if (otherDoor != null && otherDoor.IsOpen == open) otherDoor = null;
            d.Use(open, transform.position);
            if (otherDoor != null) otherDoor.Use(open, transform.position);
            doorUntil = Time.time + .9f;
            Act(.8f, open ? "door_open" : "door_close");             // ChatGPT's clip, once it is there. The hands find the handle without it.
        }

        void HandsOnDoors()
        {
            if (closing != null)
            {
                // Outside a car he pushes the door shut behind him
                closing.MoveDoor(0);
                if (!closing.DoorMoving || Vector3.Distance(transform.position, closing.DoorBack) > 1.3f) closing = null;
                else
                {
                    if (hands != null) hands.Reach(true, closing.Handle, closing.IntoDoor, false);
                    // His whole body follows the door, not only his arm
                    var way = Vector3.ProjectOnPlane(closing.Handle - transform.position, Vector3.up);
                    if (pace < .3f && way.sqrMagnitude > .01f) transform.rotation = Quaternion.RotateTowards(transform.rotation, Quaternion.LookRotation(way), 200 * Time.deltaTime);
                }
            }
            if (hands == null) return;
            if (Time.time < doorUntil && usedDoor != null)
            {
                Touch(usedDoor, otherDoor == null ? (bool?)null : IsRight(usedDoor.Handle(transform.position)), true);
                if (otherDoor != null) Touch(otherDoor, !IsRight(usedDoor.Handle(transform.position)), true);
            }
            else if (Time.time < pushedUntil && pushedDoor != null) Touch(pushedDoor, null, false);
        }

        bool IsRight(Vector3 place) => transform.InverseTransformPoint(place).x >= 0;

        void Touch(SwingDoor d, bool? right, bool grip)
        {
            var at = d.Handle(transform.position);
            if (transform.InverseTransformPoint(at).z < 0) return;                       // never behind his back
            if (!grip) at = Vector3.Lerp(at, transform.position + transform.forward * .5f, .3f) + Vector3.up * (.15f * Size);
            hands.Reach(right ?? IsRight(at), at, d.Into(transform.position), grip);
        }

        /// <summary>A giant or a tiny Sheru cannot use the handle.</summary>
        bool FitsDoor => Size > .8f && Size < 1.25f;

        /// <summary>He walks around the car to the driver's door on the right. Moving the stick calls it off.</summary>
        void StartBoarding(Car c)
        {
            boarding = c;
            closing = null;
            boardClock = gripClock = 0;
            path.Clear();
            var here = c.transform.InverseTransformPoint(transform.position);
            if (here.x < 1)
            {
                float end = here.z >= 0 ? 2.95f : -2.95f;
                if (Mathf.Abs(here.z) < 2.6f) path.Add(new Vector3(Mathf.Min(here.x, -1.5f), 0, end));
                path.Add(new Vector3(1.5f, 0, end));
            }
        }

        void StopBoarding()
        {
            if (boarding != null) boarding.MoveDoor(0);
            boarding = null;
            climbing = null;
        }

        /// <summary>He goes to the left side of the bike and stands next to the seat, where the clip of getting on begins.</summary>
        void StartClimbing(Bike b)
        {
            climbing = b;
            closing = null;
            boardClock = 0;
            path.Clear();
            var here = b.transform.InverseTransformPoint(transform.position);
            if (here.x < -.4f) return;
            float end = here.z >= 0 ? 1.55f : -1.55f;
            if (Mathf.Abs(here.z) < 1.3f) path.Add(new Vector3(Mathf.Max(here.x, .8f), 0, end));
            path.Add(new Vector3(-.75f, 0, end));
        }

        void WalkToBike()
        {
            var b = climbing;
            IgnoreActions();
            if (b.Driven || GameInput.TakeUse() || GameInput.Move.magnitude > .5f && boardClock > .3f || Fight.Target != null)
            {
                climbing = null;
                return;
            }
            boardClock += Time.deltaTime;
            var way = (path.Count > 0 ? b.transform.TransformPoint(path[0]) : b.Step) - transform.position;
            way.y = 0;
            if (path.Count > 0 && way.magnitude < .35f)
            {
                path.RemoveAt(0);
                return;
            }
            if (boardClock > 4.5f)                              // something stands in the way
            {
                climbing = null;
                GetOn(b);
                return;
            }
            if (path.Count > 0 || way.magnitude > .15f)
            {
                StepTowards(way, path.Count > 0);
                return;
            }
            speed = pace = 0;
            var face = Quaternion.Euler(0, b.transform.eulerAngles.y, 0);
            transform.rotation = Quaternion.RotateTowards(transform.rotation, face, 420 * Time.deltaTime);
            clips.Play(.12f, "idle", "breathing");
            if (Quaternion.Angle(transform.rotation, face) > 3) return;
            climbing = null;
            GetOn(b, true);
        }

        void StepTowards(Vector3 way, bool far)
        {
            float dt = Time.deltaTime;
            speed = Mathf.MoveTowards(speed, far ? 3.4f : Mathf.Clamp(way.magnitude * 4, .9f, 3), 11 * dt);
            transform.rotation = Quaternion.Slerp(transform.rotation, Quaternion.LookRotation(way), 1 - Mathf.Exp(-12 * dt));
            body.Move(Vector3.ClampMagnitude(way.normalized * speed * dt, way.magnitude) + Vector3.down * 4 * dt);
            pace = speed;
            clips.Move(pace / Size, .14f);
        }

        static void IgnoreActions()
        {
            GameInput.TakeJump();
            GameInput.TakePunch();
            GameInput.TakeKick();
            GameInput.TakeDodge();
            GameInput.TakeDance();
            GameInput.TakeRoar();
        }

        void Board()
        {
            float dt = Time.deltaTime;
            var c = boarding;
            IgnoreActions();
            if (GameInput.TakeUse() || GameInput.Move.magnitude > .5f && boardClock > .3f && c.DoorOpen <= 0 || Fight.Target != null)
            {
                StopBoarding();
                return;
            }
            boardClock += dt;
            var goal = path.Count > 0 ? c.transform.TransformPoint(path[0]) : c.DoorStep;
            var way = goal - transform.position;
            way.y = 0;
            bool there = path.Count == 0 && way.magnitude < .12f;
            if (!there && c.DoorOpen <= 0 && !c.DoorMoving)
            {
                if (path.Count > 0 && way.magnitude < .35f)
                {
                    path.RemoveAt(0);
                    return;
                }
                if (boardClock > 4.5f)                      // something stands in the way
                {
                    boarding = null;
                    GetOn(c);
                    return;
                }
                StepTowards(way, path.Count > 0);
                return;
            }
            // At the door: his right hand takes the handle and the door comes with it
            speed = pace = 0;
            var face = Quaternion.LookRotation(Vector3.ProjectOnPlane(c.transform.forward - c.transform.right * .9f, Vector3.up));
            transform.rotation = Quaternion.Slerp(transform.rotation, face, 1 - Mathf.Exp(-14 * dt));
            if (!c.DoorMoving && c.DoorOpen <= 0) boardClock = 0;
            clips.Play(.2f, "idle", "breathing");
            if (c.DoorOpen <= 0 && !c.DoorMoving && !c.DoorHasRoom(this))
            {
                boarding = null;                        // the door cannot open here, so he hops in as on a bike
                GetOn(c);
                return;
            }
            // First his hand closes around the handle, then the door comes
            if (Quaternion.Angle(transform.rotation, face) < 25) gripClock += dt;
            if (gripClock > .3f) c.MoveDoor(1);
            if (hands != null && c.DoorOpen < c.DoorHeld) hands.Reach(true, c.Handle, c.IntoDoor, true);
            StepBack(c);
            if (!c.DoorReady) return;
            boarding = null;
            GetOn(c, false, true);
        }

        /// <summary>Two short steps, left and then right, away from the door that swings open.</summary>
        void StepBack(Car c)
        {
            float t = c.SteppedBack;
            Vector3 from = c.DoorStep, whole = c.DoorBack - from;
            var way = from + whole * t - transform.position;
            way.y = 0;
            body.Move(way + Vector3.down * (2 * Time.deltaTime));
            if (hands == null || t <= 0 || t >= 1) return;
            float left = Mathf.Clamp01(t / .55f), right = Mathf.Clamp01((t - .45f) / .55f);
            Vector3 Foot(float own) => whole * (Mathf.SmoothStep(0, 1, own) - t) + Vector3.up * (.07f * Mathf.Sin(own * Mathf.PI));
            hands.Step(Foot(left), Foot(right));
        }

        const float ClimbIn = 1.15f, ClimbOut = 1.05f;

        /// <summary>Between standing beside the open door (0) and sitting (1). DriverFit moves his body, this moves the place he belongs to.</summary>
        void PlaceInCar(Car c, float u)
        {
            float Part(float a, float b) => Mathf.SmoothStep(0, 1, Mathf.InverseLerp(a, b, u));
            driver.Seated = u;
            float whole = c.seat.lossyScale.x;
            transform.position = c.transform.TransformPoint(Vector3.Lerp(climbFrom, c.transform.InverseTransformPoint(c.seat.position), Part(.25f, .95f)));
            transform.rotation = c.transform.rotation * Quaternion.Euler(0, DriverFit.StandTurn * (1 - Part(0, .3f)), 0);
            transform.localScale = Vector3.one * (Mathf.Lerp(Size, whole, Part(.15f, .85f)) / whole);
            clips.Play(.25f, u > .4f ? c.rideClips : Standing);
        }

        static readonly string[] Standing = { "idle", "breathing" };

        /// <summary>While he sits: he pulls the door shut after getting in, and pushes it open before getting out.</summary>
        void CarDoor()
        {
            if (!(vehicle is Car c) || c.door == null) return;
            if (leaveClock >= 0)
            {
                leaveClock += Time.deltaTime;
                if (!steppingOut)
                {
                    if (c.DoorOpen < .45f) driver.HoldDoor(c.InnerHandle);
                    if (leaveClock > .2f) c.MoveDoor(1);
                    bool stands = Mathf.Abs(c.Speed) < .6f;
                    if (!(c.DoorReady && stands) && leaveClock < 4) return;
                    steppingOut = true;
                    climbFrom = c.BackPlace;
                    seated = 1;
                }
                seated = Mathf.Max(0, seated - Time.deltaTime / ClimbOut);
                PlaceInCar(c, seated);
                if (seated <= 0) StepOut();
                return;
            }
            if (seated < 1 || c.DoorOpen <= 0) return;
            // He leans out with his arm stretched, and the door is on its way when his hand gets it
            gripClock += Time.deltaTime;
            if (gripClock > .22f) c.MoveDoor(0);
            if (driver != null) driver.HoldDoor(c.InnerHandle);
        }

        /// <summary>His body tips into a turn, forward when he sets off and back when he stops.</summary>
        void LeanInto(float yawRate, float push, float dt)
        {
            // Positive yaw bends right, which is negative roll around the forward axis.
            // Bound a sudden stick reversal by gait speed, not by the damping velocity.
            float limit = Mathf.Lerp(3, 14, Mathf.InverseLerp(1.5f, 7.5f, pace / Size));
            float side = body.isGrounded ? Mathf.Clamp(-yawRate * Mathf.Deg2Rad * pace / Size * 1.75f, -limit, limit) : 0;
            float ahead = body.isGrounded ? Mathf.Clamp(push / Size * .55f, -5, 7) : 0;
            leanSide = Mathf.Lerp(leanSide, side, 1 - Mathf.Exp(-11 * dt));
            leanForward = Mathf.Lerp(leanForward, ahead, 1 - Mathf.Exp(-7 * dt));
            if (Mathf.Abs(leanSide) < .025f) leanSide = 0;
            if (Mathf.Abs(leanForward) < .025f) leanForward = 0;
            model.localRotation = Quaternion.Euler(-Fight.Jolt.x, Fight.Jolt.y, 0);
            walking = body.isGrounded && !Fight.Busy && !Fight.Blocking && launch <= 0;
        }

        // Layer the bend above the pelvis after animation. The stance leg keeps its
        // original world transform, and the gaze takes only part of the bank.
        void LateUpdate()
        {
            if (!walking || spine == null || head == null || (leanSide == 0 && leanForward == 0)) return;
            spineRest = spine.localRotation;
            headRest = head.localRotation;
            leaning = true;
            var axes = transform.rotation;
            spine.rotation = axes * Quaternion.Euler(leanForward, 0, leanSide) * Quaternion.Inverse(axes) * spine.rotation;
            head.rotation = Quaternion.AngleAxis(-leanSide * .55f, transform.forward) * head.rotation;
        }

        void OnDisable() => RestoreLean();

        void RestoreLean()
        {
            if (!leaning) return;
            leaning = false;
            if (spine != null) spine.localRotation = spineRest;
            if (head != null) head.localRotation = headRest;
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
                if (clips.Restart(.05f, "jump_land")) standUp = Time.time + .8f;      // walking on ends it
            }
            wasGrounded = grounded;
            if (!grounded)
            {
                if (velocity.y < 0 || clips.Finished) clips.Play(.15f, "jump_air", "idle");
                return;
            }
            if (step != null) return;
            if (backwards)
            {
                actionUntil = standUp = 0;
                clips.Play(.2f, "walk_back");
                clips.SetSpeed(Mathf.Clamp(pace / Size / BackSpeed, .3f, 1.5f));
                nextLookAround = Time.time + 9;
                return;
            }
            if (moving) actionUntil = standUp = 0;
            if (Swim.WantsToShake(!moving && pace < .2f && Time.time > actionUntil)) Act(1.6f, "shake_dry");
            if (Time.time < actionUntil || Time.time < standUp) return;
            if ((moving || pace > .4f) && clips.Move(pace / Size, .14f, curve))
            {
                nextLookAround = Time.time + 9;
                return;
            }
            if (Time.time > nextLookAround && !PhoneOut && clips.Has("idle_look_around"))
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
            if (throughDoor && vehicle is Car car)
            {
                seated = Mathf.Min(1, seated + Time.deltaTime / ClimbIn);
                PlaceInCar(car, seated);
                if (seated < 1) return;
                throughDoor = false;
                gripClock = 0;
                transform.localPosition = Vector3.zero;
                transform.localRotation = Quaternion.identity;
                transform.localScale = Vector3.one;
                return;
            }
            if (leaveClock >= 0) return;                                            // CarDoor moves him
            bool own = rider != null && rider.OwnClips;                             // then the clip knows his place on the bike
            if (seated >= 1 && !own) return;
            seated = Mathf.Min(1, seated + Time.deltaTime / .35f);
            float t = Mathf.SmoothStep(0, 1, seated);
            float hop = own && rider.GettingOn ? 0 : .3f;
            var place = Vector3.zero;
            var turned = Quaternion.identity;
            if (own)
            {
                place = transform.parent.InverseTransformPoint(rider.Root.position);
                turned = Quaternion.Inverse(transform.parent.rotation) * rider.Root.rotation;
            }
            transform.localPosition = Vector3.Lerp(seatedFrom, place, t) + Vector3.up * Mathf.Sin(t * Mathf.PI) * hop;
            transform.localRotation = Quaternion.Slerp(turnedFrom, turned, t);
        }

        /// <summary>Puts him straight into the driver's seat, for example at the start of a race.</summary>
        public void Drive(Vehicle v)
        {
            if (vehicle == null && v != null) GetOn(v);
        }

        void GetOn(Vehicle v, bool climb = false, bool byDoor = false)
        {
            byDoor &= driver != null && !v.hidesDriver;
            throughDoor = byDoor;
            steppingOut = false;
            vehicle = v;
            Nearby = null;
            NearDoor = null;
            closing = null;
            leaveClock = -1;
            body.enabled = false;
            walking = false;
            speed = pace = turnSpeed = curve = leanSide = leanForward = 0;
            model.localRotation = Quaternion.identity;
            // The clip of getting on has him beside the bike already, so his middle moves over by the same step
            if (climb) transform.position += v.transform.position - ((Bike)v).Step;
            transform.SetParent(v.seat, true);
            seatedFrom = transform.localPosition;
            turnedFrom = transform.localRotation;
            seated = 0;
            if (byDoor) climbFrom = v.transform.InverseTransformPoint(transform.position);
            else transform.localScale = Vector3.one;
            model.gameObject.SetActive(!v.hidesDriver);
            if (byDoor) clips.Play(.2f, Standing);
            else if (!clips.Play(.25f, v.rideClips))
            {
                Debug.LogWarning($"SHERU: the clip {v.rideClips[0]} is missing, so he stands on the {v.name}. Run menu Sheru > 1 again.");
                clips.Play(.1f, "idle");
            }
            clips.SetSpeed(1);
            if (hands != null) hands.Drop();
            if (rider != null && v is Bike bike) rider.Mount(bike, climb);
            if (driver != null && v is Car car && !v.hidesDriver) driver.Mount(car);
            if (byDoor) PlaceInCar((Car)v, 0);
            v.StartDriving(this);
            follow.Follow(v.transform, this);
            GameInput.Clear();
        }

        public void GetOff()
        {
            var v = vehicle;
            if (v == null || Mathf.Abs(v.Speed) > 6 || Climbing) return;
            if (v is Car open && open.DoorOpen > 0) return;                  // he is just shutting it
            if (v is Car c && c.door != null && driver != null && !v.hidesDriver && FitsDoor && c.DoorHasRoom(this))
            {
                steppingOut = false;
                leaveClock = 0;                             // first the door, see CarDoor
                v.StopDriving();                            // the car brakes by itself
                return;
            }
            bool roomLeft = !Physics.CheckSphere(v.transform.position - v.transform.right * v.exitDistance + Vector3.up, .4f, ~0, QueryTriggerInteraction.Ignore);
            if (v is Bike && rider != null && roomLeft && rider.Leave()) return;             // StepOut follows when the clip is over
            StepOut();
        }

        void StepOut()
        {
            var v = vehicle;
            bool byDoor = leaveClock >= 0, byClip = rider != null && rider.IsOff;
            leaveClock = -1;
            steppingOut = throughDoor = false;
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
            if (byDoor) place = ((Car)v).DoorBack + Vector3.up * .02f;               // he already stands there
            Teleport(place, Quaternion.Euler(0, v.transform.eulerAngles.y + (byDoor ? DriverFit.StandTurn : 0), 0));
            if (byClip)
            {
                // He already stands there, so nothing may move now
                Teleport(((Bike)v).Step + Vector3.up * .02f, Quaternion.Euler(0, v.transform.eulerAngles.y, 0));
                clips.Play(.01f, "idle", "breathing");
            }
            closing = byDoor ? (Car)v : null;
            follow.Follow(transform, this);
            GameInput.Clear();
        }

        void StayInWorld()
        {
            if (body.isGrounded && transform.position.y > .02f && Time.frameCount % 30 == 0) safePlace = transform.position;
            if (IslandData.Ready)
            {
                var p = transform.position;
                if (IslandWays.Under(p, out float top)) Teleport(new Vector3(p.x, top + .5f, p.z), transform.rotation);
                else if (p.y < -70) Teleport(safePlace + Vector3.up * .3f, transform.rotation);
                else if (p.y < -20 && IslandData.Hole(p.x, p.z)) Teleport(safePlace + Vector3.up * .3f, transform.rotation);
                return;
            }
            if (!Swim.Ready && transform.position.y < World.SeaLevel - .9f || transform.position.y < -20) Teleport(safePlace + Vector3.up * .3f, transform.rotation);
        }
    }
}
