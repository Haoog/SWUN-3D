export const categories = {
  visit: { name: '地标与景观', icon: 'pin', color: '#efce88' },
  study: { name: '教学与文化', icon: 'book', color: '#aacbff' },
  sport: { name: '运动场地', icon: 'sport', color: '#aadeb1' },
  life: { name: '生活与服务', icon: 'bowl', color: '#f2b69a' },
};

// Fields: stable ID, label, category, modeled anchor, preferred exterior spawn, introduction,
// optional report-name prefixes and search aliases. All coordinates are local metres.
const entries = [
  ['gate','南大门','visit',[605,-182,19],[610.5,-201],'南大门是校园南侧入口。进校后沿主轴向北走，可前往腾飞广场。','南大门','南门 入口 校门'],
  ['plaza','腾飞广场','visit',[605,-62,14],[611.5,-106],'腾飞广场在南门与图书馆南馆之间，广场上可见旗台、雕塑和钟塔。',null,'旗台 升旗'],
  ['ginkgo','金杏大道','visit',[507.5,-117,5],[615,-117],'金杏大道位于南区生活带，二、三食堂位于道路南侧，沿路设有树列和路灯。',null,'银杏道 林荫大道 林荫路 金秋'],
  ['silver','智远楼南侧步行道','visit',[379,22,4],[431,22],'沿智远楼南侧的步行道向西走，可以看到梦云湖和教学区。',null,'银杏大道 银杏道 智远楼南侧 湖边大道 湖畔步道'],
  ['lake','梦云湖','visit',[337,-48,1.2],[326.2,-113.54],'梦云湖位于南北校区之间，湖边有环湖步道和桥梁，可步行前往湖心圆台。','梦云湖','湖边 梦云湖畔'],
  ['island','湖心圆台','visit',[331,-46,1.1],[326,-47],'湖心圆台位于梦云湖中央，周边有桥梁和环湖步道。',null,'湖心岛 栈桥 桥'],
  ['monument','民族团结碑','visit',[280,-40.2,19.35],[297.5,-41.5],'民族团结碑位于梦云湖西侧，临湖边步道。',null,'团结碑 纪念碑'],
  ['zhiyuan','智远楼','study',[331,65,23],[330,20],'智远楼位于梦云湖旁、南北校区之间。善学堂位于一层临湖侧，是师生共享空间；也可进入阶梯教室的示意场景。','智远楼','善学堂 阶梯教室 智慧教室 智慧教学 教室 室内 示意入口'],
  ['south-lib','图书馆南馆','study',[607,-15,26],[606,-51],'图书馆南馆与钟塔相邻，二层设有蕴华堂，建筑正面朝向腾飞广场。','图书馆南馆与钟塔','南馆 蕴华堂 钟楼 钟塔 图书馆'],
  ['north-lib','图书馆北馆','study',[485,63,20],[595.8,65.5],'图书馆北馆有玻璃门廊，可进入阅览室，沿长桌走到弧形窗边。','图书馆北馆','北馆 图书馆 弧窗阅览室 阅览室'],
  ['minda','民大路下穿通道','visit',[507,122,9],[551.5,122],'民大路从广场下方穿过。站在东侧栏杆内可以看到坡道，俯瞰时能看清车辆进出通道。',null,'民大路 隧道 跨区步行'],
  ['shiliuzi','石榴籽广场','visit',[517,122,11.7],[544,122],'石榴籽广场西侧是灰瓦顶、红柱的纪念门，民大路从广场下方穿过，北侧是行政楼和博知堂。',null,'民大路广场 下穿通道 跨区步行 牌楼 牌坊 纪念门 石榴子广场'],
  ['pond','映月潭','visit',[462,246,1],[446,235],'映月潭位于北区，西岸有折桥和桥亭。沿桥可转向北，再向东到对岸。',null,'北区 水景 小桥 折桥'],
  ['east-grove','南门东侧曲水','visit',[808,-157,1],[799,-154.2],'曲水位于南门东侧，林下步道沿水岸延伸，小桥可通到对岸。',null,'南门东侧 小桥 曲水 林下步道',null,true],
  ['mingde','明德楼','study',[470,-12,18],[472.3,-40],'明德楼位于南区教学区，楼外连廊连接庭院。','明德楼'],
  ['huizhi','慧智楼','study',[470,-70,18],[470,-111],'慧智楼是南区教学楼，设有阶梯教室，楼外连廊接庭院。','慧智楼','阶梯教室'],
  ['qunyan','群言堂','study',[555.8,-80,10],[534.15,-80.5],'群言堂与同辉堂背靠背，正面朝向教学区，东西两侧都有弧形外墙。','群言堂'],
  ['tonghui','同辉堂','study',[580.4,-80,10],[609,-80],'同辉堂在腾飞广场西边，与群言堂相背，红砖墙上的匾额朝向广场。','同辉堂'],
  ['south-admin','南区行政楼','study',[650,-76,20],[616,-77],'南区行政楼在腾飞广场东侧，楼前道路向东通往艺术教学区。','南区行政楼','办公楼 南区行政'],
  ['theatre','新星剧场','study',[737,55,14],[736,12],'新星剧场用于文艺展演和校园活动，位于艺术教学组团北侧，东边是四食堂。','新星剧场','剧院 话剧 演出'],
  ['qinyun','琴韵楼','study',[705,-70,16],[650,-65],'琴韵楼在艺术教学组团西侧，靠近腾飞广场向东的校园道路。','琴韵楼','艺术学院'],
  ['xinyun','心韵楼','study',[728,-26,17],[724,10],'心韵楼位于艺术教学组团北侧，从楼北侧道路可前往新星剧场。','心韵楼','艺术学院'],
  ['shenyun','神韵楼','study',[781,-49,17],[830,-50],'神韵楼位于艺术教学组团东侧，与西侧的琴韵楼相对。','神韵楼','艺术学院'],
  ['wuyun','舞韵楼','study',[754,-95,16],[755,-135],'舞韵楼在艺术教学组团南侧，临校园道路。','舞韵楼','艺术学院'],
  ['northeast','东北门','visit',[836,137.22,8.9],[848.5,145.12],'东北门位于民大路东口，北侧车道通往博识楼，门柱上的校名为竖排。',null,'东北大门 北区东门 民大路东口'],
  ['north-admin','北区行政楼','study',[491,173,33],[486,151],'北区行政楼在石榴籽广场北侧，红砖楼体东端有通高蓝色玻璃，楼后是映月潭。','北区行政楼','办公楼 北区行政'],
  ['auditorium','博知堂','study',[560,169,13],[591,166],'博知堂是北区学术报告厅，位于北区行政楼东侧。南侧弧墙有两排圆窗，东侧台阶通向门厅。','北区学术报告厅','北区学术报告厅 报告厅 学术厅'],
  ['chunhui','春晖广场','visit',[624,251,.45],[624,251],'春晖广场由博学楼和博闻楼围合，南侧可见蓝色弧形玻璃连廊和架空层。',null,'教学楼中庭 回纹 春辉广场'],
  ['boxue','博学楼','study',[623,213,19],[623,172],'博学楼在北区教学组团南侧，学校曾在此安排研究生复试。从南侧道路可以看到两翼及连廊。','博学楼','BX'],
  ['bowen','博闻楼','study',[624,289,19],[622,330],'博闻楼在博学楼以北，楼下连廊通往春晖广场。','博闻楼'],
  ['bocai','博才楼','study',[711,240,22],[691,238],'博才楼两端是红砖楼，中间为白色窗格楼；首层架空走廊可通春晖广场。','博才楼'],
  ['boshi','博识楼','study',[761,165,23],[758.3,141.4],'博识楼属于北区实验楼群，红砖两翼由双层连廊连接，前庭有石像和花盆。','博识楼','实验楼'],
  ['electronics','电子信息学院','study',[771,309,30],[850,310],'电子信息学院位于北区教学组团东北侧。','电子信息学院','电信学院'],
  ['architecture','建筑学院','study',[-171,-181,18],[-175,-151],'建筑学院在南区体育馆西南方，教学楼呈长条形，由西向东略偏北布置。','建筑学院','建筑楼 建院'],
  ['south-track','南区田径场','sport',[0,0,2],[43,-19],'南区田径场西侧是拱棚看台，东侧有露天席位，南面邻近体育馆和室外池区。','南区田径场','南区运动场 操场 跑道 足球场'],
  ['gym','南区体育馆','sport',[-43,-152,15.04],[-43,-92],'南区体育馆用于校内活动，位于南区田径场南侧，屋面设有采光带。','体育馆','毕业典礼'],
  ['pool','南区室外池区','sport',[42,-147,1],[18,-178],'室外池区在体育馆东侧，属于南区运动场地。开放状态和设施安排以校方通知为准。',null,'露天游泳池 游泳池 泳池 室外池'],
  ['south-tennis','南区网球场','sport',[134,-190,4],[95,-185],'南区网球场有四片红绿场地，位于南区生活带南侧，场外设围网和橙红挡墙。','南区网球场','网球场 南区 体育馆旁'],
  ['indoor','北区室内运动中心','sport',[-61,251,14.08],[10,251.05],'北区室内运动中心由主馆和两侧较低的配楼组成，主馆为银灰色拱顶，旁边是露天球场。','室内运动中心','北区运动中心 游泳馆 羽毛球 乒乓球 室内游泳池'],
  ['courts','室外篮球场','sport',[39.5,212.5,4],[39.5,159.9],'室外篮球场在民大路以北、室内运动中心以东，共十五片。南侧围网设主入口，东西两侧留有排间通道。',null,'篮球场 北区 球场 篮球 十五片','北区室外篮球场'],
  ['north-hall','北区排球·羽毛球场馆','sport',[35.5,307.5,9.3],[98,340],'北区排球·羽毛球场馆在室外篮球场北侧，蓝色露天场地划有球场线并设球网，周边有围网和灯杆。','北区排球·羽毛球场馆','北区排球场 北区羽毛球场 排球馆 羽毛球馆 北区排球场馆'],
  ['north-pingpong','北区乒乓球场','sport',[46.4,426.2,13.2],[-14,414],'北区乒乓球场在风雨球场西南侧，蓝色露天场地内设有球台，周边有围网和灯杆。','北区乒乓球场','乒乓球馆 乒乓球 蓝厅 蓝顶场馆'],
  ['north-track','北区田径场','sport',[190,442,3],[185,421],'北区田径场沿校园西侧边界斜向布置，从跑道一侧可以望见北区生活区。','北区田径场','北区运动场 操场 跑道 足球场'],
  ['covered','风雨球场','sport',[69.2,476.7,16.2],[81.5,512],'风雨球场位于北区，拱顶内有四片灰蓝底、砖红边的篮球场。东北侧入口可平层进入。','风雨球场','风雨操场 奶油拱顶 六道采光带'],
  ['canteen-1','一食堂','life',[134,-153,8],[133,-130],'一食堂在南区生活带靠近田径场的一端，沿校园道路向东依次是二食堂和三食堂。','一食堂','第一食堂 1食堂'],
  ['canteen-2','二食堂','life',[206,-153,9],[204,-131],'二食堂在一食堂和三食堂之间，北面是南区宿舍组团。','二食堂','第二食堂 2食堂 学生饮食广场'],
  ['canteen-3','三食堂','life',[282,-154,9],[283,-130],'三食堂在梦云湖西南方向，东边靠近校医院。','三食堂','第三食堂 3食堂'],
  ['hospital','校医院','life',[356,-150,12],[356,-130],'校医院在梦云湖南侧的生活服务带，邻近三食堂。','校医院','医院 医务室'],
  ['logistics','后勤管理处','life',[390,-159,8],[409,-159],'后勤管理处在校医院东侧，楼体沿南北方向布置。','后勤管理处','后勤处 后勤楼'],
  ['service-hall','后勤服务大厅 · 民大超市','life',[677.0,158.2,8],[677.0,140.0],'民大超市入口在南侧，深灰楣板上有白色店名，入口上方挂有绿色出入口标识。','后勤服务大厅 · 民大超市','民大超市 后勤服务大厅 超市'],
  ['canteen-4','四食堂','life',[832,55,9],[828,34],'四食堂在南区东侧，西邻新星剧场，南边是艺术教学组团。','四食堂','第四食堂 4食堂'],
  ['canteen-5','五食堂','life',[377,358,11],[393,310],'五食堂临校园车行道，入口前有灰石步带和柱廊，周边为红砖建筑和树阵。','五食堂','第五食堂 5食堂'],
  ['canteen-6','六食堂','life',[306,392,11],[287,340],'六食堂位于学生生活广场，正面有蓝色玻璃幕墙和红砖两翼，一楼西侧可见肯德基与肯悦咖啡门店。','六食堂','第六食堂 6食堂 学生生活广场 肯德基 KFC KCOFFEE 肯悦咖啡'],
];

