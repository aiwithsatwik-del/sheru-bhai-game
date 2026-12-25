using UnityEngine;

namespace SheruBhai
{
    /// <summary>
    /// The ring road as one number: metres along it, clockwise seen from above. 0 is at (250, 10) on the east side, and it goes
    /// south from there. The shape is the same as SceneBuilder.RoadLine: a box with round corners. Another course for later, such
    /// as one through the city, only needs another At and Bend.
    /// </summary>
    public static class RaceRoad
    {
        const float Right = 250, Left = -250, Front = 80, Back = -190, Radius = 70;
        const float Side = Front - Back - 2 * Radius, Wide = Right - Left - 2 * Radius, Corner = Radius * Mathf.PI / 2;

        public const float Length = 2 * (Side + Wide) + 4 * Corner;
        /// <summary>Where the arch stands, and where the cars wait for the start.</summary>
        public const float Line = 14, Grid = 6;

        /// <summary>A place on the road. aside is counted from the middle, and plus is the inner side.</summary>
        public static Vector3 At(float along, float aside, out Vector3 way)
        {
            float s = Mathf.Repeat(along, Length);
            for (int i = 0; ; i++)
            {
                // Every side is a straight and then a corner to the right
                float straight = i % 2 == 0 ? Side : Wide;
                way = i == 0 ? Vector3.back : i == 1 ? Vector3.left : i == 2 ? Vector3.forward : Vector3.right;
                var inner = Vector3.Cross(Vector3.up, way);
                var from = i == 0 ? new Vector3(Right, 0, Front - Radius) : i == 1 ? new Vector3(Right - Radius, 0, Back) : i == 2 ? new Vector3(Left, 0, Back + Radius) : new Vector3(Left + Radius, 0, Front);
                if (s < straight) return from + way * s + inner * aside;
                s -= straight;
                if (s < Corner || i == 3)
                {
                    var centre = from + way * straight + inner * Radius;
                    var turn = Quaternion.Euler(0, s / Radius * Mathf.Rad2Deg, 0);
                    way = turn * way;
                    return centre - turn * inner * (Radius - aside);
                }
                s -= Corner;
            }
        }

        /// <summary>Metres to the next corner, and 0 inside one.</summary>
        public static float ToCorner(float along)
        {
            float s = Mathf.Repeat(along, Length);
            for (int i = 0; i < 4; i++)
            {
                float straight = i % 2 == 0 ? Side : Wide;
                if (s < straight) return straight - s;
                s -= straight;
                if (s < Corner) return 0;
                s -= Corner;
            }
            return 0;
        }

        /// <summary>
        /// Moves along to the place on the road beside p. It only looks a little ahead and back, so nobody can cut through the middle
        /// of the map. False when p is too far from the road, and along then stays as it was.
        /// </summary>
        public static bool Follow(Vector3 p, ref float along, out float aside)
        {
            float best = along, least = float.MaxValue;
            void Try(float s)
            {
                var d = At(s, 0, out _) - p;
                d.y = 0;
                if (d.sqrMagnitude >= least) return;
                least = d.sqrMagnitude;
                best = s;
            }
            for (float d = -12; d <= 48; d += 3) Try(along + d);
            float rough = best;
            for (float d = -2.5f; d <= 2.5f; d += .5f) Try(rough + d);
            var middle = At(best, 0, out var way);
            aside = Vector3.Dot(p - middle, Vector3.Cross(Vector3.up, way));
            if (least > 15 * 15) return false;
            along = best;
            return true;
        }

        /// <summary>The two jumps on the beach road stand on its outer side, so a careful driver stays on the inner one.</summary>
        public static bool NearJump(Vector3 p) => p.z > 70 && Mathf.Abs(Mathf.Abs(p.x) - 125) < 80;
    }
}
