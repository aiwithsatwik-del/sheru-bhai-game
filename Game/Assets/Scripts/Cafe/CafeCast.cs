using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using Object = UnityEngine.Object;

namespace SheruBhai
{
    // The exported poses use model space. Every mesh and clip is shared across instances.
    internal sealed class CafeCast : IDisposable
    {
        internal sealed class Skin
        {
            internal Mesh[] meshes;
            internal Material material;
            internal string[] joints;
            internal Dictionary<string, Pose[]> clips = new Dictionary<string, Pose[]>();
        }
        internal sealed class Item
        {
            internal string name;
            internal Mesh mesh;
            internal Vector3 pivot;
        }
        internal sealed class Actor
        {
            public Transform root;
            public Face face;
            public Transform[] bones;
            public Skin skin;
            public SkinnedMeshRenderer body;
            public Transform Bone(string id) => bones[Array.IndexOf(skin.joints,id)];
            string playing;
            float transition;
            Pose[] before;
            public void PoseAt(string id, float time, bool loop=true)
            {
                if(playing!=id)
                {
                    transition=playing==null?0:.17f;
                    if(before==null) before=new Pose[bones.Length];
                    for(int i=0;i<bones.Length;i++) before[i]=new Pose(bones[i].localPosition,bones[i].localRotation);
                    playing=id;
                }
                transition=Mathf.Max(0,transition-Time.deltaTime);
                float weight=Mathf.SmoothStep(1,0,transition/.17f);
                var poses=skin.clips[id];
                int count=bones.Length, last=poses.Length/count-1;
                float f=loop?Mathf.Repeat(time*30,last):Mathf.Clamp(time*30,0,last);
                int a=(int)f, b=Math.Min(last,a+1);
                for(int i=0;i<count;i++)
                {
                    Pose u=poses[a*count+i], v=poses[b*count+i];
                    Vector3 pos=Vector3.Lerp(u.position,v.position,f-a);
                    Quaternion rot=Quaternion.Slerp(u.rotation,v.rotation,f-a);
                    if(transition>0)
                    {
                        pos=Vector3.Lerp(before[i].position,pos,weight);
                        rot=Quaternion.Slerp(before[i].rotation,rot,weight);
                    }
                    bones[i].SetLocalPositionAndRotation(pos,rot);
                }
            }
        }
        readonly Dictionary<string,Skin> skins=new Dictionary<string,Skin>();
        readonly Dictionary<string,Item[]> models=new Dictionary<string,Item[]>();
        readonly Dictionary<string,Material> materials=new Dictionary<string,Material>();
        readonly List<Object> made=new List<Object>();
        readonly Shader shader;
        public CafeCast(Shader lit) { shader=lit; }

        static BinaryReader Open(string id)
        {
            var asset=Resources.Load<TextAsset>("Cafe/"+id);
            if(!asset) throw new FileNotFoundException("Missing café data "+id);
            var reader=new BinaryReader(new MemoryStream(asset.bytes,false));
            Resources.UnloadAsset(asset);
            return reader;
        }
        static Vector3 V(BinaryReader r) => new Vector3(r.ReadSingle(),r.ReadSingle(),r.ReadSingle());
        static Pose P(BinaryReader r) => new Pose(V(r),new Quaternion(r.ReadSingle(),r.ReadSingle(),r.ReadSingle(),r.ReadSingle()));

