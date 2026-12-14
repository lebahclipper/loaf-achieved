# Loaf Achieved: A Flour-Dusted Robot's First Sourdough

[![make.fun](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)
[![rank](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/lebahclipper/loaf-achieved/rank.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)
[![reward](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/lebahclipper/loaf-achieved/reward.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)

A tiny, earnest kitchen robot — apron and face dusted white with flour,
floury handprints on its apron, one glowing amber eye wide with wonder and
the other squinting with pride — hoists a hilariously lopsided sourdough
loaf on a tilted board. The loaf sags over the board's edge, a drip of dough
escaping, motion ticks and a flying sweat drop selling the near-slide, while
flour puffs and sparkles drift through a warm, uncluttered kitchen: morning
window, herb pot, jar shelf, bunting, flour sack and mixing bowl.

## How it works

`main.py` is a stdlib-only procedural illustrator (no PIL). It draws filled
spans — ellipses, rounded rectangles, polygons, capsules and wobbling
organic blobs for the dough — into an RGB buffer at twice the final
resolution, box-downsamples for smooth edges, and encodes the PNG by hand
with `zlib` + `struct`. Fully deterministic, runs in about a second.

## Run

```sh
python3 -P -s main.py            # writes /output/entry.png (1024x1024)
MAKEFUN_OUTPUT_DIR=/tmp/out python3 -P -s main.py   # or pick a directory
```
