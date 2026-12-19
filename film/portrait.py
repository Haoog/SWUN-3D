"""A separately composed vertical 90 s lap. No image-space crop of the master.

Local +X follows the avenue, Z points up. Lens angles are vertical, hence
an 82-degree entry shot has about 52 degrees of horizontal coverage at 9:16.
The last entry is a construction point; the media timeline is half open.
"""
from pathlib import Path
import json,os,sys,math,subprocess,argparse
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.signal import find_peaks
import flight
from flight import ROOT,WD

DURATION=90
BASE=ROOT/'work/portrait'
CHAPTERS=[(0,'进入校园'),(10,'转过钟塔'),(15,'梦云湖的春天'),(25,'民大路的雨'),
    (35,'追风南场'),(45,'飞过北区'),(50,'银杏满街'),(60,'日落'),(65,'入夜'),(72.5,'初雪'),(80,'晴空')]
# second, easting, northing, elevation, heading, pitch, bank, VFOV
KEYS=[
(0,605,-320,36,0,-10,0,57),
(1.8,605,-269,22,.1,-8,0,64),
(3,607.7,-237,13.25,-3,-3.4,1,69),
(3.86,611.9,-214.5,9.26,-11.5,.1,3,82),
(4.8,614.05,-190,7.44,-1.8,1.9,-2,85),
(6.3,613.7,-140,7.73,-10,3.3,-4,77),
(7.1,612.65,-112,10.35,-13,4.5,-3,75),
(8.23,612.5,-77,18.2,20,11,6,73),
(9.36,612.8,-54,30.35,56,-1,-9,78),
(10.42,607,-40,41,-15,-23,-24,78),
(11.55,565,-48,60,-91,-17,-24,76),
(13.05,451,-105,61,-76,-21,6,77),
(14.43,358,-119,39,-33,-19,17,74),
(15.22,335,-108,26,-4,-18,8,73),
(16.02,330,-88,14,0,-11,.5,76),
(17.11,328,-65,6,-19,-6,-11,83),
(18.35,313,-56,3.09,-52,1.8,-6,84),
(19.7,305.6,-50,2.01,-69,7,9,79),
(20.72,305.2,-38.3,2.8,-8,6,23,85),
(21.8,310,-23,4.96,58,0,7,81),
(23,344,-15,6.4,31,-2,-12,80),
(24.03,357,10,18,-17,2,-8,75),
(25.06,359,56,41,20,-18,16,83),
(26.35,377,99,34,56,-21,13,81),
(27.45,402,119.6,17.2,80,-12,6,77),
(28.52,436,122.15,7.9,90,-5,1,71),
(29.62,477,122,4.92,90,-1,0,74),
(30.74,517,122,4.16,90,-1,0,84),
(31.62,551,122,8.8,80,6,-10,78),
(32.86,575,145,36,2,-18,-22,84),
(34.03,519,182,63,-78,-22,-12,83),
(35.4,348,166,80,-105,-21,3,73),
(36.5,180,116,62,-111,-21,-6,74),
(37.55,72,66,31,-143,-20,-13,74),
(38.35,42,28,12,-178,-11,-9,79),
(39.2,38,-7,6,-180,-6,1,76),
(40.48,38,-44,4.05,-158,-2,16,83),
(41.6,22,-68,4.9,-106,-2,21,83),
(42.8,-14,-71,7.92,-47,-4,20,85),
(44,-36,-38,11,2,-9,8,74),
(45.33,-33,40,27,14,-18,-5,74),
(47.03,48,196,72,34,-24,5,70),
(48.4,181,282,106,62,-31,8,73),
(49.95,362,296,109,107,-25,12,70),
(51.5,563,233,107,136,-28,18,73),
(53.1,669,85,77,178,-26,15,75),
(54.5,666,-54,42,214,-21,21,75),
(55.58,609,-112,16,252,-11,12,80),
(56.3,559,-117,7.62,269,-5,2,78),
(57.1,497,-117,5.32,270,-1,0,75),
(58.15,423,-117,5.73,270,-1,0,73),
(59.14,346,-117,15,294,-12,13,80),
(60.18,299,-77,36,374,-22,21,76),
(61.02,351,-23,53,439,-22,15,74),
(62.08,508,-14,50,465,-12,4,72),
(62.92,598.5,-22.5,38.3,502,-10,12,76),
(63.52,624.7,-23,34,548,-8,16,79),
(64.18,649.3,-39,30,602,-4,17,81),
(64.68,654.8,-59,28.76,640,-2,16,78),
(65.41,650,-98.5,28,687,-6,10,71),
(66.09,623,-122,31.2,714,-10,5,67),
(66.74,584,-121,35,690,-16,-3,70),
(67.5,536,-98,43,303,-17,-5,71),
(68.6,438,-54,42,269,-19,-9,72),
(69.8,343,-55,21,267,-20,6,79),
(70.82,307,-61,6.33,325,0,14,83),
(71.68,295,-40,5.8,383,3,6,74),
(72.55,319,-3,15,407,-5,16,75),
(73.5,350,21.55,10,444,-3,8,79),
(74.55,401,22,4.9,451,-1,.5,74),
(76,491,22,4.34,450,1,-1,77),
(77.19,554,22,3.07,449,0,-2,78),
(77.58,573,23.72,4.08,432,9,-9,78),
(78.62,606,43,21,388,-2,-18,77),
(79.96,624,120,55,354,-23,-11,78),
(81.08,700,182,146,282,-34,-6,76),
(82.35,800,91,234,257,-32,4,73),
(83.9,816,-115,245,302,-33,10,75),
(85.59,713,-334,148,331,-24,4,74),
(87.05,617,-399,76,356,-18,-2,66),
(88.45,603,-365,53,361,-14,-1,60),
(90,605,-320,36,360,-10,0,57),
]
# Synchronise the close portraits to the performers, light and weather. Leave
# acceleration to clear, high-altitude stretches. This is a second simulation.
CUES=[
 (0,0),(4.8,4.9),(8.25,9.05),(9.55,11),(12.5,17.2),(15.22,23.4),
 (17.1,26.34),(19.85,29.42),(21.8,32.4),(24.02,36.85),(25.1,39.45),
 (27.45,48.73),(29.6,55.65),(30.74,57.22),(32.2,59.4),(34.03,62),
 (37.55,69.64),(39.2,72.1),(41.6,75.12),(44,78.14),(45.33,81.5),
 (48.4,90.3),(50,95.16),(53.1,102.2),(55.58,108.25),
 (58.15,113.5),(60.25,118.8),(62.37,124.1),(63.31,126.52),(64.55,129.4),
 (65.64,131.6),(67.5,135.3),(69.8,140.55),(71.68,144.12),(73.5,147.49),
 (76.,152.24),(77.23,154.),(79.96,159.),(82.3,165.6),(83.72,168.1),
 (85.59,173.2),(87.05,176.5),(88.45,178.45),(90,180)
]

