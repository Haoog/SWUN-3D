"""Coordinates shared by the actual timber walk, light rails and film cast."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import lake

PLATFORM = lake.PLATFORM_RADIUS
LAKE = (331.,-46.)
STELE = tuple(u+v for u,v in zip(LAKE,lake.MONUMENT_CENTER))
BRIDGES = lake._bridges(lake._shoreline())

def world(point):
    x,y,z=point
    return (LAKE[0]+x,LAKE[1]+y,z)
