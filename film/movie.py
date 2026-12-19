"""Offline cinema pipeline.  Only completed, validated parts are reused.
All times are integral video frames. Neither the original meshes nor the music
are modified. Steps can be run separately to change sound without re-rendering.
"""
import argparse, subprocess, time, os, hashlib, json
from pathlib import Path
import numpy as np, av
import flight
from flight import ROOT,WD,DURATION,CHAPTERS
FF=ROOT/'.tools/ffmpeg'
D=ROOT/'work/movie'
# This is the output gamut and range of the RGBA -> H.264 transfer.
COLOR=['-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709','-color_range','tv']
def checkvideo(f,frames,w,h,fps):
    with av.open(str(f)) as container:
        s=container.streams.video[0]
        assert (s.width,s.height,s.frames,s.average_rate)==(w,h,frames,fps), (f,s.width,s.height,s.frames,s.average_rate)
        assert s.duration*s.time_base==frames/s.average_rate, (s.duration,s.time_base,frames)
        assert s.codec_context.pix_fmt=='yuv420p'
def stream(code,ffm,env):
    with subprocess.Popen(code,env=env,stdout=subprocess.PIPE) as src:
        try:
            dst=subprocess.Popen(ffm,stdin=src.stdout)
            src.stdout.close()
            rc=dst.wait()
            if rc!=0:raise RuntimeError(f'encoder exited with {rc}')
            rc=src.wait()
            if rc!=0:raise RuntimeError(f'renderer exited with {rc}')
        except BaseException:
            src.kill()
            raise
def digest(paths):
    h=hashlib.sha256()
    for p in sorted(paths):
        h.update(p.name.encode('utf8'))
        with p.open('rb') as f:
            while chunk:=f.read(1<<20):h.update(chunk)
    return h.hexdigest()
def run(argv):subprocess.run([str(a) for a in argv],check=True,stdin=subprocess.DEVNULL)
def ff():return [FF,'-nostdin','-hide_banner','-loglevel','error','-y']
def ffchapters(output,duration,chapters):
    lines=[';FFMETADATA1','title=循光归来 · 西南民族大学航空港校区','artist=漫游民大','comment=三维校园漫游 / 成都 · 双流']
    if chapters and chapters[0][1]=='南大门':
        lines[1]='title=沿路看民大 · 航空港校区'
    elif duration==90:
        lines[1]='title=循光归来 · 竖屏随行版'
    for (start,title),end in zip(chapters,[t for t,_ in chapters[1:]]+[duration]):
        lines+=['[CHAPTER]','TIMEBASE=1/1000',f'START={round(start*1000)}',f'END={round(end*1000)}','title='+title]
    output.write_text('\n'.join(lines)+'\n',encoding='utf8')
def mux(parts,out,sound,rate,width,height,duration,chapters,dir_):
    lst=dir_/'concat.txt';lst.write_text(''.join("file '"+p.name+"'\n" for p in parts))
    meta=dir_/'chaps.txt';ffchapters(meta,duration,chapters)
    tmp=dir_/'assembling.mp4'
    run(ff()+['-f','concat','-safe','1','-i',lst,'-i',sound,'-f','ffmetadata','-i',meta,
              '-map','0:v:0','-map','1:a:0','-map_metadata','2','-map_chapters','2',
              '-c:v','copy','-tag:v','avc1','-bsf:v','h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0',*COLOR,'-c:a','aac','-b:a','320k','-ar','48000','-ac','2',
              '-movflags','+faststart','-video_track_timescale',rate*1000,'-t',str(duration),tmp])
    checkvideo(tmp,duration*rate,width,height,rate)
    with av.open(str(tmp)) as c:
        a=c.streams.audio[0];secs=float(a.duration*a.time_base)
        assert abs(secs-duration)<.00001,(a.duration,a.time_base)
    out.parent.mkdir(exist_ok=True,parents=True)
    os.replace(tmp,out)
    print(f'Assembled {out} ({out.stat().st_size/1e6:.2f} MB)',flush=True)
