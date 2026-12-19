"""The round trip. Metres, +Y forward at bearing 0, pitch up, bank to the right.

One continuous C2 camera curve without cuts. The last waypoint is identical to
the first. Positions, orientation, velocity, acceleration and lens all join at
the loop seam. Time is in seconds; positions live in the Blender site frame.
"""
from pathlib import Path
import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
import math, sys, argparse

ROOT=Path(__file__).resolve().parents[1]
WD=ROOT/'work/film'
DURATION=180
CHAPTERS=[
    (0,'穿过南门'),(20,'三桥入春'),(40,'一场蓉城雨'),(60,'追风的操场'),
    (90,'银杏成行'),(110,'晚霞与钟声'),(130,'灯火初上'),(145,'雪落民大'),(160,'再回南门')]
# time,x,y,z, heading°, pitch°, bank°, vertical field of view°
KEYS=[
    (0,605,-331,43,0,-13,0,40),
    (1.8,605,-277,23,0,-9,0,40),
    (3.45,609.4,-229,12.7,-3,-3.8,3,46),
    (4.35,613.1,-205,8.1,-2,-1,2,53),
    (4.9,614.1,-190,7.5,-3,.1,-2,58),
    (6.15,614.3,-151,7.8,-6,.7,-5,56),
    (7.6,612.8,-116,9.9,-8,1,-3,53),
    (8.9,612.6,-91,13.7,-6,3,3,52),
    (10.2,612.4,-71,22.4,21,11,6,52),
    (11.3,612.7,-52,31,19,-2,-12,52),
    (12.35,606.3,-32,40,-33,-21,-24,53),
    (13.65,584,-21,50,-86,-24,-17,54),
    (15.7,520,-42,56,-120,-23,-13,51),
    (18,449,-106,48,-112,-17,6,51),
    (20,386,-131,37,-64,-17,19,48),
    (21.9,345,-124,34,-20,-17,11,47),
    (23.4,333,-104,23,0,-14,1,49),
    (24.9,332,-81,11,-2,-7,-4,52),
    (26.4,325,-62,5.0,-21,-1,-13,56),
    (27.8,312,-55.2,2.53,-54,3,-5,57),
    (29.4,305.5,-50.2,1.91,-69,7.2,8,54),
    (30.7,305.1,-39.4,2.58,-13,6,18,55),
    (32.4,311,-24.6,4.85,53,-2,9,57),
    (34.05,334,-17,6.5,44,-4,-7,58),
    (35.5,354,-11,8.3,-3,3,-14,51),
    (36.85,359,7,16.4,-19,1,0,51),
    (38.35,352,36,33.6,-1,-11,13,57),
    (40,357,77,41,37,-22,23,55),
    (41.6,388,105,30,75,-18,18,54),
    (43.35,443,110,19,104,-8,6,56),
    (45.35,520,104,16.2,115,-6,-4,54),
    (47.35,613,80,33,103,-16,-14,54),
    (48.7,681,60,48,65,-20,-22,55),
    (49.9,718,72,54,5,-24,-24,56),
    (50.9,724,104,50,-49,-22,-21,53),
    (52.2,694,122,42,-87,-15,-6,45),
    (53.9,638,122,28,-90,-14,1,46),
    (55.6,572,122,12,-90,-7,1,51),
    (56.6,538,122,5.94,-90,-3,0,56),
    (57.22,517,122,4.27,-90,0,0,59),
    (58.55,469,122,4.69,-91,.9,1,58),
    (60,420,122,5.5,-88,0,3,55),
    (62,345,122,6.9,-90,.2,0,53),
    (64,265,122,13.5,-89,-6,-2,51),
    (66,181,122,28,-99,-16,-9,50),
    (68,96,104,42,-129,-25,-14,49),
    (69.7,57,67,31,-157,-22,-7,51),
    (71.2,39,27,15,-176,-12,-2,54),
    (72.5,39,-8,7.2,180,-6,3,56),
    (73.8,38,-41,4.41,-163,-1,13,57),
    (75,22,-67,5.82,-112,-1,21,56),
    (76.25,-9,-73,8.4,-59,-3,22,57),
    (77.7,-34,-52,11,-9,-3,12,54),
    (79.3,-34,-5,16,6,-5,2,50),
    (81,-19,62,31,14,-12,6,49),
    (83.65,18,188,59,15,-22,1,47),
    (85.9,79,307,78,31,-20,5,47),
    (88.7,172,423,64,47,-26,14,52),
    (90.15,235,456,56,84,-25,20,51),
    (92,305,428,56,132,-21,12,47),
    (94.7,393,336,56,145,-24,2,46),
    (96.85,450,258,43,131,-23,-6,51),
    (99,530,202,68,128,-27,4,52),
    (101,611,139,83,155,-28,11,48),
    (103.2,675,43,69,-171,-28,15,47),
    (105.3,682,-61,43,-144,-19,20,48),
    (107.2,642,-111,22.2,-105,-11,16,53),
    (108.55,593,-117,10,-89,-6,2,54),
    (110.45,528,-117,5.64,-90,-1,0,55),
    (112.8,441,-117,4.8,-91,-.4,-2,56),
    (114.5,380,-117,6.9,-88,1,5,55),
    (116,329,-116.8,14.8,-63,-7,15,53),
    (117.85,288,-96,30,-24,-21,19,51),
    (119.9,282,-32,36,50,-20,24,51),
    (121.5,321,2,48,99,-21,14,48),
    (123.5,405,-1,53,106,-20,1,45),
    (125.3,495,-29,43,99,-14,-2,45),
    (126.96,574,-35,34.2,109,-11,4,47),
    (128.05,613,-26,34,159,-12,18,55),
    (129.4,655,-47,29.0,-107,-4,21,53),
    (130.85,667,-94,29.2,-47,-4.6,17,48),
    (132.2,638,-125,29.4,-19,-4,11,44),
    (133.55,585,-125,32,-32,-11,0,47),
    (134.92,534,-99,39,-57,-13,-6,48),
    (136.5,473,-56,49,-80,-22,-7,49),
    (138.6,390,-34,35,-109,-23,-16,48),
    (140.4,345,-57,16,-89,-9,11,52),
    (141.95,314,-66,6.12,-42,1,15,55),
    (143.3,294,-57,4.81,9,4,10,49),
    (144.8,297,-23,10.0,25,0,11,46),
    (146.15,314,8,14.1,49,-4,16,53),
    (147.3,343,21.5,9.62,84,-4,6,56),
    (148.7,389,22,5.22,90,-1,0,56),
    (150.5,447,22,4.23,90,2,-3,55),
    (152.45,507,22,4.49,89,1,1,56),
    (153.90,554,22,3.21,89,0,-2,58),
    (154.47,571,22.8,3.81,80,8.7,-8.4,59),
    (155.7,601,36,16,49,9,-18,56),
    (157.5,622,96,31,4,1,-16,53),
    (159,615,165,63,-27,-12,-11,53),
    (160.7,604,247,115,-63,-22,-9,52),
    (162.25,639,300,176,-95,-23,-6,52),
    (164.45,777,256,253,-107,-28,0,53),
    (166.95,892,39,316,-81,-31,7,53),
    (169.6,842,-214,309,-53,-28,9,52),
    (172.4,674,-393,209,-29,-22,6,49),
    (174.95,589,-450,121,-4,-19,1,46),
    (176.95,594,-429,86,3,-18,-3,43),
    (178.7,604,-375,61,0,-16,-1,41),
    (180,605,-331,43,0,-13,0,40)]
