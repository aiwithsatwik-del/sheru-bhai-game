using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Threading;
using UnityEngine;
using UnityEngine.Rendering;

namespace SheruBhai
{
    /// <summary>
    /// The roads outside the first city, built from the plan in CityMap: asphalt, pavements, lines, crash rails, junctions and bridges.
    /// They come and go in the same squares as the land (IslandLand) and are solid where the land is solid.
    /// </summary>
    [DefaultExecutionOrder(-290)]
    public class IslandRoads : MonoBehaviour
    {
        public Material road, paving, paint, yellow, dirt, rail;

        const int Road = 0, Paving = 1, Paint = 2, Yellow = 3, Dirt = 4, Rail = 5, Parts = 6;
        const float Kerb = .15f, Slope = 2.6f, Thick = 1.1f, Wall = .95f, PierEvery = 42;

        public static IslandRoads Now { get; private set; }

        [StructLayout(LayoutKind.Sequential)]
        struct Point { public Vector3 at, normal; public Vector4 tangent; public Color32 colour; public Vector2 uv, uv2; }
        static readonly VertexAttributeDescriptor[] layout =
        {
            new VertexAttributeDescriptor(VertexAttribute.Position, VertexAttributeFormat.Float32, 3),
            new VertexAttributeDescriptor(VertexAttribute.Normal, VertexAttributeFormat.Float32, 3),
            new VertexAttributeDescriptor(VertexAttribute.Tangent, VertexAttributeFormat.Float32, 4),
            new VertexAttributeDescriptor(VertexAttribute.Color, VertexAttributeFormat.UNorm8, 4),
            new VertexAttributeDescriptor(VertexAttribute.TexCoord0, VertexAttributeFormat.Float32, 2),
            new VertexAttributeDescriptor(VertexAttribute.TexCoord1, VertexAttributeFormat.Float32, 2)
        };

        /// <summary>One cut across a road.</summary>
        struct Cut { public Vector3 at, right, way; public float s, kerb; public bool lowLeft, lowRight; }

        class Line
        {
            public CityMap.Road road;
            public Cut[] cuts;
            public float[] across, tracks;      // where the asphalt has corners, from left to right, and how worn it is there
            public float half, outer, end;
            public bool dirt, plain, stopA, stopB;
        }

        class Tile
        {
            public readonly List<Vector2Int> pieces = new List<Vector2Int>();       // line, first cut
            public readonly List<int> junctions = new List<int>();
            public int number, lod = -1;
            public bool solid;
            public GameObject thing;
            public MeshFilter filter;
            public MeshRenderer look;
            public MeshCollider wall;
            public Mesh mesh, hard;
            public Build build;
        }

        class Build
        {
            public Tile tile;
            public Tile from;                   // read by the other thread
            public int lod;
            public bool hard;                   // with the shape for wheels and feet
            public Vector3 origin;
            public volatile int state;          // 0 free, 1 working, 2 shape done, 3 failed, 4 cooking, 5 cooked
            public readonly List<Point> points = new List<Point>(8192);
            public readonly List<int>[] corners = new List<int>[Parts];
            public readonly List<Vector3> hardPoints = new List<Vector3>(4096);
            public readonly List<int> hardCorners = new List<int>(8192);
            public Mesh cooked;
#if UNITY_6000_4_OR_NEWER
            public EntityId id;
#else
            public int id;
#endif
            public Build() { for (int i = 0; i < Parts; i++) corners[i] = new List<int>(4096); }
        }

        Tile[] tiles;
        readonly List<Tile> all = new List<Tile>();
        readonly List<Line> lines = new List<Line>();
        readonly Dictionary<int, Line> byRoad = new Dictionary<int, Line>();
        readonly Build[] builds = { new Build(), new Build() };
        // Recycle the visual mesh as a road tile leaves view. The collision mesh
        // is owned separately and can still be cooking on a worker.
        readonly Stack<Mesh> recycled = new Stack<Mesh>(12);
        readonly Build own = new Build();
        readonly Material[][] sets = new Material[1 << Parts][];
        WaitCallback shape;
        static readonly WaitCallback cook = o => Cook((Build)o);
        CityMap map;

        void Awake()
        {
            Now = this;
            shape = o => Shape((Build)o);
        }

        void OnDestroy()
        {
            if (Now == this) Now = null;
            foreach (var mesh in recycled) Destroy(mesh);
            foreach (var b in builds)
            {
                var wait = new SpinWait();
                while (b.state == 4) wait.SpinOnce();
                if (b.cooked != null) Destroy(b.cooked);
            }
            foreach (var t in all)
            {
                if (t.mesh != null) Destroy(t.mesh);
                if (t.hard != null) Destroy(t.hard);
            }
        }

        void Start() => Prepare();

        /// <summary>The roads of this land tile are solid, or it has none.</summary>
        public bool Solid(int tile) => tiles == null || tiles[tile] == null || tiles[tile].solid;

