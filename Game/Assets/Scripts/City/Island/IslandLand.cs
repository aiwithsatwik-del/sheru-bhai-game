using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Threading;
using UnityEngine;
using UnityEngine.Rendering;
using Debug = UnityEngine.Debug;

namespace SheruBhai
{
    /// <summary>
    /// The ground of the island. It comes in squares of 256 m around the camera, fine close by and coarse far away, and is solid around
    /// the player and everyone who drives. Other threads work out the shapes, so driving fast does not make the picture stop.
    /// </summary>
    [DefaultExecutionOrder(-300)]
    public class IslandLand : MonoBehaviour
    {
        public Material land;
        /// <summary>Not 0: this many metres of ground at most, whatever the picture quality.</summary>
        public int options;

        public const int Cells = 32;                    // squares of 8 m along one side of a tile
        public const float Metres = Cells * IslandData.Step;
        const int Workers = 4;
        const float SolidPlayer = 250, SolidOther = 110;

        /// <summary>The land in this scene, or nothing.</summary>
        public static IslandLand Now { get; private set; }
        public int TilesX { get; private set; }
        public int TilesZ { get; private set; }

        [StructLayout(LayoutKind.Sequential)]
        struct Point { public Vector3 at, normal; public Color32 kind, tint; public float water; }
        static readonly VertexAttributeDescriptor[] layout =
        {
            new VertexAttributeDescriptor(VertexAttribute.Position, VertexAttributeFormat.Float32, 3),
            new VertexAttributeDescriptor(VertexAttribute.Normal, VertexAttributeFormat.Float32, 3),
            new VertexAttributeDescriptor(VertexAttribute.Color, VertexAttributeFormat.UNorm8, 4),
            new VertexAttributeDescriptor(VertexAttribute.TexCoord0, VertexAttributeFormat.UNorm8, 4),
            new VertexAttributeDescriptor(VertexAttribute.TexCoord1, VertexAttributeFormat.Float32, 1)
        };
        const MeshUpdateFlags Quiet = MeshUpdateFlags.DontValidateIndices | MeshUpdateFlags.DontRecalculateBounds | MeshUpdateFlags.DontNotifyMeshUsers;

        class Tile
        {
            public int x, z, lod = -1;                  // lod: what is shown now
            public Shown shown;
            public Build build;                         // on its way
            public bool solid, wantSolid;
            public Bake bake;
        }

        class Shown
        {
            public GameObject thing;
            public MeshFilter filter;
            public MeshRenderer look;
            public MeshCollider wall;
            public Mesh mesh;
        }

        /// <summary>One shape that another thread works out.</summary>
        class Build
        {
            public Tile tile;                           // null: nobody waits for it any more
            public int x, z, lod, points, corners;
            public volatile int state;                  // 0 free, 1 working, 2 done, 3 failed
            public float low, high;
            public readonly Point[] point = new Point[33 * 33 + 4 * 33 + 1100];
            public readonly ushort[] corner = new ushort[32 * 32 * 6 + 4 * 32 * 6 + 1100 * 2];
            public readonly int[] number = new int[33 * 33];
        }

        class Bake
        {
            public volatile int state;
#if UNITY_6000_4_OR_NEWER
            public EntityId mesh;
#else
            public int mesh;
#endif
        }

        Tile[] tiles = Array.Empty<Tile>();
        readonly List<Tile> live = new List<Tile>(512);
        readonly List<Build> builds = new List<Build>();
        readonly Build own = new Build();               // for what must be there at once
        readonly Stack<Shown> spare = new Stack<Shown>();
        readonly Stack<Mesh> spareMeshes = new Stack<Mesh>();
        readonly Stack<Bake> spareBakes = new Stack<Bake>();
        readonly List<Rigidbody> held = new List<Rigidbody>();
        readonly List<Vector3> feet = new List<Vector3>();      // where the ground must be solid: the first is the player
        static readonly WaitCallback shape = o => Shape((Build)o);
        static readonly WaitCallback bakeOne = o => Cook((Bake)o);
        readonly Stopwatch clock = new Stopwatch();
        Player player;
        Camera eye;

