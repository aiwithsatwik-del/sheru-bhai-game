using UnityEngine;

namespace SheruBhai.EditorTools
{
    public sealed class RestPart : MapPart
    {
        public override void Build(Transform map) { }

        public override void Connect(Game game)
        {
            var player = game.player;
            var rest = player.gameObject.AddComponent<Resting>();
            player.model.gameObject.AddComponent<RestFit>();
            Physics.SyncTransforms();
            foreach (var p in SceneBuilder.Places())
            {
                if (p.kind != "sit" && p.kind != "throne" && p.kind != "sleep" && p.kind != "floor" && p.name != "music_drums") continue;
                if (rest.seats.Exists(s => (s.at - p.at).sqrMagnitude < .35f*.35f)) continue;
                var seat = new Seat { building = p.building, name = p.name, kind = p.kind, at = p.at, yaw = p.yaw };
                float height = p.kind == "floor" ? 0 : .5f;
                float best = float.MaxValue;
                var from = p.at + seat.Forward*.48f + Vector3.up*.3f;
                foreach (var hit in Physics.RaycastAll(from, Vector3.down, 1.2f, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore))
                {
                    float h = p.at.y - hit.point.y;
                    if (h >= .2f && h <= .9f && h < best && hit.normal.y > .65f) height = best = h;
                }
                seat.floor = p.at.y - height;
                seat.type = p.kind == "throne" ? "throne" :
                    p.name.Contains("lounger") || p.name.StartsWith("cafe_sun") ? "lounger" :
                    p.kind == "sleep" ? "bed" : p.kind == "floor" || height < .28f ? "floor" : height > .68f ? "stool" : "seat";
                rest.seats.Add(seat);
            }
            Debug.Log("Rest seats in map: " + rest.seats.Count);
        }
    }
}
