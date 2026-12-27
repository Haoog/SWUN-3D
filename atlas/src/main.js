import { loadGzipJson, loadScene, validateScene } from '../../viewer/src/model.js';
import { AtlasCamera } from './camera.js';
import { bindBuildingPicking } from './picking.js';
import { mountIcons, icon } from './icons.js';
import { createLabels } from './labels.js';
import { createMaps } from './map.js';
import { createNavigation } from './navigation.js';
import { categories, legacyDormIds } from './places.js';
import { Tour } from './tour.js';
import { createRenderer, lightProfiles } from './render.js';
import { filmNavigation } from './film.js';
import { seasons } from './atmosphere.js';
import { createRoomMap } from './room-map.js';
import { createRoomScene } from './room-render.js';
import { createRoomCache, roomEntries } from './rooms.js';
import { createLoaderView } from './loader.js';

const $ = (selector) => document.querySelector(selector);
const root = $('#atlas');
const canvas = $('#scene');
const loading = $('#loading');
const media = matchMedia('(prefers-reduced-motion: reduce)');
const announcement = $('#announcement');
const firstHintKey = 'swun-atlas-first-hint-seen';
const blockInput = (el) => el instanceof HTMLElement &&
  Boolean(el.closest('input, textarea, select, [contenteditable="true"]'));

const evidenceByPlace = {
  gate: { label:'模型参考', note:'南门的名称、门楼构成与当前外观未在本次公开文本核查中确认。', tone:'approximate',
    description:'南门入口场景。沿校园主轴可前往腾飞广场，门楼细节按模型近似。' },
  plaza: { label:'公开资料校准', note:'腾飞广场名称见校方校园相册，当前雕塑、旗台与铺装按模型近似。', tone:'verified-old',
    description:'腾飞广场位于南门与图书馆南馆之间。名称已由校方公开页面校准，当前景观细节按模型近似。' },
  ginkgo: { label:'公开资料校准', note:'金杏大道名称及二、三食堂位于其南侧已由校方页面确认。', tone:'verified',
    description:'金杏大道连接南区生活带。道路名称及与二、三食堂的南北关系已确认，路面与植物按模型近似。' },
  lake: { label:'公开资料校准', note:'梦云湖名称见校方校园相册，当前水岸、桥体与植被按模型近似。', tone:'verified-old',
    description:'梦云湖是南北校区之间的景观节点。名称已由校方公开页面校准，当前湖岸与桥体按模型近似。' },
  zhiyuan: { label:'名称与用途已确认', note:'智远楼为教学楼，善学堂位于一层临湖侧，当前立面细节按模型近似。', tone:'verified',
    description:'智远楼位于梦云湖旁、南北校区之间。善学堂在一层临湖侧，室内空间为示意，外立面按模型近似。' },
};

const evidenceFor = (place) => evidenceByPlace[place.id] ?? {
  label:'模型近似', note:'公开资料未覆盖当前外观细节，地点位置与形貌按项目模型表达。', tone:'approximate',
  description:place.description,
};

