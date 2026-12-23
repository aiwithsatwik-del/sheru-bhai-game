// Sky with sun, soft clouds and stars. No textures, so it costs no memory.
Shader "Sheru/Sky"
{
    Properties
    {
        _Top ("Top", Color) = (.25,.5,.9,1)
        _Horizon ("Horizon", Color) = (.72,.84,.93,1)
        _SunColor ("Sun colour", Color) = (1,.95,.84,1)
        _SunDirection ("Sun direction", Vector) = (0,.7,.7,0)
        _Clouds ("Clouds", Range(0,1)) = .45
        _Stars ("Stars", Range(0,1)) = 0
    }
    SubShader
    {
        Tags { "Queue"="Background" "RenderType"="Background" "PreviewType"="Skybox" "RenderPipeline"="UniversalPipeline" }
        Cull Off ZWrite Off
        Pass
        {
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
            float4 _Top, _Horizon, _SunColor, _SunDirection;
            float _Clouds, _Stars;
            CBUFFER_END
            struct A { float4 p : POSITION; };
            struct V { float4 p : SV_POSITION; float3 d : TEXCOORD0; };
            V vert (A v) { V o; o.p = TransformObjectToHClip(v.p.xyz); o.d = v.p.xyz; return o; }
            float hash (float2 p) { p = frac(p * float2(123.34, 345.45)); p += dot(p, p + 34.345); return frac(p.x * p.y); }
            float noise (float2 p)
            {
                float2 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f);
                return lerp(lerp(hash(i), hash(i + float2(1,0)), f.x), lerp(hash(i + float2(0,1)), hash(i + 1), f.x), f.y);
            }
            half4 frag (V i) : SV_Target
            {
                float3 d = normalize(i.d);
                float h = saturate(d.y);
                float3 top = _Top.rgb * _Top.rgb;                     // deeper blue overhead
                float3 c = lerp(_Horizon.rgb, top, pow(h, .55));
                float s = saturate(dot(d, normalize(_SunDirection.xyz)));
                c += _SunColor.rgb * (pow(s, 900) * 6 + pow(s, 12) * .16);
                if (d.y > .02)
                {
                    float2 q = d.xz / (d.y + .12) * 1.3 + _Time.y * .006;
                    float n = noise(q) * .55 + noise(q * 2.3 + 7) * .3 + noise(q * 5.1) * .15;
                    float cloud = smoothstep(1 - _Clouds * .85, 1.15 - _Clouds * .5, n + .22) * smoothstep(.02, .22, d.y);
                    c = lerp(c, _Horizon.rgb * .55 + _SunColor.rgb * .5, cloud * .85);
                    if (_Stars > .01)
                    {
                        float2 g = d.xz / (d.y + .6) * 70;
                        float2 k = frac(g) - .5;
                        c += _Stars * (1 - cloud) * step(.965, hash(floor(g))) * smoothstep(.12, 0, dot(k, k) * 4);
                    }
                }
                return half4(c, 1);
            }
            ENDHLSL
        }
    }
}
