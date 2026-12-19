"""Stereo sound design for the 180 s loop. All effects are synthesised here.
The isolated effects stem can be mixed again with the music in an editor.
"""
from pathlib import Path
import re, subprocess, json, math
import soundfile as sf
import numpy as np
from scipy import signal
from flight import ROOT, DURATION, poses, atmosphere

SR=48000
N=SR*DURATION
TAU=math.tau
OUT=ROOT/'work/score'
def gain(db):return 10.**(db/20.)
def rms(a):return float(np.sqrt(np.mean(a*a,dtype='float64')))
def db(x):return round(20*math.log10(max(x,1e-10)),3)
def timeline(secs):return np.arange(round(secs*SR))/SR
def smooth(x):
    t=np.clip(x,0.,1.)
    return t*t*(3.-2*t)
def norm(a):return a/max(rms(a),1e-10)
def noise(n,rng):return rng.standard_normal(n,dtype=np.float32)
def filt(a,band,order=2):
    sos=signal.butter(order,band,btype='bandpass',fs=SR,output='sos')
    return signal.sosfilt(sos,a).astype('f4')
def band(n,lo,hi,rng):
    return norm(filt(noise(n,rng),(lo,hi)))
def ease(t,bl,br):
    return np.exp(-.5*(t/np.where(t>0.,br,bl))**2)
