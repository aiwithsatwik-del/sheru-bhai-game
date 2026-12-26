#ifndef SHERU_LITE_LIGHT
#define SHERU_LITE_LIGHT
half _LiteWorld;
TEXTURE2D(_LiteSky);
SAMPLER(sampler_LiteSky);
half4 LiteSurface(half3 baseRGB, half3 normal, half3 view, half3 indirect,
                  half metal, half coat, half3 glow, half fogAmount)
{
    Light key = GetMainLight();
    #if defined(_ROOM)
    // The light atlas already accounts for windows, ceilings and lamps.
    half3 light = max(indirect,half3(.055,.046,.041));
    #else
    half3 light = max(indirect,half3(.10,.106,.135)) + key.color * saturate(dot(normal,key.direction)) * .67;
    #endif
    half3 result = baseRGB * light;
    UNITY_BRANCH if (metal + coat > .03)
    {
        half3 dir = reflect(-view,normal);
        half3 env = SAMPLE_TEXTURE2D(_LiteSky,sampler_LiteSky,dir.xy * .5 + .5).rgb;
        half edge = 1 - saturate(dot(view,normal));
        half3 tint = lerp(half3(1,1,1),baseRGB,metal);
        result = lerp(result,env * tint * (.23 + light * .93),
            saturate(metal * .56 + coat * (.11 + edge * edge * .52)));
    }
    return half4(MixFog(result + glow,fogAmount),1);
}
#endif
