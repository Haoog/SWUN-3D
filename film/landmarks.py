"""Rephotograph old and new meshes at identical physical poses for visual review."""
import argparse, math, subprocess, os
from pathlib import Path
import numpy as np
import flight
from flight import ROOT
# name, time of day, x, y, z, heading, pitch, vertical FOV. All poses in local metres.
STATIONS=[
    ('gate',6,601,-237,2.2,3.5,7.1,38),
    ('entry',6,603,-272,57,1,-22,39),
    ('square',7,598,-114,2,13,11,43),
    ('tower',9,596,-111,2.1,24.5,13.3,43),
    ('hall',6,612,-80,2,-89,8.5,41),
    ('qunyan',7,533.15,-80,2,89,12,72),
    ('huizhi',15,470,-129,2.15,0,8.7,40),
    ('court',14,476,-42,2,-90,7.3,51),
    ('courtair',15,460,-172,99,5,-34,38),
    ('lake',24,334,-109,28,-3,-14,43),
    ('stone',25,327.4,-45,3.05,-83.5,6.6,33),
    ('zhiyuan',24,331,-8,4,0,8.5,45),
    ('northlib',6,637,112,27,-107,-10.5,37),
    ('underpass',7,737,121,61,-90,-17,38),
    ('ginkgo',11,554,-117,3.2,-90,1,41),
    ('north',13,506,43,168,-16,-29,48),
    ('paifang',15,544,122,2.13,-90,8.4,33),
    ('gateaxis',15,554,111.6,4.1,-63,6.75,37),
    ('admin',12.7,537.12,123.65,2.93,-39.5,13.62,46),
    ('bozhi',14,582.7,137.28,6.88,-38,1.2,42),
    ('chunhui',14,632.0,254,2.2,-166,12,52),
    ('boshi',15,761,139,1.88,0,14,47),
    ('wuyun',15,738,-132,2.85,22,11,42),
    ('theatre',15,693,-1,19,38,-8,46),
    ('northeast',15,862.5,145.22,2.38,-117.75,4.55,46),
    ('entryeast',15,887,125,27,-86,-19,38),
    ('adminfront',14,506.5,205.8,2.04,-178,13.5,46),
    ('northcourt',14,607.0,252.5,2.28,42,10.5,49),
    ('silver',14,425,22.2,3.2,-90,1.5,40),
    ('dining',15,177,-117,3.4,-169,4,55),
    ('gym',15,30,-66,33,-141,-14,44),
    ('pool',15,98,-192,19,-52,-10,39),
    ('dorm',12,179,-105.14,2.27,58.5,11.7,49),
    ('northground',15,241,447,3.27,-89,2.3,44),
    ('pond',13,483,272,7.21,-149,-7.6,44),
    ('blocks',15,274,-112,70,-39,-23,36),
    ('field',18,47,43,10,-145,-8,51),
    ('dusk',132,678,-103,37,-54,-13,39),
    ('around',22,875,-814,808,-28,-40,42),
    ('autumn',110,553,-117,4.78,-90,-2.16,41),
    ('junction',11,670.2,-117,2.19,89,4.1,50),
    ('rain',51,539,122,2.35,-90,8.72,38),
    ('bocai',14,687.8,246.49,2.31,90,14.6,56),
    ('sixth',14,290.4,365,2.21,30,9.41,43),
    ('bridge',15,443.75,238.35,2.02,87,5,46),
    ('southstand',14,7.15,15.85,2.25,-103.5,5,44),
    ('northstand',13,191.2,425.52,3.26,-49.9,2.8,41),
    ('football',14,75.5,243.9,35,-30,-31,44),
    ('wind',15,58.46,440.43,2.18,33,15,65),
    ('windair',15,76,389,50,-6,-26,42),
    ('dining6',14,281.9,345.6,2.16,27.8,7.36,48),
    ('dining5',14,395.75,319.25,1.86,-41.933,4.605,43),
    ('bozhientry',14,569.75,139.98,2.57,-14.6,7.2,40),
    ('gymfront',14,-27.34,-86.85,3.6,-158,7.9,49),
    ('gymroof',14,15.9,-241.7,66,-17,-31,43),
    ('chunhuiair',14,538,300.8,57,118,-28.4,46),
    ('books',14,604,18.2,3.89,-92,1.34,40),
    ('island',24,335.4,53.8,5.4,-167,2.69,47),
    ('pavilion',14,481,252,2.015,-94.91,2.8,39),
    ('edge',14,483.22,226.3,3.71,-50.21,1.85,36),
    ('threshold',14,624,220.31,2.09,0,4.75,57),
    ('facelight',136,621,247,2.24,172,11,54),
    ('roomlight',141,195,-106.2,3.78,43.5,9.24,53),
    ('standlight',143,50,263.9,4.26,0,2.55,45),
    ('sixfront',14,288,340,7.5,15.1,-.76,50),
    ('pondcourt',14,456.2,200.7,2.71,-4.7,4.06,47),
    ('indoor',14,3.45,225,37,-66.4,-24,45),
    ('indoorentry',14,-17.4,251.05,2.13,-89,7,55),
    ('fivearcade',14,352.93,357.03,1.94,117.5,1.6,50),
    ('skyline',14,58,-184,39,46,-5.7,33),
]
def run():
    ap=argparse.ArgumentParser()
    ap.add_argument('name')
    ap.add_argument('--old',action='store_true')
    ap.add_argument('--width',type=int,default=1120)
    ap.add_argument('--spp',type=int,default=5)
    ap.add_argument('--only',nargs='+')
    ap.add_argument('--full',action='store_true')
    args=ap.parse_args()
    root=ROOT/'work/v2-frozen' if args.old else ROOT
    stations=[s for s in STATIONS if not args.only or s[0] in args.only]
    dst=ROOT/'work/v3'/args.name;dst.mkdir(parents=True,exist_ok=True)
    cams=np.array([(*s[2:-1],0,s[-1]) for s in stations],float)
    flight.poses=lambda _:np.repeat(cams,args.spp,axis=0)
    frames=flight.emit([s[1] for s in stations],args.spp,60,.0)
    assert len(frames)==len(stations)*args.spp
    frames.tofile(dst/'stations.bin')
    w=args.width;h=w*9//16
    env=os.environ.copy()
    if not args.full:env['PREVIEW']='1'
    else:env.pop('PREVIEW',None)
    with (dst/'frames.log').open('w') as log:
        with subprocess.Popen(['work/film/render','work/film',str(w),str(h),str(args.spp),dst/'stations.bin'],cwd=root,env=env,stdout=subprocess.PIPE,stderr=log) as p:
            cmd=[ROOT/'.tools/ffmpeg','-nostdin','-y','-loglevel','error','-f','rawvideo','-pixel_format','rgba','-video_size',f'{w}x{h}','-framerate','1','-i','pipe:0','-q:v','1','-pix_fmt','yuvj444p','-start_number','0',str(dst/'frame-%02d.jpg')]
            subprocess.run(cmd,stdin=p.stdout,check=True)
            assert p.wait()==0
    for i,s in enumerate(stations):
        (dst/f'frame-{i:02d}.jpg').replace(dst/f'{s[0]}.jpg')
    print(dst,len(stations),'stations')
if __name__=='__main__':run()
