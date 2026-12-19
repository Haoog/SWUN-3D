"""A small foreground flight and a more distant evening flock. The wing,
tail, primary feathers and head are true surfaces, in a local flight frame."""
import math
import numpy as np
from pack import bird,as_buffer

def build(append):
    faces=[];colors=[]
    def tri(p,q,r,c):
        faces.append((p,q,r));colors.append(c)
    def quad(p,q,r,s,c):
        tri(p,q,r,c);tri(p,r,s,c)
    navy=(42,54,65);light=(117,134,146);down=(201,203,196);tip=(44,48,50);rust=(154,92,55)
    # A tapered, hollow-keel fuselage, with a soft pale underside.
    rings=[]
    for x,w,h,z in [(-.150,.010,.007,.0),(-.091,.024,.018,.0),(-.038,.038,.034,0),(.023,.041,.039,.0),
                    (.066,.034,.031,.009),(.085,.032,.029,.017),(.113,.023,.025,.017),(.122,.016,.012,.009),(.149,.001,.001,.008)]:
        ring=[]
        for j in range(12):
            a=j*math.tau/12
            ring.append((x,w*math.cos(a),z+h*math.sin(a)))
        if rings:
            prev=rings[-1]
            for j in range(12):
                k=(j+1)%12
                color=(navy if j<6 else down) if x<.1 else (navy if j<=6 else rust) if x<=.122 else tip
                quad(prev[j],prev[k],ring[k],ring[j],color)
        rings.append(ring)
    for side in (1,-1):
        # Shoulder, wrist and raked outer primaries. Vertex shader drives
        # the wrist after the arm with an independent angle on recovery.
        profile=[(.022,.049,-.093,.010),(.076,.063,-.083,.014),(.127,.072,-.062,.021),
                 (.178,.053,-.043,.018),(.223,.026,-.026,.012),(.257,-.009,-.046,.006),
                 (.302,-.069,-.076,-.003)]
        for j in range(len(profile)-1):
            y,a,b,z=profile[j];v,c,d,w=profile[j+1]
            for k in range(3):
                def point(y,l,h,z,u):return (l*(1-u)+h*u,y*side,z+.008*math.sin(math.pi*u))
                low,high=k/3,(k+1)/3
                quad(point(y,a,b,z,low),point(v,c,d,w,low),point(v,c,d,w,high),point(y,a,b,z,high),
                     (navy if not k else light if k==1 and j<3 else tip))
        for j in range(4):
            y=.082+j*.033; end=.097+j*.034; x=-.044-j*.003
            tri((x,y*side,.010),(x+.026,end*side,.006),(x-.042,(end+.008)*side,.004),(65,71,78))
        quad((-.088,0,0),(-.091,.021*side,0),(-.224,.073*side,.019),(-.148,.011*side,.011),navy)
    p=np.array(faces,dtype='f4');c=np.array(colors,dtype='u1')
    vertices=as_buffer(p,c,np.full(len(p),bird))
    transforms=[];cue=[]
    rng=np.random.default_rng(1474)
    for index,flock in enumerate([[
        (.0,0,.0),(.31,-1.23,.74),(.57,2.31,.64),(.94,-.16,4.42)],
        [(-.95,-2.2,.46),(-.27,1.8,1.28),(.0,0,0),(.41,.4,1.25),(.59,-4.7,1.03),(.94,5.1,-.86),(1.21,1.6,.23),(1.34,-3.8,1.2),(1.89,-5.5,.4)]]):
        for delay,across,lift in flock:
            size=rng.uniform(.78,1.08) if not index else rng.uniform(.92,1.27)
            transforms.append((0.,0.,0.,0.,size,size,size))
            cue.append((delay,across,lift,index))
    append('掠水飞鸟',vertices,transforms,14,cue)
