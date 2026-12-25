using UnityEngine;

namespace SheruBhai
{
    // Lens IDs are packed into the second UV channel at bake time. No scripts on a pole.
    public class StreetLights : MonoBehaviour
    {
        [System.Serializable] public struct Approach { public int junction,road,crossing; }
        public Approach[] arms;
        public Vector3[] lamps;
        readonly Light[] closest=new Light[4];
        readonly float[] distances=new float[12];
        readonly Vector4[] pools=new Vector4[12];
        Texture2D status;
        Color32[] colours;
        Transform eye;
        float next;
        void Start()
        {
            eye=Camera.main.transform;
            colours=new Color32[512];
            status=new Texture2D(512,1,TextureFormat.RGBA32,false,true){filterMode=FilterMode.Point,wrapMode=TextureWrapMode.Clamp};
            Shader.SetGlobalTexture("_SignalBank",status);
            for(int i=0;i<4;i++)
            {
                var lamp=closest[i]=new GameObject("Street glow").AddComponent<Light>();
                lamp.type=LightType.Point;
                lamp.range=17;
                lamp.color=new Color(1,.71f,.42f);
                lamp.intensity=5;
                lamp.shadows=LightShadows.None;
                lamp.enabled=false;
            }
        }
        void Update()
        {
            if(!eye)return;
            bool changed=false;
            for(int i=0;i<arms.Length;i++)
            {
                var a=arms[i];
                bool green=CityLights.Green(a.junction,a.road);
                bool amber=CityLights.Yellow(a.junction,a.road);
                bool walk=a.crossing>=0?CityLights.Walk(a.crossing):!green&&!amber;
                var c=new Color32((byte)(!green&&!amber?255:0),(byte)(amber?255:0),(byte)(green?255:0),(byte)(walk?255:0));
                if(c.r==colours[i].r && c.g==colours[i].g && c.b==colours[i].b && c.a==colours[i].a)continue;
                colours[i]=c; changed=true;
            }
            if(changed) { status.SetPixels32(colours);status.Apply(false,false); }
            if(Time.time<next)return;
            next=Time.time+.18f;
            int count=Game.Instance.world.CurrentMood==World.Mood.Night?Mathf.Clamp(QualitySettings.GetQualityLevel()*2,0,4):0;
            Shader.SetGlobalFloat("_CityNight",Game.Instance.world.CurrentMood==World.Mood.Night?1:0);
            int glows=Game.Instance.world.CurrentMood==World.Mood.Night?12:0;
            for(int k=0;k<12;k++){ distances[k]=3600;pools[k]=Vector4.zero; }
            if(glows>0)
            {
                var p=eye.position;
                foreach(var q in lamps)
                {
                    float d=(p-q).sqrMagnitude;
                    if(d>=distances[glows-1])continue;
                    int slot=glows-1;
                    while(slot>0 && d<distances[slot-1])
                    {
                        distances[slot]=distances[slot-1];
                        pools[slot]=pools[slot-1];
                        slot--;
                    }
                    distances[slot]=d;
                    pools[slot]=new Vector4(q.x,q.y,q.z,1);
                }
            }
            Shader.SetGlobalVectorArray("_StreetPools",pools);
            for(int k=0;k<4;k++)
            {
                closest[k].transform.position=pools[k];
                closest[k].enabled=k<count && distances[k]<3600;
            }
        }
        void OnDestroy()
        {
            if(status)Destroy(status);
            foreach(var l in closest)if(l)Destroy(l.gameObject);
        }
    }
}
