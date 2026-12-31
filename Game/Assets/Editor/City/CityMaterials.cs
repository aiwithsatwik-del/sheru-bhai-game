using System.IO;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;

namespace SheruBhai.EditorTools
{
    public partial class CityPart
    {
        void Lay(CityStream.Cell c,Mesh mesh,int id)
        {
            var mat=RoadFinish(mesh,id);
            if(id!=0 && id!=1)
            {
                Surface(id>=6?c.near:c.ground,mesh,mat,id<=4);
                return;
            }
            var indices=new List<int>[] {new List<int>(),new List<int>(),new List<int>()};
            var p=mesh.vertices;
            var uv=mesh.uv;
            var colors=id==0?mesh.colors:new Color[p.Length];
            var m=CityMap.Now;
            for(int k=0;k<p.Length;k+=3)
            {
                int group=0;
                if(id==0 && m.Nearest((p[k]+p[k+1]+p[k+2])/3,out int road,out _,out _))
                {
                    var r=m.roads[road];
                    group=r.kind=="highway"||r.bridge?1:r.kind=="lane"?2:0;
                }
                if(id==1)
                {
                    Vector3 n=Vector3.Cross(p[k+1]-p[k],p[k+2]-p[k]).normalized;
                    if(n.y>.06f && n.y<.92f)group=1;
                }
                for(int i=k;i<k+3;i++)
                {
                    if(group!=0||id==1)colors[i]=Color.white;
                    if(id==1 && group!=0)uv[i]=new Vector2((p[i].x+p[i].z)/4,p[i].y*2);
                    if(id==0 && group==2)uv[i]*=2;
                    indices[group].Add(i);
                }
            }
            mesh.colors=colors;mesh.uv=uv;
            var materials=new List<Material>();
            mesh.subMeshCount=3;
            for(int k=0;k<indices.Length;k++)
            {
                if(indices[k].Count==0)continue;
                mesh.SetTriangles(indices[k],materials.Count);
                materials.Add(k==0?mat:FinishRoad(id==1?"tex_kerb":k==1?"tex_concrete":"tex_lane_paving"));
            }
            mesh.subMeshCount=materials.Count;
            var go=Surface(c.ground,mesh,mat,true);
            go.GetComponent<Renderer>().sharedMaterials=materials.ToArray();
        }

