// Include after walkcycle.metal. Shared by the camera and shadow vertex paths.
struct TrainingBoot {
    float3 ankle;
    float yaw, pitch;
};

inline TrainingBoot trainingBoot(float2 packet) {
    uint xy=uint(packet.x), turn=uint(packet.y);
    return {float3((float(xy & 4095u)-2048.f)/2048.f,
                   (float(xy >> 12)-2048.f)/2048.f,
                   .080f+float(turn & 255u)/640.f),
            (float((turn >> 8) & 255u)-128.f)/40.f,
            (float(turn >> 16)-128.f)/150.f};
}

inline float3 trainingPose(float3 q, thread float3 &normal, int tag, Model m, float t) {
    if(int(m.base.w)==16) {
        float3 axis=float3(m.move.xy,0);
        float s=sin(m.move.z), c=cos(m.move.z);
        normal=normal*c+cross(axis,normal)*s+axis*dot(axis,normal)*(1.f-c);
        return q*c+cross(axis,q)*s+axis*dot(axis,q)*(1.f-c);
    }
    if(int(m.base.w)!=15 || tag<1 || tag>13) return q;

    TrainingBoot left=trainingBoot(m.move.xy), right=trainingBoot(m.move.zw);
    float split=clamp((left.ankle.x-right.ankle.x)*2.8f,-1.f,1.f);
    float action=saturate((max(left.ankle.z,right.ankle.z)-.080f)*5.4f);
    // This small head/weight motion repeats on the film seam.
    float breath=sin(t*(STUDENT_TAU*29.f/180.f)+1.85f*floor(m.meta.w));
    float gaze=(fract(m.meta.w)-.5f)/.44f;
    float3 pelvis=float3(clamp(.105f*(left.ankle.x+right.ankle.x),-.031f,.061f),
                         .012f*breath+.022f*(right.ankle.z-left.ankle.z),
                         .866f+.008f*breath-.028f*action);
    float3x3 hips=studentYaw(.095f*split)*studentRoll(.040f*split);
    // Keep both segment lengths valid while the planted boot is behind the
    // root. The contact height belongs to the shoe, not to the pelvis.
    float3 leftHip=hips*float3(0,.087f,0), rightHip=hips*float3(0,-.087f,0);
    float2 ld=left.ankle.xy-pelvis.xy-leftHip.xy, rd=right.ankle.xy-pelvis.xy-rightHip.xy;
    float reach=.837f;
    float lmax=left.ankle.z-leftHip.z+sqrt(max(.01f,reach*reach-dot(ld,ld)));
    float rmax=right.ankle.z-rightHip.z+sqrt(max(.01f,reach*reach-dot(rd,rd)));
    pelvis.z=min(pelvis.z,min(lmax,rmax));
    if(tag==1) return studentRigid(q,normal,STUDENT_PELVIS,pelvis,hips);

    if(tag>=4 && tag<=9) {
        float side=tag<=6 ? 1.f : -1.f;
        int bone=(tag-4)%3;
        TrainingBoot foot=side>0.f ? left : right;
        float3 bindAnkle=float3(0,.087f*side,.080f);
        if(bone==2) {
            float3x3 basis=studentYaw(foot.yaw)*studentSagittal(foot.pitch);
            return studentRigid(q,normal,bindAnkle,foot.ankle,basis);
        }
        float3 offset=float3(0,.087f*side,0);
        float3 hip=pelvis+hips*offset;
        float3 hipToFoot=foot.ankle-hip;
        float d=length(hipToFoot);
        float3 axis=hipToFoot/d;
        float along=(d*d+STUDENT_THIGH*STUDENT_THIGH-STUDENT_SHIN*STUDENT_SHIN)/(2.f*d);
        float rise=sqrt(max(0.f,STUDENT_THIGH*STUDENT_THIGH-along*along));
        float3 front=hips[0];
        float3 knee=hip+along*axis+rise*normalize(front-dot(front,axis)*axis);
        if(bone==0)
            return studentRigid(q,normal,STUDENT_PELVIS+offset,hip,studentDownFrame(knee-hip));
        return studentRigid(q,normal,float3(0,offset.y,.490f),knee,studentDownFrame(foot.ankle-knee));
    }

    float track=(.09f*breath+.35f*gaze)*(1.f-action);
    float3x3 torso=studentYaw(-.19f*split+track)
                  *studentRoll(-.045f*split)*studentSagittal(-.035f-.175f*action);
    if(tag==2) return studentRigid(q,normal,STUDENT_PELVIS,pelvis,torso);
    if(tag==3) {
        float3 neck=pelvis+torso*(STUDENT_HEAD-STUDENT_PELVIS);
        float3x3 head=studentYaw(.11f*breath+.12f*split+.79f*gaze)
                     *studentSagittal(-.022f-.135f*action);
        return studentRigid(q,normal,STUDENT_HEAD,neck,head);
    }

    float side=tag<=11 ? 1.f : -1.f;
    float3 bind=float3(0,side*.175f,1.390f);
    float3 shoulder=pelvis+torso*(bind-STUDENT_PELVIS);
    float3x3 upper=torso*studentSagittal(-.08f-side*.32f*split)
                       *studentRoll(side*(.12f+.23f*action));
    float3 jogNormal=normal, dummy=0;
    float cycle=acos(clamp(split,-.98f,.98f))/STUDENT_TAU-.066f;
    float3 jog=poseStudent(q,jogNormal,tag,cycle,true);
    float3 jogShoulder=poseStudent(bind,dummy,2,cycle,true);
    float3 poised;
    if(tag==10 || tag==12) {
        poised=studentRigid(q,normal,bind,shoulder,upper);
    } else {
        float3 elbow=shoulder+upper*float3(0,0,-STUDENT_UPPER_ARM);
        float3x3 lower=upper*studentSagittal(.41f+.38f*action);
        poised=studentRigid(q,normal,bind-float3(0,0,STUDENT_UPPER_ARM),elbow,lower);
    }
    float carry=.38f*action;
    normal=mix(normal,jogNormal,carry);
    return mix(poised,jog+shoulder-jogShoulder,carry);
}
