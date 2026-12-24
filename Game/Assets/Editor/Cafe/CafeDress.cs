using System;
using System.Collections.Generic;
using UnityEngine;
namespace SheruBhai.EditorTools
{
    // Separate the chairs from the room at scene build time. The shipped FBX stays intact.
    static class CafeDress
    {
        internal static void Build(Cafe c)
        {
            var seats=new List<Seat>();
            foreach(var p in SceneBuilder.Places())
                if(p.name.StartsWith("cafe_chair_") || p.name.StartsWith("cafe_booth_"))
                    seats.Add(new Seat{name=p.name,at=p.at,yaw=p.yaw});
            foreach(var f in UnityEngine.Object.FindObjectsByType<MeshFilter>(FindObjectsInactive.Include,FindObjectsSortMode.None))
            {
                if(!f.name.StartsWith("room_tearoom") && !f.name.StartsWith("far_room_tearoom"))continue;
                var src=f.sharedMesh;
                var v=src.vertices;var uv=src.uv;var n=src.normals;var col=src.colors32;
                var mats=f.GetComponent<Renderer>().sharedMaterials;
                var rem=new List<int>();
                var chairs=new Dictionary<Seat,List<int>>();
                var room=UnityEngine.Object.Instantiate(src);
                for(int k=0;k<src.subMeshCount;k++)
                {
                    rem.Clear();
                    var indices=src.GetTriangles(k);
                    for(int j=0;j<indices.Length;j+=3)
                    {
                        int a=indices[j],b=indices[j+1],d=indices[j+2];
                        Vector3 at=f.transform.TransformPoint((v[a]+v[b]+v[d])/3);
                        bool cut=false;
                        foreach(var s in seats)
                        {
                            var local=Quaternion.Inverse(s.Facing)*(at-s.at);
                            float across=Mathf.Abs(local.x);
                            if(across>.49f || local.z<-.4f || local.z>1.3f) continue;
                            // Clear the decorative cups, menus and vase from service tables.
                            float surface=s.name.StartsWith("cafe_booth_")?1.065f:1.05f;
                            float low=Mathf.Min(f.transform.TransformPoint(v[a]).y,
                                Mathf.Min(f.transform.TransformPoint(v[b]).y,f.transform.TransformPoint(v[d]).y));
                            if(low>=surface-.0004f && at.y>surface+.0002f && at.y<1.36f && local.z>.38f && local.z<1.19f && across<.41f)
                            {
                                cut=true;break;
                            }
                            if(!s.name.StartsWith("cafe_chair_") || across>.276f || Mathf.Abs(local.z)>.326f ||
                                at.y<.296f || at.y>1.207f || !mats[k].name.ToLowerInvariant().Contains("wood"))continue;
                            if(!chairs.TryGetValue(s,out var list))chairs.Add(s,list=new List<int>());
                            list.Add(a);list.Add(b);list.Add(d);cut=true;break;
                        }
                        if(!cut){rem.Add(a);rem.Add(b);rem.Add(d);}
                    }
                    room.SetTriangles(rem,k,false);
                }
                f.sharedMesh=room;
                foreach(var pair in chairs)
                {
                    var s=pair.Key; var tr=pair.Value;
                    var go=new GameObject(s.name);
                    go.transform.SetParent(f.transform,false);
                    var mesh=new Mesh {name=s.name};
                    mesh.vertices=tr.ConvertAll(i=>v[i]).ToArray();
                    mesh.normals=tr.ConvertAll(i=>n[i]).ToArray();
                    if(uv.Length==v.Length)mesh.uv=tr.ConvertAll(i=>uv[i]).ToArray();
                    if(col.Length==v.Length)mesh.colors32=tr.ConvertAll(i=>col[i]).ToArray();
                    var ix=new int[tr.Count];for(int j=0;j<ix.Length;j++)ix[j]=j;
                    mesh.triangles=ix;mesh.RecalculateBounds();if(mesh.uv.Length>0)mesh.RecalculateTangents();
                    go.AddComponent<MeshFilter>().sharedMesh=mesh;
                    var r=go.AddComponent<MeshRenderer>();
                    r.sharedMaterial=Array.Find(mats,m=>m.name.ToLowerInvariant().Contains("wood"));
                    c.chairs.Add(new CafeChair {source=f.GetComponent<Renderer>(),part=r,key=s.name});
                    Debug.Log($"CAFE3 chair {f.name} {s.name} {tr.Count/3} tris");
                }
            }
            Fanlight(c);
        }
        static void Fanlight(Cafe c)
        {
            var t=new GameObject("Café fanlight").transform;t.SetParent(c.transform,false);
            t.position=new Vector3(-117.5f,2.49f,65.895f);
            var parts=new List<CombineInstance>();
            void Bar(Vector3 a,Vector3 b,float width)
            {
                var cube=GameObject.CreatePrimitive(PrimitiveType.Cube);
                var dir=b-a;
                parts.Add(new CombineInstance{mesh=cube.GetComponent<MeshFilter>().sharedMesh,
                    transform=Matrix4x4.TRS((a+b)*.5f,Quaternion.FromToRotation(Vector3.up,dir),
                        new Vector3(width,dir.magnitude+.009f,.077f))});
                UnityEngine.Object.DestroyImmediate(cube);
            }
            Vector3 Arc(int i,float radius) => new Vector3(Mathf.Cos(i*Mathf.PI/48)*1.05f,Mathf.Sin(i*Mathf.PI/48),0)*radius;
            for(int i=0;i<48;i++)
                foreach(float size in new[]{.238f,.91f,1f}) Bar(Arc(i,size),Arc(i+1,size),size==1f?.043f:.021f);
            for(int i=0;i<=48;i+=8)Bar(Arc(i,.228f),Arc(i,.99f),.027f);
            Bar(Arc(0,1),Arc(48,1),.035f);
            var frame=new Mesh{name="Brass arch"};frame.CombineMeshes(parts.ToArray());
            t.gameObject.AddComponent<MeshFilter>().sharedMesh=frame;
            var brass=new Material(c.lit){name="Brushed brass"};
            brass.SetColor("_BaseColor",new Color(.83f,.56f,.236f));
            brass.SetFloat("_Metallic",.72f);brass.SetFloat("_Smoothness",.53f);
            t.gameObject.AddComponent<MeshRenderer>().sharedMaterial=brass;
        }
    }
}
