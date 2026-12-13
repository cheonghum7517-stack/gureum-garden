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


def _near(c, ref, tol):
    return abs(c[0]-ref[0]) <= tol and abs(c[1]-ref[1]) <= tol and abs(c[2]-ref[2]) <= tol


def bg_refs(im, extra=((247, 239, 222), (254, 246, 226), (253, 245, 225))):
    """테두리 둘레에서 배경색 후보를 모은다 (모서리 하나가 오브젝트에 걸려도 안전하게)."""
    w, h = im.size
    pts = [(0, 0), (w-1, 0), (0, h-1), (w-1, h-1),
           (w//2, 0), (w//2, h-1), (0, h//2), (w-1, h//2)]
    refs = [im.getpixel(p)[:3] for p in pts]
    refs.extend(extra)
    return refs


def key_flat(im, tol=22, refs=None, rim_tol=44, outline=(74, 55, 51)):
    """장식 타일용 — 배경색(크림/플레이트)에 가까운 픽셀을 테두리 연결과 무관하게 지운다.

    잎 사이에 갇힌 배경까지 남아 네모 박스로 보이던 문제(2026-12-13)를 없앤다.
    남은 크림색 안티알리아싱 테는 지우지 않고 어두운 테두리색으로 바꿔 픽셀아트 외곽선처럼 정리한다.
    큰 오브젝트(부스·집·벤치 등)에는 쓰지 않는다 — 크림색 몸체가 뚫린다.
    """
    refs = refs or bg_refs(im)
    px = im.load()
    w, h = im.size
    for y in range(h):
        for x in range(w):
            c = px[x, y]
            if c[3] == 0:
                continue
            if any(_near(c[:3], r, tol) for r in refs):
                px[x, y] = (0, 0, 0, 0)
    for y in range(h):
        for x in range(w):
            c = px[x, y]
            if c[3] == 0:
                continue
            edge = False
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if nx < 0 or ny < 0 or nx >= w or ny >= h or px[nx, ny][3] == 0:
                    edge = True
                    break
            if edge and any(_near(c[:3], r, rim_tol) for r in refs):
                acc = [0, 0, 0]
                n = 0
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
                    nx, ny = x + dx, y + dy
                    if nx < 0 or ny < 0 or nx >= w or ny >= h:
                        continue
                    q = px[nx, ny]
                    if q[3] == 0 or any(_near(q[:3], r, rim_tol) for r in refs):
                        continue
                    acc[0] += q[0]; acc[1] += q[1]; acc[2] += q[2]; n += 1
                if n:
                    px[x, y] = (acc[0] // n, acc[1] // n, acc[2] // n, c[3])
                else:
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
    # 배경 장식 — 2026-12-13: 크롭을 오브젝트에 딱 맞게 줄이고(네모 박스 원인) 투명 키잉을 바꿨다
    'tree': ('tiles-meadow.png', (755, 16, 938, 272)),
    'tree2': ('tiles-meadow.png', (928, 16, 1118, 272)),
    'bush': ('tiles-meadow.png', (518, 285, 614, 385)),
    'bush2': ('tiles-meadow.png', (1060, 285, 1195, 380)),
    'rock': ('tiles-meadow.png', (348, 1022, 462, 1128)),
    'rock2': ('tiles-meadow.png', (168, 1042, 250, 1122)),
    'pine': ('tiles-memorial.png', (298, 800, 476, 1170)),
    'pine2': ('tiles-memorial.png', (480, 802, 632, 1170)),
    'lantern': ('tiles-memorial.png', (85, 772, 232, 1148)),
    'pot': ('tiles-meadow.png', (1124, 1106, 1236, 1200)),
    'pot2': ('tiles-memorial.png', (798, 786, 908, 938)),
    'barrel': ('tiles-meadow.png', (988, 1108, 1094, 1198)),
    'puff': ('tiles-cloud.png', (690, 880, 762, 932)),
    'puff2': ('tiles-cloud.png', (1050, 900, 1180, 960)),
    'puff3': ('tiles-cloud.png', (930, 1075, 1180, 1140)),
    'spark': ('tiles-cloud.png', (62, 862, 140, 938)),
    'post': ('obj-cloud-postoffice.png', (60, 70, 1160, 1200)),
    'fence': ('tiles-meadow.png', (646, 432, 828, 502)),
}

# 배경색을 전역으로 지우는(테두리 연결과 무관) 장식 타일 — 잎 사이에 갇힌 크림색까지 제거
FLAT_KEYS = {'tree', 'tree2', 'bush', 'bush2', 'rock', 'rock2', 'pine', 'pine2',
             'lantern', 'pot', 'pot2', 'barrel', 'fence'}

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
