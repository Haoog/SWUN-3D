"""Create a read-only GPU stream and visibility bounds from the same meshes as the atlas.

Coordinates and distances in metres, Z up. Each draw has one immutable vertex range
and one or more transforms. No image of the campus is used as a background.
"""
from pathlib import Path
import json, gzip, base64, struct, argparse, math
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'work/film'
# Texture rules operate only within corresponding physical object groups.
M = ['stone','grass','path','road','brick','glass','water','leaf','wood','metal',
     'emitter','paint','roof','trunk','figure','sport','bark','city','cityroof','field','lamp','foliage',
     'marking','panel','curtain','runway','car','bird','blossom','tile','board','deck','track','flag','lightdot','cloud']
for k, label in enumerate(M): globals()[label] = k
VERTEX=np.dtype([('pos','<f4',3),('rgb','u1',3),('kind','u1'),('normal','i1',3),('aux','u1')])
assert VERTEX.itemsize==20

def kind(name,color):
    r,g,b=map(int,color)
    h='%02X%02X%02X'%(r,g,b)
    if ('灯' in name or '圆台临水' in name) and r>=225 and g>202 and b>140: return lamp
    if '石板铺装' in name or '浅灰石铺装' in name: return path
    if '绿篱' in name and g>r and g>b*1.1: return leaf
    if name.startswith('远景路'):return road if r<130 else marking
    if name.startswith('远景楼'):return glass if b>r*1.12 else cityroof if h in ('929792','A7B1B6','AF8271','D6D5C9') else city
    if '赤色收分柱身' in name: return stone
    if '纪念门' in name:
        if '屋面' in name: return roof
        if '校名' in name: return board
        if '柱头' in name and r>162 and b>136: return stone
        if r>150 and g>b*1.4: return metal
        return wood if r>g*1.2 else stone
    if '旗面' in name:return flag
    if '南馆钟塔' in name and ('针' in name or '刻度' in name):return board
    if '圖書館' in name or '智远楼 · 楼名' in name:return board
    if name.startswith(('苗圃_', '树种_', '植栽_')):
        if h=='E6E3CE': return paint
        if g>r*.98 and g>b*1.1: return leaf
        return trunk
    if h in ('529596','54999A') or ('水面' in name and g>r*1.15): return water
    if '行人_' in name: return figure
    if '小汽车' in name: return car
    if '路灯' in name or '庭灯' in name:
        return lamp if r>=225 and g>206 else metal
    if name.startswith('远景'):
        return {'楼':city,'屋':cityroof,'地':field,'林':leaf,'灯':lightdot,'跑':runway}.get(name[2],stone)
    if h in ('57616A','424D5B','586470','58616A','63727A','525C62','5C6568','5B6569'):return road
    if h in ('89AA65','85AB64','92AF71','678551','647564','89A865','7E9D60','93AA66','7A9954','95B372'):return grass
    if ('田径场' in name or '足球' in name or '排球' in name or '网球' in name or '篮球' in name):
        if ('跑道' in name or '运动面' in name or '地面' in name) and r>1.25*b: return track
        if g>r*1.12 or b>r*1.22: return sport
        if r>225: return marking
        return stone
    if '映月潭 · 折桥' in name and h in ('774438','69382E','5A3A2C'):return deck
    if '梦云湖' in name:
        if '铺装' in name or '步道' in name:return path
        if ('桥' in name or '栏杆' in name or '木' in name) and r>g*1.08: return deck
        if '水' in name and g>r*1.25:return water
    if name.startswith(('校园 ·','铺地','地形','道路','广场 ·','生活 ·','腾飞广场')):
        if h in ('DBE0D9','F4F1E5','E8E4D5','EDD183','D5D5C6'):return marking
        if g>1.14*r and g>1.12*b: return leaf
        if r>145 and g>132 and b>112: return path
        return stone
    if '绿地' in name or '园景' in name or '林带' in name:
        if g>=r and g>b*1.18: return leaf
        return stone
    if name.startswith(('大件路','场外')):
        if g>r*1.1:return leaf
        return road
    if '挑檐' in name or '雨棚' in name: return metal
    if '字体' in name or '校名' in name or '题字' in name or '标识' in name or '铭文' in name: return board
    if '窗' in name or '幕墙' in name or '玻璃' in name:
        if b>r*1.1 and b>=g-5 and b>65 and r<182: return curtain
    if '屋顶' in name or '楼顶' in name or '屋面' in name or '女儿墙' in name:
        return roof
    if b>r*1.19 and g>r*1.09 and b>g*.97 and b>63 and r<168:return glass
    if '南大门' in name or '金属' in name: return metal
    if r>112 and r>g*1.25 and r>b*1.25 and g>b*.86: return brick
    if r>100 and b>93: return tile
    return stone


def normalise(a):
    return a/np.maximum(1e-12,np.linalg.norm(a, axis=-1,keepdims=True))

def as_buffer(pos, rgb, ids, aux=0, smooth=False, normals=None):
    n=len(pos)
    v=np.empty((n,3),VERTEX)
    v['pos']=pos
    v['rgb']=rgb[:,None,:]
    v['kind']=ids[:,None]
    v['aux']=aux[:,None] if isinstance(aux,np.ndarray) else aux
    if normals is None:
        face=normalise(np.cross(pos[:,1]-pos[:,0],pos[:,2]-pos[:,0]))
        normals=face[:,None,:]
        if smooth:
            normals=np.repeat(normals,3,axis=1)
            sel=np.isin(ids,(leaf,blossom,figure))
            if sel.any():
                # Smooth the individual lobes of a tree, without rounding buildings.
                k=pos[sel].reshape(-1,3)
                _, rev=np.unique(k.view('V12'),return_inverse=True)
                rev=rev.ravel()
                f=normals[sel].reshape(-1,3)
                avg=normalise(np.stack([np.bincount(rev,weights=col)[rev] for col in f.T],axis=1))
                normals[sel]=normalise(avg*.81+f*.19).reshape((-1,3,3))
    v['normal']=np.round(np.clip(normals,-1.,1.)*127).astype(np.int8)
    return v

