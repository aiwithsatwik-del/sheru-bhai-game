using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;
using Button=UnityEngine.UIElements.Button;

namespace SheruBhai
{
    public partial class BigMap : MonoBehaviour
    {
        public VisualElement Sheet { get; private set; }
        VisualElement frame,area;
        MapRoads roads;
        Label readout,scaleLabel;
        VisualElement legend,scaleBar;
        Rect bounds;
        Vector2 pan,first,second,down;
        float zoom=1,baseScale=1,lastSpan;
        int a=-1,b=-1;
        bool moved,wasPaused;
        readonly bool[] visible={true,true,true,true,true};
        static readonly string[] Filters={"Estate","Police","Vehicles","Quests","Places"};
        static readonly Color Ink=new Color(.045f,.102f,.137f,.97f), Amber=new Color(1,.75f,.30f);
        class Marker
        {
            public Label label;
            public Vector3 position;
            public int filter;
            public float threshold;
            public string title;
            public bool shown,big;
            public Vector2 offset;
        }
        readonly List<Marker> markers=new List<Marker>();
        Marker target;
        void Start(){PhoneScreen.BigMap=Open;}
        void OnDestroy(){Close();if(PhoneScreen.BigMap==Open)PhoneScreen.BigMap=null;}
        public Vector2 Point(Vector3 p)=>new Vector2((p.x-bounds.xMin)*Scale,(bounds.yMax-p.z)*Scale);
        float Scale=>baseScale*zoom;
        // Pins and names come up at the same size of the streets, however big the world is. 1 is the whole first city.
        float City=>zoom*2000/bounds.width;
        const float Closest=200;                                 // metres from the upper to the lower edge
        float MostZoom=>Mathf.Max(10,Mathf.Min(area.contentRect.width,area.contentRect.height)/Closest/baseScale);
        Vector2 Local(Vector3 p)=>pan+Point(p);
        Vector3 Here
        {
            get
            {
                var p=Game.Instance.player;
                return p.Vehicle?p.Vehicle.transform.position:p.transform.position;
            }
        }
        static Button Key(string name,VisualElement parent,System.Action action)
        {
            var k=new Button(action){text=name};
            var s=k.style;
            s.backgroundColor=new Color(.13f,.22f,.26f);
            s.color=Color.white;s.height=56;s.minWidth=80;s.fontSize=24;
            s.paddingLeft=14;s.paddingRight=14;s.marginLeft=5;
            s.borderTopWidth=s.borderBottomWidth=s.borderLeftWidth=s.borderRightWidth=0;
            parent.Add(k);return k;
        }
        static VisualElement Bar(VisualElement root,bool top)
        {
            var e=new VisualElement();
            e.style.position=Position.Absolute;e.style.left=e.style.right=0;
            e.style.height=78;e.style.flexDirection=FlexDirection.Row;
            e.style.alignItems=Align.Center;e.style.paddingLeft=e.style.paddingRight=18;
            if(top)e.style.top=0;else e.style.bottom=0;
            e.style.backgroundColor=Ink;
            root.Add(e);return e;
        }
        public void Open()
        {
            var hud=Hud.Now;
            if(frame!=null || !hud || hud.Extra==null || !hud.mapPicture)return;
            var g=Game.Instance;
            wasPaused=Time.timeScale<=0;
            g.Pause(true);
            g.player.PhoneOut=true;
            bounds=hud.mapArea;
            frame=Hud.Box("layer",hud.GetComponent<UIDocument>().rootVisualElement);
            frame.style.position=Position.Absolute;
            frame.style.left=frame.style.right=frame.style.top=frame.style.bottom=0;
            frame.pickingMode=PickingMode.Position;
            frame.style.backgroundColor=Ink;
            area=Hud.Box("layer",frame);
            area.style.position=Position.Absolute;
            area.style.left=area.style.right=0;
            area.style.top=area.style.bottom=78;
            area.style.overflow=Overflow.Hidden;
            area.style.backgroundColor=new Color(.075f,.23f,.30f);
            area.pickingMode=PickingMode.Position;
            var paper=Hud.Box("map",area);
            paper.style.backgroundImage=hud.mapPicture;
            Sheet=Hud.Box("layer",paper);
            area.Add(roads=new MapRoads());
            track=Hud.Box("layer",area);
            track.generateVisualContent+=ctx=>ActiveRoute?.Paint(ctx,Local,6);
            var upper=Bar(frame,true);
            var heading=Hud.Words(bounds.width>3000?"SHERU ISLAND":"SHERU CITY","chart-label",upper);
            heading.style.fontSize=28;heading.style.unityFontStyleAndWeight=FontStyle.Bold;
            heading.style.color=Amber;heading.style.flexGrow=1;
            Key("Places",upper,Places);
            Key("Whole island",upper,Overview);
            Key("−",upper,()=>Zoom(.72f,area.contentRect.center));
            Key("+",upper,()=>Zoom(1.4f,area.contentRect.center));
            Key("Sheru",upper,Center);
            Key("Close",upper,Close);
            var lower=Bar(frame,false);
            for(int i=0;i<Filters.Length;i++)
            {
                int k=i;
                Button toggle=null;
                toggle=Key(i==4?"Landmarks":Filters[i],lower,()=>{
                    visible[k]=!visible[k];toggle.style.opacity=visible[k]?1:.45f;Layout();
                });
                toggle.style.opacity=visible[i]?1:.45f;
            }
            readout=Hud.Words("Tap a destination","chart-label",lower);
            readout.style.flexGrow=1;readout.style.unityTextAlign=TextAnchor.MiddleRight;
            readout.style.color=Color.white;readout.style.fontSize=21;
            MapKey();
            Populate();
            MakeGuide();
            Guide(showPlaces || hud.Goal.HasValue);
            showPlaces=false;
            area.RegisterCallback<GeometryChangedEvent>(e=>{
                if(e.newRect.width>0 && e.newRect.height>0 && frame!=null)
                {
                    baseScale=Mathf.Min(e.newRect.width/bounds.width,e.newRect.height/bounds.height);
                    zoom=1;pan=e.newRect.size*.5f-Vector2.one*Scale*bounds.width*.5f;Layout();
                }
            });
            area.RegisterCallback<WheelEvent>(e=>{Zoom(Mathf.Pow(1.15f,-e.delta.y),e.localMousePosition);e.StopPropagation();});
            area.RegisterCallback<PointerDownEvent>(Press);
            area.RegisterCallback<PointerMoveEvent>(Drag);
            area.RegisterCallback<PointerUpEvent>(Release);
            area.RegisterCallback<PointerCancelEvent>(e=>{a=b=-1;moved=true;});
        }
        public void Close()
        {
            if(frame==null)return;
            frame.RemoveFromHierarchy();
            frame=Sheet=area=roads=null;
            guide=track=null;
            entries.Clear();
            markers.Clear();target=null;a=b=-1;
            if(Game.Instance && Game.Instance.player)
            {
                Game.Instance.player.PhoneOut=false;
                if(!wasPaused)Game.Instance.Pause(false);
            }
        }
        public void Center()
        {
            zoom=Mathf.Max(zoom,3*bounds.width/2000);
            pan=area.contentRect.center-Point(Here);
            Layout();
        }
        public void Zoom(float factor,Vector2 anchor)
        {
            float was=zoom;
            zoom=Mathf.Clamp(zoom*factor,1,MostZoom);
            pan=anchor+(pan-anchor)*(zoom/was);
            Layout();
        }
        void Press(PointerDownEvent e)
        {
            if(a<0){a=e.pointerId;first=down=e.localPosition;moved=false;}
            else if(b<0 && a!=e.pointerId)
            {
                b=e.pointerId;second=e.localPosition;
                lastSpan=(first-second).magnitude;moved=true;
            }
            else return;
            area.CapturePointer(e.pointerId);
        }
        void MoveBy(Vector2 change)
        {
            pan+=change;
            Layout();
        }
        void Drag(PointerMoveEvent e)
        {
            if(e.pointerId!=a && e.pointerId!=b)return;
            Vector2 p=e.localPosition;
            if(b<0)
            {
                if((p-down).sqrMagnitude>36)moved=true;
                if(moved)MoveBy(p-first);
                first=p;
            }
            else
            {
                var old=(first+second)*.5f;
                if(e.pointerId==a)first=p;else second=p;
                float span=(first-second).magnitude;
                var centre=(first+second)*.5f;
                pan+=centre-old;
                Zoom(span/Mathf.Max(1,lastSpan),centre);
                lastSpan=span;
            }
        }
        void Release(PointerUpEvent e)
        {
            if(e.pointerId!=a && e.pointerId!=b)return;
            area.ReleasePointer(e.pointerId);
            if(!moved && b<0)Pick(e.localPosition);
            if(a==e.pointerId){a=b;first=second;}
            b=-1;
        }
        readonly List<int> around=new List<int>();
        public void Pick(Vector2 p)
        {
            var rel=(p-pan)/Scale;
            if(rel.x<0||rel.y<0||rel.x>bounds.width||rel.y>bounds.height)return;
            Vector3 goal=IslandWays.OnGround(new Vector3(bounds.xMin+rel.x,0,bounds.yMax-rel.y));
            string name="Waypoint";
            float best=32*32;
            foreach(var pin in markers)
            {
                if(pin.filter<0 || !pin.shown)continue;
                float d=(Local(pin.position)+pin.offset-p).sqrMagnitude;
                if(d<best){best=d;name=pin.title;goal=pin.position;}
            }
            if(name=="Waypoint")
            {
                // Taps on the bridge deck should route to the elevated road.
                var graph=CityMap.Now;
                graph.Near(new Rect(goal.x-40,goal.z-40,80,80),around);
                foreach(int i in around)
                {
                    var road=graph.roads[i];
                    if(!road.bridge && road.kind!="hill")continue;
                    for(int k=1;k<road.metres.Length;k++)
                    {
                        var x=road.At(k-1);var y=road.At(k);
                        Vector3 flat=y-x;flat.y=0;
                        float t=Mathf.Clamp01(Vector3.Dot(goal-x,flat)/Mathf.Max(.001f,flat.sqrMagnitude));
                        var point=Vector3.Lerp(x,y,t);
                        var delta=goal-point;delta.y=0;
                        if(delta.sqrMagnitude<road.width*road.width*.25f)goal.y=Mathf.Max(goal.y,point.y);
                    }
                }
            }
            Navigate(name,goal);
        }
        public static float Metres(Vector3 start,Vector3 goal)
        {
            var m=CityMap.Now;
            if(!m.Nearest(start,out int a,out float x,out _)||!m.Nearest(goal,out int b,out float y,out _))
                return Vector3.Distance(start,goal);
            var ra=m.roads[a];var rb=m.roads[b];
            float best=a==b?Mathf.Abs(x-y):float.PositiveInfinity;
            foreach(int u in new[]{ra.a,ra.b})
            foreach(int v in new[]{rb.a,rb.b})
            {
                var route=m.Route(u,v);
                if(route.Count==0)continue;
                float d=(u==ra.a?x:ra.Size-x)+(v==rb.a?y:rb.Size-y);
                for(int i=1;i<route.Count;i++)
                foreach(int id in m.junctions[route[i-1]].links)
                    if(m.roads[id].Other(route[i-1])==route[i]){d+=m.Length(id);break;}
                best=Mathf.Min(d,best);
            }
            if(float.IsInfinity(best))return Vector3.Distance(start,goal);
            return best+Vector3.Distance(start,ra.Sample(x,out _))+Vector3.Distance(goal,rb.Sample(y,out _));
        }
        Marker Mark(string name,Vector3 pos,int kind,string symbol,float threshold=.8f,bool big=false)
        {
            var l=Hud.Words(symbol,"chart-label",area);
            bool icon=kind>=0 || symbol!=name;
            var s=l.style;
            s.display=DisplayStyle.None;
            s.position=Position.Absolute;s.height=icon?54:38;s.width=icon?54:304;
            s.unityTextAlign=TextAnchor.MiddleCenter;
            s.color=icon?Ink:Color.white;
            if(!icon)s.backgroundColor=new Color(.035f,.08f,.12f,.68f);
            s.fontSize=icon?28:big?26:22;s.unityFontStyleAndWeight=FontStyle.Bold;
            s.unityTextOutlineWidth=icon?0:3;s.unityTextOutlineColor=Ink;
            if(icon)
            {
                s.borderTopLeftRadius=s.borderTopRightRadius=s.borderBottomLeftRadius=s.borderBottomRightRadius=27;
                var image=Icons.Find(symbol switch
                {
                    "H"=>"pin_home","G"=>"app_garage","C"=>"pin_coast","V"=>"pin_car","B"=>"pin_bike",
                    "!"=>"app_quests","+"=>"app_map",_=>null
                });
                if(image)
                {
                    l.text="";
                    var art=Hud.Box("chart-icon",l);
                    art.style.position=Position.Absolute;
                    art.style.left=art.style.top=7;
                    art.style.width=art.style.height=40;
                    art.style.backgroundImage=image;
                }
                s.backgroundColor=kind==1?new Color(.46f,.79f,1):kind==2?Color.white:kind==4?new Color(.62f,.88f,.71f):Amber;
            }
            var pin=new Marker{title=name,position=pos,label=l,filter=kind,threshold=threshold,big=big};
            markers.Add(pin);return pin;
        }
        void MapKey()
        {
            legend=Hud.Box("chart-key",area);
            var s=legend.style;
            s.position=Position.Absolute;s.left=38;s.top=44;
            var title=Hud.Words("MAP GUIDE","chart-label",legend);
            title.style.fontSize=22;title.style.color=Amber;
            title.style.unityFontStyleAndWeight=FontStyle.Bold;
            string[] names={"Highway","Local road","Water","Built-up area","Green space"};
            string[] colors={"F4BF61","E8E6D9","50B6CD","738FA1","70A465"};
            for(int i=0;i<names.Length;i++)
            {
                var row=Hud.Box("chart-row",legend);
                row.style.flexDirection=FlexDirection.Row;
                row.style.alignItems=Align.Center;row.style.marginTop=18;
                var sample=Hud.Box("chart-swatch",row);
                ColorUtility.TryParseHtmlString("#"+colors[i],out var color);
                sample.style.backgroundColor=color;
                sample.style.width=32;sample.style.height=i==0?6:i==1?3:18;
                var label=Hud.Words(names[i],"chart-label",row);
                label.style.marginLeft=14;label.style.fontSize=19;label.style.color=Color.white;
            }
            var north=Hud.Words("N","chart-label",area);
            north.style.color=Amber;north.style.fontSize=26;north.style.position=Position.Absolute;
            north.style.right=46;north.style.top=22;north.style.unityFontStyleAndWeight=FontStyle.Bold;
            north.style.unityTextOutlineWidth=2;north.style.unityTextOutlineColor=Ink;
            scaleBar=Hud.Box("chart-ruler",area);
            scaleBar.style.position=Position.Absolute;scaleBar.style.right=42;scaleBar.style.bottom=22;
            scaleBar.style.borderBottomWidth=4;scaleBar.style.borderBottomColor=Color.white;
            scaleBar.style.backgroundColor=Ink;
            scaleLabel=Hud.Words("","chart-label",scaleBar);
            scaleLabel.style.unityTextAlign=TextAnchor.MiddleCenter;
            scaleLabel.style.color=Color.white;scaleLabel.style.fontSize=18;
        }
        void Populate()
        {
            var graph=CityMap.Now;
            var names=new HashSet<string>();
            foreach(var block in graph.blocks)
            {
                if(!names.Add(block.district))continue;
                var centre=Vector3.zero;
                int count=0;
                foreach(var b in graph.blocks)if(b.district==block.district)
                    for(int i=0;i<b.outline.Length;i+=3){centre+=new Vector3(b.outline[i],0,b.outline[i+2]);count++;}
                Mark(block.district,centre/count,-1,block.district,.8f,true);
            }
            names.Clear();
            foreach(var d in graph.districts)
                Mark(d.name,new Vector3(d.x,0,d.z),-1,d.name,0,true);
            // One name for each road, in the middle of its longest piece
            var longest=new Dictionary<string,CityMap.Road>();
            foreach(var r in graph.roads)
                if(!string.IsNullOrEmpty(r.name) && (!longest.TryGetValue(r.name,out var other) || r.Size>other.Size))longest[r.name]=r;
            foreach(var r in longest.Values)
                Mark(r.name,r.Sample(r.Size/2,out _),-1,r.name,r.kind=="highway" && r.id>=graph.cityRoads?.35f:r.lanes>1?2.5f:5);
            Mark("Home",Vector3.zero,0,"H",0);
            Mark("Garage",new Vector3(100,0,68),0,"G");
            Mark("Coast Café",new Vector3(-120,0,63),0,"C");
            foreach(var s in graph.stations)if(bounds.Contains(new Vector2(s.at[0],s.at[2])))
                Mark(s.district+" Police",CityMap.Point(s.at),1,"P",1.5f);
            foreach(var v in Vehicle.All)if(v && !v.locked && v.pilot==null)
                Mark(v.name.Replace("(Clone)",""),v.transform.position,2,v is Bike?"B":"V",3);
            if(Game.Instance.Quests.Target.HasValue)Mark("Quest",Game.Instance.Quests.Target.Value,3,"!",0);
            foreach(var p in graph.places)if(bounds.Contains(new Vector2(p.x,p.z)))
                Mark(p.name,new Vector3(p.x,0,p.z),4,"+",1.7f);
            // Many sites have the same kind of name, so each stands once
            names.Clear();
            foreach(var p in graph.places)names.Add(p.name);
            foreach(var p in IslandData.Sites)if(names.Add(p.name))
                Mark(p.name,new Vector3(p.x,p.y,p.z),4,"+",.6f);
            Mark("Sheru",Here,-1,"S",0);
            target=Mark("Goal",Hud.Now.Goal??Here,-2,"X",0);
            target.label.style.backgroundColor=new Color(1,.42f,.3f);
            markers.Sort((x,y)=>Priority(y).CompareTo(Priority(x)));
        }
        static int Priority(Marker pin)
        {
            if(pin.filter==-2)return 10;
            if(pin.filter<0)return pin.title=="Sheru"?9:pin.big?2:1;
            return pin.filter==3?8:7-pin.filter;
        }
        readonly List<Rect> reserved=new List<Rect>();
        bool Free(Rect r)
        {
            for(int i=0;i<reserved.Count;i++)if(reserved[i].Overlaps(r))return false;
            return true;
        }
        static readonly int[] Steps={5000,2000,1000,500,200,100,50,20};
        void Layout()
        {
            if(area==null)return;
            Vector2 size=area.contentRect.size;
            var pixels=bounds.size*Scale;
            for(int i=0;i<2;i++)pan[i]=pixels[i]<=size[i]?(size[i]-pixels[i])/2:Mathf.Clamp(pan[i],size[i]-pixels[i],0);
            legend.style.display=pan.x>=250 && !guideOpen?DisplayStyle.Flex:DisplayStyle.None;
            track?.MarkDirtyRepaint();
            int metres=5000;
            foreach(int step in Steps)if(step*Scale>=95)metres=step;
            scaleBar.style.width=metres*Scale;
            scaleLabel.text=metres<1000?metres+" m":metres/1000+" km";
            // Far out the picture is sharp enough. Closer, the roads are drawn over it.
            bool sharp=Scale>.32f && size.x>0;
            roads.style.display=sharp?DisplayStyle.Flex:DisplayStyle.None;
            if(sharp)roads.Show(new Rect(bounds.xMin-pan.x/Scale,bounds.yMax-(size.y-pan.y)/Scale,size.x/Scale,size.y/Scale),Scale);

            var paper=Sheet.parent.style;
            paper.left=pan.x;paper.top=pan.y;paper.width=pixels.x;paper.height=pixels.y;
            reserved.Clear();
            foreach(var pin in markers)
            {
                Vector2 p=Local(pin.position);
                bool on=(pin.filter<0||visible[pin.filter]) && City>=pin.threshold && !(pin.big && pin.threshold==0 && City>3) &&
                    (pin!=target||Hud.Now.Goal.HasValue)&&p.x>=0&&p.x<size.x&&p.y>=0&&p.y<size.y;
                var style=pin.label.style;
                bool icon=pin.label.text!=pin.title;
                pin.offset=Vector2.zero;
                if(on)
                {
                    float w=icon?56:Mathf.Min(304,pin.title.Length*(pin.big?14:11)+16);
                    float h=icon?56:40;
                    var r=new Rect(p.x-w/2,p.y-h/2,w,h);
                    if(!Free(r))
                    {
                        // Shift a district name off a nearby pin. Lower priority pins
                        // reappear at the next zoom or when their neighbour is hidden.
                        if(!icon && pin.big)
                        {
                            r.y+=44;
                            pin.offset.y=44;
                        }
                        on=Free(r);
                    }
                    if(on)reserved.Add(r);
                }
                if(!pin.shown && !on)continue;
                if(pin.shown!=on)style.display=on?DisplayStyle.Flex:DisplayStyle.None;
                pin.shown=on;
                if(!on)continue;
                if(!icon)style.width=Mathf.Min(304,pin.title.Length*(pin.big?14:11)+16);
                style.left=p.x+pin.offset.x-(icon?27:Mathf.Min(304,pin.title.Length*(pin.big?14:11)+16)*.5f);style.top=p.y+pin.offset.y-(icon?27:19);
            }
        }
    }
}
