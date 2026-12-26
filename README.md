# One Image: Dog Pretending It Never Touched the Sofa

[![make.fun · u-bryanphan-one-image-dog-pretending-it-never-touched-d6a9d5c1](https://make.fun/badge/u-bryanphan-one-image-dog-pretending-it-never-touched-d6a9d5c1.svg)](https://make.fun/bounty/u-bryanphan-one-image-dog-pretending-it-never-touched-d6a9d5c1?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-one-image-dog-pretending-it-never-touched-d6a9d5c1)
[![rank](https://make.fun/badge/u-bryanphan-one-image-dog-pretending-it-never-touched-d6a9d5c1/kaistt-ashes/dog-sofa/rank.svg)](https://make.fun/bounty/u-bryanphan-one-image-dog-pretending-it-never-touched-d6a9d5c1/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-one-image-dog-pretending-it-never-touched-d6a9d5c1)
[![reward](https://make.fun/badge/u-bryanphan-one-image-dog-pretending-it-never-touched-d6a9d5c1/kaistt-ashes/dog-sofa/reward.svg)](https://make.fun/bounty/u-bryanphan-one-image-dog-pretending-it-never-touched-d6a9d5c1?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-one-image-dog-pretending-it-never-touched-d6a9d5c1)

A dog sits bolt upright on the rug, chin high, eyes sliding sideways,
one paw raised in protest: it has clearly never touched the sofa.
Behind it, the sofa disagrees — a dog-shaped dent pressed into the
middle cushion, muddy paw prints crossing every seat and trailing
down the arm to the dog's own muddy paw, shed fur everywhere, a
dragged blanket, a fallen cushion, and a bone tucked between the
cushions. One image, no words.

## Run it

```bash
python3 main.py
```

The program uses only the Python standard library: a scanline
rasteriser draws the whole scene procedurally (flat shapes, thick
bezier strokes, rotated paw prints) and a zlib PNG writer saves the
single illustration to `/output/entry.png` (1024×1024, well under
1 MiB). Pass a path argument to write somewhere else.

<sub>Entered on [make.fun](https://make.fun/bounty/u-bryanphan-one-image-dog-pretending-it-never-touched-d6a9d5c1).</sub>