        Material RoadFinish(Mesh mesh,int id)
        {
            if(id==0)
            {
                Vector3[] v=mesh.vertices;
                var paint=new Color[v.Length];var lateral=new Vector2[v.Length];
                var m=CityMap.Now;
                for(int i=0;i<v.Length;i++)
                {
                    var p=v[i];
                    if(!m.Nearest(p,out int road,out float s,out bool left))continue;
                    var r=m.roads[road];
                    var centre=r.Sample(s,out _);
                    float a=Vector3.Distance(centre,p);
                    lateral[i]=new Vector2((left?1:-1)*a,0);
                    float track=r.lanes==1?Mathf.Abs(a-1.75f):Mathf.Min(Mathf.Abs(a-2.75f),Mathf.Abs(a-6.25f));
                    paint[i]=new Color(Mathf.PerlinNoise(p.x*.045f+92,p.z*.045f+58),
                        1-Mathf.Clamp01(Mathf.Abs(track-.78f)*1.8f),Mathf.Clamp01(1.2f+a-r.width/2));
                }
                mesh.colors=paint;mesh.uv2=lateral;
                return FinishRoad("tex_asphalt");
            }
            if(id>=6)
            {
                var v=mesh.vertices;var colors=new Color[v.Length];var tex=new Vector2[v.Length];
                for(int k=0;k<v.Length;k++)
                {
                    colors[k]=id==7?new Color(1,.61f,.04f):Color.white;
                }
                for(int k=0;k<tex.Length;k++)tex[k]=new Vector2(v[k].x*.14648f,.46f+Mathf.Sin(v[k].z*.32f)*.17f);
                mesh.colors=colors;mesh.uv=tex;mesh.uv2=new Vector2[tex.Length];
                return FinishRoad("city_street");
            }
            return SceneBuilder.Mat(Materials[id]);
        }
        void RefreshRing()
        {
            var road=GameObject.Find("Road");
            if(!road || !road.TryGetComponent<MeshFilter>(out var mf))return;
            var surface=Object.Instantiate(mf.sharedMesh);
            surface.name="CoastalRing";
            var v=surface.vertices;
            var uv=new Vector2[v.Length];
            for(int i=0;i<v.Length;i++)uv[i]=new Vector2(v[i].x,v[i].z)/6;
            surface.uv=uv;
            road.GetComponent<Renderer>().sharedMaterial=RoadFinish(surface,0);
            surface.RecalculateTangents();
            mf.sharedMesh=SceneBuilder.Save(surface);
        }
        const string Generated="Assets/Settings/Generated/";
        internal static Texture2D Source(string file,bool linear)
        {
            var tex=new Texture2D(2,2,TextureFormat.RGBA32,true,linear);
            if(!tex.LoadImage(File.ReadAllBytes(Art("../Textures/city/"+file+".png")))) throw new InvalidDataException(file);
            tex.name=file;
            return tex;
        }
        internal static Texture2D Packed(string name,Texture2D tex)
        {
            string path=Generated+"roads_"+name+".asset";
            tex.name=name;
            tex.anisoLevel=8; tex.filterMode=FilterMode.Trilinear;
            tex.wrapMode=TextureWrapMode.Repeat;
            var format=EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android?TextureFormat.ASTC_6x6:TextureFormat.DXT5;
            EditorUtility.CompressTexture(tex,format,TextureCompressionQuality.Fast);
            tex.Apply(false,true);
            var known=AssetDatabase.LoadAssetAtPath<Texture2D>(path);
            if(!known) { AssetDatabase.CreateAsset(tex,path);return tex; }
            EditorUtility.CopySerialized(tex,known);
            Object.DestroyImmediate(tex);
            EditorUtility.SetDirty(known);
            return known;
        }
        static Texture2D Mask(string name)
        {
            var a=Source(name+"_ao",true);
            var m=Source(name+"_metallic",true);
            var r=Source(name+"_roughness",true);
            var c=a.GetPixels32();
            var metal=m.GetPixels32();
            var rough=r.GetPixels32();
            for(int i=0;i<c.Length;i++) c[i]=new Color32(metal[i].r,c[i].r,0,(byte)(255-rough[i].r));
            var packed=new Texture2D(a.width,a.height,TextureFormat.RGBA32,true,true);
            packed.SetPixels32(c);
            packed.Apply();
            Object.DestroyImmediate(a);Object.DestroyImmediate(m);Object.DestroyImmediate(r);
            return Packed(name+"_mask",packed);
        }
        readonly Dictionary<string,Material> paints=new Dictionary<string,Material>();
        Texture2D old,large;
        internal Material FinishRoad(string name)
        {
            if(paints.TryGetValue(name,out var m))return m;
            string path=Generated+name+"_street.mat";
            m=AssetDatabase.LoadAssetAtPath<Material>(path);
            if(!m) {m=new Material(Shader.Find("Sheru/CityRoad"));AssetDatabase.CreateAsset(m,path);}
            if(m.GetTexture("_MaskMap") is Texture2D known && known.name==name+"_mask")
            {
                m.SetFloat("_RoadMode",name=="tex_asphalt"?1:name=="city_street"?-1:0);
                return paints[name]=m;
            }
            if(!large) large=Packed("large",Source("city_road_large",true));
            if(!old) old=Packed("old",Source("tex_asphalt_old_basecolor",false));
            m.SetTexture("_DetailMap",Packed(name,Source(name+"_basecolor",false)));
            m.SetTexture("_BumpMap",Packed(name+"_n",Source(name+"_normal",true)));
            m.SetTexture("_MaskMap",Mask(name));
            m.SetTexture("_LargeRoad",large);
            m.SetTexture("_OldRoad",old);
            m.SetTexture("_WearMap",SceneBuilder.Mat("road").GetTexture("_WearMap"));
            m.SetFloat("_UseDetail",1);m.EnableKeyword("_DETAIL");
            m.SetFloat("_RoadMode",name=="tex_asphalt"?1:name=="city_street"?-1:0);
            m.SetFloat("_Outdoor",1);m.SetFloat("_BumpPower",.75f);
            m.SetFloat("_Wear",.18f);m.SetFloat("_Grime",.18f);
            EditorUtility.SetDirty(m);
            return paints[name]=m;
        }
    }
}
