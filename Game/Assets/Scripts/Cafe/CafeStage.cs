using System.Collections.Generic;
using UnityEngine;
using Actor=SheruBhai.CafeCast.Actor;

namespace SheruBhai
{
    public sealed partial class Cafe
    {
        readonly List<Object> owned=new List<Object>();
        Actor[] guests;
        Seat[] reserved;
        Transform snack,panBase;
        Transform morsel,phone,steam,flame;
        Light keyLight;
        Material brass,onyx,glass,crust;
        float tipStart,mealStart,nextClick,gripError;
        int guestLine,lastNews=-2;
        Vector3 guestAim;
        AudioSource room,score,fx;
        string audioPhase;
        int quality;
        internal float GripError=>bite>.25f && bite<.8f?gripError:-1;
        internal float TrayHeight=>tray && served?tray.transform.position.y-table.y:-1;
        Material Finish(Color colour,float metal=0,float gloss=.33f)
        {
            var m=new Material(lit);
            m.SetColor("_BaseColor",colour);
            m.SetFloat("_Metallic",metal);m.SetFloat("_Smoothness",gloss);
            owned.Add(m);return m;
        }
        Transform Part(string label,Transform parent,PrimitiveType shape,Material m,Vector3 size,Vector3 offset)
        {
            var obj=GameObject.CreatePrimitive(shape);
            obj.layer=2;obj.name=label;
            var col=obj.GetComponent<Collider>();col.enabled=false;Destroy(col);
            obj.GetComponent<Renderer>().sharedMaterial=m;
            var tr=obj.transform;tr.SetParent(parent,false);tr.localScale=size;tr.localPosition=offset;
            return tr;
        }
        Transform Phone(Transform parent)
        {
            var item=CafeCast.Node("Handset",parent);
            Part("Frame",item,PrimitiveType.Cube,brass,new Vector3(.082f,.012f,.163f),Vector3.zero);
            Part("Bezel",item,PrimitiveType.Cube,onyx,new Vector3(.081f,.002f,.162f),Vector3.up*.007f);
            Part("Display",item,PrimitiveType.Cube,glass,new Vector3(.073f,.001f,.15f),Vector3.up*.0086f);
            Part("Pay",item,PrimitiveType.Cylinder,brass,new Vector3(.037f,.0008f,.037f),new Vector3(0,.0096f,-.033f));
            for(int i=0;i<3;i++)Part("Details",item,PrimitiveType.Cube,brass,new Vector3(.056f-i*.009f,.001f,.004f),new Vector3(0,.0098f,.048f-.011f*i));
            return item;
        }
        void DressRoom()
        {
            quality=QualitySettings.GetQualityLevel();
            brass=Finish(new Color(.98f,.67f,.27f),.61f,.68f);
            onyx=Finish(new Color(.02f,.027f,.03f),.16f,.61f);
            glass=Finish(new Color(.03f,.54f,.48f),.08f,.44f);
            glass.EnableKeyword("_EMISSION");glass.SetColor("_EmissionColor",new Color(.02f,.27f,.19f));
            crust=Finish(new Color(.97f,.51f,.09f));
            device=Phone(cafeRoot);device.gameObject.SetActive(false);
            morsel=Part("Bite",cafeRoot,PrimitiveType.Sphere,crust,new Vector3(.055f,.037f,.048f),Vector3.zero);
            morsel.gameObject.SetActive(false);
            var marble=Finish(Color.white,0,.70f);
            int size=256;
            var slab=new Texture2D(size,size,TextureFormat.RGB24,true);
            owned.Add(slab);
            for(int y=0;y<size;y++)for(int x=0;x<size;x++)
            {
                float p=x*.027f,q=y*.025f;
                float curl=Mathf.PerlinNoise(p,q)+.23f*Mathf.PerlinNoise(p*3,q*4);
                float vein=Mathf.Pow(Mathf.Abs(Mathf.Cos(p*.9f+q*1.2f+curl*4)),26);
                slab.SetPixel(x,y,Color.Lerp(new Color(.98f,.94f,.84f),new Color(.78f,.62f,.41f),vein*.5f+.13f*curl));
            }
            slab.Apply(true,true);marble.SetTexture("_BaseMap",slab);
            var centres=new List<Vector3>();
            foreach(var chair in Resting.Now.seats)
            {
                if(!chair.name.StartsWith("cafe_chair_"))continue;
                var centre=chair.Ground+chair.Forward*.78f;
                centre.y=chair.floor+.75f;
                if(centres.Exists(x=>(centre-x).sqrMagnitude<.25f))continue;
                centres.Add(centre);
                Part("Carrara",cafeRoot,PrimitiveType.Cylinder,marble,new Vector3(.844f,.005f,.844f),Vector3.zero).position=centre;
                Part("Inlay",cafeRoot,PrimitiveType.Cylinder,brass,new Vector3(.849f,.004f,.849f),Vector3.zero).position=centre-Vector3.up*.008f;
                Debug.Log("CAFE4 table "+chair.name+" "+centre);
            }
            var seats=Resting.Now.seats.FindAll(x=>x.name.StartsWith("cafe_chair_1_") && !x.Occupied);
            if(seats.Count>=2)
            {
                reserved=new[]{seats[0],seats[1]};
                guests=new[]{cast.Person("news_jackal",cafeRoot,quality==0?2:1),cast.Person("news_bear",cafeRoot,quality==0?2:1)};
                for(int i=0;i<2;i++)
                {
                    var s=reserved[i];s.Occupied=true;
                    guests[i].root.SetPositionAndRotation(s.Ground,s.Facing);
                    Debug.Log("CAFE4 guest "+s.name+" "+s.Ground+" "+s.yaw);
                }
                phone=Phone(cafeRoot);
                var service=reserved[1].Ground+reserved[1].Forward*.66f+Vector3.up*.76f;
                ObjectAt(plates[3],cafeRoot,Vector3.zero).transform.position=service;
                ObjectAt(plates[0],cafeRoot,Vector3.zero).transform.position=service+reserved[1].Facing*Vector3.right*.19f;
                snack=Part("Guest bite",cafeRoot,PrimitiveType.Sphere,crust,new Vector3(.053f,.043f,.05f),Vector3.zero);
            }
            if(quality>0)
            {
                keyLight=CafeCast.Node("Window bounce",cafeRoot).gameObject.AddComponent<Light>();
                keyLight.type=LightType.Point;keyLight.color=new Color(1,.79f,.54f);
                keyLight.range=4.9f;keyLight.intensity=quality>1?2.15f:1.5f;
                if(quality>1){keyLight.shadows=LightShadows.Soft;keyLight.shadowStrength=.39f;}
                steam=Mist("Steam",new Color(1,.945f,.87f,.2f),.035f,.31f,.95f,7,.27f);
                flame=Mist("Hob",new Color(1,.38f,.035f,.86f),.11f,.115f,.29f,58,.64f);
                flame.position=Kitchen+new Vector3(-.56f,.845f,0);
                if(quality>1)Mist("Motes",new Color(1,.85f,.54f,.62f),1.45f,.009f,5,21,.09f).position=Door+new Vector3(.75f,.65f,-2.3f);
            }
            Windows();
            room=Track(true);score=Track(true);fx=Track(false);
        }
        Transform Mist(string label,Color tint,float radius,float size,float life,float rate,float speed)
        {
            var tr=CafeCast.Node(label,cafeRoot);
            tr.rotation=Quaternion.Euler(-90,0,0);
            var ps=tr.gameObject.AddComponent<ParticleSystem>();
            ps.Stop(true,ParticleSystemStopBehavior.StopEmittingAndClear);
            var main=ps.main;main.startColor=tint;main.startSize=size;main.startSpeed=speed;main.startLifetime=life;
            main.maxParticles=128;main.simulationSpace=ParticleSystemSimulationSpace.World;
            var em=ps.emission;em.rateOverTime=rate;
            var sh=ps.shape;sh.shapeType=ParticleSystemShapeType.Cone;sh.angle=14;sh.radius=radius;
            var fade=ps.sizeOverLifetime;fade.enabled=true;fade.size=new ParticleSystem.MinMaxCurve(1,new AnimationCurve(new Keyframe(0,.2f),new Keyframe(.38f,1),new Keyframe(1,0)));
            ps.GetComponent<ParticleSystemRenderer>().sharedMaterial=mistMaterial??=MakeMist();
            ps.Play();return tr;
        }
        Material mistMaterial;
        Material MakeMist()
        {
            var m=new Material(Resources.Load<Shader>("Cafe/Soft"));
            owned.Add(m);return m;
        }
        void Guests()
        {
            if(guests==null)return;
            guestAim=Vector3.zero;
            for(int i=0;i<2;i++)
            {
                var a=guests[i];
                a.PoseAt("ask",Time.time*.61f+i);
                // Flat model-space skeleton. Fold the femurs about the hip pivots
                // and translate the entire shin and foot chains with each knee.
                var drop=Vector3.up*(.56f-a.Bone("Hips").localPosition.y);
                foreach(var b in a.bones)b.localPosition+=drop;
                foreach(var side in sides)
                {
                    var hip=a.Bone(side+"UpperLeg");var knee=a.Bone(side+"LowerLeg");
                    var bent=Quaternion.FromToRotation(knee.localPosition-hip.localPosition,new Vector3(0,-.09f,1));
                    var offset=hip.localPosition+bent*(knee.localPosition-hip.localPosition)-knee.localPosition;
                    hip.localRotation=bent*hip.localRotation;
                    knee.localPosition+=offset;
                    a.Bone(side+"Foot").localPosition+=offset;
                    a.Bone(side+"Toes").localPosition+=offset;
                    if(System.Array.IndexOf(a.skin.joints,side+"ToesEnd")>=0)a.Bone(side+"ToesEnd").localPosition+=offset;
                }
                var head=a.Bone("Head");
                var target=(phase=="meal" || i==0)?game.player.transform.position+Vector3.up*1.28f:guests[0].Bone("Head").position;
                var dir=a.root.InverseTransformDirection(target-head.position);
                head.localRotation=Quaternion.Euler(4*Mathf.Sin(Time.time*2+i),Mathf.Clamp(Mathf.Atan2(dir.x,dir.z)*Mathf.Rad2Deg,-31,31),0)*head.localRotation;
                guestAim+=(head.position-Vector3.up*.095f)*.5f;
            }
            var diner=guests[1];
            var biteTime=Mathf.Repeat(Time.time-mealStart+1,4.5f);
            float taste=Ease(.12f,1.38f,biteTime)*(1-Ease(1.79f,2.86f,biteTime));
            if(diner.face.Talking)taste=0;
            var bitePoint=diner.Bone("Head").position+diner.root.forward*.126f;
            var wrist=diner.Bone("RightHand");
            var arm=diner.Bone("RightLowerArm");
            var hinge=arm.position;
            var bend=Quaternion.Slerp(Quaternion.identity,Quaternion.FromToRotation(wrist.position-hinge,bitePoint-hinge),taste);
            foreach(var b in diner.bones)
                if(b==arm || (b.name.StartsWith("Right") && b!=diner.Bone("RightShoulder") && b!=diner.Bone("RightUpperArm") && b.localPosition.y>.38f && !b.name.Contains("Leg")))
                {
                    b.position=hinge+bend*(b.position-hinge);
                    b.rotation=bend*b.rotation;
                }
            snack.position=wrist.position+diner.root.forward*.038f+Vector3.up*.058f;
            var palm=guests[0].Bone("RightHand");
            phone.SetPositionAndRotation(palm.position+guests[0].root.forward*.046f+Vector3.up*.083f,
                Quaternion.LookRotation(Vector3.up,game.player.transform.position-guests[0].root.position));
        }
        static readonly string[] sides={"Left","Right"};
        void Perform()
        {
            if(!cafeRoot.gameObject.activeInHierarchy)return;
            Wind();
            if(phase!="free" || tracking || (game.player.transform.position-Door).sqrMagnitude<130)Guests();
            bool cooking=closeup && speaking!="chef_001";
            if(panBase)
            {
                float s=cooking?Mathf.Sin(Time.time*8):0;
                panBase.position=Kitchen+new Vector3(-.56f+.06f*s,.915f+.04f*Mathf.Max(s,0),0);
                panBase.rotation=Quaternion.Euler(-6.3f*s,-90,0);
            }
            if(keyLight)
            {
                var point=closeup?Kitchen+new Vector3(-.25f,0,0):game.player.transform.position;
                keyLight.transform.position=point+new Vector3(-.1f,1.99f,-.93f);
                keyLight.enabled=phase!="free" || tracking;
                flame.gameObject.SetActive(closeup && speaking!="chef_001");
                bool hot=closeup || served && (dish<2 || dish==4);
                steam.gameObject.SetActive(hot);
                if(hot)steam.position=closeup?Kitchen+new Vector3(-.56f,1,0):dishPlace+Vector3.up*(dish<2?.107f:.052f);
            }
            if(phase=="free")return;
            if(phase=="welcome" || phase=="bill" || phase=="tip" || phase=="menu")sheru.LookAt(host.Bone("Head"));
            else sheru.LookAt(null);
            if(phase=="meal" || phase=="bill" || phase=="menu")
            {
                host.PoseAt("serve_one",1.49f+.085f*Mathf.Sin(Time.time*1.65f),false);
                var head=host.Bone("Head");
                head.localRotation=Quaternion.Euler(8+3*Mathf.Sin(Time.time*2),5*Mathf.Sin(Time.time),0)*head.localRotation;
            }
            if(phase!="tip")return;
            var p=game.player.transform;
            float t=Time.time-tipStart;
            float hold=Ease(.04f,.88f,t)*(1-(paid<0?0:Ease(.06f,.81f,Time.time-paid)));
            device.gameObject.SetActive(hold>.05f);
            if(hold>.05f)
            {
                var here=animator.GetBoneTransform(HumanBodyBones.Chest).position;
                screen=here+p.forward*Mathf.Lerp(.15f,.38f,hold*hold)+Vector3.up*Mathf.Lerp(-.16f,.088f,Ease(0,.73f,hold))-p.right*.07f;
                device.SetPositionAndRotation(screen,p.rotation*Quaternion.Euler(-24,0,0));
                Reach(false,screen-p.right*.079f-p.forward*.032f-Vector3.up*.047f,hold);
                float tap=Ease(.66f,.06f,quiet-Time.time)*(paid<0?1:1-Ease(0,.29f,Time.time-paid));
                Reach(true,screen+p.right*.15f+Vector3.up*(.165f-.086f*tap),hold);
                var left=animator.GetBoneTransform(HumanBodyBones.LeftHand);
                var middle=animator.GetBoneTransform(HumanBodyBones.LeftMiddleProximal);
                if(middle)left.rotation=Quaternion.Slerp(Quaternion.identity,Quaternion.FromToRotation(middle.position-left.position,screen-device.up*.02f-left.position),hold)*left.rotation;
                for(int d=1;d<4;d++)
                {
                    var joint=(HumanBodyBones)((int)HumanBodyBones.RightIndexProximal+3*d);
                    for(int j=0;j<3;j++)
                    {
                        var b=animator.GetBoneTransform(joint+j);
                        if(b)b.localRotation*=Quaternion.Euler((j==1?46:23)*hold,0,0);
                    }
                }
                var finger=animator.GetBoneTransform(HumanBodyBones.RightIndexDistal);
                var wrist=animator.GetBoneTransform(HumanBodyBones.RightHand);
                if(finger)
                {
                    var dot=screen+device.up*Mathf.Lerp(.102f,.028f,tap)-device.forward*.033f;
                    float length=Vector3.Distance(finger.position,wrist.position);
                    Vector3 place=dot+(wrist.position-dot).normalized*length;
                    Reach(true,place,hold);

                    wrist.rotation=Quaternion.Slerp(Quaternion.identity,Quaternion.FromToRotation(finger.position-wrist.position,dot-wrist.position),hold)*wrist.rotation;
                }
            }
            if(paid>=0)
            {
                float beat=Time.time-paid;
                float joy=Mathf.Clamp01((beat-1.58f)/.76f);
                host.root.position=hostMark+Vector3.up*(.195f*4*joy*(1-joy));
                host.PoseAt("skid_stop",Mathf.Min(.79f,beat*.37f),false);
                var head=host.Bone("Head");
                float cheer=Ease(1.36f,1.89f,beat)*(1-Ease(2.28f,3.21f,beat));
                if(cheer>.001f)
                {
                    foreach(string side in sides)
                    {
                        var shoulder=host.Bone(side+"UpperArm");
                        var pivot=shoulder.localPosition;
                        var turn=Quaternion.AngleAxis(cheer*(side=="Left"?94:-94),Vector3.forward);
                        foreach(var joint in host.bones)
                        {
                            if(!joint.name.StartsWith(side) || joint.name.EndsWith("Shoulder") || joint.localPosition.y<.73f)continue;
                            if(joint.name.Contains("Leg"))continue;
                            joint.localPosition=pivot+turn*(joint.localPosition-pivot);
                            joint.localRotation=turn*joint.localRotation;
                        }
                    }
                }
                head.localRotation=Quaternion.Euler(-11*Mathf.Sin(joy*Mathf.PI)+7*Mathf.Sin(beat*4),0,0)*head.localRotation;
            }
        }
        void EndPerformance()
        {
            if(device)device.gameObject.SetActive(false);
            if(morsel)morsel.gameObject.SetActive(false);
            if(paid>=0 && host!=null)host.root.position=hostMark;
            paid=-1;
        }
        void Morsel(float lift,Vector3 edge,Vector3 mouth)
        {
            bool visible=bite>.211f && bite<.565f;
            morsel.gameObject.SetActive(visible);
            if(!visible)return;
            crust.SetColor("_BaseColor",dish==9?new Color(.95f,.86f,.65f):dish==8?new Color(1,.32f,.05f):new Color(.93f,.57f,.18f));
            morsel.position=Vector3.Lerp(edge+Vector3.up*.04f,mouth,lift);
            morsel.localScale=new Vector3(.064f,.04f,.047f)*(1-Ease(.475f,.56f,bite));
        }
        AudioSource Track(bool loop)
        {
            var a=cafeRoot.gameObject.AddComponent<AudioSource>();
            a.playOnAwake=false;a.loop=loop;a.spatialBlend=0;return a;
        }
        static AudioClip Sound(string name)=>Resources.Load<AudioClip>("Cafe/Foley/"+name);
        void Play(string name,float gain)
        {
            if(!fx || !fx.isActiveAndEnabled)return;
            var clip=Sound(name);if(clip)fx.PlayOneShot(clip,gain);
        }
        void Ambience()
        {
            bool visit=InFilm || phase!="free" || tracking;
            if(!visit || !cafeRoot.gameObject.activeInHierarchy)
            {
                if(score.isPlaying)score.Stop();
                if(room.isPlaying)room.Stop();
                audioPhase=null;lastNews=-2;return;
            }
            bool press=InFilm && news.index>=0;
            if(!score.isPlaying){score.clip=Sound("score");score.Play();}
            string bed=press?"crowd":"room";
            if(!room.isPlaying || !room.clip || room.clip.name!=bed){room.clip=Sound(bed);room.Play();}
            float duck=speaking!=""?.42f:1;
            score.volume=Mathf.MoveTowards(score.volume,(phase=="tip"?.37f:.16f)*duck,Time.deltaTime*2);
            room.volume=duck*.095f;
            if(audioPhase!=phase)
            {
                audioPhase=phase;
                if(phase=="welcome")Play("steps",.19f);
                if(phase=="kitchen")Play("steps",.2f);
                if(phase=="tip" && score.clip && score.clip.length>82)score.time=64.2f;
                if(phase=="bill")Play("confirm",.22f);
            }
            if(speaking=="chef_002" && Time.time>nextClick){Play("cook",.28f);nextClick=Time.time+8;}
            if(InFilm && lastNews!=news.index)
            {
                lastNews=news.index;
                if(lastNews==-1)Play("door",.38f);
                if(lastNews==0)Play("drift",.54f);
                if(lastNews>=4 && lastNews%2==0)Play("click",.26f);
            }
        }
        void Undress()
        {
            if(reserved!=null)foreach(var seat in reserved)seat.Occupied=false;
            foreach(var obj in owned)if(obj)Destroy(obj);
        }
    }
}
