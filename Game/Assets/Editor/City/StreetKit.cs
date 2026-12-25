using System.Collections.Generic;
using UnityEngine;
using UnityEditor;

namespace SheruBhai.EditorTools
{
    public partial class CityPart
    {
        partial void Furnish()
        {
            var m=CityMap.Now;
            var kit=new Dictionary<Vector2Int,StreetMesh>();
            var lamps=new List<Vector3>();
            var guides=System.IO.File.ReadAllLines(Art("../Kits/city_street/names.txt"));
            var arms=new List<StreetLights.Approach>();
            var up=Vector3.up;
            var steel=new Color(.29f,.32f,.33f);
            var gold=new Color(.98f,.63f,.12f);
            var warm=new Color(1,.86f,.6f);
            var black=new Color(.105f,.12f,.13f);
            StreetMesh Batch(Vector3 at)
            {
                var cell=new Vector2Int(Mathf.FloorToInt(at.x/100),Mathf.FloorToInt(at.z/100));
                if(!kit.TryGetValue(cell,out var b))kit.Add(cell,b=new StreetMesh());
                return b;
            }
            for(int id=0;id<m.cityRoads;id++)
            {
                var road=m.roads[id];
                bool major=road.kind=="avenue"||road.kind=="highway";
                int gap=major?32:28;
                float left=m.junctions[road.a].size+6,right=road.Size-m.junctions[road.b].size-6;
                for(float d=left;d<right;d+=gap)
                {
                    Vector3 centre=road.Sample(d,out var along);
                    var side=Vector3.Cross(up,along).normalized;
                    var forward=Vector3.Cross(side,up);
                    for(int s=-1;s<=(major?1:-1);s+=2)
                    {
                        var inward=-side*s;
                        var p=centre-inward*(road.width/2+.35f)+up*(road.pavement>0?.14f:0);
                        if(road.exists && (Mathf.Abs(p.x)<16 || p.x>85&&p.x<115||p.x>-137&&p.x< -105))continue;
                        if(road.kind=="highway" && d<43 && road.a<2) continue;
                        var k=Batch(p);
                        float h=major?8.4f:5.2f;
                        k.paint=steel;
                        k.Box(p+up*(h/2),side*.125f,up*h,forward*.125f);
                        k.Box(p+up*.39f,side*.24f,up*.78f,forward*.24f);
                        for(int arm=1;arm>=(road.kind=="highway"?-1:1);arm-=2)
                        {
                            float reach=major?2.6f:1.45f;
                            var tip=p+up*h+inward*(reach*arm);
                            k.paint=steel;
                            k.Box(p+up*h+inward*(reach*.5f*arm),side*reach,up*.12f,forward*.12f);
                            k.Box(tip,side*.8f,up*.16f,forward*.38f);
                            k.paint=warm;
                            k.Box(tip-up*.105f,side*.67f,up*.08f,forward*.32f,6);
                            if(arm==1)lamps.Add(tip-up*1.6f);
                        }
                    }
                }
                if(major && !road.bridge && road.a>=2 && road.b>=2)
                {
                    for(float d=left+2;d<right-4;d+=4)
                    {
                        var p=road.Sample(d,out var axis);
                        var side=Vector3.Cross(up,axis).normalized;
                        var kitPart=Batch(p);
                        kitPart.paint=new Color(.64f,.61f,.52f);
                        kitPart.Box(p+up*.14f,side*.89f,up*.27f,axis*3.91f);
                        kitPart.paint=new Color(.29f,.43f,.17f);
                        if(road.kind=="avenue")kitPart.Box(p+up*.36f,side*.72f,up*.31f,axis*3.68f);
                        else
                        {
                            kitPart.paint=steel;
                            kitPart.Box(p+up*.73f,side*.095f,up*.24f,axis*4);
                            kitPart.Box(p+up*.48f,side*.088f,up*.55f,axis*.09f);
                        }
                    }
                }
                if(road.kind=="avenue" && !road.bridge && road.Size>124 && id%3==0)
                {
                    var p=road.Sample(road.Size*.54f,out var axis);
                    var side=Vector3.Cross(up,axis);
                    var stop=p+side*(road.width*.5f+3.55f)+up*.15f;
                    var b=Batch(stop);
                    b.paint=steel;
                    for(int s=-1;s<=1;s+=2)b.Box(stop+axis*(s*2)+up*1.32f,side*.12f,up*2.64f,axis*.12f);
                    b.paint=new Color(.16f,.49f,.48f);
                    b.Box(stop+up*2.7f-side*.82f,side*2.26f,up*.14f,axis*4.6f);
                    b.paint=warm;
                    b.Box(stop+up*2.61f-side*1.7f,side*.09f,up*.09f,axis*4,6);
                    b.paint=new Color(.19f,.34f,.35f);
                    b.Box(stop+axis*2.9f+up*.46f,side*.58f,up*.92f,axis*.58f);
                    b.paint=gold;
                    b.Box(stop+axis*2.9f+up*.86f,side*.59f,up*.09f,axis*.59f);
                }
                // Worn iron access covers and tar patches, staggered by road and station.
                for(float d=left+id%9;d<right;d+=13)
                {
                    var p=road.Sample(d,out var tangent);
                    var s=Vector3.Cross(tangent,up).normalized;
                    int which=(int)(d+id*5)%5;
                    float spread=road.width/2-.61f;
                    var k=Batch(p);
                    p+=s*(which==0?spread:which==1?-spread:.91f*Mathf.Sin(d*.22f))+up*.014f;
                    float size=which==0?.32f:which==1?.36f:.38f+.18f*Mathf.Cos(d*.17f);
                    var a=s*size;var b=tangent*size*(which>1?1.9f:1);
                    k.paint=which>1?new Color(.74f,.73f,.71f):Color.white;
                    k.Quad(p-a-b,p-a+b,p+a+b,p+a-b);
                    k.Picture(which==0?.28f:which==1?.021f:.53f,.046f,which>1?.42f:.20f,.166f);
                }
                for(int f=0;f<2;f++)
                {
                    bool forward=f==0;
                    int node=forward?road.b:road.a;
                    var j=m.junctions[node];
                    var p=road.Sample(forward?road.Size-j.size:j.size,out var dir);
                    var body=Vector3.ProjectOnPlane(forward?dir:-dir,up).normalized;
                    var rightward=Vector3.Cross(up,body);
                    p-=rightward*(road.width*.5f+.35f);
                    var k=Batch(p);
                    if(j.arms>=3 && road.Size>40 && !road.exists)
                    {
                        int name=System.Array.IndexOf(guides,road.name);
                        var post=p-body*4.9f;
                        k.paint=steel;
                        if(road.kind=="highway" && road.Size>100)
                        {
                            k.Box(post+up*3.5f,rightward*.25f,up*7,body*.25f);
                            k.Box(post+up*6.5f+rightward*3.3f,rightward*6.6f,up*.25f,body*.25f);
                            int place=p.x< -390?(p.z< -610?4:p.z< -100?2:5):p.x>375?1:p.z< -710?3:0;
                            k.Panel(post+up*6.5f+rightward*4-body*.18f,rightward*5.8f,guides.Length-6+place);
                        }
                        else
                        {
                            k.Box(post+up*1.47f,rightward*.075f,up*2.94f,body*.075f);
                            k.Panel(post+up*2.78f-body*.05f,rightward*2.42f,name);
                        }
                    }
                    if(j.kind!="signal")continue;
                    int crossing=System.Array.FindIndex(m.crossings,c=>c.road==id && c.junction==node);
                    k.index=arms.Count;
                    arms.Add(new StreetLights.Approach{junction=node,road=id,crossing=crossing});
                    float h=major?5.7f:3.65f;
                    k.paint=steel;
                    k.Box(p+up*h*.5f,rightward*.16f,up*h,body*.16f);
                    k.paint=gold;
                    for(int i=0;i<3;i++)k.Box(p+up*(.42f+.37f*i),rightward*.18f,up*.16f,body*.18f);
                    var top=p+up*(h-.45f);
                    if(major)
                    {
                        k.paint=steel;
                        k.Box(p+up*(h-.1f)+rightward*2,rightward*4.25f,up*.18f,body*.18f);
                        top+=rightward*4;
                    }
                    k.paint=black;
                    k.Box(top,rightward*.49f,up*1.12f,body*.25f);
                    for(int row=0;row<3;row++)
                    {
                        var lens=top+up*((1-row)*.34f)-body*.14f;
                        k.paint=black;
                        k.Box(lens+up*.14f-body*.08f,rightward*.31f,up*.032f,body*.17f);
                        k.Lens(lens,rightward,row+1,row==0?new Color(1,.035f,.02f):row==1?gold:new Color(.06f,1,.38f));
                    }
                    var foot=p+up*2.1f+rightward*.16f;
                    k.paint=black;
                    k.Box(foot,body*.47f,up*.64f,rightward*.20f);
                    for(int state=0;state<2;state++)
                    {
                        int tag=4+state;
                        var q=foot+rightward*.11f+body*(state==0?.1f:-.1f);
                        k.paint=state==0?new Color(.06f,1,.38f):Color.red;
                        k.Box(q+up*.15f,body*.07f,up*.07f,rightward*.02f,tag);
                        k.Box(q,body*.05f,up*.19f,rightward*.02f,tag);
                        for(int s=-1;s<=1;s+=2)
                        {
                            var slant=body*(s*(state==0?.075f:.032f));
                            k.Box(q-up*.15f+slant*.5f,body*.03f,up*.13f-slant,rightward*.02f,tag);
                            k.Box(q+up*.04f+slant*.5f,body*.03f,up*.08f-slant,rightward*.02f,tag);
                        }
                    }
                }
            }
            var metal=FinishRoad("city_street");
            var guide=new Texture2D(2,2,TextureFormat.RGB24,true);
            guide.LoadImage(System.IO.File.ReadAllBytes(Art("../Kits/city_street/guide.png")));
            metal.SetTexture("_BaseMap",Packed("guides",guide));
            EditorUtility.SetDirty(metal);
            metal.SetFloat("_Cull",0);
            foreach(var pair in kit)
            {
                var key=pair.Key;
                Surface(Cell(key.x,key.y).near,pair.Value.Make($"street_{key.x}_{key.y}"),metal,false);
            }
            var signals=root.gameObject.AddComponent<StreetLights>();
            signals.arms=arms.ToArray();
            signals.lamps=lamps.ToArray();
            Debug.Log($"CITY signals {arms.Count} approaches, {lamps.Count} lamps");
        }
    }
}
