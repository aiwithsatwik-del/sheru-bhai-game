using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using Actor = SheruBhai.CafeCast.Actor;

namespace SheruBhai
{
    [DefaultExecutionOrder(70)]
    public sealed partial class Cafe : MonoBehaviour
    {
        [Serializable] public class Line { public string id,speaker,text,mood; }
        public Game game;
        public List<CafeChair> chairs=new List<CafeChair>();
        CafeSeating seating;
        CafeMouth mouth;
        public Shader lit;
        public Font telugu;
        public Vector3 counter;
        public Texture2D food;
        public List<GameObject> plates=new List<GameObject>(),empty=new List<GameObject>();
        public GameObject[] trays;
        public GameObject pan;
        public List<Texture2D> icons=new List<Texture2D>();
        public List<Line> lines=new List<Line>();
        public static Cafe Now {get;private set;}
        public bool InFilm => news!=null && news.Active;
        internal CafeMenu menu;
        internal CafeCast cast;
        internal Actor host,chef;
        internal NewsScene news;
        internal Face sheru;
        internal string speaking="";
        internal string phase="free";
        internal int visits;
        internal bool pending;
        internal const long Tip=10000000;
        internal static readonly Vector3 Door=new Vector3(-117.5f,.30f,66);
        static readonly Vector3 Kitchen=new Vector3(-126.98f,.30f,58.9f);
        readonly Dictionary<string,Line> book=new Dictionary<string,Line>();
        readonly Queue<int> basket=new Queue<int>();
        Material foodMat;
        Face current;
        Seat seated;
        CafeGrid grid;
        Coroutine order,returnTrip;
        GameObject plate,tray;
        readonly List<GameObject> foodOnTray=new List<GameObject>();
        Vector3 dishPlace;
        internal float delivered;
        float orderTime;
        Camera serviceCamera;

        bool closeup;
        Animator animator;
        Vector3 table,waitAt;
        bool done,eat,served;
        float bite=-1,quiet;
        int dish;
        Transform cafeRoot;
        Hud hud;
        internal string NewsKey => "news";

