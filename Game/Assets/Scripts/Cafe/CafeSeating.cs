using System;
using UnityEngine;
namespace SheruBhai
{
    [Serializable]
    public class CafeChair
    {
        public string key;
        public Renderer source,part;
        [NonSerialized] public Vector3 start;
        public void Show()
        {
            if(part && source && part.enabled!=source.enabled)part.enabled=source.enabled;
        }
    }
    internal sealed class CafeSeating
    {
        readonly Cafe c;
        readonly Animator animator;
        readonly Transform hips,spine,chest;
        Seat seat;
        float time,settle,pull;
        bool sat,leaving;
        public CafeSeating(Cafe cafe,Animator rig)
        {
            c=cafe;animator=rig;
            hips=Bone(HumanBodyBones.Hips);spine=Bone(HumanBodyBones.Spine);chest=Bone(HumanBodyBones.Chest);
            foreach(var ch in c.chairs)ch.start=ch.part.transform.position;
        }
        Transform Bone(HumanBodyBones id)=>animator.GetBoneTransform(id);
        static float Ease(float a,float b,float t)=>Mathf.SmoothStep(0,1,Mathf.InverseLerp(a,b,t));
        public void Pose()
        {
            foreach(var ch in c.chairs)ch.Show();
            var rest=Resting.Now;
            if(!rest || !animator || !hips)return;
            if(seat==null)
            {
                if(!rest.Busy)return;
                foreach(var candidate in rest.seats)
                    if(candidate.Occupied && candidate.building=="cafe" &&
                        (candidate.name.StartsWith("cafe_chair_") || candidate.name.StartsWith("cafe_booth_") ||
                         candidate.name.StartsWith("cafe_reading_") || candidate.name.StartsWith("cafe_bench_")) &&
                        Vector3.Distance(candidate.Ground,c.game.player.transform.position)<2.1f)
                    {seat=candidate;break;}
                if(seat==null)return;
                time=settle=pull=0;sat=leaving=false;
                Debug.Log("CAFE3 seating "+seat.name);
            }
            float dt=Time.deltaTime;time+=dt;
            if(rest.At==seat){sat=true;settle+=dt;}
            else if(sat && !leaving){leaving=true;time=0;}
            bool chair=seat.name.StartsWith("cafe_chair_");
            var forward=seat.Forward;var side=seat.Facing*Vector3.right;
            float support=Ease(.97f,.66f,hips.position.y-seat.floor);
            var leanAxis=c.game.player.transform.right;
            float bend=0;
            if(chair)
            {
                float slide=leaving?Ease(.04f,.53f,time)*(1-Ease(1.97f,2.49f,time)):
                    Ease(.23f,.62f,time)*(1-Ease(1.98f,2.66f,time));
                pull=seat.Occupied?slide:Mathf.MoveTowards(pull,0,dt*2.5f);
                var offset=-forward*(pull*.17f);
                foreach(var ch in c.chairs)
                    if(ch.key==seat.name) ch.part.transform.position=ch.start+offset;
                float touch=leaving?Ease(1.61f,1.96f,time)*(1-Ease(2.28f,2.62f,time)):
                    Ease(.02f,.24f,time)*(1-Ease(.52f,.81f,time));
                if(touch>0)
                {
                    var handle=seat.at+offset-forward*.19f+Vector3.up*.32f;
                    var right=(Bone(HumanBodyBones.RightUpperArm).position-handle).sqrMagnitude <
                        (Bone(HumanBodyBones.LeftUpperArm).position-handle).sqrMagnitude;
                    c.Reach(right,handle+Vector3.up*.075f,touch);
                }
                bend=touch*10+pull*support*7;
                hips.position+=offset*support*.78f;
            }
            else
            {
                // Weight settles into the upholstered seat, with the forearm braced for rising.
                float restBack=Ease(.04f,.94f,settle)*(1-(leaving?Ease(0,.37f,time):0));
                float brace=leaving?Ease(.04f,.36f,time)*(1-Ease(.91f,1.62f,time)):support*(1-restBack);
                float rock=sat&&!leaving?Mathf.Sin(settle*5.4f)*Mathf.Exp(-settle*3.4f):0;
                hips.position+=support*(-forward*(.042f*restBack)+Vector3.down*(.019f+.014f*rock));
                bend=support*(brace*13-restBack*8+rock*5);
                if(brace>.001f)c.Reach(true,seat.at+side*.29f+forward*.12f+Vector3.up*.12f,brace*.72f);
            }
            spine.rotation=Quaternion.AngleAxis(bend*.66f,leanAxis)*spine.rotation;
            if(chest)chest.rotation=Quaternion.AngleAxis(bend*.34f,leanAxis)*chest.rotation;
            if(!seat.Occupied && pull<=.001f)seat=null;
        }
    }
}
