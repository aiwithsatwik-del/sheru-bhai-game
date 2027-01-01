using System.Collections.Generic;
using System.Threading.Tasks;
using UnityEngine;
using UnityEngine.Rendering;

namespace SheruBhai
{
    /// <summary>
    /// Trees, palms, bushes, stones, reeds, rice and grass of the island. Nothing is saved: the same place always gives the same
    /// plants, from the ground kind and the slope there. A worker fills squares of land beside the game and the card draws them in
    /// groups of 1023, in three shapes by distance. Roads, buildings and the first city stay free.
    /// </summary>
    [DefaultExecutionOrder(140)]
    public class IslandNature : MonoBehaviour
    {
        /// <summary>A material with Sheru/IslandLeaf, "enable instancing" on and Resources/City/island_leaves as its picture.</summary>
        public Material leaf;

        const int Palm = 0, Broad = 1, Tall = 2, Bush = 3, Rock = 4, Shrub = 5, Reeds = 6, Rice = 7, Tuft = 8, Kinds = 9;
        const int Group = 1023, AtOnce = 16, MostTrunks = 160;

        class Cell
        {
            public int x, z;
            public Bounds bounds;
            public Matrix4x4[] all;                       // one kind after the other
            public readonly int[] from = new int[Kinds + 1];
        }

        /// One net of squares: the big one for trees, the small one for grass.
        class Net
        {
            public float size, gap, range;
            public int side, seed;                        // side: places along one edge
            public bool small;
            public readonly Dictionary<Vector2Int, Cell> cells = new Dictionary<Vector2Int, Cell>();
            public readonly List<Cell> live = new List<Cell>();
            public readonly Stack<Cell> spare = new Stack<Cell>();
            public readonly List<Cell> job = new List<Cell>(AtOnce);
            public Vector2Int[] order;                    // squares around him, the nearest first
            public Task task;
            public float next;
            public bool full;
            // Belongs to the worker
            public int[] kind;
            public Matrix4x4[] rough;
        }

        class Batch
        {
            public Mesh mesh;
            public RenderParams how;
            public readonly Matrix4x4[] all = new Matrix4x4[Group];
            public int count;
        }

        Net trees, grass;
        readonly Batch[,] groups = new Batch[Kinds, 3];
        readonly List<Mesh> made = new List<Mesh>();
        readonly Plane[] sides = new Plane[6];
        readonly Dictionary<long, List<Segment>> roads = new Dictionary<long, List<Segment>>();
        struct Segment { public Vector4 line; public float half; }

        class Trunk { public CapsuleCollider shape; public int round; }
        readonly Dictionary<Vector3, Trunk> trunks = new Dictionary<Vector3, Trunk>();
        readonly Stack<Trunk> freeTrunks = new Stack<Trunk>();
        readonly List<Vector3> gone = new List<Vector3>();
        int trunkCount, round;
        float nextTrunks, nearTree, midTree, treeRange;
        Camera eye;
        bool ready;

        /// <summary>The plants around him are there.</summary>
        public bool Settled => ready && trees.full && (grass == null || grass.full);

        void Start()
        {
            IslandLots.Load();
            if (!IslandData.Ready || leaf == null) { enabled = false; return; }
            if (leaf.mainTexture == null) leaf.mainTexture = Resources.Load<Texture2D>("City/island_leaves");
            leaf.enableInstancing = true;
            foreach (var r in CityMap.Now.roads) Remember(r);
            bool lite = Quality.Lite;
            int level = lite ? 0 : Quality.Level;
            treeRange = lite ? 260 : level >= 2 ? 580 : level == 1 ? 465 : 320;
            nearTree = lite ? 0 : level >= 2 ? 26 : level == 1 ? 19 : 12;
            midTree = lite ? 28 : level >= 2 ? 65 : level == 1 ? 52 : 36;
            trees = New(64, 5.2f, treeRange, 11, false);
            if (!lite) grass = New(32, 1.7f, level >= 2 ? 50 : level == 1 ? 38 : 24, 77, true);
            for (int k = 0; k < Kinds; k++)
                for (int l = 0; l < 3; l++)
                {
                    var mesh = PlantShapes.Make(k, l);
                    if (mesh == null) continue;
                    made.Add(mesh);
                    groups[k, l] = new Batch
                    {
                        mesh = mesh,
                        how = new RenderParams(leaf)
                        {
                            layer = gameObject.layer,
                            receiveShadows = true,
                            shadowCastingMode = l == 0 && k <= Rock && level > 0 ? ShadowCastingMode.On : ShadowCastingMode.Off
                        }
                    };
                }
            ready = true;
        }

        static Net New(float size, float gap, float range, int seed, bool small)
        {
            var n = new Net { size = size, range = range, seed = seed, small = small, side = Mathf.FloorToInt(size / gap) };
            n.gap = size / n.side;
            n.kind = new int[n.side * n.side];
            n.rough = new Matrix4x4[n.side * n.side];
            var list = new List<Vector2Int>();
            int reach = Mathf.CeilToInt(range / size) + 1;
            for (int x = -reach; x <= reach; x++)
                for (int z = -reach; z <= reach; z++)
                    if (x * x + z * z <= reach * reach) list.Add(new Vector2Int(x, z));
            list.Sort((a, b) => a.sqrMagnitude.CompareTo(b.sqrMagnitude));
            n.order = list.ToArray();
            return n;
        }

        // ---------------------------------------------------------------- roads