const walkingTargets = {
  gate:[610.5,-141,7],
  'canteen-5':[371.11,346.68,4.65],'canteen-6':[294.98,371.37,5],
  'canteen-4':[847,55,4],
  indoor:[-36.6,251.38,4.9],gym:[-43,-128,7],covered:[69.2,476.7,4],
  'north-pingpong':[46.4,426.2,6],
  ginkgo:[400,-117,1.735],
  silver:[280,22,1.735], shiliuzi:[517,122,5.70], minda:[637,122,-4.1], chunhui:[624,217,8.24],
  auditorium:[576.45,169,3.94],
  northeast:[817,135,5.72], boshi:[758.7,162,5.1],
  boxue:[624,226,8.31], bowen:[624,276,8.22],
  'north-lib':[564.62,62.9,3.25],
  'south-lib':[607,-15,10],
  lake:[315,-46,3.2],
  huizhi:[470,-69,8.4], mingde:[470,-10,7.5],
  monument:[280,-40.2,8.3],
  qunyan:[544,-80,4.6],tonghui:[592,-80,4.3],
  island:[331,-5,3.1],
  pond:[457,239.6,1.9],
  'south-tennis':[134,-190,2],
  'north-hall':[92.5,332,1.65],
  'east-grove':[816,-161,1.8],
};