        /// <summary>Makes the roads of this land tile solid at once.</summary>
        public void Need(int tile)
        {
            Prepare();
            if (tiles == null || Solid(tile)) return;
            var t = tiles[tile];
            if (t.build != null) { t.build.tile = null; t.build = null; }
            (own.from, own.lod, own.hard, own.origin) = (t, 0, true, Corner(tile));
            Shape(own);
            if (own.state != 2) return;
            Show(t, own);
            Harden(t, HardMesh(own));
        }

        static Vector3 Corner(int tile)
        {
            int w = IslandLand.Now.TilesX;
            return new Vector3(IslandData.X0 + tile % w * IslandLand.Metres, 0, IslandData.Z0 + tile / w * IslandLand.Metres);
        }

        // ---------------------------------------------------------------- once, at the start

        void Prepare()
        {
            var land = IslandLand.Now;
            if (tiles != null || land == null || land.TilesX == 0) return;
            tiles = new Tile[land.TilesX * land.TilesZ];
            map = CityMap.Now;
            for (int i = map.cityRoads; i < map.roads.Length; i++)
            {
                var line = Lay(map.roads[i]);
                if (line == null) continue;
                byRoad[i] = line;
                lines.Add(line);
                for (int k = 0; k + 1 < line.cuts.Length; k++)
                    At((line.cuts[k].at + line.cuts[k + 1].at) / 2)?.pieces.Add(new Vector2Int(lines.Count - 1, k));
            }
            for (int i = map.cityNodes; i < map.junctions.Length; i++) At(map.junctions[i].Centre)?.junctions.Add(i);
        }

        Tile At(Vector3 at)
        {
            int i = IslandLand.Now.TileAt(at);
            if (i < 0) return null;
            if (tiles[i] == null) all.Add(tiles[i] = new Tile { number = i });
            return tiles[i];
        }

        Line Lay(CityMap.Road r)
        {
            float size = r.Size;
            if (size < 2) return null;
            var a = map.junctions[r.a];
            var b = map.junctions[r.b];
            // At the first city the road reaches a little into the junction that is already there
            float from = a.id < map.cityNodes ? Mathf.Max(0, a.size - 1.5f) : a.size, to = b.id < map.cityNodes ? Mathf.Max(0, b.size - 1.5f) : b.size;
            if (from + to > size - 1) { float k = Mathf.Max(0, size - 1) / (from + to); from *= k; to *= k; }
            float end = size - to;

            var s = new List<float> { from };
            void Go(float next)
            {
                float last = s[s.Count - 1];
                if (next - last < .3f) return;
                int n = Mathf.CeilToInt((next - last) / 12);
                for (int i = 1; i <= n; i++) s.Add(Mathf.Lerp(last, next, i / (float)n));
            }
            // The pavement ramps up in the first and last piece
            bool ramps = r.pavement > 0 && end - from > 6;
            if (ramps) Go(from + 1.5f);
            foreach (float m in r.metres) if (m > from + 2 && m < end - 2) Go(m);
            if (ramps) Go(end - 1.5f);
            if (end - s[s.Count - 1] < .3f && s.Count > 1) s[s.Count - 1] = end; else s.Add(end);

            float dropA = 0, dropB = 0;
            if (a.id < map.cityNodes) dropA = a.Centre.y + .03f - r.Sample(from, out _).y;
            if (b.id < map.cityNodes) dropB = b.Centre.y + .03f - r.Sample(end, out _).y;
            var line = new Line { road = r, half = r.width / 2, outer = r.width / 2 + r.pavement, end = end, cuts = new Cut[s.Count] };
            line.dirt = r.kind == "dirt";
            line.plain = line.dirt || r.kind == "lane";
            line.stopA = !line.plain && a.links.Count > 2 && a.id >= map.cityNodes;
            line.stopB = !line.plain && b.links.Count > 2 && b.id >= map.cityNodes;
            for (int i = 0; i < s.Count; i++)
            {
                Vector3 p = r.Sample(s[i], out var way);
                p.y += dropA * (1 - Mathf.SmoothStep(0, 1, (s[i] - from) / 40)) + dropB * (1 - Mathf.SmoothStep(0, 1, (end - s[i]) / 40));
                var flat = new Vector3(way.x, 0, way.z).normalized;
                if (flat == Vector3.zero) flat = Vector3.forward;
                var c = new Cut { at = p, way = way, right = new Vector3(flat.z, 0, -flat.x), s = s[i], kerb = ramps && (i == 0 || i == s.Count - 1) ? .01f : Kerb };
                if (r.kind == "hill" && !r.bridge)
                {
                    float off = line.outer + 13;
                    Vector3 left = p - c.right * off, right = p + c.right * off;
                    c.lowLeft = IslandData.Height(left.x, left.z) < p.y - 2.5f;
                    c.lowRight = IslandData.Height(right.x, right.z) < p.y - 2.5f;
                }
                else c.lowLeft = c.lowRight = r.kind == "highway" && !r.bridge;
                line.cuts[i] = c;
            }
            Across(line);
            return line;
        }

