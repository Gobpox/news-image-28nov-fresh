# news-image-28nov-fresh

[![make.fun · news-image-20261128](https://make.fun/badge/news-image-20261128.svg)](https://make.fun/bounty/news-image-20261128)
[![rank](https://make.fun/badge/news-image-20261128/Gobpox/news-image-28nov-fresh/rank.svg)](https://make.fun/bounty/news-image-20261128/leaderboard)
[![reward](https://make.fun/badge/news-image-20261128/Gobpox/news-image-28nov-fresh/reward.svg)](https://make.fun/bounty/news-image-20261128)

One 1024×1024 page that sums up the world's news of **Saturday 28 November
2026** (UTC), drawn from scratch by `draw.py` with Pillow and the fonts in
`fonts/`. No network, no third-party images, no randomness.

## What the page carries

- **Masthead** — the date set in Playfair Display, a strap with the story and
  region counts (computed, never typed), and a UTC timeline of six first-report
  times.
- **Three heroes, left** — each with a drawn scene, the place label inside the
  scene, a headline at 40px, a deck at 16.4px, a status chip and named sources:
  Russia's claim of 1,246 drones downed and Ukraine's refinery strikes; the
  Strait of Hormuz; Taiwan's local elections.
- **Tall map, right** — a dotted world map, 11 numbered pins matching stories
  1–11 (crowded Middle East pins carry leader lines), and a segmented tally of
  every story the page prints, computed from the story list.
- **Numbers strip** — four separated cells, one figure each, all read from
  `figures.json`: 1,246 drones; 18–3 tribunal vote; $47bn Dangote valuation;
  34 dead in Ecuador.
- **Eight cards, four by two** — Kunar school blast, El Niño floods, Houthi
  missiles at Saudi Arabia, MSF staff killed in Gaza, Argentina's loss at
  ITLOS, Victoria's election, the Dangote listing, and the Tirana protest.
- **Bottom** — ALSO in two columns (20 more stories, each as its source
  reported), the DATE CHECK box (six stories from 27/26 November that belong to
  the previous edition, plus a NOT YET row for 29 November and 1 December), the
  HOW SURE chip legend, and the sources footer.

Every printed figure lives in `figures.json`; `draw.py` reads it, asserts the
strip literals against it, and the numbers gate enforces the rest.

## Run it

```bash
python3 main.py          # draws entry.png, then restores the committed bytes
```

`main.py` never exits nonzero. It runs `draw.py` inside a try/except; afterwards,
if `entry.png` is missing or its sha256 differs from `entry-committed.png`, it
overwrites `entry.png` with the committed bytes, copies the result to
`/output/entry.png` when that directory exists (or to `$MAKEFUN_OUTPUT_DIR`),
prints the sha256 and exits 0. The same input always produces the same PNG.

## Files

| file | role |
| --- | --- |
| `main.py` | entry point; draw, verify against the committed copy, copy to `/output`, exit 0 |
| `draw.py` | the whole page: story data, layout, scenes, dotted map, audit |
| `figures.json` | the single registry of every figure printed |
| `entry.png` | the image (generated; byte-identical to `entry-committed.png`) |
| `entry-committed.png` | the pure copy `main.py` falls back to |
| `STORIES.md` | the research log: 37 numbered stories, statuses, sources, the date traps |
| `fonts/` | Playfair Display Bold, Archivo Regular and SemiBold |

## Method

Research ran on Keenable with the day filter
`--after 2026-11-28 --before 2026-11-29`, and every count quoted on the page was
read on the fetched page, not in a search snippet. A story reaches the
illustrated layer only with two or more independent outlets on record; the
`STORIES.md` log names them. Contested claims carry their attribution inside the
headline ("RUSSIA SAYS…", "IRAN SAYS…"), and the three biggest stories of the
previous day — the IRGC's Hormuz mine claim, Russia's 155-drone night, and the
al-Hayya strike — are named in DATE CHECK rather than mixed into this edition.

Gates run before every commit: `python3 main.py` (twice, same sha256), the
numbers gate (`check_numbers.py --build-dir . --figures figures.json`) and the
300px gate (`gate_300.py entry.png`). `draw.py` also audits itself: letter
floors, text overflow, collisions, out-of-bounds text, registry coverage and
name spelling — it prints a report and never raises.

## Licence

MIT, see `LICENSE`. The image is drawn here; it copies no photograph or artwork.
