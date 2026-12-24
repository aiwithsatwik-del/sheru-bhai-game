using System;
using System.Collections;
using System.IO;
using UnityEngine;

namespace SheruBhai
{
    // Explicit command-line test only. Set -restquick for one pass.
    [DefaultExecutionOrder(1000)]
    public sealed class RestTest : MonoBehaviour
    {
        string folder;
        int failed, passes;
        bool quick, tables;
        Transform hips, left, right;
        SkinnedMeshRenderer suit;
        Mesh skin;
        readonly System.Collections.Generic.List<Vector3> vertices = new System.Collections.Generic.List<Vector3>();
        float contact;
        bool sample;
        float hipY, leftY, rightY;

        void LateUpdate()
        {
            if (hips == null) return;
            hipY = hips.position.y;
            leftY = left.position.y;
            rightY = right.position.y;
            if (!sample) return;
            sample = false;
            suit.BakeMesh(skin);
            skin.GetVertices(vertices);
            var toPlayer = Game.Instance.player.transform.worldToLocalMatrix * suit.transform.localToWorldMatrix;
            contact = 1f;
            foreach (var v in vertices)
            {
                Vector3 p = toPlayer.MultiplyPoint3x4(v);
                if (Mathf.Abs(p.x) < .35f && p.z < -.27f && p.z > -.64f)
                    contact = Mathf.Min(contact, p.y);
            }
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Wake()
        {
            var args = Environment.GetCommandLineArgs();
            int i = Array.IndexOf(args, "-resttest");
            if (i < 0 || i+1 >= args.Length) return;
            var test = new GameObject("Seat checks").AddComponent<RestTest>();
            test.folder = args[i+1];
            test.tables = Array.IndexOf(args, "-resttables") >= 0;
            test.quick = Array.IndexOf(args, "-restquick") >= 0;
        }

        IEnumerator Start()
        {
            Directory.CreateDirectory(folder);
            Application.runInBackground = true;
            Time.captureDeltaTime = .05f;
            Application.targetFrameRate = -1;
            var test = Run();
            while (true)
            {
                try { if (!test.MoveNext()) break; }
                catch (Exception e) { Debug.LogException(e); failed++; break; }
                yield return test.Current;
            }
            Debug.Log($"REST finished {passes} passed, {failed} failed");
#if UNITY_EDITOR
            UnityEditor.EditorApplication.Exit(failed == 0 ? 0 : 1);
#else
            Application.Quit(failed == 0 ? 0 : 1);
#endif
        }

        void Capture(Camera cam, string name)
        {
            if (SystemInfo.graphicsDeviceType == UnityEngine.Rendering.GraphicsDeviceType.Null) return;
            var old = RenderTexture.active;
            var target = cam.targetTexture;
            var rt = RenderTexture.GetTemporary(960, 540, 24);
            cam.targetTexture = rt;
            cam.Render();
            RenderTexture.active = rt;
            var image = new Texture2D(960, 540, TextureFormat.RGB24, false);
            image.ReadPixels(new Rect(0,0,960,540),0,0);
            File.WriteAllBytes(Path.Combine(folder,name+".jpg"),image.EncodeToJPG(93));
            cam.targetTexture = target;
            RenderTexture.active = old;
            RenderTexture.ReleaseTemporary(rt);
            Destroy(image);
        }

        IEnumerator Run()
        {
            yield return null;
            var p = Game.Instance.player;
            var rest = Resting.Now;
            var ctrl = p.GetComponent<CharacterController>();
            var anim = p.model.GetComponent<Animator>();
            foreach (var mesh in p.model.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                if (mesh.sharedMesh && (suit == null || mesh.sharedMesh.vertexCount > suit.sharedMesh.vertexCount))
                    suit = mesh;
            skin = new Mesh();
            Debug.Log($"REST contact mesh {suit.name} {suit.sharedMesh.vertexCount}");
            // Headless Play mode has no visible skinned meshes.
            anim.cullingMode = AnimatorCullingMode.AlwaysAnimate;
            hips = anim.GetBoneTransform(HumanBodyBones.Hips);
            left = anim.GetBoneTransform(HumanBodyBones.LeftFoot);
            right = anim.GetBoneTransform(HumanBodyBones.RightFoot);
            foreach (string clip in new[] { "sit_idle", "sit_down", "sit_get_up", "sit_relaxed", "throne_idle", "sit_nod" })
                if (!p.clips.Has(clip)) throw new Exception("Missing " + clip);
            using var csv = new StreamWriter(Path.Combine(folder,"cycles.csv")) { AutoFlush = true };
            csv.WriteLine("seat,cycle,route,hipErrorCm,leftFootErrorCm,rightFootErrorCm,exitStepCm,pausedDriftMm,result");
            var suite = tables ? new[] { "cafe_booth_0_a", "cafe_chair_0_0", "cafe_bench_0", "cafe_veranda_0_a", "cafe_stool_0" } :
                new[] { "living_seat_7", "throne", "cinema_seat_2_1", "kitchen_stool_0", "pool_lounger_0", "court_bench_left" };
            foreach (var name in suite)
            {
                var seat = rest.seats.Find(s => s.name == name);
                if (seat == null) throw new Exception("Missing " + name);
                Debug.Log($"REST {name} {seat.at} floor {seat.floor} {seat.type}");
                Vector3 offset = name.StartsWith("kitchen_stool") ? Vector3.right*.67f : seat.Forward*.92f;
                Vector3 rightSide = seat.Facing * Vector3.right;
                if (name.StartsWith("cafe_booth")) offset = rightSide*1.4f;
                if (name.StartsWith("cafe_chair")) offset = rightSide*.53f;
                if (name.StartsWith("cafe_bench")) offset = seat.Forward*.75f - rightSide*.7f;
                if (name.StartsWith("cafe_stool")) offset = -rightSide*.70f - seat.Forward*.68f;
                p.Teleport(seat.Ground + offset + Vector3.up*.035f, Quaternion.LookRotation(-offset));
                for (int tick=0; tick<8; tick++) yield return null;
                for (int cycle = 1; cycle <= (quick ? 1 : 20); cycle++)
                {
                    for (int t=0; t<6; t++) yield return null;
                    for (int t=0; t<35 && rest.Offer != seat; t++) yield return null;
                    if (rest.Offer != seat)
                    {
                        Debug.LogError($"REST no offer at {name} #{cycle}, offered {rest.Offer?.name} at {p.transform.position}, ground {p.OnGround}, near {p.Nearby} door {p.NearDoor}");
                        csv.WriteLine($"{name},{cycle},,,,,,,FAIL offer");
                        failed++;
                        break;
                    }
                    if (cycle == 1) Debug.Log($"REST start {name} {p.transform.position} forward {seat.Forward} ground {p.OnGround}");
                    GameInput.PressKick();
                    for (int t=0; t<130 && rest.At == null; t++) yield return null;
                    if (rest.At != seat)
                    {
                        Debug.LogError($"REST did not sit {name} #{cycle} at {p.transform.position} via {rest.Route} {rest.Approach}");
                        csv.WriteLine($"{name},{cycle},{rest.Route},,,,,,FAIL approach");
                        failed++;
                        break;
                    }
                    for (int t=0; t<20; t++) yield return null;
                    if (tables && cycle == 1)
                    {
                        float yaw = seat.yaw + (name.Contains("stool") ? -85 : name.Contains("veranda") ? -70 :
                            name.Contains("booth") ? -90 : name.Contains("bench") ? 147 : 143);
                        GameInput.TouchLook = new Vector2(Mathf.DeltaAngle(p.follow.Yaw, yaw), name.Contains("stool") ? -30 : 0);
                        for (int i=0; i<18; i++) yield return null;
                        Capture(p.follow.GetComponent<Camera>(), name);
                    }
                    sample = true;
                    yield return null;
                    float hip = (p.transform.position.y + contact - seat.at.y)*100;
                    float ankle = seat.floor + .105f + (seat.type == "stool" ? .25f : 0);
                    float l = (leftY-ankle)*100, r = (rightY-ankle)*100;
                    float drift = 0;
                    if (cycle == 1)
                    {
                        p.PhoneOut = true;
                        Game.Instance.Pause(true);
                        yield return null;
                        float start = hipY;
                        for (int t=0; t<100; t++)
                        {
                            yield return null;
                            drift = Mathf.Max(drift, Mathf.Abs(hipY-start)*1000);
                        }
                        p.PhoneOut = false;
                        Game.Instance.Pause(false);
                        yield return null;
                    }
                    if (cycle == 1 && seat.type == "seat" && !rest.Do("sit_idle", .6f))
                        throw new Exception("Seated clip request failed");
                    if (cycle % 2 == 1) GameInput.PressKick();
                    else GameInput.PressJump();
                    for (int t=0; t<80 && rest.Busy; t++) yield return null;
                    float exit = p.transform.position.y;
                    // In the narrow aisle, walking away can leave the 1.5 m
                    // interaction range. Repeat exits in place there. The
                    // six walk-test seats keep their movement check.
                    GameInput.TouchMove = tables ? Vector2.zero : Vector2.up*.25f;
                    for (int t=0; t<4; t++) yield return null;
                    GameInput.TouchMove = Vector2.zero;
                    float step = (p.transform.position.y-exit)*100;
                    bool okay = ctrl.enabled && !rest.Busy && p.follow.Own == null && !Hud.Now.HideWalk && p.OnGround &&
                        Mathf.Abs(step)<3 && drift<.5f && Mathf.Abs(hip)<3 && Mathf.Abs(l)<2 && Mathf.Abs(r)<2;
                    string row = FormattableString.Invariant($"{name},{cycle},{rest.Route},{hip:F2},{l:F2},{r:F2},{step:F2},{drift:F3},{(okay ? "PASS" : "FAIL")}");
                    csv.WriteLine(row);
                    if (cycle==1 || !okay) Debug.Log("REST " + row);
                    if (!okay) { failed++; break; }
                    passes++;
                    p.transform.rotation = Quaternion.LookRotation(Vector3.ProjectOnPlane(seat.Ground - p.transform.position, Vector3.up));
                }
            }
            Destroy(skin);
        }
    }
}
