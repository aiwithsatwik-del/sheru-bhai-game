using System;
using UnityEngine;

namespace SheruBhai
{
    /// <summary>Where the water is: the sea in front of the beach, and every pool that is deep enough to swim in.</summary>
    public class Waters : MonoBehaviour
    {
        [Serializable]
        public class Pool
        {
            public string name;
            public Bounds water;                 // from the pool's floor up to the surface
        }

        public const float SeaFrom = 94;         // the sea lies behind this line, see SceneBuilder.Height
        // He turns back here by himself, far before the bed of the sea ends
        public const float SeaEnd = 235, SeaSide = 355;

        public Pool[] pools = new Pool[0];
        public Material drops, rings;

        public static Waters Instance { get; private set; }

        void Awake() => Instance = this;

        /// <summary>Finds the water at this place. The height does not matter, except that a pool on another floor does not count.</summary>
        public static bool At(Vector3 place, out float surface, out bool sea)
        {
            sea = false;
            surface = 0;
            if (Instance == null) return false;
            foreach (var p in Instance.pools)
            {
                var b = p.water;
                if (place.x < b.min.x || place.x > b.max.x || place.z < b.min.z || place.z > b.max.z) continue;
                if (place.y > b.max.y + 3 || place.y < b.min.y - 2) continue;
                surface = b.max.y;
                return true;
            }
            if (IslandData.Ready && !IslandData.Hole(place.x, place.z))
            {
                float ground = IslandData.Height(place.x, place.z);
                foreach (var l in IslandData.Lakes)
                {
                    if (Mathf.Abs(place.x - l.x) > l.wide / 2 + 8 || Mathf.Abs(place.z - l.z) > l.deep / 2 + 8) continue;
                    if (ground >= l.level || place.y > l.level + 6) continue;
                    surface = l.level;
                    return true;
                }
                if (ground >= World.SeaLevel || place.y > World.SeaLevel + 6) return false;
                surface = World.SeaLevel;
                sea = true;
                return true;
            }
            if (place.z < SeaFrom || place.y > World.SeaLevel + 6) return false;
            surface = World.SeaLevel;
            sea = true;
            return true;
        }

        /// <summary>The small waves he goes up and down with. Pools are almost still.</summary>
        public static float Wave(Vector3 place, bool sea)
        {
            float t = Time.time;
            return sea ? .045f * Mathf.Sin(t * 1.1f + place.x * .4f) + .03f * Mathf.Sin(t * 1.7f + place.z * .6f) : .008f * Mathf.Sin(t * 1.5f);
        }
    }
}
