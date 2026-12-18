#!/usr/bin/env python3
# M152 Phase 3b — build per-guest comparison sheets: miniwin | wine side by side.
import os
from PIL import Image, ImageDraw

OUT = '/home/z/my-project/download/render'
NAMES = ['winrar','notepadpp','autoruns','bginfo','diskmon','procmon','produkey','rammap','searchmyfiles','zoomit']
H = 380  # each pane height
LABEL_H = 22

def load(p):
    im = Image.open(p).convert('RGB')
    w = int(im.width * H / im.height)
    return im.resize((w, H))

for n in NAMES:
    mp, wp = f'{OUT}/miniwin/{n}.png', f'{OUT}/wine/{n}.png'
    if not (os.path.exists(mp) and os.path.exists(wp)):
        print(n, 'MISSING'); continue
    a, b = load(mp), load(wp)
    sheet = Image.new('RGB', (a.width + b.width + 12, H + LABEL_H), (24, 24, 24))
    sheet.paste(a, (0, LABEL_H)); sheet.paste(b, (a.width + 12, LABEL_H))
    d = ImageDraw.Draw(sheet)
    d.text((4, 4), f'MiniWin: {n}', fill=(255, 220, 120))
    d.text((a.width + 16, 4), f'Wine 9.0: {n}', fill=(140, 220, 255))
    sheet.save(f'{OUT}/cmp_{n}.png')
    print(n, 'sheet', sheet.size)
