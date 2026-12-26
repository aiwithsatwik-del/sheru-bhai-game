using UnityEngine;

namespace SheruBhai
{
    [DisallowMultipleComponent]
    public sealed class LiteRoom : MonoBehaviour
    {
        public Mesh full,light;
        MeshFilter filter;
        bool cheap;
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
            filter.sharedMesh=cheap && !keepHall && (!full||!full.name.StartsWith("room_hall_"))?light:full;
        }
    }
}
