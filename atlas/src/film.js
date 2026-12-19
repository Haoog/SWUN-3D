import { icon } from './icons.js';

export const filmFiles = {wide:'./campus.mp4',portrait:'./循光归来-竖屏.mp4',walk:'./沿路看民大.mp4'};

// The target button takes the viewer to a walkable approach to the subject
// of each shot. The dot on the map traces the actual camera trajectory.
export const stops = [
  [0,'gate'],[6,'plaza'],[9.12,'south-lib'],[12.9,'mingde'],[15.6,'lake'],[24,'island'],[27.2,'monument'],
  [31,'zhiyuan'],[40,'shiliuzi'],[43.7,'north-lib'],[48.3,'theatre'],[49.8,'minda'],[54.55,'shiliuzi'],
  [66.8,'south-track'],[81.5,'courts'],[83.15,'football'],[84.55,'tennis-north'],[85.8,'north-track'],[90.5,'canteen-6'],
  [93,'canteen-5'],[94.4,'pond'],[97.55,'north-admin'],[100.7,'north-lib'],[102,'qinyun'],
  [105,'plaza'],[106.45,'ginkgo'],[115.5,'lake'],[118,'island'],[121.4,'mingde'],[124.9,'south-lib'],
  [132.8,'plaza'],[135,'lake'],[139,'island'],[141,'monument'],[143.14,'zhiyuan'],
  [148.5,'mingde'],[151,'north-lib'],[155,'minda'],[157.65,'boxue'],[161,'bowen'],[165,'gate'],
];
export const shortStops = [
  [0,'gate'],[5.30,'plaza'],[7.79,'south-lib'],[11,'mingde'],[12.63,'lake'],
  [16,'island'],[18.51,'monument'],[20.98,'zhiyuan'],[25.5,'shiliuzi'],[31.9,'north-admin'],
  [35,'south-track'],[45.2,'courts'],[46.02,'football'],[47,'north-track'],[48.34,'canteen-5'],[50,'pond'],
  [51.4,'north-lib'],[53.31,'plaza'],[55.4,'ginkgo'],[59.1,'lake'],[61,'mingde'],
  [62.15,'south-lib'],[65.73,'plaza'],[67.48,'lake'],[69.1,'island'],[70.55,'monument'],
  [71.54,'zhiyuan'],[73.33,'mingde'],[75.26,'north-lib'],[78.3,'minda'],[80,'boxue'],[82.7,'gate'],
];
export const hours=[
  [0,'day','summer'],[18,'day','spring'],[39,'rain','summer'],[61,'day','summer'],
  [88,'day','autumn'],[108,'dusk','autumn'],[132,'night','autumn'],[136,'night','summer'],
  [145,'night','winter'],[147.5,'day','winter'],[161.5,'day','summer'],
];
const last=(list,time)=>Math.max(0,list.findLastIndex(([t])=>time>=t));
export const formatTime=s=>Math.floor(s/60).toString().padStart(2,'0')+':'+Math.floor(s%60).toString().padStart(2,'0');
function clampTime(t,film) {
  return Math.min(film.duration,Math.max(0,Number.isFinite(t)?t:0));
}
// The two flights use different routes. The sample table matches the same
// moment of the weather and music without assuming a uniform 2x speed-up.
export function worldTime(t,film) {
  const seconds=clampTime(t,film);
  if(film.shots){
    const [start,,clock]=film.shots[last(film.shots,seconds)];
    return clock+seconds-start;
  }
  if(!film.world)return seconds;
  const u=seconds*film.hz;
  const i=Math.min(Math.floor(u),film.world.length-2);
  return film.world[i]+(u-i)*(film.world[i+1]-film.world[i]);
}
export function sourceTime(t,film) {
  if(!film.world)return clampTime(t,film);
  let lo=0,hi=film.world.length-1;
  const n=Math.min(film.world[hi],Math.max(0,Number.isFinite(t)?t:0));
  while(hi-lo>1){
    const mid=(lo+hi)>>>1;
    if(film.world[mid]<=n)lo=mid;else hi=mid;
  }
  return (lo+(n-film.world[lo])/(film.world[hi]-film.world[lo]))/film.hz;
}
// Continuous versions share a world clock. The architectural reel is
// edited by place, so select a matching scene on a switch when possible.
export function switchTime(t,from,to) {
  const here=filmPosition(t,from);
  const clock=worldTime(t,from);
  if(!from.shots && !to.shots)return sourceTime(clock,to);
  const arrivals=to.shots??(to.world?shortStops:stops);
  const candidates=arrivals.filter(([,key])=>key===here.place);
  if(candidates.length){
    candidates.sort(([a],[b])=>Math.abs(worldTime(a,to)-clock)-Math.abs(worldTime(b,to)-clock));
    return candidates[0][0];
  }
  return to.shots?0:sourceTime(clock,to);
}
export function filmPosition(t,flight) {
  const time=clampTime(t,flight);
  const chapter=last(flight.chapters,time);
  const arrivals=flight.shots??(flight.world?shortStops:stops);
  const [ ,place]=arrivals[last(arrivals,time)];
  const [ ,light,season]=hours[last(hours,worldTime(time,flight))];
  const sample=time*flight.hz;
  const i=Math.min(flight.path.length-1,flight.shots?Math.floor(sample):Math.round(sample));
  const [x,y,heading]=flight.path[i];
  return {time,chapter,place,light,season,x,y,heading,i};
}

