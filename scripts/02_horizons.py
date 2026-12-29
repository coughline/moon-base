"""For every site, find how high the terrain rises in each direction (its horizon).

Why horizons: hills don't move. Trace them once and any hour of any year becomes a lookup:
is the Sun above the horizon in the direction it sits?

A ray leaves each site in each direction. It reads the 5 m grid while inside it, then the
80 m grid out to the mountains. Heights go onto a sphere, so distant ground drops away with
the Moon's curve. A ray stops once nothing farther out could be tall enough to matter: the
tallest ground beyond each distance is worked out first, so stopping early loses nothing.
"""
import math, time
import numba, numpy as np, rasterio
from numba import njit, prange
from common import *


def load(name):
    with rasterio.open(RAW / name) as d:
        return d.read(1).astype(np.float32), d.transform.c, d.transform.f, d.transform.a


@njit(fastmath=True)
def bil(a, x0, y0, c, x, y):
    u, v = (x - x0) / c - 0.5, (y0 - y) / c - 0.5
    i, j = int(math.floor(v)), int(math.floor(u))
    if i < 0 or j < 0 or i + 1 >= a.shape[0] or j + 1 >= a.shape[1]:
        return np.nan
    f, g = v - i, u - j
    return (1-f)*((1-g)*a[i, j] + g*a[i, j+1]) + f*((1-g)*a[i+1, j] + g*a[i+1, j+1])


def tallest_beyond(far, f0, f1, fc, cx, cy, reach):
    """Tallest ground at least k km from any site; reach covers how far sites sit from the centre."""
    x = f0 + fc*(np.arange(far.shape[1]) + 0.5); y = f1 - fc*(np.arange(far.shape[0]) + 0.5)
    km = ((np.hypot(x[None] - cx, y[:, None] - cy) + reach) / 1000).astype(np.int64)
    top = np.full(km.max() + 2, -1e5)
    ok = np.isfinite(far)
    np.maximum.at(top, km[ok], far[ok])
    return np.maximum.accumulate(top[::-1])[::-1]


@njit(parallel=True, fastmath={"contract", "arcp", "reassoc"})
def horizons(px, py, near, n0, n1, nc, far, f0, f1, fc, top, hts, naz):
    n, nh = len(px), len(hts)
    out = np.empty((n, nh, naz), np.float32)
    for p in prange(n):
        x, y = px[p], py[p]
        ground = R + bil(near, n0, n1, nc, x, y)
        kp = 4*R*R + x*x + y*y
        best = np.empty(nh)
        for a in range(naz):
            az = 2*math.pi*a/naz                  # clockwise from grid +y
            sx, cy = math.sin(az), math.cos(az)
            best[:] = -9.0
            d = nc
            while True:
                qx, qy = x + d*sx, y + d*cy
                z = bil(near, n0, n1, nc, qx, qy)
                inside = z == z
                if not inside:
                    z = bil(far, f0, f1, fc, qx, qy)
                    if z != z: break
                # exact angle at the Moon's centre between two stereographic points
                chord = d * 4*R*R / math.sqrt(kp * (4*R*R + qx*qx + qy*qy))
                s = chord / (2*R)            # sine of half the angle between them
                r1 = R + z; ct, st = 1 - 2*s*s, 2*s*math.sqrt(1 - s*s)
                num, den = r1*ct - ground, r1*st
                for h in range(nh):
                    t = (num - hts[h]) / den
                    if t > best[h]: best[h] = t
                if d > 8000.0:
                    zt = R + top[int(d/1000)]
                    if (zt*ct - ground - hts[0]) / (zt*st) < best[nh-1]: break
                d += max(nc, d*0.01) if inside else max(fc, d*0.002)
            for h in range(nh): out[p, h, a] = math.degrees(math.atan(best[h]))
    return out


def run(gx, gy, hts=HEIGHTS, naz=NAZ, blur=1):
    """blur=12 averages the 5 m grid to 60 m on NASA's own pixel edges, for checking only."""
    near, far = load("Site01_final_adj_5mpp_surf.tif"), load("LDEM_80S_80MPP_ADJ.TIF")
    if blur == 12:
        z = near[0][4:, 8:]; n = min(z.shape) // 12
        near = (z[:n*12, :n*12].reshape(n, 12, n, 12).mean((1, 3)), near[1] + 40, near[2] - 20, 60.0)
    cx, cy = (XMIN + XMAX)/2, (YMIN + YMAX)/2
    top = tallest_beyond(*far, cx, cy, np.hypot(gx - cx, gy - cy).max())
    return horizons(gx.astype(float), gy.astype(float), *near, *far, top, np.array(hts, float), naz)


if __name__ == "__main__":
    # Works in blocks of rows, each saved as it finishes, so a stopped run picks up where it left off.
    # Delete data/work/blocks after changing anything in common.py. Takes about 15 minutes.
    numba.set_num_threads(max(1, numba.get_num_threads() - 2))
    blocks = WORK / "blocks"; blocks.mkdir(parents=True, exist_ok=True)
    parts = []
    for r in range(0, NY, 25):
        f = blocks / f"{r:04d}.npy"
        if not f.exists():
            t = time.time()
            gx, gy = (g.ravel() for g in np.meshgrid(xs, ys[r:r+25]))
            hz = run(gx, gy)
            np.save(f, np.round(hz * 100).astype(np.int16))      # hundredths of a degree
            print(f"rows {r}-{r+24} of {NY}: {time.time()-t:.0f} s", flush=True)
        parts.append(np.load(f))
    np.save(WORK / "horizons.npy", np.concatenate(parts))
    print("done")
