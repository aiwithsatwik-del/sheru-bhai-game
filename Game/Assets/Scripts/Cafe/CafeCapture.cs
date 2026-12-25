#if DEBUG || UNITY_EDITOR
using System.Collections;
using System.IO;
using UnityEngine;
namespace SheruBhai
{
    // Frame-accurate picture and the cue sheet consumed by mix_visit.py.
    [DefaultExecutionOrder(80)]
    internal sealed class CafeCapture : MonoBehaviour
    {
        internal const int Rate=24;
        internal bool finished;
        internal int frame;
        internal IEnumerator Record(Cafe c,string folder)
        {
            c.menu.rendering=true;
            Hud.Now.Extra.parent.style.display=UnityEngine.UIElements.DisplayStyle.None;
            var dir=Directory.CreateDirectory(Path.Combine(folder,"frames")).FullName;
            var end=new WaitForEndOfFrame();
            using var csv=new StreamWriter(Path.Combine(folder,"timeline.csv"));
            csv.WriteLine("frame,cue,phase,shot");
            using var audit=new StreamWriter(Path.Combine(folder,"contacts.csv"));
            audit.WriteLine("frame,shot,wrist_error,tray_delta,hand_in_table,body_in_table,seat_back,garment_clearance");
            var rig=c.game.player.model.GetComponent<Animator>();
            var chair=Resting.Now.Offer;
            var mesh=new Mesh();
            var verts=new System.Collections.Generic.List<Vector3>();
            var skins=rig.GetComponentsInChildren<SkinnedMeshRenderer>();
            var left=rig.GetBoneTransform(HumanBodyBones.LeftMiddleProximal);
            var right=rig.GetBoneTransform(HumanBodyBones.RightMiddleProximal);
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
                // Flag candidates for visual inspection. Bands deliberately exclude
                // tabletop contact, the seat cushion and the lower half of the apron.
                int body=0,back=0,hands=0;
                float gap=99;
                if(chair!=null && !c.InFilm && chair.name.StartsWith("cafe_chair_"))
                {
                    var origin=chair.Ground+chair.Forward*.78f;
                    var rightAxis=chair.Facing*Vector3.right;
                    var axis=chair.Forward;
                    bool Inside(Vector3 d)=>d.y>.709f && d.y<.747f && d.x*d.x+d.z*d.z<.4f*.4f;
                    if(left && Inside(left.position-origin))hands++;
                    if(right && Inside(right.position-origin))hands++;
                    foreach(var skin in skins)
                    {
                        if(!skin.enabled || !skin.gameObject.activeInHierarchy || !skin.sharedMesh)continue;
                        skin.BakeMesh(mesh);
                        mesh.GetVertices(verts);
                        var world=skin.localToWorldMatrix;
                        foreach(var local in verts)
                        {
                            var v=world.MultiplyPoint3x4(local);
                            if(Inside(v-origin))body++;
                            var delta=v-chair.Ground;
                            if(delta.y>.61f && delta.y<.9f && Mathf.Abs(Vector3.Dot(delta,rightAxis))<.17f &&
                               Mathf.Abs(Vector3.Dot(delta,axis)+.20f)<.018f)back++;
                            if(v.y>chair.floor+.70f && v.y<chair.floor+1.5f)
                                gap=Mathf.Min(gap,(v-c.host.root.position-Vector3.up*(v.y-c.host.root.position.y)).sqrMagnitude);
                        }
                    }
                }
                audit.WriteLine(string.Join(",",frame,c.view,c.GripError,c.TrayHeight,hands,body,back,Mathf.Sqrt(gap)));
                still.ReadPixels(area,0,0,false);
                File.WriteAllBytes(Path.Combine(dir,frame.ToString("D5")+".jpg"),still.EncodeToJPG(96));
                frame++;
            }
            csv.WriteLine(frame+",,end,-1");
            Destroy(still);Destroy(mesh);
        }
    }
}
#endif
