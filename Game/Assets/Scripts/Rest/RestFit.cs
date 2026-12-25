using UnityEngine;

namespace SheruBhai
{
    [DefaultExecutionOrder(-60)]
    public sealed class RestFit : BodyFit
    {
        // Without NonSerialized Unity stores an empty seat instead of none, and pulls him 48 cm down everywhere
        [System.NonSerialized] public Seat seat;
        public bool transition, slide;
        protected override void Update() { }
        public void Restore() => PutBack();

        void LateUpdate()
        {
            if (!Ready || seat == null) return;
            // The retargeted trouser mesh hangs slightly below the Blender
            // proxy. On tall seats the thighs also need to clear the lip.
            float lift = seat.at.y - seat.floor - .5f;
            float high = Mathf.Clamp01((lift - .06f) / .10f);
            if (seat.type == "stool") high = 0;
            lift += .023f + high*.026f + Mathf.Max(0, lift-.25f)*.7f;
            float w = transition ? Mathf.InverseLerp(.985f, .659f, transform.InverseTransformPoint(bones[Hips].position).y) : 1;
            float ring = seat.type == "stool" ? .25f : 0;
            if (w <= 0 || (!slide && Mathf.Abs(lift) < .0001f && ring == 0)) return;
            Remember();
            // The controller follows the measured gap in either direction.
            // Strip the clip's baked leftward translation, including its fade.
            if (slide)
            {
                Vector3 local = transform.InverseTransformPoint(bones[Hips].position);
                bones[Hips].position -= transform.right*(local.x + .008f);
            }
            Vector3 left = bones[Left+Foot].position, right = bones[Right+Foot].position;
            bones[Hips].position += (Vector3.up * lift + transform.forward * (high*.156f))*w;
            Fit(Left, left + Vector3.up * (ring*w));
            Fit(Right, right + Vector3.up * (ring*w));
        }

        void Fit(int side, Vector3 target)
        {
            Transform foot = bones[side+Foot];
            Quaternion rotation = foot.rotation;
            var hint = bones[side+LowerLeg].position - bones[side+UpperLeg].position;
            Bend(side+UpperLeg, side+LowerLeg, side+Foot, target, hint.normalized + transform.forward*.2f);
            foot.rotation = rotation;
        }
    }
}
