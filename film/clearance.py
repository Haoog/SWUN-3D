from flight import *
import subprocess
import json
from scipy.signal import find_peaks
hz=120
t=np.arange(DURATION*hz)/hz
cam=samples(t)
assert len(cam)==21600
cam.tofile(WD/'clearance.bin')
assert np.max(np.abs(poses(0.)-poses(180.))[[0,1,2,4,5,6]])<1e-6
for name in ('eye','right','up','front'): assert np.isfinite(cam).all()
M=cam[:,[4,5,6,8,9,10,12,13,14]].reshape(-1,3,3)
assert np.max(np.abs(M@np.transpose(M,axes=(0,2,1))-np.eye(3)))<1e-5
assert np.max(np.abs(samples([0])[0,:3]-samples([180])[0,:3]))<1e-5
assert np.max(np.abs(samples([0])[0,4:]-samples([180])[0,4:]))<1e-5
print('Length %.1f m'%np.linalg.norm(np.diff(cam[:,:3],axis=0),axis=1).sum())
names=json.loads((WD/'names.json').read_text())
exe=WD/'clearance'
source=ROOT/'film/clearance.cpp'
if not exe.exists() or source.stat().st_mtime>exe.stat().st_mtime:
    subprocess.run(['xcrun','clang++','-std=c++17','-O3',str(source),'-o',str(exe)],check=True)
with open(WD/'clearance.txt','w') as out:
    subprocess.run([exe,WD,WD/'clearance.bin'],check=True,stdout=out)
table=np.loadtxt(WD/'clearance.txt')
indices,_=find_peaks(-table[:,1],distance=hz*.46)
for i in indices:
    d,gi,ob,tri=table[i,1:]
    if d>6:continue
    print('%7.3fs  %5.2fm  %-28s  %d'%(t[i],d,names[int(gi)],ob))
print('Samples %d, closest %.3fm at %.3fs, < 1 m = %d'%(len(t),min(table[:,1]),np.argmin(table[:,1])/hz,np.sum(table[:,1]<1)))
if table[:,1].min()<1.0:sys.exit(1)
