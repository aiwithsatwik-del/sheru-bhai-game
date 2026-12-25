using UnityEngine;

namespace SheruBhai
{
    /// <summary>
    /// The shared part of RiderFit and DriverFit: poses his bones on top of whatever clip plays, after the clip and
    /// before the picture is drawn, and puts them back before the next frame. Put it next to the Animator before the
    /// game starts, because Awake reads his standing pose.
    /// </summary>
    [RequireComponent(typeof(Animator))]
    public abstract class BodyFit : MonoBehaviour
    {
        protected const int Hips = 0, Spine = 1, Chest = 2, UpperChest = 3, Neck = 4, Head = 5, Left = 6, Right = 14, Count = 22;
        protected const int Shoulder = 0, UpperArm = 1, LowerArm = 2, Hand = 3, UpperLeg = 4, LowerLeg = 5, Foot = 6, Toes = 7;

        static readonly HumanBodyBones[] Names =
        {
            HumanBodyBones.Hips, HumanBodyBones.Spine, HumanBodyBones.Chest, HumanBodyBones.UpperChest, HumanBodyBones.Neck, HumanBodyBones.Head,
            HumanBodyBones.LeftShoulder, HumanBodyBones.LeftUpperArm, HumanBodyBones.LeftLowerArm, HumanBodyBones.LeftHand,
            HumanBodyBones.LeftUpperLeg, HumanBodyBones.LeftLowerLeg, HumanBodyBones.LeftFoot, HumanBodyBones.LeftToes,
            HumanBodyBones.RightShoulder, HumanBodyBones.RightUpperArm, HumanBodyBones.RightLowerArm, HumanBodyBones.RightHand,
            HumanBodyBones.RightUpperLeg, HumanBodyBones.RightLowerLeg, HumanBodyBones.RightFoot, HumanBodyBones.RightToes
        };

        protected readonly Transform[] bones = new Transform[Count];
        readonly Quaternion[] rest = new Quaternion[Count];             // how each bone is turned when he stands and looks ahead
        readonly Quaternion[] before = new Quaternion[Count];
        readonly Transform[] knuckles = new Transform[6];               // middle, index and little finger of each hand
        Vector3 hipsBefore;
        bool changed;
        float weight;

        /// <summary>True when the model has all the bones this needs.</summary>
        protected bool Ready { get; private set; }

        protected virtual void Awake()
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
            Ready = true;
            for (int side = Left; side <= Right; side += Right - Left)
                for (int i = UpperArm; i <= Foot; i++) Ready &= bones[side + i] != null;
            Ready &= bones[Hips] != null && bones[Spine] != null && bones[Head] != null;
        }

        protected virtual void OnDisable() => PutBack();

        protected virtual void Update() => PutBack();

        protected virtual void PutBack()
        {
            if (!changed) return;
            changed = false;
            for (int i = 0; i < Count; i++) if (bones[i] != null) bones[i].localRotation = before[i];
            bones[Hips].localPosition = hipsBefore;
        }

        /// <summary>From here on the pose blends in.</summary>
        protected void Begin() => weight = 0;

        /// <summary>The pose is there in full, because something else already mixed it in.</summary>
        protected void SkipEasing() => weight = 1;

        /// <summary>Call before the first bone is moved.</summary>
        protected void Remember()
        {
            for (int i = 0; i < Count; i++) if (bones[i] != null) before[i] = bones[i].localRotation;
            hipsBefore = bones[Hips].localPosition;
            changed = true;
        }

        /// <summary>Call after the last bone is moved. For the first moments it mixes the pose with the clip.</summary>
        protected void EaseIn(float dt)
        {
            weight = Mathf.MoveTowards(weight, 1, dt / .3f);
            Mix(Mathf.SmoothStep(0, 1, weight));
        }

        /// <summary>Mixes the pose with the clip: 0 is only the clip, 1 is only the pose.</summary>
        protected virtual void Mix(float w)
        {
            if (w >= 1) return;
            for (int i = 0; i < Count; i++) if (bones[i] != null) bones[i].localRotation = Quaternion.Slerp(before[i], bones[i].localRotation, w);
            bones[Hips].localPosition = Vector3.Lerp(hipsBefore, bones[Hips].localPosition, w);
        }

        protected static Vector3 Mirror(Vector3 v, float side) => new Vector3(v.x * side, v.y, v.z);

        /// <summary>Turns a bone as if his whole body was turned this way: forward, to the right, and onto his left side.</summary>
        protected void Turn(int bone, Quaternion space, float forward, float right, float left)
        {
            if (bones[bone] != null) bones[bone].rotation = space * Quaternion.Euler(forward, right, left) * rest[bone];
        }

        protected float Reach(int s, Vector3 grip)
        {
            Vector3 a = bones[s + UpperArm].position, b = bones[s + LowerArm].position, c = bones[s + Hand].position;
            return Vector3.Distance(a, grip) / (Vector3.Distance(a, b) + Vector3.Distance(b, c));
        }

        /// <summary>Bends an arm or a leg so that its end is at the target. The elbow or knee points along the hint.</summary>
        protected void Bend(int top, int middle, int end, Vector3 target, Vector3 hint)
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

        /// <summary>Turns a hand so that its fingers point one way and its index finger is on the other side.</summary>
        protected void TurnHand(int s, Vector3 fingers, Vector3 index)
        {
            int k = s == Left ? 0 : 3;
            if (knuckles[k] == null || knuckles[k + 1] == null || knuckles[k + 2] == null) return;
            var hand = bones[s + Hand];
            var now = Quaternion.LookRotation(knuckles[k].position - hand.position, knuckles[k + 1].position - knuckles[k + 2].position);
            hand.rotation = Quaternion.LookRotation(fingers, index) * Quaternion.Inverse(now) * hand.rotation;
        }
    }
}
