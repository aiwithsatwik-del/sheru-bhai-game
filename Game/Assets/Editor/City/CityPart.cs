using System;
using UnityEditor;
using System.IO;
using System.IO.Compression;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using static SheruBhai.EditorTools.SceneBuilder;

namespace SheruBhai.EditorTools
{
    public partial class CityPart : MapPart
    {
        public override bool Joined => false;
        public override Rect? World => new Rect(-960,-1210,1920,1660);
        public override IEnumerable<Rect> FlatLand()
        {
            // Prevent old terrain bumps and random palms from entering the new junctions.
            foreach(int side in new[]{-1,1})
            {
                yield return new Rect(side*218-43,32,86,60);
                yield return new Rect(side*218-43,-204,86,68);
                yield return new Rect(side*250-16,-103,32,27);
            }
            yield return new Rect(-16,-203,32,27);
        }
        public static string Art(string file) => Path.GetFullPath(Path.Combine(Application.dataPath,"../../Art/City",file));
        public static Transform Group(Transform parent,string name)
        {
            var t=new GameObject(name).transform;
            t.SetParent(parent,false);
            return t;
        }
        readonly Dictionary<Vector2Int,CityStream.Cell> grid=new Dictionary<Vector2Int,CityStream.Cell>();
        Transform root;
        CityStream.Cell Cell(int x,int z)
        {
            var key=new Vector2Int(x,z);
            if(grid.TryGetValue(key,out var c)) return c;
            var top=Group(root,$"City {x} {z}");
            c=new CityStream.Cell{ centre=new Vector3(100*x+50,0,100*z+50),
                ground=Group(top,"ground"), always=Group(top,"always"), near=Group(top,"near"), far=Group(top,"far") };
            c.near.gameObject.AddComponent<StreamedPart>();
            c.far.gameObject.AddComponent<StreamedPart>();
            bool close=c.centre.sqrMagnitude<165*165;
            c.near.gameObject.SetActive(close);
            c.far.gameObject.SetActive(!close);
            grid.Add(key,c);
            return c;
        }
        public static GameObject Surface(Transform group,Mesh mesh,Material material,bool solid)
        {
            var go=Group(group,mesh.name).gameObject;
            mesh.RecalculateBounds();
            mesh.RecalculateNormals();
            mesh.RecalculateTangents();
            var saved=Save(mesh);
            go.AddComponent<MeshFilter>().sharedMesh=saved;
            var renderer=go.AddComponent<MeshRenderer>();
            renderer.sharedMaterial=material;
            renderer.shadowCastingMode=ShadowCastingMode.Off;
            if(solid) go.AddComponent<MeshCollider>().sharedMesh=saved;
            return go;
        }
        static readonly string[] Materials={"road","paving","grass","sand","sea bed","water","paint","gold_paint","paint"};
        // Keep physical tiles live. At distance one vertex-tinted draw replaces all their surface passes.
        void DistantGround()
        {
            const string path="Assets/Settings/Generated/city_horizon.mat";
            var mat=AssetDatabase.LoadAssetAtPath<Material>(path);
            if(!mat)
            {
                mat=new Material(Shader.Find("Sheru/Finish"));
                mat.SetFloat("_Outdoor",1);mat.SetFloat("_Smoothness",.15f);
                AssetDatabase.CreateAsset(mat,path);
            }
            Color32[] palette={new(70,71,76,255),new(183,177,170,255),new(110,154,69,255),
                new(232,211,164,255),new(76,118,123,255)};
            AssetDatabase.StartAssetEditing();
            try
            {
                foreach(var item in grid)
                {
                    var c=item.Value;
                    var vertices=new List<Vector3>();var triangles=new List<int>();var colors=new List<Color32>();
                    var surfaces=new List<Renderer>();
                    foreach(var f in c.ground.GetComponentsInChildren<MeshFilter>())
                    {
                        int id=int.Parse(f.name.Substring(f.name.LastIndexOf('_')+1));
                        if(id>=palette.Length) continue;
                        var v=f.sharedMesh.vertices;
                        var color=palette[id];
                        if(QualitySettings.activeColorSpace==ColorSpace.Linear) color=((Color)color).linear;
                        for(int i=0;i<v.Length;i++)
                        {
                            triangles.Add(vertices.Count);
                            vertices.Add(v[i]);
                            colors.Add(color);
                        }
                        var r=f.GetComponent<Renderer>();
                        r.enabled=c.near.gameObject.activeSelf;
                        surfaces.Add(r);
                    }
                    c.surfaces=surfaces.ToArray();
                    if(vertices.Count==0)continue;
                    var mesh=new Mesh{name=$"distant_{item.Key.x}_{item.Key.y}"};
                    mesh.SetVertices(vertices);mesh.SetColors(colors);
                    mesh.SetUVs(0,vertices.ConvertAll(v=>new Vector2(v.x,v.z)/3));
                    mesh.SetTriangles(triangles,0);
                    Surface(c.far,mesh,mat,false);
                }
            }
            finally { AssetDatabase.StopAssetEditing(); }
        }
        // Only the distant, static surface layer is grouped. If any tile becomes detailed,
        // fall back to the individual distant renderers around it until that tile leaves.
        void Horizon()
        {
            var batches=new Dictionary<Vector2Int,List<CityStream.Cell>>();
            foreach(var item in grid)
            {
                var key=new Vector2Int(Mathf.FloorToInt(item.Key.x/3f),Mathf.FloorToInt(item.Key.y/3f));
                if(!batches.TryGetValue(key,out var cells)) batches.Add(key,cells=new List<CityStream.Cell>());
                cells.Add(item.Value);
            }
            var result=new List<CityStream.Batch>();
            AssetDatabase.StartAssetEditing();
            try
            {
                foreach(var item in batches)
                {
                    var entries=new List<CombineInstance>();
                    var renderers=new List<Renderer>();
                    foreach(var c in item.Value)
                    {
                        var mf=c.far.GetComponentInChildren<MeshFilter>(true);
                        if(!mf)continue;
                        c.batch=result.Count;
                        renderers.Add(mf.GetComponent<Renderer>());
                        entries.Add(new CombineInstance{mesh=mf.sharedMesh,transform=Matrix4x4.identity});
                    }
                    if(entries.Count==0)continue;
                    var mesh=new Mesh{name=$"coarse_{item.Key.x}_{item.Key.y}"};
                    mesh.CombineMeshes(entries.ToArray());
                    var combined=Surface(root,mesh,renderers[0].sharedMaterial,false).GetComponent<Renderer>();
                    var b=new CityStream.Batch{combined=combined,singles=renderers.ToArray()};
                    b.Refresh();
                    result.Add(b);
                }
            }
            finally {AssetDatabase.StopAssetEditing();}
            batchesForStream=result.ToArray();
        }
        CityStream.Batch[] batchesForStream;
        partial void Furnish();
        partial void Buildings();
        public override void Build(Transform map)
        {
            root=map;
            grid.Clear();
            using var stream=new BinaryReader(new GZipStream(File.OpenRead(Art("surfaces.bin.gz")),CompressionMode.Decompress));
            int count=stream.ReadInt32(), pillars=stream.ReadInt32();
            var columns=new Mesh{name="viaduct_column"};
            var rim=new Vector3[18];var columnUV=new Vector2[18];var face=new int[48];
            for(int k=0;k<=8;k++)
            {
                float angle=k*Mathf.PI/4;
                var outer=new Vector3(.5f*Mathf.Sin(angle),0,.5f*Mathf.Cos(angle));
                int n=k*2;
                rim[n]=outer-Vector3.up;rim[n+1]=outer+Vector3.up;
                columnUV[n]=new Vector2(k*.25f,0);columnUV[n+1]=new Vector2(k*.25f,2);
                if(k<8) Array.Copy(new[]{n,n+2,n+1,n+1,n+2,n+3},0,face,k*6,6);
            }
            columns.vertices=rim;columns.uv=columnUV;columns.triangles=face;
            columns.RecalculateNormals();columns.RecalculateTangents();
            var sharedColumn=Save(columns);
            for(int i=0;i<pillars;i++)
            {
                float x=stream.ReadSingle(),z=stream.ReadSingle(),high=stream.ReadSingle(),low=stream.ReadSingle();
                var group=Cell(Mathf.FloorToInt(x/100),Mathf.FloorToInt(z/100)).always;
                var pillar=new GameObject();
                pillar.AddComponent<MeshFilter>().sharedMesh=sharedColumn;
                pillar.AddComponent<MeshRenderer>();
                pillar.AddComponent<BoxCollider>().size=new Vector3(.94f,2,.94f);
                pillar.name="Viaduct pier";
                pillar.transform.SetParent(group,false);
                pillar.transform.position=new Vector3(x,(low+high)/2,z);
                pillar.transform.localScale=new Vector3(2.4f,(high-low)/2,2.4f);
                pillar.GetComponent<Renderer>().sharedMaterial=Mat("paving");
            }
            int triangles=0;
            for(int i=0;i<count;i++)
            {
                int x=stream.ReadInt32(),z=stream.ReadInt32(),id=stream.ReadInt32(),n=stream.ReadInt32();
                if(id==5 && Island) { for(int k=0;k<n*3;k++)stream.ReadSingle(); continue; }   // the island has its own sea
                var c=Cell(x,z);
                var pos=new Vector3[n];
                var uv=new Vector2[n];
                var indices=new int[n];
                for(int k=0;k<n;k++)
                {
                    var v=pos[k]=new Vector3(stream.ReadSingle(),stream.ReadSingle(),stream.ReadSingle());
                    uv[k]=new Vector2(v.x,v.z+v.y)/(id==0?6:3);
                    indices[k]=k;
                }
                var mesh=new Mesh{name=$"district_{x}_{z}_{id}",vertices=pos,uv=uv,triangles=indices};
                Lay(c,mesh,id);
                triangles+=n/3;
            }
            // Keep the two optional jumps outside the racing lanes, on the beach shoulder.
            var ramps=GameObject.Find("Ramps");
            if(ramps) ramps.transform.position=Vector3.forward*7.5f;
            RefreshRing();
            DistantGround();
            Horizon();
            Furnish();
            Buildings();
            var streamCells=map.gameObject.AddComponent<CityStream>();
            streamCells.batches=batchesForStream;
            streamCells.cells=new List<CityStream.Cell>(grid.Values).ToArray();
            Debug.Log($"CITY built {grid.Count} cells, {triangles} surface triangles, {pillars} piers");
        }
    }
}
