"""Exercise the C# passenger clock without opening the user's game or wallet."""
from pathlib import Path
import json,math,subprocess,sys,tempfile
dot=Path(sys.argv[1])
sdk=sorted((dot/'sdk').glob('*/Roslyn/bincore/csc.dll'))[-1]
framework=sorted((dot/'shared/Microsoft.NETCore.App').iterdir())[-1]
source=Path("Game/Assets/Scripts/City/CoastalService.cs").read_text()
route=json.loads(Path("Game/Assets/Resources/City/world.json").read_text())['rails'][0]
p=list(zip(*[iter(route['points'])]*3))
if p[0]!=p[-1]:p.append(p[0])
length=sum(math.dist(a,b) for a,b in zip(p,p[1:]))
stops=','.join('new Stop{along='+str(float(x['along']))+'f}' for x in route['stops'])
cs="""using System;
namespace SheruBhai {
 static class Mathf {
  public static float Max(float a,float b)=>MathF.Max(a,b);
  public static float Min(float a,float b)=>MathF.Min(a,b);
  public static float Sqrt(float a)=>MathF.Sqrt(a);
  public static float Repeat(float a,float b)=>Math.Clamp(a-MathF.Floor(a/b)*b,0,b);
  public static int CeilToInt(float a)=>(int)MathF.Ceiling(a);
  public static float SmoothStep(float a,float b,float t){t=Math.Clamp(t,0,1);return a+(b-a)*t*t*(3-2*t);}
 }
 public class RailRoute {
  public class Stop {public float along;}
  public Stop[] stops={STOPS};
  public float Size=LENGTHf;
  DISTANCE
 }
 static class Check {
  static void Must(bool ok){if(!ok)throw new Exception("rail clock invariant failed");}
  static void Main(){
   var path=new RailRoute();
   var s=new CoastalService(path);
   int n=path.stops.Length,pairs=0,frames=0;
   float top=0,peak=0,previous=0;
   for(int a=0;a<n;a++){
    float start=s.Arrival(a);
    s.Seek(start);Must(s.Station==a && s.Speed==0 && !s.Open);
    s.Seek(start+2);Must(s.Open && s.Wait(a)==0 && s.Remaining==23);
    s.Seek(start+24.99f);Must(!s.Open && s.Speed==0);
    s.Seek(start+25.2f);Must(!s.Open && s.Speed>0);
    for(int b=0;b<n;b++){
     if(a==b){Must(s.Fare(a,b)==0);continue;}
     s.Seek(start+2);
     float wait=s.Wait(b);
     Must(wait>0 && wait<s.Period && s.Fare(a,b)>0);
     s.Seek(s.Clock+wait+2);
     Must(s.Open && s.Station==b);pairs++;
    }
   }
   s.Seek(0);
   float x=s.Along;
   for(int i=1;i<=MathF.Ceiling(s.Period*60);i++){
    s.Seek(i/60f);frames++;
    float d=s.Along-x;
    if(d<-path.Size*.5f)d+=path.Size;
    Must(d>=-.004f && d<.55f && s.Speed>=0 && s.Speed<=32 && (s.Speed==0 || s.Door==0));
    peak=MathF.Max(peak,MathF.Abs(s.Speed-previous)*60);
    top=MathF.Max(top,s.Speed);previous=s.Speed;x=s.Along;
   }
   Must(peak<1.13f && s.Station==0);
   Console.WriteLine($"{pairs} journeys, {n} stops, {frames} samples, {s.Period:F2} s lap, {top} m/s, peak acceleration {peak:F3} m/s2");
  }
 }
""".replace("STOPS",stops).replace("LENGTH",str(length)).replace("DISTANCE",next(l for l in source.splitlines() if 'public float Distance(' in l))
cs+=source[source.index('public sealed class CoastalService'):]
with tempfile.TemporaryDirectory() as folder:
 d=Path(folder)
 (d/'Rail.cs').write_text(cs)
 (d/'Rail.runtimeconfig.json').write_text(json.dumps({'runtimeOptions':{'tfm':'net'+'.'.join(framework.name.split('.')[:2]),'framework':{'name':'Microsoft.NETCore.App','version':framework.name}}}))
 (d/'refs.rsp').write_text('\n'.join('-r:"'+str(p)+'"' for p in [framework/name for name in ['System.Private.CoreLib.dll','System.Runtime.dll','System.Console.dll']]))
 subprocess.run([dot/'dotnet.exe',sdk,'@refs.rsp','-nologo','-out:Rail.dll','Rail.cs'],cwd=d,check=True)
 subprocess.run([dot/'dotnet.exe','Rail.dll'],cwd=d,check=True)
