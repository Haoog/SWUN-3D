"""Cast blocking. Straight segments, track lanes and street driving routes."""
from math import sin,cos,atan2,hypot,pi,tau
from pathlib import Path
from collections import defaultdict
import numpy as np
from pack import as_buffer,convert,figure

def keep(name,ts):
    def use(row):
        x,y,z,*_=row
        if name.startswith('行人_'):
            if 95<x<560 and 117<y<127:return False
            if 322<x<332 and -102<y<-55:return False
            if 340<x<385 and -51<y<-32:return False
            if 325<x<335 and -36<y<10:return False
            if 14<y<31.7 or -124.5<y<-111:return False
            if 538<x<627 and -107<y<-45 and abs(x-605)<12:return False
            if 587<x<623 and -189<y<-120 and abs(x-605)<15.5:return False
            if 582<x<636 and -198<y<-180 and abs(x-605)<13:return False
        if name.startswith('小汽车'):
            if y<-201 or 108<y<136 or 16<y<26 or -121<y<-112:return False
            if -190<y<-126 and abs(x-605)<11:return False
        return True
    return [t for t in ts if use(t)]

def build(append,data,cache):
    rng=np.random.default_rng(28590)
    transforms=defaultdict(list)
    info=defaultdict(list)
    def put(v,position,params):
        transforms[v].append(position)
        info[v].append(params)
    def path(a,b,z,sec,places,speed=1.26,scale=1.,lane=0):
        dx,dy=b[0]-a[0],b[1]-a[1]
        angle=atan2(dy,dx)
        length=hypot(dx,dy)
        for j,delta in enumerate(places):
            v=8+(j+lane)%4
            sc=scale*rng.uniform(.946,1.063)
            s=speed*rng.uniform(.95,1.032)
            q=delta-s*sec
            put(v,[*a,z,angle,sc,sc,sc],[length,s,q,float(rng.random())])
    # The axes of the walkways are unobstructed at Y=122; opposite streams
    # stay in different lateral bands. During rain their left hands carry umbrellas.
    for j,off in enumerate([-2.72,-1.30,.21,1.72,3.04]):
        reverse=j%2==1
        loc=[]
        for k in range(13):
            x=113+33*k+rng.uniform(-10,10)
            loc.append((560-x) if reverse else x-101)
        path((560 if reverse else 101,122+off),(101 if reverse else 560,122+off),.053,57.6,loc,1.24+.035*j,lane=j)
    # Pedestrians skirting the two athletic grounds.
    for k,y in enumerate((94.4,147.7,189.2)):
        path((-65,y),(78,y),.053,81,[22,26,59,91,113,133],1.2,lane=k)
    # Pedestrians only travel on the constant-elevation reaches.
    from waterline import BRIDGES,world
    for i,(begin,end,second,steps,speed) in enumerate(((38.,11.2,25,[5.,19.5],1.09),
                                                      (11.,38.5,28,[6.4,16.1,25.2],1.03),
                                                      (34.1,11.,28,[4.2,16.3],1.12))):
        bridge=BRIDGES[(0,2,1)[i]]
        assert max(begin,end)<bridge.grade_start
        x,y,z=world(bridge.point(begin))
        u,v,h=world(bridge.point(end))
        assert abs(h-z)<1e-6
        path((x,y),(u,v),z,second,steps,speed,lane=i+1)
    path((272,29.21),(385,30.18),.046,32.,[7,11,31,60,62,68,88,104],1.27,lane=3)
    # A bright entrance path and students at both sides of the clock.
    for j,x in enumerate([590,620]):
        path((x+(-1 if j else 1)*1.25,-175),(x+(-1 if j else 1)*1.25,-123),.033,4.8,[5.2,9,24,36,46],1.15,lane=j)
    for j,x in enumerate([598.45,611.55]):
        path((x,-109),(x,-74),.07,8.65,[3,11,19,25,31],1.16,lane=j+2)
    for j,(a,b) in enumerate([((118,-112.1),(359,-112.1)),((557,-123.51),(258,-123.51)),((442,16.61),(649,16.61)),((537,26.65),(249,26.65))]):
        L=hypot(a[0]-b[0],a[1]-b[1])
        path(a,b,.06,111 if j<2 else 150,np.arange(11,L,22.1),1.33,lane=j)
    for p in range(3):
        x=[94.8,172.86,243.6][p]
        path((x,151),(x,310),.07,95,[7,39,77,112,152],1.16,lane=p)
    # Exact tangent direction and arclength on the two 400 m ovals.
    for north in (False,True):
        cx,cy,ang,when=(190.,442.,1.,87.6) if north else (0.,0.,-pi/2,72.1)
        for j,(lane,phase) in enumerate([(1,30),(2,33.7),(4,20),(5,17.94),(3,57),(4,74),(6,83.5),(2,132),(3,138),(6,143),(1,183),(2,191),(4,229),(6,272),(1,282),(3,284),(2,326),(3,359),(2,382),(5,385)]):
            radius=36.5+(lane-.5)*1.22
            sc=float(rng.uniform(.94,1.07))
            speed=rng.uniform(3.13,4.91)
            put(12+(j+int(north))%4,[cx,cy,.09,ang,sc,sc,sc],[radius,speed,phase-speed*when,rng.random()])
    with np.load(cache/'people.npz') as f:
        for v in range(8,16):
            xyz,rgb,tags=f[f'p{v}'],f[f'c{v}'],f[f'j{v}']
            vertices=as_buffer(xyz,rgb,np.full(len(xyz),figure),tags)
            append(f'动模行人_{v}',vertices,transforms[v],11 if v>=12 else 10,info[v])

    cars=[m for m in data['meshes'] if m['name'].startswith('小汽车_')]
    if not cars:return
    params=[[] for _ in cars]
    # Index, lateral offset, start phase (metres), direction. Timed to cross
    # the frame during the gate approach and the descent to the underpass.
    for route,lanes,count in [(0,[-8,-3.15,3.15,8],9),(1,[-9,-3.6,3.5,9],7),
                              (2,[-2.02,2.02],4),(3,[-2.3,2.3],3)]:
        length=[1156,1027,697,393][route]
        for j,dy in enumerate(lanes):
            sign=1 if dy<0 else -1
            for k in range(count):
                phase=length*((k*rng.uniform(.996,1.004)+.38*j+.43+rng.uniform(-.12,.12))/count)
                # Leave the underpass fly-through free of a meeting with a car.
                # Shift a whole lane, so inter-car spacing and loop closure are unchanged.
                if route==3:phase=(phase+sign*31.5)%length
                params[(j+k+route)%len(cars)].append([route,dy,phase,sign])
    params[0].append([4.,613.2,0.,1.])
    params[2].append([4.,596.7,0.,-1.])
    for m,tr in zip(cars,params):
        car=convert(m)
        p=car['pos']
        hub=np.hypot(np.abs(p[:,:,0])-1.34,p[:,:,2]-.322)
        tire=(np.abs(p[:,:,1])>.681)&(hub<.323)
        car['aux'][tire.all(axis=1),:]=1
        append('车流'+m['name'],car,[[0,0,0,0,1,1,1]]*len(tr),12,tr)
