"""Check the method against published numbers before trusting it.

1. NASA's 60 m average-sunlight map (Mazarico et al. 2011, 2016 release): same places, ground
   level, averaged over 18.6 years.
2. Glaser et al. (2014) for this ridge: best spots lit 92.27% of the time at 2 m, 95.65% at 10 m.
"""
import importlib
import numpy as np, rasterio
from common import *
from sunlight import average

hzmod = importlib.import_module("02_horizons")
rng = np.random.default_rng(1)
with rasterio.open(RAW / "AVGVISIB_85S_060M_201608.TIF") as d:
    nasa, x0, y0 = d.read(1) * 4e-5, d.transform.c, d.transform.f

cols = np.arange(int((XMIN - x0) // 60) + 1, int((XMAX - x0) // 60))
rows = np.arange(int((y0 - YMAX) // 60) + 1, int((y0 - YMIN) // 60))
J, I = (g.ravel() for g in np.meshgrid(cols, rows))
v = nasa[I, J]
# 700 random pixels, plus the 300 NASA rates brightest, where panels would go
pick = np.concatenate([rng.choice(len(v), 700, replace=False), np.argsort(v)[-300:]])
gx, gy, v = x0 + 60*(J[pick] + 0.5), y0 - 60*(I[pick] + 0.5), v[pick]

# every 7th hour: still 23,000 Sun positions, and 7 shares no factor with the lunar month
_, _, sun, rad = sun_vectors("2010-01-01", "2028-08-07", 7)
hz = hzmod.run(gx, gy)
m = [average(gx, gy, hz[:, h], sun, rad) for h in range(len(HEIGHTS))]
# Like for like: NASA's map cannot see bumps smaller than 60 m, so blur our terrain to match.
like = average(gx, gy, hzmod.run(gx, gy, (0.0,), NAZ, blur=12)[:, 0], sun, rad)
for label, a in (("terrain blurred to 60 m", like), ("full 5 m terrain", m[0])):
    for name, s in (("random", slice(0, 700)), ("brightest", slice(700, None))):
        d = a[s] - v[s]
        print(f"{label:24s} {name:10s} ours {a[s].mean():.3f} NASA {v[s].mean():.3f} | bias {d.mean():+.3f} "
              f"| median abs diff {np.median(abs(d)):.3f} | r {np.corrcoef(a[s], v[s])[0,1]:.3f}")
for h, a in zip(HEIGHTS, m):
    k = a.argmax(); print(f"best at {h:>4} m: {a[k]:.4f} at x {gx[k]:.0f}, y {gy[k]:.0f}")
np.savez(WORK / "check.npz", nasa=v, ours=m[0], like=like, x=gx, y=gy)
