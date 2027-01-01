using UnityEngine;
using UnityEngine.UIElements;

namespace SheruBhai
{
    public class SmallMap : MonoBehaviour
    {
        Hud hud;
        Label street;
        Label turn, detail;
        VisualElement track, directions;
        BigMap full;
        MapRoads roads;
        Vector3 drawnAt;
        const float Around=420;
        float next;
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void StartMap()
        {
            if(!Object.FindAnyObjectByType<CityStream>() || Object.FindAnyObjectByType<SmallMap>())return;
            var go=new GameObject("Navigation");
            go.AddComponent<SmallMap>();
            go.AddComponent<BigMap>();
        }
        void Update()
        {
            if(!Hud.Now||!Game.Instance||!Game.Instance.player)return;
            if(hud!=Hud.Now){hud=Hud.Now;street=null;}
            if(hud.MapSheet==null)return;
            if(street==null||street.panel==null)
            {
                street=new Label{pickingMode=PickingMode.Ignore};
                var style=street.style;
                style.position=Position.Absolute;style.left=0;style.top=255;style.width=330;style.height=42;
                style.backgroundColor=new Color(.035f,.08f,.105f,.94f);
                style.color=Color.white;style.fontSize=23;style.unityFontStyleAndWeight=FontStyle.Bold;
                style.overflow=Overflow.Hidden;style.textOverflow=TextOverflow.Ellipsis;style.whiteSpace=WhiteSpace.NoWrap;
                style.unityTextAlign=TextAnchor.MiddleCenter;
                full=GetComponent<BigMap>();
                var frame=hud.MapSheet.parent.parent;
                frame.Add(street);
                BigMap.MapAction(frame,"Expand",0,full.Expand);
                BigMap.MapAction(frame,"Places",169,full.Places);
                directions=Hud.Box("directions",frame);
                directions.style.position=Position.Absolute;
                directions.style.left=0;directions.style.top=495;
                directions.style.width=330;directions.style.height=86;
                directions.style.backgroundColor=new Color(.035f,.08f,.105f,.95f);
                directions.style.borderLeftWidth=6;directions.style.borderLeftColor=new Color(.12f,.93f,.92f);
                directions.style.paddingLeft=14;
                turn=BigMap.Line(directions,"",27,true);
                detail=BigMap.Line(directions,"",21,false);
                directions.style.display=DisplayStyle.None;
                track=Hud.Box("layer",hud.MapSheet.parent);
                track.generateVisualContent+=DrawGuide;
                hud.MapSheet.Insert(0,roads=new MapRoads());
                drawnAt=Vector3.up*1e6f;
            }
            var player=Game.Instance.player;
            var vehicle=player.Vehicle;
            float target=!vehicle?1.3f:Mathf.Lerp(1,.55f,Mathf.InverseLerp(10,120,Mathf.Abs(vehicle.Speed)*3.6f));
            hud.MapScale=Mathf.Lerp(hud.MapScale,target,1-Mathf.Exp(-Time.unscaledDeltaTime*6));
            if(Time.unscaledTime<next)return;
            next=Time.unscaledTime+.16f;
            var graph=CityMap.Now;
            var p=vehicle?vehicle.transform.position:player.transform.position;
            var route=full.ActiveRoute;
            if(route!=null)
            {
                route.Advance(p);
                turn.text=route.Instruction;
                detail.text=MapRoute.Distance(route.Remaining)+"   "+route.Street;
            }
            directions.style.display=route==null?DisplayStyle.None:DisplayStyle.Flex;
            track.MarkDirtyRepaint();
            if(Mathf.Abs(p.x-drawnAt.x)>60 || Mathf.Abs(p.z-drawnAt.z)>60 || drawnAt.y>1e5f)
            {
                drawnAt=new Vector3(p.x,0,p.z);
                var corner=hud.MapPoint(new Vector3(p.x-Around,0,p.z+Around));
                roads.style.left=corner.x;roads.style.top=corner.y;
                roads.Show(new Rect(p.x-Around,p.z-Around,Around*2,Around*2),hud.MapPoint(Vector3.right).x-hud.MapPoint(Vector3.zero).x);
            }
            if(graph.Nearest(p,out int road,out float s,out _) &&
                Vector3.Distance(p,graph.roads[road].Sample(s,out _))<graph.roads[road].width*.5f+9)
                street.text=graph.roads[road].name;
            else street.text=IslandWays.Area(p);
        }

        void DrawGuide(MeshGenerationContext ctx)
        {
            if(!full || full.ActiveRoute==null || !Game.Instance || !Game.Instance.player) return;
            var player=Game.Instance.player;
            var here=player.Vehicle?player.Vehicle.transform.position:player.transform.position;
            var angle=-Game.Instance.follow.Yaw*Mathf.Deg2Rad;
            float c=Mathf.Cos(angle),s=Mathf.Sin(angle);
            Vector2 ScreenPoint(Vector3 point)
            {
                var d=(hud.MapPoint(point)-hud.MapPoint(here))*hud.MapScale;
                return new Vector2(162+c*d.x-s*d.y,122+s*d.x+c*d.y);
            }
            full.ActiveRoute.Paint(ctx,ScreenPoint,6);
        }
    }
}
