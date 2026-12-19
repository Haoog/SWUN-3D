"""Extract uncropped, full-size title-free stills from the three films."""
from pathlib import Path
import argparse,subprocess,os
import av
if __package__:
    from .edition import ROOT, output_dir
else:
    from edition import ROOT, output_dir
STILLS=[
  ('01-南大门',2.85),('02-腾飞广场',7.50),('03-南馆钟塔',9.76),
  ('04-梦云湖与智远楼',23.60),('05-民族团结碑',28.40),
  ('06-雨中石榴籽广场',56.48),('07-南区跑道',71.84),('08-北区运动场',86.90),
  ('09-映月潭',95.40),('10-金杏大道',111.00),('11-夕照',130.01),
  ('12-灯火初上',132.49),('13-梦云湖夜色',138.12),('14-智远楼倒影',144.05),
  ('15-初雪',150.10),('16-两区全景',169.60),
]
VERTICAL=[('17-竖屏·入校',3.01),('18-竖屏·穿桥',15.51),('19-竖屏·银杏',57.11),
          ('20-竖屏·日落',64.77),('21-竖屏·湖心',69.07)]
NEAR=[(f'{i+22:02}-近景·{name}',5*i+t) for i,(name,t) in enumerate([
    ('南大门',2.72),('腾飞广场',2.38),('慧智楼',2.75),('教学内院',2.37),
    ('智远楼',2.21),('梦云湖',3.25),('图书馆北馆',2.53),('石榴籽广场',2.72),
    ('春晖广场',2.87),('博知堂',2.51),('映月潭',2.61),('南区宿舍',2.36),
    ('六食堂',3.12),('南区田径场',2.73),('北区小足球场',2.50),
    ('金杏大道',2.75),('暮色钟塔',3.01),('湖心灯火',2.90),
])]
def extract(directory,wide,portrait,walk,only=None):
    directory.mkdir(exist_ok=True,parents=True)
    for cut,path,size,photos in [('wide',wide,(3840,2160),STILLS),
                                 ('portrait',portrait,(1080,1920),VERTICAL),
                                 ('walk',walk,(2560,1440),NEAR)]:
        if only and only!=cut:continue
        for name,time in photos:
            dest=directory/(name+'.jpg')
            temp=dest.with_suffix('.writing.jpg')
            # Seek to the actual 60 Hz frame at or just after the selected time.
            subprocess.run([ROOT/'.tools/ffmpeg','-nostdin','-v','error','-y','-ss',str(time),'-threads','3','-i',path,
                        '-map','0:v:0','-an','-filter_threads','2','-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=full:flags=lanczos+accurate_rnd,format=yuvj444p',
                        '-q:v','1','-frames:v','1','-threads','2',temp],check=True)
            with av.open(temp.as_posix()) as c:
                image=next(c.decode(video=0))
                assert (image.width,image.height)==size
            os.replace(temp,dest)
            print(dest.name,time,flush=True)
if __name__=='__main__':
    OUT=output_dir()
    p=argparse.ArgumentParser()
    p.add_argument('--wide',type=Path,default=OUT/'循光归来-4K.mp4')
    p.add_argument('--portrait',type=Path,default=OUT/'循光归来-竖屏.mp4')
    p.add_argument('--walk',type=Path,default=OUT/'沿路看民大.mp4')
    p.add_argument('--only',choices=('wide','portrait','walk'))
    p.add_argument('--out',type=Path,default=OUT/'剧照')
    a=p.parse_args()
    extract(a.out,a.wide,a.portrait,a.walk,a.only)