K=np.array(KEYS,dtype=float)
K[:,4]=np.rad2deg(np.unwrap(np.deg2rad(K[:,4])))
revolutions=round((K[-1,4]-K[0,4])/360)
K[:,4]-=K[:,0]*360*revolutions/DURATION
K[-1,1:]=K[0,1:]
spline=CubicSpline(K[:,0],K[:,1:],bc_type='periodic')
def poses(t):
    t=np.asarray(t)
    p=spline(t)
    p[...,3]+=t*360*revolutions/DURATION
    return p

def ramp(t,lo,hi):
    x=np.clip((t-lo)/(hi-lo),0.,1.)
    return x*x*x*(10-15*x+6*x*x)

def atmosphere(t):
    """Color and weather cues follow the score's four-bar phrases."""
    t=t%180
    wave=lambda a,b,c,d:ramp(t,a,b)-ramp(t,c,d)
    spring=wave(14,22,36,42)
    rain=wave(38.5,44.5,54.5,61.5)
    wet=wave(38.5,46,60,69)
    grey=wave(35.5,44,55.5,64)
    autumn=wave(84,94,119,135)
    amber=wave(101,114,134,140)
    dark=wave(129.25,135,142.5,149)
    snow=wave(142.5,149.5,157,164)
    grey=grey+.91*wave(143,149.5,157.5,166)
    # During the flight the sun passes from the southeast round to the west.
    # Full loops start and end with the same vector.
    late=ramp(t,42,55)-ramp(t,148,158)
    afternoon=ramp(t,96,112)-ramp(t,138,150)
    az=np.deg2rad(144+85*late+29*afternoon)
    sunset=wave(118,131,142,150)
    alt=np.deg2rad(47.9+3*late-39.2*afternoon-4*amber-5.9*sunset)
    sun=np.stack([np.sin(az)*np.cos(alt),np.cos(az)*np.cos(alt),np.sin(alt)],-1)
    strength=1.35-.95*grey-.20*rain-.24*snow-.22*amber-1.29*dark-.33*sunset
    strength=np.maximum(.03,strength)
    exposure=1.0+.03*grey+.034*amber*(1.-dark)+.345*dark+.105*rain
    cloud=.09+.8*grey-.03*amber
    haze=.92+.26*grey
    wind=1.+1.8*rain-.63*snow
    return np.column_stack([sun,strength,rain,snow,amber,dark,spring,autumn,grey,wet,exposure,cloud,haze,wind])

