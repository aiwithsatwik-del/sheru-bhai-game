using System.Collections.Generic;
using System.Threading.Tasks;
using UnityEngine;
using UnityEngine.Rendering;

namespace SheruBhai
{
    /// <summary>
    /// The towns of the island. Every building is a line in island_lots.bytes, and this makes the shapes while he travels: rich ones
    /// around him, simple ones as far as he can see. The work is done beside the game, only the finished mesh is taken over here.
    /// </summary>
    [DefaultExecutionOrder(130)]
    public class IslandTown : MonoBehaviour
    {
        /// <summary>The city's facades.mat (Sheru/CityRoad, road mode -2).</summary>
        public Material facade;

        // One nearby porch used to bring a full 128 m neighbourhood into the
        // detailed mesh. Keep the distant draw batched, promote smaller cells.
        const int Across = 4, Parts = Across * Across;
        const float Tile = 256, Cell = Tile / Across;
        const int Workers = 2, MostWalls = 420;

        class Part
        {
            public int[] lots;
            public Bounds bounds;
            public Mesh mesh;
            public MeshRenderer drawn;
            public bool wanted, busy, shown;
            public int first, last;                      // its triangles in the far mesh
        }

        class Town
        {
            public Vector3 origin;
            public Bounds bounds;
            public readonly Part[] parts = new Part[Parts];
            public Mesh mesh;
            public MeshRenderer drawn;
            public int[] triangles;
            public bool wanted, busy, plain, wantPlain;  // plain: very far away, only walls and roofs
        }

        class Work
        {
            public Town town;
            public Part part;                            // null: the far shapes
            public Task task;
            public bool plain;
            public readonly int[] ends = new int[Parts];
            public readonly IslandTownShapes shapes = new IslandTownShapes();
        }

        readonly List<Town> towns = new List<Town>();
        readonly List<Work> running = new List<Work>(Workers);
        readonly Stack<Work> idle = new Stack<Work>();
        readonly Stack<MeshRenderer> spare = new Stack<MeshRenderer>();
        readonly List<int> kept = new List<int>(32768);

        readonly List<BoxCollider> walls = new List<BoxCollider>();
        readonly Stack<int> freeWalls = new Stack<int>();
        readonly List<int> solid = new List<int>();      // lots that have a wall now
        int[] wallOf, stamp;
        int round;
        float nextLook, nextWalls;
        Vector3 lastLook;
        Transform eye;

        /// <summary>Everything around him is there. The loading picture may go.</summary>
        public bool Settled { get; private set; }

        void Start()
        {
            IslandLots.Load();
            var all = IslandLots.All;
            wallOf = new int[all.Length];
            stamp = new int[all.Length];
            for (int i = 0; i < wallOf.Length; i++) wallOf[i] = -1;
            var found = new Dictionary<Vector2Int, List<int>[]>();
            for (int i = 0; i < all.Length; i++)
            {
                int x = Mathf.FloorToInt(all[i].x / Tile), z = Mathf.FloorToInt(all[i].z / Tile);
                if (!found.TryGetValue(new Vector2Int(x, z), out var set))
                    found.Add(new Vector2Int(x, z), set = new List<int>[Parts]);
                int col = Mathf.Clamp(Mathf.FloorToInt((all[i].x - x * Tile) / Cell), 0, Across-1);
                int row = Mathf.Clamp(Mathf.FloorToInt((all[i].z - z * Tile) / Cell), 0, Across-1);
                (set[row * Across + col] ??= new List<int>()).Add(i);
            }
            foreach (var item in found)
            {
                var t = new Town { origin = new Vector3((item.Key.x + .5f) * Tile, 0, (item.Key.y + .5f) * Tile) };
                bool any = false;
                for (int q = 0; q < Parts; q++)
                {
                    var p = t.parts[q] = new Part { lots = item.Value[q]?.ToArray() ?? System.Array.Empty<int>() };
                    for (int k = 0; k < p.lots.Length; k++)
                    {
                        ref var l = ref all[p.lots[k]];
                        var box = new Bounds(new Vector3(l.x, (l.foot + l.floor + l.h) * .5f, l.z), new Vector3(l.Reach * 2, l.floor + l.h - l.foot + 8, l.Reach * 2));
                        if (k == 0) p.bounds = box;
                        else p.bounds.Encapsulate(box);
                    }
                    if (p.lots.Length == 0) continue;
                    if (any) t.bounds.Encapsulate(p.bounds);
                    else t.bounds = p.bounds;
                    any = true;
                }
                towns.Add(t);
            }
            for (int i = 0; i < Workers; i++) idle.Push(new Work());
        }

