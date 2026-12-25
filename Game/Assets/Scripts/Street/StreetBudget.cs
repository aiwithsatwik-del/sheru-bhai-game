using UnityEngine;
using UnityEngine.Playables;

namespace SheruBhai
{
    // One clock per ClipPlayer. Never change the player's graph or the movie recorder.
    public struct StreetClock
    {
        Renderer[] skins;
        Camera eye;
        float elapsed;
        bool manual;
        DirectorUpdateMode normal;
        public void Prepare(ClipPlayer actor)
        {
            skins=actor.GetComponentsInChildren<SkinnedMeshRenderer>(true);
        }

        public bool Step(ClipPlayer actor,PlayableGraph graph,out float dt)
        {
            dt=Time.deltaTime;
            var game=Game.Instance;
            bool limited=Quality.Lite && game && game.player && game.player.clips!=actor
                && Time.captureFramerate==0 && skins!=null && skins.Length!=0;
            if(limited!=manual)
            {
                if(limited)normal=graph.GetTimeUpdateMode();
                graph.SetTimeUpdateMode(limited?DirectorUpdateMode.Manual:normal);
                manual=limited;
                elapsed=0;
            }
            if(!limited)return true;
            bool seen=false;
            for(int i=0;i<skins.Length;i++)
            {
                var skin=skins[i];
                if(skin && skin.enabled && !skin.forceRenderingOff && skin.isVisible){seen=true;break;}
            }
            if(!seen){elapsed=0;return false;}
            if(!eye)eye=Camera.main;
            elapsed+=dt;
            if(eye && (eye.transform.position-actor.transform.position).sqrMagnitude>625)
            {
                if(elapsed<.1f)return false;
                dt=Mathf.Floor(elapsed*10)*.1f;
                elapsed-=dt;
            }
            else {dt=elapsed;elapsed=0;}
            return true;
        }
        public void Evaluate(PlayableGraph graph,float dt){if(manual)graph.Evaluate(dt);}
    }

    public static class StreetBudget
    {
        public const int People=8, Cars=6;
        public static int FreePeople(int guards,int police,int mission)=>
            Mathf.Max(0,People-Mathf.RoundToInt(3*PhoneHeat.Relief)-guards-police-mission);
        public static int FreeCars(int chase,int mission)=>Mathf.Max(0,Cars-Mathf.RoundToInt(2*PhoneHeat.Relief)-chase-mission);

        // Call only for pooled traffic, never for a player vehicle. Enter physics earlier
        // on fast approaches. Hysteresis keeps the transition stable at the boundary.
        public static bool Dynamic(bool active,float metres,float closingSpeed)
        {
            float near=60+Mathf.Max(0,closingSpeed)*.4f;
            return metres<=near+(active?12:0);
        }
        public static void MoveTraffic(Rigidbody body,CityMap map,int road,bool forward,int lane,
            float distance,float speed,float metres,float closingSpeed)
        {
            bool physics=Dynamic(!body.isKinematic,metres,closingSpeed);
            if(physics && !body.isKinematic)return;
            var point=map.Lane(road,forward,lane,distance,out var tangent);
            body.isKinematic=true;
            body.detectCollisions=false;
            body.position=point;
            body.rotation=Quaternion.LookRotation(tangent);
            if(!physics)return;
            body.detectCollisions=true;
            body.isKinematic=false;
            body.linearVelocity=tangent*speed;
            body.angularVelocity=Vector3.zero;
            body.WakeUp();
        }
    }

    // Bind a prewarmed stock at scene creation. No allocation or growth on checkout.
    public sealed class StreetPool<T> where T:Component
    {
        readonly T[] stock;
        readonly bool[] rented;
        public int Used {get;private set;}
        public StreetPool(T[] ready)
        {
            stock=ready;
            rented=new bool[ready.Length];
            foreach(var item in stock)if(item)item.gameObject.SetActive(false);
        }
        public T Take(int budget,Vector3 position,Quaternion rotation)
        {
            if(Used>=budget)return null;
            for(int i=0;i<stock.Length;i++)
            {
                var item=stock[i];
                if(rented[i] || !item)continue;
                rented[i]=true;Used++;
                item.transform.SetPositionAndRotation(position,rotation);
                item.gameObject.SetActive(true);
                return item;
            }
            return null;
        }
        public void GiveBack(T item)
        {
            for(int i=0;i<stock.Length;i++)
            {
                if(!rented[i] || stock[i]!=item)continue;
                if(item is AudioSource sound)sound.Stop();
                if(item is ParticleSystem smoke)smoke.Stop(true,ParticleSystemStopBehavior.StopEmittingAndClear);
                item.gameObject.SetActive(false);
                rented[i]=false;Used--;
                return;
            }
        }
    }
}
