#if DEBUG || UNITY_EDITOR
using System;
using System.Collections;
using System.IO;
using Unity.Profiling;
using UnityEngine;
namespace SheruBhai
{
    public sealed class CafeTest : MonoBehaviour
    {
        string folder;
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            var args=Environment.GetCommandLineArgs();
            int i=Array.IndexOf(args,"-cafe3test");
            if(i<0 || i+1>=args.Length || Application.productName!="Sheru Cafe Three Tests")return;
            new GameObject("Cafe visit test").AddComponent<CafeTest>().folder=args[i+1];
        }
        IEnumerator Photo(string label)
        {
            yield return new WaitForEndOfFrame();
            ScreenCapture.CaptureScreenshot(Path.Combine(folder,label+".png"));
        }
        void Fail(string label){File.WriteAllText(Path.Combine(folder,"report.txt"),"FAIL "+label);Debug.LogError("CAFE3 FAIL "+label);Application.Quit(1);}
        IEnumerator Start()
        {
            Application.runInBackground=true;
            Directory.CreateDirectory(folder);
            Application.targetFrameRate=-1;
            var args=Environment.GetCommandLineArgs();
            int q=Array.IndexOf(args,"-cafeQuality");
            if(q>=0 && q+1<args.Length) QualitySettings.SetQualityLevel(int.Parse(args[q+1]),true);
            Debug.Log("CAFE3 test start "+QualitySettings.names[QualitySettings.GetQualityLevel()]);
            for(int i=0;i<600 && (!Cafe.Now||Cafe.Now.menu==null);i++) yield return null;
            var c=Cafe.Now;
            if(!c||c.menu==null){Fail("startup");yield break;}
            var game=c.game;var p=game.player;var rest=Resting.Now;
            PlayerPrefs.SetInt(c.NewsKey,0);
            if(game.Rupees<2*Cafe.Tip) game.Earn(2*Cafe.Tip,"Test");
            long money=game.Rupees;
            bool movie=Array.IndexOf(args,"-renderCafe")>=0;
            Time.captureDeltaTime=movie?1f/CafeCapture.Rate:.05f;
            var capture=movie?gameObject.AddComponent<CafeCapture>():null;
            if(movie) AudioListener.volume=0;
            bool sofa=Array.IndexOf(args,"-cafeSofa")>=0;
            var seat=rest.seats.Find(s=>s.name==(sofa?"cafe_booth_0_a":"cafe_chair_0_0"));
            if(seat==null){Fail("missing seat");yield break;}
            var offset=seat.Facing*Vector3.right*(sofa?1.39f:.53f);
            p.Teleport(seat.Ground+offset+Vector3.up*.035f,Quaternion.LookRotation(-offset));
            for(int i=0;i<44 && (i<10||rest.Offer!=seat);i++)yield return null;
            Debug.Log($"CAFE3 offer {rest.Offer?.name} ground {p.OnGround} at {p.transform.position}");
            if(rest.Offer!=seat){Fail("seat offer");yield break;}
            if(movie) {StartCoroutine(capture.Record(c,folder));yield return new WaitForSeconds(2.55f);}
            float inside=Time.realtimeSinceStartup;int startFrame=Time.frameCount;
            using var draws=ProfilerRecorder.StartNew(ProfilerCategory.Render,"Draw Calls Count");
            using var faces=ProfilerRecorder.StartNew(ProfilerCategory.Render,"Triangles Count");
            GameInput.PressKick();
            for(int i=0;i<340 && !c.menu.Open;i++)
            {
                if(c.speaking=="host_003" && i%40==0) yield return Photo("greet");
                yield return null;
            }
            if(!c.menu.Open){Fail("menu "+rest.At?.name+" "+c.phase);yield break;}
            if(sofa)
            {
                yield return Photo("sofa");
                c.Cancel();
                yield return new WaitForSeconds(.55f);
                GameInput.PressKick();
                for(int i=0;i<180 && rest.Busy;i++)yield return null;
                if(rest.Busy || c.menu.Open || c.phase!="free"){Fail("sofa exit");yield break;}
                if(movie){capture.finished=true;yield return null;yield return null;}
                Debug.Log("CAFE3 PASS sofa");
                File.WriteAllText(Path.Combine(folder,"report.txt"),"PASS sofa, greeting, menu and stand");
                Application.Quit();yield break;
            }
            c.menu.Adjust(0,1);c.menu.Adjust(0,-1);
            if(c.menu.Count!=0 || c.menu.Total!=0){Fail("remove");yield break;}
            if(movie) yield return new WaitForSeconds(1);
            for(int i=0;i<10;i++)
            {
                c.menu.Adjust(i,1);
                if(movie) yield return new WaitForSeconds(.44f);
            }
            if(movie) yield return new WaitForSeconds(.85f);
            if(c.menu.Count!=10 || c.menu.Total!=310){Fail("quantities");yield break;}
            yield return Photo("menu");
            float ordered=Time.time;
            c.Confirm();
            string last="";
            bool ate=false;
            for(int i=0;i<2900 && c.phase!="finished";i++)
            {
                if(c.phase+":"+c.speaking!=last)
                {
                    last=c.phase+":"+c.speaking;
                    Debug.Log($"CAFE3 {Time.time-ordered:F2} {last} host {c.host.root.position}");
                    if(c.speaking=="chef_001" || c.speaking=="host_010" || c.speaking=="sheru_042") yield return Photo(c.speaking);
                }
                if(movie && ate && c.phase=="meal") c.Eat(false);
                if(!ate && c.phase=="meal")
                {
                    ate=true;c.Eat(false);
                    for(int j=0;j<25;j++) yield return null;
                    yield return Photo("bite");if(!movie)c.Eat(true);
                }
                yield return null;
            }
            Debug.Log($"CAFE4 interior {(Time.frameCount-startFrame)/(Time.realtimeSinceStartup-inside):F2} fps {draws.LastValue} calls {faces.LastValue} triangles {Screen.width}x{Screen.height}");
            Debug.Log($"CAFE3 delivered {c.delivered:F2}s; billed {money-game.Rupees}");
            if(c.delivered<=0 || c.delivered>30){Fail("late service");yield break;}
            if(!c.pending || !ate || money-game.Rupees!=Cafe.Tip+c.menu.Total){Fail("bill or tip "+c.phase+" delta "+(money-game.Rupees));yield break;}
            if(movie)yield return new WaitForSeconds(.5f);
            GameInput.PressKick();
            for(int i=0;i<180 && rest.Busy;i++)yield return null;
            if(movie) yield return new WaitForSeconds(.3f);
            // Let the real walk and hinge sequence play from the seat.
            for(int i=0;i<50 && !c.InFilm;i++)yield return null;
            if(!c.InFilm){Fail("no interview");yield break;}
            if(c.game.Bank.Count<2 || c.game.Bank[0].amount!=-Cafe.Tip || c.game.Bank[1].amount!=-310){Fail("bank entries");yield break;}
            using var triangles=ProfilerRecorder.StartNew(ProfilerCategory.Render,"Triangles Count");
            using var calls=ProfilerRecorder.StartNew(ProfilerCategory.Render,"Draw Calls Count");
            using var memory=ProfilerRecorder.StartNew(ProfilerCategory.Memory,"Total Used Memory");
            int shot=-1;
            float start=Time.realtimeSinceStartup;
            int samples=0;
            var metrics=new System.Text.StringBuilder("shot,frames,wall_fps,triangles,draw_calls,used_bytes\n");
            void Report()
            {
                if(shot<0)return;
                float seconds=Time.realtimeSinceStartup-start;
                metrics.AppendLine(string.Join(",",shot,samples,Mathf.RoundToInt(samples/Mathf.Max(.001f,seconds)),
                    triangles.Valid?triangles.LastValue:-1,calls.Valid?calls.LastValue:-1,memory.Valid?memory.LastValue:-1));
            }
            for(int i=0;i<2400 && c.InFilm;i++)
            {
                if(c.news.index!=shot)
                {
                    Report();
                    shot=c.news.index;
                    start=Time.realtimeSinceStartup;samples=0;
                    Debug.Log($"CAFE3 shot {shot} {c.speaking} gap {c.news.vans.gap:F3}");
                    for(int j=0;j<14;j++){samples++;yield return null;}
                    yield return Photo("news"+shot.ToString("00"));
                }
                samples++;
                yield return null;
            }
            Report();
            File.WriteAllText(Path.Combine(folder,"shots.csv"),metrics.ToString());
            if(shot!=15 || c.InFilm || c.news.vans.gap<0 || !p.enabled || !game.follow.enabled){Fail("film end");yield break;}
            if(movie){capture.finished=true;yield return null;yield return null;}
            float gap=c.news.vans.gap;
            c.news.Begin();yield return null;c.news.End();yield return null;
            if(!p.enabled || !game.follow.enabled || !p.GetComponent<CharacterController>().enabled || !p.Fight.enabled || c.InFilm)
            {Fail("skip");yield break;}
            Debug.Log("CAFE3 PASS order, bite, payment, news, skip");
            File.WriteAllText(Path.Combine(folder,"report.txt"),"PASS visit and skip, 16 shots, delivery in "+c.delivered+" seconds. Remaining gap "+gap);
            Application.Quit();
        }
    }
}
#endif