        void Awake() => Now = this;
        void OnDestroy()
        {
            if (Now == this) Now = null;
            foreach (var t in live)
            {
                Settle(t);
                if (t.shown != null) Destroy(t.shown.mesh);
            }
            foreach (var m in spareMeshes) Destroy(m);
        }

        void Start()
        {
            IslandData.Load();
            if (!IslandData.Ready) { enabled = false; return; }
            TilesX = (IslandData.Nx - 2) / Cells + 1;
            TilesZ = (IslandData.Nz - 2) / Cells + 1;
            tiles = new Tile[TilesX * TilesZ];
            for (int z = 0; z < TilesZ; z++)
                for (int x = 0; x < TilesX; x++)
                    if (!Empty(x, z)) tiles[z * TilesX + x] = new Tile { x = x, z = z };
            for (int i = 0; i < Workers; i++) builds.Add(new Build());
            player = FindAnyObjectByType<Player>();
            if (player != null) player.Moved += Arrived;
            eye = Camera.main;
            // The first picture must not show a world with holes, and nobody may fall
            Vector3 from = player != null ? player.transform.position : eye != null ? eye.transform.position : Vector3.zero;
            foreach (var t in tiles)
                if (t != null && Away(t, from) < 420) AtOnce(t, Want(Away(t, from), -1));
            Need(from);
        }

        void Arrived() => Need(player.transform.position);

        static bool Empty(int x, int z)
        {
            for (int j = 0; j < Cells; j++)
                for (int i = 0; i < Cells; i++)
                    if (!IslandData.HoleAt(x * Cells + i, z * Cells + j)) return false;
            return true;
        }

        // ---------------------------------------------------------------- what others may ask

        /// <summary>The number of the tile that holds this place, or -1.</summary>
        public int TileAt(Vector3 at)
        {
            int x = Mathf.FloorToInt((at.x - IslandData.X0) / Metres), z = Mathf.FloorToInt((at.z - IslandData.Z0) / Metres);
            return x < 0 || z < 0 || x >= TilesX || z >= TilesZ ? -1 : z * TilesX + x;
        }
        /// <summary>Grid spacing in metres: 8, 16, 32, 64 for levels 0..3, -1 if absent.</summary>
        public int Lod(int tile)
        {
            if (tiles[tile] != null) return tiles[tile].lod;
            float d = Away(tile % TilesX, tile / TilesX, Eye);
            return d > Far ? -1 : Want(d, -1);
        }
        /// <summary>The ground of this tile should be solid, because somebody is near.</summary>
        public bool Wanted(int tile) => tiles[tile] != null ? tiles[tile].wantSolid : Close(tile % TilesX, tile / TilesX, 0);

        /// <summary>You can stand here now. Also true in the first city and outside the world, where this land has no say.</summary>
        public static bool Solid(Vector3 at)
        {
            if (Now == null || !IslandData.Ready || Now.tiles.Length == 0 || IslandData.Hole(at.x, at.z)) return true;
            int i = Now.TileAt(at);
            if (i < 0) return true;
            var t = Now.tiles[i];
            return (t == null || t.solid) && (IslandRoads.Now == null || IslandRoads.Now.Solid(i));
        }

        /// <summary>Makes the ground here solid at once. For a jump to another place: call it before he is put there.</summary>
        public static void Need(Vector3 at)
        {
            if (Now == null || !IslandData.Ready || Now.tiles.Length == 0) return;
            int last = -1;
            for (int k = 0; k < 4; k++)     // he may stand on the line between tiles
            {
                int i = Now.TileAt(at + new Vector3((k & 1) * 24 - 12, 0, (k >> 1) * 24 - 12));
                if (i < 0 || i == last) continue;
                last = i;
                Now.Harden(i);
            }
        }

