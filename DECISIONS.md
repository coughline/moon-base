# Decisions

Claude picked these starting values so there was something to look at. Each one marked **open** stays that way until Eric confirms or changes it.

| Choice | Now | Why | What else it could be |
|---|---|---|---|
| Ridge | Connecting Ridge, NASA Site01 (open) | Runs between Shackleton and de Gerlache, and has a published study to check against | Shackleton rim (Site04), or Malapert or Nobile, which are on NASA's current list |
| Month | April 3 to May 2, 2028 (open) | The Sun rides lowest, so it is the hardest test of a site | An average month, or a full year |
| Panel height | 2 m at first, with a switch to a 10 m mast | Both heights are in the published study, and the visitor sees what a mast buys | One fixed height |
| Loading | 10 m data (2 MB) loads only when someone presses the switch | Eric left load times to Claude. The page opens as fast as it did with one height | Load both at the start, about twice the wait |
| Site spacing | 20 m | Keeps each panel height near 2 MB | 5 m, about 16 times the data |
| Dark hour | Under half the Sun's disc showing (open) | Simple to explain | See the test below |
| Steepest ground | 10 degrees over 20 m (open) | A placeholder, not from a source | 5 or 15 gave the same winners |
| Best site | Shortest dark stretch, then most sun (**Eric chose this, December 28, 2026**) | The longest night sets how much battery a base needs | Most sun overall, or a blend |

## What makes a site best

Eric chose the shortest night on Claude's recommendation. With panels at 2 m, it gives up about 3 points of sunlight over the month. The two obvious meanings of "best" pick different places:

| Panels | Rule | Sun over the month | Longest dark stretch |
|---|---|---|---|
| 2 m | Shortest dark stretch | 53.2% | 126 hours |
| 2 m | Most sun | 56.6% | 130 hours |
| 10 m | Shortest dark stretch | 60.4% | 82 hours |
| 10 m | Most sun | 71.4% | 97 hours |

The shortest-dark site is the same place at both heights. On a 10 m mast the choice costs more: 11 points of sunlight for 15 fewer dark hours.

With panels at 2 m, changing the dark-hour rule matters too. At 25% of the disc the same two sites win. At 90%, the sunniest site's longest dark stretch grows to 173 hours, and the shortest-dark winner moves to a spot 60 m from it, with 134 hours.

## Checks

- **NASA's average sunlight map, 18.6 years, ground level.** With our terrain blurred to the map's 60 m detail, 700 random sites averaged 0.330 against NASA's 0.333 (typical difference 0.029). On the 300 sites NASA rates brightest we read lower, 0.540 against 0.596.
- **Full 5 m terrain, same places.** Random sites drop to 0.299, and the brightest 300 to 0.406. At ground level, small bumps block a low Sun. NASA's 60 m map can't see them.
- **Glaser et al. (2014), same ridge, 19 years.** Their best spots were lit 92.27% of the time at 2 m and 95.65% at 10 m. Our best among the 1,000 test sites were 86.1% and 92.4%. We sampled 1,000 places and they searched for the best, so ours should be lower, but this has not been matched exactly.
- **Map orientation.** Shackleton's floor falls where its published position says it should.

## Known limits

- The answer key in the idea doc is NASA's nine Artemis III candidate regions. Connecting Ridge was on the earlier list of thirteen and is not on the list of nine.
- About 90% of the 5 m grid is filled in between laser readings. 18% of our 20 m sites hold no reading at all.
- Sunlight only: no batteries, dust, panel output or crew.
