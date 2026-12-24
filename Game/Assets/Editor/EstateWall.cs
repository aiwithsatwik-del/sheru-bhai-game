using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

namespace SheruBhai.EditorTools
{
    // Local +X in the Blender kit points towards Unity -X. Walk each run
    // from its first clear edge, facing the outside of the estate.
    public sealed class EstateWall : MapPart
    {
        public override bool Joined => false;

        const float GateZ = 60, HalfWidth = 52, BackZ = -49;
        readonly Dictionary<string, GameObject> templates = new Dictionary<string, GameObject>();

        public override void Build(Transform map)
        {
            try
            {
                var front = new Side(this, map, "Front");
                front.Run("front", 52.4f, 60, 0, 10, 3.775f);
                front.Run("front", -5.65f, 60, 0, 10, 3.775f);
                front.Corners(60);
                front.Finish();

                var right = new Side(this, map, "Right");
                right.Run("side", 53, -48.4f, 90, 22, 3.9455f);
                right.Finish();

                var left = new Side(this, map, "Left");
                left.Run("side", -53, 59.4f, -90, 22, 3.9455f);
                left.Finish();

                var rear = new Side(this, map, "Rear");
                rear.Run("back", -52.4f, -49, 180, 21, 4.0381f);
                rear.Corners(-49);
                rear.Finish();
            }
            finally
            {
                foreach (var asset in templates.Values) Object.DestroyImmediate(asset);
                templates.Clear();
            }

            foreach (var (c, s) in new[]
            {
                (new Vector3(29.5f, 1.5f, GateZ), new Vector3(47, 3, 1.2f)), (new Vector3(-29.5f, 1.5f, GateZ), new Vector3(47, 3, 1.2f)),
                (new Vector3(HalfWidth + 1, 1.5f, (GateZ + BackZ) / 2), new Vector3(1.2f, 3, GateZ - BackZ + 1)), (new Vector3(-HalfWidth - 1, 1.5f, (GateZ + BackZ) / 2), new Vector3(1.2f, 3, GateZ - BackZ + 1)),
                (new Vector3(0, 1.5f, BackZ), new Vector3(107, 3, 1.2f))
            }) SceneBuilder.Block(map.gameObject, c, s);
        }

        GameObject Kit(string name)
        {
            if (templates.TryGetValue(name, out var source)) return source;
            source = SceneBuilder.Model("wall_" + name, Vector3.zero, 0);
            if (source == null) throw new InvalidOperationException("Missing estate wall kit " + name);
            templates.Add(name, source);
            return source;
        }

        sealed class Side
        {
            readonly EstateWall owner;
            readonly GameObject root;
            readonly Dictionary<Material, List<CombineInstance>>[] batches =
                Enumerable.Range(0, 3).Select(_ => new Dictionary<Material, List<CombineInstance>>()).ToArray();

            public Side(EstateWall wall, Transform map, string name)
            {
                owner = wall;
                root = new GameObject("EstateWall_" + name);
                root.transform.SetParent(map, false);
            }

            public void Run(string name, float x, float z, int yaw, int count, float length)
            {
                var edge = new Vector3(x, 0, z);
                var rotation = Quaternion.Euler(0, yaw, 0);
                var along = rotation * Vector3.left;
                for (int i = 0; i < count; ++i)
                {
                    var origin = edge + along * (i * (length + 1));
                    Add(name, origin, rotation);
                    if (i + 1 < count) Add("post", origin + along * (length + .5f), rotation);
                }
            }

            public void Corners(float z)
            {
                Add("corner", new Vector3(-53, 0, z), Quaternion.identity);
                Add("corner", new Vector3(53, 0, z), Quaternion.identity);
            }

            void Add(string name, Vector3 at, Quaternion rotation)
            {
                var source = owner.Kit(name);
                var levels = source.GetComponent<LODGroup>().GetLODs();
                if (levels.Length != 3) throw new InvalidOperationException("Needs three distances for " + name);
                var placement = root.transform.worldToLocalMatrix * Matrix4x4.TRS(at, rotation, Vector3.one);
                for (int level = 0; level < 3; ++level)
                foreach (var part in levels[level].renderers)
                {
                    var mesh = part.GetComponent<MeshFilter>().sharedMesh;
                    var materials = part.sharedMaterials;
                    if (materials.Length != mesh.subMeshCount) throw new InvalidOperationException(name + " material slots");
                    for (int m = 0; m < materials.Length; m++)
                    {
                        if (!batches[level].TryGetValue(materials[m], out var group))
                            batches[level].Add(materials[m], group = new List<CombineInstance>());
                        group.Add(new CombineInstance { mesh = mesh, subMeshIndex = m,
                            transform = placement * part.localToWorldMatrix });
                    }
                }
            }

            public void Finish()
            {
                var levels = new LOD[3];
                var at = new[] { .88f, .55f, .036f };
                for (int level = 0; level < 3; ++level)
                {
                    var node = new GameObject(root.name + "_LOD" + level);
                    node.transform.SetParent(root.transform, false);
                    var groups = batches[level].ToArray();
                    var sections = new List<CombineInstance>();
                    try
                    {
                        foreach (var g in groups)
                        {
                            var section = new Mesh { indexFormat = IndexFormat.UInt32 };
                            sections.Add(new CombineInstance { mesh = section });
                            section.CombineMeshes(g.Value.ToArray(), true, true);
                        }
                        var mesh = new Mesh { name = node.name };
                        if (sections.Sum(c => c.mesh.vertexCount) > 65534) mesh.indexFormat = IndexFormat.UInt32;
                        mesh.CombineMeshes(sections.ToArray(), false, false);
                        mesh.RecalculateBounds();
                        node.AddComponent<MeshFilter>().sharedMesh = SceneBuilder.Save(mesh);
                    }
                    finally
                    {
                        foreach (var section in sections) Object.DestroyImmediate(section.mesh);
                    }
                    var renderer = node.AddComponent<MeshRenderer>();
                    renderer.sharedMaterials = groups.Select(g => g.Key).ToArray();
                    if (level > 0) renderer.shadowCastingMode = ShadowCastingMode.Off;
                    levels[level] = new LOD(at[level], new Renderer[] { renderer });
                }
                var lod = root.AddComponent<LODGroup>();
                lod.SetLODs(levels);
                lod.RecalculateBounds();
                // Distance is measured from the centre of a 109 m run. Keep detail
                // near its ends without showing the opposite side at full detail.
                lod.size = 55;
            }
        }
    }
}
