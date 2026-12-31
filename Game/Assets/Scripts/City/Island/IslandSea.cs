using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace SheruBhai
{
    /// <summary>The sea all around the island, one sheet that goes along with the camera, and a sheet for each lake.</summary>
    public class IslandSea : MonoBehaviour
    {
        /// <summary>A material of Sheru/Water with "Sea" off: the beach line of that switch only fits the first beach.</summary>
        public Material water;

        const float Snap = 64;
        Transform sheet;
        Mesh mesh, lakes;
        Camera eye;

        /// <summary>How high the water stands here: a lake inside its rectangle, else the sea. Safe on any thread after IslandData.Load.</summary>
        public static float Level(float x, float z)
        {
            foreach (var l in IslandData.Lakes)
                if (Mathf.Abs(x - l.x) <= l.wide / 2 && Mathf.Abs(z - l.z) <= l.deep / 2) return l.level;
            return World.SeaLevel;
        }

        void Start()
        {
            IslandData.Load();
            var line = new List<float> { 0 };
            for (float at = 0, step = 32; at < 6000; step *= at < 160 ? 1 : 1.6f) line.Add(at += step);
            int half = line.Count - 1;
            for (int i = 1; i <= half; i++) line.Insert(0, -line[i * 2 - 1]);
            mesh = Sheet("Sea", line, line);
            sheet = Make("Island sea", mesh, new Vector3(0, World.SeaLevel, 0));

            // x and z of a lake are its middle
            lakes = Sheet("Lake", new List<float> { -.5f, -.25f, 0, .25f, .5f }, new List<float> { -.5f, -.25f, 0, .25f, .5f });
            foreach (var l in IslandData.Lakes)
                Make(string.IsNullOrEmpty(l.name) ? "Lake" : l.name, lakes, new Vector3(l.x, l.level, l.z)).localScale = new Vector3(l.wide, 1, l.deep);
            LateUpdate();
        }

        void OnDestroy()
        {
            Destroy(mesh);
            Destroy(lakes);
        }

        void LateUpdate()
        {
            if (eye == null) eye = Camera.main;
            if (eye == null || sheet == null) return;
            Vector3 p = eye.transform.position;
            var to = new Vector3(Mathf.Round(p.x / Snap) * Snap, World.SeaLevel, Mathf.Round(p.z / Snap) * Snap);
            if (sheet.position != to) sheet.position = to;
        }

        Transform Make(string title, Mesh shape, Vector3 at)
        {
            var g = new GameObject(title);
            g.transform.SetParent(transform, false);
            g.transform.position = at;
            g.AddComponent<MeshFilter>().sharedMesh = shape;
            var r = g.AddComponent<MeshRenderer>();
            r.sharedMaterial = water;
            r.shadowCastingMode = ShadowCastingMode.Off;
            r.receiveShadows = false;
            r.lightProbeUsage = LightProbeUsage.Off;
            return g.transform;
        }

        static Mesh Sheet(string title, List<float> xs, List<float> zs)
        {
            int w = xs.Count, d = zs.Count;
            var points = new Vector3[w * d];
            var normals = new Vector3[w * d];
            var corners = new int[(w - 1) * (d - 1) * 6];
            for (int z = 0, i = 0; z < d; z++)
                for (int x = 0; x < w; x++, i++) (points[i], normals[i]) = (new Vector3(xs[x], 0, zs[z]), Vector3.up);
            for (int z = 0, n = 0; z < d - 1; z++)
                for (int x = 0; x < w - 1; x++)
                {
                    int a = z * w + x;
                    corners[n++] = a; corners[n++] = a + w; corners[n++] = a + w + 1;
                    corners[n++] = a; corners[n++] = a + w + 1; corners[n++] = a + 1;
                }
            var m = new Mesh { name = title, vertices = points, normals = normals, triangles = corners };
            m.RecalculateBounds();
            return m;
        }
    }
}
