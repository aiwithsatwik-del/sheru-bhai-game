using UnityEngine;
using UnityEngine.UIElements;

namespace SheruBhai
{
    public class SmallMap : MonoBehaviour
    {
        Hud hud;
        Label street;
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
                style.position=Position.Absolute;style.top=254;style.width=326;style.height=36;
                style.backgroundColor=new Color(.04f,.11f,.14f,.83f);
                style.color=Color.white;style.fontSize=20;style.unityFontStyleAndWeight=FontStyle.Bold;
                style.unityTextAlign=TextAnchor.MiddleCenter;
                hud.MapSheet.parent.parent.Add(street);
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
    }
}
