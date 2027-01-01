// The ground of the big island. No UVs: the pictures lie on the world in metres, so tiles of any size fit together.
// In the mesh (IslandLand.cs): colour = how much grass, earth, rock and sand; the first UVs are four numbers wide: tint / 2 and
// how grey it is; the second UV is the height of the water here, so the ground turns blue and dark with depth like SeaBed.shader.
Shader "Sheru/Island"
{
    Properties
    {
        _Grass ("Grass, also dry, forest and paddy", 2D) = "white" {}
        [Normal] _GrassNormal ("Close ground relief", 2D) = "bump" {}
        _Red ("Red earth, also paths", 2D) = "white" {}
        _Rock ("Rock", 2D) = "white" {}
        _Sand ("Sand, also town ground and concrete", 2D) = "white" {}
        // Not read now. They only keep a material that sets them free of errors.
        [HideInInspector] _Dry ("Dry grass", 2D) = "white" {}
        [HideInInspector] _Forest ("Forest floor", 2D) = "white" {}
        [HideInInspector] _Paddy ("Paddy", 2D) = "white" {}
        [HideInInspector] _Town ("Town ground", 2D) = "white" {}
        _GrassTint ("Grass tint", Color) = (1,1,1,1)
        _RedTint ("Earth tint", Color) = (1,1,1,1)
        _RockTint ("Rock tint", Color) = (1,1,1,1)
        _SandTint ("Sand tint", Color) = (1,1,1,1)
        _Metres ("Metres in one repeat: grass, earth, rock, sand", Vector) = (4,5,9,4)
        _Smoothness ("Smoothness", Range(0,1)) = .12
        _Deep ("Deep water", Color) = (.02,.2,.32,1)
        _Foam ("Foam at the beach", Range(0,1)) = .8
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" "RenderPipeline"="UniversalPipeline" }

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
        #include "../Resources/City/LiteLighting.hlsl"
        TEXTURE2D(_Grass); SAMPLER(sampler_Grass);
        TEXTURE2D(_GrassNormal);
        TEXTURE2D(_Red); TEXTURE2D(_Rock); TEXTURE2D(_Sand);
        CBUFFER_START(UnityPerMaterial)
        float4 _Metres;
        half4 _GrassTint, _RedTint, _RockTint, _SandTint, _Deep;
        half _Smoothness, _Foam;
        CBUFFER_END
        half _PlainSurfaces, _Rain;         // set by Surfaces.cs
        float4 _WaterSun;                   // set by World.cs
        ENDHLSL

        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            struct A { float4 p : POSITION; float3 n : NORMAL; half4 c : COLOR; float4 tint : TEXCOORD0; float2 water : TEXCOORD1; };
            struct V { float4 p : SV_POSITION; float3 w : TEXCOORD0; half3 n : TEXCOORD1; half4 c : COLOR; half4 tint : TEXCOORD2; half4 fog : TEXCOORD3; float level : TEXCOORD4; };
            V vert (A v)
            {
                V o; o.w = TransformObjectToWorld(v.p.xyz); o.p = TransformWorldToHClip(o.w); o.n = TransformObjectToWorldNormal(v.n);
                o.c = v.c; o.tint = v.tint; o.level = v.water.x;
                o.fog = half4(ComputeFogFactor(o.p.z), VertexLighting(o.w, o.n));
                return o;
            }
            half4 frag (V i) : SV_Target
            {
                half3 n = normalize(i.n);
                half4 w = max(i.c, 0); w /= max(dot(w, 1), .001);
                w = lerp(w, half4(0, 0, 1, 0), (1 - smoothstep(.6, .76, n.y)) * (1 - w.g * .6));     // steep ground is rock, only red cliffs keep some earth
                float2 g = i.w.xz / _Metres.x;
                half3 grass = SAMPLE_TEXTURE2D(_Grass, sampler_Grass, g).rgb;
                if (_PlainSurfaces < .5)        // a second, much larger and turned layer hides the repeat
                    grass = lerp(grass, SAMPLE_TEXTURE2D(_Grass, sampler_Grass, float2(g.x * .13 - g.y * .11, g.x * .11 + g.y * .13)).rgb, .4);
                half3 red = SAMPLE_TEXTURE2D(_Red, sampler_Grass, i.w.xz / _Metres.y).rgb;
                half3 sand = SAMPLE_TEXTURE2D(_Sand, sampler_Grass, i.w.xz / _Metres.w).rgb;
                // Cliffs get the picture from the side they face, so it is never stretched. The size of a pixel is worked out before the choice.
                float3 at = i.w / _Metres.z, dx = ddx(at), dy = ddy(at);
                // The real side of the triangle: the soft normal of the grid is too flat at a cliff
                half3 a = abs(normalize(cross(ddy(i.w), ddx(i.w)) + float3(0, 1e-5, 0)));
                bool top = a.y > .72, side = a.x > a.z;
                float2 uv = top ? at.xz : side ? at.zy : at.xy;
                float2 ux = top ? dx.xz : side ? dx.zy : dx.xy, uy = top ? dy.xz : side ? dy.zy : dy.xy;
                half3 rock = SAMPLE_TEXTURE2D_GRAD(_Rock, sampler_Grass, uv, ux, uy).rgb;
                // Keep the large colour patches at distance. At walking height use
                // the full grass grain and its matching normal, projected onto XZ.
                float3 toEye = _WorldSpaceCameraPos.xyz - i.w;
                half closeGrass = (1 - smoothstep(16.0, 225.0, dot(toEye, toEye))) * w.r;
                float2 detailUV = g * 2.35;
                float2 gx = ddx(detailUV), gy = ddy(detailUV);
                UNITY_BRANCH if (closeGrass > .001 && _LiteWorld < .5 && _PlainSurfaces < .5)
                {
                    half3 fine = SAMPLE_TEXTURE2D_GRAD(_Grass, sampler_Grass, detailUV, gx, gy).rgb;
                    grass = lerp(grass, fine, .35h * closeGrass);
                    half2 slope = UnpackNormal(SAMPLE_TEXTURE2D_GRAD(_GrassNormal, sampler_Grass, detailUV, gx, gy)).xy;
                    n = normalize(n + half3(slope.x, 0, slope.y) * (.55h * closeGrass));
                }
                half3 c = grass * _GrassTint.rgb * w.r + red * _RedTint.rgb * w.g + rock * _RockTint.rgb * w.b + sand * _SandTint.rgb * w.a;
                c = lerp(c, dot(c, half3(.3, .55, .15)).xxx, i.tint.a) * i.tint.rgb * 2;

                float under = i.level - i.w.y;                          // over 0 it lies under water
                half damp = saturate(1 - abs(under + .1) * 2.2);        // the wet edge
                c *= 1 - .35 * damp;
                half smoothness = lerp(_Smoothness, .6, damp);
                half rain = _Rain * saturate(n.y * 4 - 3);
                c *= 1 - .38 * rain;
                smoothness = lerp(smoothness, .6, rain * .7);

                half3 lit;
                UNITY_BRANCH if (_LiteWorld > .5)
                    lit = LiteSurface(c, n, GetWorldSpaceNormalizeViewDir(i.w), SampleSH(n), 0, 0, 0, i.fog.x).rgb;
                else
                {
                    InputData d = (InputData)0;
                    d.positionWS = i.w; d.normalWS = n; d.viewDirectionWS = GetWorldSpaceNormalizeViewDir(i.w);
                    d.shadowCoord = TransformWorldToShadowCoord(i.w);
                    d.fogCoord = i.fog.x; d.vertexLighting = i.fog.yzw; d.bakedGI = SampleSH(n);
                    d.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(i.p); d.shadowMask = 1;
                    SurfaceData s = (SurfaceData)0;
                    s.albedo = c; s.smoothness = smoothness; s.occlusion = 1; s.alpha = 1;
                    lit = UniversalFragmentPBR(d, s).rgb;
                }
                float day = .25 + .75 * saturate(dot(_WaterSun.rgb, .35));
                if (under > -.5)
                {
                    half3 deep = _Deep.rgb * day;
                    if (_LiteWorld > .5) deep = MixFog(deep, i.fog.x);      // LiteSurface has mixed the fog in already
                    lit = lerp(deep, lit, exp(-max(0, under) * float3(.75, .4, .33)));
                    // Waves run up the sand. Only at the sea, a lake lies still.
                    float roll = sin(_Time.y * .7 + i.w.x * .05 + i.w.z * .043) * .14 + sin(i.w.x * .31 - i.w.z * .27 + _Time.y) * .05;
                    half broken = .5 + .5 * sin(i.w.x * .83 + 1.7 * sin(i.w.z * 1.1 + _Time.y * .6)) * sin(i.w.z * 1.3 - i.w.x * .6);
                    half foam = saturate(1 - abs(under - .12 + roll) * 9) * (.35 + .65 * broken) * _Foam * (abs(i.level + .6) < .05 ? 1 : 0);
                    lit = lerp(lit, saturate(_WaterSun.rgb * .5 + .2), foam);
                }
                if (_LiteWorld > .5) return half4(lit, 1);
                return half4(MixFog(lit, i.fog.x), 1);
            }
            ENDHLSL
        }

        Pass
        {
            Tags { "LightMode"="DepthOnly" }
            ColorMask R
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            float4 vert (float4 p : POSITION) : SV_POSITION { return TransformObjectToHClip(p.xyz); }
            half4 frag (float4 p : SV_POSITION) : SV_Target { return p.z; }
            ENDHLSL
        }

        // Asked for by the shaded corners and the film camera, see Finish.shader
        Pass
        {
            Tags { "LightMode"="DepthNormals" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            struct V { float4 p : SV_POSITION; half3 n : TEXCOORD0; };
            V vert (float4 p : POSITION, float3 n : NORMAL) { V o; o.p = TransformObjectToHClip(p.xyz); o.n = TransformObjectToWorldNormal(n); return o; }
            half4 frag (V i) : SV_Target { return half4(normalize(i.n), 0); }
            ENDHLSL
        }
    }
}
