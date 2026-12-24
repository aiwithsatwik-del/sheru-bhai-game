#if DEBUG || UNITY_EDITOR
using System.Collections;
using System.IO;
using UnityEngine;
namespace SheruBhai
{
    // Frame-accurate silent editorial master and a cue log for the voice session.
    [DefaultExecutionOrder(80)]
    internal sealed class CafeCapture : MonoBehaviour
    {
        internal const int Rate=24;
        internal bool finished;
        internal int frame;
        string lastPhase;
        int first;
        void LateUpdate()
        {
            var c=Cafe.Now;
            if(!c || c.InFilm || finished || frame==0)return;
            if(lastPhase!=c.phase){lastPhase=c.phase;first=frame;}
            float t=(frame-first)/(float)Rate;
            var cam=c.game.follow.transform;
            // Ease closer during the exchange, then stay with the actor speaking.
            if(c.speaking=="host_007")
            {
                var target=c.host.root.position+Vector3.up*1.18f;
                var eye=target+new Vector3(1.62f,.42f,1.13f);
                cam.SetPositionAndRotation(eye,Quaternion.LookRotation(target-eye));
            }
            else if(c.phase=="menu")
                cam.position+=cam.right*(-.76f)+cam.forward*.42f;
            else if(c.phase=="welcome" || c.phase=="tip" || c.phase=="bill" || c.phase=="meal" || c.speaking=="host_010")
            {
                float push=c.phase=="meal"?1.17f+.14f*Mathf.Sin(.55f*t):.88f;
                float side=c.phase=="meal"?-.11f+.37f*Mathf.Cos(.38f*t):-.38f;
                if(c.phase=="welcome")
                {
                    float k=Mathf.SmoothStep(0,1,t/2.9f);side*=k;push*=k;
                }
                cam.position+=cam.right*side+cam.forward*push+Vector3.up*.13f;
            }
        }
        internal IEnumerator Record(Cafe c,string folder)
        {
            c.menu.rendering=true;
            Hud.Now.Extra.parent.style.display=UnityEngine.UIElements.DisplayStyle.None;
            var dir=Directory.CreateDirectory(Path.Combine(folder,"frames")).FullName;
            var end=new WaitForEndOfFrame();
            using var csv=new StreamWriter(Path.Combine(folder,"timeline.csv"));
            csv.WriteLine("frame,cue,phase,shot");
            string prev=null;
            var still=new Texture2D(Screen.width,Screen.height,TextureFormat.RGB24,false);
            var area=new Rect(0,0,Screen.width,Screen.height);
            while(!finished && frame<Rate*190)
            {
                yield return end;
                string now=c.speaking+","+c.phase+","+(c.InFilm?c.news.index:-1);
                if(prev!=now)
                {
                    prev=now;csv.WriteLine(frame+","+now);csv.Flush();
                }
                still.ReadPixels(area,0,0,false);
                File.WriteAllBytes(Path.Combine(dir,frame.ToString("D5")+".jpg"),still.EncodeToJPG(96));
                frame++;
            }
            csv.WriteLine(frame+",,end,-1");
            Destroy(still);
        }
    }
}
#endif
