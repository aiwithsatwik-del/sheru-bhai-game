using UnityEngine;

namespace SheruBhai
{
    /// <summary>Something soft that a vehicle can run into, such as a person. The vehicle keeps its paint and speed, and this decides what happens.</summary>
    public interface ICanBeHit
    {
        /// <param name="speed">How hard, in metres per second.</param>
        void Hit(Vehicle by, Vector3 at, float speed);

        /// <summary>Sheru punched or kicked. Used for people who are not fighting him.</summary>
        void Punched(Move move, Vector3 from);
    }
}
