using System.Collections.Generic;
using UnityEngine;

namespace SheruBhai.Tuning
{
    /// <summary>
    /// The workshop's rims, made from a few boxes and rings. The radius is 1, the axle is x and the side people see is +x (also 1), so
    /// one mesh fits every wheel by its scale. 300 to 900 triangles each.
    /// </summary>
    static class WheelShapes
    {
        static readonly Mesh[] made = new Mesh[6];
        static readonly List<Vector3> points = new List<Vector3>(), normals = new List<Vector3>();
        static readonly List<int> corners = new List<int>();

        public static Mesh Get(int style)
        {
            if (made[style] != null) return made[style];
            points.Clear();
            normals.Clear();
            corners.Clear();
            Barrel();
            switch (style)
            {
                case 1:                                                 // five wide arms
                    for (int i = 0; i < 5; i++) Arm(i * 72, 0, .14f, .93f, .19f, .115f, .85f, .97f);
                    Hub(.24f, .92f);
                    break;
                case 2:                                                 // eleven blades that lean into the turn
                    for (int i = 0; i < 11; i++) Arm(i * 360f / 11, 24, .16f, .95f, .05f, .1f, .82f, .97f);
                    Hub(.2f, 1);
                    break;
                case 3:                                                 // crossed thin arms
                    for (int i = 0; i < 10; i++)
                    {
                        Arm(i * 36, 20, .16f, .95f, .035f, .035f, .84f, .95f);
                        Arm(i * 36, -20, .16f, .95f, .035f, .035f, .84f, .95f);
                    }
                    Hub(.2f, .96f);
                    break;
                case 4:                                                 // a closed dish with a raised ring
                    Plate(0, .74f, .74f, .86f);
                    Plate(.74f, .95f, .86f, .97f);
                    Hub(.17f, 1);
                    break;
                case 5:                                                 // a crown: long and short points in turn
                    for (int i = 0; i < 6; i++)
                    {
                        Arm(i * 60, 0, .2f, .95f, .15f, .03f, .92f, .95f);
                        Arm(i * 60 + 30, 0, .2f, .95f, .03f, .13f, .8f, .95f);
                    }
                    Plate(.44f, .52f, .97f, .97f);
                    Hub(.27f, 1);
                    break;
            }
            var mesh = new Mesh { name = "Rim " + TuneSet.Wheels[style] };
            mesh.SetVertices(points);
            mesh.SetNormals(normals);
            var white = new Color[points.Count];
            for (int i = 0; i < white.Length; i++) white[i] = Color.white;
            mesh.colors = white;
            mesh.uv = mesh.uv2 = new Vector2[points.Count];
            mesh.SetTriangles(corners, 0);
            mesh.RecalculateBounds();
            mesh.RecalculateTangents();
            return made[style] = mesh;
        }

        /// <summary>A place on the wheel: how far out, at which angle, and how far to the side.</summary>
        static Vector3 At(float x, float r, float degrees)
        {
            float a = degrees * Mathf.Deg2Rad;
            return new Vector3(x, Mathf.Cos(a) * r, Mathf.Sin(a) * r);
        }

        /// <summary>Four corners in a round. The side that shows is the one that looks along out_.</summary>
        static void Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d, Vector3 out_)
        {
            var n = Vector3.Cross(b - a, c - a);
            if (n.sqrMagnitude < 1e-10f) n = Vector3.Cross(c - a, d - a);
            if (Vector3.Dot(n, out_) < 0)
            {
                (b, d) = (d, b);
                n = -n;
            }
            n = n.normalized;
            int s = points.Count;
            points.Add(a);
            points.Add(b);
            points.Add(c);
            points.Add(d);
            for (int i = 0; i < 4; i++) normals.Add(n);
            corners.AddRange(new[] { s, s + 1, s + 2, s, s + 2, s + 3 });
        }

        /// <summary>The bed the tyre sits on, seen from inside, with a lip at the front.</summary>
        static void Barrel()
        {
            const int n = 28;
            for (int i = 0; i < n; i++)
            {
                float a = i * 360f / n, b = (i + 1) * 360f / n, m = (a + b) / 2;
                Quad(At(-.6f, .9f, a), At(1, .93f, a), At(1, .93f, b), At(-.6f, .9f, b), -At(0, 1, m));
                Quad(At(1, .93f, a), At(1, 1, a), At(1, 1, b), At(1, .93f, b), Vector3.right);
                Quad(At(-.6f, 0, a), At(-.6f, .9f, a), At(-.6f, .9f, b), At(-.6f, 0, b), Vector3.right);       // closes the back
            }
        }

        /// <summary>One arm from the hub to the edge. lean turns its outer end, wide is half its width near the hub and at the edge.</summary>
        static void Arm(float angle, float lean, float from, float to, float wide, float wideOut, float x, float xOut)
        {
            var turn = Quaternion.AngleAxis(angle, Vector3.right);
            Vector3 P(float px, float r, float side)
            {
                var p = At(px, r, r / to * lean);
                return turn * (p + new Vector3(0, 0, side));
            }
            const float deep = .22f;
            Vector3 a = P(x, from, -wide), b = P(x, from, wide), c = P(xOut, to, wideOut), d = P(xOut, to, -wideOut);
            var back = Vector3.right * deep;
            Quad(a, b, c, d, Vector3.right);
            Quad(b, c, c - back, b - back, turn * Vector3.forward);
            Quad(a, d, d - back, a - back, turn * Vector3.back);
        }

        static void Hub(float r, float x)
        {
            const int n = 12;
            for (int i = 0; i < n; i++)
            {
                float a = i * 360f / n, b = (i + 1) * 360f / n;
                Quad(At(x, 0, a), At(x, r * .8f, a), At(x, r * .8f, b), At(x, 0, b), Vector3.right);
                Quad(At(x, r * .8f, a), At(x - .3f, r, a), At(x - .3f, r, b), At(x, r * .8f, b), At(.3f, 1, (a + b) / 2));
            }
        }

        static void Plate(float from, float to, float x, float xOut)
        {
            const int n = 28;
            for (int i = 0; i < n; i++)
            {
                float a = i * 360f / n, b = (i + 1) * 360f / n;
                Quad(At(x, from, a), At(xOut, to, a), At(xOut, to, b), At(x, from, b), Vector3.right);
            }
        }
    }
}