def make_spline(keys):
    k=np.array(keys,dtype='d')
    k[:,4]=np.rad2deg(np.unwrap(np.deg2rad(k[:,4])))
    turns=round((k[-1,4]-k[0,4])/360.)
    k[:,4]-=k[:,0]*(360*turns/DURATION)
    k[-1,1:]=k[0,1:]
    return CubicSpline(k[:,0],k[:,1:],bc_type='periodic'),turns

path,turns=make_spline(KEYS)
cue=np.array(CUES,dtype='d')
warp=CubicSpline(cue[:,0],cue[:,1]-2*cue[:,0],bc_type='periodic')
def room_time(t):return warp(t)+2*np.asarray(t)

def poses(t):
    p=path(t)
    p[...,3]+=np.asarray(t)*(turns*360./DURATION)
    return p

def samples(ts,jx=0.,jy=0.):
    ts=np.atleast_1d(ts)
    p=poses(ts)
    yaw,pitch,roll=np.deg2rad(p[:,3:6]).T
    co,si=np.cos(yaw),np.sin(yaw)
    front=np.column_stack([si*np.cos(pitch),co*np.cos(pitch),np.sin(pitch)])
    east=np.column_stack([co,-si,np.zeros_like(si)])
    up0=np.cross(east,front)
    right=east*np.cos(roll[:,None])-up0*np.sin(roll[:,None])
    up=np.cross(right,front)
    fov=np.tan(np.deg2rad(p[:,6])*.5)
    seconds=room_time(ts)%180.
    return np.column_stack([p[:,:3],seconds,right,fov,up,ts*0+jx,front,ts*0+jy,flight.atmosphere(seconds)]).astype('<f4')

