using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEditor;

namespace SheruBhai.EditorTools
{
    public static class StreamBake
    {
        const string Folder="Assets/Settings/Generated/Resources/CityTiles";
        public static void Prepare()
        {
            var city=Object.FindAnyObjectByType<CityStream>();
            if(!city || city.TryGetComponent<WorldStream>(out _))return;
            Directory.CreateDirectory(Folder);
            AssetDatabase.Refresh();
            var set=city.gameObject.AddComponent<WorldStream>();
            var list=new List<WorldStream.Piece>();
            var taken=new HashSet<MeshFilter>();
            void Write(MeshFilter mf,Mesh src,Bounds bounds,float reach,LiteRoom room=null,bool cheap=false,bool full=false)
            {
                if(!src)return;
                var key="part_"+list.Count.ToString("D4");
                var file=Folder+"/"+key+".asset";
                var old=AssetDatabase.LoadAssetAtPath<Mesh>(file);
                var copy=Object.Instantiate(src);
                copy.name=src.name;
                if(!old)AssetDatabase.CreateAsset(copy,file);
                else
                {
                    EditorUtility.CopySerialized(copy,old);
                    EditorUtility.SetDirty(old);
                    Object.DestroyImmediate(copy);
                }
                list.Add(new WorldStream.Piece{slot=mf,path="CityTiles/"+key,bounds=bounds,
                    reach=reach,room=room,highOnly=full,lightOnly=cheap});
            }
            void Register(Renderer r,float reach)
            {
                if(!r || !r.TryGetComponent<MeshFilter>(out var mf)||!mf.sharedMesh||!taken.Add(mf))return;
                var box=r.bounds;
                if(box.size.sqrMagnitude<.001f)return;
                var flags=GameObjectUtility.GetStaticEditorFlags(r.gameObject);
                GameObjectUtility.SetStaticEditorFlags(r.gameObject,flags&~StaticEditorFlags.BatchingStatic);
                if(r.TryGetComponent<LiteRoom>(out var swap))
                {
                    bool stair=swap.full.name.StartsWith("room_hall_");
                    swap.keepHall=stair;
                    Write(mf,swap.full,box,reach,swap,false,!stair);
                    if(!stair)Write(mf,swap.light,box,reach,swap,true);
                    swap.full=swap.light=null;
                }
                else Write(mf,mf.sharedMesh,box,reach);
                mf.sharedMesh=null;
            }
            AssetDatabase.StartAssetEditing();
            try
            {
                foreach(var house in Object.FindObjectsByType<Rooms>(FindObjectsInactive.Include))
                foreach(var room in house.rooms)
                {
                    foreach(var r in room.full)Register(r,92);
                    foreach(var r in room.distant)Register(r,92);
                }
                foreach(var cell in city.cells)
                {
                    foreach(var r in cell.near.GetComponentsInChildren<MeshRenderer>(true))
                        Register(r,0);
                    foreach(var r in cell.far.GetComponentsInChildren<MeshRenderer>(true))
                        if(r.name.StartsWith("sky_"))Register(r,0);
                }
                foreach(var group in Object.FindObjectsByType<LODGroup>(FindObjectsInactive.Include))
                {
                    if(group.GetComponentInParent<Vehicle>()||group.GetComponentInParent<Animator>())continue;
                    var levels=group.GetLODs();
                    if(levels.Length<2)continue;
                    foreach(var r in levels[0].renderers)
                    {
                        if(!r||!r.isPartOfStaticBatch && !r.gameObject.isStatic)continue;
                        string key=r.name.ToLowerInvariant();
                        if(key.Contains("mansion")||key.Contains("garage")||key.Contains("cafe")||
                           key.Contains("auction")||key.Contains("beach")||key.Contains("palm"))
                            Register(r,0);
                    }
                }
            }
            finally { AssetDatabase.StopAssetEditing(); }
            set.pieces=list.ToArray();
            EditorUtility.SetDirty(set);
            Debug.Log("STREAM baked "+list.Count+" meshes");
        }
    }
}