        void Harden(int i)
        {
            var t = tiles[i];
            if (t != null && !t.solid)
            {
                if (t.lod != 0) AtOnce(t, 0);
                Settle(t);
                if (t.shown == null) return;
                t.wantSolid = t.solid = true;
                t.shown.wall.sharedMesh = t.shown.mesh;
                t.shown.wall.enabled = true;
            }
            if (IslandRoads.Now != null) IslandRoads.Now.Need(i);
        }

        // ---------------------------------------------------------------- each frame

        Vector3 Eye => eye != null ? eye.transform.position : feet.Count > 0 ? feet[0] : Vector3.zero;
        float Far => options > 0 ? options : 450 * World.Sight * World.More + 200;
        static float Fine => Quality.Lite ? 100 : Quality.Level == 0 ? 120 : Quality.Level == 1 ? 150 : 190;
        static float Middle => Quality.Lite ? 280 : Quality.Level == 0 ? 380 : Quality.Level == 1 ? 470 : 580;

        static int Want(float d, int has)
        {
            // It turns coarse a little later than it turned fine, so it does not flicker on the line
            if (d < Fine + (has == 0 ? 40 : 0)) return 0;
            if (d < Middle + (has == 1 || has == 0 ? 50 : 0)) return 1;
            // A 32 m grid at the horizon costs 192 triangles per tile including skirts.
            // Four spans per side retain the skyline for 64 triangles.
            return d < (Quality.Level == 0 ? 850 : 1500) + (has >= 0 && has < 3 ? 120 : 0) ? 2 : 3;
        }

        static float Away(Tile t, Vector3 from) => Away(t.x, t.z, from);
        static float Away(int tx, int tz, Vector3 from)
        {
            float x = IslandData.X0 + (tx + .5f) * Metres, z = IslandData.Z0 + (tz + .5f) * Metres;
            float dx = Mathf.Max(0, Mathf.Abs(from.x - x) - Metres / 2), dz = Mathf.Max(0, Mathf.Abs(from.z - z) - Metres / 2);
            return Mathf.Sqrt(dx * dx + dz * dz);
        }

        bool Close(int tx, int tz, float extra)
        {
            for (int i = 0; i < feet.Count; i++)
                if (Away(tx, tz, feet[i]) < (i == 0 ? SolidPlayer : SolidOther) + extra) return true;
            return false;
        }

        // Runs before the physics: whoever would fall gets ground, or is held until it is there
        void FixedUpdate()
        {
            if (tiles.Length == 0) return;
            if (player != null && !Solid(player.transform.position)) Need(player.transform.position);
            for (int i = held.Count - 1; i >= 0; i--)
            {
                var b = held[i];
                if (b != null && !Solid(b.position)) continue;
                if (b != null) b.isKinematic = false;
                held.RemoveAt(i);
            }
            foreach (var v in Vehicle.All)
            {
                Vector3 at = v.transform.position;
                if (Solid(at) || !v.TryGetComponent(out Rigidbody b) || b.isKinematic) continue;
                b.isKinematic = true;
                held.Add(b);
            }
        }

