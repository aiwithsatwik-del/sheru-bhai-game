using UnityEngine;

namespace SheruBhai
{
    /// <summary>
    /// Getting into a car and out of it through the open door on the right. His left foot goes in first, he ducks under the roof,
    /// sits down, and pulls his right foot in. Out is the same the other way round. Every place comes from the car's own numbers,
    /// so it fits low sports cars and high ones. Tools/car_door_fit.py is the twin in Blender, with the same numbers.
    /// </summary>
    public partial class DriverFit
    {
        /// <summary>How he stands beside the door, compared with the car: he looks at the front of it, half to the left.</summary>
        public const float StandTurn = -42;

        // Standing in the clip "idle": his hips and feet, counted from the middle between them on the ground
        const float StandHips = .953f;
        static readonly Vector3 LeftStands = new Vector3(-.274f, .105f, -.075f), RightStands = new Vector3(.233f, .105f, -.108f);

        /// <summary>0 stands beside the open door and 1 sits. Player moves it.</summary>
        public float Seated { get; set; } = 1;

        static float Part(float a, float b, float x) => Mathf.SmoothStep(0, 1, Mathf.InverseLerp(a, b, x));

        static readonly float[] Times = { 0, .42f, .7f, .88f, 1 };
        readonly Vector3[] way = new Vector3[5];

        /// <summary>A smooth line through the five places of his hips.</summary>
        Vector3 Along(float u)
        {
            int i = 0;
            while (i < 3 && u > Times[i + 1]) i++;
            Vector3 Slope(int k) => k == 0 || k >= 3 ? Vector3.zero : (way[k + 1] - way[k - 1]) / (Times[k + 1] - Times[k - 1]);
            float h = Times[i + 1] - Times[i], t = Mathf.Clamp01((u - Times[i]) / h), t2 = t * t, t3 = t2 * t;
            return way[i] * (2 * t3 - 3 * t2 + 1) + Slope(i) * (h * (t3 - 2 * t2 + t)) + way[i + 1] * (3 * t2 - 2 * t3) + Slope(i + 1) * (h * (t3 - t2));
        }