function createApp(atlas) {
  const places = new Map(atlas.places.map((place) => [place.id,place]));
  const ordered = [...places.keys()];
  const labels = createLabels($('#world-labels'),atlas.places,selectPlace);
  const map = createMaps(atlas,(id) => {
    $('#map-dialog').close();
    selectPlace(id);
  }, evidenceFor);
  const navigation = createNavigation(atlas);
  const indoor = new Map((atlas.rooms ?? []).map((room) => [room.id,room]));
  const roomByPlace = new Map(Object.entries(roomEntries).map(([id,room]) => [room.placeId,{id,...room}]));
  const roomMap = createRoomMap($('#room-map'));
  const roomCache = createRoomCache(
    ({id}) => {
      const inline = document.getElementById(`room-${id}-data`);
      if (inline) return loadScene(inline.textContent.trim());
      const record = indoor.get(id);
      if (!record?.url) throw new Error(`${record?.name ?? id}的室内资源地址缺失。`);
      return loadSceneUrl(record.url, record.sha256, `${record.name}室内场景`);
    },
    createRoomScene,
  );
  const film = __ATLAS_MOVIES__ && $('#film');
  const filmDialog = __ATLAS_MOVIES__ && $('#film-dialog');
  const placeDialog = $('#place-dialog');
  let active = places.get('gate');
  let world, camera, picking, available = false;
  let width = 1, height = 1;
  let frame = 0, waterTimer = 0, noticeTimer = 0;
  let tour = null;
  const progress = $('#tour-meter');
  const altitude = $('#altitude');
  let popover = '';
  let labelsEnabled = true, cityEnabled = true, animated = !media.matches;
  let currentLight = 'day', currentSeason = 'summer', immersive = false, observing = false;
  let roomRequest = null;
  const touchPointers = new Map();
  const touchTimers = new Map();

  function writeNotice(message) {
    const notice = $('#notice');
    notice.textContent = message;
    notice.hidden = false;
    clearTimeout(noticeTimer);
    noticeTimer = setTimeout(() => { notice.hidden = true; },5000);
  }

  function showFirstHint() {
    try {
      if (localStorage.getItem(firstHintKey)) return;
      localStorage.setItem(firstHintKey,'1');
    } catch { /* Private or file-based pages can deny storage. */ }
    writeNotice('拖动查看，点楼体看介绍；按 G 飞行，按 T 开始自动巡游，也可以打开校园地图。');
  }

  function press(action, active) {
    root.querySelectorAll(`[data-action="${action}"][aria-pressed]`).forEach((button) =>
      button.setAttribute('aria-pressed',String(active)));
  }

  function modeUI() {
    const mode = camera?.mode ?? 'orbit';
    root.dataset.mode = mode;
    root.dataset.observation = String(observing);
    $('#observation-ui').hidden = !observing;
    for(const button of root.querySelectorAll('[data-action="walk-here"]')) {
      button.innerHTML=mode==='walk'?icon('reset')+'回到起点':icon('walk')+'到这里步行';
    }
    press('orbit',mode==='orbit');
    press('walk',mode==='walk');
    press('fly',mode==='fly');
    press('observation',observing);
    const hints = mode==='fly'
      ? 'WASD 平移 <i></i> Q 降 E 升 <i></i> Shift 加速 <i></i> 拖动转向'
      : mode==='walk'
      ? 'WASD 移动 <i></i> 拖动转头'
      : '拖动旋转 <i></i> 滚轮缩放';
    $('#controls-hint').innerHTML = hints;
    labels.measure();
  }

  function placeUI() {
    const group = categories[active.category];
    const evidence = evidenceFor(active);
    const category = $('#place-category');
    category.lastElementChild.textContent = group.name;
    category.style.setProperty('--accent',group.color);
    const evidenceEl = $('#place-evidence');
    evidenceEl.textContent = evidence.label;
    evidenceEl.dataset.tone = evidence.tone;
    evidenceEl.title = evidence.note;
    $('#place-name').textContent = active.name;
    $('#place-description').textContent = evidence.description;
    $('.sightline').dataset.placeId = active.id;
    placeDialog.dataset.placeId = active.id;
    map.select(active.id);
    const entry = roomByPlace.get(active.id);
    for (const button of root.querySelectorAll('.room-entry')) {
      button.hidden = !entry;
      if (entry) {
        button.innerHTML = icon('door')+entry.button;
        button.disabled = !indoor.has(entry.id);
        button.title = button.disabled ? '此室内场景未随网页打包' : entry.button;
      }
    }
    $('#room-unavailable').hidden = !entry || indoor.has(entry.id);
    $('#north-library-link').hidden = active.id!=='south-lib';
    labels.measure();
  }

  function invalidate() {
    if (!available || frame) return;
    clearTimeout(waterTimer);
    frame = requestAnimationFrame(draw);
  }

  function draw(now) {
    frame = 0;
    if (!available || document.hidden) return;
    if (tour?.tick(now)) visitStop();
    if (tour && !tour.paused) progress.value = tour.progress;
    const moving = !roomRequest && camera.update(now,tour?.elapsed);
    if (camera.mode==='fly') {
      const height = Math.round(camera.drone.position.z)+' m';
      if (altitude.textContent!==height) altitude.textContent = height;
    }
    const motion = drawScene(now);
    if (camera.room) roomMap.point(...camera.mapPoint());
    else if (!roomRequest) {
      map.point(...camera.mapPoint());
      labels.draw(camera.camera,active.id,camera.mode,width,height,camera.distance());
    }
    if (tour ? !tour.paused : moving) invalidate();
    else if (motion && animated && !root.querySelector('dialog[open]')) {
      const idle=motion===2 ? (world.compact?48:33) : (world.compact?122:80);
      waterTimer = setTimeout(invalidate,Math.max(0,idle-(performance.now()-now)));
    }
  }

  function drawScene(now) {
    if (camera.room) {
      world.renderer.toneMappingExposure = camera.room.exposure;
      world.renderer.render(camera.room.scene,camera.camera);
      return false;
    }
    return world.render(camera,now,animated);
  }

  function resize() {
    if (!world) return;
    width = Math.max(1,root.clientWidth);
    height = Math.max(1,root.clientHeight);
    world.resize(width,height);
    camera.resize(width,height);
    if (popover) placePopover(popover);
    labels.measure();
    invalidate();
  }

  function selectPlace(id, automatic=false) {
    const next = places.get(id);
    if (!next) return;
    if (!automatic) stopTour();
    cancelInput();
    active = next;
    picking?.select(automatic || immersive ? undefined : id);
    placeUI();
    if (observing) camera?.observe(active,!automatic || !tour?.paused);
    else if (camera?.mode==='walk' && !automatic) camera.enterWalk(active);
    else if (camera?.mode==='fly' && !automatic) camera.enterFlight(active);
    else camera?.focus(active,!automatic || !tour?.paused);
    modeUI();
    announcement.textContent = `已选择${active.name}`;
    invalidate();
  }

  function walkAt(restore=false) {
    if (!camera) return;
    if (placeDialog.open) placeDialog.close();
    stopTour();
    cancelInput();
    camera.enterWalk(active,restore);
    modeUI();
    announcement.textContent = `在${active.name}附近步行`;
    invalidate();
  }

  function roomUI(context,entry = null,room = null) {
    const outside = context==='outdoor';
    const entering = context==='entering';
    root.dataset.context = context;
    $('#room-ui').hidden = outside;
    $('#room-loading').hidden = !entering;
    $('.room-return').lastChild.textContent = entering ? '取消进入' : '返回校园';
    canvas.setAttribute('aria-label',outside ? '航空港校区三维场景' : (room?.meta.name ?? entry?.title ?? '室内场景'));
    canvas.setAttribute('aria-describedby',outside ? 'controls-hint' : 'room-keys');
    if (entry) {
      $('#room-building').textContent = entry.building;
      $('#room-name').textContent = entry.title;
    }
    if (room) {
      $('#room-intro').textContent = room.meta.id==='reading'
        ? '沿着长桌走向弧窗，看看窗外的树影。'
        : room.meta.intro;
      roomMap.layout(room.meta);
    }
    modeUI();
  }

  async function enterRoom() {
    const entry = roomByPlace.get(active.id);
    const meta = entry && indoor.get(entry.id);
    if (!available || !meta || roomRequest || camera.room) return;
    stopTour();
    cancelInput();
    if (popover) showPopover('');
    if (placeDialog.open) placeDialog.close();
    camera.motion = null;
    const request = { entry };
    roomRequest = request;
    roomUI('entering',entry);
    $('.room-return').focus({preventScroll:true});
    try {
      const room = await roomCache.open(meta);
      if (roomRequest!==request || !room) return;
      camera.enterRoom(room);
      world.renderer.shadowMap.needsUpdate = true;
      roomUI('room',entry,room);
      roomRequest = null;
      announcement.textContent = `已进入${entry.title}，按 Esc 返回校园`;
      invalidate();
    } catch (error) {
      if (roomRequest!==request) return;
      console.error(error);
      leaveRoom();
      writeNotice('室内场景未能打开，已返回校园。');
    }
  }

  function leaveRoom() {
    if (!roomRequest && !camera?.room) return;
    roomCache.cancel();
    roomRequest = null;
    cancelInput();
    if (camera.room) {
      camera.exitRoom();
      world.setLight(currentLight);
      world.renderer.shadowMap.needsUpdate = true;
    }
    roomUI('outdoor');
    const entry = $('.sightline .room-entry');
    (entry && !entry.hidden && !entry.disabled ? entry : canvas).focus({preventScroll:true});
    announcement.textContent = '已返回校园';
    invalidate();
  }

  function setSeason(season) {
    if(!seasons.includes(season))return;
    currentSeason=season;
    root.dataset.season=season;
    root.querySelectorAll('button[data-season]').forEach(button=>{
      button.setAttribute('aria-pressed',String(button.dataset.season===season));
    });
    if(currentLight==='rain' && season==='winter')setLight('day');
    world?.setSeason(season);
    invalidate();
  }

  function toggleImmersive() {
    immersive=!immersive;
    picking?.select(immersive || tour ? undefined : active.id);
    root.classList.toggle('immersive',immersive);
    $('#restore').hidden=!immersive;
    if(popover)showPopover('');
    canvas.focus({preventScroll:true});
    labels.measure();
    invalidate();
  }

  function setObservation(next) {
    if (!camera || roomRequest || camera.room || next===observing) return;
    stopTour();
    cancelInput();
    if (popover) showPopover('');
    observing=next;
    if (observing) {
      camera.observe(active,true);
      labels.setObservation(true);
      announcement.textContent=`真实观察${active.name}`;
    } else {
      labels.setObservation(false);
      camera.resetObservation(true);
      announcement.textContent='已退出真实观察，回到校园总览';
    }
    modeUI();
    labels.measure();
    invalidate();
  }

  function toggleObservation() {
    setObservation(!observing);
  }

  function setLight(light) {
    if (!Object.hasOwn(lightProfiles,light)) return;
    if(light==='rain' && currentSeason==='winter')setSeason('summer');
    currentLight = light;
    const symbol={day:'sun',dusk:'dusk',night:'moon',rain:'rain'}[light];
    root.querySelector('[data-action=lighting]').innerHTML=icon(symbol);
    root.dataset.light = light;
    root.querySelectorAll('[data-lighting]').forEach((button) => {
      button.setAttribute('aria-pressed',String(button.dataset.lighting===light));
    });
    world?.setLight(light);
    invalidate();
  }

  function visitStop() {
    selectPlace(tour.place,true);
    $('#tour-step').textContent = `${tour.index+1} / ${tour.stops.length}`;
    progress.value = tour.progress;
    progress.setAttribute('aria-valuetext',active.name);
    $('#tour-caption').textContent = `${active.name} · ${evidenceFor(active).label}`;
  }

  function tourUI() {
    const playing = tour && !tour.paused;
    press('tour',Boolean(playing));
    $('#tour-progress').hidden = !tour;
    const text = !tour ? '自动巡游' : playing ? '暂停巡游' : '继续巡游';
    const symbol = icon(!tour ? 'tour' : playing ? 'pause' : 'play');
    for (const button of root.querySelectorAll('[data-action=tour]')) {
      if (button.classList.contains('icon')) {
        button.setAttribute('aria-label',text);
        button.title = text;
        button.innerHTML = symbol;
      } else button.innerHTML = symbol+text;
    }
    if (tour) {
      for (const button of root.querySelectorAll('[data-theme]'))
        button.setAttribute('aria-pressed',String(button.dataset.theme===tour.theme));
      $('[data-action=speed]').textContent = tour.speed+'×';
    }
    labels.measure();
    invalidate();
  }

  function stopTour() {
    if (!tour) return;
    tour = null;
    camera.motion = null;
    tourUI();
  }

  function toggleTour() {
    if (!available || roomRequest || camera.room) return;
    if (tour) tour.pause(!tour.paused);
    else {
      tour = new Tour();
      const current = tour.stops.indexOf(active.id);
      if (current>0) tour.step(current);
      visitStop();
    }
    tourUI();
  }

  function pauseTour() {
    if (tour && !tour.paused) {
      tour.pause(true);
      tourUI();
    }
  }

  function placePopover(id) {
    const trigger = root.querySelector(`[data-action="${id}"]`);
    const popup = document.getElementById(id);
    const rootRect = root.getBoundingClientRect();
    const rect = trigger.getBoundingClientRect();
    if (popup.hidden) return;
    popup.style.right = 'auto';
    popup.style.left = `${Math.max(8,Math.min(rootRect.width-popup.offsetWidth-8,rect.right-rootRect.left-popup.offsetWidth/2))}px`;
    popup.style.top = `${rect.bottom-rootRect.top+7}px`;
  }

  function showPopover(id) {
    popover = id===popover ? '' : id;
    for (const key of ['lighting','more']) {
      const open = key===popover;
      document.getElementById(key).hidden = !open;
      root.querySelector(`[data-action="${key}"]`).setAttribute('aria-expanded',String(open));
      if (open) placePopover(key);
    }
    labels.measure();
    invalidate();
  }

  function cancelInput() {
    picking?.cancel();
    camera?.clearKeys();
    for (const timer of touchTimers.values()) clearTimeout(timer);
    touchTimers.clear();
    for (const [button,id] of touchPointers) {
      if (button.hasPointerCapture(id)) button.releasePointerCapture(id);
      button.classList.remove('held');
    }
    touchPointers.clear();
  }

  function showDialog(id) {
    const dialog = document.getElementById(id+'-dialog');
    if (dialog.open) return;
    pauseTour();
    cancelInput();
    if (popover) showPopover('');
    dialog.showModal();
    if (id==='map') {
      if (!matchMedia('(pointer: coarse)').matches) map.focus();
    }
    if (id==='place') {
      const evidence = evidenceFor(active);
      $('#detail-title').textContent = active.name;
      $('#detail-category').textContent = categories[active.category].name;
      $('#detail-evidence').textContent = `${evidence.label} · ${evidence.note}`;
      $('#detail-evidence').dataset.tone = evidence.tone;
      $('#detail-description').textContent = evidence.description;
    }
    if (__ATLAS_MOVIES__ && id==='film') cinema.open();
  }

  function saveSnapshot() {
    if (!available) return;
    const title = camera.room?.meta.name ?? active.name;
    drawScene(performance.now());
    canvas.toBlob((blob) => {
      if (!blob) {
        writeNotice('截图未保存，请再试一次。');
        return;
      }
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `漫游民大-${title}-${new Date().toISOString().slice(0,10)}.png`;
      link.click();
      setTimeout(() => URL.revokeObjectURL(url),5000);
      writeNotice('已生成场景截图');
    },'image/png');
  }

  async function fullscreen() {
    try {
      if (document.fullscreenElement) await document.exitFullscreen();
      else if (root.requestFullscreen) await root.requestFullscreen();
      else writeNotice('当前浏览器不支持网页全屏。');
    } catch {
      writeNotice('浏览器未能进入全屏。');
    }
  }

  const actions = {
    orbit:() => {
      if (observing) {
        toggleObservation();
        return;
      }
      stopTour();
      cancelInput();
      if (camera?.mode==='fly') camera.leaveFlight();
      else if (camera?.mode==='walk') camera.leaveWalk();
      modeUI();
    },
    fly:() => {
      if (!camera || camera.mode==='fly' || camera.room || roomRequest) return;
      if (observing) setObservation(false);
      stopTour();
      cancelInput();
      camera.enterFlight();
      announcement.textContent = '自由飞行，Q 下降，E 上升，拖动转向';
      modeUI();
    },
    walk:() => {
      if (observing) setObservation(false);
      if (camera?.mode!=='walk') walkAt(true);
    },
    'walk-here':() => walkAt(false),
    'room-enter':enterRoom,
    'room-exit':leaveRoom,
    'north-library':() => {
      if (placeDialog.open) placeDialog.close();
      selectPlace(roomEntries.reading.placeId);
      const entry = $('.sightline .room-entry');
      (entry.disabled ? canvas : entry).focus({preventScroll:true});
    },
    'room-reset':() => {
      cancelInput();
      camera?.resetRoomCamera();
      announcement.textContent = '已回到室内入口';
    },
    observation:toggleObservation,
    'observation-reset':() => {
      if (!observing || !camera) return;
      cancelInput();
      camera.observe(active,true);
      announcement.textContent=`已重新观察${active.name}`;
      invalidate();
    },
    prev:() => selectPlace(ordered[(ordered.indexOf(active.id)-1+ordered.length)%ordered.length]),
    next:() => selectPlace(ordered[(ordered.indexOf(active.id)+1)%ordered.length]),
    map:() => showDialog('map'),
    place:() => showDialog('place'),
    help:() => showDialog('help'),
    lighting:() => showPopover('lighting'),
    more:() => showPopover('more'),
    clear:toggleImmersive,
    animate:()=>{
      animated=!animated;
      press('animate',animated);
      writeNotice(animated?'已开启场景动态':'场景动态已暂停');
      invalidate();
    },
    labels:() => {
      labelsEnabled = !labelsEnabled;
      labels.setEnabled(labelsEnabled);
      press('labels',labelsEnabled);
      invalidate();
    },
    city:() => {
      if (camera?.mode==='walk') {
        writeNotice('步行时保留校外远景。');
        return;
      }
      cityEnabled = !cityEnabled;
      world?.setCity(cityEnabled);
      press('city',cityEnabled);
      invalidate();
    },
    tour:toggleTour,
    'tour-end':stopTour,
    'tour-prev':() => { if (tour) { tour.step(-1); visitStop(); } },
    'tour-next':() => { if (tour) { tour.step(1); visitStop(); } },
    speed:() => {
      if (!tour) return;
      tour.speed = tour.speed===2 ? .5 : tour.speed+.5;
      tourUI();
    },
    in:() => camera?.zoom(1.35),
    out:() => camera?.zoom(1/1.35),
    reset:() => {
      if (observing) {
        toggleObservation();
        return;
      }
      stopTour();
      cancelInput();
      camera?.reset();
      modeUI();
      announcement.textContent = '已回到校园总览';
    },
    top:() => {
      if (observing) setObservation(false);
      stopTour();
      cancelInput();
      camera?.reset(true);
      modeUI();
      announcement.textContent = '已切换正上方视角';
    },
    shot:saveSnapshot,
    full:fullscreen,
  };
  if (__ATLAS_MOVIES__) actions.film = () => showDialog('film');

  root.addEventListener('click',(event) => {
    const close = event.target.closest('[data-close]');
    const light = event.target.closest('[data-lighting]');
    const button = event.target.closest('[data-action]');
    if (close) {
      close.closest('dialog').close();
      return;
    }
    const season = event.target.closest('button[data-season]');
    if (season) {
      setSeason(season.dataset.season);
      return;
    }
    if (light) {
      setLight(light.dataset.lighting);
      return;
    }
    const theme = event.target.closest('[data-theme]')?.dataset.theme;
    if (theme && tour && theme!==tour.theme) {
      tour.choose(theme);
      visitStop();
      tourUI();
    }
    const action = button?.dataset.action;
    if (popover && action!==popover && action!=='lighting' && action!=='more' && !event.target.closest('.popover')) {
      showPopover('');
    }
    actions[action]?.();
    if (popover && button?.closest('.popover') && action!=='lighting' && action!=='more') showPopover('');
  });

  const keyboard = {
    KeyG:'fly', KeyT:'tour', KeyH:'clear', KeyM:'map', KeyL:'labels', KeyF:'full', Digit0:'reset', Numpad0:'reset',
    BracketLeft:'prev', BracketRight:'next', Equal:'in', NumpadAdd:'in',
    Minus:'out', NumpadSubtract:'out', KeyS:'shot',
  };
  window.addEventListener('keydown',(event) => {
    if(event.code==='Escape' && !root.querySelector('dialog[open]') && !popover && immersive) {
      event.preventDefault();
      toggleImmersive();
      return;
    }
    if (event.code==='Escape' && (roomRequest || camera?.room)) {
      event.preventDefault();
      leaveRoom();
      return;
    }
    if (event.code==='Escape' && popover) { showPopover(''); return; }
    if (event.metaKey || event.ctrlKey || event.altKey || root.querySelector('dialog[open]') || blockInput(event.target)) return;
    const {code} = event;
    if (roomRequest) return;
    if (tour && (code==='Escape' || (code==='Space' && !event.target.closest('button')))) {
      event.preventDefault();
      if (!event.repeat) code==='Escape' ? stopTour() : toggleTour();
      return;
    }
    if (camera?.key(code,true,false,event.repeat)) {
      picking?.cancel();
      if (!code.startsWith('Shift')) event.preventDefault();
      return;
    }
    if (camera?.room) {
      if (!event.repeat && (code==='Digit0' || code==='Numpad0')) {
        event.preventDefault();
        actions['room-reset']();
      }
      return;
    }
    if (camera?.keyboardOrbit(code,event.shiftKey)) {
      event.preventDefault();
      return;
    }
    const action = keyboard[code];
    if (action && !event.repeat) {
      actions[action]();
      event.preventDefault();
    }
  });
  window.addEventListener('keyup',({code}) => camera?.key(code,false));
  window.addEventListener('blur',cancelInput);
  document.addEventListener('visibilitychange',() => {
    cancelInput();
    if (document.hidden) pauseTour();
    else invalidate();
  });
  document.addEventListener('fullscreenchange',() => press('full',Boolean(document.fullscreenElement)));

  for (const button of root.querySelectorAll('[data-move]')) {
    const code = button.dataset.move;
    button.addEventListener('pointerdown',(event) => {
      if (touchPointers.has(button)) return;
      touchPointers.set(button,event.pointerId);
      button.setPointerCapture(event.pointerId);
      camera?.key(code,true,true);
      button.classList.add('held');
    });
    for (const event of ['lostpointercapture','pointerup','pointercancel']) {
      button.addEventListener(event,({pointerId}) => {
        if (touchPointers.get(button)!==pointerId) return;
        touchPointers.delete(button);
        camera?.key(code,false,true);
        button.classList.remove('held');
      });
    }
    button.addEventListener('click',(event) => {
      if (event.detail!==0 || touchPointers.has(button)) return;
      clearTimeout(touchTimers.get(code));
      camera?.key(code,true,true);
      touchTimers.set(code,setTimeout(() => {
        touchTimers.delete(code);
        if (!touchPointers.has(button)) camera?.key(code,false,true);
      },110));
    });
  }

  root.querySelectorAll('dialog').forEach((dialog) => {
    dialog.addEventListener('close',() => {
      if (__ATLAS_MOVIES__ && dialog===filmDialog && !filmDialog.open) film.pause();
      invalidate();
    });
    dialog.addEventListener('click',(event) => {
      if (event.target!==dialog) return;
      const {left,right,top,bottom} = dialog.getBoundingClientRect();
      const {clientX:x,clientY:y} = event;
      if (x<left || x>right || y<top || y>bottom) dialog.close();
    });
  });
  const filmPlace = id => Object.hasOwn(legacyDormIds,id) ? legacyDormIds[id] : id;
  const cinema = __ATLAS_MOVIES__ && filmNavigation(atlas,{get:id=>places.get(filmPlace(id))},({place,season,light})=>{
    if(!available)return;
    if(immersive)toggleImmersive();
    setSeason(season);
    setLight(light);
    actions.orbit();
    selectPlace(filmPlace(place));
    canvas.focus({preventScroll:true});
  });
  press('animate',animated);
  media.addEventListener('change',()=>{
    animated=!media.matches;
    press('animate',animated);
    invalidate();
  });
  new ResizeObserver(resize).observe(root);
  placeUI();
  return {
    start(data) {
      world = createRenderer(canvas,data,atlas);
      camera = new AtlasCamera(canvas,navigation,data.views,invalidate,stopTour,media,atlas.boundary);
      picking = bindBuildingPicking(canvas,atlas,world.scene,camera,{
        enabled:()=>available && !roomRequest && !camera.room && !popover && !immersive && !touchPointers.size,
        busy:()=>camera.motion || (tour && !tour.paused) || camera.keys.size || camera.taps.size,
        select:selectPlace,invalidate,
      });
      world.setSeason(currentSeason);
      world.setLight(currentLight);
      root.querySelector('[data-action="city"]').hidden = !world.hasCity;
      resize();
      camera.reset(false,false);
      modeUI();
      available = true;
      canvas.addEventListener('webglcontextlost',(event) => {
        event.preventDefault();
        available = false;
        stopTour();
        cancelInput();
        writeNotice('显卡连接中断，正在等待恢复。');
      });
      canvas.addEventListener('webglcontextrestored',() => {
        world.configureShadow();
        available = true;
        invalidate();
      });
      // Render before uncovering the canvas so the first visible frame is the campus.
      draw(performance.now());
      showFirstHint();
    },
    setQaPose(pose) {
      if (!available || !camera || camera.room) return false;
      if (placeDialog.open) placeDialog.close();
      if (popover) showPopover('');
      stopTour();
      cancelInput();
      observing = false;
      animated = false;
      if (!camera.setQaPose(pose)) return false;
      modeUI();
      draw(performance.now());
      return true;
    },
    qaInfo() {
      return {
        mode: camera?.mode ?? null,
        position: camera?.air.position.toArray() ?? null,
        fov: camera?.air.fov ?? null,
        width,
        height,
        trianglesInScene: atlas.trianglesInScene ?? null,
        places: atlas.places.length,
      };
    },
  };
}

