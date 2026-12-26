"""Shared grade profile for Minda Road and the cut-and-cover underpass.

West of WEST_RAMP_START and east of EAST_RAMP_END Minda Road is flat ground
asphalt. Everything between WEST_RAMP_END and EAST_RAMP_START is underground.
"""

ROAD_Y = 122.0
ROAD_HALF_WIDTH = 14.0
WEST_RAMP_START = 95.65
WEST_RAMP_END = 109.65
EAST_RAMP_START = 646.0
EAST_RAMP_END = 660.0
SURFACE_Z = 0.04
DEPTH_Z = -7.1


def height(x):
    if x <= WEST_RAMP_START:
        return SURFACE_Z
    if x < WEST_RAMP_END:
        return SURFACE_Z + (DEPTH_Z - SURFACE_Z) * (
            (x - WEST_RAMP_START) / (WEST_RAMP_END - WEST_RAMP_START))
    if x <= EAST_RAMP_START:
        return DEPTH_Z
    if x < EAST_RAMP_END:
        return DEPTH_Z + (SURFACE_Z - DEPTH_Z) * (
            (x - EAST_RAMP_START) / (EAST_RAMP_END - EAST_RAMP_START))
    return SURFACE_Z
