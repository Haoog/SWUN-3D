"""Optional Chinese landmark titles. Each cut also plays without captions."""
if __package__:
    from .edition import output_dir
else:
    from edition import output_dir
WIDE=[
    (.54,4.48,'西南民族大学航空港校区 · 南大门'),
    (6.05,8.50,'腾飞广场'),
    (8.92,11.87,'图书馆南馆 · 钟塔'),
    (13.10,16.28,'南区教学楼群'),
    (20.05,23.69,'梦云湖'),
    (24.02,26.74,'湖心圆台'),
    (27.30,30.24,'民族团结碑'),
    (31.46,36.59,'智远楼'),
    (40.28,43.36,'石榴籽广场'),
    (43.94,47.48,'图书馆北馆'),
    (49.84,53.80,'民大路下穿通道'),
    (54.55,57.08,'石榴籽广场 · 纪念门'),
    (68.06,72.58,'南区田径场'),
    (81.89,85.06,'北区球场'),
    (85.85,89.61,'北区田径场'),
    (90.46,94.07,'北区生活区'),
    (94.45,97.25,'映月潭'),
    (97.83,100.41,'北区行政楼'),
    (102.10,104.54,'艺术教学区'),
    (107.32,112.80,'腾飞广场西侧 · 金杏大道'),
    (116.93,120.25,'梦云湖'),
    (121.44,124.11,'明德楼'),
    (125.23,129.87,'图书馆南馆 · 钟塔'),
    (131.47,134.04,'腾飞广场'),
    (137.04,140.56,'梦云湖 · 三桥'),
    (143.14,146.10,'智远楼'),
    (148.56,152.47,'南区教学楼群'),
    (156.65,160.51,'北区教学楼群'),
    (165.26,170.57,'西南民族大学 · 航空港校区'),
    (175.15,178.69,'南大门'),
]
TALL=[
    (.36,4.29,'航空港校区 · 南大门'),
    (5.38,7.64,'腾飞广场'),
    (7.88,10.07,'南馆钟塔'),
    (12.66,15.78,'梦云湖'),
    (16.03,18.18,'湖心圆台'),
    (18.65,20.50,'民族团结碑'),
    (21.50,24.39,'智远楼'),
    (26.59,30.46,'石榴籽广场'),
    (36.55,40.49,'南区田径场'),
    (45.70,47.52,'北区球场'),
    (47.93,50.48,'北区生活区'),
    (55.53,58.87,'金杏大道'),
    (62.34,65.72,'南馆钟塔'),
    (68.59,71.60,'梦云湖'),
    (73.70,76.82,'南区教学楼群'),
    (81.96,86.51,'西南民族大学 · 航空港校区'),
]
def stamp(t):
    s,ms=divmod(round(1000*t),1000)
    m,s=divmod(s,60)
    return f'{m//60:02d}:{m%60:02d}:{s:02d},{ms:03d}'

def srt(items,duration):
    parts=[]
    prior=0
    for i,(start,end,text) in enumerate(items,1):
        assert prior<start<end<=duration and 1.6<=end-start<=6
        assert text.strip()==text and len(text)<=18
        parts.append(str(i)+'\n'+stamp(start)+' --> '+stamp(end)+'\n'+text)
        prior=end
    return '\n\n'.join(parts)+'\n'

def walking_cues(chapters):
    names={'教学内院':'慧智楼与明德楼之间','学生生活广场':'六食堂 · 学生生活广场',
           '映月潭':'映月潭 · 折桥','北区运动场':'北区小足球场','暮色钟塔':'图书馆南馆 · 钟塔',
           '湖心灯火':'梦云湖 · 湖心圆台'}
    return [(t+.38,t+4.26,names.get(name,name)) for t,name in chapters]

def write(directory):
    if __package__:
        from . import walk
    else:
        import walk
    directory.mkdir(exist_ok=True,parents=True)
    for name,cues,duration in [('循光归来-4K',WIDE,180),('循光归来-竖屏',TALL,90),('沿路看民大',walking_cues(walk.CHAPTERS),90)]:
        dest=directory/(name+'.srt')
        dest.write_text(srt(cues,duration),encoding='utf-8-sig',newline='\r\n')
        print(dest.name,len(cues),'cues')
if __name__=='__main__':write(output_dir()/'字幕')
