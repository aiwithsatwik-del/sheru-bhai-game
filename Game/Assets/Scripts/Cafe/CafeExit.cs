using System.Collections.Generic;
using UnityEngine;
namespace SheruBhai
{
    // Lead into the interview through the working double doors.
    internal sealed class CafeExit
    {
        readonly Cafe c;
        readonly Player p;
        readonly Transform hero;
        readonly List<Vector3> path;
        readonly NewsScene.Shot view=new NewsScene.Shot();
        readonly Vector3 stop=Cafe.Door-Vector3.forward*.68f;
        readonly Vector3 outside=Cafe.Door+Vector3.forward*3.45f;
        int next;
        float reach,elapsed,walking;
        bool opened;
        SwingDoor left,right;
        public CafeExit(Cafe cafe,CafeGrid grid)
        {
            c=cafe;p=c.game.player;hero=p.transform;
            path=grid.Path(hero.position,stop);
            path.Add(stop);
            p.clips.Play(.18f,"walk","idle");
        }
        public bool Tick()
        {
            float dt=Time.deltaTime;
            elapsed+=dt;
            if(next<path.Count)
            {
                float distance=1.5f*dt;
                while(next<path.Count && distance>0)
                {
                    Vector3 target=path[next],step=target-hero.position;
                    hero.position=Vector3.MoveTowards(hero.position,target,distance);
                    distance-=step.magnitude;
                    step.y=0;
                    if(step.sqrMagnitude>.0001f) hero.rotation=Quaternion.RotateTowards(hero.rotation,Quaternion.LookRotation(step),dt*300);
                    if(distance>=0)next++;
                }
                if(next==path.Count)p.clips.Play(.2f,"idle","breathing");
            }
            else
            {
                hero.rotation=Quaternion.RotateTowards(hero.rotation,Quaternion.identity,dt*240);
                reach+=dt;
                if(!left && !opened)
                {
                    left=SwingDoor.Closest(stop,1.9f);
                    right=left?left.Partner():null;
                    if(right && left.Handle(stop).x>right.Handle(stop).x)(left,right)=(right,left);
                }
                if(!opened && reach>=.60f)
                {
                    opened=true;
                    if(left)left.Use(true,stop);
                    if(right)right.Use(true,stop);
                    Debug.Log($"CAFE3 door push {left} {right}");
                }
                if(reach>1.18f)
                {
                    if(walking==0)p.clips.Play(.19f,"walk","idle");
                    walking+=dt;
                    var at=Vector3.MoveTowards(hero.position,new Vector3(outside.x,hero.position.y,outside.z),dt*1.5f);
                    if(Physics.Raycast(at+Vector3.up*.54f,Vector3.down,out var hit,1.1f,Physics.DefaultRaycastLayers,QueryTriggerInteraction.Ignore))
                        at.y=Mathf.MoveTowards(at.y,hit.point.y+.015f,dt*1.4f);
                    hero.position=at;
                }
            }
            if(elapsed>.74f)
            {
                var target=walking>1.48f?Cafe.Door+new Vector3(-.52f,0,1.1f):walking>.76f?Cafe.Door+new Vector3(-.38f,0,-.26f):Cafe.Door+new Vector3(-1.21f,.01f,-1.30f);
                var h=c.host.root;
                var delta=target-h.position;
                var dir=delta.magnitude>.14f?delta:hero.position-h.position;
                dir.y=0;
                if(dir.sqrMagnitude>.001f)h.rotation=Quaternion.RotateTowards(h.rotation,Quaternion.LookRotation(dir),dt*270);
                if(delta.magnitude>.04f)
                {
                    h.position=Vector3.MoveTowards(h.position,target,dt*2.15f);
                    c.host.PoseAt("sprint",elapsed*2.15f/4.5f);
                }
                else c.host.PoseAt("serve_one",1.54f,false);
            }
            return hero.position.z>=outside.z-.01f;
        }
        public void Frame(CutCamera camera)
        {
            var at=hero.position;
            bool front=walking>.04f;
            var target=at+Vector3.up*1.15f;
            if(front)
            {
                view.at=Cafe.Door+new Vector3(1.36f,1.12f,5.71f);
                view.aim=target+Vector3.up*.13f;view.lens=48;
            }
            else
            {
                view.at=at+new Vector3(-1.37f,1.55f,-1.96f);
                view.aim=target+Vector3.forward*.54f;view.lens=54;
            }
            camera.Frame(view,Vector3.zero,0);
            float contact=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.20f,.58f,reach))*
                (1-Mathf.SmoothStep(0,1,Mathf.InverseLerp(.70f,1.22f,reach)));
            if(contact>0)
            {
                if(left)c.Reach(false,left.Handle(stop)-Vector3.forward*.085f+Vector3.up*.17f,contact);
                if(right)c.Reach(true,right.Handle(stop)-Vector3.forward*.085f+Vector3.up*.17f,contact);
            }
        }
    }
}
