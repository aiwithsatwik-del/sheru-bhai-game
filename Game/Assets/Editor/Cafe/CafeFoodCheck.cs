using System;
using UnityEditor;
using UnityEngine;

namespace SheruBhai.EditorTools
{
    public static class CafeFoodCheck
    {
        const string Root = "Assets/Art/cafe_food/";
        public static void Run()
        {
            int count = 0;
            foreach (string id in new[] { "chai", "coffee", "cold_coffee", "samosa", "dosa", "vada", "pakora", "laddu", "jalebi", "kaju_katli" })
            {
                Check(id, 450);
                Check(id+"_empty", 450);
                Texture("food_"+id, 256);
                count+=2;
            }
            foreach (string id in new[] { "plate_small", "tray_medium", "tray_large", "tray_feast", "order_pad",
                "bill_folder", "pan", "ladle", "knife_kitchen", "cloth", "milk_jug" })
            {
                Check(id, 250);
                count++;
            }
            foreach (string key in new[] { "basecolor", "mask", "normal" }) Texture("cafe_food_"+key, 1024);
            Debug.Log($"CAFE FOOD PASS {count} meshes, ten icons, one atlas");
        }

        static void Texture(string name, int side)
        {
            var tex = AssetDatabase.LoadAssetAtPath<Texture2D>(Root + name + ".png");
            if (!tex || tex.width!=side || tex.height!=side) throw new Exception("Check " + name);
        }

        static void Check(string name, int budget)
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(Root + name + ".fbx");
            var parts = prefab.GetComponentsInChildren<MeshFilter>(true);
            if (parts.Length!=1) throw new Exception(name+" must have one renderer");
            var mesh = parts[0].sharedMesh;
            var box = parts[0].GetComponent<Renderer>().bounds;
            if (mesh.subMeshCount!=1 || mesh.GetIndexCount(0)/3>budget ||
                Mathf.Abs(box.min.y)>.001f || Mathf.Abs(box.center.x)>.001f || Mathf.Abs(box.center.z)>.001f ||
                !mesh.HasVertexAttribute(UnityEngine.Rendering.VertexAttribute.TexCoord0))
                throw new Exception($"Check {name} bounds {box.ToString("F4")} or geometry");
        }
    }
}