        void Climb(Transform c)
        {
            float u = Seated, mix = Part(0, .22f, u);
            if (mix <= 0) return;
            float size = transform.lossyScale.y;
            bool rises = car.doorRises, low = cabin.roof < 1.7f;
            Vector3 hips = cabin.hips, back = car.BackPlace, wheel = cabin.wheel, axis = cabin.wheelAxis.normalized;
            float side = cabin.sillSide;

            way[0] = new Vector3(back.x, StandHips, back.z);
            way[1] = hips + new Vector3(Mathf.Max(.5f, side + .08f - hips.x), hips.y < .6f ? Mathf.Max(.26f, .5f - hips.y) : .04f, rises ? -.3f : -.16f);
            way[2] = hips + new Vector3(.17f, .09f, 0);
            way[3] = way[4] = hips;
            // A door that goes up hangs in front of his face, so he tips to the side more than forward
            float lean = (rises ? 18 : low ? 30 : 22) * Part(.08f, .4f, u) * (1 - Part(.62f, .95f, u));
            float tip = (low ? 40 : 24) * Part(.12f, .42f, u) * (1 - Part(.6f, .9f, u));
            float sits = Part(.6f, 1, u), rest = -cabin.recline * sits;
            var space = c.rotation * Quaternion.Euler(0, StandTurn * (1 - Part(0, .3f, u)), 0);

            bones[Hips].position = c.TransformPoint(Along(u));
            Turn(Hips, space, rest * .9f + lean * .35f, 0, tip * .3f);
            Turn(Spine, space, rest * .9f + lean * .55f, 0, tip * .55f);
            Turn(Chest, space, rest * .75f + lean * .8f, 0, tip * .8f);
            Turn(UpperChest, space, rest * .55f + lean, 0, tip);
            Turn(Neck, space, rest * .2f + 4 * sits + lean * .9f, 0, tip * .9f);
            Turn(Head, space, 6 * sits + lean * .55f, 0, tip * .6f);

            // Feet. A high car takes his right foot off the ground earlier.
            float off = hips.y < .8f ? .62f : .42f, high = Mathf.Max(cabin.sill + .12f, cabin.ankle.y);
            var stand = Quaternion.Euler(0, StandTurn, 0);
            Vector3 leftGround = back + stand * LeftStands, rightGround = back + stand * RightStands;
            var near = new Vector3(side + .17f, rightGround.y, hips.z + (rises ? 0 : .1f));
            Vector3 Pedal(float x) => new Vector3(hips.x + x * cabin.ankle.x, cabin.ankle.y, cabin.ankle.z);
            float inside = Part(.12f, .5f, u);
            var left = Vector3.Lerp(leftGround, Pedal(-1), inside);
            left.y += (high - Mathf.Min(leftGround.y, cabin.ankle.y)) * Mathf.Sin(Mathf.PI * inside) * .75f;
            float closer = Part(.08f, .32f, u);
            var right = Vector3.Lerp(rightGround, near, closer);
            right.y += .07f * Mathf.Sin(Mathf.PI * closer);
            inside = Part(off, off + .33f, u);
            right = Vector3.Lerp(right, Pedal(1), inside);
            right.y += (high - rightGround.y) * Mathf.Sin(Mathf.PI * inside) * .75f;

            var up = Vector3.ProjectOnPlane(Vector3.up, axis).normalized;
            for (int s = Left; s <= Right; s += Right - Left)
            {
                float x = s == Left ? -1 : 1;
                for (int i = Shoulder; i <= Hand; i++) Turn(s + i, space, rest * .5f + lean, 0, tip);
                // The left hand goes to the steering wheel early. The right one holds on to the roof until he sits.
                Vector3 outward = Vector3.right * (x * .978f) + up * .208f, along = up * .978f - Vector3.right * (x * .208f);
                var rim = wheel + outward * (cabin.wheelRadius + .03f) + axis * .035f - along * .03f;
                var at = c.InverseTransformPoint(bones[s + UpperArm].position) + new Vector3(x * .1f, -.42f * size, .16f);
                float drives = s == Left ? Part(.3f, .62f, u) : Part(.66f, .95f, u);
                if (s == Right) at = Vector3.Lerp(at, new Vector3(side - .12f, cabin.roof + .02f, hips.z + .2f), Part(.08f, .3f, u));
                Bend(s + UpperArm, s + LowerArm, s + Hand, c.TransformPoint(Vector3.Lerp(at, rim, drives)), c.rotation * new Vector3(x * .62f, -.75f, -.1f - .4f * (1 - drives)));
                Vector3 fingers = s == Left ? new Vector3(0, -.8f, .5f) : new Vector3(-.8f, -.2f, .3f), index = s == Left ? new Vector3(.4f, .3f, .8f) : new Vector3(.3f, 0, 1);
                TurnHand(s, c.rotation * Vector3.Lerp(fingers, along * .4f - axis * .9f - outward * .12f, drives), c.rotation * Vector3.Lerp(index, along - axis * .1f, drives));

                float bent = s == Left ? Part(.25f, .5f, u) : inside;
                for (int i = UpperLeg; i <= Foot; i++) Turn(s + i, space, i == UpperLeg ? -60 * bent : 0, 0, 0);
                Bend(s + UpperLeg, s + LowerLeg, s + Foot, c.TransformPoint(s == Left ? left : right), c.rotation * Vector3.Lerp(new Vector3(x * .12f, .1f, 1), new Vector3(x * .25f, 1, .2f), bent));
                Turn(s + Foot, space, -38 * bent, x * 6, 0);
                Turn(s + Toes, space, -38 * bent, x * 6, 0);
            }
            Mix(mix);
        }

        /// <summary>He leans towards the door only as far as his arm needs it.</summary>
        void LeanOut(Quaternion space, float back)
        {
            float w = Mathf.SmoothStep(0, 1, doorPull);
            for (int i = 0; i <= 10; i++)
            {
                float q = i / 10f * w;
                Turn(Spine, space, back * .9f + 26 * q * .6f, 30 * q * .6f, -34 * q * .6f);
                Turn(Chest, space, back * .75f + 26 * q * .85f, 30 * q * .85f, -34 * q * .85f);
                Turn(UpperChest, space, back * .55f + 26 * q, 30 * q, -34 * q);
                for (int k = Shoulder; k <= Hand; k++) Turn(Right + k, space, back * .5f + 26 * q, 30 * q, -34 * q);
                if (Reach(Right, doorAt) < .96f) return;
            }
        }
    }
}
