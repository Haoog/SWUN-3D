from pathlib import Path
import numpy as np
from math import pi
import sys
D=Path('work/film')
def unit(a):return a/np.linalg.norm(a)
def sample(eye,look,t=0,fov=45,bank=0,jitter=(0.,0.),sun=(-.58,-.69,.95),intensity=1.25,weather=(0,0,0,0),season=(0,0,0,0),film=(1,0,1,1)):
    front=unit(np.array(look)-eye)
    a=np.deg2rad(bank)
    r=unit(np.cross(front,[0,0,1]))
    r=r*np.cos(a)+np.cross(r,front)*np.sin(a)
    u=np.cross(r,front)
    return np.array([*eye,t,*r,np.tan(np.deg2rad(fov/2)),*u,jitter[0],*front,jitter[1],*unit(np.array(sun)),intensity,*weather,*season,*film],dtype='<f4')
def offset(i,n):
    if n==1:return [0,0]
    return [(i+.5)/n-.5, ((i+.5)*.61803398875+.35)%1-.5]
def test(n):
    views=[([616,-270,15],[604,-182,9],40),([341,-149,39],[330,-15,6],41),([331,-87,3.8],[331,52,10],54),([850,-710,465],[340,98,17],48),([755,113,56],[444,123,5],39),([127,241,88],[180,439,5],44),([530,-95,35],[616,-17,13],48),([404,-170,15],[399,30,12],59)]
    a=np.array([sample(eye,look,idx,fov,jitter=offset(i,n)) for idx,(eye,look,fov) in enumerate(views) for i in range(n)])
    a.tofile(D/'test.bin')
if __name__=='__main__':test(int(sys.argv[1]))