        static long Key(int x, int z) => ((long)x << 32) ^ (uint)z;

        void Remember(CityMap.Road r)
        {
            float half = r.width * .5f + r.pavement;
            for (int i = 1; i < r.points.Length / 3; i++)
            {
                Vector3 a = r.At(i - 1), b = r.At(i);
                var s = new Segment { line = new Vector4(a.x, a.z, b.x, b.z), half = half };
                float more = half + 6;
                int x0 = Mathf.FloorToInt((Mathf.Min(a.x, b.x) - more) / 64), x1 = Mathf.FloorToInt((Mathf.Max(a.x, b.x) + more) / 64);
                int z0 = Mathf.FloorToInt((Mathf.Min(a.z, b.z) - more) / 64), z1 = Mathf.FloorToInt((Mathf.Max(a.z, b.z) + more) / 64);
                for (int x = x0; x <= x1; x++)
                    for (int z = z0; z <= z1; z++)
                    {
                        if (!roads.TryGetValue(Key(x, z), out var l)) roads.Add(Key(x, z), l = new List<Segment>());
                        l.Add(s);
                    }
            }
        }

        // Every segment is in all squares its free strip touches, so the square of the place is enough
        bool OnRoad(float x, float z, float gap)
        {
            if (!roads.TryGetValue(Key(Mathf.FloorToInt(x / 64), Mathf.FloorToInt(z / 64)), out var list)) return false;
            foreach (var s in list)
            {
                float ax = s.line.x, az = s.line.y, bx = s.line.z - ax, bz = s.line.w - az, px = x - ax, pz = z - az;
                float t = Mathf.Clamp01((px * bx + pz * bz) / Mathf.Max(.01f, bx * bx + bz * bz));
                px -= bx * t;
                pz -= bz * t;
                float free = s.half + gap;
                if (px * px + pz * pz < free * free) return true;
            }
            return false;
        }

        // ---------------------------------------------------------------- planting, on the worker

        static float Chance(int x, int z, int n)
        {
            unchecked
            {
                uint h = (uint)x * 374761393u + (uint)z * 668265263u + (uint)n * 2246822519u;
                h = (h ^ h >> 13) * 1274126177u;
                h ^= h >> 16;
                return (h & 0xFFFFFF) / 16777216f;
            }
        }

        /// Soft patches, 0 to 1.
        static float Patch(float x, float z, float size, int n)
        {
            x /= size;
            z /= size;
            int a = Mathf.FloorToInt(x), b = Mathf.FloorToInt(z);
            float u = x - a, v = z - b;
            u = u * u * (3 - 2 * u);
            v = v * v * (3 - 2 * v);
            return Mathf.Lerp(Mathf.Lerp(Chance(a, b, n), Chance(a + 1, b, n), u), Mathf.Lerp(Chance(a, b + 1, n), Chance(a + 1, b + 1, n), u), v);
        }

        void Plant(Net net)
        {
            foreach (var c in net.job) Plant(net, c);
        }

        void Plant(Net net, Cell c)
        {
            int total = net.side * net.side, found = 0;
            float low = float.MaxValue, high = float.MinValue;
            // An uneven order, so the first plants of the list are spread over the whole square and thin out evenly far away
            int step = 7919 % total;
            while (Common(step, total) != 1) step++;
            for (int k = 0, i = 0; k < total; k++, i = (i + step) % total)
            {
                net.kind[k] = -1;
                int gx = c.x * net.side + i % net.side, gz = c.z * net.side + i / net.side;
                float jitter = net.small ? .8f : .9f;
                float x = (gx + .5f + (Chance(gx, gz, net.seed) - .5f) * jitter) * net.gap, z = (gz + .5f + (Chance(gx, gz, net.seed + 1) - .5f) * jitter) * net.gap;
                if (IslandData.Hole(x, z)) continue;
                byte ground = IslandData.Kind(x + (Chance(gx, gz, net.seed + 2) - .5f) * 6, z + (Chance(gx, gz, net.seed + 3) - .5f) * 6);
                if (ground == IslandData.Gap || ground == IslandData.SeaBed || ground == IslandData.Concrete) continue;
                float luck = Chance(gx, gz, net.seed + 4);
                int kind = net.small ? SmallAt(ground, luck, x, z) : BigAt(ground, luck, x, z);
                if (kind < 0) continue;
                float y = IslandData.Height(x, z);
                if (y < World.SeaLevel + (kind == Reeds ? -.3f : .5f) || InLake(x, z, y, kind == Reeds ? .35f : -.25f)) continue;
                var up = IslandData.Normal(x, z);
                if (up.y < (kind == Rock ? .5f : kind >= Bush ? .68f : .8f)) continue;
                // Reserve crown / hedge width beyond the outer pavement and guard rail.
                float gap = kind <= Tall ? 5.5f : kind <= Rock ? 2.6f : 1.1f;
                if (OnRoad(x, z, gap) || IslandLots.Taken(x, z, kind <= Tall ? 2.6f : kind <= Rock ? 1.4f : .5f)) continue;
                float size = Chance(gx, gz, net.seed + 5), turn = Chance(gx, gz, net.seed + 6) * 6.2832f;
                float scale = kind == Rock ? .45f + size * size * size * 2.3f : kind == Bush ? .7f + size * .7f : kind == Rice ? .85f + size * .25f : kind == Tuft ? .6f + size * .7f : .78f + size * .5f;
                float grow = kind <= Tall ? .9f + Chance(gx, gz, net.seed + 7) * .25f : 1;
                net.kind[k] = kind;
                net.rough[k] = Stand(new Vector3(x, y - (kind == Rock ? .22f * scale : .06f), z), turn, scale, scale * grow, kind >= Rock ? up : Vector3.up);
                low = Mathf.Min(low, y);
                high = Mathf.Max(high, y);
                found++;
            }
            if (c.all == null) c.all = new Matrix4x4[total];
            int at = 0;
            for (int kind = 0; kind < Kinds; kind++)
            {
                c.from[kind] = at;
                if (found > 0)
                    for (int k = 0; k < total; k++) if (net.kind[k] == kind) c.all[at++] = net.rough[k];
            }
            c.from[Kinds] = at;
            if (found == 0) low = high = 0;
            float more = net.small ? 2 : 17;
            c.bounds = new Bounds(new Vector3((c.x + .5f) * net.size, (low + high + more) * .5f, (c.z + .5f) * net.size), new Vector3(net.size + (net.small ? 1 : 9), high - low + more + 2, net.size + (net.small ? 1 : 9)));
        }

