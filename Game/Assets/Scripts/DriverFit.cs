using UnityEngine;

namespace SheruBhai
{
    /// <summary>
    /// Where the driver sits. All places are metres from the middle of the car on the ground: x right, y up, z forward.
    /// The numbers here fit the white and gold car. Tools/driver_fit.py shows them in Blender, also for other cars.
    /// </summary>
    [System.Serializable]
    public class Cabin
    {
        public Vector3 hips = new Vector3(.3625f, .27f, .22f);
        public Vector3 ankle = new Vector3(.13f, .235f, .8f);           // x is counted from the middle of his body
        public Vector3 wheel = new Vector3(.362f, .678f, .575f);        // middle of the steering wheel
        public Vector3 wheelAxis = new Vector3(0, .251f, -.968f);       // from the steering wheel towards his chest
        public float wheelRadius = .156f;
        public float recline = 13;
        public float sill = .2f, sillSide = .92f, roof = 1.12f;         // the door's opening: how high its sill is, how far out, and its upper edge
    }

    /// <summary>
    /// Lets a character really drive: he sits in the seat, both hands turn the steering wheel, he is pushed outwards in
    /// corners and forward when braking, his right foot works the pedals and he looks where the car goes.
    /// The clip still moves his fingers. Every car has its own Cabin with the places for his hips, feet and hands.
    /// </summary>
    [DefaultExecutionOrder(-50)]
    public partial class DriverFit : BodyFit
    {
        static readonly Vector3 PhonePlace = new Vector3(-.27f, .09f, -.1f);        // his left wrist, from the middle of the steering wheel
        const float MostTurn = 60;          // his hands stay on the wheel, so it cannot go round

        Car car;
        Cabin cabin;
        Transform rim;
        Quaternion rimRest;
        float turn, push, gas, brake, lastSpeed, text;
        Transform phone, middle, index, little;

        /// <summary>His phone is open: the left hand holds it next to the steering wheel and the right hand drives.</summary>
        public bool Texting { get; set; }

        public void Mount(Car on)
        {
            PutBack();
            LetGo();
            car = on;
            cabin = car.cabin;
            rim = car.steeringWheel;
            if (rim != null) rimRest = rim.localRotation;
            turn = push = gas = brake = text = 0;
            if (middle == null)
            {
                var animator = GetComponent<Animator>();
                middle = animator.GetBoneTransform(HumanBodyBones.LeftMiddleProximal);
                index = animator.GetBoneTransform(HumanBodyBones.LeftIndexProximal);
                little = animator.GetBoneTransform(HumanBodyBones.LeftLittleProximal);
            }
            var hold = GetComponent<HandHold>();
            phone = hold != null ? hold.PhoneThing : null;
            lastSpeed = car.Speed;
            Seated = 1;
            Begin();
        }

        Vector3 doorAt;
        float doorWant, doorPull;

        /// <summary>His right hand pulls the door shut or pushes it open. Call it in every Update while it should.</summary>
        public void HoldDoor(Vector3 at)
        {
            doorAt = at;
            doorWant = 1;
        }

        public void Dismount()
        {
            PutBack();
            LetGo();
            car = null;
        }

        void LetGo()
        {
            if (rim != null) rim.localRotation = rimRest;
            rim = null;
            if (phone != null) phone.gameObject.SetActive(false);
            phone = null;
        }

        void LateUpdate()
        {
            if (!Ready || car == null) return;
            float dt = Time.deltaTime;
            if (dt <= 0) dt = .0001f;
            // The front wheels turn less at high speed. The root keeps small turns visible on the steering wheel.
            float steer = car.SteerAmount;
            turn = Mathf.Lerp(turn, Mathf.Sign(steer) * Mathf.Sqrt(Mathf.Abs(steer)), 1 - Mathf.Exp(-10 * dt));
            push = Mathf.Lerp(push, Mathf.Clamp(steer * car.Speed / 9, -1, 1), 1 - Mathf.Exp(-5 * dt));
            float change = Mathf.Clamp((car.Speed - lastSpeed) / dt, -20, 20);
            lastSpeed = car.Speed;
            gas = Mathf.Lerp(gas, Mathf.Clamp01(change / 8), 1 - Mathf.Exp(-6 * dt));
            brake = Mathf.Lerp(brake, Mathf.Clamp01(-change / 11), 1 - Mathf.Exp(-6 * dt));

            doorPull = Mathf.MoveTowards(doorPull, doorWant, dt / .18f);
            doorWant = 0;
            text = Mathf.MoveTowards(text, Texting ? 1 : 0, dt / .4f);

            var axis = car.transform.TransformDirection(cabin.wheelAxis).normalized;
            var turned = Quaternion.AngleAxis(turn * MostTurn, axis);
            if (rim != null)
            {
                rim.localRotation = rimRest;
                rim.rotation = turned * rim.rotation;
            }
            Remember();
            if (Seated < 1)
            {
                Climb(car.transform);
                SkipEasing();
                text = 0;
                if (phone != null) phone.gameObject.SetActive(false);
                return;
            }
            Pose(car.transform, axis, turned);
            EaseIn(dt);
            ShowPhone();
        }

