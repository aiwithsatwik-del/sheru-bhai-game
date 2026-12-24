using UnityEngine;

namespace SheruBhai
{
    [System.Serializable]
    public class Seat
    {
        public string building, name, kind, type;
        public Vector3 at;
        public float yaw, floor;
        public Quaternion Facing => Quaternion.Euler(0, yaw, 0);
        public Vector3 Forward => Facing * Vector3.forward;
        public Vector3 Ground => new Vector3(at.x, floor, at.z);
        public bool Occupied { get; set; }
    }
}