export const landmarks = entries.map(([id, name, category, anchor, start, description, match, aliases, court, optional]) =>
  ({ id, name, category, anchor, start, description, match, aliases: aliases ?? '', court, optional,
    walkLook:walkingTargets[id], ...(['ginkgo','silver'].includes(id) ? {eyeLevel:true} : {}) }));

// Resolve former film stops to a real building without adding duplicate index entries.
export const legacyDormIds = {
  'football':'north-hall', 'tennis':'north-hall', 'tennis-north':'north-hall',
  'dorm-1-3':'dorm-1', 'dorm-4-6':'dorm-4', 'dorm-7-9':'dorm-7',
  'dorm-10-12':'dorm-11', 'dorm-15-18':'dorm-15', 'dorm-19-21':'dorm-19',
  'dorm-22-25':'dorm-22', 'dorm-26-29':'dorm-26',
};

export const featured = ['gate','plaza','ginkgo','south-lib','north-lib','lake','monument','zhiyuan','shiliuzi','minda','pond','theatre','south-track','north-track','covered'];
export const route = ['gate','plaza','south-lib','lake','island','zhiyuan','shiliuzi','pond','chunhui','north-track','covered','south-track','theatre'];

const buildingNumber = /(?:第\s*)?(\d+(?:\s*[、,\-至]\s*\d+)*)\s*(?:栋|幢|号\s*(?:学生\s*)?(?:公寓楼?|宿舍楼?|楼)?|(?:学生)?(?:公寓楼?|宿舍楼?))/g;
const normalize = value => value.normalize('NFKC').toLowerCase().replace(/[–—~]/g,'-');
const digits = '零一二三四五六七八九';

