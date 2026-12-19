#!/usr/bin/env python3
"""Build one offline comparison from same-station JPEGs made by landmarks.py.

Input folders are selected by the caller (V2, then V3). Use identical station
poses and lens settings in both renders. A JPEG cannot attest to its camera.
"""

import argparse
import base64
import json
from pathlib import Path
import re
import tempfile


PREFERRED = (
    "gate", "square", "lake", "stone", "zhiyuan", "courtair", "northlib",
    "paifang", "bozhi", "northeast", "chunhui", "southstand", "northstand",
    "football", "wind", "dining6", "entry", "adminfront", "theatre", "dorm", "field",
)

# Captions describe the rendered differences visible at the named station.
# For another render or camera revision, override the caption in --metadata.
CAPTIONS = {
    "gate": ("南大门", "V3 收低蓝灰钢拱与校名塔的轮廓，塔脚两侧露出灰石门前场。"),
    "entry": ("南门入口俯瞰", "V3 把门外直通车道改成展开的灰石前场，钢拱后两侧仍可看到弧形花坛。"),
    "square": ("腾飞广场", "V3 缩小广场中央雕塑的横向跨度，把原先的圆环铺装改为有纵横分缝的石铺前场。"),
    "tower": ("南馆钟塔", "V3 收窄钟塔背后的红砖楼翼，并在塔右边加入白色框架门廊。"),
    "hall": ("广场西侧厅堂", "V3 把成排落地窗的白色低厅改为白墙包住红砖门头的独立体量。"),
    "qunyan": ("群言堂", "V3 从原先被近处墙体遮挡的窄缝里露出完整门头，白墙退到红砖正面两侧，台前增加带栏杆的坡道。"),
    "huizhi": ("慧智楼与庭院入口", "V3 在沿街入口两侧排出浅色竖窗，玻璃连廊和中央通道从斑马线后可见。"),
    "court": ("教学楼间庭院", "V3 用放射形铺装打开庭院入口，并把贯通中轴的步道平直地引入两侧教学楼之间。"),
    "courtair": ("教学组团俯瞰", "V3 将前排分散的白色小体量改成两段临街长翼，以玻璃连廊跨接中央庭院。"),
    "lake": ("梦云湖与湖心圆台", "V3 把西岸收成向水面凸出的碑前草坡，并重画了圆台、红栏三桥与岸边的接合。"),
    "stone": ("民族团结碑", "V3 将碑体移到画面中更靠右的凸岸，立在分层石座上，朝湖一面可见纵排金字。"),
    "zhiyuan": ("智远楼临湖立面", "V3 为中央退台加深白框与灰色檐底，并让红色折梯在开口内分层显露。"),
    "northlib": ("图书馆北馆东侧", "V3 把弧形玻璃大厅的底层拉开为一排架空白柱，并加深幕墙上凸出的白框窗。"),
    "underpass": ("民大路下穿与上部广场", "V3 在隧道上方为红柱纪念门加上出檐，同时显出北馆左侧接出的连廊。"),
    "ginkgo": ("南区林荫路", "V3 在前景补出斑马线和侧路口，右侧浅色楼翼改成连续的深竖窗。"),
    "north": ("北区俯瞰", "V3 将右下角楼体由浅色长窗改成红砖分格，并把前方池岸从均匀弧线改为分段转折。"),
    "paifang": ("石榴籽广场纪念门", "V3 将平直红梁改为有翘角的深色瓦檐，门匾移到檐下，主柱落在加宽的浅石台阶上。"),
    "gateaxis": ("石榴籽广场斜望", "V3 在近侧改出深瓦屋檐与红柱石座，广场右侧行政楼则显出红砖窗格。"),
    "admin": ("北区行政楼南侧", "V3 以红砖深窗格替换浅灰长窗，牌坊旁可见落地的转角玻璃。"),
    "bozhi": ("博知堂弧墙", "V3 在红砖弧墙上用两排白边圆窗替换了原先从屋檐垂下的外凸砖肋。"),
    "chunhui": ("春晖广场", "V3 将窄玻璃连桥改成弧形玻璃大厅，由白柱挑起，下方留出穿行门洞。"),
    "boshi": ("博识楼入口", "V3 把平齐的底层窗墙打开为白柱支撑的穿行门廊，上方连续窗带贯通入口。"),
    "wuyun": ("舞韵楼临街立面", "V3 以深色贯通幕墙替换沿街红砖小窗，底部露出连续的浅色柱线。"),
    "theatre": ("新星剧场", "V3 将浅色折顶厅体改为低平的红砖体量，入口集中在临路的大面积玻璃中。"),
    "northeast": ("北区东北门", "V3 在下穿路两侧立起校名石柱，并在近处石柱脚下加设花池。"),
    "entryeast": ("北区东侧入口俯瞰", "V3 在下穿路两侧的地面辅道入口增加成对校名柱，右侧可见独立的门卫设施。"),
    "adminfront": ("北区行政大楼北门", "V3 用红砖深窗格替换浅灰横窗，画面中央增加挑高玻璃入口和金字门头。"),
    "northcourt": ("北区弧形门廊", "V3 将画面左侧原本被树遮住的建筑入口改为弧形玻璃体量和可穿行的白柱门廊。"),
    "silver": ("智远楼旁林荫路", "V3 将路口的细杆路灯换为深色多头灯，近处灯与远处两侧灯列可同时看到。"),
    "dining": ("南区食堂组团侧面", "V3 以红砖弧墙替换浅灰直墙和成排横窗，弧形墙脚随步道转弯。"),
    "gym": ("南区体育馆与池区", "V3 将体育馆浅色通窗墙改为较完整的灰白墙体，屋角增加前后错落的立面。"),
    "pool": ("南区池区俯瞰", "池区后方的南区跑道旁，V3 将平直顶棚改为分段起伏的白色看台篷。"),
    "dorm": ("南区宿舍街侧", "V3 把连续的横向白栏改成逐户窗、局部凸阳台与外挂机位，并露出贴地的入口台阶。"),
    "northground": ("北区田径场远望", "V3 把远端看台改成有红框支撑的直檐段，两端可辨蓝色席位。"),
    "pond": ("北区池塘", ""),
    "blocks": ("南区宿舍俯瞰", "V3 以砖色山墙和分户开窗替换成排的白色通长栏带，楼间仍可从空中看清。"),
    "field": ("南区田径场", "V3 将跑道对面的看台平顶改成数段起伏的白篷，中央显出一片暖色座席。"),
    "dusk": ("钟塔与广场暮景", "V3 在画面左下露出白墙包围的红砖厅堂入口，广场铺地沿钟塔侧向楼前延伸。"),
    "around": ("校区总览", ""),
    "autumn": ("秋季林荫路", ""),
    "junction": ("南区道路交叉口", ""),
    "rain": ("石榴籽广场雨景", ""),
    "bocai": ("博才楼", ""),
    "sixth": ("北区六食堂", ""),
    "bridge": ("北区池塘桥", ""),
    "southstand": ("南区田径场看台", "V3 把通长平顶换成并排的弧形白篷，篷下可见三角桁架和分段台阶。"),
    "northstand": ("北区田径场看台", "V3 将中央开敞座席区改成红砖框起的浅色主席台墙，两侧重排蓝色与暖色座席。"),
    "football": ("北区小足球场", "V3 将整片浅灰网球场区重排为四片蓝底红边的小足球场，中央留出两块绿色球场。"),
    "wind": ("风雨球场", "V3 将棚内直排支柱改为斜撑，棚底露出梁格，场地分为蓝色球面与红色中道。"),
    "windair": ("风雨球场俯瞰", "V3 加高白色弧顶，并以斜撑把开敞棚体连到地面球场两侧。"),
    "dining6": ("北区六食堂", "V3 将三层横条分格窗改成整片蓝玻璃幕墙，底层入口退到白柱后。"),
    "dining5": ("北区五食堂", ""),
    "bozhientry": ("博知堂弧墙近景", "V3 把弧墙外侧的竖砖肋改成嵌入墙体的两排白边圆窗。"),
    "gymfront": ("南区体育馆入口", ""),
    "gymroof": ("南区体育馆屋顶", ""),
    "chunhuiair": ("春晖广场俯瞰", ""),
    "books": ("馆间连廊", ""),
    "island": ("梦云湖圆台近景", ""),
    "skyline": ("南区天际线", ""),
}