        // The wheels leave two darker tracks in each lane, see CityRoad.shader
        static void Across(Line line)
        {
            bool wide = line.road.kind == "avenue" || line.road.kind == "highway";
            float one = line.road.kind == "highway" ? 2.6f : wide ? 2.75f : 1.75f, two = line.road.kind == "highway" ? 6.2f : 6.25f;
            var at = new List<float> { 0 };
            void Lane(float middle)
            {
                foreach (float a in new[] { middle - .78f, middle, middle + .78f })
                    if (a < line.half - .2f) at.Add(a);
            }
            if (!line.dirt)
            {
                Lane(one);
                if (wide) { at.Add((one + two) / 2); Lane(two); }
            }
            at.Add(line.half);
            int n = at.Count;
            line.across = new float[n * 2 - 1];
            line.tracks = new float[n * 2 - 1];
            for (int i = 0; i < n; i++)
            {
                float a = at[i], track = wide ? Mathf.Min(Mathf.Abs(a - one), Mathf.Abs(a - two)) : Mathf.Abs(a - one);
                float worn = i == 0 || i == n - 1 ? 0 : 1 - Mathf.Clamp01(Mathf.Abs(track - .78f) * 1.8f);
                (line.across[n - 1 + i], line.across[n - 1 - i]) = (a, -a);
                (line.tracks[n - 1 + i], line.tracks[n - 1 - i]) = (worn, worn);
            }
        }

        // ---------------------------------------------------------------- each frame

        void Update()
        {
            var land = IslandLand.Now;
            if (tiles == null) { Prepare(); return; }
            bool shown = false;
            foreach (var b in builds)
            {
                if (b.state < 2 || b.state == 4) continue;
                var t = b.tile;
                if (t == null)
                {
                    if (b.cooked != null) { Destroy(b.cooked); b.cooked = null; }
                    b.state = 0;
                    continue;
                }
                if (shown) continue;            // one in a frame
                shown = true;
                if (b.state == 2)
                {
                    Show(t, b);
                    if (b.hard)
                    {
                        b.cooked = HardMesh(b);
                        if (b.cooked != null)
                        {
#if UNITY_6000_4_OR_NEWER
                            b.id = b.cooked.GetEntityId();
#else
                            b.id = b.cooked.GetInstanceID();
#endif
                            b.state = 4;
                            ThreadPool.UnsafeQueueUserWorkItem(cook, b);
                            continue;
                        }
                        t.solid = true;
                    }
                }
                else if (b.state == 5)
                {
                    Harden(t, b.cooked);
                    b.cooked = null;
                }
                t.build = null;
                b.tile = null;
                b.state = 0;
            }

            Tile best = null;
            int lod = 0, least = int.MaxValue;
            bool hard = false;
            foreach (var t in all)
            {
                if (t.build != null) continue;
                int want = land.Lod(t.number);
                bool solid = land.Wanted(t.number);
                if (solid) want = 0;
                if (t.solid && !solid) Soften(t);
                if (want < 0)
                {
                    if (t.lod >= 0) Drop(t);
                    continue;
                }
                if (want == t.lod && (t.solid || !solid)) continue;
                int score = solid ? 0 : t.lod < 0 ? 1 + want : 5 + want;
                if (score >= least) continue;
                (least, best, lod, hard) = (score, t, want, solid);
            }
            if (best == null) return;
            foreach (var b in builds)
            {
                if (b.state != 0) continue;
                (b.tile, b.from, b.lod, b.hard, b.origin) = (best, best, lod, hard, Corner(best.number));
                best.build = b;
                b.state = 1;
                ThreadPool.UnsafeQueueUserWorkItem(shape, b);
                return;
            }
        }

        static void Cook(Build b)
        {
            try { Physics.BakeMesh(b.id, false); }
            catch (Exception e) { Debug.LogException(e); }
            b.state = 5;
        }

        void Show(Tile t, Build b)
        {
            if (t.thing == null)
            {
                t.thing = new GameObject("Roads") { layer = 0 };
                t.thing.transform.SetParent(transform, false);
                t.thing.transform.localPosition = b.origin;
                t.filter = t.thing.AddComponent<MeshFilter>();
                t.look = t.thing.AddComponent<MeshRenderer>();
                t.look.lightProbeUsage = LightProbeUsage.Off;
                t.wall = t.thing.AddComponent<MeshCollider>();
                t.wall.enabled = false;
            }
            if (t.mesh == null)
            {
                t.mesh = recycled.Count > 0 ? recycled.Pop() : new Mesh { name = "Island roads" };
                t.filter.sharedMesh = t.mesh;
            }
            var m = t.mesh;
            m.Clear();
            m.SetVertexBufferParams(b.points.Count, layout);
            m.SetVertexBufferData(b.points, 0, 0, b.points.Count);
            m.indexFormat = b.points.Count > 65000 ? IndexFormat.UInt32 : IndexFormat.UInt16;
            int mask = 0, n = 0;
            for (int i = 0; i < Parts; i++) if (b.corners[i].Count > 0) { mask |= 1 << i; n++; }
            m.subMeshCount = n;
            n = 0;
            for (int i = 0; i < Parts; i++) if (b.corners[i].Count > 0) m.SetTriangles(b.corners[i], n++, false);
            m.RecalculateBounds();
            t.look.sharedMaterials = Set(mask);
            t.look.shadowCastingMode = ShadowCastingMode.Off;      // flat things: their shadow cost far more than it showed
            t.thing.SetActive(true);
            t.lod = b.lod;
        }

