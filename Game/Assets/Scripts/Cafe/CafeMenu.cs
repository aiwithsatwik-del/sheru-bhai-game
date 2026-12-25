using System;
using UnityEngine;
using UnityEngine.UIElements;
using UnityEngine.InputSystem;

namespace SheruBhai
{
    public sealed class CafeMenu
    {
        [Serializable] public class Dish { public string key,name; public int price; }
        [Serializable] public class Listing { public Dish[] items; }
        public readonly Dish[] items=JsonUtility.FromJson<Listing>(Resources.Load<TextAsset>("Cafe/menu").text).items;
        public readonly int[] qty=new int[10];
        public int Total { get; private set; }
        public int Count { get; private set; }
        public bool Open { get; private set; }
        public Action<int> select;
        public Action confirm,cancel,skip;
        readonly Cafe owner;
        VisualElement reopen,root,card,top,bottom,box,skipButton,footer,art;
        Label words,who,receipt,status,choice;
        readonly Label[] amount=new Label[10];
        readonly VisualElement[] rows=new VisualElement[10];
        int active;
        float opened,paid=-1,selected;
        readonly Sprite[] photos=new Sprite[10];
        VisualElement transfer,bill;
        Label due,served;
        float printed;
        readonly VisualElement[] sparks=new VisualElement[25];
        void Photo(VisualElement el,int i)
        {
            if(photos[i])el.style.backgroundImage=new StyleBackground(photos[i]);
            else el.style.backgroundImage=owner.icons[i];
        }
        internal void Animate()
        {
            if(Open)
            {
                float u=Mathf.SmoothStep(0,1,(Time.time-opened)*3.7f);
                card.style.left=44-160*(1-u);
                card.style.opacity=u;
                art.style.opacity=u;
                float s=Mathf.SmoothStep(.92f,1,(Time.time-selected)*5);
                art.style.scale=new Scale(new Vector3(s,s,1));
            }
            if(bill!=null && bill.style.display.value==DisplayStyle.Flex)
            {
                float tBill=Mathf.SmoothStep(0,1,(Time.time-printed)*3);
                bill.style.left=66-94*(1-tBill);bill.style.opacity=tBill;
            }
            if(owner.phase=="tip" && bill.style.display.value==DisplayStyle.Flex)Show(bill,false);
            if(paid<0)return;
            float t=Time.time-paid;
            if(t>3.45f){Show(transfer,false);paid=-1;return;}
            transfer.style.opacity=Mathf.SmoothStep(0,1,t*6)*(1-Mathf.SmoothStep(0,1,(t-2.95f)*2));
            float size=.88f+.12f*Mathf.SmoothStep(0,1,t*3)+.032f*Mathf.Sin(t*9)*Mathf.Exp(-2*t);
            transfer.style.scale=new Scale(new Vector3(size,size,1));
            for(int i=0;i<sparks.Length;i++)
            {
                float u=Mathf.Repeat(t*.66f+i*.39f,1);
                sparks[i].style.top=168-u*205;
                sparks[i].style.left=18+i*24+Mathf.Sin(i+t*3)*17;
                sparks[i].style.opacity=Mathf.Sin(u*Mathf.PI);
            }
        }
        static readonly Color dark=new Color(.024f,.049f,.068f,.96f), gold=new Color(1,.72f,.26f), muted=new Color(.71f,.8f,.79f);
        public CafeMenu(Cafe cafe) { owner=cafe; }
        static VisualElement Panel(VisualElement p,float x,float y,float w,float h,Color colour)
        {
            var v=new VisualElement();
            Place(v,p,x,y,w,h,colour);
            return v;
        }
        static void Place(VisualElement v,VisualElement p,float x,float y,float w,float h,Color colour)
        {
            var s=v.style;
            s.position=Position.Absolute;
            s.left=x; s.top=y; s.width=w; s.height=h; s.backgroundColor=colour;
            p.Add(v);
        }
        static Label Text(VisualElement p,string label,float x,float y,float w,float h,int font,Color colour,TextAnchor align=TextAnchor.MiddleLeft)
        {
            var v=new Label(label){pickingMode=PickingMode.Ignore};
            Place(v,p,x,y,w,h,Color.clear);
            v.style.color=colour; v.style.fontSize=font; v.style.unityTextAlign=align;
            v.style.marginTop=v.style.marginLeft=v.style.marginRight=v.style.marginBottom=0;
            v.style.paddingTop=v.style.paddingBottom=0;
            return v;
        }
        static VisualElement Tap(VisualElement p,string text,float x,float y,float w,float h,Action run,bool high=false)
        {
            var el=Panel(p,x,y,w,h,high?gold:new Color(.11f,.2f,.23f));
            el.AddManipulator(new Clickable(run));
            Text(el,text,0,0,w,h,33,high?dark:Color.white,TextAnchor.MiddleCenter);
            return el;
        }
        static void Show(VisualElement v,bool on) { if(v!=null) v.style.display=on?DisplayStyle.Flex:DisplayStyle.None; }
        VisualElement doc, safe, stats, phoneButton, money;
        void Layout(GeometryChangedEvent evt=null)
        {
            float w=doc.layout.width,h=doc.layout.height;
            if(!(w>0 && h>0))return;
            // Both UI layers share the panel, but only the cafe layer scales
            // into a 16:9 frame. Map the live HUD edges into that frame.
            var area=safe.layout;
            bool clean=rendering || owner.InFilm || !(area.width>0 && area.height>0);
            if(clean)area=new Rect(0,0,w,h);
            float s=Mathf.Min(area.width/1920,area.height/1080);
            root.style.scale=new Scale(new Vector3(s,s,1));
            root.style.left=area.center.x-960;root.style.top=area.center.y-540;
            float origin=area.center.y-540*s;
            float ceiling=34, floor=1064;
            if(!clean)
            {
                if(stats!=null && stats.resolvedStyle.display!=DisplayStyle.None && stats.layout.height>0)
                    ceiling=Mathf.Max(ceiling,(stats.worldBound.yMax+16-origin)/s);
                // Include the unread badge and the second line of a large balance change.
                if(phoneButton!=null && phoneButton.layout.height>0)
                    floor=Mathf.Min(floor,(phoneButton.worldBound.yMin-20-origin)/s);
                if(money!=null && money.layout.height>0)
                    floor=Mathf.Min(floor,(money.worldBound.yMin-66-origin)/s);
                floor=Mathf.Min(floor,829);
            }
            // Leave the movement ring on the left and the action buttons on the right.
            float left=clean?171:Mathf.Clamp((445-area.width*.5f)/s+960,171,625);
            float right=clean?171:Mathf.Clamp((285-area.width*.5f)/s+960,171,440);
            float width=1920-left-right;
            box.style.left=left;
            box.style.width=width;
            words.style.width=who.style.width=width-60;
            words.style.fontSize=Mathf.Clamp(width/26,37,50);
            status.style.top=ceiling;
            box.style.top=floor-206;
        }
        void Unbind()
        {
            foreach(var el in new[]{doc,safe,stats,phoneButton,money})
                el?.UnregisterCallback<GeometryChangedEvent>(Layout);
            root?.RemoveFromHierarchy();
        }
        public void Build(VisualElement layer)
        {
            Unbind();
            doc=Hud.Now.GetComponent<UIDocument>().rootVisualElement;
            safe=layer.parent;
            stats=safe.Q(className:"stats");
            phoneButton=safe.Q<RoundButton>("phone");
            money=safe.Q(className:"line");
            root=Panel(doc,0,0,1920,1080,Color.clear);
            root.pickingMode=PickingMode.Ignore;
            var atlas=Resources.Load<Texture2D>("Cafe/Plates");
            if(atlas && !photos[0])for(int i=0;i<10;i++)
            {
                float w=atlas.width/5f,h=atlas.height/2f;
                photos[i]=Sprite.Create(atlas,new Rect(i%5*w+2,(1-i/5)*h+2,w-4,h-4),Vector2.one*.5f,100,0,SpriteMeshType.FullRect);
            }
            card=Panel(root,44,42,684,996,dark);
            Panel(card,0,0,8,996,gold);
            Text(card,"COAST  CAFE",36,16,422,70,57,Color.white);
            Text(card,"TABLE SERVICE",423,26,220,49,27,muted,TextAnchor.MiddleRight);
            Text(card,"Choose a dish    /    1 – 9  or  0",36,83,581,45,31,muted);
            for(int i=0;i<items.Length;i++)
            {
                int k=i;
                var row=rows[i]=Panel(card,23,140+68*i,638,64,Color.clear);
                var add=Panel(row,0,0,489,64,Color.clear);
                add.AddManipulator(new Clickable(()=>Choose(k)));
                Text(add,"#"+(i+1),11,0,65,64,36,gold);
                var image=Panel(add,70,0,75,64,Color.clear);
                Photo(image,i); image.pickingMode=PickingMode.Ignore;
                Text(add,items[i].name,154,0,235,64,36,Color.white);
                Text(add,"Rs "+items[i].price,381,0,97,64,31,muted,TextAnchor.MiddleRight);

                var plus=Panel(row,495,0,137,64,Color.clear);
                plus.AddManipulator(new Clickable(()=>Choose(k)));
                amount[i]=Text(plus,"0",0,0,137,64,29,Color.white,TextAnchor.MiddleCenter);
            }
            receipt=Text(card,"",38,829,589,58,38,Color.white);
            Tap(card,"CANCEL",32,904,211,70,()=>cancel());
            Tap(card,"ORDER",256,904,395,70,()=>confirm(),true);
            art=Panel(root,748,664,332,354,dark);
            choice=Text(art,"",14,287,305,60,38,Color.white,TextAnchor.MiddleCenter);
            status=Text(root,"",599,34,722,70,38,Color.white,TextAnchor.MiddleCenter);
            status.style.backgroundColor=dark;
            status.style.borderBottomColor=gold;
            status.style.borderBottomWidth=3;
            bill=Panel(root,66,125,430,235,dark);
            Panel(bill,0,0,430,6,gold);
            Text(bill,"COAST  CAFE",27,23,275,47,33,gold);
            Text(bill,"BILL",302,23,98,47,27,muted,TextAnchor.MiddleRight);
            Panel(bill,27,82,376,2,new Color(1,1,1,.23f));
            served=Text(bill,"",27,89,365,51,30,muted);
            Text(bill,"TOTAL",27,143,149,63,31,Color.white);
            due=Text(bill,"",169,135,231,76,53,Color.white,TextAnchor.MiddleRight);
            Show(bill,false);
            transfer=Panel(root,76,126,618,224,dark);
            Panel(transfer,0,0,618,5,gold);
            Text(transfer,"COAST CAFE    /    TIP PAID",0,16,618,51,32,gold,TextAnchor.MiddleCenter);
            Text(transfer,"1,00,00,000",114,60,492,110,82,Color.white);
            // Vector rupee mark also works on devices missing the glyph.
            var rupee=Panel(transfer,54,86,54,68,Color.clear);
            rupee.generateVisualContent+=ctx=>{
                var p=ctx.painter2D;p.strokeColor=gold;p.lineWidth=5;
                p.BeginPath();p.MoveTo(new Vector2(1,3));p.LineTo(new Vector2(43,3));
                p.MoveTo(new Vector2(1,15));p.LineTo(new Vector2(43,15));
                p.MoveTo(new Vector2(12,3));p.BezierCurveTo(new Vector2(39,3),new Vector2(39,35),new Vector2(5,35));
                p.LineTo(new Vector2(35,62));p.Stroke();
            };
            Text(transfer,"ONE CRORE RUPEES",0,161,618,46,28,muted,TextAnchor.MiddleCenter);
            for(int i=0;i<sparks.Length;i++)
            {
                int w=3+i%5;
                sparks[i]=Panel(transfer,0,0,w,w,gold);
            }
            Show(transfer,false);
            reopen=Tap(root,"MENU",802,804,286,82,owner.Again,true);
            Reopen(owner.phase=="finished");
            footer=Panel(root,697,849,526,85,dark);
            Tap(footer,"EAT",9,8,248,68,()=>owner.Eat(false),true);
            Tap(footer,"DONE",267,8,249,68,()=>owner.Eat(true));
            top=Panel(root,0,0,1920,74,Color.black);
            bottom=Panel(root,0,968,1920,112,Color.black);
            skipButton=Tap(root,"SKIP",1708,14,182,64,()=>skip());
            box=Panel(root,171,858,1578,206,new Color(.019f,.028f,.042f,.88f));
            who=Text(box,"",30,3,1518,47,34,gold,TextAnchor.MiddleCenter);
            words=Text(box,"",25,47,1528,152,50,Color.white,TextAnchor.MiddleCenter);
            words.AddToClassList("spoken");
            words.style.unityFontDefinition=FontDefinition.FromFont(owner.telugu);
            words.style.whiteSpace=WhiteSpace.Normal;
            box.pickingMode=PickingMode.Ignore;
            foreach(var el in new[]{doc,safe,stats,phoneButton,money})
                el?.RegisterCallback<GeometryChangedEvent>(Layout);
            Movie(owner.InFilm); Caption("",""); Notice(""); Eating(false); Toggle(Open);
        }
        internal bool rendering;
        public void Reopen(bool on) => Show(reopen,on && !rendering);
        public void Remove(){Unbind();foreach(var p in photos)if(p)UnityEngine.Object.Destroy(p);}
        public void Eating(bool on) => Show(footer,on && !rendering);
        public void Movie(bool on) { Show(top,on);Show(bottom,on);Show(skipButton,on && !rendering); Layout(); }
        public void Notice(string text)
        {
            Layout();
            bool check=text.StartsWith("COAST");
            Show(bill,check);
            if(check)
            {
                printed=Time.time;
                served.text=Count+(Count==1?" item served":" items served");
                due.text="Rs "+Total;
            }
            if(text.StartsWith("TIP"))
            {
                paid=Time.time;Show(transfer,true);Show(status,false);return;
            }
            status.text=text;
            Show(status,text.Length>0 && !rendering && !check);
        }
        public void Caption(string speaker,string text) { Layout(); who.text=speaker; words.text=text; Show(box,text.Length>0); }
        public void Toggle(bool on)
        {
            Open=on;Show(card,on);Show(art,on);
            if(on){opened=Time.time;Paint();}
        }
        public void Reset() { Array.Clear(qty,0,qty.Length);Total=Count=active=0; }
        void Choose(int i) => Adjust(i,qty[i]==0?1:-1);
        public void Adjust(int i,int d)
        {
            if(!Open || i<0 || i>=items.Length) return;
            int n=Mathf.Clamp(qty[i]+d,0,1)-qty[i];
            qty[i]+=n;Total+=items[i].price*n;Count+=n;active=i;
            Paint();select?.Invoke(i);
        }
        void Paint()
        {
            for(int i=0;i<qty.Length;i++)
            {
                rows[i].style.backgroundColor=i==active?new Color(.13f,.36f,.34f):i%2==0?new Color(1,1,1,.048f):Color.clear;
                amount[i].text=qty[i]==0?"+":"ADDED";
            }
            choice.text=items[active].name;
            if(art.childCount<2) Panel(art,25,11,282,282,Color.clear);
            Photo(art[1],active);selected=Time.time;
            receipt.text=Count+" selected                 Total  Rs "+Total;
        }
        static readonly Key[] keys={Key.Digit1,Key.Digit2,Key.Digit3,Key.Digit4,Key.Digit5,Key.Digit6,Key.Digit7,Key.Digit8,Key.Digit9,Key.Digit0};
        public void Input()
        {
            var k=Keyboard.current;
            if(k==null) return;
            if(owner.InFilm && k.escapeKey.wasPressedThisFrame) {skip();return;}
            if(!Open) return;
            for(int i=0;i<keys.Length;i++) if(k[keys[i]].wasPressedThisFrame) Choose(i);
            if(k.upArrowKey.wasPressedThisFrame) {active=(active+9)%10;Paint();}
            if(k.downArrowKey.wasPressedThisFrame) {active=(active+1)%10;Paint();}
            if(k.rightArrowKey.wasPressedThisFrame) Adjust(active,1);
            if(k.leftArrowKey.wasPressedThisFrame) Adjust(active,-1);
            if(k.enterKey.wasPressedThisFrame) confirm();
            if(k.backspaceKey.wasPressedThisFrame) Adjust(active,-1);
            if(k.escapeKey.wasPressedThisFrame) cancel();
        }
    }
}
