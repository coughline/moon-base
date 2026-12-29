"""Compute the month of hourly sunlight and write the files the page reads (docs/data/*.js).

Files are gzip + base64 inside small scripts, so the page works from GitHub Pages, from an
artifact, or by double-clicking index.html.
"""
import base64, gzip, json
import numpy as np, rasterio
from common import *
from sunlight import series, longest_dark

OUT = ROOT / "docs" / "data"
MONTH = 709                    # hours in one lunar day-night cycle (29.53 Earth days)
PARTS = 8

# The month: the 709 hours of YEAR when the Sun rides lowest, i.e. the worst of southern winter.
_, utc, sun, rad = sun_vectors(f"{YEAR}-01-01", f"{YEAR+1}-02-01")
cx, cy = (XMIN + XMAX)/2, (YMIN + YMAX)/2
k = (cx*cx + cy*cy) / (4*R*R)
up = np.array([cy/R, cx/R, -(1 - k)]) / (1 + k)
el = np.degrees(np.arcsin(sun @ up))
mean = np.convolve(el, np.ones(MONTH)/MONTH, "valid")
i = int(mean[:-24].argmin()) // 24 * 24                      # start at midnight UTC
sl = slice(i, i + MONTH)
print("month", utc[i], "to", utc[i+MONTH-1], f"| mean Sun height {mean[i]:.2f} deg")
flat = sun - (sun @ up)[:, None]*up
az = np.degrees(np.arctan2(flat[:, 1], flat[:, 0])) % 360     # clockwise from grid +y

gx, gy = (g.ravel().astype(float) for g in np.meshgrid(xs, ys))
hz = np.load(WORK / "horizons.npy", mmap_mode="r")


def month_at(k):
    """Hourly share of the Sun showing at every site, for panels at HEIGHTS[k]."""
    vis = series(gx, gy, hz[:, k].astype(np.float32) / 100, sun[sl], rad[sl])
    dark, share = longest_dark(vis, 0.5), vis.mean(1)
    for name, p in (("sunniest", share.argmax()), ("shortest dark", np.lexsort((-share, dark))[0])):
        print(f"{HEIGHTS[k]:.0f} m, {name}: {share[p]:.1%} sun, {dark[p]} h dark, x {gx[p]:.0f} y {gy[p]:.0f}, "
              f"slope {slope.ravel()[p]:.0f}")
    return vis


def block(name, how):
    """Summarise the 4 x 4 five-metre pixels inside each 20 m site."""
    with rasterio.open(RAW / f"Site01_final_adj_5mpp_{name}.tif") as d:
        r, c = int((d.transform.f - YMAX) / 5), int((XMIN - d.transform.c) / 5)
        a = d.read(1)[r:r + NY*4, c:c + NX*4]
    return how(a.reshape(NY, 4, NX, 4), axis=(1, 3))


z, slope = block("surf", np.mean), block("slp", np.mean)
hits = block("ldec", lambda a, axis: (a > 0).sum(axis=axis))   # five-metre pixels with a laser reading
print(f"sites with no laser reading at all: {(hits == 0).mean():.0%}")


def pack(name, a):
    (OUT / f"{name}.js").write_text(
        f'(window.MOON??={{}})["{name}"]="{base64.b64encode(gzip.compress(a.tobytes(), 9, mtime=0)).decode()}";\n')
    print(name, f"{(OUT / f'{name}.js').stat().st_size/1e6:.2f} MB")


OUT.mkdir(parents=True, exist_ok=True)
z0 = float(z.min())
pack("height", np.round((z - z0) * 10).astype("<u2"))          # decimetres above the lowest site
pack("slope", np.round(slope * 4).astype("u1"))                # quarter degrees
pack("hits", hits.astype("u1"))
rows = np.array_split(np.arange(NY), PARTS)
for name, k in PAGE_HEIGHTS.items():
    v = np.round(month_at(k) * 15).astype("u1")                # Sun showing, in fifteenths
    v = np.pad(v, ((0, 0), (0, MONTH % 2)))
    v = v[:, ::2] | (v[:, 1::2] << 4)
    for n, r in enumerate(rows):
        pack(f"{name}{n}", v[r[0]*NX:(r[-1] + 1)*NX])
meta = dict(nx=NX, ny=NY, cell=CELL, xmin=XMIN, ymax=YMAX, z0=round(z0, 1), hours=MONTH, start=utc[i] + "Z",
            panels={n: HEIGHTS[k] for n, k in PAGE_HEIGHTS.items()}, parts=PARTS, az=[round(float(a), 1) for a in az[sl]],
            el=[round(float(e), 2) for e in el[sl]])
(OUT / "meta.js").write_text("(window.MOON??={}).meta=" + json.dumps(meta) + ";\n")
