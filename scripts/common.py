"""Shared settings and geometry. Change a study choice here, then rerun scripts 02 to 04."""
import pathlib
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW, WORK = ROOT / "data" / "raw", ROOT / "data" / "work"
R = 1737400.0                         # Moon radius the elevation data is measured from, m

# Study area in south polar stereographic metres: the crest of Connecting Ridge.
XMIN, XMAX, YMIN, YMAX = -14000, -7000, -14500, -9500
CELL = 20                             # spacing of the sites a visitor can pick, m
HEIGHTS = (0.0, 2.0, 10.0)            # panel heights above ground, m
PAGE_HEIGHTS = {"sun": 1, "tall": 2}    # page file name -> index into HEIGHTS: 2 m at first, 10 m on request
NAZ = 720                             # horizon directions (every half degree)
YEAR = 2028                           # the darkest lunar month of this year is used

NX, NY = (XMAX - XMIN) // CELL, (YMAX - YMIN) // CELL
xs = XMIN + CELL * (np.arange(NX) + 0.5)
ys = YMAX - CELL * (np.arange(NY) + 0.5)   # north row first, like the rasters


def sun_vectors(start, stop, step_h=1.0):
    """Sun direction in the Moon-fixed frame the terrain uses (MOON_ME, DE421), and its half-width."""
    import spiceypy as sp
    for k in ("naif0012.tls", "de440s.bsp", "moon_pa_de421_1900-2050.bpc", "moon_080317.tf"):
        sp.furnsh(str(RAW / k))
    et = np.arange(sp.str2et(start), sp.str2et(stop), step_h * 3600.0)
    p = np.array([sp.spkpos("SUN", t, "MOON_ME", "LT+S", "MOON")[0] for t in et])
    utc = [sp.et2utc(t, "ISOC", 0) for t in et]
    sp.kclear()
    d = np.linalg.norm(p, axis=1)
    return et, utc, p / d[:, None], np.arcsin(695700.0 / d)
