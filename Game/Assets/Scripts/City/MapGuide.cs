using System.Collections.Generic;
using System.Globalization;
using UnityEngine;
using UnityEngine.UIElements;
using Button=UnityEngine.UIElements.Button;

namespace SheruBhai
{
    public partial class BigMap
    {
        VisualElement guide, track, itinerary;
        ScrollView places;
        Label destination, prompt, street;
        bool showPlaces, guideOpen;
        readonly List<(Button button, Marker pin)> entries=new();
        readonly MapRoute route=new();
        internal MapRoute ActiveRoute => Hud.Now && Hud.Now.Goal.HasValue && route.Name!=null
            && (Hud.Now.Goal.Value-route.Goal).sqrMagnitude<1 ? route : null;

        internal static Label Line(VisualElement parent,string text,int size,bool gold)
        {
            var label=Hud.Words(text,"chart-label",parent);
            var s=label.style;
            s.fontSize=size;s.height=size+16;
            s.color=gold?Amber:Color.white;
            s.unityTextAlign=TextAnchor.MiddleLeft;
            s.overflow=Overflow.Hidden;s.whiteSpace=WhiteSpace.NoWrap;s.textOverflow=TextOverflow.Ellipsis;
            s.flexShrink=0;
            return label;
        }

        internal static void MapAction(VisualElement parent,string caption,int x,System.Action run)
        {
            var b=Key(caption,parent,run);
            b.name="map-"+caption.ToLowerInvariant();
            b.AddToClassList("nav-key");
            var s=b.style;
            s.position=Position.Absolute;s.left=x;s.top=304;s.marginLeft=s.marginTop=0;
            s.width=161;s.height=72;s.fontSize=25;s.paddingLeft=42;s.paddingRight=4;
            s.borderTopLeftRadius=s.borderTopRightRadius=s.borderBottomLeftRadius=s.borderBottomRightRadius=12;
            s.backgroundColor=Ink;
            var icon=Hud.Box("nav-icon",b);
            icon.style.position=Position.Absolute;icon.style.width=icon.style.height=32;
            icon.style.left=12;icon.style.top=20;
            icon.generateVisualContent+=ctx=>{
                var p=ctx.painter2D;
                p.strokeColor=Amber;p.lineWidth=3;p.lineJoin=LineJoin.Round;p.lineCap=LineCap.Round;
                p.BeginPath();
                if(x==0)
                {
                    for(int i=0;i<4;i++)
                    {
                        float l=i%2==0?3:29,t=i<2?3:29;
                        p.MoveTo(new Vector2(l,t+(i<2?8:-8)));p.LineTo(new Vector2(l,t));
                        p.LineTo(new Vector2(l+(i%2==0?8:-8),t));
                    }
                }
                else
                {
                    p.MoveTo(new Vector2(16,30));
                    p.BezierCurveTo(new Vector2(12,25),new Vector2(5,20),new Vector2(5,13));
                    p.BezierCurveTo(new Vector2(5,-1),new Vector2(27,-1),new Vector2(27,13));
                    p.BezierCurveTo(new Vector2(27,20),new Vector2(20,25),new Vector2(16,30));
                    p.MoveTo(new Vector2(19,13));
                    p.Arc(new Vector2(16,13),3,0,360);
                }
                p.Stroke();
            };
            b.RegisterCallback<PointerDownEvent>(_=>s.backgroundColor=new Color(.19f,.34f,.38f));
            b.RegisterCallback<PointerCaptureOutEvent>(_=>s.backgroundColor=Ink);
            b.RegisterCallback<PointerLeaveEvent>(_=>s.backgroundColor=Ink);
        }

        public void Expand()
        {
            if(frame==null)Open();
            if(frame==null)return;
            Guide(false);
            Overview();
        }
        void Overview()
        {
            if(area==null || area.contentRect.width<=0)return;
            zoom=1;
            pan=(area.contentRect.size-bounds.size*Scale)*.5f;
            Layout();
        }
        public void Places()
        {
            if(frame==null){showPlaces=true;Open();return;}
            Guide(!guideOpen);
        }

        static string Pretty(string raw)
        {
            if(!raw.Contains("_"))return raw;
            return CultureInfo.InvariantCulture.TextInfo.ToTitleCase(raw.Replace("mark_","").Replace('_',' ')).Replace(" Hq"," HQ");
        }