def emit(times,n=1,fps=60.,shutter=.43):
    a=np.arange(n); phi=(np.sqrt(5.)-1)/2
    order=np.random.default_rng(13).permutation(n)
    if n==1:x=y=np.zeros(1)
    else:
        x=(a+.5)/n-.5
        y=((a+.5)*phi+.183)%1
        y-=y.mean()
    t=np.asarray(times)[:,None]+shutter/fps*((order+.5)/n-.5)
    return samples(t.ravel(),np.tile(x,len(times)),np.tile(y,len(times)))

def checks(hz=120):
    t=np.arange(DURATION*hz)/hz
    data=samples(t)
    v=path(t,1)
    v[:,3]+=turns*360./DURATION
    speed=np.linalg.norm(v[:,:3],axis=1)
    accel=np.linalg.norm(path(t,2)[:,:3],axis=1)
    pan=np.abs(v[:,3])
    pk=find_peaks(pan,distance=hz*.38,height=61)[0]
    for name,q in [('speed',speed),('accel',accel),('pan',pan),('pitch rate',abs(v[:,4])),('bank rate',abs(v[:,5])),('elevation',data[:,2]),('tempo',warp(t,1)+2)]:
        print('%12s %6.2f at %5.2f – %6.2f at %5.2f' %(name,min(q),t[np.argmin(q)],max(q),t[np.argmax(q)]))
    print('Length %.2fm'%(speed.sum()/hz))
    print('Pan peaks',[(round(float(t[i]),2),round(float(pan[i]),1)) for i in pk])
    assert np.isfinite(data).all()
    mat=data[:,[4,5,6,8,9,10,12,13,14]].reshape(-1,3,3)
    assert np.max(np.abs(mat@np.transpose(mat,axes=(0,2,1))-np.eye(3)))<1e-5
    assert np.max(np.abs(samples([0])-samples([DURATION])))<1e-4
    for k in (0,1,2):assert np.max(np.abs(path(0,k)-path(DURATION,k)))<1e-4
    assert (2+warp(t,1)).min()>.22
    BASE.mkdir(parents=True,exist_ok=True)
    data.tofile(BASE/'poses.bin')
    with (BASE/'clearance.txt').open('w') as out:subprocess.run([WD/'clearance',WD,BASE/'poses.bin'],check=True,stdout=out)
    gaps=np.loadtxt(BASE/'clearance.txt')
    idx=find_peaks(-gaps[:,1],distance=hz*.18)[0]
    names=json.loads((WD/'names.json').read_text())
    for i in idx:
        d,gi,ob,tri=gaps[i,1:]
        if d<3.0:print('%7.3fs  %6.2fm  %s'%(t[i],d,names[int(gi)]))
    print('Closest %.3f m at %.3f, <1m count %d'%(gaps[:,1].min(),t[np.argmin(gaps[:,1])],(gaps[:,1]<1).sum()))
    return gaps[:,1].min()>=1.

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--times')
    ap.add_argument('--spp',type=int,default=2)
    ap.add_argument('--shutter',type=float,default=.43)
    ap.add_argument('--outfile',type=Path,default=BASE/'probe.bin')
    args=ap.parse_args()
    if args.times:
        if ':' in args.times:
            t=np.arange(*[float(x) for x in args.times.split(':')])
        else:t=np.array([float(x) for x in args.times.split(',')])
        emit(t,args.spp,60,args.shutter).tofile(args.outfile)
    elif not checks():sys.exit(2)
