"""Validate V3 contents, including the offline bundle, before writing its manifest.
Run from the project root. No change is made to older editions.
"""
import base64, hashlib, json, os, re
from pathlib import Path
from zipfile import ZipFile
import av
import numpy as np
import soundfile as sf
import captions, landmarks, stills
from edition import ROOT, output_dir, qa_dir

D, QA = output_dir(), qa_dir()
WORK = ROOT / 'work'

def digest(f):
    with f.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()

def check_links():
    for guide in (D/'打开说明.md', D/'制作参考.md', *(ROOT/p/'README.md' for p in ('','atlas','film','score'))):
        for link in re.findall(r'\]\(([^)]+)\)',guide.read_text()):
            if '://' in link or link.startswith('#'):continue
            assert (guide.parent/link.split('#')[0]).exists(),(guide,link)

def check_stills():
    records=[(name,size) for shots,size in [(stills.STILLS,(3840,2160)),(stills.VERTICAL,(1080,1920)),
             (stills.NEAR,(2560,1440))] for name,t in shots]
    images=sorted((D/'剧照').glob('*.jpg'))
    assert len(images)==len(records)==39
    for f,(name,wh) in zip(images,records):
        assert f.stem==name, (f,name)
        with av.open(str(f)) as stream:
            frame=next(stream.decode(video=0))
            assert (frame.width,frame.height)==wh,(f,wh)

