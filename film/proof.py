"""Independent decode and handoff checks for an already-finished chapter."""
from pathlib import Path
import argparse,json,hashlib
import av,numpy as np
from flight import CHAPTERS,ROOT,DURATION
from inspect_movie import inspect
DATA=ROOT/'work/movie'
def signature(path,early):
    with av.open(str(path)) as c:
        s=c.streams.video[0]
        s.thread_type='AUTO'
        s.thread_count=3
        if not early:c.seek(max(0,s.duration-400),stream=s,backward=True)
        rows=[]
        for f in c.decode(video=0):
            y=f.planes[0]
            arr=np.frombuffer(y,np.uint8).reshape(-1,y.line_size)[:s.height,:s.width]
            rows.append(arr[::8,::8].astype('i2'))
            if early and len(rows)>=10:break
        return np.stack(rows[:10] if early else rows[-10:])
def check(n,base):
    a=DATA/base
    unit=a/f'take-{n:02d}.mp4'
    done=a/f'qa-{n:02d}.json'
    starts=[t for t,_ in CHAPTERS]+[DURATION]
    duration=starts[n]-starts[n-1]
    print('Chapter',n,CHAPTERS[n-1],flush=True)
    if done.exists() and json.loads(done.read_text()).get('sha256')==hashlib.file_digest(unit.open('rb'),'sha256').hexdigest():
        rep=json.loads(done.read_text())
    else:rep=inspect(unit,60,duration,3840,2160,False)
    if n>1:
        stack=np.concatenate((signature(a/f'take-{n-1:02d}.mp4',False),signature(unit,True)))
        jumps=np.mean(np.abs(np.diff(stack,axis=0)),axis=(1,2))
        rep['join_ratio']=round(float(jumps[9]/np.median(jumps)),4)
        rep['join_exposure']=round(float(abs(stack[10].mean()-stack[9].mean())),4)
        assert .35<rep['join_ratio']<2.5 and rep['join_exposure']<9.,rep['join_ratio']
    rep['internal_outliers']=[round(t+starts[n-1],4) for t in rep['outliers'] if t>0]
    done.write_text(json.dumps(rep,ensure_ascii=False,indent=2)+'\n')
    print('Checked',rep['frames'],'frames. Frozen',len(rep['frozen_frames']), 'Join',rep.get('join_ratio'), 'Review',rep['internal_outliers'][:14],flush=True)
if __name__=='__main__':
    arg=argparse.ArgumentParser()
    arg.add_argument('chapters',nargs='+',type=int)
    arg.add_argument('--base',default='master01')
    p=arg.parse_args()
    for n in p.chapters:check(n,p.base)
