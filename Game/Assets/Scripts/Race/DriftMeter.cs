using UnityEngine;

namespace SheruBhai
{
    /// <summary>
    /// Counts points for a drift. Speed and angle give points, and a long drift makes them worth more, up to five times.
    /// They are safe when the car drives straight again. A crash takes the ones that are not safe yet.
    /// </summary>
    public class DriftMeter
    {
        const float LeastAngle = 12, MostAngle = 110, LeastSpeed = 5;

        public float Safe { get; private set; }
        public float Chain { get; private set; }
        public int Times => Mathf.Min(5, 1 + Mathf.FloorToInt(length / 1.5f));
        public bool Drifting { get; private set; }
        public float Total => Safe + Chain * Times;

        readonly Vehicle car;
        readonly Rigidbody body;
        float length, rest, condition, smoke;

        public DriftMeter(Vehicle v)
        {
            car = v;
            body = v.GetComponent<Rigidbody>();
            condition = v.Condition;
        }

        /// <summary>Degrees between where the car points and where it goes.</summary>
        public static float Angle(Vector3 forward, Vector3 speed)
        {
            forward.y = speed.y = 0;
            return Vector3.Angle(forward, speed);
        }

        /// <summary>True when a drift has just been lost in a crash.</summary>
        public bool Tick(bool inside, float dt)
        {
            if (car.Condition < condition - .001f)
            {
                condition = car.Condition;
                bool had = Chain > 0;
                Chain = length = 0;
                Drifting = false;
                return had;
            }
            condition = car.Condition;
            var v = body.linearVelocity;
            float speed = new Vector2(v.x, v.z).magnitude, angle = Angle(car.transform.forward, v);
            Drifting = inside && car.Grounded && speed > LeastSpeed && angle > LeastAngle && angle < MostAngle;
            if (Drifting)
            {
                rest = 0;
                length += dt;
                Chain += Mathf.Min(angle, 60) * speed * .12f * dt;
                smoke -= dt;
                if (smoke <= 0 && car.rearWheels != null)
                {
                    smoke = .06f;
                    foreach (var w in car.rearWheels) if (w != null) Fx.Steam(w.position + Vector3.down * .2f, .7f);
                }
            }
            else if (Chain > 0 && (rest += dt) > .9f) Bank();       // a short pause to change direction keeps the chain
            return false;
        }

        public void Bank()
        {
            Safe = Total;
            Chain = length = rest = 0;
        }
    }
}