        IEnumerator Start()
        {
            Now=this;
            while(!Resting.Now || !Hud.Now || Hud.Now.Extra==null) yield return null;
            foreach(var l in lines) book[l.id]=l;
            sheru=game.player.GetComponentInChildren<Face>(true) ?? game.player.model.gameObject.AddComponent<Face>();
            animator=game.player.model.GetComponent<Animator>();
            if(animator && animator.isHuman)seating=new CafeSeating(this,animator);
            mouth=new CafeMouth(game.player.model);
            hud=Hud.Now;
            cast=new CafeCast(lit);
            menu=new CafeMenu(this);
            news=new NewsScene(this);
            menu.select=_=>Play("confirm",.19f);
            menu.confirm=Confirm;menu.cancel=Cancel;menu.skip=news.End;
            hud.Built+=menu.Build;menu.Build(hud.Extra);
            game.player.Moved+=Moved;
            foodMat=new Material(lit);foodMat.SetTexture("_BaseMap",food);
            foodMat.SetFloat("_Smoothness",.28f);
            Debug.Log("CAFE3 Ready "+counter);
        }
        void Wake()
        {
            if(cafeRoot) {if(!cafeRoot.gameObject.activeSelf)cafeRoot.gameObject.SetActive(true);return;}
            cafeRoot=CafeCast.Node("Cafe actors",transform);
            grid=new CafeGrid(game.player);
            host=cast.Person("cafe_host_tripo",cafeRoot);
            chef=cast.Person("cafe_chef_tripo",cafeRoot);
            chef.root.SetPositionAndRotation(Kitchen,Quaternion.Euler(0,-90,0));
            host.root.SetPositionAndRotation(counter,Quaternion.Euler(0,90,0));
            chef.PoseAt("cook_pan",0);
            var skillet=ObjectAt(pan,cafeRoot,Vector3.zero);
            skillet.transform.position=Kitchen+new Vector3(-.56f,.915f,0);
            panBase=skillet.transform;
            skillet.transform.rotation=Quaternion.Euler(0,-90,0);
            DressRoom();
            serviceCamera=game.follow.GetComponent<Camera>();host.PoseAt("serve_one",1.59f,false);
        }
        internal float Say(string id, Face speaker,string title=null)
        {
            Quiet();
            Line l=book[id];current=speaker;speaking=id;
            var clip=Resources.Load<AudioClip>("Voices/"+id) ?? Resources.Load<AudioClip>("Cafe/Voices/"+id);
            float duration=Mathf.Clamp(.9f+l.text.Length*.053f,1.65f,5.8f);
            if(speaker)
            {
                if(Enum.TryParse(l.mood,true,out Mood mood)) speaker.Feel(mood);
                duration=Mathf.Max(duration,speaker.Say(l.text,clip));
            }
            Sync(speaker,clip);
            menu.Caption(title??l.speaker,l.text);
            quiet=Time.time+duration;
            return duration;
        }
        internal void Quiet()
        {
            if(current){current.Quiet();current.Feel(Mood.Calm);}
            envelope=null;current=null;speaking="";
            menu?.Caption("","");
        }
        void Moved()
        {
            if(InFilm) {news.End(false);return;}
            if(seated!=null) {Cancel();seated=null;menu.Reopen(false);}
        }
        static bool CanOrder(Seat s)
        {
            if(s==null||s.building!="cafe") return false;
            string n=s.name;
            return n.StartsWith("cafe_chair_")||n.StartsWith("cafe_booth_")||n.StartsWith("cafe_stool_")||
                   n.StartsWith("cafe_veranda_")||n.StartsWith("cafe_bench_")||n.StartsWith("cafe_reading_");
        }
        void Update()
        {
            if(menu==null || !Resting.Now) return;
            if(speaking!="" && quiet<=Time.time) Quiet();
            menu.Input();
            menu.Animate();
            if(InFilm) {news.Tick();return;}
            var p=game.player;
            Vector3 rel=p.transform.position-Door;
            if(pending && rel.sqrMagnitude>625) pending=false;
            if(rel.sqrMagnitude>38*38 && !seatedBusy)
            {
                if(cafeRoot && cafeRoot.gameObject.activeSelf) cafeRoot.gameObject.SetActive(false);
                return;
            }
            Wake();
            if(!Resting.Now.Busy)tracking=CanOrder(Resting.Now.Offer);
            if(phase=="meal" && guests!=null && speaking=="" && guestLine<2 && Time.time-mealStart>9.7f+guestLine*1.9f)
            {
                Say(guestLine==0?"guest_001":"guest_002",guests[guestLine].face);
                guestLine++;
            }
            var at=Resting.Now.At;
            if(seated!=at)
            {
                if(seated!=null) Cancel();
                seated=at;menu.Reopen(false);
                if(CanOrder(at) && !p.Fight.Dizzy && p.Fight.Target==null && !p.PhoneOut)
                {
                    Resting.Now.OrderActive=true;
                    menu.Reset();
                    phase="welcome";order=StartCoroutine(Welcome());
                }
                else if(at!=null && at.building=="cafe") hud.Toast("Order inside or on the veranda");
            }
            if(phase=="free" || phase=="finished")
            {
                chef.PoseAt("cook_pan",Time.time);
                if(pending && Resting.Now.Busy)
                {
                    // Clear his aisle before he rotates out of the chair.
                    var clear=waitAt+Vector3.left*.78f+Vector3.back*.16f;
                    host.root.position=Vector3.MoveTowards(host.root.position,clear,1.35f*Time.deltaTime);
                    FaceTable();
                }
                if(returnTrip==null)host.PoseAt("serve_one",1.53f+.06f*Mathf.Sin(Time.time*2),false);
                if(phase=="free" && !Resting.Now.Busy && pending && !p.PhoneOut && p.Vehicle==null &&
                   !p.Fight.Dizzy && p.Fight.Target==null && Mathf.Abs(rel.x)<11 && game.Quests.Now==null)
                {
                    pending=false;news.Begin(rel.z<-.30f?grid:null);
                }
            }
            if(seated!=null && (p.PhoneOut || p.Fight.Dizzy || p.Fight.Target!=null) && phase!="free") Cancel();
            if(phase=="meal")
            {
                var key=UnityEngine.InputSystem.Keyboard.current;
                if(key!=null && key.enterKey.wasPressedThisFrame) Eat(false);
            }
        }
        bool seatedBusy => seated!=null && phase!="free";
        void LateUpdate()
        {
            seating?.Pose();
            if(host==null)return;
            Ambience();
            LipSync();
            if(InFilm){ ReleaseCamera(); news.Frame();return; }
            if(animator && animator.isHuman && seated!=null)
            {
                // Tuck the relaxed wrists behind the bevel. Do this before the
                // food/phone solves so the forearms approach from the lap.
                if(seated.name.StartsWith("cafe_chair_"))
                {
                    var forward=seated.Forward;
                    var right=seated.Facing*Vector3.right;
                    for(int i=0;i<2;i++)
                    {
                        var arm=animator.GetBoneTransform(i==0?HumanBodyBones.LeftUpperArm:HumanBodyBones.RightUpperArm);
                        arm.rotation=Quaternion.AngleAxis((i==0?-5:5),forward)*Quaternion.AngleAxis(11,right)*arm.rotation;
                    }
                }
                if(bite>=0)Bite();
            }
            Perform();
            Direct();
        }
        IEnumerator Go(Vector3 to,bool carrying=false)
        {
            var path=grid.Path(host.root.position,to);
            float clock=0;
            int next=0;
            while(next<path.Count)
            {
                float left=(carrying?3.7f:4.5f)*Time.deltaTime;
                var start=host.root.position;
                while(left>0 && next<path.Count)
                {
                    var point=path[next];
                    float distance=Vector3.Distance(host.root.position,point);
                    host.root.position=Vector3.MoveTowards(host.root.position,point,left);
                    if(distance<=left) next++;
                    left-=distance;
                }
                var d=host.root.position-start;d.y=0;
                if(d.sqrMagnitude>.00001f)
                    host.root.rotation=Quaternion.RotateTowards(host.root.rotation,Quaternion.LookRotation(d),Time.deltaTime*620);
                clock+=d.magnitude/4.5f;
                host.PoseAt(carrying?"sprint_tray_one":"sprint",clock);
                if(carrying && tray) tray.transform.position=host.Bone("LeftHand").position+host.root.forward*.08f+Vector3.up*.035f;
                yield return null;
            }
            host.PoseAt("serve_one",1.59f,false);
        }
        void FaceTable()
        {
            Vector3 delta=game.player.transform.position-host.root.position;delta.y=0;
            if(delta.sqrMagnitude>.01f) host.root.rotation=Quaternion.LookRotation(delta);
        }
        Vector3 Table(Transform p)
        {
            var hips=game.follow.Own?.at ?? (p.position-p.forward*.48f);
            var desired=hips+p.forward*.62f;desired.y=seated.floor+.76f;
            float best=float.MaxValue;
            var result=desired;
            for(int side=-6;side<=6;side++) for(int z=2;z<=7;z++)
            {
                var ray=hips+p.forward*(z*.16f)+p.right*(side*.16f);
                ray.y=seated.floor+1.18f;
                if(!Physics.Raycast(ray,Vector3.down,out var hit,.59f,Physics.DefaultRaycastLayers,QueryTriggerInteraction.Ignore) ||
                    hit.normal.y<.96f || hit.transform.IsChildOf(p)) continue;
                float d=(hit.point-desired).sqrMagnitude;
                if(d>=best) continue;
                best=d;result=hit.point+Vector3.up*.007f;
            }
            return result;
        }
        internal void Again()
        {
            if(seated==null || !CanOrder(seated) || order!=null || InFilm) return;
            Cancel();
            Resting.Now.OrderActive=true;
            menu.Reset();menu.Reopen(false);
            phase="welcome";order=StartCoroutine(Welcome());
        }
        IEnumerator Welcome()
        {
            StopReturn();
            var p=game.player.transform;
            paid=-1; table=Table(p);
            waitAt=table+p.right*.82f;
            waitAt.y=seated.floor;
            if(seated.name.StartsWith("cafe_chair_"))
            {
                table=seated.Ground+seated.Forward*.726f;
                table.y=seated.floor+.756f;
            }
            if(visits==0)Say("host_001",host.face);
            yield return Go(waitAt);
            FaceTable();
            for(float t=0;t<.8f;t+=Time.deltaTime){host.PoseAt("skid_stop",t,false);yield return null;}
            yield return new WaitForSeconds(Say(visits==0?"host_003":"host_005",host.face));
            phase="menu";menu.Toggle(true);order=null;
        }
        internal void Confirm()
        {
            if(!menu.Open) return;
            if(menu.Count==0) {hud.Toast("Select a dish");return;}
            if(game.Rupees<menu.Total) {hud.Toast("Not enough rupees");return;}
            basket.Clear();
            for(int i=0;i<10;i++) for(int n=0;n<menu.qty[i];n++) basket.Enqueue(i);
            menu.Toggle(false);
            orderTime=Time.time;phase="kitchen";order=StartCoroutine(Service());
        }
        WaitForSeconds Speak(string key,Face f) => new WaitForSeconds(Say(key,f));
        IEnumerator Service()
        {
            yield return Speak("sheru_040",sheru);
            float off=Time.time+Say("host_006",host.face);
            kitchenRun=Time.time;
            menu.Notice("PREPARING   /   "+menu.Count+" selected");
            yield return Go(new Vector3(-124.1f,.30f,60.6f));
            while(Time.time<off)yield return null;
            host.root.rotation=Quaternion.Euler(0,-95,0);
            yield return Speak("host_007",host.face);

            closeup=true;chef.root.rotation=Quaternion.Euler(0,16,0);
            float length=Say("chef_001",chef.face);
            for(float t=0;t<Mathf.Max(2.4f,length);t+=Time.deltaTime){ chef.PoseAt("no_way",t,false);yield return null; }
            length=Say("chef_002",chef.face);
            for(float t=0;t<Mathf.Max(3.2f,length);t+=Time.deltaTime){ chef.root.rotation=Quaternion.Euler(0,Mathf.SmoothStep(16,-90,t/.65f),0);chef.PoseAt("cook_pan",t);yield return null; }
            closeup=false;
            PrepareTray();
            yield return Go(waitAt,true);
            FaceTable();menu.Notice("");
            for(float t=0;t<1.6f;t+=Time.deltaTime)
            {
                host.PoseAt("serve_one",t,false);
                var hand=host.Bone("LeftHand").position+host.root.forward*.08f+Vector3.up*.035f;
                var pos=Vector3.Lerp(hand,table,Ease(.12f,.98f,t));
                pos.y=Mathf.Max(pos.y,table.y+.095f*(1-Ease(.62f,.98f,t)));
                tray.transform.position=pos;
                yield return null;
            }
            Play("cup",.55f);
            served=true;tray.transform.position=table;delivered=Time.time-orderTime;
            NextDish();
            yield return Speak("host_010",host.face);
            mealStart=Time.time;guestLine=0;
            phase="meal";done=eat=false;
            while(!done)
            {
                menu.Eating(true);menu.Notice(menu.items[dish].name+"    /    "+(basket.Count+1)+" left");
                float end=Time.time+3.2f;
                while(!done && !eat && Time.time<end) yield return null;
                menu.Eating(false);
                if(done) break;
                eat=false;
                Resting.Now.Do("sit_nod",1.5f);
                for(float t=0;t<2.3f;t+=Time.deltaTime){bite=t/2.3f;yield return null;}
                mouth.Clear();bite=-1;EmptyPlate();game.player.Heal(15);
                if(basket.Count==0) break;
                yield return new WaitForSeconds(.26f);
                NextDish();
            }
            phase="bill";menu.Notice("COAST CAFE     /     Rs "+menu.Total);
            yield return Speak("sheru_041",sheru);
            yield return Speak("host_011",host.face);
            Settle();
            if(game.Rupees>=Tip)
            {
                yield return Speak("host_012",host.face);
                phase="tip";tipStart=Time.time;
                yield return Speak("sheru_042",sheru);
                if(game.Rupees>=Tip && game.Pay(Tip,"Coast Cafe: tip")==Tip)
                {
                    paid=Time.time;hostMark=host.root.position;
                    visits++;
                    int count=PlayerPrefs.GetInt(NewsKey,0)+1;
                    PlayerPrefs.SetInt(NewsKey,count);
                    pending=true;                              // the owner wants the reporters after every tip
                    menu.Notice("TIP     /     Rs 1,00,00,000");
                    Play("confirm",.53f);
                    yield return Speak("host_013",host.face);
                    yield return Speak("host_015",host.face);
                }
            }
            menu.Notice(pending?"GET UP    /    Walk outside":"GET UP");
            EndPerformance();
            phase="finished";Resting.Now.OrderActive=false;order=null;menu.Reopen(true);
        }
        void Settle()
        {
            if(!served) return;
            served=false;
            var names=new List<string>();
            for(int i=0;i<menu.qty.Length;i++) if(menu.qty[i]>0)names.Add(menu.items[i].name);
            game.Pay(menu.Total,"Coast Cafe: "+string.Join(", ",names));
        }
        public void Eat(bool finish) { if(phase=="meal"){done=finish;eat=!finish;} }
        GameObject ObjectAt(GameObject prefab,Transform parent,Vector3 at)
        {
            var model=Instantiate(prefab,parent);
            model.transform.localPosition=at;
            foreach(var r in model.GetComponentsInChildren<Renderer>()) r.sharedMaterial=foodMat;
            foreach(var col in model.GetComponentsInChildren<Collider>()) col.enabled=false;
            return model;
        }
        void PrepareTray()
        {
            int n=basket.Count;
            tray=CafeCast.Node("Order",cafeRoot).gameObject;
            tray.transform.SetPositionAndRotation(host.Bone("LeftHand").position,game.player.transform.rotation);
            float width=.5f,depth=.36f,top=0;
            if(n>1)
            {
                var board=ObjectAt(trays[n<=3?0:n<=6?1:2],tray.transform,Vector3.zero);
                var b=board.GetComponentInChildren<MeshFilter>().sharedMesh.bounds;
                var tr=board.GetComponentInChildren<MeshFilter>().transform;
                var axes=tr.TransformVector(b.size);
                axes=tray.transform.InverseTransformVector(axes);
                width=Mathf.Max(.36f,Mathf.Abs(axes.x)*.87f);depth=Mathf.Max(.25f,Mathf.Abs(axes.z)*.87f);
                top=.028f;
            }
            if(n>6 && seated.name.StartsWith("cafe_chair_")) tray.transform.localScale=Vector3.one*.86f;
            int cols=n<=2?n:n<=6?3:4, rows=(n+cols-1)/cols;
            int index=0;
            foreach(int item in basket)
            {
                float x=(index%cols-(Mathf.Min(cols,n-index/cols*cols)-1)*.5f)*width/cols;
                float z=(index/cols-(rows-1)*.5f)*depth/rows;
                var o=ObjectAt(plates[item],tray.transform,new Vector3(x,top,z));
                if(n>1)
                {
                    var r=o.GetComponentInChildren<Renderer>();
                    float size=Mathf.Max(r.bounds.size.x,r.bounds.size.z);
                    if(size>0)o.transform.localScale*=Mathf.Min(1,Mathf.Min(width/cols,depth/rows)*.94f/size);
                }
                foodOnTray.Add(o);
                index++;
            }
        }
        float cupHeight;
        void NextDish()
        {
            dish=basket.Dequeue();
            plate=foodOnTray[0];foodOnTray.RemoveAt(0);dishPlace=plate.transform.position;
            if(dish<3)cupHeight=plate.GetComponentInChildren<Renderer>().bounds.size.y;
        }
        void EmptyPlate()
        {
            var cleared=ObjectAt(empty[dish],tray.transform,tray.transform.InverseTransformPoint(dishPlace));
            cleared.transform.localScale=plate.transform.localScale;
            Destroy(plate);plate=cleared;
        }
        internal void Reach(bool right, Vector3 aim, float blend)
        {
            if(!animator || !animator.isHuman)return;
            var upper=animator.GetBoneTransform(right?HumanBodyBones.RightUpperArm:HumanBodyBones.LeftUpperArm);
            var lower=animator.GetBoneTransform(right?HumanBodyBones.RightLowerArm:HumanBodyBones.LeftLowerArm);
            var hand=animator.GetBoneTransform(right?HumanBodyBones.RightHand:HumanBodyBones.LeftHand);
            var before=upper.rotation;var elbow=lower.localRotation;
            for(int i=0;i<5;i++)
            {
                lower.rotation=Quaternion.FromToRotation(hand.position-lower.position,aim-lower.position)*lower.rotation;
                upper.rotation=Quaternion.FromToRotation(hand.position-upper.position,aim-upper.position)*upper.rotation;
            }
            upper.rotation=Quaternion.Slerp(before,upper.rotation,blend);
            lower.localRotation=Quaternion.Slerp(elbow,lower.localRotation,blend);
        }
        void Bite()
        {
            var upper=animator.GetBoneTransform(HumanBodyBones.RightUpperArm);
            var lower=animator.GetBoneTransform(HumanBodyBones.RightLowerArm);
            var hand=animator.GetBoneTransform(HumanBodyBones.RightHand);
            var head=animator.GetBoneTransform(HumanBodyBones.Head);
            var p=game.player.transform;
            float lift=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.22f,.48f,bite))*(1-Mathf.SmoothStep(0,1,Mathf.InverseLerp(.63f,.85f,bite)));
            float blend=Ease(.015f,.176f,bite)*(1-Ease(.875f,.993f,bite));
            // Aim the lip of the glass at the muzzle, then solve for the wrist.
            bool drink=dish<3;
            this.mouth.Chew(bite,drink);
            // Keep his hips seated. Bring the shoulder over the plate before
            // closing the fingers and straighten while the food comes up.
            Vector3 edge=dishPlace+(drink?Vector3.zero:-p.forward*.04f);
            var spine=animator.GetBoneTransform(HumanBodyBones.Spine);
            float reachDist=Vector3.Dot(edge-upper.position,p.forward);
            float lean=Mathf.Clamp((reachDist-.47f)*102,0,36)*blend*(1-lift);
            if(!drink)lean*=1-Ease(.52f,.76f,bite);
            if(spine)
            {
                var rotation=Quaternion.AngleAxis(lean,p.right);
                spine.rotation=rotation*spine.rotation;
                head.rotation=Quaternion.AngleAxis(-lean*.68f,p.right)*head.rotation;
            }
            float rim=drink?cupHeight:.05f;
            float sip=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.46f,.56f,bite))
                *(1-Mathf.SmoothStep(0,1,Mathf.InverseLerp(.59f,.69f,bite)));
            Vector3 mouth=head.position+p.forward*.237f+Vector3.up*.04f;
            var tilt=Quaternion.AngleAxis(-31*sip,p.right);
            var target=mouth+p.forward*.025f-tilt*Vector3.up*rim;
            var centre=Vector3.Lerp(dishPlace,target,lift)+Vector3.up*(.075f*Mathf.Sin(Mathf.PI*lift));
            if(drink && plate)
                plate.transform.SetPositionAndRotation(centre,tilt*tray.transform.rotation);
            if(!drink)Morsel(lift,edge,mouth);
            var grip=drink?centre+tilt*Vector3.up*(rim*.48f):Vector3.Lerp(edge+Vector3.up*.05f,mouth,lift);
            Vector3 reach=Vector3.Lerp(p.right*.108f+Vector3.up*.061f-p.forward*.041f,
                p.right*.116f-Vector3.up*.049f+p.forward*.014f,lift);
            // Keep the palm on the near wall of the tumbler. A tilted
            // renderer's world-space bounds would make the rim bob.
            if(drink)reach=tilt*(p.right*.109f-p.forward*.066f)+Vector3.up*.027f*(1-lift);
            Vector3 aim=grip+reach;
            float arc=Ease(0,.103f,bite)*(1-Ease(.103f,.245f,bite))
                +Ease(.766f,.865f,bite)*(1-Ease(.865f,1,bite));
            aim+=arc*(Vector3.up*.138f-p.forward*.10f+p.right*.052f);
            aim.y=Mathf.Max(aim.y,table.y+.132f);
            if(!drink)aim-=p.forward*.18f*Ease(.62f,.85f,bite);
            for(int i=0;i<14;i++)
            {
                lower.rotation=Quaternion.Slerp(Quaternion.identity,Quaternion.FromToRotation(hand.position-lower.position,aim-lower.position),blend)*lower.rotation;
                upper.rotation=Quaternion.Slerp(Quaternion.identity,Quaternion.FromToRotation(hand.position-upper.position,aim-upper.position),blend)*upper.rotation;
            }
            gripError=Vector3.Distance(hand.position,aim);
            var knuckle=animator.GetBoneTransform(HumanBodyBones.RightMiddleProximal);
            if(knuckle)
            {
                var contact=grip+p.right*.006f+p.forward*.016f+Vector3.up*(arc*.10f);
                if(drink)contact=grip+tilt*(p.right*.049f+p.forward*.027f)+Vector3.up*(arc*.10f);
                var align=Quaternion.FromToRotation(knuckle.position-hand.position,contact-hand.position);
                hand.rotation=Quaternion.Slerp(Quaternion.identity,align,blend)*hand.rotation;
                float curl=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.13f,.29f,bite))*
                    (1-Mathf.SmoothStep(0,1,Mathf.InverseLerp(.76f,.91f,bite)));
                if(drink)
                {
                    HoldCup(hand,knuckle,tilt*Vector3.up,p.right,tilt*p.forward,curl);
                    return;
                }
                for(int digit=0;digit<4;digit++)
                {
                    var joint=(HumanBodyBones)((int)HumanBodyBones.RightIndexProximal+3*digit);
                    var baseJoint=animator.GetBoneTransform(joint);
                    var bend=animator.GetBoneTransform(joint+1);
                    var tip=animator.GetBoneTransform(joint+2);
                    float gripAngle=30+digit*2;
                    if(baseJoint)baseJoint.localRotation*=Quaternion.Euler(gripAngle*.59f*curl,0,0);
                    if(bend)bend.localRotation*=Quaternion.Euler(gripAngle*curl,0,0);
                    if(tip)tip.localRotation*=Quaternion.Euler(12*curl,0,0);
                }
            }
        }
        // Roll the palm so fingers stack along the glass and curl around
        // the far side. Use bone directions instead of assuming local axes.
        void HoldCup(Transform hand,Transform middle,Vector3 up,Vector3 right,Vector3 forward,float weight)
        {
            var index=animator.GetBoneTransform(HumanBodyBones.RightIndexProximal);
            var little=animator.GetBoneTransform(HumanBodyBones.RightLittleProximal);
            if(!index || !little)return;
            var axis=(middle.position-hand.position).normalized;
            var span=Vector3.ProjectOnPlane(index.position-little.position,axis);
            float roll=Vector3.SignedAngle(span,Vector3.ProjectOnPlane(up,axis),axis);
            hand.rotation=Quaternion.AngleAxis(roll*weight,axis)*hand.rotation;
            void Bend(Transform joint,Transform child,Vector3 target)
            {
                if(!joint || !child)return;
                var turn=Quaternion.FromToRotation(child.position-joint.position,target);
                joint.rotation=Quaternion.Slerp(Quaternion.identity,turn,weight)*joint.rotation;
            }
            for(int digit=0;digit<4;digit++)
            {
                var bone=(HumanBodyBones)((int)HumanBodyBones.RightIndexProximal+3*digit);
                var a=animator.GetBoneTransform(bone);
                var b=animator.GetBoneTransform(bone+1);
                var c=animator.GetBoneTransform(bone+2);
                Bend(a,b,-right+forward*(.58f-.06f*digit));
                Bend(b,c,-right-forward*(.28f+.08f*digit));
                if(c)c.rotation=Quaternion.AngleAxis(-36*weight,up)*c.rotation;
            }
            var thumb=animator.GetBoneTransform(HumanBodyBones.RightThumbProximal);
            var mid=animator.GetBoneTransform(HumanBodyBones.RightThumbIntermediate);
            var end=animator.GetBoneTransform(HumanBodyBones.RightThumbDistal);
            Bend(thumb,mid,-right+up*.62f);
            Bend(mid,end,-right+forward*.16f);
        }
        internal void StopReturn()
        {
            if(returnTrip!=null) StopCoroutine(returnTrip);
            returnTrip=null;
        }
        internal void BackToCounter()
        {
            if(!host.root || !isActiveAndEnabled || returnTrip!=null || pending)return;
            returnTrip=StartCoroutine(ReturnHost());
        }
        IEnumerator ReturnHost()
        {
            // Wait for the cut camera to release before moving out of the frame.
            yield return null;
            if(host.root.position.z>Door.z-.3f)
            {
                Vector3 inside=Door-Vector3.forward*.72f;
                while(Vector3.Distance(host.root.position,inside)>.025f)
                {
                    host.root.rotation=Quaternion.RotateTowards(host.root.rotation,Quaternion.Euler(0,180,0),Time.deltaTime*320);
                    host.root.position=Vector3.MoveTowards(host.root.position,inside,Time.deltaTime*2.25f);
                    host.PoseAt("sprint",Time.time*.5f);
                    yield return null;
                }
            }
            yield return Go(counter);
            host.root.rotation=Quaternion.Euler(0,90,0);
            returnTrip=null;
        }
        internal void Cancel()
        {
            if(order!=null) StopCoroutine(order);
            order=null;Settle();Quiet();if(bite>=0)mouth.Clear();bite=-1;
            menu.Toggle(false);menu.Notice("");menu.Eating(false);
            closeup=false;
            EndPerformance();
            if(tray){if(pending)Destroy(tray,9);else Destroy(tray);tray=null;}
            foodOnTray.Clear();plate=null;
            menu.Reopen(seated!=null && Resting.Now && Resting.Now.At==seated);
            if(Resting.Now) Resting.Now.OrderActive=false;
            if(chef!=null)chef.root.rotation=Quaternion.Euler(0,-90,0);
            if(host!=null && !pending)BackToCounter();
            phase="free";
        }
        void OnApplicationPause(bool on) {if(on && InFilm) news.End();}
        void OnDestroy()
        {
            if(Now==this) Now=null;
            if(game && game.player) game.player.Moved-=Moved;
            if(InFilm) news.End(false);
            if(hud) hud.Built-=menu.Build;
            ReleaseCamera();Undress();menu?.Remove();cast?.Dispose();if(foodMat)Destroy(foodMat);
        }
    }
}
