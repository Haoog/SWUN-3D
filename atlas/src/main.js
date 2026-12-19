import { loadScene } from '../../viewer/src/model.js';
import { AtlasCamera } from './camera.js';
import { mountIcons, icon } from './icons.js';
import { createLabels } from './labels.js';
import { createMaps } from './map.js';
import { createNavigation } from './navigation.js';
import { categories, route } from './places.js';
import { createRenderer, lightProfiles } from './render.js';
import { filmNavigation } from './film.js';
import { seasons } from './atmosphere.js';
import { createRoomMap } from './room-map.js';
import { createRoomScene } from './room-render.js';
import { createRoomCache, roomEntries } from './rooms.js';

const $ = (selector) => document.querySelector(selector);
const root = $('#atlas');
const canvas = $('#scene');
const loading = $('#loading');
const media = matchMedia('(prefers-reduced-motion: reduce)');
const announcement = $('#announcement');
const blockInput = (el) => el instanceof HTMLElement &&
  Boolean(el.closest('input, textarea, select, [contenteditable="true"]'));

function createApp(atlas) {
  const places = new Map(atlas.places.map((place) => [place.id,place]));
  const ordered = [...places.keys()];
  const labels = createLabels($('#world-labels'),atlas.places,selectPlace);
  const map = createMaps(atlas,(id) => {
    $('#map-dialog').close();
    selectPlace(id);
  });
  const navigation = createNavigation(atlas);
  const indoor = new Map((atlas.rooms ?? []).map((room) => [room.id,room]));
  const roomByPlace = new Map(Object.entries(roomEntries).map(([id,room]) => [room.placeId,{id,...room}]));
  const roomMap = createRoomMap($('#room-map'));
  const roomCache = createRoomCache(
    ({id}) => loadScene(document.getElementById(`room-${id}-data`).textContent.trim()),
    createRoomScene,
  );
  const film = __ATLAS_MOVIES__ && $('#film');
  const filmDialog = __ATLAS_MOVIES__ && $('#film-dialog');
  const placeDialog = $('#place-dialog');
  let active = places.get('gate');
  let world, camera, available = false;
  let width = 1, height = 1;
  let frame = 0, waterTimer = 0, noticeTimer = 0;
  let tourTimer = 0, tourIndex = -1, toured = false;
  let popover = '';
  let labelsEnabled = true, cityEnabled = true, animated = !media.matches;
  let currentLight = 'day', currentSeason = 'summer', immersive = false;
  let roomRequest = null;
  const touchPointers = new Map();
  const touchTimers = new Map();

  function writeNotice(message) {
    const notice = $('#notice');
    notice.textContent = message;
    notice.hidden = false;
    clearTimeout(noticeTimer);
    noticeTimer = setTimeout(() => { notice.hidden = true; },3000);
  }

  function press(action, active) {
    root.querySelectorAll(`[data-action="${action}"][aria-pressed]`).forEach((button) =>
      button.setAttribute('aria-pressed',String(active)));
  }

  function modeUI() {
    const mode = camera?.mode ?? 'orbit';
    root.dataset.mode = mode;
    for(const button of root.querySelectorAll('[data-action="walk-here"]')) {
      button.innerHTML=mode==='walk'?icon('reset')+'回到起点':icon('walk')+'到这里步行';
    }
    press('orbit',mode==='orbit');
    press('walk',mode==='walk');
    const hints = mode==='walk'
      ? 'WASD 移动 <i></i> 拖动转头'
      : '拖动旋转 <i></i> 滚轮缩放';
    $('#controls-hint').innerHTML = hints;
    labels.measure();
  }

  function placeUI() {
    const group = categories[active.category];
    const category = $('#place-category');
    category.lastElementChild.textContent = group.name;
    category.style.setProperty('--accent',group.color);
    $('#place-name').textContent = active.name;
    $('#place-description').textContent = active.description;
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
    const moving = !roomRequest && camera.update(now);
    const motion = drawScene(now);
    if (camera.room) roomMap.point(...camera.mapPoint());
    else if (!roomRequest) {
      map.point(...camera.mapPoint());
      labels.draw(camera.camera,active.id,camera.mode,width,height,camera.distance());
    }
    if (moving) invalidate();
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
    active = next;
    placeUI();
    if (camera?.mode==='walk' && !automatic) camera.enterWalk(active);
    else camera?.focus(active);
    modeUI();
    announcement.textContent = `已选择${active.name}`;
    invalidate();
  }

  function walkAt(restore=false) {
    if (!camera) return;
    if (placeDialog.open) placeDialog.close();
    stopTour();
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
    $('.sightline .room-entry').focus({preventScroll:true});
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
    root.classList.toggle('immersive',immersive);
    $('#restore').hidden=!immersive;
    if(popover)showPopover('');
    canvas.focus({preventScroll:true});
    labels.measure();
    invalidate();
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

  function tourStep() {
    if (!toured) return;
    tourIndex = (tourIndex+1)%route.length;
    selectPlace(route[tourIndex],true);
    $('#tour-step').textContent = `${tourIndex+1} / ${route.length}　${active.name}`;
    tourTimer = setTimeout(tourStep,5700);
  }

  function tourLabels(turning) {
    press('tour',turning);
    $('#tour-progress').hidden = !turning;
    root.querySelectorAll('[data-action="tour"][aria-pressed]').forEach((button) => {
      button.innerHTML = icon(turning?'pause':'tour')+(turning?'暂停巡游':'自动巡游');
    });
    labels.measure();
    invalidate();
  }

  function stopTour() {
    if (!toured) return;
    toured = false;
    clearTimeout(tourTimer);
    tourLabels(false);
  }

  function startTour() {
    if (!camera) return;
    toured = true;
    tourLabels(true);
    const current = route.indexOf(active.id);
    tourIndex = current>0 ? current-1 : -1;
    tourStep();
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
    stopTour();
    cancelInput();
    if (popover) showPopover('');
    dialog.showModal();
    if (id==='map') {
      if (!matchMedia('(pointer: coarse)').matches) map.focus();
    }
    if (id==='place') {
      $('#detail-title').textContent = active.name;
      $('#detail-category').textContent = categories[active.category].name;
      $('#detail-description').textContent = active.description;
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
      if (camera?.mode==='walk') camera.leaveWalk();
      modeUI();
    },
    walk:() => {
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
    tour:() => toured ? stopTour() : startTour(),
    in:() => camera?.zoom(1.35),
    out:() => camera?.zoom(1/1.35),
    reset:() => {
      stopTour();
      camera?.reset();
      modeUI();
      announcement.textContent = '已回到校园总览';
    },
    top:() => {
      stopTour();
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
    const action = button?.dataset.action;
    if (popover && action!==popover && action!=='lighting' && action!=='more' && !event.target.closest('.popover')) {
      showPopover('');
    }
    actions[action]?.();
    if (popover && button?.closest('.popover') && action!=='lighting' && action!=='more') showPopover('');
  });

  const keyboard = {
    KeyH:'clear', KeyM:'map', KeyL:'labels', KeyF:'full', Digit0:'reset', Numpad0:'reset',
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
    if (camera?.key(code,true,false,event.repeat)) {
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
    if (document.hidden) stopTour();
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
  const cinema = __ATLAS_MOVIES__ && filmNavigation(atlas,places,({place,season,light})=>{
    if(!available)return;
    if(immersive)toggleImmersive();
    setSeason(season);
    setLight(light);
    if(camera.mode==='walk')camera.leaveWalk();
    selectPlace(place);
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
      camera = new AtlasCamera(canvas,navigation,data.views,invalidate,stopTour,media);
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
      loading.hidden = true;
    },
  };
}

function failure(message,showMap) {
  loading.classList.add('error');
  loading.querySelector('p').textContent = message;
  loading.querySelector('.load-track').hidden = true;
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

async function decodeSky(jpeg) {
  if(!jpeg) return null;
  const photo=new Image();
  photo.src='data:image/jpeg;base64,'+jpeg;
  try {
    await photo.decode();
    if(photo.naturalWidth===2048 && photo.naturalHeight===2048)return photo;
  } catch { /* The procedural sky works when image decoding is unavailable. */ }
  return null;
}

async function boot() {
  mountIcons(root);
  let app;
  try {
    const element = $('#atlas-data');
    const atlas = JSON.parse(element.textContent);
    element.remove();
    app = createApp(atlas);
    const source = $('#scene-data');
    const [data,dome] = await Promise.all([loadScene(source.textContent.trim()),decodeSky(atlas.dome)]);
    atlas.dome=dome;
    source.remove();
    await new Promise(requestAnimationFrame);
    app.start(data);
  } catch (error) {
    console.error(error);
    const noWebGL = /WebGL|context/i.test(error.message);
    const message = noWebGL ? '无法启动三维场景。请用支持 WebGL 2 的新版浏览器打开。'
      : error.message.startsWith('当前浏览器') ? error.message : '场景没能打开。请重新生成文件后再试。';
    failure(message,Boolean(app));
  }
}

boot();
