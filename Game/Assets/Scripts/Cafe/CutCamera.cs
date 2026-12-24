using UnityEngine;
namespace SheruBhai
{
    internal sealed class CutCamera
    {
        readonly FollowCamera follow;
        readonly Camera camera;
        readonly float lens;
        readonly bool enabled;
        readonly Pose saved;
        internal CutCamera(FollowCamera f)
        {
            follow=f;
            camera=f.GetComponent<Camera>();
            enabled=f.enabled;
            lens=camera.fieldOfView;
            saved=new Pose(f.transform.position,f.transform.rotation);
            f.enabled=false;
        }
        internal void Frame(NewsScene.Shot shot,Vector3 origin,float t)
        {
            var look=Quaternion.LookRotation(shot.aim-shot.at);
            var offset=look*new Vector3(.06f*t,0,.115f*t);
            var at=origin+shot.at+offset;
            camera.fieldOfView=shot.lens;
            camera.transform.SetPositionAndRotation(at,Quaternion.LookRotation(origin+shot.aim-at));
        }
        internal void Restore()
        {
            if(!camera || !follow) return;
            camera.fieldOfView=lens;
            follow.transform.SetPositionAndRotation(saved.position,saved.rotation);
            follow.enabled=enabled;
            if(enabled) follow.Snap();
        }
    }
}
