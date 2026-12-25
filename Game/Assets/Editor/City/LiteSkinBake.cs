using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace SheruBhai.EditorTools
{
    public partial class CityPart
    {
        public override void Connect(Game game)=>LiteSkinBake.Build(game);
    }
    public static class LiteSkinBake
    {
        // Collapse small patches in bind space. A shared geometric representative
        // keeps seams closed, with separate UVs and normals for each chart.
        public static void Build(Game game)
        {
            int id=0;
            foreach(var skin in game.GetComponentsInChildren<SkinnedMeshRenderer>(true)
                .Concat(Object.FindObjectsByType<SkinnedMeshRenderer>(FindObjectsInactive.Include)).Distinct())
            {
                if(!skin || !skin.sharedMesh)continue;
                var old=skin.GetComponent<LiteSkin>();
                var src=old?old.full:skin.sharedMesh;
                int triangles=0;
                for(int i=0;i<src.subMeshCount;i++)triangles+=(int)src.GetIndexCount(i)/3;
                if(triangles<3200)continue;
                bool hero=skin.GetComponentInParent<Player>()!=null;
                string key="lite_"+AssetDatabase.AssetPathToGUID(AssetDatabase.GetAssetPath(src))+"_"+src.name.Replace("/","_")+(hero?"_hero":"");
                if(key.StartsWith("lite__"))continue;
                var mesh=AssetDatabase.LoadAssetAtPath<Mesh>("Assets/Settings/Generated/"+key+".asset");
                if(!mesh)
                {
                    mesh=Reduce(src,hero?8000:3200);
                    if(!mesh)continue;
                    mesh.name=key;
                    mesh=SceneBuilder.Save(mesh);
                    Debug.Log($"LITESKIN {skin.name} {triangles} to {mesh.triangles.Length/3} shapes {mesh.blendShapeCount} hero {hero}");
                }
                var swap=old?old:skin.gameObject.AddComponent<LiteSkin>();
                swap.full=src;swap.light=mesh;
                id++;
            }
            Debug.Log("LITESKIN attached "+id);
            foreach(var house in Object.FindObjectsByType<Rooms>(FindObjectsInactive.Include))
            foreach(var room in house.rooms)
            {
                if(room.distant.Length>0)continue;
                foreach(var r in room.full)
                {
                    if(!r.TryGetComponent<MeshFilter>(out var mf) || !mf.sharedMesh)continue;
                    var src=mf.sharedMesh;
                    var reduced=Reduce(src,Mathf.Max(1500,src.triangles.Length/11),false);
                    if(!reduced)continue;
                    reduced.name="compact_"+AssetDatabase.AssetPathToGUID(AssetDatabase.GetAssetPath(src))+"_"+src.name;
                    Debug.Log($"LITEROOM {src.name} {src.triangles.Length/3} to {reduced.triangles.Length/3}");
                    var swap=r.GetComponent<LiteRoom>()??r.gameObject.AddComponent<LiteRoom>();
                    swap.full=src;swap.light=SceneBuilder.Save(reduced);
                }
            }
        }

        static Mesh Reduce(Mesh source,int target,bool skinned=true)
        {
            var pos=source.vertices;
            var normals=source.normals;
            var uv=source.uv;
            var weights=source.boneWeights;
            if(uv.Length!=pos.Length||normals.Length!=pos.Length||skinned && weights.Length!=pos.Length)return null;
            var triangles=Enumerable.Range(0,source.subMeshCount).Select(i=>source.GetTriangles(i)).ToArray();
            var representatives=new Dictionary<Vector3Int,int>();
            int[] group=new int[pos.Length];
            float lo=0,hi=source.bounds.size.magnitude*.1f;
            var priority=new bool[pos.Length];
            var delta=new Vector3[pos.Length];
            for(int s=0;s<source.blendShapeCount;s++){
                source.GetBlendShapeFrameVertices(s,0,delta,null,null);
                for(int j=0;j<pos.Length;j++)if(delta[j].sqrMagnitude>1e-9f)priority[j]=true;
            }
            for(int step=0;step<13;step++)
            {
                float cell=(lo+hi)*.5f;
                representatives.Clear();
                int count=0;
                for(int i=0;i<pos.Length;i++)
                {
                    var key=Vector3Int.RoundToInt(pos[i]/(priority[i]?cell*.48f:cell));
                    if(priority[i])key.x+=100000;
                    if(!representatives.TryGetValue(key,out int r))representatives.Add(key,r=i);
                    group[i]=r;
                }
                foreach(var t in triangles)
                for(int i=0;i<t.Length;i+=3)
                {
                    int a=group[t[i]],b=group[t[i+1]],c=group[t[i+2]];
                    if(a!=b&&a!=c&&b!=c)count++;
                }
                if(count>target)lo=cell;else hi=cell;
            }
            var mapping=new Dictionary<(int,int,int,int),int>();
            var keep=new List<int>();var chart=new List<int>();
            int Map(int i)
            {
                int r=group[i];
                var key=(r,Mathf.RoundToInt((uv[i].x-uv[r].x)*8),
                    Mathf.RoundToInt((uv[i].y-uv[r].y)*8),Vector3.Dot(normals[r],normals[i])<.65f?i:0);
                if(!mapping.TryGetValue(key,out var k)){
                    mapping[key]=k=keep.Count;keep.Add(r);
                    chart.Add(key.Item2==0&&key.Item3==0&&key.Item4==0?r:i);
                }
                return k;
            }
            var faces=new List<int>[triangles.Length];
            for(int s=0;s<faces.Length;s++)
            {
                var f=faces[s]=new List<int>();var t=triangles[s];
                for(int i=0;i<t.Length;i+=3)
                {
                    int a=t[i],b=t[i+1],c=t[i+2];
                    if(group[a]==group[b]||group[a]==group[c]||group[b]==group[c])continue;
                    f.Add(Map(a));f.Add(Map(b));f.Add(Map(c));
                }
            }
            if(keep.Count<3 || keep.Count>=65535)return null;
            var result=new Mesh{vertices=keep.Select(i=>pos[i]).ToArray(),uv=chart.Select(i=>uv[i]).ToArray(),
                normals=chart.Select(i=>normals[i]).ToArray(),subMeshCount=faces.Length};
            if(skinned)
            {
                result.bindposes=source.bindposes;
                result.boneWeights=keep.Select(i=>weights[i]).ToArray();
            }
            var colors=source.colors32;
            if(colors.Length==pos.Length)result.colors32=chart.Select(i=>colors[i]).ToArray();
            var uv2=source.uv2;
            if(uv2.Length==pos.Length)result.uv2=chart.Select(i=>uv2[i]).ToArray();
            for(int i=0;i<faces.Length;i++)result.SetTriangles(faces[i],i);
            result.RecalculateTangents();
            result.bounds=source.bounds;
            for(int s=0;s<source.blendShapeCount;s++)
            for(int frame=0;frame<source.GetBlendShapeFrameCount(s);frame++)
            {
                source.GetBlendShapeFrameVertices(s,frame,delta,null,null);
                result.AddBlendShapeFrame(source.GetBlendShapeName(s),source.GetBlendShapeFrameWeight(s,frame),
                    keep.Select(i=>delta[i]).ToArray(),null,null);
            }
            return result;
        }
    }
}