        static int Common(int a, int b)
        {
            while (b != 0) (a, b) = (b, a % b);
            return a;
        }

        static Matrix4x4 Stand(Vector3 p, float turn, float wide, float high, Vector3 up)
        {
            var f = new Vector3(Mathf.Sin(turn), 0, Mathf.Cos(turn));
            var r = Vector3.Cross(up, f).normalized;
            f = Vector3.Cross(r, up);
            var m = new Matrix4x4();
            (m.m00, m.m10, m.m20) = (r.x * wide, r.y * wide, r.z * wide);
            (m.m01, m.m11, m.m21) = (up.x * high, up.y * high, up.z * high);
            (m.m02, m.m12, m.m22) = (f.x * wide, f.y * wide, f.z * wide);
            (m.m03, m.m13, m.m23, m.m33) = (p.x, p.y, p.z, 1);
            return m;
        }

        /// deep: how far under the water it may still stand.
        static bool InLake(float x, float z, float y, float deep)
        {
            foreach (var l in IslandData.Lakes)
                if (y + deep < l.level && Mathf.Abs(x - l.x) < l.wide * .5f && Mathf.Abs(z - l.z) < l.deep * .5f) return true;
            return false;
        }

        // The chances are added up: the first one that is reached wins
        static int BigAt(byte ground, float luck, float x, float z)
        {
            float wood = Patch(x, z, 70, 5), wild = Patch(x, z, 23, 6);
            switch (ground)
            {
                case IslandData.Forest:
                {
                    float open = Mathf.Lerp(.35f, 1, Mathf.InverseLerp(.18f, .4f, wild));
                    if (luck < .66f * open) return Patch(x, z, 45, 7) + luck * .5f > .66f ? Tall : Broad;
                    return luck < .66f * open + .2f ? Bush : luck > .992f ? Rock : -1;
                }
                case IslandData.Grass:
                {
                    float tree = .012f + .3f * Mathf.InverseLerp(.68f, .9f, wood);
                    return luck < tree ? (luck < tree * .8f ? Broad : Tall) : luck < tree + .012f ? Palm : luck < tree + .02f + .1f * wild * wild ? Bush : luck > .996f ? Rock : -1;
                }
                case IslandData.Dry:
                    return luck < .012f + .06f * Mathf.InverseLerp(.7f, .9f, wood) ? Broad : luck < .07f + .22f * wild ? Shrub : luck < .1f + .26f * wild ? Bush : luck > .985f ? Rock : -1;
                case IslandData.Red:
                    return luck < .008f ? Broad : luck < .05f + .16f * wild ? Shrub : luck > .97f - .12f * Mathf.InverseLerp(.6f, .9f, wood) ? Rock : -1;
                case IslandData.Rock: return luck > .84f ? Rock : luck < .05f * wild ? Bush : -1;
                case IslandData.Sand: return luck < .03f + .24f * Mathf.InverseLerp(.4f, .8f, wild) ? Palm : luck < .31f && luck > .28f ? Shrub : luck > .993f ? Rock : -1;
                case IslandData.Paddy: return luck < .004f + .03f * Mathf.InverseLerp(.7f, .9f, wood) ? Palm : -1;
                case IslandData.Town: return luck < .035f + .05f * wild ? Broad : luck < .07f + .08f * wild ? Palm : luck < .11f + .1f * wild ? Bush : -1;
                case IslandData.Marsh: return luck < .02f ? Palm : luck < .1f * wild + .03f ? Bush : -1;
                default: return -1;
            }
        }

        static int SmallAt(byte ground, float luck, float x, float z)
        {
            float wild = Patch(x, z, 9, 8);
            switch (ground)
            {
                case IslandData.Grass: return luck < .3f + .55f * wild ? Tuft : -1;
                case IslandData.Forest: return luck < .5f * wild ? Tuft : -1;
                case IslandData.Dry: return luck < .5f * wild ? Tuft : -1;
                case IslandData.Red: return luck < .14f * wild ? Tuft : -1;
                case IslandData.Sand: return luck < .1f * wild - .02f ? Tuft : -1;
                case IslandData.Town: return luck < .3f * wild - .06f ? Tuft : -1;
                case IslandData.Paddy: return luck < .93f ? Rice : -1;
                case IslandData.Marsh: return luck < .75f * wild + .1f ? Reeds : luck < .8f ? Tuft : -1;
                default: return -1;
            }
        }