        void LateUpdate()
        {
            if (eye == null)
            {
                if (Camera.main == null) return;
                eye = Camera.main.transform;
            }
            if (facade == null) return;
            for (int i = running.Count - 1; i >= 0; i--)
            {
                if (!running[i].task.IsCompleted) continue;
                var w = running[i];
                running.RemoveAt(i);
                Take(w);
                idle.Push(w);
                break;                                   // one mesh in a frame
            }
            // A camera cut (including a jump to the aerial view) can expose
            // every town in the old view for nine frames before the next poll.
            var position = eye.position;
            if (Time.unscaledTime >= nextLook || (position - lastLook).sqrMagnitude > 40 * 40)
            {
                nextLook = Time.unscaledTime + .15f;
                lastLook = position;
                Look(position);
            }
            while (idle.Count > 0 && Next()) { }
            if (Time.unscaledTime < nextWalls) return;
            nextWalls = Time.unscaledTime + .12f;
            Walls();
        }

        static float Away(Bounds b, Vector3 p)
        {
            float x = Mathf.Max(0, Mathf.Abs(p.x - b.center.x) - b.extents.x), z = Mathf.Max(0, Mathf.Abs(p.z - b.center.z) - b.extents.z), y = Mathf.Max(0, p.y - b.max.y);
            return Mathf.Sqrt(x * x + y * y + z * z);
        }

        void Look(Vector3 p)
        {
            float near = Quality.Lite ? 30 : Quality.Level >= 2 ? 62 : Quality.Level == 1 ? 50 : 40;
            float sight = 450 * World.Sight * Mathf.Min(2, World.More) + 60;
            float plain = Quality.Lite ? 300 : Quality.Level >= 2 ? 480 : Quality.Level == 1 ? 400 : 340;
            bool settled = true;
            foreach (var t in towns)
            {
                float away = Away(t.bounds, p);
                t.wanted = away < sight + (t.drawn != null ? 60 : 0);
                t.wantPlain = away > plain + (t.drawn != null && !t.plain ? 80 : 0);
                if (!t.wanted && t.drawn != null && !t.busy)
                {
                    Give(ref t.drawn);
                    t.triangles = null;
                }
                if (t.wanted && t.drawn == null && away < 400) settled = false;
                bool changed = false;
                foreach (var part in t.parts)
                {
                    if (part.lots.Length == 0) continue;
                    float d = away > near + 40 ? away : Away(part.bounds, p);
                    part.wanted = d < near + (part.drawn != null ? 12 : 0);
                    if (!part.wanted && part.drawn != null && !part.busy)
                    {
                        // The far shape comes back in the same frame
                        Give(ref part.drawn);
                        part.shown = false;
                        changed = true;
                    }
                    if (part.wanted && part.drawn == null) settled = false;
                }
                if (changed) Refill(t);
            }
            Settled = settled;
        }

        /// Starts the nearest missing piece.
        bool Next()
        {
            Town town = null;
            Part part = null;
            float best = float.MaxValue;
            var p = eye.position;
            foreach (var t in towns)
            {
                if (!t.wanted) continue;
                if ((t.drawn == null || t.plain != t.wantPlain) && !t.busy)
                {
                    float d = Away(t.bounds, p) + (t.drawn == null ? 30 : 400);
                    if (d < best) (best, town, part) = (d, t, null);
                }
                foreach (var q in t.parts)
                {
                    if (!q.wanted || q.busy || q.drawn != null) continue;
                    float d = Away(q.bounds, p);
                    if (d < best) (best, town, part) = (d, t, q);
                }
            }
            if (town == null) return false;
            var w = idle.Pop();
            (w.town, w.part) = (town, part);
            if (part != null) part.busy = true;
            else town.busy = true;
            w.plain = town.wantPlain;
            w.task = Task.Run(() => Shape(w));
            running.Add(w);
            return true;
        }

        static void Shape(Work w)
        {
            var s = w.shapes;
            s.Clear();
            var all = IslandLots.All;
            if (w.part != null)
            {
                foreach (int i in w.part.lots) s.Near(all[i], w.town.origin);
                return;
            }
            for (int q = 0; q < Parts; q++)
            {
                foreach (int i in w.town.parts[q].lots)
                    if (w.plain) s.Plain(all[i], w.town.origin);
                    else s.Far(all[i], w.town.origin);
                w.ends[q] = s.triangles.Count;
            }
        }

