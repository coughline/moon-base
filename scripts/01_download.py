"""Download the public NASA inputs into data/raw (about 380 MB). Skips files already there."""
import pathlib, urllib.request

RAW = pathlib.Path(__file__).resolve().parents[1] / "data" / "raw"
PGDA = "https://pgda.gsfc.nasa.gov/data/"
NAIF = "https://naif.jpl.nasa.gov/pub/naif/generic_kernels/"
FILES = [
    # 5 m terrain for Site01, "Connecting ridge" (Barker et al. 2021)
    PGDA + "LOLA_5mpp/Site01/Site01_final_adj_5mpp_surf.tif",   # height, m
    PGDA + "LOLA_5mpp/Site01/Site01_final_adj_5mpp_slp.tif",    # slope, degrees
    PGDA + "LOLA_5mpp/Site01/Site01_final_adj_5mpp_ldec.tif",   # laser returns per pixel
    # 80 m terrain, 80S to the pole: the distant mountains that block a low Sun
    PGDA + "LOLA_20mpp/LDEM_80S_80MPP_ADJ.TIF",
    # NASA's own 60 m average-sunlight map, used only as a check
    PGDA + "MoonIllumination/AVGVISIB_85S_060M_201608.TIF",
    # Sun and Moon positions. DE421 orientation matches the frame the terrain uses.
    NAIF + "spk/planets/de440s.bsp",
    NAIF + "pck/moon_pa_de421_1900-2050.bpc",
    NAIF + "fk/satellites/moon_080317.tf",
    NAIF + "lsk/naif0012.tls",
]

RAW.mkdir(parents=True, exist_ok=True)
for url in FILES:
    out = RAW / url.rsplit("/", 1)[1]
    if out.exists():
        print("have", out.name); continue
    tmp = out.with_suffix(".part")
    with urllib.request.urlopen(url, timeout=120) as r, open(tmp, "wb") as f:
        size = int(r.headers.get("Content-Length", 0))
        if "html" in r.headers.get("Content-Type", ""):
            raise SystemExit(f"{url} returned a web page, not data")
        while chunk := r.read(1 << 20):
            f.write(chunk)
    if size and tmp.stat().st_size != size:
        raise SystemExit(f"{out.name} is incomplete")
    tmp.rename(out)
    print("got", out.name, f"{out.stat().st_size/1e6:.1f} MB")
