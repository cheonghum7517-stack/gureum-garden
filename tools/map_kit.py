#!/usr/bin/env python3
"""리메이크 원화에서 32px 타일·오브젝트를 뽑아 미리보기 시트를 만든다 (좌표 검증용)."""
import os
from PIL import Image, ImageDraw, ImageFilter

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(BASE, '_study', 'remake-sheet', 'source')
PIX = 5.5


def snap(src, box, pix=PIX, colors=40):
    im = src.crop(box)
    w = max(1, round(im.width / pix))
    h = max(1, round(im.height / pix))
    small = im.convert('RGB').resize((w, h), Image.BOX)
    return small.quantize(colors=colors, method=Image.MEDIANCUT, dither=Image.NONE).convert('RGBA')


def key_bg(im, tol=26):
    """모서리에서 flood fill 로 크림 배경을 지운다 (내부 크림색은 보존)."""
    w, h = im.size
    px = im.load()
    corner = px[0, 0][:3]
    def near(c):
        return abs(c[0]-corner[0]) <= tol and abs(c[1]-corner[1]) <= tol and abs(c[2]-corner[2]) <= tol
    seen = [[False]*w for _ in range(h)]
    stack = []
    for x in range(w):
        stack.append((x, 0)); stack.append((x, h-1))
    for y in range(h):
        stack.append((0, y)); stack.append((w-1, y))
    while stack:
        x, y = stack.pop()
        if x < 0 or y < 0 or x >= w or y >= h or seen[y][x]:
            continue
        seen[y][x] = True
        if near(px[x, y][:3]):
            px[x, y] = (0, 0, 0, 0)
            stack.extend(((x+1, y), (x-1, y), (x, y+1), (x, y-1)))
    # 반투명 잔여물 정리
    for y in range(h):
        for x in range(w):
            c = px[x, y]
            if c[3] and near(c[:3]):
                # 배경색이 살짝 섞인 가장자리 → 투명
                px[x, y] = (0, 0, 0, 0)
    return im


def trim(im):
    bb = im.getbbox()
    return im.crop(bb) if bb else im


def outline(im, col=(74, 55, 51, 255)):
    w, h = im.size
    a = im.split()[3]
    grown = a.filter(ImageFilter.MaxFilter(3))
    ring = Image.new('L', (w, h), 0)
    rp, gp, ap = ring.load(), grown.load(), a.load()
    for y in range(h):
        for x in range(w):
            if gp[x, y] > 0 and ap[x, y] == 0:
                rp[x, y] = 255
    pad = 2
    layer = Image.new('RGBA', (w + pad*2, h + pad*2), col)
    layer.putalpha(Image.new('L', (w + pad*2, h + pad*2), 0))
    ring2 = Image.new('L', (w + pad*2, h + pad*2), 0)
    ring2.paste(ring, (pad, pad))
    layer.putalpha(ring2)
    out = Image.new('RGBA', (w + pad*2, h + pad*2), (0, 0, 0, 0))
    out.alpha_composite(layer)
    out.alpha_composite(im, (pad, pad))
    return out


