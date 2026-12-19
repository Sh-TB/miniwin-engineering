#!/usr/bin/env python3
# M153 Phase 3 — 3-way comparison sheets: MiniWin | Wine 9.0 | Wine 12.0-rc2(wow64)
import os
from PIL import Image, ImageDraw

OUT = '/home/z/my-project/download/render'
NAMES = ['winrar','notepadpp','autoruns','bginfo','diskmon','procmon','produkey','rammap','searchmyfiles','zoomit']
H = 340
LABEL_H = 22

def load(p):
    if not os.path.exists(p) or os.path.getsize(p) == 0:
        return Image.new('RGB', (420, H), (60, 20, 20))
    im = Image.open(p).convert('RGB')
    w = int(im.width * H / im.height)
    return im.resize((w, H))

for n in NAMES:
    panes = [
        ('MiniWin', load(f'{OUT}/miniwin/{n}.png'), (255, 220, 120)),
        ('Wine 9.0', load(f'{OUT}/wine/{n}.png'), (140, 220, 255)),
        ('Wine 12.0-rc2 (wow64)', load(f'{OUT}/wine12/{n}.png'), (180, 255, 160)),
    ]
    W = sum(p.width for _, p, _ in panes) + 12 * (len(panes) - 1)
    sheet = Image.new('RGB', (W, H + LABEL_H), (24, 24, 24))
    d = ImageDraw.Draw(sheet)
    x = 0
    for label, im, col in panes:
        sheet.paste(im, (x, LABEL_H))
        d.text((x + 4, 4), f'{label}: {n}', fill=col)
        x += im.width + 12
    sheet.save(f'{OUT}/m153_{n}.png')
print('sheets done:', len(NAMES))
