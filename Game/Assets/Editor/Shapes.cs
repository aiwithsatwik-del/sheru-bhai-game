using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace SheruBhai.EditorTools
{
    /// <summary>Simple meshes made by code: ground, road, lines, ramps, and stand-ins for models that are not ready.</summary>
    public class Shapes
    {
        readonly List<Vector3> points = new List<Vector3>();
        readonly List<Vector2> uvs = new List<Vector2>();
        readonly List<int> faces = new List<int>();

        public Shapes Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d, float tile = 1)
        {
            int n = points.Count;
            foreach (var p in new[] { a, b, c, d })
            {
                points.Add(p);
                uvs.Add(new Vector2(p.x, Mathf.Abs(b.y - a.y) + Mathf.Abs(c.y - b.y) > .5f ? p.y : p.z) / tile);
            }
            faces.AddRange(new[] { n, n + 1, n + 2, n, n + 2, n + 3 });
            return this;
        }

        public Shapes Box(Vector3 centre, Vector3 size)
        {
            var h = size / 2;
            Vector3 P(int x, int y, int z) => centre + new Vector3(x * h.x, y * h.y, z * h.z);
            Quad(P(-1, 1, -1), P(-1, 1, 1), P(1, 1, 1), P(1, 1, -1));
            Quad(P(-1, -1, 1), P(-1, -1, -1), P(1, -1, -1), P(1, -1, 1));
            Quad(P(-1, -1, -1), P(-1, 1, -1), P(1, 1, -1), P(1, -1, -1));
            Quad(P(1, -1, 1), P(1, 1, 1), P(-1, 1, 1), P(-1, -1, 1));
            Quad(P(-1, -1, 1), P(-1, 1, 1), P(-1, 1, -1), P(-1, -1, -1));
            Quad(P(1, -1, -1), P(1, 1, -1), P(1, 1, 1), P(1, -1, 1));
            return this;
        }

        /// <summary>Round shape along a line, for trunks, wheels and pool walls.</summary>
        public Shapes Tube(Vector3 a, Vector3 b, float ra, float rb, int sides, bool caps = true)
        {
            var axis = (b - a).normalized;
            var x = Vector3.Cross(axis, Mathf.Abs(axis.y) > .9f ? Vector3.right : Vector3.up).normalized;
            var y = Vector3.Cross(x, axis);
            Vector3 Ring(int i, float r) => (x * Mathf.Cos(i * 2 * Mathf.PI / sides) + y * Mathf.Sin(i * 2 * Mathf.PI / sides)) * r;
            for (int i = 0; i < sides; i++)
            {
                Quad(a + Ring(i, ra), b + Ring(i, rb), b + Ring(i + 1, rb), a + Ring(i + 1, ra));
                if (!caps) continue;
                Quad(b, b, b + Ring(i + 1, rb), b + Ring(i, rb));
                Quad(a, a, a + Ring(i, ra), a + Ring(i + 1, ra));
            }
            return this;
        }

        /// <summary>Flat strip that follows a closed line, for the road.</summary>
        public Shapes Strip(IReadOnlyList<Vector3> line, float width, float height, float tile, float dash = 0, float gap = 0)
        {
            float along = 0;
            for (int i = 0; i < line.Count; i++)
            {
                Vector3 p0 = line[(i + line.Count - 1) % line.Count], p1 = line[i], p2 = line[(i + 1) % line.Count], p3 = line[(i + 2) % line.Count];
                var s1 = Side(p0, p2) * width / 2;
                var s2 = Side(p1, p3) * width / 2;
                float length = Vector3.Distance(p1, p2);
                if (dash <= 0 || along % (dash + gap) < dash)
                {
                    int n = points.Count;
                    var up = Vector3.up * height;
                    points.AddRange(new[] { p1 - s1 + up, p2 - s2 + up, p2 + s2 + up, p1 + s1 + up });
                    uvs.AddRange(new[] { new Vector2(0, along / tile), new Vector2(0, (along + length) / tile), new Vector2(width / tile, (along + length) / tile), new Vector2(width / tile, along / tile) });
                    faces.AddRange(new[] { n, n + 1, n + 2, n, n + 2, n + 3 });
                }
                along += length;
            }
            return this;
        }

        public static Vector3 Side(Vector3 from, Vector3 to)
        {
            var d = to - from;
            d.y = 0;
            d.Normalize();
            return new Vector3(d.z, 0, -d.x);
        }

        public Shapes Grid(Rect area, int nx, int nz, Func<float, float, float> height, float tile)
        {
            int start = points.Count;
            for (int z = 0; z <= nz; z++)
                for (int x = 0; x <= nx; x++)
                {
                    float px = Mathf.Lerp(area.xMin, area.xMax, x / (float)nx), pz = Mathf.Lerp(area.yMin, area.yMax, z / (float)nz);
                    points.Add(new Vector3(px, height(px, pz), pz));
                    uvs.Add(new Vector2(px, pz) / tile);
                }
            for (int z = 0; z < nz; z++)
                for (int x = 0; x < nx; x++)
                {
                    int i = start + z * (nx + 1) + x;
                    faces.AddRange(new[] { i, i + nx + 1, i + nx + 2, i, i + nx + 2, i + 1 });
                }
            return this;
        }

        /// <summary>Cuts holes into flat ground, seen from above, for example where a pool goes down.</summary>
        public Shapes Cut(IEnumerable<Rect> holes)
        {
            foreach (var hole in holes)
            {
                var old = faces.ToArray();
                faces.Clear();
                for (int i = 0; i < old.Length; i += 3)
                {
                    var rest = new List<int> { old[i], old[i + 1], old[i + 2] };
                    if (rest.TrueForAll(p => points[p].x <= hole.xMin) || rest.TrueForAll(p => points[p].x >= hole.xMax) || rest.TrueForAll(p => points[p].z <= hole.yMin) || rest.TrueForAll(p => points[p].z >= hole.yMax))
                    {
                        faces.AddRange(rest);
                        continue;
                    }
                    // Keep what lies outside of each side of the hole. What is left at the end lies in the hole.
                    foreach (Func<Vector3, float> outside in new Func<Vector3, float>[] { p => hole.xMin - p.x, p => p.x - hole.xMax, p => hole.yMin - p.z, p => p.z - hole.yMax })
                    {
                        Fan(Side(rest, outside, 1));
                        rest = Side(rest, outside, -1);
                    }
                }
            }
            return this;
        }

        void Fan(List<int> shape)
        {
            for (int i = 2; i < shape.Count; i++) faces.AddRange(new[] { shape[0], shape[i - 1], shape[i] });
        }

        /// <summary>The part of a flat shape where the distance has this sign.</summary>
        List<int> Side(List<int> shape, Func<Vector3, float> distance, int sign)
        {
            var part = new List<int>();
            for (int i = 0; i < shape.Count; i++)
            {
                int a = shape[i], b = shape[(i + 1) % shape.Count];
                float da = distance(points[a]) * sign, db = distance(points[b]) * sign;
                if (da >= 0) part.Add(a);
                if (da > 0 && db < 0 || da < 0 && db > 0)
                {
                    float t = da / (da - db);
                    part.Add(points.Count);
                    points.Add(Vector3.Lerp(points[a], points[b], t));
                    uvs.Add(Vector2.Lerp(uvs[a], uvs[b], t));
                }
            }
            return part.Count < 3 ? new List<int>() : part;
        }

        /// <summary>Stand-in palm until ChatGPT's model is ready.</summary>
        public static Mesh Palm(out Mesh leaves)
        {
            var trunk = new Shapes();
            var p = Vector3.zero;
            for (int i = 0; i < 5; i++)
            {
                var q = p + new Vector3(.06f + i * .07f, 1.35f, 0);
                trunk.Tube(p, q, .19f - i * .018f, .17f - i * .018f, 6, false);
                p = q;
            }
            var leaf = new Shapes();
            for (int i = 0; i < 9; i++)
            {
                var out_ = Quaternion.Euler(0, i * 40 + (i % 2) * 9, 0) * Vector3.forward;
                var side = Vector3.Cross(Vector3.up, out_) * .42f;
                var a = p;
                var b = p + out_ * 1.5f + Vector3.up * (.55f - (i % 3) * .2f);
                var c = p + out_ * 2.9f + Vector3.down * (.35f + (i % 3) * .35f);
                var drop = Vector3.down * .16f;
                leaf.Quad(a - side * .3f, b - side + drop, b, a).Quad(a, b, b + side + drop, a + side * .3f);
                leaf.Quad(b - side + drop, c, c, b).Quad(b, c, c, b + side + drop);
            }
            leaves = leaf.Make("palm_leaves", true);
            return trunk.Make("palm_trunk");
        }

        public Mesh Make(string name, bool bothSides = false)
        {
            if (bothSides)
            {
                int n = points.Count, f = faces.Count;
                points.AddRange(points.ToArray());
                uvs.AddRange(uvs.ToArray());
                for (int i = 0; i < f; i += 3) faces.AddRange(new[] { faces[i] + n, faces[i + 2] + n, faces[i + 1] + n });
            }
            var m = new Mesh { name = name, indexFormat = points.Count > 65000 ? IndexFormat.UInt32 : IndexFormat.UInt16 };
            m.SetVertices(points);
            m.SetUVs(0, uvs);
            m.SetTriangles(faces, 0);
            m.RecalculateNormals();
            m.RecalculateTangents();
            m.RecalculateBounds();
            return m;
        }
    }
}
