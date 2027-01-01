using UnityEngine;

namespace SheruBhai
{
    /// <summary>Moving panels on the island. The scene builder stores both ends of each track.</summary>
    public sealed class SlideDoor : MonoBehaviour
    {
        public Vector3 closed, travel, swing, sensor, size;
        public Quaternion rest;
        public Vector3 scale;
        public float seconds, lift;
        public bool shop, police, sound;
        public float Open { get; private set; }
        internal int testTarget = -1;
        float check, hold;
        bool wanted;
        static readonly Collider[] hits = new Collider[96];

        // Measured in the FBX frame. Both hangars, the terminal and the boatyard
        // were exported with the leaves stacked open. Keep their separate rail depths.
        public static bool Fit(string place, Renderer leaf)
        {
            string key = leaf.name;
            if (!(key.Contains("Door") || key.StartsWith("part_Shutter") || key.StartsWith("part_Gate"))) return false;
            var t = leaf.transform;
            var d = leaf.gameObject.AddComponent<SlideDoor>();
            var box = leaf.gameObject.AddComponent<BoxCollider>();
            box.center = leaf.localBounds.center;
            box.size = leaf.localBounds.size;
            var body = leaf.gameObject.AddComponent<Rigidbody>();
            body.useGravity = false;
            body.isKinematic = true;
            d.seconds = 2;
            d.sound = !key.EndsWith("_R");
            d.scale = t.localScale;
            d.rest = t.localRotation;
            d.closed = t.localPosition;
            float side = Mathf.Sign(d.closed.x);
            var centre = d.closed + d.rest * Vector3.Scale(box.center, d.scale);
            float half = Mathf.Abs(box.size.x * d.scale.x) / 2;
            float width = half, depth = 3;
            switch (place)
            {
                case "airport_terminal":
                    float middle = Mathf.Round((centre.x - 12) / 24) * 24 + 12;
                    d.travel.x = centre.x - middle - Mathf.Sign(centre.x - middle) * .705f;
                    centre.x = middle;
                    width = 1.5f;
                    d.seconds = .8f;
                    break;
                case "airport_private_hangar":
                case "base_rescue":
                    int rail = (key[key.Length - 1] - '1') % 3;
                    d.travel.x = centre.x - side * (5 - rail * 2) * half;
                    centre.x = 0;
                    width = half * 6;
                    depth = 18;
                    d.seconds = 6;
                    d.sound = key.EndsWith("_1");
                    break;
                case "coast_boatyard":
                    d.travel.x = centre.x - side * (half + .01f);
                    centre.x = 0;
                    width = half * 2;
                    depth = 8;
                    break;
                case "rice_mill":
                    d.travel.x = Mathf.Sign(box.center.x) * half * 2;
                    depth = 6;
                    break;
                case "port_power":
                case "bazaar_corner":
                    d.shop = place == "bazaar_corner";
                    d.lift = d.shop ? 3 / box.size.y : 1;
                    centre.y = d.closed.y - box.size.y * d.lift / 2;
                    width = Mathf.Max(half, box.size.z * .5f);
                    depth = 6;
                    break;
                case "hills_tea":
                    d.shop = true;
                    d.rest *= Quaternion.Euler(58, 0, 0);
                    d.swing.x = -58;
                    break;
                case "crown_police_hq":
                    d.police = true;
                    d.travel.x = side * 14;
                    depth = 18;
                    d.seconds = 4;
                    break;
                case "mark_gopuram":
                    d.rest *= Quaternion.Euler(0, side * 90, 0);
                    d.swing.y = -side * 90;
                    d.seconds = 5;
                    centre.x = 0;
                    width = 2.55f;
                    depth = 8;
                    break;
                default: // school gates, family gate, wedding hall
                    d.swing.y = Mathf.Sign(box.center.x) * 88;
                    d.seconds = place == "mango_wedding_hall" ? 5 : 2.5f;
                    if (place != "palm_family_home") centre.x = 0;
                    width = half * 2;
                    depth = 8;
                    break;
            }
            if (place == "airport_terminal" || place == "base_rescue" || place == "airport_private_hangar" || place == "coast_boatyard")
                d.closed -= d.travel;
            d.sensor = centre;
            d.size = new Vector3(width + .3f, Mathf.Max(1.6f, box.size.y * .5f), depth);
            d.Pose(0);
            return true;
        }

        internal void Pose(float progress)
        {
            Open = progress;
            float u = Mathf.SmoothStep(0, 1, progress);
            transform.SetLocalPositionAndRotation(closed + u * travel, rest * Quaternion.Euler(swing * u));
            if (lift > 0)
                transform.localScale = Vector3.Scale(scale, new Vector3(1, Mathf.Lerp(lift, .035f, u), 1));
        }

        bool Occupied(bool requirePolice)
        {
            var parent = transform.parent;
            int n = Physics.OverlapBoxNonAlloc(parent.TransformPoint(sensor), size, hits, parent.rotation,
                ~0, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < n; i++)
            {
                var hit = hits[i];
                if (!requirePolice && (hit is CharacterController || hit.GetComponentInParent<Player>())) return true;
                var car = hit.GetComponentInParent<Vehicle>();
                if (car && (!requirePolice || car.name.IndexOf("police", System.StringComparison.OrdinalIgnoreCase) >= 0)) return true;
            }
            return n == hits.Length && !requirePolice;
        }

        void FixedUpdate()
        {
            var game = Game.Instance;
            if (!game || !game.player) return;
            bool request = wanted;
            if (testTarget >= 0) request = testTarget == 1;
            else if (Time.time >= check || (!wanted && Open > 0))
            {
                var point = transform.parent.TransformPoint(sensor);
                bool near = (game.player.transform.position - point).sqrMagnitude < 120 * 120;
                check = Time.time + (near ? .15f : 1);
                // World currently has day, sunset and night rather than a numerical clock.
                request = shop ? game.world.CurrentMood != World.Mood.Night : near && Occupied(police);
                if (request) hold = Time.time + 1.2f;
                else if (Open > 0) request = Time.time < hold || Occupied(false);
            }
            if (request != wanted)
            {
                wanted = request;
                if (sound && testTarget < 0 && (game.player.transform.position - transform.position).sqrMagnitude < 35 * 35)
                    game.Door(wanted ? .3f : .7f);
            }
            float target = wanted ? 1 : 0;
            if (Open != target) Pose(Mathf.MoveTowards(Open, target, Time.fixedDeltaTime / seconds));
        }
    }
}
