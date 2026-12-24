using UnityEngine;

namespace SheruBhai
{
    /// <summary>
    /// The way he goes during a clip that turns him round or stops him, so his feet stay where they stand.
    /// Tools/retarget_walk.py makes the clips and prints these numbers: metres to his right, degrees to his right and
    /// metres ahead, every second frame, seen from where he began.
    /// </summary>
    public class StepPath
    {
        const float Beat = 2 / 30f;

        public readonly string clip;
        public readonly bool stops;
        /// <summary>Where in the walk (0 is the left heel coming down) this clip begins, and where the walk goes on after it.</summary>
        public readonly float begins, ends;
        readonly Vector3[] points;

        StepPath(string clip, bool stops, float begins, float ends, Vector3[] points)
        {
            this.clip = clip;
            this.stops = stops;
            this.begins = begins;
            this.ends = ends;
            this.points = points;
        }

        public float Length => (points.Length - 1) * Beat;

        /// <summary>x and z are the place, y is how far he has turned.</summary>
        public Vector3 At(float seconds)
        {
            float t = Mathf.Clamp(seconds / Beat, 0, points.Length - 1);
            int i = Mathf.Min((int)t, points.Length - 2);
            return Vector3.Lerp(points[i], points[i + 1], t - i);
        }

        /// <summary>The one of the two that fits the foot he stands on now.</summary>
        public static StepPath Nearest(float stride, StepPath a, StepPath b) => Away(stride, a.begins) <= Away(stride, b.begins) ? a : b;

        static float Away(float a, float b) => Mathf.Abs(Mathf.Repeat(a - b + .5f, 1) - .5f);

        public static readonly StepPath TurnLeft = new StepPath("walk_turn_left", false, .24f, .24f, new Vector3[]
            {
                new(0f, 0f, 0f), new(-0.001f, -7.1f, 0.065f), new(0.002f, -18.1f, 0.127f), new(0.013f, -33.1f, 0.177f), new(0.025f, -48.2f, 0.204f),
                new(0.032f, -66.8f, 0.227f), new(0.032f, -87.6f, 0.242f), new(0.029f, -103.5f, 0.251f), new(0.023f, -114.6f, 0.248f), new(0.016f, -124.2f, 0.227f),
                new(0.008f, -132.6f, 0.183f), new(0.002f, -140.2f, 0.118f), new(-0.001f, -149.0f, 0.055f), new(0f, -159.6f, -0.003f), new(0.000f, -170.2f, -0.061f),
                new(0f, -180.0f, -0.120f)
            });

        public static readonly StepPath TurnRight = new StepPath("walk_turn_right", false, .74f, .74f, new Vector3[]
            {
                new(0f, 0f, 0f), new(0.001f, 7.1f, 0.065f), new(-0.002f, 18.1f, 0.127f), new(-0.013f, 33.1f, 0.177f), new(-0.025f, 48.2f, 0.204f),
                new(-0.032f, 66.8f, 0.227f), new(-0.032f, 87.6f, 0.242f), new(-0.029f, 103.5f, 0.251f), new(-0.023f, 114.6f, 0.248f), new(-0.016f, 124.2f, 0.227f),
                new(-0.008f, 132.6f, 0.183f), new(-0.002f, 140.2f, 0.118f), new(0.001f, 149.0f, 0.055f), new(0.000f, 159.6f, -0.003f), new(0f, 170.2f, -0.061f),
                new(0f, 180.0f, -0.120f)
            });

        public static readonly StepPath Stop = new StepPath("walk_stop", true, .58f, 0, new Vector3[]
            {
                new(0f, 0f, 0f), new(-0.002f, 0f, 0.060f), new(-0.008f, 0f, 0.109f), new(-0.018f, 0f, 0.146f), new(-0.030f, 0f, 0.174f),
                new(-0.043f, 0f, 0.194f), new(-0.058f, 0f, 0.206f), new(-0.073f, 0f, 0.213f), new(-0.088f, 0f, 0.216f), new(-0.102f, 0f, 0.215f),
                new(-0.114f, 0f, 0.212f), new(-0.123f, 0f, 0.209f), new(-0.129f, 0f, 0.206f), new(-0.131f, 0f, 0.205f)
            });

        public static readonly StepPath StopRight = new StepPath("walk_stop_right", true, .08f, 0, new Vector3[]
            {
                new(0f, 0f, 0f), new(0.003f, 0f, 0.060f), new(0.010f, 0f, 0.106f), new(0.022f, 0f, 0.141f), new(0.037f, 0f, 0.165f),
                new(0.054f, 0f, 0.181f), new(0.072f, 0f, 0.189f), new(0.091f, 0f, 0.191f), new(0.109f, 0f, 0.189f), new(0.127f, 0f, 0.184f),
                new(0.141f, 0f, 0.178f), new(0.153f, 0f, 0.171f), new(0.161f, 0f, 0.167f), new(0.163f, 0f, 0.165f)
            });
    }
}