        Material[] Set(int mask)
        {
            if (sets[mask] != null) return sets[mask];
            var list = new List<Material>();
            for (int i = 0; i < Parts; i++)
                if ((mask & 1 << i) != 0) list.Add(i == Road ? road : i == Paving ? paving : i == Paint ? paint : i == Yellow ? yellow : i == Dirt ? dirt : rail);
            return sets[mask] = list.ToArray();
        }

        static Mesh HardMesh(Build b)
        {
            if (b.hardCorners.Count == 0) return null;
            var m = new Mesh { name = "Island roads, solid", indexFormat = b.hardPoints.Count > 65000 ? IndexFormat.UInt32 : IndexFormat.UInt16 };
            m.SetVertices(b.hardPoints);
            m.SetTriangles(b.hardCorners, 0, true);
            return m;
        }

        void Harden(Tile t, Mesh hard)
        {
            Soften(t);
            t.hard = hard;
            t.wall.sharedMesh = hard;
            t.wall.enabled = hard != null;
            t.solid = true;
        }

        void Soften(Tile t)
        {
            t.solid = false;
            if (t.wall == null) return;
            t.wall.enabled = false;
            t.wall.sharedMesh = null;
            if (t.hard != null) Destroy(t.hard);
            t.hard = null;
        }

        void Drop(Tile t)
        {
            Soften(t);
            t.lod = -1;
            t.thing.SetActive(false);
            t.filter.sharedMesh = null;
            if (recycled.Count < 12) recycled.Push(t.mesh);
            else Destroy(t.mesh);
            t.mesh = null;
        }

        // ---------------------------------------------------------------- the shape, on another thread

        void Shape(Build b)
        {
            try
            {
                b.points.Clear();
                b.hardPoints.Clear();
                b.hardCorners.Clear();
                foreach (var c in b.corners) c.Clear();
                foreach (var p in b.from.pieces) Piece(b, lines[p.x], p.y);
                foreach (int j in b.from.junctions) Crossing(b, map.junctions[j]);
                b.state = 2;
            }
            catch (Exception e) { Debug.LogException(e); b.state = 3; }
        }

        // Coarse ground may stand a little higher than the real one
        static float Lift(Build b) => b.lod == 0 ? 0 : b.lod == 1 ? .3f : .9f;

        void Piece(Build b, Line line, int i)
        {
            Cut p = line.cuts[i], q = line.cuts[i + 1];
            var r = line.road;
            int skin = line.dirt ? Dirt : Road;
            if (!r.bridge) { float lift = Lift(b); p.at.y += lift; q.at.y += lift; }
            float half = line.half, outer = line.outer;

            if (b.lod == 0)
                for (int k = 0; k + 1 < line.across.Length; k++)
                    Strip(b, skin, p, q, line.across[k], 0, line.across[k + 1], 0, 0, line.tracks[k], line.tracks[k + 1], half);
            else Strip(b, skin, p, q, -half, 0, half, 0, 0, .35f, .35f, half);
            if (b.hard) Hard(b, p, q, -half, 0, half, 0, 0);

            if (b.lod == 0 && r.pavement > 0)
            {
                Both(b, Paving, p, q, half, 0, half + .1f, 1, true);
                Both(b, Paving, p, q, half + .1f, 1, outer, 1, true);
            }
            float top = r.pavement > 0 ? 1 : 0;         // 1: as high as the pavement
            if (r.bridge) { Bridge(b, line, i, p, q, top); return; }
            if (b.lod < 2)
            {
                // A shoulder, then the slope that goes into the ground
                Both(b, Dirt, p, q, outer, top, outer + .7f, top, b.lod == 0, -.03f);
                Both(b, Dirt, p, q, outer + .7f, top, outer + .7f + Slope, top, b.lod == 0, -1 - (b.lod > 0 ? 1 : 0), -.03f);
            }
            if (b.lod > 0) return;
            if (!line.plain) Lines(b, line, i, p, q);
            if (p.s < line.cuts[0].s + 3 || q.s > line.end - 3) return;
            if (p.lowLeft && q.lowLeft) Guard(b, p, q, -(outer + .35f));
            if (p.lowRight && q.lowRight) Guard(b, p, q, outer + .35f);
        }