        void Take(Work w)
        {
            if (w.part != null) w.part.busy = false;
            else w.town.busy = false;
            if (w.task.IsFaulted) { Debug.LogException(w.task.Exception); if (w.part != null) w.part.lots = new int[0]; else towns.Remove(w.town); return; }
            if (w.part != null ? !w.part.wanted : !w.town.wanted) return;
            var s = w.shapes;
            var r = w.part == null && w.town.drawn != null ? w.town.drawn : spare.Count > 0 ? spare.Pop() : New();
            r.gameObject.SetActive(true);
            r.transform.position = w.town.origin;
            r.sharedMaterial = facade;
            r.shadowCastingMode = w.part != null ? ShadowCastingMode.On : ShadowCastingMode.Off;
            var m = r.GetComponent<MeshFilter>().sharedMesh;
            m.Clear();
            m.indexFormat = s.points.Count > 65000 ? IndexFormat.UInt32 : IndexFormat.UInt16;
            m.SetVertices(s.points);
            m.SetNormals(s.normals);
            m.SetTangents(s.tangents);
            m.SetColors(s.colours);
            m.SetUVs(0, s.uv);
            m.SetUVs(1, s.uv2);
            m.SetTriangles(s.triangles, 0);              // this also makes the bounds
            if (w.part != null)
            {
                (w.part.drawn, w.part.mesh, w.part.shown) = (r, m, true);
                Refill(w.town);
                return;
            }
            for (int q = 0; q < Parts; q++) (w.town.parts[q].first, w.town.parts[q].last) = (q == 0 ? 0 : w.ends[q - 1], w.ends[q]);
            w.town.plain = w.plain;
            (w.town.drawn, w.town.mesh, w.town.triangles) = (r, m, s.triangles.ToArray());
            Refill(w.town);
        }

        /// The far mesh leaves out the cells that are there in full.
        void Refill(Town t)
        {
            if (t.drawn == null) return;
            kept.Clear();
            foreach (var p in t.parts)
                if (!p.shown) for (int i = p.first; i < p.last; i++) kept.Add(t.triangles[i]);
            t.mesh.SetTriangles(kept, 0, false);
        }

        MeshRenderer New()
        {
            var o = new GameObject("Town") { layer = gameObject.layer };
            o.transform.SetParent(transform, false);
            o.AddComponent<MeshFilter>().sharedMesh = new Mesh { name = "town" };
            return o.AddComponent<MeshRenderer>();
        }

        void Give(ref MeshRenderer r)
        {
            r.GetComponent<MeshFilter>().sharedMesh.Clear();
            r.gameObject.SetActive(false);
            spare.Push(r);
            r = null;
        }

        void Walls()
        {
            round++;
            var game = Game.Instance;
            if (game != null && game.player != null) Around(game.player.Vehicle != null ? game.player.Vehicle.transform.position : game.player.transform.position, 120);
            else Around(eye.position, 120);
            foreach (var v in Vehicle.All)
                if (v.pilot != null) Around(v.transform.position, 60);
            for (int i = solid.Count - 1; i >= 0; i--)
            {
                int lot = solid[i];
                if (stamp[lot] == round) continue;
                walls[wallOf[lot]].enabled = false;
                freeWalls.Push(wallOf[lot]);
                wallOf[lot] = -1;
                solid[i] = solid[solid.Count - 1];
                solid.RemoveAt(solid.Count - 1);
            }
        }

        void Around(Vector3 p, float reach)
        {
            int x0 = Mathf.FloorToInt((p.x - reach) / IslandLots.Bin), x1 = Mathf.FloorToInt((p.x + reach) / IslandLots.Bin);
            int z0 = Mathf.FloorToInt((p.z - reach) / IslandLots.Bin), z1 = Mathf.FloorToInt((p.z + reach) / IslandLots.Bin);
            for (int x = x0; x <= x1; x++)
                for (int z = z0; z <= z1; z++)
                {
                    var list = IslandLots.In(x, z);
                    if (list == null) continue;
                    foreach (int i in list)
                    {
                        if (stamp[i] == round) continue;
                        ref var l = ref IslandLots.All[i];
                        float dx = l.x - p.x, dz = l.z - p.z, r = reach + l.Reach;
                        if (dx * dx + dz * dz > r * r) continue;
                        stamp[i] = round;
                        if (wallOf[i] < 0) Wall(i, l);
                    }
                }
        }

        void Wall(int i, in IslandLots.Lot l)
        {
            if (freeWalls.Count == 0)
            {
                if (walls.Count >= MostWalls) return;
                var o = new GameObject("Town wall") { layer = gameObject.layer };
                o.transform.SetParent(transform, false);
                freeWalls.Push(walls.Count);
                walls.Add(o.AddComponent<BoxCollider>());
            }
            int k = freeWalls.Pop();
            var box = walls[k];
            // Houses and huts have an open porch in front
            float porch = l.style == IslandLots.House ? Mathf.Min(2.2f, l.d * .22f) : l.style == IslandLots.Hut ? Mathf.Min(1.5f, l.d * .24f) : 0;
            box.transform.SetPositionAndRotation(new Vector3(l.x, (l.foot + l.floor + l.h) * .5f, l.z), Quaternion.Euler(0, l.yaw, 0));
            box.center = new Vector3(0, 0, -porch * .5f);
            box.size = new Vector3(l.w, l.floor + l.h - l.foot, l.d - porch);
            box.enabled = true;
            wallOf[i] = k;
            solid.Add(i);
        }

        void OnDestroy()
        {
            foreach (var w in running) w.task.Wait(500);
            foreach (var f in GetComponentsInChildren<MeshFilter>(true)) Destroy(f.sharedMesh);
        }
    }
}
