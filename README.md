# Pick our home on the Moon

First version: one ridge near Shackleton crater, one month of sunlight, one decision. The visitor places solar panels on Connecting Ridge in 3D, plays the darkest lunar month of 2028 hour by hour, and compares their site with the computer's pick.

**Play it: https://coughline.github.io/moon-base/**

To run it locally, open `docs/index.html` in a browser. It needs the internet for the 3D library and font.

## Rebuild

Needs [uv](https://docs.astral.sh/uv/). Inputs are public and land in `data/`, which is not committed.

```
uv run python scripts/01_download.py    # about 380 MB from NASA
uv run python scripts/check_nasa.py     # about 1 minute: compare the method with published numbers
uv run python scripts/02_horizons.py    # about 20 minutes, can be stopped and resumed
uv run python scripts/03_page_data.py   # writes docs/data
```

## How the sunlight is worked out

1. **Horizons.** From each of 87,500 sites (20 m apart), trace a line in 720 directions and record how high the terrain rises. Lines use the 5 m grid nearby and an 80 m grid out to the distant mountains, with the Moon's curve included.
2. **Sun positions.** NASA's NAIF files give the Sun's direction each hour, in the same Moon-fixed frame as the terrain.
3. **Lookup.** The Sun is a disc about half a degree wide. For each hour, find how much of it sits above the horizon in its direction.

Hills don't move, so step 1 runs once. A different month only repeats steps 2 and 3.

## Files

- `scripts/common.py`: study area, spacing, panel heights, year
- `docs/rules.js`: what counts as dark, the slope limit, and what "best" means
- `DECISIONS.md`: choices, why, and which are still open