function dormQuery(text) {
  // Parse the whole numeral so 七栋 cannot match the suffix of 北区十七栋.
  text = text.replace(/([一二三四五六七八九]?十[一二三四五六七八九]?|[一二三四五六七八九])(?=栋|幢|号)/g, numeral => {
    const [tens,units] = numeral.split('十');
    return units===undefined ? digits.indexOf(tens) : 10*digits.indexOf(tens || '一')+digits.indexOf(units);
  });
  text = text.replace(/(\d)\s*[栋幢]\s*([-至])\s*(?=\d)/g,'$1$2');
  if (/^(?:[南北]区)?(?:学生)?(?:宿舍楼?|公寓楼?)?\s*\d+(?:\s*[、,\-至]\s*\d+)*$/.test(text)) text += '栋';
  return text;
}

export function searchPlaces(places, query) {
  const target = normalize(query).trim();
  const ranges = [];
  const rest = dormQuery(target).replace(buildingNumber,(_,list) => {
    for (const part of list.split(/[、,]/)) {
      const [lo,hi=lo] = part.split(/[-至]/).map(Number);
      ranges.push([lo,hi]);
    }
    return ' ';
  });
  const tokens = rest.replace(/([南北]区)(?=学生|宿舍|公寓)/g,'$1 ')
    .replace(/[、,，/／|｜]+/g,' ')
    .replace(/(?<!\d)[-–—~](?!\d)/g,' ')
    .split(/\s+/).filter(Boolean);
  const hits = places.filter(({name, aliases, category, dormNumbers, featureNames}) => {
    if (ranges.length && !dormNumbers?.some(n=>ranges.some(([lo,hi])=>lo<=n && n<=hi))) return false;
    const value = normalize(`${name} ${aliases} ${categories[category].name} ${featureNames?.join(' ') ?? ''}`);
    return tokens.every((token) => value.includes(token));
  });
  if (!target) return hits;
  const rank=place=>{
    const name=normalize(place.name);
    const aliases=normalize(place.aliases ?? '').split(/\s+/).filter(Boolean);
    if (name===target) return 0;
    if (aliases.includes(target)) return 1;
    if (name.startsWith(target)) return 2;
    return 3;
  };
  return hits.sort((a,b)=>rank(a)-rank(b));
}
