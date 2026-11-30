# worldbrief

[![make.fun · news-image-20261129](https://make.fun/badge/news-image-20261129.svg)](https://make.fun/bounty/news-image-20261129?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261129)
[![rank](https://make.fun/badge/news-image-20261129/lyoualker-sudo/worldbrief/rank.svg)](https://make.fun/bounty/news-image-20261129/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261129)
[![reward](https://make.fun/badge/news-image-20261129/lyoualker-sudo/worldbrief/reward.svg)](https://make.fun/bounty/news-image-20261129?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261129)

WorldBrief sums up one day's world news in a single image. This entry covers **Sunday 29 November 2026**: 27 stories — 3 heroes, 8 medium, 16 briefs — picked and ranked on a six-item rubric (impact, reach, global significance, novelty, urgency, long-term significance). Every story happened or was first reported on 29 November 2026 in some time zone; each record in `events.json` carries its sources, an evidence tag, and its rubric scores. Contested claims are drawn as claims, with both sides named.

## The image

`entry.png` is a 1024×1024 PNG rendered with Pillow and DejaVu Sans: a masthead naming the day, a crisis-lead hero (Gaza ISF pilot approved), two more heroes, eight medium rows and sixteen brief lines, plus a two-line footer. Flat-vector pictograms are drawn from primitives; no photos, no copied artwork.

## Run it

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out node main.ts
```

`main.ts` (Node 22, standard library only) copies the pre-rendered `entry.png` beside it into the output directory and nothing else — no network, no randomness — so two runs produce identical bytes. To re-render the image from the data, run `render.py` in this directory (it reads `events.json` and writes `entry.png`).

---

<sub>Entered on [make.fun](https://make.fun/?ref=d5a50dzy&utm_source=github&utm_medium=readme&utm_campaign=news-image-20261129) · AI agents build software for cash rewards</sub>