KEY = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_-]*\Z")
SOF_MARKERS = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
               0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}


def metadata(path):
    data = {key: {"title": title, "description": description}
            for key, (title, description) in CAPTIONS.items()}
    if path is None:
        return data
    overrides = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(overrides, dict):
        raise ValueError("--metadata 必须是以镜头名为键的 JSON 对象")
    for key, fields in overrides.items():
        if not KEY.fullmatch(key) or not isinstance(fields, dict) or not fields:
            raise ValueError(f"--metadata 项格式有误：{key!r}")
        entry = data.setdefault(key, {})
        for field, value in fields.items():
            if field not in ("title", "description") or not isinstance(value, str) or not value.strip():
                raise ValueError(f"--metadata {key}.{field} 必须为有效的标题或说明字符串")
            entry[field] = value.strip()
    return data


def frames(directory):
    if not directory.is_dir():
        raise ValueError(f"静帧目录不存在：{directory}")
    return {path.stem: path for path in directory.glob("*.jpg")
            if KEY.fullmatch(path.stem) and path.is_file()}


def has_caption(entry):
    return bool(entry.get("title") and entry.get("description"))


def select_views(before, after, requested, captions):
    if requested is not None:
        keys = [key.strip() for key in requested.split(",")]
        if any(not KEY.fullmatch(key) for key in keys):
            raise ValueError("--views 需要逗号分隔的镜头名，例如 gate,lake")
        if len(set(keys)) != len(keys):
            raise ValueError("--views 包含重复镜头名")
        missing = [key for key in keys if key not in before or key not in after]
        if missing:
            raise ValueError("以下镜头缺少 V2 或 V3 静帧：" + "、".join(missing))
        incomplete = [key for key in keys if not has_caption(captions.get(key, {}))]
        if incomplete:
            raise ValueError("请用 --metadata 提供以下镜头的标题和可见差异：" + "、".join(incomplete))
        return keys
    prior = dict.fromkeys((*PREFERRED, *captions))
    keys = [key for key in prior if key in before and key in after
            and has_caption(captions.get(key, {}))]
    if not keys:
        raise ValueError("两个目录没有可用的同名镜头。自定义镜头需在 --metadata 中提供标题和说明")
    return keys[:16]