def check_stems():
    files=sorted((D/'音轨').glob('*.flac'))
    assert len(files)==9
    for i,f in enumerate(files):
        assert f.name.startswith(f'{i+1:02}-')
        src=WORK/('score','short-score','v3/score')[i//3]/(('mix','music','environment')[i%3]+'.wav')
        with sf.SoundFile(f) as x,sf.SoundFile(src) as y:
            assert x.samplerate==y.samplerate==48000 and x.channels==y.channels==2
            assert x.frames==y.frames==(180 if i<3 else 90)*48000 and x.subtype=='PCM_24'
            for block in x.blocks(65536,dtype='int32'):
                assert np.array_equal(block,y.read(len(block),dtype='int32')),f
    print('Nine lossless stereo stems match source samples.')

def check_model():
    models=D/'模型'
    assert len(list(models.glob('*.blend')))==3 and os.access(models/'用Blender打开.command',os.X_OK)
    assert not list(models.glob('*.blend[0-9]'))
    summary=json.loads((QA/'航空港校区-verified.json').read_text())
    assert summary['max_camera_delta_m']<.0005 and summary['frame_keys']==10801 and summary['render_frames']==10800
    assert summary['rate']==60 and summary['markers']==9 and len(summary['packed_images'])==4
    assert summary['embedded_audio_sha256']==digest(D/'音轨/01-循光归来.flac')
    for obj,key in [('图书馆北馆-弧窗阅览室','reading'),('智远楼-阶梯教室','lecture')]:
        assert digest(models/(obj+'.blend'))==digest(WORK/'rooms'/(key+'.blend'))
    print('Editable scene',summary['objects'],'objects,',summary['data_meshes'],'meshes,',summary['actions'],'actions.')

def check_comparison():
    meta=json.loads((ROOT/'film/compare-zh.json').read_text())
    html=(D/'同机位对照.html').read_text()
    views=json.loads(re.search(r'id="data">\s*(\[.*?\])\s*</script>',html,re.S)[1])
    assert len(views)==24 and [r['key'] for r in views]==list(meta)
    assert not re.search(r'(?:href|src)="(?:https?:|file:|/Users)',html,re.I)
    folders=[WORK/'v3/beforefull',WORK/'v3/afterfull']
    cams=[np.fromfile(d/'stations.bin',dtype='<f4').reshape(-1,12,32) for d in folders]
    names=[row[0] for row in landmarks.STATIONS]
    assert len(cams[1])==len(names) and len(names)==len(set(names))
    for view in views:
        key=view['key']
        for k in ['title','description']:assert view[k]==meta[key][k]
        slot=names.index(key)
        assert np.array_equal(cams[0][slot],cams[1][slot]),key
        for side,folder in zip(('before','after'),folders):
            expected=folder/(key+'.jpg')
            prefix,raw=view[side].split(',',1)
            assert prefix=='data:image/jpeg;base64'
            assert base64.b64decode(raw,validate=True)==expected.read_bytes()
            with av.open(str(expected)) as src:
                frame=next(src.decode(video=0))
                assert (frame.width,frame.height)==(1600,900)
    print('All 24 comparisons have matching camera, exposure and 48 byte-identical source stills.')

def check_web():
    html=D/'漫游民大.html'
    assert digest(html)==digest(QA/'rebuilt/index.html')==digest(WORK/'atlas/index.html')
    atlas=json.loads(re.search(r'id="atlas-data"[^>]*>([^<]+)</script>',html.read_text())[1])
    assert atlas['digest']['scene']==digest(WORK/'scene.gz') and atlas['digest']['report']==digest(WORK/'report.json')
    assert len(atlas['places'])==62 and len(atlas['rooms'])==2
    route=json.loads((WORK/'film/route.json').read_text())
    assert atlas['flight']==route
    assert len(list((D/'字幕').glob('*.srt')))==3
    for name,cut,n in [('循光归来-4K',route,30),('循光归来-竖屏',route['portrait'],16),('沿路看民大',route['walk'],18)]:
        f=D/'字幕'/(name+'.srt')
        assert len(cut['captions'])==n
        assert f.read_text(encoding='utf-8-sig')==captions.srt(cut['captions'],cut['duration'])
    print('Rebuilt page, atlas hashes, 62 places, two interiors and 64 caption cues verified.')

def check_media():
    for name,qa,n in [('循光归来-4K','wide-final',10800),('循光归来-竖屏','portrait-final',5400),
                      ('沿路看民大','walk-final',5400),('campus','web-film',10800)]:
        r=json.loads((QA/(qa+'.json')).read_text())
        assert r['sha256']==digest(D/(name+'.mp4'))
        assert r['frames']==n and not r['frozen_frames'] and r['sound']['dbfs']<0
        lines=(QA/('VideoToolbox-'+name+'.log')).read_text().strip().splitlines()[-14:]
        for row in ['progress=end','frame='+str(n),'drop_frames=0','dup_frames=0']:assert row in lines, (name,row)
        print(name,r['width'],r['height'],n,r['sound']['rate'],len(r['chapters']),'chapters')

def check_zip():
    files={'index.html':'漫游民大.html','campus.mp4':'campus.mp4','循光归来-竖屏.mp4':'循光归来-竖屏.mp4',
           '沿路看民大.mp4':'沿路看民大.mp4','制作参考.md':'制作参考.md'}
    with ZipFile(D/'漫游民大-网页离线包.zip') as z:
        assert len(z.namelist())==6
        assert set(z.namelist())=={'漫游民大/'+name for name in [*files,'双击网页前请先解压.txt']}
        assert '18 个地点' in z.read('漫游民大/双击网页前请先解压.txt').decode('utf-8-sig')
        for dest,src in files.items():
            with z.open('漫游民大/'+dest) as item:
                assert hashlib.file_digest(item,'sha256').hexdigest()==digest(D/src),dest
    print('ZIP passed CRC and content verification.')

def verify():
    check_links();check_model();check_comparison();check_web();check_stills();check_stems();check_media();check_zip()
    manifest=D/'校验值.sha256'
    files=sorted(f for f in D.rglob('*') if f.is_file() and not f.name.startswith('.') and f!=manifest)
    report=''.join(digest(f)+'  '+f.relative_to(D).as_posix()+'\n' for f in files)
    staged=D/'.manifest.tmp'
    staged.write_text(report)
    os.replace(staged,manifest)
    print('Verified',len(files),'files,',sum(f.stat().st_size for f in files),'bytes. Wrote',manifest)
if __name__=='__main__':verify()
