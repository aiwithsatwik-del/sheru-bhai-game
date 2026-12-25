using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace SheruBhai.EditorTools
{
    /// <summary>
    /// Life in the auction house: the people, the things on the stage and what is needed for the films. The house itself is a building of the
    /// town (Tools/build_auction.py, SceneBuilder.Town), and its things come from Tools/build_auction_props.py. All places are counted from
    /// its front door: x to the right when one looks out, the stage at -z.
    /// </summary>
    public class AuctionPart : MapPart
    {
        const string LensPath = "Assets/Settings/Generated/auction_lens.asset";
        const float StageTop = 1.05f;

        public override int Order => 20;

        Transform hall;
        Vector3 at;
        Quaternion stand;
        Dictionary<string, (Vector3 at, float yaw)> spots;
        Transform props;
        readonly List<Renderer> loose = new List<Renderer>();                 // drawn only while somebody can look into the hall

        public override void Build(Transform map)
        {
            var places = SceneBuilder.Places().Where(p => p.building == "auction").ToArray();
            var rooms = Object.FindObjectsByType<Rooms>().FirstOrDefault(r => r.rooms.Any(x => x.name == "auctionhall"));
            if (places.Length == 0 || rooms == null || SceneBuilder.Load("auction_props") == null)
            {
                Debug.LogWarning("SHERU: the auction house is not ready");
                return;
            }
            loose.Clear();
            hall = map;
            var chair = places.First(p => p.kind == "sheru");
            stand = Quaternion.Euler(0, chair.yaw - 180, 0);
            at = chair.at - stand * V(0, .34f, -11.75f);
            hall.SetPositionAndRotation(at, stand);
            spots = places.ToDictionary(p => p.name, p => (Quaternion.Inverse(stand) * (p.at - at), p.yaw - (chair.yaw - 180)));

            var auction = hall.gameObject.AddComponent<Auction>();
            var film = hall.gameObject.AddComponent<AuctionFilm>();
            auction.film = film;
            props = SceneBuilder.Model("auction_props", Vector3.zero, 0).transform;
            PrefabUtility.UnpackPrefabInstance(props.gameObject, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
            foreach (var g in props.GetComponentsInChildren<LODGroup>()) Object.DestroyImmediate(g);
            Stage(auction, film);
            People(auction, film);
            Lights(film);
            Object.DestroyImmediate(props.gameObject);
            var room = rooms.rooms.First(r => r.name == "auctionhall");
            room.renderers = room.renderers.Concat(loose).ToArray();
        }

        // ------------------------------------------------------------ tools

        static Vector3 V(float x, float y, float z) => new Vector3(x, y, z);

        static Transform Empty(string name, Transform parent, Vector3 at, float turn = 0)
        {
            var t = new GameObject(name).transform;
            t.SetParent(parent, false);
            t.localPosition = at;
            t.localRotation = Quaternion.Euler(0, turn, 0);
            return t;
        }

        /// <summary>One thing from the props file, with its close, medium and far version. Everything in it is counted from its own foot or handle.</summary>
        Transform Prop(string name, Transform parent, Vector3 at, float turn = 0, bool inside = true)
        {
            var o = Empty(name, parent, at, turn);
            SceneBuilder.KeepMoving(o);
            var levels = new List<Renderer>[3];
            foreach (var r in props.GetComponentsInChildren<Renderer>(true))
            {
                int cut = r.name.IndexOf("_LOD", System.StringComparison.Ordinal);
                if ((cut < 0 ? r.name : r.name.Substring(0, cut)) != "prop_" + name) continue;
                var copy = Object.Instantiate(r.gameObject);
                copy.name = r.name;
                // The model stands at 0,0,0, so this is how it lies in its own space
                copy.transform.SetParent(o, false);
                copy.transform.localPosition = r.transform.position;
                copy.transform.localRotation = r.transform.rotation;
                copy.transform.localScale = r.transform.lossyScale;
                var own = copy.GetComponent<Renderer>();
                (levels[cut < 0 ? 0 : r.name[cut + 4] - '0'] ??= new List<Renderer>()).Add(own);
                if (inside) loose.Add(own);
            }
            if (levels[0] == null) Debug.LogWarning("SHERU: auction_props has no " + name);
            if (levels[1] == null) return o;
            var group = o.gameObject.AddComponent<LODGroup>();
            float[] switches = { .3f, .1f, .004f };
            group.SetLODs(Enumerable.Range(0, 3).Where(i => levels[i] != null).Select(i => new LOD(switches[i], levels[i].ToArray())).ToArray());
            group.RecalculateBounds();
            return o;
        }

        GameObject Put(string material, Mesh mesh, Transform parent, Vector3 at, string name, bool solid = false, bool inside = true)
        {
            mesh.name = "auction_" + name;
            var o = solid ? SceneBuilder.Solid(mesh.name, mesh, material) : SceneBuilder.Show(mesh.name, mesh, material);
            o.transform.SetParent(parent, false);
            o.transform.localPosition = at;
            if (inside) loose.Add(o.GetComponent<Renderer>());
            return o;
        }

        // ------------------------------------------------------------ the stage and what is sold

        static readonly string[] Antiques = { "gramophone", "vase", "clock", "throne", "telescope", "diamond" };
        static bool OnFloor(string name) => name == "clock" || name == "throne";

        /// <summary>A small thing stands on a black pillar, a tall one on the floor.</summary>
        GameObject Antique(string name, Transform parent, Vector3 at, float turn, bool pillar, List<Transform> pendulums)
        {
            var o = Empty(name, parent, at, turn);
            SceneBuilder.KeepMoving(o);
            if (pillar && !OnFloor(name)) Prop("pedestal", o, Vector3.zero);
            var thing = Prop(name, o, V(0, pillar && !OnFloor(name) ? .92f : 0, 0));
            if (name == "clock") pendulums.Add(Prop("clock_pendulum", thing, V(0, 1.55f, 0)));
            return o.gameObject;
        }

        void Stage(Auction a, AuctionFilm f)
        {
            var pendulums = new List<Transform>();
            a.table = f.table = Prop("table", hall, V(0, StageTop, -19.5f));
            f.aim = Empty("Middle of the thing on the table", hall, V(0, StageTop + 1, -19.5f));
            a.shown = Antiques.Select(n => Antique(n, a.table, V(0, .06f, 0), 0, true, pendulums)).ToArray();
            a.owned = Antiques.Select((n, i) => Antique(n, hall, spots["auction_stand_" + i].at, spots["auction_stand_" + i].yaw, false, pendulums)).ToArray();
            f.pendulums = pendulums.ToArray();

            f.curtainLeft = Prop("curtain_left", hall, V(7.25f, StageTop, -15.85f));
            f.curtainRight = Prop("curtain_right", hall, V(-7.25f, StageTop, -15.85f));
            f.seat = Empty("Sheru's chair", hall, spots["auction_sheru"].at, 180);

            // The gold ring stands outside, in front of the steps
            a.door = Empty("Way in", hall, V(0, .06f, 4.6f), 180);
            a.marker = Empty("Gold ring", hall, V(0, .1f, 4.6f));
            SceneBuilder.KeepMoving(a.marker);
            var ring = new Shapes();
            for (int i = 0; i < 40; i++)
            {
                Vector3 On(int k, float r, float y) => V(Mathf.Cos(k * Mathf.PI / 20) * r, y, Mathf.Sin(k * Mathf.PI / 20) * r);
                ring.Quad(On(i, 1.1f, .05f), On(i, .95f, 0), On(i + 1, .95f, 0), On(i + 1, 1.1f, .05f));
                ring.Quad(On(i, 1.25f, 0), On(i, 1.1f, .05f), On(i + 1, 1.1f, .05f), On(i + 1, 1.25f, 0));
            }
            Put("light", ring.Make("ring"), a.marker, Vector3.zero, "ring", inside: false).GetComponent<Renderer>().shadowCastingMode = ShadowCastingMode.Off;
            a.parking = Enumerable.Range(0, 4).Select(i => Empty("Parking", hall, spots["auction_park_" + i].at + V(0, .05f, 0), spots["auction_park_" + i].yaw)).ToArray();

            // The leaves of the front door are already there. They open outwards.
            var leaves = Object.FindObjectsByType<SwingDoor>().Where(d => Vector3.Distance(d.transform.position, at) < 3).OrderByDescending(d => (Quaternion.Inverse(stand) * (d.transform.position - at)).x).ToArray();
            if (leaves.Length != 2) throw new System.InvalidOperationException("The auction house should have two front doors, and has " + leaves.Length);
            f.doorLeft = leaves[0].name.Contains("left") ? leaves[0].transform : leaves[1].transform;
            f.doorRight = leaves[0].name.Contains("left") ? leaves[1].transform : leaves[0].transform;
            // Daylight shines through the gaps around the leaves. In a dark hall that is a bright line, so the films put a dark sheet behind them.
            f.doorShade = Put("black", new Shapes().Box(V(0, 1.85f, 0), V(3.4f, 3.7f, .02f)).Make("shade"), hall, V(0, .2f, -.06f), "door_shade");
            f.doorShade.GetComponent<Renderer>().shadowCastingMode = ShadowCastingMode.Off;
            f.doorShade.SetActive(false);
            // With open doors the sunny wall outside shows as a white line around the frame, which only films come close enough to see
            f.doorTrim = Put("wood", new Shapes().Box(V(0, 3.515f, 0), V(2.9f, .17f, .02f)).Box(V(1.37f, 1.8f, 0), V(.16f, 3.3f, .02f)).Box(V(-1.37f, 1.8f, 0), V(.16f, 3.3f, .02f)).Make("trim"), hall, V(0, 0, -.26f), "door_trim");
            f.doorTrim.GetComponent<Renderer>().shadowCastingMode = ShadowCastingMode.Off;
            f.doorTrim.SetActive(false);
        }

        // ------------------------------------------------------------ people

        Transform crowd;

        Auction.Person Person(string id, string title, Vector3 place, float turn, bool cars = false, bool second = false)
        {
            var root = Empty(title, crowd, place, turn);
            SceneBuilder.KeepMoving(root);
            bool own = SceneBuilder.Load(id) != null;
            var body = SceneBuilder.Character(own ? id : "gorilla_bodyguard", root);
            var skins = body.GetComponentsInChildren<Renderer>(true);
            if (second && own) foreach (var r in skins) r.sharedMaterials = r.sharedMaterials.Select(m => Second(m, id)).ToArray();
            loose.AddRange(skins);
            return new Auction.Person { id = id, title = title, lovesCars = cars, root = root, clips = body.GetComponent<ClipPlayer>(), face = body.GetComponent<Face>() };
        }

        /// <summary>The same guest in other evening clothes, so nobody sees twins.</summary>
        static Material Second(Material first, string id)
        {
            var picture = AssetDatabase.LoadAssetAtPath<Texture2D>($"Assets/Art/{id}/{id}_second.png");
            if (picture == null || first == null) return first;
            string path = $"Assets/Settings/Generated/mat_{id}_second.mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m == null) AssetDatabase.CreateAsset(m = new Material(first), path);
            m.shader = first.shader;
            m.CopyPropertiesFromMaterial(first);
            m.SetTexture("_BaseMap", picture);
            EditorUtility.SetDirty(m);
            return m;
        }

        [System.Serializable]
        class Guest
        {
            public string seat, model;
            public int suit;
        }

        [System.Serializable]
        class Guests { public Guest[] guests; }

        void People(Auction a, AuctionFilm f)
        {
            crowd = a.people = Empty("People of the auction", hall, Vector3.zero);
            const float HostTurn = -14;
            var host = V(4.7f, StageTop, -17);
            Put("wood", new Shapes().Box(V(0, .08f, 0), V(1.1f, .16f, .75f)).Make("step"), hall, host, "host_step").transform.localRotation = Quaternion.Euler(0, HostTurn, 0);
            a.host = Person("auctioneer", "Auctioneer", host + V(0, .16f, 0), HostTurn);
            var desk = Prop("desk", hall, host + Quaternion.Euler(0, HostTurn, 0) * V(0, 0, .5f), HostTurn);
            SceneBuilder.Block(desk.gameObject, desk.rotation * V(0, .56f, 0), V(1.4f, 1.12f, .7f));
            f.hammerOnDesk = Prop("hammer", desk, V(.45f, 1.21f, -.135f));
            f.hammerOnDesk.localRotation = Quaternion.LookRotation(Vector3.up, Vector3.forward);
            f.hammerInHand = Prop("hammer", hall, Vector3.zero);

            Auction.Person Rival(string id, string title, string spot, bool cars = false) => Person(id, title, spots[spot].at, spots[spot].yaw, cars);
            a.rivals = new[] { Rival("tiger_bhai", "Tiger Bhai", "auction_tiger", true), Rival("kaal_bhai", "Kaal Bhai", "auction_kaal"), Rival("black_panther", "Black Panther", "auction_panther") };
            f.boards = a.rivals.Select(_ => Prop("board", hall, Vector3.zero)).ToArray();

            var list = JsonUtility.FromJson<Guests>(AssetDatabase.LoadAssetAtPath<TextAsset>("Assets/Resources/Auction/films.json").text).guests;
            a.crowd = list.Select(g => Person(g.model, "Guest", spots[g.seat].at, spots[g.seat].yaw, second: g.suit == 1))
                .Append(Person("guest_uncle", "Guest", spots["auction_vip"].at, spots["auction_vip"].yaw)).ToArray();

            // His phone: he bids without looking up
            f.phone = Empty("Phone in his hand", hall, Vector3.zero);
            SceneBuilder.KeepMoving(f.phone);
            Put("black", new Shapes().Box(Vector3.zero, V(.082f, .17f, .01f)).Make("phone"), f.phone, Vector3.zero, "phone");
            Put("light", new Shapes().Box(V(0, 0, .0052f), V(.074f, .158f, .001f)).Make("screen"), f.phone, Vector3.zero, "phone_screen");
            Put("gold", new Shapes().Box(V(-.02f, .058f, -.0055f), V(.03f, .034f, .003f)).Make("lenses"), f.phone, Vector3.zero, "phone_lenses");
        }

        // ------------------------------------------------------------ light and lens

        void Lights(AuctionFilm f)
        {
            Light Lamp(string name, Vector3 from, Vector3 to, float angle, Color color, float range)
            {
                var t = Empty(name, hall, from);
                SceneBuilder.KeepMoving(t);
                var l = t.gameObject.AddComponent<Light>();
                l.type = angle > 0 ? LightType.Spot : LightType.Point;
                if (angle > 0)
                {
                    l.spotAngle = angle;
                    l.innerSpotAngle = angle * .45f;
                    t.localRotation = Quaternion.LookRotation(to - from);
                }
                l.color = color;
                l.range = range;
                l.intensity = 0;
                l.shadows = LightShadows.None;
                l.enabled = false;
                return l;
            }
            Color warm = new Color(1, .86f, .66f), gold = new Color(1, .74f, .38f), cool = new Color(.86f, .92f, 1);
            var head = V(0, 1.5f, -11.75f);
            f.spot = Lamp("Light on Sheru", V(1.9f, 5.4f, -14.9f), head, 34, warm, 9);
            f.rim = Lamp("Light behind Sheru", V(-1.1f, 4.4f, -8.7f), head + V(0, .1f, 0), 40, gold, 7);
            f.stage = Lamp("Stage light", V(2.6f, 5.6f, -13.4f), V(0, 1.7f, -19.5f), 58, new Color(1, .94f, .84f), 13);
            f.stageBack = Lamp("Light behind the stage", V(-4.2f, 6.6f, -22.6f), V(0, 1.6f, -19.4f), 66, cool, 11);
            f.doorway = Lamp("Light from the door", V(0, 3.4f, 2.6f), V(0, 1, -5.5f), 64, new Color(1, .84f, .6f), 15);
            f.portrait = Lamp("Portrait light", V(0, 3, -9), V(0, 1.3f, -11), 58, warm, 6);
            f.fillLeft = Lamp("Soft light on the guests, left", V(5.2f, 4.6f, -13.6f), V(4, 1, -8), 96, warm, 14);
            f.fillRight = Lamp("Soft light on the guests, right", V(-5.2f, 4.6f, -13.6f), V(-4, 1, -8), 96, warm, 14);
            f.flash = Lamp("Camera flash", V(0, 1.5f, -8), Vector3.zero, 0, cool, 8);

            AssetDatabase.DeleteAsset(LensPath);
            var profile = ScriptableObject.CreateInstance<VolumeProfile>();
            AssetDatabase.CreateAsset(profile, LensPath);
            var focus = profile.Add<DepthOfField>();
            focus.name = "DepthOfField";
            AssetDatabase.AddObjectToAsset(focus, profile);
            focus.mode.Override(DepthOfFieldMode.Bokeh);
            focus.focusDistance.Override(2);
            focus.focalLength.Override(75);
            focus.aperture.Override(3.4f);
            EditorUtility.SetDirty(profile);
            AssetDatabase.SaveAssets();
            f.lens = Empty("Lens of the film camera", hall, Vector3.zero).gameObject.AddComponent<Volume>();
            f.lens.isGlobal = true;
            f.lens.priority = 10;
            f.lens.weight = 0;
            f.lens.sharedProfile = profile;
        }
    }
}
