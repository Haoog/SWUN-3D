import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { filmFiles, filmNavigation, filmPosition } from '../src/film.js';

const flight=JSON.parse(await readFile(new URL('../../work/film/route.json',import.meta.url)));

// A small DOM substitute makes it possible to trigger early metadata, missing
// files, and rapid version changes deterministically without decoding a movie.
class Control extends EventTarget {
  attrs = new Map();
  nodes = new Map();
  dataset = {};
  children = [];
  classList = {toggle:(key,value)=>this.attrs.set(key,value)};
  open = true;
  close(){this.open=false}
  fire(type){this.dispatchEvent(new Event(type))}
  setAttribute(k,v){this.attrs.set(k,String(v))}
  getAttribute(k){return this.attrs.get(k)}
  querySelector(key){
    if (!this.nodes.has(key)) this.nodes.set(key,new Control());
    return this.nodes.get(key);
  }
  appendChild(item){this.children.push(item)}
  replaceChildren(){this.children=[]}
  querySelectorAll(){return this.children}
}
function fixture(ctx,data=flight){
  const doc=new Control();
  doc.createElement=()=>new Control();
  const before={document:globalThis.document,VTTCue:globalThis.VTTCue};
  globalThis.document=doc;
  globalThis.VTTCue=class {constructor(a,b,text){Object.assign(this,{startTime:a,endTime:b,text})}};
  ctx.after(()=>{
    for(const [k,v] of Object.entries(before)){
      if (v===undefined)delete globalThis[k];else globalThis[k]=v;
    }
  });
  const dialog=doc.querySelector('#film-dialog'),video=doc.querySelector('#film');
  const menu=dialog.querySelector('.film-versions'),buttons={};
  for(const cut of Object.keys(filmFiles)){
    const el=buttons[cut]=new Control();
    el.dataset.cut=cut;
    menu.appendChild(el);
  }
  const track={mode:'disabled',cues:[],addCue(c){this.cues.push(c)},
    removeCue(c){this.cues.splice(this.cues.indexOf(c),1)}};
  Object.assign(video,{
    readyState:0, currentTime:0, paused:true, textTracks:new EventTarget(), addTextTrack(){return track},
    async play(){this.paused=false},pause(){this.paused=true},
    load(){this.error=null;this.readyState=0;this.currentTime=0},
    ready(){
      this.readyState=2;this.duration=dialog.dataset.cut==='wide'?180:90;
      this.fire('loadedmetadata');this.fire('loadeddata');
    }
  });
  const places=new Map(flight.walk.shots.map(([,id])=>[id,{name:id}]));
  const visits=[];
  const player=filmNavigation({flight:data,boundary:[[1,2],[3,4],[1,4]]},places,p=>visits.push(p));
  const guide=doc.querySelector('#film-guide');
  return {dialog,video,menu,buttons,player,guide,track,visits,
    subtitle:dialog.querySelector('.film-cc'),message:doc.querySelector('#film-error'),
    title:dialog.querySelector('#film-title'),input:guide.querySelector('select'),
    prev:guide.querySelector('.film-prev'),next:guide.querySelector('.film-next'),
    trail:guide.querySelector('.film-chart').querySelector('.trail'),target:guide.querySelector('.film-arrival')};
}

test('播放器能够延迟跳章、保留字幕开关、从全部 18 个近景回到三维校园',ctx=>{
  const {dialog,video,buttons,player,track,subtitle,title,input,prev,next,trail,target,visits}=fixture(ctx);
  player.open();
  assert.equal(video.getAttribute('src'),filmFiles.wide);
  video.ready();
  subtitle.fire('click');
  assert.equal(track.mode,'showing');
  assert.equal(track.cues.length,30);
  video.currentTime=106.88;
  buttons.walk.fire('click');
  assert.equal(title.textContent,'沿路看民大');
  assert.equal(video.getAttribute('src'),filmFiles.walk);
  assert.equal(buttons.walk.getAttribute('aria-pressed'),'true');
  assert.equal(input.children.length,18);
  assert.equal(Number(input.value),15);
  assert.equal(track.mode,'showing');
  assert.deepEqual(track.cues.map(c=>c.text),flight.walk.captions.map(c=>c[2]));
  next.fire('click');
  video.ready();
  assert.equal(video.currentTime,80);
  prev.fire('click');
  assert.equal(video.currentTime,75);
  for(const [i,[time,id]] of flight.walk.shots.entries()){
    input.value=String(i);input.fire('change');
    assert.equal(video.currentTime,time);
    assert.equal(prev.disabled,i===0);
    assert.equal(next.disabled,i===17);
    assert.equal(trail.getAttribute('points').split(' ').length,1);
    video.currentTime=time+4.99;video.fire('timeupdate');
    assert.equal(trail.getAttribute('points').split(' ').length,20);
    assert.equal(target.disabled,false);
    assert.ok(target.innerHTML.includes('前往'+id));
    target.fire('click');
    assert.equal(dialog.open,false);assert.equal(video.paused,true);
    assert.deepEqual(visits.at(-1),filmPosition(time+4.99,flight.walk));
    dialog.open=true;player.open();
  }
  buttons.portrait.fire('click');video.ready();
  assert.equal(video.getAttribute('src'),filmFiles.portrait);
  assert.equal(track.cues.length,16);
  assert.equal(track.mode,'showing');
  assert.equal(title.textContent,'循光归来');
  assert.equal(input.children.length,11);
  buttons.wide.fire('click');video.ready();
  assert.equal(input.children.length,9);
  assert.equal(track.cues.length,30);
});
test('影片不存在时标明缺少的文件名，快速切换后仍能播放',ctx=>{
  const {video,buttons,player,dialog,message}=fixture(ctx);
  player.open();
  for(const cut of ['wide','portrait','walk']){
    buttons[cut].fire('click');
    video.error={code:4};video.fire('error');
    assert.equal(message.hidden,false);
    assert.equal(message.querySelector('code').textContent,filmFiles[cut].slice(2));
    assert.equal(dialog.attrs.get('missing'),true);
    buttons[cut].fire('click');video.ready();
    assert.equal(message.hidden,true);
    assert.equal(video.paused,false);
    assert.equal(dialog.attrs.get('missing'),false);
  }
  buttons.portrait.fire('click');buttons.wide.fire('click');
  buttons.walk.fire('click');video.ready();
  assert.equal(dialog.dataset.cut,'walk');
  assert.equal(video.getAttribute('src'),filmFiles.walk);
});
test('没有近景航线的旧数据不显示无效版别',ctx=>{
  const {portrait,walk,...wide}=flight;
  const {video,buttons,player,menu}=fixture(ctx,wide);
  player.open();
  assert.equal(menu.hidden,true);
  assert.equal(buttons.walk.hidden,true);
  assert.equal(buttons.portrait.hidden,true);
  buttons.walk.fire('click');video.ready();
  assert.equal(video.getAttribute('src'),filmFiles.wide);
});
