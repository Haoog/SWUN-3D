// Concatenate after metal_stdlib and 'using namespace metal', before raster.metal.
// Model space: metres, forward +X, left +Y, up +Z. Bind pivots match students.py.
// Advance the instance by D metres per unwrapped cycle, with D scaled by the
// same uniform scale as the mesh. phase 0 is left touchdown; phase .5 is right.
#ifndef CAMPUS_STUDENT_WALKCYCLE
#define CAMPUS_STUDENT_WALKCYCLE

constant float STUDENT_WALK_METRES = 1.44f;
constant float STUDENT_RUN_METRES = 2.56f;
constant float STUDENT_TAU = 6.28318530718f;
constant float STUDENT_THIGH = .430f;
constant float STUDENT_SHIN = .410f;
constant float STUDENT_UPPER_ARM = .286f;
constant float3 STUDENT_PELVIS = float3(0.f, 0.f, .920f);
constant float3 STUDENT_HEAD = float3(.026f, 0.f, 1.475f);

inline float3x3 studentSagittal(float angle) {
    float c = cos(angle), s = sin(angle);
    return float3x3(float3(c,0,s), float3(0,1,0), float3(-s,0,c));
}
inline float3x3 studentRoll(float angle) {
    float c = cos(angle), s = sin(angle);
    return float3x3(float3(1,0,0), float3(0,c,s), float3(0,-s,c));
}
inline float3x3 studentYaw(float angle) {
    float c = cos(angle), s = sin(angle);
    return float3x3(float3(c,s,0), float3(-s,c,0), float3(0,0,1));
}
inline float3x3 studentDownFrame(float3 down) {
    float3 z = -normalize(down);
    float3 x = normalize(cross(float3(0,1,0), z));
    return float3x3(x, cross(z,x), z);
}
inline float3 studentRigid(float3 p, thread float3 &n, float3 bind,
                           float3 pivot, float3x3 basis) {
    n = basis * n;
    return pivot + basis * (p - bind);
}

struct StudentFoot {
    float3 ankle;
    float3x3 basis;
};

inline StudentFoot studentFoot(float u, float side, bool run) {
    float stance = run ? .335f : .620f;
    float distance = run ? STUDENT_RUN_METRES : STUDENT_WALK_METRES;
    float heelPitch = run ? .10f : .245f;
    float pushPitch = run ? -.91f : -.69f;
    float front = run ? .290f : .350f;
    float y = .094f * side;
    float x = front - distance*u;
    float z = 0.f;
    float pitch, pivotX;
    // The annotated heel/toe points are the two ends of the flat outsole.
    // Keep the rear edge fixed at contact, then the front edge during push-off.
    if (u < stance) {
        float q = u / stance;
        pitch = heelPitch * (1.f-smoothstep(0.f,run ? .19f : .23f,q))
              + pushPitch * smoothstep(run ? .49f : .62f,1.f,q);
        pivotX = pitch >= 0.f ? -.073f : .166f;
    } else {
        float s = (u - stance) / (1.f - stance);
        float lift = sin(.5f*STUDENT_TAU*s);
        lift *= lift;
        // Advance the free shoe by one cycle in world space. Its endpoints
        // have zero world velocity, as do the heel and toe during contact.
        float advance = s*s*(3.f-2.f*s);
        if (run) {
            // Integrate a smoothed trapezoidal swing speed to get away from
            // toe-off quickly and retract the foot before the next contact.
            constexpr float ramp = .095f;
            float halfSwing = min(s,1.f-s);
            float w = min(halfSwing/ramp,1.f);
            float travel = (ramp*w*w*w*(1.f-.5f*w)+max(halfSwing-ramp,0.f))/(1.f-ramp);
            advance = s < .5f ? travel : 1.f-travel;
        }
        x += distance * advance;
        y += (run ? .022f : .015f) * side * lift;
        z = run ? .34f*smoothstep(0.f,.33f,s)*(1.f-smoothstep(.36f,1.f,s))
                : .140f*lift*(1.34f-.63f*s);
        pitch = mix(pushPitch, heelPitch, smoothstep(.07f,run ? .76f : .84f,s))
              + (run ? .11f : .075f) * lift;
        pivotX = mix(.166f, -.073f, smoothstep(0.f,1.f,s));
    }
    float3x3 basis = studentSagittal(pitch);
    return {float3(x+pivotX,y,z) + basis*float3(-pivotX,0,.080f), basis};
}

