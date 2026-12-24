// Water drops, and with "ring" on, circles that spread on the surface. Lit by the time of day.
Shader "Sheru/Splash"
{
    Properties { [Toggle] _Ring ("Ring", Float) = 0 }
    SubShader
    {
        Tags { "RenderType"="Transparent" "Queue"="Transparent+5" "RenderPipeline"="UniversalPipeline" }
        Blend SrcAlpha OneMinusSrcAlpha ZWrite Off Cull Off
        Pass
        {
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
            float _Ring;
            CBUFFER_END
            float4 _WaterSky, _WaterSun;
            struct A { float4 p : POSITION; float4 c : COLOR; float2 u : TEXCOORD0; };
            struct V { float4 p : SV_POSITION; half4 c : COLOR; float2 u : TEXCOORD0; };
            V vert (A v)
            {
                V o; o.p = TransformObjectToHClip(v.p.xyz); o.u = v.u * 2 - 1;
                o.c = half4(v.c.rgb * saturate(_WaterSky.rgb * .6 + _WaterSun.rgb * .3 + .06), v.c.a);
                return o;
            }
            half4 frag (V i) : SV_Target
            {
                float r = length(i.u);
                float dot_ = saturate(1 - r * r);
                float a = atan2(i.u.y, i.u.x);
                float wobble = r + .03 * sin(a * 5) + .02 * sin(a * 9 + 1);
                float ring = smoothstep(.12, 0, abs(wobble - .84)) + .45 * smoothstep(.09, 0, abs(wobble - .58));
                return half4(i.c.rgb, i.c.a * lerp(dot_ * dot_ * .9, ring * .5, _Ring));
            }
            ENDHLSL
        }
    }
}
