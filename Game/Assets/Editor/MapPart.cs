using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace SheruBhai.EditorTools
{
    /// <summary>
    /// A piece of the map with its own file, such as the city or the people. Every class made from this one is found and built by
    /// itself, so nobody has to change SceneBuilder. Useful tools there: Height, Show, Solid, Save, Block, Load, Model, Mat, Character, KeepMoving.
    /// </summary>
    public abstract class MapPart
    {
        /// <summary>Lower numbers are built first.</summary>
        public virtual int Order => 0;

        /// <summary>Places seen from above (x, z) where the land must be flat. Palms stay away from them too.</summary>
        public virtual IEnumerable<Rect> FlatLand() => new Rect[0];

        /// <summary>
        /// A bigger world, seen from above (x, z). The hills and the walls at the edge of the map then move out to it, and the land outside
        /// the old part (x -268 to 268, z -208 to 92) is yours to make. The minimap shows all of it. Give nothing to leave the world as it is.
        /// </summary>
        public virtual Rect? World => null;

        /// <summary>False for big parts: Unity then does not join their meshes, which would fill the memory of a phone.</summary>
        /// Nothing in such a part may move, except what you make while the game runs.
        public virtual bool Joined => true;

        /// <summary>A drawn picture for the small map and the phone, with north (+z) up, and the part of the world it shows. Without one, the game takes a photo from above.</summary>
        public virtual Texture2D DrawnMap(out Rect area)
        {
            area = default;
            return null;
        }

        /// <summary>Puts everything under map. It is called after the land, the mansion and the shops.</summary>
        public abstract void Build(Transform map);

        /// <summary>For parts that need the player, the camera or a prefab. It is called when all of these are there.</summary>
        public virtual void Connect(Game game) { }

        internal static MapPart[] FindAll() => TypeCache.GetTypesDerivedFrom<MapPart>().Where(t => !t.IsAbstract)
            .Select(t => (MapPart)System.Activator.CreateInstance(t)).OrderBy(p => p.Order).ThenBy(p => p.GetType().Name).ToArray();
    }
}
