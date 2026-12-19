#pragma once
#include <algorithm>
#include <cmath>

// Model and simd float4/make_float4 are in scope, as for motions.hpp.
namespace football {
constexpr float turf = .105f;
constexpr float radius = .110f;
constexpr float tau = 6.28318530718f;

struct Point {
    float x, y;
    Point operator+(Point b) const { return {x+b.x, y+b.y}; }
    Point operator-(Point b) const { return {x-b.x, y-b.y}; }
    Point operator*(float s) const { return {x*s, y*s}; }
};

struct Spot {
    // Longitudinal and transverse pitch metres. The south pitch rotates by -pi/2.
    float u, v, send, flight;
    int boot;  // +1 left, -1 right
    Point world() const { return {v, -u}; }
};
constexpr Spot east[] = {
    {22.4f, 19.6f, 0.00f, 1.57f, -1},
    {33.6f, 28.1f, 4.34f, 1.43f,  1},
    {42.6f, 17.9f, 8.84f, 1.62f, -1},
    {27.8f, 12.2f, 13.45f, 1.32f, -1},
};
constexpr Spot west[] = {
    {  9.6f, -24.3f, 0.00f, 1.54f,  1},
    { -3.4f, -17.5f, 4.62f, 1.31f, -1},
    { -6.9f, -28.0f, 9.74f, 1.94f, -1},
};
struct Drill { const Spot* spots; int count; float epoch, period; };
constexpr Drill drills[] = {{east, 4, 70.84f, 18.f}, {west, 3, 77.06f, 15.f}};

inline float wrapTime(float t, float period) {
    return t - period*std::floor(t/period);
}
inline float ramp(float t, float a, float b) {
    float u = std::clamp((t-a)/(b-a), 0.f, 1.f);
    return u*u*(3.f-2.f*u);
}
inline float blend(float a, float b, float f) { return a+(b-a)*f; }
inline Point mix(Point a, Point b, float f) { return a + (b-a)*f; }
inline float bearing(Point d) { return std::atan2(d.y,d.x); }
inline float angleDelta(float a, float b) { return std::remainder(b-a,tau); }
inline Point rotate(Point p, float a) {
    float c=std::cos(a), s=std::sin(a);
    return {c*p.x-s*p.y, s*p.x+c*p.y};
}
struct Body { Point p; float yaw; };
struct Boot { Point p; float yaw, lift, pitch; };
struct Pose { Body body; Boot left, right; };

constexpr float guard = .67f;
constexpr float waiting = 1.16f;
constexpr float strike = .60f;
constexpr float cushion = .57f;
constexpr float bootY = .108f;

inline Body atBall(Point ball, float yaw, int leg, float scale, float reach) {
    return {ball-rotate({reach*scale,bootY*leg*scale},yaw), yaw};
}
inline Boot under(Body b, int leg, int active, float scale) {
    return {b.p+rotate({(leg==active ? -.045f : .065f)*scale,
                       bootY*leg*scale},b.yaw), b.yaw, 0.f, 0.f};
}
inline Boot step(Boot a, Boot b, float u, float lift) {
    float e=ramp(u,0.f,1.f);
    float arc=4.f*e*(1.f-e);
    return {mix(a.p,b.p,e), a.yaw+angleDelta(a.yaw,b.yaw)*e,
            blend(a.lift,b.lift,e)+lift*arc,
            blend(a.pitch,b.pitch,e)+.17f*arc*(1.f-2.f*u)};
}

// Two alternating pairs of steps. A boot stays in world coordinates until
// its own swing starts. The root and gaze turn around the parked ball.
inline Pose turn(Point ball, float from, float to, float first, float last,
                 int leg, float scale, float u) {
    float delta=angleDelta(from,to);
    auto stance=[&](float s) {
        float e=ramp(s,0.f,1.f);
        float width=blend(first,last,e)+.10f*(4.f*e*(1.f-e));
        return atBall(ball,from+delta*e,leg,scale,width);
    };
    auto foot=[&](int side) {
        bool firstFoot=side==(delta>=0.f ? 1 : -1);
        float start=firstFoot ? 0.f : .25f;
        Boot a=under(stance(0.f),side,leg,scale);
        Boot b=under(stance(firstFoot ? .43f : .69f),side,leg,scale);
        Boot c=under(stance(1.f),side,leg,scale);
        if(u < start+.25f) return step(a,b,(u-start)*4.f,.099f);
        return step(b,c,(u-start-.5f)*4.f,.093f);
    };
    return {stance(u),foot(1),foot(-1)};
}

// Spherical contact against the raised toe of the existing student shoe.
inline Boot contact(Body b, int leg, float scale, float reach) {
    return {b.p+rotate({reach*scale-.171f*scale-.106f,bootY*leg*scale},b.yaw),
            b.yaw,.066f/scale,0.f};
}

inline Pose playerPose(const Drill& drill, int id, float clock, float scale) {
    const Spot& s=drill.spots[id];
    const Spot& prev=drill.spots[(id+drill.count-1)%drill.count];
    const Spot& next=drill.spots[(id+1)%drill.count];
    Point ball=s.world();
    float in=bearing(prev.world()-ball), out=bearing(next.world()-ball);
    int leg=s.boot;
    float after=wrapTime(clock-s.send,drill.period);
    float until=wrapTime(s.send-clock,drill.period);
    float received=wrapTime(s.send-prev.send,drill.period)-prev.flight-until;

    constexpr float recovery=.43f;
    float openTime=1.44f+.07f*(id%3);
    constexpr float approach=.59f;
    float setupTime=1.34f+.09f*(id%3);
    if(after>=recovery && after<recovery+openTime)
        return turn(ball,out,in,strike,waiting,leg,scale,(after-recovery)/openTime);
    if(until>approach && until<approach+setupTime)
        return turn(ball,in,out,guard,guard,leg,scale,1.f-(until-approach)/setupTime);

    Body ready=atBall(ball,in,leg,scale,guard);
    if(after<recovery || until<=approach) {
        float t=after<recovery ? after : -until;
        Body open=atBall(ball,out,leg,scale,guard);
        Body hit=atBall(ball,out,leg,scale,strike);
        Body b={mix(open.p,hit.p,ramp(t,-.47f,-.075f)),out};
        Boot plant=step(under(open,-leg,leg,scale),under(hit,-leg,leg,scale),
                        (t+approach)/.26f,.085f);
        Boot back=under(hit,leg,leg,scale);
        back.p=back.p+rotate({-.215f*scale,0.f},out);
        back.lift=.194f;
        back.pitch=-.34f;
        Boot toe=contact(hit,leg,scale,strike);
        Boot swing;
        if(t<-.175f) {
            swing=step(under(open,leg,leg,scale),back,(t+.331f)/.156f,.012f);
        } else if(t<0.f) {
            // Ease out of the backswing and accelerate through the ball.
            float u=(t+.175f)/.175f;
            swing={mix(back.p,toe.p,u*u),out,blend(back.lift,toe.lift,ramp(u,0.f,1.f)),
                   blend(back.pitch,0.f,u)};
        } else {
            Boot through=toe;
            through.p=toe.p+rotate({.242f*scale,0.f},out);
            through.lift=.181f;
            through.pitch=.22f;
            swing=t<.14f ? step(toe,through,t/.14f,.01f)
                         : step(through,under(hit,leg,leg,scale),(t-.14f)/(recovery-.14f),.016f);
        }
        return {b,leg>0?swing:plant,leg>0?plant:swing};
    }

    if(received<-.41f) {
        // Arrive as the incoming pass decelerates. The nearer boot takes
        // the first step and the other follows to form a stable trap stance.
        Body rest=atBall(ball,in,leg,scale,waiting);
        Body b={mix(rest.p,ready.p,ramp(received,-1.16f,-.43f)),in};
        auto check=[&](int side) {
            float end=side==leg ? -.85f : -.41f;
            float start=side==leg ? -1.26f : -.85f;
            return step(under(rest,side,leg,scale),under(ready,side,leg,scale),
                        (received-start)/(end-start),.093f);
        };
        return {b,check(1),check(-1)};
    }
    float collect=ramp(received,-.38f,-.055f)*(1.f-ramp(received,.07f,.40f));
    Body near=atBall(ball,in,leg,scale,cushion);
    Body b={mix(ready.p,near.p,collect),in};
    Boot trap=step(under(ready,leg,leg,scale),contact(near,leg,scale,cushion),collect,.072f);
    Boot plant=under(ready,-leg,leg,scale);
    return {b,leg>0?trap:plant,leg>0?plant:trap};
}

// Encode two local shoe frames in Model.move, with no changes to the
// 80-byte instance ABI. Integers below 2^24 survive a float32 round trip.
// XY has 0.49 mm resolution, lift 1.56 mm, yaw .025 rad and pitch .0067 rad.
inline int quant(float v, float mult, int bias, int last) {
    return std::clamp(static_cast<int>(std::round(v*mult))+bias,0,last);
}
inline float4 encodeBoots(const Pose& pose, float scale) {
    auto pack=[&](Boot foot, float& xy, float& orientation) {
        Point p=rotate(foot.p-pose.body.p,-pose.body.yaw)*(1.f/scale);
        int x=quant(p.x,2048.f,2048,4095), y=quant(p.y,2048.f,2048,4095);
        int lift=quant(foot.lift,640.f,0,255);
        int yaw=quant(angleDelta(pose.body.yaw,foot.yaw),40.f,128,255);
        int pitch=quant(foot.pitch,150.f,128,255);
        xy=static_cast<float>(x+4096*y);
        orientation=static_cast<float>(lift+256*yaw+65536*pitch);
    };
    float lx,lo,rx,ro;
    pack(pose.left,lx,lo);
    pack(pose.right,rx,ro);
    return make_float4(lx,lo,rx,ro);
}

inline void transform(Model& m, Point p, float z, float yaw) {
    float c=std::cos(yaw), s=std::sin(yaw), scale=m.meta.x;
    m.base.x=p.x; m.base.y=p.y; m.base.z=z;
    m.matrix=make_float4(c*scale,-s*scale,s*scale,c*scale);
    m.meta.y=c; m.meta.z=s;
}

struct Pass {
    Point p, aim;
    float fraction;
};

inline Pass samplePass(const Drill& drill, float clock) {
    int from=drill.count-1;
    while(from>0 && clock<drill.spots[from].send) --from;
    const Spot& a=drill.spots[from];
    const Spot& b=drill.spots[(from+1)%drill.count];
    float u=std::min(1.f,(clock-a.send)/a.flight);
    // Constant rolling deceleration. The receiving boot absorbs the remaining
    // speed at the endpoint. Both kicks and traps happen on the ground.
    float d=u*(1.f+.38f*(1.f-u));
    Point aim=b.world()-a.world();
    return {a.world()+aim*d,aim,d};
}

inline void rollBall(Model& m, Pass pass) {
    transform(m,pass.p,turf+radius,0.f);
    m.bound=make_float4(pass.p.x,pass.p.y,turf+radius,radius+.004f);
    float distance=std::hypot(pass.aim.x,pass.aim.y);
    // Whole revolutions per pass keep panel orientation continuous as the
    // next kick changes the roll axis. Effective radius error is <3%.
    float revolutions=std::round(distance/(tau*radius));
    float angle=tau*revolutions*pass.fraction;
    m.move=make_float4(-pass.aim.y/distance,pass.aim.x/distance,angle,0.f);
}
}  // namespace football

// Called once per draw candidate, on a fresh copy of the packed Model.
inline void advanceTraining(Model& m,float t) {
    using namespace football;
    int family=static_cast<int>(m.base.w);
    if(family!=15 && family!=16) return;
    int group=static_cast<int>(m.move.x);
    const Drill& drill=drills[group];
    float clock=wrapTime(t-drill.epoch,drill.period);
    Pass pass=samplePass(drill,clock);
    if(family==16) {
        rollBall(m,pass);
        return;
    }
    int id=static_cast<int>(m.move.y);
    float scale=m.meta.x;
    Pose pose=playerPose(drill,id,clock,scale);
    transform(m,pose.body.p,turf,pose.body.yaw);
    m.bound=make_float4(pose.body.p.x,pose.body.p.y,turf+.86f*scale,1.18f*scale);
    m.move=encodeBoots(pose,scale);
    // Fractional part carries the gaze, damped near a 180-degree ambiguity.
    const auto local=rotate(pass.p-pose.body.p,-pose.body.yaw);
    float gaze=std::atan2(local.y,std::max(1.2f,.85f*std::hypot(local.x,local.y)));
    m.meta.w=static_cast<float>(1+4*group+id)+.5f+.44f*gaze;
}
