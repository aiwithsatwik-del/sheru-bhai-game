using System.Collections.Generic;
using UnityEngine;

namespace SheruBhai
{
    /// <summary>
    /// Spends the phone's time only on what the player can see. Unity itself leaves out models behind the camera, but it still
    /// draws their shadows, and it draws everything that stands behind a building. This takes both away.
    /// It decides after the camera has moved and before the picture is drawn, so nothing can pop up late, even in a very fast
    /// turn: a model comes back in the same frame in which the model or its shadow could be seen.
    /// </summary>
    [DefaultExecutionOrder(200)]
    public class ViewKeeper : MonoBehaviour
    {
        /// <summary>To compare with and without it: F8 in a test build. Turning it off shows everything again.</summary>
        public static bool On = true;
        /// <summary>How many models it leaves out now, for the test panel.</summary>
        public static int Hidden { get; private set; }

        const int MostWalls = 12;                    // only the largest ones on the screen are asked, so it stays quick in a city
        const float Ground = -4;                     // the lowest place where a shadow can fall, under the beach

        class Thing
        {
            public Renderer[] renderers;
            public Bounds bounds;
            public bool moves, casts, off;
        }

        readonly List<Thing> things = new List<Thing>();
        readonly List<(float size, Bounds box)> walls = new List<(float, Bounds)>();
        readonly Vector3[] points = new Vector3[16];
        readonly Plane[] planes = new Plane[6];
        Rooms[] houses;
        SolidBlock[] blocks;
        Camera cam;

        void Start()
        {
            cam = Game.Instance.follow.GetComponent<Camera>();
            houses = FindObjectsByType<Rooms>();
            blocks = FindObjectsByType<SolidBlock>();
            var taken = new HashSet<Renderer>(Game.Instance.player.GetComponentsInChildren<Renderer>(true));
            foreach (var h in houses) foreach (var r in h.rooms) taken.UnionWith(r.renderers);       // Rooms does these
            foreach (var g in FindObjectsByType<LODGroup>())
            {
                var parts = new List<Renderer>();
                foreach (var l in g.GetLODs())
                    foreach (var r in l.renderers) if (r != null && taken.Add(r)) parts.Add(r);
                if (parts.Count > 0) Add(parts.ToArray());
            }
            foreach (var r in FindObjectsByType<Renderer>())
                if ((r is MeshRenderer || r is SkinnedMeshRenderer) && taken.Add(r)) Add(new[] { r });
        }

        void Add(Renderer[] parts)
        {
            var t = new Thing { renderers = parts };
            bool still = parts[0].GetComponentInParent<StandsStill>() != null;
            foreach (var r in parts) t.moves |= !still && !r.isPartOfStaticBatch;
            foreach (var r in parts) t.casts |= r.shadowCastingMode != UnityEngine.Rendering.ShadowCastingMode.Off;
            if (Measure(t)) things.Add(t);
        }

        static bool Measure(Thing t)
        {
            bool first = true;
            foreach (var r in t.renderers)
            {
                if (r == null) return false;
                if (first) t.bounds = r.bounds;
                else t.bounds.Encapsulate(r.bounds);
                first = false;
            }
            return true;
        }

        void LateUpdate()
        {
            if (Debug.isDebugBuild && UnityEngine.InputSystem.Keyboard.current != null && UnityEngine.InputSystem.Keyboard.current[UnityEngine.InputSystem.Key.F8].wasPressedThisFrame) On = !On;
            Hidden = 0;
            var eye = cam.transform.position;
            GeometryUtility.CalculateFrustumPlanes(cam, planes);
            FindWalls(eye);
            var sun = Game.Instance.world.sun;
            var light = sun != null ? sun.transform.forward : Vector3.down;
            for (int i = things.Count - 1; i >= 0; i--)
            {
                var t = things[i];
                if (t.moves && !Measure(t))                       // it was taken out of the game
                {
                    things.RemoveAt(i);
                    continue;
                }
                bool off = On && !Seen(t, eye, light);
                if (off) Hidden++;
                if (off == t.off) continue;
                t.off = off;
                foreach (var r in t.renderers) if (r != null) r.forceRenderingOff = off;
            }
        }

        bool Seen(Thing t, Vector3 eye, Vector3 light)
        {
            bool inView = GeometryUtility.TestPlanesAABB(planes, t.bounds);
            if (!inView && !t.casts) return false;
            int n = Corners(t.bounds, 0);
            if (t.casts)
            {
                if (light.y > -.08f) return true;                 // the shadow is endless
                // The model, its shadow and all between them lie inside these 16 points
                for (int i = 0; i < 8; i++) points[8 + i] = points[i] + light * Mathf.Max(0, (points[i].y - Ground) / -light.y);
                n = 16;
                if (!inView && Outside(n)) return false;
            }
            foreach (var w in walls) if (Behind(w.box, eye, n)) return false;
            return true;
        }

        int Corners(Bounds b, int from)
        {
            Vector3 c = b.center, e = b.extents;
            for (int i = 0; i < 8; i++) points[from + i] = new Vector3(c.x + ((i & 1) == 0 ? -e.x : e.x), c.y + ((i & 2) == 0 ? -e.y : e.y), c.z + ((i & 4) == 0 ? -e.z : e.z));
            return 8;
        }

        /// <summary>All points lie on the outer side of one edge of the picture.</summary>
        bool Outside(int n)
        {
            foreach (var p in planes)
            {
                int i = 0;
                while (i < n && p.GetDistanceToPoint(points[i]) < 0) i++;
                if (i == n) return true;
            }
            return false;
        }

        /// <summary>
        /// One box hides all points. Then it also hides everything between them, because the space behind a box, seen from one
        /// eye, has no dents.
        /// </summary>
        bool Behind(Bounds box, Vector3 eye, int n)
        {
            Vector3 lo = box.min - eye, hi = box.max - eye;
            for (int i = 0; i < n; i++)
            {
                var way = points[i] - eye;
                float from = 0, to = 1;
                if (!Cut(way.x, lo.x, hi.x, ref from, ref to) || !Cut(way.y, lo.y, hi.y, ref from, ref to) || !Cut(way.z, lo.z, hi.z, ref from, ref to)) return false;
            }
            return true;
        }

        static bool Cut(float way, float lo, float hi, ref float from, ref float to)
        {
            if (Mathf.Abs(way) < 1e-5f) return lo <= 0 && hi >= 0;
            float a = lo / way, b = hi / way;
            from = Mathf.Max(from, Mathf.Min(a, b));
            to = Mathf.Min(to, Mathf.Max(a, b));
            return from <= to;
        }

        void FindWalls(Vector3 eye)
        {
            walls.Clear();
            foreach (var h in houses)
                if (h != null && h.solid.Length > 0 && h.Closed) foreach (var b in h.solid) Wall(b, eye);
            foreach (var b in blocks) if (b != null) Wall(b.Box, eye);
        }

        void Wall(Bounds box, Vector3 eye)
        {
            float away = box.SqrDistance(eye);
            if (away < .01f || away > 300 * 300 || !GeometryUtility.TestPlanesAABB(planes, box)) return;
            float size = box.size.y * Mathf.Max(box.size.x, box.size.z) / away;
            int at = walls.Count;
            while (at > 0 && walls[at - 1].size < size) at--;
            if (at >= MostWalls) return;
            walls.Insert(at, (size, box));
            if (walls.Count > MostWalls) walls.RemoveAt(MostWalls);
        }

        void OnDisable()
        {
            foreach (var t in things)
            {
                t.off = false;
                foreach (var r in t.renderers) if (r != null) r.forceRenderingOff = false;
            }
        }
    }
}