        // ---------------------------------------------------------------- keeping the squares around him

        void Care(Net n, Vector3 p)
        {
            if (n.task != null)
            {
                if (!n.task.IsCompleted) return;
                if (n.task.IsFaulted) { Debug.LogException(n.task.Exception); enabled = false; return; }
                n.task = null;
                foreach (var c in n.job) n.live.Add(c);
                n.job.Clear();
            }
            if (Time.unscaledTime < n.next) return;
            var here = new Vector2Int(Mathf.FloorToInt(p.x / n.size), Mathf.FloorToInt(p.z / n.size));
            float leave = n.range + n.size * 2.5f;
            for (int i = n.live.Count - 1; i >= 0; i--)
            {
                var c = n.live[i];
                float dx = (c.x + .5f) * n.size - p.x, dz = (c.z + .5f) * n.size - p.z;
                if (dx * dx + dz * dz < leave * leave) continue;
                n.cells.Remove(new Vector2Int(c.x, c.z));
                n.spare.Push(c);
                n.live[i] = n.live[n.live.Count - 1];
                n.live.RemoveAt(n.live.Count - 1);
            }
            foreach (var o in n.order)
            {
                var at = here + o;
                if (n.cells.ContainsKey(at)) continue;
                var c = n.spare.Count > 0 ? n.spare.Pop() : new Cell();
                (c.x, c.z) = (at.x, at.y);
                n.cells.Add(at, c);
                n.job.Add(c);
                if (n.job.Count == AtOnce) break;
            }
            n.full = n.job.Count == 0;
            if (n.full) n.next = Time.unscaledTime + .1f;
            else n.task = Task.Run(() => Plant(n));
        }

        // ---------------------------------------------------------------- drawing

        void LateUpdate()
        {
            if (!ready) return;
            if (eye == null) eye = Camera.main;
            if (eye == null) return;
            var p = eye.transform.position;
            Care(trees, p);
            if (grass != null) Care(grass, p);
            GeometryUtility.CalculateFrustumPlanes(eye, sides);
            foreach (var c in trees.live) Trees(c, p);
            if (grass != null) foreach (var c in grass.live) Grass(c, p);
            foreach (var g in groups)
            {
                if (g == null || g.count == 0) continue;
                Send(g);
            }
            if (Time.unscaledTime < nextTrunks) return;
            nextTrunks = Time.unscaledTime + .2f;
            Trunks();
        }

        void Send(Batch g)
        {
            // Union of the contributing cells, including room for wind. A camera-sized
            // bound on every batch sent even nearby shrubs through distant shadow cascades.
            var bounds = g.how.worldBounds;
            bounds.Expand(6);
            g.how.worldBounds = bounds;
            // This batch is culled for the player, not the six probe directions.
            g.how.camera = eye;
            Graphics.RenderMeshInstanced(g.how, g.mesh, 0, g.all, g.count);
            g.count = 0;
        }

        static void Include(Batch g, in Bounds cell)
        {
            var bounds = g.how.worldBounds;
            if (g.count == 0) bounds = cell;
            else bounds.Encapsulate(cell);
            g.how.worldBounds = bounds;
        }

        void Add(Batch g, Matrix4x4[] from, int at, int n, in Bounds cell)
        {
            while (n > 0)
            {
                Include(g, cell);
                int k = Mathf.Min(n, Group - g.count);
                System.Array.Copy(from, at, g.all, g.count, k);
                (at, n, g.count) = (at + k, n - k, g.count + k);
                if (g.count < Group) return;
                Send(g);
            }
        }

        static float Away(in Bounds b, in Vector3 p)
        {
            Vector3 c = b.center, e = b.extents;
            float x = Mathf.Max(0, Mathf.Abs(p.x - c.x) - e.x), y = Mathf.Max(0, Mathf.Abs(p.y - c.y) - e.y), z = Mathf.Max(0, Mathf.Abs(p.z - c.z) - e.z);
            return Mathf.Sqrt(x * x + y * y + z * z);
        }

        void Trees(Cell c, in Vector3 p)
        {
            if (c.from[Kinds] == 0) return;
            float away = Away(c.bounds, p);
            if (away > treeRange) return;
            // Behind him trees are drawn as well when they are close, for their shadows
            if (away > 24 && !GeometryUtility.TestPlanesAABB(sides, c.bounds)) return;
            for (int k = 0; k <= Shrub; k++)
            {
                int from = c.from[k], n = c.from[k + 1] - from;
                if (n == 0) continue;
                bool tree = k <= Tall;
                float range = tree ? treeRange : treeRange * (k == Bush ? .36f : k == Rock ? .5f : .28f);
                if (away > range) continue;
                // The outer half gets thinner little by little, so no wall of trees jumps up
                float thin = Mathf.InverseLerp(range, range * .5f, away);
                n = Mathf.CeilToInt(n * Mathf.Lerp(tree ? .3f : 0, 1, thin));
                float near = tree ? nearTree : nearTree * .7f, mid = tree ? midTree : midTree * .6f;
                if (away > mid) { Add(groups[k, 2], c.all, from, n, c.bounds); continue; }
                // One intersecting 64 m cell used to submit every medium tree in it,
                // even behind the camera. Keep close shadow casters outside the view.
                int included = 0;
                for (int i = from; i < from + n; i++)
                {
                    float dx = c.all[i].m03 - p.x, dy = c.all[i].m13 - p.y, dz = c.all[i].m23 - p.z, d = dx * dx + dy * dy + dz * dz;
                    int lod = d < near * near ? 0 : d < mid * mid ? 1 : 2;
                    if (lod != 0)
                    {
                        var center = new Vector3(c.all[i].m03, c.all[i].m13 + (tree ? 8 : 1), c.all[i].m23);
                        var box = new Bounds(center, tree ? new Vector3(20, 24, 20) : new Vector3(10, 10, 10));
                        if (!GeometryUtility.TestPlanesAABB(sides, box)) continue;
                    }
                    var g = groups[k, lod];
                    if ((included & (1 << lod)) == 0 || g.count == 0) Include(g, c.bounds);
                    included |= 1 << lod;
                    g.all[g.count++] = c.all[i];
                    if (g.count < Group) continue;
                    Send(g);
                }
            }
        }

