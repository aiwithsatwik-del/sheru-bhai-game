using UnityEngine;

namespace SheruBhai
{
    /// <summary>
    /// Seats a character on the bike: hips on the seat, hands on the grips, feet on the footrests. It leans into
    /// corners with a level head, tucks down at speed and puts the left foot down when the bike stops.
    /// It works on top of whatever clip plays, so he can never stand on the bike. The clip still moves his fingers.
    /// Put it next to the Animator before the game starts, because Awake reads his standing pose.
    /// Each bike has its own places, see Bike.Places. The first ones were measured on bike_sport and tried out in Blender
    /// with Tools/rider_fit.py.
    /// A bike with riding clips of its own (Bike.riding) gets its pose from them: they are mixed by speed, corner, brake and
    /// wheelie, and only his hands and feet are pulled onto their places. He also gets on and off with a clip.
    /// </summary>
    [DefaultExecutionOrder(-50)]
    public class RiderFit : BodyFit
    {
        public float lean = 30;                                         // of his back, in degrees
        public float tuckedLean = 50;

        enum Phase { GetOn, Ride, GetOff }
        const int Straight = 0, Tuck = 1, LeanLeft = 2, LeanRight = 3, Brake = 4, Wheelie = 5;
        static readonly string[] Loops = { "_ride", "_tuck", "_lean_left", "_lean_right", "_brake", "_wheelie" };

        Bike bike;
        ClipPlayer clips;
        Phase phase;
        readonly string[] names = new string[Loops.Length];
        readonly float[] shares = new float[Loops.Length];
        float tuck, stop, turn, roll, brake, hold, lifted, laid;
        bool own, resting;

        protected override void Awake()
        {
            base.Awake();
            clips = GetComponent<ClipPlayer>();
        }

        /// <summary>His place comes from the clips, and Root is where he has to be for them.</summary>
        public bool OwnClips => own && bike != null;
        public Transform Root => Riding ? bike.visible : bike.transform;
        /// <summary>He sits on it, also while it still rolls to a stop before he gets off.</summary>
        bool Riding => phase == Phase.Ride || phase == Phase.GetOff && !resting;
        public bool GettingOn => OwnClips && phase == Phase.GetOn;
        /// <summary>He stands beside the bike again.</summary>
        public bool IsOff => OwnClips && phase == Phase.GetOff && resting && clips.Finished;

        /// <summary>He can climb on with a clip, so he should walk to the left side first.</summary>
        public bool ClimbsOn(Bike b) => HasOwn(b) && clips.Has(b.riding + "_get_on");
        bool HasOwn(Bike b) => Ready && clips != null && b.riding != "" && clips.Has(b.riding + "_ride");

        public void Mount(Bike on, bool climb)
        {
            bike = on;
            Begin();
            tuck = turn = roll = brake = 0;
            stop = 1;
            own = HasOwn(on);
            if (!own) return;
            for (int i = 0; i < Loops.Length; i++) names[i] = on.riding + Loops[i];
            phase = Phase.Ride;
            resting = true;
            if (climb && clips.Restart(.02f, on.riding + "_get_on"))
            {
                phase = Phase.GetOn;
                on.parked = true;
                on.stand = 1;
                lifted = Event(on.riding + "_get_on", "up", 38);
            }
            else Sit(.3f);
        }

        public void Dismount()
        {
            PutBack();
            if (bike != null) bike.parked = false;
            bike = null;
            own = false;
        }

        /// <summary>Starts getting off. False if this bike has no clip for it.</summary>
        public bool Leave()
        {
            if (!OwnClips || !clips.Has(bike.riding + "_get_off")) return false;
            if (phase != Phase.Ride) return true;
            phase = Phase.GetOff;
            resting = false;                                            // first the bike has to stand still
            bike.parked = true;
            bike.stand = 0;
            laid = Event(bike.riding + "_get_off", "stand", 6);
            return true;
        }

        /// <summary>The moment in seconds that clips.csv gives for a word such as "up", from its frame at 30 a second.</summary>
        static float Event(string clip, string word, float frame)
        {
            var table = Game.Instance.clipTable;
            foreach (var line in table != null ? table.text.Split('\n') : new string[0])
            {
                var cells = line.Split(',');
                if (cells[0].Trim().Replace("sheru_", "") != clip) continue;
                foreach (var cell in cells)
                {
                    var words = cell.Trim().Split(' ');
                    int i = System.Array.IndexOf(words, word);
                    if (i >= 0 && i + 1 < words.Length && float.TryParse(words[i + 1], System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out var f)) return f / 30;
                }
            }
            return frame / 30;
        }

