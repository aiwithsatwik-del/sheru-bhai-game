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
    [RequireComponent(typeof(Animator))]
    [DefaultExecutionOrder(-50)]                    // puts the bones back before anything else moves them
    public class RiderFit : MonoBehaviour
    {
        public Vector3 hips = new Vector3(0, .93f, -.25f);
        public Vector3 wrist = new Vector3(.305f, 1.005f, .365f);       // right side, the left is mirrored
        public Vector3 ankle = new Vector3(.275f, .525f, -.30f);
        public Vector3 ankleDown = new Vector3(.37f, .135f, -.13f);     // the left foot, when the bike stands still
        public float lean = 30;                                         // of his back, in degrees
        public float tuckedLean = 50;

        const int Hips = 0, Spine = 1, Chest = 2, UpperChest = 3, Neck = 4, Head = 5, Left = 6, Right = 14, Count = 22;
        const int Shoulder = 0, UpperArm = 1, LowerArm = 2, Hand = 3, UpperLeg = 4, LowerLeg = 5, Foot = 6, Toes = 7;

        static readonly HumanBodyBones[] Names =
        {
            HumanBodyBones.Hips, HumanBodyBones.Spine, HumanBodyBones.Chest, HumanBodyBones.UpperChest, HumanBodyBones.Neck, HumanBodyBones.Head,
            HumanBodyBones.LeftShoulder, HumanBodyBones.LeftUpperArm, HumanBodyBones.LeftLowerArm, HumanBodyBones.LeftHand,
            HumanBodyBones.LeftUpperLeg, HumanBodyBones.LeftLowerLeg, HumanBodyBones.LeftFoot, HumanBodyBones.LeftToes,
            HumanBodyBones.RightShoulder, HumanBodyBones.RightUpperArm, HumanBodyBones.RightLowerArm, HumanBodyBones.RightHand,
            HumanBodyBones.RightUpperLeg, HumanBodyBones.RightLowerLeg, HumanBodyBones.RightFoot, HumanBodyBones.RightToes
        };

        readonly Transform[] bones = new Transform[Count];
        readonly Quaternion[] rest = new Quaternion[Count];             // how each bone is turned when he stands and looks ahead
        readonly Quaternion[] before = new Quaternion[Count];
        readonly Transform[] knuckles = new Transform[6];               // middle, index and little finger of each hand
        Vector3 hipsBefore;
        Bike bike;
        bool ready, changed;
        float weight, tuck, stop, turn, roll;

        void Awake()
        {
            var animator = GetComponent<Animator>();
            if (!animator.isHuman) return;
            var home = Quaternion.Inverse(transform.rotation);
            for (int i = 0; i < Count; i++)
            {
                bones[i] = animator.GetBoneTransform(Names[i]);
                if (bones[i] != null) rest[i] = home * bones[i].rotation;
            }
            knuckles[0] = animator.GetBoneTransform(HumanBodyBones.LeftMiddleProximal);
            knuckles[1] = animator.GetBoneTransform(HumanBodyBones.LeftIndexProximal);
            knuckles[2] = animator.GetBoneTransform(HumanBodyBones.LeftLittleProximal);
            knuckles[3] = animator.GetBoneTransform(HumanBodyBones.RightMiddleProximal);
            knuckles[4] = animator.GetBoneTransform(HumanBodyBones.RightIndexProximal);
            knuckles[5] = animator.GetBoneTransform(HumanBodyBones.RightLittleProximal);
            ready = true;
            for (int side = Left; side <= Right; side += Right - Left)
                for (int i = UpperArm; i <= Foot; i++) ready &= bones[side + i] != null;
            ready &= bones[Hips] != null && bones[Spine] != null && bones[Head] != null;
        }

        public void Mount(Bike on)
        {
            bike = on;
            weight = tuck = turn = roll = 0;
            stop = 1;
        }

        public void Dismount()
        {
            PutBack();
            bike = null;
        }

        void OnDisable() => PutBack();

        void Update() => PutBack();

        void PutBack()
        {
            if (!changed) return;
            changed = false;
            for (int i = 0; i < Count; i++) if (bones[i] != null) bones[i].localRotation = before[i];
            bones[Hips].localPosition = hipsBefore;
        }

        void LateUpdate()
        {
            if (!ready || bike == null || bike.visible == null) return;
            float dt = Time.deltaTime, speed = Mathf.Abs(bike.Speed), wheelie = bike.WheelieAngle;
            weight = Mathf.MoveTowards(weight, 1, dt / .3f);
            bool fast = bike.Boosting && speed > 8;
            tuck = Mathf.Lerp(tuck, Mathf.Max(fast ? 1 : 0, Mathf.InverseLerp(22, 42, speed)) * Mathf.Clamp01(1 - Mathf.Abs(wheelie) / 20), 1 - Mathf.Exp(-4 * dt));
            stop = Mathf.MoveTowards(stop, speed < 1 && Mathf.Abs(wheelie) < 5 ? 1 : 0, dt / .28f);
            turn = Mathf.Lerp(turn, bike.SteerAmount, 1 - Mathf.Exp(-9 * dt));
            roll = Mathf.Lerp(roll, bike.LeanAngle, 1 - Mathf.Exp(-9 * dt));

            for (int i = 0; i < Count; i++) if (bones[i] != null) before[i] = bones[i].localRotation;
            hipsBefore = bones[Hips].localPosition;
            changed = true;
            Pose(bike.visible, Mathf.SmoothStep(0, 1, stop), wheelie);
            if (weight >= 1) return;
            float w = Mathf.SmoothStep(0, 1, weight);
            for (int i = 0; i < Count; i++) if (bones[i] != null) bones[i].localRotation = Quaternion.Slerp(before[i], bones[i].localRotation, w);
            bones[Hips].localPosition = Vector3.Lerp(hipsBefore, bones[Hips].localPosition, w);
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

        static Vector3 Mirror(Vector3 v, float side) => new Vector3(v.x * side, v.y, v.z);

        /// <summary>Turns a bone as if his whole body was turned this way: forward, to the right, and onto his left side.</summary>
        void Turn(int bone, Quaternion space, float forward, float right, float left)
        {
            if (bones[bone] != null) bones[bone].rotation = space * Quaternion.Euler(forward, right, left) * rest[bone];
        }

        float Reach(int s, Vector3 grip)
        {
            Vector3 a = bones[s + UpperArm].position, b = bones[s + LowerArm].position, c = bones[s + Hand].position;
            return Vector3.Distance(a, grip) / (Vector3.Distance(a, b) + Vector3.Distance(b, c));
        }

        /// <summary>Bends an arm or a leg so that its end is at the target. The elbow or knee points along the hint.</summary>
        void Bend(int top, int middle, int end, Vector3 target, Vector3 hint)
        {
            Vector3 a = bones[top].position, b = bones[middle].position, c = bones[end].position;
            float upper = Vector3.Distance(a, b), lower = Vector3.Distance(b, c);
            float far = Mathf.Clamp(Vector3.Distance(a, target), Mathf.Abs(upper - lower) + .001f, (upper + lower) * .998f);
            var along = (target - a).normalized;
            var outward = Vector3.ProjectOnPlane(hint, along).normalized;
            float cos = Mathf.Clamp((upper * upper + far * far - lower * lower) / (2 * upper * far), -1, 1);
            var joint = a + along * (upper * cos) + outward * (upper * Mathf.Sqrt(1 - cos * cos));
            bones[top].rotation = Quaternion.FromToRotation(b - a, joint - a) * bones[top].rotation;
            b = bones[middle].position;
            c = bones[end].position;
            bones[middle].rotation = Quaternion.FromToRotation(c - b, a + along * far - b) * bones[middle].rotation;
        }

        /// <summary>Palm down on the grip, with the thumb on the inside.</summary>
        void HoldGrip(int s, Quaternion space, float x)
        {
            int k = s == Left ? 0 : 3;
            if (knuckles[k] == null || knuckles[k + 1] == null || knuckles[k + 2] == null) return;
            var hand = bones[s + Hand];
            var now = Quaternion.LookRotation(knuckles[k].position - hand.position, knuckles[k + 1].position - knuckles[k + 2].position);
            var want = Quaternion.LookRotation(space * new Vector3(x * .12f, -.42f, .9f), space * new Vector3(-x * .92f, .22f, -.3f));
            hand.rotation = want * Quaternion.Inverse(now) * hand.rotation;
        }
    }
}
