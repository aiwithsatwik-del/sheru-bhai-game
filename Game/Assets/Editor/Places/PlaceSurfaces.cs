using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace SheruBhai.EditorTools
{
    public static partial class SceneBuilder
    {
        // The simplified FBXs also contain isolated dropped triangles on the
        // full-detail mesh. Weld positions for topology only, since UV islands
        // and hard normals split a single corner into several Unity vertices.
        // A missing triangle has three unpaired edges, in order, bounded by
        // three distinct faces. At least one must continue the same plane.
        static void RejoinFaces(Renderer source, string site)
        {
            var filter = source.GetComponent<MeshFilter>();
            var mesh = filter.sharedMesh;
            var p = mesh.vertices;
            var tri = mesh.GetTriangles(0);
            var weld = new Dictionary<Vector3, int>();
            var point = new int[p.Length];
            for (int i = 0; i < p.Length; i++)
            {
                if (!weld.TryGetValue(p[i], out int v)) weld.Add(p[i], v = i);
                point[i] = v;
            }

            var edges = new Dictionary<(int, int), int>();
            var normals = new Vector3[tri.Length / 3];
            int Next(int k) => k % 3 == 2 ? k - 2 : k + 1;
            for (int i = 0; i < tri.Length; i += 3)
            {
                Vector3 a = p[tri[i]], b = p[tri[i+1]], c = p[tri[i+2]];
                var normal = Vector3.Cross(b-a, c-a).normalized;
                if (normal == Vector3.zero) continue;
                normals[i/3] = normal;
                for (int j = i; j < i+3; j++)
                {
                    var key = (point[tri[j]], point[tri[Next(j)]]);
                    if (!edges.TryAdd(key, j)) edges[key] = -1;
                }
            }

            // Ignore seams shared with another submesh (e.g. a glass pane).
            var other = new HashSet<(int,int)>();
            for (int slot = 1; slot < mesh.subMeshCount; slot++)
            {
                var pane = mesh.GetTriangles(slot);
                for (int i = 0; i < pane.Length; i++)
                    other.Add((point[pane[i]], point[pane[Next(i)]]));
            }
            var open = new Dictionary<int, List<int>>();
            foreach (var pair in edges)
            {
                var (a,b) = pair.Key;
                if (pair.Value < 0 || edges.ContainsKey((b,a)) || other.Contains((b,a)) || other.Contains((a,b))) continue;
                if (!open.TryGetValue(b, out var list)) open[b] = list = new List<int>();
                list.Add(a);
            }

            var patch = new List<(int a, int b, int c, int edge)>();
            foreach (var first in open)
            foreach (int b in first.Value)
            {
                int a = first.Key;
                if (a >= b || !open.TryGetValue(b, out var second)) continue;
                foreach (int c in second)
                {
                    if (c <= a || !open.TryGetValue(c, out var third) || !third.Contains(a)) continue;
                    int i = edges[(b,a)], j = edges[(c,b)], k = edges[(a,c)];
                    if (i/3 == j/3 || j/3 == k/3 || i/3 == k/3) continue;
                    var normal = Vector3.Cross(p[b]-p[a], p[c]-p[a]).normalized;
                    // Follow a coplanar neighbour across its shared edge. Do not
                    // span corners, glass slots or the ends of open triangles.
                    float u = Vector3.Dot(normal, normals[i/3]);
                    float v = Vector3.Dot(normal, normals[j/3]);
                    float w = Vector3.Dot(normal, normals[k/3]);
                    if (Mathf.Max(u, Mathf.Max(v,w)) < .9999f) continue;
                    int edge = u >= v && u >= w ? i : v >= w ? j : k;
                    patch.Add((a,b,c,edge));
                }
            }
            if (patch.Count == 0) return;

            var result = Object.Instantiate(mesh);
            result.name = site + "_joined_" + source.name;
            var verts = new List<Vector3>(p);
            var uv = new List<Vector2>(mesh.uv);
            var bake = new List<Vector2>(mesh.uv2);
            var normalList = new List<Vector3>(mesh.normals);
            var tangents = new List<Vector4>(mesh.tangents);
            var colours = new List<Color32>(mesh.colors32);
            var indices = new List<int>(tri);
            foreach (var face in patch)
            {
                int i = tri[face.edge], j = tri[Next(face.edge)], k = tri[Next(Next(face.edge))];
                var ab = p[j]-p[i];
                var ac = p[k]-p[i];
                var n = Vector3.Cross(ab,ac);
                var s = Vector3.Cross(ac,n) / n.sqrMagnitude;
                var t = Vector3.Cross(n,ab) / n.sqrMagnitude;
                void Corner(int v)
                {
                    // Reuse the original edge indices. Only the third vertex may
                    // need a new UV seam. Extrapolate the source tiling, never
                    // sample beyond the edge of the baked lighting chart.
                    if (point[i] == v) { indices.Add(i); return; }
                    if (point[j] == v) { indices.Add(j); return; }
                    indices.Add(verts.Count);
                    verts.Add(p[v]);
                    var d = p[v] - p[i];
                    uv.Add(uv[i] + (uv[j]-uv[i])*Vector3.Dot(s,d) + (uv[k]-uv[i])*Vector3.Dot(t,d));
                    if (bake.Count > 0) bake.Add((bake[i]+bake[j])*.5f);
                    normalList.Add(normalList[i]);
                    if (tangents.Count > 0) tangents.Add(tangents[i]);
                    colours.Add(colours[i]);
                }
                Corner(face.a);
                Corner(face.b);
                Corner(face.c);
            }
            if (verts.Count > 65535 && result.indexFormat == IndexFormat.UInt16)
            {
                result.indexFormat = IndexFormat.UInt32;
                result.subMeshCount = mesh.subMeshCount;
                for (int slot = 1; slot < mesh.subMeshCount; slot++) result.SetTriangles(mesh.GetTriangles(slot), slot);
            }
            result.SetVertices(verts);
            result.SetNormals(normalList);
            if (tangents.Count > 0) result.SetTangents(tangents);
            result.SetColors(colours);
            result.SetUVs(0,uv);
            if (bake.Count > 0) result.SetUVs(1,bake);
            result.SetTriangles(indices, 0);
            filter.sharedMesh = Save(result);
            Debug.Log($"SHERU: rejoined {patch.Count} triangles on {result.name}");
        }

        // prep.py classifies triangles by sky exposure. The underside of a roof and even
        // outside walls under an eave can end up in "inside", omitted from both shells.
        // Compare opaque coverage from outside at setup time. Keep the original triangles,
        // including their tile numbers, tangents and bake UVs. Never change the source FBX.
        static Renderer[] RecoverShell(List<Renderer> near, Renderer medium, Renderer far, string name, int level)
        {
            var shell = level == 1 ? medium : far;
            var result = new List<Renderer>();
            if (!shell || !near.Exists(r => r.name == "inside")) return result.ToArray();

            var frame = shell.transform;
            var distant = new ShellSurface(shell, frame, 0);
            var sources = new List<ShellSurface>();
            int triangles = 0;
            foreach (var r in near)
            {
                if (!r || !(r.name == "inside" || r.name.EndsWith("_LOD0"))) continue;
                var source = new ShellSurface(r, frame, triangles);
                sources.Add(source);
                triangles += source.indices.Length / 3;
            }

            var visible = new ShellView(level == 1 ? 224 : 128, distant.mesh.bounds, triangles);
            for (int i = 0; i < 8; i++)
            {
                // Looking from street height, then down over the roof. Orthographic
                // depth is linear and a sample belongs to the closest front face only.
                visible.Compare(Quaternion.Euler(-8, i * 45, 0), sources, distant);
                visible.Compare(Quaternion.Euler(24, i * 45, 0), sources, distant);
                if (i % 2 == 0)
                {
                    // Shallow views into a hangar can see the inside of the back wall.
                    visible.Compare(Quaternion.Euler(-3, i * 45, 0), sources, distant);
                    visible.Compare(Quaternion.Euler(-14, i * 45, 0), sources, distant);
                }
            }
            visible.Compare(Quaternion.Euler(90, 0, 0), sources, distant);

            foreach (var s in sources)
            {
                var repair = s.Extract(visible, name + "_coverage_" + level + "_" + s.source.name);
                if (!repair) continue;
                var child = new GameObject(repair.name);
                child.transform.SetParent(s.source.transform, false);
                child.AddComponent<MeshFilter>().sharedMesh = Save(repair);
                var r = child.AddComponent<MeshRenderer>();
                r.sharedMaterial = s.source.sharedMaterial;
                r.shadowCastingMode = ShadowCastingMode.Off;
                result.Add(r);
            }
            return result.ToArray();
        }

        sealed class ShellSurface
        {
            public readonly Mesh mesh;
            public readonly Renderer source;
            public readonly Vector3[] points, projected;
            public readonly int[] indices;
            public readonly int first;

            public ShellSurface(Renderer r, Transform frame, int first)
            {
                source = r;
                mesh = r.GetComponent<MeshFilter>().sharedMesh;
                // In build.py slot zero is opaque. Slot one is glass and must not seal an opening.
                indices = mesh.GetTriangles(0);
                this.first = first;
                points = mesh.vertices;
                projected = new Vector3[points.Length];
                var toFrame = frame.worldToLocalMatrix * r.localToWorldMatrix;
                for (int i = 0; i < points.Length; i++) points[i] = toFrame.MultiplyPoint3x4(points[i]);
            }

            public Mesh Extract(ShellView view, string label)
            {
                var picked = new List<int>();
                var vertices = new List<int>();
                var remap = new Dictionary<int, int>();
                for (int i = 0; i < indices.Length; i += 3)
                {
                    int t = first + i / 3;
                    // Reject small subpixel differences and triangles already covered
                    // by the shell. Copying a coincident face causes flicker.
                    // The exterior shell already includes the facade. Only recover large
                    // gaps there, not every distant bolt, railing or decorative cutout.
                    int required = source.name == "inside" ? 2 : 32;
                    if (view.missing[t] < required || view.covered[t] > view.missing[t] / 4) continue;
                    for (int j = i; j < i + 3; j++)
                    {
                        int v = indices[j];
                        if (!remap.TryGetValue(v, out int k))
                        {
                            remap[v] = k = vertices.Count;
                            vertices.Add(v);
                        }
                        picked.Add(k);
                    }
                }
                if (picked.Count == 0) return null;
                T[] Select<T>(T[] all) => vertices.ConvertAll(i => all[i]).ToArray();
                return new Mesh
                {
                    name = label,
                    indexFormat = vertices.Count > 65535 ? IndexFormat.UInt32 : IndexFormat.UInt16,
                    vertices = Select(mesh.vertices), normals = Select(mesh.normals), tangents = Select(mesh.tangents),
                    uv = Select(mesh.uv), uv2 = Select(mesh.uv2), colors32 = Select(mesh.colors32),
                    triangles = picked.ToArray()
                };
            }
        }

        sealed class ShellView
        {
            readonly int side;
            readonly Bounds bounds;
            readonly float[] nearDepth, farDepth;
            readonly int[] face;
            public readonly int[] missing, covered;

            public ShellView(int size, Bounds bounds, int count)
            {
                side = size;
                this.bounds = bounds;
                nearDepth = new float[size * size];
                farDepth = new float[size * size];
                face = new int[size * size];
                missing = new int[count];
                covered = new int[count];
            }

            public void Compare(Quaternion turn, List<ShellSurface> sources, ShellSurface shell)
            {
                System.Array.Fill(nearDepth, float.PositiveInfinity);
                System.Array.Fill(farDepth, float.PositiveInfinity);
                var x = turn * Vector3.right;
                var y = turn * Vector3.up;
                var z = turn * Vector3.forward;
                float Extent(Vector3 dir) => Vector3.Dot(bounds.size, new Vector3(Mathf.Abs(dir.x), Mathf.Abs(dir.y), Mathf.Abs(dir.z)));
                x *= (side - 2) / Mathf.Max(.01f, Extent(x));
                y *= (side - 2) / Mathf.Max(.01f, Extent(y));
                foreach (var source in sources) Draw(source, x, y, z, nearDepth);
                Draw(shell, x, y, z, farDepth);
                for (int i = 0; i < face.Length; i++)
                {
                    if (float.IsInfinity(nearDepth[i])) continue;
                    float gap = farDepth[i] - nearDepth[i];
                    if (gap > .5f) missing[face[i]]++;
                    else if (Mathf.Abs(gap) < .05f) covered[face[i]]++;
                }
            }

            void Draw(ShellSurface surface, Vector3 x, Vector3 y, Vector3 z, float[] depth)
            {
                var p = surface.projected;
                for (int i = 0; i < p.Length; i++)
                {
                    Vector3 a = surface.points[i] - bounds.center;
                    p[i] = new Vector3(Vector3.Dot(a, x) + side * .5f, Vector3.Dot(a, y) + side * .5f, Vector3.Dot(a, z));
                }
                var t = surface.indices;
                for (int i = 0; i < t.Length; i += 3)
                {
                    Vector3 a = p[t[i]], b = p[t[i + 1]], c = p[t[i + 2]];
                    Vector3 ab = b - a, ac = c - a;
                    float area = ab.y * ac.x - ab.x * ac.y;
                    if (area <= .00001f) continue;
                    int left = Mathf.Max(0, Mathf.CeilToInt(Mathf.Min(a.x, Mathf.Min(b.x, c.x))));
                    int right = Mathf.Min(side - 1, Mathf.FloorToInt(Mathf.Max(a.x, Mathf.Max(b.x, c.x))));
                    int bottom = Mathf.Max(0, Mathf.CeilToInt(Mathf.Min(a.y, Mathf.Min(b.y, c.y))));
                    int top = Mathf.Min(side - 1, Mathf.FloorToInt(Mathf.Max(a.y, Mathf.Max(b.y, c.y))));
                    for (int v = bottom; v <= top; v++)
                    for (int u = left; u <= right; u++)
                    {
                        float s = (v - a.y) * ac.x - (u - a.x) * ac.y;
                        float w = (u - a.x) * ab.y - (v - a.y) * ab.x;
                        if (s < 0 || w < 0 || s + w > area) continue;
                        int k = v * side + u;
                        float d = a.z + (s * ab.z + w * ac.z) / area;
                        if (d >= depth[k]) continue;
                        depth[k] = d;
                        if (depth == nearDepth) face[k] = surface.first + i / 3;
                    }
                }
            }
        }
    }
}