        // The same on both sides of the road. The height is counted from the asphalt: up says if the pavement's height comes on top.
        void Both(Build b, int part, in Cut p, in Cut q, float from, float upFrom, float to, float upTo, bool hard, float lowTo = 0, float lowFrom = 0)
        {
            // hTo and hFrom may differ between the cuts, because the pavement ramps up at its ends
            Cut a = p, c = q;
            Quad(b, part, a, c, from, upFrom * a.kerb + lowFrom, upFrom * c.kerb + lowFrom, to, upTo * a.kerb + lowTo, upTo * c.kerb + lowTo, 0, 0, to, b.hard && hard);
            Quad(b, part, a, c, -to, upTo * a.kerb + lowTo, upTo * c.kerb + lowTo, -from, upFrom * a.kerb + lowFrom, upFrom * c.kerb + lowFrom, 0, 0, to, b.hard && hard);
        }

        void Strip(Build b, int part, in Cut p, in Cut q, float left, float hl, float right, float hr, float lift, float wornLeft, float wornRight, float edge) =>
            Quad(b, part, p, q, left, hl + lift, hl + lift, right, hr + lift, hr + lift, wornLeft, wornRight, edge, false);

        static void Hard(Build b, in Cut p, in Cut q, float left, float hl, float right, float hr, float lift) =>
            HardQuad(b, Spot(p, left, hl + lift), Spot(q, left, hl + lift), Spot(q, right, hr + lift), Spot(p, right, hr + lift));

        static Vector3 Spot(in Cut c, float off, float h) => new Vector3(c.at.x + c.right.x * off, c.at.y + h, c.at.z + c.right.z * off);

        static void HardQuad(Build b, Vector3 p0, Vector3 p1, Vector3 p2, Vector3 p3)
        {
            int n = b.hardPoints.Count;
            b.hardPoints.Add(p0 - b.origin); b.hardPoints.Add(p1 - b.origin); b.hardPoints.Add(p2 - b.origin); b.hardPoints.Add(p3 - b.origin);
            Corners(b.hardCorners, n, n + 1, n + 2, n + 3);
        }

        static void Corners(List<int> t, int a, int b, int c, int d)
        {
            t.Add(a); t.Add(b); t.Add(c);
            t.Add(a); t.Add(c); t.Add(d);
        }

        // From a point left to a point right of it, seen along the road from its outer side. So a wall that faces right starts at its top.
        void Quad(Build b, int part, in Cut p, in Cut q, float left, float hlp, float hlq, float right, float hrp, float hrq, float wornLeft, float wornRight, float edge, bool hard)
        {
            Vector3 p0 = Spot(p, left, hlp), p1 = Spot(q, left, hlq), p2 = Spot(q, right, hrq), p3 = Spot(p, right, hrp);
            Vector3 n = Vector3.Cross(p2 - p0, p3 - p1).normalized;
            if (n.y > .9f)
            {
                // Flat: smooth along the road, and the picture lies on the world so pieces that overlap look the same
                Vector3 np = Vector3.Cross(p.way, p3 - p0).normalized, nq = Vector3.Cross(q.way, p2 - p1).normalized;
                Add(b, p0, np, left, wornLeft, edge); Add(b, p1, nq, left, wornLeft, edge);
                Add(b, p2, nq, right, wornRight, edge); Add(b, p3, np, right, wornRight, edge);
            }
            else
            {
                float high = Vector3.Distance(p0, p3) / 6;
                Vector4 tangent = new Vector4(p.way.x, p.way.y, p.way.z, -1);
                Wall_(b, p0, n, tangent, new Vector2(p.s / 6, high)); Wall_(b, p1, n, tangent, new Vector2(q.s / 6, high));
                Wall_(b, p2, n, tangent, new Vector2(q.s / 6, 0)); Wall_(b, p3, n, tangent, new Vector2(p.s / 6, 0));
            }
            int k = b.points.Count - 4;
            Corners(b.corners[part], k, k + 1, k + 2, k + 3);
            if (hard) HardQuad(b, p0, p1, p2, p3);
        }

        static void Wall_(Build b, Vector3 at, Vector3 n, Vector4 tangent, Vector2 uv) =>
            b.points.Add(new Point { at = at - b.origin, normal = n, tangent = tangent, colour = new Color32(128, 0, 0, 255), uv = uv });

        static void Add(Build b, Vector3 at, Vector3 n, float across, float worn, float edge)
        {
            float a = Mathf.Abs(across), old = Mathf.Clamp01(Mathf.PerlinNoise(at.x * .045f + 392, at.z * .045f + 558));
            b.points.Add(new Point
            {
                at = at - b.origin, normal = n, tangent = new Vector4(1, 0, 0, -1),
                colour = new Color32((byte)(old * 255), (byte)(worn * 255), (byte)(Mathf.Clamp01(1.2f + a - edge) * 255), 255),
                uv = new Vector2(at.x / 6, at.z / 6), uv2 = new Vector2(across, 0)
            });
        }

