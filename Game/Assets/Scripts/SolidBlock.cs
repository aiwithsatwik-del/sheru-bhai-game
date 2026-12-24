using UnityEngine;

namespace SheruBhai
{
    /// <summary>
    /// Says that nobody can look through this box, so ViewKeeper leaves out what stands behind it. For buildings without an
    /// inside, such as skyscrapers. The box must lie fully inside the walls, about 0.3 m, and must not turn in odd angles.
    /// </summary>
    public class SolidBlock : MonoBehaviour
    {
        public Bounds Box;                           // in the world
    }
}