def seamless(tile, size=32):
    """거울 타일링으로 이음새 없는 32×32 타일."""
    w, h = tile.size
    big = Image.new('RGBA', (w*4, h*4), (0, 0, 0, 0))
    for i in range(4):
        for j in range(4):
            piece = tile.transpose(Image.FLIP_LEFT_RIGHT) if i % 2 else tile
            piece = piece.transpose(Image.FLIP_TOP_BOTTOM) if j % 2 else piece
            big.alpha_composite(piece, (i*w, j*h))
    cx, cy = big.width//2, big.height//2
    return big.crop((cx - size//2, cy - size//2, cx + size//2, cy + size//2))


# ── 소스별 크롭 정의 ─────────────────────────────────────────
TILE_DEF = {
    'grass_a': ('tiles-meadow.png', (24, 24, 198, 252)),
    'grass_b': ('tiles-meadow.png', (312, 26, 462, 250)),
    'grass_c': ('tiles-meadow.png', (534, 290, 606, 372)),
    'grass_d': ('tiles-meadow.png', (896, 290, 968, 372)),
    'clover': ('tiles-meadow.png', (626, 292, 700, 372)),
    'dirt': ('tiles-meadow.png', (940, 660, 1090, 860)),
    'water': ('tiles-meadow.png', (70, 510, 320, 690)),
    'marble': ('tiles-memorial.png', (80, 60, 270, 230)),
    'granite': ('tiles-memorial.png', (310, 60, 510, 230)),
    'lawnblock': ('tiles-memorial.png', (570, 60, 740, 230)),
    'cobble': ('tiles-memorial.png', (800, 55, 955, 230)),
}

OBJ_DEF = {
    'grave': ('obj-set-1.png', (150, 120, 520, 590)),
    'booth': ('obj-set-1.png', (690, 60, 1010, 580)),
    'mailbox': ('obj-set-1.png', (150, 650, 440, 1120)),
    'board': ('obj-set-1.png', (640, 640, 1090, 1100)),
    'house': ('obj-set-2.png', (110, 130, 520, 610)),
    'tent': ('obj-set-2.png', (600, 100, 1140, 600)),
    'cushion': ('obj-set-2.png', (95, 690, 520, 1080)),
    'bench': ('obj-set-2.png', (560, 640, 1060, 1080)),
    # 배경 장식
    'tree': ('tiles-meadow.png', (765, 20, 960, 265)),
    'tree2': ('tiles-meadow.png', (935, 20, 1160, 265)),
    'bush': ('tiles-meadow.png', (518, 285, 614, 385)),
    'bush2': ('tiles-meadow.png', (1060, 285, 1195, 380)),
    'rock': ('tiles-meadow.png', (398, 1040, 570, 1135)),
    'rock2': ('tiles-meadow.png', (95, 1105, 250, 1185)),
    'pine': ('tiles-memorial.png', (265, 775, 470, 1140)),
    'pine2': ('tiles-memorial.png', (470, 775, 680, 1140)),
    'lantern': ('tiles-memorial.png', (85, 780, 250, 1150)),
    'pot': ('tiles-meadow.png', (1050, 1080, 1180, 1180)),
    'pot2': ('tiles-memorial.png', (790, 780, 900, 900)),
    'barrel': ('tiles-meadow.png', (995, 1085, 1090, 1185)),
    'puff': ('tiles-cloud.png', (690, 880, 762, 932)),
    'puff2': ('tiles-cloud.png', (1050, 900, 1180, 960)),
    'puff3': ('tiles-cloud.png', (930, 1075, 1180, 1140)),
    'spark': ('tiles-cloud.png', (62, 862, 140, 938)),
    'post': ('obj-cloud-postoffice.png', (60, 70, 1160, 1200)),
    'fence': ('tiles-meadow.png', (648, 420, 826, 502)),
}

if __name__ == '__main__':
    tiles, objs = {}, {}
    for k, (f, box) in TILE_DEF.items():
        tiles[k] = snap(Image.open(os.path.join(SRC, f)), box)
    for k, (f, box) in OBJ_DEF.items():
        im = snap(Image.open(os.path.join(SRC, f)), box, colors=56)
        im = key_bg(im)
        im = trim(im)
        objs[k] = im
    # 미리보기
    W = 1100
    rows = []
    x = y = 10
    dd = None
    sheet = Image.new('RGBA', (W, 900), (247, 239, 224, 255))
    d = ImageDraw.Draw(sheet)
    for k, im in tiles.items():
        if x + im.width + 10 > W:
            x = 10; y += 70
        sheet.alpha_composite(im, (x, y))
        d.text((x, y + 40), k, fill=(70, 55, 50))
        x += im.width + 14
    y += 80; x = 10
    for k, im in objs.items():
        sc = min(3, max(1, 120 // max(im.width, im.height)))
        big = im.resize((im.width*sc, im.height*sc), Image.NEAREST)
        if x + big.width + 10 > W:
            x = 10; y += 200
        sheet.alpha_composite(big, (x, y))
        d.text((x, y + big.height + 2), '%s %dx%d' % (k, im.width, im.height), fill=(70, 55, 50))
        x += big.width + 14
    sheet.crop((0, 0, W, y + 200)).convert('RGB').save(os.path.join(BASE, '_study', 'tile-preview.png'))
    print('tile preview saved; tiles', {k: v.size for k, v in tiles.items()})
    print('objs', {k: v.size for k, v in objs.items()})