        void Grass(Cell c, in Vector3 p)
        {
            if (c.from[Kinds] == 0) return;
            float away = Away(c.bounds, p), range = grass.range;
            if (away > range || !GeometryUtility.TestPlanesAABB(sides, c.bounds)) return;
            for (int k = Reeds; k <= Tuft; k++)
            {
                int n = c.from[k + 1] - c.from[k];
                if (n > 0) Add(groups[k, 0], c.all, c.from[k], Mathf.CeilToInt(n * Mathf.InverseLerp(range, range * .45f, away)), c.bounds);
            }
        }

        // ---------------------------------------------------------------- trunks one can run into

        void Trunks()
        {
            round++;
            var game = Game.Instance;
            if (game != null && game.player != null) Around(game.player.Vehicle != null ? game.player.Vehicle.transform.position : game.player.transform.position, 55);
            else Around(eye.transform.position, 55);
            foreach (var v in Vehicle.All)
                if (v.pilot != null) Around(v.transform.position, 25);
            gone.Clear();
            foreach (var t in trunks) if (t.Value.round != round) gone.Add(t.Key);
            foreach (var at in gone)
            {
                var t = trunks[at];
                trunks.Remove(at);
                t.shape.enabled = false;
                freeTrunks.Push(t);
            }
        }

        void Around(Vector3 p, float reach)
        {
            float size = trees.size;
            for (int x = Mathf.FloorToInt((p.x - reach) / size); x <= Mathf.FloorToInt((p.x + reach) / size); x++)
                for (int z = Mathf.FloorToInt((p.z - reach) / size); z <= Mathf.FloorToInt((p.z + reach) / size); z++)
                {
                    if (!trees.cells.TryGetValue(new Vector2Int(x, z), out var c) || trees.job.Contains(c)) continue;
                    for (int k = 0; k <= Rock; k++)
                    {
                        if (k == Bush) continue;
                        for (int i = c.from[k]; i < c.from[k + 1]; i++)
                        {
                            var at = new Vector3(c.all[i].m03, c.all[i].m13, c.all[i].m23);
                            float dx = at.x - p.x, dz = at.z - p.z;
                            if (dx * dx + dz * dz > reach * reach) continue;
                            if (trunks.TryGetValue(at, out var t)) { t.round = round; continue; }
                            float s = new Vector3(c.all[i].m00, c.all[i].m10, c.all[i].m20).magnitude;
                            if (k == Rock && s < .7f) continue;             // small stones only lie there
                            if (freeTrunks.Count == 0)
                            {
                                if (trunkCount >= MostTrunks) return;
                                trunkCount++;
                                var o = new GameObject("Trunk") { layer = gameObject.layer };
                                o.transform.SetParent(transform, false);
                                freeTrunks.Push(new Trunk { shape = o.AddComponent<CapsuleCollider>() });
                            }
                            t = freeTrunks.Pop();
                            t.round = round;
                            t.shape.transform.position = at;
                            t.shape.radius = k == Rock ? .85f * s : k == Palm ? .24f * s : .34f * s;
                            t.shape.height = k == Rock ? 0 : 5;
                            t.shape.center = new Vector3(0, k == Rock ? .15f * s : 2.2f, 0);
                            t.shape.enabled = true;
                            trunks.Add(at, t);
                        }
                    }
                }
        }

        void OnDestroy()
        {
            trees?.task?.Wait(500);
            grass?.task?.Wait(500);
            foreach (var m in made) Destroy(m);
        }
    }

    /// <summary>The shapes of the plants, made of numbers. All are about their real size at scale 1 and stand on y 0.</summary>
    public static class PlantShapes
    {
        static readonly List<Vector3> points = new List<Vector3>(), normals = new List<Vector3>();
        static readonly List<Vector2> uv = new List<Vector2>();
        static readonly List<Color> colours = new List<Color>();
        static readonly List<int> triangles = new List<int>();
        static System.Random dice;

        static readonly Rect Leaves = Tile(0, 0), Fine = Tile(1, 0), Frond = Tile(2, 0, 2), GrassCard = Tile(0, 1), ReedCard = Tile(1, 1), Twigs = Tile(2, 1), RiceCard = Tile(3, 1);
        static readonly Rect FarBroad = Tile(0, 2), FarTall = Tile(1, 2), FarPalm = Tile(2, 2), FarBush = Tile(3, 2);
        static readonly Rect Bark = Tile(0, 3), Stone = Tile(1, 3), PalmBark = Tile(2, 3), Dense = Tile(3, 3);

