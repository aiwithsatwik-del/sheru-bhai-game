using System.Collections.Generic;
using UnityEngine;
namespace SheruBhai
{
    // Shared detail meshes keep the light strips and the sliding steps to one draw each.
    internal sealed class VanTrim
    {
        readonly List<Object> assets=new List<Object>();
        readonly Mesh step,lamps,signals,brake;
        readonly Material anodised,led,amber,red;
        readonly Transform[] steps=new Transform[3],indicators=new Transform[3],stops=new Transform[3];
        readonly Light[] cabins=new Light[3];
        public VanTrim(Shader shader)
        {
            var source=GameObject.CreatePrimitive(PrimitiveType.Cube);
            source.SetActive(false);
            var cube=source.GetComponent<MeshFilter>().sharedMesh;
            var list=new List<CombineInstance>();
            void Rail(float x,float y,float z,float w,float h,float d)
            {
                list.Add(new CombineInstance{mesh=cube,transform=Matrix4x4.TRS(new Vector3(x,y,z),
                    Quaternion.identity,new Vector3(w,h,d))});
            }
            Mesh Join()
            {
                var m=new Mesh();m.CombineMeshes(list.ToArray());assets.Add(m);list.Clear();return m;
            }
            Material Paint(Color color,float glow)
            {
                var m=new Material(shader);
                m.SetColor("_BaseColor",color);
                m.SetFloat("_Smoothness",.54f);
                if(glow>0){m.EnableKeyword("_EMISSION");m.SetColor("_EmissionColor",glow*color);}
                else m.SetFloat("_Metallic",.73f);
                assets.Add(m);return m;
            }
            anodised=Paint(new Color(.24f,.27f,.31f),0);
            led=Paint(new Color(.86f,.93f,1),1.65f);
            amber=Paint(new Color(1,.38f,.025f),2);
            red=Paint(new Color(.91f,.048f,.008f),1.8f);
            Rail(0,0,0,.33f,.044f,1.24f);
            for(int j=-7;j<=7;j++)Rail(0,.025f,j*.078f,.31f,.012f,.021f);
            step=Join();
            foreach(int s in new[]{-1,1})
            {
                Rail(.71f*s,1.116f,2.59f,.39f,.027f,.025f);
                Rail(.895f*s,1.044f,2.59f,.026f,.15f,.024f);
                Rail(.78f*s,.819f,2.619f,.132f,.025f,.014f);
                Rail(.88f*s,2.01f,-2.575f,.045f,.095f,.023f);
            }
            Rail(.88f,2.039f,-.4f,.047f,.033f,1.48f);
            lamps=Join();
            foreach(int s in new[]{-1,1})
            {
                Rail(.71f*s,.89f,2.598f,.42f,.032f,.024f);
                Rail(.89f*s,1.152f,-2.58f,.114f,.105f,.028f);
                for(int j=0;j<3;j++)Rail(.999f*s,2.309f,.84f-.59f*j,.047f,.048f,.13f);
            }
            signals=Join();
            foreach(int s in new[]{-1,1})
                for(int j=0;j<4;j++)Rail(.89f*s,.643f+j*.116f,-2.58f,.105f,.078f,.036f);
            Rail(0,2.143f,-2.56f,.62f,.04f,.025f);
            brake=Join();
            Object.Destroy(source);
        }
        public void Attach(int i,Transform chassis)
        {
            Transform Part(string name,Mesh mesh,Material surface)
            {
                var tr=CafeCast.Node(name,chassis);
                tr.gameObject.AddComponent<MeshFilter>().sharedMesh=mesh;
                tr.gameObject.AddComponent<MeshRenderer>().sharedMaterial=surface;
                return tr;
            }
            steps[i]=Part("Retractable step",step,anodised);
            indicators[i]=Part("Hazard indicators",signals,amber);
            stops[i]=Part("Brake lights",brake,red);
            Part("Running lights",lamps,led);
            var lamp=cabins[i]=CafeCast.Node("Door light",chassis).gameObject.AddComponent<Light>();
            lamp.transform.localPosition=new Vector3(1.46f,1.97f,-.35f);
            lamp.type=LightType.Point;lamp.range=2.65f;lamp.color=new Color(1,.85f,.66f);
            lamp.shadows=LightShadows.None;
        }
        public void Update(int i,float opening,float time,float stop)
        {
            steps[i].localPosition=new Vector3(.79f+.43f*opening,.242f,-.41f);
            indicators[i].gameObject.SetActive(time>stop-.92f && time<7.7f && Mathf.Repeat(time+.18f*i,.72f)<.35f);
            stops[i].gameObject.SetActive(time>stop-1.53f && time<stop+.42f);
            cabins[i].intensity=opening*3.1f;
        }
        public void Dispose(){foreach(var a in assets) Object.Destroy(a);}
    }
}