function dismissLoader() {
  root.classList.add('is-ready');
  loading.classList.add('is-leaving');
  const finish = () => {
    loading.hidden = true;
    loading.classList.remove('is-leaving');
  };
  if (media.matches) finish();
  else window.setTimeout(finish, 420);
}

function failure(message,showMap) {
  root.classList.remove('is-ready');
  loading.hidden = false;
  loading.classList.remove('is-leaving');
  loading.classList.add('error');
  loading.querySelector('.loader-status').textContent = message;
  loading.querySelector('.load-track').hidden = true;
  const retry = document.createElement('button');
  retry.type = 'button';
  retry.textContent = '重新加载';
  retry.addEventListener('click', () => location.reload());
  loading.append(retry);
  if (showMap) {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'glass';
    button.dataset.action = 'map';
    button.textContent = '查看校园地图';
    if (__ATLAS_MOVIES__) {
      const watch=button.cloneNode();
      watch.dataset.action='film';
      watch.textContent='观看校园电影';
      loading.append(watch);
      $('#film-guide').hidden=true;
    }
    loading.append(button);
  }
}

async function decodeSky(jpeg, expected, onProgress) {
  if(!jpeg) return null;
  let source=jpeg;
  let objectUrl='';
  if(/^(?:\.\.\/|\.\/|\/|https?:)/.test(jpeg)) {
    const bytes=await fetchAsset(jpeg,expected,'天空资源',onProgress);
    objectUrl=URL.createObjectURL(new Blob([bytes],{type:'image/jpeg'}));
    source=objectUrl;
  } else {
    source='data:image/jpeg;base64,'+jpeg;
  }
  const photo=new Image();
  if(/^https?:/.test(source))photo.crossOrigin='anonymous';
  photo.src=source;
  try {
    await photo.decode();
    if(photo.naturalWidth===2048 && photo.naturalHeight===2048)return photo;
  } catch { /* The procedural sky works when image decoding is unavailable. */ }
  finally {
    if(objectUrl)URL.revokeObjectURL(objectUrl);
  }
  return null;
}