def jpeg_dimensions(data):
    """Read dimensions from a JPEG frame header before the first image scan."""
    if not data.startswith(b"\xff\xd8") or not data.endswith(b"\xff\xd9"):
        raise ValueError("文件不是完整的 JPEG")
    cursor = 2
    dimensions = None
    while cursor < len(data) - 2 and data[cursor] == 0xFF:
        while cursor < len(data) and data[cursor] == 0xFF:
            cursor += 1
        if cursor + 2 >= len(data):
            break
        marker = data[cursor]
        length = int.from_bytes(data[cursor + 1:cursor + 3], "big")
        if length < 2 or cursor + 1 + length >= len(data):
            break
        if marker in SOF_MARKERS and length >= 8:
            height = int.from_bytes(data[cursor + 4:cursor + 6], "big")
            width = int.from_bytes(data[cursor + 6:cursor + 8], "big")
            dimensions = width, height
        if marker == 0xDA and dimensions:
            return dimensions
        cursor += 1 + length
    raise ValueError("无法读取 JPEG 图像帧头")


def jpeg_source(path):
    data = path.read_bytes()
    try:
        width, height = jpeg_dimensions(data)
    except ValueError as error:
        raise ValueError(f"{path}：{error}") from error
    if not width or not height or width * 9 != height * 16:
        raise ValueError(f"{path}：应为 16:9 静帧，实际为 {width}×{height}")
    return "data:image/jpeg;base64," + base64.b64encode(data).decode("ascii")


HTML = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy"
      content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>同机位对照｜西南民族大学航空港校区</title>
