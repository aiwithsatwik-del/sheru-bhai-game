using UnityEngine;

namespace SheruBhai
{
    public sealed partial class Cafe
    {
        string previous;
        float kitchenRun,cut,elapsed,originalLens,originalNear;
        bool directing,approach;
        float offerTime;
        Seat near;
        internal bool tracking;
        public float FocusDistance { get; private set; }
        public bool Directed => directing;
        internal string view;
        Vector3 hostMark;
        float paid=-1;
        Transform device;
        Vector3 screen;
        static float Ease(float lo,float hi,float value)=>Mathf.SmoothStep(0,1,Mathf.InverseLerp(lo,hi,value));
        void ReleaseCamera()
        {
            if(!directing)return;
            if(serviceCamera){serviceCamera.fieldOfView=originalLens;serviceCamera.nearClipPlane=originalNear;}
            directing=false;previous=null;view=null;
            if(sheru)sheru.LookAt(null);
        }
        void Direct()
        {
            var rest=Resting.Now;
            if(!serviceCamera || !rest || !animator || !animator.isHuman || !host.root.gameObject.activeInHierarchy)
            { ReleaseCamera();return; }
            var p=game.player.transform;
            var offer=rest.Offer;
            if(offer!=near)
            {
                near=offer;offerTime=Time.time;
                approach=CanOrder(near) && !pending && !game.player.PhoneOut && visits==0;
            }
            bool arriving=phase=="free" && !rest.Busy && CanOrder(offer) &&
                (menu.rendering || (approach && Time.time-offerTime<2.6f && !game.player.PhoneOut));
            bool sitting=phase=="free" && rest.Busy && tracking && Vector3.Distance(Door,p.position)<15;
            if(InFilm || (phase=="free" && !arriving && !sitting) || (phase=="finished" && !rest.Busy))
            { ReleaseCamera();return; }
            if(!directing)
            {
                directing=true;originalLens=serviceCamera.fieldOfView;originalNear=serviceCamera.nearClipPlane;
                serviceCamera.nearClipPlane=.045f;
            }
            var h=host.root;
            var up=Vector3.up;
            var head=animator.GetBoneTransform(HumanBodyBones.Head);
            var hero=head.position+p.forward*.1f;
            var lady=host.Bone("Head").position+h.forward*.064f+up*.045f;
            var f=p.forward;var r=p.right;
            var mid=(hero+lady)*.5f;
            var food=table+up*.09f;
            string label=arriving?"enter":sitting?"sit":phase;
            if(previous!=label){cut=Time.time;previous=label;}
            elapsed=Time.time-cut;
            float t=elapsed;
            var axis=(hero-lady);axis.y=0;axis.Normalize();
            var cross=Vector3.Cross(up,axis);
            var eye=hero+f*1.9f-r*.44f;
            var aim=hero;
            float lens=36;
            view=label;
            if(arriving)
            {
                aim=Vector3.Lerp(offer.Ground,p.position,.76f)+up*1.31f;
                eye=aim+offer.Forward*Mathf.Lerp(2.65f,1.82f,Ease(0,2.8f,t))-offer.Facing*Vector3.right*.78f+up*.16f;
                lens=45;
            }
            else if(sitting || phase=="finished")
            {
                aim=hero-up*.165f;
                eye=aim+new Vector3(1.23f,-.072f,.12f);
                if(t>.98f || phase=="finished")
                    eye=aim+new Vector3(1.19f,-.21f,-1.03f);
                lens=49;
            }
            else if(phase=="menu")
            {
                eye=hero+f*1.43f-r*.62f+up*.07f;
                aim=hero+up*.025f+r*.29f;
                lens=39;
            }
            else if(phase=="kitchen" && closeup)
            {
                var chefHead=chef.Bone("Head").position;
                if(speaking=="chef_001")
                {
                    aim=chefHead-up*.065f;eye=aim+new Vector3(.49f,.02f,1.05f);lens=37;view="chef";
                }
                else
                {
                    aim=Kitchen+new Vector3(-.43f,1.03f,0);
                    eye=aim+new Vector3(.19f,.61f,1.05f);lens=43;view="pan";
                }
            }
            else if(phase=="kitchen" && speaking!="sheru_040" && !served)
            {
                if(!tray && Time.time-kitchenRun>1.57f && speaking!="host_007")
                {
                    aim=chef.Bone("Head").position-up*.23f;
                    eye=aim+new Vector3(-.18f,.12f,1.23f);lens=45;view="stove";
                }
                else if(tray && h.position.x< -122.8f)
                {
                    aim=Kitchen+new Vector3(-.56f,.964f,0);
                    eye=aim+new Vector3(.09f,.83f,.64f);lens=40;view="simmer";
                }
                else if(tray && Vector3.Distance(h.position,waitAt)<1.28f)
                {
                    aim=Vector3.Lerp(food,tray.transform.position,.32f);
                    eye=food+f*.58f-r*.91f+up*.6f;lens=47;view="lay";
                }
                else if(speaking=="host_007")
                {
                    aim=lady-up*.105f;eye=aim+new Vector3(-.82f,.065f,.76f);lens=38;view="call";
                }
                else
                {
                    // A fixed travel axis prevents reversals at path corners.
                    aim=lady-up*.36f;
                    eye=aim+new Vector3(1.42f,.41f,1.23f);
                    lens=53;view=tray?"return":"chase";
                }
            }
            else if(phase=="meal")
            {
                int shot=(10-basket.Count-1)%5;
                if(t>4 && bite<0)shot=((int)(t/3.7f))%5;
                if(shot==0 || shot==3)
                {
                    aim=Vector3.Lerp(food,hero,.55f);
                    eye=aim+f*.8f+r*(shot==0?.91f:-.94f)+up*.13f;lens=44;
                    if(dish<3)eye=aim+f*1.14f-r*.22f+up*.19f;
                    view="taste";
                }
                if(shot==1)
                {
                    aim=food+up*.045f;eye=aim+f*.38f-r*.46f+up*.79f;lens=46;view="spread";
                }
                if(shot==2)
                {
                    aim=hero-up*.10f;eye=aim+f*.89f-r*.34f+up*.06f;lens=37;view="sip";
                }
                if(shot==4)
                {
                    aim=hero-up*.14f;eye=aim+f*1.04f-r*.29f+up*.25f;lens=45;view="portrait";
                }
                if(guests!=null && speaking.StartsWith("guest_"))
                {
                    aim=guestAim;eye=aim+new Vector3(.44f,.15f,1.64f);lens=46;view="guests";
                }
            }
            else if(phase=="tip" && paid<0 && device && device.gameObject.activeSelf && t>1.08f)
            {
                aim=screen+up*.015f;
                eye=aim+up*.52f-f*.18f-r*.24f;lens=36;view="payment";
            }
            else if(phase=="tip" && paid>=0)
            {
                float beat=Time.time-paid;
                aim=lady+up*.019f;
                if(beat>=1.68f)aim=Vector3.Lerp(lady,hostMark+up*1.07f,.66f);
                eye=aim+axis*(beat<1.68f?.74f:1.68f)+cross*(beat<1.68f?.24f:.81f)+up*.065f;
                lens=beat<1.68f?35:53;view=beat<1.68f?"shock":"jump";
                if(beat>4.7f){aim=mid-up*.11f;eye=aim+f*1.88f-r*.27f;lens=48;view="release";}
            }
            else if(phase=="welcome" && t>1.06f && t<2.7f && Vector3.Distance(h.position,waitAt)>.34f)
            {
                aim=lady-up*.29f;
                eye=aim+new Vector3(1.21f,.04f,1.59f);
                lens=44;view="greeting";
            }
            else if((phase=="welcome" && (t<=1.06f || speaking=="")) || speaking=="host_010")
            {
                aim=Vector3.Lerp(hero,food,.47f)+r*.22f;
                eye=aim+f*1.88f-r*.76f+up*.21f;lens=49;view="two";
            }
            else if(speaking.StartsWith("host_"))
            {
                aim=lady-up*.013f;
                eye=hero+axis*.37f+cross*.47f+up*.16f;lens=35;view="shoulder";
                if(speaking=="host_012"){eye=aim+axis*.91f+cross*.25f;lens=39;view="request";}
            }
            else
            {
                aim=hero+up*.018f;eye=lady-axis*.22f+cross*.55f+up*.05f;lens=39;view="reverse";
            }
            if(view=="request" && t>6.85f)
            {
                aim=Vector3.Lerp(hero,lady,.6f);
                eye=aim+f*1.62f-r*.47f; lens=45;
                view="hesitation";
            }
            if(view=="menu" && t>3.3f)
            {
                aim=hero+r*.36f;
                eye=aim+f*1.97f+r*.6f+up*.24f;lens=39;
            }
            float clock=Time.time;
            eye+=Vector3.Cross(up,(aim-eye).normalized)*(.045f*Mathf.Sin(clock*.85f))+up*(.009f*Mathf.Sin(clock*1.39f));
            eye=Vector3.Lerp(eye,aim,.028f+.026f*Mathf.Sin(t*1.04f));
            FocusDistance=Vector3.Distance(eye,aim);
            serviceCamera.fieldOfView=lens;
            serviceCamera.transform.SetPositionAndRotation(eye,Quaternion.LookRotation(aim-eye));
        }
    }
}
