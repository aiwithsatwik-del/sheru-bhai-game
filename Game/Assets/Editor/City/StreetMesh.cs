using System.Collections.Generic;
using UnityEngine;

namespace SheruBhai.EditorTools
{
    // Construction axes are along the street, up, and across. Geometry is batched per cell.
    internal sealed class StreetMesh
    {
        readonly List<Vector3> points=new List<Vector3>();
        readonly List<int> faces=new List<int>();
        readonly List<Color> colours=new List<Color>();
        readonly List<Vector2> uv=new List<Vector2>(),tags=new List<Vector2>();
        public int index;
        public Color paint=Color.white;
        public void Quad(Vector3 a,Vector3 b,Vector3 c,Vector3 d,int tag=0)
        {
            int start=points.Count;
            points.Add(a);points.Add(b);points.Add(c);points.Add(d);
            for(int i=0;i<4;i++)
            {
                colours.Add(paint.linear);
                tags.Add(new Vector2((index+.5f)/512,tag));
                uv.Add(new Vector2(i<2?.05f:.28f,i==0||i==3?.4f:.65f));
            }
            faces.Add(start);faces.Add(start+1);faces.Add(start+2);
            faces.Add(start);faces.Add(start+2);faces.Add(start+3);
        }
        public void Box(Vector3 p,Vector3 x,Vector3 y,Vector3 z,int tag=0)
        {
            x*=.5f; y*=.5f; z*=.5f;
            Quad(p-x-y-z,p-x+y-z,p+x+y-z,p+x-y-z,tag);
            Quad(p+x-y+z,p+x+y+z,p-x+y+z,p-x-y+z,tag);
            Quad(p-x-y+z,p-x+y+z,p-x+y-z,p-x-y-z,tag);
            Quad(p+x-y-z,p+x+y-z,p+x+y+z,p+x-y+z,tag);
            Quad(p-x+y-z,p-x+y+z,p+x+y+z,p+x+y-z,tag);
            Quad(p-x-y+z,p-x-y-z,p+x-y-z,p+x-y+z,tag);
        }
        public void Lens(Vector3 p,Vector3 side,int tag,Color colour)
        {
            paint=colour;
            Vector3 Ring(float a)=>p+.119f*(side*Mathf.Cos(a)+Vector3.up*Mathf.Sin(a));
            for(int i=0;i<4;i++)
            {
                float a=i*Mathf.PI/2;
                Quad(p,Ring(a),Ring(a+Mathf.PI/4),Ring(a+Mathf.PI/2),tag);
            }
        }
        public void Panel(Vector3 at,Vector3 across,int sign)
        {
            paint=Color.white;
            Vector3 u=across*.5f,v=Vector3.up*across.magnitude*.125f;
            Quad(at-u-v,at-u+v,at+u+v,at+u-v,7);
            Picture((sign%4)*.25f,1-(1+sign/4)/16f,.25f,.0625f);
        }
        public void Picture(float x,float y,float w,float h)
        {
            int k=uv.Count-4;
            uv[k]=new Vector2(x,y);uv[k+1]=new Vector2(x,y+h);
            uv[k+2]=new Vector2(x+w,y+h);uv[k+3]=new Vector2(x+w,y);
        }
        public Mesh Make(string name)
        {
            var m=new Mesh{name=name};
            if(points.Count>65535)m.indexFormat=UnityEngine.Rendering.IndexFormat.UInt32;
            m.SetVertices(points);m.SetColors(colours);m.SetUVs(0,uv);m.SetUVs(1,tags);m.SetTriangles(faces,0);
            return m;
        }
    }
}
