"""Shared grade profile for Minda Road and the cut-and-cover underpass."""

ROAD_Y = 122.0
ROAD_HALF_WIDTH = 14.0
WEST_RAMP_START = -42.0
WEST_RAMP_END = 95.0
EAST_RAMP_START = 563.0
EAST_RAMP_END = 848.0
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
