#!/usr/bin/env python3
"""M161 P2a: diff the paint-sequence dumps' menu-band region.
The band sits at rows ~20..40, items drawn from x=11 left-flowing.
For each dump: count dark (glyph) pixels in band rows split into 5 item
columns (Registry/Edit/View/Favourites/Help). The dump that LOSES columns
identifies the wiping pass."""
import glob
from PIL import Image

BAND_Y0, BAND_Y1 = 2, 20
COLS = [(11, 65), (70, 100), (105, 140), (145, 214), (220, 252)]  # item x-ranges

for f in sorted(glob.glob('/tmp/paintseq/*.bmp')):
    im = Image.open(f).convert('L')
    px = im.load()
    cov = []
    for x0, x1 in COLS:
        dark = 0
        for xx in range(x0, min(x1, im.width)):
            for yy in range(BAND_Y0, BAND_Y1):
                if px[xx, yy] < 110:
                    dark += 1
        cov.append('#' if dark > 6 else '.')
    # also whole-row dark count to see text present anywhere in band
    rowdark = sum(1 for xx in range(0, im.width, 2) for yy in range(BAND_Y0, BAND_Y1) if px[xx, yy] < 110)
    print(f.split('/')[-1], ''.join(cov), 'rowdark=', rowdark)
