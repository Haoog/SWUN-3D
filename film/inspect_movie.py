"""Check timestamps, image continuity, signal range and audio after encoding."""
from pathlib import Path
import json,math,sys,hashlib,argparse
from fractions import Fraction
import numpy as np
import av
from scipy.ndimage import median_filter

def inspect(path,hz=None,seconds=180,width=None,height=None,with_audio=True):
    report=dict(file=path.name,bytes=path.stat().st_size)
    with av.open(str(path)) as c:
        v=c.streams.video[0]
        hz=hz or int(v.average_rate)
        assert v.average_rate==hz and v.frames==hz*seconds,(v.frames,v.average_rate)
        assert v.duration*v.time_base==seconds
        if width:assert v.width==width
        if height:assert v.height==height
        report.update(width=v.width,height=v.height,codec=v.codec_context.name,rate=hz,pix_fmt=v.codec_context.pix_fmt,
            colorspace=v.codec_context.colorspace,primaries=v.codec_context.color_primaries,transfer=v.codec_context.color_trc,
            duration=seconds,frames=v.frames)
        ch=c.chapters() if callable(c.chapters) else c.chapters
        report['chapters']=[x['metadata'].get('title','') for x in ch]
        assert v.codec_context.pix_fmt=='yuv420p' and v.codec_context.name=='h264'
        assert v.codec_context.color_primaries==v.codec_context.color_trc==v.codec_context.colorspace==1
        v.thread_type='AUTO';v.thread_count=5
        p=None;first=None;test=[];mean=[];luma=[];shadows=[];white=[]
        for i,f in enumerate(c.decode(video=0)):
            assert f.pts*f.time_base==Fraction(i,hz),(i,f.pts,f.time_base)
            # Read the Y plane directly, independent of the file's RGB decoder.
            y=f.planes[0];data=np.frombuffer(y,np.uint8).reshape(-1,y.line_size)[:v.height,:v.width]
            # Subsample the luma plane for global motion detection. Check clipping
            # using the limited-range code points and preserve dark blue hours.
            a=data[::max(1,v.height//221),::max(1,v.width//391)].astype(np.int16)
            if p is None:first=a
            else:test.append(float(np.abs(a-p).mean()))
            p=a;mean.append(a.mean());luma.append(a.std())
            shadows.append((a<=16).mean());white.append((a>=235).mean())
        assert len(mean)==seconds*hz
        test=np.array([float(np.abs(p-first).mean()),*test]);mean=np.array(mean);luma=np.array(luma)
        step=np.abs(mean-np.roll(mean,1));ratio=test/np.maximum(1.,median_filter(test,2*(hz//5)+1,mode='wrap'))
        scores=dict(difference=test,relative_motion=ratio,exposure_step=step,luminance=mean,local_contrast=luma,black=np.array(shadows),white=np.array(white))
        for name,value in scores.items():
            report[name]=dict(min=round(float(value.min()),4),median=round(float(np.median(value)),4),max=round(float(value.max()),4),
                at=round(float(np.argmax(value)/hz),4))
        report['loop_boundary_mean_luma_change']=round(float(test[0]),4)
        report['loop_ratio']=round(float(ratio[0]),4)
        report['frozen_frames']=[int(i) for i in np.nonzero(test<.10)[0]]
        report['outliers']=[round(float(i/hz),4) for i in np.nonzero((ratio>2.5)|(step>9.0))[0]]
        assert luma.min()>6. and not report['frozen_frames']
        assert max(white)<.5 and max(shadows)<.7
    if with_audio:
        with av.open(str(path)) as c:
            a=c.streams.audio[0];rate=a.codec_context.sample_rate
            assert a.codec_context.channels==2 and rate==48000
            assert a.codec_context.name=='aac' and a.duration*a.time_base==seconds
            n=0;peak=0;buffer=[]
            for f in c.decode(audio=0):
                assert f.pts*f.time_base==Fraction(n,rate)
                n+=f.samples
                b=f.to_ndarray()
                assert np.isfinite(b).all()
                peak=max(peak,float(np.abs(b).max()));buffer.append(float(np.mean(b*b)))
            assert seconds*rate<=n<seconds*rate+2048 and peak>0.2
            report['sound']=dict(codec=a.codec_context.name,channels=2,rate=rate,program_samples=seconds*rate,padding=n-seconds*rate,
                            dbfs=round(20*math.log10(peak),3),rms_db=round(10*math.log10(np.mean(buffer)),3))
    with path.open('rb') as f:report['sha256']=hashlib.file_digest(f,'sha256').hexdigest()
    return report
if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('file',type=Path)
    for option in ['hz','seconds','width','height']:args.add_argument('--'+option,type=int)
    args.add_argument('--silent',action='store_true')
    args.add_argument('--report',type=Path)
    opts=args.parse_args()
    r=inspect(opts.file,opts.hz,opts.seconds or 180,opts.width,opts.height,not opts.silent)
    raw=json.dumps(r,indent=2,ensure_ascii=False)
    if opts.report:opts.report.write_text(raw+'\n')
    print(raw)
