using UnityEditor;
using UnityEditor.AssetImporters;
using UnityEngine;
using System.IO;

namespace SheruBhai.EditorTools
{
    [ScriptedImporter(1,"railmesh")]
    public class RailImporter : ScriptedImporter
    {
        public override void OnImportAsset(AssetImportContext context)
        {
            using var b=new BinaryReader(File.OpenRead(context.assetPath));
            int v=b.ReadInt32(),n=b.ReadInt32();
            if(v<3 || v>65535 || n<3 || n%3!=0 || b.BaseStream.Length!=8L+35L*v+2L*n)
                throw new InvalidDataException("Bad railway mesh dimensions");
            var pos=new Vector3[v];
            var norm=new Vector3[v];
            var colors=new Color32[v];
            var uv=new Vector2[v];
            var tris=new int[n];
            Vector3 Next()=>new Vector3(b.ReadSingle(),b.ReadSingle(),b.ReadSingle());
            for(int i=0;i<v;i++)
            {
                pos[i]=Next();norm[i]=Next();
                uv[i]=new Vector2(b.ReadSingle(),b.ReadSingle());
            }
            for(int i=0;i<v;i++)
                colors[i]=new Color32(b.ReadByte(),b.ReadByte(),b.ReadByte(),0);
            for(int i=0;i<n;i++)
            {
                tris[i]=b.ReadUInt16();
                if(tris[i]>=v)throw new InvalidDataException("Bad vertex");
            }
            var m=new Mesh{name=Path.GetFileNameWithoutExtension(context.assetPath)};
            m.vertices=pos;m.normals=norm;m.colors32=colors;m.uv=uv;m.triangles=tris;
            m.Optimize();m.RecalculateBounds();m.UploadMeshData(true);
            context.AddObjectToAsset("shell",m);
            context.SetMainObject(m);
        }
    }

    public class RailImages : AssetPostprocessor
    {
        void OnPreprocessTexture()
        {
            if(!assetPath.StartsWith("Assets/Resources/City/Rail/"))return;
            var t=(TextureImporter)assetImporter;
            t.maxTextureSize=1024;
            t.mipmapEnabled=true;
            t.wrapMode=TextureWrapMode.Repeat;
            t.npotScale=TextureImporterNPOTScale.ToNearest;
            t.sRGBTexture=!assetPath.EndsWith("/Surface.png");t.anisoLevel=2;
            var android=t.GetPlatformTextureSettings("Android");
            android.overridden=true;android.format=TextureImporterFormat.ASTC_6x6;
            android.maxTextureSize=1024;
            t.SetPlatformTextureSettings(android);
        }
    }
}