        /// <summary>The bike comes up or goes down in 10 frames.</summary>
        static float Rise(float since) => Mathf.SmoothStep(0, 1, since * 3);

        void Sit(float fade)
        {
            if (!clips.Play(fade, bike.riding + "_idle")) clips.Blend(names, shares, fade);
        }

        protected override void Update()
        {
            base.Update();
            if (!OwnClips) return;
            switch (phase)
            {
                case Phase.GetOn:
                    clips.SetSpeed(GameInput.Gas > 0 ? 1.5f : 1);               // someone in a hurry holds the gas already
                    bike.stand = 1 - Rise(clips.Clock - lifted);
                    if (!clips.Finished) break;
                    phase = Phase.Ride;
                    bike.parked = false;
                    bike.stand = 0;
                    hold = 0;
                    Sit(.12f);
                    break;
                case Phase.Ride:
                    Choose(Time.deltaTime);
                    break;
                case Phase.GetOff:
                    if (!resting)
                    {
                        Sit(.3f);
                        if (Mathf.Abs(bike.Speed) > .5f) break;
                        resting = clips.Restart(.2f, bike.riding + "_get_off");
                        break;
                    }
                    bike.stand = Rise(clips.Clock - laid);
                    break;
            }
        }

        void Choose(float dt)
        {
            Feel(dt);
            float speed = Mathf.Abs(bike.Speed);
            string start = bike.riding + "_start";
            if (resting && (speed > 1.2f || bike.WantsToGo))
            {
                resting = false;
                clips.Restart(.12f, start);
            }
            else if (!resting && speed < .5f && !bike.WantsToGo) resting = true;
            if (resting)
            {
                shares[Straight] = 1;
                for (int i = Tuck; i < shares.Length; i++) shares[i] = 0;
                Sit(.3f);
                return;
            }
            if (clips.Playing == start && !clips.Finished && speed < 9) return;
            float left = 1;
            float Take(float part)
            {
                part = Mathf.Clamp01(part) * left;
                left -= part;
                return part;
            }
            shares[Wheelie] = Take(Mathf.Abs(bike.WheelieAngle) / 25);
            shares[Brake] = Take(brake);
            float side = Take(Mathf.Abs(roll) / 64);
            shares[LeanLeft] = roll > 0 ? side : 0;
            shares[LeanRight] = roll > 0 ? 0 : side;
            shares[Tuck] = Take(tuck);
            shares[Straight] = left;
            clips.Blend(names, shares, .14f);
        }

        /// <summary>What the bike does, a little softer, because a body follows late.</summary>
        void Feel(float dt)
        {
            float speed = Mathf.Abs(bike.Speed), wheelie = bike.WheelieAngle;
            bool fast = bike.Boosting && speed > 8;
            tuck = Mathf.Lerp(tuck, Mathf.Max(fast ? 1 : 0, Mathf.InverseLerp(22, 42, speed)) * Mathf.Clamp01(1 - Mathf.Abs(wheelie) / 20), 1 - Mathf.Exp(-4 * dt));
            stop = Mathf.MoveTowards(stop, speed < 1 && Mathf.Abs(wheelie) < 5 ? 1 : 0, dt / .28f);
            turn = Mathf.Lerp(turn, bike.SteerAmount, 1 - Mathf.Exp(-9 * dt));
            roll = bike.LeanAngle;   // the chassis has already smoothed the turn
            brake = Mathf.Lerp(brake, bike.Braking ? 1 : 0, 1 - Mathf.Exp(-8 * dt));
        }

        void LateUpdate()
        {
            if (!Ready || bike == null || bike.visible == null) return;
            float dt = Time.deltaTime;
            if (own)
            {
                Remember();
                if (!Riding) Carry(bike.visible);
                else KeepOnBike(bike.visible, Mathf.SmoothStep(0, 1, stop));
                EaseIn(dt);
                return;
            }
            Feel(dt);
            Remember();
            Pose(bike.visible, Mathf.SmoothStep(0, 1, stop), bike.WheelieAngle);
            EaseIn(dt);
        }