        // ---------------------------------------------------------------- lines

        void Lines(Build b, Line line, int i, in Cut p, in Cut q)
        {
            var r = line.road;
            bool wide = r.kind == "avenue" || r.kind == "highway";
            float from = line.cuts[0].s, to = line.end;
            if (wide)
            {
                Mark(b, Yellow, p, q, p.s, q.s, -.12f, .12f);
                Mark(b, Yellow, p, q, p.s, q.s, .12f, .12f);
                float middle = r.kind == "highway" ? 4.4f : 4.5f;
                Dashes(b, Paint, p, q, middle, 3, 9);
                Dashes(b, Paint, p, q, -middle, 3, 9);
            }
            else if (r.kind == "hill") Mark(b, Yellow, p, q, p.s, q.s, 0, .12f);
            else Dashes(b, Paint, p, q, 0, 3, r.kind == "street" ? 6 : 9);
            if (r.kind != "street")
            {
                Mark(b, Paint, p, q, p.s, q.s, -(line.half - .3f), .12f);
                Mark(b, Paint, p, q, p.s, q.s, line.half - .3f, .12f);
            }
            // We drive on the left, so the stop line crosses the left half
            if (line.stopB && q.s > to - .01f) Mark(b, Paint, p, q, Mathf.Max(p.s, to - .7f), to - .3f, -(line.half - .4f) / 2, line.half - .6f);
            if (line.stopA && p.s < from + .01f) Mark(b, Paint, p, q, from + .3f, Mathf.Min(q.s, from + .7f), (line.half - .4f) / 2, line.half - .6f);
        }

        void Dashes(Build b, int part, in Cut p, in Cut q, float off, float on, float every)
        {
            for (int k = Mathf.FloorToInt((p.s - on) / every); k * every < q.s; k++)
                Mark(b, part, p, q, Mathf.Max(p.s, k * every), Mathf.Min(q.s, k * every + on), off, .13f);
        }

        void Mark(Build b, int part, in Cut p, in Cut q, float from, float to, float off, float wide)
        {
            if (to - from < .05f) return;
            Cut u = Between(p, q, from), v = Between(p, q, to);
            const float up = .015f;
            Vector3 n = Vector3.Cross(p.way, p.right).normalized;
            var colour = part == Yellow ? new Color32(255, 156, 10, 255) : new Color32(255, 255, 255, 255);
            Line_(b, Spot(u, off - wide / 2, up), n, colour); Line_(b, Spot(v, off - wide / 2, up), n, colour);
            Line_(b, Spot(v, off + wide / 2, up), n, colour); Line_(b, Spot(u, off + wide / 2, up), n, colour);
            int k = b.points.Count - 4;
            Corners(b.corners[part], k, k + 1, k + 2, k + 3);
        }

        static void Line_(Build b, Vector3 at, Vector3 n, Color32 colour) =>
            b.points.Add(new Point { at = at - b.origin, normal = n, tangent = new Vector4(1, 0, 0, -1), colour = colour, uv = new Vector2(at.x * .14648f, .46f + Mathf.Sin(at.z * .32f) * .17f) });

        static Cut Between(in Cut p, in Cut q, float s)
        {
            float t = Mathf.InverseLerp(p.s, q.s, s);
            Cut c = p;
            c.at = Vector3.Lerp(p.at, q.at, t);
            c.right = Vector3.Lerp(p.right, q.right, t);
            c.s = s;
            return c;
        }

        // ---------------------------------------------------------------- rails and bridges

        // A steel band on posts. off is its middle, less than 0 on the left.
        void Guard(Build b, in Cut p, in Cut q, float off)
        {
            const float t = .05f;
            Box(b, Rail, p, q, off, t, .42f, .74f, true, false);
            Post(b, Rail, p, off, .06f, -.6f, .7f);
            if (q.s - p.s > 5) Post(b, Rail, Between(p, q, (p.s + q.s) / 2), off, .06f, -.6f, .7f);
            if (!b.hard) return;
            // For wheels it is a closed wall
            const float w = .1f;
            Hard(b, p, q, off - w, -.5f, off - w, .85f, 0);
            Hard(b, p, q, off - w, .85f, off + w, .85f, 0);
            Hard(b, p, q, off + w, .85f, off + w, -.5f, 0);
        }

        // A beam along the road
        void Box(Build b, int part, in Cut p, in Cut q, float off, float half, float low, float high, bool under, bool hard)
        {
            Quad(b, part, p, q, off - half, low, low, off - half, high, high, 0, 0, 99, hard && b.hard);
            Quad(b, part, p, q, off - half, high, high, off + half, high, high, 0, 0, 99, hard && b.hard);
            Quad(b, part, p, q, off + half, high, high, off + half, low, low, 0, 0, 99, hard && b.hard);
            if (under) Quad(b, part, p, q, off + half, low, low, off - half, low, low, 0, 0, 99, false);
        }

