"""Check the standalone HTML and distribute its three local movies in one ZIP."""
import errno
import hashlib
import json
import os
import re
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED
import av
if __package__:
    from .edition import ROOT, output_dir, qa_dir
else:
    from edition import ROOT, output_dir, qa_dir

OUT=output_dir()
PREVIEW=qa_dir()
page=OUT/'漫游民大.html'
wide=OUT/'campus.mp4'
tall=OUT/'循光归来-竖屏.mp4'
master=OUT/'循光归来-4K.mp4'
closeup=OUT/'沿路看民大.mp4'
web_text="""漫游民大 · 西南民族大学航空港校区

解压整个文件夹，双击 index.html。推荐当前版本的 Chrome、Edge 或 Safari。
三维校园可独立运行。三个 MP4 要和网页放在同一文件夹，保留现在的名字。

点「校园电影」播放《循光归来》的 3 分钟横屏版或 90 秒竖屏版。
选择「近景」可看《沿路看民大》。90 秒分为 18 个地点，每处 5 秒。
点章节名可直接选地点，点「字幕」可开关地标名。
选「三桥入春」再点「前往梦云湖」，就能从电影转到三维场景。
在地图里搜索「阅览室」或「智远楼」，可以进入两处室内示意场景。
拖动旋转，滚轮缩放。步行时按 WASD，拖动转头。触屏可以用方向键。
M 打开地图，H 收起界面，0 返回总览或室内起点。Esc 退出室内。

如果系统预览不支持 WebGL 2，请用浏览器打开。需要静态托管时，
请一起保留网页和三个视频，视频服务器应支持 HTTP Range。

模型按公开资料近似还原，室内和季节变化经过演绎。资料及素材出处见《制作参考》。
"""
def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def sound_sha(vid):
    digest=hashlib.sha256()
    with av.open(str(vid)) as c:
        for p in c.demux(c.streams.audio[0]):
            if p.size:digest.update(bytes(p))
    return digest.hexdigest()

def check(vid,expected,chapters,report,*,edited=False):
    record=json.loads((PREVIEW/report).read_text())
    assert record['sha256']==sha(vid), vid
    assert record['frozen_frames']==[]
    if edited:
        # The inspector includes last -> first as the cut at zero.
        cuts=[t for t,_ in chapters]
        assert len(record['outliers'])==len(cuts),record['outliers']
        assert all(abs(a-b)<=1/60+.0001 for a,b in zip(record['outliers'],cuts))
    else:
        if expected[2]==180:
            # The upper beam of the stone arch crosses the lens at 57.1 s.
            assert all(abs(t-57.1)<.1 for t in record['outliers']),record['outliers']
        else:
            assert not record['outliers'],record['outliers']
        assert .85<record['loop_ratio']<1.18,record['loop_ratio']
    with av.open(str(vid)) as c:
        v,=c.streams.video
        a,=c.streams.audio
        width,height,duration=expected
        assert (v.width,v.height,v.average_rate,v.frames)==(width,height,60,duration*60)
        assert v.time_base*v.duration==duration and a.time_base*a.duration==duration
        assert a.codec_context.channels==2 and a.codec_context.sample_rate==48000
        assert v.codec_context.name=='h264' and a.codec_context.name=='aac'
        ch=c.chapters() if callable(c.chapters) else c.chapters
        assert len(ch)==len(chapters)
        for item,(t,name) in zip(ch,chapters):
            assert abs(float(item['start']*item['time_base'])-t)<.001
            assert name==item['metadata']['title']
    print(vid.name,expected,len(chapters),'chapters',record['sha256'][:12],flush=True)

def build():
    # The film scripts use sibling imports when launched from the command line.
    sys.path.insert(0,str(ROOT/'film'))
    from flight import CHAPTERS
    from portrait import CHAPTERS as SHORT_CHAPTERS
    from walk import CHAPTERS as WALK_CHAPTERS

    html=page.read_text()
    tag=re.search('id="atlas-data"[^>]*>([^<]+)</script>',html)
    data=json.loads(tag[1])
    assert len(data['places'])==62 and len(data['rooms'])==2
    assert data['digest']['scene']==sha(ROOT/'work/scene.gz')
    assert len(data['dome'])>250000 and data['traffic']['version']==1 and data['life']['version']==1
    assert data['flight']==json.loads((ROOT/'work/film/route.json').read_text())
    assert len(data['flight']['path'])==721 and len(data['flight']['portrait']['path'])==361
    assert len(data['flight']['captions'])==30 and len(data['flight']['portrait']['captions'])==16
    near=data['flight']['walk']
    assert len(near['path'])==361 and len(near['captions'])==len(near['shots'])==len(near['chapters'])==18
    ids={place['id'] for place in data['places']}
    for i,((t,name),(start,key,clock),(a,b,title)) in enumerate(zip(near['chapters'],near['shots'],near['captions'])):
        assert (t,name)==WALK_CHAPTERS[i] and start==t==5*i and start<a<b<start+5
        assert key in ids and title and clock>=0
    assert all(('data-cut="'+name+'"') in html for name in ('walk','portrait','wide'))
    assert 'connect-src \'none\'' in html and './campus.mp4' in html
    assert not re.search(r'(?:href|src)="(?:file:|/Users|https?://(?:127|localhost))',html,re.I)
    assert '127.0.0.1:47431' not in html
    check(master,(3840,2160,180),CHAPTERS,'wide-final.json')
    check(wide,(1920,1080,180),CHAPTERS,'web-film.json')
    check(tall,(1080,1920,90),SHORT_CHAPTERS,'portrait-final.json')
    check(closeup,(2560,1440,90),WALK_CHAPTERS,'walk-final.json',edited=True)
    assert sound_sha(master)==sound_sha(wide)
    print('The web cut and 4K master have identical audio.',flush=True)
    bundle=OUT/'漫游民大-网页离线包.zip'
    prefix='漫游民大/'
    staged=PREVIEW/'atlas-bundle.tmp'
    files=[(page,'index.html'),(wide,wide.name),(tall,tall.name),(closeup,closeup.name),(OUT/'制作参考.md','制作参考.md')]
    with ZipFile(staged,'w') as dest:
        for src,name in files:
            dest.write(src,prefix+name,compress_type=ZIP_STORED if name.endswith('.mp4') else ZIP_DEFLATED)
        dest.writestr(prefix+'双击网页前请先解压.txt',web_text.encode('utf-8-sig'),compress_type=ZIP_DEFLATED)
    with ZipFile(staged,'r') as z:
        assert len(z.namelist())==6
        assert all(p.startswith(prefix) and '..' not in p and p.count('/')==1 for p in z.namelist())
        for src,name in files:
            h=hashlib.sha256()
            with z.open(prefix+name) as f:
                while chunk:=f.read(1<<20):h.update(chunk)
            assert h.hexdigest()==sha(src)
        assert z.read(prefix+'双击网页前请先解压.txt')==web_text.encode('utf-8-sig')
    try:
        os.replace(staged,bundle)
    except OSError as error:
        if error.errno!=errno.EXDEV:
            raise
        # Preserve atomic publication when the QA and output paths use different volumes.
        with TemporaryDirectory(dir=bundle.parent) as directory:
            local=Path(directory)/bundle.name
            shutil.copyfile(staged,local)
            os.replace(local,bundle)
        staged.unlink()
    print(bundle.name, bundle.stat().st_size, 'bytes',flush=True)
if __name__=='__main__':build()
