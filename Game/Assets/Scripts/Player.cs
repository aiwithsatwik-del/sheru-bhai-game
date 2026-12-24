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
        DriverFit driver;
        HandHold hands;
        CarStep carStep;
        Vector3 safePlace;
        Vehicle vehicle;

        // Doors
        SwingDoor usedDoor, otherDoor, pushedDoor;
        float doorUntil, pushedUntil;
        Car boarding, closing;                          // the car he walks to, and the one whose door he is shutting from outside
        Bike climbing;                                  // the bike he walks to
        readonly System.Collections.Generic.List<Vector3> path = new System.Collections.Generic.List<Vector3>();
        float boardClock, leaveClock = -1;

        public Vehicle Vehicle => vehicle;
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
            driver = model.GetComponent<DriverFit>();
            hands = model.GetComponent<HandHold>();
            carStep = model.GetComponent<CarStep>();
            if (carStep == null) carStep = model.gameObject.AddComponent<CarStep>();
            Fight = gameObject.AddComponent<PlayerFight>();
            Fight.Begin(this);
            Swim = gameObject.AddComponent<Swimming>();
            Swim.Begin(this);
        }

        void Start() => follow.Follow(transform, this);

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
            StopBoarding();
            Swim.Leave();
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
            if (Swim.InWater || carStep.Going || vehicle != null || boarding != null || climbing != null || closing != null || Time.time < doorUntil || Time.time < pushedUntil || Fight.Target != null || Fight.Busy || Fight.Blocking || Time.time < actionUntil) return HandHold.Item.None;
            if (PhoneOut) return HandHold.Item.Phone;
            return !body.isGrounded ? HandHold.Item.None : Nearby != null && pace < 3 ? HandHold.Item.Keys : HandHold.Item.None;
        }

        void Update()
        {
            if (PhoneOut && Time.timeScale > 0 && vehicle == null && (Swim.InWater || Fight.Busy || Fight.Dizzy)) PhoneDropped?.Invoke();
            var item = InHand();
            if (hands != null) hands.Hold(item);
            clips.Phone = item == HandHold.Item.Phone;
            if (driver != null) driver.Texting = PhoneOut;
            Resting = false;
            if (carStep.Going)
            {
                StepByDoor();
                return;
            }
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
                if (Nearby is Car c && c.door != null && !c.hidesDriver && Size < 1.25f && body.isGrounded)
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
                float turned = Mathf.SmoothDampAngle(transform.eulerAngles.y, angle, ref turnSpeed, .09f);
                transform.rotation = Quaternion.Euler(0, turned, 0);
            }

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
            if (dt > 0) LeanInto(step != null || backwards ? 0 : (pace - before) / dt, dt);
            curve = Mathf.Lerp(curve, step == null && !backwards && !guard ? Mathf.Clamp(turnSpeed / 70, -1, 1) : 0, 1 - Mathf.Exp(-7 * dt));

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
                if (!closing.DoorMoving || Vector3.Distance(transform.position, closing.DoorStep) > 1.3f) closing = null;
                else if (hands != null) hands.Reach(true, closing.Handle(false), -closing.transform.right, false);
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

        /// <summary>He walks around the car to the driver's door on the right. Moving the stick calls it off.</summary>
        void StartBoarding(Car c)
        {
            boarding = c;
            closing = null;
            boardClock = 0;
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
            if (carStep.Going)                              // something took him away on the way in or out
            {
                carStep.Car.MoveDoor(0);
                if (driver != null) driver.Dismount();
                carStep.Finish();
                transform.localScale = Vector3.one * Size;
                follow.Follow(transform, this);
            }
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
            bool byClip = StepsInto(c);
            Vector3 stand = c.DoorStep;
            var look = Quaternion.LookRotation(Vector3.ProjectOnPlane(c.transform.forward - c.transform.right * .9f, Vector3.up));
            if (byClip) CarStep.Before(c, out stand, out look);
            var goal = path.Count > 0 ? c.transform.TransformPoint(path[0]) : stand;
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
            var face = look;
            transform.rotation = Quaternion.Slerp(transform.rotation, face, 1 - Mathf.Exp(-14 * dt));
            if (byClip)
            {
                clips.Play(.15f, "idle", "breathing");
                if (Quaternion.Angle(transform.rotation, face) > 8) return;
                boarding = null;
                body.enabled = false;
                leanSide = leanForward = 0;
                model.localRotation = Quaternion.identity;
                if (hands != null) hands.Drop();
                carStep.Begin(c, true, Size, transform.position.y);
                StepByDoor();
                return;
            }
            if (!c.DoorMoving && c.DoorOpen <= 0) boardClock = 0;
            if (!clips.Play(.15f, "car_door_open")) clips.Play(.2f, "idle", "breathing");
            c.MoveDoor(Quaternion.Angle(transform.rotation, face) < 25 ? 1 : c.DoorOpen);
            if (hands != null) hands.Reach(true, c.Handle(false), -c.transform.right, true);
            if (c.DoorOpen < .92f) return;
            boarding = null;
            GetOn(c);
        }

        bool StepsInto(Car c) => Mathf.Abs(Size - 1) < .1f && carStep.Fits(c);

        /// <summary>On the way into the car or out of it. CarStep moves him, and here he changes between walking and driving.</summary>
        void StepByDoor()
        {
            IgnoreActions();
            GameInput.TakeUse();
            var c = carStep.Car;
            Nearby = null;
            NearDoor = null;
            speed = pace = 0;
            bool there = carStep.Go(transform);
            if (carStep.GoingIn)
            {
                // At the end the driving pose of this car takes over from the clip
                if (driver != null && !driver.Mounted && carStep.Remaining < .33f) driver.Mount(c);
                if (!there) return;
                carStep.Finish();
                GetOn(c, false, true);
                return;
            }
            // Outside he may walk off before his hand has left the door
            if (!there && !(carStep.Remaining < .25f && GameInput.Move.magnitude > .5f)) return;
            carStep.Finish();
            c.MoveDoor(0);
            transform.localScale = Vector3.one * Size;
            body.enabled = true;
            velocity = Vector3.zero;
            heading = transform.forward;
            Moved?.Invoke();
        }

        /// <summary>The car stands still and he has pressed the door button: he opens the door and climbs out.</summary>
        void BeginStepOut(Car c)
        {
            leaveClock = -1;
            vehicle = null;
            if (driver != null) driver.Dismount();
            transform.SetParent(null, true);
            var end = CarStep.After(c);
            float ground = Physics.Raycast(end + Vector3.up * .8f, Vector3.down, out var hit, 2, ~0, QueryTriggerInteraction.Ignore) ? hit.point.y : c.transform.position.y;
            carStep.Begin(c, false, Size, ground + .02f);
            carStep.Go(transform);
            follow.Follow(transform, this);
            GameInput.Clear();
        }

        /// <summary>While he sits: he pulls the door shut after getting in, and pushes it open before getting out.</summary>
        void CarDoor()
        {
            if (!(vehicle is Car c) || c.door == null) return;
            if (leaveClock >= 0)
            {
                leaveClock += Time.deltaTime;
                if (StepsInto(c))
                {
                    if (Mathf.Abs(c.Speed) < .3f || leaveClock > 2.5f) BeginStepOut(c);
                    return;
                }
                c.MoveDoor(1);
                if (driver != null) driver.HoldDoor(c.Handle(true));
                if (c.DoorOpen >= .92f || leaveClock > 1.2f) StepOut();
                return;
            }
            if (seated < 1 || c.DoorOpen <= 0) return;
            c.MoveDoor(0);
            if (driver != null) driver.HoldDoor(c.Handle(true));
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
            bool own = rider != null && rider.OwnClips;                             // then the clip knows his place on the bike
            if (seated >= 1 && !own) return;
            seated = Mathf.Min(1, seated + Time.deltaTime / .35f);
            float t = Mathf.SmoothStep(0, 1, seated);
            float hop = own && rider.GettingOn ? 0 : vehicle is Car c && c.DoorOpen > 0 ? .04f : .3f;             // through an open door he slides in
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

        /// <param name="climb">On a bike: he stands beside it, where the clip begins.</param>
        /// <param name="sits">In a car: the clip has brought him into the seat already.</param>
        void GetOn(Vehicle v, bool climb = false, bool sits = false)
        {
            vehicle = v;
            Nearby = null;
            NearDoor = null;
            closing = null;
            leaveClock = -1;
            body.enabled = false;
            speed = pace = leanSide = leanForward = 0;
            model.localRotation = Quaternion.identity;
            // The clip of getting on has him beside the bike already, so his middle moves over by the same step
            if (climb) transform.position += v.transform.position - ((Bike)v).Step;
            transform.SetParent(v.seat, true);
            seatedFrom = transform.localPosition;
            turnedFrom = transform.localRotation;
            seated = 0;
            transform.localScale = Vector3.one;
            if (sits)
            {
                seated = 1;
                transform.localPosition = Vector3.zero;
                transform.localRotation = Quaternion.identity;
            }
            model.gameObject.SetActive(!v.hidesDriver);
            if (!clips.Play(.25f, v.rideClips))
            {
                Debug.LogWarning($"SHERU: the clip {v.rideClips[0]} is missing, so he stands on the {v.name}. Run menu Sheru > 1 again.");
                clips.Play(.1f, "idle");
            }
            clips.SetSpeed(1);
            if (hands != null) hands.Drop();
            if (rider != null && v is Bike bike) rider.Mount(bike, climb);
            if (driver != null && !sits && v is Car car && !v.hidesDriver) driver.Mount(car);
            v.StartDriving(this);
            follow.Follow(v.transform, this);
            GameInput.Clear();
        }

        public void GetOff()
        {
            var v = vehicle;
            if (v == null || Mathf.Abs(v.Speed) > 6 || leaveClock >= 0) return;
            if (v is Car c && c.door != null && !v.hidesDriver && Size < 1.25f && !Physics.CheckSphere((StepsInto(c) ? CarStep.After(c) : c.DoorStep) + Vector3.up, .4f, ~0, QueryTriggerInteraction.Ignore))
            {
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
            if (byDoor) place = new Vector3(((Car)v).DoorStep.x, place.y, ((Car)v).DoorStep.z);
            Teleport(place, Quaternion.Euler(0, v.transform.eulerAngles.y - (byDoor ? 40 : 0), 0));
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
            if (!Swim.Ready && transform.position.y < World.SeaLevel - .9f || transform.position.y < -20) Teleport(safePlace + Vector3.up * .3f, transform.rotation);
        }
    }
}
