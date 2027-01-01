using System;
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

        class Group
        {
            public readonly List<Thing> things = new List<Thing>();
            public Thing whole;                      // everything together, only for a group in which nothing moves
            public SolidBlock[] blocks;
            public bool off;
        }

        static ViewKeeper now;
        readonly Group world = new Group();
        readonly List<Group> groups = new List<Group>();                                           // switched on now
        readonly Dictionary<Transform, Group> known = new Dictionary<Transform, Group>();          // measured once, also while off
        readonly List<(float size, Bounds box)> walls = new List<(float, Bounds)>();
        readonly Vector3[] points = new Vector3[16];
        readonly Plane[] planes = new Plane[6];
        Rooms[] houses;
        // A wall batch spans an entire side. Unity's centre-based LOD would
        // keep even the opposite side at close detail across the courtyard.
        readonly List<(LODGroup group, Bounds bounds, float size)> perimeter = new();
        Camera cam;

        void Awake()
        {
            now = this;
            groups.Add(world);
        }

        /// <summary>
        /// Call this in the frame in which a group of still models is switched on, after SetActive and before LateUpdate of order 200.
        /// It is measured the first time only.
        /// </summary>
        public static void Add(Transform group)
        {
            if (now == null || group == null) return;
            if (!now.known.TryGetValue(group, out var g))
            {
                g = new Group { blocks = group.GetComponentsInChildren<SolidBlock>() };
                now.Collect(group.GetComponentsInChildren<LODGroup>(), group.GetComponentsInChildren<Renderer>(), new HashSet<Renderer>(), g, true);
                foreach (var t in g.things)
                {
                    if (g.whole == null) g.whole = new Thing { bounds = t.bounds };
                    else g.whole.bounds.Encapsulate(t.bounds);
                    g.whole.casts |= t.casts;
                }
                now.known[group] = g;
            }
            if (!now.groups.Contains(g)) now.groups.Add(g);
        }

        /// <summary>Call this when the group is switched off. Its measures are kept for the next time.</summary>
        public static void Remove(Transform group)
        {
            if (now != null && group != null && now.known.TryGetValue(group, out var g)) now.groups.Remove(g);
        }

        void Start()
        {
            cam = Game.Instance.follow.GetComponent<Camera>();
            houses = FindObjectsByType<Rooms>();
            world.blocks = Array.FindAll(FindObjectsByType<SolidBlock>(), b => b.GetComponentInParent<StreamedPart>() == null);
            var taken = new HashSet<Renderer>(Game.Instance.player.GetComponentsInChildren<Renderer>(true));
            foreach (var h in houses)
                foreach (var r in h.rooms)                       // Rooms does these
                {
                    taken.UnionWith(r.renderers);
                    taken.UnionWith(r.full);
                    taken.UnionWith(r.distant);
                }
            Collect(Array.FindAll(FindObjectsByType<LODGroup>(), g => g.GetComponentInParent<StreamedPart>() == null),
                Array.FindAll(FindObjectsByType<Renderer>(), r => r.GetComponentInParent<StreamedPart>() == null), taken, world, false);
        }

        void Collect(LODGroup[] models, Renderer[] others, HashSet<Renderer> taken, Group to, bool still)
        {
            foreach (var g in models)
            {
                var parts = new List<Renderer>();
                foreach (var l in g.GetLODs())
                    foreach (var r in l.renderers) if (r != null && taken.Add(r)) parts.Add(r);
                if (parts.Count > 0)
                {
                    Add(parts.ToArray(), to, still);
                    if (to == world && g.name.StartsWith("EstateWall_", StringComparison.Ordinal))
                        perimeter.Add((g, parts[0].bounds, g.size));
                }
            }
            foreach (var r in others)
                if ((r is MeshRenderer || r is SkinnedMeshRenderer) && taken.Add(r)) Add(new[] { r }, to, still);
        }

        void Add(Renderer[] parts, Group to, bool still)
        {
            var t = new Thing { renderers = parts };
            still |= parts[0].GetComponentInParent<StandsStill>() != null;
            foreach (var r in parts) t.moves |= !still && !r.isPartOfStaticBatch;
            foreach (var r in parts) t.casts |= r.shadowCastingMode != UnityEngine.Rendering.ShadowCastingMode.Off;
            if (Measure(t)) to.things.Add(t);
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

        bool shadows,lite;
        Rooms inside;
        void LateUpdate()
        {
            if (Debug.isDebugBuild && UnityEngine.InputSystem.Keyboard.current != null && UnityEngine.InputSystem.Keyboard.current[UnityEngine.InputSystem.Key.F8].wasPressedThisFrame) On = !On;
            Hidden = 0;
            var eye = cam.transform.position;
            foreach (var (group, bounds, size) in perimeter)
            {
                if (!group) continue;
                float distance = Mathf.Sqrt(bounds.SqrDistance(eye));
                float centre = Vector3.Distance(group.transform.TransformPoint(group.localReferencePoint), eye);
                // Equivalent to a 13 m section at the closest point on the wall.
                // Retain normal frustum culling, LOD bias and far disappearance.
                group.size = Mathf.Min(size * 2, 13 * centre / Mathf.Max(1, distance));
            }
            GeometryUtility.CalculateFrustumPlanes(cam, planes);
            FindWalls(eye);
            var sun = Game.Instance.world.sun;
            var light = sun != null ? sun.transform.forward : Vector3.down;
            lite=Quality.Lite;
            inside=null;
            if(lite)foreach(var h in houses)if(h && h.At(eye)>=0 && h.SealedView){inside=h;break;}
            shadows=!lite && sun && sun.enabled && sun.shadows!=LightShadows.None && sun.intensity>.01f;
            foreach (var g in groups)
            {
                bool none = On && g.whole != null && !Seen(g.whole, eye, light);
                if (none) Hidden += g.things.Count;
                if (none && g.off) continue;                      // nothing to do for a whole part of the city
                g.off = none;
                Look(g.things, none, eye, light);
            }
        }

        void Look(List<Thing> things, bool none, Vector3 eye, Vector3 light)
        {
            for (int i = things.Count - 1; i >= 0; i--)
            {
                var t = things[i];
                if (t.moves && !Measure(t))                       // it was taken out of the game
                {
                    things.RemoveAt(i);
                    continue;
                }
                bool off = none || On && !Seen(t, eye, light);
                if (off && !none) Hidden++;
                if (off == t.off) continue;
                t.off = off;
                foreach (var r in t.renderers) if (r != null) r.forceRenderingOff = off;
            }
        }

        bool Seen(Thing t, Vector3 eye, Vector3 light)
        {
            if(lite)
            {
                // No exterior geometry can be seen through a closed facade.
                if(inside && !t.bounds.Intersects(inside.house))return false;
                // Thin and purely decorative details stop contributing before they
                // become subpixel. Keep larger structures until the fog hides them.
                float d=t.bounds.SqrDistance(eye);
                if(d>240*240 || d>35*35 && t.bounds.size.sqrMagnitude<d*.00038f)return false;
            }
            bool inView = GeometryUtility.TestPlanesAABB(planes, t.bounds);
            bool shadow=t.casts && shadows && t.bounds.SqrDistance(eye) <=
                (Quality.Level==2 ? 90*90 : Quality.Level==1 ? 56*56 : 36*36);
            if (!inView && !shadow) return false;
            int n = Corners(t.bounds, 0);
            if (shadow)
            {
                if (light.y > -.08f && !inView) return true;
                if (light.y > -.08f)light.y=-.08f;                 // the shadow is endless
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
            foreach (var g in groups) foreach (var b in g.blocks) if (b != null) Wall(b.Box, eye);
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
            foreach (var wall in perimeter) if (wall.group) wall.group.size = wall.size;
            foreach (var g in groups)
            {
                g.off = false;
                foreach (var t in g.things)
                {
                    t.off = false;
                    foreach (var r in t.renderers) if (r != null) r.forceRenderingOff = false;
                }
            }
        }
    }
}
