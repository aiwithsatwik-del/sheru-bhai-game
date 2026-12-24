#if DEBUG || UNITY_EDITOR
using System;
using System.Collections;
using System.IO;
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
            Time.captureDeltaTime=.05f;
            int clips=0;
            foreach(var l in c.lines)
                if(Resources.Load<AudioClip>("Cafe/Voices/"+l.id)) clips++;
            if(clips!=23) {Fail("voice count "+clips);yield break;}
            var seat=rest.seats.Find(s=>s.name=="cafe_chair_0_0");
            if(seat==null){Fail("missing seat");yield break;}
            var offset=seat.Facing*Vector3.right*.53f;
            p.Teleport(seat.Ground+offset+Vector3.up*.035f,Quaternion.LookRotation(-offset));
            for(int i=0;i<44 && (i<10||rest.Offer!=seat);i++)yield return null;
            Debug.Log($"CAFE3 offer {rest.Offer?.name} ground {p.OnGround} at {p.transform.position}");
            if(rest.Offer!=seat){Fail("seat offer");yield break;}
            GameInput.PressKick();
            for(int i=0;i<200 && !c.menu.Open;i++)
            {
                if(c.speaking=="host_003" && i%40==0) yield return Photo("greet");
                yield return null;
            }
            if(!c.menu.Open){Fail("menu "+rest.At?.name+" "+c.phase);yield break;}
            c.menu.Adjust(0,1);c.menu.Adjust(0,-1);
            if(c.menu.Count!=0 || c.menu.Total!=0){Fail("remove");yield break;}
            for(int i=0;i<10;i++) c.menu.Adjust(i,1);
            if(c.menu.Count!=10 || c.menu.Total!=310){Fail("quantities");yield break;}
            yield return Photo("menu");
            float ordered=Time.time;
            c.Confirm();
            string last="";
            bool ate=false;
            for(int i=0;i<1300 && c.phase!="finished";i++)
            {
                if(c.phase+":"+c.speaking!=last)
                {
                    last=c.phase+":"+c.speaking;
                    Debug.Log($"CAFE3 {Time.time-ordered:F2} {last} host {c.host.root.position}");
                    if(c.speaking=="chef_001" || c.speaking=="host_010" || c.speaking=="sheru_042") yield return Photo(c.speaking);
                }
                if(!ate && c.phase=="meal")
                {
                    ate=true;c.Eat(false);
                    for(int j=0;j<25;j++) yield return null;
                    yield return Photo("bite");c.Eat(true);
                }
                yield return null;
            }
            Debug.Log($"CAFE3 delivered {c.delivered:F2}s; billed {money-game.Rupees}");
            if(c.delivered<=0 || c.delivered>30){Fail("late service");yield break;}
            if(!c.pending || !ate || money-game.Rupees!=Cafe.Tip+c.menu.Total){Fail("bill or tip "+c.phase+" delta "+(money-game.Rupees));yield break;}
            GameInput.PressKick();
            for(int i=0;i<130 && rest.Busy;i++)yield return null;
            p.Teleport(Cafe.Door+new Vector3(0,-.20f,3.71f),Quaternion.identity);
            for(int i=0;i<50 && !c.InFilm;i++)yield return null;
            if(!c.InFilm){Fail("no interview");yield break;}
            if(c.game.Bank.Count<2 || c.game.Bank[0].amount!=-Cafe.Tip || c.game.Bank[1].amount!=-310){Fail("bank entries");yield break;}
            int shot=-1;
            for(int i=0;i<1150 && c.InFilm;i++)
            {
                if(c.news.index!=shot)
                {
                    shot=c.news.index;
                    Debug.Log($"CAFE3 shot {shot} {c.speaking} gap {c.news.vans.gap:F3}");
                    for(int j=0;j<14;j++) yield return null;
                    yield return Photo("news"+shot.ToString("00"));
                }
                yield return null;
            }
            if(shot!=15 || c.InFilm || c.news.vans.gap<0 || !p.enabled || !game.follow.enabled){Fail("film end");yield break;}
            c.news.Begin();yield return null;c.news.End();yield return null;
            if(!p.enabled || !game.follow.enabled || !p.GetComponent<CharacterController>().enabled || !p.Fight.enabled || c.InFilm)
            {Fail("skip");yield break;}
            Debug.Log("CAFE3 PASS order, bite, payment, news, skip");
            File.WriteAllText(Path.Combine(folder,"report.txt"),"PASS visit and skip, 23 voices, 16 shots, delivery in "+c.delivered+" seconds. Remaining gap "+c.news.vans.gap);
            Application.Quit();
        }
    }
}
#endif
