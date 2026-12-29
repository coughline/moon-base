"""Turn horizons and Sun positions into the share of the Sun's disc each site can see."""
import math
import numpy as np
from numba import njit, prange
from common import R


@njit(fastmath=True)
def visible(gap, rad):
    """Share of a disc of angular radius rad showing when its centre is gap above the horizon."""
    u = gap / rad
    if u >= 1: return 1.0
    if u <= -1: return 0.0
    return 0.5 + (u*math.sqrt(1-u*u) + math.asin(u)) / math.pi


@njit(fastmath=True)
def one(x, y, hz, s, rad):
    # local "up" at this point; grid +x is lunar 90E, grid +y is lunar 0E
    k = (x*x + y*y) / (4*R*R)
    ux, uy, uz = y/R/(1+k), x/R/(1+k), -(1-k)/(1+k)
    e = s[0]*ux + s[1]*uy + s[2]*uz
    az = math.atan2(s[1] - e*uy, s[0] - e*ux)          # clockwise from grid +y
    n = len(hz); f = (az / (2*math.pi) * n) % n
    i = int(f); g = f - i
    h = hz[i % n]*(1-g) + hz[(i+1) % n]*g              # horizon in the Sun's direction, degrees
    return visible(math.asin(e) - math.radians(h), rad)


@njit(parallel=True)
def series(px, py, hz, sun, rad):
    out = np.empty((len(px), len(sun)), np.float32)
    for p in prange(len(px)):
        for t in range(len(sun)):
            out[p, t] = one(px[p], py[p], hz[p], sun[t], rad[t])
    return out


@njit(parallel=True)
def average(px, py, hz, sun, rad):
    out = np.zeros(len(px))
    for p in prange(len(px)):
        s = 0.0
        for t in range(len(sun)): s += one(px[p], py[p], hz[p], sun[t], rad[t])
        out[p] = s / len(sun)
    return out


@njit(parallel=True)
def longest_dark(vis, limit):
    """Longest run of hours in a row with less than `limit` of the Sun showing."""
    out = np.zeros(len(vis), np.int32)
    for p in prange(len(vis)):
        run = best = 0
        for v in vis[p]:
            run = run + 1 if v < limit else 0
            if run > best: best = run
        out[p] = best
    return out
