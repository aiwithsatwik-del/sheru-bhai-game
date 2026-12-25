using UnityEngine;
namespace SheruBhai
{
    internal sealed class NewsVans
    {
        internal const int Count=3;
        readonly Transform[] vans=new Transform[Count];
        readonly Transform[,] parts=new Transform[Count,7];
        readonly Vector3[] shut=new Vector3[Count];
        readonly Vector3[] centres=new Vector3[Count];
        readonly Vector3[] half=new Vector3[Count];
        readonly Quaternion[] rotations=new Quaternion[Count];
        readonly Material[] dyes=new Material[Count];
        readonly Texture2D[] maps=new Texture2D[Count];
        readonly Vector3[] targets;
        readonly float[] angles;
        readonly float[] stop;
        internal float gap=100;
        readonly VanTrim trim;
        readonly TrailRenderer[,] tread=new TrailRenderer[3,2];
        const int Puffs=42;
        readonly Vector3[] puffs=new Vector3[Count*2*Puffs];
        readonly float[] birth=new float[Count*2*Puffs];
        readonly int[,] emitted=new int[Count,2];
        Mesh clouds;
        Vector3[] corners;
        Color[] tint;
        Transform lens;
        void CloudMesh(Transform parent)
        {
            var follow=Object.FindFirstObjectByType<FollowCamera>();if(!follow)return;
            lens=follow.transform;
            clouds=new Mesh{name="Tyre smoke"};
            clouds.MarkDynamic();
            int max=puffs.Length*4;
            corners=new Vector3[max];tint=new Color[max];
            var uv=new Vector2[max];var indices=new int[puffs.Length*6];
            for(int i=0;i<puffs.Length;i++)
            {
                int n=i*4,k=i*6;
                uv[n]=Vector2.zero;uv[n+1]=Vector2.right;uv[n+2]=Vector2.one;uv[n+3]=Vector2.up;
                indices[k]=indices[k+3]=n;indices[k+1]=n+1;indices[k+2]=indices[k+4]=n+2;indices[k+5]=n+3;
            }
            clouds.vertices=corners;clouds.colors=tint;clouds.uv=uv;clouds.triangles=indices;
            var node=CafeCast.Node("Tyre haze",parent);
            node.gameObject.AddComponent<MeshFilter>().sharedMesh=clouds;
            var renderer=node.gameObject.AddComponent<MeshRenderer>();renderer.sharedMaterial=haze;
            renderer.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
        }
        void Smoke(float time)
        {
            if(!clouds || !lens)return;
            // Evaluate drift from the cut clock, including when the van is
            // initially off screen and Unity would pause a particle system.
            for(int i=0;i<puffs.Length;i++)
            {
                float age=(time-birth[i])/2.22f;
                int n=i*4;
                if(birth[i]==0 || age>=1)
                {
                    for(int j=0;j<4;j++)tint[n+j]=Color.clear;
                    continue;
                }
                var centre=puffs[i]+new Vector3(.48f*age,.17f+.88f*age,.35f*Mathf.Sin(i*23)*age);
                float size=.25f+.89f*age;
                var x=lens.right*size;var y=lens.up*size*.9f;
                corners[n]=centre-x-y;corners[n+1]=centre+x-y;
                corners[n+2]=centre+x+y;corners[n+3]=centre-x+y;
                var color=new Color(.87f,.86f,.84f,.46f*(1-age));
                for(int j=0;j<4;j++)tint[n+j]=color;
            }
            clouds.vertices=corners;clouds.colors=tint;clouds.RecalculateBounds();
        }
        readonly Material haze;
        void RearAxle(int van,int side,Transform parent)
        {
            int quality=QualitySettings.GetQualityLevel();
            if(quality<1)return;
            var point=CafeCast.Node("Tyre contact",parent);
            var trail=tread[van,side]=point.gameObject.AddComponent<TrailRenderer>();
            trail.time=14;trail.minVertexDistance=.09f;trail.widthMultiplier=.235f;
            trail.emitting=false;trail.sharedMaterial=haze;
            trail.startColor=new Color(.035f,.029f,.028f,.84f);trail.endColor=new Color(.047f,.04f,.034f,.3f);
            trail.textureMode=LineTextureMode.Stretch;
            trail.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
        }
        public NewsVans(CafeCast cast,Transform group,NewsScene.Plan plan)
        {
            haze=new Material(Resources.Load<Shader>("Cafe/Soft"));
            if(QualitySettings.GetQualityLevel()>1)CloudMesh(group);
            trim=new VanTrim(Shader.Find("Universal Render Pipeline/Lit"));
            targets=plan.vans;angles=plan.yaws;stop=plan.stop;
            var paint=Resources.Load<Texture2D>("Cafe/news_van_basecolor");
            var mask=Resources.Load<Texture2D>("Cafe/news_van_dye").GetPixels32();
            var cols=new[]{new Color32(238,88,29,255),new Color32(14,119,161,255),new Color32(181,36,70,255)};
            for(int i=0;i<Count;i++)
            {
                Transform v=vans[i]=cast.Prop(i==0 || QualitySettings.GetQualityLevel()>0?"van0":"van1",group);
                v.name="Coast News "+(i+1);
                var pixels=paint.GetPixels32();
                for(int j=0;j<pixels.Length;j++)
                    if(mask[j].r>127) pixels[j]=cols[i];
                var tex=maps[i]=new Texture2D(paint.width,paint.height,TextureFormat.RGBA32,true);
                tex.SetPixels32(pixels);tex.Apply(true,true);
                var dy=dyes[i]=new Material(v.GetComponentInChildren<MeshRenderer>().sharedMaterial);
                dy.SetTexture("_BaseMap",tex);
                for(int j=0;j<7;j++)
                {
                    parts[i,j]=v.GetChild(j);
                    parts[i,j].GetComponent<MeshRenderer>().sharedMaterial=dy;
                }
                RearAxle(i,0,group);RearAxle(i,1,group);
                trim.Attach(i,parts[i,0]);
                shut[i]=parts[i,1].localPosition;
            }
        }
        public void Drive(float time)
        {
            for(int i=0;i<Count;i++)
            {
                var v=vans[i];
                float s=i==0?1:-1;
                float t=Mathf.Clamp01(time/stop[i]);
                float remaining=Mathf.Pow(1-t,1.72f);
                float turn=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.29f,.93f,t));
                float yaw=Mathf.Lerp(90*s,angles[i],turn);
                float shift=30*remaining;
                float opening=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.43f,.98f,time-stop[i]));
                trim.Update(i,opening,time,stop[i]);
                float settle=Mathf.Max(0,time-stop[i]);
                float roll=s*(4.4f*Mathf.Sin(Mathf.PI*turn)-2.8f*Mathf.Sin(17*settle)*Mathf.Exp(-4*settle));
                var pos=targets[i]+new Vector3(-s*shift,0,.46f*Mathf.Sin(remaining*Mathf.PI));
                var rot=Quaternion.Euler(0,yaw,0);
                v.SetLocalPositionAndRotation(pos,rot);
                for(int k=2;k<6;k++)
                    parts[i,k].localRotation=Quaternion.Euler(0,k<4?s*22*Mathf.Sin(turn*Mathf.PI):0,0)*
                        Quaternion.AngleAxis((30-shift)*Mathf.Rad2Deg/.38f,Vector3.right);
                for(int j=0;j<2;j++)
                {
                    var mark=tread[i,j];if(!mark)continue;
                    var contact=parts[i,4+j].position;
                    contact.y=v.position.y+.034f;
                    mark.transform.position=contact;
                    bool slideNow=t>.28f && t<.975f;
                    mark.emitting=slideNow;
                    if(!clouds || !slideNow)continue;
                    int count=emitted[i,j];
                    if(count<Puffs && t>.28f+count*.695f/Puffs)
                    {
                        int index=(i*2+j)*Puffs+count;
                        birth[index]=time;
                        puffs[index]=mark.transform.localPosition;
                        emitted[i,j]++;
                    }
                }
                float brake=Mathf.Sin(turn*Mathf.PI);
                float rebound=Mathf.Sin(settle*15)*Mathf.Exp(-4*settle);
                var bank=Quaternion.Euler(2.38f*brake-1.65f*rebound,0,roll);
                var hinge=Vector3.up*.64f;
                var bounce=Vector3.up*(.041f*rebound-.026f*brake);
                parts[i,0].SetLocalPositionAndRotation(bounce+hinge-bank*hinge,bank);
                var slide=shut[i]+new Vector3(.168f*Mathf.SmoothStep(0,1,settle/.20f),0,-1.585f*opening);
                parts[i,1].SetLocalPositionAndRotation(bounce+hinge+bank*(slide-hinge),bank);
                var dish=new Vector3(0,2.416f,.19f);
                parts[i,6].SetLocalPositionAndRotation(bounce+hinge+bank*(dish-hinge),bank*Quaternion.Euler(0,opening*24,0));
                rotations[i]=rot;centres[i]=pos-rot*Vector3.forward*(.2f*opening);
                half[i]=new Vector3(1.39f,0,2.73f+.22f*opening);
                for(int j=0;j<i;j++) gap=Mathf.Min(gap,Clearance(i,j));
            }
            if(time<6.9f)Smoke(time);
        }
        float Radius(int i,Vector3 a)
        {
            Vector3 p=Quaternion.Inverse(rotations[i])*a;
            return Mathf.Abs(p.x)*half[i].x+Mathf.Abs(p.z)*half[i].z;
        }
        float Clearance(int i,int j)
        {
            float result=float.MinValue;
            for(int k=0;k<4;k++)
            {
                Vector3 a=rotations[k<2?i:j]*(k%2==0?Vector3.right:Vector3.forward);
                result=Mathf.Max(result,Mathf.Abs(Vector3.Dot(centres[i]-centres[j],a))-Radius(i,a)-Radius(j,a));
            }
            return result;
        }
        public void Dispose()
        {
            trim.Dispose();Object.Destroy(haze);if(clouds)Object.Destroy(clouds);
            foreach(var mat in dyes) Object.Destroy(mat);
            foreach(var map in maps) Object.Destroy(map);
        }
    }
}
