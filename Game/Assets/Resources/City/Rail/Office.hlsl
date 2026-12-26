#ifndef SHERU_OFFICE_INCLUDED
#define SHERU_OFFICE_INCLUDED
TEXTURE2D(_OfficeDay); SAMPLER(sampler_OfficeDay);
TEXTURE2D(_OfficeNight); SAMPLER(sampler_OfficeNight);
TEXTURECUBE(_OfficeProbe); SAMPLER(sampler_OfficeProbe);
TEXTURE2D(_OfficeSurface);
half _OfficeReady, _OfficeDusk, _OfficeLive;
half4 OfficeGlass(float2 uv, float3 pos, half3 n, half fog, float seed)
{
    float2 tile = uv + float2(floor(frac(seed*.173)*4),floor(frac(seed*.259)*4))*.25;
    float2 bays = tile*float2(8,4);
    half3 mask = SAMPLE_TEXTURE2D(_OfficeSurface,sampler_OfficeDay,tile).rgb;
    half pane = mask.b;
    half3 day = SAMPLE_TEXTURE2D(_OfficeDay,sampler_OfficeDay,tile).rgb;
    half3 night = SAMPLE_TEXTURE2D(_OfficeNight,sampler_OfficeNight,tile).rgb;
    half occupancy = frac(sin(dot(floor(bays),float2(27.3,31.11))+seed)*3567.513);
    half3 lamp = night * lerp(.43,1.22,smoothstep(.12,.65,occupancy));
    half3 baseRGB = lerp(day,night*.43,_OfficeDusk);
    // Painted aluminium and coated glass have different roughness and reflectance.
    half metallic = mask.r;
    half roughness = mask.g;
    half3 view = GetWorldSpaceNormalizeViewDir(pos);
    n *= dot(n,view)<0 ? -1 : 1;
    half3 ray = reflect(-view,n);
    half3 env = lerp(day,night,_OfficeDusk);
    UNITY_BRANCH if(_OfficeLive>.5)
        env=SAMPLE_TEXTURECUBE_LOD(_OfficeProbe,sampler_OfficeProbe,ray,roughness*4).rgb;
    half alpha=1;
    BRDFData b;
    InitializeBRDFData(baseRGB,metallic,half3(.04,.04,.04),1-roughness,alpha,b);
    half edge=1-saturate(dot(n,view));
    half3 lit=LightingPhysicallyBased(b,GetMainLight(),n,view);
    lit+=EnvironmentBRDF(b,max(SampleSH(n),half3(.15,.17,.2)),env,edge*edge*edge*edge);
    half coat = pane*(.52+.32*edge*edge);
    lit=lerp(lit,env,coat);
    lit+=lamp*_OfficeDusk*(.36+pane*.63);
    return half4(MixFog(lit,fog),1);
}
#endif
