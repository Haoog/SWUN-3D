"""Film-only detail simulation. Attached sprays on real canopy meshes.
Per-tree variation, motion class and instancing survive the export.
"""
import numpy as np,base64
from pack import as_buffer, normalise, foliage,kind,leaf

def shrub(m,rng,count,distance,append,close):
    p=np.frombuffer(base64.b64decode(m['p']),'<f4').reshape(-1,3,3)
    c=np.frombuffer(base64.b64decode(m['c']),'u1').reshape(-1,3)
    nb=m['name']
    bush='_bush_' in nb
    palm='_palm_' in nb
    willow='_willow_' in nb
    if palm:return
    ids=np.array([kind(nb,a)==leaf for a in c])
    p=p[ids]; c=c[ids]
    cross=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
    weights=np.linalg.norm(cross,axis=1).astype(np.float64)
    if not len(weights) or not weights.sum():return
    k=rng.choice(len(p),count,p=weights/weights.sum())
    faces=p[k].astype(float);norm=normalise(cross[k])
    xi=rng.uniform(size=(count,2))
    xi[xi.sum(1)>1]=1.-xi[xi.sum(1)>1]
    centres=faces[:,0]+(faces[:,1]-faces[:,0])*xi[:,:1]+(faces[:,2]-faces[:,0])*xi[:,1:2]
    aim=normalise(norm*.72+rng.normal(size=(count,3))*.44+np.array([0.,0.,-.85 if willow else .17]))
    side=normalise(np.cross(aim,rng.normal(size=(count,3))*.6+np.array([0.,0.,1.])))
    dist=rng.uniform(.51,.96,(count,1))*(.34 if bush else .98)*(.64 if close else 1.0)
    if willow:dist*=1.18
    base=centres-dist*norm*.19
    tip=base+aim*dist
    width=side*dist*(.17 if willow else .45)
    xyz=np.stack([base-width,base+width,tip+width,tip-width],axis=1)
    tri=np.array([0,1,2,0,2,3])
    pos=xyz[:,tri,:].reshape(-1,3,3)
    n=normalise(norm*.72+np.cross(aim,side)*.32)
    rgb=np.clip(c[k].astype(float)*rng.uniform(.89,1.20,(count,1))*np.array([1.025,1.,.90]),0,255).astype(np.uint8)
    vertices=as_buffer(pos,np.repeat(rgb,2,axis=0),np.full(count*2,foliage),normals=np.repeat(n,2,axis=0)[:,None,:])
    vertices['aux'][:]=np.broadcast_to(tri.reshape(1,2,3),(count,2,3)).reshape(-1,3)
    append('枝梢'+nb+str(close),vertices,m['t'],8,[[distance,1 if close else 0,0,0]]*len(m['t']))

def decorate(append,data):
    rng=np.random.default_rng(36139)
    for m in data['meshes']:
        if m['name'].startswith('苗圃_'):
            bush='_bush_' in m['name']
            shrub(m,rng,86 if bush else 318,365,append,False)
            shrub(m,rng,190 if bush else 1580,139,append,True)
