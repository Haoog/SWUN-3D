#pragma once
#include "training.hpp"
// Translate instanced models before frustum testing so that moving shadows,
// mirror geometry and primary colour all sample the same instant.
static inline float wrap(float s,float period){return s-period*floorf(s/period);}
static inline void advance(Model& m,float t) {
    int k=int(m.base.w);
    if(k==15||k==16){ advanceTraining(m,t);return; }
    float x=m.base.x, y=m.base.y,z=m.base.z,heading=atan2f(m.meta.z,m.meta.y);
    const float scale=m.meta.x,phase=m.move.w;
    if(k==10||k==11){
        // Loop each route while it is outside the field of view. At the
        // wrap from the end title position to the opening gate, actors
        // continue the same trajectory through t=0.
        if(k==10 && t>(y>80.f?169.f:82.f)) t-=180.f;
        if(k==11 && t>169.f)t-=180.f;
        float travel=m.move.z+m.move.y*t;
        float a=m.move.x;
        if(k==10){
            float u=wrap(travel,2*a);
            float d=std::min(u,2*a-u);
            x+=d*m.meta.y;y+=d*m.meta.z;
            float q=std::min(1.f,std::max(-1.f,(u-a)*2.0f));
            float turn=(.5f+.5f*q);
            if(d<.5f)turn=.5f+std::clamp(u>a?d:-d,-.5f,.5f);
            // Separate counterflow on the two directions of a footpath.
            if(std::abs(m.base.y-122)>4.f){
                float side=.352f*cosf(float(M_PI)*turn);
                x-=m.meta.z*side;y+=m.meta.y*side;
            }else{
                // Continuous granite passage over the three-step plinth.
                z+=.375f*std::clamp((5.24f-fabsf(x-517.f))/3.20f,0.f,1.f);
            }
            heading+=float(M_PI)*turn;
        }else{
            constexpr float h=42.195f;
            float bend=a*float(M_PI), lap=4*h+2*bend;
            float u=wrap(travel,lap);
            float X,Y,b;
            if(u<2*h){X=h-u;Y=a;b=M_PI;}
            else if(u<2*h+bend){float q=(u-2*h)/a;X=-h-a*sinf(q);Y=a*cosf(q);b=q+M_PI;}
            else if(u<4*h+bend){X=-h+u-2*h-bend;Y=-a;b=0.f;}
            else{float q=(u-4*h-bend)/a;X=h+a*sinf(q);Y=-a*cosf(q);b=q;}
            x+=X*m.meta.y-Y*m.meta.z;y+=X*m.meta.z+Y*m.meta.y;heading+=b;
        }
        m.move.x=wrap(travel/(scale*(k==11?2.56f:1.44f))+phase,1.f);
    }else if(k==14){
        bool sunset=m.move.w>.5f;
        float s=t-(sunset?114.43f:29.42f)-m.move.x;
        if(s < -7.f || s > 10.f){m.base.z=-5000.f;m.bound.z=-5000.f;return;}
        float h=m.move.y, dh=m.move.z;
        float dx,dy,dz;
        if(!sunset){
            float dive=std::min(s+1.f,0.f);
            x=310.f+11.9f*s-.31f*h;
            y=-56.f+6.68f*s-.42f*s*s+h;
            z=1.085f+dh+.66f*s*s+1.50f*dive*dive;
            dx=11.9f;dy=6.68f-.84f*s;dz=1.32f*s+3.f*dive;
            // C2 height envelopes leave the low skim intact between the
            // west-bank canopy and the handrails of the round deck.
            constexpr float bank[]={2.65f,1.28f,1.70f,0.f};
            auto crest=[&](float centre,float span,float lift){
                float u=(s-centre)/span,v=std::max(0.f,1.f-u*u);
                z+=lift*v*v*v;dz-=6.f*lift*u*v*v/span;
            };
            crest(-2.55f,1.48f,bank[std::clamp(int(m.meta.w),0,3)]);
            crest(1.83f,1.86f,2.78f);
        }else{
            x=283.f-4.9f*s+h+3.8f*sinf(s*.31f);
            y=-131.f+10.75f*s+.4f*h;
            z=21.5f+dh+1.53f*s+.33f*s*s;
            dx=-4.9f+1.178f*cosf(s*.31f);dy=10.75f;dz=1.53f+.66f*s;
        }
        heading=atan2f(dy,dx);
        float phi=t*float(2*M_PI)*(3.93f+.41f*scale)+m.meta.w*3.18f;
        float glide=std::clamp((.63f+sinf(2.095f*s+m.meta.w*3.18f))*1.46f,.06f,1.f);
        float roll=-.114f+.236f*sinf(s*1.41f+h);
        m.move=make_float4(phi,atan2f(dz,hypotf(dx,dy)),roll,glide);
        z+=.013f*glide*cosf(phi);
    }else if(k==12){
        int route=m.move.x;
        float dy=m.move.y,phase=m.move.z,sign=m.move.w;
        float lengths[]={1156,1027,697,393,67};float len=lengths[route];
        float progress=wrap(phase+t*sign*(route<=1?2:1)*len/180.f,len);
        heading=sign>0?0.f:float(M_PI);
        m.move.x=wrap(sign*progress/.322f,2.f*float(M_PI));
        if(route==0){
            x=progress-233;
            constexpr float px[]={-233,-198,-77,96,377,559,648,908,923};
            constexpr float py[]={-228,-236,-212,-196,-193,-204,-204,-224,-211};
            int j=0;while(j<7&&px[j+1]<x)j++;
            float k=(py[j+1]-py[j])/(px[j+1]-px[j]);
            y=py[j]-16.f+k*(x-px[j])+dy;z=.05f;
            heading+=atanf(k);
        }else if(route==1){
            x=progress-179;y=122+dy;
            z=.03f+(x<95?.04f-(x+179)*7.14f/274.f:x<=563?-7.1f:-7.1f+(x-563)*7.14f/285.f);
        }else if(route==2){x=progress+111;y=-117+dy;z=.055f;}
        else if(route==3){x=progress+260;y=22+dy;z=.055f;}
        else {
            float u=std::clamp(((t>90.f?t-180.f:t)+6.f)/17.f,0.f,1.f);
            float run=67.f*u*u*(3.f-2.f*u);
            x=dy;y=sign>0.f?-196.7f+run:-129.7f-run;z=.055f;
            heading=sign*float(M_PI_2);m.move.x=run/.322f;
        }
    }
    float a=cosf(heading),b=sinf(heading);
    m.base=make_float4(x,y,z,k);m.matrix=make_float4(a*scale,-b*scale,b*scale,a*scale);m.meta.y=a;m.meta.z=b;
    m.bound=make_float4(x,y,z+1.f,k==12?3.1f:1.83f);
}
