using UnityEngine;

namespace SheruBhai
{
    /// <summary>Small questions the rest of the game asks about the big island: how far one sees, what this place is called, is he under the land.</summary>
    public static class IslandWays
    {
        /// <summary>The first city, seen from above.</summary>
        public static readonly Rect City = Rect.MinMaxRect(-960, -1210, 960, 450);

        /// <summary>The square of the world he may be in. Outside it the sea carries him back.</summary>
        public static Rect World => new Rect(IslandData.X0, IslandData.Z0, (IslandData.Nx - 1) * IslandData.Step, (IslandData.Nz - 1) * IslandData.Step);

        /// <summary>Metres to the first city. 0 inside it.</summary>
        public static float FromCity(Vector3 p)
        {
            float x = Mathf.Max(City.xMin - p.x, p.x - City.xMax, 0), z = Mathf.Max(City.yMin - p.z, p.z - City.yMax, 0);
            return Mathf.Sqrt(x * x + z * z);
        }

        /// <summary>
        /// Between the houses one sees as far as before. In the open country and from high up the hills far away come into the picture,
        /// so the fog moves out. The answer is a factor for World.Sight.
        /// </summary>
        public static float More(Vector3 eye)
        {
            if (!IslandData.Ready) return 1;
            float open = Mathf.Max(Mathf.InverseLerp(60, 600, FromCity(eye)), Mathf.InverseLerp(40, 170, eye.y));
            float most = Quality.Lite ? 2.2f : Quality.Level >= 2 ? 3 : Quality.Level == 1 ? 2.4f : 2;
            return Mathf.Lerp(1, most, Mathf.SmoothStep(0, 1, open));
        }

        /// <summary>He fell through the land. Then top is the ground above him.</summary>
        public static bool Under(Vector3 p, out float top)
        {
            top = 0;
            if (!IslandData.Ready || IslandData.Hole(p.x, p.z) || !World.Contains(new Vector2(p.x, p.z))) return false;
            top = IslandData.Height(p.x, p.z);
            return p.y < top - 5;
        }

        /// <summary>A place on the map gets the height of the ground there.</summary>
        public static Vector3 OnGround(Vector3 p)
        {
            if (IslandData.Ready && !IslandData.Hole(p.x, p.z)) p.y = Mathf.Max(IslandData.Height(p.x, p.z), SheruBhai.World.SeaLevel);
            return p;
        }

        /// <summary>The name of the part of the island this place is in.</summary>
        public static string Area(Vector3 p)
        {
            if (Mathf.Abs(p.x) < 62 && p.z < 61 && p.z > -60) return "Sheru's Estate";
            var all = CityMap.Now.districts;
            if (FromCity(p) < 30 || all.Length == 0) return "Sheru City";
            string name = "Sheru City";
            float best = float.PositiveInfinity;
            foreach (var d in all)
            {
                float x = p.x - d.x, z = p.z - d.z, away = x * x + z * z;
                if (away >= best) continue;
                best = away;
                name = d.name;
            }
            return name;
        }
    }
}
