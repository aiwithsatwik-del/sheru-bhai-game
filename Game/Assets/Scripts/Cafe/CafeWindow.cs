using UnityEngine;
using System.Collections.Generic;

namespace SheruBhai
{
    public sealed partial class Cafe
    {
        readonly List<Transform> fabrics=new List<Transform>();
        Transform contact,tableShade;
        Mesh Grid(string name,int across,int tall,System.Func<int,int,Vector3> point)
        {
            var mesh=new Mesh{name=name};owned.Add(mesh);
            var verts=new List<Vector3>();var uv=new List<Vector2>();var tris=new List<int>();
            for(int j=0;j<=tall;j++)for(int i=0;i<=across;i++)
            {
                int k=verts.Count;
                verts.Add(point(i,j));uv.Add(new Vector2(i/(float)across,j/(float)tall));
                if(i==0 || j==0)continue;
                int a=k-across-2;
                tris.Add(a);tris.Add(k-1);tris.Add(k);
                tris.Add(k);tris.Add(a+1);tris.Add(a);
            }
            mesh.SetVertices(verts);mesh.SetUVs(0,uv);mesh.SetTriangles(tris,0);
            mesh.RecalculateNormals();mesh.RecalculateBounds();
            return mesh;
        }
        Transform Detail(Mesh mesh,Material mat,Vector3 origin)
        {
            var tr=CafeCast.Node(mesh.name,cafeRoot);tr.position=origin;
            tr.gameObject.AddComponent<MeshFilter>().sharedMesh=mesh;
            var renderer=tr.gameObject.AddComponent<MeshRenderer>();renderer.sharedMaterial=mat;
            renderer.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
            return tr;
        }
        void Windows()
        {
            if(quality==0)return;
            var floor=Grid("Contact",1,1,(x,z)=>new Vector3(x-.5f,0,z-.5f));
            floor.colors=new[]{Color.black,Color.black,Color.black,Color.black};
            contact=Detail(floor,mistMaterial,Vector3.zero);
            contact.localScale=new Vector3(.63f,1,.38f);
            tableShade=Detail(floor,mistMaterial,Vector3.zero);
            tableShade.localScale=new Vector3(.76f,1,.76f);
            var linen=Finish(new Color(.94f,.72f,.49f));
            linen.SetFloat("_Cull",0);
            var curtain=Grid("Gathered linen",36,9,(i,j)=>{
                float t=j/9f;
                float w=.26f-.09f*Mathf.Sin(t*3.7f);
                return new Vector3((i/36f-.5f)*w,-1.29f*t,.039f*Mathf.Cos(i*.74f+t*.66f));
            });
            var green=Finish(new Color(.047f,.32f,.18f));
            green.SetFloat("_Cull",0);
            var leaf=Grid("Palm",2,8,(i,j)=>{
                float t=j/8f;
                return new Vector3((i-1)*.072f*Mathf.Sin(t*Mathf.PI),t*.61f-.26f*t*t,.37f*t*t+(i==1?.017f:0));
            });
            foreach(float x in new float[]{-119.9f,-121.95f,-115.1f,-113f})
                foreach(int side in new[]{-1,1})
                    fabrics.Add(Detail(curtain,linen,new Vector3(x+side*.66f,2.43f,65.54f)));
            if(quality<2)return;
            var clay=Finish(new Color(.67f,.28f,.13f));
            foreach(float x in new[]{-118.94f,-116.06f})
            {
                var root=new Vector3(x,.307f,65.33f);
                Part("Planter",cafeRoot,PrimitiveType.Cylinder,clay,new Vector3(.31f,.185f,.31f),Vector3.zero).position=root+Vector3.up*.185f;
                for(int i=0;i<7;i++)
                {
                    var stem=Detail(leaf,green,root+Vector3.up*.361f);
                    stem.localScale=Vector3.one*(1+.23f*Mathf.Sin(i*13));
                    fabrics.Add(stem);
                }
            }
        }
        void Wind()
        {
            if(!contact)return;
            contact.position=host.root.position+Vector3.up*.009f;
            tableShade.gameObject.SetActive(served);
            if(served)tableShade.position=table+Vector3.up*.001f;
            float t=Time.time*1.56f;
            for(int i=0;i<fabrics.Count;i++)
            {
                float sway=Mathf.Sin(t+i*.81f)+.37f*Mathf.Sin(2.7f*t+i*.2f);
                fabrics[i].localRotation=i<8?Quaternion.Euler(3+sway*2.5f,0,sway):Quaternion.Euler(-11+4*sway,i*137.5f,0);
            }
        }
    }
}