async function sha256(bytes) {
  if (!globalThis.crypto?.subtle) return null;
  const digest = await globalThis.crypto.subtle.digest('SHA-256', bytes);
  return [...new Uint8Array(digest)].map((byte) => byte.toString(16).padStart(2,'0')).join('');
}

async function fetchAsset(url, expected, label, onProgress) {
  const versioned = /[?&]v=/.test(url);
  const response = await fetch(url, {
    mode:'cors',
    cache:versioned ? 'default' : 'no-store',
    credentials:'omit',
  });
  if (!response.ok) throw new Error(`${label}读取失败（HTTP ${response.status}）。`);
  let bytes;
  if (onProgress && typeof response.body?.getReader === 'function') {
    const reader = response.body.getReader();
    const chunks = [];
    let received = 0;
    while (true) {
      const {done,value} = await reader.read();
      if (done) break;
      chunks.push(value);
      received += value.byteLength;
      onProgress(received);
    }
    const merged = new Uint8Array(received);
    let offset = 0;
    for (const chunk of chunks) {
      merged.set(chunk,offset);
      offset += chunk.byteLength;
    }
    bytes = merged.buffer;
    onProgress(received);
  } else {
    bytes = await response.arrayBuffer();
    if (onProgress) onProgress(bytes.byteLength);
  }
  if (expected) {
    const actual = await sha256(bytes);
    if (actual && actual !== expected) throw new Error(`${label}完整性校验失败。`);
  }
  return bytes;
}

