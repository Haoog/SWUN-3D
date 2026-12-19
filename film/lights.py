"""Index warm architectural lights in 12 m tiles to avoid a global light loop."""
from math import cos,sin,pi,floor,hypot,tau
import numpy as np
import base64, json
from pack import as_buffer,lightdot

def install(data,append,out):
    pool=[]
    wires=[]
    def light(x,y,z,r,watts,color=(1.,.60,.26),down=.7):
        pool.append((x,y,z,r,*(watts*a for a in color),down))
    def strip(a,b,w=.035):
        d=np.subtract(b,a);d/=np.linalg.norm(d)
        n=np.array([-d[1],d[0],0]);n/=np.linalg.norm(n)
        dy=n*w;dz=np.array([0,0,w])
        corners=np.array([q+dn*dy+up*dz for q in (a,b) for dn,up in ((1,1),(-1,1),(-1,-1),(1,-1))])
        for j in range(4):
            m=(j+1)%4
            wires.extend([corners[[j,m,m+4]],corners[[j,m+4,j+4]]])
    for m in data['meshes']:
        name=m['name']
        if '校园路灯_' in name or '双头步行灯' in name or '入口枝形路灯' in name:
            for x,y,z,turn,sx,sy,sz in m['t']:
                h=3.93 if '双头步行灯' in name else 4.45 if name.endswith('_1') else 6.8
                d=1.36 if h>6 else 0.
                light(x+d*cos(turn),y+d*sin(turn),z+h*sz,2.26*h*sz, .91*h*h*sz,down=.8)
        elif '三枝庭灯' in name:
            for x,y,z,turn,sx,sy,sz in m['t']:
                for h,offset,power,radius in ((4.97,0.,11.6,11.2),(4.55,.727,8.35,10.4),(4.55,-.727,8.35,10.4)):
                    light(x-offset*sy*sin(turn),y+offset*sy*cos(turn),z+h*sz,radius*sz,
                          power*sz,(1.,.675,.343),.68)
        elif '岸边长椅' in name or '圆台临水双头' in name or '双挑灯与灯旗' in name:
            xyz=np.frombuffer(base64.b64decode(m['p']),'<f4').reshape(-1,3,3)
            rgb=np.frombuffer(base64.b64decode(m['c']),'u1').reshape(-1,3)
            src=xyz[(rgb[:,0]>220)&(xyz[:,0,2]>1.5)].reshape(-1,3)
            done=[]
            for x,y,z in src:
                if any(hypot(x-u,y-v)<.68 for u,v in done):continue
                done.append((x,y))
                tx,ty,tz,*_=m['t'][0]
                light(tx+x,ty+y,tz+float(z),z*2.5,z*z*1.4,down=.46)
    from waterline import LAKE,PLATFORM,BRIDGES,world,STELE
    # Seat the night strip at each joint. Following the real grade avoids
    # the detached bands of light that a hard-coded bridge angle would give.
    for bridge in BRIDGES:
        points = bridge.rail_stations()
        for side in (-1,1):
            def edge(r):
                x,y,z=world(bridge.point(r,side*(bridge.width/2-.098)))
                return x,y,z+.146
            for a,b in zip(points,points[1:]):
                strip(edge(a),edge(b),.023)
        for r in np.arange(PLATFORM+1.72,bridge.rail_end,4.75):
            x,y,z=world(bridge.point(r,.18))
            light(x,y,z+1.15,4.45,1.76,(1,.49,.195),.34)
    for j in range(84):
        a,b=tau*j/84,tau*(j+1)/84
        def center(z,rad,h):return world((rad*cos(z),rad*sin(z),h))
        mid=(a+b)*.5
        if all(cos(mid-bridge.angle)<cos((bridge.width/2+.14)/PLATFORM) for bridge in BRIDGES):
            strip(center(a,PLATFORM+.02,.751),center(b,PLATFORM+.02,.751),.029)
        if j%6==0:light(*center(a,PLATFORM-1.74,2.19),5.2,2.47,(1,.602,.234))
    for s in (-1,1):
        for x in (514.74,519.26):light(x,122+s*5.46,2.18,7.53,8.3,(1.,.58,.243),.06)
        for x in (835.,837.56):light(x,122+s*15.22,2.01,7.25,5.24,(1.,.738,.501),.09)
    for x in range(292,373,7):light(x,44,3.18,8.,9,(1,.749,.415),.17)
    for x in range(292,373,8):light(x,45.4,9.8,12,11,(1,.5,.247),0.)
    for dy in (-2.4,0,2.4):light(STELE[0]+4.4,STELE[1]+dy,2.9,13,8.7,(1,.64,.285),.0)
    for x in [587,595,603,611,619,627]:
        light(x,-35,4.28,11.,20,(1,.584,.313),.23)
        light(x,-49,5.21,12.,22)
    for s in (-1,1):
        for x in (605+s*2.2,605+s*16):light(x,-69,4,11,16,(1,.63,.18),.0)
        light(622.62+s*3.,-57.,5.1,18.,18,(1,.58,.24),0.)
    for y in [-190,-175]:
        for x in range(586,633,9): light(x,y,3.3,14,22,(1,.673,.38),.21)
    # A soft warm edge on the building at dusk, never a sign or title overlay.
    for x in (285,303,325,340,360,380):light(x,46.,23.,10.,4.9,(1,.72,.42),0.)
    if wires:
        length=len(wires)
        mesh=as_buffer(np.array(wires),np.tile([143,105,87],(length,1)),np.full(length,lightdot))
        append('沿湖灯带',mesh,[(0,0,0,0,1,1,1)])
    # Carry the same luminaires and bridge strips into the offline atlas.
    # Standalone data, no dependency on external services at runtime.
    lightdata=dict(points=np.asarray(pool,float).round(4).tolist(),rails=np.asarray(wires,float).reshape(-1,3).round(4).tolist())
    (out/'practicals.json').write_text(json.dumps(lightdata,separators=(',',':')))
    cells=[[] for _ in range(110*80)]
    for item in pool:
        x,y,z,r,*_=item
        for u in range(max(0,floor((x-r+276)/12)),min(110,floor((x+r+276)/12)+1)):
            for v in range(max(0,floor((y-r+276)/12)),min(80,floor((y+r+276)/12)+1)):
                if hypot(max(0,abs(u*12-270-x)-6.),max(0,abs(v*12-270-y)-6.)) <= r:cells[v*110+u].append(item)
    packed=np.zeros((110*80,2,4),dtype='<f4')
    values=[]
    for i,cell in enumerate(cells):
        packed[i,0,:2]=[len(packed)+len(values),len(cell)]
        values.extend(cell)
    np.concatenate([packed,np.asarray(values,dtype='<f4').reshape(-1,2,4)]).tofile(out/'lights.bin')