        // Four sides of an upright, counted from the road's height
        void Post(Build b, int part, in Cut c, float off, float half, float low, float high, float along = 0, bool hard = false)
        {
            if (along <= 0) along = half;
            Vector3 fwd = new Vector3(-c.right.z, 0, c.right.x) * along;
            Cut near = c, far = c;
            near.at -= fwd; near.s -= along;
            far.at += fwd; far.s += along;
            Quad(b, part, near, far, off - half, low, low, off - half, high, high, 0, 0, 99, hard && b.hard);
            Quad(b, part, near, far, off + half, high, high, off + half, low, low, 0, 0, 99, hard && b.hard);
            End(b, part, Spot(near, off - half, low), Spot(near, off - half, high), Spot(near, off + half, high), Spot(near, off + half, low), hard);
            End(b, part, Spot(far, off + half, low), Spot(far, off + half, high), Spot(far, off - half, high), Spot(far, off - half, low), hard);
        }

        static void End(Build b, int part, Vector3 p0, Vector3 p1, Vector3 p2, Vector3 p3, bool hard)
        {
            Vector3 n = Vector3.Cross(p1 - p0, p3 - p0).normalized;
            Vector3 side = (p3 - p0).normalized;
            var tangent = new Vector4(side.x, side.y, side.z, -1);
            float w = Vector3.Distance(p0, p3) / 6, h = Vector3.Distance(p0, p1) / 6;
            Wall_(b, p0, n, tangent, Vector2.zero); Wall_(b, p1, n, tangent, new Vector2(0, h));
            Wall_(b, p2, n, tangent, new Vector2(w, h)); Wall_(b, p3, n, tangent, new Vector2(w, 0));
            int k = b.points.Count - 4;
            Corners(b.corners[part], k, k + 1, k + 2, k + 3);
            if (hard && b.hard) HardQuad(b, p0, p1, p2, p3);
        }

        void Bridge(Build b, Line line, int i, in Cut p, in Cut q, float top)
        {
            float outer = line.outer, edge = outer + .3f;
            // Railings of concrete, with the deck below them
            Box(b, Paving, p, q, outer + .15f, .15f, -Thick, Wall, false, true);
            Box(b, Paving, p, q, -outer - .15f, .15f, -Thick, Wall, false, true);
            Quad(b, Paving, p, q, edge, -Thick, -Thick, -edge, -Thick, -Thick, 0, 0, 99, b.hard);

            // The first pier stands half a gap from the start
            int k = Mathf.FloorToInt(p.s / PierEvery + .5f), next = Mathf.FloorToInt(q.s / PierEvery + .5f);
            for (; k < next; k++)
            {
                Cut c = Between(p, q, (k + .5f) * PierEvery);
                float ground = float.PositiveInfinity;
                for (int side = -1; side <= 1; side++)
                {
                    Vector3 at = Spot(c, side * outer * .6f, 0);
                    ground = Mathf.Min(ground, IslandData.Height(at.x, at.z));
                }
                float down = ground - c.at.y - 1;
                if (down > -Thick - 3) continue;
                Post(b, Paving, c, 0, outer * .92f, -Thick - 1.1f, -Thick + .05f, .9f);
                Post(b, Paving, c, 0, outer * .5f, down, -Thick - 1, .65f, true);
            }
        }

        // ---------------------------------------------------------------- junctions

        struct Arm { public float turn, half; public Vector3 left, right; public bool dirt; }

