using UnityEngine;
using System.Collections.Generic;

namespace SheruBhai
{
    public sealed partial class Cafe
    {
        // Face.Say supplies the phonemes. Sample the clip in the animation
        // clock as well so offline cameras work without an audio device.
        readonly Dictionary<AudioClip,float[]> levels=new Dictionary<AudioClip,float[]>();
        float[] envelope;
        float firstSound;
        int jaw;
        SkinnedMeshRenderer talker;
        void Sync(Face face,AudioClip clip)
        {
            envelope=null;
            if(!clip || !face || clip.loadState!=AudioDataLoadState.Loaded)return;
            foreach(var skin in face.GetComponentsInChildren<SkinnedMeshRenderer>())
            {
                var mesh=skin.sharedMesh;
                if(!mesh)continue;
                for(int i=0;i<mesh.blendShapeCount;i++)
                {
                    if(!mesh.GetBlendShapeName(i).EndsWith("jaw_open"))continue;
                    jaw=i;talker=skin;firstSound=Time.time;
                    if(levels.TryGetValue(clip,out envelope))return;
                    int step=clip.frequency/60;
                    var samples=new float[step*clip.channels];
                    var data=new float[clip.samples/step+1];
                    for(int j=0;j<data.Length-1;j++)
                    {
                        if(!clip.GetData(samples,j*step))return;
                        float energy=0;
                        foreach(float s in samples)energy+=s*s;
                        float rms=Mathf.Sqrt(energy/samples.Length);
                        data[j]=Mathf.Lerp(j>0?data[j-1]:0,Mathf.Clamp01((rms-.006f)*10),.62f);
                    }
                    levels.Add(clip,data);envelope=data;
                    return;
                }
            }
        }
        void LipSync()
        {
            if(!talker || envelope==null)return;
            int i=Mathf.Clamp(Mathf.RoundToInt((Time.time-firstSound)*60),0,envelope.Length-1);
            var open=talker.GetBlendShapeWeight(jaw);
            talker.SetBlendShapeWeight(jaw,Mathf.Lerp(open*.12f,Mathf.Min(93,open*.64f+45),envelope[i]));
        }
    }
}