inline float3 poseStudent(float3 p, thread float3 &normal, int tag, float cycle, bool run) {
    if (tag < 1 || tag > 13) return p;

    float phase = fract(cycle);
    float t = phase * STUDENT_TAU;
    float stride = sin(t);
    float sway = cos(t);
    float3 pelvis = float3(.010f*sin(2.f*t), (run ? .013f : .021f)*stride,
                           run ? .827f+.045f*cos(2.f*(t-.396f*STUDENT_TAU))
                               : .857f+.025f*cos(2.f*(t-.258f*STUDENT_TAU)));
    float3x3 hips = studentYaw(-(run ? .086f : .105f)*sway)
                  * studentRoll((run ? .040f : .052f)*stride);

    if (tag == 1) return studentRigid(p,normal,STUDENT_PELVIS,pelvis,hips);
    if (tag >= 4 && tag <= 9) {
        float side = tag <= 6 ? 1.f : -1.f;
        int bone = (tag - 4) % 3;
        float u = fract(phase + (side > 0.f ? 0.f : .5f));
        StudentFoot foot = studentFoot(u,side,run);
        float3 bindAnkle = float3(0,.087f*side,.080f);
        if (bone == 2) return studentRigid(p,normal,bindAnkle,foot.ankle,foot.basis);

        float3 offset = float3(0,.087f*side,0);
        float3 hip = pelvis + hips * offset;
        float3 hipToFoot = foot.ankle - hip;
        float reach = length(hipToFoot);
        float3 axis = hipToFoot / reach;
        float d = min(reach, STUDENT_THIGH+STUDENT_SHIN-.00002f);
        float along = (d*d + STUDENT_THIGH*STUDENT_THIGH - STUDENT_SHIN*STUDENT_SHIN)/(2.f*d);
        float rise = sqrt(max(0.f,STUDENT_THIGH*STUDENT_THIGH-along*along));
        // Bend in the anatomical forward plane. Hip yaw also turns that plane.
        float3 front = hips[0];
        float3 knee = hip + along*axis + rise*normalize(front-dot(front,axis)*axis);
        if (bone == 0)
            return studentRigid(p,normal,STUDENT_PELVIS+offset,hip,studentDownFrame(knee-hip));
        return studentRigid(p,normal,float3(0,offset.y,.490f),knee,studentDownFrame(foot.ankle-knee));
    }

    float lean = run ? -.177f : -.043f;
    float3x3 torso = studentYaw((run ? .118f : .110f)*sway)
                   * studentRoll(-(run ? .032f : .037f)*stride)
                   * studentSagittal(lean + (run ? .028f : .018f)*sin(2.f*t));
    if (tag == 2) return studentRigid(p,normal,STUDENT_PELVIS,pelvis,torso);
    if (tag == 3) {
        float3 neck = pelvis + torso*(STUDENT_HEAD-STUDENT_PELVIS);
        float3x3 head = studentYaw((run ? .025f : .041f)*sway)
                      * studentRoll(-.012f*stride)
                      * studentSagittal((run ? -.035f : -.014f)+.014f*sin(2.f*t));
        return studentRigid(p,normal,STUDENT_HEAD,neck,head);
    }

    float side = tag <= 11 ? 1.f : -1.f;
    float u = fract(phase+(side > 0.f ? 0.f : .5f));
    float swing = cos(STUDENT_TAU*(u + (run ? .066f : .015f)));
    float shoulderSwing = (run ? -.038f : -.042f) - (run ? .59f : .305f)*swing;
    float armSpread = side*((run ? .121f : .090f)+.020f*(1.f-swing));
    float3 bindShoulder = float3(0,side*.175f,1.390f);
    float3 shoulder = pelvis + torso*(bindShoulder-STUDENT_PELVIS);
    float3x3 upper = torso*studentSagittal(shoulderSwing)*studentRoll(armSpread);
    if (tag == 10 || tag == 12) return studentRigid(p,normal,bindShoulder,shoulder,upper);

    float3 bindElbow = bindShoulder-float3(0,0,STUDENT_UPPER_ARM);
    float3 elbow = shoulder+upper*float3(0,0,-STUDENT_UPPER_ARM);
    float bend = run ? 1.36f-.16f*swing : .225f-.085f*swing;
    float3x3 lower = upper*studentSagittal(bend)*studentRoll(-side*(run ? .23f : .085f))
                      * studentYaw(side*(run ? .21f : .065f));
    return studentRigid(p,normal,bindElbow,elbow,lower);
}
#endif
