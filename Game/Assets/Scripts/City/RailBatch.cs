using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace SheruBhai
{
    // Batch permanent small fittings in local coordinates. No individual panes,
    // sleeper renderers or per-window lights.
    internal sealed class RailBatch
    {
        readonly List<Vector3> vertices=new();
        readonly List<int> indices=new();
        readonly List<Color32> colors=new();
        public void Box(float x,float y,float z,float w,float h,float d,uint hex,bool lit=false)
        {
            var c=new Color32((byte)(hex>>16),(byte)(hex>>8),(byte)hex,(byte)(lit?255:0));
            var p=new Vector3(x,y,z);
            Vector3 a=Vector3.right*w*.5f,b=Vector3.up*h*.5f,e=Vector3.forward*d*.5f;
            void Side(Vector3 centre,Vector3 r,Vector3 u)
            {
                int n=vertices.Count;
                vertices.Add(centre-r-u);vertices.Add(centre+r-u);vertices.Add(centre+r+u);vertices.Add(centre-r+u);
                for(int i=0;i<4;i++)colors.Add(c);
                indices.Add(n);indices.Add(n+1);indices.Add(n+2);
                indices.Add(n+2);indices.Add(n+3);indices.Add(n);
            }
            Side(p+e,a,b);Side(p-e,-a,b);Side(p+a,-e,b);Side(p-a,e,b);Side(p+b,a,-e);Side(p-b,a,e);
        }
        public Mesh Bake(string name)
        {
            var m=new Mesh{name=name};
            m.SetVertices(vertices);m.SetTriangles(indices,0);m.SetColors(colors);m.RecalculateNormals();
            m.UploadMeshData(true);
            return m;
        }

        // Lightweight substitutes let a code-only checkout run the full timetable.
        public static RailBatch Chassis(bool engine)
        {
            var b=new RailBatch();
            b.Box(0,1.04f,0,2.8f,.44f,18.75f,0x302f32);
            for(int side=-1;side<=1;side+=2)
            {
                b.Box(0,.53f,side*6.23f,2.44f,.98f,3.58f,0x1e2329);
                b.Box(0,.8f,side*9.38f,.46f,.33f,.59f,0x453d3d);
            }
            if(!engine)return b;
            b.Box(0,2.64f,0,3.04f,2.85f,18.17f,0xaa2d20);
            b.Box(0,1.79f,0,3.08f,.26f,18.21f,0xffc13f);
            b.Box(0,4.11f,0,3.09f,.23f,18.24f,0x636466);
            for(int side=-1;side<=1;side+=2)
            {
                b.Box(0,4.7f,side*5,.12f,1.12f,.21f,0x31343a);
                b.Box(0,5.32f,side*5,1.55f,.12f,.12f,0x34383c);
                for(int j=-1;j<=1;j+=2)
                {
                    b.Box(j*.68f,3.26f,side*9.12f,1.23f,.85f,.1f,0x203548);
                    b.Box(j*1.11f,2.12f,side*9.12f,.26f,.25f,.1f,0xffeaba,side>0);
                    b.Box(j*1.54f,3.24f,side*7.84f,.08f,.82f,1.27f,0x1e3442);
                }
                for(int j=-4;j<=4;j++)b.Box(side*1.54f,3,j*1.38f,.08f,.76f,.96f,0x50231e);
            }
            return b;
        }
        public static RailBatch Express(bool near)
        {
            var b=new RailBatch();
            b.Box(0,1.92f,0,3.07f,2.06f,18.38f,0x123665);
            b.Box(0,3.13f,0,3.09f,1.33f,18.42f,0x4d88b2);
            b.Box(0,3.83f,0,3.22f,.19f,18.54f,0x8397a3);
            b.Box(0,3.97f,0,2.63f,.16f,18.43f,0xb7c7ce);
            b.Box(0,1.92f,0,3.15f,.085f,18.46f,0xf6b443);
            b.Box(0,.87f,0,2.77f,.23f,18.66f,0x17232b);
            b.Box(0,2.27f,0,1.2f,2.25f,19.27f,0x1b2027);
            for(int side=-1;side<=1;side+=2)
            {
                b.Box(0,.51f,6.45f*side,2.42f,.78f,3.34f,0x121923);
                b.Box(side*1.55f,2.91f,0,.035f,1.03f,14.9f,0x0b202d);
                for(int j=0;j<10;j++)
                {
                    float z=(j-4.5f)*1.49f;
                    b.Box(side*1.585f,2.91f,z,.04f,.83f,1.27f,j%4==1?0x53687eU:0x1b3549U,j%4==1);
                    if(!near)continue;
                    b.Box(side*1.608f,3.24f,z,.025f,.10f,1.23f,0x73929e);
                    b.Box(side*1.61f,2.91f,z,.022f,.8f,.046f,0x101c2c);
                    b.Box(side*1.56f,1.64f,z,.035f,.32f,.028f,0x224c76);
                }
                if(!near)continue;
                b.Box(side*.8f,.61f,0,1.04f,.65f,6.3f,0x283138);
                b.Box(side*1.57f,3.6f,0,.061f,.072f,18.38f,0xdce3df);
                b.Box(side*1.55f,1.12f,0,.09f,.055f,18.43f,0x4381ae);
                for(int end=-1;end<=1;end+=2)
                {
                    float z=end*8.17f;
                    b.Box(side*1.56f,2.27f,z,.07f,2.61f,1.24f,0x0a253d);
                    b.Box(side*1.61f,2.28f,z,.05f,2.49f,1.12f,0x25658f);
                    b.Box(side*1.65f,2.94f,z,.04f,.74f,.7f,0x112635);
                    b.Box(side*1.65f,2.13f,z+.48f,.041f,.45f,.044f,0xe8ae48);
                    for(int k=0;k<3;k++)b.Box(side*1.53f,.97f-.22f*k,z,.27f,.06f,1.06f,0x50565a);
                    b.Box(side*1.25f,.58f,end*6.45f,.24f,.36f,2.97f,0x384451);
                    for(int axle=-1;axle<=1;axle++)
                        b.Box(side*1.4f,.49f,end*6.45f+axle*.99f,.09f,.32f,.34f,0x63707a);
                }
            }
            if(near)for(int k=-2;k<=2;k++)b.Box(0,4.1f,k*3.4f,1.22f,.14f,1.28f,0x83919b);
            return b;
        }
        public static RailBatch Track(bool close)
        {
            var b=new RailBatch();
            b.Box(0,-.52f,0,4.52f,.54f,11.15f,0x91897c);
            b.Box(0,-1.1f,0,3.11f,.68f,11.13f,0x756e65);
            for(int side=-1;side<=1;side+=2)
            {
                b.Box(side*.838f,-.052f,0,.108f,.15f,11.14f,0x7e7871);
                b.Box(side*2.23f,-.22f,0,.17f,.62f,11.15f,0xc7bda6);
                b.Box(side*2.33f,-.49f,0,.055f,.145f,11.13f,0x166179);
            }
            if(close)for(int j=-7;j<=7;j++)b.Box(0,-.195f,j*11f/15,2.75f,.129f,.24f,0x67605b);
            b.Box(0,5.53f,0,.039f,.049f,11.1f,0x212326);
            return b;
        }
        public static RailBatch Pier()
        {
            var b=new RailBatch();
            b.Box(0,-12,0,1.66f,21.4f,1.56f,0x9a9285);
            b.Box(0,-1.69f,0,3.49f,.66f,1.85f,0x938778);
            b.Box(0,-2.16f,0,2.5f,.37f,1.69f,0x857d73);
            b.Box(0,-16.87f,0,2.16f,1.8f,2.12f,0x756c5d);
            for(int side=-1;side<=1;side+=2)
            {
                b.Box(side*.84f,-8.7f,0,.03f,13.4f,.64f,0x6f736d);
                b.Box(side*.85f,-3.15f,0,.03f,1.42f,.69f,0xd59c36);
                b.Box(side*1.38f,-1.89f,0,.14f,.23f,1.94f,0x4a4c48);
            }
            b.Box(2.37f,2.55f,0,.15f,7.38f,.17f,0x484e4d);
            b.Box(.86f,6.18f,0,3.23f,.107f,.134f,0x4e5656);
            b.Box(0,5.85f,0,.06f,.72f,.08f,0x37484f);
            return b;
        }
    }
}