        static Rect Tile(int column, int row, int wide = 1)
        {
            const float edge = 3 / 1024f;
            return new Rect(column * .25f + edge, 1 - (row + 1) * .25f + edge, wide * .25f - 2 * edge, .25f - 2 * edge);
        }

        static float R(float a, float b) => a + (float)dice.NextDouble() * (b - a);
        static Color Grey(float light, float wind) => new Color(light, light, light, wind);

        /// <summary>kind as in IslandNature, level 0 near, 1 middle, 2 far. Null: this kind has no such shape.</summary>
        public static Mesh Make(int kind, int level)
        {
            if (!Fill(kind, level)) return null;
            var m = new Mesh { name = "plant " + kind + "." + level };
            m.SetVertices(points);
            m.SetNormals(normals);
            m.SetColors(colours);
            m.SetUVs(0, uv);
            m.SetTriangles(triangles, 0);
            m.UploadMeshData(true);
            return m;
        }

        /// <summary>Fills the lists. The number of triangles is Count.</summary>
        public static bool Fill(int kind, int level)
        {
            points.Clear(); normals.Clear(); uv.Clear(); colours.Clear(); triangles.Clear();
            dice = new System.Random(1000 + kind * 31);
            switch (kind)
            {
                case 0: PalmTree(level); return true;
                case 1: LeafTree(level, false); return true;
                case 2: LeafTree(level, true); return true;
                case 3: BushShape(level); return true;
                case 4: Boulder(level); return true;
                case 5: Clump(Twigs, level == 2 ? 2 : 3, 1.5f, 1.25f, level == 2 ? .1f : .3f, .92f); return true;
                case 6: if (level > 0) return false; Clump(ReedCard, 3, 1.3f, 1.9f, .5f, .95f); return true;
                case 7: if (level > 0) return false; Clump(RiceCard, 2, 1.75f, .85f, .45f, 1); return true;
                case 8: if (level > 0) return false; Clump(GrassCard, 2, 1.15f, .6f, .4f, 1); return true;
            }
            return false;
        }

        public static int Count => triangles.Count / 3;

        static void Put(Vector3 p, Vector3 n, float u, float v, Color c)
        {
            points.Add(p); normals.Add(n); uv.Add(new Vector2(u, v)); colours.Add(c);
        }

        static void Face(int a, int b, int c, int d)
        {
            triangles.Add(a); triangles.Add(b); triangles.Add(c); triangles.Add(a); triangles.Add(c); triangles.Add(d);
        }

        static void Tube(Vector3[] line, float[] wide, int around, Rect t, float dark)
        {
            int first = points.Count;
            for (int i = 0; i < line.Length; i++)
            {
                var way = (line[Mathf.Min(i + 1, line.Length - 1)] - line[Mathf.Max(i - 1, 0)]).normalized;
                var a = Vector3.Cross(way, Mathf.Abs(way.z) > .9f ? Vector3.right : Vector3.forward).normalized;
                var b = Vector3.Cross(way, a);
                for (int k = 0; k <= around; k++)
                {
                    float u = k * 2 * Mathf.PI / around;
                    var n = a * Mathf.Cos(u) + b * Mathf.Sin(u);
                    // The picture goes up and down again, so each part of the trunk uses all of it without a seam
                    Put(line[i] + n * wide[i], n, t.x + t.width * k / around, i % 2 == 0 ? t.y : t.yMax, Grey(i == 0 ? dark : 1, 0));
                }
            }
            int row = around + 1;
            for (int i = 0; i + 1 < line.Length; i++)
                for (int k = 0; k < around; k++)
                {
                    int q = first + i * row + k;
                    Face(q, q + row, q + row + 1, q + 1);
                }
        }

        /// A round lump. Its inside holds the leaves together, so no sky shines through the middle of a tree.
        static void Lump(Vector3 at, Vector3 size, int around, int up, Rect t, float rough, float below, float wind)
        {
            int first = points.Count;
            for (int j = 0; j <= up; j++)
            {
                float v = Mathf.PI * j / up;
                for (int k = 0; k <= around; k++)
                {
                    float u = 2 * Mathf.PI * (k % around) / around + j * .4f;
                    var n = new Vector3(Mathf.Sin(v) * Mathf.Cos(u), -Mathf.Cos(v), Mathf.Sin(v) * Mathf.Sin(u));
                    int own = j == 0 || j == up ? j * 97 : j * 97 + k % around;
                    float r = 1 + (Mathf.Repeat(Mathf.Sin(own * 12.9898f + at.x * 7 + at.z * 3) * 43758.5f, 1) - .5f) * rough;
                    var p = Vector3.Scale(n, size) * r;
                    var face = new Vector3(n.x / size.x, n.y / size.y, n.z / size.z).normalized;
                    Put(at + p, face, t.x + t.width * Mathf.PingPong(k * 2f / around, 1), t.y + t.height * j / up, Grey(Mathf.Lerp(below, 1, (n.y + 1) * .5f), wind));
                }
            }
            int row = around + 1;
            for (int j = 0; j < up; j++)
                for (int k = 0; k < around; k++)
                {
                    int q = first + j * row + k;
                    if (j > 0) { triangles.Add(q); triangles.Add(q + row); triangles.Add(q + 1); }
                    if (j < up - 1) { triangles.Add(q + 1); triangles.Add(q + row); triangles.Add(q + row + 1); }
                }
        }

