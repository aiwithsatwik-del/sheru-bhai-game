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
        public void Build(VisualElement layer)
        {
            root?.RemoveFromHierarchy();
            // The document uses a 1080 high reference panel. Centre the safe 16:9 area.
            var doc=Hud.Now.GetComponent<UIDocument>().rootVisualElement;
            root=Panel(doc,0,0,1920,1080,Color.clear);
            root.pickingMode=PickingMode.Ignore;
            void Layout()
            {
                float w=doc.resolvedStyle.width,h=doc.resolvedStyle.height;
                if(!(w>0 && h>0)) return;
                float s=Mathf.Min(w/1920,h/1080);
                root.style.scale=new Scale(new Vector3(s,s,1));
                root.style.left=(w-1920)*.5f; root.style.top=(h-1080)*.5f;
            }
            doc.RegisterCallback<GeometryChangedEvent>(_=>Layout()); Layout();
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
                image.style.backgroundImage=owner.icons[i]; image.pickingMode=PickingMode.Ignore;
                Text(add,items[i].name,154,0,235,64,36,Color.white);
                Text(add,"Rs "+items[i].price,381,0,97,64,31,muted,TextAnchor.MiddleRight);

                var plus=Panel(row,495,0,137,64,Color.clear);
                plus.AddManipulator(new Clickable(()=>Choose(k)));
                amount[i]=Text(plus,"0",0,0,137,64,29,Color.white,TextAnchor.MiddleCenter);
            }
            receipt=Text(card,"",38,829,589,58,38,Color.white);
            Tap(card,"CANCEL",32,904,211,70,()=>cancel());
            Tap(card,"ORDER",256,904,395,70,()=>confirm(),true);
            art=Panel(root,747,763,332,269,dark);
            choice=Text(art,"",14,194,305,60,38,Color.white,TextAnchor.MiddleCenter);
            status=Text(root,"",484,34,952,70,38,Color.white,TextAnchor.MiddleCenter);
            status.style.backgroundColor=dark;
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
            Movie(owner.InFilm); Caption("",""); Notice(""); Eating(false); Toggle(Open);
        }
        internal bool rendering;
        public void Reopen(bool on) => Show(reopen,on && !rendering);
        public void Remove() => root?.RemoveFromHierarchy();
        public void Eating(bool on) => Show(footer,on && !rendering);
        public void Movie(bool on) { Show(top,on);Show(bottom,on);Show(skipButton,on && !rendering); }
        public void Notice(string text) { status.text=text; Show(status,text.Length>0 && (!rendering || text.StartsWith("TIP") || text.StartsWith("COAST"))); }
        public void Caption(string speaker,string text) { who.text=speaker; words.text=text; Show(box,text.Length>0); }
        public void Toggle(bool on)
        {
            Open=on;Show(card,on);Show(art,on);
            if(on) Paint();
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
            if(art.childCount<2) Panel(art,38,8,256,190,Color.clear);
            art[1].style.backgroundImage=owner.icons[active];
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