function captionsFor(video,button) {
  if(typeof globalThis.VTTCue!=='function' || !video.addTextTrack)return ()=>{};
  const track=video.addTextTrack('subtitles','校园地标','zh-Hans');
  let enabled=false;
  const redraw=()=>{
    enabled=track.mode==='showing';
    button.setAttribute('aria-pressed',String(enabled));
  };
  video.textTracks.addEventListener('change',redraw);
  button.addEventListener('click',()=>{
    track.mode=enabled?'disabled':'showing';
    redraw();
  });
  return (cues)=>{
    button.hidden=!cues?.length;
    const show=enabled && !button.hidden;
    track.mode='hidden';
    for(const cue of Array.from(track.cues??[]))track.removeCue(cue);
    for(const [a,b,title] of (cues??[]))track.addCue(new VTTCue(a,b,title));
    track.mode=show?'showing':'disabled';
    redraw();
  };
}

export function filmNavigation(atlas,places,visit) {
  const wide=atlas.flight;
  const dialog=document.querySelector('#film-dialog');
  const video=document.querySelector('#film');
  const guide=document.querySelector('#film-guide');
  const input=guide.querySelector('select');
  const target=guide.querySelector('.film-arrival');
  const previous=guide.querySelector('.film-prev'), next=guide.querySelector('.film-next');
  const iMap=guide.querySelector('.film-chart');
  const selector=dialog.querySelector('.film-versions');
  const captions=captionsFor(video,dialog.querySelector('.film-cc'));
  const message=document.querySelector('#film-error');
  let flight=wide, version='wide', prior='',frame=-1,chapter=-1;
  let cursor,trail,trace,pending=null;
  let request=0;
  const update=()=>{
    if(!flight?.path?.length)return;
    const state=filmPosition(pending??video.currentTime,flight);
    if(chapter!==state.chapter || input.value!==String(state.chapter)) {
      chapter=state.chapter;
      input.value=chapter;
      previous.disabled=chapter===0;
      next.disabled=chapter===flight.chapters.length-1;
    }
    if(prior!==state.place) {
      const name=places.get(state.place)?.name;
      target.disabled=!name;
      target.innerHTML=icon('pin')+(name?'前往'+name:'回到校园')+icon('right');
      prior=state.place;
    }
    if(frame!==state.i){
      frame=state.i;
      cursor.setAttribute('transform',`translate(${state.x} ${-state.y}) rotate(${state.heading})`);
      const cut=flight.shots?Math.round(flight.shots[state.chapter][0]*flight.hz):0;
      trail.setAttribute('points',trace.slice(cut,state.i+1).join(' '));
    }
  };
  function layout() {
    dialog.dataset.cut=version;
    const choice={wide,portrait:wide?.portrait,walk:wide?.walk};
    dialog.querySelector('#film-title').textContent=version==='walk'?'沿路看民大':'循光归来';
    selector.hidden=!choice.portrait?.path?.length&&!choice.walk?.path?.length;
    for(const el of selector.querySelectorAll('button')){
      el.hidden=!choice[el.dataset.cut]?.path?.length;
      el.setAttribute('aria-pressed',String(el.dataset.cut===version));
    }
    if(!flight?.path?.length)return;
    prior='';frame=-1;chapter=-1;
    trace=flight.path.map(([x,y])=>Math.round(x)+','+Math.round(-y));
    const outline=atlas.boundary.map(([x,y])=>Math.round(x)+','+Math.round(-y));
    iMap.innerHTML=`<svg viewBox="-247 -685 1240 1200" aria-hidden="true">
      <polygon points="${outline.join(' ')}" fill="#92b992" fill-opacity=".18" stroke="#9cbea6" stroke-width="14"/>
      ${flight.shots ? flight.shots.map(([t])=>{
        const [x,y]=flight.path[Math.round(t*flight.hz)];
        return `<circle cx="${x}" cy="${-y}" r="21" fill="#bfcfb1"/>`;
      }).join(''):`<polyline points="${trace.join(' ')}" stroke="#98ab8d" stroke-opacity=".63" stroke-width="11" fill="none" stroke-linejoin="round"/>`}
      <polyline class="trail" stroke="#f3d596" stroke-width="18" fill="none" stroke-linejoin="round"/>
      <g class="cursor"><circle r="57" fill="#fce7a9" stroke="#1b3329" stroke-width="17"/><path d="M0 -146L47 -70H-47Z" fill="#fce7a9"/></g>
    </svg>`;
    cursor=iMap.querySelector('.cursor');trail=iMap.querySelector('.trail');
    input.replaceChildren();
    for(const [i,[t,title]] of flight.chapters.entries()) {
      const option=document.createElement('option');
      option.value=i;
      option.textContent=formatTime(t)+(Number.isInteger(t)?'':'.5')+'　'+title;
      input.appendChild(option);
    }
    update();
  }
  function unavailable(show=true){
    message.querySelector('code').textContent=filmFiles[version].slice(2);
    message.hidden=!show;
    dialog.classList.toggle('missing',show);
  }
  function play(){
    if(!dialog.open)return;
    const id=++request;
    video.play().catch((error)=>{
      if(id===request && dialog.open && error.name==='NotSupportedError')unavailable();
    });
  }
  function load(){
    unavailable(false);
    if(video.getAttribute('src')!==filmFiles[version] || video.error) {
      video.setAttribute('src',filmFiles[version]);
      video.load();
      captions(flight?.captions);
    }
    play();
  }
  function change(cut) {
    if(cut===version) {
      if(video.error)load();
      return;
    }
    const nextCut={wide,portrait:wide?.portrait,walk:wide?.walk}[cut];
    if(!nextCut?.path?.length)return;
    const nextTime=video.error||video.ended?0:switchTime(pending??video.currentTime,flight,nextCut);
    video.pause();
    version=cut;
    flight=nextCut;
    pending=nextTime;
    layout();
    load();
  }
  function seek(i) {
    const item=flight?.chapters[i];
    if(!item || video.error) return;
    if(video.readyState<1)pending=item[0];
    else {pending=null;video.currentTime=item[0];}
    update();
    play();
  }
  for(const el of selector.querySelectorAll('button')){
    el.addEventListener('click',()=>change(el.dataset.cut));
  }
  input.addEventListener('change',()=>seek(Number(input.value)));
  previous.addEventListener('click',()=>seek(chapter-1));
  next.addEventListener('click',()=>seek(chapter+1));
  target.addEventListener('click',()=>{
    const here=filmPosition(pending??video.currentTime,flight);
    video.pause();
    dialog.close();
    visit(here);
  });
  video.addEventListener('loadedmetadata',()=>{
    if(pending!==null){
      const t=pending;
      pending=null;
      if(t>0)video.currentTime=Math.min(video.duration,t);
    }
    update();
  });
  video.addEventListener('error',()=>{if(video.error)unavailable()});
  video.addEventListener('loadeddata',()=>unavailable(false));
  for(const event of ['timeupdate','seeking','seeked','ended'])video.addEventListener(event,update);
  layout();
  guide.hidden=!flight?.path?.length;
  return {open:load};
}
