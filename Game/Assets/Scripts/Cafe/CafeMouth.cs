using UnityEngine;
namespace SheruBhai
{
    internal sealed class CafeMouth
    {
        readonly SkinnedMeshRenderer skin;
        readonly int jaw=-1, round=-1, bite=-1;
        public CafeMouth(Transform model)
        {
            foreach(var body in model.GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                var m=body.sharedMesh;
                if(!m)continue;
                int Find(string id)
                {
                    for(int i=0;i<m.blendShapeCount;i++)
                        if(m.GetBlendShapeName(i).EndsWith(id))return i;
                    return -1;
                }
                int opening=Find("jaw_open");
                if(opening<0)continue;
                skin=body;jaw=opening;round=Find("mouth_round");bite=Find("mouth_bite");break;
            }
            Debug.Log($"CAFE3 mouth {model.name} jaw {jaw} bite {bite} round {round}");
        }
        static float Ramp(float a,float b,float t)=>Mathf.SmoothStep(0,1,Mathf.InverseLerp(a,b,t));
        void Pose(float open,float purse,float close)
        {
            if(!skin)return;
            if(jaw>=0)skin.SetBlendShapeWeight(jaw,open);
            if(round>=0)skin.SetBlendShapeWeight(round,purse);
            if(bite>=0)skin.SetBlendShapeWeight(bite,close);
        }
        public void Chew(float t,bool sip)
        {
            float take=Ramp(.30f,.46f,t)*(1-Ramp(.51f,.63f,t));
            float chew=Ramp(.55f,.64f,t)*(1-Ramp(.88f,.996f,t));
            float cycle=.5f+.5f*Mathf.Cos((t-.64f)*39);
            if(sip)Pose(24*take,61*take,9*chew);
            else Pose(64*take+chew*(5+24*cycle),10*take,chew*(1-cycle)*33);
        }
        public void Clear()=>Pose(0,0,0);
    }
}
