using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace SheruBhai.EditorTools
{
    /// <summary>
    /// The cars the owner brought (G152, and the P1 of G310). TEST VERSIONS ONLY: their licences forbid earning money with them, so
    /// their models, pictures and prefabs are never in the repository, and a car without its folder in Assets/Art is left out.
    /// Everything that makes one car different from another is in the table below. Door, handle and steering wheel come from the
    /// car's own .json file. Their prefabs lie in Resources/Cars, so the game loads a car only when it is called.
    /// </summary>
    public static partial class SceneBuilder
    {
        internal const string CalledCars = "Assets/Resources/Cars/";

        class Extra
        {
            public string name, title, cheat;
            public float size, recline;                                     // Sheru in it, tried out with Tools/driver_fit.py
            public Vector3 seat, hips, ankle;
            public Vector3 body, bodySize, top, topSize;                    // the two boxes it hits things with
            public float shown = 17;                                        // how far its front wheels turn inside their arches
            public float speed = 58, power = 14, steering = 2.8f;           // m/s, m/s2, and how quickly it answers
            public float front = .92f, rear = .8f, hold = 17, rearHold = 16, slide = .16f;      // grip, the most it can hold, and grip with the handbrake
            public float springs = 32, damping = 3.6f, travel = .35f, rest = .12f, balance = .25f;
            public float door = 1;                                          // weight of the door
            public float distance = 6.4f, height = 1.5f;                    // camera
        }

        static readonly Extra[] Extras =
        {
            new Extra                       // fast and sharp
            {
                name = "car_bijli", title = "Bijli", cheat = "024", size = .84f, recline = 14,
                seat = new Vector3(.344f, -.06f, .11f), hips = new Vector3(.344f, .27f, .19f), ankle = new Vector3(.13f, .235f, .79f),
                body = new Vector3(0, .56f, .15f), bodySize = new Vector3(1.94f, .48f, 4.7f), top = new Vector3(0, .98f, -.2f), topSize = new Vector3(1.3f, .4f, 1.8f),
                speed = 64, power = 17, steering = 3.4f, front = .95f, rear = .84f, hold = 19, rearHold = 17.5f
            },
            new Extra                       // the highest top speed, calm
            {
                name = "car_samrat", title = "Samrat", cheat = "025", size = .85f, recline = 14,
                seat = new Vector3(.365f, -.08f, .16f), hips = new Vector3(.365f, .25f, .24f), ankle = new Vector3(.13f, .23f, .8f),
                body = new Vector3(0, .55f, .08f), bodySize = new Vector3(1.96f, .46f, 4.6f), top = new Vector3(0, .96f, -.15f), topSize = new Vector3(1.3f, .4f, 1.8f),
                speed = 72, power = 15.5f, steering = 2.6f, rear = .84f
            },
            new Extra                       // the most grip, for corners
            {
                name = "car_cheetah", title = "Cheetah", cheat = "026", size = .72f, recline = 20, shown = 10,
                seat = new Vector3(.424f, -.11f, -.02f), hips = new Vector3(.424f, .225f, .06f), ankle = new Vector3(.115f, .25f, .56f),
                body = new Vector3(0, .53f, .02f), bodySize = new Vector3(1.96f, .42f, 4.65f), top = new Vector3(0, .88f, -.15f), topSize = new Vector3(1.2f, .34f, 1.7f),
                speed = 63, power = 16, steering = 3.1f, front = .98f, rear = .93f, hold = 23, rearHold = 22, slide = .24f
            },
            new Extra                       // light and quick
            {
                name = "car_angaar", title = "Angaar", cheat = "027", size = .86f, recline = 13,
                seat = new Vector3(.32f, -.07f, .14f), hips = new Vector3(.32f, .265f, .22f), ankle = new Vector3(.12f, .235f, .82f),
                body = new Vector3(0, .555f, .14f), bodySize = new Vector3(1.92f, .47f, 4.5f), top = new Vector3(0, .97f, -.12f), topSize = new Vector3(1.3f, .4f, 1.8f),
                speed = 61, power = 18, steering = 3.2f, door = .92f
            },
            new Extra                       // its back slides easily
            {
                name = "car_badshah", title = "Badshah", cheat = "028", size = .86f, recline = 12,
                seat = new Vector3(.369f, .08f, -.18f), hips = new Vector3(.369f, .41f, -.1f), ankle = new Vector3(.13f, .33f, .52f),
                body = new Vector3(0, .6f, -.1f), bodySize = new Vector3(1.88f, .56f, 4.7f), top = new Vector3(0, 1.11f, -.4f), topSize = new Vector3(1.3f, .42f, 2.2f),
                speed = 57, power = 15, front = .94f, rear = .62f, rearHold = 11.5f, slide = .1f, door = 1.05f
            },
            new Extra                       // long, heavy and soft
            {
                name = "car_nawab", title = "Nawab", cheat = "029", size = .88f, recline = 12,
                seat = new Vector3(.389f, .25f, .01f), hips = new Vector3(.389f, .58f, .09f), ankle = new Vector3(.13f, .4f, .65f),
                body = new Vector3(0, .65f, -.15f), bodySize = new Vector3(1.9f, .62f, 5.4f), top = new Vector3(0, 1.22f, -.4f), topSize = new Vector3(1.35f, .54f, 2.7f),
                speed = 56, power = 10.5f, steering = 2.1f, springs = 25, damping = 3.1f, rest = .075f, door = 1.4f, distance = 7.3f, height = 1.7f
            },
            new Extra                       // slow and high, on long soft springs
            {
                name = "car_pahadi", title = "Pahadi", cheat = "030", size = .86f, recline = 10,
                seat = new Vector3(.384f, .63f, .04f), hips = new Vector3(.384f, .96f, .12f), ankle = new Vector3(.13f, .72f, .62f),
                body = new Vector3(0, .92f, -.26f), bodySize = new Vector3(1.86f, .74f, 5.4f), top = new Vector3(0, 1.64f, .1f), topSize = new Vector3(1.45f, .7f, 2),
                shown = 24, speed = 40, power = 12.5f, steering = 2.4f, front = .9f, rear = .86f, hold = 14, rearHold = 13.5f,
                springs = 24, damping = 2.8f, travel = .45f, rest = .11f, balance = .4f, door = .8f, distance = 7.4f, height = 2.1f
            },
            new Extra                       // fast, with very good grip. Its places are from the thread that made it light
            {
                name = "car_p1", title = "Pavan", cheat = "031", size = .74f, recline = 16,
                seat = new Vector3(.319f, -.03f, .13f), hips = new Vector3(.319f, .30f, .23f), ankle = new Vector3(.12f, .24f, .75f),
                body = new Vector3(0, .545f, .06f), bodySize = new Vector3(1.92f, .45f, 4.7f), top = new Vector3(0, .92f, -.1f), topSize = new Vector3(1.3f, .36f, 1.8f),
                speed = 66, power = 16.5f, steering = 3, front = .96f, rear = .9f, hold = 21, rearHold = 20
            }
        };

        /// <summary>Those whose files are on this computer.</summary>
        internal static IEnumerable<string> OwnersCars => Extras.Select(e => e.name).Where(n => Load(n) != null);

        internal static string PrefabPath(string name) => (Extras.Any(e => e.name == name) ? CalledCars : Made) + name + ".prefab";

        /// <summary>Makes the prefabs and the list for garage, cheats and credits.</summary>
        static ExtraCar[] BringCars()
        {
            foreach (var e in Extras) if (Load(e.name) == null) AssetDatabase.DeleteAsset(CalledCars + e.name + ".prefab");
            var ready = Extras.Where(e => Load(e.name) != null).ToArray();
            foreach (var e in ready)
            {
                CarPrefab(e.name);
                Debug.Log("SHERU: the car " + e.title + " is there");
            }
            return ready.Select(e => new ExtraCar { file = e.name, title = e.title, cheat = e.cheat, credit = Credit(e.name) }).ToArray();
        }

#pragma warning disable 0649
        /// <summary>car_NAME.json: metres, x right, y up, z forward. The handle is counted from the hinge.</summary>
        [System.Serializable]
        class CarData
        {
            public float[] steering_axis, door_axis, door_handle;
            public float steering_radius;
        }
#pragma warning restore 0649

        /// <summary>Before its model is put in, because the arches are opened for these springs and this steering.</summary>
        static void Setup(Car car, Extra e)
        {
            car.steeringShown = e.shown;
            car.topSpeed = e.speed;
            car.power = e.power;
            car.steerSpeed = e.steering;
            car.gripFront = e.front;
            car.gripRear = e.rear;
            car.holdFront = e.hold;
            car.holdRear = e.rearHold;
            car.gripSlide = e.slide;
            car.spring = e.springs;
            car.damper = e.damping;
            car.springLength = e.travel;
            car.springRest = e.rest;
            car.balance = e.balance;
            car.doorWeight = e.door;
            car.cameraDistance = e.distance;
            car.cameraHeight = e.height;
        }

        static void Furnish(GameObject o, Car car, Extra e)
        {
            car.hidesDriver = false;
            car.seat.localPosition = e.seat;
            car.seat.localScale = Vector3.one * e.size;
            car.cabin.hips = e.hips;
            car.cabin.ankle = e.ankle;
            car.cabin.recline = e.recline;
            Bumper(o, e.body, e.bodySize);
            Bumper(o, e.top, e.topSize);
            string places = "Assets/Art/" + e.name + "/" + e.name + ".json";
            if (!File.Exists(places)) return;
            var d = JsonUtility.FromJson<CarData>(File.ReadAllText(places));
            if (d.steering_axis?.Length == 3) car.cabin.wheelAxis = V(d.steering_axis).normalized;
            if (d.steering_radius > 0) car.cabin.wheelRadius = d.steering_radius;
            if (d.door_axis?.Length == 3 && d.door_handle?.Length == 3) CarDoor(car, V(d.door_axis), V(d.door_handle), e.name == "car_p1" ? 60 : 0);
        }

        /// <summary>The opening he climbs through, measured on the door: its sill, how far out that is, and its upper edge.</summary>
        static void DoorWay(Car car)
        {
            var part = car.door.GetComponentsInChildren<MeshFilter>(true).OrderBy(f => f.name).First();
            var turn = car.transform.worldToLocalMatrix * part.transform.localToWorldMatrix;
            var points = part.sharedMesh.vertices.Select(v => turn.MultiplyPoint3x4(v)).ToArray();
            float low = points.Min(p => p.y);
            var sides = points.Where(p => p.y < low + .25f).Select(p => p.x).OrderBy(x => x).ToArray();
            car.cabin.sill = low;
            car.cabin.sillSide = sides[(int)(sides.Length * .9f)];
            car.cabin.roof = points.Max(p => p.y) + .03f;
        }

        /// <summary>
        /// Lamps, grilles and rims of one car ("Car detail"), or a car whose whole paint is a picture: "Car_p1_medium" uses
        /// car_p1_medium_basecolor.png and the others beside it. Null when the car has no pictures of that name.
        /// </summary>
        static Material CarPictures(string model, string name)
        {
            if (!model.StartsWith("car_")) return null;
            string set = name == "car detail" ? model + "_detail" : name.StartsWith(model) ? name : null;
            if (set == null) return null;
            if (set.EndsWith("glass")) return Mat("car glass");
            string start = $"Assets/Art/{model}/{set}_", own = model + " pictures " + set;
            if (materials.TryGetValue(own, out var found)) return found;
            if (!File.Exists(start + "basecolor.png"))
            {
                Debug.LogWarning($"SHERU: {model} has no pictures {set}");
                return Mat(set.Contains("detail") ? "car rubber" : "car gloss");
            }
            var m = New(own, "Universal Render Pipeline/Lit");
            m.SetColor("_BaseColor", Color.white);
            m.SetFloat("_Smoothness", .6f);
            Pictures(m, start);
            Glow(m, start);
            if (set == model || set == model + "_medium" || set == model + "_far") m.SetFloat("_Cull", 0);      // the roof is seen from inside too
            return materials[own] = m;
        }
    }
}