        Mesh ReadMesh(BinaryReader r,Matrix4x4[] bind=null,bool van=false)
        {
            var mesh=new Mesh();
            made.Add(mesh);
            int n=r.ReadInt32();
            var vertices=new Vector3[n];
            var normals=new Vector3[n];
            var uv=new Vector2[n];
            var weights=bind==null?null:new BoneWeight[n];
            for(int i=0;i<n;i++)
            {
                vertices[i]=V(r); normals[i]=V(r); uv[i]=new Vector2(r.ReadSingle(),r.ReadSingle());
                // Only the top strip of the van atlas carries lettering. The
                // Blender-to-game conversion reverses its reading direction.
                if(van && uv[i].y>.75f) uv[i].x=1f-uv[i].x;
                if(weights!=null)
                    weights[i]=new BoneWeight {
                        boneIndex0=r.ReadByte(),weight0=r.ReadSingle(),boneIndex1=r.ReadByte(),weight1=r.ReadSingle(),
                        boneIndex2=r.ReadByte(),weight2=r.ReadSingle(),boneIndex3=r.ReadByte(),weight3=r.ReadSingle()};
            }
            int[] tris=new int[r.ReadInt32()];
            for(int i=0;i<tris.Length;i++) tris[i]=r.ReadInt32();
            // Front faces in the runtime mesh must agree with its outward normals.
            Array.Reverse(tris);
            if(n>65534) mesh.indexFormat=UnityEngine.Rendering.IndexFormat.UInt32;
            // speech.py appends the cavity after the skin, which is first after reversal.
            int inset=0;
            if(bind!=null)
                while(inset<tris.Length && uv[tris[inset]].x>2f)inset+=3;
            if(inset>0)
                for(int j=0;j<inset;j++)uv[tris[j]].x=.5f;
            mesh.vertices=vertices; mesh.normals=normals; mesh.uv=uv;
            if(inset==0)mesh.triangles=tris;
            else
            {
                mesh.subMeshCount=2;
                mesh.SetTriangles(tris,inset,tris.Length-inset,0);
                mesh.SetTriangles(tris,0,inset,1);
            }
            if(weights!=null) { mesh.boneWeights=weights; mesh.bindposes=bind; }
            int keys=r.ReadInt32();
            for(int j=0;j<keys;j++)
            {
                string key=r.ReadString();
                Vector3[] delta=new Vector3[n];
                int count=r.ReadInt32();
                for(int k=0;k<count;k++) delta[r.ReadInt32()]=V(r);
                mesh.AddBlendShapeFrame(key,100,delta,null,null);
            }
            mesh.RecalculateTangents();
            mesh.RecalculateBounds();
            return mesh;
        }
        Material Surface(string id,string normal=null)
        {
            if(materials.TryGetValue(id,out var mat)) return mat;
            mat=new Material(shader){name=id};
            mat.SetTexture("_BaseMap",Resources.Load<Texture2D>("Cafe/"+id));
            mat.SetFloat("_Smoothness",normal==null?.37f:.19f);
            if(normal!=null)
            {
                mat.SetTexture("_BumpMap",Resources.Load<Texture2D>("Cafe/"+normal));
                mat.EnableKeyword("_NORMALMAP");
                mat.SetFloat("_BumpScale",.58f);
            }
            if(id=="cafe_host_tripo_albedo")
            {
                var woven=Resources.Load<Texture2D>("Cafe/cafe_host_tripo_woven");
                var mask=Resources.Load<Texture2D>("Cafe/cafe_host_tripo_mask");
                if(woven && mask)
                {
                    mat.SetTexture("_BaseMap",woven);
                    mat.SetTexture("_MetallicGlossMap",mask);mat.EnableKeyword("_METALLICSPECGLOSSMAP");
                    mat.SetTexture("_OcclusionMap",mask);mat.EnableKeyword("_OCCLUSIONMAP");
                    mat.SetFloat("_OcclusionStrength",.68f);mat.SetFloat("_Smoothness",.33f);
                }
            }
            materials.Add(id,mat); made.Add(mat);
            return mat;
        }
        public void Load(string id)
        {
            if(skins.ContainsKey(id)) return;
            using var r=Open(id);
            var skin=new Skin{material=Surface(id+"_albedo",id+"_normal"),joints=new string[r.ReadInt32()],meshes=new Mesh[3]};
            var bind=new Matrix4x4[skin.joints.Length];
            for(int i=0;i<bind.Length;i++)
            {
                skin.joints[i]=r.ReadString(); Pose p=P(r);
                bind[i]=Matrix4x4.TRS(p.position,p.rotation,Vector3.one).inverse;
            }
            for(int i=0;i<3;i++) skin.meshes[i]=ReadMesh(r,bind);
            int clips=r.ReadInt32();
            for(int i=0;i<clips;i++)
            {
                string key=r.ReadString();
                Pose[] poses=new Pose[r.ReadInt32()*bind.Length];
                for(int j=0;j<poses.Length;j++) poses[j]=P(r);
                skin.clips.Add(key,poses);
            }
            skins.Add(id,skin);
        }
        public static Transform Node(string id,Transform parent)
        {
            var go=new GameObject(id){layer=2};
            go.transform.SetParent(parent,false);
            return go.transform;
        }
        Material mouth;
        Material Interior()
        {
            if(mouth)return mouth;
            var palette=new Texture2D(1,5,TextureFormat.RGBA32,false);
            palette.SetPixels32(new[]{new Color32(59,26,23,255),new Color32(99,43,38,255),
                new Color32(232,204,160,255),new Color32(30,10,15,255),new Color32(151,59,66,255)});
            palette.filterMode=FilterMode.Point;
            palette.wrapMode=TextureWrapMode.Clamp;
            palette.Apply(false,true);
            mouth=new Material(shader){name="Oral cavity"};
            mouth.SetTexture("_BaseMap",palette);
            mouth.SetFloat("_Smoothness",.2f);
            mouth.SetFloat("_Cull",0);
            made.Add(palette);made.Add(mouth);return mouth;
        }
        public Actor Person(string id,Transform parent,int lod=0)
        {
            Load(id);
            var skin=skins[id];
            var a=new Actor{root=Node(id,parent),skin=skin,bones=new Transform[skin.joints.Length]};
            for(int i=0;i<a.bones.Length;i++) a.bones[i]=Node(skin.joints[i],a.root);
            var body=a.body=a.root.gameObject.AddComponent<SkinnedMeshRenderer>();
            body.sharedMesh=skin.meshes[lod]; body.bones=a.bones; body.rootBone=a.root;
            body.localBounds=new Bounds(Vector3.up*.94f,new Vector3(2.4f,2.4f,2.4f));
            if(body.sharedMesh.subMeshCount==2)body.sharedMaterials=new[]{skin.material,Interior()};
            else body.sharedMaterial=skin.material;
            a.face=a.root.gameObject.AddComponent<Face>();
            return a;
        }
        public Transform Prop(string kit,Transform parent,string only=null)
        {
            if(!models.TryGetValue(kit,out var parts))
            {
                using var r=Open(kit);
                parts=new Item[r.ReadInt32()];
                for(int i=0;i<parts.Length;i++)
                    parts[i]=new Item{name=r.ReadString(),mesh=ReadMesh(r,van:kit.StartsWith("van")),pivot=V(r)};
                models.Add(kit,parts);
            }
            var group=Node(only??kit,parent);
            foreach(var part in parts)
            {
                if(only!=null && only!=part.name) continue;
                var p=Node(part.name,group);
                p.localPosition=part.pivot;
                p.gameObject.AddComponent<MeshFilter>().sharedMesh=part.mesh;
                p.gameObject.AddComponent<MeshRenderer>().sharedMaterial=Surface(kit=="equipment"?"field_basecolor":"news_van_basecolor");
            }
            if(group.childCount==0) throw new InvalidDataException(only);
            return group;
        }
        public void Dispose()
        {
            foreach(var obj in made) if(obj) Object.Destroy(obj);
            made.Clear(); materials.Clear(); models.Clear(); skins.Clear();
        }
    }
}
