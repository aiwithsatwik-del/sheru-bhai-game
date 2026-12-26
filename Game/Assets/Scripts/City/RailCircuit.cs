using UnityEngine;

namespace SheruBhai
{
    // Arc length parameterisation keeps the wheelbase spacing and speed constant
    // on both curves and straights. North side faces the villa and the sea.
    public static class RailCircuit
    {
        public const float Radius=250, X=935, Z=677.5f, Centre=-507.5f, Height=17;
        const float Long=2*(X-Radius),Short=2*(Z-Radius),Bend=Mathf.PI*Radius/2;
        public const float Length=2*(Long+Short)+4*Bend;
        public const float Speed=23,Pitch=19.2f;

        static Vector3 Line(float x,float z)=>new Vector3(x,Height,z+Centre);
        static Vector3 Arc(float x,float z,float angle)=>Line(x+Radius*Mathf.Cos(angle),z+Radius*Mathf.Sin(angle));
        public static Vector3 Point(float metres)
        {
            const float x=X-Radius,z=Z-Radius;
            float s=Mathf.Repeat(metres+x,Length);
            if(s<Long)return Line(x-s,Z);
            s-=Long;
            if(s<Bend)return Arc(-x,z,Mathf.PI*.5f+s/Radius);
            s-=Bend;
            if(s<Short)return Line(-X,z-s);
            s-=Short;
            if(s<Bend)return Arc(-x,-z,Mathf.PI+s/Radius);
            s-=Bend;
            if(s<Long)return Line(-x+s,-Z);
            s-=Long;
            if(s<Bend)return Arc(x,-z,Mathf.PI*1.5f+s/Radius);
            s-=Bend;
            if(s<Short)return Line(X,-z+s);
            return Arc(x,z,(s-Short)/Radius);
        }
        public static void Pose(float s,float wheelbase,out Vector3 position,out Quaternion rotation)
        {
            var a=Point(s-wheelbase*.5f);var b=Point(s+wheelbase*.5f);
            position=(a+b)*.5f;
            rotation=Quaternion.LookRotation(b-a);
        }
        public static bool PierAllowed(Vector3 point)
        {
            // Leave the two approaches to Lighthouse Bridge clear.
            return point.z<100 || (Mathf.Abs(point.x-320)>18 && Mathf.Abs(point.x-640)>18);
        }
    }
}
