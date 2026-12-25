using UnityEditor;
using UnityEngine;
using System.IO;
namespace SheruBhai.EditorTools
{
    static class CafeFabric
    {
        const string Source="../Art/Textures/cafe_host_tripo/cafe_host_tripo_";
        const string Output="Assets/Resources/Cafe/cafe_host_tripo_";
        public static void Bake()
        {
            Texture2D Read(string key)
            {
                var tex=new Texture2D(2,2,TextureFormat.RGBA32,false,true);
                tex.LoadImage(File.ReadAllBytes(Source+key+".png"));
                return tex;
            }
            var original=Read("basecolor");var fine=Read("detail");var packed=Read("orm");
            int size=2048;
            var result=new Color32[size*size];var mask=new Color32[result.Length];
            for(int y=0;y<size;y++)for(int x=0;x<size;x++)
            {
                float u=(x+.5f)/size,v=(y+.5f)/size;
                Color a=original.GetPixelBilinear(u,v),b=fine.GetPixelBilinear(u,v),orm=packed.GetPixelBilinear(u,v);
                var delta=a-b;
                // Trust the original UV bake at seam displacements and around small facial features.
                float error=Mathf.Sqrt(delta.r*delta.r+delta.g*delta.g+delta.b*delta.b);
                float blend=Mathf.SmoothStep(.93f,.015f,Mathf.InverseLerp(.13f,.48f,error));
                if((v<.16f || (v>.60f && v<.74f && u>.82f) || (v>.29f && v<.45f && u<.16f)))blend*=.35f;
                var paint=Color.Lerp(a,b,blend);
                paint.a=1;
                result[y*size+x]=paint;
                float gold=Mathf.Clamp01((paint.r-paint.b-.22f)*7)*Mathf.Clamp01((paint.g-.39f)*9);
                float silk=Mathf.Clamp01((paint.g-paint.r)*5);
                float gloss=Mathf.Clamp(.85f-orm.g*.81f+silk*.09f+gold*.19f,.13f,.63f);
                mask[y*size+x]=new Color(Mathf.Max(orm.b,gold*.48f),orm.r,0,gloss);
            }
            void Save(string name,Color32[] pixels,bool linear)
            {
                var tex=new Texture2D(size,size,TextureFormat.RGBA32,false,linear);
                tex.SetPixels32(pixels);tex.Apply();
                string path=Output+name+".png";
                File.WriteAllBytes(path,tex.EncodeToPNG());
                Object.DestroyImmediate(tex);
                AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport);
                var imp=(TextureImporter)AssetImporter.GetAtPath(path);
                imp.sRGBTexture=!linear;imp.maxTextureSize=2048;imp.anisoLevel=4;
                imp.textureCompression=TextureImporterCompression.CompressedHQ;
                imp.SaveAndReimport();
            }
            CleanProjection(result,mask,size);
            Save("woven",result,false);Save("mask",mask,true);
            Object.DestroyImmediate(original);Object.DestroyImmediate(fine);Object.DestroyImmediate(packed);
        }
        // The source projection imprinted a second pair of eyes on the hair
        // and fragments of the apron around the shoulders. Classify in bind
        // space, then rasterise through each LOD's actual split UV corners.
        static void CleanProjection(Color32[] colour,Color32[] mask,int size)
        {
            using var reader=new BinaryReader(File.OpenRead("Assets/Resources/Cafe/cafe_host_tripo.bytes"));
            void Skip(int bytes)=>reader.BaseStream.Seek(bytes,SeekOrigin.Current);
            for(int j=reader.ReadInt32();j>0;j--){reader.ReadString();Skip(28);}
            var source=(Color32[])colour.Clone();
            var covered=new byte[source.Length];
            for(int lod=0;lod<3;lod++)
            {
                int count=reader.ReadInt32();
                var pos=new Vector3[count];var uv=new Vector2[count];
                for(int i=0;i<count;i++)
                {
                    pos[i]=new Vector3(reader.ReadSingle(),reader.ReadSingle(),reader.ReadSingle());
                    Skip(12);uv[i]=new Vector2(reader.ReadSingle(),reader.ReadSingle())*size;
                    Skip(20);
                }
                for(int n=reader.ReadInt32();n>0;n-=3)
                {
                    int a=reader.ReadInt32(),b=reader.ReadInt32(),c=reader.ReadInt32();
                    if(uv[a].x>size)continue;
                    var u=uv[b]-uv[a];var v=uv[c]-uv[a];
                    float det=u.x*v.y-u.y*v.x;
                    if(Mathf.Abs(det)<.001f) continue;
                    var lo=Vector2.Min(uv[a],Vector2.Min(uv[b],uv[c]));
                    var hi=Vector2.Max(uv[a],Vector2.Max(uv[b],uv[c]));
                    for(int y=Mathf.Max(0,(int)lo.y-3);y<=hi.y+3 && y<size;y++)
                    for(int x=Mathf.Max(0,(int)lo.x-3);x<=hi.x+3 && x<size;x++)
                    {
                        int index=y*size+x;
                        if(covered[index]==2)continue;
                        var d=new Vector2(x+.5f,y+.5f)-uv[a];
                        float s=(d.x*v.y-d.y*v.x)/det,t=(u.x*d.y-u.y*d.x)/det;
                        bool inside=s>=0 && t>=0 && s+t<=1;
                        if(!inside && (covered[index]>0 || s<-.08f || t<-.08f || s+t>1.08f))continue;
                        covered[index]=(byte)(inside?2:1);
                        var p=pos[a]*(1-s-t)+pos[b]*s+pos[c]*t;
                        Color old=source[index];colour[index]=old;
                        float side=Mathf.Abs(p.x);
                        // Preserve ears, nose, muzzle, flower and costume embroidery.
                        if(p.y>1.375f)
                        {
                            float amount=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.063f,.027f,p.z));
                            amount*=Mathf.SmoothStep(0,1,Mathf.InverseLerp(1.375f,1.416f,p.y));
                            if(amount<=0)continue;
                            float arc=Mathf.Atan2(p.x,-p.z)+.13f*Mathf.Sin(p.y*21);
                            float strand=Mathf.Sin(arc*13+Mathf.Sin(arc*5+p.y*17));
                            float hair=Mathf.PerlinNoise(arc*92,p.y*24);
                            float value=.85f+.12f*strand+.32f*hair+.13f*(old.r-.3f);
                            Color brown=new Color(.27f,.17f,.132f)*value;
                            brown.a=1;colour[index]=Color.Lerp(old,brown,amount);
                            mask[index]=new Color(.02f,1,0,.32f);
                        }
                        else if(p.y>1.025f && p.y<1.312f && side<.29f &&
                            (p.z<.025f || side>.092f) && old.r>old.g*.85f && old.r>.24f)
                        {
                            float thread=.89f+.16f*Mathf.PerlinNoise(x*.37f,y*.37f);
                            colour[index]=new Color(.086f*thread,.385f*thread,.38f*thread);
                            mask[index]=new Color(0,1,0,.28f);
                        }
                    }
                }
                for(int n=reader.ReadInt32();n>0;n--){reader.ReadString();Skip(16*reader.ReadInt32());}
            }
        }
    }
}
