using UnityEngine;

namespace SheruBhai
{
    /// <summary>
    /// How the door of a car moves. A click, a short jerk, a quick swing that slows down, and a soft stop with one small bounce.
    /// Shutting starts slowly and gains speed, so the last degrees are fast. Any car can use it, also those of the police.
    /// Tools/car_door_fit.py shows the same movement with Sheru in Blender.
    /// </summary>
    public class CarDoor
    {
        const float Latch = .1f;                    // the handle is pulled, and the door does not move yet

        readonly Car car;
        readonly Transform part;
        readonly Quaternion rest;
        float open, from, goal, clock, length;
        bool clicked, stopped;

        public CarDoor(Car car, Transform part)
        {
            this.car = car;
            this.part = part;
            rest = part.localRotation;
        }

        /// <summary>0 is shut and 1 is as far as it goes.</summary>
        public float Open => open;
        public float Goal => goal;
        public bool Moving { get; private set; }

        /// <summary>Call it as often as you like. Only a new wish starts a new swing, from wherever the door is.</summary>
        public void Move(float to)
        {
            if (Mathf.Approximately(to, goal)) return;
            goal = to;
            from = open;
            clock = from > .01f ? Latch : 0;
            float whole = (to > from ? car.doorRises ? 1.05f : .85f : car.doorRises ? .8f : .62f) * Mathf.Lerp(1, car.doorWeight, .5f);
            length = Mathf.Max(.25f, whole * Mathf.Sqrt(Mathf.Abs(to - from)));
            clicked = from > .01f;
            stopped = false;
            Moving = true;
        }

        public void Tick(float dt)
        {
            if (!Moving) return;
            if (goal < from && clock < Latch) clock = Latch;        // only opening waits for the handle
            clock += dt;
            if (!clicked)
            {
                clicked = true;
                Game.Instance.DoorHandle();
            }
            float t = Mathf.Clamp01((clock - Latch) / length);
            open = goal > from ? Mathf.LerpUnclamped(from, goal, car.doorRises ? Rise(t) : Swing(t)) : Mathf.Lerp(from, goal, Mathf.Pow(t, 2.2f));
            part.localRotation = Turned(open) * rest;
            if (goal > from && !stopped && t > StopAt)
            {
                stopped = true;
                Game.Instance.DoorStop();
            }
            if (t < 1) return;
            open = goal;
            Moving = false;
            if (goal > 0) return;
            Game.Instance.DoorShut(car.doorWeight);
            car.DoorSlammed();
        }

        /// <summary>How the door is turned when it is this far open, compared with the shut door.</summary>
        public Quaternion Turned(float how) => Quaternion.AngleAxis(car.doorAngle * how, car.doorAxis);

        const float StopAt = .82f;

        /// <summary>An ordinary door. It comes free with a jerk, and comes back about 3 degrees from its end stop.</summary>
        static float Swing(float t)
        {
            if (t >= StopAt) return 1 - .05f * Mathf.Sin((t - StopAt) / (1 - StopAt) * Mathf.PI);
            t /= StopAt;
            float jerk = .035f * Mathf.SmoothStep(0, 1, t / .08f);
            float u = Mathf.Clamp01((t - .08f) / .92f);
            u = Mathf.Lerp(u * u * (3 - 2 * u), 1 - (1 - u) * (1 - u), .6f);
            return Mathf.Lerp(jerk, 1, u);
        }

        /// <summary>A door that goes up. Slow at first, then the gas strut lifts it, and it settles softly.</summary>
        static float Rise(float t)
        {
            if (t >= StopAt) return 1 - .012f * Mathf.Sin((t - StopAt) / (1 - StopAt) * Mathf.PI);
            t /= StopAt;
            return .02f * Mathf.SmoothStep(0, 1, t / .08f) + .98f * t * t * t * (t * (6 * t - 15) + 10);
        }
    }
}