        void Update()
        {
            if (tiles.Length == 0) return;
            if (eye == null) eye = Camera.main;
            feet.Clear();
            feet.Add(player != null ? player.transform.position : Eye);
            foreach (var v in Vehicle.All)
                if (v.Driven) feet.Add(v.transform.position);

            clock.Restart();
            for (int i = 0; i < builds.Count; i++)
            {
                var b = builds[i];
                if (b.state < 2) continue;
                if (b.tile != null)
                {
                    if (clock.Elapsed.TotalMilliseconds > 1.2) continue;
                    if (b.state == 2) Show(b.tile, b);
                    b.tile.build = null;
                    b.tile = null;
                }
                b.state = 0;
            }

            Vector3 from = Eye;
            float dropAt = Far + 120;
            for (int i = live.Count - 1; i >= 0; i--)
            {
                var t = live[i];
                float d = Away(t, from);
                t.wantSolid = Close(t.x, t.z, t.solid || t.bake != null ? 60 : 0);
                if (t.bake != null)
                {
                    if (t.bake.state == 1) continue;
                    spareBakes.Push(t.bake);
                    t.bake = null;
                    t.shown.wall.sharedMesh = t.shown.mesh;     // quick, the hard part is done
                    t.shown.wall.enabled = true;
                    t.solid = true;
                }
                else if (t.wantSolid && !t.solid && t.lod == 0) Cook(t);
                else if (!t.wantSolid && t.solid)
                {
                    t.solid = false;
                    t.shown.wall.enabled = false;
                    t.shown.wall.sharedMesh = null;
                }
                if (d > dropAt && !t.wantSolid && t.bake == null) Drop(t, i);
            }

            for (int i = 0; i < builds.Count; i++)
                if (builds[i].state == 0 && !Next(builds[i])) break;
        }

        // Finds the tile that needs a new shape most
        bool Next(Build b)
        {
            Tile best = null;
            int lod = 0;
            float least = float.PositiveInfinity, far = Far;
            Vector3 from = Eye;
            int x0 = Index(from.x - far, IslandData.X0, TilesX), x1 = Index(from.x + far, IslandData.X0, TilesX);
            int z0 = Index(from.z - far, IslandData.Z0, TilesZ), z1 = Index(from.z + far, IslandData.Z0, TilesZ);
            for (int z = z0; z <= z1; z++)
            for (int x = x0; x <= x1; x++)
            {
                var t = tiles[z * TilesX + x];
                if (t == null || t.build != null || t.bake != null) continue;
                float d = Away(t, from);
                bool solid = Close(t.x, t.z, 0);
                if (d > far) continue;
                // Use distance above the highest ground as well as map distance for aerial views.
                // Physics tiles under the player always keep their actual collision surface.
                int want = solid || t.wantSolid || t.solid ? 0 : Want(Mathf.Max(d, from.y - 550), t.lod);
                if (want == t.lod) continue;
                // First the ground for feet and wheels, then holes in the picture, then finer or coarser
                float score = solid ? d * .1f - 1000 : t.lod < 0 ? d : d + 400 + (want > t.lod ? 2000 : 0);
                if (score >= least) continue;
                (least, best, lod) = (score, t, want);
            }
            if (best == null) return false;
            (b.tile, b.x, b.z, b.lod) = (best, best.x, best.z, lod);
            best.build = b;
            b.state = 1;
            ThreadPool.UnsafeQueueUserWorkItem(shape, b);
            return true;
        }

        static int Index(float at, float from, int count) => Mathf.Clamp(Mathf.FloorToInt((at - from) / Metres), 0, count - 1);

        void Cook(Tile t)
        {
            var k = spareBakes.Count > 0 ? spareBakes.Pop() : new Bake();
#if UNITY_6000_4_OR_NEWER
            k.mesh = t.shown.mesh.GetEntityId();
#else
            k.mesh = t.shown.mesh.GetInstanceID();
#endif
            k.state = 1;
            t.bake = k;
            ThreadPool.UnsafeQueueUserWorkItem(bakeOne, k);
        }

        static void Cook(Bake k)
        {
            // If it fails, the collider does the work itself when it gets the shape
            try { Physics.BakeMesh(k.mesh, false); }
            catch (Exception e) { Debug.LogException(e); }
            k.state = 2;
        }

        // Nobody may touch a shape while another thread reads it
        void Settle(Tile t)
        {
            if (t.build != null) { t.build.tile = null; t.build = null; }
            if (t.bake == null) return;
            var wait = new SpinWait();
            while (t.bake.state == 1) wait.SpinOnce();
            spareBakes.Push(t.bake);
            t.bake = null;
        }

