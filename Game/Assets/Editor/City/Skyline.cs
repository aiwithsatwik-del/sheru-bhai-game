using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEditor;

namespace SheruBhai.EditorTools
{
    public partial class CityPart
    {
        sealed class Skyline
        {
            readonly List<Vector3> vertices=new List<Vector3>();
            readonly List<int> indices=new List<int>();
            readonly List<Color> colors=new List<Color>();
            readonly List<Vector2> uv=new List<Vector2>();
            readonly List<Vector2> block=new List<Vector2>();
            public void Tier(Plots.Lot lot,float from,float to,float scale,Color tint,bool windows)
            {
                Vector3 p=new Vector3(lot.x,0,lot.z);
                Vector3 up=Vector3.up;
                var a=new Vector3(lot.U.x,0,lot.U.y)*lot.width*scale*.5f;
                var b=new Vector3(lot.V.x,0,lot.V.y)*lot.depth*scale*.5f;
                var corners=new[]{p-a-b,p-a+b,p+a+b,p+a-b};
                void Wall(Vector3 s,Vector3 t,Vector3 u,Vector3 v,bool glass)
                {
                    int k=vertices.Count;
                    vertices.Add(s);vertices.Add(t);vertices.Add(u);vertices.Add(v);
                    for(int j=0;j<4;j++)colors.Add(tint.linear);
                    // UV1 carries the facade family, continuous edge coordinate and a block seed.
                    int style=0;
                    if(glass && lot.height>14)
                    {
                        if(lot.kind=="offices")style=lot.palette%4==3?3:1;
                        if(lot.kind=="towers")style=lot.height>145?2:lot.height>115?3:1+lot.palette%3;
                    }
                    for(int j=0;j<4;j++)block.Add(new Vector2(style*2+(j==1||j==2?1:0),Mathf.Round(lot.x+lot.z*11)));
                    float x=glass?Mathf.Max(1,Mathf.Round(Vector3.Distance(s,t)/3.4f)):0;
                    float y=glass?Mathf.Max(1,Mathf.Round((to-from)/3.35f)):0;
                    uv.Add(Vector2.zero);uv.Add(new Vector2(x,0));uv.Add(new Vector2(x,y));uv.Add(new Vector2(0,y));
                    indices.Add(k);indices.Add(k+1);indices.Add(k+2);
                    indices.Add(k);indices.Add(k+2);indices.Add(k+3);
                }
                for(int i=0;i<4;i++)
                {
                    Vector3 s=corners[i],t=corners[(i+1)%4];
                    Wall(s+up*from,t+up*from,t+up*to,s+up*to,windows);
                }
                Wall(corners[0]+up*to,corners[1]+up*to,corners[2]+up*to,corners[3]+up*to,false);
            }
            public Mesh Finish(string name)
            {
                var mesh=new Mesh{name=name};
                mesh.SetVertices(vertices);mesh.SetTriangles(indices,0);mesh.SetUVs(0,uv);mesh.SetUVs(1,block);mesh.SetColors(colors);
                return mesh;
            }
        }
        static readonly string[] Tints={"EEDBC7","DACFBC","F3E9D0","9BB8BF","B8CEC3","CF9B89","DEA978","8AA3AF"};
        partial void Buildings()
        {
            var timer=System.Diagnostics.Stopwatch.StartNew();
            var plan=Plots.Cut();
            File.WriteAllText(Art("plots.json"),JsonUtility.ToJson(plan));
            var window=new Texture2D(2,2,TextureFormat.RGB24,true);
            window.LoadImage(File.ReadAllBytes(Art("window.png")));
            window.wrapMode=TextureWrapMode.Repeat;
            window=Packed("facades",window);
            const string file=Generated+"facades.mat";
            var wall=AssetDatabase.LoadAssetAtPath<Material>(file);
            if(!wall){wall=new Material(Shader.Find("Sheru/CityRoad"));AssetDatabase.CreateAsset(wall,file);}
            wall.shader=Shader.Find("Sheru/CityRoad");
            wall.SetFloat("_RoadMode",-2);
            wall.EnableKeyword("_DETAIL");wall.SetFloat("_UseDetail",1);
            wall.SetTexture("_DetailMap",window);wall.SetFloat("_Outdoor",1);
            wall.SetTexture("_BumpMap",FinishRoad("tex_concrete").GetTexture("_BumpMap"));
            wall.SetTexture("_MaskMap",FinishRoad("tex_concrete").GetTexture("_MaskMap"));
            wall.SetFloat("_BumpPower",.15f);
            EditorUtility.SetDirty(wall);
            var groups=new Dictionary<Vector2Int,Skyline[]>();
            foreach(var lot in plan.lots)
            {
                int x=Mathf.FloorToInt(lot.x/100),z=Mathf.FloorToInt(lot.z/100);
                var key=new Vector2Int(x,z);
                if(!groups.TryGetValue(key,out var pair))groups.Add(key,pair=new[]{new Skyline(),new Skyline()});
                ColorUtility.TryParseHtmlString("#"+Tints[lot.palette],out var tint);
                if(lot.kind=="offices")tint=Color.Lerp(tint,new Color(.61f,.8f,.91f),.64f);
                if(lot.kind=="towers")tint=Color.Lerp(tint,new Color(1,.9f,.76f),.38f);
                if(lot.kind=="harbour")tint=Color.Lerp(tint,Color.gray,.55f);
                float crown=lot.height>145?.96f:lot.kind=="offices"?.91f:.62f+.045f*(lot.palette%7);
                float ground=lot.kind=="hill"?-.1f:.07f,top=lot.height+lot.y;
                float baseTop=lot.y+Mathf.Min(3.8f,lot.height*.32f),shoulder=top-Mathf.Min(lot.height*(.1f+.02f*lot.palette),13);
                var near=pair[0];var far=pair[1];
                near.Tier(lot,ground,baseTop,1,tint*.84f,true);
                near.Tier(lot,baseTop,baseTop+.21f,1.006f,tint*1.06f,false);
                if(lot.height>24 && lot.palette%3!=0)
                {
                    float line=Mathf.Lerp(baseTop,shoulder,lot.palette%3==1?.45f:.72f);
                    near.Tier(lot,baseTop+.21f,line,1,tint,true);
                    near.Tier(lot,line,line+.65f,1,tint*.57f,false);
                    near.Tier(lot,line+.65f,shoulder,1,tint*.92f,true);
                }
                else near.Tier(lot,baseTop+.21f,shoulder,1,tint,true);
                near.Tier(lot,shoulder,top,crown,tint*.89f,true);
                near.Tier(lot,top,top+.22f,crown+.02f,tint*1.06f,false);
                far.Tier(lot,ground,shoulder,1,tint,true);
                far.Tier(lot,shoulder,top+.22f,crown,tint*.89f,true);
                if(lot.height>=90)
                {
                    var marker=new Color(1,.02f,.01f,0);
                    near.Tier(lot,top+.22f,top+1.16f,.047f,marker,false);
                    far.Tier(lot,top+.22f,top+1.16f,.047f,marker,false);
                }
                var t=Group(Cell(x,z).always,lot.name);
                t.position=new Vector3(lot.x,0,lot.z);
                t.rotation=Quaternion.Euler(0,-lot.angle*Mathf.Rad2Deg,0);
                void Collider(float a,float b,float size)
                {
                    var box=t.gameObject.AddComponent<BoxCollider>();
                    box.center=Vector3.up*((a+b)*.5f);box.size=new Vector3(lot.width*size,b-a,lot.depth*size);
                }
                Collider(ground,shoulder,1);Collider(shoulder,top+.22f,crown);
                float w=lot.width-.6f,d=lot.depth-.6f;
                float factor=Mathf.Min(w/(Mathf.Abs(lot.U.x)*w+Mathf.Abs(lot.U.y)*d),d/(Mathf.Abs(lot.V.x)*w+Mathf.Abs(lot.V.y)*d));
                t.gameObject.AddComponent<SolidBlock>().Box=new Bounds(t.position+Vector3.up*((ground+shoulder)/2),
                    new Vector3(w*factor,shoulder-ground-.6f,d*factor));
            }
            AssetDatabase.StartAssetEditing();
            try
            {
                foreach(var item in groups)
                {
                    var k=item.Key;var c=Cell(k.x,k.y);
                    var close=Surface(c.near,item.Value[0].Finish($"block_{k.x}_{k.y}"),wall,false);
                    close.GetComponent<Renderer>().shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.On;
                    Surface(c.far,item.Value[1].Finish($"sky_{k.x}_{k.y}"),wall,false);
                }
            }
            finally {AssetDatabase.StopAssetEditing();}
            Debug.Log($"CITY buildings {plan.lots.Count} lots {groups.Count} cells {timer.ElapsedMilliseconds} ms editor generation");
        }
    }
}