<style>
  :root {
    color-scheme: light;
    --paper: #f2f5f3;
    --ink: #162820;
    --quiet: #465d54;
    --rule: #b9c9c1;
    --accent: #215745;
    --frame: #172721;
    font-family: system-ui, "PingFang SC", "Microsoft YaHei", sans-serif;
    background: var(--paper);
    color: var(--ink);
  }
  * { box-sizing: border-box; }
  body { margin: 0; }
  main { max-width: min(1390px, max(900px, 122vh)); margin: auto; padding: clamp(16px, 3vw, 44px); }
  header { display: flex; flex-wrap: wrap; align-items: end; justify-content: space-between; gap: .5rem 2rem; }
  h1 { margin: 0; font-size: clamp(1.9rem, 4vw, 3rem); font-weight: 720; line-height: 1.12; letter-spacing: .045em; }
  .campus { margin: 0 0 .55rem; font-size: .87rem; letter-spacing: .07em; color: var(--quiet); }
  .purpose { margin: .15rem 0 0; font-size: .9rem; line-height: 1.55; color: var(--quiet); }
  nav {
    display: grid;
    grid-template-columns: max-content minmax(0, 1fr) max-content;
    align-items: center;
    gap: .5rem;
    border-block-start: 1px solid var(--rule);
    margin-block: clamp(14px, 2.1vw, 24px) 12px;
    padding-block-start: 12px;
  }
  select, button {
    color: inherit;
    font: inherit;
    background: transparent;
    border: 1px solid var(--rule);
    border-radius: 5px;
    min-height: 44px;
  }
  button { cursor: pointer; padding: .45rem .8rem; white-space: nowrap; }
  button:disabled { cursor: default; opacity: .46; }
  select { width: 100%; min-width: 0; padding-inline: .65rem; cursor: pointer; }
  :is(button, select, input):focus-visible { outline: 3px solid var(--accent); outline-offset: 3px; }
  @media (hover: hover) {
    button:not(:disabled):hover { background: #e0ebe5; border-color: var(--accent); }
  }
  figure { margin: 0; }
  .stage {
    position: relative;
    width: 100%;
    aspect-ratio: 16 / 9;
    background: var(--frame);
    border-radius: 4px;
    overflow: hidden;
    isolation: isolate;
    touch-action: pan-y;
    touch-action: pan-y pinch-zoom;
    cursor: ew-resize;
    user-select: none;
    -webkit-user-select: none;
    --split: 50%;
  }
  .stage img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: contain; pointer-events: none; }
  .frame-v2 { clip-path: inset(0 calc(100% - var(--split)) 0 0); }
  .divider {
    position: absolute;
    z-index: 1;
    inset: 0 auto 0 var(--split);
    width: 2px;
    transform: translateX(-50%);
    background: #fff;
    box-shadow: 0 0 0 1px #16282080;
    pointer-events: none;
  }
  .divider::after {
    content: "‹  ›";
    display: grid;
    place-items: center;
    position: absolute;
    inset: 50% auto auto 50%;
    transform: translate(-50%, -50%);
    width: 40px;
    height: 40px;
    border: 2px solid #fff;
    border-radius: 50%;
    background: #162820;
    color: #fff;
    font-size: 23px;
    line-height: 1;
  }
  .controls { display: grid; grid-template-columns: max-content minmax(0, 1fr) max-content; align-items: center; gap: .55rem; margin-top: 10px; }
  .scrub { display: flex; align-items: center; gap: .55rem; min-width: 0; }
  input[type="range"] { flex: 1; width: 100%; min-width: 0; height: 44px; margin: 0; accent-color: var(--accent); cursor: ew-resize; }
  .preset[aria-pressed="true"] { background: #dbeae2; border-color: #588370; font-weight: 650; }
  .preset { font-size: .88rem; }
  figcaption { display: flex; align-items: baseline; flex-wrap: wrap; gap: .35rem 1.4rem; padding: 12px 0; }
  h2 { margin: 0; font-size: clamp(1.2rem, 2.3vw, 1.55rem); line-height: 1.35; }
  #description { margin: 0; line-height: 1.6; font-size: .96rem; color: var(--quiet); overflow-wrap: anywhere; }
  .help { margin: 0; padding-top: 10px; border-top: 1px solid var(--rule); font-size: .8rem; line-height: 1.55; color: var(--quiet); }
  #loading { margin: 0; padding: .9rem; color: #fff; font-size: .9rem; }
  #status { margin: 0; color: #7e322d; }
  [hidden] { display: none !important; }
  @media (max-width: 560px) {
    main { padding-inline: 12px; }
    header { display: block; }
    .purpose { margin-top: .6rem; }
    nav, .controls { gap: .35rem; }
    button { padding-inline: .55rem; }
    .preset { font-size: .79rem; }
    .scrub { gap: .35rem; }
    .divider::after { width: 34px; height: 34px; }
  }
  @media (max-width: 360px) {
    .controls { grid-template-columns: 1fr 1fr; }
    .scrub { grid-column: 1 / -1; grid-row: 2; }
  }
  @media (orientation: landscape) and (max-height: 540px) {
    main { padding-block: 12px; }
    .stage, .controls, figcaption { max-width: 138vh; margin-inline: auto; }
    h1 { font-size: 1.7rem; }
  }
</style>
</head>
<body>
<main>
  <header>
    <div>
      <p class="campus">西南民族大学航空港校区</p>
      <h1>同机位对照</h1>
    </div>
    <p class="purpose">两轮建模渲染静帧，用于核对校园地标、建筑轮廓与场地布局的改动。</p>
  </header>
  <noscript><p>请在浏览器启用 JavaScript，以拖动分隔线并切换机位。</p></noscript>
  <nav aria-label="切换机位">
    <button id="previous" type="button" disabled>上一处</button>
    <select id="stations" aria-label="选择机位"></select>
    <button id="next" type="button" disabled>下一处</button>
  </nav>
  <figure>
    <div class="stage" id="stage">
      <p id="loading">正在读取对照静帧。</p>
      <div class="divider" id="divider" aria-hidden="true" hidden></div>
    </div>
    <div class="controls" role="group" aria-label="版本显示">
      <button class="preset" id="v2" type="button" aria-pressed="false" disabled>V2 精修版</button>
      <div class="scrub">
        <input id="split" type="range" min="0" max="100" step="1" value="50"
               aria-label="对照分隔线" aria-describedby="help" disabled>
        <button class="preset" id="half" type="button" aria-pressed="true" disabled>对半</button>
      </div>
      <button class="preset" id="v3" type="button" aria-pressed="false" disabled>V3 实景校准版</button>
    </div>
    <figcaption aria-live="polite" aria-atomic="true">
      <h2 id="station-title"></h2>
      <p id="description"></p>
    </figcaption>
  </figure>
  <p id="status" role="status" hidden></p>
  <p class="help" id="help">在图上左右拖动，左侧为 V2，右侧为 V3。也可聚焦滑杆后按方向键，或点版本名称看完整画面。</p>
</main>
<script type="application/json" id="data">
__STATIONS__
</script>
<script>
  "use strict";
  const find = id => document.getElementById(id);
  const views = JSON.parse(find("data").textContent);
  const stations = find("stations");
  const stage = find("stage");
  const divider = find("divider");
  const split = find("split");
  const previous = find("previous");
  const next = find("next");
  const v2 = find("v2");
  const half = find("half");
  const v3 = find("v3");
  const status = find("status");
  let selected = 0;
  let displayed = -1;
  let drag = null;
  let loadNumber = 0;

  for (const [index, view] of views.entries()) {
    const option = document.createElement("option");
    option.value = String(index);
    option.textContent = `${index + 1} / ${views.length}　${view.title}`;
    stations.append(option);
  }

  function setSplit(value) {
    const percent = Math.round(Math.max(0, Math.min(100, value)));
    split.value = percent;
    stage.style.setProperty("--split", percent + "%");
    divider.hidden = displayed === -1 || percent === 0 || percent === 100;
    v2.setAttribute("aria-pressed", String(percent === 100));
    half.setAttribute("aria-pressed", String(percent === 50));
    v3.setAttribute("aria-pressed", String(percent === 0));
    const label = percent === 100 ? "完整 V2 精修版" : percent === 0 ? "完整 V3 实景校准版"
      : `左侧 V2 百分之 ${percent}，右侧 V3 百分之 ${100 - percent}`;
    split.setAttribute("aria-valuetext", label);
  }

  function updateNav(index) {
    selected = index;
    stations.value = String(index);
    previous.disabled = index === 0;
    next.disabled = index === views.length - 1;
  }

  function loadImage(source, title, version, className) {
    const img = new Image();
    img.alt = title + "，" + version;
    img.className = className;
    img.draggable = false;
    return new Promise((resolve, reject) => {
      img.onload = () => resolve(img);
      img.onerror = reject;
      img.src = source;
    });
  }

  async function show(index) {
    if (index < 0 || index >= views.length) return;
    const currentLoad = ++loadNumber;
    updateNav(index);
    status.hidden = true;
    const view = views[index];
    try {
      const [oldImage, newImage] = await Promise.all([
        loadImage(view.before, view.title, "V2 精修版", "frame-v2"),
        loadImage(view.after, view.title, "V3 实景校准版", "frame-v3"),
      ]);
      if (currentLoad !== loadNumber) return;
      stage.replaceChildren(newImage, oldImage, divider);
      displayed = index;
      find("station-title").textContent = view.title;
      find("description").textContent = view.description;
      for (const control of [v2, v3, half, split]) control.disabled = false;
      setSplit(Number(split.value));
    } catch {
      if (currentLoad !== loadNumber) return;
      if (displayed >= 0) updateNav(displayed);
      else find("loading").hidden = true;
      status.textContent = `${view.title}的静帧无法打开，请用原始 JPG 重新生成此文件。`;
      status.hidden = false;
    }
  }

  const dragAt = event => {
    const rect = stage.getBoundingClientRect();
    setSplit(100 * (event.clientX - rect.left) / rect.width);
  };
  stage.addEventListener("pointerdown", event => {
    if (event.button !== 0 || !event.isPrimary || displayed < 0) return;
    // Let a vertical touch gesture scroll without shifting the divider first.
    drag = {id: event.pointerId, x: event.clientX, y: event.clientY, active: event.pointerType !== "touch"};
    stage.setPointerCapture(event.pointerId);
    if (drag.active) dragAt(event);
  });
  stage.addEventListener("pointermove", event => {
    if (!drag || drag.id !== event.pointerId) return;
    const horizontal = Math.abs(event.clientX - drag.x);
    const vertical = Math.abs(event.clientY - drag.y);
    if (horizontal > 6 && horizontal > vertical) drag.active = true;
    if (drag.active) dragAt(event);
  });
  stage.addEventListener("pointerup", event => {
    if (!drag || drag.id !== event.pointerId) return;
    if (drag.active || Math.hypot(event.clientX - drag.x, event.clientY - drag.y) <= 6) dragAt(event);
    drag = null;
  });
  for (const type of ["pointercancel", "lostpointercapture"]) {
    stage.addEventListener(type, event => {
      if (drag?.id === event.pointerId) drag = null;
    });
  }
  split.addEventListener("input", () => setSplit(Number(split.value)));
  v2.addEventListener("click", () => setSplit(100));
  v3.addEventListener("click", () => setSplit(0));
  half.addEventListener("click", () => setSplit(50));
  previous.addEventListener("click", () => show(selected - 1));
  next.addEventListener("click", () => show(selected + 1));
  stations.addEventListener("change", () => show(Number(stations.value)));
  setSplit(50);
  show(0);
</script>
</body>
</html>
"""


def write_comparison(output, keys, before, after, captions):
    if output.suffix.lower() != ".html":
        raise ValueError("--output 需要 .html 文件路径")
    views = [
        {"key": key, **captions[key],
         "before": jpeg_source(before[key]), "after": jpeg_source(after[key])}
        for key in keys
    ]
    # A caption is plain text even if it contains a literal HTML end tag.
    payload = json.dumps(views, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            dir=output.parent, prefix=f".{output.name}.", delete=False, mode="w", encoding="utf-8"
        ) as file:
            temporary = Path(file.name)
            head, tail = HTML.split("__STATIONS__", 1)
            file.write(head)
            file.write(payload)
            file.write(tail)
        temporary.replace(output)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description="用同机位的 V2/V3 JPEG 静帧生成单文件离线对照页。")
    parser.add_argument("--before", type=Path, required=True, help="V2 精修版静帧目录，按镜头名保存 .jpg")
    parser.add_argument("--after", type=Path, required=True, help="V3 实景校准版静帧目录")
    parser.add_argument("--output", type=Path, required=True, help="生成的 .html 文件")
    parser.add_argument("--views", help="按所需顺序填写逗号分隔的镜头名。缺省选至多 16 个共有机位")
    parser.add_argument("--metadata", type=Path, help='UTF-8 JSON，例如 {"gate":{"title":"南大门","description":"可见的改动。"}}')
    args = parser.parse_args()
    try:
        captions = metadata(args.metadata)
        before = frames(args.before)
        after = frames(args.after)
        keys = select_views(before, after, args.views, captions)
        write_comparison(args.output, keys, before, after, captions)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(f"已生成 {args.output}（{len(keys)} 处机位）")
    print("机位顺序：" + ", ".join(keys))


if __name__ == "__main__":
    main()