        void AtOnce(Tile t, int lod)
        {
            Settle(t);
            (own.x, own.z, own.lod) = (t.x, t.z, lod);
            Shape(own);
            if (own.state == 2) Show(t, own);
        }

        void Show(Tile t, Build b)
        {
            if (t.shown == null)
            {
                t.shown = spare.Count > 0 ? spare.Pop() : New();
                t.shown.thing.SetActive(true);
                live.Add(t);
            }
            var s = t.shown;
            var mesh = spareMeshes.Count > 0 ? spareMeshes.Pop() : NewMesh();
            mesh.SetVertexBufferParams(b.points, layout);
            mesh.SetVertexBufferData(b.point, 0, 0, b.points, 0, Quiet);
            mesh.SetIndexBufferParams(b.corners, IndexFormat.UInt16);
            mesh.SetIndexBufferData(b.corner, 0, 0, b.corners, Quiet);
            mesh.subMeshCount = 1;
            mesh.SetSubMesh(0, new SubMeshDescriptor(0, b.corners) { vertexCount = b.points }, Quiet);
            mesh.bounds = new Bounds(new Vector3(Metres / 2, (b.low + b.high) / 2, Metres / 2), new Vector3(Metres, b.high - b.low + 1, Metres));
            if (t.solid)
            {
                t.solid = false;
                s.wall.enabled = false;
                s.wall.sharedMesh = null;
            }
            if (s.mesh != null) spareMeshes.Push(s.mesh);
            s.mesh = mesh;
            s.filter.sharedMesh = mesh;
            s.thing.transform.localPosition = new Vector3(IslandData.X0 + t.x * Metres, 0, IslandData.Z0 + t.z * Metres);
            t.lod = b.lod;
        }

        void Drop(Tile t, int place)
        {
            Settle(t);
            var s = t.shown;
            s.wall.enabled = false;
            s.wall.sharedMesh = null;
            s.filter.sharedMesh = null;
            s.thing.SetActive(false);
            spareMeshes.Push(s.mesh);
            s.mesh = null;
            spare.Push(s);
            t.shown = null;
            t.solid = false;
            t.lod = -1;
            live[place] = live[live.Count - 1];
            live.RemoveAt(live.Count - 1);
        }

        static Mesh NewMesh()
        {
            var m = new Mesh { name = "Island land" };
            m.MarkDynamic();
            return m;
        }

        Shown New()
        {
            var g = new GameObject("Land") { layer = 0 };
            g.transform.SetParent(transform, false);
            var s = new Shown { thing = g, filter = g.AddComponent<MeshFilter>(), look = g.AddComponent<MeshRenderer>(), wall = g.AddComponent<MeshCollider>() };
            s.look.sharedMaterial = land;
            s.look.shadowCastingMode = ShadowCastingMode.Off;
            s.look.lightProbeUsage = LightProbeUsage.Off;
            s.wall.enabled = false;
            return s;
        }

        // ---------------------------------------------------------------- the shape, on another thread

        static void Shape(Build b)
        {
            try { Fill(b); b.state = 2; }
            catch (Exception e) { Debug.LogException(e); b.state = 3; }
        }

