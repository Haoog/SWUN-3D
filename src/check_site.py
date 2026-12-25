"""Check nominal building envelopes and paths. No Blender runtime required."""
import json
from pathlib import Path
from math import cos, sin, atan2, hypot, pi
import itertools
import sys

root=Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import northhall
report=json.loads((root/'work/report.json').read_text())
def rect(x,y,w,d,a=0):
    return [(x+i*w*.5*cos(a)-j*d*.5*sin(a),y+i*w*.5*sin(a)+j*d*.5*cos(a))
            for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
def penetration(p,q):
    gap=1e6
    for shape in p,q:
        for (x,y),(u,v) in zip(shape,shape[1:]+shape[:1]):
            d=hypot(x-u,y-v)
            if not d:continue
            def proj(r):return [(i*(y-v)+j*(u-x))/d for i,j in r]
            m,n=proj(p),proj(q)
            gap=min(gap,max(m)-min(n),max(n)-min(m))
            if gap<0:return gap
    return gap
items=report['components']
envelopes=[(b['name'],rect(*b['center'],b['width'],b['depth'],b['orientation'])) for b in items
           if 'width' in b and b['name']!='北区排球·羽毛球场馆']
envelopes.append(('北区排球·羽毛球场馆',list(northhall.OUTLINE)))
for name,x,y,w,d in report['footprints']:
    if name in ('智远楼','南馆','北馆','南大门'):envelopes.append((name,rect(x,y,w,d)))
envelopes.extend([('南区田径场',rect(-8,0,119,186)),('北区田径场',rect(190-8*sin(1),442+8*cos(1),186,119,1)),('游泳池',rect(44,-148,74,63)),('体育馆',rect(-43,-152,75,52)),('风雨球场',rect(70.5,467.5,60.10,43.0,1.-pi/2))])
for b in items:
    if b.get('volumes'):
        envelopes.extend((b['name'],rect(*v[:5])) for v in b['volumes'])
    if 'court_bounds' in b and 'width' not in b:
        a,t,x,y=b['court_bounds']
        angle=b.get('court_angle',0)
        u,v=.5*(a+x),.5*(t+y)
        cx=b['center'][0]+u*cos(angle)-v*sin(angle)
        cy=b['center'][1]+u*sin(angle)+v*cos(angle)
        envelopes.append((b['name'],rect(cx,cy,x-a,y-t,angle)))
    elif b['name'] in ('篮球场','网球场'):
        x,y=b['center']
        envelopes.append((b['name']+str((x,y)),rect(x,y,17 if b['name']=='篮球场' else 14,30)))
errors=[]
for (n,p),(m,q) in itertools.combinations(envelopes,2):
    if n==m=='室内运动中心':continue  # components of a single joined roof
    overlap=penetration(p,q)
    if overlap>.1:errors.append(('collision',n,m,round(overlap,2)))
for i,(a,b,w) in enumerate(report['paths']):
    dx=b[0]-a[0];dy=b[1]-a[1]
    pavement=rect((a[0]+b[0])/2,(a[1]+b[1])/2,hypot(dx,dy),min(w,5),atan2(dy,dx))
    for n,p in envelopes:
        if n=='南大门':continue
        overlap=penetration(p,pavement)
        if overlap>.25:errors.append(('path',i,a,b,n,round(overlap,2)))
print(f"{len(envelopes)} envelopes, {len(report['paths'])} path segments, {len(errors)} warnings")
for row in errors:print(*row)
if errors:raise SystemExit(1)
