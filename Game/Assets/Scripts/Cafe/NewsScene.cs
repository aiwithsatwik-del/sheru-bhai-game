using System;
using UnityEngine;
using UnityEngine.UIElements;
using Actor=SheruBhai.CafeCast.Actor;
namespace SheruBhai
{
    internal sealed class NewsScene
    {
        [Serializable] public class Plan
        {
            public Vector3[] vans;
            public float[] yaws,stop;
            public Shot[] shots;
        }
        [Serializable] public class Shot
        {
            public float duration,lens;
            public Vector3 at,aim;
            public string line;
            public int speaker;
        }
        static readonly Vector3 Origin=new Vector3(-117.5f,0,66);
        static readonly string[] Cast={"reporter","bear","tigress","camera","leopard","camera","jackal","bear","jackal"};
        static readonly Vector3[] Marks={
            new Vector3(-1.33f,0,7.65f),new Vector3(.12f,0,8.04f),new Vector3(1.42f,0,7.64f),
            new Vector3(-2.58f,0,7.75f),new Vector3(-.74f,0,9.23f),new Vector3(2.81f,0,7.98f),
            new Vector3(-2.2f,0,9.56f),new Vector3(1.3f,0,9.55f),new Vector3(2.88f,0,9.39f)};
        // Stage each trio behind its sliding door, spacing departures by one stride.
        static readonly float[] Depart={5.14f,5.53f,5.28f,4.53f,6.16f,5.91f,5.77f,6.79f,6.54f};
        readonly Plan plan;
        readonly Cafe c;
        readonly Player player;
        readonly Actor[] crew=new Actor[9];
        readonly Transform[] equipment=new Transform[9];
        readonly string[] channels={"Coast Live","City Desk","Morning News"};
        internal int index;
        internal bool Active {get;private set;}
        internal NewsVans vans;
        Transform group,press;
        Renderer ramp;
        bool rampVisible;
        CutCamera camera;
        Pose chefStart;
        bool control,combat,body;
        CharacterController capsule;
        StyleEnum<DisplayStyle> display;
        float elapsed,clock,duration;
        public NewsScene(Cafe cafe)
        {
            c=cafe;player=c.game.player;
            plan=JsonUtility.FromJson<Plan>(Resources.Load<TextAsset>("Cafe/news").text);
        }
        static Pose Remember(Transform t) => new Pose(t.position,t.rotation);
        CafeExit exit;
        internal void Begin(CafeGrid route=null)
        {
            if(Active) return;
            c.StopReturn();
            // The stunt ramp shares the vans' stopping point on the beach road.
            ramp=GameObject.Find("Ramps")?.GetComponent<Renderer>();
            if(ramp){rampVisible=ramp.enabled;ramp.enabled=false;}
            group=CafeCast.Node("Coast News",c.transform);
            group.position=Origin;
            press=CafeCast.Node("Press line",group);
            // A soft key from the cafe side keeps backlit faces readable.
            var fill=CafeCast.Node("Press fill",group).gameObject.AddComponent<Light>();
            fill.transform.localPosition=new Vector3(-.18f,3.02f,5.86f);
            fill.transform.localRotation=Quaternion.Euler(29,0,0);
            fill.type=LightType.Spot;fill.spotAngle=122;fill.innerSpotAngle=90;
            fill.range=6.3f;fill.intensity=13;fill.color=new Color(1f,.91f,.81f);
            fill.shadows=LightShadows.None;
            vans=new NewsVans(c.cast,group,plan);
            for(int i=0;i<crew.Length;i++)
            {
                var a=crew[i]=c.cast.Person("news_"+Cast[i],press,i<3?0:1);
                a.root.localPosition=Marks[i];
                a.root.localRotation=Quaternion.LookRotation(Vector3.forward*5.53f-Marks[i]);
                if(i==6 || i==8)
                {
                    var light=equipment[i]=c.cast.Prop("equipment",press,"panel_light");
                    light.position=a.root.position+a.root.right*.65f+a.root.forward*.16f;
                    light.rotation=a.root.rotation;
                }
                else equipment[i]=c.cast.Prop("equipment",press,i==7?"sound_pole":i>=3?"shoulder_camera":"interview_mic");
            }
            var stand=c.cast.Prop("equipment",press,"tripod");
            stand.localPosition=new Vector3(3.63f,0,8.86f);
            stand.localRotation=Quaternion.Euler(0,-125,0);
            var reel=c.cast.Prop("equipment",press,"cable_reel");
            reel.localPosition=new Vector3(-3.5f,0,9.31f);
            press.gameObject.SetActive(false);
            chefStart=Remember(c.chef.root);
            camera=new CutCamera(c.game.follow);
            capsule=player.GetComponent<CharacterController>();
            control=player.enabled;combat=player.Fight.enabled;body=capsule.enabled;
            player.enabled=false;player.Fight.enabled=false;capsule.enabled=false;
            display=Hud.Now.Extra.parent.style.display;
            Hud.Now.Extra.parent.style.display=DisplayStyle.None;
            c.menu.Movie(true);
            Active=true;elapsed=0;vans.Drive(0);
            if(route!=null){index=-1;exit=new CafeExit(c,route);}
            else Enter(0);
        }
        void Enter(int n)
        {
            index=n;clock=0;
            Shot s=plan.shots[n];duration=s.duration;
            if(n==3) press.gameObject.SetActive(true);
            if(n==5) player.clips.Play(.15f,"walk","idle");
            if(n==12)
            {
                c.host.root.SetPositionAndRotation(Cafe.Door+new Vector3(-.5f,0,1.1f),Quaternion.identity);
                c.chef.root.SetPositionAndRotation(Cafe.Door+new Vector3(.62f,0,.9f),Quaternion.Euler(0,-15,0));
            }
            if(!string.IsNullOrEmpty(s.line))
            {
                int i=s.speaker;
                float seconds=c.Say(s.line,i>=0?crew[i].face:i==-2?c.host.face:c.sheru,i>=0?channels[i]:null);
                duration=Mathf.Max(duration,seconds+.18f);
            }
            PoseCast();
        }
        internal void Tick()
        {
            if(player.PhoneOut || player.Vehicle!=null){End(false);return;}
            if(Time.timeScale==0) return;
            if(UnityEngine.InputSystem.Keyboard.current?.spaceKey.wasPressedThisFrame==true){End();return;}
            if(exit!=null)
            {
                if(!exit.Tick())return;
                exit=null;Enter(0);return;
            }
            elapsed+=Time.deltaTime;clock+=Time.deltaTime;
            if(clock>=duration)
            {
                if(index+1==plan.shots.Length){End();return;}
                Enter(index+1);
            }
            if(elapsed<8) vans.Drive(elapsed);
            PoseCast();
        }
        void PoseCast()
        {
            float stride=index<5?0:index==5?Mathf.Min(2.08f,clock*1.5f):2.08f;
            player.transform.position=Origin+new Vector3(0,.035f,3.45f+stride);
            if(index!=5 || stride>=2.08f) player.clips.Play(.18f,"idle","breathing");
            int ask=index>=6 && index<=11?(index-6)/2:index==13||index==14?0:-1;
            Quaternion face=ask>=0?Quaternion.LookRotation(Marks[ask]-Vector3.forward*5.53f):Quaternion.identity;
            player.transform.rotation=Quaternion.RotateTowards(player.transform.rotation,face,Time.deltaTime*145);
            if(index==0) player.transform.rotation=Quaternion.identity;
            if(index>=12)
            {
                c.chef.PoseAt("no_way",elapsed%2.4f);
                c.host.PoseAt("serve_one",1.56f+.04f*Mathf.Cos(clock*3),false);
            }
            if(index<3) return;
            for(int i=0;i<crew.Length;i++)
            {
                Actor a=crew[i];var prop=equipment[i];float time=elapsed+i*.51f;
                float travel=elapsed-Depart[i];
                int van=i%3;
                Vector3 direction=Quaternion.Euler(0,plan.yaws[van],0)*Vector3.right;
                Vector3 portal=plan.vans[van]+Quaternion.Euler(0,plan.yaws[van],0)*new Vector3(1.04f,0,-.41f);
                portal.y=0;
                Vector3 start=portal+direction*.91f;
                var path=Marks[i]-start;
                bool visible=elapsed>=plan.stop[van];
                if(a.root.gameObject.activeSelf!=visible)
                {
                    a.root.gameObject.SetActive(visible);
                    prop.gameObject.SetActive(visible);
                }
                if(!visible)continue;
                float egress=Mathf.Clamp01(travel/.81f);
                float run=Mathf.Max(0,travel-.81f);
                float left=path.magnitude-4.5f*run;
                bool moving=left>0;
                var ground=Vector3.MoveTowards(start,Marks[i],4.5f*run);
                if(egress<1)
                {
                    float step=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.45f,.92f,egress));
                    // The next two riders wait inside either side of the aisle.
                    float wait=1-Mathf.SmoothStep(0,1,Mathf.InverseLerp(-.48f,.16f,travel));
                    float lane=i>=6?-.48f:(i==0 || i==4 || i==5)?.39f:0;
                    ground=portal+direction*(Mathf.Lerp(-.97f,.91f,egress*(.64f+.36f*egress))-.51f*wait)
                        +Vector3.Cross(direction,Vector3.up)*(lane*wait);
                    ground.y=.49f*(1-step)-.042f*Mathf.Sin(step*Mathf.PI);
                }
                a.root.localPosition=ground;
                var facing=Quaternion.LookRotation(Vector3.forward*5.53f-Marks[i]);
                var depart=Quaternion.Slerp(Quaternion.LookRotation(direction),Quaternion.LookRotation(path),
                    Mathf.SmoothStep(0,1,Mathf.InverseLerp(.59f,1,egress)));
                a.root.localRotation=Quaternion.Slerp(depart,facing,
                    Mathf.SmoothStep(0,1,Mathf.InverseLerp(.28f,-.72f,left)));
                if(moving)
                {
                    a.PoseAt("rush",run+egress*.42f);
                    if(egress<1)
                    {
                        // Duck through the header, then straighten up on landing.
                        float duck=1-Mathf.SmoothStep(0,1,Mathf.InverseLerp(.53f,.96f,egress));
                        foreach(var joint in a.bones)
                        {
                            var bone=joint.localPosition;
                            bone.y-=duck*.19f*Mathf.SmoothStep(0,1,Mathf.InverseLerp(.45f,1.7f,bone.y));
                            bone.z+=duck*.085f*Mathf.SmoothStep(0,1,Mathf.InverseLerp(.88f,1.65f,bone.y));
                            joint.localPosition=bone;
                        }
                    }
                }
                if(i>=3 && i<6)
                {
                    if(!moving)a.PoseAt("film",time);
                    prop.position=a.Bone("RightUpperArm").position+a.root.TransformVector(.011f,.079f,.079f);
                    prop.rotation=a.root.rotation*Quaternion.Euler(0,moving?3:-7*Mathf.Sin(time*2*Mathf.PI/3.2f-.68f),0);
                }
                else
                {
                    bool react=index==15 || (index==9 && i>=6);
                    bool fix=index==4 && (i==2 || i==6);
                    if(!moving)a.PoseAt(react?"wow":fix?"hair":"ask",react||fix?clock:ask==i?clock:time*.55f,!react&&!fix);
                    if(i==6 || i==8)
                    {
                        float put=Mathf.SmoothStep(0,1,Mathf.Clamp01(-left/2));
                        prop.localScale=new Vector3(1,Mathf.Lerp(.45f,1,put),1);
                        prop.position=a.root.position+a.root.right*Mathf.Lerp(.38f,.72f,put)
                            +a.root.forward*.13f+Vector3.up*.18f*(1-put);
                        prop.rotation=a.root.rotation*Quaternion.Euler(-9*(1-put),0,0);
                        continue;
                    }
                    if(i==7)
                    {
                        prop.localScale=new Vector3(1,1,Mathf.Lerp(.49f,1,egress));
                        prop.rotation=a.root.rotation*Quaternion.Euler(-41*egress,0,0);
                        prop.position=a.Bone("RightHand").position+prop.forward*.58f;
                        continue;
                    }
                    prop.localScale=Vector3.one*.79f;
                    prop.position=a.Bone("RightHand").position+a.root.forward*.025f;
                    prop.rotation=a.root.rotation*Quaternion.Euler(47,0,0);
                }
            }
        }
        internal void Frame()
        {
            if(exit!=null)exit.Frame(camera);
            else
            {
                var shot=plan.shots[index];
                camera.Frame(shot,Origin,Mathf.Clamp01(clock/duration));
                // Keep the existing line timing. Small accents help the beak read at a distance.
                if(shot.speaker>=0 && !string.IsNullOrEmpty(shot.line) && c.speaking==shot.line)
                {
                    var body=crew[shot.speaker].body;
                    int jaw=body.sharedMesh.GetBlendShapeIndex("jaw_open");
                    if(jaw>=0)
                    {
                        float accent=Mathf.Max(0,Mathf.Sin(clock*23f)*.52f+.48f);
                        float open=body.GetBlendShapeWeight(jaw);
                        if(open>2)body.SetBlendShapeWeight(jaw,Mathf.Min(99,open*1.22f+accent*12));
                    }
                }
            }
        }
        internal void End() => End(true);
        internal void End(bool move)
        {
            if(!Active) return;
            if(ramp) ramp.enabled=rampVisible;
            exit=null;Active=false;c.Quiet();c.menu.Movie(false);
            if(Hud.Now && Hud.Now.Extra?.parent!=null) Hud.Now.Extra.parent.style.display=display;
            if(c && c.host.root) c.BackToCounter();
            if(c.chef.root) c.chef.root.SetPositionAndRotation(chefStart.position,chefStart.rotation);
            if(group) {group.gameObject.SetActive(false);UnityEngine.Object.Destroy(group);}
            vans.Dispose();GameInput.Clear();
            if(player)
            {
                if(move || player.Vehicle==null) capsule.enabled=body;
                player.enabled=control;player.Fight.enabled=combat;
                if(move)
                {
                    player.Teleport(Origin+new Vector3(0,.09f,5.65f),Quaternion.identity);
                    player.clips.Play(.15f,"idle","breathing");
                }
            }
            camera.Restore();
        }
    }
}