        static void Fill(Build b)
        {
            int step = 1 << b.lod, side = Cells / step, x0 = b.x * Cells, z0 = b.z * Cells;
            b.points = b.corners = 0;
            b.low = float.PositiveInfinity;
            b.high = float.NegativeInfinity;
            for (int z = 0; z <= side; z++)
                for (int x = 0; x <= side; x++)
                    b.number[z * (side + 1) + x] = Add(b, x * step, z * step, step);

            for (int z = 0; z < side; z++)
                for (int x = 0; x < side; x++)
                {
                    int holes = 0;
                    for (int j = 0; j < step; j++)
                        for (int i = 0; i < step; i++)
                            if (IslandData.HoleAt(x0 + x * step + i, z0 + z * step + j)) holes++;
                    if (holes == step * step) continue;
                    if (holes == 0)
                    {
                        int a = b.number[z * (side + 1) + x], c = b.number[(z + 1) * (side + 1) + x];
                        Square(b, a, c, c + 1, a + 1);
                        continue;
                    }
                    // The edge of the first city runs through this coarse square: only its small squares outside of the city
                    for (int j = 0; j < step; j++)
                        for (int i = 0; i < step; i++)
                        {
                            int u = x * step + i, v = z * step + j;
                            if (IslandData.HoleAt(x0 + u, z0 + v)) continue;
                            Square(b, Add(b, u, v, 1), Add(b, u, v + 1, 1), Add(b, u + 1, v + 1, 1), Add(b, u + 1, v, 1));
                        }
                }

            // A strip hangs down from each side, so no gap shows where a finer tile meets a coarser one
            float drop = 1.5f + step * 1.4f;
            for (int s = 0; s < 4; s++)
            {
                int last = -1;
                for (int i = 0; i <= side; i++)
                {
                    int x = s == 0 ? i : s == 1 ? side : s == 2 ? side - i : 0;
                    int z = s == 0 ? 0 : s == 1 ? i : s == 2 ? side : side - i;
                    int top = b.number[z * (side + 1) + x];
                    var p = b.point[top];
                    // Adjacent LODs can span eight samples. A fixed 3 m skirt left
                    // daylight through the cliffs when one side skipped a ridge.
                    // Cover the lowest possible neighbour, including its coarse inset.
                    int ix = b.x * Cells + x, iz = b.z * Cells + z;
                    float bottom = p.at.y - drop;
                    int reach = step <= 2 ? 4 : 8;
                    for (int offset = -reach; offset <= reach; offset++)
                    {
                        float h = (s & 1) == 0 ? IslandData.At(ix + offset, iz) : IslandData.At(ix, iz + offset);
                        bottom = Mathf.Min(bottom, h - reach * .6f - .1f);
                    }
                    p.at.y = bottom;
                    b.low = Mathf.Min(b.low, p.at.y);
                    int foot = b.points++;
                    b.point[foot] = p;
                    if (i > 0)
                    {
                        // The square of land behind this piece
                        int cx = x0 + (s == 0 ? (i - 1) * step : s == 1 ? Cells - 1 : s == 2 ? Cells - i * step : 0);
                        int cz = z0 + (s == 0 ? 0 : s == 1 ? (i - 1) * step : s == 2 ? Cells - 1 : Cells - i * step);
                        if (!IslandData.HoleAt(cx, cz)) Square(b, foot - 1, last, top, foot);
                    }
                    last = top;
                }
            }
        }

        static void Square(Build b, int a, int c, int d, int e)
        {
            var t = b.corner;
            int n = b.corners;
            t[n] = (ushort)a; t[n + 1] = (ushort)c; t[n + 2] = (ushort)d;
            t[n + 3] = (ushort)a; t[n + 4] = (ushort)d; t[n + 5] = (ushort)e;
            b.corners = n + 6;
        }

        static int Add(Build b, int x, int z, int step)
        {
            int ix = b.x * Cells + x, iz = b.z * Cells + z;
            float h = IslandData.At(ix, iz);
            if (step > 1)
            {
                // Coarse ground stays low, so it does not swallow a road that lies in a cut
                int r = step / 2;
                float low = h;
                for (int j = -r; j <= r; j += r)
                    for (int i = -r; i <= r; i += r) low = Mathf.Min(low, IslandData.At(ix + i, iz + j));
                h = Mathf.Max(h - step * .6f, low);
            }
            Vector3 n = IslandData.NormalAt(ix, iz);
            float wx = IslandData.X0 + ix * IslandData.Step, wz = IslandData.Z0 + iz * IslandData.Step;
            Paint(IslandData.KindAt(ix, iz), wx, h, wz, n, out Color32 kind, out Color32 tint);
            b.low = Mathf.Min(b.low, h);
            b.high = Mathf.Max(b.high, h);
            b.point[b.points] = new Point { at = new Vector3(x * IslandData.Step, h, z * IslandData.Step), normal = n, kind = kind, tint = tint, water = IslandSea.Level(wx, wz) };
            return b.points++;
        }