        void MakeGuide()
        {
            guide=Hud.Box("navigation",frame);
            guide.pickingMode=PickingMode.Position;
            var s=guide.style;
            s.position=Position.Absolute;s.top=s.bottom=78;s.left=0;s.width=406;
            s.backgroundColor=Ink;s.paddingTop=12;s.paddingLeft=s.paddingRight=20;
            itinerary=Hud.Box("navigation-info",guide);
            itinerary.style.flexShrink=0;
            Line(itinerary,"DIRECTIONS",20,true);
            destination=Line(itinerary,"",34,false);
            prompt=Line(itinerary,"",27,true);
            street=Line(itinerary,"",22,false);
            var actions=Hud.Box("navigation-controls",itinerary);
            actions.style.flexDirection=FlexDirection.Row;
            var go=Key("Start",actions,Close);
            go.style.flexGrow=1;go.style.backgroundColor=Amber;go.style.color=Ink;
            Key("Clear pin",actions,ClearPin);
            Line(guide,"PLACES",24,true);
            var search=new TextField { name="place-search" };
            search.style.height=54;search.style.fontSize=23;search.style.flexShrink=0;
            search.textEdition.placeholder="Search places";
            var input=search.Q<VisualElement>(className:"unity-text-field__input");
            if(input!=null)
            {
                input.style.backgroundColor=new Color(.11f,.20f,.24f);
                input.style.color=Color.white;
                input.style.paddingLeft=14;
                input.style.borderBottomColor=Amber;
                input.style.borderTopWidth=input.style.borderLeftWidth=input.style.borderRightWidth=0;
                input.style.borderBottomWidth=2;
            }
            search.RegisterValueChangedCallback(e=>{
                foreach(var item in entries)
                    item.button.style.display=item.button.text.IndexOf(e.newValue.Trim(),System.StringComparison.OrdinalIgnoreCase)>=0
                        ?DisplayStyle.Flex:DisplayStyle.None;
                places.scrollOffset=Vector2.zero;
            });
            guide.Add(search);
            places=new ScrollView(ScrollViewMode.Vertical);
            places.style.flexGrow=1;places.style.marginTop=8;
            places.horizontalScrollerVisibility=ScrollerVisibility.Hidden;
            places.verticalScroller.style.width=10;
            places.verticalScroller.lowButton.style.display=places.verticalScroller.highButton.style.display=DisplayStyle.None;
            var grip=places.verticalScroller.slider.Q<VisualElement>("unity-dragger");
            if(grip!=null)grip.style.backgroundColor=Amber;
            guide.Add(places);
            var pins=markers.FindAll(m=>m.filter>=0 && m.filter!=2);
            pins.Sort((x,y)=>x.filter!=y.filter?x.filter.CompareTo(y.filter):string.CompareOrdinal(x.title,y.title));
            var seen=new HashSet<string>();
            foreach(var pin in pins)
            {
                string title=Pretty(pin.title);
                if(!seen.Add(title))continue;
                var b=Key(title,places,()=>Navigate(title,pin.position));
                b.name="pin-"+title;
                b.style.flexShrink=0;b.style.unityTextAlign=TextAnchor.MiddleLeft;
                b.style.height=64;b.style.fontSize=24;b.style.marginLeft=0;b.style.marginBottom=4;
                b.style.overflow=Overflow.Hidden;b.style.textOverflow=TextOverflow.Ellipsis;
                entries.Add((b,pin));
            }
            if(Hud.Now.Goal.HasValue && ActiveRoute==null)route.Set(Here,Hud.Now.Goal.Value,"Waypoint");
            RefreshGuide();
        }

        void Guide(bool open)
        {
            guideOpen=open;
            guide.style.display=open?DisplayStyle.Flex:DisplayStyle.None;
            area.style.left=open?406:0;
            if(area.contentRect.width>0)Layout();
        }
        void RefreshGuide()
        {
            var live=ActiveRoute;
            itinerary.style.display=live!=null?DisplayStyle.Flex:DisplayStyle.None;
            if(live==null){readout.text="Tap a destination";return;}
            destination.text=live.Name;
            prompt.text=live.Instruction;
            street.text=MapRoute.Distance(live.Remaining)+"   "+live.Street;
            readout.text=live.Name+"    "+MapRoute.Distance(live.Remaining);
            foreach(var item in entries)
                item.button.style.color=item.button.text==live.Name?Amber:Color.white;
        }
        internal void Navigate(string title,Vector3 point)
        {
            Hud.Now.SetGoal(point);
            target.position=Hud.Now.Goal.Value;
            route.Set(Here,target.position,Pretty(title));
            RefreshGuide();
            Guide(true);
            // Keep both ends of the trip in view when selecting from the list.
            Overview();
        }
        internal void ClearPin()
        {
            Hud.Now.SetGoal(null);
            foreach(var item in entries)item.button.style.color=Color.white;
            RefreshGuide();Layout();
        }
    }
}
