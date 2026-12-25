using UnityEngine;

namespace SheruBhai
{
    /// <summary>Drives a rival's car around the ring road. It brakes for corners, goes around Sheru, and frees itself when it is stuck.</summary>
    [RequireComponent(typeof(Car))]
    public class RacePilot : MonoBehaviour
    {
        const float Lane = 2.8f;

        public float cornerSpeed = 28;
        public Vehicle other;                            // Sheru's car
        public float otherAlong, otherAside;             // where it is, from Races

        public float Along => along;
        /// <summary>False before the start, and after the finish: then he brakes and stays on the road.</summary>
        public bool go;

        Car car;
        Vehicle.Pilot pilot;
        float along = RaceRoad.Grid, aside = Lane, topSpeed, power, stuck, lost;

        void Awake()
        {
            car = GetComponent<Car>();
            topSpeed = car.topSpeed;
            power = car.power;
            car.pilot = pilot = new Vehicle.Pilot { handbrake = true };
        }

        public void Begin(float top, float pull, float corner)
        {
            topSpeed = top;
            power = pull;
            cornerSpeed = corner;
            RaceRoad.Follow(transform.position, ref along, out aside);
        }

        void FixedUpdate()
        {
            if (car.pilot != pilot) return;
            float dt = Time.fixedDeltaTime, speed = car.Speed;
            bool onRoad = RaceRoad.Follow(transform.position, ref along, out _);

            // Close races are more fun: far ahead he takes it easy, far behind he tries harder
            float lead = along - otherAlong;
            car.topSpeed = topSpeed * Mathf.Lerp(1.12f, .84f, Mathf.InverseLerp(-60, 90, lead));
            car.power = power * Mathf.Lerp(1.15f, .9f, Mathf.InverseLerp(-60, 90, lead));

            float want = Lane;
            if (other != null && lead < 0 && lead > -26 && otherAside > -.5f && !RaceRoad.NearJump(transform.position)) want = -Lane;
            aside = Mathf.MoveTowards(aside, want, 2.6f * dt);

            // He looks at a place on the road ahead and turns the wheels so that a circle leads there
            float look = 6 + Mathf.Abs(speed) * .42f;
            var to = transform.InverseTransformPoint(RaceRoad.At(along + look, aside, out _));
            to.y = 0;
            float bend = 2 * to.x / Mathf.Max(1, to.sqrMagnitude);
            float axles = Vector3.Dot(car.frontWheels[0].position - car.rearWheels[0].position, transform.forward);      // metres between the front and the rear wheels
            float angle = Mathf.Atan(bend * axles) * Mathf.Rad2Deg;
            float limit = Mathf.Lerp(1, .26f, Mathf.InverseLerp(4, 38, Mathf.Abs(speed)));            // as in Car
            pilot.steer = Mathf.Clamp(angle / 28 / limit, -1, 1);
            if (to.z < 0) pilot.steer = to.x < 0 ? -1 : 1;

            float free = Mathf.Max(0, RaceRoad.ToCorner(along) - 6);
            float most = Mathf.Sqrt(cornerSpeed * cornerSpeed + 2 * 9 * free);
            pilot.gas = speed < most - .5f ? 1 : 0;
            pilot.brake = speed > most + 1.5f ? 1 : 0;

            pilot.handbrake = false;
            if (!go)
            {
                bool rolls = speed > 2;
                pilot.gas = 0;
                pilot.brake = rolls ? 1 : 0;
                pilot.handbrake = !rolls;
                return;
            }

            stuck = Mathf.Abs(speed) < 2 ? stuck + dt : 0;
            lost = onRoad ? 0 : lost + dt;
            if (stuck > 2.5f || lost > 3) PutBack();
        }

        void PutBack()
        {
            stuck = lost = 0;
            // Not on top of Sheru
            float s = along;
            if (other != null && Mathf.Abs(s - otherAlong) < 8) s = otherAlong - 10;
            aside = Lane;
            var at = RaceRoad.At(s, aside, out var way);
            along = s;
            car.PutAt(at + Vector3.up * .3f, Quaternion.LookRotation(way));
        }
    }
}