        /// <summary>
        /// Getting on and off is in the clip, made on the super bike. On another bike his hips, hands and feet move with its
        /// seat, grips and pegs, as far as they are near them. Tools/superbike_clips.py shows the same in pictures (fitted).
        /// </summary>
        void Carry(Transform b)
        {
            Places(out var hands, out var feet);
            var hips = b.InverseTransformPoint(bones[Hips].position);
            var mine = Bike.ClipPlaces;
            bones[Hips].position += b.TransformVector((bike.rider.hips - mine.hips) * Near(hips, mine.hips, .16f, .45f));
            for (int s = Left; s <= Right; s += Right - Left)
            {
                float x = s == Left ? -1 : 1;
                Vector3 hand = hands[s == Left ? 0 : 1], foot = feet[s == Left ? 0 : 1];
                Vector3 wrist = Mirror(mine.wrist, x), ankle = Mirror(mine.ankle, x);
                hand += b.TransformVector((Mirror(bike.rider.wrist, x) - wrist) * Near(b.InverseTransformPoint(hand), wrist, .05f, .2f));
                foot += b.TransformVector((Mirror(bike.rider.ankle, x) - ankle) * Near(b.InverseTransformPoint(foot), ankle, .05f, .2f));
                Pull(s + UpperArm, s + LowerArm, s + Hand, hand, 1, Vector3.zero, bones[s + Hand].rotation);
                Pull(s + UpperLeg, s + LowerLeg, s + Foot, foot, 1, Vector3.zero, bones[s + Foot].rotation);
            }
        }

        static float Near(Vector3 at, Vector3 place, float near, float far) => 1 - Mathf.InverseLerp(near, far, Vector3.Distance(at, place));

        readonly Vector3[] handsWere = new Vector3[2], feetWere = new Vector3[2];

        /// <summary>Where the clip has his hands and feet, before his hips move.</summary>
        void Places(out Vector3[] hands, out Vector3[] feet)
        {
            hands = handsWere;
            feet = feetWere;
            hands[0] = bones[Left + Hand].position;
            hands[1] = bones[Right + Hand].position;
            feet[0] = bones[Left + Foot].position;
            feet[1] = bones[Right + Foot].position;
        }

        /// <summary>The clip has posed him. Hands and feet go exactly onto grips and pegs, and he keeps his head level in corners.</summary>
        void KeepOnBike(Transform b, float down)
        {
            var space = b.rotation;
            var ahead = b.forward;
            Places(out _, out var feet);
            bones[Hips].position += b.TransformVector(bike.rider.hips - Bike.ClipPlaces.hips);          // onto the seat of this bike
            if (bones[Neck] != null) bones[Neck].rotation = Quaternion.AngleAxis(-roll * .2f, ahead) * bones[Neck].rotation;
            bones[Head].rotation = Quaternion.AngleAxis(-roll * .4f, ahead) * bones[Head].rotation;

            var bars = bike.fork != null ? b.InverseTransformPoint(bike.fork.position) : Vector3.zero;
            var barTurn = bike.BarTurn;
            var left = b.TransformPoint(bars + barTurn * (Mirror(bike.rider.wrist, -1) - bars));
            var right = b.TransformPoint(bars + barTurn * (bike.rider.wrist - bars));
            string now = clips.Playing;
            // While he stands and sets off, the clip has his left hand and his feet somewhere else
            bool free = now == bike.riding + "_idle" || now == bike.riding + "_start";
            hold = Mathf.MoveTowards(hold, free ? 0 : 1, Time.deltaTime / .2f);
            // The outer grip can be on either side. Keep a little elbow bend
            // without snapping the spine through a fixed two-degree increment.
            var head = bones[Head].rotation;
            for (int tries = 0; tries < 6; tries++)
            {
                float reach = Mathf.Max(Reach(Right, right), Mathf.Lerp(.98f, Reach(Left, left), hold));
                if (reach <= .981f) break;
                bones[Spine].rotation = Quaternion.AngleAxis(Mathf.Min(2, (reach - .98f) * 80), b.right) * bones[Spine].rotation;
            }
            bones[Head].rotation = head;
            bool noIdle = !clips.Has(bike.riding + "_idle");
            for (int s = Left; s <= Right; s += Right - Left)
            {
                float x = s == Left ? -1 : 1, on = Mathf.SmoothStep(0, 1, hold);
                var turned = space * barTurn * Quaternion.Inverse(space) * bones[s + Hand].rotation;
                var grip = s == Left ? left : right;
                Pull(s + UpperArm, s + LowerArm, s + Hand, grip, s == Left ? on : 1, space * new Vector3(x * .75f, -.55f, -.35f), turned);

                var place = Vector3.Lerp(bike.rider.ankle, bike.rider.ankleDown, s == Left && noIdle ? down : 0);
                // Only the left foot goes to the ground
                var foot = s == Left ? Vector3.Lerp(feet[0], b.TransformPoint(Mirror(place, x)), on) : b.TransformPoint(place);
                Pull(s + UpperLeg, s + LowerLeg, s + Foot, foot, 1, space * new Vector3(x * .22f, .45f, .9f), bones[s + Foot].rotation);
            }
        }