        /// A flat picture. Light falls on it as on the round crown around middle, not as on a flat board.
        static void Card(Vector3 at, Vector3 right, Vector3 up, Rect t, Vector3 middle, float light, float wind)
        {
            int k = points.Count;
            for (int i = 0; i < 4; i++)
            {
                float x = i == 1 || i == 2 ? 1 : -1, y = i > 1 ? 1 : -1;
                var p = at + right * x + up * y;
                Put(p, ((p - middle).normalized + Vector3.up * .35f).normalized, x < 0 ? t.x : t.xMax, y < 0 ? t.y : t.yMax, Grey(light, wind));
            }
            Face(k, k + 3, k + 2, k + 1);
        }

        static void LeafTree(int level, bool tall)
        {
            float high = tall ? 12.5f : 8.4f, crown = tall ? 7.6f : 5.2f, wide = tall ? 2.5f : 3.7f, middle = high - crown * .5f;
            if (level == 2)
            {
                // The far pictures fill .96 of the square's height
                Cross(tall ? FarTall : FarBroad, high * 1.03f, tall ? high * .9f : high * 1.13f);
                return;
            }
            var root = new Vector3(0, -.35f, 0);
            var fork = new Vector3(.25f, middle - crown * .22f, -.12f);
            var top = new Vector3(.05f, middle + crown * .2f, .1f);
            if (level == 0) Tube(new[] { root, new Vector3(.02f, .55f, 0), Vector3.Lerp(root, fork, .6f) + new Vector3(-.12f, 0, .1f), fork, top }, new[] { .5f, .31f, .25f, .21f, .08f }, 7, Bark, .6f);
            else Tube(new[] { root, fork, top }, new[] { .36f, .22f, .08f }, 4, Bark, .7f);
            int lumps = level == 0 ? 6 : 3;
            var card = tall ? Fine : Leaves;
            var centre = new Vector3(0, middle - crown * .12f, 0);
            for (int i = 0; i < lumps; i++)
            {
                float u = i * 2.4f + .4f, part = lumps == 1 ? 0 : (float)i / (lumps - 1);
                float out1 = i == lumps - 1 ? .08f : tall ? .36f - .2f * part : .52f;
                var at = new Vector3(Mathf.Cos(u) * wide * out1, middle + crown * (tall ? part * .56f - .28f : (i % 2) * .16f - .12f + (i == lumps - 1 ? .16f : 0)), Mathf.Sin(u) * wide * out1);
                float r = wide * (tall ? .74f - .2f * part : .5f) * (level == 0 ? 1 : tall ? 1.32f : 1.2f);
                Lump(at, new Vector3(r, r * .8f, r), level == 0 ? 6 : 5, level == 0 ? 4 : 3, Dense, .3f, .42f, .35f);
                if (level == 0 && i < 4) Tube(new[] { fork + Vector3.up * (tall ? part * crown * .4f : 0), at }, new[] { .13f, .05f }, 4, Bark, .85f);
                int cards = level == 0 ? 10 : 5;
                for (int c = 0; c < cards; c++)
                {
                    float y = 1 - 1.75f * (c + .5f) / cards, s = Mathf.Sqrt(Mathf.Max(0, 1 - y * y)), a = c * 2.39996f + i;
                    var n = new Vector3(Mathf.Cos(a) * s, y, Mathf.Sin(a) * s);
                    var side = Vector3.Cross(Vector3.up, n + new Vector3(.01f, 0, 0)).normalized;
                    var lift = Vector3.Cross(n, side).normalized;
                    // Tilted, so a card never shows only its edge from every side
                    float roll = R(-.9f, .9f), size = r * (level == 0 ? R(.62f, .86f) : R(.85f, 1.05f));
                    var right = side * Mathf.Cos(roll) + lift * Mathf.Sin(roll);
                    var up = (Vector3.Cross(n, right) + n * R(-.35f, .55f)).normalized;
                    var p = at + Vector3.Scale(n, new Vector3(r, r * .8f, r)) * R(.86f, 1.12f);
                    Card(p, right * size, up * size, card, centre, Mathf.Lerp(.58f, 1.08f, Mathf.InverseLerp(middle - crown * .5f, middle + crown * .45f, p.y)), 1);
                }
            }
        }

