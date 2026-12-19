"""沿路看民大. Eighteen short architectural tracking shots, programmed in metres.

Each cut has an independent camera dolly and a slowly moving point of interest.
The whole exposure is clipped to the shot, including the first frame after
a cut. This prevents ghosting from a previous location at exact edit points.
"""
from pathlib import Path
import argparse, json, subprocess
import numpy as np
import flight
from flight import ROOT, WD

# place, world clock at cut, dolly in/out, focus in/out, vertical lens angle
SHOTS = [
    ('南大门',2,(592,-243,4.8),(603,-234,2.88),(604,-181,7.9),(605,-182,8.7),37),
    ('腾飞广场',6,(592.8,-108.2,3.52),(598.7,-103.2,4.1),(602.9,-56.7,14.9),(604.6,-55,16.3),49),
    ('慧智楼',11,(469.3,-130.3,2.72),(471.9,-119.7,3.75),(470.1,-71,9.1),(470,-70,9.7),42),
    ('教学内院',16,(485,-42.6,3.56),(471,-42.6,2.39),(448,-42,6.91),(440,-42,6.39),52),
    ('智远楼',21,(316,-11,5.09),(329,-7,4.62),(327,51,11.2),(331,51,11.2),40),
    ('梦云湖',26,(352,-96,14.2),(340,-88,18.1),(331,-35,5),(330,-31,4.8),43),
    ('图书馆北馆',32,(628,98,22.4),(620,110,17.5),(544,75,12.4),(541,71,11.7),34),
    ('石榴籽广场',60,(551,121.3,2.48),(539,122,2.15),(517,122,5.65),(517,122,5.97),34.6),
    ('春晖广场',65,(601,250,3.17),(614.1,251,2.25),(618.4,273,8.12),(623,273,7.9),51),
    ('博知堂',70,(579.7,139.6,3.75),(565.92,140.24,2.34),(562.4,163.7,5.47),(560.5,162.4,5.74),40),
    ('映月潭',76,(487.74,252.62,2.36),(476.2,251.58,2.20),(460.1,250.2,2.24),(460.1,250.2,2.36),41.2),
    ('南区宿舍',71,(173.3,-106.4,2.33),(184.05,-104.8,2.8),(200,-87,6.66),(207,-87,7.22),45.5),
    ('学生生活广场',77,(272.8,348.2,5.6),(287,340.1,3.31),(294.2,371,6.02),(294,371,6.83),50.5),
    ('南区田径场',76,(8.52,21.1,4.5),(2.48,5.22,2.21),(-57,2,4.73),(-54,-1,5.22),42.1),
    ('北区运动场',82,(76.1,243.4,37),(59.3,256,28),(43,309,2),(43,315,3.2),49.8),
    ('金杏大道',108.6,(552,-117,4.32),(527,-117,3.92),(475,-117,3.62),(465,-117,4.92),43),
    ('暮色钟塔',126.57,(656,-136,35),(633,-129,36.1),(611,-50,15.5),(609,-49,15.3),33),
    ('湖心灯火',136,(352.3,-83,13.65),(346.1,-97.3,23.8),(333,-38,5.85),(331,-22,6.6),45),
]
DURATION = len(SHOTS)*5
CHAPTERS = [(5*i,shot[0]) for i,shot in enumerate(SHOTS)]
BASE=ROOT/'work'/'walk'
DATA = np.asarray([(world,*a,*b,*c,*d,fov) for _,world,a,b,c,d,fov in SHOTS],float)

def frame(t):
    time=np.clip(np.asarray(t),0,DURATION-1.e-7)
    ix=np.floor(time/5).astype(int)
    shot=DATA[ix]; u=(time-5*ix)/5.
    # A constant-speed dolly with a gentle deceleration and no artificial banking.
    ease=(.81*u+.19*u*u*(3-2*u))[:,None]
    eye=shot[:,1:4]*(1-ease)+shot[:,4:7]*ease
    target=shot[:,7:10]*(1-ease)+shot[:,10:13]*ease
    front=target-eye
    front/=np.linalg.norm(front,axis=1,keepdims=True)
    right=np.column_stack((front[:,1],-front[:,0],np.zeros_like(time)))
    right/=np.linalg.norm(right,axis=1,keepdims=True)
    up=np.cross(right,front)
    fov=np.tan(np.deg2rad(shot[:,13])*.5)
    return eye,front,right,up,fov,shot[:,0]+5*u

def emit(times,n=1,fps=60.,shutter=.45):
    times=np.asarray(times)
    a=np.arange(n); order=np.random.default_rng(89).permutation(n)
    x=(a+.5)/n-.5
    y=((a+.5)*(np.sqrt(5)-1)*.5+.183)%1
    y-=y.mean()
    cuts=np.floor(times/5)*5
    t=times[:,None]+shutter/fps*((order+.5)/n-.5)
    t=np.clip(t,cuts[:,None],cuts[:,None]+4.999999).ravel()
    eye,front,right,up,fov,seconds=frame(t)
    return np.column_stack([eye,seconds,right,fov,up,np.tile(x,len(times)),front,
      np.tile(y,len(times)),flight.atmosphere(seconds)]).astype('<f4')

def check():
    BASE.mkdir(exist_ok=True,parents=True)
    times=np.arange(0,DURATION,1/120.)
    frames=emit(times)
    axes=frames[:,[4,5,6,8,9,10,12,13,14]].reshape(-1,3,3)
    assert np.max(np.abs(axes@axes.transpose(0,2,1)-np.eye(3)))<1.e-5
    assert frames.shape==(DURATION*120,32) and np.isfinite(frames).all()
    frames.tofile(BASE/'poses.bin')
    # Test the exact exposure boundary at every cut.
    at=emit(np.arange(0,DURATION,5),16)
    assert np.allclose(at[::16,:3], DATA[:,1:4],atol=.013)
    assert np.max(np.ptp(at[:,:3].reshape((-1,16,3)),axis=1))<.027
    with (BASE/'clearance.txt').open('w') as out:
        subprocess.run([WD/'clearance',WD,BASE/'poses.bin'],check=True,stdout=out)
    records=np.loadtxt(BASE/'clearance.txt')
    labels=json.loads((WD/'names.json').read_text())
    for j,(_,title) in enumerate(CHAPTERS):
        part=records[j*600:(j+1)*600]
        i,near,group,_,_=part[np.argmin(part[:,1])]
        print('%02d %s %5.2fm at %.3fs %s'%(j+1,title,near,i/120,labels[int(group)] if group>=0 else ''))
    code=(ROOT/'film'/'checkmotion.cpp').read_text().replace('work/film/clearance.bin','work/walk/poses.bin')
    (BASE/'blocking.cpp').write_text(code)
    subprocess.run(['xcrun','clang++','-std=c++17','-O3','-I','film',BASE/'blocking.cpp','-o',BASE/'blocking'],check=True)
    status=subprocess.run([BASE/'blocking'],capture_output=True,check=False)
    checked=status.stdout.decode()
    (BASE/'actors.log').write_text(checked)
    print(checked.strip(),flush=True)
    status.check_returncode()
    assert 'candidates 0' in checked and ' 0 possible pairwise overlaps' in checked
    assert records[:,1].min()>1.0

def proof(n):
    BASE.mkdir(exist_ok=True,parents=True)
    times=np.array([i*5+x for i in range(len(SHOTS)) for x in (.15,2.5,4.85)])
    emit(times,n).tofile(BASE/'probe.bin')

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--proof',type=int)
    args=ap.parse_args()
    if args.proof: proof(args.proof)
    else: check()
