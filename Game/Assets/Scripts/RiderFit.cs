using UnityEngine;

namespace SheruBhai
{
    /// <summary>
    /// Seats a character on the bike: hips on the seat, hands on the grips, feet on the footrests. It leans into
    /// corners with a level head, tucks down at speed and puts the left foot down when the bike stops.
    /// It works on top of whatever clip plays, so he can never stand on the bike. The clip still moves his fingers.
    /// Put it next to the Animator before the game starts, because Awake reads his standing pose.
    /// All places are metres from the middle of the bike on the ground: x right, y up, z forward.
    /// They were measured on bike_sport and tried out in Blender with Tools/rider_fit.py.
    /// </summary>
    [DefaultExecutionOrder(-50)]
    public class RiderFit : BodyFit
    {
        public Vector3 hips = new Vector3(0, .93f, -.25f);
        public Vector3 wrist = new Vector3(.305f, 1.005f, .365f);       // right side, the left is mirrored
        public Vector3 ankle = new Vector3(.275f, .525f, -.30f);
        public Vector3 ankleDown = new Vector3(.37f, .135f, -.13f);     // the left foot, when the bike stands still
        public float lean = 30;                                         // of his back, in degrees
        public float tuckedLean = 50;

        Bike bike;
        float tuck, stop, turn, roll;

        public void Mount(Bike on)
        {
            bike = on;
            Begin();
            tuck = turn = roll = 0;
            stop = 1;
        }

        public void Dismount()
        {
            PutBack();
            bike = null;
        }

        void LateUpdate()
        {
            if (!Ready || bike == null || bike.visible == null) return;
            float dt = Time.deltaTime, speed = Mathf.Abs(bike.Speed), wheelie = bike.WheelieAngle;
            bool fast = bike.Boosting && speed > 8;
            tuck = Mathf.Lerp(tuck, Mathf.Max(fast ? 1 : 0, Mathf.InverseLerp(22, 42, speed)) * Mathf.Clamp01(1 - Mathf.Abs(wheelie) / 20), 1 - Mathf.Exp(-4 * dt));
            stop = Mathf.MoveTowards(stop, speed < 1 && Mathf.Abs(wheelie) < 5 ? 1 : 0, dt / .28f);
            turn = Mathf.Lerp(turn, bike.SteerAmount, 1 - Mathf.Exp(-9 * dt));
            roll = Mathf.Lerp(roll, bike.LeanAngle, 1 - Mathf.Exp(-9 * dt));

            Remember();
            Pose(bike.visible, Mathf.SmoothStep(0, 1, stop), wheelie);
            EaseIn(dt);
        }

        void Pose(Transform b, float down, float wheelie)
        {
            var space = b.rotation;
            // The hands turn with the bars
            var bars = bike.fork != null ? b.InverseTransformPoint(bike.fork.position) : Vector3.zero;
            var barTurn = bike.fork != null ? Quaternion.AngleAxis(bike.SteerAmount * 20, bike.forkAxis) : Quaternion.identity;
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
