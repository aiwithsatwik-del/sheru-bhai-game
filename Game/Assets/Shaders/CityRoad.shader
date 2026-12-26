// For ChatGPT's bike, car, fountain and palm. Their colours are stored in the mesh, so one material covers
// many finishes without big pictures. The leaf, bark and lotus pictures use the second UV set. Fine detail
// (panel gaps, dirt, worn edges) uses the first set and is multiplied with the colours.
// Buildings use it the other way round: the repeating picture is on the first UVs, and the second set carries
// ChatGPT's baked picture. Rooms have their baked light there instead: red is daylight, green is lamp light.
// Red is soft shadow, green is worn edges, blue is dirt in corners.
// Characters use the building way too, without a bake.
//
// What keeps a surface from looking like plastic: "wear" is one small picture (SceneBuilder.WearPicture) laid over the
// model in metres, not by its UVs. It varies shine and colour, so nothing is equally smooth everywhere, the repeats of
// the big pictures don't show, and models without UVs (the cars) get it too. Low graphics skips it (_PlainSurfaces).
// Red is large soft spots, green is fine smudges, blue and alpha are the slope of a fine grain.
Shader "Sheru/CityRoad"
{
    Properties
    {
        _OldRoad ("Patched aggregate", 2D) = "white" {}
        _LargeRoad ("90 metre tonal variation", 2D) = "gray" {}
        _RoadMode ("Asphalt mix", Float) = 0
        _BaseMap ("Picture (second UVs)", 2D) = "white" {}
        [Toggle(_DETAIL)] _UseDetail ("Use detail pictures", Float) = 0
        [Toggle(_BUILDING)] _UseBake ("The picture is a building bake", Float) = 0
        [Toggle(_ROOM)] _UseRoom ("The picture is baked room light", Float) = 0
        _MeshPaint ("Rooms: use the colours in the mesh", Range(0,1)) = 1
        _UseMask ("Rooms: use the metal picture", Range(0,1)) = 1
        _Tint ("Tint for buildings", Color) = (1,1,1,1)
        _DetailMap ("Detail colour (first UVs)", 2D) = "white" {}
        [Normal] _BumpMap ("Detail normal (first UVs)", 2D) = "bump" {}
        _BumpPower ("Detail normal strength", Range(0,3)) = 1
        _MaskMap ("Metal, shadow, smoothness (first UVs)", 2D) = "white" {}
        _Baked ("There is a baked picture", Range(0,1)) = 1
        [NoScaleOffset] _WearMap ("Wear", 2D) = "gray" {}
        _WearSize ("Wear: metres in one repeat", Float) = 1.5
        _Wear ("Wear: how much the shine varies", Range(0,1)) = 0
        _Grime ("Wear: how much the colour varies", Range(0,1)) = 0
        _Grain ("Wear: fine grain", Range(0,1)) = 0
        _Contrast ("Contrast of the smoothness picture", Range(1,4)) = 1
        _Middle ("Middle of the smoothness picture", Range(0,1)) = .5
        _Goal ("Where that middle should be", Range(0,1)) = .5
        _Coat ("Clear lacquer on top", Range(0,1)) = 0
        _Fuzz ("Soft light on cloth and fur", Range(0,1)) = 0
        _Outdoor ("Gets wet in the rain", Range(0,1)) = 0
        _Wet ("Wet now", Range(0,1)) = 0
        _Metallic ("Metallic", Range(0,1)) = 0
        _Smoothness ("Smoothness", Range(0,1)) = .5
        _Cutoff ("Cut-out", Range(0,1)) = 0
        [Enum(UnityEngine.Rendering.CullMode)] _Cull ("Cull", Float) = 2
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" "RenderPipeline"="UniversalPipeline" }
        Cull [_Cull]

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
        #include "../Resources/City/LiteLighting.hlsl"
        #include "../Resources/City/Rail/Office.hlsl"
        TEXTURE2D(_SignalBank); SAMPLER(sampler_SignalBank);
        half _CityNight;
        float4 _StreetPools[12];
        TEXTURE2D(_OldRoad); SAMPLER(sampler_OldRoad);
        TEXTURE2D(_LargeRoad); SAMPLER(sampler_LargeRoad);
        TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
        TEXTURE2D(_DetailMap); SAMPLER(sampler_DetailMap); TEXTURE2D(_BumpMap); SAMPLER(sampler_BumpMap); TEXTURE2D(_MaskMap);
        TEXTURE2D(_WearMap); SAMPLER(sampler_WearMap);
        CBUFFER_START(UnityPerMaterial)
        float4 _BaseMap_ST, _DetailMap_ST;
        half4 _Tint;
        half _Metallic, _Smoothness, _Cutoff, _BumpPower, _MeshPaint, _UseMask;
        float _WearSize;
        half _RoadMode;
        half _Baked, _Wear, _Grime, _Grain, _Contrast, _Middle, _Goal, _Coat, _Fuzz, _Outdoor, _Wet;
        CBUFFER_END
        half _PlainSurfaces, _Rain;         // set by Surfaces.cs
        half4 _RoomDay, _RoomLamp;          // set by World.cs, so rooms follow the time of day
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
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            // Every line here doubles the build time. Left out on purpose: lamps per corner and clustered lamps (Picture.cs
            // sets plain Forward), and instancing, because Unity's own batching draws these models.
            #pragma multi_compile_fog
            #pragma shader_feature_local _DETAIL
            #pragma shader_feature_local_fragment _ _BUILDING _ROOM
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_BOX_PROJECTION
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            struct V { float4 p : SV_POSITION; float3 w : TEXCOORD0; half3 n : TEXCOORD1; float2 uv : TEXCOORD2; half4 fog : TEXCOORD3; half4 c : COLOR;
                float2 uv0 : TEXCOORD4;
                #if defined(_DETAIL)
                half4 t : TEXCOORD5;
                #endif
                float3 o : TEXCOORD6; half3 on : TEXCOORD7;
                UNITY_VERTEX_INPUT_INSTANCE_ID };
            V vert (A v)
            {
                V o; UNITY_SETUP_INSTANCE_ID(v); UNITY_TRANSFER_INSTANCE_ID(v, o);
                o.w = TransformObjectToWorld(v.p.xyz); o.p = TransformWorldToHClip(o.w); o.n = TransformObjectToWorldNormal(v.n);
                o.uv = TRANSFORM_TEX(v.uv, _BaseMap); o.c = v.c; o.o = v.p.xyz; o.on = v.n;
                o.uv0 = TRANSFORM_TEX(v.uv0, _DetailMap);
                #if defined(_DETAIL)
                o.t = half4(TransformObjectToWorldDir(v.t.xyz), v.t.w * GetOddNegativeScale());
                #endif
                o.fog = half4(ComputeFogFactor(o.p.z), VertexLighting(o.w, o.n));
                return o;
            }
            half4 frag (V i, FRONT_FACE_TYPE side : FRONT_FACE_SEMANTIC) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                half4 c = 1;
                #if defined(_BUILDING) || defined(_ROOM)
                c = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv);
                #endif
                clip(c.a - _Cutoff);
                half metallic = _Metallic, smoothness = _Smoothness, shadow = 1;
                half3 n = normalize(i.n), flat_ = n;
                half3 paint = _RoadMode >= 0 ? 1 : i.c.rgb;
                #if defined(_BUILDING)
                half3 bake = lerp(half3(1, 0, 0), c.rgb, _Baked);
                c = half4(_Tint.rgb, 1);
                paint = 1;
                #elif defined(_ROOM)
                half2 baked = c.rg * c.rg * 4;
                c = half4(_Tint.rgb, 1);
                paint = lerp(1, paint, _MeshPaint);
                #endif
                UNITY_BRANCH if (_LiteWorld > .5 && _RoadMode >= 0)
                {
                    #if defined(_DETAIL)
                    c.rgb *= SAMPLE_TEXTURE2D(_DetailMap, sampler_DetailMap, i.uv0).rgb;
                    #endif
                    #if defined(_BUILDING)
                    c.rgb *= lerp(.54,1,bake.r);
                    #endif
                    n *= IS_FRONT_VFACE(side, 1, -1);
                    half3 ambient = SampleSH(n);
                    #if defined(_ROOM)
                    ambient = baked.r * _RoomDay.rgb + baked.g * _RoomLamp.rgb;
                    #endif
                    return LiteSurface(c.rgb * paint,n,GetWorldSpaceNormalizeViewDir(i.w),
                        ambient,metallic,_Coat,0,i.fog.x);
                }
                #if defined(_DETAIL)
                c.rgb *= SAMPLE_TEXTURE2D(_DetailMap, sampler_DetailMap, i.uv0).rgb;
                half4 mask = SAMPLE_TEXTURE2D(_MaskMap, sampler_DetailMap, i.uv0);
                #if defined(_ROOM)
                metallic = lerp(metallic, mask.r, _UseMask); smoothness = lerp(smoothness, mask.a, _UseMask); shadow = lerp(1, mask.g, _UseMask);
                #else
                metallic = mask.r; shadow = mask.g; smoothness = mask.a;
                #endif
                half3 bump = UnpackNormalScale(SAMPLE_TEXTURE2D(_BumpMap, sampler_BumpMap, i.uv0), _BumpPower);
                n = normalize(TransformTangentToWorld(bump, half3x3(i.t.xyz, cross(n, i.t.xyz) * i.t.w, n)));
                smoothness = saturate((smoothness - _Middle) * _Contrast + _Goal);
                #endif
                // Five road samples even with coarse wear enabled on Low.
                half clouds = SAMPLE_TEXTURE2D(_LargeRoad,sampler_LargeRoad,i.w.xz/90).r-.5;
                if (_RoadMode > .5)
                {
                    half age = saturate(i.c.r + clouds*.39);
                    half dLane = abs(i.uv.x);
                    half track = 1 - smoothstep(.08,.38,abs(abs(dLane-1.75)-.81));
                    track = max(track*.8,i.c.g);
                    n = normalize(n + half3(.012*sin(i.uv.x),0,.012*cos(i.uv.x)));
                    half dust = saturate(i.c.b);
                    c.rgb = lerp(c.rgb,SAMPLE_TEXTURE2D(_OldRoad,sampler_OldRoad,i.uv0).rgb,age);
                    c.rgb *= (1 + clouds*.47 - track*.16);
                    c.rgb = lerp(c.rgb,half3(.29,.19,.10),dust*.34);
                    smoothness = saturate(smoothness + track*.19 - dust*.13 + clouds*.24);
                }
                float3 dx = ddx(i.o), dy = ddy(i.o);
                half spots = clouds, smudge = 0;
                if (_PlainSurfaces < .5)
                {
                    half3 grain, unused;
                    half4 fine = WearAt(i.o, i.on, dx, dy, _WearSize, grain);
                    spots = WearAt(i.o + 3.7, i.on, dx, dy, _WearSize * 5.3, unused).r;      // the large ones come from a much bigger repeat
                    smudge = fine.g;
                    half worn = spots * .55 + fine.r * .3 + smudge * .35;
                    smoothness = saturate(smoothness - worn * _Wear);
                    c.rgb *= 1 + (spots * .7 + fine.r * .3) * _Grime;
                    n = normalize(n + TransformObjectToWorldDir(grain, false) * _Grain);
                }
                #if defined(_BUILDING)
                c.rgb = lerp(c.rgb, c.rgb * half3(.62, .55, .47), bake.b * .55);
                c.rgb = lerp(c.rgb, c.rgb * 1.18 + .03, bake.g * .6 * saturate(1 + smudge * 1.5));       // chipped, not a clean line
                c.rgb *= lerp(.72, 1, bake.r);              // the sun is bright here, so contact shadows need a little help
                shadow *= bake.r;
                smoothness *= 1 - .4 * bake.b;
                #endif
                // Water: ground gets puddles in its low spots, cloth and fur get dark and shiny
                half rain = _Rain * _Outdoor, up = saturate(flat_.y * 4 - 3);
                half puddle = rain * up * smoothstep(-.1, .35, spots + smudge * .15 + _RoadMode*(i.c.b*.29 + i.c.g*.13));
                half wet = max(max(rain * .7, puddle), _Wet);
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
                #if defined(_ROOM)
                d.bakedGI = baked.r * _RoomDay.rgb + baked.g * _RoomLamp.rgb;
                #endif
                SurfaceData s = (SurfaceData)0;
                s.albedo = c.rgb * paint; s.metallic = metallic; s.smoothness = smoothness; s.occlusion = shadow; s.alpha = 1;
                // Positive UV1.y values on fittings are one-based lens and lamp tags.
                #if defined(_DETAIL)
                if (_RoadMode < -1.5)
                {
                    if (_OfficeReady>.5 && i.uv.x>1.5) return OfficeGlass(i.uv0*.25,i.w,normalize(i.n),i.fog.x,i.uv.y);
                    // Window bays have UV0 repeats per storey and a shared seed in UV1.
                    float2 cell = floor(i.uv0) + float2(i.uv.y, i.uv.y*.35);
                    float3 bits = frac(cell.xyx * float3(.1031,.1030,.0973));
                    bits += dot(bits,bits.yzx + 33.33);
                    half room = frac((bits.x + bits.y) * bits.z);
                    half2 pane = abs(frac(i.uv0) - half2(.5,.52));
                    half fade = saturate(1.3 - length(i.w - _WorldSpaceCameraPos) / 700);
                    half inside = (1 - smoothstep(.34,.40,pane.y)) * (1 - smoothstep(.38,.43,pane.x));
                    half3 lamp = lerp(half3(.33,.55,.74),half3(1,.65,.31),step(.12,room));
                    s.emission = lamp * _CityNight * inside * step(room,.35) * (.42 + .41 * fade);
                    // Profiles share a single material and draw. Filter the thin mullions
                    // and steel diagonals before they become smaller than a pixel.
                    float profile=floor((i.uv.x+.15)*.5);
                    if (profile>.5)
                    {
                        float u=i.uv.x-2*profile;
                        float2 f=frac(i.uv0);
                        float2 aa=max(fwidth(i.uv0),.0001);
                        float edgeDist=min(u,1-u);
                        float fw=max(fwidth(u),.0001);
                        half corners=1-smoothstep(.013-fw,.013+fw,edgeDist);
                        half band=1-smoothstep(.18-aa.y,.18+aa.y,abs(f.y-.5));
                        half sill=1-smoothstep(.03-aa.y,.03+aa.y,min(f.y,1-f.y));
                        half fin=1-smoothstep(.093-2*aa.x,.093+2*aa.x,abs(frac(i.uv0.x*2)-.5));
                        float2 braceUV=float2(i.uv0.x+i.uv0.y,i.uv0.x-i.uv0.y)*.24;
                        float2 dBrace=abs(frac(braceUV)-.5);
                        float width=max(.0001,(aa.x+aa.y)*.24);
                        half brace=1-smoothstep(.018-width,.018+width,min(dBrace.x,dBrace.y));
                        half frame=profile<1.5 ? max(band,fin*.25) :
                                   profile<2.5 ? max(fin,sill*.44) : max(brace,fin*.22);
                        frame=max(frame,corners);
                        half3 glass=lerp(half3(.042,.066,.086),half3(.125,.19,.24),saturate(i.w.y/115));
                        glass*=.84+.26*room;
                        half3 stone=profile<1.5 ? half3(.58,.62,.64) : half3(.46,.51,.54);
                        s.albedo=lerp(glass,stone,frame)*lerp(1,paint,.27);
                        s.smoothness=lerp(.78,.29,frame);
                        s.metallic=lerp(.31,.045,frame);
                        s.emission*=1-frame;
                    }
                    if (i.c.a < .05)
                        s.emission = half3(3,.03,.01) * step(.54,sin(_Time.y * 3.4 + i.uv.y)) * _CityNight;
                }
                else if (_RoadMode < -.5 && i.uv.y > 6.5)
                {
                    half3 signColour = SAMPLE_TEXTURE2D(_BaseMap,sampler_BaseMap,i.uv0).rgb;
                    s.albedo=signColour;
                    s.emission=signColour*(.1+.4*_CityNight);
                }
                else if (_RoadMode < -.5 && i.uv.y > .5)
                {
                    half4 state = SAMPLE_TEXTURE2D_LOD(_SignalBank,sampler_SignalBank,float2(i.uv.x,.5),0);
                    float tag = round(i.uv.y);
                    half on = tag==1 ? state.r : tag==2 ? state.g : tag==3 ? state.b :
                              tag==4 ? state.a : tag==5 ? 1-state.a : _CityNight;
                    s.emission = paint * (on * 3.5 + .028);
                    s.albedo *= .06;
                }
                #endif
                UNITY_BRANCH if (_LiteWorld > .5) return LiteSurface(s.albedo,n,d.viewDirectionWS,d.bakedGI,metallic,_Coat,s.emission,i.fog.x);
                half4 lit = UniversalFragmentPBR(d, s);
                half edge = 1 - saturate(dot(n, d.viewDirectionWS));
                lit.rgb += s.albedo * d.bakedGI * (_Fuzz * edge * edge * edge * 2.5 * shadow);
                if (_Coat > 0)
                {
                    half facing = saturate(dot(flat_, d.viewDirectionWS)), away = 1 - facing;
                    half mirror = (.04 + .96 * away * away * away * away * away) * _Coat;
                    half3 sky = GlossyEnvironmentReflection(reflect(-d.viewDirectionWS, flat_), i.w, .06, 1, d.normalizedScreenSpaceUV);
                    Light sun = GetMainLight(d.shadowCoord);
                    half shine = saturate(dot(flat_, normalize(sun.direction + d.viewDirectionWS)));
                    lit.rgb = lit.rgb * (1 - mirror) + mirror * (sky + sun.color * (sun.shadowAttenuation * min(pow(shine, 900) * 60, 20)));
                }
                if (_CityNight>.01 && _RoadMode>.5 && flat_.y>.8)
                {
                    float2 axis=normalize(d.viewDirectionWS.xz+.00001);
                    half glow=0;
                    [unroll] for(int a=0;a<12;a++)
                    {
                        float3 delta = i.w-_StreetPools[a].xyz;
                        float along = dot(delta.xz,axis);
                        float sideDist = abs(dot(delta.xz,float2(-axis.y,axis.x)));
                        half pool=saturate(1 - dot(delta.xz,delta.xz)/70);
                        half smear=saturate(1-sideDist*.72)*saturate(1-abs(along-5)*.075);
                        glow+=_StreetPools[a].w*(pool*pool*.13+rain*smear*smear*.5)*saturate(1-abs(delta.y+5)*.12);
                    }
                    lit.rgb+=half3(1,.58,.26)*glow;
                }
                return half4(MixFog(lit.rgb, i.fog.x), 1);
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
            struct V { float4 p : SV_POSITION; float2 uv : TEXCOORD0; };
            V vert (A v)
            {
                V o; UNITY_SETUP_INSTANCE_ID(v);
                o.p = TransformWorldToHClip(ApplyShadowBias(TransformObjectToWorld(v.p.xyz), TransformObjectToWorldNormal(v.n), _LightDirection));
                #if UNITY_REVERSED_Z
                o.p.z = min(o.p.z, o.p.w * UNITY_NEAR_CLIP_VALUE);
                #else
                o.p.z = max(o.p.z, o.p.w * UNITY_NEAR_CLIP_VALUE);
                #endif
                o.uv = TRANSFORM_TEX(v.uv, _BaseMap);
                return o;
            }
            half4 frag (V i) : SV_Target { clip(SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv).a - _Cutoff); return 0; }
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
            struct V { float4 p : SV_POSITION; float2 uv : TEXCOORD0; };
            V vert (A v) { V o; UNITY_SETUP_INSTANCE_ID(v); o.p = TransformObjectToHClip(v.p.xyz); o.uv = TRANSFORM_TEX(v.uv, _BaseMap); return o; }
            half4 frag (V i) : SV_Target { clip(SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv).a - _Cutoff); return i.p.z; }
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
            struct V { float4 p : SV_POSITION; float2 uv : TEXCOORD0; half3 n : TEXCOORD1; };
            V vert (A v) { V o; UNITY_SETUP_INSTANCE_ID(v); o.p = TransformObjectToHClip(v.p.xyz); o.uv = TRANSFORM_TEX(v.uv, _BaseMap); o.n = TransformObjectToWorldNormal(v.n); return o; }
            half4 frag (V i, FRONT_FACE_TYPE side : FRONT_FACE_SEMANTIC) : SV_Target
            {
                clip(SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv).a - _Cutoff);
                return half4(normalize(i.n) * IS_FRONT_VFACE(side, 1, -1), 0);
            }
            ENDHLSL
        }
    }
}
