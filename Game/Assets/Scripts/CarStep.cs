using UnityEngine;

namespace SheruBhai
{
    /// <summary>
    /// Takes him into a car and out again: moves him along the path of the clip, opens and shuts the door in time with him, and
    /// keeps his right hand on it. The clips fit the white and gold car. For every other car his place is moved over, from its
    /// own door handle while he stands outside to its own seat when he sits, so nothing here has to be changed for a new car:
    /// it needs door_right with doorHandle, doorAxis and doorAngle, its seat and its Cabin, see CarPrefab in SceneBuilder.
    /// </summary>
    [DefaultExecutionOrder(-60)]                // before DriverFit, which mixes its pose over this one at the end
    public class CarStep : BodyFit
    {
        Car car;
        CarSteps steps;
        CarSteps.Moment now;
        ClipPlayer clips;
        float size, ground;

        public bool Going => car != null;
        public bool GoingIn { get; private set; }
        /// <summary>Seconds until he is in the seat, or beside the car.</summary>
        public float Remaining => Going ? steps.Length - Clock : 0;
        public Car Car => car;

        float Clock => clips.Playing == steps.clip ? clips.Clock : steps.Length;

        protected override void Awake()
        {
            base.Awake();
            clips = GetComponent<ClipPlayer>();
        }

        /// <summary>This car has a door for him, and the clips are there.</summary>
        public bool Fits(Car c) => Ready && clips != null && c.door != null && !c.hidesDriver && c.seat != null && clips.Has(CarSteps.In.clip) && clips.Has(CarSteps.Out.clip);

        /// <summary>Where he has to stand before he gets in, and which way he looks.</summary>
        public static void Before(Car c, out Vector3 place, out Quaternion turn) => Place(c, CarSteps.In.At(0), out place, out turn);

        /// <summary>Where he stands after he got out.</summary>
        public static Vector3 After(Car c)
        {
            Place(c, CarSteps.Out.At(CarSteps.Out.Length), out var place, out _);
            return place;
        }

        static void Place(Car c, CarSteps.Moment m, out Vector3 place, out Quaternion turn)
        {
            var byHandle = c.door.localPosition + c.doorHandle - CarSteps.Handle;
            var bySeat = c.cabin.hips - CarSteps.Hips;
            var moved = Vector3.Lerp(byHandle, bySeat, m.crossed);
            place = c.transform.TransformPoint(m.x + moved.x, 0, m.z + moved.z);
            var ahead = Vector3.ProjectOnPlane(c.transform.forward, Vector3.up);
            turn = Quaternion.LookRotation(ahead) * Quaternion.Euler(0, m.turned, 0);
        }

        /// <summary>Begins. His own size and the height of the ground he stands on, or will stand on, are needed for the way.</summary>
        public void Begin(Car c, bool goingIn, float ownSize, float groundHeight)
        {
            PutBack();
            car = c;
            GoingIn = goingIn;
            steps = goingIn ? CarSteps.In : CarSteps.Out;
            size = ownSize;
            ground = groundHeight;
            clips.Restart(goingIn ? .15f : .01f, steps.clip);
            clips.SetSpeed(1);
        }

        /// <summary>Call it in every Update while he is on the way. Returns true when he has arrived.</summary>
        public bool Go(Transform man)
        {
            now = steps.At(Clock);
            Place(car, now, out var place, out var turn);
            place.y = Mathf.Lerp(ground, car.transform.position.y, now.small);
            man.SetPositionAndRotation(place, turn);
            man.localScale = Vector3.one * Mathf.Lerp(size, car.seat.localScale.y, now.small);
            car.SetDoor(now.door);
            return Clock >= steps.Length - .001f;
        }

        public void Finish()
        {
            PutBack();
            car = null;
        }

        void LateUpdate()
        {
            if (!Ready || car == null) return;
            Remember();
            Sink();
            HoldDoor();
        }

        /// <summary>Every seat has its own height. His feet stay where the clip has them.</summary>
        void Sink()
        {
            float up = (car.cabin.hips.y - CarSteps.Hips.y / CarSteps.Size * car.seat.localScale.y) * now.low;
            if (Mathf.Abs(up) < .001f) return;
            Vector3 left = bones[Left + Foot].position, right = bones[Right + Foot].position;
            Vector3 leftKnee = Knee(Left), rightKnee = Knee(Right);
            bones[Hips].position += Vector3.up * up;
            Stand(Left, left, leftKnee);
            Stand(Right, right, rightKnee);
        }

        Vector3 Knee(int s) => bones[s + LowerLeg].position - (bones[s + UpperLeg].position + bones[s + Foot].position) / 2 + transform.forward * .02f;

        void Stand(int s, Vector3 at, Vector3 knee)
        {
            var turned = bones[s + Foot].rotation;
            Bend(s + UpperLeg, s + LowerLeg, s + Foot, at, knee);
            bones[s + Foot].rotation = turned;
        }

        void HoldDoor()
        {
            float w = Mathf.Max(now.outside, now.inside);
            if (w <= 0) return;
            bool within = now.inside > now.outside;
            var before = new[] { bones[Right + UpperArm].localRotation, bones[Right + LowerArm].localRotation, bones[Right + Hand].localRotation };
            var c = car.transform;
            var into = within ? c.right : -c.right;
            // The wrist stays a hand's length behind the palm
            var wrist = car.Handle(within) - (into * .08f + c.forward * .03f) * transform.lossyScale.y;
            Bend(Right + UpperArm, Right + LowerArm, Right + Hand, wrist, transform.rotation * new Vector3(.5f, -.8f, -.3f));
            TurnHand(Right, into * .85f + c.forward * .4f, Vector3.up);
            for (int i = 0; i < 3; i++) bones[Right + UpperArm + i].localRotation = Quaternion.Slerp(before[i], bones[Right + UpperArm + i].localRotation, w);
        }
    }
}
