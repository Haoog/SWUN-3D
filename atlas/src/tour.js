import { route } from './places.js';

export const routes = {
  campus: route,
  life: ['canteen-1','dorm-4','canteen-3','lake','dorm-15','canteen-5','canteen-6','north-track','covered','courts','gym'],
  study: ['huizhi','mingde','south-lib','theatre','north-lib','auditorium','boxue','bowen','bocai','boshi'],
};

const dwell = 6200;
export class Tour {
  constructor() {
    this.speed = 1;
    this.paused = false;
    this.choose('campus');
  }

  choose(theme) {
    this.theme = theme;
    this.stops = routes[theme];
    this.index = 0;
    this.elapsed = 0;
    this.last = null;
  }

  get place() { return this.stops[this.index]; }
  get progress() { return (this.index+this.elapsed/dwell)/this.stops.length; }

  step(delta) {
    const count = this.stops.length;
    this.index = (this.index+delta+count)%count;
    this.elapsed = 0;
    this.last = null;
  }

  pause(value) {
    this.paused = value;
    this.last = null;
  }

  tick(now) {
    if (this.paused) return false;
    // Keep the transition and the dwell on the same clock, even after a stall.
    if (this.last!==null) this.elapsed += Math.max(0,Math.min(250,now-this.last))*this.speed;
    this.last = now;
    if (this.elapsed<dwell) return false;
    this.elapsed -= dwell;
    this.index = (this.index+1)%this.stops.length;
    return true;
  }
}
