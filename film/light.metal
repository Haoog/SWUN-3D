constexpr sampler linearS(coord::normalized, address::clamp_to_edge, filter::linear);
constexpr sampler zcompare(coord::normalized,address::clamp_to_edge, filter::linear,compare_func::greater_equal);
inline float2 toUV(float2 clip) {return clip*float2(.5f,-.5f)+.5f;}
inline float3 direction(float2 uv,constant View& v) {
    float2 clip=(uv-.5f)*float2(2.f,-2.f)+v.pix.xy;
    return v.f.front.xyz + v.f.right.w*(clip.y*v.f.up.xyz+clip.x*v.f.front.w*v.f.right.xyz);
}
inline float wideShadow(depth2d<float> z,float3 p,float3 n,constant View& v) {
    float slope=1-abs(dot(v.f.sun.xyz,n));
    float3 q=projected(p+n*(.038f+.084f*slope),v);
    float2 u=toUV(q.xy);
    if(any(u<.003f)||any(u>.997f))return 1;
    float ref=q.z+.000014f+.000026f*slope;
    float2 t=float2(.78f/float(z.get_width()),.78f/float(z.get_height()));
    return (.32f*z.sample_compare(zcompare,u,ref)
       +.17f*(z.sample_compare(zcompare,u+float2(.49f,1.26f)*t,ref)
             +z.sample_compare(zcompare,u-float2(.49f,1.26f)*t,ref)
             +z.sample_compare(zcompare,u+float2(-1.26f,.49f)*t,ref)
             +z.sample_compare(zcompare,u-float2(-1.26f,.49f)*t,ref)));
}
inline float shadowAt(depth2d<float> z,depth2d<float> nearZ,float3 p,float3 n,constant View& v) {
    float slope=1.f-abs(dot(v.f.sun.xyz,n));
    float3 q=projected(p+n*(.006f+.015f*slope),v);
    float2 clip=q.xy*v.focus.xy+v.focus.zw;
    float distance=max(abs(clip.x),abs(clip.y));
    if(distance>.995f)return wideShadow(z,p,n,v);
    float2 uv=toUV(clip);
    float ref=q.z+.000002f+.000005f*slope;
    float2 t=.79f/float(nearZ.get_width());
    float fine=.28f*nearZ.sample_compare(zcompare,uv,ref)+.18f*(
      nearZ.sample_compare(zcompare,uv+t*float2(.38f,1.17f),ref)+
      nearZ.sample_compare(zcompare,uv-t*float2(.38f,1.17f),ref)+
      nearZ.sample_compare(zcompare,uv+t*float2(-1.17f,.38f),ref)+
      nearZ.sample_compare(zcompare,uv-t*float2(-1.17f,.38f),ref));
    if(distance<.66f)return fine;
    return mix(fine,wideShadow(z,p,n,v),smoothstep(.66f,.99f,distance));
}
inline float ceilingAt(depth2d<float> z,float3 p){
    float2 u=toUV((p.xy-float2(340,170))*(2.f/1450.f));
    if(any(u<.001f)||any(u>.999f)) return 0.f;
    return (z.sample(linearS,u)-.1f)*160-p.z;
}
inline float canopyAO(depth2d<float> z,float3 p,float3 n){
    float2 o=p.xy+n.xy*.68;
    float occlusion=0;
    for(int i=0;i<9;i++){
        float a=i*2.399963f;
        float s=.68f+i*1.45f;
        float2 dir=float2(cos(a),sin(a));
        float h=ceilingAt(z,float3(o+dir*s,p.z));
        float side=saturate(n.z*.65+.35+dot(n.xy,dir));
        occlusion+=saturate(h/(s*1.08+.16))*(1.f-.5f*i/9)*side;
    }
    return 1-.067f*occlusion;
}
inline float ambientOcclusion(depth2d<float,access::read> z,uint2 i,float3 p,float3 n,float viewZ,float2 uv,float2 res,constant View& v){
    float scale=viewZ*2.f*v.f.right.w/res.y;
    float maxR=clamp(2.15f/scale,4.f,90.f);
    float a=fract(52.982f*fract(dot(float2(i),float2(.06711056f,.00583715f)))+v.pix.z*.618f)*6.2832f;
    float ao=0;
    int taps=v.tune.y>0.f?6:12;
    for(int j=0;j<taps;j++){
        float r=sq((j+.55f)/float(taps))*maxR+1.5f;
        float2 delta=round(r*float2(cos(a),sin(a)));a+=2.399963f;
        int2 t=int2(i)+int2(delta);
        if(any(t<0)||any(t>=int2(res)))continue;
        float d=z.read(uint2(t));
        float z1=NEAR/max(1e-8f,d);
        if(abs(z1-viewZ)>4.f)continue;
        float3 q=direction(uv+delta/res,v)*z1-(p-v.f.eye.xyz);
        float q2=dot(q,q);
        float c=saturate((dot(n,q)-.012f-scale*.1f)*rsqrt(q2+.0001f)-.08f);
        ao+=c/(1+q2*.58f);
    }
    return 1.f-min(.75f,ao*(2.33f/taps));
}
inline float3 windowShade(float3 base,float3 p,float3 n,float3 ray,float rand,float sun,float hemi,constant Frame& f) {
    float3 r=reflect(ray,n);
    float grazing=powr(saturate(1.f+dot(ray,n)),4.f);
    float2 plane=float2(abs(n.x)>.7?p.y:p.x,p.z);
    float room=rand;
    float blinds=.88+.12*smoothstep(.42f,.5f,fract(plane.y*5.5));
    float row=smoothstep(.22f,.8f,room);
    float3 inside=mix(float3(.018,.037,.041),base*.57f,row);
    float3 outdoor=skyBase(r,f)*float3(.598,.672,.705);
    float skyline=smoothstep(-.08f,.21f,r.z+.19f*noise2(floor(r.xy*40)*.94)-.127f);
    outdoor=mix(float3(.054,.092,.086)*(hemi+sun*.16), outdoor,skyline);
    float3 result=mix(inside*hemi*blinds,outdoor,.205f+.538f*grazing+.143f*room);
    float reveal=smoothstep(.08f,.32f,fract(plane.y*.266f+.196f));
    result*=.825f+.137f*reveal+.073f*room;
    // A second pane and the recesses of the windows leave a soft return
    // on the room side. The variation is stable in world coordinates.
    float drape=.79f+.21f*smoothstep(-.95f,.4f,sin(plane.x*23.f+room*13.f));
    float drawn=smoothstep(.65f,.78f,room)*smoothstep(.44f,.77f,fract(plane.x*.403f+rand));
    result+=float3(.153f,.148f,.129f)*drape*drawn*hemi*(.83f+.64f*sun);
    result+=base*sun*(.119f+.097f*noise2(floor(plane*float2(.43,.26))));
    float glint=powr(saturate(dot(r,f.sun.xyz)),600.f)*sun;
    result+=whitePoint(f)*glint*.93;
    float night=f.weather.w+.06*f.weather.z+.09*f.weather.x;
    float glow=smoothstep(.49f,.73f,room)*night*(.628f+.085f*cos(plane.y*1.803f));
    return result*(1-.7*f.weather.w)+mix(float3(.98,.42,.13),float3(.95,.782,.512),h11(rand*33.f+.14f))*glow*blinds*(1.f-.32f*drawn)*(.65f+.27f*room);
}
inline float3 lake(float3 p,float3 ray,float2 uv,float dist,float sun,texture2d<float> mirror,constant View& v){
    constant Frame& f=v.f;
    float t=f.eye.w;
    float2 st=p.xy*float2(1.5,4.15);
    float z=fbm(st*.78+float2(.63f*t,.42f*t))-.5f;
    float y=noise2(st*2.48f-float2(.79f*t,.36f*t))-.5f;
    float sm=1.f-smoothstep(72.f,410.f,dist);
    float2 slope=float2(z*.041+.008f*y,z*.077f-y*.021f)*(.2+.8*sm);
    float3 N=unit(float3(slope,1));
    float3 skyDir=reflect(ray,N);
    float3 reflection=skyBase(skyDir,f)*.80f;
    if(v.tune.x>.5){
        float2 uv2=uv+float2(dot(v.f.right.xy,slope),dot(v.f.up.xy,slope)-slope.y*.86f)*.49;
        float3 actual=mirror.sample(linearS,uv2).rgb;
        reflection=mix(reflection,actual,1.f-smoothstep(420.f,565.f,dist));
    }
    float fres=.080f+.68f*powr(1.f-saturate(-dot(ray,N)),3.65f);
    bool northPond=p.y>155.f && p.x>385.f && p.x<520.f;
    float3 bottom=mix(float3(.048,.119,.037),float3(.123,.202,.056),noise2(.032f*p.xy));
    if(northPond){
        bottom=mix(float3(.031,.052,.009),float3(.084,.121,.019),noise2(p.xy*.046));
        fres+=.049f;
    }
    bottom*=.76+.31*fbm(p.xy*.126f);
    float3 c=bottom*(.5f*ambientSky(f)+.36f+sun*.52f)*(1-.83f*f.weather.w);
    float spec=powr(saturate(dot(skyDir,f.sun.xyz)),1350.f);
    float3 water=mix(c,reflection*float3(.74f,.875f,.806f),fres);
    return water+sun*spec*whitePoint(f)*2.f;
}
// Radial ripples in the surface. Repeat in non-overlapping cells; the
// amplitude and width approach zero before a new centre can be observed.
inline float2 impacts(float2 p,float t) {
    float2 idx=floor(p), local=fract(p);
    float seed=hash21(idx+float2(15,4));
    float2 delta=local-(float2(seed,hash21(idx.yx+9))*.38f+.31f);
    float r=length(delta);
    float age=fract(seed*15.74f+t*(1.28f+.28f*seed));
    float wave=r-age*.273f;
    float amount=sin(wave*170.f)*exp(-sq(wave*16.f))*smoothstep(0.f,.16f,age)*(1.f-smoothstep(.38f,1.f,age));
    return delta*amount/max(.01f,r);
}
inline float leavesOnPath(float2 p,float pixel){
    // Random curved fan shapes, broad tip & radial cleft of the ginkgo leaf.
    float2 q=float2(dot(p,float2(.8982,.4395)),dot(p,float2(-.4395,.8982)))*3.1f;
    q+=.73f*float2(noise2(q*.25f),noise2(q*.28f+12.f));
    float2 cell=floor(q);
    float t=hash21(cell);
    float2 w=fract(q)-.5f+(float2(hash21(cell+5.f),hash21(cell-1.4f))-.5f)*.50f;
    float a=t*48.2;float2 x=float2(cos(a),sin(a));
    w=float2(dot(x,w),dot(float2(-x.y,x.x),w));
    w*=1.09f+.69f*hash21(cell+9.26);
    float aa=clamp(3.7f*pixel,.012f,.33f);
    float sep=max(abs(w.x)-(.145f+w.y*1.15f),length(w+float2(0,.135f))-.286f+.059f*exp(-sq(w.x*31.f)));
    float cut=min(sep,max(abs(.018f*sin(w.y*13.f)+w.x)-.011f,abs(w.y+.18f)-.07f));
    return (1.f-smoothstep(-aa,aa,cut))*smoothstep(.31f,.38f,t);
}
inline float2 wallUV(float3 p,float3 n) {return abs(n.z)>.61?p.xy:(abs(n.x)>abs(n.y)?p.yz:p.xz);}
inline float tileGrid(float2 st,float width,float px){
    float2 e=abs(fract(st+.5f)-.5f);
    return (1-smoothstep(0.f,width+px,min(e.x,e.y)))*saturate(width/(width+px))*saturate(1.5f-px*2.f);
}
struct Bulb {float4 point;float4 energy;};
inline float3 artificial(float3 p,float3 n,float3 ray,device const Bulb* bulbs,bool water){
    int2 cell=int2(floor((p.xy+276.f)/12.f));
    if(any(cell<0)||cell.x>=110||cell.y>=80)return 0;
    float2 ix=bulbs[cell.y*110+cell.x].point.xy;
    float3 sum=0;
    for (int j=int(ix.x);j<int(ix.x+ix.y);j++) {
        Bulb l=bulbs[j];
        float3 d=l.point.xyz-p;
        float d2=dot(d,d);
        float3 u=d*rsqrt(.000001f+d2);
        float atten=sq(saturate(1.f-d2/sq(l.point.w)))*mix(1.f,smoothstep(-.1f,.39f,u.z),l.energy.a);
        float glow=atten/(1.5f+d2);
        float glint=water?1.5f*powr(saturate(dot(n,unit(u-ray))),68.f):0.f;
        sum+=l.energy.rgb*glow*(.184f+.95f*saturate(dot(n,u))+glint);
    }
    return sum;
}
kernel void lightScene(uint2 i [[thread_position_in_grid]], constant View& v [[buffer(0)]],
        texture2d<float,access::read> albedo [[texture(0)]],texture2d<float,access::read> normal [[texture(1)]],
        depth2d<float,access::read> z [[texture(2)]],depth2d<float> shadow [[texture(3)]],depth2d<float> canopy [[texture(4)]],
        texture2d<float> reflection [[texture(5)]],texture2d<float,access::write> result [[texture(6)]], texture2d_array<half> skies [[texture(7)]],depth2d<float> nearZ [[texture(8)]],device const Bulb* bulbs [[buffer(1)]]) {
    constant Frame& f=v.f;
    float2 res=float2(z.get_width(),z.get_height());
    float2 uv=(float2(i)+.5f)/res;
    float3 dir=direction(uv,v),ray=normalize(dir);
    float pixZ=z.read(i);
    if(pixZ<.000002f){result.write(float4(sky(ray,f,true,skies),1),i);return;}
    float viewZ=NEAR/pixZ;
    float3 p=f.eye.xyz+dir*viewZ;
    float dist=length(dir)*viewZ;
    float4 rgbm=albedo.read(i),norm=normal.read(i);
    float3 n=unit(norm.xyz*2-1);
    if(dot(ray,n)>0.f)n=-n;
    float random=norm.w;
    int k=round(rgbm.w*255.f);
    int species=-1;
    if(k>=40 && k<54){
        species=(k-40)>>1;
        k=(k&1)?Foliage:Leaf;
    }
    float pixel=2.f*viewZ*f.right.w/res.y;
    float up=saturate(n.z);
    float3 base=powr(rgbm.xyz,float3(2.17));
    float3 c=0;
    float t=f.eye.w;
    float3 lightDir=f.sun.xyz;
    float3 lightTint=whitePoint(f);
    float3 diffuseSky=ambientSky(f);
    float shadowCast=shadowAt(shadow,nearZ,p,n,v);
    float sunlight=f.sun.w*shadowCast*(.87f+.13f*smoothstep(.26f,.52f,noise2(p.xy*.005f+.084f*sin(.034906585f*t))));
    float3 halfVec=unit(lightDir-ray);
    float toward=saturate(dot(ray,lightDir));
    float ao=1.f;
    bool plant=k==Leaf||k==Foliage||k==Blossom;
    bool glass=k==Glass||k==Curtain;
    if(v.tune.x>=0.f&&dist<560.f)ao=ambientOcclusion(z,i,p,n,viewZ,uv,res,v);
    float cover=canopyAO(canopy,p,n);
    float hemi=cover*(.68+.32*n.z);
    float sun=saturate(dot(n,lightDir));
    float ndv=saturate(dot(-ray,n));
    float noise=noise2(wallUV(p,n)*.362f);
    float night=f.weather.w;
    float wet=f.season.w;
    float snow=f.weather.y;
    float specular=.009f;
    float roughness=38.f;
    float3 emission=0;
    if(k==Grass||k==Field||k==Sport){
        float far=fbm(p.xy*.066);
        float mid=noise2(p.xy*1.2);
        float blade=noise2(p.xy*27);
        float dry=smoothstep(.39f,.79f,far);
        if(k==Grass||k==Field){
            base=mix(float3(.058,.145,.032),float3(.267,.346,.098),dry);
            base*=.92+.13*mid+.18*(blade-.5)*(1-smoothstep(.03f,.14f,pixel));
            base*=1-.13*noise2(p.xy*.016);
            base=mix(base,base*float3(1.34,.89,.73),f.season.y);
        }else base*=.8f+.27*far+.12*mid;
    }else if(plant){
        float a=smoothstep(.23f,.76f,random);
        float leafLuma=.72f*base.g+.28f*base.r;
        bool fan=species==1;
        if(f.season.y>.001f){
            // Ginkgo, evergreen camphor, mixed deciduous and willow do not
            // turn together. Preserve canopy self-shadow in the yellow leaves.
            float weight=fan?.973f:(species==2?.026f:(species==3||species==4?.14f+.54f*a:(species==5?.155f:.022f)));
            float3 autumn=fan ? mix(float3(.843,.399,.018),float3(1.,.736,.048),a) :
                                mix(float3(.613,.227,.032),float3(.96,.51,.064),a);
            float rel=.122f+2.83f*leafLuma;
            base=mix(base,autumn*rel*(.83f+.29f*noise),weight*f.season.y);
        }
        if(f.season.x>0.f && species==4){
            float buds=smoothstep(.145f,.677f,noise*.52f+.52f*random);
            base=mix(base,float3(.982,.486,.558)*(.226+2.31*leafLuma),buds*f.season.x);
        }
        float3 q=p*float3(5.5,5.5,6.2);
        float detail=noise3(q)*.48+noise3(q*2.29f)*.52f;
        float bright=smoothstep(.42f,.7f,detail);
        float mask=1.f-smoothstep(.04f,.38f,pixel);
        base*=mix(1.f,.64f+.59f*bright+.073f*noise,mask);
        base*=.76+.19f*random;
        if (k==Leaf)base*=mix(.64f,1.0f,smoothstep(94.f,336.f,dist));
        base*=float3(.917,.936,.954);
        if(species==2 || species==6)base*=float3(.852,.912,.984);
        if(species==5)base*=float3(1.081,.977,.876);
        sun=.10+.92*saturate(dot(n,lightDir)*.75+.25)+.19*toward;
        hemi=cover*(.72+.22*n.z);
        specular=.038f;roughness=18;
    }else if(k==Road||k==Path||k==Marking||k==Track||k==Runway){
        float v1=fbm(p.xy*.245);
        float fine=noise2(p.xy*24.8);
        base*=.82f+.28f*v1+.09f*fine;
        if(k==Road){
            float grain=(fine-.5f)*(1.f-smoothstep(.014f,.069f,pixel));
            base*=float3(.878,.807,.743)*(.937f+.111f*fbm(p.xy*.043f)+grain*.159f);
            // Slight wheel polishing on the two principal drives.
            float bank=min(abs(p.y+117.f),abs(p.y-22.f));
            if(bank<5.8f && p.x>88.f && p.x<823.f){
                float r=abs(abs(bank-2.19f)-.74f);
                base*=1.f-.079f*(1.f-smoothstep(.064f,.388f,r));
            }
        }
        if(k==Path){
            float2 st=p.xy*float2(.94,1.72);
            st.x+=.5f*float(int(floor(st.y))&1);
            float joints=tileGrid(st,.014f,pixel*1.5f);
            float dust=fbm(p.xy*.138f);
            base*=.75f+.132f*hash21(floor(st))+.121f*dust-.337f*joints;
            base*=float3(.985f,.993f,1.018f);
        }
        if(k!=Track) {
            base*=1-.27*wet;
            specular=.018+wet*(.26f+.77f*smoothstep(.5f,.68f,v1));roughness=86;
        }
    }else if(k==Brick||k==Tile||k==Roof||k==Stone||k==Deck||k==Trunk||k==Metal||k==Board){
        float2 st=wallUV(p,n);
        if(k==Brick){
            float2 raw=st;
            st/=float2(.243,.073);st.x+=.5f*float(int(floor(st.y))&1);
            float fade=1-smoothstep(.014f,.112f,pixel);
            float body=hash21(floor(st));
            float vein=noise2(raw*float2(2.66f,.262f));
            float stain=(1.f-up)*(.054f*vein+.032f*noise2(raw*float2(23.f,.8f))*fade);
            float joints=tileGrid(st,.063,pixel*8.7f);
            float footing=1.f-smoothstep(.115f,.82f,p.z+.204f*(vein-.5f));
            base=base*float3(.923,1.001,1.02)*(.933f+.134f*noise+fade*.198f*(body-.5f)-stain-.207f*footing);
            base=mix(base,float3(.194f,.132f,.107f),.49f*joints);
        }else if(k==Tile||k==Stone){
            float vein=noise2(st*float2(2.57f,.2f));
            float low=(1.f-up)*(1.f-smoothstep(.083f,1.28f,p.z+.42f*(vein-.5f)));
            base*=.882f+.142f*noise+.066f*vein-.144f*low-.185f*tileGrid(st*float2(.866f,1.7f),.011f,pixel*1.35f);
        }else if(k==Roof){
            base*=.681+.232*fbm(st*.452)+.224*noise2(st*.103);
            base*=1.f-.204f*tileGrid(st*.32,.009,pixel*.29);
        }else if(k==Trunk){
            base*=.63+noise3(p*float3(19,19,2))*.71;
        }else if(k==Metal||k==Board){
            specular=k==Metal?.24f:.136f;roughness=64;
            base+=powr(1.f-ndv,3.f)*.1f*diffuseSky;
            if(k==Board)emission=base*night*1.5;
        }
    }else if(k==Lamp||k==Lightdot) {
        emission=float3(1.f,.63f,.29f)*(night*6.f+.49f*f.weather.z+.27f*f.weather.x);
    }
    if(f.season.y>0.f && abs(p.y+117.f)<8.5f && p.x>155.f && p.x<665.f && up>.9f && pixel<.11f && p.z<.2f){
        float2 q=p.xy;
        float bank=abs(abs(p.y+117.f)-4.37f);
        float leaf=f.season.y*leavesOnPath(q,pixel)*(1.f-smoothstep(.025f,.109f,pixel));
        leaf*=smoothstep(.39f,.63f,noise2(q*.63)+.39f*exp(-sq(bank*.91f))-.18f*smoothstep(1.f,3.f,bank));
        float3 colour=mix(float3(.644,.211,.017),float3(.925,.721,.088),hash21(floor(q*3.85f)+11.2f));
        base=mix(base,colour,leaf);
    }
    if(snow>.01f&&k!=Water&&!glass&&k!=Figure&&k!=Lamp){
        float cap=smoothstep(.13,.82,up+noise*.18);
        float height=ceilingAt(canopy,p+n*.14);
        float amplitude=(plant?.66f:1.f)*mix(1.f,.44f,smoothstep(.35f,3.f,height));
        amplitude*=.89f+.11f*noise2(p.xy*1.7);
        if(k==Road||k==Track){
            amplitude*=.71f;
            if(abs(p.y-22.f)<6.f && p.x>250.f && p.x<663.f){
                float wander=.158f*sin(.089f*p.x+sign(p.y-22.f))+.028f*sin(p.x*.226f)+.005f*sin(p.x*1.81f);
                float wheel=abs(abs(abs(p.y-22.f+wander)-2.28f)-.731f);
                amplitude*=1.f-(.16f+.29f*noise2(p.xy*3.6f))*(1.f-smoothstep(.041f,.222f,wheel))*(.54f+.46f*fbm(p.xy*.9f));
            }
        }
        base=mix(base,float3(.87,.906,.947)*(.92+noise*.09f),cap*amplitude*snow);
    }
    float3 groundBounce=float3(.083,.079,.060)*(1.f-night)*saturate(1.f-n.z);
    if(!plant && !glass && k!=Water && k!=Lamp && p.z>=0.f)
        ao*=1.f-.10f*(1.f-up)*(1.f-smoothstep(.025f,.66f,p.z));
    float3 ambient=(diffuseSky*hemi+groundBounce)*ao;
    if(k==Flag)base=powr(rgbm.xyz,float3(1.72));
    float3 sunlightRGB=sunlight*lightTint;
    float3 lit=base*(ambient+sunlightRGB*sun*mix(ao,1.f,.66f));
    float nightMix=smoothstep(.06f,.85f,night+.25f*f.weather.z+.18f*f.weather.x);
    float3 artificialGlow=0;
    if(nightMix>0.f && p.z<32.f)
        artificialGlow=artificial(p,n,ray,bulbs,k==Water)*nightMix;
    float highlight=powr(saturate(dot(n,halfVec)),roughness);
    lit+=sunlightRGB*(specular*highlight*sun);
    if(glass)lit=windowShade(base,p,n,ray,random,sunlight,hemi,f)*ao;
    if(k==Water)lit=lake(p,ray,uv,dist,sunlight,reflection,v);
    if(wet>.01f&&(k==Road||k==Path||k==Marking||k==Track)){
        float3 refl=skyBase(reflect(ray,n),f);
        if(v.tune.x>.5f){
            float n1=noise2(p.xy*float2(3.27f,13.f)+float2(.0f,t*1.9f));
            float n2=noise2(p.xy*float2(10.7f,4.4f)-float2(t*1.53f,0.f));
            float2 ripple=.014f*(float2(n1,n2)-.5f);
            if(dist<58.f&&f.weather.x>.02f){
                float2 slope=impacts(p.xy*2.29f,t)+.66f*impacts(p.yx*3.26f+19.3f,t+7.52f);
                ripple+=.034f*f.weather.x*float2(dot(v.f.right.xy,slope),dot(v.f.front.xy,slope))*(1.f-smoothstep(16.f,58.f,dist));
            }
            refl=reflection.sample(linearS,uv+ripple).rgb;
        }
        float gloss=powr(1.f-ndv,1.45f)*(.19f+specular*.49f)*wet;
        lit=mix(lit,refl*float3(.80,.84,.91),gloss);
    }
    if(!glass){
        lit+=artificialGlow*(k==Water?float3(.33,.245,.156):base+.031)*ao;
        if(plant)lit+=base*night*max(.0f,.18f-.027f*p.z);
    }
    if(k==Board)lit+=night*base*.48f;
    if(k==Car){
        bool headlamp=distance(rgbm.xyz,float3(244,242,220)/255.f)<.012f;
        bool tail=distance(rgbm.xyz,float3(207,116,104)/255.f)<.012f;
        float drive=(night+.39f*f.weather.x+.27f*snow);
        if(tail)lit+=float3(.79f,.028f,.005f)*drive;
        if(headlamp&&abs(n.z)<.38f)lit+=float3(.72f,.68f,.48f)*drive;
    }
    if(k==Lightdot)emission=float3(2.97f,1.18f,.371f)*nightMix;
    float haze=fogRatio(dist,max(f.eye.z,p.z),f);
    float3 hazelight=horizonRGB(f,toward);
    haze=mix(haze*.44f,haze,smoothstep(230.f,1350.f,dist));
    c=mix(lit+emission,hazelight,haze);
    if(v.tune.x>=0.f&&f.weather.z>.01f&&toward>.61f&&f.weather.w<.9f){
        // Single-scattering estimate. Sample the world shadow volume to
        // retain the changing tree gaps instead of adding screen rays.
        float exit=min(86.f,dist);
        float stepSize=exit/10.f;
        float xi=fract(hash21(float2(i))+v.pix.z*.61803);
        float3 x=f.eye.xyz+ray*xi*stepSize;
        float mass=0.f;
        for(int j=0;j<10;j++){
            float3 uvz=projected(x,v);
            float2 pos=toUV(uvz.xy);
            mass+=shadow.sample_compare(zcompare,pos,uvz.z+.000012f)*exp(-.042f*max(x.z,0.f));
            x+=ray*stepSize;
        }
        c+=float3(.133f,.069f,.017f)*f.weather.z*f.sun.w*min(1.f,exit*.026f)*mass*.1f*powr(toward,13.f)*(1.-f.weather.w);
    }
    result.write(float4(max(float3(0),c),1),i);
}
kernel void addExposure(uint2 i [[thread_position_in_grid]], constant View& v [[buffer(0)]],
        texture2d<float,access::read> input [[texture(0)]],depth2d<float,access::read> z [[texture(1)]],texture2d<float,access::read_write> accum [[texture(2)]]) {
    float3 c=input.read(i).rgb;
    float3 prev=v.pix.z<.5f?float3(0):accum.read(i).rgb;
    accum.write(float4(prev+c/v.pix.w,1),i);
}
inline float3 photographic(float3 x){
    x=max(float3(0),x);
    float3 y=(x*(2.51*x+.03))/(x*(2.43*x+.59)+.14);
    return saturate(y);
}
kernel void spread(uint2 i [[thread_position_in_grid]],constant View& v [[buffer(0)]],
        texture2d<float> input [[texture(0)]],texture2d<float,access::write> output [[texture(1)]]) {
    float2 px=1.f/float2(output.get_width(),output.get_height());
    float2 uv=(float2(i)+.5f)*px;
    float3 sum=0;
    for(int a=-1;a<=1;a++)for(int b=-1;b<=1;b++){
        float3 lit=input.sample(linearS,uv+float2(float(a),float(b))*px*.595f).rgb;
        if(input.get_width()/4==output.get_width()){
            float l=luma(lit);lit*=smoothstep(.38f-.255f*v.f.weather.w,1.09f-.39f*v.f.weather.w,l);
        }
        sum+=lit*(a==0?.411f:.2945f)*(b==0?.411f:.2945f);
    }
    output.write(float4(sum,1),i);
}
kernel void resolveFrame(uint2 i [[thread_position_in_grid]], constant View& v [[buffer(0)]],
        texture2d<float> input [[texture(0)]],texture2d<float,access::write> output [[texture(1)]],
        texture2d<float> b0 [[texture(2)]],texture2d<float> b1 [[texture(3)]],
        texture2d<float> b2 [[texture(4)]],texture2d<float> b3 [[texture(5)]]) {
    float2 uv=(float2(i)+.5f)/float2(input.get_width(),input.get_height());
    float3 c=input.sample(linearS,uv).xyz;
    float3 glow=.30f*b0.sample(linearS,uv).rgb+.31f*b1.sample(linearS,uv).rgb+.21f*b2.sample(linearS,uv).rgb+.18f*b3.sample(linearS,uv).rgb;
    c+=glow*(.075f+.17f*v.f.weather.z+.41f*v.f.weather.w+.125f*v.f.weather.x);
    float sunZ=dot(v.f.front.xyz,v.f.sun.xyz);
    if(sunZ>.44f){
        float2 sunUV=toUV(float2(dot(v.f.right.xyz,v.f.sun.xyz)/v.f.front.w,dot(v.f.up.xyz,v.f.sun.xyz))/(sunZ*v.f.right.w));
        float3 spot=.31f*b1.sample(linearS,sunUV).rgb+.43f*b2.sample(linearS,sunUV).rgb+.26f*b3.sample(linearS,sunUV).rgb;
        float cover=smoothstep(.09f,2.66f,luma(spot))*(1.f-smoothstep(.48f,.64f,max(abs(sunUV.x-.5f),abs(sunUV.y-.5f))));
        // On the low westward flight, leaves cross the tiny solar disc very
        // quickly. Let the wider aureole supply the slow, diffused part of
        // veiling glare here. Preserve direct light and all leaf shadows.
        const float t=v.f.eye.w;
        float canopy=smoothstep(110.01f,110.70f,t)*(1.f-smoothstep(114.85f,116.30f,t));
        float diskEdge=max(abs(sunUV.x-.5f),abs(sunUV.y-.5f));
        float haze=(1.f-smoothstep(.46f,.64f,diskEdge))*smoothstep(.03f,.18f,v.f.sun.z);
        cover=mix(cover,.265f*cover+.46f*haze,canopy);
        float2 vec=(uv-sunUV)*float2(v.f.front.w,1);
        float soft=powr(1.f+10.f*length(vec),-2.1f);
        c+=float3(1,.7,.41)*cover*(.96f*soft+.009f);
    }
    float vignette=1-.12f*sq(length((uv-.5f)*float2(1.62,1.52)));
    c=photographic(vignette*v.f.film.x*c*.762f);
    c=mix(float3(luma(c)),c,.989f);
    c=powr(saturate(c),float3(.455));
    float grain=(hash21(float2(i)+float2(19.7,3.19)*v.tune.z)-.5f)*.005f;
    output.write(float4(c+grain,1),i);
}