        /// <summary>Moves a hand or a foot to its place. The elbow or knee stays on the side where the clip has it.</summary>
        void Pull(int top, int middle, int end, Vector3 place, float share, Vector3 hint, Quaternion turned)
        {
            if (share <= 0) return;
            var was = bones[end].rotation;
            var bent = bones[middle].position - (bones[top].position + bones[end].position) * .5f;
            Bend(top, middle, end, Vector3.Lerp(bones[end].position, place, share), bent + hint * .02f);
            bones[end].rotation = Quaternion.Slerp(was, turned, share);
        }

        void Pose(Transform b, float down, float wheelie)
        {
            var space = b.rotation;
            Vector3 hips = bike.rider.hips, wrist = bike.rider.wrist, ankle = bike.rider.ankle, ankleDown = bike.rider.ankleDown;
            // The hands turn with the bars
            var bars = bike.fork != null ? b.InverseTransformPoint(bike.fork.position) : Vector3.zero;
            var barTurn = bike.BarTurn;
            var gripL = b.TransformPoint(bars + barTurn * (Mirror(wrist, -1) - bars));
            var gripR = b.TransformPoint(bars + barTurn * (wrist - bars));

            var seat = hips + new Vector3(-roll * .0024f - down * .03f, -.02f * down, -.03f * tuck);
            float breath = Mathf.Sin(Time.time * 1.7f) * .7f;
            float back = Mathf.Lerp(lean, tuckedLean, tuck) - wheelie * .18f + breath, side = roll * .25f;
            for (int tries = 0; tries < 6; tries++, back += 3)          // bend forward until both hands reach
            {
                bones[Hips].position = b.TransformPoint(seat);
                Turn(Hips, space, back * .55f, 0, side * .3f);
                Turn(Spine, space, back * .9f, 0, side * .5f);
                Turn(Chest, space, back * 1.2f, 0, side * .8f);
                Turn(UpperChest, space, back * 1.45f, 0, side);
                if (Mathf.Max(Reach(Left, gripL), Reach(Right, gripR)) < .965f) break;
            }
            Turn(Neck, space, back * .7f, turn * 4, -roll * .1f);
            Turn(Head, space, 4 + 6 * tuck, turn * 12, -roll * .55f);

            for (int s = Left; s <= Right; s += Right - Left)
            {
                float x = s == Left ? -1 : 1;
                for (int i = Shoulder; i <= Hand; i++) Turn(s + i, space, back * 1.45f, 0, side);
                Bend(s + UpperArm, s + LowerArm, s + Hand, s == Left ? gripL : gripR, space * new Vector3(x * .75f, -.55f, -.35f));
                HoldGrip(s, space * barTurn, x);

                float d = s == Left ? down : 0;
                for (int i = UpperLeg; i <= Foot; i++) Turn(s + i, space, 0, 0, 0);
                var foot = b.TransformPoint(Mirror(Vector3.Lerp(ankle, ankleDown, d), x));
                Bend(s + UpperLeg, s + LowerLeg, s + Foot, foot, space * new Vector3(x * (.22f + .1f * d), .45f, .9f));
                Turn(s + Foot, space, 12 - 4 * d, x * 8, 0);
                Turn(s + Toes, space, -2, x * 8, 0);
            }
        }

        /// <summary>Palm down on the grip, with the thumb on the inside.</summary>
        void HoldGrip(int s, Quaternion space, float x)
        {
            TurnHand(s, space * new Vector3(x * .12f, -.42f, .9f), space * new Vector3(-x * .92f, .22f, -.3f));
        }
    }
}