async function loadGzipJsonUrl(url, expected, label, onProgress) {
  if (typeof DecompressionStream !== 'function') {
    throw new Error('当前浏览器无法解压场景，请用新版 Chrome、Safari 或 Firefox 打开。');
  }
  const bytes = await fetchAsset(url, expected, label, onProgress);
  const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
  return new Response(stream).json();
}

async function loadSceneUrl(url, expected, label='场景', onProgress) {
  return validateScene(await loadGzipJsonUrl(url, expected, label, onProgress));
}

function createLoaderProgress(loader, assets, { inlineScene, inlineDetails, sceneUrl, detailsUrl, skyUrl }) {
  const entries = [];
  if (!inlineScene && sceneUrl) entries.push(['scene', Number(assets.scene?.bytes) || 0]);
  if (!inlineDetails && detailsUrl) entries.push(['details', Number(assets.details?.bytes) || 0]);
  if (skyUrl) entries.push(['sky', Number(assets.sky?.bytes) || 0]);
  const total = entries.reduce((sum,[,bytes]) => sum + bytes,0);
  const known = Boolean(!inlineScene && entries.length && entries.every(([,bytes]) => bytes > 0));
  loader.setKnown(known);
  if (!known) {
    loader.setProgress(1);
    return { onProgress: () => null, finish: () => {} };
  }
  const expected = new Map(entries);
  const received = new Map(entries.map(([key]) => [key,0]));
  return {
    onProgress(key) {
      return (count) => {
        if (!expected.has(key)) return;
        const next = Math.min(expected.get(key),Math.max(received.get(key),Number(count) || 0));
        received.set(key,next);
        let loaded = 0;
        for (const value of received.values()) loaded += value;
        loader.setProgress(loaded / total);
      };
    },
    finish(key) {
      if (!expected.has(key)) return;
      received.set(key,expected.get(key));
      let loaded = 0;
      for (const value of received.values()) loaded += value;
      loader.setProgress(loaded / total);
    },
  };
}

