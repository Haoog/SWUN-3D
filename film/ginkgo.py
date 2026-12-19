"""Re-render the autumn exposure change only, reusing whole closed GOPs.

The pixel shader's effect is identically zero outside 110.01–116.30 seconds
on the world clock. The vertical edit runs on a distinct camera and clock.
The regular movie.py command produces the adjusted scene for full rebuilds.
"""
from pathlib import Path
import sys,os,subprocess,hashlib,math
import numpy as np
import av
import movie,flight,portrait
from flight import ROOT
from movie import D,checkvideo
tracks=dict(wide=('master01',flight,6,0,442,3840,2160,.43),
            tall=('portrait01',portrait,7,240,573,1080,1920,.41))

def process(key):
    orig,cut,n,a,b,w,h,shutter=tracks[key]
    name='autumn-'+key
    dst=D/name
    dst.mkdir(exist_ok=True,parents=True)
    source=D/orig
    cfg=__import__('json').loads((source/'parameters.json').read_text())
    assert cfg['width']==w and cfg['height']==h and cfg['rate']==60 and cfg['samples']==24
    assert cfg['shutter']==shutter and not cfg['preview']
    track=source/f'take-{n:02d}.mp4'
    frames=round(60*(cfg['starts'][n]-cfg['starts'][n-1]))
    start=round(cfg['starts'][n-1]*60)
    assert 0<=a<b<frames
    time=np.arange(cut.DURATION*60)/60.
    sec=portrait.room_time(time) if cut==portrait else time
    affected=np.flatnonzero((sec>110.00)&(sec<116.31))
    assert affected.min()>=start+a and affected.max()<start+b
    # Frame indices in the source timeline so jitter, shutter, weather,
    # animation and sky lighting are identical to the long render.
    params=[name,'--part','2','--samples','24','--shutter',str(shutter),'--threads','4' if cut==portrait else '5']
    if cut==portrait:params.append('--portrait')
    saved=cut.CHAPTERS
    try:
        cut.CHAPTERS=[(0,'pre'),((start+a)/60,'leaves'),((start+b)/60,'post')]
        sys.argv=['movie.py']+params
        movie.main()
    finally:
        cut.CHAPTERS=saved
    updated=dst/'take-02.mp4'
    checkvideo(updated,b-a,w,h,60)
    # Verify the positions of the new samples before using the result.
    original_motion=np.fromfile(source/f'motion-{n:02d}.bin',dtype='<f4').reshape(frames,24,32)
    rendered=np.fromfile(dst/'motion-02.bin',dtype='<f4').reshape(b-a,24,32)
    assert np.array_equal(original_motion[a:b],rendered)
    patch=dst/'whole.mp4'
    def packets(c,v):
        return [p for p in c.demux(v) if p.size]
    with av.open(str(track)) as c, av.open(str(updated)) as u, av.open(str(patch),'w') as out:
        vs=c.streams.video[0];us=u.streams.video[0]
        assert vs.codec_context.extradata==us.codec_context.extradata
        assert vs.time_base==us.time_base and int(1/vs.time_base)==60000
        s=out.add_stream_from_template(vs)
        pieces=packets(c,vs)
        new=packets(u,us)
        assert len(pieces)==frames and len(new)==b-a
        assert pieces[a].is_keyframe and pieces[b].is_keyframe and new[0].is_keyframe
        assert pieces[a].pts==a*1000 and pieces[b].pts==b*1000 and new[0].pts==0
        assert sorted(p.pts for p in pieces[a:b])==list(range(a*1000,b*1000,1000))
        pieces[a:b]=new
        for i,p in enumerate(pieces):
            if a<=i<b:
                p.dts+=a*1000
                p.pts+=a*1000
            assert p.dts==(i-2)*1000 and p.duration==1000
            p.stream=s
            out.mux(p)
    checkvideo(patch,frames,w,h,60)
    parts=[source/f'take-{j+1:02d}.mp4' for j in range(len(saved))]
    for i,unit in enumerate(parts):
        link=dst/f'scene-{i+1:02d}.mp4'
        wanted=patch if i==n-1 else unit
        if link.is_symlink():link.unlink()
        if link.exists():raise FileExistsError(link)
        link.symlink_to(os.path.relpath(wanted,dst))
        parts[i]=link
    sound=ROOT/('work/score/mix.wav' if cut==flight else 'work/short-score/mix.wav')
    movie.mux(parts,dst/'picture.mp4',sound,60,w,h,cut.DURATION,saved,dst)
    print('Reused closed GOPs outside frames',start+a,start+b,'exclusive,',key)
if __name__=='__main__':process(sys.argv[1])
