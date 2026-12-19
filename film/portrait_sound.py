"""Foley for the portrait film. Share the synthesizers, not a sped-up sound bed."""
import numpy as np
import soundfile as sf
from ambience import Sound,ROOT,mixdown,SR,TAU,timeline,band,ease,smooth
from portrait import poses,room_time
from flight import atmosphere

OUT=ROOT/'work/short-score'

class Short(Sound):
    def __init__(self):
        super().__init__(90,poses,lambda t:atmosphere(room_time(t)))
    def quickwing(self,start,az,power):
        t=timeline(1.15)
        strength=np.zeros_like(t)
        for when,level in [(0.18,.6),(.365,1.),(.563,.88),(.789,.5)]:
            strength+=ease(t-when,.026,.053)*level
        drift=band(len(t),107,643,self.rng)*.78+band(len(t),1250,4200,self.rng)*.224
        self.place(start,drift*strength,power,az*.71*np.tanh(7*(t-.463)),.23)
    def compose(self):
        self.breeze()
        for t,span,level,side in [
            (2.89,.81,-34,-1),(4.78,.82,-28.41,1),(7.35,.79,-34.12,-1),(9.57,.9,-30.16,1),
            (11.59,1.61,-37.,-1),(14.7,1.47,-34.,1),(17.2,.81,-34.1,-1),
            (20.4,1.22,-35.,1),(22.72,.87,-35.,1),(24.85,1.06,-32.,1),
            (30.745,.85,-29.15,-1),(32.92,1.45,-34.,1),(35.39,2.6,-36.6,-1),
            (38.88,1.12,-35.,1),(40.72,.96,-34.2,1),(42.44,1.37,-35.,-1),
            (45.38,1.8,-36.5,1),(50.8,2.04,-36.2,-1),(54.9,1.1,-33.,-1),
            (56.24,.88,-35.,1),(57.98,.72,-38.1,1),(59.8,1.15,-33.1,1),
            (62.1,1.5,-35.,-1),(64.39,1.2,-30.95,1),(66.25,.89,-36.68,-1),
            (69.47,1.1,-36.3,1),(72.9,.81,-33.2,1),(75.1,1.05,-37.1,-1),
            (77.25,.87,-34.5,1),(80.35,1.96,-32.,-1),(84.1,2.21,-35.,1),
            (87.29,1.95,-37.,-1)]:
            self.rush(t,span,level,side)
        for cue in [(1.36,-.47,-39.1,.96),(5.89,.51,-44.,.78),(16.76,.51,-38.2,.734),
                    (21.18,-.36,-38.,1.04),(34.52,.63,-39.,.83),(56.43,-.5,-38.4,.893),
                    (71.14,.4,-42.6,.72),(87.57,.65,-41.,.963)]:self.birds(*cue)
        self.water(14.47,10.84,-42.1,.41)
        self.water(23.11,12.13,-36.8,0,True)
        self.rumble(28.71,-37.4)
        self.water(67.,6.63,-43.2,-.39)
        self.quickwing(19.46,-1,-36.)
        self.steps([(39.28,-.36,3.13),(39.88,.46,3.31),(40.6,-.54,3.19),(42.08,.51,2.94)])
        self.bell(9.42,293.665,-32.9,.29)
        self.bell(64.32,293.665,-24.1,.12)
        self.bell(66.86,246.942,-34.55,-.41)
        self.reverb()
        return self.fx

if __name__=='__main__':mixdown(OUT,Short())
