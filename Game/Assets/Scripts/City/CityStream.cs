using UnityEngine;

namespace SheruBhai
{
    [DefaultExecutionOrder(150)]
    public class CityStream : MonoBehaviour
    {
        [System.Serializable] public class Cell
        {
            public int batch=-1;
            public bool outer;
            public Vector3 centre;
            public Renderer[] surfaces;
            public Transform ground,always,near,far;
        }
        [System.Serializable] public class Batch
        {
            public Renderer combined;
            public Renderer[] singles;
            public void Refresh()
            {
                bool all=true;
                foreach(var r in singles) if(!r.gameObject.activeInHierarchy) { all=false; break; }
                combined.enabled=all;
                foreach(var r in singles) r.enabled=!all;
            }
        }
        public Batch[] batches;
        public Cell[] cells;
        Transform eye;
        void Start()
        {
            eye=Camera.main ? Camera.main.transform : transform;
            foreach(var c in cells)
            {
                if(c.near.gameObject.activeSelf) ViewKeeper.Add(c.near);
                if(c.far.gameObject.activeSelf) ViewKeeper.Add(c.far);
            }
        }
        static void Set(Transform group,bool on)
        {
            if(!on) ViewKeeper.Remove(group);
            group.gameObject.SetActive(on);
            if(on) ViewKeeper.Add(group);
        }
        void LateUpdate()
        {
            int level=Quality.Level;
            World.Sight=(Quality.Lite?250f/450:level>=2 ? 2.9f : level==1 ? 2 : 1.45f)*Mathf.Lerp(1,.78f,PhoneHeat.Relief);
            float near=Quality.Lite?40:level>=2?140:level==1?100:70;
            Vector3 p=eye.position;
            // The walled courtyard has very short sightlines. Fade back to
            // full city range before reaching the coastal road or flying.
            float outside=Mathf.Max(Mathf.Abs(p.x),Mathf.Abs(p.z-5),Mathf.Max(0,p.y-5)*3);
            float courtyard=1-Mathf.SmoothStep(0,1,Mathf.InverseLerp(38,75,outside));
            World.Sight=Mathf.Lerp(World.Sight,Mathf.Min(World.Sight,1.03f),courtyard);
            near=Mathf.Lerp(near,Mathf.Min(near,64),courtyard);
            World.More=IslandWays.More(p);
            Cell best=null;
            float priority=float.NegativeInfinity;
            bool detail=false;
            foreach(var c in cells)
            {
                float dx=Mathf.Max(0,Mathf.Abs(p.x-c.centre.x)-50);
                float dz=Mathf.Max(0,Mathf.Abs(p.z-c.centre.z)-50);
                float altitude=Mathf.Max(0,p.y-55);
                float d=Mathf.Sqrt(dx*dx+dz*dz+altitude*altitude);
                bool active=c.near.gameObject.activeSelf;
                bool want=(!c.outer || AreaDelivery.Ready) && d<near+(active?15:0);
                if(want==active) continue;
                float score=want?10000-d:d;
                if(score<=priority) continue;
                priority=score; best=c; detail=want;
            }
            if(best==null) return;
            foreach(var r in best.surfaces) r.enabled=detail;
            Set(detail?best.far:best.near,false);
            Set(detail?best.near:best.far,true);
            if(best.batch>=0)batches[best.batch].Refresh();
        }
        void OnDisable()
        {
            foreach(var cell in cells)
            {
                ViewKeeper.Remove(cell.near);
                ViewKeeper.Remove(cell.far);
            }
        }
    }
}
