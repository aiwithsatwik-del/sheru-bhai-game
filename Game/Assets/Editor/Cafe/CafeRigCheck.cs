using System;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace SheruBhai.EditorTools
{
    public static class CafeRigCheck
    {
        public static void Run()
        {
            int count = 0;
            foreach (string who in new[] { "cafe_host", "cafe_chef", "town_uncle", "town_girl" })
            {
                string path = $"Assets/Art/{who}/{who}.fbx";
                if (!System.IO.File.Exists(path)) continue;
                var avatar = AssetDatabase.LoadAssetAtPath<Avatar>(path);
                if (avatar == null || !avatar.isValid || !avatar.isHuman)
                    throw new Exception("Bad humanoid " + who);
                var meshes = AssetDatabase.LoadAllAssetsAtPath(path).OfType<Mesh>().OrderByDescending(m => m.vertexCount).ToArray();
                if (meshes.Length != 3) throw new Exception("Expected three bodies on " + who);
                int[] limits = who.StartsWith("town_") ? new[] { 7000, 2500, 600 } : new[] { 9000, 3000, 700 };
                for (int i=0; i<3; ++i)
                {
                    Mesh m = meshes[i];
                    if (m.subMeshCount != 1 || m.GetIndexCount(0)/3 > limits[i] ||
                        (i < 2 && (m.GetBlendShapeIndex("jaw_open") < 0 || m.GetBlendShapeIndex("blink_left") < 0)))
                        throw new Exception("Check geometry and face on " + m.name);
                    Debug.Log($"CAFE RIG {who} {i} {m.GetIndexCount(0)/3} triangles {m.blendShapeCount} shapes");
                }
                foreach (string map in new[] { "mask", "basecolor", "normal" })
                {
                    var tex = AssetDatabase.LoadAssetAtPath<Texture2D>($"Assets/Art/{who}/{who}_{map}.png");
                    if (tex == null || tex.width != 1024 || tex.height != 1024) throw new Exception("Missing " + who + " " + map);
                }
                count++;
            }
            if (count == 0) throw new Exception("Export the cafe characters first");
            Debug.Log($"CAFE RIG PASS {count}");
        }
    }
}