def samples(ts,jx=0.,jy=0.):
    ts=np.atleast_1d(ts)
    p=poses(ts)
    y,pit,b=np.deg2rad(p[:,3:6]).T
    co,si=np.cos(y),np.sin(y)
    front=np.column_stack([si*np.cos(pit),co*np.cos(pit),np.sin(pit)])
    east=np.column_stack([co,-si,np.zeros_like(si)])
    up0=np.cross(east,front)
    right=east*np.cos(b[:,None])-up0*np.sin(b[:,None])
    up=np.cross(right,front)
    fov=np.tan(np.deg2rad(p[:,6])*.5)
    time=ts%180
    return np.column_stack([p[:,:3],time,right,fov,up,ts*0+jx,front,ts*0+jy,atmosphere(ts)]).astype('<f4')

def emit(times,n=1,fps=60.,shutter=.5):
    """Stratify a short shutter in space and time; samples don't flicker between frames."""
    a=np.arange(n)
    # Best-candidate jitter from a low discrepancy lattice, decorrelated from shutter time.
    phi=(np.sqrt(5.)-1)/2
    order=np.random.default_rng(13).permutation(n)
    if n==1:
        x=y=np.zeros(1)
    else:
        x=(a+.5)/n-.5
        y=((a+.5)*phi+.183)%1
        y-=y.mean()
    t=np.asarray(times)[:,None]+shutter/fps*((order+.5)/n-.5)
    return samples(t.ravel(),np.tile(x,len(times)),np.tile(y,len(times)))

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--start',type=float,default=0)
    ap.add_argument('--end',type=float,default=180.)
    ap.add_argument('--fps',type=float,default=1)
    ap.add_argument('--samples',type=int,default=1)
    ap.add_argument('--shutter',type=float,default=0)
    ap.add_argument('--outfile',type=Path,default=WD/'flight.bin')
    ap.add_argument('--times',type=str,default=None)
    args=ap.parse_args()
    times=np.arange(args.start,args.end-1e-6,1./args.fps) if not args.times else np.array([float(x) for x in args.times.split(',')])
    emit(times,args.samples,args.fps,args.shutter).tofile(args.outfile)
    t=np.arange(0,DURATION,1/60);a=poses(t);d=np.gradient(a,1/60,axis=0)
    for label,x in [('speed (m/s)',np.linalg.norm(d[:,:3],axis=1)),('accel (m/s2)',np.linalg.norm(np.gradient(d[:,:3],1/60,axis=0),axis=1)),('pan (deg/s)',np.abs(d[:,3])),('pitch rate (deg/s)',np.abs(d[:,4])),('bank rate (deg/s)',np.abs(d[:,5])),('elevation',a[:,2])]:
        print('%21s  %.2f - %.2f, peak at %.2fs'%(label,x.min(),x.max(),t[x.argmax()]))
