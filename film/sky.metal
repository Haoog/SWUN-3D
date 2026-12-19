// All atmospheric colours are linear. The distant haze and the reflected
// hemisphere share the same sun, cloud motion and optical thickness.
inline float3 whitePoint(constant Frame& f) {
    return mix(mix(float3(1.03,.97,.86),float3(1.33,.564,.229),f.weather.z),float3(.42,.52,.73),f.weather.w);
}
inline float3 ambientSky(constant Frame& f) {
    float3 blue=mix(float3(.306,.402,.552),float3(.51,.53,.584),f.season.z);
    blue=mix(blue,float3(.342,.297,.388),f.weather.z);
    return mix(blue,float3(.093,.139,.236),f.weather.w);
}
inline float3 horizonRGB(constant Frame& f,float toward){
    float3 white=mix(float3(.663,.797,.964),float3(.605,.685,.745),f.season.z);
    white=mix(white,float3(.763,.330,.187)+float3(.983,.447,.123)*powr(saturate(toward),6.f),f.weather.z);
    return mix(white,float3(.139,.196,.342)+float3(.34,.145,.064)*powr(saturate(toward),4.f),f.weather.w);
}
inline float3 skyBase(float3 ray,constant Frame& f) {
    float a=saturate(dot(f.sun.xyz,ray));
    float v=max(ray.z,0.f), haze=exp(-v*4.97);
    float3 high=mix(float3(.061,.19,.465),float3(.268,.355,.47),f.season.z);
    high=mix(high,float3(.105,.213,.38),f.weather.z);
    high=mix(high,float3(.007,.018,.072),f.weather.w);
    float3 grad=mix(high,horizonRGB(f,a),haze);
    grad+=whitePoint(f)*f.sun.w*(powr(a,14.f)*.161+powr(a,92.f)*.205);
    return grad;
}
constexpr sampler envS(coord::normalized, s_address::repeat, t_address::clamp_to_edge,filter::linear);
inline float3 sampleSky(texture2d_array<half> skies,float u,float elev,int layer,float offset){
    return float3(skies.sample(envS,float2(u+offset,clamp(1.f-elev/1.570796f,.003f,.996f)),layer).rgb);
}
inline float3 sky(float3 r,constant Frame& f,bool clouds,texture2d_array<half> skies){
    float3 c=skyBase(r,f);
    float toward=saturate(dot(r,f.sun.xyz));
    float elev=asin(clamp(r.z,0.f,1.f));
    if (clouds && r.z>0.f) {
        float bearing=atan2(r.x,r.y);
        float h=asin(f.sun.z);
        float turn=atan2(f.sun.x,f.sun.y);
        float u=bearing/(2*PI_F);
        float3 moody=sampleSky(skies,u,elev,1,.674f+.006f*sin(f.eye.w*.06981f));
        float3 sunset=sampleSky(skies,u,elev,2,.59961f-.717f);
        float3 blue=sampleSky(skies,u,elev,3,.59448f-.728f);
        float3 day=sampleSky(skies,u,elev*clamp(.8359f/h,.8f,1.3f),0,.59497f-turn/(2*PI_F));
        // Preserve high dynamic range at the sun while suppressing hot pixels.
        day=min(float3(3.1f),day)*float3(.96f,.982f,1.03f);
        day=mix(day,c,.173f);
        moody=moody*float3(.854f,.933f,1.045f);
        moody=mix(moody,c,.256f);
        sunset=min(float3(3.35f),sunset)*float3(.858f,.539f,.503f);
        float pulse=1.f-smoothstep(.09f,.58f,elev);
        sunset=mix(sunset,c,.171f)*mix(float3(.82,.89,1.08),float3(1.f,.81,.66),pulse);
        sunset+=float3(.196,.041,.007)*smoothstep(.12,.45,pulse);
        blue=min(float3(.6f),blue)*float3(.65f,.69f,.987f);
        blue=mix(blue,c,.23f);
        float3 env=mix(mix(mix(day,moody,f.season.z),sunset,f.weather.z),blue,f.weather.w);
        c=mix(horizonRGB(f,toward),env,smoothstep(.015f,.111f,elev));
    }
    c+=whitePoint(f)*f.sun.w*(.27f*powr(toward,153.f)+.48f*powr(toward,886.f)+9.5f*smoothstep(.999910f,.99995f,toward));
    if(r.z<.045f && clouds){
        float2 p=r.xy*8;
        float a=fbm(p+17.f), b=fbm(p*2.26+5.4f);
        float ridge=.008f+a*.031f+.022f*b;
        float3 haz=horizonRGB(f,toward);
        c=mix(c,haz*float3(.68,.727,.80),.74*(1-smoothstep(ridge-.0018f,ridge+.0008f,r.z)));
        c=mix(c,haz*float3(.585,.64,.69),.66*(1-smoothstep(.015f*b,.015f*b+.001f,r.z)));
    }
    return c;
}
inline float fogRatio(float d,float z,constant Frame& f){
    float dens=.000315f+f.weather.x*.00194f+f.weather.y*.0018f+f.weather.z*.00031f+f.weather.w*.0001f;
    return saturate(1.f-exp(-dens*f.film.z*d*mix(1.f,.40f,smoothstep(30.f,370.f,z))));
}
