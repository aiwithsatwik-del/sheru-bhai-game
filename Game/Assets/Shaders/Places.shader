// The friend's 36 buildings (and the next ones made the same way), seen from close by.
// All of them share ONE set of pictures: three stacks of 130 tiles (colour, normal, metal and shine). The red mesh colour says
// which tile a triangle uses, so a whole building is one draw call although it has up to 50 materials. Alpha is how clear glass is.
// The second UVs carry the building's own bake: red is soft shadow, green is worn edges, blue is dirt. Parts without a bake
// (doors, furniture that moves) have second UVs below zero.
// The light is the same as in Finish.shader. Medium and far versions use Finish.shader with their own small pictures.
Shader "Sheru/Places"
{
    Properties
    {
        [NoScaleOffset] _BaseMap ("Bake of this building (second UVs)", 2D) = "white" {}
        [NoScaleOffset] _Colours ("Colour tiles", 2DArray) = "" {}
        [NoScaleOffset] _Normals ("Normal tiles", 2DArray) = "" {}
        [NoScaleOffset] _Masks ("Metal, shadow, glow, smoothness tiles", 2DArray) = "" {}
        [NoScaleOffset] _WearMap ("Wear", 2D) = "gray" {}
        _WearSize ("Wear: metres in one repeat", Float) = 1.5
        _Wear ("Wear: how much the shine varies", Range(0,1)) = .12
        _Grime ("Wear: how much the colour varies", Range(0,1)) = .12
        _Outdoor ("Gets wet in the rain", Range(0,1)) = 0
        _Glow ("How strongly lamps and screens shine", Float) = 1.6
        _Baked ("There is a baked picture", Range(0,1)) = 1
        [Enum(UnityEngine.Rendering.BlendMode)] _Src ("Source", Float) = 1
        [Enum(UnityEngine.Rendering.BlendMode)] _Dst ("Target", Float) = 0
        _ZWrite ("Writes depth", Float) = 1
        [Enum(UnityEngine.Rendering.CullMode)] _Cull ("Cull", Float) = 2
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" "RenderPipeline"="UniversalPipeline" }
        Cull [_Cull]

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
        TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
        TEXTURE2D_ARRAY(_Colours); SAMPLER(sampler_Colours); TEXTURE2D_ARRAY(_Normals); SAMPLER(sampler_Normals); TEXTURE2D_ARRAY(_Masks);
        TEXTURE2D(_WearMap); SAMPLER(sampler_WearMap);
        CBUFFER_START(UnityPerMaterial)
        float _WearSize;
        half _Wear, _Grime, _Outdoor, _Glow, _Baked;
        CBUFFER_END
        half _PlainSurfaces, _Rain;         // set by Surfaces.cs
        struct A { float4 p : POSITION; float3 n : NORMAL; half4 c : COLOR; float4 t : TANGENT; float2 uv0 : TEXCOORD0; float2 uv : TEXCOORD1; UNITY_VERTEX_INPUT_INSTANCE_ID };

        /// Lays the wear picture over the side of the model that this point faces. Also returns the grain as a direction.
        half4 WearAt(float3 p, half3 n, float3 dx, float3 dy, float size, out half3 grain)
        {
            half3 a = abs(n);
            bool top = a.y >= a.x && a.y >= a.z, side = a.x > a.z;
            float2 uv = top ? p.xz : side ? p.zy : p.xy;
            float2 ux = top ? dx.xz : side ? dx.zy : dx.xy, uy = top ? dy.xz : side ? dy.zy : dy.xy;
            half4 w = SAMPLE_TEXTURE2D_GRAD(_WearMap, sampler_WearMap, uv / size, ux / size, uy / size) * 2 - 1;
            grain = top ? half3(w.b, 0, w.a) : side ? half3(0, w.a, w.b) : half3(w.b, w.a, 0);
            return w;
        }
        ENDHLSL

        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Blend [_Src] [_Dst], One OneMinusSrcAlpha
            ZWrite [_ZWrite]
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            // Every line here doubles the build time. Left out on purpose: lamps per corner and clustered lamps (Picture.cs
            // sets plain Forward), and instancing, because Unity's own batching draws these models.
            #pragma require 2darray
            #pragma multi_compile_fog
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_BOX_PROJECTION
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            struct V { float4 p : SV_POSITION; float3 w : TEXCOORD0; half3 n : TEXCOORD1; float2 uv : TEXCOORD2; half4 fog : TEXCOORD3; nointerpolation half2 c : TEXCOORD8;
                float2 uv0 : TEXCOORD4; half4 t : TEXCOORD5; float3 o : TEXCOORD6; half3 on : TEXCOORD7; };
            V vert (A v)
            {
                V o; UNITY_SETUP_INSTANCE_ID(v);
                o.w = TransformObjectToWorld(v.p.xyz); o.p = TransformWorldToHClip(o.w); o.n = TransformObjectToWorldNormal(v.n);
                o.uv = v.uv; o.uv0 = v.uv0; o.c = v.c.ra; o.o = v.p.xyz; o.on = v.n;
                o.t = half4(TransformObjectToWorldDir(v.t.xyz), v.t.w * GetOddNegativeScale());
                o.fog = half4(ComputeFogFactor(o.p.z), VertexLighting(o.w, o.n));
                return o;
            }
            half4 frag (V i, FRONT_FACE_TYPE side : FRONT_FACE_SEMANTIC) : SV_Target
            {
                float tile = floor(i.c.x * 255 + .5);
                half3 n = normalize(i.n), flat_ = n;
                half3 bake = lerp(half3(1, 0, 0), SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv).rgb, i.uv.x < 0 ? 0 : _Baked);
                half4 c = half4(SAMPLE_TEXTURE2D_ARRAY(_Colours, sampler_Colours, i.uv0, tile).rgb, i.c.y);
                half4 mask = SAMPLE_TEXTURE2D_ARRAY(_Masks, sampler_Colours, i.uv0, tile);
                half metallic = mask.r, shadow = 1, smoothness = mask.a;
                half3 bump = UnpackNormal(SAMPLE_TEXTURE2D_ARRAY(_Normals, sampler_Normals, i.uv0, tile));
                n = normalize(TransformTangentToWorld(bump, half3x3(i.t.xyz, cross(n, i.t.xyz) * i.t.w, n)));
                float3 dx = ddx(i.o), dy = ddy(i.o);
                half spots = 0, smudge = 0;
                if (_PlainSurfaces < .5)
                {
                    half3 unused;
                    half4 fine = WearAt(i.o, i.on, dx, dy, _WearSize, unused);
                    spots = WearAt(i.o + 3.7, i.on, dx, dy, _WearSize * 5.3, unused).r;      // the large ones come from a much bigger repeat
                    smudge = fine.g;
                    half worn = spots * .55 + fine.r * .3 + smudge * .35;
                    smoothness = saturate(smoothness - worn * _Wear);
                    c.rgb *= 1 + (spots * .7 + fine.r * .3) * _Grime;
                }
                c.rgb = lerp(c.rgb, c.rgb * half3(.62, .55, .47), bake.b * .55);
                c.rgb = lerp(c.rgb, c.rgb * 1.18 + .03, bake.g * .6 * saturate(1 + smudge * 1.5));       // chipped, not a clean line
                c.rgb *= lerp(.72, 1, bake.r);              // the sun is bright here, so contact shadows need a little help
                shadow *= bake.r;
                smoothness *= 1 - .4 * bake.b;
                // Water: ground gets puddles in its low spots, cloth and fur get dark and shiny
                half rain = _Rain * _Outdoor, up = saturate(flat_.y * 4 - 3);
                half puddle = rain * up * smoothstep(-.1, .35, spots + smudge * .15);
                half wet = max(rain * .7, puddle);
                c.rgb *= 1 - .42 * wet * (1 - metallic);
                smoothness = lerp(smoothness, max(smoothness, .72), wet);
                smoothness = lerp(smoothness, .95, puddle);
                n = normalize(lerp(n, flat_, puddle * .9));
                // Far away, bumps smaller than a pixel turn into roughness. Without this, shiny things flicker.
                half3 nx = ddx(n), ny = ddy(n);
                float rough = 1 - smoothness;
                rough = sqrt(sqrt(saturate(rough * rough * rough * rough + min((float)(dot(nx, nx) + dot(ny, ny)), .36) * .5)));
                smoothness = 1 - rough;
                n *= IS_FRONT_VFACE(side, 1, -1);
                flat_ *= IS_FRONT_VFACE(side, 1, -1);
                InputData d = (InputData)0;
                d.positionWS = i.w; d.normalWS = n; d.viewDirectionWS = GetWorldSpaceNormalizeViewDir(i.w);
                d.shadowCoord = TransformWorldToShadowCoord(i.w);
                d.fogCoord = i.fog.x; d.vertexLighting = i.fog.yzw; d.bakedGI = SampleSH(n);
                d.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(i.p); d.shadowMask = 1;
                SurfaceData s = (SurfaceData)0;
                s.albedo = c.rgb; s.metallic = metallic; s.smoothness = smoothness; s.occlusion = shadow; s.alpha = c.a;
                s.emission = c.rgb * (mask.b * _Glow);
                half4 lit = UniversalFragmentPBR(d, s);
                half alpha = saturate(c.a + max(lit.r, max(lit.g, lit.b)) * .25 * step(c.a, .99));      // a bright reflection hides what is behind the glass
                return half4(MixFog(lit.rgb, i.fog.x), alpha);
            }
            ENDHLSL
        }

        Pass
        {
            Tags { "LightMode"="ShadowCaster" }
            ColorMask 0
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"
            float3 _LightDirection;
            struct V { float4 p : SV_POSITION; half a : TEXCOORD0; };
            V vert (A v)
            {
                V o; UNITY_SETUP_INSTANCE_ID(v);
                o.p = TransformWorldToHClip(ApplyShadowBias(TransformObjectToWorld(v.p.xyz), TransformObjectToWorldNormal(v.n), _LightDirection));
                #if UNITY_REVERSED_Z
                o.p.z = min(o.p.z, o.p.w * UNITY_NEAR_CLIP_VALUE);
                #else
                o.p.z = max(o.p.z, o.p.w * UNITY_NEAR_CLIP_VALUE);
                #endif
                o.a = v.c.a;
                return o;
            }
            half4 frag (V i) : SV_Target { clip(i.a - .9); return 0; }
            ENDHLSL
        }

        // Used when the picture effects need the distance of every point first. Without it, walls would be missing there.
        Pass
        {
            Tags { "LightMode"="DepthOnly" }
            ColorMask R
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            struct V { float4 p : SV_POSITION; half a : TEXCOORD0; };
            V vert (A v) { V o; UNITY_SETUP_INSTANCE_ID(v); o.p = TransformObjectToHClip(v.p.xyz); o.a = v.c.a; return o; }
            half4 frag (V i) : SV_Target { clip(i.a - .9); return i.p.z; }
            ENDHLSL
        }

        // The same, with the way each point looks. Unity 6.7 asks for this one for the shaded corners, and then takes the distance from it
        // too. Without it everything counted as endlessly far away: a film camera's blur lay over the whole picture, faces included.
        Pass
        {
            Tags { "LightMode"="DepthNormals" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            struct V { float4 p : SV_POSITION; half a : TEXCOORD0; half3 n : TEXCOORD1; };
            V vert (A v) { V o; UNITY_SETUP_INSTANCE_ID(v); o.p = TransformObjectToHClip(v.p.xyz); o.a = v.c.a; o.n = TransformObjectToWorldNormal(v.n); return o; }
            half4 frag (V i, FRONT_FACE_TYPE side : FRONT_FACE_SEMANTIC) : SV_Target
            {
                clip(i.a - .9);
                return half4(normalize(i.n) * IS_FRONT_VFACE(side, 1, -1), 0);
            }
            ENDHLSL
        }
    }
}
