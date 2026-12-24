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
    }

    /// <summary>
    /// Lets a character really drive: he sits in the seat, both hands turn the steering wheel, he is pushed outwards in
    /// corners and forward when braking, his right foot works the pedals and he looks where the car goes.
    /// The clip still moves his fingers. Every car has its own Cabin with the places for his hips, feet and hands.
    /// </summary>
    [DefaultExecutionOrder(-50)]
    public class DriverFit : BodyFit
    {
        const float MostTurn = 60;          // his hands stay on the wheel, so it cannot go round

        Car car;
        Cabin cabin;
        Transform rim;
        Quaternion rimRest;
        float turn, push, gas, brake, lastSpeed;

        public void Mount(Car on)
        {
            PutBack();
            LetGo();
            car = on;
            cabin = car.cabin;
            rim = car.steeringWheel;
            if (rim != null) rimRest = rim.localRotation;
            turn = push = gas = brake = 0;
            lastSpeed = car.Speed;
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

            var axis = car.transform.TransformDirection(cabin.wheelAxis).normalized;
            var turned = Quaternion.AngleAxis(turn * MostTurn, axis);
            if (rim != null)
            {
                rim.localRotation = rimRest;
                rim.rotation = turned * rim.rotation;
            }
            Remember();
            Pose(car.transform, axis, turned);
            EaseIn(dt);
        }

        void Pose(Transform c, Vector3 axis, Quaternion turned)
        {
            var space = c.rotation;
            float breath = Mathf.Sin(Time.time * 1.6f) * .6f;
            float back = -cabin.recline + brake * 7 - gas * 2 + breath, side = push * 5;
            bones[Hips].position = c.TransformPoint(cabin.hips);
            Turn(Hips, space, -cabin.recline * .9f, 0, side * .2f);
            Turn(Spine, space, back * .9f, turn * 2, side * .4f);
            Turn(Chest, space, back * .75f, turn * 4, side * .8f);
            Turn(UpperChest, space, back * .55f, turn * 5, side);
            Turn(Neck, space, back * .2f + 4, turn * 6, side * .6f);
            Turn(Head, space, 6 + brake * 3, turn * 16, side * .1f);

            var centre = c.TransformPoint(cabin.wheel);
            var right = c.right;
            var up = Vector3.ProjectOnPlane(c.up, axis).normalized;
            const float Cos = .978f, Sin = .208f;                       // hands a little above the middle of the wheel
            for (int s = Left; s <= Right; s += Right - Left)
            {
                float x = s == Left ? -1 : 1;
                for (int i = Shoulder; i <= Hand; i++) Turn(s + i, space, back * .5f, turn * 5, side);
                var outward = turned * (right * (x * Cos) + up * Sin);
                var along = turned * (up * Cos - right * (x * Sin));
                var grip = centre + outward * (cabin.wheelRadius + .03f) + axis * .035f - along * .03f;
                if (s == Right) grip = Vector3.Lerp(grip, doorAt, Mathf.SmoothStep(0, 1, doorPull));
                Bend(s + UpperArm, s + LowerArm, s + Hand, grip, space * new Vector3(x * .62f, -.75f, -.1f));
                TurnHand(s, along * .4f - axis * .9f - outward * .12f, along - axis * .1f);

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