class Sound:
    def __init__(self,seconds=DURATION,path=poses,sky=atmosphere):
        self.seconds,self.n=seconds,seconds*SR
        self.path,self.sky=path,sky
        self.rng=np.random.default_rng(180203)
        self.fx=np.zeros((self.n,2),'f4')
        self.send=np.zeros((self.n,2),'f4')
    def place(self,start,a,level=0.,pan=0.,send=0.):
        """Pan is an equal-power continuous curve. Audio wraps past the loop."""
        if len(a)==0:return
        k=int(round(start*SR))%self.n
        angle=(1+np.clip(pan,-1.,1.))*np.pi/4.
        u,v=np.cos(angle),np.sin(angle)
        p=gain(level)
        wave=np.column_stack((a*p*u,a*p*v)).astype('f4')
        for dest,scale in ((self.fx,1.),(self.send,send)):
            if not scale:continue
            e=min(self.n-k,len(wave))
            dest[k:k+e]+=wave[:e]*scale
            if e<len(wave):dest[:len(wave)-e]+=wave[e:]*scale
    def breeze(self):
        rng=self.rng
        # Smooth amplitude curves follow real camera speed, height and weather.
        ct=np.arange(0.,self.seconds,.025)
        p=self.path(ct)
        speed=np.linalg.norm((self.path(ct+.01)[:,:3]-self.path(ct-.01)[:,:3])/.02,axis=1)
        w=self.sky(ct)
        low=.24+.74*np.exp(-p[:,2]/46.)
        gust=.82+.09*np.sin(ct*TAU/6.)+.07*np.cos(ct*TAU/2.5)
        strength=(.65+speed/67.+.52*w[:,4]-.32*w[:,5])*gust
        env=[strength,low*gust*(1.-.6*w[:,5]),low*gust*(1.-w[:,5])]
        for j,(lo,hi,amp) in enumerate([(48,194,-45.2),(190,720,-44.0),(720,2680,-52.1)]):
            # Crossfaded, overlapping 12-second windows with independent wind
            # and leaves. There is no audible restart at the music loop.
            for k in range(0,self.seconds,6):
                t=timeline(12)-6
                n=len(t)
                e=np.cos(t*np.pi/12.)*np.interp(t+k,ct,env[j],period=float(self.seconds))
                mid=band(n,lo,hi,rng)
                side=band(n,lo,hi,rng)*(.31 if j==0 else .6)
                for s in (1,-1):
                    self.place(k-6,(mid+s*side)*e,amp,s*.93)
    def rush(self,when,scale,level,side):
        # Low gust + Doppler-shifted swish. A canopy or wall can pass across
        # the stereo image in tenths of a second, with a slower wind-up.
        rng=self.rng;t=timeline(4.1*scale)-2.15*scale
        n=len(t);x=t/scale
        y=ease(x,.41,.33)*(.60*band(n,51,136,rng)+.33*band(n,107,382,rng))
        y+=.27*ease(x-.02,.22,.15)*band(n,280,920,rng)
        y+=.132*ease(x,.118,.107)*band(n,780,3340,rng)
        drift=103-30*np.tanh(3.*x)+4*np.sin(TAU*x*.723)
        y+=.141*np.sin(TAU/SR*np.cumsum(drift))*ease(x,.46,.39)
        pan=side*.79*np.tanh(3*x)
        self.place(when-2.15*scale,y,level,pan,.12)
    def birds(self,start,az,vol,pitch):
        # Short, paired chirrups, with different formants on the answer.
        rng=self.rng
        for j,(delay,span,lo,hi,bend) in enumerate(((0,.116,2130,3100,300),(.162,.154,2280,3240,620),(.431,.173,2930,1920,450),(.698,.100,1950,2450,780))):
            d=span*rng.uniform(.86,1.18)
            if j>1 and start in (1.36,27.18,65.51,112.7,177.18):continue
            t=timeline(d);u=t/d
            freq=pitch*(lo*(1-u)+hi*u+bend*np.sin(u*np.pi)+np.sin(TAU*47*t)*58+35*np.sin(TAU*17*t))
            ph=TAU*np.cumsum(freq)/SR
            a=(np.sin(ph)+.19*np.sin(2*ph+.23)+.06*np.sin(3*ph+.94))*np.sin(u*np.pi)**1.28
            a*=.84+.16*np.sin(TAU*t*61)
            self.place(start+delay/np.sqrt(pitch),a,vol+[0,-1,-.58,-3.3][j],az-.068*j,.65)
    def water(self,start,dur,level,pan=0.,rain=False):
        rng=self.rng;t=timeline(dur);n=len(t)
        if rain:
            envelope=smooth(t/5.)*smooth((dur-t)/5.4)
            envelope*=.82+.23*np.cos(.346*t)+.16*ease(t-17,.69,2.18)
        else:
            envelope=smooth(t/(dur*.35))*smooth((dur-t)/(dur*.37))
            envelope*=.92+.16*np.cos(t*1.36)
        for sign in (-1,1):
            wash=band(n,106,618,rng)*.49+band(n,540,2390,rng)*.57+band(n,1970,8450,rng)*(.63 if rain else .34)
            self.place(start,wash*envelope,level,sign*.8+pan*.2,.04)
        # Discrete impacts and droplets have independent centres and falloffs.
        # Strike density sets the energy under the continuous water bed.
        for j in range(round(dur*(147 if rain else 42))):
            sec=rng.uniform(0,dur-.058)
            pos=int(sec*SR)
            if envelope[pos]<.038:continue
            life=rng.uniform(.008,.029) if rain else rng.uniform(.012,.046)
            u=timeline(life);q=u/life
            freq=rng.uniform(1500.,4750.) if rain else rng.uniform(604.,1910.)
            spray=np.sin(TAU*freq*u*(.85+.40*q)+rng.uniform(-3,3))
            snd=(.36*spray+.51*noise(len(u),rng))*np.exp(-q*6.35)*smooth(q/.06)*smooth((1-q)*8)
            self.place(start+sec,snd*envelope[pos],level+rng.uniform(-2,11),rng.uniform(-.94,.94)*.72+pan*.28,.16)
    def rumble(self,at,level):
        t=timeline(7.4);n=len(t);rng=self.rng
        for side in (-1,1):
            y=band(n,32,86,rng)+.27*band(n,106,218,rng)
            y*=ease(t-1.15,.18,1.46)+.6*ease(t-2.16,.092,.37)+.49*ease(t-3.32,.34,.84)
            self.place(at-1.15,y,level,side*.62,.26)
    def bell(self,at,note,level,az):
        # Inharmonic partials of a bronze bell. The hum, prime and octave are
        # tuned to the score, with gentle beating on long decays.
        t=timeline(8.5);y=t*0.;rng=self.rng
        for ratio,loud,decay in ((.5,.50,3.4),(1.,.98,2.6),(1.198,.218,1.24),(1.492,.37,1.7),(2.002,.48,1.72),(2.687,.142,.71),(3.093,.12,.44),(4.37,.094,.27),(5.08,.075,.149)):
            p=TAU*note*ratio*t
            y+=loud*(.71*np.sin(p)+.29*np.sin(p+TAU*rng.uniform(.7,1.5)*t))*np.exp(-t/decay)
        y=(y+.096*band(len(t),728,3200,rng)*np.exp(-t/.018))*smooth(t/.005)*smooth((8.5-t)/.81)
        self.place(at,y,level,az,.68)
        self.place(at+.093,y,level-12,-az,.5)
    def steps(self,arrivals=None):
        rng=self.rng
        for when,side,hz in arrivals or [(72.42,-.64,3.12),(72.95,.39,3.28),(73.85,-.45,3.15),(75.74,.55,2.94)]:
            for i in range(-5,6):
                sec=when+i/hz+rng.uniform(-.009,.009);t=timeline(.155)
                tone=np.sin(TAU*t*(167-150*t))*np.exp(-t/.036)
                tap=noise(len(t),rng)
                a=.60*tone+.5*filt(tap,[273,953])*np.exp(-t/.061)+1.41*filt(tap,[1250,4600])*np.exp(-t/.021)
                a*=smooth(t/.0018)*smooth((.155-t)/.051)
                self.place(sec,a,-31.7-abs(i)*2.+rng.uniform(-1,1),side,.18)
    def reverb(self):
        # Early echoes from façades across the paths plus an open-air decay.
        rng=self.rng
        s=self.send
        dry=self.fx
        for k,seconds in enumerate([.076,.138,.164,.211,.277,.381]):
            dry+=np.roll(s[:,::-1] if k%2 else s,int(SR*seconds),axis=0)*(.23/.98**(-k*10))
        t=timeline(2.47)
        for side in (0,1):
            ir=band(len(t),136,5170,rng)*np.exp(-t/.38)*smooth(t/.102)
            ir*=.55/np.linalg.norm(ir)
            tail=signal.oaconvolve(s[:,side],ir.astype('f4'))
            dry[:,side]+=tail[:self.n]
            dry[:len(tail)-self.n,side]+=tail[self.n:]
    def compose(self):
        self.breeze()
        for time,dur,level,side in [(2.72,.76,-33,-1),(4.96,1.13,-28.9,1),(7.99,.54,-35.9,-1),
            (10.97,.99,-30.7,1),(13.8,2.45,-40.1,1),(19.55,1.82,-34.5,-1),
            (25.36,.98,-34.8,1),(30.6,1.44,-37.8,-1),(34.01,.58,-35.8,1),
            (37.98,1.74,-32.6,1),(45.52,.94,-34.,1),(50.45,1.71,-33.5,-1),
            (57.2,.93,-28.6,1),(66.6,2.4,-36.5,-1),(74.93,1.64,-34.4,1),
            (82.28,1.54,-37.,-1),(90.4,1.49,-35.2,1),(96.2,1.28,-37.8,1),
            (106.48,.87,-35.,-1),(110.7,.87,-34.,1),(114.34,.64,-36.,1),
            (118.34,1.51,-34.6,-1),(127.19,1.85,-33.3,1),(129.38,.86,-30.5,-1),
            (133.13,1.09,-36.8,-1),(140.22,1.01,-36.1,-1),(146.16,.92,-32.8,1),
            (149.85,.77,-34.1,-1),(155.91,1.92,-32.,-1),(161.55,3.1,-30.,1),
            (168.69,3.7,-35.,-1),(174.51,2.88,-35.,1),(178.8,1.56,-37.,-1)]:
            self.rush(time,dur,level,side)
        for t,pan,db1,pitch in [(1.36,-.44,-39.,.94),(5.78,.48,-46.,.76),(19.93,-.67,-38.,.91),
                 (23.67,.47,-36.8,.75),(27.18,.69,-40.,.93),(33.43,-.47,-36.,1.04),
                 (35.37,.62,-39,.78),(60.23,-.52,-35.2,.82),(65.51,.71,-39.5,1.03),(96.35,-.42,-37.8,.87),
                 (112.7,.62,-37.9,.81),(142.,-.51,-41.2,.71),(177.18,.62,-40.5,.89)]:
            self.birds(t,pan,db1,pitch)
        self.water(21.6,14.8,-42.1,.51)
        self.water(37.35,25.0,-36.65,0,True)
        self.rumble(44.92,-37.)
        self.water(135.9,9.74,-43.1,-.41)
        self.steps()
        self.bell(10.015,293.665,-32.,.35)
        self.bell(129.992,293.665,-23.5,-.13)
        self.bell(132.51,246.942,-32.4,.32)
        self.reverb()
        return self.fx