        // Which picture, and how it is coloured. The four weights are grass, earth, rock and sand; the tint is halved, its alpha takes colour out.
        static void Paint(byte kind, float x, float y, float z, Vector3 n, out Color32 weight, out Color32 tint)
        {
            float big = Mathf.PerlinNoise(x * .0021f + 311, z * .0021f + 177), mid = Mathf.PerlinNoise(x * .0093f + 71, z * .0093f + 503);
            float small = Mathf.PerlinNoise(x * .043f + 19, z * .043f + 231);
            Vector4 w;
            Vector3 c;
            float grey = 0;
            bool made = false;
            switch (kind)
            {
                case IslandData.Dry: w = new Vector4(.72f, .28f, 0, 0); c = new Vector3(1.75f, 1.12f, .95f); grey = .12f; break;
                case IslandData.Red: w = new Vector4(.12f, .88f, 0, 0); c = new Vector3(1.05f, 1, .95f); break;
                case IslandData.Forest: w = new Vector4(.68f, .32f, 0, 0); c = new Vector3(.62f, .66f, .6f); break;
                case IslandData.Rock: w = new Vector4(.12f, 0, .88f, 0); c = new Vector3(.62f, .58f, .54f); break;
                case IslandData.Sand: w = new Vector4(0, 0, 0, 1); c = new Vector3(1, .98f, .95f); break;
                case IslandData.Paddy: w = new Vector4(1, 0, 0, 0); c = new Vector3(1.05f, 1.4f, .8f); made = true; break;
                case IslandData.Town: w = new Vector4(.1f, .4f, 0, .5f); c = new Vector3(.72f, .7f, .68f); grey = .45f; made = true; break;
                case IslandData.SeaBed: w = new Vector4(0, 0, 0, 1); c = new Vector3(.8f, .8f, .74f); break;
                case IslandData.Concrete: w = new Vector4(0, 0, 0, 1); c = new Vector3(.6f, .6f, .6f); grey = .92f; made = true; break;
                case IslandData.Marsh: w = new Vector4(.7f, .3f, 0, 0); c = new Vector3(.72f, .74f, .62f); break;
                default: w = new Vector4(.95f, .05f, 0, 0); c = new Vector3(1.1f, 1.08f, 1); break;
            }
            if (!made && kind != IslandData.Sand && kind != IslandData.SeaBed)
            {
                // Bare patches of earth, and grass that is greener in one valley than in the next
                float bare = Mathf.Clamp01((mid * .7f + small * .5f - .74f) * 4) * .55f;
                w = Vector4.Lerp(w, new Vector4(0, 1, 0, 0), bare * w.x);
                c = Vector3.Scale(c, Vector3.Lerp(new Vector3(.84f, .94f, .9f), new Vector3(1.22f, 1.06f, .98f), Mathf.Clamp01(big * 1.4f - .2f)));
            }
            if (kind != IslandData.Town && kind != IslandData.Concrete)
            {
                float steep = Mathf.Clamp01((.88f - n.y + (small - .5f) * .06f) / .14f);
                w = Vector4.Lerp(w, new Vector4(0, 0, 1, 0), steep);
                c = Vector3.Lerp(c, new Vector3(.62f, .56f, .5f), steep);
            }
            c *= .86f + .28f * mid;
            weight = new Color32(Unit(w.x), Unit(w.y), Unit(w.z), Unit(w.w));
            tint = new Color32(Unit(c.x / 2), Unit(c.y / 2), Unit(c.z / 2), Unit(grey));
        }
        static byte Unit(float v) => (byte)(Mathf.Clamp01(v) * 255 + .5f);
    }
}