        void Crossing(Build b, CityMap.Junction j)
        {
            Vector3 lift = Vector3.up * Lift(b), centre = j.Centre + lift;
            var arms = new List<Arm>(6);
            bool dirtOnly = true, high = false;
            foreach (int id in j.links)
            {
                if (!byRoad.TryGetValue(id, out var line)) continue;
                bool starts = line.road.a == j.id;
                Cut c = starts ? line.cuts[0] : line.cuts[line.cuts.Length - 1];
                // Left and right as seen from the junction
                float side = starts ? 1 : -1;
                Vector3 to = Spot(c, 0, 0) - j.Centre;
                if (to.x * to.x + to.z * to.z < .01f) to = c.way * side;
                arms.Add(new Arm { turn = Mathf.Atan2(to.x, to.z), half = line.half, left = Spot(c, -line.half * side, 0) + lift, right = Spot(c, line.half * side, 0) + lift, dirt = line.dirt });
                dirtOnly &= line.dirt;
                high |= line.road.bridge;
            }
            if (arms.Count == 0) return;
            arms.Sort((x, y) => x.turn.CompareTo(y.turn));

            // The outline, clockwise from above: each road's end from its left to its right side, then over to the next road
            var rim = new List<Vector3>();
            var open = new List<bool>();        // from this point to the next one no road joins
            float round = 0;
            foreach (var a in arms) round = Mathf.Max(round, a.half);
            if (j.kind == "roundabout") round = Mathf.Max(round, j.size);
            for (int i = 0; i < arms.Count; i++)
            {
                var a = arms[i];
                var next = arms[(i + 1) % arms.Count];
                rim.Add(a.left); open.Add(false);
                rim.Add(a.right); open.Add(true);
                float start = Turn(a.right - centre), sweep = Mathf.Repeat(Turn(next.left - centre) - start, 2 * Mathf.PI);
                // Where edges of two narrow angles cross there is no corner between them
                if (sweep > 1.6f * Mathf.PI && arms.Count > 1) continue;
                float limit = j.kind == "roundabout" ? .3f : 2.4f;
                if (sweep < limit) continue;
                int n = Mathf.CeilToInt(sweep / .5f);
                for (int k = 1; k < n; k++)
                {
                    float turn = start + sweep * k / n, t = k / (float)n;
                    rim.Add(new Vector3(centre.x + Mathf.Sin(turn) * round, Mathf.Lerp(a.right.y, next.left.y, t), centre.z + Mathf.Cos(turn) * round));
                    open.Add(true);
                }
            }

            int part = dirtOnly ? Dirt : Road;
            int first = b.points.Count;
            Add(b, centre, Vector3.up, 0, 0, 99);
            foreach (var p in rim) Add(b, p, Vector3.up, 0, 0, 99);
            for (int i = 0; i < rim.Count; i++)
            {
                int next = (i + 1) % rim.Count;
                // Two roads that leave side by side already overlap here
                if (Vector3.Cross(rim[i] - centre, rim[next] - centre).y <= .001f) continue;
                b.corners[part].Add(first); b.corners[part].Add(first + 1 + i); b.corners[part].Add(first + 1 + next);
                if (b.hard)
                {
                    int k = b.hardPoints.Count;
                    b.hardPoints.Add(centre - b.origin); b.hardPoints.Add(rim[i] - b.origin); b.hardPoints.Add(rim[next] - b.origin);
                    b.hardCorners.Add(k); b.hardCorners.Add(k + 1); b.hardCorners.Add(k + 2);
                }
                if (!open[i] || b.lod > 1) continue;
                // The bank between two roads
                Vector3 along = rim[next] - rim[i];
                along.y = 0;
                if (along.sqrMagnitude < .01f) continue;
                Vector3 outward = Vector3.Cross(Vector3.up, along).normalized * -1;
                Vector3 low = outward * Slope + Vector3.down * (high ? Thick : 1);
                Bank(b, high ? Paving : Dirt, rim[i], rim[next], rim[next] + low, rim[i] + low);
            }
            if (j.kind == "roundabout" && j.size > 24) Island(b, centre);
        }

        static float Turn(Vector3 v) => Mathf.Atan2(v.x, v.z);

        static void Bank(Build b, int part, Vector3 p0, Vector3 p1, Vector3 p2, Vector3 p3)
        {
            // p0 to p1 runs clockwise along the edge, p2 and p3 lie outside of it
            Vector3 n = Vector3.Cross(p3 - p0, p1 - p0).normalized;
            if (n.y < 0) n = -n;
            Add(b, p0, n, 0, 0, 99); Add(b, p1, n, 0, 0, 99); Add(b, p2, n, 0, 0, 99); Add(b, p3, n, 0, 0, 99);
            int k = b.points.Count - 4;
            Corners(b.corners[part], k, k + 3, k + 2, k + 1);
            if (b.hard) HardQuad(b, p0, p3, p2, p1);
        }

        // The raised middle of a roundabout. Cars go round at 21 m, see CityMap.Turn.
        static void Island(Build b, Vector3 centre)
        {
            const int n = 20;
            const float wide = 16, high = .18f;
            Vector3 up = Vector3.up * high;
            for (int i = 0; i < n; i++)
            {
                float u = i * 2 * Mathf.PI / n, v = (i + 1) * 2 * Mathf.PI / n;
                Vector3 p = new Vector3(Mathf.Sin(u), 0, Mathf.Cos(u)), q = new Vector3(Mathf.Sin(v), 0, Mathf.Cos(v));
                int k = b.points.Count;
                Add(b, centre + up, Vector3.up, 0, 0, 99); Add(b, centre + up + p * wide, Vector3.up, 0, 0, 99); Add(b, centre + up + q * wide, Vector3.up, 0, 0, 99);
                b.corners[Paving].Add(k); b.corners[Paving].Add(k + 1); b.corners[Paving].Add(k + 2);
                Bank(b, Paving, centre + up + p * wide, centre + up + q * wide, centre + q * (wide + .3f), centre + p * (wide + .3f));
                if (!b.hard) continue;
                k = b.hardPoints.Count;
                b.hardPoints.Add(centre + up - b.origin); b.hardPoints.Add(centre + up + p * wide - b.origin); b.hardPoints.Add(centre + up + q * wide - b.origin);
                b.hardCorners.Add(k); b.hardCorners.Add(k + 1); b.hardCorners.Add(k + 2);
            }
        }
    }
}