def convert(m):
    pos=np.frombuffer(base64.b64decode(m['p']),'<f4').reshape(-1,3,3)
    rgb=np.frombuffer(base64.b64decode(m['c']),'u1').reshape(-1,3)
    code,rev=np.unique(rgb.view('V3'),return_inverse=True)
    colors=code.view('u1').reshape(-1,3)
    ids=np.asarray([kind(m['name'],c) for c in colors],dtype='u1')[rev.ravel()]
    assert len(pos)==len(rgb)==len(ids) and np.isfinite(pos).all()
    # Stable lighting per sheet of glass. Both triangles of a rectangular
    # pane, including a rotated one, have the same coordinate bounds.
    gl=(ids==glass)|(ids==curtain)
    key=0
    if gl.any():
        pos_gl=pos[gl].astype(np.float64)
        centre=(pos_gl.min(1)+pos_gl.max(1))*.5
        cells=np.floor(centre/np.array([2.83,2.83,3.47])+.24).astype(np.int64).astype(np.uint32)
        h=np.zeros(len(centre),dtype=np.uint32)
        for col in cells.T:h=(h^col)*np.uint32(0x5bd1e995)
        h=(h^(h>>16))*np.uint32(0x7feb352d)
        h=(h^(h>>15))*np.uint32(0x846ca68b)
        key=np.zeros(len(ids),dtype='u1')
        key[gl]=32+(h^(h>>16))%224
    return as_buffer(pos,rgb,ids,aux=key,smooth=m['name'].startswith(('苗圃_','行人_')))

def species(name):
    """Stable species channel shared by each nursery mesh and both leaf LODs."""
    if '_ginkgo_' in name: return 1
    if '_platanus_' in name: return 2  # local mesh key used for camphor
    if '_broad_' in name:
        return 4 if '_broad_1' in name or '_broad_5' in name else 3
    if '_willow_' in name: return 5
    if '_palm_' in name: return 6
    return 0

def resource_name(name):
    if '旗面' in name:return 9
    if name.startswith('行人_'):return 1
    if name.startswith('苗圃_'):return 2
    if name.startswith('小汽车'):return 3
    if name.startswith('共享单车_'):return 4
    if '路灯' in name:return 5
    if '水面' in name:return 6
    if name.startswith('远景'):return 7
    if name.startswith('枝梢'):return 8
    return 0

def build(src,out=OUT):
    out.mkdir(exist_ok=True,parents=True)
    with gzip.open(src,'rb') as f:data=json.load(f)
    n=0; inst=[]; names=[]; ranges=[]; mcounts=np.zeros(len(M),dtype=np.int64)
    with open(out/'v.bin','wb') as vf:
        def append(name,v,t,flag=None,attrs=None):
            nonlocal n
            if not len(v) or not len(t):return
            if flag is None:flag=resource_name(name)
            v.tofile(vf)
            mcounts[:]+=np.bincount(v['kind'][:,0],minlength=len(M))*len(t)
            names.append(name)
            loc=v['pos'].reshape(-1,3)
            mn,mx=loc.min(0),loc.max(0)
            cen=(mn+mx)/2;extent=(mx-mn)/2
            ranges.append((n,v.size,len(inst),len(t)))
            n+=v.size
            for i,(x,y,z,a,sx,sy,sz) in enumerate(t):
                ca,sa=math.cos(a),math.sin(a)
                cx,cy,cz=cen*(sx,sy,sz)
                wx,wy,wz=cx*ca-cy*sa+x,cy*ca+cx*sa+y,cz+z
                radius=float(np.linalg.norm(extent*(sx,sy,sz)))
                extra=[0.,0.,0.,0.] if attrs is None else list(attrs[i])
                if flag in (2,8):extra[3]=float(species(name))
                inst.append((x,y,z,flag,ca*sx,-sa*sy,sa*sx,ca*sy,
                             wx,wy,wz,radius,sz,ca,sa,i,*extra))
        import traffic
        for m in data["meshes"]:
            v=convert(m)
            name=m['name']
            ts=traffic.keep(name,m['t'])
            if name.endswith(('时针','分针')) and '南馆钟塔' in name:
                append(name,v,ts,13,[[1 if '南面' in name else 0,1 if '时针' in name else 0,0,0]]*len(ts))
            else:append(name,v,ts)
        traffic.build(append,data,out)
        import swifts
        swifts.build(append)
        import training
        training.build(append,out)
        extra=Path(__file__).with_name('extras.py')
        if extra.exists():
            from extras import decorate
            decorate(append,data)
        from lights import install
        install(data,append,out)
    inst=np.asarray(inst,dtype='<f4')
    ranges=np.asarray(ranges,dtype='<u4')
    inst.tofile(out/'i.bin');ranges.tofile(out/'d.bin')
    (out/'names.json').write_text(json.dumps(names,ensure_ascii=False))
    print('%s: %d vertices | %d objects | %.2fM triangles | %d groups'%(out,n,len(inst),mcounts.sum()/1e6,len(ranges)))
    print(' '.join(f'{key}={k}' for key,k in zip(M,mcounts) if k))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('src', type=Path, nargs='?',default=ROOT/'work/scene.gz')
    p.add_argument('--out',type=Path,default=OUT)
    a=p.parse_args()
    build(a.src,a.out)