def analyze(path):
    p=subprocess.run([str(ROOT/'.tools/ffmpeg'),'-hide_banner','-nostats','-i',str(path),'-af','loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json','-f','null','-'],capture_output=True,text=True,check=True)
    result=json.loads(re.search(r'\{\s*"input_i".+?\}',p.stderr,re.S)[0])
    return {k:float(v) for k,v in result.items() if k.startswith('input_')}
def mixdown(out,design,write=True):
    music,sr=sf.read(out/'music.wav',dtype='float32')
    assert sr==SR and music.shape==(design.n,2)
    sound=design.compose()
    if write:sf.write(out/'environment.wav',sound,SR,subtype='PCM_24')
    mix=music+sound
    amp=min(gain(1.12),gain(-1.69)/np.max(np.abs(mix)))
    mix*=amp
    dest=out/'mix.wav'
    assert np.isfinite(mix).all() and np.max(np.abs(mix))<.91
    if not write:return mix
    sf.write(dest,mix,SR,subtype='PCM_24')
    report=dict(gain_db=db(amp),music_rms=db(rms(music)),environment_rms=db(rms(sound)),mix_rms=db(rms(mix)),
           sample_peak=db(np.max(np.abs(mix))),seconds=design.seconds,sample_rate=SR,samples=design.n,
           loop_delta=db(np.max(np.abs(mix[-1]-mix[0]))),levels=analyze(dest))
    print(json.dumps(report,indent=2))
    (out/'mix-qa.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':mixdown(OUT,Sound())