        void ShowPhone()
        {
            if (phone == null || middle == null || index == null || little == null) return;
            if (phone.gameObject.activeSelf != text > .5f) phone.gameObject.SetActive(text > .5f);
            if (text <= .5f) return;
            var hand = bones[Left + Hand].position;
            var along = (middle.position - hand).normalized;
            var side = Vector3.ProjectOnPlane(index.position - little.position, along).normalized;
            var palm = Vector3.Cross(side, along);
            var up = (side * .97f + along * .2f).normalized;
            float size = transform.lossyScale.y;
            phone.SetPositionAndRotation(hand + (along * .085f + palm * .036f + up * .035f) * size, Quaternion.LookRotation(Vector3.ProjectOnPlane(palm, up), up));
            phone.localScale = Vector3.one * size;
        }

        void Pose(Transform c, Vector3 axis, Quaternion turned)
        {
            float held = Mathf.SmoothStep(0, 1, text);
            // Most of the time he looks at the phone, and every few seconds he looks up at the road
            float reads = held * Mathf.SmoothStep(0, 1, Mathf.Sin(Time.time * 1.7f) * 1.6f + .9f);
            var space = c.rotation;
            float breath = Mathf.Sin(Time.time * 1.6f) * .6f;
            float back = -cabin.recline + brake * 7 - gas * 2 + breath, side = push * 5;
            bones[Hips].position = c.TransformPoint(cabin.hips);
            Turn(Hips, space, -cabin.recline * .9f, 0, side * .2f);
            Turn(Spine, space, back * .9f, turn * 2, side * .4f);
            Turn(Chest, space, back * .75f, turn * 4, side * .8f);
            Turn(UpperChest, space, back * .55f, turn * 5, side);
            Turn(Neck, space, back * .2f + 4, turn * 6, side * .6f);
            Turn(Head, space, 6 + brake * 3 + 17 * reads, turn * 16 - 24 * reads, side * .1f);

            if (doorPull > 0) LeanOut(space, back);
            var centre = c.TransformPoint(cabin.wheel);
            var right = c.right;
            var up = Vector3.ProjectOnPlane(c.up, axis).normalized;
            const float Cos = .978f, Sin = .208f;                       // hands a little above the middle of the wheel
            for (int s = Left; s <= Right; s += Right - Left)
            {
                float x = s == Left ? -1 : 1;
                if (s == Left || doorPull <= 0)
                    for (int i = Shoulder; i <= Hand; i++) Turn(s + i, space, back * .5f, turn * 5, side);
                var outward = turned * (right * (x * Cos) + up * Sin);
                var along = turned * (up * Cos - right * (x * Sin));
                var grip = centre + outward * (cabin.wheelRadius + .03f) + axis * .035f - along * .03f;
                if (s == Right) grip = Vector3.Lerp(grip, doorAt, Mathf.SmoothStep(0, 1, doorPull));
                Vector3 reach = along * .4f - axis * .9f - outward * .12f, thumb = along - axis * .1f;
                if (s == Left && held > 0)
                {
                    grip = Vector3.Lerp(grip, c.TransformPoint(cabin.wheel + PhonePlace), held);
                    reach = Vector3.Slerp(reach, space * new Vector3(.75f, .25f, .45f), held);
                    thumb = Vector3.Slerp(thumb, space * new Vector3(-.2f, .85f, .38f), held);
                }
                Bend(s + UpperArm, s + LowerArm, s + Hand, grip, space * new Vector3(x * .62f, -.75f, -.1f));
                TurnHand(s, reach, thumb);

                float press = s == Right ? Mathf.Max(gas, brake) : 0;
                for (int i = UpperLeg; i <= Foot; i++) Turn(s + i, space, i == UpperLeg ? -60 : 0, 0, 0);
                var foot = new Vector3(cabin.hips.x + x * cabin.ankle.x - (s == Right ? .1f * brake : 0), cabin.ankle.y, cabin.ankle.z);      // the brake is left of the gas
                Bend(s + UpperLeg, s + LowerLeg, s + Foot, c.TransformPoint(foot), space * new Vector3(x * .25f, 1, .2f));
                Turn(s + Foot, space, -38 + 14 * press, x * 6, 0);
                Turn(s + Toes, space, -38 + 14 * press, x * 6, 0);
            }
        }
    }
}
