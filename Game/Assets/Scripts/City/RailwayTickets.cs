using UnityEngine;
using UnityEngine.UIElements;

namespace SheruBhai
{
    public sealed partial class Railway
    {
        VisualElement panel,card;
        Button action,choice,coach,row,pay;
        Label heading,info;
        int requested,stamp;
        bool selecting,tapped;
        FollowCamera.Shot? saved;
        string Stop(int i)=>path.stops[i].name;
        Vector3 Doorway=>StopPoint(Origin,new Vector3(-2.68f,1.12f,(3-Coach)*Step-8.3f));
        bool AtCounter=>active>=0 && (hero.transform.position-Counter(active)).sqrMagnitude<10;

        void CreatePanel()
        {
            if(!Hud.Now)return;
            var root=Hud.Now.GetComponent<UIDocument>().rootVisualElement;
            panel=new VisualElement{pickingMode=PickingMode.Ignore};
            panel.style.position=Position.Absolute;
            panel.style.top=Length.Percent(9);panel.style.left=Length.Percent(29);
            panel.style.width=Length.Percent(42);
            root.Add(panel);
            Button Add(VisualElement parent,System.Action click,bool primary=false)
            {
                var b=new Button(click);
                b.style.height=68;b.style.fontSize=28;
                b.style.unityFontStyleAndWeight=FontStyle.Bold;
                b.style.color=primary?new Color(.04f,.12f,.15f):Color.white;
                b.style.backgroundColor=primary?new Color(1,.73f,.23f):new Color(.05f,.23f,.28f,.97f);
                b.style.borderBottomWidth=b.style.borderTopWidth=b.style.borderLeftWidth=b.style.borderRightWidth=0;
                parent.Add(b);return b;
            }
            action=Add(panel,()=>tapped=true);
            card=new VisualElement();
            card.style.backgroundColor=new Color(.022f,.095f,.13f,.98f);
            card.style.paddingBottom=card.style.paddingTop=card.style.paddingLeft=card.style.paddingRight=18;
            panel.Add(card);
            Label Line(int size)
            {
                var l=new Label();
                l.style.color=Color.white;l.style.fontSize=size;
                l.style.unityTextAlign=TextAnchor.MiddleCenter;
                l.style.height=60;
                card.Add(l);
                return l;
            }
            heading=Line(31);
            choice=Add(card,()=>{
                requested=Service.Next(requested);
                if(requested==active)requested=Service.Next(requested);
                Refresh();
            });
            coach=Add(card,()=>{Coach=Coach%5+1;Refresh();});
            row=Add(card,()=>{Row=(Row+1)%10;Refresh();});
            info=Line(24);
            pay=Add(card,Buy,true);
            Add(card,()=>selecting=false).text="Cancel";
            card.style.display=action.style.display=DisplayStyle.None;
        }
        void Refresh()
        {
            if(!selecting || active<0)return;
            heading.text="COASTAL LINK    /    "+Stop(active);
            choice.text="To     "+Stop(requested)+"     >";
            coach.text="Coach C"+Coach+"     >";
            row.text="Window seat "+(Row+1)+"A     >";
            int fare=Service.Fare(active,requested);
            info.text="Balance Rs "+game.Rupees.ToString("N0");
            pay.text=game.Rupees<fare?"Insufficient balance":"Buy ticket    Rs "+fare;
            pay.SetEnabled(game.Rupees>=fare);
        }
        void Buy()
        {
            if(!selecting || Time.timeScale==0 || Destination>=0 || !AtCounter || requested==active)return;
            int fare=Service.Fare(active,requested);
            if(game.Rupees<fare){Refresh();return;}
            selecting=false;
            if(game.Pay(fare,"Coastal Link to "+Stop(requested))!=fare)return;
            Origin=active;Destination=requested;
            game.Ding();stamp=-1;
        }
        void Seat()
        {
            var car=passenger[Coach];
            hero.transform.SetPositionAndRotation(car.TransformPoint(-.98f,1.11f,-6.87f+Row*1.66f),car.rotation);
            if(game.follow)game.follow.Own=new FollowCamera.Shot{at=hero.transform.position,height=1.06f,distance=2.8f};
        }
        void Tickets()
        {
            if(hero.Rest!=Rest){previousRest=hero.Rest;hero.Rest=Rest;}
            if(panel==null || panel.panel==null)CreatePanel();
            if(panel==null)return;
            bool use=tapped;tapped=false;
            if(Time.timeScale==0 || hero.Vehicle || hero.PhoneOut)
            {
                panel.style.display=DisplayStyle.None;
                return;
            }
            panel.style.display=DisplayStyle.Flex;
            if(selecting && !AtCounter)selecting=false;
            card.style.display=selecting?DisplayStyle.Flex:DisplayStyle.None;
            if(selecting){action.style.display=DisplayStyle.None;return;}
            if(Riding)
            {
                Seat();
                if(Service.Station==Destination && Service.Open)
                {
                    Riding=false;
                    var tr=passenger[Coach];
                    hero.Teleport(tr.TransformPoint(-3.1f,1.14f,-8.3f),tr.rotation*Quaternion.Euler(0,-90,0));
                    if(game.follow)game.follow.Own=saved;
                    hero.clips.Play(.2f,"idle");
                    Destination=Origin=-1;
                    game.Ding();action.style.display=DisplayStyle.None;
                    return;
                }
                action.style.display=DisplayStyle.Flex;
                int seconds=Mathf.CeilToInt(Service.Wait(Destination));
                if(stamp!=seconds)
                {
                    stamp=seconds;
                    action.text=Stop(Destination)+"   "+seconds+" s     /     Skip ride";
                }
                if(use || GameInput.TakeUse())Service.Seek(Service.Arrival(Destination)+2);
                return;
            }
            if(Destination<0)
            {
                bool ready=AtCounter && !hero.Resting;
                action.style.display=ready?DisplayStyle.Flex:DisplayStyle.None;
                if(!ready)return;
                action.text="F    /    Book train ticket";
                if(use || GameInput.TakeUse())
                {
                    selecting=true;
                    hero.clips.Play(.15f,"idle");
                    requested=Service.Next(active);
                    Refresh();
                }
                return;
            }
            bool present=active==Origin && (hero.transform.position-Counter(Origin)).sqrMagnitude<75*75;
            action.style.display=present?DisplayStyle.Flex:DisplayStyle.None;
            if(!present || hero.Resting)return;
            if(Service.Wait(Origin)>0)
            {
                int s=Mathf.CeilToInt(Service.Wait(Origin));
                if(stamp!=s){stamp=s;action.text="Train in "+s+" s    /    Wait for train";}
                if(use || GameInput.TakeUse())Service.Seek(Service.Arrival(Origin)+2);
                return;
            }
            var offset=Doorway-hero.transform.position;
            int distance=Mathf.CeilToInt(offset.magnitude);
            if(distance>4)
            {
                if(stamp!=-distance)
                {
                    stamp=-distance;
                    string side=Vector3.Dot(offset,eye.transform.right)>0?"right":"left";
                    action.text="Coach C"+Coach+"     /     "+distance+" m "+side;
                }
                return;
            }
            if(!Service.Open){action.text="Doors moving";return;}
            action.text="F    /    Board to "+Stop(Destination);
            if(!use && !GameInput.TakeUse())return;
            Riding=true;stamp=-1;
            if(game.follow)saved=game.follow.Own;
            hero.Teleport(passenger[Coach].position,passenger[Coach].rotation);
            Seat();
            hero.clips.Play(.2f,"sit_idle","idle");game.Door(.6f);
        }
    }
}
