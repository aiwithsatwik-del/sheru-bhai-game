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
        public static RailBatch Passenger(bool details)
        {
            var b=new RailBatch();
            b.Box(0,1,0,3.08f,.22f,18.4f,0x222832);
            b.Box(0,4.04f,0,3.23f,.24f,18.45f,0x99a7b0);
            b.Box(0,3.66f,0,3.13f,.54f,18.4f,0x183655);
            for(int side=-1;side<=1;side+=2)
            {
                b.Box(0,2.5f,9.15f*side,3.1f,2.8f,.095f,0x254d75);
                b.Box(0,.63f,6.5f*side,2.66f,.78f,3.04f,0x16191e);
                b.Box(side*1.54f,1.65f,.68f,.13f,1.12f,16.93f,0x18467a);
                b.Box(side*1.544f,2.14f,.68f,.15f,.13f,16.93f,0xf0c35b);
                b.Box(side*1.54f,2.21f,-8.97f,.14f,2.25f,.42f,0x20466d);
                b.Box(side*1.55f,3.33f,.67f,.16f,.16f,16.9f,0x234975);
                if(side>0)b.Box(1.54f,2.22f,-8.3f,.14f,2.26f,1.13f,0x254d75);
                for(int j=0;j<=10;j++)
                {
                    float z=-7.66f+j*1.66f;
                    b.Box(side*1.56f,2.83f,z,.13f,1.24f,.34f,0x193956);
                    if(!details || j==10)continue;
                    b.Box(side*.98f,1.52f,z+.79f,.88f,.18f,1.01f,0x2c4660);
                    b.Box(side*.98f,1.96f,z+.31f,.88f,1,.14f,0x275469);
                    b.Box(side*.98f,2.33f,z+.38f,.57f,.26f,.12f,0xe3e2cc);
                }
            }
            return b;
        }
        public static RailBatch Freight(uint color)
        {
            var b=new RailBatch();
            b.Box(0,2.56f,0,2.5f,2.41f,17.55f,color);
            for(int side=-1;side<=1;side+=2)
            {
                for(int j=-14;j<=14;j++)b.Box(side*1.26f,2.56f,j*.59f,.065f,2.24f,.073f,color);
                b.Box(0,3.74f,side*8.78f,2.54f,.13f,.13f,0x333e41);
            }
            return b;
        }
        public static RailBatch Track(bool near)
        {
            var b=new RailBatch();
            b.Box(2.6f,-.45f,0,9.8f,.53f,25.25f,0x66605a);
            for(int j=0;j<2;j++)
            {
                float x=5.2f*j;
                for(int side=-1;side<=1;side+=2)
                    b.Box(x+side*.838f,-.06f,0,.115f,.16f,25.18f,0xa2998e);
                if(near)for(int n=0;n<32;n++)b.Box(x,-.173f,(n-15.5f)*.78125f,2.76f,.115f,.24f,0x8a8279);
                b.Box(x,5.45f,0,.036f,.036f,25.24f,0x292826);
                b.Box(x,6.17f,0,.052f,.055f,25.24f,0x443d38);
            }
            b.Box(8.7f,3.06f,0,.21f,7.56f,.23f,0x59636b);
            b.Box(4.05f,6.61f,0,9.6f,.2f,.15f,0x6a7170);
            b.Box(2.6f,-6.68f,0,2.55f,12,2.32f,0x807768);
            return b;
        }
        public static RailBatch Tea()
        {
            var b=new RailBatch();
            b.Box(0,.55f,0,4.4f,1.1f,2.3f,0x285d50);
            b.Box(0,1.13f,0,4.5f,.08f,2.4f,0xb88958);
            b.Box(0,1.96f,-1.08f,4.4f,1.71f,.1f,0xf6dfae);
            for(int i=-1;i<=1;i+=2)b.Box(i*2.12f,2,1,.1f,1.8f,.1f,0x2b322e);
            for(int i=-6;i<=6;i++)b.Box(i*.36f,2.83f,.2f,.36f,.13f,2.8f,i%2==0?0xea662eU:0xfed792U);
            for(int i=0;i<6;i++)b.Box(i*.2f,1.26f,.89f,.14f,.18f,.14f,0xf9f4e5);
            b.Box(-1.2f,1.46f,0,.46f,.56f,.46f,0xa7a6a1);
            b.Box(-1.2f,1.76f,0,.49f,.05f,.49f,0x444341);
            return b;
        }
        public static RailBatch Platform()
        {
            var b=new RailBatch();
            b.Box(12,.41f,0,9.4f,1.4f,136,0xaaa498);
            b.Box(7.56f,1.123f,0,.35f,.026f,136,0xffc736);
            for(int j=-3;j<=3;j++)b.Box(12,-5.53f,j*16,3.52f,10.02f,3.58f,0x898071);
            b.Box(-6.45f,.41f,0,9.1f,1.4f,136,0xaaa498);
            b.Box(-6.45f,-.44f,0,8.52f,.32f,136,0x58524a);
            b.Box(-2.12f,1.123f,0,.35f,.026f,136,0xffc736);
            b.Box(-6.4f,5.61f,0,8.8f,.16f,55,0x1a537a);
            for(int i=-3;i<=3;i++)
            {
                b.Box(-8.4f,3.32f,i*8,.21f,4.51f,.2f,0x1a4059);
                b.Box(-6.4f,5.33f,i*8,8.7f,.21f,.18f,0x162f42);
                b.Box(-5.7f,5.18f,i*8,2.32f,.04f,.15f,0xffe2af,true);
                b.Box(-6.35f,-5.53f,i*16,3.52f,10.02f,3.58f,0x898071);
                if(i==0)continue;
                b.Box(-7.5f,1.63f,i*8,.61f,.16f,3.5f,0xa05931);
                b.Box(-7.82f,2.01f,i*8,.13f,.68f,3.48f,0xb97039);
                for(int sign=-1;sign<=1;sign+=2)b.Box(-7.5f,1.37f,i*8+sign,.36f,.51f,.2f,0x192832);
            }
            b.Box(-9,1.69f,0,2.8f,1.16f,4.1f,0xcb6338);
            b.Box(-9,2.16f,0,3.04f,.17f,4.36f,0xf4cf9d);
            b.Box(-9,3.89f,0,3,.52f,4.28f,0x143b4d);
            b.Box(-10.36f,2.86f,0,.13f,1.9f,4.09f,0x385868);
            for(int sign=-1;sign<=1;sign+=2)b.Box(-7.66f,3,sign*1.94f,.13f,1.76f,.13f,0x193342);
            return b;
        }
    }
}
