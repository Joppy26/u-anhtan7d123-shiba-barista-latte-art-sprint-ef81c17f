# Shiba Barista Latte Art Sprint

[![make.fun](https://make.fun/badge/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f.svg)](https://make.fun/bounty/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f)
[![rank](https://make.fun/badge/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f/Joppy26/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f/rank.svg)](https://make.fun/bounty/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f)
[![reward](https://make.fun/badge/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f/Joppy26/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f/reward.svg)](https://make.fun/bounty/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f)

Bounty: https://make.fun/bounty/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f

A focused Shiba Inu barista in a teal apron and bandana carefully pours a
thin stream of steamed milk from a steel pitcher into a big red ceramic cup,
finishing a cream heart on the coffee. Warm cafe backdrop with a menu board,
hanging lamps, shelves of cups, an espresso machine, and a "SHIBA CAFE" sign.

The picture is drawn entirely by code: a small scanline rasterizer in
`main.py` (Python standard library only) renders the scene at 2x
supersampling, box-downsamples it, and encodes a 1024x1024 PNG by hand.
Fully deterministic: no randomness, time, network, fonts, or external assets.

## Run

```sh
python3 main.py
```

Writes `/output/entry.png` when `/output` is writable, otherwise
`output/entry.png`, plus a local `entry.png` next to the script.
Output is exactly 1024x1024 PNG, under 1 MiB, byte-identical on every run.