async function boot() {
  const qa = new URLSearchParams(location.search).has('qa');
  if (qa) document.documentElement.dataset.qa = '1';
  mountIcons(root);
  let app;
  try {
    const element = $('#atlas-data');
    const atlas = JSON.parse(element.textContent);
    element.remove();
    const source = $('#scene-data');
    const details = $('#atlas-details');
    const inlineScene = source?.textContent.trim();
    const inlineDetails = details?.textContent.trim();
    const assets = atlas.assets ?? {};
    const sceneUrl = root.dataset.sceneUrl || assets.scene?.url;
    const detailsUrl = root.dataset.detailsUrl || assets.details?.url;
    const skyUrl = root.dataset.skyUrl || atlas.dome;
    const loader = createLoaderView(loading,atlas,{reducedMotion:media.matches});
    const loaderProgress = createLoaderProgress(loader,assets,{
      inlineScene,inlineDetails,sceneUrl,detailsUrl,skyUrl,
    });
    const sceneTask = inlineScene ? loadScene(inlineScene)
      : sceneUrl ? loadSceneUrl(sceneUrl, assets.scene?.sha256, '场景', loaderProgress.onProgress('scene'))
        : Promise.reject(new Error('场景资源地址缺失。'));
    const detailsTask = inlineDetails ? loadGzipJson(inlineDetails)
      : detailsUrl ? loadGzipJsonUrl(detailsUrl, assets.details?.sha256, '场景附加数据', loaderProgress.onProgress('details')) : null;
    const pending = Promise.allSettled([
      sceneTask,
      decodeSky(skyUrl, assets.sky?.sha256, loaderProgress.onProgress('sky')).then((value) => {
        loaderProgress.finish('sky');
        return value;
      }),
      detailsTask,
    ]);
    source?.remove();
    details?.remove();
    const [scene,sky,layers] = await pending;
    if (layers.status === 'rejected') throw layers.reason;
    if (layers.value) Object.assign(atlas, layers.value);
    atlas.dome = sky.value ?? null;
    loader.setStage('building');
    // Keep the map usable even when the scene itself failed to load.
    app = createApp(atlas);
    if (scene.status === 'rejected') throw scene.reason;
    await new Promise(requestAnimationFrame);
    loader.setStage('ready');
    await new Promise(requestAnimationFrame);
    app.start(scene.value);
    dismissLoader();
    if (qa) {
      window.__atlasQA = {
        setPose:(pose) => app.setQaPose(pose),
        info:() => app.qaInfo(),
      };
      document.documentElement.dataset.qaReady = '1';
    }
  } catch (error) {
    console.error(error);
    const noWebGL = /WebGL|context/i.test(error.message);
    const detailed = /^(?:当前浏览器|场景(?:资源|附加数据)?|.+读取失败|.+完整性校验失败)/.test(error.message);
    const message = noWebGL ? '无法启动三维场景。请用支持 WebGL 2 的新版浏览器打开。'
      : detailed ? error.message : '场景没能打开。请重新生成文件后再试。';
    failure(message,Boolean(app));
  }
}

boot();
