using UnityEngine;
using UnityEngine.UIElements;

namespace SheruBhai
{
    public class SmallMap : MonoBehaviour
    {
        Hud hud;
        Label street;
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
            }
            var player=Game.Instance.player;
            var vehicle=player.Vehicle;
            float target=!vehicle?1.3f:Mathf.Lerp(1,.55f,Mathf.InverseLerp(10,120,Mathf.Abs(vehicle.Speed)*3.6f));
            hud.MapScale=Mathf.Lerp(hud.MapScale,target,1-Mathf.Exp(-Time.unscaledDeltaTime*6));
            if(Time.unscaledTime<next)return;
            next=Time.unscaledTime+.16f;
            var graph=CityMap.Now;
            var p=vehicle?vehicle.transform.position:player.transform.position;
            if(graph.Nearest(p,out int road,out float s,out _) && road<graph.cityRoads &&
                Vector3.Distance(p,graph.roads[road].Sample(s,out _))<graph.roads[road].width*.5f+9)
                street.text=graph.roads[road].name;
            else street.text=Mathf.Abs(p.x)<62 && p.z<61 && p.z>-60?"Sheru's Estate":"Sheru City";
        }
    }
}