def main():
    os.chdir(ROOT)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name',help='Subdirectory of work/movie. Use a fresh name for new shots.')
    camera=parser.add_mutually_exclusive_group()
    camera.add_argument('--portrait',action='store_true',help='Render the independent vertical 90-second camera.')
    camera.add_argument('--walk',action='store_true',help='Render the 18 architectural tracking shots with their dedicated score.')
    parser.add_argument('--width',type=int)
    parser.add_argument('--height',type=int)
    parser.add_argument('--fps',type=int,default=60)
    parser.add_argument('--samples',type=int,default=20)
    parser.add_argument('--shutter',type=float,default=.47)
    parser.add_argument('--crf',type=float,default=15.5)
    parser.add_argument('--threads',type=int,default=5)
    parser.add_argument('--preset',default='medium')
    parser.add_argument('--preview',action='store_true')
    parser.add_argument('--output',type=Path)
    parser.add_argument('--sound',type=Path)
    parser.add_argument('--part',type=int,action='append',help='Render only these chapter numbers (1-based).')
    parser.add_argument('--assemble',action='store_true',help='Only assemble completed parts with sound.')
    parser.add_argument('--single',action='store_true',help='Use a single uninterrupted stream (fast preview).')
    opts=parser.parse_args()
    base=D/opts.name;base.mkdir(exist_ok=True,parents=True)
    track=flight
    if opts.portrait:
        import portrait
        track=portrait
    if opts.walk:
        import walk
        track=walk
    width=opts.width or (1080 if opts.portrait else 2560 if opts.walk else 3840)
    height=opts.height or (width*16//9 if opts.portrait else width*9//16)
    sound=opts.sound or ROOT/('work/short-score/mix.wav' if opts.portrait else 'work/score/mix.wav')
    if opts.walk:sound=opts.sound or ROOT/'work/v3/score/mix.wav'
    rate,ns=opts.fps,opts.samples
    assert width%2==0 and height%2==0 and width>108 and height>108 and ns>=1
    duration,chapters=track.DURATION,track.CHAPTERS
    cam=lambda ts:track.emit(ts,ns,rate,opts.shutter)
    starts=[0,duration] if opts.single else [t for t,_ in chapters]+[duration]
    if any(t*rate!=round(t*rate) for t in starts):
        raise ValueError('Each chapter boundary must land on a whole video frame')
    if not opts.assemble:
        src=ROOT/'film'
        inputs=[WD/x for x in ['i.bin','d.bin','v.bin','lights.bin','render']]+list(src.glob('*.metal'))+[src/'shared.h']+list((ROOT/'work/skies').glob('*.hdr'))
        identity=dict(assets=digest(inputs),renderer=hashlib.sha256((src/'flight.py').read_bytes()).hexdigest(),width=width,height=height,rate=rate,samples=ns,preset=opts.preset,crf=opts.crf,shutter=opts.shutter,preview=opts.preview,starts=starts,shadow=os.getenv('SHADOW'),canopy=os.getenv('CANOPY'))
        if opts.portrait:
            identity['portrait']=hashlib.sha256((src/'portrait.py').read_bytes()).hexdigest()
        if opts.walk:
            identity['walk']=hashlib.sha256((src/'walk.py').read_bytes()).hexdigest()
        cfg=base/'parameters.json'
        if cfg.exists():
            if json.loads(cfg.read_text())!=identity:raise SystemExit(f'{cfg} differs. Keep old takes separate by choosing a different name.')
        else:cfg.write_text(json.dumps(identity,indent=2)+'\n')
    segments=[];started=time.monotonic()
    for i,(start,end) in enumerate(zip(starts,starts[1:]),1):
        path=base/f'take-{i:02d}.mp4';segments.append(path)
        count=round((end-start)*rate)
        if opts.part and i not in opts.part:continue
        if path.exists():
            checkvideo(path,count,width,height,rate)
            print('Reusing',path.name,flush=True);continue
        if opts.assemble:raise FileNotFoundError(path)
        tmp=path.with_name(path.stem+'-partial.mp4')
        motion=base/f'motion-{i:02d}.bin'
        n=np.arange(round(start*rate),round(end*rate))/float(rate)
        data=cam(n)
        assert data.shape==(ns*count,32) and np.isfinite(data).all()
        data.tofile(motion)
        inp=[WD/'render',str(WD),str(width),str(height),str(ns),motion]
        enc=ff()+['-f','rawvideo','-pixel_format','rgba','-framerate',str(rate),'-video_size',f'{width}x{height}','-i','pipe:0',
             '-an','-vf','scale=out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd+full_chroma_inp,format=yuv420p,setparams=colorspace=bt709:color_trc=bt709:color_primaries=bt709:range=tv',
             '-fps_mode','passthrough','-c:v','libx264','-threads',str(opts.threads),'-pix_fmt','yuv420p',
             '-crf',str(opts.crf),'-preset',opts.preset,'-profile:v','high','-g',str(rate*2),
             '-x264-params','colorprim=bt709:transfer=bt709:colormatrix=bt709:aq-mode=3:aq-strength=0.86:deblock=-1,-1:keyint='+str(rate*2),
             '-tag:v','avc1','-video_track_timescale',str(rate*1000),*COLOR,tmp]
        print(f'Take {i}  {start}–{end} s · {count} frames  {width} x {height} @ {rate} · {ns} samples',flush=True)
        stream(inp,enc,dict(os.environ,PREVIEW=str(int(opts.preview))))
        checkvideo(tmp,count,width,height,rate)
        os.replace(tmp,path)
        print(f'{path.name}  {path.stat().st_size/1e6:.2f} MB · elapsed {time.monotonic()-started:.1f} s',flush=True)
    if not opts.part:
        mux(segments,opts.output or base/'campus.mp4',sound,rate,width,height,duration,chapters,base)
if __name__=='__main__':main()