        static void PalmTree(int level)
        {
            const float high = 8.2f;
            if (level == 2) { Cross(FarPalm, high * 1.42f, high * 1.18f); return; }
            int parts = level == 0 ? 6 : 3;
            var line = new Vector3[parts + 1];
            var wide = new float[parts + 1];
            for (int i = 0; i <= parts; i++)
            {
                float t = (float)i / parts;
                line[i] = new Vector3(1.1f * t * t, Mathf.Lerp(-.35f, high, t), .25f * Mathf.Sin(t * 3));      // it leans and rises again
                wide[i] = i == 0 ? .34f : Mathf.Lerp(.22f, .13f, t);
            }
            Tube(line, wide, level == 0 ? 7 : 4, PalmBark, .65f);
            var top = line[parts];
            if (level == 0)
                for (int i = 0; i < 4; i++)                                                             // coconuts
                {
                    float a = i * 1.6f;
                    Lump(top + new Vector3(Mathf.Cos(a) * .24f, -.22f, Mathf.Sin(a) * .24f), Vector3.one * .16f, 5, 3, PalmBark, 0, .6f, 0);
                }
            int fronds = level == 0 ? 17 : 10, bends = level == 0 ? 4 : 2;
            for (int i = 0; i < fronds; i++)
            {
                float a = i * 2.39996f, rise = Mathf.Lerp(1.15f, -.35f, (i + .5f) / fronds), length = R(3.1f, 3.9f), half = level == 0 ? .62f : .72f;
                var way = new Vector3(Mathf.Cos(a), 0, Mathf.Sin(a));
                var side = new Vector3(-way.z, 0, way.x);
                var p = top + way * .08f;
                float light = Mathf.Lerp(1.08f, .72f, (float)i / fronds);
                int first = points.Count;
                for (int b = 0; b <= bends; b++)
                {
                    float t = (float)b / bends, tilt = rise - t * 1.55f;                                // the tip hangs down
                    if (b > 0) p += (way * Mathf.Cos(tilt + .39f / bends) + Vector3.up * Mathf.Sin(tilt + .39f / bends)) * (length / bends);
                    var up = Vector3.up * Mathf.Cos(tilt) - way * Mathf.Sin(tilt);
                    float u = Frond.x + Frond.width * t;
                    var fold = up * -.42f * half;                                                       // both halves hang from the rib
                    Put(p + side * half + fold, (up + side * .45f).normalized, u, Frond.yMax, Grey(light, .3f + .7f * t));
                    Put(p, up, u, Frond.center.y, Grey(light, .3f + .6f * t));
                    Put(p - side * half + fold, (up - side * .45f).normalized, u, Frond.y, Grey(light, .3f + .7f * t));
                }
                for (int b = 0; b < bends; b++)
                    for (int h = 0; h < 2; h++)
                    {
                        int q = first + b * 3 + h;
                        Face(q, q + 3, q + 4, q + 1);
                    }
            }
        }

        static void BushShape(int level)
        {
            if (level == 2) { Cross(FarBush, 2.1f, 2.1f); return; }
            var middle = new Vector3(0, .35f, 0);
            int lumps = level == 0 ? 3 : 1;
            for (int i = 0; i < lumps; i++)
            {
                float a = i * 2.1f;
                var at = lumps == 1 ? new Vector3(0, .42f, 0) : new Vector3(Mathf.Cos(a) * .42f, .38f + i * .1f, Mathf.Sin(a) * .42f);
                float r = lumps == 1 ? .82f : .56f;
                Lump(at, new Vector3(r, r * .8f, r), 5, 3, Dense, .3f, .4f, .35f);
                for (int c = 0; c < 7; c++)
                {
                    float y = Mathf.Lerp(.95f, -.15f, c / 6f), s = Mathf.Sqrt(1 - y * y), u = c * 2.4f + i;
                    var n = new Vector3(Mathf.Cos(u) * s, y, Mathf.Sin(u) * s);
                    var side = Vector3.Cross(Vector3.up, n + new Vector3(.01f, 0, 0)).normalized;
                    var up = (Vector3.Cross(n, side) + n * R(0, .7f)).normalized;
                    Card(at + n * r * .9f, side * r * .72f, up * r * .72f, c % 2 == 0 ? Leaves : Fine, middle, Mathf.Lerp(.65f, 1.05f, y), .7f);
                }
            }
        }

        static void Boulder(int level)
        {
            Lump(new Vector3(0, .22f, 0), new Vector3(1.05f, .72f, .86f), level == 0 ? 9 : level == 1 ? 6 : 5, level == 0 ? 6 : level == 1 ? 4 : 3, Stone, level == 0 ? .34f : .28f, .6f, 0);
            if (level == 0) Lump(new Vector3(.85f, .05f, .5f), new Vector3(.42f, .3f, .36f), 6, 4, Stone, .34f, .6f, 0);
        }

        static void Clump(Rect t, int cards, float wide, float high, float wind, float light)
        {
            for (int i = 0; i < cards; i++)
            {
                float a = i * Mathf.PI / cards + .3f;
                var right = new Vector3(Mathf.Cos(a), 0, Mathf.Sin(a)) * (wide * .5f);
                var shift = new Vector3(-right.z, 0, right.x) * (i % 2 == 0 ? .2f : -.2f);
                int k = points.Count;
                // Only the tips move. The normal is the one of the ground, so grass is as bright as the land
                Put(shift - right, Vector3.up, t.x, t.y, Grey(light * .7f, .02f));
                Put(shift + right, Vector3.up, t.xMax, t.y, Grey(light * .7f, .02f));
                Put(shift * 1.8f + right + Vector3.up * high, Vector3.up, t.xMax, t.yMax, Grey(light * 1.08f, wind));
                Put(shift * 1.8f - right + Vector3.up * high, Vector3.up, t.x, t.yMax, Grey(light * 1.08f, wind));
                Face(k, k + 3, k + 2, k + 1);
            }
        }

        /// Two crossed pictures for the distance.
        static void Cross(Rect t, float high, float wide)
        {
            for (int i = 0; i < 2; i++)
            {
                var right = i == 0 ? new Vector3(wide * .5f, 0, 0) : new Vector3(0, 0, wide * .5f);
                int k = points.Count;
                for (int j = 0; j < 4; j++)
                {
                    float x = j == 1 || j == 2 ? 1 : -1, y = j > 1 ? 1 : 0;
                    Put(right * x + Vector3.up * (high * y - .12f), (right.normalized * (x * .6f) + Vector3.up * (.45f + .5f * y)).normalized, x < 0 ? t.x : t.xMax, y > 0 ? t.yMax : t.y, Grey(.92f, .35f));
                }
                Face(k, k + 3, k + 2, k + 1);
            }
        }
    }
}
