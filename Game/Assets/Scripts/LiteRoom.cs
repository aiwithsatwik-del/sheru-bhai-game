using UnityEngine;

namespace SheruBhai
{
    [DisallowMultipleComponent]
    public sealed class LiteRoom : MonoBehaviour
    {
        public Mesh full,light;
        MeshFilter filter;
        bool cheap, far;

        public void Distance(float squared)
        {
            // Measure to this room, not to the building origin. Rooms right
            // behind a window stay detailed when the player walks up to it.
            float radius = Quality.Level == 2 ? 9 : 7;
            if (far) radius -= 2;
            bool distant = squared > radius * radius;
            if (far == distant) return;
            far = distant;
            Refresh();
        }
        void OnEnable()
        {
            filter=GetComponent<MeshFilter>();
            Refresh();
        }
        void Update(){if(cheap!=Quality.Lite)Refresh();}
        public bool keepHall;
        public void Refresh()
        {
            if(!filter)filter=GetComponent<MeshFilter>();
            cheap=Quality.Lite;
            // The carpet sits directly on the stair treads. A collapsed riser
            // exposes the backing through it even when the outline looks fine.
            if (keepHall || (full && full.name.StartsWith("room_hall_"))) filter.sharedMesh = full;
            else filter.sharedMesh = light && (cheap || far || !full) ? light : full;
        }
    }
}
