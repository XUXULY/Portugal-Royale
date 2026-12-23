Shader "DockBit/Fringe" {
 Properties {
  _BaseMap("Fiber",2D)="white"{} 
  _BaseColor("Tint",Color)=(1,1,1,1)
  _BumpMap("Fiber normal",2D)="bump"{}
  _BumpScale("Normal strength",Range(0,2))=.55
  _Smoothness("Smoothness",Range(0,1))=.06
  _Bend("Bend",Vector)=(0,0,0,0)
 }
 SubShader {
 Tags {"RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry"}
 Cull Off
 Pass {
 Name "ForwardLit" Tags {"LightMode"="UniversalForward"}
 HLSLPROGRAM
 #pragma target 3.0
 #pragma vertex Vert
 #pragma fragment Frag
 #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
 #pragma multi_compile _ _ADDITIONAL_LIGHTS_VERTEX _ADDITIONAL_LIGHTS
 #pragma multi_compile_fragment _ _ADDITIONAL_LIGHT_SHADOWS
 #pragma multi_compile_fragment _ _SHADOWS_SOFT
 #pragma multi_compile_fog
 #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
 #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
 TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
 TEXTURE2D(_BumpMap); SAMPLER(sampler_BumpMap);
 CBUFFER_START(UnityPerMaterial)
 float4 _BaseMap_ST;
 half4 _BaseColor;
 half _BumpScale;
 half _Smoothness;
 float4 _Bend;
 CBUFFER_END
 struct Attributes { float4 positionOS:POSITION; float3 normalOS:NORMAL; float4 tangentOS:TANGENT; float2 uv:TEXCOORD0; float2 length:TEXCOORD1; };
 struct Varyings { float4 positionCS:SV_POSITION; float3 positionWS:TEXCOORD0; half3 normalWS:TEXCOORD1; half4 tangentWS:TEXCOORD2; float2 uv:TEXCOORD3; half fog:TEXCOORD4; };
 Varyings Vert(Attributes v) {
    Varyings o; float t=saturate(v.length.x);
    v.positionOS.xyz+=_Bend.xyz*t*t;
    VertexPositionInputs p=GetVertexPositionInputs(v.positionOS.xyz);
    VertexNormalInputs n=GetVertexNormalInputs(v.normalOS,v.tangentOS);
    o.positionCS=p.positionCS;o.positionWS=p.positionWS;o.normalWS=n.normalWS;
    o.tangentWS=half4(n.tangentWS,v.tangentOS.w*GetOddNegativeScale());o.uv=TRANSFORM_TEX(v.uv,_BaseMap);
    o.fog=ComputeFogFactor(p.positionCS.z);return o;
 }
 half4 Frag(Varyings i,FRONT_FACE_TYPE face:FRONT_FACE_SEMANTIC):SV_Target {
    half3 n=normalize(i.normalWS)*IS_FRONT_VFACE(face,1,-1);
    half3 t=normalize(i.tangentWS.xyz);
    half3 b=cross(n,t)*i.tangentWS.w;
    half3 normalTS=UnpackNormalScale(SAMPLE_TEXTURE2D(_BumpMap,sampler_BumpMap,i.uv),_BumpScale);
    // Fallback when no tangents are present.
    n=normalize(n*normalTS.z+t*normalTS.x+b*normalTS.y);
    InputData input=(InputData)0;
    input.positionWS=i.positionWS;input.normalWS=n;input.viewDirectionWS=GetWorldSpaceNormalizeViewDir(i.positionWS);
    input.shadowCoord=TransformWorldToShadowCoord(i.positionWS);input.bakedGI=SampleSH(n);
    input.vertexLighting=VertexLighting(i.positionWS,n);input.normalizedScreenSpaceUV=GetNormalizedScreenSpaceUV(i.positionCS);input.shadowMask=half4(1,1,1,1);
    SurfaceData surf=(SurfaceData)0;
    surf.albedo=SAMPLE_TEXTURE2D(_BaseMap,sampler_BaseMap,i.uv).rgb*_BaseColor.rgb;
    surf.smoothness=_Smoothness;surf.metallic=0;surf.specular=half3(.17,.17,.17);surf.normalTS=normalTS;surf.occlusion=1;surf.alpha=1;
    half4 color=UniversalFragmentPBR(input,surf);color.rgb=MixFog(color.rgb,i.fog);return color;
 }
 ENDHLSL
 }
 // Cloth bend is tiny; stock shadow/depth passes retain the approved rest silhouette.
 UsePass "Universal Render Pipeline/Lit/ShadowCaster"
 UsePass "Universal Render Pipeline/Lit/DepthOnly"
 }
 FallBack "Universal Render Pipeline/Lit"
}
